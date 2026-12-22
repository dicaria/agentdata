# -*- coding: utf-8 -*-
"""dk_dst — Statistics Denmark (Danmarks Statistik), the StatBank API v1 (api.statbank.dk/v1;
keyless). NOT PxWebApi v2: the same PX family but its own documented contract, its own shapes.

Four faces, one per endpoint (names = the upstream path segments):
  * dk_dst_subjects   — POST /subjects: the subject tree (top level, a subtree, recursive)
  * dk_dst_tables     — POST /tables: the table catalogue (subject filter, recency, inactive)
  * dk_dst_tableinfo  — POST /tableinfo: one table's variables, elimination flags and value codes
  * dk_dst_data       — POST /data: one extract, as labelled rows (JSONSTAT / CSV / BULK parsed)

Channel decisions, each read or measured first-hand 2026-12-17 (tmp/probe-statoffices-03115/):
  * robots: api.statbank.dk/robots.txt answers the API's own JSON 404 shape
    ({"errorTypeCode":"REQUEST-NOTFOUND",...}) — no robots file, nothing disallowed; the
    statbank.dk / www.statbank.dk hosts answer their HTML shell where robots.txt should be —
    no robots there either. No Crawl-delay anywhere.
  * The API documents itself on https://api.statbank.dk/ (the host serves its own manual since
    the dst.dk page https://www.dst.dk/en/Statistik/statistikbanken/api went 404): four endpoints
    — /v1/subjects /v1/tables /v1/tableinfo /v1/data — over TLS 1.2.
  * THE FLAT-VALUES LAW: the data body carries "variables": [{"code": ..., "values": [...]}] —
    the flat values form. The PxWebApi nested shape ({"selection": {"filter", "values"}}) is
    SILENTLY IGNORED per key: a variable sent nested reads as "no values selected" and answers
    400 EXTRACT-NOTALLOWED "Values must be selected for variable: Tid" (measured both ways).
  * THE DEFAULT-EXTRACT LAW: no variables key (or an empty list) answers 200 with the default
    extract — ContentsCode plus the time variable at its latest period only (the eliminable
    dimensions are dropped). The SDK always names the selection, never relies on the default.
  * THE EXPRESSION LAW (documented and measured): a value may be * (every value), (1) (latest),
    (-n+3) (the last three), a range ">=2020K1<=2020K4", "*K1" (every first quarter), and
    sum(a;b) merges codes in one cell — an expression that matches nothing answers 400
    EXTRACT-NOTFOUND "Can't find value: from(1900) (Tid)". Codes are case-insensitive
    ("område"/"tid" measured 200; the response keys stay canonical).
  * THE FORMAT VOCABULARY LAW: the documented /data formats are PX, CSV, JSONSTAT, DSTML, PNG,
    AREMOS + the streaming BULK, SDMXCOMPACT, SDMXGENERIC — measured case-INSENSITIVELY accepted
    (jsonstat, Csv 200). "JSON" is NOT one: format=JSON answers 400 REQUEST-MISSING "Format not
    found or not valid." AREMOS answers 400 here too (documented but not served on probe day).
    This face parses JSONSTAT, CSV and BULK; the other valid formats ride a plain refusal that
    names the parseable set.
  * THE CELL-CEILING LAW: non-streaming formats cap at 1,000,000 cells (rows x columns, stated
    "has been set to 1,000,000 cells, but can be changed"; streaming BULK/SDMX* are unlimited).
    Over the cap: 400 REQUEST-LIMIT "The request of up to 91,211,400 cells is over the limit of
    max. 1,000,000 cells for this file format. Use BULK or other streaming format instead."
    (measured on FOLK1A all-wildcard) — the SDK turns it into a usage error that repeats the
    formula and the BULK escape.
  * THE SUPPRESSED-AS-LITERAL LAW: DK has no status channel — the metadata face lists
    suppressedDataValue (FOLK1A: "0") and a suppressed cell carries that literal INSTEAD of a
    figure, indistinguishable from a true 0 at the data face. The value is never re-interpreted.
  * Walls (all JSON, errorTypeCode carried in the body): unknown table 400 EXTRACT-NOTFOUND
    "Table does not exist: NOPE"; unknown value 400 EXTRACT-NOTFOUND "Can't find value: 1900
    (Tid)"; unknown variable 400 EXTRACT-NOTFOUND "Can't find variable: NOPE"; unknown subject
    400 EXTRACT-NOTFOUND "Can't find subject: 02"; missing table id 400 REQUEST-MISSING "No
    table id supplied."; invalid format 400 REQUEST-MISSING "Format not found or not valid.";
    a bad --lang answers HTTP 500 SYSTEM-100 "Der er opstået en fejl." (a real 500 — the face
    walls the language locally so the 500 never forms). /tables/NOPE — the {id} path segment on
    the list endpoint is IGNORED and the whole catalogue comes back (200): there is no per-table
    GET; ids go through tableinfo/data.
  * THE PERIOD-SPELLING LAW: the catalogue's firstPeriod/latestPeriod spell quarters per
    --lang (en "2008Q1", da "2008K1") but the data cube's Tid codes are the upstream's own
    ("2026K4" even with lang=en) — selections take the codes of the metadata face, never the
    catalogue's display form.
Rate: none stated on the manual or in the API — a plain 1 rps / burst 2 here; extracts measured
2-13 s, once 34 s (a busy queue, not a throttle).
TTL: subjects/tables 6h, tableinfo 12h, data 1h.
Licence: CC 4.0 BY. The manual itself states it (https://api.statbank.dk/, fetched 2026-12-17,
verbatim): "Alle statistikdata på Statistikbanken.dk og hjemmesiden dst.dk kan benyttes frit
både kommercielt og ikke-kommercielt, blot kilde angives. Det svarer til den licens, der
benævnes Creative Commons, CC 4.0 BY." — the English page this manual replaced (dst.dk,
archived 2026-12-16) carried the same sentence: "You can use all statistical data at
Statistikbanken.dk and the web page dst.dk free of charge for commercial as well as
non-commercial purposes, as long as you include a source reference. This corresponds to the
licence named Creative Commons, CC 4.0 BY."
"""
import csv as _csv
import io as _io
import re

from ..errors import SdkError

_ID_RE = re.compile(r"[A-Za-z0-9]{1,16}")          # FOLK1A — table ids are short upper tokens
_SUBJ_RE = re.compile(r"[0-9A-Za-z]{1,10}")        # subject ids: "1", "3401", "20021"
_VAR_RE = re.compile(r"[A-Za-z0-9ÆØÅæøå_]{1,32}")  # OMRÅDE, KØN, Tid, ContentsCode, område
_EXPR_RE = re.compile(r"[A-Za-z0-9ÆØÅæøå_.*?();<>=+\-,]{1,120}")  # codes and expressions
_LANGS = ("da", "en")

_FORMATS_ROW = ("jsonstat", "csv", "bulk")   # what this face parses
_FORMATS_UP = ("px", "dstml", "png", "aremos", "sdmxcompact", "sdmxgeneric")  # valid, not parsed
_DATA_TTL = 3600


def _provider(pid, base):
    return {
        "id": pid,
        "baseUrl": base,
        "rate": {"rps": 1, "burst": 2},
        "ops": {
            "subjects": {"path": "/v1/subjects", "method": "POST", "idempotent": True,
                         "notFound": [], "timeout": 60.0},
            "tables": {"path": "/v1/tables", "method": "POST", "idempotent": True,
                       "notFound": [], "timeout": 60.0},
            "tableinfo": {"path": "/v1/tableinfo", "method": "POST", "idempotent": True,
                          "notFound": [], "timeout": 60.0},
            "data": {"path": "/v1/data", "method": "POST", "idempotent": True,
                     "notFound": [], "timeout": 180.0},
            "data_text": {"path": "/v1/data", "method": "POST", "idempotent": True,
                          "notFound": [], "timeout": 180.0, "accept": "text"},
        },
        "ttl": {"subjects": 6 * 3600, "tables": 6 * 3600, "tableinfo": 12 * 3600,
                "data": _DATA_TTL, "data_text": _DATA_TTL},
    }


provider = _provider("dk_dst", "https://api.statbank.dk")


def _call(op, params, cache=None, no_cache=False):
    from ..transport import call_provider
    return call_provider(provider, op, params, cache=cache, no_cache=no_cache)


def _lang(prov, lang):
    t = str(lang or "en").strip().lower()
    if t not in _LANGS:
        raise SdkError("usage_error", provider=prov["id"],
                       detail=f"--lang must be one of {'/'.join(_LANGS)} (a bad language answers "
                              f"HTTP 500 SYSTEM-100 upstream — the SDK walls it locally); got {lang!r}")
    return t


def _table_id(prov, tid):
    t = str(tid or "").strip()
    if not _ID_RE.fullmatch(t):
        raise SdkError("usage_error", provider=prov["id"],
                       detail=f"--id requires a table id as the API spells it (upper-case letters and "
                              f"digits, e.g. FOLK1A); find ids with the tables face; got {tid!r}")
    return t


def _classify(prov, e):
    """A 400 from /data or /tableinfo carries several verdicts under one status — read the body."""
    up = e.upstream if isinstance(getattr(e, "upstream", None), dict) else {}
    code = up.get("errorTypeCode")
    msg = str(up.get("message") or "")
    pid = prov["id"]
    if code == "EXTRACT-NOTFOUND":
        m = re.match(r"Table does not exist: (.+)", msg)
        if m:
            raise SdkError("upstream_not_found", provider=pid, status=400,
                           detail=f"The StatBank has no table {m.group(1)!r} (the upstream answers "
                                  f"400 with 'Table does not exist'); find ids with the tables face")
        m = re.match(r"Can't find value: (.+?) \((.+)\)", msg)
        if m:
            raise SdkError("usage_error", provider=pid, status=400,
                           detail=f"Value {m.group(1)!r} is not a code of variable {m.group(2)!r} — "
                                  f"check the codes against the tableinfo face; expressions are *, "
                                  f"(1), (-n+3), '>=A<=B', '*K1' and sum(a;b)")
        m = re.match(r"Can't find variable: (.+)", msg)
        if m:
            raise SdkError("usage_error", provider=pid, status=400,
                           detail=f"Variable {m.group(1)!r} is not a variable of this table — the "
                                  f"codes are the variable ids of the tableinfo face")
        m = re.match(r"Can't find subject: (.+)", msg)
        if m:
            raise SdkError("upstream_not_found", provider=pid, status=400,
                           detail=f"The StatBank has no subject {m.group(1)!r}; the top-level ids "
                                  f"come from the subjects face")
    if code == "EXTRACT-NOTALLOWED":
        m = re.match(r"Values must be selected for variable: (.+)", msg)
        if m:
            raise SdkError("usage_error", provider=pid, status=400,
                           detail=f"Variable {m.group(1)!r} carries no values in this request — the "
                                  f"body is the flat values form (--value-codes VAR=v1,v2); the "
                                  f"PxWebApi nested selection shape is silently ignored here and "
                                  f"reads as 'no values selected'")
    if code == "REQUEST-LIMIT":
        m = re.search(r"up to ([0-9,]+) cells", msg)
        asked = f", this selection asked for {m.group(1)}" if m else ""
        raise SdkError("usage_error", provider=pid, status=400,
                       detail=f"The selection is over the 1,000,000-cell ceiling that non-streaming "
                              f"formats carry{asked}. Narrow it (fewer values per variable, (1)/(-n+3)/"
                              f"'>=A<=B' on the time variable) — or take format=bulk, the streaming "
                              f"format the ceiling does not apply to")
    if code == "REQUEST-MISSING":
        if "table id" in msg:
            raise SdkError("usage_error", provider=pid, status=400, detail="The request carried no table id (--id).")
        raise SdkError("usage_error", provider=pid, status=400,
                       detail=f"The upstream refused the request form: {msg} (the /data formats are "
                              f"px, csv, jsonstat, dstml, png, aremos + the streaming bulk, "
                              f"sdmxcompact, sdmxgeneric — 'json' is NOT one; this face parses "
                              f"jsonstat/csv/bulk)")
    if code == "REQUEST-NOTFOUND":
        raise SdkError("upstream_not_found", provider=pid, status=404, detail=msg or "Unknown API path.")
    raise e


def _req(call, prov, op, params, cache=None, no_cache=False):
    # THE CACHE-THREADING LAW (E21): cache / no_cache must reach call_provider or the declared
    # TTLs are dead — the E49 first draft dropped them here and no DK face ever cached (caught
    # by the offline cache-isolation pin 2026-12-17)
    try:
        return call(op, params, cache=cache, no_cache=no_cache)
    except SdkError as e:
        if getattr(e, "code", "") == "upstream_unavailable" and isinstance(getattr(e, "upstream", None), dict):
            _classify(prov, e)
        raise


def _flatten(prov, ds):
    """A StatBank JSONSTAT cube -> labelled rows. The DK shape has no id/size/role arrays: the
    column order is the insertion order of dataset.dimension and category.index maps code ->
    position. THE SUPPRESSED-AS-LITERAL LAW: a withheld figure is the suppressedDataValue
    literal, never a marker — carried verbatim, never re-interpreted."""
    dims = ds.get("dimension") or {}
    # the DK cube carries its id / size / role companions INSIDE dimension — the id array is
    # the authoritative column order; where a cube has none, only entries with a category index
    # are dimensions (the live door passed with exit 0 on zero rows when role slipped through:
    # an offline count pin caught it 2026-12-17)
    order = (ds.get("id") or (dims.get("id") if isinstance(dims.get("id"), list) and dims.get("id") else None)
             or [k for k, v in dims.items()
                 if isinstance(v, dict) and isinstance((v.get("category") or {}).get("index"), (dict, list))])
    cats = []
    for k in order:
        idx = (dims[k].get("category") or {}).get("index") or {}
        if isinstance(idx, dict):
            pairs = sorted(idx.items(), key=lambda kv: (kv[1] if isinstance(kv[1], int) else 0))
        else:
            pairs = [(c, i) for i, c in enumerate(idx)]
        cats.append([c for c, _ in pairs])
    size = [len(c) for c in cats]
    total = 1
    for n in size:
        total *= n
    value = ds.get("value") or []
    rows = []
    for r in range(total):
        rem, codes, pos = r, {}, 0
        for i in range(len(order)):
            n = size[i]
            codes[order[i]] = cats[i][rem % n] if n else None
            pos = pos * (n or 1) + (rem % n if n else 0)
            rem //= n if n else 1
        v = value[pos] if pos < len(value) else None
        rows.append({**codes, "value": v})
    return rows, order, total


def _slice(rows, limit, offset):
    off = max(0, int(offset or 0))
    lim = max(1, min(int(limit or 500), 20000))
    return rows[off:off + lim], off, lim


def subjects_raw(lang="en", subject=None, recursive=False, include_tables=False,
                 omit_inactive=False, cache=None, no_cache=False):
    prov = provider
    t = _lang(prov, lang)
    subs = []
    for s in subject or []:
        s = str(s).strip()
        if not _SUBJ_RE.fullmatch(s):
            raise SdkError("usage_error", provider=prov["id"],
                           detail=f"--subject requires subject ids as the tree spells them "
                                  f"(e.g. 1, 3401, 20021); got {s!r}")
        subs.append(s)
    body = {"lang": t, "format": "JSON"}
    if subs:
        body["subjects"] = subs
    if recursive:
        body["recursive"] = True
    if include_tables:
        body["includeTables"] = True
    if omit_inactive:
        body["omitInactiveSubjects"] = True
    r = _req(_call, prov, "subjects", body, cache=cache, no_cache=no_cache)
    d = r["data"]
    if not isinstance(d, list):
        raise SdkError("upstream_unavailable", provider=prov["id"],
                       detail=f"The subjects answer is not a list: {str(d)[:120]!r}")

    rows = []

    def walk(nodes, parent, depth):
        for n in nodes or []:
            row = {"id": n.get("id"), "description": n.get("description"),
                   "active": n.get("active"), "has_subjects": n.get("hasSubjects"),
                   "parent": parent, "depth": depth}
            if include_tables:
                tl = n.get("tables") or []
                row["tables"] = [x.get("id") for x in tl]
                row["tables_count"] = len(tl)
            rows.append(row)
            walk(n.get("subjects"), n.get("id"), depth + 1)

    walk(d, None, 0)
    top = d[0] if d else {}
    return {"rows": rows, "subject_ids": subs, "recursive": bool(recursive),
            "include_tables": bool(include_tables), "omit_inactive": bool(omit_inactive),
            "lang": t, "top_count": len(d),
            "params": body, "_meta": {"fetched_at": r["fetched_at"], "from_cache": r["from_cache"],
                                      "provider": prov["id"]}}


def tables_raw(lang="en", subject=None, past_days=None, include_inactive=False,
               cache=None, no_cache=False):
    prov = provider
    t = _lang(prov, lang)
    subs = []
    for s in subject or []:
        s = str(s).strip()
        if not _SUBJ_RE.fullmatch(s):
            raise SdkError("usage_error", provider=prov["id"],
                           detail=f"--subject requires subject ids (e.g. 1, 3401); got {s!r}")
        subs.append(s)
    body = {"lang": t, "format": "JSON"}
    if subs:
        body["subjects"] = subs
    pd = None
    if past_days is not None:
        try:
            pd = int(past_days)
        except (TypeError, ValueError):
            raise SdkError("usage_error", provider=prov["id"],
                           detail=f"--past-days must be an integer, got {past_days!r}")
        if not 1 <= pd <= 400:
            raise SdkError("usage_error", provider=prov["id"],
                           detail=f"--past-days must be 1-400, got {pd}")
        body["pastdays"] = pd
    if include_inactive:
        body["includeInactive"] = True
    r = _req(_call, prov, "tables", body, cache=cache, no_cache=no_cache)
    d = r["data"]
    if not isinstance(d, list):
        raise SdkError("upstream_unavailable", provider=prov["id"],
                       detail=f"The tables answer is not a list: {str(d)[:120]!r}")
    rows = [{"id": x.get("id"), "text": x.get("text"), "unit": x.get("unit"),
             "updated": x.get("updated"), "first_period": x.get("firstPeriod"),
             "last_period": x.get("latestPeriod"), "active": x.get("active"),
             "variables": x.get("variables")} for x in d]
    return {"rows": rows, "count": len(rows), "subject_ids": subs,
            "past_days": pd, "include_inactive": bool(include_inactive), "lang": t,
            "params": body, "_meta": {"fetched_at": r["fetched_at"], "from_cache": r["from_cache"],
                                      "provider": prov["id"]}}


def tableinfo_raw(tid, lang="en", values_limit=100, cache=None, no_cache=False):
    prov = provider
    t = _lang(prov, lang)
    tab = _table_id(prov, tid)
    try:
        vl = int(values_limit)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider=prov["id"],
                       detail=f"--values-limit must be an integer, got {values_limit!r}")
    if not 1 <= vl <= 5000:
        raise SdkError("usage_error", provider=prov["id"],
                       detail=f"--values-limit must be 1-5000, got {vl}")
    body = {"table": tab, "lang": t, "format": "JSON"}
    r = _req(_call, prov, "tableinfo", body, cache=cache, no_cache=no_cache)
    d = r["data"]
    if not isinstance(d, dict) or "variables" not in d:
        raise SdkError("upstream_unavailable", provider=prov["id"],
                       detail=f"The tableinfo answer is not the documented shape: {str(d)[:120]!r}")
    dims = []
    for v in d["variables"]:
        vals = v.get("values") or []
        dims.append({"code": v.get("id"), "text": v.get("text"),
                     "elimination": v.get("elimination"), "time": bool(v.get("time")),
                     "value_count": len(vals),
                     "values": [{"code": x.get("id"), "label": x.get("text")} for x in vals[:vl]],
                     "values_truncated": len(vals) > vl})
    res = {"id": d.get("id"), "text": d.get("text"), "unit": d.get("unit"),
           "updated": d.get("updated"), "active": d.get("active"),
           "description": d.get("description"), "documentation": d.get("documentation"),
           "footnote": d.get("footnote"), "suppressed_value": d.get("suppressedDataValue"),
           "dimensions": dims}
    return {"table": res, "values_limit": vl, "lang": t,
            "params": body, "_meta": {"fetched_at": r["fetched_at"], "from_cache": r["from_cache"],
                                      "provider": prov["id"]}}


def data_raw(tid, value_codes=None, fmt="jsonstat", lang="en", limit=500, offset=0,
             cache=None, no_cache=False):
    prov = provider
    t = _lang(prov, lang)
    tab = _table_id(prov, tid)
    f = str(fmt or "jsonstat").strip().lower()
    if f not in _FORMATS_ROW:
        raise SdkError("usage_error", provider=prov["id"],
                       detail=f"--format must be one of {'/'.join(_FORMATS_ROW)} (the formats this "
                              f"face parses; the API also serves {'/'.join(_FORMATS_UP)} unparsed "
                              f"here — and plain 'json' is NOT a StatBank format); got {fmt!r}")
    sel = {}
    for var, values in (value_codes or {}).items():
        var = str(var).strip()
        if not _VAR_RE.fullmatch(var):
            raise SdkError("usage_error", provider=prov["id"],
                           detail=f"--value-codes variable must be a variable id as the tableinfo "
                                  f"face spells it (e.g. OMRÅDE, Tid); got {var!r}")
        vals = []
        for v in values:
            v = str(v).strip()
            if not v:
                continue
            if not _EXPR_RE.fullmatch(v):
                raise SdkError("usage_error", provider=prov["id"],
                               detail=f"--value-codes value for {var} must be a code or an "
                                      f"expression (*, (1), (-n+3), '>=A<=B', '*K1', sum(a;b)); "
                                      f"got {v!r}")
            vals.append(v)
        if not vals:
            raise SdkError("usage_error", provider=prov["id"],
                           detail=f"--value-codes {var}= carries no values — an empty values list "
                                  f"answers 400 EXTRACT-NOTALLOWED upstream")
        sel[var] = vals
    if not sel:
        raise SdkError("usage_error", provider=prov["id"],
                       detail="--value-codes is required at least once; without it the StatBank "
                              "answers the default extract (the measure and the latest period only) "
                              "— THE DEFAULT-EXTRACT LAW; name the selection")
    ds = None
    body = {"table": tab, "format": "JSONSTAT" if f == "jsonstat" else ("CSV" if f == "csv" else "BULK"),
            "lang": t,
            "variables": [{"code": k, "values": v} for k, v in sel.items()]}
    if f == "jsonstat":
        r = _req(_call, prov, "data", body, cache=cache, no_cache=no_cache)
        d = r["data"]
        ds = (d or {}).get("dataset") if isinstance(d, dict) else None
        if not isinstance(ds, dict) or "value" not in ds:
            raise SdkError("upstream_unavailable", provider=prov["id"],
                           detail=f"The data answer is not a JSONSTAT cube: {str(d)[:120]!r}")
        rows, order, total = _flatten(prov, ds)
    else:
        r = _req(_call, prov, "data_text", body, cache=cache, no_cache=no_cache)
        raw = r["data"]
        if not isinstance(raw, str):
            raw = raw.decode("utf-8-sig", "replace") if isinstance(raw, (bytes, bytearray)) else str(raw)
        text = raw.lstrip("﻿")
        lines = [ln for ln in text.splitlines() if ln.strip()]
        if not lines:
            raise SdkError("upstream_unavailable", provider=prov["id"],
                           detail="The CSV/BULK answer is empty")
        rdr = _csv.reader(_io.StringIO(text.lstrip("﻿")), delimiter=";")
        header = next(rdr, [])
        rows = [dict(zip(header, [x.strip() for x in row])) for row in rdr if row]
        order, total = header[:-1] if header and header[-1].upper() in ("INDHOLD", "VALUE") else header, len(rows)
    rows, off, lim = _slice(rows, limit, offset)
    label = (ds or {}).get("label") if f == "jsonstat" else None
    return {"table": tab, "format": f, "label": label, "count": total, "columns": order,
            "offset": off, "limit": lim, "rows_returned": len(rows), "rows": rows,
            "params": {**body, "variables": {k: v for k, v in sel.items()}},
            "_meta": {"fetched_at": r["fetched_at"], "from_cache": r["from_cache"],
                      "provider": prov["id"]}}

# -*- coding: utf-8 -*-
"""_pxwebapi — PxWebApi v2: the table API that Statistics Sweden and Statistics Norway run as ONE
piece of software (the open-source PxTools/PxWebApi; both hosts answered apiVersion 2.3.2 on
2026-12-17). Shared by se_scb and no_ssb; nothing here is provider-specific except the base URL,
the languages and the rate.

Endpoints wrapped (one face each, names = the upstream path segments):
  GET /tables                      — the catalogue: search, recency, paging
  GET /tables/{id}/metadata        — one table's variables and value codes (JSON-stat 2.0 shape)
  GET | POST /tables/{id}/data     — one extract (JSON-stat 2.0), turned into labelled rows
  GET /codeLists/{id}              — one aggregation or value-set codelist

Laws, each measured first-hand 2026-12-17 (tmp/probe-statoffices-03114/):
  * THE V2 LAW: PxWebApi v2 is the documented present (SCB: "launched October 2025. It will replace
    PxWebApi v1"; SSB: "launched høsten 2025 … utviklet i samarbeid med Sveriges statistikkbyrå") —
    stable ids instead of v1's hierarchy paths. v1 is in a transition period on both hosts; it is
    not wrapped.
  * THE ENGLISH-SUBSET LAW: the catalogue is listed per language, and the English list is a
    subset — SCB 2,846 tables in English against 4,320 in Swedish (3,417 / 5,334 with the
    discontinued ones); SSB 3,792 in either language (7,842 with the discontinued ones). A search
    that finds nothing in English may hit in the national language — --lang is never hidden.
  * THE DEFAULT-LANGUAGE LAW: without a lang parameter SCB answers in Swedish (measured: label
    "Befolkningen ansluten…" and source "SCB"); the SDK always sends one.
  * THE MANDATORY-VARIABLE LAW: a variable whose metadata says elimination=false must be selected —
    the measure variable (role metric, ContentsCode) always is, the time variable on most tables.
    Omitting it answers 400 "Missing selection for mandantory variable" (the upstream's own
    spelling). An eliminable variable that is not selected is aggregated away upstream (SSB 07459
    with only ContentsCode and Tid selected: Region, Kjonn and Alder are dropped and the figure is
    the whole country's — 5,594,340 for 2024, the same number the Region code 0, "The whole
    country", gives when it is selected).
  * THE EXPRESSION LAW: a value may be an expression — `*` (every value), `top(n)` / `bottom(n)`
    (latest / earliest n), `from(CODE)` (that code onward), a `*` suffix or `?` masks (`0*` on
    SSB Region matches 217 codes). An expression that matches nothing answers 400
    "Non-existent value" (from(1900) measured).
  * THE LONG-URL LAW: a selection rides the query string (deepObject `valueCodes[VAR]=a,b`), and
    the server is IIS — a 1,609-character URL answered 200, a 3,580-character one answered an
    IIS 404 HTML page. Past 1,800 encoded query characters the same selection is POSTed as the
    JSON body the API documents for the purpose (identical answer measured for GET and POST on
    TAB6596).
  * THE CELL-CEILING LAW: one extract is capped — SCB 150,000 cells, SSB 800,000 (each stated by
    the office and repeated by /config). Over the cap the answer is HTTP 400
    {"title": "Too many cells selected"} (measured on TAB7068: 546,958,188 cells asked); the SDK
    turns it into a usage error that says how to narrow.
  * THE 400-NOT-FOUND LAW: an unknown table id answers 404 on /metadata but 400 on /data with
    {"title": "Non-existent table", "status": 404} inside the body — both become not-found here.
  * THE 500-NOT-FOUND LAW (codelists): an unknown codelist id answers HTTP 500 with an EMPTY body
    on both hosts — 12 of 12 on SSB, 8 of 8 on SCB (2026-12-17) — while good codelists answered
    12 of 12 and 8 of 8 times 200. A 500 cannot be told from an outage, so the code stays
    upstream_unavailable and the detail says what was measured; the lookup is retried once, not
    twice.
  * THE STATUS-NOT-VALUE LAW: a withheld or not-applicable figure is null in `value` with its
    marker under `status` (SSB 10465: 755 nulls of 2,422, markers ":" and "-"); such a row
    carries the marker, never a number.
  * THE CONTACT-STRIPPING LAW: metadata and data both carry extension.contact — the statistics
    unit's people with phone numbers and mail addresses. It is never projected: no row, card or
    field of this module carries a person.
  * THE NON-ASCII-LIST-ID LAW: codelist ids may hold national letters
    (vs_RegionLän07EjAggr); the id is percent-encoded on the path (measured 200).
Rate: SCB states 30 calls per 10 seconds per IP -> 1 rps; SSB states 30 queries per minute per IP
-> 0.5 rps. SSB also asks to avoid 07:55-08:15 (release peaks) and notes tables are unavailable
while metadata updates at 05:00 and 11:30.
Licence: CC BY 4.0 at both offices — see the provider modules for the verbatim statements.
"""
import re
import urllib.parse

from ..errors import SdkError

_ID_RE = re.compile(r"[A-Za-z0-9_]{1,32}")       # TAB6596, 07459 — leading zeros are the id
_VAR_RE = re.compile(r"[A-Za-z0-9_]{1,64}")      # variable codes: ContentsCode, Tid, Region, SNI2025
_LIST_RE = re.compile(r"[\w.\-]{1,64}")          # codelist ids, national letters included
_EXPR_RE = re.compile(r"[A-Za-z0-9_.*?()<>=+\-]{1,200}")   # codes and the expressions of THE EXPRESSION LAW

_MAX_GET_QUERY = 1800        # THE LONG-URL LAW: switch to POST past this many encoded query characters
_MAX_PAGE_SIZE = 1000        # 100,000 is accepted (4.8 MB for SCB's Swedish list) — 1,000 is the cap here
_DEFAULT_VALUES = 100        # value codes listed per variable by default
_MAX_VALUES = 5000
_DEFAULT_ROWS = 500          # rows returned from one extract (a local slice; count carries the whole)
_MAX_ROWS = 20000
_DATA_TTL = 3600
_TITLES = ("Too many cells selected", "Non-existent table", "Missing selection for mandantory variable",
           "Non-existent value", "Non-existent variable")


def provider_dict(pid, base, rate, max_cells):
    """The provider dict both offices share: five ops, their walls and TTLs; max_cells is the
    extract ceiling the office states (and /config repeats)."""
    return {
        "id": pid,
        "baseUrl": base,
        "rate": rate,
        "max_cells": max_cells,
        "ops": {
            "tables": {"path": "/tables", "notFound": [404], "timeout": 60.0},
            "tables_metadata": {"path": "/tables/{id}/metadata", "notFound": [404], "timeout": 60.0},
            "tables_data": {"path": "/tables/{id}/data", "notFound": [404], "timeout": 120.0},
            "tables_data_post": {"path": "/tables/{id}/data?lang={lang}", "method": "POST",
                                 "idempotent": True, "notFound": [404], "timeout": 120.0},
            "code_lists": {"path": "/codeLists/{id}", "notFound": [404], "timeout": 60.0, "retries": 1},
        },
        "ttl": {"tables": 6 * 3600, "tables_metadata": 12 * 3600, "tables_data": _DATA_TTL,
                "tables_data_post": _DATA_TTL, "code_lists": 24 * 3600},
    }


def _call(prov, op, params=None, cache=None, no_cache=False):
    from ..transport import call_provider
    return call_provider(prov, op, params or {}, cache=cache, no_cache=no_cache)


def _int(v, name, lo, hi, prov, allow_zero=False):
    try:
        n = int(v)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider=prov["id"], detail=f"--{name} must be an integer, got {v!r}")
    if (n == 0 and allow_zero) or lo <= n <= hi:
        return n
    raise SdkError("usage_error", provider=prov["id"],
                   detail=(f"--{name} must be {lo}-{hi}" + (" or 0" if allow_zero else "") + f", got {v!r}"))


def _lang(prov, langs, lang):
    t = str(lang or "en").strip().lower()
    if t not in langs:
        raise SdkError("usage_error", provider=prov["id"],
                       detail=f"--lang must be one of {('/'.join(langs))} (the upstream answers 400 "
                              f"'Unsupported language' otherwise); got {lang!r}")
    return t


def _table_id(prov, tid):
    t = str(tid or "").strip()
    if not _ID_RE.fullmatch(t):
        raise SdkError("usage_error", provider=prov["id"],
                       detail=f"--id requires a table id as the API spells it (letters, digits, "
                              f"underscore — leading zeros kept, e.g. {'TAB6596' if prov['id'] == 'se_scb' else '07459'}); "
                              f"find ids with the tables face; got {tid!r}")
    return t


def _list_id(prov, lid):
    t = str(lid or "").strip()
    if not _LIST_RE.fullmatch(t):
        raise SdkError("usage_error", provider=prov["id"],
                       detail="--id requires a codelist id (e.g. agg_KommFylker, vs_RegionLän07EjAggr — "
                              "the ids are listed per variable by the metadata face); "
                              f"got {lid!r}")
    return t


def _shape(prov, what, got):
    return SdkError("upstream_unavailable", provider=prov["id"],
                    detail=f"The PxWebApi {what} is not the documented shape: {str(got)[:160]!r}")


def _classify(prov, e, what, tid=None):
    """A 4xx from the data endpoint carries several verdicts under one status — read the body."""
    title = (e.upstream or {}).get("title") if isinstance(e.upstream, dict) else None
    pid = prov["id"]
    cap = f"{int(prov.get('max_cells') or 0):,} cells for this API" if prov.get("max_cells") else "see the office's stated limit"
    if title == "Non-existent table" and tid:
        raise SdkError("upstream_not_found", provider=pid, status=404,
                       detail=f"PxWebApi has no table {tid!r} (the upstream answers 400 with "
                              f"'Non-existent table' on /data); find ids with the tables face")
    if title == "Too many cells selected":
        raise SdkError("usage_error", provider=pid, status=e.status,
                       detail=f"The selection asks for more cells than one extract may hold "
                              f"(the ceiling is {cap}); narrow it: fewer values per variable, "
                              f"top(n) / from(CODE) on the time variable, or an aggregation codelist "
                              f"(--codelist VAR=..., listed by the metadata face)")
    if title == "Missing selection for mandantory variable":
        raise SdkError("usage_error", provider=pid, status=e.status,
                       detail="PxWebApi v2 needs a selection for every variable whose metadata says "
                              "elimination=false — the measure variable always is one, the time variable "
                              "on most tables: add --value-codes VAR=… for it (see the metadata face)")
    if title == "Non-existent value":
        raise SdkError("usage_error", provider=pid, status=e.status,
                       detail="A value code or expression matches nothing in this table — check the "
                              "codes against the metadata face (--find TEXT); expressions are *, "
                              "top(n), bottom(n), from(CODE) and the * / ? masks")
    if title == "Non-existent variable":
        raise SdkError("usage_error", provider=pid, status=e.status,
                       detail="A variable code is not a variable of this table — the codes are the "
                              "dimension ids of the metadata face (case-sensitive)")
    raise e


def _links(link):
    """related links without their extension blocks (hrefs the caller can open)."""
    out = []
    for x in ((link or {}).get("related") or []):
        if isinstance(x, dict) and x.get("href"):
            out.append({"label": x.get("label"), "type": x.get("type"), "href": x["href"]})
    return out


def _px(px):
    """extension.px: the publisher's own facts about the table, keys folded to snake case."""
    keep = ("infofile", "tableid", "decimals", "official-statistics", "aggregallowed", "language",
            "contents", "matrix", "subject-code", "subject-area", "heading", "stub")
    out = {}
    for k in keep:
        if k in px:
            name = k.replace("-", "_")
            out[name] = px[k]
    return out


def tables_raw(prov, langs, *, lang="en", query=None, past_days=None, include_discontinued=False,
               page_number=1, page_size=20, cache=None, no_cache=False):
    """-> {language, page, count, rows, params, _meta}. --query is the upstream's own search over
    the table metadata; without it the whole catalogue pages through (THE ENGLISH-SUBSET LAW: the
    catalogue is per language)."""
    lg = _lang(prov, langs, lang)
    pn = _int(page_number, "page-number", 1, 100000, prov)
    ps = _int(page_size, "page-size", 1, _MAX_PAGE_SIZE, prov)
    p = {"lang": lg, "pageNumber": pn, "pageSize": ps}
    q = str(query or "").strip()
    if q:
        p["query"] = q
    if past_days is not None and str(past_days).strip() != "":
        p["pastDays"] = _int(past_days, "past-days", 1, 100000, prov)
    if include_discontinued:
        p["includeDiscontinued"] = "true"
    r = _call(prov, "tables", p, cache=cache, no_cache=no_cache)
    d = r["data"]
    if not isinstance(d, dict) or not isinstance(d.get("tables"), list) or not isinstance(d.get("page"), dict):
        raise _shape(prov, "catalogue {language, tables[], page, links}", d)
    pg = d["page"]
    rows = []
    for t in d["tables"]:
        if not isinstance(t, dict) or not t.get("id"):
            continue
        row = {"id": t.get("id"), "label": t.get("label"), "updated": t.get("updated"),
               "first_period": t.get("firstPeriod"), "last_period": t.get("lastPeriod"),
               "time_unit": t.get("timeUnit"), "subject_code": t.get("subjectCode"),
               "source": t.get("source"), "variable_names": t.get("variableNames") or []}
        if t.get("description"):
            row["description"] = t["description"]
        if t.get("discontinued"):
            row["discontinued"] = True
        if t.get("paths"):
            row["paths"] = [[{"id": x.get("id"), "label": x.get("label")} for x in (path or []) if isinstance(x, dict)]
                            for path in t["paths"][:4]]
        rows.append(row)
    return {"language": d.get("language"),
            "page": {"page_number": pg.get("pageNumber"), "page_size": pg.get("pageSize"),
                     "total_elements": pg.get("totalElements"), "total_pages": pg.get("totalPages")},
            "count": len(rows), "rows": rows,
            "params": {"lang": lg, "query": q or None, "past_days": p.get("pastDays"),
                       "include_discontinued": bool(include_discontinued),
                       "page_number": pn, "page_size": ps},
            "_meta": r}


def _ordered(index, label, extra_maps=()):
    """index {code: position} -> the codes in position order with their labels (+ optional maps)."""
    def _key(kv):
        pos = kv[1]
        if isinstance(pos, int) and not isinstance(pos, bool):
            return (0, pos, "")
        return (1, 0, str(kv[0]))          # a non-numeric position: fall back to the code's own order
    out = []
    for code, _pos in sorted(index.items(), key=_key):
        v = {"code": code, "label": (label or {}).get(code, code)}
        for name, mp in extra_maps:
            if isinstance(mp, dict) and code in mp:
                v[name] = mp[code]
        out.append(v)
    return out


def tables_metadata_raw(prov, langs, tid, *, lang="en", find=None, values_limit=_DEFAULT_VALUES,
                        cache=None, no_cache=False):
    """-> one table's metadata: its variables in table order, every value code with its label.
    --find keeps, per variable, the codes and labels containing the text (the way to locate one
    municipality among 1,008); otherwise the first --values-limit codes per variable are listed and
    the card says so (values_truncated) with the real total (value_count)."""
    t = _table_id(prov, tid)
    lg = _lang(prov, langs, lang)
    vl = _int(values_limit, "values-limit", 1, _MAX_VALUES, prov, allow_zero=True)
    needle = str(find or "").strip().casefold()
    try:
        r = _call(prov, "tables_metadata", {"id": t, "lang": lg}, cache=cache, no_cache=no_cache)
    except SdkError as e:
        if e.code == "upstream_not_found":
            raise SdkError("upstream_not_found", provider=prov["id"], status=e.status,
                           detail=f"PxWebApi has no table {t!r} (the upstream answers 404 "
                                  f"'Non-existent table' on /metadata); find ids with the tables face")
        raise
    m = r["data"]
    if not isinstance(m, dict) or not isinstance(m.get("dimension"), dict) or not isinstance(m.get("id"), list):
        raise _shape(prov, "metadata {label, role, id[], size[], dimension{}}", m)
    role = m.get("role") if isinstance(m.get("role"), dict) else {}
    roles = {}
    for rk, members in role.items():
        for mv in (members if isinstance(members, list) else []):
            roles.setdefault(mv, []).append(rk)
    dims, cells = [], 1
    for pos, var in enumerate(m["id"]):
        d = m["dimension"].get(var) or {}
        cat = d.get("category") if isinstance(d.get("category"), dict) else {}
        idx = cat.get("index") if isinstance(cat.get("index"), dict) else {}
        labels = cat.get("label") if isinstance(cat.get("label"), dict) else {}
        ext = d.get("extension") if isinstance(d.get("extension"), dict) else {}
        size = (m.get("size") or [None] * len(m["id"]))[pos]
        if isinstance(size, int) and size >= 0:
            cells *= max(size, 1)
        vals = _ordered(idx, labels, (("unit", cat.get("unit")), ("note", cat.get("note"))))
        hit = [v for v in vals if needle in str(v["code"]).casefold() or needle in str(v["label"]).casefold()] if needle else vals
        total = len(vals)
        shown = hit if (needle or vl == 0) else hit[:vl]
        dim = {"code": var, "label": d.get("label"), "size": size, "roles": roles.get(var, []),
               "elimination": ext.get("elimination"),
               "values": shown, "value_count": total, "values_returned": len(shown)}
        if needle:
            dim["find"] = str(find).strip()
            dim["matches"] = len(hit)
        else:
            dim["values_truncated"] = len(shown) < total
        cls = [c for c in (ext.get("codelists") or []) if isinstance(c, dict)]
        if cls:
            dim["codelists"] = [{"id": c.get("id"), "label": c.get("label"), "type": c.get("type")} for c in cls]
        if d.get("note"):
            dim["note"] = d["note"]
        dims.append(dim)
    ext = m.get("extension") if isinstance(m.get("extension"), dict) else {}
    out = {"id": t, "label": m.get("label"), "source": m.get("source"), "updated": m.get("updated"),
           "language": lg,
           "roles": {k: v for k, v in role.items() if isinstance(v, list)},
           "dimensions": dims, "cell_count": cells if len(m["id"]) else 0,
           "notes": [n for n in (m.get("note") or []) if isinstance(n, str)],
           "links": _links(m.get("link"))}
    if isinstance(ext.get("px"), dict):
        out["px"] = _px(ext["px"])
    if ext.get("discontinued"):
        out["discontinued"] = ext["discontinued"]
    out.update({"params": {"id": t, "lang": lg, "find": needle or None, "values_limit": vl}, "_meta": r})
    return out


def code_lists_raw(prov, langs, lid, *, lang="en", cache=None, no_cache=False):
    """-> one codelist: an Aggregation (groups of codes, e.g. counties over municipalities) or a
    Valueset (a named subset of codes, e.g. the counties of a region variable)."""
    t = _list_id(prov, lid)
    lg = _lang(prov, langs, lang)
    try:
        r = _call(prov, "code_lists", {"id": t, "lang": lg}, cache=cache, no_cache=no_cache)
    except SdkError as e:
        if e.code == "upstream_unavailable" and str(e.detail).startswith("Upstream 500"):
            # the retry-exhausted error carries no status; the transport's own message is the marker
            raise SdkError("upstream_unavailable", provider=prov["id"], status=500,
                           detail=f"PxWebApi answered 500 with an empty body for codelist {t!r} — every "
                                  f"time for an id that does not exist (12 of 12 on SSB, 8 of 8 on SCB, "
                                  f"2026-12-17) and never for a good one, so first check the id against the "
                                  f"codelists the metadata face lists; a 500 is not proof, an outage answers "
                                  f"the same way")
        raise
    d = r["data"]
    if not isinstance(d, dict) or not isinstance(d.get("values"), list):
        raise _shape(prov, "codelist {id, label, type, values[]}", d)
    values = [{"code": v.get("code"), "label": v.get("label"), "value_map": list(v.get("valueMap") or [])}
              for v in d["values"] if isinstance(v, dict)]
    out = {"id": d.get("id"), "label": d.get("label"), "type": d.get("type"), "language": d.get("language"),
           "languages": d.get("languages") or [], "elimination": d.get("elimination"),
           "values": values, "count": len(values)}
    if d.get("eliminationValueCode"):
        out["elimination_value_code"] = d["eliminationValueCode"]
    out.update({"params": {"id": t, "lang": lg}, "_meta": r})
    return out


def _selection(prov, value_codes, codelists):
    """the caller's VAR=… pairs -> ({var: [codes]}, {var: codelist id}) with every token checked"""
    vc, cl = {}, {}
    for var, codes in (value_codes or {}).items():
        v = str(var or "").strip()
        if not _VAR_RE.fullmatch(v):
            raise SdkError("usage_error", provider=prov["id"],
                           detail=f"--value-codes takes VAR=CODE[,CODE…] with a variable code of this "
                                  f"table (letters, digits, underscore); got {var!r}")
        vals = [x.strip() for x in (codes if isinstance(codes, (list, tuple)) else str(codes).split(","))]
        bad = [x for x in vals if not _EXPR_RE.fullmatch(x)]
        if not vals or bad:
            raise SdkError("usage_error", provider=prov["id"],
                           detail=f"--value-codes {v}=… takes value codes or the expressions *, top(n), "
                                  f"bottom(n), from(CODE) and the * / ? masks; got {bad[0]!r}" if bad
                           else f"--value-codes {v}= needs at least one value code")
        vc[v] = vals
    for var, lid in (codelists or {}).items():
        v = str(var or "").strip()
        l = str(lid[0] if isinstance(lid, (list, tuple)) and lid else lid or "").strip()
        if not _VAR_RE.fullmatch(v) or not _LIST_RE.fullmatch(l):
            raise SdkError("usage_error", provider=prov["id"],
                           detail=f"--codelist takes VAR=LIST_ID (the ids are listed per variable by "
                                  f"the metadata face); got {var}={lid!r}")
        cl[v] = l
    return vc, cl


def _vars_list(prov, name, items):
    out = []
    for x in (items or []):
        for part in str(x).split(","):
            p = part.strip()
            if p:
                if not _VAR_RE.fullmatch(p):
                    raise SdkError("usage_error", provider=prov["id"],
                                   detail=f"--{name} takes comma-separated variable codes; got {p!r}")
                out.append(p)
    return out


def _status_map(status):
    if isinstance(status, dict):
        return {str(k): v for k, v in status.items() if v}
    if isinstance(status, list):
        return {str(i): s for i, s in enumerate(status) if s}
    return {}


def _rows_of(ds, *, codes=False, offset=0, limit=_DEFAULT_ROWS):
    """JSON-stat 2.0 -> labelled rows (row-major over id/size, the last id fastest)."""
    ids = [x for x in (ds.get("id") or []) if isinstance(x, str)]
    size = ds.get("size") or []
    dims = ds.get("dimension") or {}
    if len(ids) != len(size) or any(not isinstance(n, int) or n < 0 for n in size):
        return None
    axes, meta = [], {}
    for var in ids:
        cat = ((dims.get(var) or {}).get("category") or {})
        labels = cat.get("label") if isinstance(cat.get("label"), dict) else {}
        arr = _ordered(cat.get("index") if isinstance(cat.get("index"), dict) else {}, labels)
        axes.append(arr)
        meta[var] = {"label": (dims.get(var) or {}).get("label"), "size": len(arr), "categories": arr}
    value = ds.get("value")
    if not isinstance(value, list):
        return None
    st = _status_map(ds.get("status"))
    total = 1
    for n in size:
        total *= n
    end = min(len(value), total, offset + limit)
    rows, markers = [], {}
    for i in range(offset, end):
        k, row = i, {}
        for pos in range(len(ids) - 1, -1, -1):
            n = size[pos]
            entry = axes[pos][k % n] if n else None
            row[ids[pos]] = entry["code"] if (codes or entry is None) else entry["label"]
            k //= n if n else 1
        v = value[i]
        row["value"] = v
        mark = st.get(str(i))
        if mark:
            row["status"] = mark
            markers[mark] = markers.get(mark, 0) + 1
        rows.append(row)
    return {"rows": rows, "dimensions": meta, "shape": {"id": ids, "size": list(size)}, "count": total,
            "markers": markers}


def tables_data_raw(prov, langs, tid, *, value_codes=None, codelists=None, heading=None, stub=None,
                    lang="en", codes=False, limit=_DEFAULT_ROWS, offset=0, cache=None, no_cache=False):
    """-> one extract as rows. Every dimension (the measure and the time variable included) is a
    column; `value` is the figure as the upstream sends it, `status` rides only where the figure
    is withheld (THE STATUS-NOT-VALUE LAW). A variable that is not selected is aggregated away
    upstream when it may be, and is an error when it must not be (THE MANDATORY-VARIABLE LAW)."""
    t = _table_id(prov, tid)
    lg = _lang(prov, langs, lang)
    # the in-process face receives the CLI's list form (["VAR=a,b", ...]) — normalize both shapes
    if isinstance(value_codes, (list, tuple)):
        value_codes = {x.split("=", 1)[0].strip(): x.split("=", 1)[1] for x in value_codes if "=" in str(x)}
    if isinstance(codelists, (list, tuple)):
        codelists = {x.split("=", 1)[0].strip(): x.split("=", 1)[1] for x in codelists if "=" in str(x)}
    vc, cl = _selection(prov, value_codes, codelists)
    if not vc:
        raise SdkError("usage_error", provider=prov["id"],
                       detail=f"--value-codes VAR=CODE[,CODE…] is required at least once (every variable "
                              f"whose metadata says elimination=false needs one; `*` takes every value): "
                              f"see the metadata face for table {t}")
    for v in cl:
        if v not in vc:
            raise SdkError("usage_error", provider=prov["id"],
                           detail=f"--codelist {v}=… narrows the values of {v}, so --value-codes {v}=… "
                                  f"must be given too (e.g. --value-codes {v}=*)")
    hd = _vars_list(prov, "heading", heading)
    sb = _vars_list(prov, "stub", stub)
    lim = _int(limit, "limit", 1, _MAX_ROWS, prov)
    off = _int(offset, "offset", 0, 10_000_000, prov)
    q = {"lang": lg, "outputFormat": "json-stat2"}
    for v, vals in vc.items():
        q["valueCodes[" + v + "]"] = ",".join(vals)
    for v, l in cl.items():
        q["codelist[" + v + "]"] = l
    if hd:
        q["heading"] = ",".join(hd)
    if sb:
        q["stub"] = ",".join(sb)
    try:
        if len(urllib.parse.urlencode(q, doseq=True)) <= _MAX_GET_QUERY:
            r = _call(prov, "tables_data", {"id": t, **q}, cache=cache, no_cache=no_cache)
            lane = "get"
        else:
            selection = []
            for v in list(vc) + [x for x in cl if x not in vc]:
                item = {"variableCode": v}
                if v in cl:
                    item["codelist"] = cl[v]
                item["valueCodes"] = vc.get(v, ["*"])
                selection.append(item)
            body = {"id": t, "lang": lg, "selection": selection}
            if hd or sb:
                body["placement"] = {**( {"heading": hd} if hd else {}), **({"stub": sb} if sb else {})}
            r = _call(prov, "tables_data_post", body, cache=cache, no_cache=no_cache)
            lane = "post"
    except SdkError as e:
        if e.code == "upstream_unavailable" and e.status in (400, 404):
            _classify(prov, e, None, t)
        raise
    ds = r["data"]
    if not isinstance(ds, dict) or ds.get("class") != "dataset" or "value" not in ds:
        raise _shape(prov, "data {class: dataset, id[], size[], dimension{}, value[]}", ds)
    table = _rows_of(ds, codes=bool(codes), offset=off, limit=lim)
    if table is None:
        raise _shape(prov, "data (id, size, dimension, value must agree)", ds)
    dims = table["dimensions"]
    for var, dv in dims.items():
        d = (ds.get("dimension") or {}).get(var) or {}
        cat = d.get("category") if isinstance(d.get("category"), dict) else {}
        if isinstance(cat.get("unit"), dict) and cat["unit"]:
            dv["unit"] = cat["unit"]
        ext = d.get("extension") if isinstance(d.get("extension"), dict) else {}
        if isinstance(ext.get("basePeriod"), dict) and ext["basePeriod"]:
            dv["base_period"] = ext["basePeriod"]
        dv["elimination"] = ext.get("elimination")
    roles = {k: v for k, v in (ds.get("role") or {}).items() if isinstance(v, list)} if isinstance(ds.get("role"), dict) else {}
    for var, dv in dims.items():
        dv["roles"] = [rk for rk, members in roles.items() if var in members]
    ext = ds.get("extension") if isinstance(ds.get("extension"), dict) else {}
    out = {"id": t, "label": ds.get("label"), "source": ds.get("source"), "updated": ds.get("updated"),
           "shape": table["shape"], "dimensions": dims, "roles": roles,
           "count": table["count"], "offset": off, "limit": lim,
           "rows_returned": len(table["rows"]), "rows": table["rows"],
           "notes": [n for n in (ds.get("note") or []) if isinstance(n, str)],
           "links": _links(ds.get("link")), "lane": lane}
    if table["markers"]:
        out["status_markers"] = table["markers"]
    if isinstance(ext.get("px"), dict):
        out["px"] = _px(ext["px"])
    if ext.get("discontinued"):
        out["discontinued"] = ext["discontinued"]
    out.update({"params": {"id": t, "lang": lg, "value_codes": vc, "codelists": cl, "heading": hd,
                           "stub": sb, "codes": bool(codes), "limit": lim, "offset": off},
                "_meta": r})
    return out

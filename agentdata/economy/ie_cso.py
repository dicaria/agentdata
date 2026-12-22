# -*- coding: utf-8 -*-
"""ie_cso — Ireland's Central Statistics Office (CSO), PxStat: the JSON-RPC navigation plus the
documented PxAPIv1 RESTful lane (ws.cso.ie; keyless; one provider over one host's two channels).

Five faces:
  * ie_cso_subjects    — POST /public/api.jsonrpc, PxStat.System.Navigation.Subject_API.Read
  * ie_cso_collections — GET /public/api.restful/PxStat.Data.Cube_API.ReadCollection/{since}/en:
                         every cube updated since a date — the release-tracking lane
  * ie_cso_tables      — GET PxAPIv1 /en/{subject}/{product}: the live tables of one product
  * ie_cso_metadata    — GET PxStat.Data.Cube_API.ReadMetadata/{matrix}/en: JSON-stat 2.0 metadata
  * ie_cso_data        — POST PxAPIv1 /en/{subject}/{product}/{table}: one extract (query body)

Channel decisions, each read or measured first-hand 2026-12-17 (tmp/probe-statoffices-03115/):
  * robots: data.cso.ie/robots.txt states "User-agent: *" / "Allow: /" in plain text; ws.cso.ie
    and www.cso.ie answer their HTML error pages where robots.txt should be — no robots, nothing
    disallowed. No Crawl-delay anywhere.
  * THE API-IS-THE-APP LAW: the JSON-RPC method vocabulary is the web app's own
    (PxStat.<namespace>.<Entity>_API.<Verb>, harvested from the app's JavaScript); an unknown
    method answers HTTP 200 with {"error":{"code":-32601,"message":"Method not found"}} — JSON-RPC
    errors ride 200, never the status. Cube_API.Read / ReadById / ReadMeta / Dataset_API.Read do
    NOT exist (-32601 each, measured); ReadPreDataset/ReadPreMetadata need Windows auth — not
    keyless, not wrapped.
  * THE NAVIGATION-FILTER-IGNORED LAW: Subject_API.Read ignores its ThmCode parameter — with
    ThmCode 2 and ThmCode 7 the answer was byte-identical (sha256 405e8236a9b0, 107 subjects
    either way, 2026-12-17), and a non-numeric ThmCode answers -32099. The face sends no filter:
    the 107 subjects carry their theme (ThmCode/ThmValue) per row.
  * THE COLLECTION-IS-DATED LAW: the RESTful ReadCollection takes {datefrom}/{language} in the
    path and answers every cube UPDATED since that date — 263 cubes for 2026-12-01, 28 for
    2026-12-16 (the JSON-RPC twin takes the same datefrom as a parameter and the full live
    collection when it is empty: 13,329 cubes / 24.8 MB with per-cube dimensions, measured). The
    face requires --since (validated locally: a bad date answers HTTP 500
    "InternalServerError") so the monolith never forms, and slim-projects each item — the
    upstream item carries the full dimension dump and alternate-format links that the face drops.
  * THE PXAPIv1-EMULATES-SCB LAW: the CSO's own manual states the lane "emulates the version used
    by Statistics Sweden" — subjects -> products -> tables -> metadata -> data, small granular
    GETs. THE TWO-SHAPE LAW: response format "json-stat" answers the 1.x wrapper
    {"dataset": {...}} with object indexes, "json-stat2" answers true JSON-stat 2.0 with array
    indexes — the manual's claim that json-stat is 2.0 is wrong (measured both). "jsonstat" and
    "json-stat-2" answer 400 "Validation failed. Please review your input."; tokens are
    CASE-SENSITIVE ("CSV" 400, "csv" 200 — the opposite of StatBank Denmark). csv/xlsx pivot on
    time by default; px answers UTF-16 with a BOM.
  * THE SILENT-EMPTY LAW: a bad value code answers HTTP 200 with a dataset whose categories are
    EMPTY (measured: value None, every dimension category empty) — the face detects the empty
    extract and raises not_found saying what it means, never reporting an empty answer as data.
    An omitted query is legal and answers the WHOLE table (the default extract); the face
    requires at least one --query per PxAPIv1 semantics where an unfiltered dimension is simply
    not named — named dimensions filter, unnamed ones ride whole.
  * Walls: unknown subject/product/table 404 with the 8-byte body "NotFound"; long GET?query= ==
    POST body answers byte-identical (the face POSTs, so the URL-length wall never forms);
    GET on api.jsonrpc answers 200 -32700 Parse error.
  * THE CONTACT-STRIPPING LAW: ReadMetadata's extension carries a person (name, email, phone —
    measured on PFSA01) — the metadata face never projects it; no row, card or field carries a
    person.
Rate: none stated on the manual pages — a plain 1 rps / burst 2 here; calls measured 1-5 s.
TTL: subjects/tables 6h, metadata 12h, data/collections 1h.
Licence: CC BY 4.0. The CSO Copyright Policy (https://www.cso.ie/en/aboutus/whoweare/
copyrightpolicy/, fetched 2026-12-17, verbatim): "Statistical information on this website is
accessible free of charge and licensed under Creative Commons Attribution (CC BY 4.0).
Reproduction of CSO graphics and infographics is authorised subject to acknowledgement of the
source, according to the CC-by-4.0 licence stated above."
"""
import csv as _csv
import io as _io
import re
import urllib.parse
from datetime import date as _date

from ..errors import SdkError

_MATRIX_RE = re.compile(r"[A-Za-z0-9_]{2,32}")     # PFSA01, FAA01, C02196V02652
_SUBJ_RE = re.compile(r"[0-9A-Za-z]{1,10}")        # "79", "3"
_PROD_RE = re.compile(r"[A-Za-z0-9_]{1,16}")       # FSA, HVDIND
_VAR_RE = re.compile(r"[A-Za-z0-9_().]{1,48}")     # STATISTIC, TLIST(A1), C02196V02652
_VALUE_RE = re.compile(r"[A-Za-z0-9_.\-+]{1,64}")  # PFSA01C01, 2024, "-"
_LANGS = ("en", "ga")                              # ISO 639-1 per the manual; ga falls back to en

_FORMATS_ROW = ("json-stat2", "json-stat", "csv")
_FORMATS_UP = ("xlsx", "px")                       # valid upstream, not parsed here

_RPC = "PxStat.System.Navigation.Subject_API.Read"


def _provider(pid, base):
    return {
        "id": pid,
        "baseUrl": base,
        "rate": {"rps": 1, "burst": 2},
        "ops": {
            "rpc_subjects": {"path": "/public/api.jsonrpc", "method": "POST", "idempotent": True,
                             "notFound": [], "timeout": 60.0},
            "p1_subjects": {"path": "/public/api.restful/PxStat.Data.Cube_API.PxAPIv1/{lang}",
                            "notFound": [404], "timeout": 60.0},
            "p1_products": {"path": "/public/api.restful/PxStat.Data.Cube_API.PxAPIv1/{lang}/{subject}",
                            "notFound": [404], "timeout": 60.0},
            "p1_tables": {"path": "/public/api.restful/PxStat.Data.Cube_API.PxAPIv1/{lang}/{subject}/{product}",
                          "notFound": [404], "timeout": 60.0},
            "p1_data": {"path": "/public/api.restful/PxStat.Data.Cube_API.PxAPIv1/{lang}/{subject}/{product}/{table}",
                        "method": "POST", "idempotent": True, "notFound": [404], "timeout": 180.0},
            "p1_data_text": {"path": "/public/api.restful/PxStat.Data.Cube_API.PxAPIv1/{lang}/{subject}/{product}/{table}",
                             "method": "POST", "idempotent": True, "notFound": [404], "timeout": 180.0,
                             "accept": "text"},
            "rs_metadata": {"path": "/public/api.restful/PxStat.Data.Cube_API.ReadMetadata/{matrix}/{lang}",
                            "notFound": [404], "timeout": 60.0},
            "rs_collections": {"path": "/public/api.restful/PxStat.Data.Cube_API.ReadCollection/{since}/{lang}",
                               "notFound": [404], "timeout": 120.0},
        },
        "ttl": {"rpc_subjects": 6 * 3600, "p1_subjects": 6 * 3600, "p1_products": 6 * 3600,
                "p1_tables": 6 * 3600, "p1_data": 3600, "p1_data_text": 3600,
                "rs_metadata": 12 * 3600, "rs_collections": 3600},
    }


provider = _provider("ie_cso", "https://ws.cso.ie")


def _call(op, params, cache=None, no_cache=False):
    from ..transport import call_provider
    return call_provider(provider, op, params, cache=cache, no_cache=no_cache)


def _rpc(call, method, rpc_params=None, cache=None, no_cache=False):
    """One JSON-RPC call. Errors ride HTTP 200 — the body is the verdict. cache / no_cache ride
    through (THE CACHE-THREADING LAW, E21)."""
    r = call("rpc_subjects", {"jsonrpc": "2.0", "method": method, "params": rpc_params or {},
                              "id": "agentdata"}, cache=cache, no_cache=no_cache)
    d = r["data"]
    if not isinstance(d, dict):
        raise SdkError("upstream_unavailable", provider=provider["id"],
                       detail=f"The JSON-RPC answer is not an object: {str(d)[:120]!r}")
    if "error" in d and d["error"]:
        err = d["error"] if isinstance(d["error"], dict) else {}
        code, msg = err.get("code"), str(err.get("message") or "")
        if code == -32601:
            raise SdkError("usage_error", provider=provider["id"],
                           detail=f"PxStat answers -32601 for {method!r} — the method vocabulary is "
                                  f"the web app's own (PxStat.<ns>.<Entity>_API.<Verb>); if this "
                                  f"fires the app renamed its methods: re-probe before re-pinning")
        raise SdkError("upstream_unavailable", provider=provider["id"],
                       detail=f"PxStat JSON-RPC error {code}: {msg}")
    return r, d.get("result")


def _matrix(prov, matrix):
    t = str(matrix or "").strip()
    if not _MATRIX_RE.fullmatch(t):
        raise SdkError("usage_error", provider=prov["id"],
                       detail=f"--matrix requires a table id as PxStat spells it (e.g. PFSA01, "
                              f"FAA01 — the matrix code is the table id); got {matrix!r}")
    return t


def _since(prov, since):
    t = str(since or "").strip()
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", t):
        raise SdkError("usage_error", provider=prov["id"],
                       detail=f"--since must be a YYYY-MM-DD date (a malformed date answers HTTP 500 "
                              f"'InternalServerError' upstream — the SDK walls it locally); got {since!r}")
    try:
        _date.fromisoformat(t)
    except ValueError:
        raise SdkError("usage_error", provider=prov["id"],
                       detail=f"--since must be a real calendar date; got {since!r}")
    return t


def subjects_raw(cache=None, no_cache=False):
    prov = provider
    r, result = _rpc(_call, _RPC, cache=cache, no_cache=no_cache)
    if not isinstance(result, list):
        raise SdkError("upstream_unavailable", provider=prov["id"],
                       detail=f"Subject_API.Read answered {str(result)[:120]!r}")
    rows = [{"code": x.get("SbjCode"), "subject": x.get("SbjValue"),
             "theme_code": x.get("ThmCode"), "theme": x.get("ThmValue"),
             "product_count": x.get("PrcCount")} for x in result if isinstance(x, dict)]
    return {"rows": rows, "count": len(rows),
            "params": {"jsonrpc": "2.0", "method": _RPC},
            "_meta": {"fetched_at": r["fetched_at"], "from_cache": r["from_cache"],
                      "provider": prov["id"]}}


def collections_raw(since, cache=None, no_cache=False):
    prov = provider
    t = _since(prov, since)
    r = _call("rs_collections", {"since": t, "lang": "en"}, cache=cache, no_cache=no_cache)
    d = r["data"]
    top = d.get("result", d) if isinstance(d, dict) else None
    items = None
    if isinstance(top, dict):
        items = ((top.get("link") or {}).get("item")) or []
    if items is None:
        raise SdkError("upstream_unavailable", provider=prov["id"],
                       detail=f"The collection answer is not a JSON-stat collection: {str(d)[:120]!r}")
    rows = []
    for it in items:
        if not isinstance(it, dict):
            continue
        ext = it.get("extension") or {}
        role = it.get("role") or {}
        rows.append({"matrix": ext.get("matrix") or it.get("matrix"),
                     "label": it.get("label"), "updated": it.get("updated"),
                     "dimensions": len(it.get("id") or []), "time": role.get("time"),
                     "metric": role.get("metric"), "exceptional": ext.get("exceptional"),
                     "language": (ext.get("language") or {}).get("code")})
    return {"rows": rows, "count": len(rows), "since": t,
            "params": {"since": t, "lang": "en"},
            "_meta": {"fetched_at": r["fetched_at"], "from_cache": r["from_cache"],
                      "provider": prov["id"]}}


def tables_raw(subject, product, cache=None, no_cache=False):
    prov = provider
    s = str(subject or "").strip()
    if not _SUBJ_RE.fullmatch(s):
        raise SdkError("usage_error", provider=prov["id"],
                       detail=f"--subject requires a subject id as the subjects face spells them "
                              f"(e.g. 79, 3); got {subject!r}")
    p = str(product or "").strip()
    if not _PROD_RE.fullmatch(p):
        raise SdkError("usage_error", provider=prov["id"],
                       detail=f"--product requires a product id (e.g. FSA, HVDIND — listed by the "
                              f"products step of the navigation); got {product!r}")
    r = _call("p1_tables", {"lang": "en", "subject": s, "product": p}, cache=cache, no_cache=no_cache)
    d = r["data"]
    if not isinstance(d, list):
        raise SdkError("upstream_unavailable", provider=prov["id"],
                       detail=f"The tables answer is not a list: {str(d)[:120]!r}")
    rows = [{"id": x.get("id"), "type": x.get("type"), "text": x.get("text")}
            for x in d if isinstance(x, dict)]
    return {"rows": rows, "count": len(rows), "subject": s, "product": p,
            "params": {"lang": "en", "subject": s, "product": p},
            "_meta": {"fetched_at": r["fetched_at"], "from_cache": r["from_cache"],
                      "provider": prov["id"]}}


def metadata_raw(matrix, values_limit=100, cache=None, no_cache=False):
    prov = provider
    t = _matrix(prov, matrix)
    try:
        vl = int(values_limit)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider=prov["id"],
                       detail=f"--values-limit must be an integer, got {values_limit!r}")
    if not 1 <= vl <= 5000:
        raise SdkError("usage_error", provider=prov["id"],
                       detail=f"--values-limit must be 1-5000, got {vl}")
    r = _call("rs_metadata", {"matrix": t, "lang": "en"}, cache=cache, no_cache=no_cache)
    d = r["data"]
    if not isinstance(d, dict) or "dimension" not in d:
        raise SdkError("upstream_unavailable", provider=prov["id"],
                       detail=f"The metadata answer is not a JSON-stat document: {str(d)[:120]!r}")
    ext = d.get("extension") or {}
    ext = {k: v for k, v in ext.items() if k != "contact"}   # THE CONTACT-STRIPPING LAW
    ids = d.get("id") or list((d.get("dimension") or {}).keys())
    role = d.get("role") or {}
    dims = []
    for k in ids:
        dim = (d.get("dimension") or {}).get(k) or {}
        cat = dim.get("category") or {}
        idx = cat.get("index")
        if isinstance(idx, list):
            codes, labels = idx, cat.get("label") or {}
        elif isinstance(idx, dict):
            pairs = sorted(idx.items(), key=lambda kv: kv[1])
            codes = [c for c, _ in pairs]
            labels = cat.get("label") or {}
        else:
            codes, labels = [], {}
        vals = [{"code": c, "label": labels.get(c)} for c in codes[:vl]]
        dims.append({"code": k, "label": dim.get("label"),
                     "role": ("time" if k in (role.get("time") or [])
                              else "metric" if k in (role.get("metric") or []) else None),
                     "value_count": len(codes), "values": vals,
                     "values_truncated": len(codes) > vl})
    res = {"matrix": ext.get("matrix") or t, "label": d.get("label"),
           "updated": d.get("updated"), "size": d.get("size"), "href": d.get("href"),
           "note": d.get("note"), "extension": {k: v for k, v in ext.items() if k != "matrix"},
           "dimensions": dims}
    return {"table": res, "values_limit": vl,
            "params": {"matrix": t, "lang": "en"},
            "_meta": {"fetched_at": r["fetched_at"], "from_cache": r["from_cache"],
                      "provider": prov["id"]}}


def data_raw(subject, product, table, query=None, fmt="json-stat2", limit=500, offset=0,
             cache=None, no_cache=False):
    prov = provider
    s = str(subject or "").strip()
    if not _SUBJ_RE.fullmatch(s):
        raise SdkError("usage_error", provider=prov["id"],
                       detail=f"--subject requires a subject id (e.g. 79); got {subject!r}")
    p = str(product or "").strip()
    if not _PROD_RE.fullmatch(p):
        raise SdkError("usage_error", provider=prov["id"],
                       detail=f"--product requires a product id (e.g. FSA); got {product!r}")
    t = _matrix(prov, table)
    # THE CASE-SENSITIVE-FORMAT LAW: the token is validated AS TYPED — the upstream answers 400
    # 'Validation failed' for 'CSV' and 'jsonstat'; lowercasing here would silently turn a
    # refused spelling into an accepted one (caught by the offline pin 2026-12-17)
    f = str(fmt or "json-stat2").strip()
    if f not in _FORMATS_ROW:
        raise SdkError("usage_error", provider=prov["id"],
                       detail=f"--format must be one of {'/'.join(_FORMATS_ROW)} (the formats this "
                              f"face parses, exactly as spelled — the tokens are CASE-SENSITIVE: "
                              f"'CSV' and 'jsonstat' answer 400 'Validation failed' upstream; the "
                              f"lane also serves {'/'.join(_FORMATS_UP)} unparsed here); got {fmt!r}")
    sel = {}
    order = []
    for var, values in (query or {}).items():
        var = str(var).strip()
        if not _VAR_RE.fullmatch(var):
            raise SdkError("usage_error", provider=prov["id"],
                           detail=f"--query variable must be a dimension code as the metadata face "
                                  f"spells them (e.g. STATISTIC, TLIST(A1), C02196V02652); got {var!r}")
        vals = []
        for v in values:
            v = str(v).strip()
            if not v:
                continue
            if not _VALUE_RE.fullmatch(v):
                raise SdkError("usage_error", provider=prov["id"],
                               detail=f"--query value for {var} must be a dimension-item code "
                                      f"(e.g. PFSA01C01, 2024); got {v!r}")
            vals.append(v)
        if not vals:
            raise SdkError("usage_error", provider=prov["id"],
                           detail=f"--query {var}= carries no values — omit the dimension entirely "
                                  f"to ride it whole (PxAPIv1 filters only the dimensions it names)")
        sel[var] = vals
        order.append(var)
    if not sel:
        raise SdkError("usage_error", provider=prov["id"],
                       detail="--query is required at least once; an empty query is legal upstream "
                              "and answers the WHOLE table — name at least one dimension so the "
                              "extract stays sized")
    qobj = {"query": [{"code": var, "selection": {"filter": "item", "values": sel[var]}} for var in order],
            "response": {"format": f}}
    path = {"lang": "en", "subject": s, "product": p, "table": t}
    # the transport builds the POST body from the non-path params as-is — the query object's own
    # keys ride TOP-LEVEL or the body would arrive double-wrapped ({"query": {"query": …}} ->
    # upstream 500, caught live through the SDK 2026-12-17)
    wire = {**path, "query": qobj["query"], "response": qobj["response"]}
    if f == "csv":
        r = _call("p1_data_text", wire, cache=cache, no_cache=no_cache)
        raw = r["data"]
        if not isinstance(raw, str):
            raw = raw.decode("utf-8-sig", "replace") if isinstance(raw, (bytes, bytearray)) else str(raw)
        text = raw.lstrip("﻿")
        rdr = _csv.reader(_io.StringIO(text))
        header = next(rdr, [])
        rows_all = [dict(zip(header, [x.strip() for x in row])) for row in rdr if row]
        total, label, shape, dims_out = len(rows_all), None, None, list(header[:-1]) if header else []
        if not rows_all and not header:
            raise SdkError("upstream_not_found", provider=prov["id"],
                           detail=f"The CSV answer is empty — on PxStat an empty extract usually "
                                  f"means an unknown value code in --query (THE SILENT-EMPTY LAW: "
                                  f"bad values answer HTTP 200 with empty categories, never an error)")
    else:
        r = _call("p1_data", wire, cache=cache, no_cache=no_cache)
        d = r["data"]
        ds = d.get("dataset") if isinstance(d, dict) and "dataset" in d else (d if isinstance(d, dict) else None)
        if not isinstance(ds, dict) or "dimension" not in ds:
            raise SdkError("upstream_unavailable", provider=prov["id"],
                           detail=f"The data answer is not a JSON-stat dataset: {str(d)[:120]!r}")
        val = ds.get("value")
        if not val and val != 0:
            raise SdkError("upstream_not_found", provider=prov["id"],
                           detail=f"The extract came back EMPTY (HTTP 200, no value array) — on "
                                  f"PxStat that is what an unknown value code in --query looks "
                                  f"like (THE SILENT-EMPTY LAW); check the codes against the "
                                  f"metadata face")
        dims = ds.get("dimension") or {}
        # the 1.x wrapper carries its role map INSIDE dimension — only dict entries with a
        # category are dimensions (the same companion the DK cube has; caught by the offline
        # two-shape pin before it could ship)
        ids = (ds.get("id") or (dims.get("id") if isinstance(dims.get("id"), list) and dims.get("id") else None)
               or [k for k, v in dims.items()
                   if isinstance(v, dict) and isinstance(v.get("category"), dict)])
        role = ds.get("role") or (dims.get("role") if isinstance(dims.get("role"), dict) else {})
        cats = []
        for k in ids:
            cat = (dims.get(k) or {}).get("category") or {}
            idx = cat.get("index")
            if isinstance(idx, list):
                cats.append(list(idx))
            elif isinstance(idx, dict):
                cats.append([c for c, _ in sorted(idx.items(), key=lambda kv: kv[1])])
            else:
                cats.append([])
        size = [len(c) for c in cats]
        total = 1
        for n in size:
            total *= n
        value = val if isinstance(val, list) else [val]
        rows_all = []
        for i in range(total):
            rem, codes, pos = i, {}, 0
            for j in range(len(ids)):
                n = size[j]
                codes[ids[j]] = cats[j][rem % n] if n else None
                pos = pos * (n or 1) + (rem % n if n else 0)
                rem //= n if n else 1
            rows_all.append({**codes, "value": value[pos] if pos < len(value) else None})
        dims_out = ids
        label, shape = ds.get("label"), ds.get("size")
    off = max(0, int(offset or 0))
    lim = max(1, min(int(limit or 500), 20000))
    rows_all = rows_all[off:off + lim]
    return {"table": t, "format": f, "label": label, "count": total, "columns": dims_out,
            "offset": off, "limit": lim, "rows_returned": len(rows_all), "rows": rows_all,
            "shape": shape,
            "params": {**path, "query": {k: v for k, v in sel.items()}, "format": f},
            "_meta": {"fetched_at": r["fetched_at"], "from_cache": r["from_cache"],
                      "provider": prov["id"]}}

# -*- coding: utf-8 -*-
"""no_norges_bank — Norges Bank (the central bank of Norway), the SDMX 2.1 REST API
(data.norges-bank.no/api; keyless).

Three faces:
  * no_norges_bank_dataflows  — GET /dataflow/ALL?format=sdmx-json: the dataflow catalogue (24 flows)
  * no_norges_bank_dataflow   — GET /dataflow/NB/{flow}/{version}?references=children: one flow's
                                dimensions (with the codelist each one draws on) and attributes;
                                --codes DIM[,DIM] fetches those codelists' codes
  * no_norges_bank_data       — GET /data/{flow}/{key}?format=csvdata: observations as rows

Channel decisions, each read or measured first-hand 2026-12-17 (tmp/probe-centralbanks-03116/):
  * robots: data.norges-bank.no/robots.txt — the wildcard group is "Allow: /" with no Disallow;
    47 named crawler groups carry "Disallow: /" (python-requests, curl, wget, the AI crawlers)
    — none names the SDK's agentdata/<version> UA, which rides the wildcard group. No Crawl-delay.
  * THE FORMAT-PARAM LAW: the format= QUERY PARAMETER decides the representation and the Accept
    header is ignored — format=sdmx-json answers application/json; asking for
    application/vnd.sdmx.data+json;version=1.0 with no format= answers 406 with an SDMX Error
    XML; no format at all answers StructureSpecificData XML. (The ECB Data API is the opposite:
    Accept decides and format=sdmx-json is ignored — the two central banks, two contracts.)
    format=csvdata answers a bare text/csv; format=csv answers a SEMICOLON table that doubles
    every column as code;label; format=jsonstat answers 406.
  * SDMX-JSON 1.0 messages: the structure message carries data.dataflows[] (id, agencyID,
    version, name, names{en,no}, description, structure = the DSD's URN
    "urn:sdmx:…DataStructure=NB:DSD_EXR(1.0)"); the data message carries structure.dimensions
    .series[].values (one value each for a fully specified key) and dataSets[0].series
    "0:0:0:0".observations.
  * THE STUB-CODELIST LAW: ?references=descendants returns the codelists as STUBS (21 codelists,
    zero codes, 173 KB for EXR) — the codes come from /codelist/NB/{id}?format=sdmx-json, one
    small call each (CL_TENOR 6,072 B). references=children is the 9 KB structure without them.
  * THE VERSION LAW: a flow's version is not always 1.0 — /dataflow/NB/IR/1.0 answers 404. The
    structure face takes the version from the catalogue row.
  * THE EMPTY-404 LAW: an empty result answers HTTP 404 {"errors":[{"code":404,"message":"No data
    for data query against the dataflow: …"}]} — the same status as an unknown flow ("No Dataflow
    exists for query …"). The data face tells them apart through the catalogue: a flow that is
    in it and still 404s matched no observation.
  * An impossible period answers 400 (SDMX Error XML): "Please use a valid SDMX 2.1 period
    format" — walled locally.
  * Flow-only data is legal here and fast: /data/EXR?lastNObservations=1&format=csvdata answered
    4,980 B in 1.4 s (on the ECB API the same shape timed out at 121 s).
  * csvdata header: the series dimensions, the series attributes, TIME_PERIOD, OBS_VALUE — no
    KEY column (the key is the dimension columns); EXR = FREQ,BASE_CUR,QUOTE_CUR,TENOR,
    DECIMALS,CALCULATED,UNIT_MULT,COLLECTION,TIME_PERIOD,OBS_VALUE.
  * Catalogue measured: 24 flows — EXR (Exchange rates), IR (Policy rate), SEC, MONEY_MARKET,
    GOVT_* (seven government-securities flows), LIQUIDITY_*, CBC_*, SHORT_RATES, …; seven of
    them carry third-party data ("FINANCIAL_INDICATORS", "REGNET", …) — see the licence line.
Rate: none published — a plain 1 rps / burst 2 here; calls measured 1.3-1.9 s. TTL: catalogue
and structure 24 h, codelists 7 d, data 1 h.
Licence: Norges Bank's own "Copyright and liability" page
(www.norges-bank.no/en/disclaimer/, read through a real browser 2026-12-17 — the plain client
is answered an empty shell), verbatim: "Norges Bank (the central bank of Norway) is the owner of
the domain name www.norges-bank.no and of the copyright to the contents of this website, unless
otherwise specified in the individual case." … "With the limitations below and unless otherwise
noted on Norges Bank's website (based on third party privileges or for other reasons), copies –
both electronic and paper-based – may be made of material on this website, provided that
Norges Bank is quoted as the source." … "The following limitations apply to access to copying
and establishing links: No changes may be made in the contents of the material or the website.
Inline liking methods are prohibited. (“frames”) Links may not be used for promotional or
similar purposes". A permission with conditions (attribution, unmodified, no frames, no
promotional links), not an open licence; and "unless otherwise specified" — third-party series
inside the API may carry their own terms.
"""
import csv
import io
import re
from datetime import date as _date

from ..errors import SdkError

provider = {
    "id": "no_norges_bank",
    "baseUrl": "https://data.norges-bank.no/api",
    "rate": {"rps": 1, "burst": 2},
    "ops": {
        "dataflows": {"path": "/dataflow/ALL", "notFound": [404], "timeout": 60.0},
        "dataflow": {"path": "/dataflow/{agency}/{flow}/{version}", "notFound": [404], "timeout": 60.0},
        "codelist": {"path": "/codelist/{agency}/{codelist}", "notFound": [404], "timeout": 60.0},
        "data": {"path": "/data/{flow}/{key}", "accept": "text", "notFound": [404], "timeout": 120.0},
        "data_flow": {"path": "/data/{flow}", "accept": "text", "notFound": [404], "timeout": 120.0},
    },
    "ttl": {"dataflows": 24 * 3600, "dataflow": 24 * 3600, "codelist": 7 * 86400,
            "data": 3600, "data_flow": 3600},
}

_ID_RE = re.compile(r"[A-Za-z0-9_]{1,48}")
_KEY_RE = re.compile(r"[A-Za-z0-9_+*.\-]{0,160}")
_DSD_URN = re.compile(r"DataStructure=([^:]+):([^(]+)\(([^)]+)\)")
_CL_URN = re.compile(r"Codelist=([^:]+):([^(]+)\(([^)]+)\)")


def _usage(detail):
    return SdkError("usage_error", provider="no_norges_bank", detail=detail)


def _call(op, params, cache=None, no_cache=False):
    from ..transport import call_provider
    return call_provider(provider, op, params, cache=cache, no_cache=no_cache)


def _json(r, what):
    d = r["data"]
    if not isinstance(d, dict) or "data" not in d:
        raise SdkError("upstream_unavailable", provider="no_norges_bank",
                       detail=f"The {what} answer is not an SDMX-JSON message: {str(d)[:140]!r}")
    return d["data"]


def _flow_id(flow):
    f = str(flow or "").strip()
    if not _ID_RE.fullmatch(f):
        raise _usage(f"--flow requires a dataflow id as the catalogue spells it (e.g. EXR, IR, SEC); "
                     f"list them with no_norges_bank_dataflows; got {flow!r}")
    return f


def _period(value, flag):
    """SDMX 2.1 period: yyyy, yyyy-MM, yyyy-Qn, yyyy-MM-dd, yyyy-Www, yyyy-Sn"""
    v = str(value).strip() if value else None
    if not v:
        return None
    if not re.fullmatch(r"\d{4}(-[0-9]{2}(-[0-9]{2})?|-Q[1-4]|-W[0-9]{2}|-S[1-2])?", v):
        raise _usage(f"{flag} must be an SDMX period — yyyy, yyyy-MM, yyyy-MM-dd, yyyy-Qn; got "
                     f"{value!r} (the API answers a malformed period with 400 'Please use a valid "
                     f"SDMX 2.1 period format')")
    # THE CALENDAR LAW: the shape alone lets 2026-13-40 through (caught by the offline pin — the
    # first draft's wall was the regex and nothing else, and the call went to the wire)
    try:
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", v):
            _date.fromisoformat(v)
        elif re.fullmatch(r"\d{4}-\d{2}", v):
            _date(int(v[:4]), int(v[5:7]), 1)
    except ValueError:
        raise _usage(f"{flag} {value!r} is not a calendar period (month 1-12, a real day)")
    return v


def _int(v, flag, lo, hi):
    try:
        n = int(v)
    except (TypeError, ValueError):
        raise _usage(f"{flag} must be an integer, got {v!r}")
    if not lo <= n <= hi:
        raise _usage(f"{flag} must be {lo}-{hi}, got {n}")
    return n


def _flow_row(f):
    m = _DSD_URN.search(str(f.get("structure") or ""))
    names = f.get("names") or {}
    return {"id": f.get("id"), "agency": f.get("agencyID"), "version": f.get("version"),
            "name": f.get("name") or names.get("en"),
            "name_no": names.get("no"),
            "description": (f.get("descriptions") or {}).get("en") or f.get("description"),
            "dsd": {"id": m.group(2), "version": m.group(3), "agency": m.group(1)} if m else None,
            "is_final": f.get("isFinal")}


def dataflows_raw(cache=None, no_cache=False):
    r = _call("dataflows", {"format": "sdmx-json"}, cache=cache, no_cache=no_cache)
    data = _json(r, "dataflow")
    flows = data.get("dataflows")
    if not isinstance(flows, list):
        raise SdkError("upstream_unavailable", provider="no_norges_bank",
                       detail=f"The structure message carries no dataflows list: {str(data)[:140]!r}")
    rows = [_flow_row(f) for f in flows if isinstance(f, dict) and f.get("id")]
    return {"rows": rows, "count": len(rows), "params": {"format": "sdmx-json"}, "_meta": r}


def _catalogue_ids(cache, no_cache):
    r = _call("dataflows", {"format": "sdmx-json"}, cache=cache, no_cache=no_cache)
    return {f.get("id"): f for f in _json(r, "dataflow").get("dataflows") or [] if isinstance(f, dict)}


def dataflow_raw(flow, codes=None, values_limit=100, cache=None, no_cache=False):
    """one flow's structure: dimensions with their codelists (codes on request), attributes"""
    f = _flow_id(flow)
    vl = _int(values_limit, "--values-limit", 1, 5000)
    wanted = []
    for c in codes or []:
        for part in str(c).split(","):
            part = part.strip()
            if part:
                if not _ID_RE.fullmatch(part):
                    raise _usage(f"--codes takes dimension ids (e.g. FREQ,BASE_CUR); got {part!r}")
                wanted.append(part)
    cat = _catalogue_ids(cache, no_cache)
    if f not in cat:
        close = [x for x in cat if f.lower() in str(x).lower()][:5]
        raise SdkError("upstream_not_found", provider="no_norges_bank", status=404,
                       detail=f"Norges Bank has no dataflow {f!r} (the API answers 404 'No Dataflow "
                              f"exists for query'); the catalogue has {len(cat)} flows"
                              + (f"; closest: {', '.join(close)}" if close else ""))
    agency, version = cat[f].get("agencyID") or "NB", cat[f].get("version") or "1.0"
    r = _call("dataflow", {"agency": agency, "flow": f, "version": str(version),
                           "references": "children", "format": "sdmx-json"}, cache=cache, no_cache=no_cache)
    data = _json(r, "dataflow")
    dsds = data.get("dataStructures") or []
    if not dsds:
        raise SdkError("upstream_unavailable", provider="no_norges_bank",
                       detail=f"The structure answer for {f} carries no data structure: {str(data)[:140]!r}")
    comp = (dsds[0].get("dataStructureComponents") or {})
    dl = comp.get("dimensionList") or {}
    dims = []
    for x in sorted(dl.get("dimensions") or [], key=lambda d: d.get("position") or 0):
        urn = str((x.get("localRepresentation") or {}).get("enumeration") or "")
        m = _CL_URN.search(urn)
        dims.append({"id": x.get("id"), "position": x.get("position"),
                     "name": (x.get("names") or {}).get("en") or x.get("name"),
                     "codelist": m.group(2) if m else None,
                     "codelist_version": m.group(3) if m else None,
                     "value_count": None, "values": [], "values_truncated": False})
    by_id = {d["id"]: d for d in dims}
    for w in wanted:
        if w not in by_id:
            raise _usage(f"--codes {w!r} is not a dimension of {f} — its dimensions are "
                         f"{', '.join(by_id)}")
    fetched = []
    for d in dims:
        if d["id"] in wanted and d["codelist"]:
            rc = _call("codelist", {"agency": agency, "codelist": d["codelist"], "format": "sdmx-json"},
                       cache=cache, no_cache=no_cache)
            lists = _json(rc, "codelist").get("codelists") or []
            cl = next((c for c in lists if c.get("id") == d["codelist"] and str(c.get("version")) == str(d["codelist_version"])),
                      lists[-1] if lists else None)
            allc = [{"code": c.get("id"), "label": (c.get("names") or {}).get("en") or c.get("name")}
                    for c in (cl or {}).get("codes") or []]
            d["value_count"] = len(allc)
            d["values"] = allc[:vl]
            d["values_truncated"] = len(allc) > vl
            fetched.append(d["id"])
    attrs = [{"id": a.get("id"), "status": a.get("assignmentStatus") or a.get("attachmentStatus")}
             for a in (comp.get("attributeList") or {}).get("attributes") or []]
    res = {"flow": _flow_row(cat[f]), "dimensions": dims, "attributes": attrs,
           "key_order": ".".join(str(d["id"]) for d in dims)}
    return {"structure": res, "values_limit": vl, "codes_fetched": fetched,
            "params": {"agency": agency, "flow": f, "version": str(version), "references": "children",
                       "format": "sdmx-json"}, "_meta": r}


def _key(key):
    k = str(key or "").strip().strip(".")
    if not k:
        return None
    for seg in k.split("."):
        if not _KEY_RE.fullmatch(seg):
            raise _usage(f"--key takes dot-separated dimension codes as the structure face lists them "
                         f"(e.g. B.EUR.NOK.SP; * or an empty segment = every value); got {key!r}")
    return k


def _csv_rows(text, flow):
    """THE CSVDATA LAW: the series dimensions + attributes, TIME_PERIOD, OBS_VALUE — no KEY column"""
    lines = [ln for ln in (text or "").splitlines() if ln.strip()]
    if not lines:
        raise SdkError("upstream_unavailable", provider="no_norges_bank",
                       detail=f"The csvdata answer for {flow} was empty where a header was expected")
    head = next(csv.reader([lines[0]]))
    if "TIME_PERIOD" not in head or "OBS_VALUE" not in head:
        raise SdkError("upstream_unavailable", provider="no_norges_bank",
                       detail=f"The answer is not an SDMX csvdata table (head {lines[0][:120]!r})")
    return list(csv.DictReader(io.StringIO("\n".join(lines)))), head


def data_raw(flow, key=None, start=None, end=None, last_n=None, first_n=None, limit=500, offset=0,
             cache=None, no_cache=False):
    f = _flow_id(flow)
    k = _key(key)
    params = {"flow": f, "format": "csvdata"}
    if k:
        params["key"] = k
    sp, ep = _period(start, "--start"), _period(end, "--end")
    if sp:
        params["startPeriod"] = sp
    if ep:
        params["endPeriod"] = ep
    ln, fn = last_n, first_n
    if ln is not None:
        params["lastNObservations"] = _int(ln, "--last-n", 1, 1000000)
    if fn is not None:
        params["firstNObservations"] = _int(fn, "--first-n", 1, 1000000)
    lim, off = _int(limit, "--limit", 1, 20000), _int(offset, "--offset", 0, 10_000_000)
    try:
        r = _call("data" if k else "data_flow", params, cache=cache, no_cache=no_cache)
    except SdkError as e:
        if e.code == "upstream_not_found":
            cat = _catalogue_ids(cache, no_cache)
            if f in cat:
                raise SdkError("upstream_not_found", provider="no_norges_bank", status=404,
                               detail=f"Norges Bank answers an EMPTY result with 404 ('No data for data "
                                      f"query against the dataflow'): dataflow {f} is in the catalogue, so "
                                      f"the key {k or '(every series)'} and the window matched no "
                                      f"observation — check the codes against "
                                      f"no_norges_bank_dataflow --flow {f} --codes …")
            raise SdkError("upstream_not_found", provider="no_norges_bank", status=404,
                           detail=f"Norges Bank has no dataflow {f!r} (404 'No Dataflow exists for "
                                  f"query'); the catalogue has {len(cat)} flows — list them with "
                                  f"no_norges_bank_dataflows")
        raise
    recs, head = _csv_rows(r["data"], f)
    rows = []
    for rec in recs:
        if rec.get("OBS_VALUE") in (None, ""):
            continue                     # a missing observation is an empty cell, never a zero
        rows.append(dict(rec))
    total = len(rows)                     # THE COUNT LAW: count is the whole answer, the slice is local
    rows = rows[off:off + lim]
    return {"flow": f, "key": k, "rows": rows, "count": total, "rows_returned": len(rows),
            "columns": head, "offset": off, "limit": lim,
            "params": {kk: vv for kk, vv in params.items()}, "_meta": r}

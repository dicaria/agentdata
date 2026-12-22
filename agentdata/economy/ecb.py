"""ecb — European Central Bank Data API (data-api.ecb.europa.eu; keyless).

Four faces:
  * ecb_fx_rates   — the euro reference rates, one currency over a date window (EXR, csvdata)
  * ecb_dataflows  — GET /dataflow/ECB: the dataflow catalogue (106 flows on 2026-12-17)
  * ecb_dataflow   — GET /dataflow/ECB/{flow}/latest?references=children: one flow's dimensions
                     (with the codelist each draws on); --codes DIM[,DIM] fetches the codes
  * ecb_data       — GET /data/{flow}/{key}?format=csvdata: observations of any flow, as rows

E50 additions (0.3.116), each measured first-hand 2026-12-17 (tmp/probe-centralbanks-03116/):
  * THE ACCEPT LAW, STRUCTURE SIDE: the catalogue, the structures and the codelists are served
    as SDMX-ML 2.1 XML and ONLY as XML — format=sdmx-json is ignored (it answers XML anyway) and
    application/vnd.sdmx.structure+json answers 406 "Acceptable representations: [application/xml,
    application/vnd.sdmx.structure+xml;version=2.1]". The faces parse the XML with the standard
    library. On the data side the same API accepts application/json (SDMX-JSON 1.0.0-wd) and
    text/csv; csvdata is the lane here (see the channel decision below).
  * Errors are RFC 7807 problem+json: an unknown flow, a key that matches no series and an
    unknown codelist answer 404 ("No results found." / "No Series was returned for the query");
    a malformed period answers 400 naming the accepted SDMX 2.1 period formats.
  * THE FLOW-ONLY WALL: /data/{flow} with no key is legal but unbounded — EXR with
    lastNObservations=1 ran 121 s and timed out, while the 3-dimension EST flow with a recent
    startPeriod answered 352 lines in 9 s. Nothing tells a cheap flow from an expensive one in
    advance, so ecb_data requires --key (a segment may be * or empty = every value:
    D..EUR.SP00.A answers every daily currency in 32 KB).
  * THE EMPTY-200 LAW: a csvdata query that matches nothing answers HTTP 200 with a ZERO-byte
    body — no header, no row. The generic face reports it as an honest empty result.
  * THE DESCENDANTS LAW: ?references=descendants pulls every codelist of a flow — 514 KB for RIR
    but 22-23 MB and 105,000+ codes for EST, YC and CISS. The structure face asks for children
    only (EXR: 27 KB) and fetches codelists one at a time (CL_CURRENCY: 369 codes, 69 KB).
  * No /service/schema route exists on this host ("No static resource service/schema/…").
  * The catalogue XML: 106 Dataflow elements under Structures/Dataflows, each with com:Name
    xml:lang="en", agencyID, version, isFinal and a str:Structure/Ref to its DataStructure.
  * Licence (first-hand 2026-12-17, the ECB Disclaimer & copyright page
    https://www.ecb.europa.eu/services/disclaimer/html/index.en.html), verbatim: "Subject to the
    exception below, users of this website may make free use of the information obtained directly
    from it subject to the following conditions:" "When such information is distributed or
    reproduced, it must appear accurately and the ECB must be cited as the source." "Where the
    information is incorporated in documents that are sold (regardless of the medium), the
    natural or legal person publishing the information must inform buyers, both before they pay
    any subscription or fee and each time they access the information taken from this website,
    that the information may be obtained free of charge through this website." "If the
    information is modified by the user (e.g. by seasonal adjustment of statistical data or
    calculation of growth rates) this must be stated explicitly." The exception covers
    named-author documents (Working Papers, Occasional Papers), not statistics. A permission
    with conditions, not a CC licence.

Channel decision (this is the important part):
  * The data-api SDMX endpoint with `format=csvdata` answers text/csv — it survives the
    JSON-only transport untouched (verified 2026-11-02: HTTP 200, text/csv, 4,900 B for
    USD 2026-10-01..2026-11-02, header KEY,FREQ,CURRENCY,…,TIME_PERIOD,OBS_VALUE,…).
    BUT the SDMX endpoint negotiates on the Accept header FIRST and ignores `format=csvdata`
    when the client asks for JSON: with the transport's default `Accept: application/json` it
    answers 200 with an SDMX-JSON envelope (6,119 B, "header"/"dataSets") — a 2xx that looks
    healthy and is not the csvdata contract. So the op sends `Accept: text/csv` explicitly
    (the ca_sema XML-accept idiom); with that header the `format=csvdata` parameter is not
    even needed, but it is kept as the fallback for a client that drops the header.
  * The historical eurofxref-hist.zip is a ZIP (binary -> destroyed by the JSON-only
    transport, the 0.3.22 binary-wall ruling) and its eurofxref-hist.csv sibling is a STALE
    snapshot (2,801 rows ending 2010-02-14; the daily csv stops at 2017-07-14) — neither is
    used here; the live SDMX endpoint is the only current series.
  * The eurofxref-hist.xml is an SDMX Envelope (gesmes namespace + ecb vocabulary Cube with
    time=/currency=/rate= attributes), not the simple <eurofxref><dailyrates> shape — a
    different parser would be needed; the csvdata form avoids that entirely.

Series semantics: EXR.D.{CCY}.EUR.SP00.A = the daily euro reference rate, quoted as
units of {CCY} per 1 EUR (USD 1.1298 means 1 EUR = 1.1298 USD). The rate + its date travel
with every row (the amount-normalisation rule: the rate source and date are never dropped).
Rate: no official limit published -> polite tier 0.5 rps / burst 2. TTL: 12h (the ECB
publishes once a working day, ~16:15 CET).
"""
import csv
import io
import re
import xml.etree.ElementTree as ET
from datetime import date as _date

from ..errors import SdkError

provider = {
    "id": "ecb",
    "baseUrl": "https://data-api.ecb.europa.eu/service/data",
    "rate": {"rps": 0.5, "burst": 2},
    "ops": {
        "fx_rates": {"path": "/EXR/D.{currency}.EUR.SP00.A", "accept": "text", "notFound": [404]},
        # 0.3.116 E50 — absolute-path ops (transport extension 10): the structure lanes live
        # under /service/dataflow and /service/codelist, beside this provider's /service/data base
        "dataflows": {"path": "https://data-api.ecb.europa.eu/service/dataflow/ECB", "accept": "text",
                      "headers": {"Accept": "application/xml"}, "timeout": 60.0},
        "dataflow": {"path": "https://data-api.ecb.europa.eu/service/dataflow/ECB/{flow}/latest?references=children",
                     "accept": "text", "headers": {"Accept": "application/xml"}, "notFound": [404],
                     "timeout": 60.0},
        "codelist": {"path": "https://data-api.ecb.europa.eu/service/codelist/ECB/{codelist}", "accept": "text",
                     "headers": {"Accept": "application/xml"}, "notFound": [404], "timeout": 60.0},
        "data": {"path": "/{flow}/{key}", "accept": "text", "headers": {"Accept": "text/csv"},
                 "notFound": [404], "timeout": 180.0},
    },
    "ttl": {"fx_rates": 12 * 3600, "dataflows": 24 * 3600, "dataflow": 24 * 3600,
            "codelist": 7 * 86400, "data": 3600},
}

_CURRENCY_RE = set("ABCDEFGHIJKLMNOPQRSTUVWXYZ")

# The SDMX content negotiation answers the Accept header first (see the module docstring):
# application/json -> an SDMX-JSON envelope that is NOT the csvdata contract. Ask for CSV.
_CSV_ACCEPT = {"Accept": "text/csv"}


def _norm_currency(cur):
    """The upstream key part is a 3-letter currency code (USD, JPY, GBP …)."""
    c = str(cur or "").strip().upper()
    if len(c) != 3 or any(ch not in _CURRENCY_RE for ch in c):
        raise SdkError("usage_error", provider="ecb",
                       detail="ecb_fx_rates requires --currency as a 3-letter ISO 4217 code "
                              "(e.g. USD, JPY, GBP) — the upstream series key is EXR.D.{CCY}.EUR.SP00.A")
    return c


def _parse_csv(text):
    lines = [ln for ln in (text or "").splitlines() if ln.strip()]
    if not lines:
        raise SdkError("upstream_unavailable", provider="ecb", detail="The ECB CSV answer was empty")
    head = lines[0].split(",")
    if "TIME_PERIOD" not in head or "OBS_VALUE" not in head:
        # not a csvdata answer (an error page, an SDMX XML answer, a redirect notice)
        raise SdkError("upstream_unavailable", provider="ecb",
                       detail=f"The ECB answer is not a csvdata table (head {lines[0][:120]!r})")
    rows = []
    for rec in csv.DictReader(io.StringIO("\n".join(lines))):
        rows.append(rec)
    return rows


def fx_rates_raw(currency, *, start=None, end=None, cache=None, no_cache=False):
    """-> {total, count, rows, params, _meta}; /EXR/D.{currency}.EUR.SP00.A?format=csvdata
    currency = the 3-letter ISO 4217 code; start / end = the upstream startPeriod / endPeriod
    (one of them is required — a bounded window; the full history is ~8,000 rows);
    the value is units of {currency} per 1 EUR and the date travels with every row."""
    from ..transport import call_provider

    cur = _norm_currency(currency)
    s = str(start).strip() if start else None
    e = str(end).strip() if end else None
    if not (s or e):
        raise SdkError("usage_error", provider="ecb",
                       detail="ecb_fx_rates requires --start and/or --end (the upstream "
                              "startPeriod/endPeriod window; the full history is ~8,000 rows)")
    params = {"currency": cur, "format": "csvdata"}
    if s:
        params["startPeriod"] = s
    if e:
        params["endPeriod"] = e
    r = call_provider(provider, "fx_rates", params, cache=cache, no_cache=no_cache,
                      extra_headers=_CSV_ACCEPT)
    recs = _parse_csv(r["data"])
    rows = []
    for rec in recs:
        try:
            rate = float(rec.get("OBS_VALUE"))
        except (TypeError, ValueError):
            rate = None
        rows.append({
            "currency": rec.get("CURRENCY") or cur,
            "base_currency": rec.get("CURRENCY_DENOM") or "EUR",
            "rate_type": rec.get("EXR_TYPE"),
            "variation": rec.get("EXR_SUFFIX"),
            "date": rec.get("TIME_PERIOD"),
            "rate": rate,
            "status": rec.get("OBS_STATUS") or None,
            "title": rec.get("TITLE") or None,
        })
    rows.sort(key=lambda x: (x.get("date") or ""))
    return {"total": len(rows), "count": len(rows), "rows": rows,
            "unit": f"{cur} per 1 EUR (ECB reference rate)",
            "params": {"currency": cur, "start": s, "end": e}, "_meta": r}


# ----------------------------------------------------------------------------------------------
# 0.3.116 E50 — the Data API beyond the reference rates. SDMX-ML 2.1 namespaces as the host uses
# them (the v2_1 resource URIs — a guessed "schemas/structure" namespace finds nothing).
_MES = "http://www.sdmx.org/resources/sdmxml/schemas/v2_1/message"
_STR = "http://www.sdmx.org/resources/sdmxml/schemas/v2_1/structure"
_COM = "http://www.sdmx.org/resources/sdmxml/schemas/v2_1/common"
_NS = {"mes": _MES, "str": _STR, "com": _COM}
_XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"
_FLOW_RE = re.compile(r"[A-Z0-9_]{1,16}")
_KEY_RE = re.compile(r"[A-Za-z0-9_+*.\-]{0,120}")


def _usage(detail):
    return SdkError("usage_error", provider="ecb", detail=detail)


def _xml(r, what):
    text = r["data"]
    try:
        return ET.fromstring(text if isinstance(text, str) else text.decode("utf-8", "replace"))
    except ET.ParseError:
        raise SdkError("upstream_unavailable", provider="ecb",
                       detail=f"The ECB {what} answer is not SDMX-ML XML (head "
                              f"{str(text)[:110]!r}; the structure lanes answer XML only)")


def _en(el):
    for n in el.findall("com:Name", _NS):
        if n.get(_XML_LANG) == "en":
            return " ".join("".join(n.itertext()).split())
    return None


def _flow_id(flow):
    f = str(flow or "").strip()
    if not _FLOW_RE.fullmatch(f):
        raise _usage(f"--flow requires a dataflow id as the catalogue spells it (e.g. EXR, EST, BSI); "
                     f"list them with ecb_dataflows; got {flow!r}")
    return f


def _int(v, flag, lo, hi):
    try:
        n = int(v)
    except (TypeError, ValueError):
        raise _usage(f"{flag} must be an integer, got {v!r}")
    if not lo <= n <= hi:
        raise _usage(f"{flag} must be {lo}-{hi}, got {n}")
    return n


def _period(value, flag):
    v = str(value).strip() if value else None
    if not v:
        return None
    if not re.fullmatch(r"\d{4}(-[0-9]{2}(-[0-9]{2})?|-Q[1-4]|-W[0-9]{2}|-S[1-2])?", v):
        raise _usage(f"{flag} must be an SDMX 2.1 period — yyyy, yyyy-MM, yyyy-MM-dd, yyyy-Qn; got "
                     f"{value!r} (the API answers 400 'Please use a valid SDMX 2.1 period format')")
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


def dataflows_raw(cache=None, no_cache=False):
    """the catalogue: every dataflow with its name and the DataStructure it uses (XML, parsed)"""
    from ..transport import call_provider

    r = call_provider(provider, "dataflows", {}, cache=cache, no_cache=no_cache)
    root = _xml(r, "dataflow")
    rows = []
    for f in root.findall(".//mes:Structures/str:Dataflows/str:Dataflow", _NS):
        ref = f.find(".//str:Structure/Ref", _NS)
        rows.append({"id": f.get("id"), "agency": f.get("agencyID"), "version": f.get("version"),
                     "is_final": f.get("isFinal") == "true", "name": _en(f),
                     "dsd": ref.get("id") if ref is not None else None})
    if not rows:
        raise SdkError("upstream_unavailable", provider="ecb",
                       detail="The ECB catalogue XML carries no Dataflow elements")
    return {"rows": rows, "count": len(rows), "params": {}, "_meta": r}


def dataflow_raw(flow, codes=None, values_limit=100, cache=None, no_cache=False):
    """one flow's structure: dimensions in key order with the codelist each draws on, the time
    dimension, the attributes; --codes fetches the named dimensions' codes one codelist at a time"""
    from ..transport import call_provider

    f = _flow_id(flow)
    vl = _int(values_limit, "--values-limit", 1, 5000)
    wanted = []
    for c in codes or []:
        for part in str(c).split(","):
            part = part.strip()
            if part:
                if not re.fullmatch(r"[A-Za-z0-9_]{1,32}", part):
                    raise _usage(f"--codes takes dimension ids (e.g. FREQ,CURRENCY); got {part!r}")
                wanted.append(part)
    r = call_provider(provider, "dataflow", {"flow": f}, cache=cache, no_cache=no_cache)
    root = _xml(r, "dataflow structure")
    flows = root.findall(".//mes:Structures/str:Dataflows/str:Dataflow", _NS)
    if not flows:
        raise SdkError("upstream_not_found", provider="ecb", status=404,
                       detail=f"The ECB Data API has no dataflow {f!r} (404 'No results found.'); "
                              f"list the flows with ecb_dataflows")
    fl = flows[0]
    dsd = root.find(".//mes:Structures/str:DataStructures/str:DataStructure", _NS)
    dims = []
    for d in (dsd.findall(".//str:DataStructureComponents/str:DimensionList/str:Dimension", _NS)
              if dsd is not None else []):
        ref = d.find(".//str:Enumeration/Ref", _NS)
        dims.append({"id": d.get("id"), "position": int(d.get("position") or 0), "name": _en(d),
                     "codelist": ref.get("id") if ref is not None else None,
                     "codelist_version": ref.get("version") if ref is not None else None,
                     "value_count": None, "values": [], "values_truncated": False})
    by_id = {d["id"]: d for d in dims}
    for w in wanted:
        if w not in by_id:
            raise _usage(f"--codes {w!r} is not a dimension of {f} — its dimensions are {', '.join(by_id)}")
    fetched = []
    for d in dims:
        if d["id"] in wanted and d["codelist"]:
            rc = call_provider(provider, "codelist", {"codelist": d["codelist"]}, cache=cache,
                               no_cache=no_cache)
            croot = _xml(rc, "codelist")
            allc = [{"code": c.get("id"), "label": _en(c)}
                    for c in croot.findall(".//str:Codelist/str:Code", _NS)]
            d["value_count"] = len(allc)
            d["values"] = allc[:vl]
            d["values_truncated"] = len(allc) > vl
            fetched.append(d["id"])
    td = dsd.find(".//str:DataStructureComponents/str:DimensionList/str:TimeDimension", _NS) if dsd is not None else None
    pm = dsd.find(".//str:DataStructureComponents/str:MeasureList/str:PrimaryMeasure", _NS) if dsd is not None else None
    res = {"id": f, "name": _en(fl), "version": fl.get("version"), "is_final": fl.get("isFinal") == "true",
           "dsd": {"id": dsd.get("id"), "version": dsd.get("version")} if dsd is not None else None,
           "dimensions": dims, "key_order": ".".join(str(d["id"]) for d in dims),
           "time_dimension": td.get("id") if td is not None else None,
           "measure": pm.get("id") if pm is not None else None,
           "attributes": [a.get("id") for a in (dsd.findall(".//str:DataStructureComponents/str:AttributeList/str:Attribute", _NS)
                                                 if dsd is not None else [])]}
    return {"structure": res, "values_limit": vl, "codes_fetched": fetched,
            "params": {"flow": f, "references": "children"}, "_meta": r}


def _csv_rows(text, flow):
    """csvdata with quoted fields (a TITLE may hold commas); THE EMPTY-200 LAW: zero bytes = no match"""
    if not (text or "").strip():
        return [], []
    lines = [ln for ln in text.splitlines() if ln.strip()]
    head = next(csv.reader([lines[0]]))
    if "TIME_PERIOD" not in head or "OBS_VALUE" not in head:
        raise SdkError("upstream_unavailable", provider="ecb",
                       detail=f"The ECB answer for {flow} is not a csvdata table (head {lines[0][:120]!r})")
    return list(csv.DictReader(io.StringIO("\n".join(lines)))), head


def data_raw(flow, key, start=None, end=None, first_n=None, last_n=None, limit=500, offset=0,
             cache=None, no_cache=False):
    """observations of any flow. THE FLOW-ONLY WALL: --key is required (a segment may be * or
    empty = every value); the count is the whole answer and --limit / --offset a local slice."""
    from ..transport import call_provider

    f = _flow_id(flow)
    k = str(key or "").strip()
    if not k or k == "*":
        raise _usage("ecb_data requires --key (dot-separated dimension codes in the order the "
                     "structure face lists, a segment * or empty = every value — e.g. "
                     "B.EU000A2QQF08.CI or D..EUR.SP00.A): /data/{flow} without a key is legal "
                     "upstream but unbounded — EXR with lastNObservations=1 ran 121 s and timed "
                     "out (2026-12-17)")
    for seg in k.split("."):
        if not _KEY_RE.fullmatch(seg):
            raise _usage(f"--key takes dot-separated dimension codes; got {key!r}")
    params = {"flow": f, "key": k, "format": "csvdata"}
    sp, ep = _period(start, "--start"), _period(end, "--end")
    if sp:
        params["startPeriod"] = sp
    if ep:
        params["endPeriod"] = ep
    if first_n is not None:
        params["firstNObservations"] = _int(first_n, "--first-n", 1, 1000000)
    if last_n is not None:
        params["lastNObservations"] = _int(last_n, "--last-n", 1, 1000000)
    lim, off = _int(limit, "--limit", 1, 20000), _int(offset, "--offset", 0, 10_000_000)
    r = call_provider(provider, "data", params, cache=cache, no_cache=no_cache)
    recs, head = _csv_rows(r["data"], f)
    rows = [dict(x) for x in recs]
    total = len(rows)
    rows = rows[off:off + lim]
    return {"flow": f, "key": k, "rows": rows, "count": total, "rows_returned": len(rows),
            "columns": head, "offset": off, "limit": lim,
            "params": {kk: vv for kk, vv in params.items()}, "_meta": r}

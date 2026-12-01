"""tw_twse — TWSE exchange rwd/zh data faces via www.twse.com.tw
(0.3.81 batch E24; the TW dual-exchange vertical, source #1 — the SDK's 38th
jurisdiction).

2026-11-30 probed laws (tmp/probe-e24/probe_twse_mops.py):

  - THE SKI-LESS CERT LAW: *.twse.com.tw certificates lack the Subject Key
    Identifier extension — Python's OpenSSL rejects them outright
    (CERTIFICATE_VERIFY_FAILED), and while curl-on-schannel passes a plain
    GET the MOPS POST handshake dies (schannel exit 35). The provider
    declares ssl='relaxed' (transport extension 12): the unverified context
    rides the urllib channel for these hard-coded hosts, and nothing else.
  - THE ALLBUT0999 LAW: MI_QFIIS ignores selectType=ALL (stat OK, ZERO
    rows — a decoy, not an error); ALLBUT0999 is the universe. The TWO
    EXCHANGES DEFAULT OPPOSITE (TPEx peQryDate is the mirror: omitting
    cate returns everything).
  - THE DUAL-SHAPE DRIFT LAW: the rwd/zh envelope has moved — older faces
    nest rows under tables[].data, but MI_QFIIS now answers a TOP-LEVEL
    data/fields/total object (suspendListing always did). Both shapes are
    accepted; rows are rows.
  - THE SAME-DAY WINDOW LAW: faces without an explicit --date serve the
    current trading day, which is EMPTY until ~14:00 Taipei time (stat OK,
    zero rows — an honest empty, not a failure). Pass --date for a
    guaranteed session.
  - robots.txt allows the rwd/zh tree (only /epaper/ and /FTSE/ are
    banned — never touched); the MOPS host serves no robots at all (404).
  - 民國 dates throughout ('115/11/27', 出表日期 '1151129') — carried
    verbatim, never converted; numeric cells arrive as strings
    ('2,596,640,000' with thousands separators) — carried verbatim.

Scale on probe day: universe 1,375 rows x 12 cols (drifts daily);
delisted 266 rows 2001-2026 (民國 90/01/20 earliest).

Politeness 1 rps; TTLs: universe 4h, delisted 7d.
"""
from ..errors import SdkError

provider = {
    "id": "tw-twse",
    "baseUrl": "https://www.twse.com.tw",
    "ssl": "relaxed",  # THE SKI-LESS CERT LAW (transport extension 12)
    "rate": {"rps": 1.0, "burst": 1},
    "ops": {
        "qfiis": {"path": "/rwd/zh/fund/MI_QFIIS", "timeout": 120.0},
        "suspend": {"path": "/rwd/zh/company/suspendListing", "timeout": 120.0},
    },
    "ttl": {"qfiis": 14400, "suspend": 604800},
}


def _call(op, params, ttl, cache=None, no_cache=False):
    from ..transport import call_provider
    p = dict(provider)
    p["ttl"] = {op: ttl}
    return call_provider(p, op, params, cache=cache, no_cache=no_cache)


def _meta(r):
    return {"from_cache": r["from_cache"], "fetched_at": r["fetched_at"]}


def _envelope_rows(doc):
    """THE DUAL-SHAPE DRIFT LAW: tables[].data (older shape) or top-level
    data (current shape) — both accepted; fields likewise."""
    if not isinstance(doc, dict):
        return [], []
    rows, fields = [], []
    for t in (doc.get("tables") or []):
        rows += t.get("data") or []
        if t.get("fields") and not fields:
            fields = t["fields"]
    if not rows and isinstance(doc.get("data"), list):
        rows = doc["data"]
    if not fields and isinstance(doc.get("fields"), list):
        fields = doc["fields"]
    return rows, fields


def _int_arg(v, name, lo, hi):
    try:
        n = int(v)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="tw-twse",
                       detail=f"{name} must be an integer, got {v!r}")
    if not lo <= n <= hi:
        raise SdkError("usage_error", provider="tw-twse",
                       detail=f"{name} must be {lo}..{hi}, got {n}")
    return n


def listed_universe(*, date=None, offset=0, limit=100, cache=None, no_cache=False):
    """→ {rows, total, offset, limit, stat, title, columns, _meta}; the TWSE
    listed-universe + foreign-ownership face — MI_QFIIS answers the whole
    listed board (1,375 rows x 12 cols on probe day; drifts daily) with
    ISIN, issued shares, and the foreign/mainland-investor holding stock
    and ratio columns in one shot. Rows are positional lists mapped over
    the upstream Chinese column names (carried verbatim — 證券代號 /
    國際證券編碼 / 發行股數 / 全體外資及陸資持股比率 ...). --date YYYYMMDD
    optional (omitted = current session — empty before ~14:00 Taipei,
    THE SAME-DAY WINDOW LAW); offset/limit slice client-side."""
    params = {"response": "json", "selectType": "ALLBUT0999"}
    if date:
        d = str(date).strip()
        if not (len(d) == 8 and d.isdigit()):
            raise SdkError("usage_error", provider="tw-twse",
                           detail="date must be YYYYMMDD, got {!r}".format(date))
        params["date"] = d
    r = _call("qfiis", params, 14400, cache=cache, no_cache=no_cache)
    doc = r["data"]
    rows, fields = _envelope_rows(doc)
    off = _int_arg(offset, "offset", 0, 10_000_000)
    lim = _int_arg(limit, "limit", 1, 10_000)
    dicts = [dict(zip(fields, x)) for x in rows] if fields else [list(x) for x in rows]
    return {"rows": dicts[off:off + lim], "total": len(dicts),
            "offset": off, "limit": lim,
            "stat": doc.get("stat") if isinstance(doc, dict) else None,
            "title": doc.get("title") if isinstance(doc, dict) else None,
            "columns": fields, "params": {"date": params.get("date")},
            "_meta": _meta(r)}


def delisted(*, start=None, end=None, offset=0, limit=100, cache=None, no_cache=False):
    """→ {rows, total, offset, limit, columns, _meta}; the TWSE
    terminated-listing register — the full 2001-2026 delisting history in
    one shot (266 rows on probe day; 民國 dates '115/11/18' carried
    verbatim; newest first). Top-level data/fields shape. --start/--end
    YYYYMMDD window (defaults: 20010101 .. today)."""
    params = {"startDate": str(start).strip() if start else "20010101",
              "endDate": str(end).strip() if end else "20261231"}
    for k in ("startDate", "endDate"):
        if not (len(params[k]) == 8 and params[k].isdigit()):
            raise SdkError("usage_error", provider="tw-twse",
                           detail=f"{k} must be YYYYMMDD")
    r = _call("suspend", params, 604800, cache=cache, no_cache=no_cache)
    doc = r["data"]
    rows, fields = _envelope_rows(doc)
    off = _int_arg(offset, "offset", 0, 10_000_000)
    lim = _int_arg(limit, "limit", 1, 10_000)
    dicts = [dict(zip(fields, x)) for x in rows] if fields else [list(x) for x in rows]
    return {"rows": dicts[off:off + lim], "total": len(dicts),
            "offset": off, "limit": lim, "columns": fields,
            "params": {k: params[k] for k in ("startDate", "endDate")},
            "_meta": _meta(r)}

"""hk_sfc — SFC (Hong Kong) aggregated reportable short positions
(0.3.80 batch E23; the short-selling/holdings vertical, source #8).

2026-11-27 probed laws (tmp/probe-e23/probe_fi_hk.py, live):

  - THE ROBOTS-PATH LAW: robots bans /dod/, /sfcprd/, /dodWeb/,
    /publicregWeb/, /productlistWeb/ but ALLOWS /-/media/ — the report
    page and the CSV artifacts under /-/media/EN/pdf/spr/ are open. The
    page path is case-sensitive canonical; copy it verbatim.
  - THE NEWEST-FIRST LAW: the index page lists its weekly CSVs
    NEWEST-FIRST — hrefs[-1] is the OLDEST file (2012-08-31 on probe
    day); the pick is the MAX date token, never the last href.
  - THE DETERMINISTIC-URL LAW: each CSV lives at
    /-/media/EN/pdf/spr/{Y}/{M}/{D}/Short_Position_Reporting_Aggregated_
    Data_{YYYYMMDD}.csv and the ?rev= cache-buster param is OMITTABLE —
    the scraped href is split at '?' and the bare path fetched.
  - THE AGGREGATED-ONLY LAW: HK publishes the aggregated reportable
    level (per stock per day); holder-level detail is legally
    confidential — this face is the whole public surface.
  - Shape: 5 columns (Date, Stock Code, Stock Name, Number of Shares,
    Value in HK$), utf-8-sig BOM, DD/MM/YYYY dates, Stock Codes carry NO
    leading zeros ('5' not '00005') — carried verbatim as strings; 742
    weekly files = the full history back to 2012-08-31; ~tens of
    thousands of rows per file (drift; ride as totals).

Politeness 1 rps; TTL: index 1d, file 1d.
"""
import re

from ..errors import SdkError

provider = {
    "id": "hk-sfc",
    "baseUrl": "https://www.sfc.hk",
    "rate": {"rps": 1.0, "burst": 1},
    "ops": {
        # THE ROBOTS-PATH LAW: case-sensitive canonical page path
        "index": {"path": "/en/Regulatory-functions/Market/Short-position-reporting/"
                          "Aggregated-reportable-short-positions-of-specified-shares",
                  "accept": "text", "timeout": 90.0},
        # THE DETERMINISTIC-URL LAW: bare-path href rides the param
        "file": {"path": "{file_url}", "accept": "bytes", "timeout": 120.0},
    },
    "ttl": {"index": 86400, "file": 86400},
}

_HREF_RE = re.compile(r'href="([^"]*Short_Position_Reporting_Aggregated_Data_(\d{8})\.csv[^"]*)"')


def _meta(r):
    return {"from_cache": r["from_cache"], "fetched_at": r["fetched_at"]}


def _num(v):
    if v is None or v == "":
        return None
    try:
        f = float(str(v).replace(",", ""))
        return int(f) if f == int(f) else f
    except ValueError:
        return v


def _int_arg(v, name, lo, hi):
    try:
        n = int(v)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="hk-sfc",
                       detail=f"{name} must be an integer, got {v!r}")
    if not lo <= n <= hi:
        raise SdkError("usage_error", provider="hk-sfc",
                       detail=f"{name} must be {lo}..{hi}, got {n}")
    return n


def short_positions(*, date=None, offset=0, limit=100, stock_code=None,
                    cache=None, no_cache=False):
    """→ {date, rows, total, offset, limit, window, _meta}; the SFC
    aggregated reportable short positions for one weekly file — --date
    YYYYMMDD picks any file in the index (default: the NEWEST, by THE
    NEWEST-FIRST LAW the max date token, never the last href). Rows:
    {date, stock_code, stock_name, shares, value_hkd} — DD/MM/YYYY
    verbatim, Stock Codes NO leading zeros, carried verbatim as strings;
    shares/value_hkd numeric when parseable. window reports the index
    census ({files, first, last} — 742 files back to 2012-08-31 on probe
    day). THE AGGREGATED-ONLY LAW: holder-level is confidential in HK.
    --stock_code exact filter client-side; offset/limit slice after
    filtering."""
    from ..transport import call_provider
    pg = call_provider(provider, "index", {}, cache=cache, no_cache=no_cache)
    hrefs = _HREF_RE.findall(pg["data"])
    if not hrefs:
        raise SdkError("upstream_unavailable", provider="hk-sfc",
                       detail=("the index page no longer lists weekly CSVs — the "
                               "shape moved; re-probe (tmp/probe-e23/)"))
    dates = sorted({d for _, d in hrefs})
    window = {"files": len(dates), "first": dates[0], "last": dates[-1]}
    want = str(date).strip() if date else dates[-1]
    if not re.fullmatch(r"\d{8}", want):
        raise SdkError("usage_error", provider="hk-sfc",
                       detail=f"date must be YYYYMMDD, got {date!r}")
    if want not in dates:
        near = min(dates, key=lambda d: abs(int(d) - int(want)))
        raise SdkError("usage_error", provider="hk-sfc",
                       detail=f"no weekly file for {want}; nearest in index is {near} "
                              f"(window {dates[0]}..{dates[-1]}, {len(dates)} files)")
    href = next(h for h, d in hrefs if d == want).split("?")[0]   # THE DETERMINISTIC-URL LAW
    url = href if href.startswith("http") else provider["baseUrl"] + href
    r = call_provider(provider, "file", {"file_url": url}, cache=cache, no_cache=no_cache)
    text = r["data"].encode("latin-1").decode("utf-8-sig", "replace")
    lines = [l for l in text.splitlines() if l.strip()]
    if len(lines) < 2:
        raise SdkError("upstream_unavailable", provider="hk-sfc",
                       detail=f"the {want} CSV carries no rows — re-probe (tmp/probe-e23/)")
    off = _int_arg(offset, "offset", 0, 1_000_000)
    lim = _int_arg(limit, "limit", 1, 10_000)
    recs = []
    for line in lines[1:]:
        cells = [c.strip() for c in line.split(",")]
        if len(cells) < 5:
            continue
        recs.append({"date": cells[0], "stock_code": cells[1],
                     "stock_name": cells[2],
                     "shares": _num(cells[3]), "value_hkd": _num(cells[4])})
    if stock_code:
        sc = str(stock_code).strip()
        recs = [x for x in recs if x["stock_code"] == sc]
    return {"date": want, "rows": recs[off:off + lim], "total": len(recs),
            "offset": off, "limit": lim, "window": window,
            "filters": {"stock_code": stock_code or None},
            "_meta": _meta(r)}

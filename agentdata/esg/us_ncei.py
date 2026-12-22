"""us_ncei — NOAA NCEI, the climate data access services
(www.ncei.noaa.gov/access/services; keyless; the Global Historical Climatology Network's
daily-summaries dataset).

esg face (0.3.118 = batch E52; admitted from the E51 shortlist survivors, re-probed live
2026-12-21, tmp/probe-us-03118/ — robots read first, then the data lane per window):

  * `us_ncei_daily_summaries --stations USW00023174 --start-date 2026-01-01 --end-date 2026-01-05`
    — one row per station-day: DATE, STATION and the requested elements as strings
    (TMAX / TMIN / PRCP …), plus `units_applied` on the envelope.

THE ARRAY-BODY LAW: the answer is a bare JSON array — no envelope, no total. Paging is the
caller's date window; the face slices locally (limit / offset) and reports count. No row
ceiling was met: one station over ten years answers exactly 3,653 rows (226 KB, 2.3 s), three
stations over ten years 10,959 rows (679 KB, 7.9 s) — rows in station blocks, dates ascending
(measured 2026-12-21, arch/p3_ncei_10y_*.bin).

THE 200-EMPTY LAW: an unknown station answers HTTP 200 with an empty array — a legitimate answer
(ilo_stat precedent), never an error. There is NO station-lookup face: the service's search
lanes answered "400 Invalid search options" on every shape probed, so a station id must come
from the GHCN station lists published elsewhere.

THE HONEST-DATE LAW: a bad date answers HTTP 400 with a self-describing body
({"errorCode":400,"errorMessage":"Bad Request","errors":[{"field":"startDate","message":"Invalid
ISO Date Time. The correct ISO Date Time format is YYYY-MM-DD or YYYY-MM-DDTHH:MM:ss",…}]}) —
the calendar is walled locally anyway.

THE UNITS LAW: `units` is a closed set whose valid values are the full words standard / metric
("std" answers 400 "Invalid units. Valid units are standard or metric."); WITHOUT units the answer
carries the raw GHCN tenths strings right-aligned to five characters ("  178", "   80", "    1")
— stripped, and the envelope reports units_applied "raw".

THE SILENT-DATATYPE-DROP LAW: an unknown element inside dataTypes is dropped silently (TMAX,XXYY
answers with the TMAX column only) — the answer's own columns are the truth, echoed as `columns`.
Without dataTypes every element the station carries answers (AWND, PRCP, TMAX, TMIN, WDF2, WDF5,
WSF2, WSF5, WT01, WT08 on the station measured).

THE DEFAULT-IS-CSV LAW: without format=json the lane answers a quoted CSV body
(text/csv — "STATION","DATE","TMAX","TMIN" …; measured 2026-12-21, arch/p3_ncei_default_format.bin)
— the op pins format=json.

Robots (read 2026-12-18, verbatim — arch/ncei_robots.txt): `User-agent: *` then `Disallow: /data*`
and `Disallow: /orders*` (an Allow: /data/oceans/coris/library* carve-out and five CRN disallows
follow) — the /access/services lanes are NOT among the disallows. No Crawl-delay.
Rate: none published; the data lane answered in 1.3–7.9 s (three calls, 2026-12-21) and the
site's pages in up to 18 s (a slow shared front) — 0.5 rps / burst 2, concurrency 1. TTL 12 h
(daily data refreshes daily).
Licence: no key and no claim — no statement for the data service was found, read first-hand
2026-12-21: the NCEI /access/ home page carries none; /access/policies is a 404 page; the NCEI
privacy page says only "NCEI data presented using Google Maps/Google Earth are in the public
domain and made available in open standard KML/KMZ format" — scoped to those map presentations,
not a licence for this lane; the NOAA disclaimer its footer names (www.noaa.gov/disclaimer, a
CloudFront 403 to scripted clients, read through a real browser) is "Disclaimer for external Web
links" only. NCEI is a U.S. federal archive (17 USC §105) but the SDK states no publisher grant
it did not read.
"""
import datetime
import re

from ..errors import SdkError

_BASE = "https://www.ncei.noaa.gov"
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

provider = {
    "id": "us_ncei",
    "baseUrl": _BASE,
    "rate": {"rps": 0.5, "burst": 2},
    "concurrency": 1,
    "ops": {
        "daily": {"path": "/access/services/data/v1", "ttl": 12 * 3600, "timeout": 120.0},
    },
    "ttl": {},
}


def _n(v):
    if isinstance(v, str):
        s = v.strip()
        return s or None
    return v


def _date(value, what):
    s = str(value or "").strip()
    if not _DATE_RE.fullmatch(s):
        raise SdkError("usage_error", provider="us_ncei",
                       detail=f"{what} takes a calendar date as YYYY-MM-DD (the upstream answers a "
                              f"self-describing 400 on a bad ISO date), got {value!r}")
    try:
        datetime.date.fromisoformat(s)                     # 2024-13-40 is not a date either
    except ValueError:
        raise SdkError("usage_error", provider="us_ncei",
                       detail=f"{what} takes a calendar date as YYYY-MM-DD (month 1-12, a real day), "
                              f"got {value!r}")
    return s


def daily_summaries_raw(stations, start_date, end_date, *, data_types=None, units=None,
                        limit=200, offset=0, cache=None, no_cache=False):
    """-> {total, count, offset, limit, columns, units_applied, rows, params, _meta}.

    stations = one or more GHCN station ids (comma-joined upstream); the date window is required
    (both ends); data_types narrows the elements (an unknown element is dropped silently — THE
    SILENT-DATATYPE-DROP LAW); units takes standard | metric, and without it the answer carries
    the raw GHCN tenths strings (THE UNITS LAW)."""
    from ..transport import call_provider
    st_src = stations if isinstance(stations, list) else ([stations] if stations else [])
    st = [s.strip().upper() for s in st_src if s is not None and str(s).strip()]
    if not st:
        raise SdkError("usage_error", provider="us_ncei",
                       detail="--stations is required (one or more GHCN station ids, e.g. USW00023174); the "
                              "upstream answers an empty array for an unknown id — that is a legitimate answer, "
                              "not an error")
    d0, d1 = _date(start_date, "start_date"), _date(end_date, "end_date")
    if d0 > d1:
        raise SdkError("usage_error", provider="us_ncei",
                       detail=f"start_date ({d0}) is after end_date ({d1})")
    dt_src = data_types if isinstance(data_types, list) else ([data_types] if data_types else [])
    dt = [str(x).strip().upper() for x in dt_src if x is not None and str(x).strip()]
    if units is not None and str(units).strip() not in ("standard", "metric"):
        raise SdkError("usage_error", provider="us_ncei",
                       detail=f"units takes standard|metric (the full words; 'std' answers 400 Invalid units "
                              f"upstream — Valid units are standard or metric), got {units!r}")
    try:
        lim, off = int(limit), int(offset)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="us_ncei",
                       detail=f"limit must be an integer 1-500 and offset an integer >= 0, got limit={limit!r} offset={offset!r}")
    if not 1 <= lim <= 500:
        raise SdkError("usage_error", provider="us_ncei", detail=f"limit must be 1-500 (a local payload wall), got {limit!r}")
    if off < 0:
        raise SdkError("usage_error", provider="us_ncei", detail=f"offset must be >= 0, got {offset!r}")
    # THE DEFAULT-IS-CSV LAW: without format=json the lane answers a quoted CSV body — caught
    # live on the first smoke run (the probe that founded the face always carried format=json)
    params = {"dataset": "daily-summaries", "stations": ",".join(st), "startDate": d0, "endDate": d1,
              "format": "json"}
    if dt:
        params["dataTypes"] = ",".join(dt)
    if units:
        params["units"] = str(units).strip()
    r = call_provider(provider, "daily", params, cache=cache, no_cache=no_cache)
    data = r["data"]
    if not isinstance(data, list):
        raise SdkError("upstream_unavailable", provider="us_ncei",
                       detail="the NCEI answer is not the expected JSON array — re-probe before re-pinning")
    total = len(data)
    rows = []
    for x in data[off:off + lim]:
        if not isinstance(x, dict):
            continue
        row = {k.lower(): _n(v) for k, v in x.items()}
        rows.append(row)
    columns = sorted({k for x in data for k in x} - {"DATE", "STATION"})
    return {"total": total, "count": len(rows), "offset": off, "limit": lim,
            "columns": columns,
            "units_applied": (str(units).strip() if units else "raw"),
            "rows": rows,
            "params": {"stations": st, "start_date": d0, "end_date": d1,
                       "data_types": [x.lower() for x in dt] or None, "units": units or None,
                       "limit": lim, "offset": off},
            "_meta": r}

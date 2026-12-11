"""au_aemo — Australian Energy Market Operator NEM price & demand monthly files
(aemo.com.au; keyless).

economy electricity-market face (0.3.104 = batch E38; admitted from research booklet 769
energy-de-sweep, re-probed live 2026-12-09/10, tmp/probe-energy-03104/ probe6). One face: the
monthly PRICE_AND_DEMAND file per NEM region — five columns REGION / SETTLEMENTDATE /
TOTALDEMAND / RRP / PERIODTYPE, one row per settlement interval.

THE 25-YEAR-ARCHIVE LAW (measured 2026-12-10): the files run from 2000-01 (1998-01 -> 404:
the market opened 1998-12) to the rolling current month (2026-12 answers the days so far);
a future month and a wrong region answer a clean 404 WebContentNotFound page.

THE ERA-DRIFT LAW: granularity and timestamp format drift across eras — 2021-10 onward is
5-minute with "YYYY/MM/DD HH:MM:SS"; 2020-01 and earlier files are 30-minute; 2010-era files
quote the datetime field; 2000-era files carry "YYYY/MM/DD HH:MM" (no seconds). The face
keeps SETTLEMENTDATE verbatim (`settlement_date`) and derives a naive `settlement_time`
(YYYY-MM-DDTHH:MM:SS) without asserting a zone: the timestamps are NEM market time (AEST),
which the file itself does not state.

RRP is the 5-minute regional reference price ($/MWh) — the market operator's post-event
settlement statistic, not an exchange quote; TOTALDEMAND is the regional demand (MW). Values
are parsed to floats; PERIODTYPE is verbatim (TRADE).

Licence: AEMO general permission — the Copyright Permissions notice
(www.aemo.com.au/privacy-and-legal-notices/copyright-permissions, captured via Wayback
2026-11-24: the live page sits behind a Cloudflare JS challenge from this egress) states
verbatim "AEMO confirms its general permission for anyone to use AEMO Material for any
purpose, but only with accurate and appropriate attribution of the relevant AEMO Material
and AEMO as its author. You do not need to obtain specific permission to use AEMO Material
in this way." The older NEMweb archive disclaimer ("personal use only") is that
authorisation's counterpart, not a restriction on it.
Robots (2026-12-10): the `*` group lists 13 path rules (market notices, embargoed reports,
/aemo/apps/api/report) — the data path /aemo/data/ is NOT listed; the lone `Disallow: /`
belongs to a BLP_bbot-only group. No published quota -> 0.5 rps; a closed month is
immutable, the current month rolls every 5 minutes -> TTL 30 min.
"""
import csv
import io as _io
import re

from ..errors import SdkError

REGIONS = ("NSW1", "QLD1", "VIC1", "SA1", "TAS1")
COLUMNS = ("REGION", "SETTLEMENTDATE", "TOTALDEMAND", "RRP", "PERIODTYPE")
ATTRIBUTION = "Australian Energy Market Operator (AEMO) — NEM Price and Demand data"
_LIMIT_CAP = 500  # a local slice cap (a month is 8,640 five-minute rows)
_MONTH_RE = re.compile(r"^(\d{4})(0[1-9]|1[0-2])$")

provider = {
    "id": "au_aemo",
    "baseUrl": "https://www.aemo.com.au",
    "rate": {"rps": 0.5, "burst": 2},
    "ops": {
        "price_demand": {"path": "/aemo/data/nem/priceanddemand/PRICE_AND_DEMAND_{month}_{region}.csv",
                         "accept": "text", "notFound": [404], "ttl": 1800, "timeout": 120.0},
    },
    "ttl": {},
}


def _settlement_time(raw):
    """"2026/11/01 00:05:00" | "2010/01/01 00:30:00" | "2000/01/01 00:30" -> naive ISO; None when unparsable."""
    try:
        day, _, clock = str(raw).strip().partition(" ")
        y, m, d = day.split("/")
        parts = (clock.split(":") + ["00"])[:3]
        return f"{int(y):04d}-{int(m):02d}-{int(d):02d}T{int(parts[0]):02d}:{int(parts[1]):02d}:{int(parts[2]):02d}"
    except (ValueError, IndexError):
        return None


def _num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def price_demand_raw(month, region, *, limit=50, offset=0, cache=None, no_cache=False):
    """→ {month, region, columns, total, count, offset, limit_applied, licence, attribution,
    rows[], params, _meta}. One region's price & demand file for one month (YYYYMM). rows =
    {region, settlement_date (verbatim), settlement_time (naive derived ISO), totaldemand
    (MW), rrp ($/MWh), periodtype} — a 5-minute month is 8,640 rows, sliced locally."""
    from ..transport import call_provider

    ym = str(month or "").strip()
    m = _MONTH_RE.match(ym)
    if not m:
        raise SdkError("usage_error", provider="au_aemo",
                       detail=f"month must be YYYYMM (e.g. 202611; the archive starts 200001), got {month!r}")
    reg = str(region or "").strip().upper()
    if reg not in REGIONS:
        raise SdkError("usage_error", provider="au_aemo",
                       detail=f"region must be one of the five NEM regions {list(REGIONS)}, got {region!r}")
    try:
        lim, off = int(limit), int(offset)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="au_aemo",
                       detail=f"limit must be an integer 1-{_LIMIT_CAP} and offset an integer >= 0, "
                              f"got limit={limit!r} offset={offset!r}")
    if not 1 <= lim <= _LIMIT_CAP:
        raise SdkError("usage_error", provider="au_aemo",
                       detail=f"limit must be 1-{_LIMIT_CAP} (a local slice — limit/offset never ride "
                              f"the wire), got {limit!r}")
    if off < 0:
        raise SdkError("usage_error", provider="au_aemo",
                       detail=f"offset must be >= 0 (a local slice offset), got {offset!r}")

    params = {"month": ym, "region": reg}
    r = call_provider(provider, "price_demand", params, cache=cache, no_cache=no_cache)
    text = r["data"] if isinstance(r["data"], str) else ""
    reader = csv.reader(_io.StringIO(text))
    try:
        header = next(reader)
    except StopIteration:
        raise SdkError("upstream_unavailable", provider="au_aemo",
                       detail="the price & demand file answered an empty body")
    if tuple(h.strip().upper() for h in header) != COLUMNS:
        raise SdkError("upstream_unavailable", provider="au_aemo",
                       detail=f"the price & demand file changed shape (header {header} — expected "
                              f"{list(COLUMNS)}); a non-CSV body here is usually an error page")
    rows = []
    for rec in reader:
        if len(rec) < 5:
            continue
        rows.append({"region": rec[0], "settlement_date": rec[1],
                     "settlement_time": _settlement_time(rec[1]),
                     "totaldemand": _num(rec[2]), "rrp": _num(rec[3]), "periodtype": rec[4]})
    return {"month": ym, "region": reg, "columns": list(COLUMNS),
            "total": len(rows), "count": len(rows[off:off + lim]), "offset": off,
            "limit_applied": lim, "licence": "AEMO general permission (attribution)",
            "attribution": ATTRIBUTION,
            "rows": rows[off:off + lim], "params": params, "_meta": r}

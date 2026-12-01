"""tw_twse_openapi — TWSE official OpenAPI t187ap family via
openapi.twse.com.tw/v1/opendata (0.3.81 batch E24; the TW dual-exchange
vertical, source #2).

2026-11-30 probed laws (tmp/probe-e24/probe_openapi.py):

  - THE SKI-LESS CERT LAW: this host shares the twse.com.tw certificate
    family (no Subject Key Identifier) — provider declares ssl='relaxed'
    (transport extension 12), urllib channel, hard-coded host.
  - THE NO-PARAM SNAPSHOT LAW: every face is a zero-parameter snapshot of
    the LATEST period — no history parameter exists, a missed quarter is
    simply absent (harvest-side archiving obligation). 年度/季別/出表日期
    ride each row (民國: 115 = 2026).
  - THE PATH-CODE LAW: the financial-statement family is addressed by
    path codes — t187ap{06|07}_{L|X}_{basi|bd|ci|fh|ins|mim}: 06=損益
    (income) 07=資產負債 (balance); L=上市 (listed) X=公發 (public
    offering — currently an EMPTY TEMPLATE, one all-blank row: an honest
    empty 無參快照); industry basi=金融 bd=證券期貨 ci=一般 fh=金控
    ins=保險 mim=異業. THE X-ONLY-FINANCIALS LAW: the X code is real on
    the t187ap06/07 financial paths only — ap03_X answers the HTML page
    (probed 2026-11-30), so profiles expose listed/public alone.
  - THE ROW-IDENTITY LAW: t187ap06 and t187ap07 answer row-for-row
    identical counts per industry (1,053 ci both on probe day) — the
    income and balance sheets cover the same company-quarter set; use as
    a cross-check anchor, never as a pinned count (drifts each quarter).
  - THE ap29 TRAP LAW: bare /t187ap29_L answers 200 with an HTML page
    (never JSON) — only the four suffixed tables are real: A=董事酬金
    (980) B=監察人酬金 (1 row — the supervisor institution is extinct
    since the 2019 company-law reform, 聯嘉投控 the sole survivor)
    C=董事酬金加計兼任員工 (998 — the TRUE total remuneration, ~2.2x the
    A table when directors also draw employee pay) D=監察人加計 (1).
  - THE TRAILING-SPACE-KEY LAW: t187ap11_L carries a key '選任時持股 '
    WITH a trailing space — all keys are stripped before row shaping.
  - CHINESE-KEY LAW: this host answers Chinese keys natively (contrast
    the TPEx host's English outer shell); numeric cells are strings
    ('112522875.00'), empties are '' — all carried verbatim.
  - robots.txt: 404 (no declaration); the swagger crown
    (/swagger.json, 143 faces) documents the whole family.

Scale on probe day: profiles 1,098 (上市) / 301 (公發 P); financials ci
1,053+1,053; monthly revenue 1,091; director holdings 27,501 (10.4 MB);
major shareholders (>10%) 1,072; dividends 1,280; remuneration
980/1/998/1.

Politeness 1 rps; TTLs: snapshots 1d, remuneration 7d.
"""
from ..errors import SdkError

provider = {
    "id": "tw-twse-openapi",
    "baseUrl": "https://openapi.twse.com.tw",
    "ssl": "relaxed",  # THE SKI-LESS CERT LAW (transport extension 12)
    "rate": {"rps": 1.0, "burst": 1},
    "ops": {
        # THE PATH-CODE LAW: the statement/layer/industry codes ride the path
        "profiles": {"path": "/v1/opendata/t187ap03_{layer}", "timeout": 120.0},
        "financials": {"path": "/v1/opendata/t187ap{statement}_{layer}_{industry}", "timeout": 120.0},
        "revenue": {"path": "/v1/opendata/t187ap05_L", "timeout": 120.0},
        "holdings": {"path": "/v1/opendata/t187ap11_L", "timeout": 300.0},
        "shareholders": {"path": "/v1/opendata/t187ap02_L", "timeout": 120.0},
        "dividends": {"path": "/v1/opendata/t187ap45_L", "timeout": 120.0},
        "remuneration": {"path": "/v1/opendata/t187ap29_{table}_L", "timeout": 120.0},
    },
    "ttl": {"profiles": 86400, "financials": 86400, "revenue": 86400,
            "holdings": 86400, "shareholders": 86400, "dividends": 86400,
            "remuneration": 604800},
}

_LAYER = {"listed": "L", "public": "P"}  # THE X-ONLY-FINANCIALS LAW: ap03_X answers HTML (probed 2026-11-30) — X is real on t187ap06/07 only
_STATEMENT = {"income": "06", "balance": "07"}
_INDUSTRY = ("basi", "bd", "ci", "fh", "ins", "mim")
_TABLE = {"director": "A", "supervisor": "B",
          "director_combined": "C", "supervisor_combined": "D"}


def _meta(r):
    return {"from_cache": r["from_cache"], "fetched_at": r["fetched_at"]}


def _rows(r):
    doc = r["data"]
    if not isinstance(doc, list):
        raise SdkError("upstream_unavailable", provider="tw-twse-openapi",
                       detail="expected a row list — re-probe (tmp/probe-e24/)")
    return [{k.strip(): v for k, v in x.items()} for x in doc]  # THE TRAILING-SPACE-KEY LAW


def _int_arg(v, name, lo, hi):
    try:
        n = int(v)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="tw-twse-openapi",
                       detail=f"{name} must be an integer, got {v!r}")
    if not lo <= n <= hi:
        raise SdkError("usage_error", provider="tw-twse-openapi",
                       detail=f"{name} must be {lo}..{hi}, got {n}")
    return n


def _choice(v, name, table):
    if v not in table:
        raise SdkError("usage_error", provider="tw-twse-openapi",
                       detail=f"{name} must be one of {sorted(table)}, got {v!r}")
    return v


def _slice(recs, offset, limit):
    off = _int_arg(offset, "offset", 0, 10_000_000)
    lim = _int_arg(limit, "limit", 1, 10_000)
    total = len(recs)
    return recs[off:off + lim], off, lim, total


def _filter_company(recs, company):
    if not company:
        return recs
    cl = str(company).lower()
    return [y for y in recs
            if cl in str(y.get("公司名稱", "")).lower()
            or cl in str(y.get("公司簡稱", "")).lower()
            or str(company) in str(y.get("公司代號", ""))]


def company_profiles(*, layer="listed", offset=0, limit=100, cache=None, no_cache=False):
    """→ {layer, rows, total, offset, limit, _meta}; TWSE company profile
    register — t187ap03 (1,098 listed / 301 public-offering rows on probe
    day) with the 8-digit 營利事業統一編號 tax id, chairman, general
    manager, spokesperson, address, industry code: the identity spine the
    FIA tax register joins on. Chinese keys verbatim."""
    layer = _choice(layer, "layer", _LAYER)
    r = _call("profiles", {"layer": _LAYER[layer]}, 86400, cache=cache, no_cache=no_cache)
    recs = _rows(r)
    recs, off, lim, total = _slice(recs, offset, limit)
    return {"layer": layer, "rows": recs, "total": total,
            "offset": off, "limit": lim, "_meta": _meta(r)}


def financials(*, statement="income", layer="listed", industry="ci",
               offset=0, limit=100, cache=None, no_cache=False):
    """→ {statement, layer, industry, rows, total, offset, limit, _meta};
    TWSE quarterly financial statements — t187ap06 (income) / t187ap07
    (balance) per industry (basi/bd/ci/fh/ins/mim), layer L=listed /
    X=public-offering (currently an honest EMPTY TEMPLATE — one all-blank
    row). Latest-quarter snapshot only (THE NO-PARAM SNAPSHOT LAW);
    full Chinese statement line-items verbatim ('營業收入' ...); the 06/07
    ROW-IDENTITY LAW cross-checks the pair."""
    statement = _choice(statement, "statement", _STATEMENT)
    layer = _choice(layer, "layer", {"listed": "L", "public": "X"})
    industry = _choice(industry, "industry", dict.fromkeys(_INDUSTRY))
    r = _call("financials", {"statement": _STATEMENT[statement],
                             "layer": {"listed": "L", "public": "X"}[layer],
                             "industry": industry}, 86400, cache=cache, no_cache=no_cache)
    recs = _rows(r)
    recs, off, lim, total = _slice(recs, offset, limit)
    return {"statement": statement, "layer": layer, "industry": industry,
            "rows": recs, "total": total, "offset": off, "limit": lim,
            "_meta": _meta(r)}


def monthly_revenue(*, company=None, offset=0, limit=100, cache=None, no_cache=False):
    """→ {rows, total, offset, limit, _meta}; TWSE monthly revenue
    disclosures — t187ap05 (1,091 rows on probe day): 當月/上月/去年同月
    revenue with MoM and YoY percent, latest month snapshot (資料年月 民國
    '11510'). --company substring/代號 filter client-side."""
    r = _call("revenue", {}, 86400, cache=cache, no_cache=no_cache)
    recs = _filter_company(_rows(r), company)
    recs, off, lim, total = _slice(recs, offset, limit)
    return {"rows": recs, "total": total, "offset": off, "limit": lim,
            "filters": {"company": company or None}, "_meta": _meta(r)}


def director_holdings(*, company=None, offset=0, limit=100, cache=None, no_cache=False):
    """→ {rows, total, offset, limit, _meta}; TWSE director/supervisor
    shareholdings — t187ap11_L (27,501 rows, 10.4 MB on probe day):
    公司×職稱×姓名×選任時持股×目前持股×設質股數/比例 (the insider
    pledge column) — the statutory public disclosure of positional
    holdings (individual names are register facts, carried verbatim).
    Monthly snapshot (資料年月 '11510'). --company filter client-side;
    offset/limit slice after filtering."""
    r = _call("holdings", {}, 86400, cache=cache, no_cache=no_cache)
    recs = _filter_company(_rows(r), company)
    recs, off, lim, total = _slice(recs, offset, limit)
    return {"rows": recs, "total": total, "offset": off, "limit": lim,
            "filters": {"company": company or None}, "_meta": _meta(r)}


def major_shareholders(*, company=None, offset=0, limit=100, cache=None, no_cache=False):
    """→ {rows, total, offset, limit, _meta}; TWSE >10% major
    shareholders — t187ap02 (1,072 rows on probe day): a NAME-list
    register (no share counts upstream) of every holder above ten
    percent, per company. --company filter client-side."""
    r = _call("shareholders", {}, 86400, cache=cache, no_cache=no_cache)
    recs = _filter_company(_rows(r), company)
    recs, off, lim, total = _slice(recs, offset, limit)
    return {"rows": recs, "total": total, "offset": off, "limit": lim,
            "filters": {"company": company or None}, "_meta": _meta(r)}


def dividends(*, company=None, offset=0, limit=100, cache=None, no_cache=False):
    """→ {rows, total, offset, limit, _meta}; TWSE dividend register —
    t187ap45 (1,280 rows on probe day): 股利年度/期別/董事會與股東會
    dates, per-distribution cash/stock lines with 決議（擬議）進度
    status. --company filter client-side."""
    r = _call("dividends", {}, 86400, cache=cache, no_cache=no_cache)
    recs = _filter_company(_rows(r), company)
    recs, off, lim, total = _slice(recs, offset, limit)
    return {"rows": recs, "total": total, "offset": off, "limit": lim,
            "filters": {"company": company or None}, "_meta": _meta(r)}


def remuneration(*, table="director_combined", offset=0, limit=100, cache=None, no_cache=False):
    """→ {table, rows, total, offset, limit, _meta}; TWSE remuneration
    tables — t187ap29 A/B/C/D (THE ap29 TRAP LAW: the bare unsuffixed
    path answers HTML, never JSON). director=980 supervisor=1 (the
    institution is extinct — 聯嘉投控 the sole transition survivor)
    director_combined=998 THE TRUE TOTAL (director pay plus the same
    persons' employee pay — ~2.2x on companies that dual-hat)
    supervisor_combined=1. Company-level aggregates, no individual
    names. Annual snapshot."""
    table = _choice(table, "table", _TABLE)
    r = _call("remuneration", {"table": _TABLE[table]}, 604800, cache=cache, no_cache=no_cache)
    recs = _rows(r)
    recs, off, lim, total = _slice(recs, offset, limit)
    return {"table": table, "rows": recs, "total": total,
            "offset": off, "limit": lim, "_meta": _meta(r)}


def _call(op, params, ttl, cache=None, no_cache=False):
    from ..transport import call_provider
    p = dict(provider)
    p["ttl"] = {op: ttl}
    return call_provider(p, op, params, cache=cache, no_cache=no_cache)

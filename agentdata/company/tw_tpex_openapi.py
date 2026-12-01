"""tw_tpex_openapi — TPEx (GreTai) official OpenAPI mopsfin_/tpex_ family
via www.tpex.org.tw/openapi/v1 (0.3.81 batch E24; the TW dual-exchange
vertical, source #3).

2026-11-30 probed laws (tmp/probe-e24/probe_openapi.py):

  - THE ENGLISH-SHELL LAW: this host wraps the same t187ap registers in
    an English outer shell (Date / SecuritiesCompanyCode / CompanyName /
    Year / Season) while the financial line-items stay Chinese
    ('營業收入') — and THE KEY-STYLE SOFTENING LAW: the shell drifts per
    face (ap06_O_ci answers Year/Season, ap07_O_ci answers 年度/季別 for
    the same cells) — every face was probed individually, keys carried
    verbatim, never assumed.
  - THE TWO-EXCHANGES OPPOSITE-DEFAULT LAW (mirror): on TPEx omitting a
    category filter returns EVERYTHING where TWSE needs ALLBUT0999 —
    relevant when walking the www faces; the openapi faces here are
    parameter-free snapshots anyway.
  - THE NO-PARAM SNAPSHOT LAW: zero-parameter latest-period snapshots;
    資料年月 '11510' / 出表日期 '1151129' ride the rows (民國).
  - THE MARKET-CODE LAW: _O = 上櫃 (OTC quoted), _R = 興櫃 (emerging
    board), _U = 興櫃 financials; the _X 公發 layer lives on the TWSE
    host only (a bare _X path here answers the 404 HTML page, never
    JSON).
  - tpex_3insti_qfii is the FULL foreign-ownership ranking (900 rows on
    probe day — 發行股數/可投資/持有/比率 per security) — the www face
    caps at top-400; the trading-flow siblings (買賣超) are market-data
    and stay out of the SDK by the market-data red line.
  - robots.txt answers a 404 HTML page (no declaration); the swagger
    crown (/openapi/swagger.json, 225 faces) documents the family.

Scale on probe day: profiles 899 OTC + 377 emerging; financials ci
892+892 OTC / 48 emerging; director holdings 17,658 OTC + 6,947
emerging; foreign holdings 900.

Politeness 1 rps; TTLs: snapshots 1d, foreign holdings 4h.
"""
from ..errors import SdkError

provider = {
    "id": "tw-tpex-openapi",
    "baseUrl": "https://www.tpex.org.tw",
    "ssl": "relaxed",  # THE SKI-LESS CERT LAW holds here too (live-caught on first engine smoke)
    "rate": {"rps": 1.0, "burst": 1},
    "ops": {
        "profiles": {"path": "/openapi/v1/mopsfin_t187ap03_{market}", "timeout": 120.0},
        "financials": {"path": "/openapi/v1/mopsfin_t187ap{statement}_{market}_{industry}", "timeout": 120.0},
        "holdings": {"path": "/openapi/v1/mopsfin_t187ap11_{market}", "timeout": 300.0},
        "qfii": {"path": "/openapi/v1/tpex_3insti_qfii", "timeout": 120.0},
    },
    "ttl": {"profiles": 86400, "financials": 86400, "holdings": 86400,
            "qfii": 14400},
}

_MARKET = {"otc": "O", "emerging": "R"}
_MARKET_FIN = {"otc": "O", "emerging": "U"}
_STATEMENT = {"income": "06", "balance": "07"}
_INDUSTRY = ("basi", "bd", "ci", "fh", "ins", "mim")


def _meta(r):
    return {"from_cache": r["from_cache"], "fetched_at": r["fetched_at"]}


def _rows(r):
    doc = r["data"]
    if not isinstance(doc, list):
        raise SdkError("upstream_unavailable", provider="tw-tpex-openapi",
                       detail="expected a row list — re-probe (tmp/probe-e24/)")
    return [{k.strip(): v for k, v in x.items()} for x in doc]


def _int_arg(v, name, lo, hi):
    try:
        n = int(v)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="tw-tpex-openapi",
                       detail=f"{name} must be an integer, got {v!r}")
    if not lo <= n <= hi:
        raise SdkError("usage_error", provider="tw-tpex-openapi",
                       detail=f"{name} must be {lo}..{hi}, got {n}")
    return n


def _choice(v, name, table):
    if v not in table:
        raise SdkError("usage_error", provider="tw-tpex-openapi",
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
            if cl in str(y.get("CompanyName", "")).lower()
            or cl in str(y.get("CompanyAbbreviation", "")).lower()
            or cl in str(y.get("公司名稱", "")).lower()
            or str(company) in str(y.get("SecuritiesCompanyCode", ""))
            or str(company) in str(y.get("公司代號", ""))]


def _call(op, params, ttl, cache=None, no_cache=False):
    from ..transport import call_provider
    p = dict(provider)
    p["ttl"] = {op: ttl}
    return call_provider(p, op, params, cache=cache, no_cache=no_cache)


def company_profiles(*, market="otc", offset=0, limit=100, cache=None, no_cache=False):
    """→ {market, rows, total, offset, limit, _meta}; TPEx company profile
    register — mopsfin_t187ap03 (899 OTC + 377 emerging rows on probe
    day) with chairman, address, CPA firm, registration: the OTC/emerging
    identity spine. English outer keys verbatim (THE ENGLISH-SHELL
    LAW)."""
    market = _choice(market, "market", _MARKET)
    r = _call("profiles", {"market": _MARKET[market]}, 86400, cache=cache, no_cache=no_cache)
    recs, off, lim, total = _slice(_rows(r), offset, limit)
    return {"market": market, "rows": recs, "total": total,
            "offset": off, "limit": lim, "_meta": _meta(r)}


def financials(*, statement="income", market="otc", industry="ci",
               offset=0, limit=100, cache=None, no_cache=False):
    """→ {statement, market, industry, rows, total, offset, limit, _meta};
    TPEx quarterly financial statements — mopsfin_t187ap06/07 per
    industry, market O=OTC / U=emerging (THE MARKET-CODE LAW: the _X
    公發 layer lives on the TWSE host only). 892+892 OTC ci / 48
    emerging ci on probe day (06/07 ROW-IDENTITY cross-check).
    Key-style softening carried verbatim — Year/Season or 年度/季別 as
    each face answers."""
    statement = _choice(statement, "statement", _STATEMENT)
    market = _choice(market, "market", _MARKET_FIN)
    industry = _choice(industry, "industry", dict.fromkeys(_INDUSTRY))
    r = _call("financials", {"statement": _STATEMENT[statement],
                             "market": _MARKET_FIN[market],
                             "industry": industry}, 86400, cache=cache, no_cache=no_cache)
    recs, off, lim, total = _slice(_rows(r), offset, limit)
    return {"statement": statement, "market": market, "industry": industry,
            "rows": recs, "total": total, "offset": off, "limit": lim,
            "_meta": _meta(r)}


def director_holdings(*, market="otc", company=None, offset=0, limit=100,
                      cache=None, no_cache=False):
    """→ {market, rows, total, offset, limit, _meta}; TPEx
    director/supervisor shareholdings — mopsfin_t187ap11 (17,658 OTC +
    6,947 emerging rows on probe day): the same positional-holdings
    register as the TWSE face (公司×職稱×姓名×選任時持股×目前持股×設質),
    monthly snapshot. --company filter client-side."""
    market = _choice(market, "market", _MARKET)
    r = _call("holdings", {"market": _MARKET[market]}, 86400, cache=cache, no_cache=no_cache)
    recs = _filter_company(_rows(r), company)
    recs, off, lim, total = _slice(recs, offset, limit)
    return {"market": market, "rows": recs, "total": total,
            "offset": off, "limit": lim,
            "filters": {"company": company or None}, "_meta": _meta(r)}


def foreign_holdings(*, offset=0, limit=100, cache=None, no_cache=False):
    """→ {rows, total, offset, limit, _meta}; TPEx foreign & mainland
    ownership ranking — tpex_3insti_qfii, the FULL market table (900 rows
    on probe day; the www face caps at top-400): Rank /
    SecuritiesCompanyCode / NumberOfSharesIssued /
    AvailableSharesForOC-FIToInvest / CurrentlySharesOC-FIHeld /
    Percentage columns, verbatim. A holdings STOCK register (the
    trading-flow siblings stay out by the market-data red line)."""
    r = _call("qfii", {}, 14400, cache=cache, no_cache=no_cache)
    recs, off, lim, total = _slice(_rows(r), offset, limit)
    return {"rows": recs, "total": total, "offset": off, "limit": lim,
            "_meta": _meta(r)}

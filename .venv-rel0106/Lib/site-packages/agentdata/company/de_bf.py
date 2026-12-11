"""de_bf — Boerse Frankfurt equity/ETP universe + index-ranking family
(api.boerse-frankfurt.de Spring Boot REST; 0.3.79 batch E22).

2026-11-27 probed laws (tmp/probe-e22/, 10 live calls all green; research
volume company/de-boerse-frankfurt-equity-universe.md; harvest census
r542 watch1123 2026-11-23, SDK re-probe 2026-11-27):

  - THE CORS LAW: NEVER send Origin or Referer to api.boerse-frankfurt.de —
    the Spring stack 403s cross-origin lookalikes (harvest-side law,
    re-verified 2026-11-27: bare urllib with the honest agentdata UA
    answers 200 on every face). The transport sends none by default and
    this module never passes extra_headers.
  - THE POST SEARCH LAW: the search family reads a JSON body ({lang,
    offset, limit} + optional filters); GET-style query strings are not
    part of the contract. Rows carry identity (isin/wkn/slug/name),
    keyData, sustainability, and TWO quote blocks — overview (lastPrice/
    changeToPrevDay/dateTimeLastPrice/exchange/indicator/tradingUnitsToday/
    turnover) and performance (performance1Year/3Month/6Month/3Year/
    weeks52High/weeks52Low).
  - THE QUOTE-BLOCK STRIP (red line at the projection level): market data
    stays out of the SDK — equity rows are projected to identity + keyData
    (dividendPerShare family, EPS pair, marketCapitalisation, priceBookRatio,
    priceEarningsRatio) + sustainability (esgRiskScore/industryAverage);
    the overview/performance quote blocks are dropped before the face
    returns. ETP rows keep the NON-quote half of their overview
    (assetsUnderManagement/currency/mic/sfdr/totalExpenseRatio/
    tradingCurrency/xetraLiquidityMeasure are fund identity, not quotes)
    and drop the five quote keys plus the whole performance block.
  - THE DRIFT LAW: recordsTotal moves daily (equity 15,664 on 2026-11-23 ->
    14,599 on 2026-11-27; ETP 3,657 -> 3,662; criteria indices 21,499 ->
    21,502) — the census count rides each result as `total`, observed at
    _meta.fetched_at, and is NEVER pinned anywhere in this module. The
    separate /v1/search/equity_search/total_count endpoint returns the
    same number as a bare int; the envelope's recordsTotal makes the extra
    round trip redundant for the face.
  - THE INDEX-FILTER CO-SEND LAW: an --index ISIN filter co-sends
    stockExchanges:["XFRA"]. Both solo-indices and co-sent forms answered
    live on 2026-11-27 (the harvest-era dud — solo indices ignored — has
    since changed upstream), but the co-send is robust under EITHER
    upstream behaviour and pins the venue this Frankfurt universe is.
  - THE RANKING STRIP: ranking_data_of_index member rows carry {isin,
    slug, instrumentName, lastPrice, turnover, indicator} — the three
    quote/arrow keys are stripped at projection; identity +
    instrumentName ride. The envelope is {flops, indexName, isin, mic,
    mostTraded, time, tops}; instrumentName/indexName are
    {originalValue, translations} i18n wrappers passed verbatim.
  - THE PUBLIC-SHELL LAW (re-verified 2026-11-27): non-search data
    endpoints answer 200 with a 2-byte {} (data_sheet_header probe) — the
    search family is the only real door; per-instrument deep cards stay
    out of the SDK.
  - EXCLUDED FACES (red line, recorded 2026-11-27): /v1/data/
    price_information/single (quote card: dayHigh/dayLow/lastPrice/
    turnover/52w/timestamp) and /v1/data/equity_key_data (alpha250/30,
    beta, sharpe, volatility, correlation — price analytics). Not wrapped,
    not planned.

Politeness 1 rps (harvest sweeps sleep 3-8s; the SDK faces are point-lookup
surfaces — whole-universe walks are harvest-side jobs). TTLs: search
families 1d, ranking 1h, criteria dictionary 7d.
"""
import re

from ..errors import SdkError

provider = {
    "id": "de-bf",
    "baseUrl": "https://api.boerse-frankfurt.de",
    "rate": {"rps": 1.0, "burst": 1},
    "ops": {
        "equity_search": {"path": "/v1/search/equity_search", "method": "POST",
                          "idempotent": True, "timeout": 60.0},
        "etp_search":    {"path": "/v1/search/v2/etp_search", "method": "POST",
                          "idempotent": True, "timeout": 60.0},
        "ranking":       {"path": "/v1/data/ranking_data_of_index", "idempotent": True,
                          "timeout": 60.0},
        "criteria":      {"path": "/v1/search/equity_search_criteria_data", "idempotent": True,
                          "timeout": 120.0},
    },
    "ttl": {"equity_search": 86400, "etp_search": 86400, "ranking": 3600,
            "criteria": 604800},
}

_ISIN_RE = re.compile(r"^[A-Z]{2}[A-Z0-9]{9}[0-9]$")   # ISO 6166 (12-char)
_MIC_RE = re.compile(r"^[A-Z0-9]{4}$")

SECTIONS = ("countries", "indices", "regions", "sectors", "segments",
            "stockExchanges")

# ETP overview keys that ARE quotes (dropped); the rest of the block is fund
# identity (AUM/TER/SFDR/venue) and rides — see THE QUOTE-BLOCK STRIP above
_ETP_QUOTE_KEYS = ("lastPrice", "changeToPrevDay", "dateTimeLastPrice",
                   "lastPriceIndicator", "turnover")


def _call(op, params, cache=None, no_cache=False):
    from ..transport import call_provider
    return call_provider(provider, op, params, cache=cache, no_cache=no_cache)


def _meta(r):
    return {"from_cache": r["from_cache"], "fetched_at": r["fetched_at"]}


def _int_arg(v, name, lo, hi):
    try:
        n = int(v)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="de-bf",
                       detail=f"{name} must be an integer, got {v!r}")
    if not lo <= n <= hi:
        raise SdkError("usage_error", provider="de-bf",
                       detail=f"{name} must be {lo}..{hi}, got {n}")
    return n


def _isin_arg(v, name="index"):
    s = str(v or "").strip().upper()
    if not _ISIN_RE.fullmatch(s):
        raise SdkError("usage_error", provider="de-bf",
                       detail=(f"{name} must be an ISO-6166 ISIN (DE0008469008 form), "
                               f"got {v!r}"))
    return s


def _search(op, body, cache=None, no_cache=False):
    """POST search round trip -> (envelope, meta); envelope = {data: [rows],
    recordsTotal: n}. THE DRIFT LAW: recordsTotal is carried, never pinned."""
    r = _call(op, body, cache=cache, no_cache=no_cache)
    env = r.get("data")
    if not isinstance(env, dict) or not isinstance(env.get("data"), list):
        raise SdkError("upstream_unavailable", provider="de-bf",
                       detail=(f"the {op} answer carries no search envelope (data/"
                               "recordsTotal) — the POST search shape may have moved; "
                               "re-probe (tmp/probe-e22/)"))
    return env, _meta(r)


def _equity_row(row):
    """identity + keyData + sustainability; the overview/performance quote
    blocks never leave this function (THE QUOTE-BLOCK STRIP)."""
    out = {k: row.get(k) for k in ("isin", "wkn", "slug", "name") if k in row}
    if isinstance(row.get("keyData"), dict):
        out["keyData"] = row["keyData"]
    if isinstance(row.get("sustainability"), dict):
        out["sustainability"] = row["sustainability"]
    return out


def _etp_row(row):
    """identity + keyData + the NON-quote half of overview; performance (six
    price-return/52w fields) and the five quote keys never leave."""
    out = {k: row.get(k) for k in ("instrumentType", "isin", "wkn", "slug", "name")
           if k in row}
    if isinstance(row.get("keyData"), dict):
        out["keyData"] = row["keyData"]
    ov = row.get("overview")
    if isinstance(ov, dict):
        out["overview"] = {k: v for k, v in ov.items() if k not in _ETP_QUOTE_KEYS}
    return out


def equity_universe(*, offset=0, limit=25, index=None, cache=None, no_cache=False):
    """→ {rows, total, offset, limit, params, _meta}; the Frankfurt equity
    universe page (POST /v1/search/equity_search {lang:"en"}). Rows are
    identity (isin/wkn/slug/name) + keyData (9 dividend/EPS/mktcap/ratio
    fields) + sustainability (esgRiskScore/industryAverage); the quote
    blocks (overview/performance) are stripped at projection — the red
    line. `total` is the live recordsTotal census (THE DRIFT LAW: it moves
    daily — never pin it). THE INDEX-FILTER CO-SEND LAW: --index ISIN
    co-sends stockExchanges:["XFRA"] (robust under either upstream filter
    behaviour; 40/40 for DAX on probe day). Page with offset/limit
    (limit 1..100, verified)."""
    off = _int_arg(offset, "offset", 0, 1000000)
    lim = _int_arg(limit, "limit", 1, 100)
    body = {"lang": "en", "offset": off, "limit": lim}
    if index is not None:
        body["indices"] = [_isin_arg(index)]
        body["stockExchanges"] = ["XFRA"]          # THE CO-SEND LAW
    env, meta = _search("equity_search", body, cache=cache, no_cache=no_cache)
    rows = [_equity_row(x) for x in env["data"] if isinstance(x, dict)]
    return {"rows": rows, "total": env.get("recordsTotal"), "offset": off,
            "limit": lim, "params": body, "_meta": meta}


def etp_universe(*, offset=0, limit=25, cache=None, no_cache=False):
    """→ {rows, total, offset, limit, params, _meta}; the Frankfurt ETP
    universe page (POST /v1/search/v2/etp_search; ETFs/ETCs/ETNs).
    instrumentType + identity + keyData (benchmark/issuer/
    replicationMethod/useOfProfits) + the fund-identity half of overview
    (assetsUnderManagement/totalExpenseRatio/sfdr/venue fields); the five
    quote keys and the performance block are stripped — the red line.
    `total` is the live recordsTotal (3,662 on probe day, drifting)."""
    off = _int_arg(offset, "offset", 0, 1000000)
    lim = _int_arg(limit, "limit", 1, 100)
    body = {"lang": "en", "offset": off, "limit": lim}
    env, meta = _search("etp_search", body, cache=cache, no_cache=no_cache)
    rows = [_etp_row(x) for x in env["data"] if isinstance(x, dict)]
    return {"rows": rows, "total": env.get("recordsTotal"), "offset": off,
            "limit": lim, "params": body, "_meta": meta}


def index_ranking(*, index, mic="XETR", limit=50, cache=None, no_cache=False):
    """→ {index, mic, index_name, as_of, most_traded, tops, flops, params,
    _meta}; one index's ranking blocks from /v1/data/ranking_data_of_index
    (DAX DE0008469008 -> 40/40/40 on probe day). Member rows are stripped
    to identity (isin/slug/instrumentName) — lastPrice/turnover/indicator
    never leave this module (THE RANKING STRIP). index_name keeps the
    upstream {originalValue, translations} i18n wrapper verbatim; as_of is
    the envelope's server time string."""
    ix = _isin_arg(index)
    m = str(mic or "").strip().upper()
    if not _MIC_RE.fullmatch(m):
        raise SdkError("usage_error", provider="de-bf",
                       detail=f"mic must be a 4-char MIC code (XETR), got {mic!r}")
    lim = _int_arg(limit, "limit", 1, 50)
    params = {"isin": ix, "mic": m, "limit": lim}
    r = _call("ranking", params, cache=cache, no_cache=no_cache)
    env = r.get("data")
    if not isinstance(env, dict) or "mostTraded" not in env:
        raise SdkError("upstream_unavailable", provider="de-bf",
                       detail=("the ranking answer carries no blocks envelope "
                               "(mostTraded/tops/flops) — the shape may have moved; "
                               "re-probe (tmp/probe-e22/)"))
    name = env.get("indexName")
    blocks = {}
    for src, dst in (("mostTraded", "most_traded"), ("tops", "tops"),
                     ("flops", "flops")):
        rows = env.get(src) or []
        blocks[dst] = [{"isin": x.get("isin"), "slug": x.get("slug"),
                        "instrumentName": x.get("instrumentName")}
                       for x in rows if isinstance(x, dict)]
    return {"index": env.get("isin") or ix, "mic": env.get("mic") or m,
            "index_name": name, "as_of": env.get("time"),
            "most_traded": blocks["most_traded"], "tops": blocks["tops"],
            "flops": blocks["flops"], "params": params, "_meta": _meta(r)}


def criteria(*, section=None, cache=None, no_cache=False):
    """→ {sections: {…}} or {section, entries, count, params, _meta}; the
    equity-search criteria dictionary (GET /v1/search/equity_search_
    criteria_data?lang=en — 1.86MB, six sections: countries/indices/
    regions/sectors/segments/stockExchanges; indices alone ran 21,502
    entries on probe day). Entries pass through verbatim ({originalValue,
    translations.others} wrappers included). Without --section all six
    sections return (a large result — slice with --section for point
    lookups). The dictionary drifts slowly (THE DRIFT LAW) and is cached
    7d."""
    if section is not None and section not in SECTIONS:
        raise SdkError("usage_error", provider="de-bf",
                       detail=f"section must be one of {SECTIONS}, got {section!r}")
    params = {"lang": "en"}
    r = _call("criteria", params, cache=cache, no_cache=no_cache)
    env = r.get("data")
    if not isinstance(env, dict):
        raise SdkError("upstream_unavailable", provider="de-bf",
                       detail=("the criteria answer carries no sections object — the "
                               "dictionary shape may have moved; re-probe "
                               "(tmp/probe-e22/)"))
    if section is not None:
        entries = env.get(section)
        entries = entries if isinstance(entries, list) else []
        return {"section": section, "entries": entries, "count": len(entries),
                "params": {"lang": "en", "section": section}, "_meta": _meta(r)}
    sections = {k: v for k, v in env.items() if isinstance(v, list)}
    return {"sections": sections, "params": {"lang": "en"}, "_meta": _meta(r)}

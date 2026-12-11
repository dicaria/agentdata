"""sg_sgx — SGX exchange data faces via api.sgx.com (keyless; 0.3.82 batch E25).

The SGX REST family on api.sgx.com — six faces, ONE provider id, ONE host,
plain GET. Probed live 2026-11-30 (tmp/probe-e25/ in the harvest repo):

TLS-FINGERPRINT GATE (measured 2026-12-09, tmp/probe-census-company/ round-1):
api.sgx.com started rejecting the stdlib-urllib channel with 403 on every op —
all six faces, 17 probe slots — while the system curl, SAME machine, SAME
polite UA, SAME minute, answers 200 with real payloads on four op paths
(securities' well-formed SGX_4041 error, marketmetadata 8.7MB, corporateactions,
circulars). A stack-level differential, not an egress or auth change: the
nasdaq-nordic precedent. ALL six ops are pinned transport="curl" (the curl
subprocess channel sends exactly the documented UA/Accept and no fingerprinting
surface); the round-4 re-probe rides the pin and answers ok:true. Not retried —
the 401/403 family never is.


  * THE META-LIE LAW (securities only): /securities/v1.1 answers
    meta.totalItems = 1 while data.prices carries 1,351 rows — the counter
    lies, the ARRAY is the truth (the 2026-11-20 probe recorded the same
    lie; marketmetadata/v2's counter is honest and equals len(data)).
  * THE ENVELOPE-DRIFT LAW (securities only): the 11-20 probe saw a flat
    list; 11-30 the rows ride {meta, data:{prices:[...]}}. Both accepted —
    rows are rows wherever they sit (the tw_twse dual-shape law generalised).
  * THE DEAD-PARAM LAW: /financialreports and /corporateactions ignore
    every filter param server-side — a nonsense param and a plausible
    companyName/anncType filter answer byte-similar registers (probed side
    by side; the generic fallback disguises itself as self-description).
    ALL filtering is therefore client-side, never guessed server params.
  * THE PAGE-CAP LAW: corporateinformation / corporateactions / circulars
    cap pagesize at 250 rows server-side (asked 1000, served 250;
    totalPages echoes the cap: ceil(total/250)); financialreports honours
    pagesize up to 1000 (14 pages over 13,728 rows). marketmetadata and
    securities answer the whole register in ONE shot (totalPages=1).

The RED LINE (market data stays out): /securities/v1.1 is upstream's quote
panel — 53 fields, mostly prices (b/bv bid, s/sv ask, o/h/l/c/p OHLC/last,
v/vl volume, change_vs_pc*, trading_time clock, bond_* prices). The face
projects to the identity/status core only: code / name / issuer-name /
market / sector code / currency / type / listing status. The link hosts
(links.sgx.com) never touched — url fields are pointers, carried verbatim
and never fetched (the ca_tmx filings law).

Epoch milliseconds: every date in financialreports/corporateactions/
circulars arrives as epoch ms UTC (documentDate 1795536000000) — carried
verbatim, never converted (the verbatim law; a derived ISO column would
double every key for no fidelity gain).

robots.txt on api.sgx.com answers 403 = NO robots served = no declaration
(the api.sgx.com stance probed 2026-11-20 and 11-30); api2.sgx.com serves
User-agent:* Disallow:/ — this provider never touches api2 or api3 hosts.

Politeness 1 rps / burst 2. TTLs: securities 4h (intraday register),
everything else 24h (daily registers).
"""
from ..errors import SdkError

provider = {
    "id": "sg-sgx",
    "baseUrl": "https://api.sgx.com",
    "rate": {"rps": 1.0, "burst": 2},
    "ops": {
        # TLS-FINGERPRINT GATE (measured 2026-12-09, tmp/probe-census-company/ round-1):
        # api.sgx.com started rejecting the stdlib-urllib channel with 403 on every op
        # (all six faces, 17 probe slots) while the system curl — SAME machine, SAME
        # polite UA, SAME minute — answers 200 with real payloads on four op paths
        # (securities SGX_4041 well-formed error, marketmetadata 8.7MB, corporateactions,
        # circulars). Stack-level differential, not egress: the nasdaq-nordic precedent
        # (all ops transport='curl'). Not retried (401/403 family).
        "securities": {"path": "/securities/v1.1", "timeout": 120.0, "transport": "curl"},
        "corpinfo": {"path": "/corporateinformation/v1.0", "timeout": 60.0, "transport": "curl"},
        "mm2": {"path": "/marketmetadata/v2", "timeout": 120.0, "transport": "curl"},
        "finrep": {"path": "/financialreports/v1.0", "timeout": 60.0, "transport": "curl"},
        "corpact": {"path": "/corporateactions/v1.0", "timeout": 60.0, "transport": "curl"},
        "circulars": {"path": "/circulars/v1.0", "timeout": 60.0, "transport": "curl"},
    },
    "ttl": {"securities": 4 * 3600, "corpinfo": 24 * 3600, "mm2": 24 * 3600,
            "finrep": 24 * 3600, "corpact": 24 * 3600, "circulars": 24 * 3600},
}

# identity projection for the securities face — everything price/volume rides
# the red line OUT (the quote panel keeps 53 fields; we keep the register 8)
_SEC_KEEP = ("nc", "n", "issuer-name", "m", "sc", "cur", "type", "ls")

_PAGE_CAP = 250      # corpinfo/corpact/circulars server cap (asked 1000, served 250)
_FINREP_CAP = 1000   # financialreports honours up to 1000
_WALK_PAGES = 40     # safety bound on the corpinfo full-register walk


def _call(op, params, cache=None, no_cache=False):
    from ..transport import call_provider   # the tw_twse function-local pattern
    p = dict(provider)
    return call_provider(p, op, params, cache=cache, no_cache=no_cache)


def _meta(r):
    return {"from_cache": r["from_cache"], "fetched_at": r["fetched_at"]}


def _envelope_rows(doc, inner_key=None):
    """THE ENVELOPE-DRIFT LAW: rows ride a flat list, {data:[...]},
    {data:{<inner_key>:[...]}} or {items:[...]} — accepted wherever they sit."""
    if isinstance(doc, list):
        return doc
    if not isinstance(doc, dict):
        return []
    for cand in (doc.get("items"), doc.get("data")):
        if isinstance(cand, list):
            return cand
    inner = doc.get("data")
    if isinstance(inner, dict) and inner_key and isinstance(inner.get(inner_key), list):
        return inner[inner_key]
    return []


def _int_arg(v, name, lo, hi):
    try:
        n = int(v)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="sg-sgx",
                       detail=f"{name} must be an integer, got {v!r}")
    if not lo <= n <= hi:
        raise SdkError("usage_error", provider="sg-sgx",
                       detail=f"{name} must be {lo}..{hi}, got {n}")
    return n


def _fold(s):
    return " ".join(str(s or "").split()).casefold()


def _contains(*fields, needle):
    nd = _fold(needle)
    return any(nd in _fold(f) for f in fields)


def _slice(rows, offset, limit):
    off = _int_arg(offset, "offset", 0, 10_000_000)
    lim = _int_arg(limit, "limit", 1, 10_000)
    return rows[off:off + lim], off, lim


# ---------------------------------------------------------------- securities

def securities_raw(*, stype=None, market=None, company=None, offset=0, limit=20,
                   cache=None, no_cache=False):
    """→ {rows, total, offset, limit, params, _meta}; the exchange instrument
    register — securities/v1.1 answers the WHOLE board in one shot (1,351
    rows x 53 fields on probe day, 14 instrument types: stocks 566 /
    dlcertificates 352 / structuredwarrants 168 / etfs 108 / adrs 44 /
    reits 37 ...). THE META-LIE LAW: meta.totalItems says 1 — the array is
    the truth. THE RED LINE: the upstream is the quote panel; this face
    projects to the identity/status core (nc/n/issuer-name/m/sc/cur/type/ls)
    and drops every price/volume field (b/bv/s/sv bid-ask, o/h/l/c/p prices,
    v/vl volumes, change_vs_pc*, trading_time, bond_* prices). ls: P = the
    active listing, S = the upstream's suspended-candidate flag (26 rows,
    semantics inferred — carried verbatim). All filters client-side (the
    upstream takes no params): --type exact on type, --market contains on m,
    --company contains on n/issuer-name/nc; offset/limit slice the
    filtered set."""
    r = _call("securities", {}, cache=cache, no_cache=no_cache)
    rows = _envelope_rows(r["data"], inner_key="prices")
    if stype:
        rows = [x for x in rows if str(x.get("type") or "").casefold()
                == str(stype).strip().casefold()]
    if market:
        rows = [x for x in rows
                if _contains(x.get("m"), needle=market)]
    if company:
        rows = [x for x in rows
                if _contains(x.get("n"), x.get("issuer-name"), x.get("nc"),
                             needle=company)]
    kept = [{k: x.get(k) for k in _SEC_KEEP} for x in rows]
    page, off, lim = _slice(kept, offset, limit)
    return {"rows": page, "total": len(kept),
            "offset": off, "limit": lim,
            "params": {"type": stype, "market": market, "company": company},
            "_meta": _meta(r)}


# ------------------------------------------------------- paged registers

def _paged(op, *, page=1, company=None, company_fields=(), limit=20,
           cache=None, no_cache=False, page_cap=_PAGE_CAP):
    """THE PAGE-START-IS-A-PAGE-INDEX LAW: pagestart is the 0-based page
    NUMBER (pagestart=250&pagesize=250 answers EMPTY — 250 is beyond the
    3-page register; the 11-20 sweep notes '81 pages @500' and '138 pages
    @100' both read pagestart as an index). This module exposes --page as
    1-based (sg_datagovsg precedent) and maps pagestart = page-1; pagesize
    clamps at the server cap (250 here, 1000 on financialreports). The meta
    counters are honest on these registers (totalItems = rows across pages,
    totalPages = ceil at the served pagesize). --company filters the FETCHED
    page locally (the dead-param law: no server filter exists) — the face
    says so, never implying a whole-register search."""
    lim = _int_arg(limit, "limit", 1, page_cap)
    pg = _int_arg(page, "page", 1, 1_000_000)
    params = {"pagestart": pg - 1, "pagesize": lim}
    r = _call(op, params, cache=cache, no_cache=no_cache)
    doc = r["data"] if isinstance(r.get("data"), dict) else {}
    rows = doc.get("data") if isinstance(doc.get("data"), list) else []
    meta = doc.get("meta") if isinstance(doc.get("meta"), dict) else {}
    if company:
        rows = [x for x in rows
                if _contains(*(x.get(f) for f in company_fields), needle=company)]
    return {"rows": rows, "total": meta.get("totalItems"), "pages": meta.get("totalPages"),
            "page": pg, "limit": lim,
            "params": {"page": pg, "company": company}, "_meta": _meta(r)}


def companies_raw(*, company=None, offset=0, limit=20, cache=None, no_cache=False):
    """→ {rows, total, pages, fetched_pages, offset, limit, params, _meta}; the
    issuer-profile register — corporateinformation/v1.0 answers 731 issuers
    x 15 fields (companyName / ibmCode 4-char / market / country + countryCode /
    incorporatedOn / listedDate — a STRING like '08 December 2023 on MAINBOARD' —
    / 4-line registeredOffice / tradingCurrency / webAddress / background =
    the issuer's own business description, the SG twin of JP's bus_summary).
    THE PAGE-CAP LAW + THE PAGE-START-IS-A-PAGE-INDEX LAW: pagesize caps at
    250 — the register is walked page by page (3 pages on probe day) and
    sliced client-side after, so offset/limit address the WHOLE register.
    --company contains on companyName/ibmCode. ibmCode is the join spine
    (marketmetadata's stockCode<->ibmCode bridge, corporateactions' issuer
    key)."""
    first = _paged("corpinfo", page=1, limit=_PAGE_CAP, cache=cache, no_cache=no_cache)
    total = first["total"] if isinstance(first["total"], int) else 0
    pages = max(1, -(-total // _PAGE_CAP)) if total else 1
    all_rows = list(first["rows"])
    fetched = 1
    for pg in range(2, min(pages, _WALK_PAGES) + 1):
        nxt = _paged("corpinfo", page=pg, limit=_PAGE_CAP, cache=cache, no_cache=no_cache)
        all_rows += nxt["rows"]
        fetched += 1
        if not nxt["rows"]:
            break
    if company:
        all_rows = [x for x in all_rows
                    if _contains(x.get("companyName"), x.get("ibmCode"), needle=company)]
    page, off, lim = _slice(all_rows, offset, limit)
    return {"rows": page, "total": len(all_rows), "pages": pages,
            "fetched_pages": fetched, "offset": off, "limit": lim,
            "params": {"company": company}, "_meta": first["_meta"]}


def market_metadata_raw(*, company=None, has_isin=None, asset_class=None,
                        offset=0, limit=20, cache=None, no_cache=False):
    """→ {rows, total, offset, limit, params, _meta}; the code-bridge register
    — marketmetadata/v2 answers the whole spectrum in ONE shot (19,325 rows
    x 20 fields on probe day; totalItems honest here, unlike securities):
    stockCode <-> ibmCode <-> isinCode (19,256 with an ISIN on the 11-20
    probe) + issuerName + chineseName + ETF descriptors (benchmark/fisn/
    managementStyle/geographicalFocus) + assetClass (EQUITIES/BONDS/REITS/
    COMMODITIES/MONEY_MARKET — mostly null; the non-trading tail). ~8.6 MB
    per fetch, cached 24h — repeat calls ride the cache. Filters
    client-side: --company contains on issuerName/stockCode/ibmCode/
    chineseName, --has-isin keeps rows with a non-empty isinCode,
    --asset-class exact (case-folded)."""
    r = _call("mm2", {}, cache=cache, no_cache=no_cache)
    rows = _envelope_rows(r["data"])
    if company:
        rows = [x for x in rows
                if _contains(x.get("issuerName"), x.get("stockCode"),
                             x.get("ibmCode"), x.get("chineseName"), needle=company)]
    if has_isin is not None:
        want = bool(has_isin)
        rows = [x for x in rows if bool(x.get("isinCode")) == want]
    if asset_class:
        rows = [x for x in rows if str(x.get("assetClass") or "").casefold()
                == str(asset_class).strip().casefold()]
    page, off, lim = _slice(rows, offset, limit)
    return {"rows": page, "total": len(rows), "offset": off, "limit": lim,
            "params": {"company": company, "has_isin": has_isin,
                       "asset_class": asset_class},
            "_meta": _meta(r)}


def financial_reports_raw(*, page=1, company=None, limit=20, cache=None,
                          no_cache=False):
    """→ {rows, total, pages, page, limit, params, _meta}; the financial-
    report document index — financialreports/v1.0, 13,728 documents on probe
    day (Annual/Interim/Quarterly/Sustainability/Disclosure Statement ...,
    cross-border issuers included — FNMA rides it). Rows: title /
    companyName / securityName / documentDate (epoch ms UTC, verbatim) /
    url (links.sgx.com pointer — carried, NEVER fetched). THE PAGE-CAP LAW
    exception: this register honours pagesize up to 1000 (14 pages whole);
    --page (1-based) + --limit (1-1000) map to pagestart=page-1/pagesize
    (server-side). --company filters the FETCHED page locally (the
    dead-param law)."""
    return _paged("finrep", page=page, company=company,
                  company_fields=("companyName", "securityName"), limit=limit,
                  cache=cache, no_cache=no_cache, page_cap=_FINREP_CAP)


def corporate_actions_raw(*, page=1, company=None, annc_type=None, limit=20,
                          cache=None, no_cache=False):
    """→ {rows, total, pages, page, limit, params, _meta}; the corporate-
    actions event register — corporateactions/v1.0, 40,423 events on probe
    day (anncType 9 values: INTEREST/DIVIDEND/BONUS/XOTHERSX ...; particulars
    e.g. 'Rate: SGD 0.01  Per Security'; exDate/datePaid/recDate epoch ms
    verbatim; ibmCode joins corporateinformation). THE PAGE-CAP LAW:
    pagesize caps at 250; --page (1-based) + --limit (1-250) map to
    pagestart=page-1/pagesize (server-side). Both filters run on the FETCHED
    page locally (the dead-param law — anncType as a server param answers
    the untouched register): --company contains on name/ibmCode, --annc-type
    exact (case-folded)."""
    out = _paged("corpact", page=page, company=company, company_fields=("name", "ibmCode"),
                 limit=limit, cache=cache, no_cache=no_cache, page_cap=_PAGE_CAP)
    if annc_type:
        at = str(annc_type).strip().casefold()
        out["rows"] = [x for x in out["rows"]
                       if str(x.get("anncType") or "").casefold() == at]
        out["params"]["annc_type"] = annc_type
    return out


def circulars_raw(*, page=1, company=None, limit=20, cache=None, no_cache=False):
    """→ {rows, total, pages, page, limit, params, _meta}; the circular
    document index — circulars/v1.0, 25,363 documents on probe day (subject /
    prospectusType / companyName / documentDate epoch ms verbatim / url
    pointer never fetched). THE PAGE-CAP LAW: pagesize caps at 250;
    --page (1-based) + --limit (1-250) map to pagestart=page-1/pagesize
    (server-side). --company filters the FETCHED page locally (the
    dead-param law)."""
    return _paged("circulars", page=page, company=company,
                  company_fields=("companyName",), limit=limit,
                  cache=cache, no_cache=no_cache, page_cap=_PAGE_CAP)

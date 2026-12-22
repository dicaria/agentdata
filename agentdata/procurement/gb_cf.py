"""gb_cf — UK Contracts Finder, the Cabinet Office's national procurement notice register
(www.contractsfinder.service.gov.uk; keyless; the site's own search session + the API's v2
detail lane + the OCDS 1.1 releases package).

procurement faces (0.3.117 = batch E51; admitted from research booklets 763 + 791's queue,
re-probed live 2026-12-18 and 2026-12-21, tmp/probe-ukau-03117/ — robots and the API help page
were read first, in full).

Three faces:
  * `gb_cf_notices --keywords software` — the site's own keyword search (its session flow).
  * `gb_cf_notice --id <guid>` — one published notice (v2 detail lane: awards + winners).
  * `gb_cf_ocds_releases --published-from … --published-to …` — the OCDS 1.1 releases package.

THE SESSION LAW: the keyword search is SESSION-STATEFUL. GET /Search sets the CF_AUTH session
cookie and hides a per-session anti-forgery token in single-quoted attributes (`<input
type='hidden' name='form_token' value='…' />` — a double-quoted pattern never matches it). POST
/Search (form-urlencoded: keywords, the stage flags, the location/regions/postcode echoes,
form_token, adv_search) answers 302 → /Search/Results, whose pagination links carry only
`page=N` — the criteria live server-side in the session, nowhere in the URL. The face re-plays
bootstrap → POST → (page > 1) results GET inside one call, stateless across calls (the flow was
captured first-hand from a real Chrome: tmp/probe-ukau-03117/cf_browser2.py).

THE SINGLE-USE TOKEN LAW: a reused token bounces to /Search itself (the 43,599-byte form page,
no result count); a missing or wrong token, or a token without the session cookie, bounces to
/syserror/fault ("Something went wrong", 16,251 bytes, HTTP 200). The face collects a fresh token
for every POST, re-plays the flow once on a fault page, and reads a fault as
upstream_unavailable — never as an empty result.

THE GET-IGNORES-CRITERIA LAW: GET /Search/Results?keywords=… answers whatever search the
session holds (or the site's default listing) regardless of the query string — only `page` is
honoured on GET (measured 2026-12-18: `?keywords=catering` returned the software answer from
both egress lanes, and an empty query returned it too; `?page=2` paged while every criterion was
ignored). Criteria ride the POST only.

THE EMPTY-KEYWORD FAULT LAW: an empty keywords field does not answer zero rows — the search
engine itself faults into /syserror/fault. The face refuses empty keywords before the wire.

THE STAGE FLAG LAW: the home form POSTs its stage checkboxes as bare `1` flags — speculative /
planning / tender (early engagement / future opportunity / opportunity) and awarded. All four
boxes render checked on the form; the browser's own first submission sent the three pre-award
flags; `awarded=1` alone answers the award notices ("software": 22,338 on 2026-12-18, 1,117
pages × 20 — the facet-count column the pre-award stages carry is absent for awarded). The face
defaults to the three pre-award stages and takes awarded opt-in. The home form has no
status / date / value / region refinement — those live on the results page's own session-bound
form and are not exposed.

THE PAGE LAW: 20 rows per page; `page` on the results GET is honoured (page 1 and page 2 answer
disjoint notice ids, measured); the pagination block names every page (1 … 1,118 on a
22,355-hit search on 2026-12-21).

THE ROW-SHAPE LAW: rows vary by stage — pre-award rows carry Notice status, Closing (or
Approach to market date), Contract location, Contract value and Publication date; awarded rows
carry Procurement stage, Contract location, Awarded value, Awarded suppliers (the winners'
names, one comma list inside a cell that carries a style attribute — a class-only pattern misses
it) and Publication date (20 of 20 on 2026-12-21). Titles carry
`<span class="search-keyword-match">` highlight spans (stripped); the notice link is
`/notice/<guid>` at the site root. The site documents its keyword grammar on the form itself —
space = OR (`radio television`), `+` with no spaces = AND (`administration+defence`), quotes =
phrase (`"Department of Health"`) — passed through verbatim.

THE NOTICE LAW: GET /api/rest/2/get_published_notice/json/{guid} → {id, notice{…}, awards[],
cpvCodes[], organisation, …}. A tender-stage notice answers awards=[] with notice.status "Open";
an unknown GUID answers **HTTP 400** {"code":"NotFound","errors":"3006 for ID:<guid>"} — a 400,
not a 404, so 400 is the op's declared notFound. THE ZERO-HIGH LAW: valueHigh arrives 0 where
the notice states one value (49996 / 0 measured) — projected as high = None. THE
SUPPLIER-REFERENCE LAW: awards[].referenceType "COMPANIES_HOUSE" + reference is the winner's
Companies House number (a v2 feature; supplierAwardedValue is the per-supplier slice, dunsNumber
the D-U-N-S where the buyer entered one). THE PII LAW: notice.contactDetails (the buyer's named
contact — name, email, phone, address), awards[].contact, the top-level createdByUser /
lastUpdatedbyUser / withdrawnByUser personal email addresses, and the same address inside every
publishedVersion[].changedByUser are dropped, not projected (the version list is kept without
that one key — the offline pin caught the leak on the first run). THE GBP LAW: the v2
document carries its values without a currency because the service defines them in GBP ("Version
2 … the ability to set the value of a contract in GBP", /apidocumentation/V2 read 2026-12-18) —
the face stamps currency GBP on every value it projects.

THE V2-IS-THE-LANE LAW: v2 answered the same notice in 1.1–1.7 s where v1 (GET
Published/Notice/{id}) took 14.1 s (2026-12-18). The documented record lanes are dead: GET
Published/OCDS/Record/{ocid} answers JSON NotFound("PublishedNoticeId") for a live ocid and an
HTML 404 for both GUID shapes; GET Published/Notice/OCDS/{guid} answers the same JSON NotFound —
documented, not worked around (the Release/{id} lane does answer, one release package).

THE OCDS WINDOW LAW: /Published/Notices/OCDS/Search is a GET with publishedFrom / publishedTo /
stages / limit / cursor (the API help page /apidocumentation, read 2026-12-18). limit 1–100
(101, 1000, 0, -1, "abc" → HTTP 400 {"code":3200,"message":"Incorrect request [limit must be a
number greater than 0 and maximum is 100]"}; default 100; "2.5" floors to 2). Releases come
newest-first; publishedTo alone pages backwards from that instant; an empty or reversed window
answers 200 with zero releases; an unparseable date answers 400 "invalid date"; a nonsense
publishedFrom ("yesterday") is silently ignored — so the face takes a strict UTC instant only.
stages=tender keeps only tender-tagged releases (2 of 2 on 2026-12-21; stages=planning on the
same window: zero). A POST with a JSON body is silently ignored (the default 100 releases came
back).

THE CURSOR LAW: links.next carries cursor=<base64 of
"publishedFrom=…|publishedTo=…|limit=…|nextCursor=<internal id>">; a hand-built or garbage
cursor answers HTTP 400 "cursor must match returned nextCursor from previous request and be
consistent with th[e request]". Five pages over one window answered 24 distinct releases with
zero overlap (2026-12-18).

THE ACCEPT-IGNORED LAW: the help page says the Accept header selects JSON or XML; every Accept
sent to the OCDS lane (application/json, application/xml, text/html, */*, text/plain) came back
application/json (2026-12-18).

THE RATE LAW: the host's limiter (Server: awselb) answers HTTP 429 text/plain "The rate limit has
been exceeded. Please try again in 2 minutes." with Retry-After: 120. Measured 2026-12-18: a
paced run passed 26 calls and refused the 27th, 139 s into the run; it was still refused 12 s
later, re-admitted 60 s after the refusal, then refused again after nine more passes; an earlier
unpaced burst was refused on its 28th call. Two paced lanes stayed clean end to end — 45 HTML
calls at ~7.8 s spacing (351 s) and 36 OCDS calls at ~8.2 s spacing (296 s) — so the ceiling sits
between roughly 15 calls per two minutes (clean) and the bursts above. The SDK tier: 0.1 rps /
burst 1, concurrency 1 — about 12 requests per two minutes; a gb_cf_notices call is two or three
requests, so the op bucket paces the whole sequence.

Robots (read 2026-12-18): /robots.txt is a 404 HTML page (16,465 bytes) = no rules. Licence:
"All content is available under the Open Government Licence v3.0 except where otherwise stated.
© Crown copyright" (site footer, verbatim) and "Most content on Contracts Finder and Find a
Tender is subject to Crown copyright protection and is published under the Open Government
Licence (OGL)" (Home/TermsAndConditions, read 2026-12-18); the OCDS envelope's own license field
carries the same OGL v3.0 URL; publisher of record Cabinet Office (GB-GOR D2).
TTL: notices search 15 min (a live register), notice detail 1 h, OCDS releases 15 min.
"""
import base64
import html as _html
import re

from ..errors import SdkError

_BASE = "https://www.contractsfinder.service.gov.uk"
_STAGES = {"early_engagement": "speculative", "future_opportunity": "planning",
           "opportunity": "tender", "awarded": "awarded"}
_DEFAULT_STAGES = ("early_engagement", "future_opportunity", "opportunity")
_GUID_RE = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")
_TOKEN_RE = re.compile(r"""name=['"]form_token['"][^>]*value=['"]([^'"]+)['"]""")
_COUNT_RE = re.compile(r'search-result-count">([\d,]+)<')
_ROW_SPLIT = '<div class="search-result">'
_PAGE_LINK_RE = re.compile(r"Results page (\d+)")
_TAG = re.compile(r"<[^>]+>")
_ISO_DT_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
_PAGE_SIZE = 20          # the upstream's page size, measured
_SEARCH_TTL = 900
_OCDS_STAGES = ("tender", "award", "planning")
_FAULT_MARK = "Something went wrong"

provider = {
    "id": "gb_cf",
    "baseUrl": _BASE,
    "rate": {"rps": 0.1, "burst": 1},
    "concurrency": 1,
    "ops": {
        # the bootstrap form page — never cached: the token is per-session and single-use
        "form": {"path": "/Search", "accept": "text", "timeout": 60.0},
        # the site's own search: form-urlencoded; urllib follows the 302 to /Search/Results.
        # Not cached at op level (the single-use token is in the body): the face caches the
        # parsed page under its own key instead.
        "search": {"path": "/Search", "method": "POST", "urlencoded": True, "idempotent": True,
                   "accept": "text", "timeout": 120.0},
        "results": {"path": "/Search/Results", "accept": "text", "timeout": 120.0},
        "notice": {"path": "/api/rest/2/get_published_notice/json/{notice_id}", "notFound": [400],
                   "ttl": 3600, "timeout": 60.0},
        "ocds": {"path": "/Published/Notices/OCDS/Search", "ttl": _SEARCH_TTL, "timeout": 120.0},
    },
    "ttl": {},
}


def _n(v):
    """A missing value arrives as null or as '' — both normalize to None. Strings are unescaped:
    the v2 document carries HTML entities inside JSON text ("UK Centre for Ecology &amp;
    Hydrology", the description's &amp; and &#39;)."""
    if v is None:
        return None
    if isinstance(v, str):
        s = _html.unescape(v).strip()
        return s or None
    return v


def _text(fragment):
    return re.sub(r"\s+", " ", _TAG.sub(" ", _html.unescape(str(fragment or "")))).strip()


def _guid(value, what="notice id"):
    s = str(value or "").strip().lower()
    if not _GUID_RE.fullmatch(s):
        raise SdkError("usage_error", provider="gb_cf",
                       detail=f"{what} takes a Contracts Finder notice GUID (8-4-4-4-12 hex — the id of a "
                              f"gb_cf_notices row, or the tail of a /notice/<guid> URL), got {value!r}")
    return s


def _iso_dt(value, what):
    s = str(value or "").strip()
    if not s:
        return None
    if not _ISO_DT_RE.fullmatch(s):
        raise SdkError("usage_error", provider="gb_cf",
                       detail=f"{what} takes a UTC instant as YYYY-MM-DDThh:mm:ssZ (a date-only or "
                              f"unparseable value is dropped or refused by the upstream), got {value!r}")
    return s


# ---- pure parsers (offline-testable) ----

def parse_form_token(text):
    """the /Search page HTML -> the hidden form_token (single-quoted attributes) or None"""
    m = _TOKEN_RE.search(text or "")
    return m.group(1) if m else None


def parse_search_results(text):
    """results-page HTML -> {total, last_page, rows[]} (a pure function).

    One row per `<div class="search-result">`: the h2 id is the notice GUID; the entry family
    varies by stage (THE ROW-SHAPE LAW) and is kept whole in `entries` with the well-known keys
    projected onto fixed names."""
    t = text or ""
    m = _COUNT_RE.search(t)
    total = int(m.group(1).replace(",", "")) if m else None
    rows = []
    for block in t.split(_ROW_SPLIT)[1:]:
        g = re.search(r"<h2 id=([0-9a-f\-]{36})>", block)
        if not g:
            continue
        title = re.search(r'class="govuk-link search-result-rwh[^"]*"[^>]*>(.*?)</a>', block, flags=re.S)
        buyer = re.search(r'<div class="search-result-sub-header wrap-text">(.*?)</div>', block, flags=re.S)
        desc = re.search(r'<div class="search-result-spacer">&nbsp;</div>\s*<div class="wrap-text">(.*?)</div>', block, flags=re.S)
        entries = {_text(k): _text(v) for k, v in re.findall(
            r'<div class="search-result-entry"[^>]*><strong>(.*?)</strong>(.*?)</div>', block, flags=re.S)}
        suppliers = entries.get("Awarded suppliers")
        rows.append({
            "id": g.group(1),
            "title": _text(title.group(1)) if title else None,
            "buyer": _text(buyer.group(1)) if buyer else None,
            "excerpt": (_text(desc.group(1))[:240] or None) if desc else None,
            "stage": entries.get("Procurement stage"),
            "status": entries.get("Notice status"),
            "closing": entries.get("Closing") or entries.get("Approach to market date"),
            "location": entries.get("Contract location"),
            "value": entries.get("Contract value") or entries.get("Awarded value"),
            "suppliers": [s.strip() for s in suppliers.split(",") if s.strip()] if suppliers else None,
            "published": entries.get("Publication date"),
            "url": f"{_BASE}/notice/{g.group(1)}",
            "entries": entries,
        })
    pages = [int(x) for x in _PAGE_LINK_RE.findall(t)]
    return {"total": total, "last_page": max(pages) if pages else None, "rows": rows}


def is_fault_page(text):
    """THE SINGLE-USE TOKEN LAW: the fault page is HTTP 200 — it is recognised by its words"""
    return _FAULT_MARK in (text or "")


def cookie_header(set_cookie):
    """the Set-Cookie list of the bootstrap -> the Cookie header that carries the session"""
    return "; ".join(sc.split(";", 1)[0].strip() for sc in (set_cookie or []) if sc.strip())


def _value(v):
    if not isinstance(v, dict):
        return None
    amount = v.get("amount")
    return {"amount": amount, "currency": _n(v.get("currency"))}


def _award(a):
    ref_type, ref = _n(a.get("referenceType")), _n(a.get("reference"))
    return {"id": _n(a.get("id")), "award_guid": _n(a.get("awardGuid")),
            "supplier": _n(a.get("supplierName")),
            "supplier_address": _n(a.get("supplierAddress")),
            # THE SUPPLIER-REFERENCE LAW
            "ch_number": ref if (ref_type or "").upper() == "COMPANIES_HOUSE" and ref else None,
            "reference_type": ref_type, "reference": ref,
            "duns_number": _n(a.get("dunsNumber")),
            "value": _value({"amount": a.get("value"), "currency": "GBP"}) if a.get("value") is not None else None,
            "supplier_awarded_value": a.get("supplierAwardedValue"),
            "awarded_date": _n(a.get("awardedDate")), "start": _n(a.get("startDate")),
            "end": _n(a.get("endDate")), "procedure_type": _n(a.get("awardedProcedureType")),
            "awarded_to_sme": a.get("awardedToSME"), "awarded_to_vcso": a.get("awardedToVCSO")}


def parse_notice(doc):
    """the v2 published-notice document -> the face's flat notice (THE PII LAW applied)"""
    n = doc.get("notice") if isinstance(doc.get("notice"), dict) else {}
    nid = _n(doc.get("id")) or _n(n.get("id"))
    low, high = n.get("valueLow"), n.get("valueHigh")
    return {
        "id": nid, "identifier": _n(n.get("identifier")),
        "title": _n(n.get("title")), "description": _n(n.get("description")),
        "buyer": _n(n.get("organisationName")) or _n((doc.get("organisation") or {}).get("name")),
        "type": _n(n.get("type")), "status": _n(n.get("status")),
        "published": _n(n.get("publishedDate")), "approach_market": _n(n.get("approachMarketDate")),
        "deadline": _n(n.get("deadlineDate")), "start": _n(n.get("start")), "end": _n(n.get("end")),
        # THE ZERO-HIGH LAW
        "value": {"low": low, "high": (None if not high else high), "currency": "GBP"},
        "nationwide": n.get("nationwide"),
        "regions": [r.strip() for r in str(n.get("region") or "").split(",") if r.strip()] or None,
        "postcode": _n(n.get("postcode")), "sector": _n(n.get("sector")),
        "procedure_type": _n(n.get("procedureType")),
        "suitable_for_sme": n.get("isSuitableForSme"), "suitable_for_vcse": n.get("isSuitableForVco"),
        "supply_chain": n.get("supplyChain"),
        "cpv": [{"code": c.get("code"), "description": _n(c.get("description"))}
                for c in (doc.get("cpvCodes") or []) if isinstance(c, dict)],
        "awards": [_award(a) for a in (doc.get("awards") or []) if isinstance(a, dict)],
        "additional_details": [{"description": _n(d.get("description")), "data_type": _n(d.get("dataType")),
                                "mime_type": _n(d.get("mimeType"))}
                               for d in (doc.get("additionalDetails") or []) if isinstance(d, dict)],
        # THE PII LAW reaches into the version history: changedByUser is a person's email address
        "published_version": [{k: v for k, v in pv.items() if k != "changedByUser"}
                              for pv in (doc.get("publishedVersion") or []) if isinstance(pv, dict)],
        "withdrawn_date": _n(doc.get("withdrawnDate")), "withdrawn_reason": _n(doc.get("withdrawnReason")),
        "last_updated": _n(doc.get("lastUpdatedDate")),
        "url": f"{_BASE}/notice/{nid}",
    }


def parse_ocds_releases(doc):
    """the OCDS releases package -> {rows[], count, next_cursor} (flattened; supplier party ids
    "GB-COH-<n>" read into ch_number)"""
    rows = []
    for r in (doc.get("releases") or []):
        if not isinstance(r, dict):
            continue
        tender = r.get("tender") if isinstance(r.get("tender"), dict) else {}
        cls = tender.get("classification") if isinstance(tender.get("classification"), dict) else {}
        items = tender.get("items") if isinstance(tender.get("items"), list) else []
        regions = sorted({a.get("region") for it in items if isinstance(it, dict)
                          for a in (it.get("deliveryAddresses") or []) if isinstance(a, dict) and a.get("region")})
        buyer = r.get("buyer") if isinstance(r.get("buyer"), dict) else {}
        parties = []
        for p in r.get("parties") or []:
            if not isinstance(p, dict):
                continue
            idn = p.get("identifier") if isinstance(p.get("identifier"), dict) else {}
            pid = _n(p.get("id")) or ""
            parties.append({"id": pid or None, "name": _n(p.get("name")), "roles": p.get("roles") or [],
                            "scheme": _n(idn.get("scheme")), "identifier": _n(idn.get("id")),
                            "legal_name": _n(idn.get("legalName")),
                            "ch_number": pid.split("GB-COH-", 1)[1] if pid.startswith("GB-COH-") else None})
        awards = []
        for a in r.get("awards") or []:
            if not isinstance(a, dict):
                continue
            sup = []
            for s in a.get("suppliers") or []:
                if isinstance(s, dict):
                    sid = _n(s.get("id")) or ""
                    sup.append({"name": _n(s.get("name")), "party_id": sid or None,
                                "ch_number": sid.split("GB-COH-", 1)[1] if sid.startswith("GB-COH-") else None})
            awards.append({"id": _n(a.get("id")), "status": _n(a.get("status")), "date": _n(a.get("date")),
                           "date_published": _n(a.get("datePublished")), "value": _value(a.get("value")),
                           "suppliers": sup, "contract_period": a.get("contractPeriod") or None,
                           "documents": [{"document_type": _n(d.get("documentType")), "url": _n(d.get("url")),
                                          "format": _n(d.get("format"))}
                                         for d in (a.get("documents") or []) if isinstance(d, dict)]})
        rows.append({
            "ocid": _n(r.get("ocid")), "release_id": _n(r.get("id")), "date": _n(r.get("date")),
            "tags": r.get("tag") or [], "initiation_type": _n(r.get("initiationType")),
            "tender": {"id": _n(tender.get("id")), "title": _n(tender.get("title")),
                       "description": _n(tender.get("description")), "status": _n(tender.get("status")),
                       "value": _value(tender.get("value")), "regions": regions or None,
                       "cpv": {"code": _n(cls.get("id")), "description": _n(cls.get("description"))},
                       "main_category": _n(tender.get("mainProcurementCategory")),
                       "method": _n(tender.get("procurementMethod")),
                       "method_details": _n(tender.get("procurementMethodDetails")),
                       "suitability": tender.get("suitability") or None,
                       "tender_period": tender.get("tenderPeriod") or None,
                       "contract_period": tender.get("contractPeriod") or None},
            "buyer": {"name": _n(buyer.get("name")), "id": _n(buyer.get("id"))},
            "parties": parties, "awards": awards,
        })
    nxt = (doc.get("links") or {}).get("next") or ""
    cursor = nxt.split("cursor=", 1)[1].split("&", 1)[0] if "cursor=" in nxt else None
    return {"rows": rows, "count": len(rows), "next_cursor": cursor}


# ---- raw lanes ----

def _bootstrap(cache):
    """GET /Search (never cached) -> (cookie header, form_token)"""
    from ..transport import call_provider
    r = call_provider(provider, "form", {}, cache=cache, no_cache=True)
    tok = parse_form_token(r["data"] or "")
    cookie = cookie_header(r.get("set_cookie"))
    if not tok or not cookie:
        raise SdkError("upstream_unavailable", provider="gb_cf",
                       detail="the /Search bootstrap did not yield the form token and the session cookie "
                              "(the page shape may have changed) — re-probe before re-pinning")
    return cookie, tok, r


def _post_search(cache, no_cache, fields, metas):
    """POST /Search with a fresh pairing; on a fault page (or a bounce back to the form) the
    flow is re-played once — THE SINGLE-USE TOKEN LAW"""
    from ..transport import call_provider
    for attempt in (1, 2):
        cookie, tok, bm = _bootstrap(None if attempt == 2 else cache)
        metas.append(bm)
        r = call_provider(provider, "search", {**fields, "form_token": tok}, cache=None, no_cache=True,
                          extra_headers={"Cookie": cookie})
        metas.append(r)
        text = r["data"] or ""
        parsed = parse_search_results(text)
        if parsed["total"] is not None and not is_fault_page(text):
            return cookie, text, parsed
    raise SdkError("upstream_unavailable", provider="gb_cf",
                   detail="the Contracts Finder search faulted twice on fresh tokens (the syserror/fault "
                          "page, or a bounce back to the form) — the flow may have changed; re-probe "
                          "before re-pinning")


def _stages(stage):
    stages = [stage] if isinstance(stage, str) else list(stage or [])
    flags = []
    for s in stages or list(_DEFAULT_STAGES):
        if s not in _STAGES:
            raise SdkError("usage_error", provider="gb_cf",
                           detail=f"stage takes {'|'.join(_STAGES)}, got {s!r}")
        if _STAGES[s] not in flags:
            flags.append(_STAGES[s])
    return (stages or list(_DEFAULT_STAGES)), flags


def notices_raw(keywords, *, stage=None, page=1, limit=_PAGE_SIZE, cache=None, no_cache=False):
    """-> {total, page, pages, count, rows, params, _meta}. The site's own keyword search, played
    statelessly (THE SESSION LAW): bootstrap token+cookie, POST /Search (page 1 comes back on the
    redirect), deeper pages via GET /Search/Results?page=N on the same cookie. The parsed page is
    cached under the criteria + page for 15 minutes — a second call does zero network work."""
    kw = str(keywords or "").strip()
    if not kw:
        raise SdkError("usage_error", provider="gb_cf",
                       detail="--keywords is required and must be non-empty (THE EMPTY-KEYWORD FAULT LAW: an "
                              "empty field faults the search engine, it does not answer zero rows); the site's "
                              "grammar rides verbatim — space = OR, `+` = AND, quotes = phrase")
    stages, flags = _stages(stage)
    try:
        pg, lim = int(page), int(limit)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="gb_cf",
                       detail=f"page must be an integer >= 1 and limit an integer 1-{_PAGE_SIZE}, got "
                              f"page={page!r} limit={limit!r}")
    if pg < 1:
        raise SdkError("usage_error", provider="gb_cf", detail=f"page must be >= 1 (1-based), got {page!r}")
    if not 1 <= lim <= _PAGE_SIZE:
        raise SdkError("usage_error", provider="gb_cf",
                       detail=f"limit must be 1-{_PAGE_SIZE} (the upstream serves {_PAGE_SIZE} rows per page), "
                              f"got {limit!r}")
    params = {"keywords": kw, "stage": stages, "page": pg, "limit": lim}
    key = "notices|" + "|".join((kw, ",".join(flags), str(pg), str(lim)))
    if not no_cache and cache is not None:
        hit = cache.get("gb_cf", key, _SEARCH_TTL)
        if hit:
            return {**hit["payload"], "params": params,
                    "_meta": [{"ok": True, "data": None, "from_cache": True,
                               "fetched_at": hit["fetched_at_iso"], "provider": "gb_cf"}]}
    fields = {"keywords": kw, "location": "all_locations", "regions[]": "", "postcode": "",
              "postcode_distance_select": "5 miles", "postcode_distance": "5", "adv_search": ""}
    for f in flags:
        fields[f] = "1"
    metas = []
    cookie, _text1, parsed = _post_search(cache, no_cache, fields, metas)
    if pg > 1:
        from ..transport import call_provider
        r = call_provider(provider, "results", {"page": pg}, cache=None, no_cache=True,
                          extra_headers={"Cookie": cookie})
        metas.append(r)
        text = r["data"] or ""
        if is_fault_page(text) or parse_search_results(text)["total"] is None:
            raise SdkError("upstream_unavailable", provider="gb_cf",
                           detail=f"the results page for page {pg} did not answer a result count on the "
                                  f"search session — re-probe before re-pinning")
        parsed = parse_search_results(text)
    total = parsed["total"]
    pages = parsed["last_page"] or (-(-total // _PAGE_SIZE) if total else 0)
    out = {"total": total, "page": pg, "pages": pages, "page_size": len(parsed["rows"]),
           "count": len(parsed["rows"][:lim]), "rows": parsed["rows"][:lim]}
    if cache is not None and not no_cache:
        cache.set("gb_cf", key, out, _SEARCH_TTL)
    return {**out, "params": params, "_meta": metas}


def notice_raw(notice_id, *, cache=None, no_cache=False):
    """-> {id, notice, params, _meta}. THE NOTICE LAW: the v2 detail lane; an unknown GUID is the
    op's declared notFound (HTTP 400 NotFound 3006)."""
    from ..transport import call_provider
    nid = _guid(notice_id)
    r = call_provider(provider, "notice", {"notice_id": nid}, cache=cache, no_cache=no_cache)
    doc = r["data"]
    if not isinstance(doc, dict) or not isinstance(doc.get("notice"), dict):
        raise SdkError("upstream_unavailable", provider="gb_cf",
                       detail="the Contracts Finder notice answer is not the expected {id, notice, awards} document")
    return {"id": nid, "notice": parse_notice(doc), "params": {"id": nid}, "_meta": r}


def _cursor(value):
    cur = str(value or "").strip()
    if not cur:
        return None
    try:
        decoded = base64.b64decode(cur + "=" * (-len(cur) % 4)).decode("utf-8")
    except (ValueError, UnicodeDecodeError):
        decoded = ""
    if "nextCursor=" not in decoded:
        raise SdkError("usage_error", provider="gb_cf",
                       detail="cursor takes the base64 token of a previous answer's next_cursor verbatim "
                              "(THE CURSOR LAW: anything else answers HTTP 400 [cursor must match returned "
                              "nextCursor from previous request and be consistent with the request])")
    return cur


def ocds_releases_raw(published_from=None, published_to=None, *, stage=None, limit=100, cursor=None,
                      cache=None, no_cache=False):
    """-> {count, next_cursor, rows, params, _meta}. THE OCDS WINDOW LAW + THE CURSOR LAW: a
    publication window (strict UTC instants), optional stage filter, 1–100 releases per call,
    newest first, walked with the returned cursor."""
    from ..transport import call_provider
    pf, pt = _iso_dt(published_from, "published_from"), _iso_dt(published_to, "published_to")
    cur = _cursor(cursor)
    if pf and pt and pf > pt:
        raise SdkError("usage_error", provider="gb_cf",
                       detail=f"published_from ({pf}) is after published_to ({pt}) — the upstream answers "
                              f"an empty package to a reversed window, the SDK refuses it before the wire")
    if not pf and not pt and not cur:
        raise SdkError("usage_error", provider="gb_cf",
                       detail="give --published-from and/or --published-to (UTC instants "
                              "YYYY-MM-DDThh:mm:ssZ), or --cursor — with no bound the register answers from "
                              "now on and an unbounded walk is not a search")
    stages = [stage] if isinstance(stage, str) else list(stage or [])
    for s in stages:
        if s not in _OCDS_STAGES:
            raise SdkError("usage_error", provider="gb_cf",
                           detail=f"stage takes {'|'.join(_OCDS_STAGES)} (the OCDS release tags), got {s!r}")
    try:
        lim = int(limit)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="gb_cf", detail=f"limit must be an integer 1-100, got {limit!r}")
    if not 1 <= lim <= 100:
        raise SdkError("usage_error", provider="gb_cf",
                       detail="limit must be 1-100 (the upstream answers HTTP 400 [limit must be a number "
                              "greater than 0 and maximum is 100] beyond it)")
    params = {"publishedFrom": pf, "publishedTo": pt, "stages": ",".join(stages) or None,
              "limit": lim, "cursor": cur}
    r = call_provider(provider, "ocds", params, cache=cache, no_cache=no_cache)
    doc = r["data"]
    if not isinstance(doc, dict) or not isinstance(doc.get("releases"), list):
        raise SdkError("upstream_unavailable", provider="gb_cf",
                       detail="the Contracts Finder OCDS answer is not the expected releases package")
    parsed = parse_ocds_releases(doc)
    return {**parsed, "params": {k: v for k, v in params.items() if v is not None}, "_meta": r}

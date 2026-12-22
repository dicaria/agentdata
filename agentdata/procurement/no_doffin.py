"""no_doffin — DOFFIN, Norway's national register of public procurement notices (api.doffin.no;
keyless; published by the Norwegian Agency for Public and Financial Management, DFO).

procurement faces (0.3.111 = batch E45; admitted from research booklet 777, re-probed live
2026-12-16, tmp/probe-procurement-03111/ probe2 + probe3 — the SPA bundle read first, then the API).

Two faces:
  * `no_doffin_search --search bygg` — the search lane.
  * `no_doffin_notice --id 2024-111295` — the single-notice card lane.

THE BUNDLE-IS-THE-CONTRACT LAW: the SPA (doffin.anskaffelser.no, bundle index-*.js) builds the
search request as {numHitsPerPage, page, searchString, sortBy, facets:{<axis>:{checkedItems:[]},
publicationDate:{from,to}}} against https://api.doffin.no/webclient/api/v2/search-api/search and
reads one notice from .../notices-api/notices/{id}. The research booklet had sent `searchText`,
which the API does not know: THE DEAD-KEY LAW — an unknown body key is silently ignored
(`{"searchText":"bygg"}` answers byte-identical to `{}`), so the booklet's "162,530 hits for
bygg" was the whole register (162,832 on 2026-12-16). The real key `searchString` filters:
bygg 56,488 / vei 23,371 / sykepleie 306 / a nonsense word 0 (HTTP 200, hits []).

THE PAGE-SIZE LAW: the page size is `numHitsPerPage` and every value 1..1000 is honoured (1, 5,
10, 20, 50, 100, 200, 500, 1000 measured); the booklet's "size fixed at 10" was the default for
an unknown key. `page` is 1-based (page 2 at size 20 answers a disjoint page).

THE THOUSAND-HIT CAP LAW: page x numHitsPerPage must stay <= numHitsAccessible (1,000): page 51
at size 20 answers HTTP 400 {"reason": "Unable to access more than the top 1000 hits, please
lower either the page or numHitsPerPage parameters."}. page 0 / -1, an unknown sortBy and an
unknown facet value also answer 400 with an EMPTY body — every one of them is walled locally,
before the wire.

THE FACET-VOCABULARY LAW: every search answer carries the whole facet vocabulary with counts —
status 4 (EXPIRED 80,018 / AWARDED 7,620 / CANCELLED 2,068 / ACTIVE 1,273), type 13, locations 91,
contractNature 3 (SERVICES / SUPPLIES / WORKS), procurementStrategicLabels 3 — and cpvCode 6,961
items unfiltered (4,445 of them on the 'bygg' answer), which is what makes a ONE-hit answer
124 KB, the ten-hit 'bygg' answer 142 KB and the unfiltered ten-hit answer 219 KB (archived
doffin_search_*.json). The face returns a summary (the axes and their leading items) and never the
6,961-line CPV list. Filters ride `facets.<axis>.checkedItems`
(status / type / contractNature / procurementStrategicLabels / cpvCodesId / location / buyer) and
`facets.publicationDate` {from, to}; all measured live (status=ACTIVE narrows 23,371 to 214).

THE SORT LAW: sortBy is a closed set of six (RELEVANCE / PUBLICATION_DATE_DESC /
PUBLICATION_DATE_ASC / DEADLINE / ESTIMATED_VALUE_ASC / ESTIMATED_VALUE_DESC), read from the
SPA's own selector.

THE NOTICE LAW: the notice card carries what the search row has not — awardedNames (the
winners), allReceivedTenders, tedId, direct / parent CPV codes and lotsNumber. The `eform` tree
(the structured form with the buyer's named contact points) is not returned; `description` is.
An unknown id answers a clean 404 with an empty body.

Robots (read in full, 2026-12-16, before any call): api.doffin.no/robots.txt is a 404 JSON shell
("Resource not found") = no rules; doffin.anskaffelser.no is `User-agent: *` / `Disallow:` (empty
= allow all). No Crawl-delay on either host -> 1 rps, burst 2.
TTL: search 1 hour (the register changes daily), notice 30 days (a published notice is history).
"""
import datetime
import re

from ..errors import SdkError

_BASE = "https://api.doffin.no"
_SORTS = {
    "relevance": "RELEVANCE",
    "published_desc": "PUBLICATION_DATE_DESC",
    "published_asc": "PUBLICATION_DATE_ASC",
    "deadline": "DEADLINE",
    "value_asc": "ESTIMATED_VALUE_ASC",
    "value_desc": "ESTIMATED_VALUE_DESC",
}
_STATUSES = ("ACTIVE", "EXPIRED", "AWARDED", "CANCELLED")
_TYPES = ("PLANNING", "NOTICE_ON_BUYER_PROFILE", "ADVISORY_NOTICE", "COMPETITION",
          "QUALIFICATION_SCHEME", "PRE_ANNOUNCEMENT", "ANNOUNCEMENT_OF_COMPETITION",
          "DYNAMIC_PURCHASING_SCHEME", "RESULT", "ANNOUNCEMENT_OF_INTENT",
          "ANNOUNCEMENT_OF_CONCLUSION_OF_CONTRACT", "CHANGE_OF_CONCLUSION_OF_CONTRACT",
          "CANCELLED_OR_MISSING_CONCLUSION_OF_CONTRACT")
_NATURES = ("WORKS", "SUPPLIES", "SERVICES")
_STRATEGIC = ("ENVIRONMENT_PROCUREMENT", "SOCIAL_PROCUREMENT", "INNOVATIVE_PROCUREMENT")
_AXES_OUT = {"status": "status", "type": "type", "locations": "locations",
             "contractNature": "contract_nature", "procurementStrategicLabels": "strategic_labels",
             "cpvCode": "cpv"}
_LIMIT_CAP = 200        # the page size sent upstream (1..1000 is honoured; 200 keeps the answer near 350 KB)
_ACCESS_CAP = 1000      # the upstream's accessible window
_SUMMARY_ITEMS = 12     # leading facet items echoed per axis
_CPV_RE = re.compile(r"^\d{8}$")
_NOTICE_ID_RE = re.compile(r"^\d{4}-\d{6}$")
_LOCATION_RE = re.compile(r"^[A-Za-z0-9]{2,8}$")
_BUYER_ID_RE = re.compile(r"^[0-9a-f]{16,64}$")

provider = {
    "id": "no_doffin",
    "baseUrl": _BASE,
    "rate": {"rps": 1, "burst": 2},
    "ops": {
        # POST read semantics: the request IS the JSON body the SPA builds (no query string)
        "search": {"path": "/webclient/api/v2/search-api/search", "method": "POST", "idempotent": True,
                   "ttl": 3600, "timeout": 90.0},
        "notice": {"path": "/webclient/api/v2/notices-api/notices/{notice_id}", "notFound": [404],
                   "ttl": 30 * 86400, "timeout": 60.0},
    },
    "ttl": {},
}


def _n(v):
    """A missing value arrives as null or as '' — both normalize to null."""
    return None if v is None or (isinstance(v, str) and not v.strip()) else v


def _codes(values, allowed, what):
    """A closed-set multi-value argument -> the upstream's verbatim codes (unique, order kept)."""
    if values is None:
        return []
    values = [values] if isinstance(values, str) else list(values)
    out = []
    for v in values:
        s = str(v or "").strip().upper()
        if s not in allowed:
            raise SdkError("usage_error", provider="no_doffin",
                           detail=f"{what} takes {'|'.join(allowed)}, got {v!r}")
        if s not in out:
            out.append(s)
    return out


def _one(value, pattern, what):
    s = str(value or "").strip()
    if not pattern.fullmatch(s):
        raise SdkError("usage_error", provider="no_doffin", detail=f"{what} takes a DOFFIN {what} only, got {value!r}")
    return s


def _date(value, what):
    s = str(value or "").strip()
    if s:
        try:
            if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", s):
                raise ValueError(s)
            datetime.date.fromisoformat(s)           # 2026-13-01 is not a date either
        except ValueError:
            raise SdkError("usage_error", provider="no_doffin",
                           detail=f"{what} takes a calendar date as YYYY-MM-DD, got {value!r}")
    return s or None


def _page_size(limit, page):
    """THE PAGE-SIZE LAW + THE THOUSAND-HIT CAP LAW, both walled before the wire."""
    try:
        lim, pg = int(limit), int(page)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="no_doffin",
                       detail=f"limit must be an integer 1-{_LIMIT_CAP} and page an integer >= 1, "
                              f"got limit={limit!r} page={page!r}")
    if not 1 <= lim <= _LIMIT_CAP:
        raise SdkError("usage_error", provider="no_doffin",
                       detail=f"limit must be 1-{_LIMIT_CAP} (the page size sent upstream), got {limit!r}")
    if pg < 1:
        raise SdkError("usage_error", provider="no_doffin",
                       detail=f"page must be >= 1 (the upstream is 1-based; 0 answers a bare 400), got {page!r}")
    if pg * lim > _ACCESS_CAP:
        raise SdkError("usage_error", provider="no_doffin",
                       detail=f"page {pg} x limit {lim} = {pg * lim} exceeds the upstream's 1,000-hit accessible "
                              f"window — narrow the search or add a filter instead of paging deeper "
                              f"(the upstream answers HTTP 400 beyond it)")
    return lim, pg


def _facets(status, notice_type, contract_nature, strategic, cpv, location, buyer_id, published_from,
            published_to):
    """The SPA's own facets block — an axis the caller did not use is an empty checkedItems list."""
    if published_from and published_to and published_from > published_to:
        raise SdkError("usage_error", provider="no_doffin",
                       detail=f"published_from ({published_from}) is after published_to ({published_to})")
    return {
        "cpvCodesLabel": {"checkedItems": []},
        "cpvCodesId": {"checkedItems": [cpv] if cpv else []},
        "type": {"checkedItems": notice_type},
        "status": {"checkedItems": status},
        "contractNature": {"checkedItems": contract_nature},
        "procurementStrategicLabels": {"checkedItems": strategic},
        "publicationDate": {"from": published_from, "to": published_to},
        "location": {"checkedItems": [location] if location else []},
        "buyer": {"checkedItems": [buyer_id] if buyer_id else []},
        "winner": {"checkedItems": []},
    }


def _buyers(hit):
    out, seen = [], set()
    for b in hit.get("buyer") or []:
        if not isinstance(b, dict):
            continue
        key = (b.get("id"), b.get("organizationId"), b.get("name"))
        if key not in seen:
            seen.add(key)
            out.append({"id": b.get("id"), "organization_id": _n(b.get("organizationId")),
                        "name": _n(b.get("name"))})
    return out


def _value(v):
    if not isinstance(v, dict):
        return None
    return {"currency": _n(v.get("currencyCode")), "amount": v.get("amount")}


def _hit(hit, full):
    """One search hit -> a row. THE LEAN-DEFAULT LAW: a 200-char excerpt; --full adds the description."""
    row = {"id": hit.get("id"), "heading": _n(hit.get("heading")), "buyer": _buyers(hit),
           "type": _n(hit.get("type")), "all_types": hit.get("allTypes") or [],
           "status": _n(hit.get("status")), "published": _n(hit.get("publicationDate")),
           "issue_date": _n(hit.get("issueDate")), "deadline": _n(hit.get("deadline")),
           "value": _value(hit.get("estimatedValue")), "location_ids": hit.get("locationId") or [],
           "place_of_performance": hit.get("placeOfPerformance") or [],
           "sent_to_ted": bool(hit.get("sentToTed")),
           "strategic_labels": hit.get("procurementStrategicLabels") or []}
    if full:
        row["description"] = _n(hit.get("description"))
    else:
        text = " ".join(str(hit.get("description") or "").split())
        row["excerpt"] = (text[:200] + "…") if len(text) > 200 else (text or None)
    return row


def _facet_summary(facets):
    """The axes with their item counts and their leading items — never the 6,961-line CPV list."""
    out = {}
    for axis, block in (facets or {}).items():
        items = block.get("items") if isinstance(block, dict) else block
        if not isinstance(items, list):
            continue
        items = [x for x in items if isinstance(x, dict)]
        out[_AXES_OUT.get(axis, axis)] = {
            "distinct": len(items),
            "top": [{"id": x.get("id"), "total": x.get("total")} for x in items[:_SUMMARY_ITEMS]],
        }
    return out


def search_raw(search=None, *, page=1, limit=20, sort="relevance", status=None, notice_type=None,
               contract_nature=None, strategic=None, cpv=None, location=None, buyer_id=None,
               published_from=None, published_to=None, full=False, cache=None, no_cache=False):
    """-> {total, accessible, page, pages, count, limit_applied, full, rows, facets, params, _meta}.
    The search lane: text (searchString), the published-date window and the SPA's facet filters,
    paged by page x limit inside the upstream's 1,000-hit accessible window. `limit` is a ceiling
    the face keeps even if the upstream over-delivers."""
    from ..transport import call_provider

    lim, pg = _page_size(limit, page)
    srt = str(sort or "relevance").strip().lower()
    if srt not in _SORTS:
        raise SdkError("usage_error", provider="no_doffin",
                       detail=f"sort takes {'|'.join(_SORTS)}, got {sort!r}")
    pf, pt = _date(published_from, "published_from"), _date(published_to, "published_to")
    st = _codes(status, _STATUSES, "status")
    ty = _codes(notice_type, _TYPES, "notice_type")
    na = _codes(contract_nature, _NATURES, "contract_nature")
    sg = _codes(strategic, _STRATEGIC, "strategic")
    cv = _one(cpv, _CPV_RE, "cpv code (8 digits)") if cpv else None
    lo = _one(location, _LOCATION_RE, "location code (e.g. NO03, anyw)") if location else None
    by = _one(buyer_id, _BUYER_ID_RE, "buyer id") if buyer_id else None
    facets = _facets(st, ty, na, sg, cv, lo, by, pf, pt)
    body = {"numHitsPerPage": lim, "page": pg, "searchString": str(search or ""),
            "sortBy": _SORTS[srt], "facets": facets}
    r = call_provider(provider, "search", body, cache=cache, no_cache=no_cache)
    data = r["data"]
    if not isinstance(data, dict) or not isinstance(data.get("hits"), list):
        raise SdkError("upstream_unavailable", provider="no_doffin",
                       detail="the DOFFIN search answer is not the expected {numHitsTotal, hits, facets} document")
    hits = [x for x in data["hits"] if isinstance(x, dict)][:lim]
    total = int(data.get("numHitsTotal") or 0)
    accessible = int(data.get("numHitsAccessible") or 0)
    window = min(total, accessible)
    return {"total": total, "accessible": accessible, "page": pg,
            "pages": -(-window // lim), "count": len(hits), "limit_applied": lim, "full": bool(full),
            "rows": [_hit(x, full) for x in hits], "facets": _facet_summary(data.get("facets")),
            "params": {"search": str(search or ""), "page": pg, "limit": lim, "sort": srt,
                       "status": st, "notice_type": ty, "contract_nature": na, "strategic": sg,
                       "cpv": cv, "location": lo, "buyer_id": by,
                       "published_from": pf, "published_to": pt, "full": bool(full)},
            "_meta": r}


def _notice(data):
    core = data.get("core") if isinstance(data.get("core"), dict) else {}
    value = core.get("estimatedValue") if isinstance(core.get("estimatedValue"), dict) else {}
    buyers, seen = [], set()
    for b in data.get("buyer") or []:
        if isinstance(b, dict) and (b.get("id"), b.get("name")) not in seen:
            seen.add((b.get("id"), b.get("name")))
            buyers.append({"id": _n(b.get("id")), "name": _n(b.get("name"))})
    return {"id": data.get("id"), "heading": _n(data.get("heading")), "description": _n(data.get("description")),
            "buyer": buyers, "notice_type": _n(data.get("noticeType")), "all_types": data.get("allTypes") or [],
            "status": _n(data.get("noticeStatus")),
            "cpv": {"all": data.get("allCpvCodes") or [], "direct": data.get("directCpvCodes") or [],
                    "parent": data.get("parentCpvCodes") or []},
            "awarded": data.get("awardedNames") or [],
            "tenders_received": [{"type": t.get("type"), "total": t.get("total")}
                                 for t in (data.get("allReceivedTenders") or []) if isinstance(t, dict)],
            "value": {"amount": value.get("amount"), "currency": value.get("code"),
                      "text": _n(value.get("fullLocalizedText"))},
            "main_activity": _n(core.get("mainActivity")), "ted_id": _n(data.get("tedId")),
            "sent_to_ted": bool(data.get("sentToTed")), "lots_number": data.get("lotsNumber"),
            "issued": _n(data.get("issueDate")), "published": _n(data.get("publicationDate")),
            "deadline": _n(data.get("deadline")),
            "qualification_deadline": _n(data.get("qualificationDeadline")),
            "location_ids": data.get("locationId") or [],
            "place_of_performance": data.get("placeOfPerformance") or [],
            "documents_url": _n(data.get("competitionDocsUrl")),
            "limited_data": bool(data.get("limitedDataFlag")),
            "timeline": [{"id": t.get("id"), "types": t.get("allType") or [],
                          "published": _n(t.get("publicationDate")), "selected": bool(t.get("selectedNotice"))}
                         for t in (data.get("procurementTimeline") or []) if isinstance(t, dict)],
            "strategic_labels": data.get("procurementStrategicLabels") or []}


def notice_raw(notice_id, *, cache=None, no_cache=False):
    """-> {id, card, params, _meta}. The single-notice card (THE NOTICE LAW): winners, tenders
    received, TED id and the CPV code family. An unknown id answers a clean 404 -> not-found."""
    from ..transport import call_provider

    nid = str(notice_id or "").strip()
    if not nid:
        raise SdkError("usage_error", provider="no_doffin",
                       detail="no_doffin_notice requires --id (the notice id of a search row, e.g. 2024-111295)")
    nid = _one(nid, _NOTICE_ID_RE, "notice id (e.g. 2024-111295)")
    r = call_provider(provider, "notice", {"notice_id": nid}, cache=cache, no_cache=no_cache)
    data = r["data"]
    if not isinstance(data, dict) or not data.get("id"):
        raise SdkError("upstream_unavailable", provider="no_doffin",
                       detail="the DOFFIN notice answer is not the expected notice document")
    return {"id": data.get("id"), "card": _notice(data), "params": {"id": nid}, "_meta": r}

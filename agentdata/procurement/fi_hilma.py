"""fi_hilma — Hilma, Finland's national public procurement notice service (hankintailmoitukset.fi;
keyless), through the site's own search proxy.

procurement face (0.3.111 = batch E45; admitted from research booklet 781, re-probed live
2026-12-16, tmp/probe-procurement-03111/ probe6 + probe7 + probe8 + probe15).

`fi_hilma_notices --search sairaanhoito --kind contract_award`

THE AZURE-PROXY LAW: @odata.context names the backend — an Azure AI Search index
(hns-hilma-prod-search.search.windows.net / indexes('eformnotices-v2')). The endpoint is an OData
front of that index: the full-text term is `search=`, and $filter / $skip / $orderby / $top /
$select / $count are OData query options. The research booklet had recorded "$filter / $skip /
$orderby silently ignored — a sample face, no paging, no filter"; on 2026-12-16 $skip=100 answers
a disjoint page, $orderby=datePublished desc puts the newest notice (2026-201094, 2026-12-16)
first, and $filter on a real field narrows the corpus (mainType eq 'ContractAwardNotices' -> 45,263
of 165,441). An unknown $filter field is an HTTP 400, not a silent pass — the booklet's filters
had named fields that do not exist.

THE DEAD-KEY LAW: an unknown NON-$ key is ignored without a word (searchText / q / searchWord /
noticeType all answer the unfiltered page, byte-identical), so a caller that guesses a key gets the
whole corpus back and cannot tell. The face sends only measured keys.

THE TOP-LAW: $top is capped at 1,000 — beyond it the proxy answers 1,000 rows plus an
@odata.nextLink that names the upstream's INTERNAL search.windows.net endpoint; the face never
follows it (that host is not a public door) and pages with $skip instead. $skip is capped at
100,000 (100,001 answers 400).

THE SELECT LAW: an unselected row carries 86 fields — a 20-row unselected answer is 156 KB and
1,000 rows 8.9 MB (probe6; archived hilma_top5_full.json). The face's 23-field select is about
800 B a row (20 rows: 16 KB, archived hilma_sdk_1_lean.json); --full selects 57 fields, and one
award of ten lots is 27 KB even then (archived hilma_sdk_3_full.json). One unknown field name in
$select answers 400 — both lists are validated live through the SDK's own channel (probe18: every
selected field is present in the raw row). The research booklet had counted "90+ keys".

THE WALL LAW: script-like search text is stopped by the upstream's firewall (HTTP 406 "Blocked by
firewall") and semantic queryType is not enabled (400); the face sends queryType never, so plain
terms stay plain and Lucene syntax is not a public surface of the face.

THE WINNERS-STRING LAW: an award notice names its winners in ONE string, "Name (business id)//
Name (business id)//..." — e.g. 'Symbolon Oy (2337340-8)//Tampereen työvalmennussäätiö Syke
(FI24441089)//...' — empty when the award names none (18 of the newest 200). The face parses it
into winners[{name, business_id}]; the buyer's organisationNationalRegistrationNumber is the
Finnish Business ID (Y-tunnus, e.g. 3221340-6), the join key onto the BIS register.

THE KIND LAW: six notice kinds make up the 165,441 notices — ContractNotices 98,405 /
ContractAwardNotices 45,263 / PriorInformationNotices 19,255 / ProcurementPlan 1,302 /
Modification 1,016 / NationalNotices 200 (counts measured with $count + $filter, probe8; the
first five sum to 165,241, and probe8's list of guessed kind names had missed the sixth — the
complement filter `mainType ne ...` x5 answered exactly 200 NationalNotices, type code 9904,
document ids OLD-*, probe15). The lesson rides with the law: a vocabulary is measured by its
complement, not by the names one thinks to ask for.

THE ABSENT-FIELD LAW: a title that does not exist in a language arrives as "" (titleSv on 193 of
200 rows, null on 6) — both normalize to null. Amounts are as published: a few awards carry
9,999,999 (1 of the newest 200), which the face passes through verbatim.

Robots (read in full, 2026-12-16, before any call): www.hankintailmoitukset.fi/robots.txt is a
404 JSON shell ("Resource not found") = no rules. No Crawl-delay -> 1 rps, burst 2. TTL: 1 hour.
"""
import datetime
import re

from ..errors import SdkError

_BASE = "https://www.hankintailmoitukset.fi"
_KINDS = {
    "contract_notice": "ContractNotices",
    "contract_award": "ContractAwardNotices",
    "prior_information": "PriorInformationNotices",
    "modification": "Modification",
    "procurement_plan": "ProcurementPlan",
    "national_notice": "NationalNotices",      # probe15: the sixth kind (200 notices), found by complement
}
_SORTS = {
    "published_desc": "datePublished desc",
    "published_asc": "datePublished asc",
    "deadline_asc": "deadline asc",
    "value_desc": "noticeResultTotalAmount desc",
}
_LEAN = ("id,noticeNumber,eFormsId,datePublished,deadline,mainType,type,titleFi,titleSv,titleEn,"
         "organisationNameFi,organisationNationalRegistrationNumber,estimatedValue,currency,"
         "winnerOrganisations,noticeResultTotalAmount,noticeResultTotalAmountCurrency,tedPublicationId,"
         "isEForms,isCancelled,isCorrigendum,includesFrameworkAgreement,procurementTypeCode")
_FULL_EXTRA = (
    "fullEFormsId,titleOther,descriptionFi,descriptionSv,descriptionEn,descriptionOther,"
    "organisationNameSv,organisationNameEn,organisationAddress,organisationNutsCode,nutsCodes,"
    "expirationDate,dateModified,isNationalProcurement,isEuProcurement,isNationalSmallValueProcurement,"
    "isPlan,isPrivateSmallValueProcurement,procurementDocumentsUrl,howManyOpportunitiesIsEstimated,"
    "lowCarbon,circularEconomy,biodiversity,sustainableFoodProduction,listedGreenCriteriaUsed,"
    "justWorkingConditions,employmentCondition,codeOfConduct,innovationConsidered,"
    "solutionNewToBuyer,solutionNewToMarketOrIndustry,smeParticipationConsidered,endUserInvolved,lots")
_STRATEGIC = ("lowCarbon", "circularEconomy", "biodiversity", "sustainableFoodProduction",
              "listedGreenCriteriaUsed", "justWorkingConditions", "employmentCondition", "codeOfConduct",
              "innovationConsidered", "solutionNewToBuyer", "solutionNewToMarketOrIndustry",
              "smeParticipationConsidered", "endUserInvolved")
_LIMIT_CAP = 500         # the upstream allows 1,000; 500 keeps a full answer near 6 MB
_SKIP_CAP = 100000       # the upstream's $skip ceiling
_BUSINESS_ID_RE = re.compile(r"^\d{7}-\d$")
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_WINNER_RE = re.compile(r"^(.*?)\s*\(([^()]*)\)$")
_LOT_OUT = ("id", "procurement_type", "procedure_type", "title_fi", "title_sv", "title_en", "title_other",
            "cpv_codes", "nuts_codes", "description_fi", "description_sv", "description_en", "estimated_value",
            "currency", "award_amount", "award_currency", "tenders_received", "framework_agreement", "expires",
            "deadline", "winners")
_LOT_KEYS = ("id", "procurementTypeCode", "procedureType", "titleFi", "titleSv", "titleEn", "titleOther",
             "cpvCodes", "nutsCodes", "descriptionFi", "descriptionSv", "descriptionEn", "estimatedValue",
             "currency", "lotResultTotalAmount", "lotResultTotalAmountCurrency", "receivedTenderCount",
             "includesFrameworkAgreement", "expirationDate", "deadline", "winnerOrganisations")

provider = {
    "id": "fi_hilma",
    "baseUrl": _BASE,
    "rate": {"rps": 1, "burst": 2},
    "ops": {
        "search": {"path": "/search/eformnotices", "ttl": 3600, "timeout": 120.0},
    },
    "ttl": {},
}


def _lit(value):
    """A caller-supplied string inside a single-quoted OData literal (backslash, then the quote)."""
    s = "".join(ch for ch in str(value) if ch >= " ")
    return "'" + s.replace("\\", "\\\\").replace("'", "\\'") + "'"


def _n(v):
    """THE ABSENT-FIELD LAW: null and '' are both 'absent'."""
    return None if v is None or (isinstance(v, str) and not v.strip()) else v


def _date(value, what):
    s = str(value or "").strip()
    if s:
        try:
            if not _DATE_RE.fullmatch(s):
                raise ValueError(s)
            datetime.date.fromisoformat(s)           # 2026-02-30 is not a date either
        except ValueError:
            raise SdkError("usage_error", provider="fi_hilma",
                           detail=f"{what} takes a calendar date as YYYY-MM-DD, got {value!r}")
    return datetime.date.fromisoformat(s) if s else None


def _slice(limit, offset):
    try:
        lim, off = int(limit), int(offset)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="fi_hilma",
                       detail=f"limit must be an integer 1-{_LIMIT_CAP} and offset an integer >= 0, "
                              f"got limit={limit!r} offset={offset!r}")
    if not 1 <= lim <= _LIMIT_CAP:
        raise SdkError("usage_error", provider="fi_hilma",
                       detail=f"limit must be 1-{_LIMIT_CAP} rows per call, got {limit!r}")
    if not 0 <= off <= _SKIP_CAP:
        raise SdkError("usage_error", provider="fi_hilma",
                       detail=f"offset must be 0-{_SKIP_CAP} (the upstream's $skip ceiling), got {offset!r}")
    return lim, off


def _kinds(kind):
    if kind is None:
        return []
    kinds = [kind] if isinstance(kind, str) else list(kind)
    out = []
    for k in kinds:
        s = str(k or "").strip().lower()
        if s not in _KINDS:
            raise SdkError("usage_error", provider="fi_hilma",
                           detail=f"kind takes {'|'.join(_KINDS)}, got {k!r}")
        if s not in out:
            out.append(s)
    return out


def _stamp(d):
    return d.strftime("%Y-%m-%dT00:00:00Z")


def _filters(kinds, buyer_id, small, framework, national, eu, min_value, published_from, published_to,
             deadline_from):
    """-> (the $filter value or None, the kind echo). Azure Search's OData subset: lowercase
    keywords, single-quoted literals, an unknown field is a 400."""
    parts, echo = [], {}
    names = [_KINDS[k] for k in _kinds(kinds)]
    if names:
        parts.append("(" + " or ".join(f"mainType eq {_lit(x)}" for x in names) + ")")
    bid = str(buyer_id or "").strip()
    if bid:
        if not _BUSINESS_ID_RE.fullmatch(bid):
            raise SdkError("usage_error", provider="fi_hilma",
                           detail=f"buyer_id takes a Finnish Business ID as NNNNNNN-N (e.g. 3221340-6), got {buyer_id!r}")
        parts.append(f"organisationNationalRegistrationNumber eq {_lit(bid)}")
    if small:
        parts.append("isNationalSmallValueProcurement eq true")
    if framework:
        parts.append("includesFrameworkAgreement eq true")
    if national:
        parts.append("isNationalProcurement eq true")
    if eu:
        parts.append("isEuProcurement eq true")
    if min_value is not None:
        try:
            mv = float(min_value)
        except (TypeError, ValueError):
            raise SdkError("usage_error", provider="fi_hilma", detail=f"min_value must be a number, got {min_value!r}")
        if not 0 <= mv < 1e15:
            raise SdkError("usage_error", provider="fi_hilma", detail=f"min_value must be >= 0, got {min_value!r}")
        parts.append(f"estimatedValue ge {int(mv) if mv.is_integer() else mv!r}")
    pf, pt, df = (_date(published_from, "published_from"), _date(published_to, "published_to"),
                  _date(deadline_from, "deadline_from"))
    if pf and pt and pf > pt:
        raise SdkError("usage_error", provider="fi_hilma",
                       detail=f"published_from ({pf}) is after published_to ({pt})")
    if pf:
        parts.append(f"datePublished ge {_stamp(pf)}")
    if pt:
        parts.append(f"datePublished lt {_stamp(pt + datetime.timedelta(days=1))}")   # the whole last day
    if df:
        parts.append(f"deadline ge {_stamp(df)}")
    echo.update({"kinds": names, "buyer_id": bid or None, "small": bool(small), "framework": bool(framework),
                 "national": bool(national), "eu": bool(eu), "min_value": float(min_value) if min_value is not None else None,
                 "published_from": pf.isoformat() if pf else None, "published_to": pt.isoformat() if pt else None,
                 "deadline_from": df.isoformat() if df else None})
    return (" and ".join(parts) or None), echo


def _codes(v):
    v = _n(v)
    return v.split() if isinstance(v, str) else []


def _winners(v):
    """THE WINNERS-STRING LAW: "Name (business id)//Name (business id)" -> a list."""
    out = []
    for part in str(_n(v) or "").split("//"):
        part = part.strip()
        if not part:
            continue
        m = _WINNER_RE.match(part)
        out.append({"name": m.group(1).strip(), "business_id": m.group(2).strip()} if m
                   else {"name": part, "business_id": None})
    return out


def _row(x, full):
    # THE ID LAW: a procurement plan carries neither noticeNumber nor eFormsId — the search
    # document's own id (e.g. OLD-127155) is the last fallback, so a row's id is never null
    nn, eid = _n(x.get("noticeNumber")), _n(x.get("eFormsId"))
    doc_id = _n(x.get("id"))
    row = {"id": nn or eid or doc_id, "document_id": doc_id, "notice_number": nn, "eforms_id": eid,
           "kind": _n(x.get("mainType")),
           "type_code": _n(x.get("type")), "published": _n(x.get("datePublished")), "deadline": _n(x.get("deadline")),
           "title_fi": _n(x.get("titleFi")), "title_sv": _n(x.get("titleSv")), "title_en": _n(x.get("titleEn")),
           "buyer": _n(x.get("organisationNameFi")),
           "buyer_id": _n(x.get("organisationNationalRegistrationNumber")),
           "procurement_type": _n(x.get("procurementTypeCode")),
           "procurement_types": _codes(x.get("procurementTypeCode")), "cpv_codes": _codes(x.get("cpvCodes")),
           "estimated_value": x.get("estimatedValue"), "currency": _n(x.get("currency")),
           "award_amount": x.get("noticeResultTotalAmount"),
           "award_currency": _n(x.get("noticeResultTotalAmountCurrency")),
           "winners": _winners(x.get("winnerOrganisations")), "ted_id": _n(x.get("tedPublicationId")),
           "is_eforms": bool(x.get("isEForms")), "is_cancelled": bool(x.get("isCancelled")),
           "is_corrigendum": bool(x.get("isCorrigendum")),
           "framework_agreement": bool(x.get("includesFrameworkAgreement"))}
    if not full:
        return row
    row.update({"full_eforms_id": _n(x.get("fullEFormsId")), "title_other": _n(x.get("titleOther")),
                "description_fi": _n(x.get("descriptionFi")), "description_sv": _n(x.get("descriptionSv")),
                "description_en": _n(x.get("descriptionEn")), "description_other": _n(x.get("descriptionOther")),
                "buyer_sv": _n(x.get("organisationNameSv")), "buyer_en": _n(x.get("organisationNameEn")),
                "buyer_address": _n(x.get("organisationAddress")), "buyer_nuts": _n(x.get("organisationNutsCode")),
                "nuts_codes": _codes(x.get("nutsCodes")), "expires": _n(x.get("expirationDate")),
                "modified": _n(x.get("dateModified")), "national": bool(x.get("isNationalProcurement")),
                "eu": bool(x.get("isEuProcurement")), "small": bool(x.get("isNationalSmallValueProcurement")),
                "is_plan": bool(x.get("isPlan")),
                "documents_url": _n(x.get("procurementDocumentsUrl")),
                "opportunities_estimated": x.get("howManyOpportunitiesIsEstimated"),
                "strategic": {k: x.get(k) for k in _STRATEGIC},
                # THE LOT law (read off the archived award 2026-201094): a lot carries its own award
                # figures — lotResultTotalAmount, receivedTenderCount and a winners string of the
                # same "Name (business id)//..." form as the notice. Every lot is projected into the
                # row's own naming (snake_case); an upstream field name never leaks into a row.
                "lots": [_lot(lot) for lot in (x.get("lots") or []) if isinstance(lot, dict)]})
    return row


def _lot(lot):
    """One lot of a --full row, in the row's naming: 21 fields, `winners` parsed, '' and null -> None."""
    out = dict(zip(_LOT_OUT, (None,) * len(_LOT_OUT)))
    for (name, key) in zip(_LOT_OUT, _LOT_KEYS):
        if name == "cpv_codes":
            out[name] = _codes(lot.get(key))
        elif name == "nuts_codes":
            out[name] = _codes(lot.get(key))
        elif name in ("framework_agreement",):
            out[name] = bool(lot.get(key))
        elif name in ("estimated_value", "award_amount", "tenders_received"):
            out[name] = lot.get(key)
        elif name == "winners":
            out[name] = _winners(lot.get(key))
        else:
            out[name] = _n(lot.get(key))
    return out


def search_raw(search=None, *, kind=None, buyer_id=None, small=False, framework=False, national=False,
               eu=False, min_value=None, published_from=None, published_to=None, deadline_from=None,
               sort="published_desc", full=False, limit=20, offset=0, cache=None, no_cache=False):
    """-> {total, count, offset, limit_applied, full, rows, params, _meta}. Text search over the
    notice corpus with structured filters, paged by offset ($skip) — THE SELECT LAW: the lean
    23-field projection by default, the 57-field one with full=True. `limit` is a ceiling the face
    keeps even if the upstream over-delivers."""
    from ..transport import call_provider

    lim, off = _slice(limit, offset)
    srt = str(sort or "published_desc").strip().lower()
    if srt not in _SORTS:
        raise SdkError("usage_error", provider="fi_hilma", detail=f"sort takes {'|'.join(_SORTS)}, got {sort!r}")
    term = "".join(ch for ch in str(search or "") if ch >= " ").strip()[:300]
    flt, echo = _filters(kind, buyer_id, small, framework, national, eu, min_value, published_from,
                         published_to, deadline_from)
    params = {"$top": lim, "$skip": off, "$count": "true", "$orderby": _SORTS[srt],
              "$select": _LEAN + "," + _FULL_EXTRA if full else _LEAN}
    if term:
        params["search"] = term
    if flt:
        params["$filter"] = flt
    r = call_provider(provider, "search", params, cache=cache, no_cache=no_cache)
    data = r["data"]
    if not isinstance(data, dict) or not isinstance(data.get("value"), list):
        raise SdkError("upstream_unavailable", provider="fi_hilma",
                       detail="the Hilma search answer is not the expected {@odata.count, value} document")
    rows = [_row(x, full) for x in data["value"][:lim] if isinstance(x, dict)]
    return {"total": data.get("@odata.count"), "count": len(rows), "offset": off, "limit_applied": lim,
            "full": bool(full), "rows": rows,
            "params": dict(echo, search=term or None, sort=srt, limit=lim, offset=off, full=bool(full)),
            "_meta": r}

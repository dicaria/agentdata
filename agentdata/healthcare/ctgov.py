"""ctgov — ClinicalTrials.gov API v2 (clinical-trial lookup face; keyless; polite tier 2 rps).

Positioning: fresh single lookups on top of the bulk line (us/clinicaltrials full harvest) — sponsor search / status filter / single-NCT semantics.
TTL: search 7 days (trial records change slowly; the published results page is authoritative).
Query construction: company → AREA[LeadSponsorName]("…"); status → AREA[OverallStatus](…); a free query expression is AND-joined.

fields grammar (probed 2026-12-04, tmp/probe-ctgov/): upstream takes COMMA-separated tokens in
two shapes — v1 short IDs (NCTId,BriefTitle,OverallStatus,StartDate,LeadSponsorName,Phase) or
full camelCase paths (protocolSection.statusModule.overallStatus). Space is NOT a separator
(400 "invalid field name: 'NCTId BriefTitle'") and SDK column names (status,start_date) 400
("incorrect format") — search_raw normalizes separators locally (comma/pipe/whitespace) and
translates the SDK row-column synonyms before the wire, so all three user attempts stay legal.
statusModule nests under protocolSection (top-level s["statusModule"] does not exist — that
misread is why status/start_date were null on every row before 0.3.89).
"""

provider = {
    "id": "ctgov",
    "baseUrl": "https://clinicaltrials.gov/api/v2",
    "rate": {"rps": 2, "burst": 4},
    "ops": {
        "search": {"path": "/studies", "ttl": 7 * 86400},
    },
}

# SDK row-column → upstream field token (v1 short IDs verified live 2026-12-04:
# NCTId/BriefTitle/OverallStatus/StartDate/LeadSponsorName/Phase all 200 at their
# canonical nesting). "url" is locally synthesized from NCTId — rejected with a hint.
_FIELD_SYNONYMS = {
    "nct_id": "NCTId",
    "title": "BriefTitle",
    "status": "OverallStatus",
    "phase": "Phase",
    "sponsor": "LeadSponsorName",
    "start_date": "StartDate",
}


def _row_from_study(s: dict) -> dict:
    p = s.get("protocolSection") or {}
    ident = p.get("identificationModule") or {}
    st = p.get("statusModule") or {}  # nests under protocolSection (probed 2026-12-04)
    sponsor = ((p.get("sponsorCollaboratorsModule") or {}).get("leadSponsor") or {}).get("name")
    phases = (p.get("designModule") or {}).get("phases") or []
    nct = ident.get("nctId")
    return {
        "nct_id": nct,
        "title": ident.get("briefTitle"),
        "status": st.get("overallStatus"),
        "phase": " + ".join(phases) or None,
        "sponsor": sponsor,
        "start_date": (st.get("startDateStruct") or {}).get("date"),
        "url": f"https://clinicaltrials.gov/study/{nct}" if nct else None,
    }


def _study_nct(s: dict):
    return (((s.get("protocolSection") or {}).get("identificationModule") or {}).get("nctId"))


def evidence_rows(rows: list, fields_set: bool) -> list:
    """Evidence pointers for both row shapes: the flat 8-column projection (default) and the
    verbatim upstream-slimmed studies (--fields). NCTId is the pointer key in either shape;
    when the slim dropped it, the quote says so honestly instead of inventing an url."""
    out = []
    for x in rows[:5]:
        nct = x.get("nct_id") or _study_nct(x)
        if fields_set or "protocolSection" in x:
            quote = f"{nct} (upstream-slimmed study)" if nct \
                else "upstream-slimmed study (NCTId not in --fields)"
            out.append({"quote": quote,
                        "url": f"https://clinicaltrials.gov/study/{nct}" if nct else None})
        else:
            out.append({"quote": f"{x['nct_id']} {x['title']}", "url": x["url"],
                        "status": x["status"], "phase": x["phase"], "sponsor": x["sponsor"]})
    return out


def _normalize_fields(value) -> str:
    """Comma/pipe/whitespace separators → the comma list upstream wants; SDK column
    synonyms → upstream field tokens. Dotted camelCase paths and v1 short IDs ride verbatim
    (upstream remains their validator)."""
    import re

    from ..errors import SdkError

    tokens = [t for t in re.split(r"[,|\s]+", str(value)) if t]
    if not tokens:
        raise SdkError("usage_error", provider="ctgov", detail="fields: no field tokens found")
    out = []
    for t in tokens:
        if t.lower() == "url":
            raise SdkError("usage_error", provider="ctgov",
                           detail="fields: 'url' is locally synthesized from NCTId — ask for NCTId instead")
        out.append(_FIELD_SYNONYMS.get(t.lower(), t))
    return ",".join(out)


def search_trials(company=None, query=None, status=None, limit=10, cache=None, no_cache: bool = False) -> dict:
    from ..transport import call_provider
    from ..errors import SdkError

    terms = []
    if company:
        terms.append(f'AREA[LeadSponsorName]("{company}")')
    if status:
        terms.append(f"AREA[OverallStatus]({status})")
    if query:
        terms.append(query)
    if not terms:
        raise SdkError("op_unknown", provider="ctgov", detail="trials needs at least one of company / query / status")
    r = call_provider(provider, "search",
                      {"query.term": " AND ".join(terms),
                       "pageSize": min(50, max(1, int(limit))), "countTotal": "true"},
                      cache=cache, no_cache=no_cache)
    studies = (r["data"] or {}).get("studies") or []
    return {"total": (r["data"] or {}).get("totalCount"),
            "rows": [_row_from_study(s) for s in studies], "_meta": r}


def search_raw(*, query_term=None, query_titles=None, query_intr=None, query_cond=None,
               filter_advanced=None, agg_filters=None, fields=None, page_size=20,
               page_token=None, sort=None, count_total=True, cache=None, no_cache: bool = False) -> dict:
    """0.2.0 mirror face: upstream param names verbatim (query.term/query.titles/query.intr/query.cond/filter.advanced/
    aggFilters/fields/pageSize/pageToken/sort/countTotal).

    No cap: the pageSize docs say <=1000 but 1001 was measured returning all 200 rows (probed 2026-10-23, the limit is not enforced) — we only guarantee >=1;
    a bare call is legal (the upstream default = page 1 of the whole database, countTotal gives the total); a free sort string passes through (measured EnrollmentCount:desc works).
    0.2.8 added four params (all verified by probing on 2026-10-28): query.titles = title-field search (aspirin 2983→967),
    query.intr = intervention field (insulin 21109→8229), aggFilters = facet filter (phase:3 → 583; **the value domain is a numeric enum**,
    spelling PHASE3 gives 0 hits, not an error), fields = row slimming (NCTId,BriefTitle → rows keep only those two keys).
    0.3.89 fields repair: separators comma/pipe/whitespace all accepted (upstream takes commas only — a space-separated
    ask died as 400 "invalid field name"), SDK column synonyms translated (status→OverallStatus, start_date→StartDate,
    phase→Phase, sponsor→LeadSponsorName, nct_id→NCTId, title→BriefTitle; 'url' rejected as locally synthesized), and
    when fields is set ROWS ARE THE UPSTREAM-SLIMMED STUDIES VERBATIM (nested camelCase dicts — the docstring always
    claimed this; the code used to force them through the fixed 8-column projection, yielding nulls for everything
    not fetched). Without fields rows stay the flat 8-column projection (status/start_date now actually populated —
    statusModule nests under protocolSection, the pre-0.3.89 code read it top-level and answered null on every row).
    → {total, rows[], next_page_token, page_size, params, _meta}.
    """
    from ..transport import call_provider
    from ..errors import SdkError

    ps = int(page_size)
    if ps < 1:
        raise SdkError("usage_error", provider="ctgov", detail=f"page_size must be >= 1, got {ps}")
    if fields is not None and not str(fields).strip():
        raise SdkError("usage_error", provider="ctgov", detail="fields: no field tokens found")
    params = {"pageSize": ps, "countTotal": "true" if count_total else "false"}
    if query_term:
        params["query.term"] = str(query_term)
    if query_titles:
        params["query.titles"] = str(query_titles)
    if query_intr:
        params["query.intr"] = str(query_intr)
    if query_cond:
        params["query.cond"] = str(query_cond)
    if filter_advanced:
        params["filter.advanced"] = str(filter_advanced)
    if agg_filters:
        params["aggFilters"] = str(agg_filters)
    if fields:
        params["fields"] = _normalize_fields(fields)
    if page_token:
        params["pageToken"] = str(page_token)
    if sort:
        params["sort"] = str(sort)
    r = call_provider(provider, "search", params, cache=cache, no_cache=no_cache)
    studies = (r["data"] or {}).get("studies") or []
    rows = studies if fields else [_row_from_study(s) for s in studies]
    return {"total": (r["data"] or {}).get("totalCount"),
            "rows": rows,
            "next_page_token": (r["data"] or {}).get("nextPageToken"),
            "page_size": ps, "params": params, "_meta": r}

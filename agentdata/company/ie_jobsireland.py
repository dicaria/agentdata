"""ie_jobsireland — JobsIreland, Ireland's public job board run by the Department of Social Protection
(jobsireland.ie/api; keyless; the national centralized vacancy store, employers of every size).

company faces (0.3.112 = batch E46; admitted from research booklet 787, re-probed live 2026-12-16,
tmp/probe-jobs-03112/ probe1 + probe2 + probe2b + probe5).

Two faces:
  * `ie_jobsireland_jobs --page 1` — the list lane (GET /api/jobs; 100 rows per page, server-fixed).
  * `ie_jobsireland_job --id <uuid>` — the single-vacancy card (GET /api/jobs/{id}; the JD text, the
    application channel and the expiration live here, not in the list row).

THE FIXED-PAGE LAW: `pageSize` is IGNORED by the upstream (booklet 787 measured it; re-measured
2026-12-16: every page answers resultCount 100) — pages are a fixed 100 rows, the face pages by
`page` alone and `limit_applied` is always 100.
THE DEAD-SEARCH LAW: `q` is a dead slot — `q=nurse` and `q=zzzzqqqq` answer the same totalCount
4,325 (2026-12-16, probe5); the wire takes no search text and the face sends none (the ungm
dead-slot precedent: documented, never sent).
THE MOVING-REGISTER LAW: totalCount moves within days (4,430 in booklet 787, 4,325 on 2026-12-16).

THE CARD-ONLY-DETAIL LAW: the list row already carries the employer (companyName + companyId), the
location and the application statistics; what only the card carries is jobDescription (the JD text),
application{type, url, requiresAuthentication}, expiration, companySize and the remuneration
packages (an empty list on most rows — passed through verbatim, never compensated).
THE PII LAW: rows carry `showContactPerson` and the card may carry contact fields — the face never
returns a contact-person surface; the application channel is projected as its type/URL/auth flag only.

Robots (read in full, 2026-12-16, before any call): jobsireland.ie/robots.txt answers the Angular
app shell itself (38,436 B of HTML) = no robots file; no Crawl-delay -> 1 rps, burst 2. Licence: the
terms page is client-routed (a fetch of /terms answers the same app shell) — no readable reuse
statement -> no licence key. TTL: search 6 hours (a live board), job 7 days.
"""
import re

from ..errors import SdkError

_BASE = "https://jobsireland.ie"
_PAGE_SIZE = 100          # server-fixed (pageSize ignored upstream)
_ID_RE = re.compile(r"^[0-9a-f]{32}$")

provider = {
    "id": "ie_jobsireland",
    "baseUrl": _BASE,
    "rate": {"rps": 1, "burst": 2},
    "ops": {
        "search": {"path": "/api/jobs", "ttl": 6 * 3600, "timeout": 90.0},
        "job": {"path": "/api/jobs/{job_id}", "notFound": [404], "ttl": 7 * 86400, "timeout": 60.0},
    },
    "ttl": {},
}


def _n(v):
    return None if v is None or (isinstance(v, str) and not v.strip()) else v


def _page(page):
    try:
        pg = int(page)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="ie_jobsireland",
                       detail=f"page must be an integer >= 1, got {page!r}")
    if pg < 1:
        raise SdkError("usage_error", provider="ie_jobsireland",
                       detail=f"page must be >= 1 (the upstream is 1-based), got {page!r}")
    return pg


def _loc(location):
    if not isinstance(location, dict):
        return None
    return {"country": _n(location.get("COUNTRY")), "city": _n(location.get("CITY")),
            "postal_code": _n(location.get("POSTAL_CODE")), "county": _n(location.get("COUNTY"))}


def _stats(x):
    if not isinstance(x, dict):
        return None
    return {"views": x.get("numberOfViews"), "applications": x.get("numberOfApplications"),
            "interviews": x.get("numberOfInterviews")}


def _row(x):
    """One list row -> the identity projection (39 upstream keys folded to the face's own)."""
    return {"id": x.get("id"), "position_title": _n(x.get("positionTitle")),
            "company_name": _n(x.get("companyName")), "company_id": _n(x.get("companyId")),
            "location": _loc(x.get("location")), "geo": {"longitude": (x.get("geoLocation") or {}).get("longitude"),
                                                         "latitude": (x.get("geoLocation") or {}).get("latitude")},
            "date_posted": _n(x.get("datePosted")), "active": bool(x.get("active")),
            "open_positions": x.get("openPositionCount"), "occupation": _n(x.get("occupation")),
            "employment_type": _n(x.get("employmentType")), "contract_type": _n(x.get("contractType")),
            "education_degree": _n(x.get("educationDegree")), "hours_per_week": _n(x.get("hoursPerWeekText")),
            "position_level": _n(x.get("positionLevel")), "vacancy_sectors": x.get("vacancySectors"),
            "application_summary": _n(x.get("applicationSummary")),
            "statistics": _stats(x.get("statistics")),
            "hide_company_information": bool(x.get("hideCompanyInformation"))}


def search_raw(page=1, *, cache=None, no_cache=False):
    """-> {total, pages, page, page_size, count, rows, params, _meta}. The list lane: one call, 100
    rows, paged by page — THE FIXED-PAGE LAW (pageSize is ignored upstream and is never sent)."""
    from ..transport import call_provider

    pg = _page(page)
    r = call_provider(provider, "search", {"page": pg}, cache=cache, no_cache=no_cache)
    data = r["data"]
    rows_raw = data.get("data") if isinstance(data, dict) else None
    if not isinstance(data, dict) or not isinstance(rows_raw, list) or not isinstance(data.get("totalCount"), int):
        raise SdkError("upstream_unavailable", provider="ie_jobsireland",
                       detail="the JobsIreland answer is not the expected {data, totalCount} document")
    total = data["totalCount"]
    rows = [_row(x) for x in rows_raw[:_PAGE_SIZE] if isinstance(x, dict)]
    return {"total": total, "pages": -(-total // _PAGE_SIZE), "page": pg, "page_size": _PAGE_SIZE,
            "count": len(rows), "rows": rows, "params": {"page": pg}, "_meta": r}


def _card(d):
    app = d.get("application") if isinstance(d.get("application"), dict) else {}
    return {"id": d.get("id"), "position_title": _n(d.get("positionTitle")),
            "company_name": _n(d.get("companyName")), "company_id": _n(d.get("companyId")),
            "company_size": _n((d.get("companySize") or {}).get("name")) if isinstance(d.get("companySize"), dict) else None,
            "company_sectors": d.get("companySectors"),
            "location": _loc(d.get("location")), "geo": {"longitude": (d.get("geoLocation") or {}).get("longitude"),
                                                         "latitude": (d.get("geoLocation") or {}).get("latitude")},
            "date_posted": _n(d.get("datePosted")), "expiration": _n(d.get("expiration")),
            "job_description": _n(d.get("jobDescription")), "profile_information": _n(d.get("profileInformation")),
            "company_description": _n(d.get("companyDescription")),
            "occupation": _n(d.get("occupation")), "employment_type": _n(d.get("employmentType")),
            "education_degree": _n(d.get("educationDegree")), "hours_per_week": _n(d.get("hoursPerWeekText")),
            "remuneration_packages": d.get("offeredRemunerationPackages"),
            "application": {"type": _n(app.get("type")), "url": _n(app.get("url")),
                            "requires_authentication": bool(app.get("requiresAuthentication"))},
            "statistics": _stats(d.get("statistics")),
            "hide_company_information": bool(d.get("hideCompanyInformation"))}


def job_raw(job_id, *, cache=None, no_cache=False):
    """-> {id, card, params, _meta}. The single-vacancy card (THE CARD-ONLY-DETAIL LAW). An unknown id
    answers a clean 404 -> not-found."""
    from ..transport import call_provider

    nid = str(job_id or "").strip()
    if not nid or not _ID_RE.fullmatch(nid):
        raise SdkError("usage_error", provider="ie_jobsireland",
                       detail=f"ie_jobsireland_job requires --id (the 32-hex id of a list row), got {job_id!r}")
    r = call_provider(provider, "job", {"job_id": nid}, cache=cache, no_cache=no_cache)
    data = r["data"]
    if not isinstance(data, dict) or not data.get("id"):
        raise SdkError("upstream_unavailable", provider="ie_jobsireland",
                       detail="the JobsIreland job answer is not the expected vacancy document")
    return {"id": data.get("id"), "card": _card(data), "params": {"id": nid}, "_meta": r}

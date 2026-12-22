"""sg_mycareersfuture — MyCareersFuture, Singapore's official job board run by Workforce Singapore /
the Ministry of Manpower (api.mycareersfuture.gov.sg/v2; keyless; ~84k live postings, every employer
carries its UEN — the Acra company registration number).

company face (0.3.112 = batch E46; admitted from research booklet 788, re-probed live 2026-12-16,
tmp/probe-jobs-03112/ probe1 + probe2 + probe2b + probe5).

`sg_mycareersfuture_jobs --search engineer`

THE FILTER-COUNT LAW: the answer carries `total` (with the current filters) side by side with
`countWithoutFilters` (84,136 on 2026-12-16; booklet 788 had 84,374 days earlier) — `search=engineer`
narrows the corpus to 12,627 and both numbers move as the board lives. Paging rides `page`
(0-BASED) x `limit`; the disjunction is measured live (page 0 vs page 1: overlap 0; probe2b) and the
envelope's own `_links.next` mirrors the page arithmetic.
THE SELF-ADDED-DEFAULT LAW: the upstream silently appends `salary=0` to the echoed `_links` URLs —
a default parameter the caller never sent; the face mirrors the measured shape and never invents
filters beyond search/page/limit.

THE UEN LAW: `postedCompany.uen` is the employer's Acra entity number — the join key onto the SG
company register (the same class of key as the CNPJ/NIT/Y-tunnus faces). `hiringCompany` is null on
many rows (the hiring entity is often the posted one) — both are projected as-is, null stays null.
THE STABLE-ID LAW: `metadata.jobPostId` ("MCF-2026-2232225") is the human-stable posting id;
`uuid` is the wire id the detail route and `_links` use; both ride the row. `metadata.createdBy` (an
internal user uuid) stays out — the only dropped key.

THE PII LAW: the address is the WORKPLACE address (block/street/building/postalCode); contact
persons do not appear in the list shape -> nothing to strip, nothing invented.

Robots (read in full, 2026-12-16, before any call): api.mycareersfuture.gov.sg/robots.txt is a
149 B HTML shell (404) = no rules; the main site's robots is open for `*` (only meta-externalagent
is disallowed, archived robots_www_mycareersfuture.body). No Crawl-delay -> 1 rps, burst 2.
Licence: the site's terms page is client-routed (a fetch answers the app shell) — no readable reuse
statement -> no licence key. TTL: 6 hours (a live board). limit is a politeness cap 1-100 (measured
at 3 and 100; no published cap).
"""
import re

from ..errors import SdkError

_BASE = "https://api.mycareersfuture.gov.sg"
_LIMIT_CAP = 100

provider = {
    "id": "sg_mycareersfuture",
    "baseUrl": _BASE,
    "rate": {"rps": 1, "burst": 2},
    "ops": {
        "search": {"path": "/v2/jobs", "ttl": 6 * 3600, "timeout": 90.0},
    },
    "ttl": {},
}


def _n(v):
    return None if v is None or (isinstance(v, str) and not v.strip()) else v


def _slice(page, limit):
    try:
        pg, lim = int(page), int(limit)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="sg_mycareersfuture",
                       detail=f"page must be an integer >= 0 and limit an integer 1-{_LIMIT_CAP}, "
                              f"got page={page!r} limit={limit!r}")
    if pg < 0:
        raise SdkError("usage_error", provider="sg_mycareersfuture",
                       detail=f"page must be >= 0 (the upstream is 0-based), got {page!r}")
    if not 1 <= lim <= _LIMIT_CAP:
        raise SdkError("usage_error", provider="sg_mycareersfuture",
                       detail=f"limit must be 1-{_LIMIT_CAP} (politeness cap), got {limit!r}")
    return pg, lim


def _company(x):
    if not isinstance(x, dict):
        return None
    return {"name": _n(x.get("name")), "uen": _n(x.get("uen")), "ssic_code": _n(x.get("ssicCode")),
            "employee_count": _n(x.get("employeeCount")), "company_url": _n(x.get("companyUrl")),
            "description": _n(x.get("description"))}


def _row(x, full):
    addr = x.get("address") if isinstance(x.get("address"), dict) else {}
    meta = x.get("metadata") if isinstance(x.get("metadata"), dict) else {}
    row = {"uuid": x.get("uuid"), "title": _n(x.get("title")),
           "job_post_id": _n(meta.get("jobPostId")),                      # THE STABLE-ID LAW
           "created_at": _n(meta.get("createdAt")), "updated_at": _n(meta.get("updatedAt")),
           "posted_company": _company(x.get("postedCompany")),
           "hiring_company": _company(x.get("hiringCompany")),
           "salary": {"minimum": (x.get("salary") or {}).get("minimum"),
                      "maximum": (x.get("salary") or {}).get("maximum"),
                      "salary_type": _n(((x.get("salary") or {}).get("type") or {}).get("salaryType"))},
           "employment_types": [t.get("employmentType") for t in (x.get("employmentTypes") or [])
                                if isinstance(t, dict)],
           "position_levels": [p.get("position") for p in (x.get("positionLevels") or []) if isinstance(p, dict)],
           "vacancies": x.get("numberOfVacancies"), "min_years_experience": x.get("minimumYearsExperience"),
           "skills": [s.get("skill") for s in (x.get("skills") or []) if isinstance(s, dict)],
           "key_skills": [s.get("skill") for s in (x.get("skills") or [])
                          if isinstance(s, dict) and s.get("isKeySkill")],
           "categories": [c.get("category") for c in (x.get("categories") or []) if isinstance(c, dict)],
           "ssoc_code": _n(x.get("ssocCode")), "ssoc_version": _n(x.get("ssocVersion")),
           "ssec_eqa": _n(x.get("ssecEqa")), "ssec_fos": _n(x.get("ssecFos")),
           "address": {"postal_code": _n(addr.get("postalCode")), "street": _n(addr.get("street")),
                       "block": _n(addr.get("block")), "building": _n(addr.get("building")),
                       "district": _n(addr.get("district"))},
           "job_status": _n((x.get("status") or {}).get("jobStatus")) if isinstance(x.get("status"), dict) else None,
           "psd_url": _n(x.get("psdUrl")), "source": _n(x.get("sourceCode"))}
    if full:
        row["description"] = _n(x.get("description"))
        row["other_requirements"] = _n(x.get("otherRequirements"))
        row["working_hours"] = _n(x.get("workingHours"))
        row["shift_pattern"] = _n(x.get("shiftPattern"))
        row["flexible_work_arrangements"] = x.get("flexibleWorkArrangements")
        row["schemes"] = [s.get("scheme") for s in (x.get("schemes") or []) if isinstance(s, dict)]
    return row


def search_raw(search=None, *, page=0, limit=10, full=False, cache=None, no_cache=False):
    """-> {total, total_without_filters, page, pages, limit_applied, count, full, rows, params, _meta}.
    The list lane: `search` is the upstream's own full-text filter (measured live: engineer narrows
    84,136 to 12,627), paged 0-based by page x limit."""
    from ..transport import call_provider

    pg, lim = _slice(page, limit)
    term = str(search or "").strip()
    if len(term) > 200:
        raise SdkError("usage_error", provider="sg_mycareersfuture",
                       detail=f"search is limited to 200 characters, got {len(term)}")
    params = {"search": term or None, "page": pg, "limit": lim}
    r = call_provider(provider, "search", params, cache=cache, no_cache=no_cache)
    data = r["data"]
    results = data.get("results") if isinstance(data, dict) else None
    if not isinstance(data, dict) or not isinstance(results, list) or not isinstance(data.get("total"), int):
        raise SdkError("upstream_unavailable", provider="sg_mycareersfuture",
                       detail="the MyCareersFuture answer is not the expected {total, results} document")
    total = data["total"]
    rows = [_row(x, full) for x in results[:lim] if isinstance(x, dict)]
    return {"total": total, "total_without_filters": data.get("countWithoutFilters"),
            "page": pg, "pages": -(-total // lim), "limit_applied": lim, "count": len(rows),
            "full": bool(full), "rows": rows,
            "params": {"search": term or None, "page": pg, "limit": lim, "full": bool(full)}, "_meta": r}

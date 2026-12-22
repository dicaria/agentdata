"""se_jobtech — Sweden's public employment service job-search API (Arbetsförmedlingen via JobTech,
jobsearch.api.jobtechdev.se; keyless; Sweden's centralised job-ad search across ALL employers).

company faces (0.3.112 = batch E46; admitted from research booklet 787, re-probed live 2026-12-16,
tmp/probe-jobs-03112/ probe1 + probe2 + probe2c + probe2d + probe2e).

Two faces:
  * `se_jobtech_jobsearch --q systemutvecklare` — the search lane (the wire: GET /search).
  * `se_jobtech_ad --id 31854131` — the single-ad card lane (GET /ad/{id}).

THE FOUR-PIECE LAW (the cleanest admission of the batch): the OpenAPI spec rides the API HOST itself
(/swagger.json, 27,348 B, JobSearch v1.37.1) and its `info.license` declares the data licence
IN BAND — "Ads are licensed under CC0" with the creativecommons.org URL; `security` is absent and
`securityDefinitions` empty, so keyless is stated by the same document. Documentation, gate and
licence: one source, archived verbatim (se_swagger.json).

THE SPEC-IS-THE-WALL LAW: the spec's own parameter bounds are the walls — /search carries 45
parameters, `limit` maximum 100, `offset` maximum 2,000; both are walled locally before the wire.
The measured parameter set only: q, employer, occupation-name, municipality, region,
published-after/before (YYYY-MM-DD), limit, offset. THE LIVE TOTAL LAW: the register moves within
minutes (q=systemutvecklare answered total 1,052 in booklet 787, 1,066 on 2026-12-16) — the total
arrives as {"total": {"value": N}} and is projected to an integer.

THE NO-QUOTA NOTE: the spec declares no rate quota and jobtechdev.se's own docs host resets
connections from this egress (two resets 2026-12-16, the egress-reset family) — the quota stays
UNVERIFIED and the provider is pinned at the polite default 1 rps / burst 2.

THE PII LAW (the ads are public but people are not): every hit carries `application_contacts` —
NAMED contact persons with email addresses — plus `employer.phone_number` / `employer.email` and
`application_details.email`; per the house red line (the World Bank notice_text and BOAMP donnees
precedents) none of them enter a row: the contact surface of this face is `application_details.url`
(the apply deep link) only. The structured requirements ride instead: description{text, needs,
requirements, conditions, company_information} (--full), must_have{skills, education, languages,
work_experiences}.

Robots (read in full, 2026-12-16, before any call): jobsearch.api.jobtechdev.se/robots.txt is a
404 JSON shell = no rules; no Crawl-delay -> 1 rps, burst 2. TTL: search 1 hour (a live register),
ad 7 days (a published ad is history).
"""
import datetime
import re

from ..errors import SdkError

_BASE = "https://jobsearch.api.jobtechdev.se"
_LIMIT_CAP = 100        # the spec's own maximum
_OFFSET_CAP = 2000      # the spec's own maximum
_CONCEPT_RE = re.compile(r"^[A-Za-z0-9_-]{3,40}$")
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_AD_ID_RE = re.compile(r"^\d{4,16}$")

provider = {
    "id": "se_jobtech",
    "baseUrl": _BASE,
    "rate": {"rps": 1, "burst": 2},
    "ops": {
        "search": {"path": "/search", "ttl": 3600, "timeout": 90.0},
        "ad": {"path": "/ad/{ad_id}", "notFound": [404], "ttl": 7 * 86400, "timeout": 60.0},
    },
    "ttl": {},
}


def _n(v):
    return None if v is None or (isinstance(v, str) and not v.strip()) else v


def _label(x):
    return _n((x or {}).get("label")) if isinstance(x, dict) else None


def _concept(x):
    if not isinstance(x, dict):
        return None
    return {"label": _n(x.get("label")), "concept_id": _n(x.get("concept_id"))}


def _date(value, what):
    s = str(value or "").strip()
    if s:
        try:
            if not _DATE_RE.fullmatch(s):
                raise ValueError(s)
            datetime.date.fromisoformat(s)
        except ValueError:
            raise SdkError("usage_error", provider="se_jobtech",
                           detail=f"{what} takes a calendar date as YYYY-MM-DD, got {value!r}")
    return s or None


def _text(value, what, max_len=200):
    s = str(value or "").strip()
    if len(s) > max_len:
        raise SdkError("usage_error", provider="se_jobtech", detail=f"{what} is limited to {max_len} characters, got {len(s)}")
    return s or None


def _slice(limit, offset):
    try:
        lim, off = int(limit), int(offset)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="se_jobtech",
                       detail=f"limit must be an integer 1-{_LIMIT_CAP} and offset an integer 0-{_OFFSET_CAP}, "
                              f"got limit={limit!r} offset={offset!r}")
    if not 1 <= lim <= _LIMIT_CAP:
        raise SdkError("usage_error", provider="se_jobtech",
                       detail=f"limit must be 1-{_LIMIT_CAP} (the spec's own maximum), got {limit!r}")
    if not 0 <= off <= _OFFSET_CAP:
        raise SdkError("usage_error", provider="se_jobtech",
                       detail=f"offset must be 0-{_OFFSET_CAP} (the spec's own maximum), got {offset!r}")
    return lim, off


def _row(hit, full):
    """One search hit -> a row. THE LEAN-DEFAULT LAW: identity + classification only; --full adds the
    structured description. THE PII LAW: application_contacts / employer phone+email /
    application_details.email never enter a row."""
    row = {"id": hit.get("id"), "headline": _n(hit.get("headline")),
           "employer": _n((hit.get("employer") or {}).get("name")) if isinstance(hit.get("employer"), dict) else None,
           "employer_workplace": _n((hit.get("employer") or {}).get("workplace")),
           "employer_url": _n((hit.get("employer") or {}).get("url")),
           "employer_organization_number": _n((hit.get("employer") or {}).get("organization_number")),
           "occupation": _concept(hit.get("occupation")),
           "occupation_group": _label(hit.get("occupation_group")),
           "occupation_field": _label(hit.get("occupation_field")),
           "publication_date": _n(hit.get("publication_date")),
           "application_deadline": _n(hit.get("application_deadline")),
           "last_publication_date": _n(hit.get("last_publication_date")),
           "vacancies": hit.get("number_of_vacancies"),
           "employment_type": _label(hit.get("employment_type")),
           "duration": _label(hit.get("duration")),
           "salary_type": _label(hit.get("salary_type")),
           "working_hours_type": _label(hit.get("working_hours_type")),
           "experience_required": hit.get("experience_required"),
           "driving_license_required": hit.get("driving_license_required"),
           "remote_work": hit.get("remote_work"),
           "workplace_addresses": [{"municipality": _n(w.get("municipality")), "region": _n(w.get("region")),
                                    "country": _n(w.get("country"))}
                                   for w in (hit.get("workplace_addresses") or []) if isinstance(w, dict)],
           "webpage_url": _n(hit.get("webpage_url")),
           "relevance": hit.get("relevance")}
    if full:
        desc = hit.get("description") if isinstance(hit.get("description"), dict) else {}
        mh = hit.get("must_have") if isinstance(hit.get("must_have"), dict) else {}
        row["description"] = {k: _n(desc.get(k)) for k in ("text", "needs", "requirements", "conditions",
                                                           "company_information")}
        row["must_have"] = {"skills": [s.get("label") for s in (mh.get("skills") or []) if isinstance(s, dict)],
                            "education": mh.get("education"), "languages": mh.get("languages")}
        ad = hit.get("application_details") if isinstance(hit.get("application_details"), dict) else {}
        row["application_details"] = {"url": _n(ad.get("url")), "reference": _n(ad.get("reference")),
                                      "via_af": bool(ad.get("via_af"))}
    return row


def search_raw(q=None, *, employer=None, occupation_name=None, municipality=None, region=None,
               published_after=None, published_before=None, limit=20, offset=0, full=False,
               cache=None, no_cache=False):
    """-> {total, count, offset, limit_applied, full, rows, params, _meta}. The search lane: free text
    plus the employer filter (the official 'find a company's vacancies' surface), paged by
    offset x limit inside the spec's own bounds."""
    from ..transport import call_provider

    lim, off = _slice(limit, offset)
    params = {"q": _text(q, "q", 300), "employer": _text(employer, "employer"),
              "occupation-name": None, "municipality": _text(municipality, "municipality"),
              "region": _text(region, "region"),
              "published-after": _date(published_after, "published-after"),
              "published-before": _date(published_before, "published-before"),
              "limit": lim, "offset": off}
    if occupation_name is not None:
        oc = str(occupation_name).strip()
        if not _CONCEPT_RE.fullmatch(oc):
            raise SdkError("usage_error", provider="se_jobtech",
                           detail=f"occupation-name takes a JobTech concept id (e.g. fg7B_yov_smw), got {occupation_name!r}")
        params["occupation-name"] = oc
    if params["published-after"] and params["published-before"] and params["published-after"] > params["published-before"]:
        raise SdkError("usage_error", provider="se_jobtech",
                       detail=f"published-after ({params['published-after']}) is after published-before ({params['published-before']})")
    r = call_provider(provider, "search", params, cache=cache, no_cache=no_cache)
    data = r["data"]
    hits = data.get("hits") if isinstance(data, dict) else None
    if not isinstance(data, dict) or not isinstance(hits, list) or not isinstance(data.get("total"), dict):
        raise SdkError("upstream_unavailable", provider="se_jobtech",
                       detail="the JobTech search answer is not the expected {total:{value}, hits} document")
    total = data["total"].get("value")
    rows = [_row(x, full) for x in hits[:lim] if isinstance(x, dict)]
    return {"total": total, "count": len(rows), "offset": off, "limit_applied": lim, "full": bool(full),
            "rows": rows,
            "params": {"q": params["q"], "employer": params["employer"], "occupation_name": params["occupation-name"],
                       "municipality": params["municipality"], "region": params["region"],
                       "published_after": params["published-after"], "published_before": params["published-before"],
                       "limit": lim, "offset": off, "full": bool(full)},
            "_meta": r}


def _card(data):
    row = _row(data, full=True)
    row["removed"] = bool(data.get("removed"))
    row["removed_date"] = _n(data.get("removed_date"))
    row["source_type"] = _n(data.get("source_type"))
    nh = data.get("nice_to_have") if isinstance(data.get("nice_to_have"), dict) else {}
    row["nice_to_have"] = {"skills": [s.get("label") for s in (nh.get("skills") or []) if isinstance(s, dict)],
                           "education": nh.get("education")}
    return row


def ad_raw(ad_id, *, cache=None, no_cache=False):
    """-> {id, card, params, _meta}. The single-ad card: the lean row plus the structured description
    and the apply deep link. An unknown id answers a clean 404 -> not-found."""
    from ..transport import call_provider

    nid = str(ad_id or "").strip()
    if not nid or not _AD_ID_RE.fullmatch(nid):
        raise SdkError("usage_error", provider="se_jobtech",
                       detail=f"se_jobtech_ad requires --id (the numeric id of a search row, e.g. 31854131), got {ad_id!r}")
    r = call_provider(provider, "ad", {"ad_id": nid}, cache=cache, no_cache=no_cache)
    data = r["data"]
    if not isinstance(data, dict) or not data.get("id"):
        raise SdkError("upstream_unavailable", provider="se_jobtech",
                       detail="the JobTech ad answer is not the expected ad document")
    return {"id": data.get("id"), "card": _card(data), "params": {"id": nid}, "_meta": r}

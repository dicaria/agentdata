"""ashby — Ashby job board posting API (a company's public job postings; keyless).

company face (0.3.121 = batch E55; the ATS hiring-footprint family beside greenhouse / lever / workday —
jurisdiction GLOBAL, naming §三.3: offices span the world, the country is a data dimension).

`ashby_jobs --org notion` / `ashby_jobs --org notion --compensation --content`

The board name is the last path segment of the employer's Ashby-hosted job board
(jobs.ashbyhq.com/notion -> notion); as with Greenhouse and Lever there is no central directory —
the caller names it, and a 404 is a miss, never a block.

THE POSTING-API LAW: one documented endpoint carries the whole board —
GET https://api.ashbyhq.com/posting-api/job-board/{JOB_BOARD_NAME}?includeCompensation={true/false}
-> {apiVersion: "1", jobs[]}. ONE-SHOT-NO-PAGING (the Greenhouse/Lever law): the entire board
arrives in one response (notion = 174 rows, about 3.2 MB with the descriptions; no page parameter
exists upstream). THE HEAVY-BY-DEFAULT LAW: upstream always sends descriptionHtml AND
descriptionPlain per row (notion: 1.7 MB + 1.3 MB) and nothing turns them off — the default row is
the lean hiring-footprint projection and --content adds both descriptions verbatim.

THE LISTED-ONLY LAW: the documented field isListed reads "Should this job be listed in the list of
postings on your job board. If false, this listing should only be available via" its direct URL.
The face honours the publisher's own switch: unlisted postings are withheld from the rows and
COUNTED (unlisted_withheld), never silently dropped and never listed (174/174 and 58/58 were listed
on the two boards measured 2026-12-24).

THE VERBATIM-ENUM LAW: the doc's employmentType enum names FullTime / PartTime / Intern and the live
board also carries Contract (notion, 2026-12-24); workplaceType (OnSite / Remote / Hybrid) may be
null. Values ride as found — never folded into the documented enum.

COMPENSATION: --compensation sends includeCompensation=true and adds a `compensation` block per row
with the upstream keys folded to snake case and the values verbatim — compensation_tier_summary
("€150K – €250K • Offers Equity • Offers Bonus"), scrapeable_compensation_salary_summary ("€150K -
€250K"), compensation_tiers[] (title / tier_summary / components typed Salary, EquityPercentage,
Bonus … with min/max/currency/interval) and summary_components[] — plus the publisher's own flag as
display_on_postings (shouldDisplayCompensationOnJobPostings). Whether a board fills it is the
employer's choice, carried as found: Ashby's own board fills all 58 rows; notion's board leaves the
block empty on all 174 (both measured 2026-12-24).

COMPLIANCE BASIS (read 2026-12-24; user ruling of the same day: this is compliant):
- the Posting API is an officially documented product surface — the "Ashby Job Postings API" page,
  developers.ashbyhq.com/docs/public-job-posting-api (page updated 2026-10-23), archived whole
- the documentation site publishes for automated readers: its robots.txt is `User-agent: *` /
  `Allow: /` plus the pointer line `# LLM Information: https://developers.ashbyhq.com/llms.txt`,
  and every doc page's front matter names that agent index
- the documented field table itself names a column `jobs[].compensation.scrapeableCompensationSalarySummary`
  — "Scrapeable salary compensation summary"
- www.ashbyhq.com/robots.txt: `User-agent: *` / `Allow: /`
- api.ashbyhq.com/robots.txt answers 401 to every unauthenticated request on a non-public route —
  unreadable, and so NOT an open file under the three-state law; this face rides the API host under
  the user's explicit exception of 2026-12-24, limited to Ashby (SmartRecruiters, whose robots
  disallows all but LinkedInBot, is not wrapped)
- the Terms (www.ashbyhq.com/resources/terms, last updated 2025-09-29) are the agreement between
  Ashby and its customers; nothing in them addresses third parties reading public job boards —
  which is silence, not a licence
Stated honestly: the official page frames the API as being "for your organization … if you host
your own careers page"; it neither grants nor forbids third-party reads. The postings are the
employer's own published content. Licence: no licence statement found (the ATS precedent).
"""
import re

from ..errors import SdkError

_ORG_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,80}$")

provider = {
    "id": "ashby",
    "baseUrl": "https://api.ashbyhq.com",
    "rate": {"rps": 0.5, "burst": 2},
    "ops": {
        # the org's job-board name rides the path (slug charset; ?includeCompensation=true adds the
        # compensation block per row); one response = the whole board
        "board": {"path": "/posting-api/job-board/{org}", "notFound": [404], "ttl": 24 * 3600, "timeout": 120.0},
    },
}


_CAMEL = re.compile(r"(?<=[a-z0-9])(?=[A-Z])")      # facetParameter -> facet_parameter


def _snake(name):
    """camelCase AND punctuation fold to lower snake case (timeType -> time_type, "1 YEAR" -> 1_year)."""
    s = _CAMEL.sub("_", str(name))
    return re.sub(r"[^A-Za-z0-9]+", "_", s).strip("_").lower() or "col"


def _snake_tree(x):
    """Upstream-shaped JSON (the compensation block) with the keys folded to lower snake case; values verbatim."""
    if isinstance(x, dict):
        return {_snake(k): _snake_tree(v) for k, v in x.items()}
    if isinstance(x, list):
        return [_snake_tree(v) for v in x]
    return x


def _job_row(j: dict, *, compensation: bool, content: bool) -> dict:
    """One posting -> the lean hiring-footprint row: title x department x team x location (with the
    postal address split into country / region / locality) x workplace x employment type x dates x the
    two official URLs. compensation=True adds the compensation block; content=True the two descriptions."""
    pa = (j.get("address") or {}).get("postalAddress") or {}
    row = {
        "id": j.get("id"),
        "title": j.get("title"),
        "department": j.get("department"),
        "team": j.get("team"),
        "location": j.get("location"),
        "country": pa.get("addressCountry"),
        "region": pa.get("addressRegion"),
        "locality": pa.get("addressLocality"),
        "workplace_type": j.get("workplaceType"),
        "employment_type": j.get("employmentType"),
        "is_remote": j.get("isRemote"),
        "is_listed": j.get("isListed"),
        "secondary_locations": [s.get("location") for s in j.get("secondaryLocations") or [] if (s or {}).get("location")],
        "published_at": j.get("publishedAt"),
        "job_url": j.get("jobUrl"),
        "apply_url": j.get("applyUrl"),
    }
    if compensation:
        row["compensation"] = _snake_tree(j.get("compensation") or {})
        row["compensation"]["display_on_postings"] = j.get("shouldDisplayCompensationOnJobPostings")
    if content:
        # verbatim upstream — descriptionPlain is the readable JD, descriptionHtml the markup twin
        row["description_plain"] = j.get("descriptionPlain")
        row["description_html"] = j.get("descriptionHtml")
    return row


def jobs_raw(org, *, compensation=False, content=False, cache=None, no_cache=False) -> dict:
    """-> {org, total, count, unlisted_withheld, rows[], params, _meta}; the whole public board in one call.
    total counts every posting in the feed; unlisted postings (isListed false) are withheld and counted
    (THE LISTED-ONLY LAW). compensation=True sends includeCompensation=true; content=True adds the two
    descriptions verbatim (heavy on large boards, off by default)."""
    from ..transport import call_provider

    o = str(org or "").strip()
    if not _ORG_RE.match(o):
        raise SdkError("usage_error", provider="ashby",
                       detail=f"org requires the company's Ashby job-board name — the last path segment of its "
                              f"jobs.ashbyhq.com board (e.g. notion), got {org!r}")
    params = {"org": o}
    if compensation:
        params["includeCompensation"] = "true"
    r = call_provider(provider, "board", params, cache=cache, no_cache=no_cache)
    jobs = (r["data"] or {}).get("jobs") or []
    listed = [j for j in jobs if j.get("isListed") is not False]
    return {
        "org": o,
        "total": len(jobs),
        "count": len(listed),
        "unlisted_withheld": len(jobs) - len(listed),
        "rows": [_job_row(j, compensation=compensation, content=content) for j in listed],
        "params": {"org": o, "compensation": bool(compensation), "content": bool(content)},
        "_meta": r,
    }

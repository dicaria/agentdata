"""greenhouse — Greenhouse Job Board API (a company's public job postings; keyless).

The ATS hiring-footprint face (0.3.95, book-761 class ⑤): the board token is the company's own
slug on boards.greenhouse.io (stripe, coinbase, airbnb — walk by company name lowercase; there
is NO central directory of boards, so the caller names the token). 404 = the token is not a
Greenhouse board (a miss, never a block — netflix/brex walk misses measured 2026-10-20).

ONE-SHOT-NO-PAGING LAW (probed 2026-12-07, stripe board): /jobs returns the ENTIRE board in a
single response (752 rows, meta.total = len(jobs)) — the API has no page parameter; a board too
big to arrive at once has never been observed.

jurisdiction GLOBAL (naming §三.3: the country is a data dimension — offices span the world —
not a source property; Greenhouse Inc's US incorporation is not the data's jurisdiction).
"""

from ..errors import SdkError

provider = {
    "id": "greenhouse",
    "baseUrl": "https://boards-api.greenhouse.io",
    "rate": {"rps": 1, "burst": 2},
    "ops": {
        # board token rides the path (slug charset; ?content=true adds the full JD HTML per row)
        "jobs": {"path": "/v1/boards/{board}/jobs", "notFound": [404], "ttl": 24 * 3600},
    },
}


def _job_row(j: dict, *, content: bool) -> dict:
    """One posting → the evidence row. departments/offices are board-optional (stripe fills
    neither → honest empty lists, not errors; airbnb fills both — the org-structure signal).
    content=True adds the full JD (upstream 'content' HTML + 'education' string)."""
    row = {
        "id": j.get("id"),
        "title": j.get("title"),
        "location": (j.get("location") or {}).get("name"),
        "departments": [d.get("name") for d in j.get("departments") or [] if (d or {}).get("name")],
        "offices": [o.get("name") for o in j.get("offices") or [] if (o or {}).get("name")],
        "first_published": j.get("first_published"),
        "updated_at": j.get("updated_at"),
        "application_deadline": j.get("application_deadline"),
        "url": j.get("absolute_url"),
    }
    if content:
        # verbatim upstream (JD HTML with inline markup; heavy — off by default for whole-board pulls)
        row["content"] = j.get("content")
        row["education"] = j.get("education")
    return row


def jobs_raw(board, *, content=False, cache=None, no_cache=False) -> dict:
    """→ {board, total, count, rows[], params, _meta}; the whole public board in one call.

    content=True appends ?content=true (the full JD HTML per row — verbatim, never stripped);
    the default lean row is the hiring-footprint shape: title × location × departments ×
    offices × dates. Hiring-signal use: first_published/updated_at diffs over repeat pulls are
    the expansion/contraction leading indicator (harvest-side duty, not this face's)."""
    from ..transport import call_provider

    b = str(board or "").strip().lower()
    if not b:
        raise SdkError("usage_error", provider="greenhouse",
                       detail="board requires the company's Greenhouse board token (slug, e.g. stripe)")
    params = {"board": b}
    if content:
        params["content"] = True
    r = call_provider(provider, "jobs", params, cache=cache, no_cache=no_cache)
    data = r["data"] or {}
    jobs = data.get("jobs") or []
    return {
        "board": b,
        "total": (data.get("meta") or {}).get("total", len(jobs)),
        "count": len(jobs),
        "rows": [_job_row(j, content=content) for j in jobs],
        "params": params,
        "_meta": r,
    }

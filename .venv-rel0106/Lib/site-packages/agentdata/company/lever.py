"""lever — Lever postings API (a company's public job postings; keyless).

The second ATS hiring-footprint face (0.3.95, book-761 class ⑤; the 2026-10-20 recipe
re-verified live 2026-12-07). The company token is the Lever slug (leverdemo is the official
demo board); like Greenhouse there is no central directory — the caller names the slug, and a
404 is a miss, not a block.

THE MODE-JSON LAW (measured 2026-10-20): /v0/postings/{company} WITHOUT mode=json answers a
302 to an HTML shell — the engine pins mode=json on every call (the JSON face is the only
supported shape here; the HTML redirect is upstream's browser default, not an error to retry).

ONE-SHOT-NO-PAGING LAW (same as Greenhouse): the whole posting list arrives in one response
(leverdemo = 10 rows; no page parameter exists upstream).

jurisdiction GLOBAL (naming §三.3 — offices/categories span the world; the country field is a
per-row data dimension).
"""

from ..errors import SdkError

provider = {
    "id": "lever",
    "baseUrl": "https://api.lever.co",
    "rate": {"rps": 1, "burst": 2},
    "ops": {
        # mode=json is pinned by the engine (THE MODE-JSON LAW); company slug rides the path
        "postings": {"path": "/v0/postings/{company}", "notFound": [404], "ttl": 24 * 3600},
    },
}


def _posting_row(p: dict, *, content: bool) -> dict:
    """One posting → the evidence row. categories carries the org-structure signal
    (department/team/location/commitment + allLocations); salaryRange rides verbatim-shaped.
    createdAt is a unix epoch in MILLISECONDS (THE MS LAW, probed: leverdemo rows carry
    13-digit values — naive seconds reading overflows datetime on Windows) → floor-divided to
    seconds and rendered ISO UTC here (deterministic, no locale)."""
    from datetime import datetime, timezone

    created = p.get("createdAt")
    created_iso = (datetime.fromtimestamp(created // 1000, tz=timezone.utc).isoformat().replace("+00:00", "Z")
                   if isinstance(created, (int, float)) and created > 0 else None)
    cat = p.get("categories") or {}
    row = {
        "id": p.get("id"),
        "title": p.get("text"),
        "department": cat.get("department"),
        "team": cat.get("team"),
        "location": cat.get("location"),
        "all_locations": cat.get("allLocations"),
        "commitment": cat.get("commitment"),
        "workplace_type": p.get("workplaceType"),
        "country": p.get("country"),
        "salary_range": p.get("salaryRange"),  # {min, max, currency, interval} verbatim-shaped; null when unpublished
        "created_at": created_iso,
        "url": p.get("hostedUrl"),
    }
    if content:
        # verbatim upstream plain JD (the 'description' HTML twin is markup-only redundancy)
        row["description_plain"] = p.get("descriptionPlain")
    return row


def postings_raw(company, *, content=False, cache=None, no_cache=False) -> dict:
    """→ {company, count, rows[], params, _meta}; the whole public posting list in one call.

    content=True adds descriptionPlain (the full JD text, verbatim — heavy on large boards,
    off by default)."""
    from ..transport import call_provider

    c = str(company or "").strip()
    if not c:
        raise SdkError("usage_error", provider="lever",
                       detail="company requires the Lever postings slug (e.g. leverdemo)")
    params = {"company": c, "mode": "json"}
    r = call_provider(provider, "postings", params, cache=cache, no_cache=no_cache)
    rows = r["data"] or []
    return {
        "company": c,
        "count": len(rows),
        "rows": [_posting_row(p, content=content) for p in rows],
        "params": params,
        "_meta": r,
    }

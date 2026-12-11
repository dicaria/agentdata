"""gb_gtr — UKRI Gateway to Research API (UK public funding projects; keyless).

No key needed (gtr.ukri.org; no stated quota — self-imposed polite 1 rps tier).
projects face (probed 2026-10-26): GET /projects?q=&s=&p=; s<10 gets an upstream 400
"Page size cannot be less than 10" (a friendly error, not a block — enforced locally as
s≥10); response shell {"project": [...]}.

THE DRIFT LAW (probed live 2026-12-07): the old /gb_gtr/api path 404s since the UKRI site
rebuild (the answer is a Next.js error shell); the live path is /gtr/api and it negotiates
Accept strictly — the versioned vendor types (application/vnd.gtr.gtr-7…) get 406, plain
application/json gets 200 (the transport default). Every call on the old baseUrl died as
upstream_unavailable 404 — a provider-level death, repaired here, not a projection nit.
0.3.93 projection axis: the list row now carries the value-bearing fields the old 8-key
projection dropped — abstract_text (233-3,968 chars, ~every row), tech_abstract_text and
potential_impact (~half the rows each), plus the topic/subject/health classification lists
(nested {researchTopic|researchSubject|healthCategory} upstream, flattened to text+percentage).
The organisation edge is a second hop into detail: list rows carry only href; following it,
links.link[] entries with rel=LEAD_ORG/PM_PER hold the participating-institution/PI edges
(same two-hop shape as climatetrace) — this face is the list only; the second hop is left
to a future face.
"""
provider = {
    "id": "gb_gtr",
    "baseUrl": "https://gtr.ukri.org/gtr/api",  # 0.3.93: /gb_gtr/api 404s since the UKRI rebuild (drift law above)
    "rate": {"rps": 1, "burst": 5},
    "ops": {
        "projects": {"path": "/projects", "method": "GET", "idempotent": True},
    },
    "ttl": {"projects": 24 * 3600},
}

_SIZE_FLOOR = 10  # s<10 gets an upstream 400 "Page size cannot be less than 10" (probe 2026-10-26)


def _classify(payload, key):
    """nested {"<key>": [{id, text, percentage, …}]} → [{text, percentage}] (the GUID id is
    internal plumbing; text+percentage is the readable payload)."""
    return [{"text": t.get("text"), "percentage": t.get("percentage")}
            for t in ((payload or {}).get(key) or []) if isinstance(t, dict)]


def _project_row(p):
    return {
        "id": p.get("id"), "title": p.get("title"), "status": p.get("status"),
        "start": p.get("start"), "end": p.get("end"),
        "grant_category": p.get("grantCategory"),
        "lead_funder": p.get("leadFunder"),
        # the 0.3.93 enrichment axis (was dropped by the old 8-key projection; the default
        # list response always carried these)
        "abstract": p.get("abstractText"),          # the project abstract (verbatim)
        "tech_abstract": p.get("techAbstractText"),  # technical abstract (sparse — honest None)
        "potential_impact": p.get("potentialImpact"),  # impact statement (sparse — honest None)
        "research_topics": _classify(p.get("researchTopics"), "researchTopic"),
        "research_subjects": _classify(p.get("researchSubjects"), "researchSubject"),
        "health_categories": _classify(p.get("healthCategories"), "healthCategory"),
        "href": p.get("href"),
    }


def projects_raw(q, *, s=20, p=1, cache=None, no_cache=False):
    """→ {total, count, rows, has_more, params, _meta}; /projects?q= direct, verbatim name.
    q required (local wall: browsing the whole corpus is not this face's use case); s≥10
    (upstream 400 wall); p≥1; upstream sends no total — a full page signals more via
    has_more (len(rows)==s, same pattern as nsf)."""
    from ..transport import call_provider
    from ..errors import SdkError

    query = str(q or "").strip()
    if not query:
        raise SdkError("usage_error", provider="gb_gtr", detail="gb_gtr_projects requires q (search term)")
    size = int(s)
    if size < _SIZE_FLOOR:
        raise SdkError("usage_error", provider="gb_gtr",
                       detail=f"s must be ≥{_SIZE_FLOOR} (upstream 400 wall: \"Page size cannot be less than 10\", probed 2026-10-26)")
    page = int(p)
    if page < 1:
        raise SdkError("usage_error", provider="gb_gtr", detail="p must be ≥1")
    params = {"q": query, "s": size, "p": page}
    r = call_provider(provider, "projects", params, cache=cache, no_cache=no_cache)
    data = r["data"] or {}
    rows = [_project_row(x) for x in data.get("project") or []]
    return {"total": None, "count": len(rows), "rows": rows,
            "has_more": len(rows) == size, "params": params, "_meta": r}

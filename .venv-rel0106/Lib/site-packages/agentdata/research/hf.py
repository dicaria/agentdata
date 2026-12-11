"""hf — Hugging Face daily papers (the social-signal corpus; keyless).

THE TWO-DAY WINDOW LAW (probed 2026-12-04): /api/papers returns the CURRENT daily-papers
window (~50 rows, id/title/upvotes/authors/summary/ai_summary) — there is NO history walk;
yesterday's window is gone upstream. Social signal (upvotes) is the value: which AI papers
the community is actually reading, a facet no scholarly index carries.

ai_summary is upstream's own one-paragraph gloss (HF's model-written TL;DR) — carried
verbatim alongside the author abstract.
"""
provider = {
    "id": "hf",
    "baseUrl": "https://huggingface.co",
    "rate": {"rps": 2, "burst": 4},
    "ops": {
        "papers": {"path": "/api/papers", "ttl": 24 * 3600, "idempotent": True},
    },
}


def _row(x):
    return {
        "arxiv_id": x.get("id"),
        "title": x.get("title"),
        "upvotes": x.get("upvotes"),
        "published_at": x.get("publishedAt"),
        "authors": [a.get("name") for a in x.get("authors") or [] if isinstance(a, dict)],
        "summary": x.get("summary"),
        "ai_summary": x.get("ai_summary"),
        "organization": x.get("organization"),
        "project_page": x.get("projectPage"),
        "url": f"https://huggingface.co/papers/{x.get('id')}" if x.get("id") else None,
    }


def papers_raw(q=None, *, cache=None, no_cache=False) -> dict:
    """→ {count, rows, window: "daily", params, _meta}; GET /api/papers. THE TWO-DAY WINDOW
    LAW: the response is the fixed current window (~50 rows), no pagination, no history —
    a count IS the whole answer. THE DEAD-Q LAW (census 2026-12-07): upstream ignores q —
    'attention' and a nonsense seed both return the identical day list; the window itself
    is the answer, filter client-side if you need a subset."""
    from ..transport import call_provider

    qq = str(q or "").strip() or None
    params = {"q": qq} if qq else {}
    r = call_provider(provider, "papers", params, cache=cache, no_cache=no_cache)
    data = r["data"] or []
    if isinstance(data, dict):   # defensive: an upstream error page parsed as JSON
        data = []
    rows = [_row(x) for x in data]
    return {"count": len(rows), "rows": rows, "window": "daily",
            "params": params, "_meta": r}

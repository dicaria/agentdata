"""datacite — DataCite DOI metadata search (research outputs as a NEW entity; keyless).

The DOI registry that is NOT Crossref: datasets, software, preprints, images — the
research-output classes DataCite mints (probed 2026-12-04: query=climate → 643,893 hits;
an arXiv preprint row carries creators[].affiliation, arXiv identifiers and FOS subjects).
Where Crossref answers "who published this paper", DataCite answers "what outputs exist
with this data/software/preprint DOI".

Pagination is bracket-shaped and the %5B%5D encoding is live-accepted (links.next in the
probe echoes page%5Bnumber%5D): page[size] + page[number] — NOT page/per_page. meta.total
is the honest count; has_more reads links.next.
"""
provider = {
    "id": "datacite",
    "baseUrl": "https://api.datacite.org",
    "rate": {"rps": 2, "burst": 4},
    "ops": {
        "dois": {"path": "/dois", "ttl": 24 * 3600, "idempotent": True},
    },
}


def _creator_names(creators):
    out = []
    for c in creators or []:
        if not isinstance(c, dict):
            continue
        out.append({
            "name": c.get("name"),
            "affiliation": [(a.get("name") if isinstance(a, dict) else a)
                            for a in c.get("affiliation") or []],
            "name_type": c.get("nameType"),
        })
    return out


def _row(x):
    a = x.get("attributes") or {}
    titles = a.get("titles") or []
    # 0.3.93: the abstract lives in descriptions[] (descriptionType=="Abstract") — take the
    # first; other description types (Methods/TechnicalInfo/…) are separate payloads, not here
    abstract = next(((d.get("description") or None)
                     for d in (a.get("descriptions") or [])
                     if isinstance(d, dict) and d.get("descriptionType") == "Abstract"), None)
    return {
        "doi": a.get("doi") or x.get("id"),
        "title": (titles[0] or {}).get("title") if titles else None,
        "abstract": abstract,
        "creators": _creator_names(a.get("creators")),
        "publisher": a.get("publisher"),
        "publication_year": a.get("publicationYear"),
        "resource_type": (a.get("types") or {}).get("resourceTypeGeneral"),
        "subjects": [s.get("subject") for s in a.get("subjects") or [] if isinstance(s, dict)],
        "url": a.get("url"),
        "citation_count": a.get("citationCount"),
        "view_count": a.get("viewCount"),
        "download_count": a.get("downloadCount"),
    }


def dois_raw(query, *, page_size=25, page=1, cache=None, no_cache=False) -> dict:
    """→ {total, count, rows, has_more, next_page, params, _meta}; GET /dois?query=&page[size]=&
    page[number]= — the bracket pagination is upstream verbatim. query required (a bare /dois
    walk is the whole 643k+ registry — bulk semantics, not a search face); page_size 1-1000
    (upstream documented wall); page ≥ 1."""
    from ..transport import call_provider
    from ..errors import SdkError

    q = str(query or "").strip()
    if not q:
        raise SdkError("usage_error", provider="datacite",
                       detail="query is required (a bare /dois walk spans the whole registry — bulk semantics)")
    ps = int(page_size)
    if not 1 <= ps <= 1000:
        raise SdkError("usage_error", provider="datacite",
                       detail=f"page_size must be 1-1000 (upstream documented wall), got {ps}")
    pg = int(page)
    if pg < 1:
        raise SdkError("usage_error", provider="datacite", detail=f"page must be ≥1, got {pg}")
    params = {"query": q, "page[size]": ps, "page[number]": pg}
    r = call_provider(provider, "dois", params, cache=cache, no_cache=no_cache)
    data = r["data"] or {}
    meta = data.get("meta") or {}
    links = data.get("links") or {}
    rows = [_row(x) for x in data.get("data") or []]
    return {
        "total": meta.get("total"), "count": len(rows), "rows": rows,
        "has_more": bool(links.get("next")),
        "next_page": pg + 1 if links.get("next") else None,
        "params": params, "_meta": r,
    }

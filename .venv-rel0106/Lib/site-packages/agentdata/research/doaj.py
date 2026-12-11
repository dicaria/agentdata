"""doaj — DOAJ article search (the OA-journal corpus; keyless).

THE CLAMP LAW (probed 2026-12-04): pageSize=101 requested answers 200 with "pageSize": 50
— upstream silently clamps at 50 instead of erroring, so the local wall is 1-50 and the
reason text says so (a requested 101 would return HALF the rows and no warning).

Path shape: /api/search/articles/{q}?pageSize=&page= — the query is a PATH segment
(full URL-encoding, build_url default), and the robots /search prefix does NOT touch
/api/search/ (checked 2026-12-04). v1 and v2 both live; v1 is the one this face rides
(bibjson rows). total=101,948 for a vaccine-class term (probed live).

bibjson quirks: identifiers are a typed list (doi/pissn/eissn), journal is a nested block
(country/issns/language/number/publisher/title/volume), the fulltext link hides in
link[] type=fulltext.
"""
provider = {
    "id": "doaj",
    "baseUrl": "https://doaj.org",
    "rate": {"rps": 1, "burst": 2},
    "ops": {
        "search": {"path": "/api/search/articles/{q}", "ttl": 24 * 3600, "idempotent": True,
                   "timeout": 45.0},
    },
}

_PAGE_SIZE_CAP = 50  # THE CLAMP LAW: 101 requested → 200 with pageSize 50 (silent upstream clamp)


def _identifier(bibjson, id_type):
    for x in bibjson.get("identifier") or []:
        if isinstance(x, dict) and x.get("type") == id_type:
            return x.get("id")
    return None


def _fulltext_link(bibjson):
    for x in bibjson.get("link") or []:
        if isinstance(x, dict) and x.get("type") == "fulltext":
            return x.get("url")
    return None


def _row(x):
    b = x.get("bibjson") or {}
    j = b.get("journal") or {}
    return {
        "id": x.get("id"),
        "doi": _identifier(b, "doi"),
        "title": b.get("title"),
        "abstract": b.get("abstract") or None,
        "year": b.get("year"), "month": b.get("month"),
        "keywords": b.get("keywords") or [],
        "authors": [{"name": a.get("name"), "affiliation": a.get("affiliation")}
                    for a in b.get("author") or []],
        "journal": {
            "title": j.get("title"), "publisher": j.get("publisher"),
            "country": j.get("country"), "issns": j.get("issns") or [],
            "language": j.get("language") or [],
            "volume": j.get("volume"), "number": j.get("number"),
        },
        "pissn": _identifier(b, "pissn"), "eissn": _identifier(b, "eissn"),
        "fulltext_url": _fulltext_link(b),
        "subjects": [s.get("term") for s in b.get("subject") or [] if isinstance(s, dict)],
        "last_updated": x.get("last_updated"),
    }


def articles_raw(q, *, page_size=25, page=1, cache=None, no_cache=False) -> dict:
    """→ {total, count, rows, page_size, page, params, _meta}; GET /api/search/articles/{q}
    (query in the path, verbatim upstream shape). q required; pageSize 1-50 (THE CLAMP LAW —
    a requested 101 is silently served as 50, so the wall is honest rather than clamped);
    page ≥ 1 (1-based)."""
    from ..transport import call_provider
    from ..errors import SdkError

    qq = str(q or "").strip()
    if not qq:
        raise SdkError("usage_error", provider="doaj",
                       detail="q is required (DOAJ article search term)")
    ps = int(page_size)
    if not 1 <= ps <= _PAGE_SIZE_CAP:
        raise SdkError("usage_error", provider="doaj",
                       detail=f"page_size must be 1-{_PAGE_SIZE_CAP} (THE CLAMP LAW: a requested 101 is "
                              f"silently served as 50 upstream, probed 2026-12-04), got {ps}")
    pg = int(page)
    if pg < 1:
        raise SdkError("usage_error", provider="doaj", detail=f"page must be ≥1 (1-based), got {pg}")
    params = {"q": qq, "pageSize": ps, "page": pg}
    r = call_provider(provider, "search", params, cache=cache, no_cache=no_cache)
    data = r["data"] or {}
    rows = [_row(x) for x in data.get("results") or []]
    return {
        "total": data.get("total"), "count": len(rows), "rows": rows,
        "page_size": ps, "page": pg,
        "params": params, "_meta": r,
    }

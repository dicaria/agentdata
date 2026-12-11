"""unpaywall — Unpaywall v2 REST (OA-copy lookup by DOI; keyless, email-param API).

THE EMAIL LAW (probed 2026-12-04): the email parameter is REQUIRED upstream — a call
without it answers 422 «Email address required in API call». Unpaywall asks for a contact
address for its polite pool; this face ships a documented placeholder by default and the
help tells heavy users to pass their own.

Rows are OPEN-COPY cards: best_oa_location (url / url_for_pdf / license / version /
evidence / host_type) is the one link that resolves, oa_status the Ferrer-Journal palette,
journal_issn_l the join key back to openalex_sources (issn_l) and DOAJ (journal.issns).
Unknown DOIs 404 → upstream_not_found (a clean round trip — not in Unpaywall is a real
answer, not an error to retry).
"""
provider = {
    "id": "unpaywall",
    "baseUrl": "https://api.unpaywall.org/v2",
    "rate": {"rps": 2, "burst": 4},
    "ops": {
        # path_safe="/": a DOI carries its suffix slash (10.1038/nature12373 — same
        # slash-bearing-path law as the TNA document_uri)
        "doi": {"path": "/{doi}", "ttl": 24 * 3600, "idempotent": True, "notFound": [404],
                "path_safe": "/"},
    },
}

# documented placeholder (Unpaywall wants a contact email for the polite pool; swap in
# your own for volume use — the help text on the face says so)
DEFAULT_EMAIL = "agentdata-sdk@example.org"


def norm_doi(doi):
    """strip doi: / https://doi.org/ / dx.doi.org wrappers; the bare 10.x/suffix form goes
    on the wire (upstream 400s otherwise — the opencitations normalization law)."""
    import re
    from ..errors import SdkError
    v = str(doi or "").strip()
    v = re.sub(r"^(https?://)?((dx\.)?doi\.org)/", "", v, flags=re.IGNORECASE)
    v = re.sub(r"^doi:", "", v, flags=re.IGNORECASE)
    v = v.strip("/")
    if not v:
        raise SdkError("usage_error", provider="unpaywall",
                       detail=f"doi is required (bare 10.x/suffix; wrappers are stripped), got '{doi}'")
    return v


def _oa_location(loc):
    if not isinstance(loc, dict):
        return None
    return {
        "url": loc.get("url"), "url_for_pdf": loc.get("url_for_pdf"),
        "license": loc.get("license"), "version": loc.get("version"),
        "evidence": loc.get("evidence"), "host_type": loc.get("host_type"),
    }


def doi_raw(doi, *, email=None, cache=None, no_cache=False) -> dict:
    """→ {doi, is_oa, oa_status, journal_name, journal_issn_l, genre, published_date, title,
    has_repository_copy, best_oa, oa_locations[], n_oa_locations, params, _meta}; GET /{doi}?email= direct.
    The email param is REQUIRED upstream (422 without — probed 2026-12-04); None here ships
    the documented placeholder (DEFAULT_EMAIL).
    0.3.93: oa_locations[] carries the full copy list (was: a bare count) — each copy keeps
    its own license/version/host_type, best_oa stays the resolving-link shortcut."""
    from ..transport import call_provider
    from ..errors import SdkError

    d = norm_doi(doi)
    em = str(email or "").strip() or DEFAULT_EMAIL
    params = {"doi": d, "email": em}
    r = call_provider(provider, "doi", params, cache=cache, no_cache=no_cache)
    data = r["data"] or {}
    return {
        "doi": data.get("doi") or d,
        "is_oa": data.get("is_oa"),
        "oa_status": data.get("oa_status"),
        "journal_name": data.get("journal_name"),
        "journal_issn_l": data.get("journal_issn_l"),
        "genre": data.get("genre"),
        "published_date": data.get("published_date"),
        "title": data.get("title"),
        "has_repository_copy": data.get("has_repository_copy"),
        "best_oa": _oa_location(data.get("best_oa_location")),
        # 0.3.93: the FULL copy list rides (each entry with its own license/version/host_type —
        # green multi-copy cases were previously flattened to a count); best_oa above stays the
        # "the one link that resolves" shortcut
        "oa_locations": [loc for loc in (_oa_location(x) for x in data.get("oa_locations") or [])
                         if loc is not None],
        "n_oa_locations": len(data.get("oa_locations") or []),
        "params": params, "_meta": r,
    }

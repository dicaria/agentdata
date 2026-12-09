"""biorxiv — bioRxiv/medRxiv details API (preprint metadata stream; keyless).

No key needed (api.biorxiv.org; no stated quota — self-imposed polite 1 rps tier; for heavy
loads use the upstream S3 bulk files). details face, interval stream (probed 2026-10-26:
2026-10-01→20 total 4,619): GET /details/biorxiv/{from}/{to}/{cursor}; response
{messages:[{status,count,total,…}], collection:[…]}.
Three traps: count/total inside messages are strings ('30'/'4619') and must be normalized
to int; the per-row authors field is a semicolon-joined string ("Balch, J. K.; McIntosh,
T. L.; …"), not an array; jatsxml is a URL to the full-text XML (not inline) — full-text
bulk belongs on the jatsxml links, this face is metadata only.
"""
provider = {
    "id": "biorxiv",
    "baseUrl": "https://api.biorxiv.org",
    "rate": {"rps": 1, "burst": 5},
    "ops": {
        # 0.3.88 E28: the server segment is parameterized (biorxiv|medrxiv — one endpoint,
        # two servers; the path template carries it verbatim)
        "details": {"path": "/details/{server}/{from_date}/{to_date}/{cursor}", "method": "GET", "idempotent": True},
    },
    "ttl": {"details": 24 * 3600},
}

_SERVERS = ("biorxiv", "medrxiv")


def _int_or_none(v):
    try:
        return int(str(v))
    except (TypeError, ValueError):
        return None


def _detail_row(c):
    return {
        "doi": c.get("doi"), "title": c.get("title"), "category": c.get("category"),
        "date": c.get("date"), "version": c.get("version"),
        # 0.3.93: the abstract rides verbatim (upstream carries it per record; measured
        # 2026-12-07: 1,252-1,702 chars on a live page) — the preprint's payload, not an extra
        "abstract": c.get("abstract"),
        "authors": c.get("authors"),  # semicolon-joined string (upstream verbatim)
        "author_corresponding": c.get("author_corresponding"),
        "author_corresponding_institution": c.get("author_corresponding_institution"),
        "jatsxml_url": c.get("jatsxml"),  # full-text XML link (URL string, not inline)
    }


def details_raw(from_date, to_date, *, cursor=0, server="biorxiv", cache=None, no_cache=False):
    """→ {total, count, rows, has_more, params, _meta}; /details/{server}/{from}/{to}/{cursor} direct.
    from_date/to_date required (YYYY-MM-DD interval); server closed set biorxiv|medrxiv
    (0.3.88 E28 parameter expansion — the same endpoint serves both preprint servers);
    total=total papers in the interval (string normalized to int); upstream does not echo the
    page size — has_more judges the boundary conservatively (a non-empty page may not be the
    end; an empty page certainly is).
    THE ROW-OFFSET CURSOR LAW (census 2026-12-07, raw-probed): the {cursor} segment is a ROW
    START OFFSET, not a page index — cursor=1 returns the page-1 list shifted by exactly one
    row, cursor=30 skips 30 rows into a disjoint set. Page through with cursor += count of
    the previous page (30), not cursor += 1.
    NOTE (2026-12-04): api.biorxiv.org answered 500 on BOTH servers during the E28 triage window
    (upstream outage — the same endpoint the existing biorxiv_details face rides; their own probe
    the same day got 200). A 500 here is transient-unavailable, not a wall."""
    from ..transport import call_provider
    from ..errors import SdkError

    sv = str(server or "biorxiv").strip().lower()
    if sv not in _SERVERS:
        raise SdkError("usage_error", provider="biorxiv",
                       detail=f"server closed set is {'|'.join(_SERVERS)}, got '{server}'")
    fd = str(from_date or "").strip()
    td = str(to_date or "").strip()
    if not fd or not td:
        raise SdkError("usage_error", provider="biorxiv",
                       detail="biorxiv_details requires from_date and to_date (YYYY-MM-DD interval)")
    cur = int(cursor)
    if cur < 0:
        raise SdkError("usage_error", provider="biorxiv", detail="cursor must be ≥0 (row start offset)")
    params = {"server": sv, "from_date": fd, "to_date": td, "cursor": cur}
    r = call_provider(provider, "details", params, cache=cache, no_cache=no_cache)
    data = r["data"] or {}
    m0 = (data.get("messages") or [{}])[0] or {}
    rows = [_detail_row(c) for c in data.get("collection") or []]
    total = _int_or_none(m0.get("total"))
    count = _int_or_none(m0.get("count"))
    return {"total": total, "count": count if count is not None else len(rows),
            "rows": rows, "has_more": bool(rows), "params": params, "_meta": r}

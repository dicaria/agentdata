"""gdelt — GDELT v2 global news event stream, the lastupdate.txt file face (keyless).

economy global-events lane (0.3.91; admitted from wrap-batch2 booklet 753, closing booklet 84's
documented-API reading against this egress, probed live 2026-12-04, pln6/). GDELT's v2 API is
429-punishing (the booklet 84 caveat, re-measured), but the FILE line is the open front door:
data.gdeltproject.org robots answers 404 (no rules at all) and /gdeltv2/lastupdate.txt is the
rolling 15-minute window pointer — THE MANIFEST-IS-THE-CONTRACT law: each of the three lines is
"<bytes> <md5> <url>", so the byte count is an a-priori integrity check (a HEAD
Content-Length that disagrees with the manifest means a torn window — never re-download) and
the md5 verifies the zip after download without trusting anything else.

Measured contract (live 2026-12-04): exactly 3 lines — export.CSV.zip (the event table,
~59 KB compressed per window), mentions.CSV.zip (~78 KB) and gkg.csv.zip (the global knowledge
graph, ~3.9 MB); URLs are http:// (NOT https — a url regex anchored on https silently drops all
three; the https HOST endpoint itself serves the manifest fine, so the provider baseUrl stays
https and the row URLs pass through verbatim); the URL embeds the window stamp
YYYYMMDDHHMMSS (e.g. 20261204101500 = 2026-12-04T10:15:00Z); Last-Modified on the zip matched
the same-day window in the manifest. The face returns pointers, never the archives — the
quarter-hourly bulk is harvest-lane semantics, not a query face.
TTL 300s: the window rolls every 15 minutes, a longer cache would serve stale pointers.
"""
provider = {
    "id": "gdelt",
    "baseUrl": "https://data.gdeltproject.org",
    "rate": {"rps": 1, "burst": 2},
    "ops": {
        "lastupdate": {"path": "/gdeltv2/lastupdate.txt", "timeout": 30.0, "accept": "text"},
    },
    "ttl": {"lastupdate": 300},
}

_KINDS = ("export", "mentions", "gkg")


def lastupdate_raw(*, cache=None, no_cache=False):
    """→ {rows[], window, _meta}. rows = one per manifest line: {kind, bytes, md5, url,
    window} — export (the event table) / mentions (story-mention pairs) / gkg (the global
    knowledge graph); bytes is the manifest-declared size (the a-priori check), md5 verifies
    after download, url is the http:// archive verbatim, window is the YYYYMMDDHHMMSS stamp
    parsed to an ISO instant. A malformed line fails loudly (shape drift), never silently."""
    from ..errors import SdkError
    from ..transport import call_provider

    r = call_provider(provider, "lastupdate", {}, cache=cache, no_cache=no_cache)
    text = r["data"]
    rows = []
    for ln in (text or "").splitlines():
        ln = ln.strip()
        if not ln:
            continue
        parts = ln.split()
        if len(parts) != 3 or not parts[0].isdigit() or not parts[1].isalnum() or len(parts[1]) != 32:
            raise SdkError("upstream_unavailable", provider="gdelt",
                           detail=f"lastupdate.txt line is not the '<bytes> <md5> <url>' contract "
                                  f"(got {ln[:80]!r}) — shape drift, do not re-pin blindly")
        size, md5, url = parts
        kind = next((k for k in _KINDS if f".{k}." in url), None)
        stamp = url.rsplit("/", 1)[-1].split(".")[0] if "/" in url else ""
        window = None
        if stamp.isdigit() and len(stamp) == 14:
            window = (f"{stamp[0:4]}-{stamp[4:6]}-{stamp[6:8]}T{stamp[8:10]}:{stamp[10:12]}:{stamp[12:14]}Z")
        rows.append({"kind": kind, "bytes": int(size), "md5": md5, "url": url, "window": window})
    kinds = [x["kind"] for x in rows]
    if sorted(k for k in kinds if k) != sorted(_KINDS):
        raise SdkError("upstream_unavailable", provider="gdelt",
                       detail=f"expected the export/mentions/gkg trio in the manifest, got {kinds}")
    return {"rows": rows, "count": len(rows), "window": rows[0]["window"] if rows else None,
            "_meta": r}

"""nl_ndw — NDW (Nationale Databank Wegverkeersgegevens) open-data file index
(opendata.ndw.nu; keyless).

transportation face (0.3.103 = batch E37; admitted from research booklet 782, re-probed
live 2026-12-09, tmp/probe-transport-03101/ probe2). One face: the open-data file index —
opendata.ndw.nu serves an Apache autoindex HTML (18 KB, ~31 dataset files live
2026-12-09: actueel_beeld.xml.gz, charging_point_locations.geojson.gz, ...) and this face
parses it into rows (file name + href). The bodies themselves (DATEX II / geojson.gz) are
batch-pipeline territory — the face is the coordinates, same posture as euasl_datasets.

THE AUTOINDEX LAW (probe2): the index sorts by name (?C=N;O=D links are the Apache sort
headers — filtered out of rows); file rows are the hrefs without a query part. Filenames
are stable and self-describing (dataset_artifact.extension).

Licence: CC0 1.0 — docs.ndw.nu/algemeen/data-gebruiksvoorwaarden/ states verbatim (23 Oct
2026): "wordt de door NDW als open data beschikbaar gestelde informatie aangeboden onder
de Creative Commons Zero (CC0 1.0) licentie"; attribution is appreciated but not required.
Robots: opendata.ndw.nu unlisted = crawlable (booklet-782 robots sweep 2026-12-09).
Politeness 0.5 rps (no published quota; a static-ish index).
"""
from ..errors import SdkError

_FILE_RE = __import__("re").compile(r'<a\s+href="([^"?]+)"[^>]*>[^<]*</a>')

provider = {
    "id": "nl_ndw",
    "baseUrl": "https://opendata.ndw.nu",
    "rate": {"rps": 0.5, "burst": 2},
    "ops": {
        "index": {"path": "/", "accept": "text", "ttl": 7 * 86400},
    },
    "ttl": {},
}


def index_raw(*, limit=50, offset=0, cache=None, no_cache=False):
    """→ {total, count, offset, limit_applied, licence, rows[], params, _meta}. The open-data
    file index — rows = {file, href} sorted by name (the Apache sort-header links are
    filtered; hrefs are absolute). Filenames are stable; the bodies (DATEX II / geojson.gz)
    go through the batch pipeline, this face gives coordinates. limit/offset are LOCAL
    slices over the one cached fetch."""
    from ..transport import call_provider

    try:
        lim, off = int(limit), int(offset)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="nl_ndw",
                       detail=f"limit must be an integer 1-500 and offset an integer >= 0, "
                              f"got limit={limit!r} offset={offset!r}")
    if not 1 <= lim <= 500:
        raise SdkError("usage_error", provider="nl_ndw",
                       detail=f"limit must be 1-500 (a local slice), got {limit!r}")
    if off < 0:
        raise SdkError("usage_error", provider="nl_ndw",
                       detail=f"offset must be >= 0 (a local slice offset), got {offset!r}")
    r = call_provider(provider, "index", {}, cache=cache, no_cache=no_cache)
    html = r["data"] if isinstance(r["data"], str) else ""
    base = provider["baseUrl"].rstrip("/")
    rows = []
    for href in _FILE_RE.findall(html):
        if href.startswith(("http://", "https://")):
            continue  # the page nav (www.ndw.nu / mijn.ndw.nu) rides absolute links — file rows are relative
        name = href.rsplit("/", 1)[-1]
        if name:
            rows.append({"file": name, "href": base + "/" + href.lstrip("/")})
    return {"total": len(rows), "count": len(rows[off:off + lim]), "offset": off,
            "limit_applied": lim, "licence": "CC0 1.0",
            "rows": rows[off:off + lim], "params": {}, "_meta": r}

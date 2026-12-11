"""us_dot — US DOT Socrata open-data doors (data.transportation.gov; keyless).

transportation face (0.3.103 = batch E37; admitted from research booklet 782, re-probed
live 2026-12-09, tmp/probe-transport-03101/ probe1). Two faces: the Socrata catalog search
(/api/catalog/v1) and the generic resource-rows door (/resource/{4x4}.json) — the
discovery + rows pair that turns ANY host dataset into queryable rows (us_fmcsa_carriers
is the curated precedent: az4n-8mr2).

THE FEDERATED-CATALOG LAW (probe1, measured): /api/catalog/v1 on data.transportation.gov
searches the WHOLE Socrata network — q=railroads answered the City of Austin "Railroads"
dataset first (results[].metadata.domain carries the true host, e.g.
datahub.austintexas.gov; the attribution rides results[].resource verbatim). The
domains param that would host-limit is DEAD upstream (always 0 results) — host filtering
is a LOCAL post-filter on metadata.domain, never sent. resultSetSize is the honest
total envelope-wide.

THE SOQL DOOR LAW: resource rows take the Socrata $-param verbatim channel (same contract
as us_fmcsa: $where raw SoQL / $limit 1-500 / $offset>=0 / $order); ids are 4x4 codes —
take them from catalog rows whose metadata.domain == data.transportation.gov (a foreign
4x4 is a not-found on this host, and a legal empty). Socrata omits null fields per row —
key sets differ between rows.

Robots (2026-12-09): Crawl-delay: 1 (politeness 0.5 rps is the stricter tier);
/resource/, /api/views, /api/catalog/v1 unlisted = crawlable; /api/odata/ is dead (404).
Licence: per-dataset — catalog rows carry upstream attribution/license metadata verbatim
(this is the evidence the caller sees); the host is a US federal open-data portal.
Politeness 0.5 rps.
"""
from ..errors import SdkError

provider = {
    "id": "us_dot",
    "baseUrl": "https://data.transportation.gov",
    "rate": {"rps": 0.5, "burst": 2},
    "ops": {
        "catalog": {"path": "/api/catalog/v1", "ttl": 3600},
        "resource": {"path": "/resource/{id}.json", "path_safe": "-_", "ttl": 3600},
    },
    "ttl": {},
}


def catalog_raw(q=None, *, limit=20, offset=0, cache=None, no_cache=False):
    """→ {total, count, offset, limit_applied, rows[], params, _meta}. Socrata federated
    catalog search — rows verbatim (resource.id is the 4x4, resource.attribution the
    publisher line, metadata.domain the true host). q required (upstream answers empty
    without it); limit/offset ride upstream (catalog is paged server-side). THE FEDERATED
    LAW: results span the whole Socrata network — filter locally on metadata.domain to
    keep only data.transportation.gov rows."""
    from ..transport import call_provider

    query = str(q or "").strip()
    if not query:
        raise SdkError("usage_error", provider="us_dot",
                       detail="q is required (e.g. 'railroads' — the catalog federates the whole "
                              "Socrata network, so the more specific the better)")
    try:
        lim, off = int(limit), int(offset)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="us_dot",
                       detail=f"limit must be an integer 1-100 and offset an integer >= 0, "
                              f"got limit={limit!r} offset={offset!r}")
    if not 1 <= lim <= 100:
        raise SdkError("usage_error", provider="us_dot",
                       detail=f"limit must be 1-100 (catalog pages are heavy — metadata blocks per row), "
                              f"got {limit!r}")
    if off < 0:
        raise SdkError("usage_error", provider="us_dot",
                       detail=f"offset must be >= 0, got {offset!r}")
    params = {"q": query, "limit": lim, "offset": off}
    r = call_provider(provider, "catalog", params, cache=cache, no_cache=no_cache)
    doc = r["data"] or {}
    rows = doc.get("results") or []
    total = doc.get("resultSetSize")
    return {"total": total if isinstance(total, int) else len(rows),
            "count": len(rows), "offset": off, "limit_applied": lim,
            "rows": rows, "params": params, "_meta": r}


def resource_rows_raw(id, where=None, *, limit=20, offset=0, order=None,
                      cache=None, no_cache=False):
    """→ {rows[], count, limit_applied, params, _meta}. The generic resource-rows door:
    id is the 4x4 dataset code (from catalog rows hosted on data.transportation.gov, or a
    known id like us_fmcsa's az4n-8mr2). where is the raw SoQL $where verbatim channel;
    limit/offset/order mirror the Socrata $-params (1-500). No total echo — none faked
    (count rows via a $select=count(*) through the same door)."""
    from ..transport import call_provider

    rid = str(id or "").strip()
    if not rid:
        raise SdkError("usage_error", provider="us_dot",
                       detail="id is required (a Socrata 4x4 dataset code, e.g. 'az4n-8mr2')")
    try:
        lim, off = int(limit), int(offset)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="us_dot",
                       detail=f"limit must be an integer 1-500 and offset an integer >= 0, "
                              f"got limit={limit!r} offset={offset!r}")
    if not 1 <= lim <= 500:
        raise SdkError("usage_error", provider="us_dot",
                       detail=f"limit must be 1-500 (politeness cap), got {limit!r}")
    if off < 0:
        raise SdkError("usage_error", provider="us_dot",
                       detail=f"offset must be >= 0, got {offset!r}")
    params = {"$limit": lim, "$offset": off}
    w = str(where or "").strip()
    if w:
        params["$where"] = w
    o = str(order or "").strip()
    if o:
        params["$order"] = o
    r = call_provider(provider, "resource", {"id": rid, **params}, cache=cache, no_cache=no_cache)
    return {"rows": r["data"] or [], "count": len(r["data"] or []), "limit_applied": lim,
            "params": {"id": rid, **params}, "_meta": r}

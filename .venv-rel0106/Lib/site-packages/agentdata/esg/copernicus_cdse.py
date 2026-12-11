"""copernicus_cdse — Copernicus Data Space Ecosystem product catalogue (OData v1; keyless).

esg Earth-observation face (0.3.100; admitted from research booklet 765 esg-de-sweep, re-probed
live 2026-12-08, tmp/probe-esg-0399/). catalogue.dataspace.copernicus.eu/odata/v1/Products is
the open catalogue over the Sentinel archives: rows carry Id (UUID — the hard key), Name (the
SAFE product name, e.g. S2B_MSIL2A_20261208T065259_N0513_R020_T40REN_…), ContentLength,
PublicationDate, Online/EvictionDate, S3Path (the DIRECT object path — /eodata/Sentinel-2/MSI/
L2A/2026/12/8/… — the download coordinate), Checksum[], ContentDate and the Footprint/GeoFootprint
geometry. Paging is OData: @odata.nextLink rides every answer; $skip measured working
(skip=10&top=3 -> 200, offset walk), $top=100 answered 200 (183 KB).

枚举先问律 (measured 2026-12-08): the collection filter field is the NAVIGATION property
Collection/Name — a bare CollectionName makes the upstream 400 with the self-reporting
"Parameters should start with $" enum list; an unknown collection VALUE gets the equally
self-describing 400 {"message":"Invalid value: SENTINEL-99"}. So collection passes through
verbatim — the upstream 400 self-validates (the climatetrace subsectors precedent), no local
closed set is maintained.

Sentinel-2 products publish within ~an hour of sensing (PublicationDate on the probe day:
sensed 06:52Z -> published 09:25Z) — the face defaults to the newest slice: $orderby=
PublicationDate desc, temporal window via since/until on ContentDate/Start. Robots: 404 =
no restrictions (RFC 9309 4xx rule). License: Sentinel data is free-full-open with source
credit (Delegated Regulation (EU) 2023/2491 regime) — known-declared with gap: the
dataspace.copernicus.eu terms pages answer soft-404 SPA shells from this egress.
No published quota on the catalogue -> 0.5 rps, TTL 1h (fresh publications roll hourly).
"""
provider = {
    "id": "copernicus_cdse",
    "baseUrl": "https://catalogue.dataspace.copernicus.eu",
    "rate": {"rps": 0.5, "burst": 2},
    "ops": {
        "products": {"path": "/odata/v1/Products", "timeout": 60.0},
    },
    "ttl": {"products": 3600},
}

_LIMIT_CAP = 100  # $top=100 measured 200 (183 KB); politeness cap


def _fmt(dt):
    return str(dt or "").strip()


def products_raw(collection=None, since=None, until=None, *,
                 limit=10, offset=0, cache=None, no_cache=False):
    """→ {count, limit_applied, offset, total_estimate, rows[], next_page, params, _meta}.
    collection is the OData navigation-property value (Collection/Name eq '<collection>') —
    e.g. SENTINEL-1 / SENTINEL-2 / SENTINEL-3 / SENTINEL-5P pass through verbatim, the upstream
    400 self-describes invalid values; since/until are ISO datetimes on ContentDate/Start
    (both optional, combinable); rows carry S3Path (direct object path) + Checksum + Footprint;
    next_page is the upstream @odata.nextLink (None when exhausted)."""
    import urllib.parse
    from ..errors import SdkError
    from ..transport import call_provider

    conds = []
    col = str(collection or "").strip()
    if col:
        conds.append(f"Collection/Name eq '{col}'")
    sn, un = _fmt(since), _fmt(until)
    if sn:
        conds.append(f"ContentDate/Start gt {sn}")
    if un:
        conds.append(f"ContentDate/Start lt {un}")
    params = {}
    if conds:
        params["$filter"] = " and ".join(conds)
    try:
        lim = int(limit)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="copernicus_cdse",
                       detail=f"limit must be an integer 1-{_LIMIT_CAP}, got {limit!r}")
    if not 1 <= lim <= _LIMIT_CAP:
        raise SdkError("usage_error", provider="copernicus_cdse",
                       detail=f"limit must be 1-{_LIMIT_CAP} (politeness cap; $top=100 measured 200), got {limit!r}")
    params["$top"] = lim
    try:
        off = int(offset)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="copernicus_cdse",
                       detail=f"offset must be an integer >= 0, got {offset!r}")
    if off < 0:
        raise SdkError("usage_error", provider="copernicus_cdse",
                       detail=f"offset must be >= 0, got {offset!r}")
    if off:
        params["$skip"] = off
    params["$orderby"] = "PublicationDate desc"

    # build_url's urlencode wire form (%24 keys, +-for-space) measured 200 on CDSE 2026-12-08
    # (probe: %24filter=Collection%2FName+eq+%27SENTINEL-2%27... -> 3 items)
    r = call_provider(provider, "products", params, cache=cache, no_cache=no_cache)
    doc = r["data"] or {}
    rows = doc.get("value")
    if not isinstance(rows, list):
        raise SdkError("upstream_unavailable", provider="copernicus_cdse",
                       detail="CDSE OData answered an unexpected shape (no value[] — maintenance or shape drift)")
    return {"count": len(rows), "limit_applied": lim, "offset": off,
            "rows": rows, "next_page": doc.get("@odata.nextLink"),
            "params": params, "_meta": r}

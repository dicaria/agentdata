"""fi_digitraffic_marine — Fintraffic Digitraffic marine track (meri.digitraffic.fi; keyless).

transportation face (0.3.103 = batch E37; admitted from research booklet 782, re-probed
live 2026-12-09, tmp/probe-transport-03101/ probe2). Two faces: the AIS vessel static
register (/api/ais/v1/vessels — 786 vessels live 2026-12-09: mmsi/imo/name/callSign/
shipType/destination/eta/draught/posType/referencePointA-D/timestamp) and the AIS location
stream snapshot (/api/ais/v1/locations — GeoJSON FeatureCollection, mmsi at feature level,
geometry + properties with sog/cog/navStat...).

THE GZIP-MANDATORY LAW and THE SELF-IDENTIFICATION QUOTA LAW apply verbatim from the road
track (see fi_digitraffic_road) — same platform contract on the meri vhost: identity -> 406,
Digitraffic-User raises the anonymous quota, keyless-only.

The vessels register is the entity spine (mmsi key, imo cross-key into ship registers);
the locations snapshot is a live state (rolling continuously — TTL 300 s). The static
register rolls slowly (TTL 7 d). Licence: CC BY 4.0 (same digitraffic.fi terms verbatim).
Politeness 1 rps.
"""
from ..errors import SdkError

_DIGI_HEADERS = {"Accept-Encoding": "gzip", "Digitraffic-User": "agentdata"}
_LIMIT_CAP = 500  # a local slice cap (envelope size, not upstream politeness)

provider = {
    "id": "fi_digitraffic_marine",
    "baseUrl": "https://meri.digitraffic.fi",
    "rate": {"rps": 1, "burst": 2},
    "ops": {
        "vessels": {"path": "/api/ais/v1/vessels", "headers": _DIGI_HEADERS, "ttl": 7 * 86400},
        "locations": {"path": "/api/ais/v1/locations", "headers": _DIGI_HEADERS, "ttl": 300},
    },
    "ttl": {},
}


def _slice(limit, offset):
    try:
        lim, off = int(limit), int(offset)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="fi_digitraffic_marine",
                       detail=f"limit must be an integer 1-{_LIMIT_CAP} and offset an integer >= 0, "
                              f"got limit={limit!r} offset={offset!r}")
    if not 1 <= lim <= _LIMIT_CAP:
        raise SdkError("usage_error", provider="fi_digitraffic_marine",
                       detail=f"limit must be 1-{_LIMIT_CAP} (a local slice — limit/offset never ride "
                              f"the wire, one cached fetch serves every slice), got {limit!r}")
    if off < 0:
        raise SdkError("usage_error", provider="fi_digitraffic_marine",
                       detail=f"offset must be >= 0 (a local slice offset), got {offset!r}")
    return lim, off


def vessels_raw(*, limit=50, offset=0, cache=None, no_cache=False):
    """→ {total, count, offset, limit_applied, licence, rows[], params, _meta}. AIS vessel
    static register — rows verbatim (mmsi key, imo cross-key, name, callSign, shipType,
    destination, eta, draught, referencePointA-D, posType, timestamp). limit/offset are LOCAL
    slices over the one cached fetch."""
    from ..transport import call_provider

    lim, off = _slice(limit, offset)
    r = call_provider(provider, "vessels", {}, cache=cache, no_cache=no_cache)
    rows = r["data"] or []
    return {"total": len(rows), "count": len(rows[off:off + lim]), "offset": off,
            "limit_applied": lim, "licence": "CC BY 4.0",
            "rows": rows[off:off + lim], "params": {}, "_meta": r}


def marine_locations_raw(*, limit=50, offset=0, cache=None, no_cache=False):
    """→ {total, count, offset, limit_applied, licence, data_updated_time, rows[], params, _meta}.
    AIS location snapshot (GeoJSON FeatureCollection) — rows are the features verbatim
    (mmsi at feature level, geometry Point, properties with sog/cog/navStat...); join to the
    vessels register on mmsi. A live state rolling continuously (TTL 300 s); limit/offset are
    LOCAL slices over the one cached fetch."""
    from ..transport import call_provider

    lim, off = _slice(limit, offset)
    r = call_provider(provider, "locations", {}, cache=cache, no_cache=no_cache)
    doc = r["data"] or {}
    feats = doc.get("features") or []
    return {"total": len(feats), "count": len(feats[off:off + lim]), "offset": off,
            "limit_applied": lim, "licence": "CC BY 4.0",
            "data_updated_time": doc.get("dataUpdatedTime"),
            "rows": feats[off:off + lim], "params": {}, "_meta": r}

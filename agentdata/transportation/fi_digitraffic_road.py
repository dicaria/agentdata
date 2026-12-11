"""fi_digitraffic_road — Fintraffic Digitraffic road track (tie.digitraffic.fi; keyless).

transportation face (0.3.103 = batch E37; admitted from research booklet 782, re-probed
live 2026-12-09, tmp/probe-transport-03101/ probe2/probe3/probe4). Two faces: the roadworks
traffic-message v2 feed (/api/traffic-message/v2/roadworks, GeoJSON FeatureCollection, 316
features / 3.9 MB live 2026-12-09) and the road-weather station readings roll
(/api/weather/v1/stations/data, 533 stations with sensorValues[] each / 7.1 MB live).

THE GZIP-MANDATORY LAW (probe2, re-verified): Accept-Encoding: identity -> 406 on the
weather v1 doors — gzip is not an optimization here, it is the only accepted contract.
The ops declare the Accept-Encoding: gzip request header (transport extension 8b) and the
transport layer decodes the gzipped body (extension 13).

THE SELF-IDENTIFICATION QUOTA LAW: the Digitraffic-User request header raises the
anonymous quota (60/min/IP baseline); the ops send "agentdata" (the documented
self-identification channel, no credentials involved). weathercam doors reject an
Authorization header with 400 — keyless is also the only mode.

THE SUNSET LAW (probe2/probe4): the whole /api/weather/v1 family (stations, stations/data,
forecast-sections) carries deprecation: true + sunset: Tue, 13 Apr 2027 on every response,
with NO documented successor yet (the docs page shows only weather/v1; weathercam v1 is
NOT deprecated). road_weather ships with the sunset surfaced in its own envelope from the
live response headers (resp_headers extension 11) — the re-probe trigger is the sunset
date or a successor announcement; roadworks carries no deprecation headers.
Licence: CC BY 4.0 — the tie docs/terms page states verbatim "Source: Fintraffic /
digitraffic.fi, license CC 4.0 BY". Politeness 1 rps.
"""
from ..errors import SdkError

_DIGI_HEADERS = {"Accept-Encoding": "gzip", "Digitraffic-User": "agentdata"}
_LIMIT_CAP = 500  # a local slice cap (envelope size, not upstream politeness)


provider = {
    "id": "fi_digitraffic_road",
    "baseUrl": "https://tie.digitraffic.fi",
    "rate": {"rps": 1, "burst": 2},
    "ops": {
        "roadworks": {"path": "/api/traffic-message/v2/roadworks", "headers": _DIGI_HEADERS,
                      "ttl": 3600, "timeout": 90.0},
        "road_weather": {"path": "/api/weather/v1/stations/data", "headers": _DIGI_HEADERS,
                         "ttl": 1800, "timeout": 120.0, "resp_headers": True},
    },
    "ttl": {},
}


def _slice(limit, offset):
    try:
        lim, off = int(limit), int(offset)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="fi_digitraffic_road",
                       detail=f"limit must be an integer 1-{_LIMIT_CAP} and offset an integer >= 0, "
                              f"got limit={limit!r} offset={offset!r}")
    if not 1 <= lim <= _LIMIT_CAP:
        raise SdkError("usage_error", provider="fi_digitraffic_road",
                       detail=f"limit must be 1-{_LIMIT_CAP} (a local slice — limit/offset never ride "
                              f"the wire, one cached fetch serves every slice), got {limit!r}")
    if off < 0:
        raise SdkError("usage_error", provider="fi_digitraffic_road",
                       detail=f"offset must be >= 0 (a local slice offset), got {offset!r}")
    return lim, off


def roadworks_raw(*, limit=50, offset=0, cache=None, no_cache=False):
    """→ {total, count, offset, limit_applied, licence, data_updated_time, rows[], params, _meta}.
    Roadworks traffic messages v2 (GeoJSON FeatureCollection) — rows are the features verbatim
    (geometry + properties: situationId/situationType/version/versionTime/releaseTime,
    trafficAnnouncementType, announcements[], contact). limit/offset are LOCAL slices over the
    one cached fetch (the upstream takes no paging params)."""
    from ..transport import call_provider

    lim, off = _slice(limit, offset)
    r = call_provider(provider, "roadworks", {}, cache=cache, no_cache=no_cache)
    doc = r["data"] or {}
    feats = doc.get("features") or []
    return {"total": len(feats), "count": len(feats[off:off + lim]), "offset": off,
            "limit_applied": lim, "licence": "CC BY 4.0",
            "data_updated_time": doc.get("dataUpdatedTime"),
            "rows": feats[off:off + lim], "params": {}, "_meta": r}


def road_weather_raw(*, limit=50, offset=0, cache=None, no_cache=False):
    """→ {total, count, offset, limit_applied, licence, data_updated_time, deprecation, sunset,
    rows[], params, _meta}. Road-weather station readings (stations[] each carrying id,
    dataUpdatedTime and sensorValues[]: name e.g. ILMA (air), shortName, value, unit,
    measuredTime). THE SUNSET LAW rides in the envelope: deprecation/sunset mirror the live
    response headers (deprecation: true + sunset: Tue, 13 Apr 2027) — the face ships with the
    retirement documented, the re-probe trigger is the sunset date or a successor announcement.
    limit/offset are LOCAL slices over the one cached fetch."""
    from ..transport import call_provider

    lim, off = _slice(limit, offset)
    r = call_provider(provider, "road_weather", {}, cache=cache, no_cache=no_cache)
    doc = r["data"] or {}
    stations = doc.get("stations") or []
    rh = (r.get("resp_headers") or {}) if isinstance(r.get("resp_headers"), dict) else {}
    rh_l = {str(k).lower(): v for k, v in rh.items()}  # case-insensitive: urllib/HTTP-1.1 delivers Title-Case ('Deprecation'), the HTTP/2 wire shape is lowercase
    return {"total": len(stations), "count": len(stations[off:off + lim]), "offset": off,
            "limit_applied": lim, "licence": "CC BY 4.0",
            "data_updated_time": doc.get("dataUpdatedTime"),
            "deprecation": str(rh_l.get("deprecation") or "").strip() or None,
            "sunset": str(rh_l.get("sunset") or "").strip() or None,
            "rows": stations[off:off + lim], "params": {}, "_meta": r}

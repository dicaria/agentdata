"""us_nws — US National Weather Service API (api.weather.gov; keyless).

esg environmental-monitoring face (0.3.105 = batch E39; admitted from research booklet 783
esg-sweep, re-probed live 2026-12-10, tmp/probe-esg-03105/ probe1-2). Four faces ride the API:
the active-alerts feed, its count summary, the point forecast (lat/lon -> NWS grid -> forecast
periods) and the latest observation at a station.

THE HUMAN-USE-API EXCEPTION LAW (the first face shipped under the user's booklet-770 ruling;
the three-piece trail is carried here and in the registry row):
  1. robots verbatim — api.weather.gov/robots.txt is `User-agent: *` / `Disallow: /` (26 B,
     tmp/probe-esg-03105/robots_api_weather_gov.body, read BEFORE any API call).
  2. documented REST — the service publishes its own OpenAPI 3.1 contract at
     api.weather.gov/openapi.json (122,897 B) and documents the API at
     weather.gov/documentation/services-web-api: "…free for use for any purpose. As a public
     service of the United States Government, we do not charge any fees for the usage of this
     service, although there are reasonable rate limits in place…". The ban is on web
     traversal; this package calls the documented API endpoints only and crawls nothing.
  3. licence — weather.gov/disclaimer verbatim: "The information on National Weather Service
     (NWS) Web pages are in the public domain, unless specifically noted otherwise, and may
     be used without charge for any lawful purpose so long as you do not: 1) claim it is
     your own…, 2) use it in a manner that implies an endorsement or affiliation with
     NOAA/NWS, or 3) modify its content and then present it as official government material."

THE IDENTIFIABLE-UA LAW: the contract REQUIRES a User-Agent on every request ("We require
that all consumers of the API include a User-Agent header… We recommend setting the value to
something that identifies your application and include contact information") — the SDK default
`agentdata/<version> (+AGENTDATA_CONTACT)` is sent; setting AGENTDATA_CONTACT is the upstream's
own recommendation (a key system may replace this later).

THE UNDEPLOYED-ROUTE LAW: /points/{point}/forecast answers 404 "'/points/…/forecast' is not a
valid resource path" — the forecast is a two-call chain, points (grid resolution) then
gridpoints/{wfo}/{x},{y}/forecast.

THE SELF-VALIDATING-PARAMETER LAW (the mirror of the Elexon dead-param trap): an unknown
query parameter answers 400 "Query parameter \"bogus\" is not recognized"; `limit` is WITHDRAWN
("Query parameter \"limit\" is not recognized"); severity answers 400 with its enumeration
["Extreme","Severe","Moderate","Minor","Unknown"] — so parameters pass through verbatim with
no local closed set, and transport's upstream-error head surfaces parameterErrors.

THE SINGLE-PAGE LAW: /alerts/active carries the whole active set in one page (525 features /
2.25 MB live 2026-12-10; `pagination` is ABSENT when everything fits — cursor paging exists
only when a page is full, as on /stations/{id}/observations, 500 rows + pagination.next). A
"Test Message" alert (id urn:oid:…-KEEPALIVE-…, severity Unknown) rides the feed — status=
actual drops it. --limit/--offset are LOCAL slices.

Robots: see the exception trail above. Rate: the upstream keeps its quota private ("generous
amount for typical use") -> 0.5 rps; cache-control max-age=3 is the upstream's own freshness
-> SDK TTL 60 s on live feeds, 15 min on the forecast, 1 day on the grid resolution.
"""
from ..errors import SdkError

_LIMIT_CAP = 500  # a local slice cap (envelope size, not upstream politeness)
_LICENCE = "US Government public domain (NOAA/NWS)"

provider = {
    "id": "us_nws",
    "baseUrl": "https://api.weather.gov",
    "rate": {"rps": 0.5, "burst": 2},
    "ops": {
        "alerts": {"path": "/alerts/active", "ttl": 60, "timeout": 120.0},
        "alert_counts": {"path": "/alerts/active/count", "ttl": 60},
        "points": {"path": "/points/{point}", "path_safe": ",.-", "ttl": 86400, "notFound": [404]},
        "forecast": {"path": "/gridpoints/{wfo}/{xy}/forecast", "path_safe": ",.-", "ttl": 900,
                     "timeout": 60.0, "notFound": [404]},
        "observation_latest": {"path": "/stations/{station}/observations/latest", "path_safe": "-_",
                               "ttl": 60, "notFound": [404]},
    },
    "ttl": {},
}


def _slice(limit, offset):
    try:
        lim, off = int(limit), int(offset)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="us_nws",
                       detail=f"limit must be an integer 1-{_LIMIT_CAP} and offset an integer >= 0, "
                              f"got limit={limit!r} offset={offset!r}")
    if not 1 <= lim <= _LIMIT_CAP:
        raise SdkError("usage_error", provider="us_nws",
                       detail=f"limit must be 1-{_LIMIT_CAP} (a local slice — the alert feed ships in one "
                              f"page, there is no upstream limit parameter), got {limit!r}")
    if off < 0:
        raise SdkError("usage_error", provider="us_nws",
                       detail=f"offset must be >= 0 (a local slice offset), got {offset!r}")
    return lim, off


def _extra(params):
    """--param NAME=VALUE (repeatable) — safe to pass verbatim: the upstream REFUSES unknown names."""
    out = {}
    for item in params or []:
        text = str(item).strip()
        if not text:
            continue
        if "=" not in text:
            raise SdkError("usage_error", provider="us_nws",
                           detail=f"--param takes name=value pairs, got {item!r}")
        name, _, value = text.partition("=")
        if not name.strip() or not value.strip():
            raise SdkError("usage_error", provider="us_nws",
                           detail=f"--param takes name=value pairs with both sides non-empty, got {item!r}")
        out.setdefault(name.strip(), []).append(value.strip())
    return out


def alerts_raw(status=None, area=None, region=None, zone=None, event=None, severity=None,
               urgency=None, certainty=None, params=None, *, limit=50, offset=0,
               cache=None, no_cache=False):
    """→ {total, count, offset, limit_applied, title, updated, severity_counts, licence,
    pagination, rows[], params, _meta}. The active watch/warning/advisory feed: rows are the
    GeoJSON features verbatim (properties 32 keys + geometry); filters ride upstream
    (self-validating — a wrong value answers a 400 that names the parameter or the enum)."""
    from ..transport import call_provider

    lim, off = _slice(limit, offset)
    wire = {}
    for name, value in (("status", status), ("area", area), ("region", region), ("zone", zone),
                        ("event", event), ("severity", severity), ("urgency", urgency),
                        ("certainty", certainty)):
        v = str(value or "").strip()
        if v:
            wire[name] = v
    for name, values in _extra(params).items():
        wire[name] = values
    r = call_provider(provider, "alerts", wire, cache=cache, no_cache=no_cache)
    doc = r["data"] or {}
    rows = doc.get("features") if isinstance(doc, dict) else None
    if rows is None:
        raise SdkError("upstream_unavailable", provider="us_nws",
                       detail="NWS /alerts/active answered an unexpected shape (no features key)")
    counts = {}
    for x in rows:
        sev = ((x.get("properties") or {}).get("severity")) or "Unknown"
        counts[sev] = counts.get(sev, 0) + 1
    return {"total": len(rows), "count": len(rows[off:off + lim]), "offset": off,
            "limit_applied": lim, "title": doc.get("title"), "updated": doc.get("updated"),
            "severity_counts": dict(sorted(counts.items())), "licence": _LICENCE,
            "pagination": doc.get("pagination"), "rows": rows[off:off + lim],
            "params": wire, "_meta": r}


def alert_counts_raw(*, cache=None, no_cache=False):
    """→ {total, land, marine, regions, areas, licence, params, _meta}. The count summary
    (21 KB): total active alerts split land / marine and by marine region (AL/AT/GL/GM/PA/PI)
    and by state/marine area code; zero upstream parameters."""
    from ..transport import call_provider

    r = call_provider(provider, "alert_counts", {}, cache=cache, no_cache=no_cache)
    doc = r["data"] or {}
    if not isinstance(doc, dict) or "total" not in doc:
        raise SdkError("upstream_unavailable", provider="us_nws",
                       detail="NWS /alerts/active/count answered an unexpected shape (no total key)")
    return {"total": doc.get("total"), "land": doc.get("land"), "marine": doc.get("marine"),
            "regions": doc.get("regions"), "areas": doc.get("areas"),
            "licence": _LICENCE, "params": {}, "_meta": r}


def _latlon(lat, lon):
    try:
        la, lo = float(lat), float(lon)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="us_nws",
                       detail=f"lat and lon must be decimal degrees, got lat={lat!r} lon={lon!r}")
    if not -90 <= la <= 90:
        raise SdkError("usage_error", provider="us_nws",
                       detail=f"lat must be -90..90 (the upstream answers 404 'Must have a maximum "
                              f"value of 90' otherwise), got {lat!r}")
    if not -180 <= lo <= 180:
        raise SdkError("usage_error", provider="us_nws",
                       detail=f"lon must be -180..180, got {lon!r}")
    return la, lo


def forecast_raw(lat, lon, units=None, *, cache=None, no_cache=False):
    """→ {grid, units_label, periods[], licence, params, _meta}. THE TWO-CALL CHAIN: /points
    resolves the NWS grid (wfo / gridX / gridY / radar station / relative location), then
    /gridpoints/{wfo}/{x},{y}/forecast answers the period list verbatim (name, startTime,
    temperature, windSpeed, shortForecast …; ~14 periods live 2026-12-10). units is the
    upstream's own switch (us = °F / mph, si = °C / km/h) — omitted rides the upstream default."""
    from ..transport import call_provider

    la, lo = _latlon(lat, lon)
    point = f"{la:.4f},{lo:.4f}"
    try:
        p = call_provider(provider, "points", {"point": point}, cache=cache, no_cache=no_cache)
    except SdkError as ex:
        # a clean 404: NWS forecasts the United States and its territories only
        if getattr(ex, "code", None) == "upstream_not_found":
            raise SdkError("upstream_not_found", provider="us_nws", status=404,
                           detail=f"the NWS API has no grid for {point} — it forecasts the United States "
                                  f"and its territories only (the upstream answers a clean 404 there)") from None
        raise
    props = (p["data"] or {}).get("properties") if isinstance(p["data"], dict) else None
    if not props:
        raise SdkError("upstream_unavailable", provider="us_nws",
                       detail="NWS /points answered an unexpected shape (no properties key)")
    wfo, x, y = props.get("cwa") or props.get("gridId"), props.get("gridX"), props.get("gridY")
    if not (wfo and x is not None and y is not None):
        raise SdkError("upstream_unavailable", provider="us_nws",
                       detail="NWS /points carried no grid (cwa/gridX/gridY) — the point is outside the "
                              "forecast area or the shape drifted")
    wire = {"wfo": wfo, "xy": f"{x},{y}"}
    u = str(units or "").strip().lower()
    if u:
        if u not in ("us", "si"):
            raise SdkError("usage_error", provider="us_nws",
                           detail=f"units must be 'us' or 'si' (the upstream's own switch), got {units!r}")
        wire["units"] = u
    r = call_provider(provider, "forecast", wire, cache=cache, no_cache=no_cache)
    doc = r["data"] or {}
    # THE ENVELOPE-SHAPE NOTE: /gridpoints/…/forecast wraps its payload in "properties"
    # {periods, units, updateTime, generatedAt, validTimes, elevation, forecastGenerator}
    fprops = doc.get("properties") if isinstance(doc.get("properties"), dict) else {}
    periods = fprops.get("periods") if isinstance(fprops.get("periods"), list) else []
    rel = (props.get("relativeLocation") or {}).get("properties") or {}
    grid = {"wfo": wfo, "gridX": x, "gridY": y, "radar": props.get("radarStation"),
            "city": rel.get("city"), "state": rel.get("state"), "timezone": props.get("timeZone"),
            "point": [round(la, 4), round(lo, 4)]}
    return {"grid": grid, "units_label": fprops.get("units"), "updated": fprops.get("updateTime"),
            "generated_at": fprops.get("generatedAt"), "periods": periods,
            "licence": _LICENCE, "params": {"point": point, **wire}, "_meta": r}


def station_observation_raw(station, *, cache=None, no_cache=False):
    """→ {station, timestamp, text_description, readings, units, quality_control, properties,
    licence, params, _meta}. The latest observation at one NWS station (icao id such as KIAD):
    `properties` verbatim (26 keys), plus the flattening `readings` {name: value} / `units`
    {name: unitCode} / `quality_control` {name: qc} over the QuantitativeValueWithUnit fields
    (wmoUnit:degC, wmoUnit:km_h-1 … — unit codes are the upstream's, never converted)."""
    from ..transport import call_provider

    sid = str(station or "").strip().upper()
    if not sid or not all(c.isalnum() or c in "-_" for c in sid):
        raise SdkError("usage_error", provider="us_nws",
                       detail=f"station must be a NWS station identifier (e.g. KIAD), got {station!r}")
    r = call_provider(provider, "observation_latest", {"station": sid}, cache=cache, no_cache=no_cache)
    props = (r["data"] or {}).get("properties") if isinstance(r["data"], dict) else None
    if not isinstance(props, dict):
        raise SdkError("upstream_unavailable", provider="us_nws",
                       detail="NWS /stations/{id}/observations/latest answered an unexpected shape")
    readings, units, qc = {}, {}, {}
    for k, v in props.items():
        if isinstance(v, dict) and "value" in v:
            readings[k] = v.get("value")
            if v.get("unitCode"):
                units[k] = v["unitCode"]
            if v.get("qualityControl"):
                qc[k] = v["qualityControl"]
    return {"station": sid, "station_name": props.get("stationName") or (props.get("station") or {}).get("name"),
            "timestamp": props.get("timestamp"),
            "text_description": props.get("textDescription"),
            "readings": readings, "units": units, "quality_control": qc,
            "properties": props, "licence": _LICENCE, "params": {"station": sid}, "_meta": r}

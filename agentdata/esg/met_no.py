"""met_no — MET Norway weather APIs (api.met.no; keyless, identifiable UA required).

esg environmental-data face (0.3.100 = batch E36; admitted from research booklet 765 esg-de-sweep, re-probed
live 2026-12-08/09, tmp/probe-esg-0399/). Two live APIs ship as faces here; the third is dead:

NAMING (command-naming.md §一/§二.1/§三.3; upstream evidence probed 2026-12-09, tmp/probe-esg-0399/
nm_*.html): the booklet-765 label was `met_no_weather`. Final: provider met_no (the upstream's own
brand, api.met.no) + the surface family weatherapi kept whole — met_no_weatherapi_locationforecast /
met_no_weatherapi_sunrise. /weatherapi/ is the path segment AND upstream's own service name (its doc
index: "WeatherAPI as proxy for backend microservices"); the product pages' own h1 are "Locationforecast"
and "Sunrise" (§二.1 multi-segment retention, the devices_udi_di_data precedent). `weather` alone is not
an upstream token; version and format-variant segments (2.0, 3.0, compact, sun) are cut per §二.

  * locationforecast 2.0/compact — global point forecast, GeoJSON: properties.meta.units
    self-carries the units dict (air_temperature celsius, precipitation_amount mm, …),
    properties.timeseries[] = ~90 hourly steps (93 measured London 2026-12-09) each with
    data.instant.details + data.next_1_hours/next_6_hours summaries.
  * sunrise 3.0/sun — per-date sunrise/sunset/solarnoon/solarmidnight + azimuths for a point;
    3.0 speaks JSON only under Accept: application/json (the negotiation is REQUIRED —
    sunrise 2.0 is EOL'd with the honest 404 "The specified version number is end-of-lifed").
    offset (+HH:MM) optional, answered 200 without it.

THE NOWCAST DOC-PAGE SHADOW (measured 2026-12-08, probe3): nowcast/2.0/compact serves its
own documentation page — byte-identical to /weatherapi/nowcast/2.0/documentation (30,209 B,
ct=text/html) — on the DATA path, for ANY point (Oslo included) and ANY Accept channel
(json/xml/none). A doc-page shadow is worse than sunrise 2.0's honest 404: a naive client
parses 200-OK text/html and dies. nowcast 3.0 answers 404 "not supported by this product".
So nowcast is NOT a face here. Booklet 765 recorded "nowcast 30,209B OK" — that byte count
IS this HTML page; the booklet's success was a misread, corrected by this probe.

Terms (met.no): identifiable User-Agent REQUIRED (their terms ask routine users to
self-identify) — the SDK default UA agentdata/<ver> (+AGENTDATA_CONTACT) satisfies it; do
not send a browser UA. Their usage terms also require caching: locationforecast updates
hourly -> TTL 1h; sunrise is per-date -> TTL 24h. lat/lon: upstream truncates to 4 decimals
(rounded locally, verified as accepted); robots: `User-agent: *` group has an empty Disallow
(full allow — the /weatherapi/* disallow binds only the Googlebot/AdsBot groups, RFC 9309
group matching, 2026-12-08).
"""
provider = {
    "id": "met_no",
    "baseUrl": "https://api.met.no",
    "rate": {"rps": 0.5, "burst": 2},
    "ops": {
        "locationforecast": {"path": "/weatherapi/locationforecast/2.0/compact", "timeout": 45.0},
        # sunrise 3.0 speaks JSON only under the Accept negotiation (2.0 is end-of-lifed 404) —
        # declared op-level per the 0.3.88 E28 extension
        "sunrise": {"path": "/weatherapi/sunrise/3.0/sun", "timeout": 45.0,
                    "headers": {"Accept": "application/json"}},
    },
    "ttl": {"locationforecast": 3600, "sunrise": 24 * 3600},
}


def _ll(v, name, lo, hi):
    from ..errors import SdkError
    try:
        x = round(float(str(v).strip()), 4)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="met_no",
                       detail=f"{name} must be a decimal number, got {v!r}")
    if not lo <= x <= hi:
        raise SdkError("usage_error", provider="met_no",
                       detail=f"{name} out of range ({lo}..{hi}), got {x}")
    return x


def _date(v):
    import re
    from ..errors import SdkError
    s = str(v or "").strip()
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", s):
        raise SdkError("usage_error", provider="met_no",
                       detail=f"date must be YYYY-MM-DD (sunrise 3.0 param), got {v!r}")
    return s


def _offset(v):
    import re
    from ..errors import SdkError
    s = str(v or "").strip()
    if s and not re.fullmatch(r"[+-]\d{2}:\d{2}", s):
        raise SdkError("usage_error", provider="met_no",
                       detail=f"offset must be +HH:MM or -HH:MM (UTC offset for the sunrise times), got {v!r}")
    return s


def locationforecast_raw(lat, lon, *, cache=None, no_cache=False):
    """→ {lat, lon, units, timeseries[], params, _meta}. GeoJSON point forecast: units is the
    self-carried properties.meta.units dict; timeseries[] verbatim (instant details + the
    next_1_hours/next_6_hours precipitation/symbol summaries)."""
    from ..errors import SdkError
    from ..transport import call_provider

    la, lo = _ll(lat, "lat", -90.0, 90.0), _ll(lon, "lon", -179.9999, 179.9999)
    r = call_provider(provider, "locationforecast", {"lat": la, "lon": lo},
                      cache=cache, no_cache=no_cache)
    doc = r["data"] or {}
    props = doc.get("properties") or {}
    ts = props.get("timeseries")
    if not isinstance(ts, list):
        raise SdkError("upstream_unavailable", provider="met_no",
                       detail="locationforecast answered an unexpected shape (no properties.timeseries "
                              "— version drift; sunrise 2.0 was EOL'd the same way, locationforecast 2.0 is the live version)")
    return {"lat": la, "lon": lo, "units": (props.get("meta") or {}).get("units"),
            "timeseries": ts, "params": {"lat": la, "lon": lo}, "_meta": r}


def sunrise_raw(lat, lon, date, *, offset=None, cache=None, no_cache=False):
    """→ {lat, lon, date, licenseURL, sun{}, params, _meta}. sun is the properties block
    verbatim: sunrise/sunset (time + azimuth), solarnoon/solarmidnight (+ disc_centre_elevation,
    visible). licenseURL self-carries https://api.met.no/license_data.html (NLOD 2.0 + CC BY 4.0)."""
    from ..transport import call_provider

    la, lo = _ll(lat, "lat", -90.0, 90.0), _ll(lon, "lon", -179.9999, 179.9999)
    d = _date(date)
    off = _offset(offset)
    params = {"lat": la, "lon": lo, "date": d}
    if off:
        params["offset"] = off
    r = call_provider(provider, "sunrise", params, cache=cache, no_cache=no_cache)
    doc = r["data"] or {}
    props = doc.get("properties")
    if not isinstance(props, dict) or "sunrise" not in props:
        raise SdkError("upstream_unavailable", provider="met_no",
                       detail="sunrise answered an unexpected shape (no properties.sunrise — the 3.0 JSON "
                              "channel needs Accept: application/json; version 2.0 is end-of-lifed 404)")
    return {"lat": la, "lon": lo, "date": d, "copyright": doc.get("copyright"),
            "licenseURL": doc.get("licenseURL"), "sun": props,
            "params": params, "_meta": r}

"""tfl — Transport for London Unified API (api.tfl.gov.uk; keyless, anonymous).

transportation face (0.3.103 = batch E37; admitted from research booklets 766 + 782, re-probed
live 2026-12-09, tmp/probe-transport-03101/ probe1/probe4). Three faces ride the anonymous
Unified API: line route sections per mode (/Line/Mode/{modes}/Route), road-corridor status
(/Road/) and the stop-point text search (/StopPoint/Search/{query}).

THE $TYPE POLYMORPHIC LAW: every row self-reports its entity class —
"Tfl.Api.Presentation.Entities.Line|Place|RoadCorridor, Tfl.Api.Presentation.Entities".
Rows ship verbatim (rows are the upstream objects; $type rides along as upstream truth).

THE MODE VOCABULARY (probe4, /Line/Meta/Modes 2026-12-09): a closed 18-value set — bus,
cable-car, coach, cycle, cycle-hire, dlr, elizabeth-line, interchange-keep-sitting,
interchange-secure, national-rail, overground, replacement-bus, river-bus, river-tour,
taxi, tram, tube, walking — validated LOCALLY (an unknown mode token answers zero
upstream without saying why; a local wall names the vocabulary instead).

Licence: OGL v2.0 — TfL's own open data policy page (tfl.gov.uk/info-for/open-data-users/
open-data-policy) links "Open Government Licence" verbatim to
nationalarchives.gov.uk/doc/open-government-licence/version/2/ (captured via Wayback
2026-09-24: the live page is a JS shell to non-browser agents). Attribution convention
"Contains TfL data". Keyless: app_key registration exists but anonymous answers identical.

Cache-control mirrors (2026-12-09): line routes max-age=43200 (12 h), road max-age=150,
stop search max-age=302400 (3.5 d) — TTLs mirror the upstream's own freshness contract.
Politeness 1 rps (no published quota; anonymous tier).
"""
from ..errors import SdkError

# /Line/Meta/Modes 2026-12-09 — the closed 18-value mode vocabulary (probe4)
MODES = frozenset({
    "bus", "cable-car", "coach", "cycle", "cycle-hire", "dlr", "elizabeth-line",
    "interchange-keep-sitting", "interchange-secure", "national-rail", "overground",
    "replacement-bus", "river-bus", "river-tour", "taxi", "tram", "tube", "walking",
})

provider = {
    "id": "tfl",
    "baseUrl": "https://api.tfl.gov.uk",
    "rate": {"rps": 1, "burst": 2},
    "ops": {
        "line_routes": {"path": "/Line/Mode/{modes}/Route", "path_safe": ",", "ttl": 12 * 3600,
                        "timeout": 120.0},  # bus-mode body ~0.9 MB
        "road": {"path": "/Road/", "ttl": 300},  # cache-control max-age=150
        "stop_search": {"path": "/StopPoint/Search/{query}", "ttl": 12 * 3600},
    },
    "ttl": {},
}


def line_routes_raw(modes="tube", *, cache=None, no_cache=False):
    """→ {total, count, rows[], params, _meta}. modes = one or more of the closed 18-value
    vocabulary (/Line/Meta/Modes 2026-12-09), comma-separated (e.g. "tube,dlr,overground");
    validated locally — an unknown token is refused with the vocabulary, not sent to
    answer zero silently. Rows are the Line objects verbatim ($type, id, name, modeName,
    routeSections[] with the MatchedRoute name/direction/origination/destination chain)."""
    from ..transport import call_provider

    toks = [t.strip().lower() for t in str(modes or "").split(",") if t.strip()]
    if not toks:
        raise SdkError("usage_error", provider="tfl",
                       detail="modes is required (e.g. 'tube' or 'tube,dlr,overground')")
    bad = [t for t in toks if t not in MODES]
    if bad:
        raise SdkError("usage_error", provider="tfl",
                       detail=f"unknown mode(s) {bad} — the vocabulary is the closed 18-value set "
                              f"(/Line/Meta/Modes 2026-12-09): {sorted(MODES)}")
    modes_s = ",".join(toks)
    r = call_provider(provider, "line_routes", {"modes": modes_s}, cache=cache, no_cache=no_cache)
    rows = r["data"] or []
    return {"total": len(rows), "count": len(rows), "rows": rows,
            "params": {"modes": modes_s}, "_meta": r}


def road_status_raw(*, cache=None, no_cache=False):
    """→ {total, count, rows[], params, _meta}. The road-corridor list verbatim ($type,
    id, displayName, statusSeverity + statusSeverityDescription, bounds/envelope, url) —
    zero upstream params; TTL mirrors the upstream's own max-age=150."""
    from ..transport import call_provider

    r = call_provider(provider, "road", {}, cache=cache, no_cache=no_cache)
    rows = r["data"] or []
    return {"total": len(rows), "count": len(rows), "rows": rows, "params": {}, "_meta": r}


def stop_point_search_raw(query, *, cache=None, no_cache=False):
    """→ {total, count, rows[], params, _meta}. StopPoint text search (e.g. 'Waterloo'):
    the upstream {total, matches[]} with rows = matches[] verbatim ($type, icsId, mode,
    name, lat/lon...). A zero-hit query is a legal empty (Bourton answered total=0 — not
    every UK place name is a TfL stop; total is the upstream's own count)."""
    from ..transport import call_provider

    q = str(query or "").strip()
    if not q:
        raise SdkError("usage_error", provider="tfl", detail="query is required (e.g. 'Waterloo')")
    r = call_provider(provider, "stop_search", {"query": q}, cache=cache, no_cache=no_cache)
    doc = r["data"] or {}
    if not isinstance(doc, dict) or "matches" not in doc:
        raise SdkError("upstream_unavailable", provider="tfl",
                       detail="StopPoint/Search answered an unexpected shape (no matches key)")
    rows = doc["matches"] or []
    return {"total": doc.get("total", len(rows)), "count": len(rows), "rows": rows,
            "params": {"query": q}, "_meta": r}

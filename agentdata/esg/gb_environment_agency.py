"""gb_environment_agency — Environment Agency (England) flood-monitoring station register (environment.data.gov.uk; keyless).

esg environmental-monitoring face (0.3.100 = batch E36; admitted from research booklet 765 esg-de-sweep, re-probed
live 2026-12-08/09, tmp/probe-esg-0399/). The EA flood-monitoring API is the station master registry for
England's river/sea monitoring network (5,559 stations / 6,844 measure rows live 2026-12-09): each row carries
the hard keys (stationReference e.g. 1029TH, RLOIid, notation via @id), the geography (lat/long,
easting/northing), the catchment/river/town vocabulary and — inline — the station's measures[]
(parameter + unitName + period), the vocabulary that names the readings corpus. JSON-LD throughout:
@context -> meta/context.jsonld, meta.licence self-declares OGL v3 (the strongest license-evidence
class: the publisher says so in every response), meta.hasFormat mirrors csv/rdf/ttl/html,
meta.comment "Status: Beta service", meta.version "0.9".

NAMING (command-naming.md §一/§二/§三.1): the booklet-765 label was `uk_env_agency`. Final name
gb_environment_agency — uk is not ISO 3166-1 alpha-2 and §三.1 forbids new uk_* primary names
(runtime: 28 gb_* faces vs 4 legacy uk_*); environment_agency is the upstream's own
meta.publisher "Environment Agency" verbatim (`env` was OUR abbreviation). stations = the path
resource /flood-monitoring/id/stations (the API family name flood-monitoring and the view prefix
id are cut per §二).

Face rides /flood-monitoring/id/stations — the healthy register channel (measured 2026-12-08):
search= is the text-search channel (Bourton -> 3: 1029TH Bourton Dickler / E24806 Bourton
Grounds / 1020TH Bourton Windrush); catchmentName/riverName/town are EXACT string matches,
never fuzzed — riverName is compared verbatim ("River Dikler" hits, "Dikler" answers zero; the
"River " prefix is common but NOT universal: "Twin" is a real value).

THE JOIN-BUDGET LAW (measured 2026-12-09, probe10-12; it corrects the 2026-12-08 reading "the
upstream soft-caps its own walk at ~708"): `_limit` and `_offset` are denominated in
station×measure JOIN ROWS, not stations — a station with k measures costs k. Against the
5,559-station register (1.23 measures/station on average, max 12): _limit=2 -> 1 station, 3 -> 2,
5 -> 4, 8 -> 7, 20 -> 16, 100 -> 73, 1000 -> 708; Cotswolds (36 stations, 1.94 on average):
_limit=20 -> 10. Every limited answer is a PREFIX of the full list (the order was identical
across same-day walks), and _offset=2 skips exactly the first station's two measure rows. So the
upstream limit cannot express "N stations": --limit/--offset are LOCAL slices over ONE fetch per
filter set that sends neither (4.74 MB / ~3.3 s for the whole register, filtered sets are tiny),
TTL 7d — one cached payload serves every slice, and `total` is the exact number of matching
stations, which the upstream limit could never state.

THE READINGS WALL (measured 2026-12-08, probe4-7): the /data/readings channel answers bare
`latest` and `parameter=level` filters (200), but every station/measure URI filter is dead —
station=1029TH (bare notation) -> 500 HTML, station/measure as full URI (encoded and raw both)
-> 200 with items:[] (silent empty), the csv mirror -> 200 with 0 bytes, _since -> 500. A
readings face whose point-selection channels answer silent-empty would be a false-negative
trap, so the readings corpus is NOT a face here: use the stations register for the entity keys
(stationReference/measure notation) and take readings through the batch pipeline.

Robots (2026-12-08): Disallow: /data/ is prefix-scoped — /flood-monitoring/data/… does NOT match
it (RFC 9309 prefix matching), /id/stations unlisted = crawlable; /pubutil/, /doc/ etc. are
other products. No published quota -> 0.5 rps, TTL 7d (the register is slow-moving).
"""
provider = {
    "id": "gb_environment_agency",
    "baseUrl": "https://environment.data.gov.uk",
    "rate": {"rps": 0.5, "burst": 2},
    "ops": {
        "stations": {"path": "/flood-monitoring/id/stations", "timeout": 60.0},
    },
    "ttl": {"stations": 7 * 86400},
}

# local slice cap — an ENVELOPE-size cap (a station row is ~850 B), not an upstream politeness
# line: limit/offset never ride the wire (THE JOIN-BUDGET LAW), one cached fetch serves all slices
_LIMIT_CAP = 500


def stations_raw(search=None, catchment_name=None, river_name=None, town=None,
                 *, limit=20, offset=0, cache=None, no_cache=False):
    """→ {total, count, offset, limit_applied, licence, rows[], params, _meta}. All filters
    optional and combinable (search is the upstream text-search channel; catchmentName/riverName/
    town are EXACT string matches — riverName verbatim, most values carrying the 'River '
    prefix). limit/offset are LOCAL slices over the one fetch of the filter set: `total` is the
    exact number of matching stations. rows are the JSON-LD station records verbatim (@id,
    stationReference, RLOIid, label, lat/long, riverName, catchmentName, town, measures[] with
    parameter/unitName)."""
    from ..errors import SdkError
    from ..transport import call_provider

    params = {}
    for key, val in (("search", search), ("catchmentName", catchment_name),
                     ("riverName", river_name), ("town", town)):
        v = str(val or "").strip()
        if v:
            params[key] = v
    try:
        lim, off = int(limit), int(offset)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="gb_environment_agency",
                       detail=f"limit must be an integer 1-{_LIMIT_CAP} and offset an integer >= 0, "
                              f"got limit={limit!r} offset={offset!r}")
    if not 1 <= lim <= _LIMIT_CAP:
        raise SdkError("usage_error", provider="gb_environment_agency",
                       detail=f"limit must be 1-{_LIMIT_CAP} (a local slice cap — the whole register is "
                              f"5,559 stations: walk it with --offset, every slice rides one cached fetch), "
                              f"got {limit!r}")
    if off < 0:
        raise SdkError("usage_error", provider="gb_environment_agency",
                       detail=f"offset must be >= 0 (a local slice offset), got {offset!r}")

    # THE JOIN-BUDGET LAW: upstream _limit/_offset count station×measure join rows, so neither is
    # sent — one fetch returns the whole matching set and the slice is taken locally
    r = call_provider(provider, "stations", params, cache=cache, no_cache=no_cache)
    doc = r["data"] or {}
    if "items" not in doc:
        raise SdkError("upstream_unavailable", provider="gb_environment_agency",
                       detail="the EA flood-monitoring API answered an unexpected shape "
                              "(no items key — maintenance or shape drift; the service self-reports 'Status: Beta service')")
    items = doc["items"]
    if isinstance(items, dict):  # single-station detail shape (items as one object) — normalize to a list
        items = [items]
    licence = (doc.get("meta") or {}).get("licence")
    return {"total": len(items), "count": len(items[off:off + lim]), "offset": off,
            "limit_applied": lim, "licence": licence, "rows": items[off:off + lim],
            "params": params, "_meta": r}

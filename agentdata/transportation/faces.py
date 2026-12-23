"""transportation faces — flat face-method mixin (0.3.54 founding: seven faces consolidated from
esg/company + the CA TC CCAR pair).

Mixed into the root _Domain (MRO assembly, see client.py); discipline: no __init__, depends only on root
internals (_flat_env/_c/_request…), method names globally unique across domains (a collision
would shadow another domain's face).
"""
import json

from ..errors import SdkError


from .. import transportation  # call via the domain-module path (historical shape, kept to minimize churn)

class TransportationFaces:
    def _transportation_only(self, tool: str):
        if self.name != "transportation":
            raise SdkError("usage_error", detail=f"{tool} is a transportation-domain capability (unavailable on the {self.name} domain)")

    # ---------- 0.3.103 E37: the road-infrastructure axis opens (tfl + fi_digitraffic_* +
    # nl_ndw + ca_drivebc + us_dot; booklets 766/782, re-probed live 2026-12-09) ----------

    def ca_drivebc_areas(self, *, execution=None, no_cache=None):
        """transportation ca_drivebc_areas: DriveBC event-area reference list (Open511 v1; the
        filter vocabulary for ca_drivebc_events' area param — id/name/url, 11 areas live
        2026-12-09)."""
        self._transportation_only("ca_drivebc_areas")
        r = transportation.ca_drivebc.areas_raw(cache=self._c._cache,
                                                no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        top = (result["rows"] or [None])[0]
        return self._flat_env(
            tool="ca_drivebc_areas", input={},
            reason=(f"DriveBC event areas: {result['count']} areas (e.g. {top['name']}, id {top['id']}) "
                    f"— the reference list behind the events API's area filter; OGL-BC"
                    if top else "DriveBC areas empty (an abnormal state — the reference list is static-ish)"),
            result=result,
            evidence=[{"quote": f"{x['name']} (area id {x['id']})", "url": "https://api.open511.gov.bc.ca/areas"}
                      for x in result["rows"][:5]],
            provider_id="ca_drivebc", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    def ca_drivebc_events(self, area=None, status=None, *, limit=50, offset=0,
                          execution=None, no_cache=None):
        """transportation ca_drivebc_events: DriveBC road-event stream (Open511 v1; BC's official
        traveller-information events — headline/event_type/severity/status/roads/areas/
        geography/schedule). limit/offset are UPSTREAM paging (1-500, the /help-documented
        maximum; pagination verbatim in the envelope)."""
        self._transportation_only("ca_drivebc_events")
        r = transportation.ca_drivebc.events_raw(area=area, status=status, limit=limit, offset=offset,
                                                 cache=self._c._cache,
                                                 no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        top = (result["rows"] or [None])[0]
        flt = " + ".join(f"{k}={v}" for k, v in result["params"].items() if k not in ("limit", "offset"))
        roads_s = (", ".join((x.get("name") or "—") if isinstance(x, dict) else str(x)
                             for x in (top.get("roads") or [])) or "—") if top else "—"
        return self._flat_env(
            tool="ca_drivebc_events",
            input={"area": area, "status": status, "limit": limit, "offset": offset},
            reason=(f"DriveBC road events ({flt or 'no filter'}): {result['count']} rows on this page "
                    f"(offset {result['offset']}, upstream-paged, limit max 500)"
                    + (f"; e.g. {top['headline'] or top.get('id')} [{top.get('status') or '—'}] "
                       f"severity {top.get('severity') or '—'}, roads {roads_s}"
                       if top else
                       " — zero events on this page (a legal empty: BC road network clear or offset past the end)")
                    + "; OGL-BC (the /help document self-declares the licence + licence_url)"),
            result=result,
            evidence=[{"quote": f"{x.get('headline') or '—'} [{x.get('status') or '—'}] "
                                f"{x.get('event_type') or '—'} severity {x.get('severity') or '—'}",
                       "url": "https://api.open511.gov.bc.ca/events"}
                      for x in result["rows"][:5]],
            provider_id="ca_drivebc", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    def fi_digitraffic_marine_locations(self, *, limit=50, offset=0, execution=None, no_cache=None):
        """transportation fi_digitraffic_marine_locations: Fintraffic AIS location snapshot
        (GeoJSON; mmsi at feature level — join to the vessels register; live state, TTL 5 min).
        limit/offset are LOCAL slices over one cached fetch."""
        self._transportation_only("fi_digitraffic_marine_locations")
        r = transportation.fi_digitraffic_marine.marine_locations_raw(limit=limit, offset=offset,
                                                                      cache=self._c._cache,
                                                                      no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        top = (result["rows"] or [None])[0]
        return self._flat_env(
            tool="fi_digitraffic_marine_locations",
            input={"limit": limit, "offset": offset},
            reason=(f"Fintraffic AIS locations: {result['total']} vessels positioned "
                    f"(updated {result.get('data_updated_time') or '—'}; slice {result['count']} from "
                    f"offset {result['offset']})"
                    + (f"; e.g. mmsi {top.get('mmsi') or (top.get('properties') or {}).get('mmsi') or '—'}"
                       if top else " — empty location snapshot (an abnormal state for the live AIS stream)")
                    + "; CC BY 4.0 (digitraffic.fi terms verbatim)"),
            result=result,
            evidence=[{"quote": f"mmsi {x.get('mmsi') or (x.get('properties') or {}).get('mmsi') or '—'} "
                                f"@ {json.dumps(x.get('geometry'))[:80]}",
                       "url": "https://meri.digitraffic.fi/api/ais/v1/locations"}
                      for x in result["rows"][:5]],
            provider_id="fi_digitraffic_marine", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    def fi_digitraffic_marine_vessels(self, *, limit=50, offset=0, execution=None, no_cache=None):
        """transportation fi_digitraffic_marine_vessels: Fintraffic AIS vessel static register
        (mmsi key, imo cross-key, name/callSign/shipType/destination/eta/draught; 786 vessels
        live 2026-12-09). limit/offset are LOCAL slices over one cached fetch."""
        self._transportation_only("fi_digitraffic_marine_vessels")
        r = transportation.fi_digitraffic_marine.vessels_raw(limit=limit, offset=offset,
                                                             cache=self._c._cache,
                                                             no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        top = (result["rows"] or [None])[0]
        with_imo = sum(1 for x in result["rows"][:result["total"]] if x.get("imo"))
        return self._flat_env(
            tool="fi_digitraffic_marine_vessels",
            input={"limit": limit, "offset": offset},
            reason=(f"Fintraffic AIS vessel register: {result['total']} vessels, {with_imo} of the first "
                    f"{min(result['total'], 50)} carrying an IMO cross-key"
                    + (f"; e.g. {top.get('name') or '—'} (mmsi {top.get('mmsi')}, imo {top.get('imo') or '—'}, "
                       f"shipType {top.get('shipType') or '—'}" + (f", dest {top.get('destination')}" if top.get("destination") else "") + ")"
                       if top else " — empty vessel register (an abnormal state)")
                    + "; CC BY 4.0 (digitraffic.fi terms verbatim); the imo is the cross-key into ship registers"),
            result=result,
            evidence=[{"quote": f"{x.get('name') or '—'} (mmsi {x.get('mmsi')}, imo {x.get('imo') or '—'}, "
                                f"shipType {x.get('shipType') or '—'})",
                       "url": "https://meri.digitraffic.fi/api/ais/v1/vessels"}
                      for x in result["rows"][:5]],
            provider_id="fi_digitraffic_marine", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    def fi_digitraffic_rail_locations(self, *, limit=50, offset=0, execution=None, no_cache=None):
        """transportation fi_digitraffic_rail_locations: Fintraffic live train-location snapshot
        (rata.digitraffic.fi /train-locations/latest — trainNumber+departureDate composite key,
        location [lon, lat], speed, accuracy; 153 trains live 2026-12-09; live state, TTL 5 min)."""
        self._transportation_only("fi_digitraffic_rail_locations")
        r = transportation.fi_digitraffic_rail.train_locations_raw(limit=limit, offset=offset,
                                                                   cache=self._c._cache,
                                                                   no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        top = (result["rows"] or [None])[0]
        return self._flat_env(
            tool="fi_digitraffic_rail_locations",
            input={"limit": limit, "offset": offset},
            reason=(f"Fintraffic live train locations: {result['total']} trains on the move"
                    + (f"; e.g. train {top.get('trainNumber')} (dep {top.get('departureDate')}) "
                       f"@ {json.dumps(top.get('location'))[:60]} {top.get('speed') or '—'} km/h"
                       if top else " — no trains currently reporting positions (a legal empty for the live state)")
                    + "; CC BY 4.0 (digitraffic.fi terms verbatim)"),
            result=result,
            evidence=[{"quote": f"train {x.get('trainNumber')} (dep {x.get('departureDate')}): "
                                f"{json.dumps(x.get('location'))[:60]} speed {x.get('speed') or '—'}",
                       "url": "https://rata.digitraffic.fi/api/v1/train-locations/latest"}
                      for x in result["rows"][:5]],
            provider_id="fi_digitraffic_rail", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    def fi_digitraffic_road_weather(self, *, limit=50, offset=0, execution=None, no_cache=None):
        """transportation fi_digitraffic_road_weather: Fintraffic road-weather station readings
        (/api/weather/v1/stations/data — 533 stations, sensorValues[] with name/value/unit/
        measuredTime; THE SUNSET LAW: the whole weather v1 family carries deprecation:true +
        sunset 2027-04-13, mirrored from the live response headers into the envelope)."""
        self._transportation_only("fi_digitraffic_road_weather")
        r = transportation.fi_digitraffic_road.road_weather_raw(limit=limit, offset=offset,
                                                                cache=self._c._cache,
                                                                no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        top = (result["rows"] or [None])[0]
        sv = (top.get("sensorValues") or [None])[0] if top else None
        sunset_s = (f"; SUNSET {result.get('sunset') or '—'} (upstream deprecation header — the v1 "
                    f"family retires 2027-04-13 unless a successor lands)"
                    if result.get("sunset") or result.get("deprecation") else
                    "; upstream deprecation header absent this response")
        return self._flat_env(
            tool="fi_digitraffic_road_weather",
            input={"limit": limit, "offset": offset},
            reason=(f"Fintraffic road weather: {result['total']} stations reporting (updated "
                    f"{result.get('data_updated_time') or '—'}; slice {result['count']})"
                    + (f"; e.g. station {top.get('id')} sensor {sv.get('name') if sv else '—'} = "
                       f"{sv.get('value') if sv else '—'} {sv.get('unit') if sv else ''}" if top else "")
                    + sunset_s
                    + "; CC BY 4.0"),
            result=result,
            evidence=[{"quote": f"station {x.get('id')}: {len(x.get('sensorValues') or [])} sensors"
                                + (f", first {(x.get('sensorValues') or [{}])[0].get('name')} = "
                                   f"{(x.get('sensorValues') or [{}])[0].get('value')} "
                                   f"{(x.get('sensorValues') or [{}])[0].get('unit') or ''}"
                                   if x.get("sensorValues") else ""),
                       "url": "https://tie.digitraffic.fi/api/weather/v1/stations/data"}
                      for x in result["rows"][:5]],
            provider_id="fi_digitraffic_road", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    def fi_digitraffic_roadworks(self, *, limit=50, offset=0, execution=None, no_cache=None):
        """transportation fi_digitraffic_roadworks: Fintraffic roadworks traffic messages v2
        (GeoJSON FeatureCollection; situationId/situationType/version/versionTime,
        announcements[] — 316 features live 2026-12-09; no deprecation headers). limit/offset
        are LOCAL slices over one cached fetch."""
        self._transportation_only("fi_digitraffic_roadworks")
        r = transportation.fi_digitraffic_road.roadworks_raw(limit=limit, offset=offset,
                                                             cache=self._c._cache,
                                                             no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        top = (result["rows"] or [None])[0]
        props = (top.get("properties") or {}) if top else {}
        return self._flat_env(
            tool="fi_digitraffic_roadworks",
            input={"limit": limit, "offset": offset},
            reason=(f"Fintraffic roadworks: {result['total']} traffic messages (updated "
                    f"{result.get('data_updated_time') or '—'}; slice {result['count']})"
                    + (f"; e.g. {props.get('situationId') or '—'} v{props.get('version') or '—'} "
                       f"[{props.get('situationType') or '—'}] "
                       f"{props.get('trafficAnnouncementType') or '—'}" if top else
                       " — zero roadworks messages (a legal empty: a clear-road day)")
                    + "; CC BY 4.0"),
            result=result,
            evidence=[{"quote": f"{(x.get('properties') or {}).get('situationId')} v{(x.get('properties') or {}).get('version')} "
                                f"[{(x.get('properties') or {}).get('situationType')}]",
                       "url": "https://tie.digitraffic.fi/api/traffic-message/v2/roadworks"}
                      for x in result["rows"][:5]],
            provider_id="fi_digitraffic_road", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    def nl_ndw_opendata_index(self, *, limit=50, offset=0, execution=None, no_cache=None):
        """transportation nl_ndw_opendata_index: NDW open-data file index (opendata.ndw.nu
        Apache autoindex parsed to rows — file/href, ~31 dataset files; the DATEX II /
        geojson.gz bodies go through the batch pipeline, this face gives coordinates)."""
        self._transportation_only("nl_ndw_opendata_index")
        r = transportation.nl_ndw.index_raw(limit=limit, offset=offset,
                                            cache=self._c._cache,
                                            no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        top = (result["rows"] or [None])[0]
        gz = sum(1 for x in result["rows"][:result["total"]] if str(x.get("file")).endswith(".gz"))
        return self._flat_env(
            tool="nl_ndw_opendata_index",
            input={"limit": limit, "offset": offset},
            reason=(f"NDW open-data index: {result['total']} dataset files ({gz} gzipped in the first "
                    f"{min(result['total'], 50)})"
                    + (f"; e.g. {top['file']}" if top else " — index rendered without file links "
                       "(an abnormal state — the NDW portal moved, not a legal empty)")
                    + "; CC0 1.0 (docs.ndw.nu gebruiksvoorwaarden verbatim, 2026-10-23)"),
            result=result,
            evidence=[{"quote": x["file"], "url": x["href"]} for x in result["rows"][:5]],
            provider_id="nl_ndw", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    def nl_ndw_emission_zones(self, *, q=None, county=None, status=None, zone_type=None,
                              limit=50, offset=0, execution=None, no_cache=None):
        """transportation nl_ndw_emission_zones: the Dutch emission-zone map (one GeoJSON
        FeatureCollection — 42 zones live 2026-12-11; every filter local; every call refetches,
        cache-control no-store). THE HUMAN-USE-API EXCEPTION LAW, second application: the host
        disallows all crawling, the NDW documentation itself hands out the endpoint verbatim,
        NDW open data is CC0 1.0 — the three-piece trail rides the module and the registry row."""
        self._transportation_only("nl_ndw_emission_zones")
        r = transportation.nl_ndw.emission_zones_raw(q=q, county=county, status=status,
                                                     zone_type=zone_type, limit=limit, offset=offset,
                                                     cache=self._c._cache,
                                                     no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        rows = result["rows"]
        top = (rows or [None])[0]
        flt = ", ".join(f"{k}={v}" for k, v in result["params"].items()) or "no filter"
        sc = result.get("status_counts") or {}
        return self._flat_env(
            tool="nl_ndw_emission_zones",
            input={"q": q, "county": county, "status": status, "zone_type": zone_type,
                   "limit": int(limit), "offset": int(offset)},
            reason=(f"NDW emission zones ({flt}): {result['total']} of the {sum(sc.values())} zones in the "
                    f"map match ({result['count']} on this slice; map status "
                    + ", ".join(f"{k} {v}" for k, v in sc.items()) + ")"
                    + (f"; e.g. {top['identification']} [{top['status']}] {top['county']['name']} — "
                       f"{top['zone_type']}, regulation {top['regulation_id']}, valid from "
                       f"{str(top['valid_from'])[:10]}" if top else
                       " — zero matches (a legal empty: no zone carries that combination)")
                    + "; shipped under the human-use-API exception law (robots full-block, the NDW docs "
                      "publish the endpoint verbatim, CC0 1.0); every call refetches (no-store)"),
            result=result,
            evidence=[{"quote": f"{x['identification']} [{x['status']}] {x['county']['name']} — "
                                f"{x['zone_type']}, regulation {x['regulation_id']}",
                       "url": x["url_for_information"] or transportation.nl_ndw._EM_ZONES_URL}
                      for x in rows[:5]],
            provider_id="nl_ndw", metas=[r["_meta"]],
            query=({"source": "assembled", "assembled_from": dict(result["params"]), "upstream": {}}
                   if result["params"] else {"source": "raw", "upstream": {}}),
        )

    def nl_ndw_fiets_gis(self, *, q=None, authority=None, location_type=None, license_category=None,
                         limit=50, offset=0, execution=None, no_cache=None):
        """transportation nl_ndw_fiets_gis: the Dexter bicycle-count GIS snapshot (one GeoJSON
        FeatureCollection — 12,307 Point features / 5.4 MB live 2026-12-11; every filter local;
        every call refetches — no-cache with no revalidation channel). THE IN-BAND LICENCE LAW:
        licenseCategory rides every record over the NDW domain CC0 1.0."""
        self._transportation_only("nl_ndw_fiets_gis")
        r = transportation.nl_ndw.fiets_gis_raw(q=q, authority=authority, location_type=location_type,
                                                license_category=license_category, limit=limit,
                                                offset=offset, cache=self._c._cache,
                                                no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        rows = result["rows"]
        top = (rows or [None])[0]
        flt = ", ".join(f"{k}={v}" for k, v in result["params"].items()) or "no filter"
        lt = result.get("location_type_counts") or {}
        lic = result.get("license_category_counts") or {}
        return self._flat_env(
            tool="nl_ndw_fiets_gis",
            input={"q": q, "authority": authority, "location_type": location_type,
                   "license_category": license_category, "limit": int(limit), "offset": int(offset)},
            reason=(f"NDW Dexter bicycle-count GIS ({flt}): {result['total']} of the {sum(lt.values())} count "
                    f"locations match ({result['count']} on this slice; "
                    + ", ".join(f"{k} {v}" for k, v in lt.items())
                    + f"; {result.get('authority_count')} authorities)"
                    + (f"; e.g. {top['id']} — {top['name']} ({top['authority']}, {top['equipment_type']})"
                       if top else " — zero matches (a legal empty: nothing carries that combination)")
                    + "; per-record licence in band (licenseCategory: "
                    + ", ".join(f"{k} {v}" for k, v in sorted(lic.items(), key=lambda kv: -kv[1]))
                    + ") over NDW CC0 1.0; every call refetches (no-cache, no revalidation channel)"),
            result=result,
            evidence=[{"quote": f"{x['id']} — {x['name']} ({x['authority']}, {x['equipment_type']}, "
                                f"licence {x['license_category']})",
                       "url": transportation.nl_ndw._FIETS_DOCS_URL}
                      for x in rows[:5]],
            provider_id="nl_ndw", metas=[r["_meta"]],
            query=({"source": "assembled", "assembled_from": dict(result["params"]), "upstream": {}}
                   if result["params"] else {"source": "raw", "upstream": {}}),
        )

    def tfl_line_routes(self, modes="tube", *, execution=None, no_cache=None):
        """transportation tfl_line_routes: TfL line route sections per mode (/Line/Mode/{modes}/Route
        — Line objects with routeSections[] MatchedRoute chains; closed 18-value mode vocabulary
        validated locally, /Line/Meta/Modes 2026-12-09)."""
        self._transportation_only("tfl_line_routes")
        r = transportation.tfl.line_routes_raw(modes=modes, cache=self._c._cache,
                                               no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        top = (result["rows"] or [None])[0]
        sections = (top.get("routeSections") or []) if top else []
        return self._flat_env(
            tool="tfl_line_routes", input={"modes": result["params"]["modes"]},
            reason=(f"TfL line routes [{result['params']['modes']}]: {result['total']} lines"
                    + (f"; e.g. {top.get('name') or '—'} ({top.get('modeName') or '—'}) with "
                       f"{len(sections)} route sections, first: {sections[0].get('name') or '—'} "
                       f"({sections[0].get('direction') or '—'})" if top else
                       " — zero lines for this mode (a legal empty)")
                    + "; OGL v2.0 (TfL open data policy -> nationalarchives OGL verbatim)"),
            result=result,
            evidence=[{"quote": f"{x.get('name')} ({x.get('modeName')}): "
                                f"{len(x.get('routeSections') or [])} route sections",
                       "url": f"https://api.tfl.gov.uk/Line/Mode/{result['params']['modes']}/Route"}
                      for x in result["rows"][:5]],
            provider_id="tfl", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    def tfl_road_status(self, *, execution=None, no_cache=None):
        """transportation tfl_road_status: TfL road-corridor status (/Road/ — displayName/
        statusSeverity/statusSeverityDescription/bounds; TTL mirrors the upstream's own
        max-age=150)."""
        self._transportation_only("tfl_road_status")
        r = transportation.tfl.road_status_raw(cache=self._c._cache,
                                               no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        top = (result["rows"] or [None])[0]
        return self._flat_env(
            tool="tfl_road_status", input={},
            reason=(f"TfL road status: {result['total']} corridors"
                    + (f"; e.g. {top.get('displayName') or '—'} [{top.get('statusSeverity') or '—'}: "
                       f"{top.get('statusSeverityDescription') or '—'}]" if top else
                       " — no corridors rendered (an abnormal state)")
                    + "; OGL v2.0 (TfL open data policy -> nationalarchives OGL verbatim)"),
            result=result,
            evidence=[{"quote": f"{x.get('displayName')} [{x.get('statusSeverity')}: "
                                f"{x.get('statusSeverityDescription')}]",
                       "url": "https://api.tfl.gov.uk/Road/"}
                      for x in result["rows"][:5]],
            provider_id="tfl", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    def tfl_stop_point_search(self, query, *, execution=None, no_cache=None):
        """transportation tfl_stop_point_search: TfL stop-point text search (/StopPoint/Search/
        {query} — matches[] with icsId/mode/name/lat/lon; a zero-hit query is a legal empty:
        not every UK place name is a TfL stop)."""
        self._transportation_only("tfl_stop_point_search")
        r = transportation.tfl.stop_point_search_raw(query, cache=self._c._cache,
                                                     no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        top = (result["rows"] or [None])[0]
        return self._flat_env(
            tool="tfl_stop_point_search", input={"query": result["params"]["query"]},
            reason=(f"TfL stop search '{result['params']['query']}': {result['total']} upstream total, "
                    f"{result['count']} matches"
                    + (f"; e.g. {top.get('name') or '—'} [{top.get('mode') or '—'}] "
                       f"icsId {top.get('icsId') or '—'}" if top else
                       " — zero hits (a legal empty: not every place name is a TfL stop)")
                    + "; OGL v2.0"),
            result=result,
            evidence=[{"quote": f"{x.get('name')} [{x.get('mode')}] icsId {x.get('icsId')}",
                       "url": f"https://api.tfl.gov.uk/StopPoint/Search/{result['params']['query']}"}
                      for x in result["rows"][:5]],
            provider_id="tfl", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    def us_dot_catalog(self, q, *, limit=20, offset=0, execution=None, no_cache=None):
        """transportation us_dot_catalog: Socrata federated catalog search on data.transportation.gov
        (THE FEDERATED LAW: results span the whole Socrata network — metadata.domain carries the
        true host, the dead domains param cannot host-limit; filter locally on metadata.domain).
        resource.id is the 4x4 for us_dot_resource_rows."""
        self._transportation_only("us_dot_catalog")
        r = transportation.us_dot.catalog_raw(q, limit=limit, offset=offset,
                                              cache=self._c._cache,
                                              no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        top = (result["rows"] or [None])[0]
        res = (top.get("resource") or {}) if top else {}
        dom = ((top.get("metadata") or {}).get("domain") or "—") if top else "—"
        return self._flat_env(
            tool="us_dot_catalog",
            input={"q": result["params"]["q"], "limit": limit, "offset": offset},
            reason=(f"Socrata catalog '{result['params']['q']}': {result['total']} results envelope-wide "
                    f"({result['count']} on this page; offset {result['offset']})"
                    + (f"; e.g. {res.get('name') or '—'} [{res.get('id') or '—'}] @ {dom}"
                       if top else " — zero results (a legal empty)")
                    + "; FEDERATED: rows span the Socrata network — filter locally on metadata.domain="
                      "data.transportation.gov to keep only DOT-hosted datasets; per-dataset licences ride "
                      "the rows verbatim"),
            result=result,
            evidence=[{"quote": f"{(x.get('resource') or {}).get('name')} [{(x.get('resource') or {}).get('id')}] "
                                f"@ {((x.get('metadata') or {}).get('domain') or '—')}",
                       "url": f"https://data.transportation.gov/api/catalog/v1?q={result['params']['q']}"}
                      for x in result["rows"][:5]],
            provider_id="us_dot", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    def us_dot_resource_rows(self, id, where=None, *, limit=20, offset=0, order=None,
                             execution=None, no_cache=None):
        """transportation us_dot_resource_rows: the generic Socrata resource-rows door
        (/resource/{4x4}.json — $where raw SoQL verbatim / $limit 1-500 / $offset / $order;
        the discovery+rows pair with us_dot_catalog; us_fmcsa_carriers is the curated
        precedent). No total echo — none faked."""
        self._transportation_only("us_dot_resource_rows")
        r = transportation.us_dot.resource_rows_raw(id, where=where, limit=limit, offset=offset,
                                                    order=order, cache=self._c._cache,
                                                    no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        rows = result["rows"]
        rid = result["params"]["id"]
        if rows:
            x0 = rows[0]
            reason = (f"Socrata resource {rid}: {len(rows)} rows returned (from offset={offset}; "
                      f"Socrata echoes no total) — {len(x0)} keys on the first row (Socrata omits "
                      f"null fields per row); take 4x4 ids from us_dot_catalog rows hosted on "
                      f"data.transportation.gov")
        else:
            reason = (f"Socrata resource {rid}: 0 rows — the where filter matched nothing, offset is past "
                      f"the end, or the 4x4 is not hosted on data.transportation.gov (a foreign id is a "
                      f"legal empty here — check metadata.domain in us_dot_catalog)")
        ev = [{"quote": f"{rid} row: {', '.join(f'{k}={str(v)[:40]}' for k, v in sorted(x.items())[:3])}",
               "url": f"https://data.transportation.gov/resource/{rid}.json"}
              for x in rows[:3]]
        return self._flat_env(
            tool="us_dot_resource_rows",
            input={"id": rid, "where": where, "limit": limit, "offset": offset, "order": order},
            reason=reason, result=result, evidence=ev, provider_id="us_dot",
            metas=[r["_meta"]],
            query={"source": "raw", "upstream": {k: v for k, v in r["params"].items() if k != "id"}},
        )

    # ---------- 0.3.54 CA TC CCAR live search + per-aircraft record (booklet 292; the aviation axis opens) ----------

    def ca_ccar_aircraft(self, adet_id, *, execution=None, no_cache=None):
        """transportation ca_ccar_aircraft: CCAR per-aircraft record by ADet id — the four blocks
        (aircraft/manufacturer/registration/registered owner) in one flat dict; a not-found id is a
        legal empty (the ~500k id space has holes)."""
        self._transportation_only("ca_ccar_aircraft")
        r = transportation.ca_ccar.aircraft_raw(adet_id=adet_id,
                                                cache=self._c._cache,
                                                no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        a = result.get("aircraft")
        return self._flat_env(
            tool="ca_ccar_aircraft", input={"adet_id": str(adet_id)},
            reason=(f"CCAR aircraft record: {a['mark']} {a.get('common_name') or '—'} {a.get('model_name') or '—'} "
                    f"(s/n {a.get('serial_number') or '—'}), {a.get('category') or '—'}; manufacturer "
                    f"{a.get('manufacturer') or '—'} ({a.get('country_of_manufacture') or '—'}, "
                    f"{a.get('year_of_manufacture') or '—'}); registration {a.get('type_of_registration') or '—'}, "
                    f"owner since {a.get('owner_registered_since') or '—'}, certificate "
                    f"{a.get('latest_certificate_issued') or '—'}; owner {a.get('owner_name') or '—'}, "
                    f"{a.get('owner_city') or '—'} {a.get('owner_postal_code') or ''}"
                    if a else
                    f"CCAR aircraft record id={adet_id}: not on the register (a legal empty — the ADet id "
                    f"space has holes; take ids from ca_ccar_search rows, never guess)"),
            result=result,
            evidence=[({"quote": f"{a['mark']} — owner {a.get('owner_name') or '—'}, "
                                f"{a.get('owner_address') or '—'}, {a.get('owner_city') or '—'} "
                                f"{a.get('owner_postal_code') or ''}; base {a.get('base_of_operations') or '—'}",
                        "url": f"https://wwwapps.tc.gc.ca/Saf-Sec-Sur/2/CCARCS-RIACC/ADet.aspx?id={adet_id}"}
                      if a else
                      {"quote": f"ADet id {adet_id} renders no record blocks",
                       "url": f"https://wwwapps.tc.gc.ca/Saf-Sec-Sur/2/CCARCS-RIACC/ADet.aspx?id={adet_id}"})],
            provider_id="ca_ccar", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    def ca_ccar_search(self, owner=None, mark=None, common_name=None, model_name=None,
                       serial_number=None, *, limit=200, execution=None, no_cache=None):
        """transportation ca_ccar_search: Canadian Civil Aircraft Register contains-search (stateless
        pipe-wrapped GET on the print rendition — no ViewState, no pager; the whole result set ships in
        one page, at least one criterion required). Census 2026-12-07: only common_name/model_name
        still filter upstream — the owner/mark/serial_number slots ride the wire but no longer narrow
        the result set (self-seeded register values return 0 rows)."""
        self._transportation_only("ca_ccar_search")
        r = transportation.ca_ccar.search_raw(owner=owner, mark=mark, common_name=common_name,
                                              model_name=model_name, serial_number=serial_number,
                                              limit=limit,
                                              cache=self._c._cache,
                                              no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        top = (result["rows"] or [None])[0]
        crit = " + ".join(f"{k}={v}" for k, v in result["params"].items())
        capped = result["total_matched"] > result["limit_applied"]
        return self._flat_env(
            tool="ca_ccar_search", input={"criteria": result["params"], "limit": limit},
            reason=(f"CCAR search {crit}: {result['total_matched']} aircraft on the register"
                    + (" (contains-match; the print rendition carries the whole set)"
                       if not capped else
                       f" — rows capped at {result['limit_applied']} (total_matched carries the true count)")
                    + (f"; e.g. {top['mark']} {top['common_name'] or '—'} {top['model_name'] or '—'} "
                       f"(s/n {top['serial_number'] or '—'}), owner {top['owner'] or '—'} "
                       f"since {top['owner_registered_since'] or '—'}"
                       if top else " — zero hits (a legal empty: no register row contains every criterion)")),
            result=result,
            evidence=[{"quote": f"{x['mark']} — {x['common_name'] or '—'} {x['model_name'] or '—'} "
                                f"(s/n {x['serial_number'] or '—'}): {x['owner'] or '—'} "
                                f"(ADet id {x['adet_id']})",
                       "url": "https://wwwapps.tc.gc.ca/Saf-Sec-Sur/2/CCARCS-RIACC/RchSimp.aspx?lang=eng"}
                      for x in result["rows"][:5]],
            provider_id="ca_ccar", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["upstream_params"]},  # the pipe-wrapped wire truth (r["params"] = the criteria echo)
        )

    # ---------- 0.3.5 port-state emissions/supervision axis (thetis_mrv catalog face + paris_mou four
    # snapshot/search faces; 0.3.54 migrated esg -> transportation with the domain founding) ----------

    def thetis_mrv_datasets(self, *, execution=None, no_cache=None):
        """transportation thetis_mrv_datasets: EU MRV ship emissions-reporting versioned bulk-file catalog (THETIS-MRV
        reporting-periods x downloadable-files combined — the reporting-period x version ledger; XLSX bodies go through the batch pipeline)."""
        self._transportation_only("thetis_mrv_datasets")
        r = transportation.thetis_mrv.datasets_raw(cache=self._c._cache,
                                        no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        top = (result["rows"] or [None])[0]
        periods = result.get("reporting_periods") or []
        return self._flat_env(
            tool="thetis_mrv_datasets", input={},
            reason=(f"THETIS-MRV emissions-reporting file catalog: {len(periods)} reporting periods ({periods[-1] if periods else '—'}-"
                    f"{periods[0] if periods else '—'}) x {result['count']} versioned publication files — newest "
                    f"{top['reporting_period']} v{top['version']} (regenerated {top['generation_date']}); "
                    f"the version ledger rolls in jumps, reconcile harvests against the listing and never guess file names; XLSX bodies go through the batch pipeline"
                    if top else "THETIS-MRV version ledger empty (the portal has no files — an abnormal state, not the legal-empty semantics)"),
            result=result,
            evidence=[{"quote": f"{x['reporting_period']} v{x['version']} ({x['generation_date']}): {x['file_name']}",
                       "url": "https://mrv.emsa.europa.eu/api/public-emission-report/downloadable-files"}
                      for x in result["rows"][:5]],
            provider_id="thetis_mrv", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    def paris_mou_detentions(self, *, execution=None, no_cache=None):
        """transportation paris_mou_detentions: Paris MoU currently-detained ships snapshot (THETIS getCurrentDetentions;
        a daily-rolling live state — ship IMO / detention port / reporting authority; historical detentions go through the inspections window search)."""
        self._transportation_only("paris_mou_detentions")
        r = transportation.paris_mou.detentions_raw(cache=self._c._cache,
                                         no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        top = (result["rows"] or [None])[0]
        return self._flat_env(
            tool="paris_mou_detentions", input={},
            reason=(f"Paris MoU current detentions: {result['count']} ships detained (e.g. {top['ship_name']} / IMO "
                    f"{top['imo_number']}, detained {top['detention_date']} at {top['detention_country_code']} "
                    f"{top['detention_port']}) — a live-state snapshot rolling daily; the ship IMO number is the asset key"
                    if top else "Paris MoU currently zero detentions (a legal empty for the live state — a clean-list day)"),
            result=result,
            evidence=[{"quote": f"{x['ship_name']} (IMO {x['imo_number']}, {x['flag_code']}, "
                                f"{x['ship_type'] or '—'}): detained {x['detention_date']} at "
                                f"{x['detention_country_code'] or '—'} {x['detention_port'] or '—'}",
                       "url": "https://portal.emsa.europa.eu/o/portlet-public/rest/detention/getCurrentDetentions.json"}
                      for x in result["rows"][:5]],
            provider_id="paris_mou", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    def paris_mou_bans(self, *, execution=None, no_cache=None):
        """transportation paris_mou_bans: Paris MoU banned ships register (THETIS getBanShips; the embedded ismCompany is
        flattened into the official ship x ISM management-company edge — the company IMO number is a zero-padded 7-digit string)."""
        self._transportation_only("paris_mou_bans")
        r = transportation.paris_mou.bans_raw(cache=self._c._cache,
                                   no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        top = (result["rows"] or [None])[0]
        with_co = [x for x in result["rows"] if x.get("company_imo_number")]
        return self._flat_env(
            tool="paris_mou_bans", input={},
            reason=(f"Paris MoU bans register: {result['count']} rows, {len(with_co)} of which carry an ISM management-company "
                    f"IMO number (e.g. {top['ship_name']} / IMO {top['imo_number']} -> {top['company_name']} / "
                    f"company IMO {top['company_imo_number']}, banned {top['ban_date']}) — "
                    f"the official ship x management-company edge emitted directly; the company key can be matched against shipping-company records"
                    if top else "Paris MoU bans register empty (a legal empty for the live state)"),
            result=result,
            evidence=[{"quote": f"{x['ship_name']} (IMO {x['imo_number']}, {x['flag_code']}): "
                                f"{x['ban_date']} {x['ban_occurrence'] or ''} ban"
                                f" ({x['banning_authority'] or '—'}) -> {x['company_name'] or '—'}"
                                f" (company IMO {x['company_imo_number'] or 'none'})",
                       "url": "https://portal.emsa.europa.eu/o/portlet-public/rest/ban/getBanShips.json"}
                      for x in result["rows"][:5]],
            provider_id="paris_mou", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    def paris_mou_low_performance_companies(self, *, execution=None, no_cache=None):
        """transportation paris_mou_low_performance_companies: Paris MoU low-performance ISM company list
        (THETIS getLowPerformance6MonthsISMCompanies, rolling 6-month window — 100% carry an IMO company number)."""
        self._transportation_only("paris_mou_low_performance_companies")
        r = transportation.paris_mou.low_performance_raw(cache=self._c._cache,
                                              no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        top = (result["rows"] or [None])[0]
        countries = len({x["country_code"] for x in result["rows"] if x.get("country_code")})
        return self._flat_env(
            tool="paris_mou_low_performance_companies", input={},
            reason=(f"Paris MoU low-performance ISM companies: {result['count']} companies across {countries} countries/regions, 100% carrying an IMO "
                    f"company number (e.g. {top['name']} / IMO {top['imo_number']}, {top['country_name']}, "
                    f"{top['performance']}, listed {top['effect_date']}) — a rolling 6-month-window company-risk attribute list"
                    if top else "Paris MoU low-performance list empty (a legal empty for the rolling window)"),
            result=result,
            evidence=[{"quote": f"{x['name']} (IMO {x['imo_number']}, {x['country_name']}, "
                                f"{x['performance']}, listed {x['effect_date']})",
                       "url": "https://portal.emsa.europa.eu/o/portlet-public/rest/companyperformance/getLowPerformance6MonthsISMCompanies.json"}
                      for x in result["rows"][:5]],
            provider_id="paris_mou", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    def paris_mou_inspections(self, *, period_min, period_max, psc_inspection_regime=1,
                              page=1, start=0, limit=50,
                              ism_company_name=None, ism_company_imo_number=None,
                              execution=None, no_cache=None):
        """transportation paris_mou_inspections: Paris MoU historical PSC inspection stream window search (THETIS getPublicInspections
        form-encoded POST; period_min/period_max dd/mm/yyyy window <= 3 years + psc_inspection_regime (1 = the only live
        value, 0.3.20 audit: 0 -> poisoned empty, 2 -> HTTP 500, walled with evidence) + page/limit paging (the start
        slot is echoed but ignored upstream — census 2026-12-07) +
        ism_company_name/ism_company_imo_number direct company query (IMO padded/unpadded both accepted) — the resume
        window stats ride along)."""
        self._transportation_only("paris_mou_inspections")
        r = transportation.paris_mou.inspections_raw(period_min=period_min, period_max=period_max,
                                          psc_inspection_regime=psc_inspection_regime,
                                          page=page, start=start, limit=limit,
                                          ism_company_name=ism_company_name,
                                          ism_company_imo_number=ism_company_imo_number,
                                          cache=self._c._cache,
                                          no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        top = (result["rows"] or [None])[0]
        total = result.get("total")
        total_s = f"{total:,}" if isinstance(total, int) else "?"
        resume = result.get("resume") or {}
        resume_s = (f"window stats: {resume.get('inspections')} inspections/{resume.get('ships')} ships/"
                    f"{resume.get('detentions')} detentions/{resume.get('ism_deficiencies')} ISM deficiencies"
                    if resume else "no window stats")
        co_filter = (f"; company filter {ism_company_imo_number or ism_company_name}"
                     if (ism_company_imo_number or ism_company_name) else "")
        return self._flat_env(
            tool="paris_mou_inspections",
            input={"period_min": period_min, "period_max": period_max,
                   "psc_inspection_regime": r["params"]["pscInspectionRegime"],
                   "page": result["paging"]["page"], "start": result["paging"]["start"],
                   "limit": result["paging"]["limit"],
                   "ism_company_name": ism_company_name,
                   "ism_company_imo_number": ism_company_imo_number},
            reason=(f"Paris MoU historical inspection stream: window {period_min}–{period_max}, {result['count']} rows on this page / whole window "
                    f"{total_s}{co_filter} — {resume_s}; first row {top['ship_name']} (IMO {top['imo_number']}) "
                    f"{top['inspection_date']} @{top['member_state']} {top['port_name']} "
                    f"{top['ndeficiencies']} deficiencies — the id key allows a per-inspection deep dive (getInspectionDetail)"
                    if top else f"Paris MoU historical inspection stream zero hits: window {period_min}–{period_max}, whole window "
                                f"{total_s} rows{co_filter} (an empty window or a too-narrow filter = a legal empty) — {resume_s}"),
            result=result,
            evidence=[{"quote": f"{x['ship_name']} (IMO {x['imo_number']}, {x['flag_code']}): "
                                f"{x['inspection_date']} @{x['member_state']} {x['port_name']} — "
                                f"{x['ndeficiencies']} deficiencies ({x['inspection_type'] or '—'})",
                       "url": "https://portal.emsa.europa.eu/o/portlet-public/rest/inspection/getPublicInspections.json"}
                      for x in result["rows"][:5]],
            provider_id="paris_mou", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    # ---------- 0.3.22 transport-compliance axis (EU air safety list catalog face; the founding-era
    # naming said 'transport compliance' — 0.3.54 made the domain literal) ----------

    def euasl_datasets(self, *, execution=None, no_cache=None):
        """transportation euasl_datasets: EU Air Safety List download catalog (banned/restricted third-country air
        carriers — one XLSX machine-readable master + 24 official-language PDF renditions; the document UUIDs
        rotate on every republication, reconcile against this listing and never guess file names; the binary
        bodies go through the batch pipeline — same posture as eutl/thetis_mrv)."""
        self._transportation_only("euasl_datasets")
        r = transportation.euasl.datasets_raw(cache=self._c._cache,
                                   no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        top = (result["rows"] or [None])[0]
        master = result.get("master")
        langs = len({x["language"] for x in result["rows"] if x.get("language")})
        return self._flat_env(
            tool="euasl_datasets", input={},
            reason=(f"EU Air Safety List download catalog: {result['count']} files across {langs} languages — the machine-readable "
                    f"XLSX master ({master['file_name']}) sorts first, the rest are official-language PDF renditions; "
                    f"Annex A = carriers under an operating ban, Annex B = restrictions/conditions; "
                    f"the document UUIDs rotate on every republication — reconcile against this listing, the binary bodies go through the batch pipeline"
                    if top and master else
                    "EU Air Safety List page rendered without download links (an abnormal state — the Commission reorganization moved the page, not a legal empty"),
            result=result,
            evidence=[{"quote": f"{x['file_name']} ({x['format']}, {x['language']}): {x['download_path']}",
                       "url": "https://transport.ec.europa.eu/transport-themes/eu-air-safety-list_en"}
                      for x in result["rows"][:5]],
            provider_id="euasl", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )


    def us_fmcsa_carriers(self, where=None, *, limit=20, offset=0, order=None,
                          execution=None, no_cache=None):
        """transportation us_fmcsa_carriers: FMCSA Motor Carrier Management Information Company
        Census (data.transportation.gov Socrata az4n-8mr2; where → $where raw SoQL verbatim
        channel; limit/offset/order mirrored by name). The full-history US carrier universe —
        active AND out-of-service, 4,528,322 rows live 2026-11-09 (the ~400k audit figure was
        the active face). dot_number hard key (US transport-compliance universe join key),
        status_code lifecycle, dun_bradstreet_no = the rare official DUNS cross-key (mind its
        "0" sentinels), phy_*/carrier_mailing_* dual address blocks, company_officer_1/2
        verbatim, fleet trio + mcs150 mileage + hm_ind + crgo_* cargo flags. Catalog advertises
        ~58 columns but Socrata omits null fields per row — a populated row ships 53 keys;
        unrated carriers simply lack safety_rating (rides in the view, appears only when set)."""
        self._transportation_only("us_fmcsa_carriers")
        r = transportation.us_fmcsa.carriers_raw(where, limit=limit, offset=offset, order=order,
                                          cache=self._c._cache,
                                          no_cache=no_cache if no_cache is not None else self._c.no_cache)
        res = {k: v for k, v in r.items() if k != "_meta"}
        rows = res["rows"]
        if rows:
            x0 = rows[0]
            reason = (f"FMCSA carrier census: {len(rows)} rows returned (from offset={offset}; Socrata echoes no total)"
                      f" — dot_number key (sample #{x0.get('dot_number') or '—'},"
                      f" {x0.get('legal_name') or '—'}"
                      f" [{x0.get('status_code') or '—'}],"
                      f" {x0.get('phy_city') or '—'}, {x0.get('phy_state') or '—'},"
                      f" officers {x0.get('company_officer_1') or '—'}"
                      + (f" / {x0.get('company_officer_2')}" if x0.get("company_officer_2") else "")
                      + f"; {len(x0)} keys on this row — Socrata omits null fields per row)"
                      f"; corpus 4,528,322 active+historical (live count 2026-11-09);"
                      " dun_bradstreet_no = the rare official DUNS cross-key")
        else:
            reason = ("FMCSA carrier census: 0 rows — the where filter matched nothing or offset is past the end; both are "
                      "legal answers (not errors); deterministic forms: dot_number='963305' exact, "
                      "upper(legal_name) like '%SCHNEIDER%'")
        ev = [{"quote": f"DOT {x.get('dot_number') or '—'} — {x.get('legal_name') or '—'}"
                        f" ({x.get('phy_city') or '—'}, {x.get('phy_state') or '—'};"
                        f" status {x.get('status_code') or '—'},"
                        f" carrier_operation {x.get('carrier_operation') or '—'},"
                        f" {x.get('truck_units') or '—'} trucks/{x.get('power_units') or '—'} power/{x.get('bus_units') or '—'} bus"
                        + (f", DUNS {x.get('dun_bradstreet_no')}" if x.get("dun_bradstreet_no") not in (None, "0") else "") + ")",
               "url": "https://data.transportation.gov/resource/az4n-8mr2.json"}
              for x in rows[:3] if x.get("dot_number")]
        return self._flat_env(tool="us_fmcsa_carriers",
                              input={"where": where, "limit": limit, "offset": offset, "order": order},
                              reason=reason, result=res, evidence=ev, provider_id="us_fmcsa",
                              metas=[r["_meta"]],
                              query={"source": "raw", "upstream": r["params"]})

    # —— 0.3.118 E52: NHTSA vPIC four faces (the E51 shortlist survivors) ——

    def us_nhtsa_vin_decode(self, vin=None, *, extended=False, execution=None, no_cache=None):
        """transportation us_nhtsa_vin_decode: one VIN's identity/spec card from the NHTSA vPIC
        decoder — 154 variables, empties normalized to null; --extended fills three NCSA
        classification names (NCSABodyType / NCSAMake / NCSAModel — THE THREE-FIELD LAW). THE
        DECODE-NEVER-FAILS LAW: the upstream answers 200 for garbage too — the verdict rides
        ErrorText ("0 - VIN decoded clean…" is the success message) and is surfaced verbatim
        with decoded_clean; the face never reads a 200 as a clean decode. THE MISSING-IS-UNKNOWN
        LAW: a null in the card means NHTSA has no data on that variable — never that the
        vehicle lacks the feature (the upstream's own NOTE rides as `note`)."""
        self._transportation_only("us_nhtsa_vin_decode")
        r = transportation.us_nhtsa.decode_raw(vin, extended=bool(extended), cache=self._c._cache,
                                               no_cache=no_cache if no_cache is not None else self._c.no_cache)
        res = {k: v for k, v in r.items() if k != "_meta"}
        row = res["row"]
        card = row.get("card") or {}
        filled = sum(1 for v in card.values() if v is not None)
        head = f"vPIC decode {res['vin']}: "
        if row["decoded_clean"]:
            reason = (head + f"clean — {row.get('make') or '—'} {row.get('model') or '—'} "
                      f"{row.get('model_year') or '—'} ({card.get('FuelTypePrimary') or 'fuel n/a'}), "
                      f"{len(card)} variables, {filled} with a value"
                      + ("; NCSA body type / make / model filled by the extended lane" if extended else "")
                      + (f"; caveat: {row['additional_error_text'][:140]}" if row.get("additional_error_text") else "")
                      + "; a null means NHTSA has no data on that variable, not that the vehicle lacks it")
        else:
            reason = (head + f"the DECODER FLAGS IT — {row.get('error_text')}; card still returned "
                      f"({len(card)} variables, {filled} with a value, make {row.get('make') or '—'}) — "
                      f"decide per the verdict, never read a 200 as a clean decode")
        lane = "DecodeVinValuesExtended" if extended else "DecodeVinValues"
        ev = [{"quote": f"{row.get('make') or '—'} {row.get('model') or '—'} {row.get('model_year') or '—'} — "
                        f"{(row.get('error_text') or '')[:90]}",
               "url": f"https://vpic.nhtsa.dot.gov/api/vehicles/{lane}/{row['vin'] or ''}?format=json"}]
        return self._flat_env(tool="us_nhtsa_vin_decode", input={"vin": res["vin"], "extended": bool(extended)},
                              reason=reason, result=res, evidence=ev[:1], provider_id="us_nhtsa",
                              metas=[r["_meta"]], query={"source": "raw", "upstream": res["params"]})

    def us_nhtsa_makes(self, vehicle_type=None, *, execution=None, no_cache=None):
        """transportation us_nhtsa_makes: the NHTSA makes register — whole (12,491 makes) or keyed
        to a vehicle type (195 for car, via GetMakesForVehicleType). THE TWO-SHAPE LAW: the two
        lanes answer different key spellings (Make_ID vs MakeId) and the face normalizes both onto
        make_id / make_name."""
        self._transportation_only("us_nhtsa_makes")
        r = transportation.us_nhtsa.makes_raw(vehicle_type, cache=self._c._cache,
                                              no_cache=no_cache if no_cache is not None else self._c.no_cache)
        res = {k: v for k, v in r.items() if k != "_meta"}
        rows = res["rows"]
        scope = f" of vehicle type {res['vehicle_type']}" if res["vehicle_type"] else ""
        reason = (f"NHTSA makes register{scope}: {res['total']:,} makes — e.g. "
                  f"{rows[0].get('make_name') or '—'} (id {rows[0].get('make_id')})" if rows else
                  f"NHTSA makes register{scope}: 0 makes — an unknown vehicle type answers an empty "
                  f"register (a legitimate answer); an empty WHOLE register never is — re-probe")
        lane = (f"GetMakesForVehicleType/{res['vehicle_type']}?format=json" if res["vehicle_type"]
                else "GetAllMakes?format=json")
        return self._flat_env(tool="us_nhtsa_makes", input={"vehicle_type": vehicle_type},
                              reason=reason, result=res,
                              evidence=[{"quote": f"{x.get('make_name')} (id {x.get('make_id')})"
                                         + (f" — {x.get('vehicle_type_name')}" if x.get("vehicle_type_name") else ""),
                                         "url": "https://vpic.nhtsa.dot.gov/api/vehicles/" + lane}
                                        for x in rows[:3]],
                              provider_id="us_nhtsa", metas=[r["_meta"]],
                              query={"source": "raw", "upstream": res["params"]})

    def us_nhtsa_models(self, make=None, *, execution=None, no_cache=None):
        """transportation us_nhtsa_models: the models of one make — a case-insensitive name
        SEARCH (THE CONTAINS-MATCH LAW: Honda answers 362 model rows across two registered makes,
        Honda and Sundiro Honda Motorcycle; Toyota answers 58); make_names lists the makes matched."""
        self._transportation_only("us_nhtsa_models")
        r = transportation.us_nhtsa.models_raw(make, cache=self._c._cache,
                                               no_cache=no_cache if no_cache is not None else self._c.no_cache)
        res = {k: v for k, v in r.items() if k != "_meta"}
        rows = res["rows"]
        matched = res.get("make_names") or []
        across = f" across {len(matched)} registered makes ({'; '.join(matched)})" if len(matched) > 1 else ""
        reason = (f"NHTSA models matching make {res['params']['make']!r}: {res['total']}{across} — e.g. "
                  f"{rows[0].get('model_name') or '—'} (model id {rows[0].get('model_id')})" if rows else
                  f"NHTSA models matching make {res['params']['make']!r}: 0 rows — an unknown make answers an "
                  f"empty register (a legitimate answer)")
        return self._flat_env(tool="us_nhtsa_models", input={"make": make},
                              reason=reason, result=res,
                              evidence=[{"quote": f"{x.get('make_name')} / {x.get('model_name')} (model id {x.get('model_id')})",
                                         "url": "https://vpic.nhtsa.dot.gov/api/vehicles/GetModelsForMake/"
                                                + str(res["params"]["make"] or "") + "?format=json"}
                                        for x in rows[:3]],
                              provider_id="us_nhtsa", metas=[r["_meta"]],
                              query={"source": "raw", "upstream": res["params"]})

    def us_nhtsa_manufacturer_details(self, name=None, *, execution=None, no_cache=None):
        """transportation us_nhtsa_manufacturer_details: the manufacturer SEARCH (contains-match —
        TOYOTA answers 15 including the MAZDA TOYOTA joint venture): the official registration
        data verbatim — address, the registered contact channels, the principal officer of
        record, DBAs, manufacturer types and vehicle families (the public-register precedent:
        the register's own company contact, as us_fmcsa carries company officers and email
        address). The person who filed the record (SubmittedName) is not projected."""
        self._transportation_only("us_nhtsa_manufacturer_details")
        r = transportation.us_nhtsa.manufacturer_raw(name, cache=self._c._cache,
                                                     no_cache=no_cache if no_cache is not None else self._c.no_cache)
        res = {k: v for k, v in r.items() if k != "_meta"}
        rows = res["rows"]
        reason = (f"NHTSA manufacturers matching {res['params']['name']!r}: {res['total']} — e.g. "
                  f"{rows[0].get('mfr_name') or '—'} ({rows[0].get('mfr_common_name') or '—'}, "
                  f"{(rows[0].get('country') or '—')}); the match is a contains-match, the rows are the "
                  f"official registration data" if rows else
                  f"NHTSA manufacturers matching {res['params']['name']!r}: 0 — an unknown fragment answers an "
                  f"empty register (a legitimate answer); the match is a contains-match, so a plainer "
                  f"fragment is the move")
        return self._flat_env(tool="us_nhtsa_manufacturer_details", input={"name": name},
                              reason=reason, result=res,
                              evidence=[{"quote": f"{x.get('mfr_name')} — {x.get('mfr_common_name') or '—'} — "
                                                  f"{x.get('country') or '—'}"
                                                  + (f" — {len(x.get('vehicle_types') or [])} vehicle types"
                                                     if x.get("vehicle_types") else ""),
                                         "url": "https://vpic.nhtsa.dot.gov/api/vehicles/GetManufacturerDetails/"
                                                + str(res["params"]["name"] or "") + "?format=json"}
                                        for x in rows[:3]],
                              provider_id="us_nhtsa", metas=[r["_meta"]],
                              query={"source": "raw", "upstream": res["params"]})


    def us_nhtsa_vin_decode_long(self, vin=None, *, extended=False, execution=None, no_cache=None):
        """transportation us_nhtsa_vin_decode_long: the long-form decode — the card face's decode
        expressed as one row per variable ({variable, variable_id, value, value_id}). THE
        LONG-FORM LAW: 141 rows on the clean, the flagged and the garbage VIN alike, and every
        variable_id joins us_nhtsa_variables. THE SUGGESTED-VIN LAW: a garbage VIN carries the
        decoder's own correction in the Suggested VIN row. --extended = 145 rows (adds the four
        NCSA rows — THE THREE-FIELD LAW, row-wise)."""
        self._transportation_only("us_nhtsa_vin_decode_long")
        r = transportation.us_nhtsa.decode_long_raw(vin, extended=bool(extended), cache=self._c._cache,
                                                    no_cache=no_cache if no_cache is not None else self._c.no_cache)
        res = {k: v for k, v in r.items() if k != "_meta"}
        lane = "DecodeVinExtended" if extended else "DecodeVin"
        verdict = "clean" if res["decoded_clean"] else f"the DECODER FLAGS IT — {res.get('error_text')}"
        reason = (f"vPIC long-form decode {res['vin']}: {verdict}; {res['row_count']} variable rows"
                  + (" (the extended lane adds the four NCSA rows)" if extended else "")
                  + (f"; suggested correction {res['suggested_vin']!r}" if res.get("suggested_vin") else "")
                  + "; variable_id joins us_nhtsa_variables, value_id joins us_nhtsa_variable_values")
        ev = [{"quote": f"{res['row_count']} rows — verdict row: {str(res.get('error_text'))[:120]}",
               "url": f"https://vpic.nhtsa.dot.gov/api/vehicles/{lane}/{res['vin']}?format=json"}]
        return self._flat_env(tool="us_nhtsa_vin_decode_long", input={"vin": res["vin"], "extended": bool(extended)},
                              reason=reason, result=res, evidence=ev[:1], provider_id="us_nhtsa",
                              metas=[r["_meta"]], query={"source": "raw", "upstream": res["params"]})

    def us_nhtsa_wmi_decode(self, wmi=None, *, execution=None, no_cache=None):
        """transportation us_nhtsa_wmi_decode: one World Manufacturer Identifier card — the VIN's
        first three characters (CommonName, Make, ManufacturerName, ParentCompanyName,
        VehicleType, URL, dates). THE ZERO-IS-200 LAW: an unknown WMI answers found=False."""
        self._transportation_only("us_nhtsa_wmi_decode")
        r = transportation.us_nhtsa.wmi_decode_raw(wmi, cache=self._c._cache,
                                                   no_cache=no_cache if no_cache is not None else self._c.no_cache)
        res = {k: v for k, v in r.items() if k != "_meta"}
        if res["found"]:
            card = res["card"]
            reason = (f"WMI {res['id']}: {card.get('manufacturer_name') or '—'} ({card.get('common_name') or '—'}), "
                      f"make {card.get('make') or '—'}, vehicle type {card.get('vehicle_type') or '—'}"
                      + (f"; parent {card.get('parent_company_name')}" if card.get("parent_company_name") else ""))
            quote = f"{res['id']} — {card.get('manufacturer_name')} ({card.get('common_name')}), {card.get('vehicle_type')}"
        else:
            reason = f"WMI {res['id']}: no card — an unknown WMI answers an empty register (a legitimate answer)"
            quote = f"{res['id']} — Count 0"
        return self._flat_env(tool="us_nhtsa_wmi_decode", input={"wmi": res["id"]},
                              reason=reason, result=res,
                              evidence=[{"quote": quote,
                                         "url": f"https://vpic.nhtsa.dot.gov/api/vehicles/DecodeWMI/{res['id']}?format=json"}],
                              provider_id="us_nhtsa", metas=[r["_meta"]],
                              query={"source": "raw", "upstream": res["params"]})

    def us_nhtsa_wmis_for_manufacturer(self, name=None, *, execution=None, no_cache=None):
        """transportation us_nhtsa_wmis_for_manufacturer: every WMI a manufacturer holds — one row
        per WMI code (TOYOTA answers 34; the registration id repeats, one row per WMI). THE
        CONTAINS-MATCH LAW applies."""
        self._transportation_only("us_nhtsa_wmis_for_manufacturer")
        r = transportation.us_nhtsa.wmis_for_manufacturer_raw(name, cache=self._c._cache,
                                                              no_cache=no_cache if no_cache is not None else self._c.no_cache)
        res = {k: v for k, v in r.items() if k != "_meta"}
        rows = res["rows"]
        reason = (f"NHTSA WMIs matching {res['params']['name']!r}: {res['total']} — e.g. "
                  f"{rows[0].get('wmi') or '—'} ({rows[0].get('name') or '—'}, {rows[0].get('country') or '—'})"
                  if rows else
                  f"NHTSA WMIs matching {res['params']['name']!r}: 0 — an unknown fragment answers an empty register")
        return self._flat_env(tool="us_nhtsa_wmis_for_manufacturer", input={"name": name},
                              reason=reason, result=res,
                              evidence=[{"quote": f"{x.get('wmi')} — {x.get('name')} ({x.get('country')}, {x.get('vehicle_type')})",
                                         "url": f"https://vpic.nhtsa.dot.gov/api/vehicles/GetWMIsForManufacturer/{res['params']['name'] or ''}?format=json"}
                                        for x in rows[:3]],
                              provider_id="us_nhtsa", metas=[r["_meta"]],
                              query={"source": "raw", "upstream": res["params"]})

    def us_nhtsa_makes_for_manufacturer(self, name=None, *, execution=None, no_cache=None):
        """transportation us_nhtsa_makes_for_manufacturer: the manufacturer→makes join — every
        make a manufacturer's registration feeds ({make_id, make_name, mfr_name}); TOYOTA
        answers 21 rows across four makes (TOYOTA 14, LEXUS 5, MAZDA 1 through the joint venture,
        SUBARU 1). THE CONTAINS-MATCH LAW."""
        self._transportation_only("us_nhtsa_makes_for_manufacturer")
        r = transportation.us_nhtsa.makes_for_manufacturer_raw(name, cache=self._c._cache,
                                                               no_cache=no_cache if no_cache is not None else self._c.no_cache)
        res = {k: v for k, v in r.items() if k != "_meta"}
        rows = res["rows"]
        makes = sorted({x.get("make_name") for x in rows if x.get("make_name")})
        reason = (f"NHTSA makes fed by {res['params']['name']!r}: {res['total']} registration rows across "
                  f"{len(makes)} make(s) ({'; '.join(makes[:4])}{'…' if len(makes) > 4 else ''})" if rows else
                  f"NHTSA makes fed by {res['params']['name']!r}: 0 — an unknown fragment answers an empty register")
        return self._flat_env(tool="us_nhtsa_makes_for_manufacturer", input={"name": name},
                              reason=reason, result=res,
                              evidence=[{"quote": f"{x.get('make_name')} (id {x.get('make_id')}) — {x.get('mfr_name')}",
                                         "url": f"https://vpic.nhtsa.dot.gov/api/vehicles/GetMakeForManufacturer/{res['params']['name'] or ''}?format=json"}
                                        for x in rows[:3]],
                              provider_id="us_nhtsa", metas=[r["_meta"]],
                              query={"source": "raw", "upstream": res["params"]})

    def us_nhtsa_variables(self, execution=None, no_cache=None):
        """transportation us_nhtsa_variables: the decode card's variable dictionary — 145
        variables with {id, name, data_type, group_name, description}. DataType is a closed
        census (string 25 / lookup 81 / int 26 / decimal 13); GroupName is null on the six
        verdict/meta rows; Description arrives as HTML and is stripped to text."""
        self._transportation_only("us_nhtsa_variables")
        r = transportation.us_nhtsa.variables_raw(cache=self._c._cache,
                                                  no_cache=no_cache if no_cache is not None else self._c.no_cache)
        res = {k: v for k, v in r.items() if k != "_meta"}
        rows = res["rows"]
        census = {}
        for x in rows:
            census[x.get("data_type")] = census.get(x.get("data_type"), 0) + 1
        types = ", ".join(f"{k} {v}" for k, v in sorted(census.items(), key=lambda kv: str(kv[0])))
        first = rows[0] if rows else {}
        reason = (f"NHTSA decode-variable dictionary: {res['total']} variables ({types}) — e.g. "
                  f"{first.get('name')!r} (id {first.get('id')}, {first.get('data_type')}, group "
                  f"{first.get('group_name') or '—'})") if rows else "NHTSA decode-variable dictionary: 0 rows — re-probe"
        return self._flat_env(tool="us_nhtsa_variables", input={},
                              reason=reason, result=res,
                              evidence=[{"quote": f"{x.get('id')} {x.get('name')} — {x.get('data_type')}, {x.get('group_name') or 'no group'}",
                                         "url": "https://vpic.nhtsa.dot.gov/api/vehicles/GetVehicleVariableList?format=json"}
                                        for x in rows[:3]],
                              provider_id="us_nhtsa", metas=[r["_meta"]],
                              query={"source": "raw", "upstream": res["params"]})

    def us_nhtsa_variable_values(self, variable=None, *, execution=None, no_cache=None):
        """transportation us_nhtsa_variable_values: the valid values of one lookup-typed decode
        variable — {id, element_name, name}; Body Class answers 71, Battery Type 9.
        CASE-INSENSITIVE on the name; a string-typed or unknown name is an empty answer (81 of
        the 145 dictionary variables are lookup). THE VALUE-ID JOIN: a decoded card's value_id
        equals an id here."""
        self._transportation_only("us_nhtsa_variable_values")
        r = transportation.us_nhtsa.variable_values_raw(variable, cache=self._c._cache,
                                                        no_cache=no_cache if no_cache is not None else self._c.no_cache)
        res = {k: v for k, v in r.items() if k != "_meta"}
        rows = res["rows"]
        reason = (f"NHTSA values for variable {res['variable']!r}: {res['total']} — e.g. "
                  f"id {rows[0].get('id')} {rows[0].get('name')!r}" if rows else
                  f"NHTSA values for variable {res['variable']!r}: 0 — a string-typed or unknown name answers an "
                  f"empty register (81 of the 145 dictionary variables are lookup; see us_nhtsa_variables)")
        return self._flat_env(tool="us_nhtsa_variable_values", input={"variable": variable},
                              reason=reason, result=res,
                              evidence=[{"quote": f"{x.get('id')} — {x.get('name')}",
                                         "url": "https://vpic.nhtsa.dot.gov/api/vehicles/GetVehicleVariableValuesList/"
                                                + str(res["params"]["variable"] or "").replace(" ", "%20") + "?format=json"}
                                        for x in rows[:3]],
                              provider_id="us_nhtsa", metas=[r["_meta"]],
                              query={"source": "raw", "upstream": res["params"]})

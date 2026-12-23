"""transportation cli — domain command face registration (0.3.54 founding: the seven migrated
faces registered verbatim from their esg/company homes + the CA TC CCAR pair; purely flat).

register(v, g): registers flat commands on the domain subparser (g = the root _leaf_globals factory,
passed in as a parameter to avoid a cli ↔ domain-cli cycle); FLAT = the flat dispatch table, merged by the root cli for main to use.
"""
import argparse

def register(v, g):
    # —— 0.3.54 CA TC CCAR live search + per-aircraft record (dictionary head: ca_ccar_* < euasl; registration order == FLAT order) ——
    f1 = v.add_parser("ca_ccar_aircraft", parents=[g()],
                      help="Canadian civil aircraft record by ADet id (Transport Canada CCAR; keyless)",
                      description="The CCAR per-aircraft record (ADet.aspx?id=): four blocks — aircraft "
                                  "(mark/model/serial/category/engine/MTOW/24-bit address/eligibility "
                                  "basis/base of operations), manufacturer (name/country/year), "
                                  "registration (type/owner-since/latest certificate) and the registered "
                                  "owner (name/address/city/postal code) — flattened into one dict; "
                                  "labels outside the mapped vocabulary ride along snake_cased under "
                                  "extra_fields (never dropped, never guessed). The ~500k ADet id space "
                                  "has holes — a not-found id is a legal empty; take ids from "
                                  "ca_ccar_search rows, never guess. Owner name+address are returned "
                                  "verbatim from the public register (public-register precedent: "
                                  "us_fmcsa company_officer_1/2); nothing is enriched on top.")
    f1.add_argument("--id", dest="adet_id", required=True, help="Numeric ADet id (from ca_ccar_search rows, e.g. 538042)")

    f2 = v.add_parser("ca_ccar_search", parents=[g()],
                      help="Canadian civil aircraft register search (Transport Canada CCAR; keyless)",
                      description="The Canadian Civil Aircraft Register (CCARCS-RIACC) contains-search: "
                                  "owner/mark/common-name/model/serial criteria (at least one required, "
                                  "combined = AND), every match a CONTAINS match (the search form's "
                                  "'Anywhere' mode — the Ending/Exact/Beginning modes never surface in "
                                  "the result URL). Census 2026-12-07: only common-name and model-name "
                                  "still filter upstream — the owner/mark/serial-number slots ride the "
                                  "wire (on=|…|/m=|…|/sn=|…| echoed) but no longer narrow the result set "
                                  "(values seeded from live register rows return 0 rows, including the "
                                  "doc's own mark example C-F); filter via --common-name/--model-name. "
                                  "Measured shape: the POST form 302-redirects to a "
                                  "stateless pipe-wrapped GET (RchSimpRes.aspx?on=|owner|&m=|mark|&…), "
                                  "and print=y carries the WHOLE result set in one page (269 rows for an "
                                  "AIR CANADA anywhere-match, 365KB; the interactive page shows 10/page "
                                  "with no pager links) — no ViewState, no cookies, no paging. Rows: "
                                  "mark/common_name/model_name/serial_number/owner/owner_registered_since "
                                  "+ adet_id (the per-aircraft detail key for ca_ccar_aircraft). "
                                  "Politeness cap 200 rows; total_matched always carries the true count.")
    f2.add_argument("--owner", default=None, help="Owner name substring (upstream slot on=|value|, contains-match) — DEAD upstream: echoed on the wire but self-seeded register values return 0 rows (census 2026-12-07); filter via --common-name/--model-name")
    f2.add_argument("--mark", default=None, help="Registration mark substring, e.g. C-F (upstream slot m=|value|) — DEAD upstream: echoed on the wire but even the doc's own example C-F returns 0 rows (census 2026-12-07); filter via --common-name/--model-name")
    f2.add_argument("--common-name", dest="common_name", default=None, help="Manufacturer common name substring, e.g. Airbus (upstream slot cn=|value|)")
    f2.add_argument("--model-name", dest="model_name", default=None, help="Model name substring, e.g. A321 (upstream slot mn=|value|)")
    f2.add_argument("--serial-number", dest="serial_number", default=None, help="Serial number substring (upstream slot sn=|value|) — DEAD upstream: echoed on the wire but self-seeded register values return 0 rows (census 2026-12-07); filter via --common-name/--model-name")
    f2.add_argument("--limit", type=int, default=200, help="Rows (local payload wall 1-500, default 200; total_matched carries the true count)")

    # —— 0.3.103 E37 road-infrastructure axis (booklets 766/782, re-probed live 2026-12-09) ——
    f_ca1 = v.add_parser("ca_drivebc_areas", parents=[g()],
                         help="DriveBC event-area reference list (Open511 v1; keyless)",
                         description="The reference list behind the DriveBC events API's area filter "
                                     "(11 areas live 2026-12-09: id/name/url); zero params upstream; "
                                     "licence OGL-BC self-declared in the API's /help document verbatim")
    # Upstream takes zero params: no flags

    f_ca2 = v.add_parser("ca_drivebc_events", parents=[g()],
                         help="DriveBC road-event stream (Open511 v1; keyless)",
                         description="British Columbia's official road-event stream (Open511 v1, "
                                     "api.open511.gov.bc.ca): headline/event_type/event_subtypes/"
                                     "severity/status/roads/areas/geography/schedule/jurisdiction_url/"
                                     "created/updated, +-prefixed upstream extension fields verbatim. "
                                     "limit/offset are UPSTREAM paging params (1-500 — the /help "
                                     "document's maximum; pagination.previous_url proven live); the "
                                     "no-.json-suffix law: /events.json -> 404, bare /events is the "
                                     "contract. Licence OGL-BC — the /help document self-declares it "
                                     "with licence_url (data.gov.bc.ca OGL v2.0 PDF). A zero-event page "
                                     "is a legal empty (clear-road day or offset past the end)")
    f_ca2.add_argument("--area", default=None, help="Area id filter (upstream param area; take ids from ca_drivebc_areas)")
    f_ca2.add_argument("--status", default=None, help="Event lifecycle filter (upstream param status; Open511 vocabulary, e.g. ACTIVE)")
    f_ca2.add_argument("--limit", type=int, default=50, help="Rows (upstream param limit; 1-500 — the documented maximum, default 50)")
    f_ca2.add_argument("--offset", type=int, default=0, help="Row offset (upstream param offset; >=0; pagination rides the envelope)")

    # —— 0.3.22 transport-compliance axis, migrated verbatim from esg at the 0.3.54 founding ——
    f6 = v.add_parser("euasl_datasets", parents=[g()],
                      help="EU Air Safety List download catalog (banned/restricted air carriers)",
                      description="EU Air Safety List official download catalog (keyless): one call returns all files — the machine-readable XLSX master (Annex A = carriers under an operating ban, Annex B = restrictions/conditions) + 24 official-language PDF renditions; the document UUIDs rotate on every republication (reconcile against this listing, never guess file names); zero params upstream; the binary bodies go through the batch pipeline, this face gives coordinates")
    # Upstream takes zero params: no flags (the catalog ships in one shot; clients pick the xlsx master row)

    # —— 0.3.5 port-state emissions/supervision axis, migrated verbatim from esg at the 0.3.54 founding ——
    # esg 0.3.5 port-state emissions/supervision axis (thetis_mrv + paris_mou; upstream param names mirrored) — folded in and seated lexicographically in 0.3.10

    # —— 0.3.103 E37 Fintraffic Digitraffic (three vhosts; keyless; CC BY 4.0 verbatim) + NDW (CC0) ——
    f_fi1 = v.add_parser("fi_digitraffic_marine_locations", parents=[g()],
                         help="Fintraffic AIS location snapshot (meri.digitraffic.fi; keyless)",
                         description="Fintraffic AIS vessel-position snapshot (GeoJSON FeatureCollection, "
                                     "mmsi at feature level; live state rolling continuously, TTL 5 min) — "
                                     "join to fi_digitraffic_marine_vessels on mmsi. THE GZIP-MANDATORY "
                                     "LAW: Accept-Encoding identity -> 406 — the SDK sends gzip and "
                                     "decodes it (transport extensions 8b+13). limit/offset are LOCAL "
                                     "slices (the upstream takes no paging params)")
    f_fi1.add_argument("--limit", type=int, default=50, help="Rows (local slice 1-500, default 50)")
    f_fi1.add_argument("--offset", type=int, default=0, help="Local slice offset (>=0)")

    f_fi2 = v.add_parser("fi_digitraffic_marine_vessels", parents=[g()],
                         help="Fintraffic AIS vessel static register (meri.digitraffic.fi; keyless)",
                         description="Fintraffic AIS vessel register (786 vessels live 2026-12-09): mmsi "
                                     "key, imo cross-key into ship registers, name/callSign/shipType/"
                                     "destination/eta/draught/posType/referencePointA-D. THE "
                                     "GZIP-MANDATORY LAW applies (identity -> 406). limit/offset are "
                                     "LOCAL slices. Licence CC BY 4.0 (digitraffic.fi terms verbatim)")
    f_fi2.add_argument("--limit", type=int, default=50, help="Rows (local slice 1-500, default 50)")
    f_fi2.add_argument("--offset", type=int, default=0, help="Local slice offset (>=0)")

    f_fi3 = v.add_parser("fi_digitraffic_rail_locations", parents=[g()],
                         help="Fintraffic live train locations (rata.digitraffic.fi; keyless)",
                         description="Fintraffic live train-location snapshot (/api/v1/train-locations/"
                                     "latest — 153 trains live 2026-12-09): trainNumber+departureDate "
                                     "composite key, location [lon, lat], speed, accuracy, isGpsLocation. "
                                     "THE DATE-PATH LAW: rata dates live in the PATH (trains/{date}); "
                                     "?format=json answers 400 UNKNOWN_PARAMETER — bare calls are the "
                                     "contract. THE GZIP-MANDATORY LAW applies. Live state, TTL 5 min; "
                                     "limit/offset are LOCAL slices")
    f_fi3.add_argument("--limit", type=int, default=50, help="Rows (local slice 1-500, default 50)")
    f_fi3.add_argument("--offset", type=int, default=0, help="Local slice offset (>=0)")

    f_fi4 = v.add_parser("fi_digitraffic_road_weather", parents=[g()],
                         help="Fintraffic road-weather station readings (tie.digitraffic.fi; keyless)",
                         description="Fintraffic road-weather readings (/api/weather/v1/stations/data — "
                                     "533 stations live 2026-12-09, sensorValues[] with name e.g. ILMA/"
                                     "value/unit/measuredTime). THE SUNSET LAW: the whole weather v1 "
                                     "family carries deprecation:true + sunset Tue, 13 Apr 2027 with no "
                                     "documented successor — the envelope mirrors both from the live "
                                     "response headers; the re-probe trigger is the sunset date or a "
                                     "successor announcement. THE GZIP-MANDATORY LAW: identity -> 406 "
                                     "(the SDK sends gzip + Digitraffic-User and decodes). limit/offset "
                                     "are LOCAL slices. Licence CC BY 4.0 verbatim")
    f_fi4.add_argument("--limit", type=int, default=50, help="Rows (local slice 1-500, default 50)")
    f_fi4.add_argument("--offset", type=int, default=0, help="Local slice offset (>=0)")

    f_fi5 = v.add_parser("fi_digitraffic_roadworks", parents=[g()],
                         help="Fintraffic roadworks traffic messages (tie.digitraffic.fi; keyless)",
                         description="Fintraffic roadworks traffic messages v2 (/api/traffic-message/v2/"
                                     "roadworks — GeoJSON, 316 features live 2026-12-09): situationId/"
                                     "situationType/version/versionTime/releaseTime, "
                                     "trafficAnnouncementType, announcements[], contact. No deprecation "
                                     "headers (unlike the weather v1 family). THE GZIP-MANDATORY LAW "
                                     "applies. limit/offset are LOCAL slices. Licence CC BY 4.0 verbatim")
    f_fi5.add_argument("--limit", type=int, default=50, help="Rows (local slice 1-500, default 50)")
    f_fi5.add_argument("--offset", type=int, default=0, help="Local slice offset (>=0)")

    f_nl0 = v.add_parser("nl_ndw_emission_zones", parents=[g()],
                         help="NDW emission-zone map — NL zero-emission and environmental zones",
                         description="The Dutch emission-zone map (realtime, local execution; one GeoJSON "
                                     "FeatureCollection — 42 zones live 2026-12-11: zero-emission and "
                                     "environmental zones with their gazette regulation ids (gmb-/stcrt-, plus "
                                     "the honest geen/onbekend spellings), the county card, the EURO-class "
                                     "exemptions, the validFrom/validTo window (PLANNED zones reach 2030) and "
                                     "the Polygon/MultiPolygon geometry up to 43K characters a zone). Shipped "
                                     "under the human-use-API exception law — data.ndw.nu's robots.txt "
                                     "disallows all crawling, but the NDW documentation itself hands out this "
                                     "endpoint verbatim and NDW open data is CC0 1.0 (the three-piece trail "
                                     "rides the module and the registry row); the SDK calls the documented "
                                     "endpoint only. The endpoint silently ignores query parameters, so "
                                     "--q/--county/--status/--zone-type are LOCAL filters and --limit/--offset "
                                     "a local slice; every call refetches (cache-control no-store)")
    f_nl0.add_argument("--q", default=None, help="Local substring filter over identification + regulation id")
    f_nl0.add_argument("--county", default=None,
                       help="Local county filter — substring over gmCode / name / localName (e.g. almere or GM0034)")
    f_nl0.add_argument("--status", default=None, choices=["DEFINITIVE", "PLANNED"],
                       help="Zone status filter (the measured two-value vocabulary)")
    f_nl0.add_argument("--zone-type", dest="zone_type", default=None,
                       choices=["ZERO_EMISSION_ZONE", "ENVIRONMENTAL_ZONE"],
                       help="Zone-type filter (the measured two-value vocabulary)")
    f_nl0.add_argument("--limit", type=int, default=50, help="Rows (local slice 1-500, default 50)")
    f_nl0.add_argument("--offset", type=int, default=0, help="Local slice offset (>=0)")

    f_nl1 = v.add_parser("nl_ndw_fiets_gis", parents=[g()],
                         help="NDW Dexter bicycle-count GIS — every count location as a point",
                         description="The Dexter bicycle-count GIS snapshot (realtime, local execution; one "
                                     "GeoJSON FeatureCollection — 12,307 Point features / 5.4 MB live "
                                     "2026-12-11: every bicycle count location with its street-segment name, "
                                     "contractor, authority + authorityId, equipment type (Dutch: lus, "
                                     "Drukknop, Koplus, telslang, radar, lidar ...), bearing, validity window "
                                     "and the per-record licence category). THE IN-BAND LICENCE LAW: "
                                     "licenseCategory rides every record (pddl/PDDL on nearly all rows, one "
                                     "free-text value — not a closed set, --license-category is a "
                                     "case-insensitive exact match) over the NDW domain CC0 1.0. The "
                                     "OpenAPI spec declares BearerAuth, but this one documented path answers "
                                     "keyless while the sibling explore/prefix/geo endpoints answer 401 — "
                                     "the snapshot is taken as published, the gated query family is not "
                                     "touched. The endpoint ignores query parameters: --q/--authority/"
                                     "--location-type are LOCAL filters and --limit/--offset a local slice; "
                                     "every call refetches (cache-control no-cache, no revalidation channel)")
    f_nl1.add_argument("--q", default=None,
                       help="Local substring filter over name / id / contractor / equipment type")
    f_nl1.add_argument("--authority", default=None,
                       help="Local authority filter — substring over authorityId or the authority name (e.g. PGL08)")
    f_nl1.add_argument("--location-type", dest="location_type", default=None,
                       choices=["PERMANENT", "PERIODIC"],
                       help="Location-type filter (the measured two-value vocabulary)")
    f_nl1.add_argument("--license-category", dest="license_category", default=None,
                       help="Local exact licence-category filter, case-insensitive (pddl / PDDL / Open teldata fiets)")
    f_nl1.add_argument("--limit", type=int, default=50, help="Rows (local slice 1-500, default 50)")
    f_nl1.add_argument("--offset", type=int, default=0, help="Local slice offset (>=0)")

    f_nl = v.add_parser("nl_ndw_opendata_index", parents=[g()],
                        help="NDW open-data file index (opendata.ndw.nu; keyless)",
                        description="The Dutch national road-traffic data warehouse's open-data file "
                                    "index — opendata.ndw.nu serves an Apache autoindex (~31 dataset "
                                    "files live 2026-12-09: actueel_beeld.xml.gz, "
                                    "charging_point_locations.geojson.gz, ...) parsed to rows (file/"
                                    "href). The DATEX II / geojson.gz bodies themselves go through the "
                                    "batch pipeline — this face gives coordinates (same posture as "
                                    "euasl_datasets). Licence CC0 1.0 (docs.ndw.nu gebruiksvoorwaarden "
                                    "verbatim, 2026-10-23). limit/offset are LOCAL slices")
    f_nl.add_argument("--limit", type=int, default=50, help="Rows (local slice 1-500, default 50)")
    f_nl.add_argument("--offset", type=int, default=0, help="Local slice offset (>=0)")

    f8 = v.add_parser("paris_mou_bans", parents=[g()],
                      help="Paris MoU banned ships register",
                      description="Paris MoU banned-ships register (keyless): ban date/occurrence/order status/reason/minimum duration/banning authority, with the embedded ISM company flattened to row keys — the official ship x management-company edge (~2/3 of rows carry a company IMO number); zero params upstream")
    # Upstream takes zero params: no flags (the bans list ships in one shot)

    f9 = v.add_parser("paris_mou_detentions", parents=[g()],
                      help="Paris MoU current detentions snapshot",
                      description="Paris MoU (Atlantic/European port state control) currently-detained ships snapshot (keyless): daily-rolling live state — ship IMO number (asset key), detention port+country, reporting authority; historical detentions go through paris_mou_inspections window search; zero params upstream")
    # Upstream takes zero params: no flags (the same-day snapshot ships in one shot)

    f10 = v.add_parser("paris_mou_inspections", parents=[g()],
                      help="Paris MoU historical PSC inspection window search",
                      description="Paris MoU historical port state control inspections (THETIS form-encoded POST, keyless): period_min/period_max are dd/mm/yyyy STRICT (upstream native order day/month/year — wrong order silently returns zero) and the window must be <= 3 years (enforced locally, upstream silently empties beyond); page is the paging switch — the face always sends it (without page upstream ignores limit and dumps the whole window); page+limit paging (page 1/2 verified zero overlap; the start slot is echoed but IGNORED upstream — census 2026-12-07 start=15 returned the page-1 rows verbatim); ism_company_imo_number / ism_company_name filter straight to the management company (resume window stats ships/inspections/detentions/ISM deficiencies ride along); psc_inspection_regime upstream-verbatim (1 = PSC default regime, only verified value; 0 = poisoned empty, 2 = HTTP 500, both walled locally; omitted now ALSO returns rows — the 200-empty behavior recorded at 0.3.5 has drifted upstream, census 2026-12-07 — this face always sends regime=1 so callers see no change); zero rows in window = legal empty")
    f10.add_argument("--period-min", dest="period_min", required=True,
                    help="Window start dd/mm/yyyy (upstream param periodMin; STRICT day-first)")
    f10.add_argument("--period-max", dest="period_max", required=True,
                    help="Window end dd/mm/yyyy (upstream param periodMax; window <= 3 years)")
    f10.add_argument("--psc-inspection-regime", dest="psc_inspection_regime", type=int, default=1,
                    help="Inspection regime (upstream param pscInspectionRegime; 1 = PSC default, only verified value)")
    f10.add_argument("--page", type=int, default=1,
                    help="Page number (upstream param page; the paging switch — always sent by this face)")
    f10.add_argument("--start", type=int, default=0,
                    help="Row offset within page (upstream param start; DEAD — upstream echoes but "
                         "ignores it, census 2026-12-07 start=15 returned page-1 rows verbatim; "
                         "kept for wire fidelity, advance with --page)")
    f10.add_argument("--limit", type=int, default=50, help="Rows (politeness cap 500)")
    f10.add_argument("--ism-company-name", dest="ism_company_name", default=None,
                    help="ISM management company name filter (upstream param ismCompanyName)")
    f10.add_argument("--ism-company-imo-number", dest="ism_company_imo_number", default=None,
                    help="ISM company IMO number filter, 7-digit zero-padded (upstream param ismCompanyImoNumber, e.g. 0052193)")

    f11 = v.add_parser("paris_mou_low_performance_companies", parents=[g()],
                       help="Paris MoU low-performance ISM companies",
                       description="Paris MoU low-performance ISM company list (rolling 6-month window, keyless): each row carries an IMO company number (7-digit zero-padded official string), with address/country/performance level (LOW dominant, some MEDIUM)/listing dates — company-risk attribute list; zero params upstream")
    # Upstream takes zero params: no flags (the rolling-window list ships in one shot)

    # —— 0.3.103 E37 TfL Unified API (keyless anonymous; OGL v2.0) ——
    f_tf1 = v.add_parser("tfl_line_routes", parents=[g()],
                         help="TfL line route sections per mode (api.tfl.gov.uk; keyless)",
                         description="TfL Unified API /Line/Mode/{modes}/Route — Line objects verbatim "
                                     "($type polymorph, id/name/modeName, routeSections[] MatchedRoute "
                                     "name/direction/origination/destination chains). THE MODE "
                                     "VOCABULARY: a closed 18-value set (/Line/Meta/Modes 2026-12-09) "
                                     "validated locally — bus/cable-car/coach/cycle/cycle-hire/dlr/"
                                     "elizabeth-line/interchange-keep-sitting/interchange-secure/"
                                     "national-rail/overground/replacement-bus/river-bus/river-tour/"
                                     "taxi/tram/tube/walking; an unknown token answers zero upstream "
                                     "silently, so the local wall names the vocabulary. Licence OGL v2.0 "
                                     "(TfL open data policy page links nationalarchives OGL v2.0 "
                                     "verbatim; live page is a JS shell to non-browser agents)")
    f_tf1.add_argument("--modes", default="tube",
                       help="Comma-separated mode list (closed 18-value vocabulary, e.g. 'tube,dlr,overground'; default tube)")

    f_tf2 = v.add_parser("tfl_road_status", parents=[g()],
                         help="TfL road-corridor status (api.tfl.gov.uk; keyless)",
                         description="TfL Unified API /Road/ — road-corridor status verbatim "
                                     "(displayName/statusSeverity/statusSeverityDescription/bounds/"
                                     "envelope). TTL mirrors the upstream's own cache-control "
                                     "max-age=150 (a 2.5-min freshness contract); zero params upstream. "
                                     "Licence OGL v2.0")
    # Upstream takes zero params: no flags

    f_tf3 = v.add_parser("tfl_stop_point_search", parents=[g()],
                         help="TfL stop-point text search (api.tfl.gov.uk; keyless)",
                         description="TfL Unified API /StopPoint/Search/{query} — matches[] verbatim "
                                     "(icsId/mode/name/lat/lon). A zero-hit query is a legal empty "
                                     "(Bourton answered total=0 — not every UK place name is a TfL "
                                     "stop; total is the upstream's own count). Licence OGL v2.0")
    f_tf3.add_argument("--query", required=True, help="Stop-point text query (e.g. 'Waterloo')")

    f12 = v.add_parser("thetis_mrv_datasets", parents=[g()],
                       help="EU shipping MRV emission-report file catalog (THETIS-MRV)",
                       description="THETIS-MRV versioned bulk-file catalog (keyless): reporting periods (2018+) x versioned regenerated XLSX publications (versions roll — reconcile by this list, never guess filenames; generation timestamps are early-morning batch runs); download_path template is served for the batch pipeline, this face gives coordinates; zero params upstream")
    # Upstream takes zero params: no flags (reporting-period × version ledger composed; clients filter rows themselves)

    # —— 0.3.103 E37 US DOT Socrata doors (keyless; per-dataset licences ride the rows) ——
    f_ud1 = v.add_parser("us_dot_catalog", parents=[g()],
                         help="Socrata federated catalog search (data.transportation.gov; keyless)",
                         description="Socrata /api/catalog/v1 on data.transportation.gov — THE "
                                     "FEDERATED LAW (measured 2026-12-09): results span the WHOLE "
                                     "Socrata network (q=railroads answered the City of Austin dataset "
                                     "first; results[].metadata.domain carries the true host), and the "
                                     "domains param that would host-limit is DEAD upstream (always 0 "
                                     "results) — host filtering is a LOCAL post-filter on "
                                     "metadata.domain, never sent. resource.id is the 4x4 for "
                                     "us_dot_resource_rows; resource.attribution/description ride "
                                     "verbatim (per-dataset licence evidence)")
    f_ud1.add_argument("--q", required=True, help="Catalog query (e.g. 'railroads' — the catalog federates, so the more specific the better)")
    f_ud1.add_argument("--limit", type=int, default=20, help="Results (upstream paging; 1-100, default 20)")
    f_ud1.add_argument("--offset", type=int, default=0, help="Result offset (upstream paging; >=0)")

    f_ud2 = v.add_parser("us_dot_resource_rows", parents=[g()],
                         help="Socrata generic resource-rows door (data.transportation.gov; keyless)",
                         description="The generic /resource/{4x4}.json door — turn ANY host-hosted "
                                     "dataset into queryable rows (us_fmcsa_carriers is the curated "
                                     "precedent: az4n-8mr2). $-param verbatim channel: --where raw SoQL "
                                     "/ --limit 1-500 / --offset / --order (same contract as "
                                     "us_fmcsa). Take 4x4 ids from us_dot_catalog rows whose "
                                     "metadata.domain == data.transportation.gov (a foreign id is a "
                                     "not-found and a legal empty). No total echo — none faked "
                                     "(count via $select=count(*) through the same door)")
    f_ud2.add_argument("--id", required=True, help="Socrata 4x4 dataset code (e.g. az4n-8mr2)")
    f_ud2.add_argument("--where", default=None,
                       help="Raw SoQL filter (upstream param $where; e.g. \"state='NY'\")")
    f_ud2.add_argument("--limit", type=int, default=20, help="Rows (upstream param $limit; 1-500, default 20)")
    f_ud2.add_argument("--offset", type=int, default=0, help="Row offset (upstream param $offset; >=0)")
    f_ud2.add_argument("--order", default=None, help="Sort column [ASC|DESC] (upstream param $order)")

    # —— 0.3.51 US FMCSA carrier census, migrated verbatim from company at the 0.3.54 founding ——
    # —— 0.3.51 US FMCSA carrier census (dictionary slot: us_fmcsa between tx_tdlr and usaspending — '_'<'a'; registration order == FLAT order) ——
    f_fm = v.add_parser("us_fmcsa_carriers", parents=[g()],
                        help="US FMCSA carrier census (data.transportation.gov Socrata az4n-8mr2; keyless)",
                        description="The full-history US motor carrier universe — active AND "
                                    "out-of-service, 4,528,322 rows live 2026-11-09 (the ~400k audit "
                                    "figure was the active face). dot_number hard key (the "
                                    "transport-compliance join key), status_code lifecycle (A active), "
                                    "dun_bradstreet_no = the rare official DUNS cross-key (mind its "
                                    "'0' sentinels), phy_*/carrier_mailing_* dual address blocks, "
                                    "company_officer_1/2 verbatim (public-register precedent), fleet "
                                    "trio truck/power/bus units + mcs150 mileage + hm_ind hazmat + "
                                    "crgo_* cargo flags + classdef; email_address present on some "
                                    "rows. Catalog advertises ~58 columns but Socrata omits null "
                                    "fields per row — a populated row ships 53 keys; unrated carriers "
                                    "simply lack safety_rating (rides in the view, appears only when "
                                    "set). Walk-away: sibling 4a2k-zf79 is a 403 dead single-dataset "
                                    "— az4n is the live set. SoQL verbatim channel — no total echo, "
                                    "none faked. Deterministic forms: dot_number='963305' exact; "
                                    "upper(legal_name) like '%SCHNEIDER%' (3 rows live)")
    f_fm.add_argument("--where", default=None,
                      help="Raw SoQL filter (upstream param: $where; e.g. \"dot_number='963305'\" or \"upper(legal_name) like '%%SCHNEIDER%%'\")")  # %% escaping: argparse help goes through % interpolation
    f_fm.add_argument("--limit", type=int, default=20,
                      help="Rows to return (upstream param: $limit; 1-500 politeness cap, default 20)")
    f_fm.add_argument("--offset", type=int, default=0,
                      help="Row offset (upstream param: $offset; >=0 — Socrata deep-offset friendly)")
    f_fm.add_argument("--order", default=None,
                      help="Sort column [ASC|DESC] (upstream param: $order; rejects NULLS — e.g. dot_number DESC)")

    # —— 0.3.118 E52: NHTSA vPIC four faces (dictionary slots: us_fmcsa_* < us_nhtsa_*; registration order == FLAT order) ——
    fh_makes = v.add_parser("us_nhtsa_makes", parents=[g()],
                            help="The NHTSA makes register — whole (12,491) or keyed to a vehicle type (keyless)",
                            description="The NHTSA makes register: the whole register (12,491 makes) or, with "
                                        "--vehicle-type, the makes of that type (195 for car) keyed to the type id; "
                                        "an unknown vehicle type answers an empty register (a legitimate answer). "
                                        "THE TWO-SHAPE LAW: the two lanes answer different key spellings "
                                        "(Make_ID vs MakeId) and the face normalizes both onto make_id / make_name. "
                                        "Public domain — NHTSA's Terms of Use: 'Information presented on this web "
                                        "site is considered public information and may be distributed or copied.'")
    fh_makes.add_argument("--vehicle-type", dest="vehicle_type", default=None,
                          help="Vehicle type (GetMakesForVehicleType vocabulary, e.g. car); omit for the whole register")

    fh_mkmfr = v.add_parser("us_nhtsa_makes_for_manufacturer", parents=[g()],
                            help="The manufacturer→makes join (contains-match: TOYOTA answers 21 rows across four makes; keyless)",
                            description="The manufacturer→makes join (GetMakeForManufacturer/{name}): every make a "
                                        "manufacturer's registration feeds — TOYOTA answers 21 rows across four makes "
                                        "(TOYOTA 14, LEXUS 5, MAZDA 1 through the joint venture, SUBARU 1). "
                                        "THE CONTAINS-MATCH LAW applies; an unknown "
                                        "fragment is an honest empty answer. Public domain — NHTSA's Terms of Use.")
    fh_mkmfr.add_argument("--name", required=True, help="Manufacturer name fragment (contains-match; e.g. Toyota)")

    fh_mfr = v.add_parser("us_nhtsa_manufacturer_details", parents=[g()],
                          help="NHTSA manufacturer search (contains-match: TOYOTA answers 15 incl. the JV; keyless)",
                          description="The NHTSA manufacturer search (GetManufacturerDetails/{name}): a "
                                      "CONTAINS-MATCH over the registration names — TOYOTA answers 15 rows "
                                      "including 'MAZDA TOYOTA MANUFACTURING, USA, INC.'. Rows carry the "
                                      "official registration data verbatim: address, the registered contact "
                                      "channels, the principal officer of record (a public register, as "
                                      "us_fmcsa carries its company officers), DBAs, manufacturer types and "
                                      "vehicle families; the person who filed the record is not projected. "
                                      "Public domain — NHTSA's Terms of Use: 'Information presented on this web "
                                      "site is considered public information and may be distributed or copied.'")
    fh_mfr.add_argument("--name", required=True, help="Manufacturer name fragment (contains-match; e.g. Toyota, Mazda Toyota")

    fh_models = v.add_parser("us_nhtsa_models", parents=[g()],
                             help="The models of the NHTSA makes matching a name (contains-match; Honda answers 362 rows; keyless)",
                             description="The models of the makes matching a name in the NHTSA register "
                                         "(GetModelsForMake/{make}): a case-insensitive CONTAINS-MATCH — Honda "
                                         "answers 362 model rows across two registered makes (Honda 361 + "
                                         "Sundiro Honda Motorcycle 1), Toyota answers 58; make_names lists the "
                                         "makes actually matched. Public domain — NHTSA's Terms of Use: "
                                         "'Information presented on this web site is considered public "
                                         "information and may be distributed or copied.'")
    fh_models.add_argument("--make", required=True, help="Make name, case-insensitive (e.g. Toyota, honda)")

    fh_vals = v.add_parser("us_nhtsa_variable_values", parents=[g()],
                           help="The valid values of one lookup-typed decode variable (Body Class answers 71; keyless)",
                           description="The valid values of one decode-card variable (GetVehicleVariableValuesList): "
                                       "{id, element_name, name} rows for the 81 lookup-typed variables — Body Class "
                                       "71 values, Battery Type 9. CASE-INSENSITIVE on the variable name; a "
                                       "string-typed or unknown name answers an empty register (a legitimate "
                                       "answer — the dictionary face tells which of the 145 variables are lookup). "
                                       "THE VALUE-ID JOIN: a decoded card's value_id equals an id here. Public domain.")
    fh_vals.add_argument("--variable", required=True, help="Decode-variable name, case-insensitive (e.g. Body Class, Battery Type)")

    fh_vars = v.add_parser("us_nhtsa_variables", parents=[g()],
                           help="The decode card's 145-variable dictionary (DataType / GroupName / Description; keyless)",
                           description="The decode card's variable dictionary (GetVehicleVariableList): 145 variables "
                                       "with {id, name, data_type, group_name, description} — DataType is a closed "
                                       "census (string 25 / lookup 81 / int 26 / decimal 13), GroupName carries 26 "
                                       "groups (null on the six verdict/meta rows) and the Description arrives as "
                                       "HTML paragraphs (tags stripped here). The dictionary face the long-form "
                                       "decode's variable_id joins onto. Public domain — NHTSA's Terms of Use.")

    fh_vin = v.add_parser("us_nhtsa_vin_decode", parents=[g()],
                          help="One VIN's 154-variable identity/spec card (NHTSA vPIC decoder; keyless)",
                          description="The NHTSA vPIC decoder card for one VIN: 154 variables as strings "
                                      "(make/model/year, body class, fuel, plant, ADAS flags …), empties "
                                      "normalized to null; --extended fills three NCSA classification names "
                                      "(NCSABodyType / NCSAMake / NCSAModel). THE DECODE-NEVER-FAILS LAW: the "
                                      "upstream answers 200 for garbage too — the verdict rides error_text "
                                      "(a clean decode reads '0 - VIN decoded clean …') and is surfaced "
                                      "verbatim; decoded_clean tells the two apart. A null means NHTSA has no "
                                      "data on that variable, never that the vehicle lacks the feature (the "
                                      "upstream's own NOTE rides as note). Public domain — NHTSA's Terms of Use: "
                                      "'Information presented on this web site is considered public information "
                                      "and may be distributed or copied.'")
    fh_vin.add_argument("--vin", required=True, help="VIN, 11-17 characters, never I/O/Q (walled locally)")
    fh_vin.add_argument("--extended", action="store_true",
                        help="Ride the extended lane (DecodeVinValuesExtended — fills NCSABodyType / NCSAMake / NCSAModel)")

    fh_vinlong = v.add_parser("us_nhtsa_vin_decode_long", parents=[g()],
                          help="The long-form decode: one VIN as 141 variable rows (145 with --extended; keyless)",
                          description="The long-form decode (DecodeVin — the card face's decode expressed as rows): "
                                      "one row per variable, {variable, variable_id, value, value_id}. THE "
                                      "LONG-FORM LAW: 141 rows on the clean, the flagged and the garbage VIN "
                                      "alike, and every variable_id sits in the variable dictionary's id range "
                                      "(the rows join us_nhtsa_variables). THE SUGGESTED-VIN LAW: a garbage VIN "
                                      "carries the decoder's own correction in the Suggested VIN row. --extended "
                                      "rides DecodeVinExtended: 145 rows — the same 141 with identical values "
                                      "plus the four NCSA rows (THE THREE-FIELD LAW, row-wise). Public domain.")
    fh_vinlong.add_argument("--vin", required=True, help="VIN, 11-17 characters, never I/O/Q (walled locally)")
    fh_vinlong.add_argument("--extended", action="store_true",
                        help="Ride the extended long form (DecodeVinExtended — 145 rows, adds the four NCSA rows)")
    fh_wmi = v.add_parser("us_nhtsa_wmi_decode", parents=[g()],
                          help="One WMI's card — the VIN's first three characters (World Manufacturer Identifier; keyless)",
                          description="One World Manufacturer Identifier card (DecodeWMI/{wmi}): CommonName, Make, "
                                      "ManufacturerName, ParentCompanyName, VehicleType, URL and the "
                                      "created/updated/available dates — the 3-character prefix that anchors every "
                                      "VIN to its manufacturer. THE ZERO-IS-200 LAW: an unknown WMI answers "
                                      "found=False / card=None. Public domain — NHTSA's Terms of Use.")
    fh_wmi.add_argument("--wmi", required=True, help="WMI, exactly three characters, never I/O/Q (e.g. 1FT = Ford trucks)")

    fh_wmis = v.add_parser("us_nhtsa_wmis_for_manufacturer", parents=[g()],
                        help="Every WMI a manufacturer holds (contains-match: TOYOTA answers 34 WMIs; keyless)",
                        description="Every World Manufacturer Identifier a manufacturer's registration holds "
                                    "(GetWMIsForManufacturer/{name}): one row per WMI code with the country, the "
                                    "vehicle type and the dates — TOYOTA answers 34 rows (the registration id "
                                    "repeats, one row per WMI). THE CONTAINS-MATCH LAW applies. Public domain.")
    fh_wmis.add_argument("--name", required=True, help="Manufacturer name fragment (contains-match; e.g. Toyota)")

FLAT = {
    # 0.3.54 CA TC CCAR (dictionary head)
    "ca_ccar_aircraft": lambda a: {"adet_id": a.adet_id},
    "ca_ccar_search": lambda a: {"owner": a.owner, "mark": a.mark,
                                 "common_name": a.common_name, "model_name": a.model_name,
                                 "serial_number": a.serial_number, "limit": a.limit},
    # 0.3.103 E37 road-infrastructure axis
    "ca_drivebc_areas": lambda a: {},
    "ca_drivebc_events": lambda a: {"area": a.area, "status": a.status,
                                    "limit": a.limit, "offset": a.offset},
    "euasl_datasets": lambda a: {},  # upstream zero params (download catalog in one shot; 0.3.22)
    "fi_digitraffic_marine_locations": lambda a: {"limit": a.limit, "offset": a.offset},
    "fi_digitraffic_marine_vessels": lambda a: {"limit": a.limit, "offset": a.offset},
    "fi_digitraffic_rail_locations": lambda a: {"limit": a.limit, "offset": a.offset},
    "fi_digitraffic_road_weather": lambda a: {"limit": a.limit, "offset": a.offset},
    "fi_digitraffic_roadworks": lambda a: {"limit": a.limit, "offset": a.offset},
    "nl_ndw_emission_zones": lambda a: {"q": a.q, "county": a.county, "status": a.status,
                                        "zone_type": a.zone_type, "limit": a.limit, "offset": a.offset},
    "nl_ndw_fiets_gis": lambda a: {"q": a.q, "authority": a.authority,
                                   "location_type": a.location_type,
                                   "license_category": a.license_category, "limit": a.limit,
                                   "offset": a.offset},
    "nl_ndw_opendata_index": lambda a: {"limit": a.limit, "offset": a.offset},
    # esg 0.3.5 port-state emissions/supervision axis (thetis_mrv + paris_mou; upstream param names mirrored)
    "paris_mou_bans": lambda a: {},        # upstream zero params (bans list in one shot)
    "paris_mou_detentions": lambda a: {},  # upstream zero params (same-day snapshot in one shot)
    "paris_mou_inspections": lambda a: {"period_min": a.period_min,
                                        "period_max": a.period_max,
                                        "psc_inspection_regime": a.psc_inspection_regime,
                                        "page": a.page, "start": a.start, "limit": a.limit,
                                        "ism_company_name": a.ism_company_name,
                                        "ism_company_imo_number": a.ism_company_imo_number},
    "paris_mou_low_performance_companies": lambda a: {},  # upstream zero params (rolling-window list in one shot)
    "tfl_line_routes": lambda a: {"modes": a.modes},
    "tfl_road_status": lambda a: {},
    "tfl_stop_point_search": lambda a: {"query": a.query},
    "thetis_mrv_datasets": lambda a: {},  # upstream zero params (reporting-period × version ledger composed)
    "us_dot_catalog": lambda a: {"q": a.q, "limit": a.limit, "offset": a.offset},
    "us_dot_resource_rows": lambda a: {"id": a.id, "where": a.where, "limit": a.limit,
                                       "offset": a.offset, "order": a.order},
    # 0.3.51 US FMCSA carrier census (migrated from company 0.3.54)
    "us_fmcsa_carriers": lambda a: {"where": a.where, "limit": a.limit, "offset": a.offset,
                                    "order": a.order},
    # 0.3.118 E52: NHTSA vPIC four faces (slots: us_fmcsa_carriers < us_nhtsa_makes < us_nhtsa_manufacturer_details < us_nhtsa_models < us_nhtsa_vin_decode)
    "us_nhtsa_makes": lambda a: {"vehicle_type": a.vehicle_type},
    "us_nhtsa_makes_for_manufacturer": lambda a: {"name": a.name},
    "us_nhtsa_manufacturer_details": lambda a: {"name": a.name},
    "us_nhtsa_models": lambda a: {"make": a.make},
    "us_nhtsa_variable_values": lambda a: {"variable": a.variable},
    "us_nhtsa_variables": lambda a: {},
    "us_nhtsa_vin_decode": lambda a: {"vin": a.vin, "extended": a.extended},
    "us_nhtsa_vin_decode_long": lambda a: {"vin": a.vin, "extended": a.extended},
    "us_nhtsa_wmi_decode": lambda a: {"wmi": a.wmi},
    "us_nhtsa_wmis_for_manufacturer": lambda a: {"name": a.name},
}


# 0.3.10 jurisdiction chapter: face → jurisdiction (default = the issuing authority's jurisdiction; bodies
# covering global phenomena = GLOBAL; vocabulary = ISO-3166 alpha-2 + EU + GLOBAL) — merged into _JURISDICTION by the root cli.py
COUNTRY = {
    # 0.3.54 CA TC CCAR (dictionary head)
    "ca_ccar_aircraft": "CA",
    "ca_ccar_search": "CA",
    # 0.3.103 E37 road-infrastructure axis
    "ca_drivebc_areas": "CA",
    "ca_drivebc_events": "CA",
    "euasl_datasets": "EU",
    "fi_digitraffic_marine_locations": "FI",
    "fi_digitraffic_marine_vessels": "FI",
    "fi_digitraffic_rail_locations": "FI",
    "fi_digitraffic_road_weather": "FI",
    "fi_digitraffic_roadworks": "FI",
    "nl_ndw_emission_zones": "NL",
    "nl_ndw_fiets_gis": "NL",
    "nl_ndw_opendata_index": "NL",
    "paris_mou_bans": "GLOBAL",
    "paris_mou_detentions": "GLOBAL",
    "paris_mou_inspections": "GLOBAL",
    "paris_mou_low_performance_companies": "GLOBAL",
    "tfl_line_routes": "GB",
    "tfl_road_status": "GB",
    "tfl_stop_point_search": "GB",
    "thetis_mrv_datasets": "EU",
    "us_dot_catalog": "US",
    "us_dot_resource_rows": "US",
    "us_fmcsa_carriers": "US",
    "us_nhtsa_makes": "US",
    "us_nhtsa_makes_for_manufacturer": "US",
    "us_nhtsa_manufacturer_details": "US",
    "us_nhtsa_models": "US",
    "us_nhtsa_variable_values": "US",
    "us_nhtsa_variables": "US",
    "us_nhtsa_vin_decode": "US",
    "us_nhtsa_vin_decode_long": "US",
    "us_nhtsa_wmi_decode": "US",
    "us_nhtsa_wmis_for_manufacturer": "US",
}

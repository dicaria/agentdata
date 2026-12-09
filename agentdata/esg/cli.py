"""esg cli — domain command face registration (split per domain in 0.2.6, moved in from the root cli.py; purely flat since the 0.3.0 verb-layer removal).

register(v, g): registers flat commands on the domain subparser (g = the root _leaf_globals factory,
passed in as a parameter to avoid a cli ↔ domain-cli cycle); FLAT = the flat dispatch table, merged by the root cli for main to use.
"""
import argparse

def register(v, g):
    f1 = v.add_parser("climatetrace_owners", parents=[g()],
                      help="Emissions-owner candidates (Climate TRACE v7 owners)",
                      description="Climate TRACE emissions-owner candidates: name/limit/offset upstream-verbatim; zero hit = legal empty (upstream 404 JSON mapped); ordering is NOT stable across limits — fetch enough in one go")
    f1.add_argument("--name", required=True, help="Owner name to search (upstream param: name)")
    f1.add_argument("--limit", type=int, default=10, help="Rows (upstream param: limit; politeness cap 50 — upstream tested to 1000)")
    f1.add_argument("--offset", type=int, default=None, help="Skip rows (upstream param: offset; ordering unstable — prefer one large fetch)")

    f2 = v.add_parser("climatetrace_sources", parents=[g()],
                      help="Facility-level GHG sources by owner/filter (Climate TRACE v7)",
                      description="Climate TRACE owner/filter→facility/aggregate emission sources: owner_ids→ownerIds (comma-joined = union & dedup, tested; repeated param = upstream silently first-wins, do not use) XOR --owner-name sugar (resolves first candidate); year no local wall (out-of-window year → upstream null, 2021+ has data); gas verbatim — non-co2e gas switches row key to emissions_quantity (native unit); 0.2.9 audit additions: offset paging, sectors closed-set validated locally (invalid values silently return the WHOLE corpus upstream), subsectors passthrough (upstream 400 self-describes), location family gadm_id/city_id/country_group/continent passthrough (upstream 400 enforces one-at-a-time); owner_ids or at least one filter required (bare corpus scan walled politely)")
    f2.add_argument("--owner-ids", dest="owner_ids", default=None,
                    help="Owner id(s), upstream param ownerIds — E100000001492 or comma-joined for union")
    f2.add_argument("--owner-name", dest="owner_name", default=None,
                    help="Sugar — resolves first owners candidate (XOR with --owner-ids)")
    f2.add_argument("--year", type=int, default=None, help="Emissions year (upstream param: year; default=current year; data window 2021+)")
    f2.add_argument("--gas", default=None, help="Gas (upstream param: gas; default co2e_100yr = tCO2e)")
    f2.add_argument("--limit", type=int, default=50, help="Rows (upstream param: limit; politeness cap 500)")
    f2.add_argument("--offset", type=int, default=None,
                    help="Skip rows (upstream param: offset; real paging tested 2026-10-28 — ordering unstable across limits, prefer one big fetch)")
    f2.add_argument("--sectors", default=None,
                    help="Sector slug, closed set validated locally: agriculture/buildings/fluorinated-gases/forestry-and-land-use/fossil-fuel-operations/manufacturing/mineral-extraction/power/transportation/waste + special all_no_forest (invalid values silently return the whole corpus upstream)")
    f2.add_argument("--subsectors", default=None,
                    help="Subsector slug(s) passthrough (68 values, GET /v7/definitions/subsectors; invalid value → upstream 400 'invalid subsector provided', self-describing)")
    f2.add_argument("--gadm-id", dest="gadm_id", default=None, help="GADM region id (upstream param: gadmId)")
    f2.add_argument("--city-id", dest="city_id", default=None, help="Metro area id (upstream param: cityId)")
    f2.add_argument("--country-group", dest="country_group", default=None,
                    help="Country-group slug, upstream param countryGroup — e.g. eu/aosis/g20 (values from GET /v7/definitions/countrygroups)")
    f2.add_argument("--continent", default=None,
                    help="Continent name (upstream param: continent; tested Europe/Asia 2026-10-28 — RUS counts as Europe)")

    # —— 0.3.100 ESG trio (dictionary slot: climatetrace_* < copernicus_cdse_* < eiti_*) ——
    f_cdse = v.add_parser("copernicus_cdse_products", parents=[g()],
                          help="Sentinel product-catalogue search (Copernicus Data Space OData v1)",
                          description="Copernicus Data Space Ecosystem catalogue (keyless): collection rides "
                                      "the NAVIGATION property Collection/Name (bare CollectionName makes the "
                                      "upstream 400 self-report its enum — invalid collection VALUES 400 "
                                      "self-describing 'Invalid value: …', so pass-through verbatim, no local "
                                      "closed set); since/until bound ContentDate/Start; $orderby=PublicationDate "
                                      "desc pinned; rows carry S3Path (the DIRECT object path /eodata/…) + "
                                      "Checksum + Footprint; offset walks $skip (measured), next_page mirrors "
                                      "@odata.nextLink; licence free-full-open with source credit (Delegated "
                                      "Regulation (EU) 2023/2491 regime — terms page soft-404 SPA shell from "
                                      "this egress, known-declared with gap)")
    f_cdse.add_argument("--collection", default=None,
                        help="Collection name, navigation-property value verbatim (e.g. SENTINEL-1/SENTINEL-2/SENTINEL-3/SENTINEL-5P; invalid values 400 self-describing)")
    f_cdse.add_argument("--since", default=None,
                        help="ContentDate/Start lower bound, ISO datetime (e.g. 2026-12-07T00:00:00.000Z)")
    f_cdse.add_argument("--until", default=None,
                        help="ContentDate/Start upper bound, ISO datetime")
    f_cdse.add_argument("--limit", type=int, default=10,
                        help="Rows (upstream param: $top; politeness cap 100 — $top=100 measured 200, 183 KB)")
    f_cdse.add_argument("--offset", type=int, default=0,
                        help="Row offset (upstream param: $skip; measured working skip=10)")

    f3 = v.add_parser("eiti_companies", parents=[g()],
                      help="Extractives filing companies (EITI Datasette; name candidates)",
                      description="EITI extractives filing-company candidates: company_name__like is the upstream Datasette magic param verbatim (%/_ metachars yours to manage); --name sugar wraps %contains% (same slot, XOR); zero hit = legal empty")
    f3.add_argument("--company-name__like", dest="company_name__like", default=None,
                    help="Upstream param verbatim (SQL LIKE; %%/_ metachars passthrough)")
    f3.add_argument("--name", default=None, help="Company name — sugar for company_name__like=%%name%% (same slot, XOR with --company-name__like)")
    f3.add_argument("--size", type=int, default=10, help="Rows (upstream param: _size; politeness cap 1000 — upstream tested to 11000+)")

    f4 = v.add_parser("eiti_payments", parents=[g()],
                      help="Company→government payment lines (EITI; GFS-classified)",
                      description="EITI company→government payment lines: id channel (eiti_id_company__exact verbatim XOR --eiti-id sugar adding the eiti_id_company: prefix) + name channel (company_name__like verbatim XOR --name sugar); channels may combine; at least one required (bare scan walled locally)")
    f4.add_argument("--eiti-id-company__exact", dest="eiti_id_company__exact", default=None,
                    help="Upstream param verbatim — full value incl. eiti_id_company: prefix")
    f4.add_argument("--eiti-id", dest="eiti_id", default=None,
                    help="Sugar — bare UUID, prefix auto-added (same slot, XOR with --eiti-id-company__exact)")
    f4.add_argument("--company-name__like", dest="company_name__like", default=None,
                    help="Upstream param verbatim (SQL LIKE)")
    f4.add_argument("--name", default=None, help="Sugar — %%contains%% (same slot, XOR with --company-name__like)")
    f4.add_argument("--size", type=int, default=50, help="Rows (upstream param: _size; politeness cap 1000)")

    f5 = v.add_parser("epa_frs_facilities", parents=[g()],
                      help="EPA facility master lookup (FRS frs_facility_site)",
                      description="EPA FRS facility registry point query: seven filter columns upstream-verbatim (registry_id / primary_name / state_code / city_name + the 0.3.20 audit trio country_name / site_type_name / epa_region_code — ALL exact '=' match, combinable = AND; the upstream contains/~ operators silently return 0, fuzzy facility names go through ECHO; country_name unlocks the non-US facility slice, GERMANY=110 measured) + start/size paging (ROWS closed interval start:end, computed locally — an omitted/inverted ROWS segment makes the upstream dump the whole table); at least one filter required (bare 5.6M-row scan walled politely, batch pipeline serves that); each call = rows + count (total_matches)")
    f5.add_argument("--registry-id", dest="registry_id", default=None,
                    help="FRS Registry ID — authoritative facility key (ECHO/TRI/GHGRP join anchor)")
    f5.add_argument("--primary-name", dest="primary_name", default=None,
                    help="Facility primary name — EXACT match incl. spaces (contains/~ operators return 0 upstream)")
    f5.add_argument("--state-code", dest="state_code", default=None,
                    help="State code, 2-letter (lowercase input uppercased locally, e.g. DE)")
    f5.add_argument("--city-name", dest="city_name", default=None, help="City name (exact)")
    f5.add_argument("--country-name", dest="country_name", default=None,
                    help="Country name (exact uppercase form, lowercase input uppercased locally — GERMANY=110 / "
                         "UNITED STATES=3,129,491 measured; the non-US facility slice)")
    f5.add_argument("--site-type-name", dest="site_type_name", default=None,
                    help="Site type (exact uppercase, e.g. STATIONARY — 4,725,914 of 5,602,878 measured)")
    f5.add_argument("--epa-region-code", dest="epa_region_code", default=None,
                    help="EPA region (zero-padded two-digit string form '03'; region 10 = 214,197 measured)")
    f5.add_argument("--start", type=int, default=0, help="Paging offset (upstream ROWS start, closed interval)")
    f5.add_argument("--size", type=int, default=50, help="Rows (politeness cap 500)")

    f7 = v.add_parser("eutl_datasets", parents=[g()],
                      help="EU carbon registry bulk-download catalog (EUTL)",
                      description="EUTL official bulk-download catalog (keyless): one call returns all datasets — Azure daily extracts (accounts/operators/holdings csv.gz) + climate.ec.europa.eu yearly files (compliance/verified emissions 2021-2025); zero params upstream; file downloads themselves go through the batch pipeline, this face gives coordinates")
    # Upstream takes zero params: no flags (the catalog ships in one shot; clients filter rows themselves)

    # —— 0.3.100 E36 environmental trio (dictionary slots: eutl_* < gb_environment_agency_* < met_no_* <
    #    mx_sgm_*; registration order == FLAT order) ——
    # NAMING (command-naming.md §一/§二/§三.1; upstream evidence probed 2026-12-09, tmp/probe-esg-0399/):
    # the booklet-765 labels were research-phase nicknames. 'uk_env_agency' became gb_environment_agency:
    # uk is not ISO 3166-1 alpha-2 and §三.1 forbids new uk_* primary names; environment_agency is the
    # upstream's own meta.publisher "Environment Agency" verbatim ('env' was OUR abbreviation).
    # 'met_no_weather' became met_no + weatherapi: the /weatherapi/ path family kept whole (§二.1) and
    # upstream's own service name "WeatherAPI" ('weather' alone is not an upstream token).
    # copernicus_cdse is unchanged.
    f_ea = v.add_parser("gb_environment_agency_stations", parents=[g()],
                        help="England monitoring-station register search (Environment Agency flood-monitoring /id/stations)",
                        description="Environment Agency (England) river/sea monitoring-station register (JSON-LD, "
                                    "keyless): 5,559 stations live 2026-12-09; stationReference (e.g. 1029TH) "
                                    "+ RLOIid are the hard keys, measures[] rides every row (parameter + "
                                    "unitName — the readings vocabulary). search= is the text-search channel "
                                    "(Bourton -> 3); catchmentName/riverName/town are EXACT string matches "
                                    "(riverName verbatim — most values carry the 'River ' prefix, 'River Dikler'; 'Twin' does not). THE JOIN-BUDGET "
                                    "LAW (measured 2026-12-09): upstream _limit/_offset count station×measure "
                                    "JOIN ROWS, not stations (_limit=100 -> 73 of 5,559; _limit=20 -> 10 of the "
                                    "36 Cotswolds stations) — so --limit/--offset are LOCAL slices over one "
                                    "fetch per filter set that sends neither (4.74 MB / ~3 s for the whole "
                                    "register, cached 7d) and total is the exact number of matching stations. "
                                    "THE READINGS WALL (measured 2026-12-08): /data/readings answers bare "
                                    "latest/parameter filters but every station/measure URI filter is dead "
                                    "(bare notation 500, full URI 200-empty, csv mirror 0 B, _since 500) — no "
                                    "readings face (false-negative trap), the corpus rides the batch pipeline. "
                                    "meta.licence self-declares OGL v3; robots Disallow: /data/ does NOT catch "
                                    "/flood-monitoring/ (RFC 9309 prefix matching).")
    f_ea.add_argument("--search", default=None,
                      help="Text search over stations (upstream param: search; e.g. Bourton -> 3)")
    f_ea.add_argument("--catchment-name", dest="catchment_name", default=None,
                      help="Catchment name, EXACT (upstream param: catchmentName; e.g. Cotswolds -> 36)")
    f_ea.add_argument("--river-name", dest="river_name", default=None,
                      help="River name, EXACT verbatim (upstream param: riverName; most values carry the 'River ' prefix, e.g. 'River Dikler' — 'Twin' does not)")
    f_ea.add_argument("--town", default=None,
                      help="Town, EXACT (upstream param: town)")
    f_ea.add_argument("--limit", type=int, default=20,
                      help="Stations per slice, LOCAL (upstream _limit counts station×measure join rows, not stations — never sent; cap 500 = envelope size)")
    f_ea.add_argument("--offset", type=int, default=0,
                      help="Skip N matching stations, LOCAL slice (never sent — every slice rides the one cached fetch of the filter set)")

    f_mlf = v.add_parser("met_no_weatherapi_locationforecast", parents=[g()],
                         help="Global point forecast (MET Norway locationforecast 2.0/compact)",
                         description="MET Norway point forecast (keyless, identifiable UA — the SDK default "
                                     "satisfies their terms; DO NOT send a browser UA): GeoJSON with the units "
                                     "dict self-carried in properties.meta.units and ~90 hourly timeseries "
                                     "steps (instant details + next_1/6_hours summaries); lat/lon rounded to "
                                     "4 decimals locally (the upstream grid rule). nowcast is NOT here — its "
                                     "data path serves its documentation page byte-identical (200 text/html, "
                                     "any point any Accept, the doc-page shadow; 3.0 unsupported), measured "
                                     "2026-12-08. Their usage terms require caching: TTL 1h.")
    f_mlf.add_argument("--lat", required=True,
                       help="Latitude, decimal degrees (-90..90; rounded to 4 decimals — the upstream grid rule)")
    f_mlf.add_argument("--lon", required=True,
                       help="Longitude, decimal degrees (-179.9999..179.9999; rounded to 4 decimals)")

    f_msr = v.add_parser("met_no_weatherapi_sunrise", parents=[g()],
                         help="Per-date sun times for a point (MET Norway sunrise 3.0/sun)",
                         description="MET Norway sunrise/sunset/solarnoon/solarmidnight + azimuths (keyless, "
                                     "identifiable UA): 3.0 speaks JSON only under Accept: application/json "
                                     "(declared op-level; sunrise 2.0 is end-of-lifed with the honest 404 "
                                     "self-report); offset optional — the API answered 200 without it; "
                                     "licenseURL self-carries api.met.no/license_data.html (NLOD 2.0 + "
                                     "CC BY 4.0, credit MET Norway). TTL 24h (per-date, immutable).")
    f_msr.add_argument("--lat", required=True,
                       help="Latitude, decimal degrees (-90..90; rounded to 4 decimals)")
    f_msr.add_argument("--lon", required=True,
                       help="Longitude, decimal degrees (-179.9999..179.9999; rounded to 4 decimals)")
    f_msr.add_argument("--date", required=True,
                       help="Date, YYYY-MM-DD (upstream param: date)")
    f_msr.add_argument("--offset", default=None,
                       help="UTC offset for the returned times, +HH:MM/-HH:MM (upstream param: offset; optional)")

    # —— 0.3.55 MX SGM mining cadastre (dictionary slot: eutl < mx_sgm < uk_fhrs; registration order == FLAT order) ——
    f_sgm = v.add_parser("mx_sgm_concesiones", parents=[g()],
                         help="Mexican mining-concession cadastre (SGM CartoMinMex ArcGIS layer 49, keyless)",
                         description="Concesiones mineras: 19,840 concession polygons live 2026-11-12 "
                                     "(6,117 distinct holders, 8.70M ha, titles granted 1890s→2026, "
                                     "month-fresh). titulo is the EXACT concession number (214536); "
                                     "titular/estado/municipio are case-insensitive contains over the "
                                     "holder company (ctithomolo — MINERA SAUCITO → 472 concessions), "
                                     "the state (official long forms ride the column, e.g. 'Coahuila "
                                     "de Zaragoza') and the municipality; at least one filter required "
                                     "(a bare cadastre scan is a batch concern — the epa_frs wall). "
                                     "superfic_2 = hectares; inicio_de_ is epoch-ms on the 1899-12-30 "
                                     "Excel base (negative values = pre-1900) with the derived "
                                     "inicio_fecha beside it; --geometry returns the SHAPE polygon "
                                     "(off by default — heavy). total comes from a returnCountOnly "
                                     "call on the same where; exceeded_transfer_limit in the result "
                                     "says whether more rows follow (walk offset; maxRecordCount "
                                     "2000 = the page ceiling). MX has no public RFC register key — "
                                     "the holder join is by NAME (the CL/CO LatAm cadastre family)")
    f_sgm.add_argument("--titular", default=None,
                       help="Holder company, case-insensitive contains (where column: ctithomolo; e.g. MINERA SAUCITO → 472)")
    f_sgm.add_argument("--estado", default=None,
                       help="State, contains (where column: estado; official long forms ride the column)")
    f_sgm.add_argument("--municipio", default=None, help="Municipality, contains (where column: municipio)")
    f_sgm.add_argument("--titulo", default=None, help="Concession number, EXACT (where column: titulo; e.g. 214536)")
    f_sgm.add_argument("--limit", type=int, default=50,
                       help="Rows (upstream params: resultRecordCount; 1-2000 = the service maxRecordCount)")
    f_sgm.add_argument("--offset", type=int, default=0,
                       help="Row offset (upstream param: resultOffset; orderByFields=fid pins the walk)")
    f_sgm.add_argument("--geometry", action="store_true",
                       help="Return the concession polygon (upstream param: returnGeometry; off by default — heavy)")

    # —— 0.3.53 UK FHRS food-hygiene live search (dictionary slot: thetis_mrv_* < uk_fhrs — tail; registration order == FLAT order) ——
    f13 = v.add_parser("uk_fhrs_establishments", parents=[g()],
                       help="UK food-hygiene establishment search (FSA FHRS/FHIS; keyless x-api-version 2)",
                       description="~615,098 rated establishments live 2026-11-10 — England/Wales/NI "
                                   "0-5 ratings plus the Scottish Pass/FHIS scheme, daily refresh. "
                                   "FHRSID is the hard key; the company join is BusinessName+PostCode "
                                   "(weak — no CH number rides the register). Rows carry 26 fields: "
                                   "address+PostCode, geocode, the three sub-scores, "
                                   "RatingValue/Key/Date, RightToReply, SchemeType. Wall (measured "
                                   "live): the postcode= query param answers 403 on this endpoint — "
                                   "postcode is NOT a query parameter here (the PostCode field rides "
                                   "every row, filter locally). Rides the fast ElasticSearch endpoint, "
                                   "not the slow legacy basic pager.")
    f13.add_argument("--name", default=None,
                     help="Business-name substring (upstream param: name; e.g. pret → 806 hits)")
    f13.add_argument("--address", default=None,
                     help="Address substring (upstream param: address; e.g. Oxford → 2,935)")
    f13.add_argument("--rating-key", dest="rating_key", default=None,
                     help="Rating key (upstream param: ratingKey; the scheme's own vocabulary, e.g. fhrs_5_en-gb, fhis_pass_en-gb)")
    f13.add_argument("--local-authority-id", dest="local_authority_id", default=None,
                     help="FSA numeric authority id (upstream param: localAuthorityId; e.g. 131)")
    f13.add_argument("--page", type=int, default=1,
                     help="Page, 1-based (upstream param: pageNumber — the plain 'page' name is "
                          "silently ignored upstream, census 2026-12-07; totalPages echoes for arithmetic)")
    f13.add_argument("--pagesize", type=int, default=20,
                     help="Rows per page (upstream param: pagesize; 1-200 politeness cap — upstream tolerates 1000, default 20)")

FLAT = {
    # esg 0.2.0 flat panel (upstream params under original names + our defaults; the lambda only ferries names across namespaces)
    "climatetrace_owners": lambda a: {"name": a.name, "limit": a.limit, "offset": a.offset},
    "climatetrace_sources": lambda a: {"owner_ids": a.owner_ids, "owner_name": a.owner_name,
                                       "year": a.year, "gas": a.gas, "limit": a.limit,
                                       "offset": a.offset, "sectors": a.sectors,
                                       "subsectors": a.subsectors, "gadm_id": a.gadm_id,
                                       "city_id": a.city_id, "country_group": a.country_group,
                                       "continent": a.continent},
    # 0.3.100 E36 environmental trio (dictionary slots: climatetrace_* < copernicus_cdse_* < eiti_*;
    # eutl_datasets < gb_environment_agency_* < met_no_* < mx_sgm_*)
    "copernicus_cdse_products": lambda a: {"collection": a.collection, "since": a.since,
                                           "until": a.until, "limit": a.limit, "offset": a.offset},
    "eiti_companies": lambda a: {"company_name__like": a.company_name__like,
                                 "name": a.name, "size": a.size},
    "eiti_payments": lambda a: {"eiti_id_company__exact": a.eiti_id_company__exact,
                                "eiti_id": a.eiti_id, "company_name__like": a.company_name__like,
                                "name": a.name, "size": a.size},
    "epa_frs_facilities": lambda a: {"registry_id": a.registry_id,
                                     "primary_name": a.primary_name,
                                     "state_code": a.state_code, "city_name": a.city_name,
                                     "country_name": a.country_name, "site_type_name": a.site_type_name,
                                     "epa_region_code": a.epa_region_code,
                                     "start": a.start, "size": a.size},
    "eutl_datasets": lambda a: {},  # upstream zero params (catalog in one shot)
    "gb_environment_agency_stations": lambda a: {"search": a.search, "catchment_name": a.catchment_name,
                                                 "river_name": a.river_name, "town": a.town,
                                                 "limit": a.limit, "offset": a.offset},
    "met_no_weatherapi_locationforecast": lambda a: {"lat": a.lat, "lon": a.lon},
    "met_no_weatherapi_sunrise": lambda a: {"lat": a.lat, "lon": a.lon, "date": a.date,
                                            "offset": a.offset},
    # 0.3.55 MX SGM mining cadastre (dictionary slot: eutl < mx_sgm < uk_fhrs)
    "mx_sgm_concesiones": lambda a: {"titular": a.titular, "estado": a.estado,
                                     "municipio": a.municipio, "titulo": a.titulo,
                                     "limit": a.limit, "offset": a.offset,
                                     "geometry": a.geometry},
    # 0.3.53 UK FHRS food-hygiene live search (tail slot after the 0.3.54 transportation migration)
    "uk_fhrs_establishments": lambda a: {"name": a.name, "address": a.address,
                                         "rating_key": a.rating_key,
                                         "local_authority_id": a.local_authority_id,
                                         "page": a.page, "pagesize": a.pagesize},
}


# 0.3.10 jurisdiction chapter: face → jurisdiction (default = the issuing authority's jurisdiction; bodies
# covering global phenomena = GLOBAL; vocabulary = ISO-3166 alpha-2 + EU + GLOBAL) — merged into _JURISDICTION by the root cli.py; success envelopes carry the jurisdiction chapter
COUNTRY = {
    "climatetrace_owners": "GLOBAL",
    "climatetrace_sources": "GLOBAL",
    # 0.3.100 E36 environmental trio — jurisdiction notes:
    # cdse = global EO products (an EU programme; the GLOBAL-phenomena rule);
    # met_no = the issuing authority is Norwegian but the forecasts/sun times cover the globe -> GLOBAL;
    # EA = the England monitoring register -> GB (ISO 3166-1 alpha-2; England has no code of its own —
    # the ca_osc Ontario precedent stamps the state).
    "copernicus_cdse_products": "GLOBAL",
    "eiti_companies": "GLOBAL",
    "eiti_payments": "GLOBAL",
    "epa_frs_facilities": "US",
    "eutl_datasets": "EU",
    "gb_environment_agency_stations": "GB",
    "met_no_weatherapi_locationforecast": "GLOBAL",
    "met_no_weatherapi_sunrise": "GLOBAL",
    # 0.3.55 MX SGM mining cadastre (dictionary slot: eutl < mx_sgm < uk_fhrs)
    "mx_sgm_concesiones": "MX",
    # 0.3.53 UK FHRS food-hygiene live search (tail slot after the 0.3.54 transportation migration)
    "uk_fhrs_establishments": "GB",
}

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

    # —— 0.3.105 E39 booklet-783 esg fill (dictionary slots: copernicus_cdse_* < de_dwd_* < eiti_*;
    #    gb_environment_agency_* < gbif_* < met_no_*; us_nws_* tail; registration order == FLAT order;
    #    tmp/probe-esg-03105/ 2026-12-10) ——
    f_dwd_i = v.add_parser("de_dwd_opendata_index", parents=[g()],
                           help="DWD Open Data Server directory listing (opendata.dwd.de; keyless)",
                           description="One directory of the German Meteorological Service's open-data tree, "
                                       "parsed from the nginx autoindex: rows = {name, href, is_dir, size_bytes, "
                                       "modified} in upstream order. Omit --path for the root (README.txt + "
                                       "climate_environment/ and weather/ with its 14 report families); walk down "
                                       "with slash-separated segments (e.g. climate_environment/CDC/"
                                       "observations_germany/climate/daily). The walker lists ONE directory per "
                                       "call ('..' is refused) and gives coordinates — the file bodies (zipped "
                                       "station histories, BUFR/NetCDF model output) ride the batch pipeline. "
                                       "Licence CC BY 4.0 + EU HVD (the server's own README.txt: 'Access is "
                                       "granted without registration'; source acknowledgement required).")
    f_dwd_i.add_argument("--path", default=None,
                         help="Slash-separated relative directory path (letters, digits, '_', '.', '-'; no '..'); omit = tree root")
    f_dwd_i.add_argument("--limit", type=int, default=50, help="Entries (local slice 1-500, default 50)")
    f_dwd_i.add_argument("--offset", type=int, default=0, help="Local slice offset (>=0)")

    f_dwd_r = v.add_parser("de_dwd_regional_averages", parents=[g()],
                           help="DWD federal-state regional climate averages (CDC; 1881 to the last complete year)",
                           description="The Climate Data Center's regional averages for the 16 federal states "
                                       "(plus Berlin/Brandenburg and two state combinations) and Germany as one "
                                       "long series per file: rows = {year, period, <17 state columns>, "
                                       "Deutschland}. resolution monthly (period 1-12), seasonal (winter|spring|"
                                       "summer|autumn) or annual; variable air_temperature_mean (°C, monthly from "
                                       "1881), precipitation (mm) or sunshine_duration (hours, from 1951). Values "
                                       "are floats, the upstream -999 sentinel becomes null. Licence CC BY 4.0 "
                                       "(EU high-value dataset) — cite the DWD Climate Data Center.")
    f_dwd_r.add_argument("--resolution", default="monthly", choices=["monthly", "seasonal", "annual"],
                         help="Time resolution (default monthly)")
    f_dwd_r.add_argument("--variable", default="air_temperature_mean",
                         choices=["air_temperature_mean", "precipitation", "sunshine_duration"],
                         help="Climate variable (default air_temperature_mean)")
    f_dwd_r.add_argument("--period", default=None,
                         help="monthly: 1-12 (calendar month); seasonal: winter|spring|summer|autumn; annual: none")
    f_dwd_r.add_argument("--limit", type=int, default=200, help="Rows (local slice 1-500, default 200 — a monthly file is ~145 rows)")
    f_dwd_r.add_argument("--offset", type=int, default=0, help="Local slice offset (>=0)")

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

    # —— 0.3.104 E38 energy depth: NESO Carbon Intensity API (dictionary slot: eutl_* < gb_carbon_intensity_* <
    #    gb_environment_agency_*; registration order == FLAT order; tmp/probe-energy-03104/ 2026-12-09/10) ——
    # NAMING (command-naming.md §三.1/§三.2): the booklet-769 label uk_carbon_intensity -> gb_carbon_intensity
    # (uk is not ISO 3166-1 alpha-2); carbon_intensity = the upstream's own service name (carbonintensity.org.uk).
    _CI_WINDOW = ("Window param (ISO8601 UTC half-hour mark, e.g. 2026-12-08T00:00Z): give BOTH --from and --to or neither "
                  "(the current half-hour). THE PER-CHANNEL-WINDOW-CEILING LAW (measured 2026-12-10): /intensity takes "
                  "30-day spans (a 31-day span 400s 'greater than 31 days'), /generation answered 32-day spans; the answer "
                  "opens with the half-hour containing --from, --to is exclusive, the forecast horizon is ~48h")
    f_cig = v.add_parser("gb_carbon_intensity_generation", parents=[g()],
                         help="GB generation mix by fuel, half-hourly (NESO Carbon Intensity API; keyless)",
                         description="National generation mix per half-hour — the current half-hour without a window, "
                                     "or a from/to window (32-day spans measured OK). rows = {from, to, generationmix: [{fuel, "
                                     "perc} x 9]} — the nine fuels: biomass, coal, gas, imports, nuclear, other, "
                                     "hydro, solar, wind (percentages sum to ~100). /generation/date/{date} is NOT "
                                     "a deployed route (400 Missing Authentication Token = no such route, not an "
                                     "auth wall). Licence CC BY 4.0.")
    f_cig.add_argument("--from", dest="from_", default=None, help=_CI_WINDOW)
    f_cig.add_argument("--to", default=None, help="Window end (ISO8601 UTC half-hour mark, exclusive) — both or neither")
    f_cig.add_argument("--limit", type=int, default=50, help="Rows (local slice 1-500, default 50)")
    f_cig.add_argument("--offset", type=int, default=0, help="Local slice offset (>=0)")

    f_ci = v.add_parser("gb_carbon_intensity_intensity", parents=[g()],
                        help="GB grid carbon intensity, half-hourly (NESO Carbon Intensity API; keyless)",
                        description="National Energy System Operator's national carbon intensity in gCO2/kWh: the "
                                    "current half-hour without a window, or a from/to window (30-day spans answer — "
                                    "measured 2026-12-10; the docs' 48 hours is not enforced). rows = {from, to, "
                                    "intensity: {forecast, actual, index}} — actual is null until the half-hour "
                                    "settles; index = very low / low / moderate / high / very high. Self-reporting "
                                    "errors (a malformed date, a reversed window) pass through verbatim. Licence "
                                    "CC BY 4.0 (attribution: National Energy System Operator).")
    f_ci.add_argument("--from", dest="from_", default=None, help=_CI_WINDOW)
    f_ci.add_argument("--to", default=None, help="Window end (ISO8601 UTC half-hour mark, exclusive) — both or neither")
    f_ci.add_argument("--limit", type=int, default=50, help="Rows (local slice 1-500, default 50; a 31-day window is ~1,489 rows)")
    f_ci.add_argument("--offset", type=int, default=0, help="Local slice offset (>=0)")

    f_cir = v.add_parser("gb_carbon_intensity_regional_intensity", parents=[g()],
                         help="GB regional carbon intensity by DNO area (NESO Carbon Intensity API; keyless)",
                         description="Regional half-hourly carbon intensity over a from/to window (BOTH required — "
                                     "the regional channel deploys no current door; 13-day spans answer, a 14-day span 400s). rows = {from, to, "
                                     "regions: [18]} — 14 DNO regions (North Scotland .. South East England) + the "
                                     "England / Scotland / Wales aggregates + GB, each {regionid, dnoregion, "
                                     "shortname, intensity: {forecast, index}, generationmix[]}; THE REGIONAL-SHAPE "
                                     "LAW: this channel carries NO actual value. A zero forecast is real data "
                                     "(Scotland runs on wind-only generation overnight). `regions` in the result is the 18-row "
                                     "reference list. A regional row is ~7 KB. Licence CC BY 4.0.")
    f_cir.add_argument("--from", dest="from_", required=True, help="Window start (ISO8601 UTC half-hour mark, e.g. 2026-12-08T00:00Z; required — no current door)")
    f_cir.add_argument("--to", required=True, help="Window end (ISO8601 UTC half-hour mark, exclusive; required; 13-day spans answer, a 14-day span 400s)")
    f_cir.add_argument("--limit", type=int, default=50, help="Rows (local slice 1-500, default 50; a day is 48 rows)")
    f_cir.add_argument("--offset", type=int, default=0, help="Local slice offset (>=0)")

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

    # —— 0.3.105 E39 GBIF (slot: gb_environment_agency_* < gbif_* < met_no_*; jurisdiction GLOBAL) ——
    f_gb_d = v.add_parser("gbif_dataset_search", parents=[g()],
                          help="GBIF dataset search (the occurrence data providers; in-band licence per row)",
                          description="The datasets behind GBIF occurrence records (125,951 live 2026-12-10): "
                                      "rows = {key, title, license (in-band URL), recordCount, "
                                      "publishingOrganizationTitle, publishingCountry, doi, type}. Licence mix "
                                      "measured: CC0 66,549 / CC BY 4.0 49,873 / CC BY-NC 4.0 9,475 / "
                                      "unspecified 54 — every row carries its own. --license takes the "
                                      "upstream enum (self-reported on a wrong value: 400 'Cannot parse … "
                                      "into a known License'). Paging rides upstream (page cap 300; "
                                      "offset + limit <= 100001).")
    f_gb_d.add_argument("--q", default=None, help="Free text over title / description / keywords")
    f_gb_d.add_argument("--license", action="append", default=None, metavar="ENUM",
                        help="Licence enum, repeatable (upstream param license: CC0_1_0, CC_BY_4_0, CC_BY_NC_4_0 …)")
    f_gb_d.add_argument("--dataset-type", dest="dataset_type", default=None,
                        help="Dataset type (upstream param type: OCCURRENCE, CHECKLIST, METADATA, SAMPLING_EVENT, MATERIAL_ENTITY)")
    f_gb_d.add_argument("--publishing-country", dest="publishing_country", action="append", default=None, metavar="CC",
                        help="Publishing country, ISO alpha-2, repeatable (upstream param publishingCountry)")
    f_gb_d.add_argument("--limit", type=int, default=50, help="Rows (upstream paging; page cap 300, default 50)")
    f_gb_d.add_argument("--offset", type=int, default=0, help="Row offset (upstream paging; offset + limit <= 100001)")

    f_gb_o = v.add_parser("gbif_occurrence_search", parents=[g()],
                          help="GBIF occurrence records (open licences only by default; licence split reported)",
                          description="Occurrence records — rows carry 60+ keys verbatim (gbifID, "
                                      "scientificName, basisOfRecord, country, eventDate, coordinates, "
                                      "datasetKey, datasetName and the in-band license URL). THE IN-BAND "
                                      "LICENCE LAW: the corpus is mixed — measured on Quercus robur "
                                      "2026-12-10, 1,743,637 records = CC BY 4.0 864,762 + CC0 452,629 + "
                                      "CC BY-NC 4.0 426,246 (24% non-commercial) — so this face returns ONLY "
                                      "open licences (CC0 + CC BY 4.0) unless --include-non-commercial is "
                                      "given or --license names values; every defaulted call reports the "
                                      "licence split of the unrestricted query (one tiny facet call) and "
                                      "excluded_non_commercial. At least one selector is required "
                                      "(--taxon-key, --scientific-name, --dataset-key or --geometry). THE "
                                      "PAGE-CAP LAW: the upstream clamps limit at 300 silently — the wall is "
                                      "300; offset + limit must be <= 100001 (deeper walks = batch pipeline). "
                                      "Take taxon keys from gbif_species_search rows (a name's backbone key, "
                                      "never a guessed number).")
    f_gb_o.add_argument("--taxon-key", dest="taxon_key", default=None, help="GBIF taxonKey (from gbif_species_search rows, e.g. 2878688 = Quercus robur)")
    f_gb_o.add_argument("--scientific-name", dest="scientific_name", default=None, help="Scientific name (upstream param scientificName, e.g. 'Puma concolor')")
    f_gb_o.add_argument("--country", action="append", default=None, metavar="CC",
                        help="ISO 3166-1 alpha-2 country code, repeatable (upstream param country; ZZ = the upstream's unknown-country bucket)")
    f_gb_o.add_argument("--year", default=None, help="A year or a range in the upstream syntax (2020, 2000,2024, 2020, or ,2000)")
    f_gb_o.add_argument("--month", type=int, default=None, help="Month 1-12")
    f_gb_o.add_argument("--basis-of-record", dest="basis_of_record", action="append", default=None, metavar="ENUM",
                        help="Record basis, repeatable, upstream enum (HUMAN_OBSERVATION, PRESERVED_SPECIMEN, LIVING_SPECIMEN, MATERIAL_CITATION, OBSERVATION, … — self-reported on a wrong value)")
    f_gb_o.add_argument("--dataset-key", dest="dataset_key", default=None, help="Restrict to one dataset (its key from gbif_dataset_search rows)")
    f_gb_o.add_argument("--geometry", default=None, help="WKT geometry (upstream param geometry, e.g. POLYGON((…)) or a bounding box) — verbatim")
    f_gb_o.add_argument("--license", action="append", default=None, metavar="ENUM",
                        help="Licence enum filter, repeatable — overrides the open-licence default (CC0_1_0, CC_BY_4_0, CC_BY_NC_4_0 …)")
    f_gb_o.add_argument("--include-non-commercial", dest="include_non_commercial", action="store_true",
                        help="Drop the open-licence default and return non-commercial records too (CC BY-NC 4.0: check your own reuse basis)")
    f_gb_o.add_argument("--limit", type=int, default=50, help="Rows (upstream paging; page cap 300 — clamped silently above, default 50)")
    f_gb_o.add_argument("--offset", type=int, default=0, help="Row offset (upstream paging; offset + limit <= 100001)")

    f_gb_s = v.add_parser("gbif_species_search", parents=[g()],
                          help="GBIF name search (the Backbone Taxonomy by default)",
                          description="Name search over GBIF checklists — the GBIF Backbone Taxonomy by default "
                                      "(the de-duplicated reference taxonomy, CC BY 4.0: quercus -> 10,230 "
                                      "backbone names against 53,200 across every checklist). rows = name usages "
                                      "verbatim (key = the taxonKey for gbif_occurrence_search, scientificName, "
                                      "rank, kingdom … phylum … family, status, nubKey). --q is a contains match; "
                                      "rank / status are upstream enums (self-reported on a wrong value: 400 "
                                      "'Cannot parse … into a known Rank'). --dataset-key all searches every "
                                      "checklist (licences vary per source dataset).")
    f_gb_s.add_argument("--q", default=None, help="Name fragment, contains match (e.g. quercus); omit to page the whole checklist")
    f_gb_s.add_argument("--rank", default=None, help="Rank enum (upstream param rank: SPECIES, GENUS, FAMILY, …)")
    f_gb_s.add_argument("--status", default=None, help="Taxonomic status (upstream param status: ACCEPTED, SYNONYM, DOUBTFUL, …)")
    f_gb_s.add_argument("--higher-taxon-key", dest="higher_taxon_key", default=None, help="Restrict to a higher taxon's subtree (upstream param higherTaxonKey)")
    f_gb_s.add_argument("--dataset-key", dest="dataset_key", default="d7dddbf4-2cf0-4f39-9b2a-bb099caae36c",
                        help="Checklist dataset key (default: the GBIF Backbone Taxonomy; 'all' = every checklist)")
    f_gb_s.add_argument("--limit", type=int, default=50, help="Rows (upstream paging; envelope cap 300, default 50)")
    f_gb_s.add_argument("--offset", type=int, default=0, help="Row offset (upstream paging; offset + limit <= 100001)")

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

    # —— 0.3.118 E52: the NCEI daily-summaries face (dictionary slot: uk_fhrs_* < us_ncei_* < us_nws_*; registration order == FLAT order) ——
    f_ncei = v.add_parser("us_ncei_daily_summaries", parents=[g()],
                          help="NOAA NCEI GHCN daily-summaries rows by station and date window (keyless)",
                          description="NOAA NCEI daily-summaries (GHCN-D) rows — one row per station-day "
                                      "with the requested elements as strings (TMAX / TMIN / PRCP …). "
                                      "THE UNITS LAW: --units takes standard | metric; WITHOUT it the "
                                      "answer carries the raw GHCN tenths strings ('  178'). THE "
                                      "SILENT-DATATYPE-DROP LAW: an unknown element is dropped silently "
                                      "— the answer's own columns are echoed. THE 200-EMPTY LAW: an "
                                      "unknown station answers an empty array — a legitimate answer "
                                      "(there is no station-lookup face). The whole window arrives in one "
                                      "body; --limit/--offset are local slices over it. No licence key: no "
                                      "statement for the data service was found on the publisher's pages")
    f_ncei.add_argument("--stations", required=True, help="GHCN station id(s), comma-joined (e.g. USW00023174)")
    f_ncei.add_argument("--start-date", dest="start_date", required=True, help="Window start, YYYY-MM-DD (calendar)")
    f_ncei.add_argument("--end-date", dest="end_date", required=True, help="Window end, YYYY-MM-DD")
    f_ncei.add_argument("--data-types", dest="data_types", default=None,
                        help="Elements, comma-joined (e.g. TMAX,TMIN,PRCP); omit for every element the station carries")
    f_ncei.add_argument("--units", default=None, choices=["standard", "metric"],
                        help="standard = Fahrenheit/inches, metric = Celsius/millimetres; omit for the raw GHCN tenths")
    f_ncei.add_argument("--limit", type=int, default=200, help="Rows to return (local slice, default 200, cap 500)")
    f_ncei.add_argument("--offset", type=int, default=0, help="Row offset (local slice)")

    # —— 0.3.105 E39 US NWS (tail; jurisdiction US) — THE FIRST FACE UNDER THE HUMAN-USE-API EXCEPTION LAW
    #    (the user's booklet-770 ruling): api.weather.gov robots.txt is `User-agent: *` / `Disallow: /`;
    #    the three-piece trail — robots verbatim + the documented REST contract (OpenAPI 3.1 at
    #    api.weather.gov/openapi.json; weather.gov/documentation/services-web-api) + the public-domain
    #    licence (weather.gov/disclaimer) — rides the module docstring and the registry row. ——

    f_nws_c = v.add_parser("us_nws_alert_counts", parents=[g()],
                           help="US NWS active-alert counts by land/marine, region and state (api.weather.gov)",
                           description="The count summary of the active watch/warning/advisory feed (21 KB): "
                                       "total, land / marine split, the marine regions (AL/AT/GL/GM/PA/PI) and the "
                                       "per-state and marine-area counts; zero upstream parameters. Public domain "
                                       "(NOAA/NWS). Shipped under the human-use-API exception law — see "
                                       "us_nws_alerts.")
    # Upstream takes zero params: no flags

    f_nws_a = v.add_parser("us_nws_alerts", parents=[g()],
                           help="US NWS active watches, warnings and advisories (api.weather.gov)",
                           description="The active alert feed (525 alerts live 2026-12-10: 32 property keys "
                                       "per alert incl. areaDesc, severity, urgency, event, headline, "
                                       "instruction, affectedZones, geocode, + geometry) in ONE page — there is "
                                       "no upstream limit parameter (it answers 400 'Query parameter limit "
                                       "is not recognized'); --limit/--offset are local slices over the cached "
                                       "page. Filters ride upstream and are SELF-VALIDATING: a wrong value "
                                       "answers a 400 that names the parameter or its enumeration (severity: "
                                       "Extreme|Severe|Moderate|Minor|Unknown). A 'Test Message' alert "
                                       "(severity Unknown) rides the feed — --status actual drops it. THE "
                                       "HUMAN-USE-API EXCEPTION LAW: api.weather.gov's robots.txt disallows "
                                       "all crawling; this face calls the documented REST API only (OpenAPI "
                                       "contract published by the service) under the public-domain licence "
                                       "with the three conditions — do not claim the information as yours, do "
                                       "not imply NOAA/NWS endorsement, do not present modified content as "
                                       "official government material. The API requires an identifying "
                                       "User-Agent: the SDK default is sent (set AGENTDATA_CONTACT for the "
                                       "contact the upstream recommends).")
    f_nws_a.add_argument("--status", default=None, help="Alert status (upstream param status: actual, exercise, system, test, draft)")
    f_nws_a.add_argument("--area", default=None, help="State or marine area code (upstream param area, e.g. DC, AK)")
    f_nws_a.add_argument("--region", default=None, help="Marine region (upstream param region: AL, AT, GL, GM, PA, PI)")
    f_nws_a.add_argument("--zone", default=None, help="UGC zone code (upstream param zone, e.g. DCZ001)")
    f_nws_a.add_argument("--event", default=None, help="Event name (upstream param event, e.g. 'Tornado Warning' — case-sensitive)")
    f_nws_a.add_argument("--severity", default=None, help="Severity (upstream enum: Extreme|Severe|Moderate|Minor|Unknown)")
    f_nws_a.add_argument("--urgency", default=None, help="Urgency (upstream param urgency: immediate, expected, future, past, unknown)")
    f_nws_a.add_argument("--certainty", default=None, help="Certainty (upstream param certainty: observed, likely, possible, …)")
    f_nws_a.add_argument("--param", action="append", default=None, metavar="NAME=VALUE",
                        help="Any other documented alert parameter, verbatim name=value (repeatable) — safe to pass: the upstream refuses unknown names with a 400 that names them")
    f_nws_a.add_argument("--limit", type=int, default=50, help="Alerts (local slice 1-500, default 50; the feed ships in one page)")
    f_nws_a.add_argument("--offset", type=int, default=0, help="Local slice offset (>=0)")

    f_nws_f = v.add_parser("us_nws_forecast", parents=[g()],
                           help="US NWS point forecast (lat/lon -> NWS grid -> forecast periods)",
                           description="THE TWO-CALL CHAIN: /points/{lat},{lon} resolves the NWS grid "
                                       "(forecast office, gridX/gridY, radar station, relative city/state), "
                                       "then /gridpoints/{wfo}/{x},{y}/forecast answers the period list "
                                       "verbatim (~14 periods: name, startTime/endTime, temperature, "
                                       "temperatureUnit, windSpeed, windDirection, shortForecast, detailedForecast). "
                                       "The one-call /points/{point}/forecast is NOT a deployed route (404 "
                                       "'is not a valid resource path'). Coordinates are rounded to 4 "
                                       "decimals locally; lat is validated -90..90 (the upstream answers 404 "
                                       "'Must have a maximum value of 90' beyond). --units is the upstream's "
                                       "own switch (us = °F/mph, si = °C/km/h). Public domain (NOAA/NWS); "
                                       "see us_nws_alerts for the exception-law trail.")
    f_nws_f.add_argument("--lat", required=True, type=float, help="Latitude, decimal degrees -90..90 (rounded to 4 decimals)")
    f_nws_f.add_argument("--lon", required=True, type=float, help="Longitude, decimal degrees -180..180 (rounded to 4 decimals)")
    f_nws_f.add_argument("--units", default=None, help="Unit system (upstream param units: us = °F/mph, si = °C/km/h; omitted = upstream default)")

    f_nws_o = v.add_parser("us_nws_station_observation", parents=[g()],
                           help="US NWS latest observation at one station (api.weather.gov)",
                           description="The latest observation at a NWS station (icao id such as KIAD): "
                                       "`properties` verbatim (26 keys) plus the flattening readings {name: "
                                       "value} / units {name: unitCode} / quality_control {name: qc} over the "
                                       "upstream's QuantitativeValueWithUnit fields (wmoUnit:degC, "
                                       "wmoUnit:km_h-1 … — unit codes are the upstream's, never converted). "
                                       "An unknown station answers a clean 404. Public domain (NOAA/NWS); see "
                                       "us_nws_alerts for the exception-law trail.")
    f_nws_o.add_argument("--station", required=True, help="NWS station identifier (icao, e.g. KIAD)")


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

    # 0.3.105 E39 booklet-783 esg fill (slots: copernicus_cdse_* < de_dwd_* < eiti_*; gb_environment_agency_* < gbif_* < met_no_*; us_nws_* tail)
    "de_dwd_opendata_index": lambda a: {"path": a.path, "limit": a.limit, "offset": a.offset},
    "de_dwd_regional_averages": lambda a: {"resolution": a.resolution, "variable": a.variable,
                                           "period": a.period, "limit": a.limit, "offset": a.offset},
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
    # 0.3.104 E38 NESO Carbon Intensity (dictionary slot: eutl_datasets < gb_carbon_intensity_* < gb_environment_agency_*)
    "gb_carbon_intensity_generation": lambda a: {"from_": a.from_, "to": a.to,
                                                 "limit": a.limit, "offset": a.offset},
    "gb_carbon_intensity_intensity": lambda a: {"from_": a.from_, "to": a.to,
                                                "limit": a.limit, "offset": a.offset},
    "gb_carbon_intensity_regional_intensity": lambda a: {"from_": a.from_, "to": a.to,
                                                         "limit": a.limit, "offset": a.offset},
    "gb_environment_agency_stations": lambda a: {"search": a.search, "catchment_name": a.catchment_name,
                                                 "river_name": a.river_name, "town": a.town,
                                                 "limit": a.limit, "offset": a.offset},
    "gbif_dataset_search": lambda a: {"q": a.q, "license": a.license, "dataset_type": a.dataset_type,
                                      "publishing_country": a.publishing_country,
                                      "limit": a.limit, "offset": a.offset},
    "gbif_occurrence_search": lambda a: {"taxon_key": a.taxon_key, "scientific_name": a.scientific_name,
                                         "country": a.country, "year": a.year, "month": a.month,
                                         "basis_of_record": a.basis_of_record, "dataset_key": a.dataset_key,
                                         "geometry": a.geometry, "license": a.license,
                                         "include_non_commercial": a.include_non_commercial,
                                         "limit": a.limit, "offset": a.offset},
    "gbif_species_search": lambda a: {"q": a.q, "rank": a.rank, "status": a.status,
                                      "higher_taxon_key": a.higher_taxon_key,
                                      "dataset_key": a.dataset_key, "limit": a.limit, "offset": a.offset},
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
    # 0.3.118 E52: the NCEI daily-summaries face (slot: uk_fhrs_establishments < us_ncei_daily_summaries < us_nws_alert_counts)
    "us_ncei_daily_summaries": lambda a: {"stations": a.stations, "start_date": a.start_date,
                                           "end_date": a.end_date, "data_types": a.data_types,
                                           "units": a.units, "limit": a.limit, "offset": a.offset},
    "us_nws_alert_counts": lambda a: {},
    "us_nws_alerts": lambda a: {"status": a.status, "area": a.area, "region": a.region, "zone": a.zone,
                                "event": a.event, "severity": a.severity, "urgency": a.urgency,
                                "certainty": a.certainty, "params": a.param,
                                "limit": a.limit, "offset": a.offset},
    "us_nws_forecast": lambda a: {"lat": a.lat, "lon": a.lon, "units": a.units},
    "us_nws_station_observation": lambda a: {"station": a.station},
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
    # 0.3.105 E39 booklet-783 esg fill: DWD = the German service -> DE; GBIF = a global facility -> GLOBAL; NWS -> US
    "de_dwd_opendata_index": "DE",
    "de_dwd_regional_averages": "DE",
    "eiti_companies": "GLOBAL",
    "eiti_payments": "GLOBAL",
    "epa_frs_facilities": "US",
    "eutl_datasets": "EU",
    # 0.3.104 E38 NESO Carbon Intensity: the GB grid's carbon intensity -> GB
    "gb_carbon_intensity_generation": "GB",
    "gb_carbon_intensity_intensity": "GB",
    "gb_carbon_intensity_regional_intensity": "GB",
    "gb_environment_agency_stations": "GB",
    "gbif_dataset_search": "GLOBAL",
    "gbif_occurrence_search": "GLOBAL",
    "gbif_species_search": "GLOBAL",
    "met_no_weatherapi_locationforecast": "GLOBAL",
    "met_no_weatherapi_sunrise": "GLOBAL",
    # 0.3.55 MX SGM mining cadastre (dictionary slot: eutl < mx_sgm < uk_fhrs)
    "mx_sgm_concesiones": "MX",
    # 0.3.53 UK FHRS food-hygiene live search (tail slot after the 0.3.54 transportation migration)
    "uk_fhrs_establishments": "GB",
    "us_ncei_daily_summaries": "US",
    "us_nws_alert_counts": "US",
    "us_nws_alerts": "US",
    "us_nws_forecast": "US",
    "us_nws_station_observation": "US",
}

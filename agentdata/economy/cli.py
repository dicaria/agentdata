"""economy cli — domain command-face registration (the eighth domain, 0.3.23; 0.3.24 + 0.3.26 expansions).

register(v, g): registers the flat commands onto the domain subparser (g = root _leaf_globals
factory, passed in as a parameter to avoid a cli <-> domain-cli cycle); FLAT = flat dispatch table,
merged by the root cli for main to use.

Face order = lexicographic over the English identifiers (the 0.3.12 contract guard): within the
domain the faces group by source automatically (bis / bls / comext / ecb / eurostat / fred /
ilo_stat / imf_sdmx / oecd_sdmx / un_comtrade / unsd_sdg / wb / who_xmart).
"""


def _kv(items):
    """['VAR=a,b', ...] (repeatable VAR=... flags) -> {'VAR': ['a', 'b']}"""
    out = {}
    for it in items or []:
        var, sep, rest = str(it).partition("=")
        if sep:
            out.setdefault(var.strip(), []).extend(x.strip() for x in rest.split(",") if x.strip())
    return out


def _px_parsers(v, g, prefix, office, langs, example, laws):
    """The four PxWebApi v2 faces of one office (0.3.114 E48): Statistics Sweden and Statistics
    Norway run the same software, so the flags are the same and only the office differs.
    Flag names are the upstream parameter names (command-naming.md section 5)."""
    src = f"(realtime, local execution; PxWebApi v2, keyless — {laws})"
    p_cl = v.add_parser(prefix + "_code_lists", parents=[g()],
                        help=f"{office} — one aggregation or value-set codelist",
                        description=f"One codelist {src}; GET /codeLists/{{id}}. An Aggregation groups the "
                                     "codes of a variable (counties over municipalities, five-year age groups); "
                                     "a Valueset names a subset of its codes. Use the id with "
                                     "--codelist VAR=LIST_ID on the data face.")
    p_cl.add_argument("--id", required=True, metavar="LIST_ID",
                      help="Codelist id as the API spells it, national letters included "
                           "(e.g. agg_KommFylker, vs_RegionL\u00e4n07EjAggr)")
    p_cl.add_argument("--lang", default="en", help="Label language (default en)")
    p_tabs = v.add_parser(prefix + "_tables", parents=[g()],
                          help=f"{office} — table catalogue: search, recency, paging",
                          description=f"The {office} catalogue {src}; GET /tables. "
                                      "THE ENGLISH-SUBSET LAW: the catalogue is listed per language and the "
                                      "English list is a subset of the national one — a search that finds nothing "
                                      "in English may hit in the other language, so --lang is never hidden. "
                                      "--query is the upstream's own search over the table metadata; without it "
                                      "the whole catalogue pages through (--page-number / --page-size). "
                                      "Discontinued tables are listed only with --include-discontinued.")
    p_tabs.add_argument("--query", default=None, metavar="TEXT",
                        help="Search the table metadata upstream (e.g. 'consumer price index')")
    p_tabs.add_argument("--past-days", dest="past_days", type=int, default=None, metavar="N",
                        help="Only tables updated within the last N days (upstream param: pastDays)")
    p_tabs.add_argument("--include-discontinued", dest="include_discontinued", action="store_true",
                        help="Include discontinued tables (upstream param: includeDiscontinued)")
    p_tabs.add_argument("--page-number", dest="page_number", type=int, default=1, help="Page to return, 1-based (default 1)")
    p_tabs.add_argument("--page-size", dest="page_size", type=int, default=20,
                        help="Tables per page (default 20, the upstream default; cap 1000)")
    p_tabs.add_argument("--lang", default="en", help="Response language (default en)")

    p_data = v.add_parser(prefix + "_tables_data", parents=[g()],
                          help=f"{office} — one extract of a table, as labelled rows",
                          description=f"One extract {src}; GET /tables/{{id}}/data (POSTed when the "
                                      "selection is long — THE LONG-URL LAW). Every dimension, the measure and "
                                      "the time variable included, is a column and `value` is the figure as the "
                                      "upstream sends it; `status` rides only where a figure is withheld "
                                      "(THE STATUS-NOT-VALUE LAW). THE MANDATORY-VARIABLE LAW: every variable "
                                      "whose metadata says elimination=false must be selected (the measure "
                                      "variable always is; the time variable on most tables) — an eliminable "
                                      "variable that is left out is aggregated away upstream. THE EXPRESSION "
                                      "LAW: a value may be *, top(n), bottom(n), from(CODE), or carry a * / ? "
                                      "mask. THE CELL-CEILING LAW: one extract is capped and an oversized one "
                                      "is refused with a message that says how to narrow. --limit / --offset "
                                      "are a LOCAL slice of the extract; count is the whole.")
    p_data.add_argument("--id", required=True, metavar="ID", help=f"Table id (e.g. {example})")
    p_data.add_argument("--value-codes", dest="value_codes", action="append", required=True, metavar="VAR=CODE[,CODE...]",
                        help="Selection of one variable, repeatable (upstream param: valueCodes[VAR]): "
                             "codes and/or expressions, comma-separated — e.g. Tid=top(12), ContentsCode=*")
    p_data.add_argument("--codelist", action="append", default=None, metavar="VAR=LIST_ID",
                        help="Group the variable's values through a codelist (upstream param: codelist[VAR]; "
                             "the metadata face lists the ids) — needs --value-codes for the same variable, "
                             "usually VAR=*")
    p_data.add_argument("--heading", default=None, metavar="VAR[,VAR...]",
                        help="Variables to place in the heading of the table layout (upstream param: heading)")
    p_data.add_argument("--stub", default=None, metavar="VAR[,VAR...]",
                        help="Variables to place in the stub of the table layout (upstream param: stub)")
    p_data.add_argument("--codes", action="store_true",
                        help="Print the value codes as columns instead of their labels")
    p_data.add_argument("--limit", type=int, default=500, help="Rows to return (default 500, cap 20000 — a local slice)")
    p_data.add_argument("--offset", type=int, default=0, help="Row offset of the local slice (default 0)")
    p_data.add_argument("--lang", default="en", help="Label language (default en)")

    p_meta = v.add_parser(prefix + "_tables_metadata", parents=[g()],
                          help=f"{office} — one table's variables and value codes",
                          description=f"One table's metadata {src}; GET /tables/{{id}}/metadata. Every "
                                      "variable is listed in table order with its value codes and labels, its "
                                      "role (time / metric / geo), whether it may be left unselected "
                                      "(elimination) and the codelists that offer other groupings of it. "
                                      "THE CONTACT-STRIPPING LAW: the upstream also names the statistics "
                                      "unit's contact people with phone and mail — none of that is returned. "
                                      "--find locates codes by text (the way to find one municipality among "
                                      "1,008); otherwise the first --values-limit codes per variable are listed "
                                      "and the card says so (values_truncated) with the real total.")
    p_meta.add_argument("--id", required=True, metavar="ID", help=f"Table id as the API spells it (e.g. {example})")
    p_meta.add_argument("--find", default=None, metavar="TEXT",
                        help="Keep, per variable, the codes and labels containing TEXT (case-insensitive)")
    p_meta.add_argument("--values-limit", dest="values_limit", type=int, default=100, metavar="N",
                        help="Value codes listed per variable (default 100; cap 5000; 0 = every code)")
    p_meta.add_argument("--lang", default="en", help="Metadata language (default en)")

    return p_cl, p_tabs, p_data, p_meta


def register(v, g):
    # —— 0.3.98 E35 booklet-764 economy depth (alphabetical head: abs_sdmx < bis_sdmx_series) ——
    f_abs = v.add_parser("abs_sdmx", parents=[g()],
                         help="ABS (Australia) SDMX dataflow catalogue — every series family, one payload",
                         description="The ABS Data API dataflow catalogue (realtime, local execution; /rest/dataflow/ABS/all/latest?detail=allstubs — 449KB SDMX-ML 2.1, 1229 dataflows on probe day; THE HOST LAW: data.api.abs.gov.au is the live host, api.data.abs.gov.au is a dead vhost; THE ROBOTS-4XX LAW: robots.txt answers 403 and RFC 9309 treats an unreachable robots as NO restrictions; --search is a LOCAL case-insensitive substring over id + name — the upstream has no server-side filter on this route; --limit/--offset slice the fetched index locally; the data itself rides the harvest line, this face is the catalogue)")
    f_abs.add_argument("--search", default=None, help="Local keyword scan over id + name (case-insensitive substring, e.g. 'population projection')")
    f_abs.add_argument("--limit", type=int, default=50, help="Local page size after the search filter")
    f_abs.add_argument("--offset", type=int, default=0, help="Local page offset (the whole index rides one payload)")

    # —— 0.3.104 E38 booklet-769 energy depth (alphabetical slot: abs_sdmx < au_aemo_price_demand <
    #    au_nemweb_current < bis_sdmx_series; registration order == FLAT order; tmp/probe-energy-03104/ 2026-12-09/10) ——
    f_aemo = v.add_parser("au_aemo_price_demand", parents=[g()],
                          help="NEM price & demand monthly file (AEMO; keyless)",
                          description="AEMO's monthly PRICE_AND_DEMAND file per NEM region — REGION / "
                                      "SETTLEMENTDATE / TOTALDEMAND / RRP / PERIODTYPE, one row per settlement "
                                      "interval. THE 25-YEAR-ARCHIVE LAW (measured 2026-12-10): 2000-01 answers, "
                                      "1998-01 is a clean 404 (the market opened 1998-12), a future month and a "
                                      "wrong region are clean 404s too. THE ERA-DRIFT LAW: 2021-10 onward is "
                                      "5-minute 'YYYY/MM/DD HH:MM:SS'; older files are 30-minute; 2010-era files "
                                      "quote the datetime; 2000-era files carry 'HH:MM' without seconds — "
                                      "settlement_date ships verbatim and settlement_time is derived naive "
                                      "(YYYY-MM-DDTHH:MM:SS, no zone asserted: NEM market time is AEST). RRP is "
                                      "the market operator's post-event settlement statistic ($/MWh), not an "
                                      "exchange quote. Licence: AEMO general permission for any purpose with "
                                      "attribution (Copyright Permissions notice, via Wayback 2026-11-24).")
    f_aemo.add_argument("--month", required=True, help="Settlement month YYYYMM (e.g. 202611; the archive starts 200001; the current month answers days-so-far)")
    f_aemo.add_argument("--region", default="NSW1", help="NEM region (upstream filename token: NSW1|QLD1|VIC1|SA1|TAS1)")
    f_aemo.add_argument("--limit", type=int, default=50, help="Rows (local slice 1-500, default 50; a 5-minute month is 8,640 rows)")
    f_aemo.add_argument("--offset", type=int, default=0, help="Local slice offset (>=0)")

    f_nw = v.add_parser("au_nemweb_current", parents=[g()],
                        help="NEMweb rolling report directory (AEMO; keyless)",
                        description="The IIS directory listing of nemweb /Reports/CURRENT/: without a folder the "
                                    "106 report families, with one (a single segment, e.g. TradingIS_Reports) that "
                                    "family's entries — TradingIS_Reports carries ~4,000 five-minute "
                                    "PUBLIC_TRADINGIS_YYYYMMDDHHMM_*.zip reports (~700 bytes each) plus a DUPLICATE "
                                    "subfolder. THE IIS-LISTING LAW: uppercase HREF anchors, absolute paths, rows = "
                                    "{name, href, is_dir, size_bytes, modified} in upstream order. The booklet's "
                                    "'filenames carry no extension' is corrected: the reports are .zip. The site "
                                    "root and robots.txt answer 403 (Cloudflare JS challenge) while this tree "
                                    "answers 200 keyless — robots 4xx carries no rules (RFC 9309), recorded as an "
                                    "annotation. The report bodies (zipped MMS tables) ride the batch pipeline; "
                                    "this face gives coordinates. Licence: AEMO general permission (attribution).")
    f_nw.add_argument("--folder", default=None, help="Single path segment under /Reports/CURRENT/ (e.g. TradingIS_Reports); omit for the family list")
    f_nw.add_argument("--limit", type=int, default=50, help="Entries (local slice 1-500, default 50)")
    f_nw.add_argument("--offset", type=int, default=0, help="Local slice offset (>=0)")

    # —— 0.3.116 E50 (dictionary slot: be_statbel_datasets < bis_sdmx_series) ——
    f_be = v.add_parser("be_statbel_datasets", parents=[g()],
                        help="Statistics Belgium — the open-data catalogue (DCAT)",
                        description="Statistics Belgium's open-data catalogue " + "(realtime, local execution; keyless — " + "the DCAT Turtle file the "
                                    "statbel.fgov.be open-data page links, 3.4 MB, parsed) — every dataset with "
                                    "titles in three languages, period, keywords, licence and download links. "
                                    "--search / --format / --theme are LOCAL filters; --limit / --offset a local "
                                    "slice. THE REGULAR-TURTLE LAW: the file is escape-free and one generator's, "
                                    "and the reader cross-checks its parsed dataset count against a regex count "
                                    "before any row leaves. The files themselves (xlsx / zip / csv) are documents "
                                    "for the harvest line — this face names them, it never downloads them.")
    f_be.add_argument("--search", default=None, metavar="TEXT", help="Local keyword scan over titles, descriptions and keywords (all three languages)")
    f_be.add_argument("--format", default=None, metavar="EXT", help="Local filter on the distribution file type (e.g. xlsx, csv, zip)")
    f_be.add_argument("--theme", default=None, metavar="TEXT", help="Local filter on the data-theme code")
    f_be.add_argument("--limit", type=int, default=50, help="Local slice (max 20000; default 50)")
    f_be.add_argument("--offset", type=int, default=0, help="Local slice offset (default 0)")

    f1 = v.add_parser("bis_sdmx_series", parents=[g()],
                      help="BIS SDMX series — SDMX 2.1 generic-CSV channel",
                      description="BIS SDMX series (realtime, local execution; /api/v1/data/{flow}/{key}/all, the SDMX 2.1 generic-CSV channel; key = the raw dot-separated series key with AT LEAST two segments — the segment order is flow-specific: WS_CBPOL FREQ.REF_AREA (M.US), WS_DSR FREQ.BORROWERS_CTY.DSR_BORROWERS (Q.US.N), WS_XRU FREQ.REF_AREA.CURRENCY.COLLECTION (M.CN.CNY.E); a one-segment key is every area at once — a multi-megabyte answer; a wrong key answers 404 with an SDMX error, which is not a block; --start / --end are the upstream startPeriod / endPeriod bounds)")
    f1.add_argument("--flow", required=True, help="BIS dataflow id (e.g. WS_CBPOL, WS_DSR, WS_XRU)")
    f1.add_argument("--key", required=True, help="SDMX series key, >= 2 dot-separated segments (e.g. M.US, Q.US.N, M.CN.CNY.E)")
    f1.add_argument("--start", default=None, help="Period window start (upstream param: startPeriod)")
    f1.add_argument("--end", default=None, help="Period window end (upstream param: endPeriod)")

    f18 = v.add_parser("bls_series", parents=[g()],
                       help="BLS v2 series observations — up to 25 series x 10 years",
                       description="BLS v2 series observations (realtime, local execution; POST /publicAPI/v2/timeseries/data/ with a JSON body; --series takes up to 25 comma-separated ids — the documented keyless caps are 25 series x 10 years x 500 queries/day; a window wider than 10 years is refused locally because the upstream clamp keeps the EARLIEST ten years (startyear-anchored: a 2010..2026 ask answered 2010..2019); a bogus id answers 200 and the id is listed under series_without_data; omitting both years answers the latest ~3 calendar years; catalog/calculations/annualaverage/aspects are key-gated options and are never sent)")
    f18.add_argument("--series", required=True,
                     help="BLS series id(s), comma-separated, <= 25 (e.g. CUUR0000SA0 = CPI-U, LNS14000000 = unemployment rate, CES0000000001 = nonfarm payrolls)")
    f18.add_argument("--start-year", dest="start_year", default=None, help="Window start year (upstream param: startyear; travels with --end-year)")
    f18.add_argument("--end-year", dest="end_year", default=None, help="Window end year (upstream param: endyear; travels with --start-year)")

    # —— 0.3.98 E35 (slot: bls_series < cbs_odata < comext_flows) ——
    # —— 0.3.112 E46: Job Bank monthly bulk (the labour-market face; the no-employer-column law) ——
    f_cajb = v.add_parser("ca_jobbank_postings_bulk", parents=[g()],
                          help="Canada Job Bank monthly bulk archive — the whole national board, 65 columns (keyless)",
                          description="One month of Canada's national Job Bank as the open-data bulk file (keyless; "
                                      "the dataset declares the Open Government Licence - Canada in band): 65 "
                                      "columns verbatim — job title, NOC 2016/2021 double codes, first posting "
                                      "date, vacancies, province/city/postal code, education/experience, "
                                      "employment type/term, the salary and hours family, the 20+ condition "
                                      "flags. THE NO-EMPLOYER-COLUMN LAW: the file anonymizes the employer (a "
                                      "snapshot id stands in) — this is the labour-market face (occupation x "
                                      "region x wage), not a company face. The whole 62 MB UTF-16 file is "
                                      "fetched once (one request on the Crawl-delay-20 host) and cached 24 h; "
                                      "the answer windows offset + limit over the file's rows")
    f_cajb.add_argument("--month", default=None, help="Month as YYYY-MM (e.g. 2026-11; default = the newest monthly file)")
    f_cajb.add_argument("--language", default="en", choices=["en", "fr"], help="File language (default en)")
    f_cajb.add_argument("--limit", type=int, default=20, help="Rows to return (default 20, cap 1000 — a bulk file: iterate with offset)")
    f_cajb.add_argument("--offset", type=int, default=0, help="Row offset (default 0)")

    f_cbs = v.add_parser("cbs_odata", parents=[g()],
                         help="CBS (Statistics Netherlands) StatLine OData table — card or $top head slice",
                         description="The CBS Open Data StatLine OData service (realtime, local execution; opendata.cbs.nl/ODataApi/odata/{table}; THE CASE LAW: robots disallows only the capital-variant paths /ODataAPI/OData/* /ODataFeed/OData/* — the live lane /ODataApi/odata/ differs by case and RFC 9309 matching is case-sensitive, so the host is clean; --rows 0 (default) answers the table card: TableInfos row + the service navigation list (TypedDataSet / DataProperties / CategoryGroups + the per-dimension code tables); --rows > 0 answers a $top HEAD SLICE of TypedDataSet — THE SKIP LAW: upstream answers 500 '$skip is not supported on the ODataApi' (verbatim, measured literal AND percent-encoded), so there is no --skip; THE CODED-KEYS LAW: rows carry coded dimension keys verbatim (Geslacht T001038, Perioden 2007SJ00) and Dutch measure columns with _N suffixes — nothing is joined, the code tables ride the navigation list)")
    f_cbs.add_argument("--table", required=True, help="StatLine table id, digits+letters (e.g. 85948NED, 83765NED, 37296ned)")
    f_cbs.add_argument("--rows", type=int, default=0, help="0 = table card + navigation (default); >0 = TypedDataSet $top head slice (max 1000; bulk rides the harvest line)")


    f2 = v.add_parser("comext_flows", parents=[g()],
                      help="Eurostat Comext annual HS2-4-6 trade mirror since 2002",
                      description="Eurostat Comext annual HS2-4-6 trade mirror since 2002 (realtime, local execution; the DEDICATED comext dissemination root /api/comext/dissemination/.../data/ds-059341 — the plain Eurostat root 404s the ds- datasets; at least one filter is required — the filterless mirror is a 413 \"Full extraction forbidden\" (31.3 billion cells, one query caps at 5 million); --flow 1 imports / 2 exports; --indicators defaults to VALUE_EUR; the reporter aggregates EU / EU27_2020 / EA / EA21 live alongside the country codes; the JSON-stat grid is decoded into flat rows; the monthly CN8 detail (DS-045409) travels the raw side, not this face)")
    f2.add_argument("--reporter", action="append", default=None, metavar="CODE",
                    help="Reporting economy filter (repeatable, e.g. DE, EU27_2020)")
    f2.add_argument("--partner", action="append", default=None, metavar="CODE",
                    help="Partner economy filter (repeatable, e.g. CN, WLD)")
    f2.add_argument("--product", action="append", default=None, metavar="HS",
                    help="HS 2/4/6 product code filter (repeatable, e.g. 85 = electrical machinery)")
    f2.add_argument("--flow", action="append", default=None, metavar="1|2",
                    help="Trade flow (repeatable: 1 = imports, 2 = exports)")
    f2.add_argument("--indicators", default=None, metavar="CODE",
                    help="Value measure (upstream param: indicators; default VALUE_EUR, also QUANTITY_IN_100KG)")
    f2.add_argument("--time", action="append", default=None, metavar="YEAR",
                    help="Year filter (repeatable, e.g. 2024)")
    f2.add_argument("--since", default=None, help="Time window start (upstream param: sinceTimePeriod)")
    f2.add_argument("--until", default=None, help="Time window end (upstream param: untilTimePeriod)")

    # —— 0.3.115 E49 (dictionary slot: comext_flows < dk_dst_data < dk_dst_subjects <
    # dk_dst_tableinfo < dk_dst_tables < ecb_fx_rates; jurisdiction DK) ——
    f_dst_d = v.add_parser("dk_dst_data", parents=[g()],
                           help="Danmarks Statistik StatBank — one extract as labelled rows",
                           description="One Danmarks Statistik extract (realtime, local execution; POST /v1/data, "
                                       "keyless; the flat values form — THE FLAT-VALUES LAW: the PxWebApi nested "
                                       "selection shape is silently ignored here and reads as 'no values "
                                       "selected'). --value-codes VAR=v1,v2 repeatable; expressions *, (1), (-n+3), "
                                       "'>=A<=B', '*K1' and sum(a;b) ride verbatim; codes are case-insensitive. THE "
                                       "CELL-CEILING LAW: 1,000,000 cells for non-streaming formats — format=bulk is "
                                       "the streaming escape. THE SUPPRESSED-AS-LITERAL LAW: a withheld figure "
                                       "arrives as the table's suppressedDataValue literal, never a marker. "
                                       "--format jsonstat|csv|bulk (plain 'json' is NOT a StatBank format — 400 "
                                       "'Format not found or not valid.'); --limit/--offset are a LOCAL slice; "
                                       "count is the whole. A bad --lang answers HTTP 500 upstream — the face walls "
                                       "the language locally.")
    f_dst_d.add_argument("table", metavar="TABLE",
                         help="Table id as the API spells it (e.g. FOLK1A; listed by dk_dst_tables)")
    f_dst_d.add_argument("--value-codes", dest="value_codes", action="append", required=True,
                         metavar="VAR=CODE[,CODE...]",
                         help="Selection of one variable, repeatable (body: variables[].code/values): "
                              "e.g. Tid=2026K4 or Tid=(-n+3), OMRÅDE=000")
    f_dst_d.add_argument("--format", default="jsonstat", help="Extract format this face parses: "
                                                              "jsonstat (default), csv, bulk")
    f_dst_d.add_argument("--lang", default="en", help="Response language (default en; da = Danish)")
    f_dst_d.add_argument("--limit", type=int, default=500, help="Local row slice (max 20000; default 500)")
    f_dst_d.add_argument("--offset", type=int, default=0, help="Local row offset (default 0)")

    f_dst_s = v.add_parser("dk_dst_subjects", parents=[g()],
                           help="Danmarks Statistik StatBank — the subject tree",
                           description="The Danmarks Statistik subject tree (realtime, local execution; POST "
                                       "/v1/subjects, keyless). Without --subject the answer is the ten top subjects "
                                       "with their children NOT expanded (the upstream's own shape); --subject "
                                       "(repeatable) pulls a subtree one level, --recursive pulls the whole wood, "
                                       "--include-tables embeds each node's table ids.")
    f_dst_s.add_argument("--subject", action="append", default=None, metavar="ID",
                         help="Subject id for a subtree pull, repeatable (e.g. 1, 3401; the top-level ids "
                              "come from a no-flag call)")
    f_dst_s.add_argument("--recursive", action="store_true",
                         help="Pull the whole subtree (upstream param: recursive)")
    f_dst_s.add_argument("--include-tables", dest="include_tables", action="store_true",
                         help="Embed each node's tables (upstream param: includeTables; rows carry the ids)")
    f_dst_s.add_argument("--omit-inactive", dest="omit_inactive", action="store_true",
                         help="Drop inactive subjects (upstream param: omitInactiveSubjects)")
    f_dst_s.add_argument("--lang", default="en", help="Response language (default en; da = Danish)")

    f_dst_i = v.add_parser("dk_dst_tableinfo", parents=[g()],
                           help="Danmarks Statistik StatBank — one table's variables and value codes",
                           description="One Danmarks Statistik table's variables, elimination flags and value codes "
                                       "(realtime, local execution; POST /v1/tableinfo, keyless — the endpoint is "
                                       "POST-only, a GET with params answers 400). Which variables may be left out "
                                       "(aggregated away upstream) and which must be selected (time); the "
                                       "suppressedDataValue literal a withheld figure arrives as; the contact "
                                       "persons the upstream carries are stripped (PII — never projected). --table "
                                       "is positional.")
    f_dst_i.add_argument("table", help="Table id (e.g. FOLK1A; listed by dk_dst_tables)")
    f_dst_i.add_argument("--values-limit", dest="values_limit", type=int, default=100,
                         help="Value codes listed per variable (max 5000; default 100)")
    f_dst_i.add_argument("--lang", default="en", help="Response language (default en; da = Danish)")

    f_dst_t = v.add_parser("dk_dst_tables", parents=[g()],
                           help="Danmarks Statistik StatBank — the table catalogue",
                           description="The Danmarks Statistik table catalogue (realtime, local execution; POST "
                                       "/v1/tables, keyless) — a --subject filter, a --past-days recency window, "
                                       "--include-inactive. THE PERIOD-SPELLING LAW: the catalogue's "
                                       "firstPeriod/latestPeriod are spelled per --lang (en 2008Q1, da 2008K1) but "
                                       "the data cube's Tid codes are the upstream's own (2026K4 even with lang=en) "
                                       "— selections take the codes of the tableinfo face, never these display "
                                       "forms. There is no per-table GET: the {id} segment on /tables is IGNORED "
                                       "and the whole list comes back.")
    f_dst_t.add_argument("--subject", action="append", default=None, metavar="ID",
                         help="Subject id filter, repeatable (upstream param: subjects; e.g. 1, 3401)")
    f_dst_t.add_argument("--past-days", dest="past_days", type=int, default=None, metavar="N",
                         help="Only tables updated within the last N days (upstream param: pastdays)")
    f_dst_t.add_argument("--include-inactive", dest="include_inactive", action="store_true",
                         help="Include inactive tables (upstream param: includeInactive)")
    f_dst_t.add_argument("--lang", default="en", help="Response language (default en; da = Danish)")

    # —— 0.3.116 E50 (dictionary slot: ecb_data < ecb_dataflow < ecb_dataflows < ecb_fx_rates) ——
    f_ecb_d = v.add_parser("ecb_data", parents=[g()],
                           help="ECB Data API — observations of any dataflow, as rows",
                           description="Observations of any ECB dataflow " + "(realtime, local execution; keyless — " + "/service/data/{flow}/{key}?format=csvdata). "
                                       "--flow and --key positional; a key segment may be * or empty = every value "
                                       "(D..EUR.SP00.A = every daily currency). THE FLOW-ONLY WALL: /data/{flow} "
                                       "without a key is legal upstream but unbounded — EXR ran 121 s and timed out — "
                                       "so a key is required; build it in the order ecb_dataflow lists. THE EMPTY-200 "
                                       "LAW: a query that matches nothing answers HTTP 200 with a zero-byte body. "
                                       "--limit / --offset are a LOCAL slice; count is the whole answer.")
    f_ecb_d.add_argument("flow", help="Dataflow id (e.g. EXR, EST; listed by ecb_dataflows)")
    f_ecb_d.add_argument("key", help="Dot-separated dimension codes in key order (e.g. B.EU000A2QQF08.CI, D.USD.EUR.SP00.A)")
    f_ecb_d.add_argument("--start", default=None, metavar="PERIOD", help="Window start (upstream param: startPeriod; yyyy, yyyy-MM, yyyy-MM-dd)")
    f_ecb_d.add_argument("--end", default=None, metavar="PERIOD", help="Window end (upstream param: endPeriod)")
    f_ecb_d.add_argument("--first-n", dest="first_n", type=int, default=None, metavar="N", help="First N observations of every series (upstream param: firstNObservations)")
    f_ecb_d.add_argument("--last-n", dest="last_n", type=int, default=None, metavar="N", help="Last N observations of every series (upstream param: lastNObservations)")
    f_ecb_d.add_argument("--limit", type=int, default=500, help="Local row slice (max 20000; default 500)")
    f_ecb_d.add_argument("--offset", type=int, default=0, help="Local row offset (default 0)")

    f_ecb_s = v.add_parser("ecb_dataflow", parents=[g()],
                           help="ECB Data API — one dataflow's structure (dimensions and codelists)",
                           description="One ECB dataflow's structure " + "(realtime, local execution; keyless — " + "/dataflow/ECB/{flow}/latest?references=children, "
                                       "SDMX-ML XML parsed): the Dataflow, its DataStructure, the dimensions in key "
                                       "order with the codelist each draws on, the time dimension, the attributes. "
                                       "--codes DIM[,DIM] fetches those codelists' codes — one call each (the "
                                       "descendants form of this query is 22-23 MB and 105,000+ codes on EST / YC / "
                                       "CISS). THE ACCEPT LAW: the structure lanes answer XML only. --flow is positional.")
    f_ecb_s.add_argument("flow", help="Dataflow id (e.g. EXR; listed by ecb_dataflows)")
    f_ecb_s.add_argument("--codes", action="append", default=None, metavar="DIM[,DIM...]",
                         help="Fetch the codes of these dimensions (repeatable), e.g. FREQ,CURRENCY")
    f_ecb_s.add_argument("--values-limit", dest="values_limit", type=int, default=100,
                         help="Codes listed per fetched codelist (max 5000; default 100)")

    f_ecb_f = v.add_parser("ecb_dataflows", parents=[g()],
                           help="ECB Data API — the dataflow catalogue",
                           description="The ECB Data API dataflow catalogue " + "(realtime, local execution; keyless — " + "/dataflow/ECB, SDMX-ML XML parsed): "
                                       "every flow with its name and the DataStructure it uses (106 on 2026-12-17). "
                                       "--search is a LOCAL keyword scan over id and name; --limit / --offset a local slice.")
    f_ecb_f.add_argument("--search", default=None, metavar="TEXT", help="Local keyword scan over the flow id and name")
    f_ecb_f.add_argument("--limit", type=int, default=50, help="Local slice (max 20000; default 50)")
    f_ecb_f.add_argument("--offset", type=int, default=0, help="Local slice offset (default 0)")

    f3 = v.add_parser("ecb_fx_rates", parents=[g()],
                      help="ECB euro reference rate for one currency",
                      description="ECB euro reference rate for one currency (realtime, local execution; /EXR/D.{CCY}.EUR.SP00.A?format=csvdata; the value is units of {currency} per 1 EUR and the date travels with every row; --start / --end are the upstream startPeriod / endPeriod bounds and one of them is required; the historical eurofxref CSV is a stale 2010 snapshot and is not used)")
    f3.add_argument("--currency", required=True, help="ISO 4217 currency code (e.g. USD, JPY, GBP)")
    f3.add_argument("--start", default=None, help="Window start date (upstream param: startPeriod)")
    f3.add_argument("--end", default=None, help="Window end date (upstream param: endPeriod)")

    # —— 0.3.104 E38 (dictionary slot: ecb_fx_rates < elexon_bmrs_dataset < elexon_bmrs_datasets <
    #    esco_search — 'b'<'l'<'s'; registration order == FLAT order; tmp/probe-energy-03104/ 2026-12-09/10) ——
    f_el = v.add_parser("elexon_bmrs_dataset", parents=[g()],
                        help="Any Elexon BMRs dataset (Elexon Insights API; keyless)",
                        description="The generic door over the 84 Balancing Mechanism Reports datasets "
                                    "(FUELHH half-hourly generation by fuel, FUELINST, INDGEN, INDDEM, B1610, "
                                    "CDN credit default notices, FREQ system frequency, SYSWARN ...): rows are the "
                                    "upstream rows verbatim, sliced locally. THE SPEC-IS-THE-CONTRACT LAW: keys "
                                    "and parameters are enumerated from the upstream's own OpenAPI spec "
                                    "(frozen in-package 2026-12-10; elexon_bmrs_datasets lists it). THE DEAD-PARAM "
                                    "TRAP (measured 2026-12-10): an unknown parameter name is SILENTLY IGNORED "
                                    "upstream — ?from=&to= on FUELHH answers 200 with the default window "
                                    "(byte-identical to the no-parameter call) — so for a known key every supplied "
                                    "name is checked against the spec's declared set and refused locally when it "
                                    "is not declared; an unknown key passes through (the upstream answers a clean "
                                    "404). THE PUBLISH-TIME-WINDOW LAW: FUELHH/FUELINST and 36 others window on "
                                    "publishDateTimeFrom/To (and settlementDateFrom/To), never on from/to; twenty "
                                    "BM-unit datasets declare from/to. A publish-time window is denominated in "
                                    "PUBLISH time (FUELHH publishes a period ~30 min after it ends). Both bounds "
                                    "of a pair are mandatory. THE DATASET-SPECIFIC-CEILING LAW: window ceilings "
                                    "differ per dataset and are self-reported on 400 (FUELHH 7 days, REMIT 1 day, "
                                    "LOLPDRM 12 hours). THE SILENT-ENUM TRAP: a wrong fuelType or boundary answers "
                                    "200 with data: [] — walled locally against the observed vocabularies (20 "
                                    "fuels; B1..B17 + N). THE NO-STORE LAW: the upstream sends cache-control: "
                                    "no-store — dataset calls never touch the response cache. Per-unit datasets "
                                    "are heavy (BOD 8,546 rows / 2.2 MB for one period) — the payload is the "
                                    "caller's choice. Licence: BSC Open Data Licence (attribution).")
    f_el.add_argument("--dataset", required=True, help="Dataset key from elexon_bmrs_datasets (e.g. FUELHH, FUELINST, INDGEN, INDDEM, FREQ, CDN)")
    f_el.add_argument("--publish-from", dest="publish_from", default=None, help="Publish-time window start (upstream param: publishDateTimeFrom; ISO8601 UTC e.g. 2026-12-08T00:00:00Z) — travels with --publish-to")
    f_el.add_argument("--publish-to", dest="publish_to", default=None, help="Publish-time window end, inclusive (upstream param: publishDateTimeTo) — travels with --publish-from")
    f_el.add_argument("--settlement-date-from", dest="settlement_date_from", default=None, help="Settlement-date window start (upstream param: settlementDateFrom; YYYY-MM-DD; settlement days are Europe/London local days) — travels with --settlement-date-to")
    f_el.add_argument("--settlement-date-to", dest="settlement_date_to", default=None, help="Settlement-date window end, inclusive (upstream param: settlementDateTo) — travels with --settlement-date-from")
    f_el.add_argument("--from", dest="time_from", default=None, help="Time window start for the datasets that declare from/to — BM-unit datasets such as BOD/MELS/PN (upstream param: from; NOT the FUELHH window — there it is silently ignored)")
    f_el.add_argument("--to", dest="time_to", default=None, help="Time window end for the datasets that declare from/to (upstream param: to)")
    f_el.add_argument("--settlement-period-from", dest="settlement_period_from", type=int, default=None, help="Settlement period range start 1-50 (upstream param: settlementPeriodFrom; 49/50 exist only on a clock-change day)")
    f_el.add_argument("--settlement-period-to", dest="settlement_period_to", type=int, default=None, help="Settlement period range end 1-50 (upstream param: settlementPeriodTo)")
    f_el.add_argument("--settlement-period", dest="settlement_period", type=int, action="append", default=None, help="Settlement period, repeatable (upstream param: settlementPeriod; FUELHH/FUELINST; 1-50)")
    f_el.add_argument("--fuel-type", dest="fuel_type", action="append", default=None, help="Fuel type, repeatable (upstream param: fuelType; the 20-value vocabulary — CCGT, OCGT, NUCLEAR, WIND, INTFR ...; a wrong value would answer a silent empty, so it is refused here)")
    f_el.add_argument("--bm-unit", dest="bm_unit", default=None, help="Balancing Mechanism unit id (upstream param: bmUnit; the BM-unit datasets)")
    f_el.add_argument("--boundary", default=None, help="Boundary (upstream param: boundary; B1..B17 + N; INDGEN/INDDEM and three others)")
    f_el.add_argument("--param", action="append", default=None, metavar="NAME=VALUE",
                      help="Any other declared parameter, verbatim name=value (repeatable; a comma-joined value becomes an array); validated against the spec's declared set for the key")
    f_el.add_argument("--limit", type=int, default=50, help="Rows (local slice 1-500, default 50)")
    f_el.add_argument("--offset", type=int, default=0, help="Local slice offset (>=0)")

    f_elc = v.add_parser("elexon_bmrs_datasets", parents=[g()],
                         help="Elexon BMRs dataset catalogue (frozen from the upstream OpenAPI spec; offline)",
                         description="The 84 BMRs dataset keys with the upstream's own summaries and declared "
                                     "parameters — a frozen in-package snapshot of data.elexon.co.uk/swagger/v1/"
                                     "swagger.json (OpenAPI 3.0.4 'Insights.Api', captured 2026-12-10; zero "
                                     "network). rows = {dataset, summary, params[]}; --search is a local "
                                     "case-insensitive substring over key + summary. Why frozen: the dataset root "
                                     "/datasets is a 404 upstream, and every answer carries cache-control: "
                                     "no-store (THE NO-STORE LAW) — the catalogue is carried instead of fetched. "
                                     "Rows count: 84. Licence: BSC Open Data Licence.")
    f_elc.add_argument("--search", default=None, help="Local substring over key + summary (e.g. 'fuel', 'demand', 'B1610')")
    f_elc.add_argument("--limit", type=int, default=50, help="Rows (local slice 1-500, default 50)")
    f_elc.add_argument("--offset", type=int, default=0, help="Local slice offset (>=0)")

    # —— 0.3.95 E32 ESCO taxonomy (dictionary slot: ecb_fx_rates < esco_search <
    # eurostat_table — 'b'<'s'<'u'; jurisdiction EU — the provider's own name already carries
    # the EU scope, no eu_ prefix stacked) ——
    f_es = v.add_parser("esco_search", parents=[g()],
                        help="ESCO occupations/skills taxonomy search (ec.europa.eu/esco/api; keyless)",
                        description="The EU skills-and-occupations reference vocabulary "
                                    "(book-761 class ②): the standard taxonomy for mapping ATS "
                                    "postings (company greenhouse_jobs/lever_postings) and CVs "
                                    "onto occupations/skills/competences. THE HOST LAW: the API "
                                    "answers at ec.europa.eu/esco/api — esco.ec.europa.eu (the "
                                    "new portal domain) answers a styled HTML 404. type is "
                                    "SINGULAR occupation|skill|competence (plurals 400 with a "
                                    "body that names no enum; competence is accepted-but-empty "
                                    "upstream, total=None). Occupation rows carry the "
                                    "ISCO-anchored code + broaderOccupation parent; skill rows "
                                    "carry NO code and point up via broaderHierarchyConcept "
                                    "(ISCED-F) + hasSkillType/hasReuseLevel. preferred_label is "
                                    "the multilingual dict verbatim; HAL response, limit/offset "
                                    "paging.")
    f_es.add_argument("--text", required=True, help="Free-text term matched against labels (e.g. 'project management')")
    f_es.add_argument("--type", default="occupation", help="Taxonomy type: occupation | skill | competence (SINGULAR — upstream 400s on plurals)")
    f_es.add_argument("--language", default="en", help="Label language (upstream param: language; default en)")
    f_es.add_argument("--limit", type=int, default=20, help="Rows per page (upstream param: limit; 5 and 20 observed honored live)")
    f_es.add_argument("--offset", type=int, default=0, help="Row offset (upstream param: offset; >=0)")

    # —— 0.3.108 E42 Eurostat catalogue pair (dictionary slots: eurostat_dataflow <
    # eurostat_dataflows < eurostat_table — the SDMX 2.1 structure lane beside the JSON-stat
    # lane the table face rides; jurisdiction EU) ——
    f_eu1 = v.add_parser("eurostat_dataflow", parents=[g()],
                         help="Eurostat dataflow metadata card — names, DOI, update stamps, ESMS links",
                         description="Eurostat dataflow metadata card (realtime, local execution; the SDMX 2.1 structure lane /dataflow/ESTAT/{dataflow}/latest?references=none — 4.5KB for demo_pjan; THE LANE LAW: the structure metadata lives under /eurostat/api/dissemination/sdmx/2.1/ beside the JSON-stat lane the table face rides; THE ACCEPT LAW: the lane switches formatters on Accept — under a plain application/json it answers 400 ERR_NO_LANGUAGE, so the call carries the SDMX-ML Accept; the card carries the names in en/fr/de, the descriptions, the data structure reference, the DOI, the observation count, the overall period span, the update stamps and the ESMS metadata links; an unknown code answers 404 (ERR_NOT_FOUND_4) and is reported as not-found; the code is matched case-insensitively upstream and the card echoes the canonical id)")
    f_eu1.add_argument("--dataflow", required=True,
                       help="Eurostat dataflow code — the table code of eurostat_table (e.g. demo_pjan, tec00001, nama_10_a64)")

    f_eu2 = v.add_parser("eurostat_dataflows", parents=[g()],
                         help="Eurostat dataflow catalogue — every series family, one payload, local keyword scan",
                         description="Eurostat dataflow catalogue (realtime, local execution; the SDMX 2.1 structure lane /dataflow/ESTAT/all/latest?detail=allstubs — 7.1MB SDMX-ML, 8201 dataflows on probe day; THE STUB LAW: detail=allstubs answers every dataflow as a stub (id / agencyID / version / isFinal / structureURL + the names) in one payload — the full-detail form is 39MB and is never formed; THE NO-LANG LAW: lang=EN answers 400 ERR_LANGUAGE on this lane — the JSON-stat language parameter is a wall here, so none is sent; THE ACCEPT LAW: the call carries the SDMX-ML Accept (a JSON accept answers 406); --search is a LOCAL case-insensitive substring over id + name — the upstream has no server-side filter on this route; --limit/--offset slice the fetched index locally; the data itself rides eurostat_table)")
    f_eu2.add_argument("--search", default=None, help="Local keyword scan over id + name (case-insensitive substring, e.g. 'unemployment')")
    f_eu2.add_argument("--limit", type=int, default=50, help="Local page size after the search filter (>=1, default 50)")
    f_eu2.add_argument("--offset", type=int, default=0, help="Local page offset (>=0)")

    f4 = v.add_parser("eurostat_table", parents=[g()],
                      help="Eurostat table query — JSON-stat grid decoded to flat rows",
                      description="Eurostat table query (realtime, local execution; /data/{table}; geo / time / --dim k=v are the upstream dimension filters — SEVERAL values are REPEATED parameters (the '+' form is a 400 and the comma form silently yields zero cells); --since / --until are the upstream sinceTimePeriod / untilTimePeriod bounds; the JSON-stat grid is decoded into flat rows; a geo outside the table yields zero cells and no upstream error)")
    f4.add_argument("--table", required=True, help="Eurostat table code (e.g. tec00001, demo_pjan, nama_10_a64)")
    f4.add_argument("--geo", action="append", default=None, metavar="CODE",
                    help="Geopolitical entity filter (repeatable, e.g. DE; several codes become repeated upstream parameters)")
    f4.add_argument("--time", action="append", default=None, metavar="PERIOD",
                    help="Time filter (repeatable, e.g. 2023)")
    f4.add_argument("--dim", action="append", default=None, metavar="K=V",
                    help="Any other dimension filter as k=v (repeatable, e.g. age=TOTAL, sex=T, unit=NR)")
    f4.add_argument("--since", default=None, help="Time window start (upstream param: sinceTimePeriod)")
    f4.add_argument("--until", default=None, help="Time window end (upstream param: untilTimePeriod)")
    f4.add_argument("--lang", default="EN", help="Upstream language (default EN)")

    f5 = v.add_parser("fred_series", parents=[g()],
                      help="FRED series observations — one series per call",
                      description="FRED series observations (realtime, local execution; /fredgraph.csv?id=; ONE series id per call — several ids answer a ZIP archive the JSON transport cannot carry; an unknown series id answers an HTML error page and is reported as not-found; a missing observation is null; --start / --end are the upstream cosd / coed bounds)")
    f5.add_argument("--series", required=True, help="FRED series id (e.g. GDP, CPIAUCSL, DGS10)")
    f5.add_argument("--start", default=None, help="Observation window start (upstream param: cosd)")
    f5.add_argument("--end", default=None, help="Observation window end (upstream param: coed)")

    f5b = v.add_parser("gdelt_lastupdate", parents=[g()],
                       help="GDELT v2 rolling-window manifest — 3 archives, md5 + byte contract",
                       description="GDELT v2 rolling-window manifest (realtime, local execution; lastupdate.txt, 3 lines = '<bytes> <md5> <url>'; THE MANIFEST-IS-THE-CONTRACT law: the byte count is an a-priori integrity check (a HEAD Content-Length disagreeing with the manifest = torn window) and the md5 verifies post-download; the URLs are http:// — a https-anchored regex silently drops all three; rows: export (event table) / mentions / gkg (global knowledge graph) with the YYYYMMDDHHMMSS window stamp; TTL 300s — the window rolls every 15 minutes; pointers only, the archives ride the harvest line)")

    # —— 0.3.115 E49 (dictionary slot: fred_series < ie_cso_collections < ie_cso_data <
    # ie_cso_metadata < ie_cso_subjects < ie_cso_tables < ilo_stat_indicator; jurisdiction IE) ——
    f_cso_c = v.add_parser("ie_cso_collections", parents=[g()],
                           help="Ireland CSO PxStat — every cube updated since a date (release tracking)",
                           description="Every CSO PxStat cube updated since a date (realtime, local execution; GET "
                                       "/public/api.restful/PxStat.Data.Cube_API.ReadCollection/{since}/en, keyless) — "
                                       "the release-tracking lane: 263 cubes since 2026-12-01, 28 since 2026-12-16 on "
                                       "probe day, against the 13,329-cube / 24.8 MB monolith the undated collection "
                                       "answers. --since is required (a malformed date answers HTTP 500 "
                                       "'InternalServerError' upstream — the SDK walls it locally). Rows are the slim "
                                       "projection: matrix, label, updated, roles — the upstream item carries the "
                                       "full dimension dump and alternate-format links the face drops.")
    f_cso_c.add_argument("since", help="YYYY-MM-DD — answer every cube updated since this date")

    f_cso_d = v.add_parser("ie_cso_data", parents=[g()],
                           help="Ireland CSO PxStat — one extract as labelled rows",
                           description="One CSO extract as labelled rows (realtime, local execution; PxAPIv1 POST "
                                       "/public/api.restful/PxStat.Data.Cube_API.PxAPIv1/en/{subject}/{product}/"
                                       "{table} — the GET ?query= and the POST body answer byte-identical, so the "
                                       "face POSTs and the URL-length wall never forms). --query VAR=v1,v2 "
                                       "repeatable: named dimensions filter, unnamed ones ride whole. THE "
                                       "SILENT-EMPTY LAW: an unknown value code answers HTTP 200 with an EMPTY "
                                       "extract — the face raises not-found saying so, never reports empty as "
                                       "data. --format json-stat2 (default, 2.0 array indexes) | json-stat (the "
                                       "1.x wrapper, object indexes) | csv — the tokens are CASE-SENSITIVE and "
                                       "'jsonstat' / 'json-stat-2' answer 400 'Validation failed'; --limit/"
                                       "--offset are a LOCAL slice; count is the whole.")
    f_cso_d.add_argument("--subject", required=True, help="Subject id (e.g. 79; listed by ie_cso_subjects)")
    f_cso_d.add_argument("--product", required=True, help="Product id (e.g. FSA; the navigation step "
                                                          "between subject and table)")
    f_cso_d.add_argument("--table", required=True, metavar="MATRIX",
                         help="Table id = matrix code (e.g. PFSA01; listed by ie_cso_tables)")
    f_cso_d.add_argument("--query", dest="query", action="append", required=True, metavar="VAR=CODE[,CODE...]",
                         help="Selection of one dimension, repeatable (query[].code/selection.values): "
                              "e.g. STATISTIC=PFSA01C01,TLIST(A1)=2023,2024")
    f_cso_d.add_argument("--format", default="json-stat2", help="Response format this face parses: "
                                                                "json-stat2 (default), json-stat, csv")
    f_cso_d.add_argument("--limit", type=int, default=500, help="Local row slice (max 20000; default 500)")
    f_cso_d.add_argument("--offset", type=int, default=0, help="Local row offset (default 0)")

    f_cso_m = v.add_parser("ie_cso_metadata", parents=[g()],
                           help="Ireland CSO PxStat — one table's JSON-stat 2.0 metadata",
                           description="One CSO table's JSON-stat 2.0 metadata (realtime, local execution; GET "
                                       "/public/api.restful/PxStat.Data.Cube_API.ReadMetadata/{matrix}/en, keyless) — "
                                       "dimensions with roles and value codes, the note footnotes, the extension "
                                       "minus the contact person (THE CONTACT-STRIPPING LAW: extension.contact "
                                       "carries a name, email and phone — never projected). --matrix is positional; "
                                       "the table id IS the matrix code.")
    f_cso_m.add_argument("matrix", help="Table id = matrix code (e.g. PFSA01)")
    f_cso_m.add_argument("--values-limit", dest="values_limit", type=int, default=100,
                         help="Value codes listed per dimension (max 5000; default 100)")

    f_cso_s = v.add_parser("ie_cso_subjects", parents=[g()],
                           help="Ireland CSO PxStat — the subject list (JSON-RPC navigation)",
                           description="The CSO PxStat subject list (realtime, local execution; POST "
                                       "/public/api.jsonrpc, PxStat.System.Navigation.Subject_API.Read, keyless) — "
                                       "107 subjects with their theme and product count. THE "
                                       "NAVIGATION-FILTER-IGNORED LAW: the upstream ignores its own ThmCode "
                                       "parameter (byte-identical answers measured on ThmCode 2 and 7), so the "
                                       "face sends no filter.")
    f_cso_s.add_argument("--theme", default=None, help="LOCAL keyword scan over the theme name after "
                                                       "the fetch (the upstream filter is ignored)")

    f_cso_t = v.add_parser("ie_cso_tables", parents=[g()],
                           help="Ireland CSO PxStat — the live tables of one product",
                           description="The live CSO tables of one product (realtime, local execution; PxAPIv1 GET "
                                       "/public/api.restful/PxStat.Data.Cube_API.PxAPIv1/en/{subject}/{product}, "
                                       "keyless) — the documented lane that emulates Statistics Sweden's "
                                       "navigation: subjects -> products -> tables -> metadata -> data. An unknown "
                                       "subject or product answers 404 'NotFound' (8 bytes).")
    f_cso_t.add_argument("--subject", required=True, help="Subject id (e.g. 79, 3; listed by ie_cso_subjects)")
    f_cso_t.add_argument("--product", required=True, help="Product id (e.g. FSA, HVDIND)")

    f6 = v.add_parser("ilo_stat_indicator", parents=[g()],
                      help="ILOSTAT indicator for one country",
                      description="ILOSTAT indicator for one country (realtime, local execution; /data/indicator/; the format flag is the query parameter format=json — a path suffix is a 400/404; --ref-area (ISO-3) is required — the world-wide answer is orders of magnitude bigger; --time-from / --time-until are the upstream timefrom / timeto bounds — the upstream spells the upper bound 'timeto' and silently ignores 'timeuntil'; the urllib channel is the working one on this host — the curl stack answers an empty 200)")
    f6.add_argument("--indicator", required=True, help="ILOSTAT indicator code (e.g. EMP_TEMP_SEX_ECO_NB_A)")
    f6.add_argument("--ref-area", dest="ref_area", required=True, help="Country ISO-3 code (e.g. USA)")
    f6.add_argument("--time-from", dest="time_from", default=None, help="Year window start (upstream param: timefrom)")
    f6.add_argument("--time-until", dest="time_until", default=None, help="Year window end (upstream param: timeto)")
    f6.add_argument("--sex", default=None, help="Sex dimension filter (upstream param: sex)")
    f6.add_argument("--classif", default=None, help="Classification dimension filter (upstream param: classif1)")
    f6.add_argument("--source", default=None, help="Source filter (upstream param: source)")

    f7 = v.add_parser("imf_sdmx_series", parents=[g()],
                      help="IMF SDMX series — SDMX 2.1 generic-CSV channel",
                      description="IMF SDMX series (realtime, local execution; /external/sdmx/2.1/data/{flow}/{COUNTRY.INDICATOR[.FREQUENCY]}, the SDMX 2.1 generic-CSV channel; --country AND --indicator are both required — the country-only key is the multi-megabyte wall; the key shape fits the WEO/GDD/CPI family, NOT UNFCCC whose dimensions insert INDUSTRY/GAS_TYPE before the indicator; --start / --end are the upstream startPeriod / endPeriod bounds; OBS_VALUE carries the true value — SCALE is only a display hint)")
    f7.add_argument("--flow", required=True, help="IMF dataflow id (e.g. WEO, GDD, CPI)")
    f7.add_argument("--country", required=True, help="Country code as the dataflow spells it (ISO-3 in WEO/GDD, e.g. USA)")
    f7.add_argument("--indicator", required=True, help="Indicator code (e.g. NGDP_RPCH = real GDP growth)")
    f7.add_argument("--frequency", default=None, help="Optional trailing key dimension (e.g. A)")
    f7.add_argument("--start", default=None, help="Period window start (upstream param: startPeriod)")
    f7.add_argument("--end", default=None, help="Period window end (upstream param: endPeriod)")

    # —— 0.3.116 E50 (dictionary slot: no_norges_bank_data < no_norges_bank_dataflow < no_norges_bank_dataflows < no_ssb_code_lists) ——
    f_nb_d = v.add_parser("no_norges_bank_data", parents=[g()],
                          help="Norges Bank — observations of a dataflow, as rows",
                          description="Observations of a Norges Bank dataflow " + "(realtime, local execution; keyless — " + "/api/data/{flow}/{key}?format=csvdata). "
                                      "--flow positional, --key optional (a segment * or empty = every value; no key = "
                                      "the whole flow, legal and fast here). THE FORMAT-PARAM LAW: format= decides "
                                      "the representation and the Accept header is ignored. THE EMPTY-404 LAW: an "
                                      "empty result answers 404 — the face tells it from an unknown flow through the "
                                      "catalogue. --limit / --offset are a LOCAL slice; count is the whole answer.")
    f_nb_d.add_argument("flow", help="Dataflow id (e.g. EXR, IR; listed by no_norges_bank_dataflows)")
    f_nb_d.add_argument("key", nargs="?", default=None, help="Dot-separated dimension codes (e.g. B.EUR.NOK.SP); omit for every series")
    f_nb_d.add_argument("--start", default=None, metavar="PERIOD", help="Window start (upstream param: startPeriod)")
    f_nb_d.add_argument("--end", default=None, metavar="PERIOD", help="Window end (upstream param: endPeriod)")
    f_nb_d.add_argument("--first-n", dest="first_n", type=int, default=None, metavar="N", help="First N observations (upstream param: firstNObservations)")
    f_nb_d.add_argument("--last-n", dest="last_n", type=int, default=None, metavar="N", help="Last N observations (upstream param: lastNObservations)")
    f_nb_d.add_argument("--limit", type=int, default=500, help="Local row slice (max 20000; default 500)")
    f_nb_d.add_argument("--offset", type=int, default=0, help="Local row offset (default 0)")

    f_nb_s = v.add_parser("no_norges_bank_dataflow", parents=[g()],
                          help="Norges Bank — one dataflow's structure (dimensions and codelists)",
                          description="One Norges Bank dataflow's structure " + "(realtime, local execution; keyless — " + "/api/dataflow/NB/{flow}/{version}?references=children&format=sdmx-json): "
                                      "the dimensions in key order with the codelist each draws on, the attributes; "
                                      "the version comes from the catalogue row (it is not always 1.0). --codes "
                                      "DIM[,DIM] fetches those codelists one call each (references=descendants "
                                      "returns them as empty stubs). --flow is positional.")
    f_nb_s.add_argument("flow", help="Dataflow id (e.g. EXR)")
    f_nb_s.add_argument("--codes", action="append", default=None, metavar="DIM[,DIM...]",
                        help="Fetch the codes of these dimensions (repeatable), e.g. FREQ,BASE_CUR")
    f_nb_s.add_argument("--values-limit", dest="values_limit", type=int, default=100,
                        help="Codes listed per fetched codelist (max 5000; default 100)")

    f_nb_f = v.add_parser("no_norges_bank_dataflows", parents=[g()],
                          help="Norges Bank — the dataflow catalogue",
                          description="Norges Bank's dataflow catalogue " + "(realtime, local execution; keyless — " + "/api/dataflow/ALL?format=sdmx-json): every flow "
                                      "with its English and Norwegian names and the DataStructure it uses (24 on "
                                      "2026-12-17). --search is a LOCAL keyword scan; --limit / --offset a local slice.")
    f_nb_f.add_argument("--search", default=None, metavar="TEXT", help="Local keyword scan over the flow id and names")
    f_nb_f.add_argument("--limit", type=int, default=50, help="Local slice (max 20000; default 50)")
    f_nb_f.add_argument("--offset", type=int, default=0, help="Local slice offset (default 0)")

    # —— 0.3.114 E48 (dictionary slot: imf_sdmx_series < no_ssb_code_lists < no_ssb_tables <
    # no_ssb_tables_data < no_ssb_tables_metadata < oecd_sdmx_dataflows; jurisdiction NO) ——
    f_nsb_cl, f_nsb_tab, f_nsb_dat, f_nsb_met = _px_parsers(
        v, g, "no_ssb", "Statistics Norway's Statbank Norway", ("no", "en"), "14710",
        "data.ssb.no/api/pxwebapi/v2; developed with Statistics Sweden and launched autumn 2025; "
        "one extract holds at most 800,000 cells and the stated ceiling is 30 queries a minute per IP; "
        "the office asks to avoid 07:55-08:15, the minutes after the 08:00 release")

    # —— 0.3.108 E42 (dictionary slot: oecd_sdmx_dataflows < oecd_sdmx_series — the catalogue
    # the series face's --flow catalog form comes from; jurisdiction GLOBAL) ——
    f_oecd0 = v.add_parser("oecd_sdmx_dataflows", parents=[g()],
                           help="OECD SDMX dataflow catalogue — every series family, one payload, local agency / keyword filters",
                           description="OECD SDMX dataflow catalogue (realtime, local execution; /public/rest/dataflow/all/all/latest?detail=allstubs — SDMX-JSON stubs, 1557 dataflows over 52 agencies on probe day; THE FIXED-WINDOW LAW: one fixed URL, and --agency / --search / --limit / --offset are all local filters over the fetched index; THE ACCEPT LAW: under a plain application/json this host answers SDMX-XML, so the call carries the SDMX-JSON structure Accept; THE TWO-BACKEND LAW: the upstream answers the route from two generators (schema 1.0.0 with isFinal, schema 2.0.0 with a NonFinalArtefact annotation) and both are read; each row's flow_ref is the catalog form oecd_sdmx_series --flow takes (agency,DSD@DF,version) and every OECD id is the DSD@DF spelling — the external references the catalogue lists beside them (ESTAT, IAEG-SDGs) carry plain ids and are catalogue entries only; the answer's agencies map lists the agency ids with their counts)")
    f_oecd0.add_argument("--agency", default=None,
                         help="Local exact filter on the issuing agency id (e.g. OECD.SDD.NAD, OECD.CTP.TPS — the agencies map of the answer lists them)")
    f_oecd0.add_argument("--search", default=None, help="Local keyword scan over id + name (case-insensitive substring, e.g. 'employment')")
    f_oecd0.add_argument("--limit", type=int, default=50, help="Local page size after the agency / search filters (>=1, default 50)")
    f_oecd0.add_argument("--offset", type=int, default=0, help="Local page offset (>=0)")

    f8 = v.add_parser("oecd_sdmx_series", parents=[g()],
                      help="OECD SDMX series — SDMX generic-CSV channel",
                      description="OECD SDMX series (realtime, local execution; /public/rest/data/{flow}/{key}/all, the SDMX generic-CSV channel; --flow takes the CATALOG form agency,DSD@DF[,version] — the bare DF spelling answers 404 \"Could not find Dataflow and/or DSD\"; --key is dot-separated with EXACTLY one segment per DSD dimension and an EMPTY segment as the wildcard — the segment count is validated against the DSD structure before the data call, so the short-key 403 (\"expecting 12 got 6\") never forms; --start / --end are the upstream startPeriod / endPeriod bounds; the whole service is keyless — the 2026-11-02 'needs a key' ruling was a request-form misdiagnosis)")
    f8.add_argument("--flow", required=True, help="OECD dataflow in catalog form (e.g. OECD.ECO.MAD,DSD_EO@DF_EO,1.5 = Economic Outlook 119; OECD.SDD.NAD,DSD_NAAG@DF_NAAG_I,1.0 = national accounts GDP chapter)")
    f8.add_argument("--key", required=True, help="Dot-separated series key, one segment per DSD dimension, empty = wildcard (e.g. DEU.. for DSD_EO = Germany, all measures, all frequencies)")
    f8.add_argument("--start", default=None, help="Period window start (upstream param: startPeriod)")
    f8.add_argument("--end", default=None, help="Period window end (upstream param: endPeriod)")

    # —— 0.3.98 E35 (slots: oecd_sdmx_series < ons_datasets < statcan_tables < un_comtrade_trade) ——
    f_ons = v.add_parser("ons_datasets", parents=[g()],
                         help="ONS (UK) dataset catalogue — detail card or local keyword scan",
                         description="The ONS datasets API catalogue (realtime, local execution; api.beta.ons.gov.uk/v1/datasets; THE ROBOTS-4XX LAW: robots.txt answers 404 and RFC 9309 treats an unreachable robots as NO restrictions; THE DEAD-SEARCH LAW: the upstream ?search= parameter is DECORATIVE — measured byte-identical lists 2026-12-08 — so it is never sent and --search is a LOCAL case-insensitive scan over title/description/id/keywords on the fetched page; THE ONE-PAGE CATALOGUE LAW: 339 datasets on probe day — limit=1000 holds the whole catalogue, limit=5000 answers 400 (the local cap); upstream honors limit/offset with the envelope {items, count, offset, limit, total_count}; --id answers the detail card verbatim: contacts/methodologies/qmi/related_datasets/links with the latest-version pointer)")
    f_ons.add_argument("--id", default=None, help="Dataset id for the detail card lane (e.g. wellbeing-quarterly; exclusive with --search)")
    f_ons.add_argument("--search", default=None, help="Local keyword scan over the fetched page (e.g. 'labour market')")
    f_ons.add_argument("--limit", type=int, default=100, help="Upstream page size (1-1000; 1000 holds the whole catalogue)")
    f_ons.add_argument("--offset", type=int, default=0, help="Upstream offset (beyond the end answers an empty page)")

    # —— 0.3.114 E48 (dictionary slot: ons_datasets < se_scb_code_lists < se_scb_tables <
    # se_scb_tables_data < se_scb_tables_metadata < statcan_tables; jurisdiction SE) ——
    f_scb_cl, f_scb_tab, f_scb_dat, f_scb_met = _px_parsers(
        v, g, "se_scb", "Statistics Sweden's Statistical Database", ("en", "sv"), "TAB6596",
        "statistikdatabasen.scb.se/api/v2 — not api.scb.se, which serves v1; launched October 2025 and "
        "to replace v1; one extract holds at most 150,000 cells and the stated ceiling is 30 calls "
        "per 10 seconds per IP; without a language parameter the API answers in Swedish")

    f_st = v.add_parser("statcan_tables", parents=[g()],
                        help="Statistics Canada table bundle — metadata card + data head slice, in-memory zip",
                        description="The Statistics Canada table bundle (realtime, local execution; www150.statcan.gc.ca/n1/tbl/csv/{table}-eng.zip downloaded through the bytes channel and parsed in memory; THE ZIP-ONLY LAW: robots on this host has no root disallow and the wildcard group bans extension paths /*.csv$ /*.txt$ but NOT .zip — the face constructs only the -eng.zip URL, never a naked csv/txt one; THE CRAWL-DELAY LAW: Crawl-delay 2 -> 0.5 rps pinned, concurrency 1; --table is the product id, 8 digits (14100287) or the dd-dd-dddd-dd form (33-10-0377-01); the answer carries the FULL _MetaData.csv card (cube title/CANSIM/frequency/coverage, dimensions, member counts + a sample, symbol legend, survey/subjects/notes) plus a $rows HEAD SLICE of the data CSV — THE STREAM LAW: the data member can reach 1.18GB / 5.5M rows and is streamed, never expanded, and its row total is never claimed; bulk rides the harvest line; 522 answers are Cloudflare transients the retry band covers)")
    f_st.add_argument("--table", required=True, help="Statistics Canada product id (8 digits, e.g. 14100287, or dd-dd-dddd-dd, e.g. 33-10-0377-01)")
    f_st.add_argument("--rows", type=int, default=20, help="Data CSV head slice rows (max 200; 0 = metadata card only)")

    f9 = v.add_parser("un_comtrade_trade", parents=[g()],
                      help="UN Comtrade trade mirror, public preview",
                      description="UN Comtrade trade mirror, public preview (realtime, local execution; /public/v1/preview/{type}/{freq}/{cl}; --reporter / --partner take an ISO-3 code or the numeric area code — the ISO3 is translated through the area reference, whose historical and duplicate rows make a naive map wrong (USA = 842, not 840 or 841); --period 2023 / 202301; --cmd is the commodity code (comma list, TOTAL = all goods); --flow X / M / 'X,M'; the preview answers at most 500 records)")
    f9.add_argument("--reporter", required=True, help="Reporting country: ISO-3 (e.g. USA) or the numeric area code")
    f9.add_argument("--period", required=True, help="Period (e.g. 2023 or 202301)")
    f9.add_argument("--partner", default=None, help="Partner area: ISO-3 or numeric code (0 / W00 = the World aggregate)")
    f9.add_argument("--cmd", default=None, help="Commodity code, comma list allowed (default TOTAL = all goods)")
    f9.add_argument("--flow", default=None, help="Trade flow: X (export), M (import), 'X,M'")
    f9.add_argument("--type-code", dest="type_code", default="C", help="Path segment: commodity type (C)")
    f9.add_argument("--freq-code", dest="freq_code", default="A", help="Path segment: frequency (A = annual)")
    f9.add_argument("--cl-code", dest="cl_code", default="HS", help="Path segment: classification (HS)")
    f9.add_argument("--max-records", dest="max_records", type=int, default=500,
                    help="Records per call (upstream param: maxRecords; 1-500)")
    f9.add_argument("--partner2", default=None, help="Second partner area (upstream param: partner2Code)")
    f9.add_argument("--customs", default=None, help="Customs regime (upstream param: customsCode)")
    f9.add_argument("--mot", default=None, help="Mode of transport (upstream param: motCode)")

    f10 = v.add_parser("unsd_sdg_indicators", parents=[g()],
                       help="UNSD SDG indicator catalog — 251 indicators over the 17 goals",
                       description="UNSD SDG indicator catalog (realtime, local execution; /Indicator/List — 251 indicators over the 17 goals, each row carrying its series codes (713 in total) nested inside; the upstream answers the whole catalog in one payload — --page / --per-page slice it locally and --search is a LOCAL keyword scan over the whole catalog, never an upstream filter)")
    f10.add_argument("--page", type=int, default=1, help="Local page slice (the upstream payload is whole)")
    f10.add_argument("--per-page", dest="per_page", type=int, default=50, help="Local page size (1-500)")
    f10.add_argument("--search", default=None, help="Local keyword scan (code / description / series codes)")

    f11 = v.add_parser("unsd_sdg_series", parents=[g()],
                       help="UNSD SDG series observations — series granularity only",
                       description="UNSD SDG series observations (realtime, local execution; /Series/Data?seriesCode= — series granularity only: the whole-indicator endpoint is a 3.2M-row wall that is never formed; --geo is a LOCAL filter over the fetched page matching the geoAreaCode or geoAreaName — the upstream 'area' parameter is DECORATIVE, byte-identical with and without it; --time is the upstream timePeriod filter, the one upstream filter that works on this endpoint)")
    f11.add_argument("--series", required=True, help="SDG series code (e.g. SI_POV_DAY1, DC_ODA_POVLG — list them with unsd_sdg_indicators)")
    f11.add_argument("--geo", default=None, help="Local geo filter: geoAreaCode or geoAreaName, case-insensitive (e.g. 842, China)")
    f11.add_argument("--time", default=None, help="Period filter (upstream param: timePeriod, e.g. 2020)")
    f11.add_argument("--page", type=int, default=1, help="Page number (upstream param: page)")
    f11.add_argument("--page-size", dest="page_size", type=int, default=100,
                     help="Rows per page (upstream param: pageSize; 1-1000)")


    # —— 0.3.116 E50 (dictionary slot: us_treasury_data < us_treasury_tables < wb_countries) ——
    # —— 0.3.120 E54 O*NET occupational database (dictionary slot: us_onet_database <
    # us_treasury_* — 'o'<'t'; the csv bundle variant of ten published formats; CC BY 4.0 declared
    # twice in band — licence page + JSON-LD license field on the database page) ——
    f_onet = v.add_parser("us_onet_database", parents=[g()],
                          help="The O*NET occupational database bundle (keyless; 47 tables: occupations, tasks, skills, education; CC BY 4.0)",
                          description="The O*NET Resource Center database as one CSV bundle (keyless; "
                                      "db_31_1_csv.zip, 16.2 MB — ten variants are published and this face "
                                      "rides the csv one; THE CSV-VARIANT LAW). Without --table: the table "
                                      "inventory (name, file, bytes, header row). With --table: the table "
                                      "verbatim — the publisher's own mixed-case header names are the row "
                                      "keys (O*NET-SOC Code / Title / Description on occupation_data), "
                                      "values verbatim; --q is a lowercase substring over any column; "
                                      "--fields projects. THE VERSION-IS-ON-THE-PAGE LAW: the version is "
                                      "parsed from the page's own bundle link, never hardcoded; the bundle "
                                      "cache key carries the version (7-day TTL), so a quarterly bump is a "
                                      "fresh fetch, not a stale answer. Licence: cc-by-4.0 declared twice "
                                      "in band (the licence page and the database page's JSON-LD license "
                                      "field)")
    f_onet.add_argument("--table", default=None, help="Bundle table, snake case (e.g. occupation_data, task_statements, software_skills; default = the table inventory)")
    f_onet.add_argument("--q", default=None, help="Lowercase substring over ANY column (whole-table scan)")
    f_onet.add_argument("--fields", default=None, help="Comma list of columns to project (default = the table's own columns verbatim)")
    f_onet.add_argument("--limit", type=int, default=20, help="Rows to return (default 20, cap 1000)")
    f_onet.add_argument("--offset", type=int, default=0, help="Row offset over MATCHED rows (default 0)")
    f_onet.add_argument("--count", action="store_true", help="Full scan for rows_total")
    f_ust_d = v.add_parser("us_treasury_data", parents=[g()],
                           help="U.S. Treasury Fiscal Data — one table: filters, columns, sort, paging",
                           description="One U.S. Treasury Fiscal Data table " + "(realtime, local execution; keyless — " + "/services/api/fiscal_service{endpoint}): "
                                       "--table is the catalogue's endpoint path or its unique tail (debt_to_penny). "
                                       "--filter field:operator:value (repeatable; AND) with eq / gt / gte / lt / lte / "
                                       "in:(a,b); --fields projects columns; --sort orders them. THE ONE-WALL LAW: "
                                       "every invalid request upstream answers the same 404, so the table, the page "
                                       "bounds (size 1-10000, number from 1) and the filter grammar are walled before "
                                       "the wire; THE SILENT-BAD-DATE LAW: an impossible date answers 200 with zero "
                                       "rows. Every value is a string and travels with its labels and data types.")
    f_ust_d.add_argument("table", help="Endpoint path (/v2/accounting/od/debt_to_penny) or unique tail (debt_to_penny)")
    f_ust_d.add_argument("--filter", action="append", default=None, metavar="FIELD:OP:VALUE",
                         help="Filter, repeatable (upstream param: filter) — e.g. record_date:gte:2026-10-01")
    f_ust_d.add_argument("--fields", default=None, metavar="COL[,COL...]", help="Columns to return (upstream param: fields)")
    f_ust_d.add_argument("--sort", default=None, metavar="[-]COL[,-COL...]", help="Sort, - prefix = descending (upstream param: sort) — write it joined: --sort=-record_date "
                             "(a detached -record_date reads as an option)")
    f_ust_d.add_argument("--page-size", dest="page_size", type=int, default=100, help="Rows per page, 1-10000 (upstream param: page[size]; default 100)")
    f_ust_d.add_argument("--page-number", dest="page_number", type=int, default=1, help="Page from 1 (upstream param: page[number])")

    f_ust_t = v.add_parser("us_treasury_tables", parents=[g()],
                           help="U.S. Treasury Fiscal Data — the endpoint catalogue (frozen)",
                           description="The U.S. Treasury Fiscal Data endpoint catalogue — 184 endpoints in 53 datasets, "
                                       "FROZEN on 2026-12-17 from the publisher's own List of Endpoints (offline, no wire "
                                       "call). THE ENUMERATE-FIRST LAW: names are enumerated, never guessed. --search / "
                                       "--dataset are local filters; the endpoint column is what us_treasury_data --table "
                                       "takes.")
    f_ust_t.add_argument("--search", default=None, metavar="TEXT", help="Local keyword scan over dataset, table, endpoint and description")
    f_ust_t.add_argument("--dataset", default=None, metavar="TEXT", help="Local filter on the dataset name")
    f_ust_t.add_argument("--limit", type=int, default=50, help="Local slice (max 20000; default 50)")
    f_ust_t.add_argument("--offset", type=int, default=0, help="Local slice offset (default 0)")

    f12 = v.add_parser("wb_countries", parents=[g()],
                       help="World Bank country reference — ISO3/ISO2/region/income level",
                       description="World Bank country reference (realtime, local execution; /v2/country; ISO3 / ISO2 / region / income level / lending type / coordinates — the income band is the buyer-screen dimension; the 296 entries include the aggregate regions)")
    f12.add_argument("--page", type=int, default=1, help="Page number (upstream param: page)")
    f12.add_argument("--per-page", dest="per_page", type=int, default=100,
                     help="Rows per page (upstream param: per_page; 1-1000)")

    f13 = v.add_parser("wb_ids_indicators", parents=[g()],
                       help="World Bank International Debt Statistics catalog — 577 indicators",
                       description="World Bank International Debt Statistics catalog (realtime, local execution; /v2/indicator with source pinned to 6 = IDS — 577 indicators in seven debt families: DOD stocks / INT interest / AMT disbursements / DIS / NFL net flows / NTR / TDS service plus the balance-of-payments mirrors; the per-page default 600 holds the whole catalog in one page; the VALUES of the DT.* codes are served by wb_wdi_values WITHOUT a source parameter — the value endpoint breaks with source=6 and the API silently falls back to sourceid 2)")
    f13.add_argument("--page", type=int, default=1, help="Page number (upstream param: page)")
    f13.add_argument("--per-page", dest="per_page", type=int, default=600,
                     help="Rows per page (upstream param: per_page; 1-1000; 600 = the whole catalog)")
    f13.add_argument("--search", default=None, help="Local keyword scan over the page (code / name / organization)")

    f14 = v.add_parser("wb_wdi_indicators", parents=[g()],
                       help="World Bank indicator catalog — source 2 = WDI",
                       description="World Bank indicator catalog (realtime, local execution; /v2/indicator?source=; source 2 = WDI — without it the catalog is every World Bank source at once (29,544 rows); --search is a LOCAL keyword scan over the returned page, not an upstream filter)")
    f14.add_argument("--source", default=2, help="World Bank source id (2 = WDI, the default)")
    f14.add_argument("--page", type=int, default=1, help="Page number (upstream param: page)")
    f14.add_argument("--per-page", dest="per_page", type=int, default=500,
                     help="Rows per page (upstream param: per_page; 1-1000)")
    f14.add_argument("--search", default=None, help="Local keyword scan over the page (code / name / organization)")

    f15 = v.add_parser("wb_wdi_values", parents=[g()],
                       help="World Bank WDI indicator values",
                       description="World Bank WDI indicator values (realtime, local execution; /v2/country/{country}/indicator/{indicator}; country = ISO3, several codes joined by ';'; ONE indicator code per call — the upstream rejects several codes in one call (\"120 Invalid value\"); date = YYYY or YYYY:YYYY; a missing observation is null, never fabricated)")
    f15.add_argument("--country", required=True, help="ISO3 country code (e.g. CHN; several codes may be joined by ';')")
    f15.add_argument("--indicator", required=True, help="WDI indicator code (e.g. NY.GDP.MKTP.CD, or a DT.* IDS code — WITHOUT --source)")
    f15.add_argument("--date", default=None, help="Year or year window (upstream param: date; 'YYYY' or 'YYYY:YYYY')")
    f15.add_argument("--per-page", dest="per_page", type=int, default=100,
                     help="Rows per page (upstream param: per_page; 1-1000)")

    f16 = v.add_parser("who_xmart_indicators", parents=[g()],
                       help="WHO xMart indicator directory — 1,561 indicators",
                       description="WHO xMart indicator directory (realtime, local execution; IND_DIRECTORY_WIDE — 1,561 indicators, each row carrying IND_URI_API (the per-indicator API diameter) and IND_URI_WEB; --filter is the raw upstream OData $filter; --search is a LOCAL keyword scan over the returned page)")
    f16.add_argument("--filter", default=None, help="Raw upstream OData $filter (e.g. \"IND_NAME eq 'TB_ppm_enrol_tx_prct'\")")
    f16.add_argument("--top", type=int, default=500, help="Page size (upstream param: $top; 1-5000)")
    f16.add_argument("--skip", type=int, default=0, help="Offset (upstream param: $skip)")
    f16.add_argument("--search", default=None, help="Local keyword scan over the page (name / unit / web URI)")

    f17 = v.add_parser("who_xmart_values", parents=[g()],
                       help="WHO xMart indicator observations",
                       description="WHO xMart indicator observations (realtime, local execution; DATA_/{entity set}; the entity set is resolved from the directory row's IND_URI_API — when several entity sets carry the same indicator name the candidate list is NOT auto-picked, pass --entity-set; --geo takes an ISO-3 country (translated through REF_GEO_WIDE into the M49 code) or a raw M49 code; --year is the DIM_TIME string value)")
    f17.add_argument("--indicator", required=True, help="Indicator code (e.g. TB_ppm_enrol_tx_prct)")
    f17.add_argument("--geo", default=None, help="Country: ISO-3 (e.g. PAK) or the raw M49 code")
    f17.add_argument("--year", default=None, help="Observation year (DIM_TIME, a string value)")
    f17.add_argument("--entity-set", dest="entity_set", default=None,
                     help="WHO entity set (e.g. RELAY_TBPPM) — resolved from the directory when omitted")
    f17.add_argument("--top", type=int, default=500, help="Page size (upstream param: $top; 1-5000)")
    f17.add_argument("--skip", type=int, default=0, help="Offset (upstream param: $skip)")


FLAT = {
    # economy (0.3.23 + 0.3.24 + 0.3.26): the country-level denominator layer — macro indicators,
    # reference rates, official statistics and the trade mirror (upstream param names verbatim
    # + our defaults; lambdas only shuttle names across namespaces)
    # 0.3.98 E35 (abs_sdmx alphabetical head; cbs_odata bls<cbs<comext; ons/statcan oecd<ons<statcan<un)
    "abs_sdmx": lambda a: {"search": a.search, "limit": a.limit, "offset": a.offset},
    # 0.3.104 E38 (alphabetical slots: abs_sdmx < au_aemo_price_demand < au_nemweb_current < bis_sdmx_series)
    "au_aemo_price_demand": lambda a: {"month": a.month, "region": a.region,
                                       "limit": a.limit, "offset": a.offset},
    "au_nemweb_current": lambda a: {"folder": a.folder, "limit": a.limit, "offset": a.offset},
    # 0.3.116 E50 (be_statbel_datasets)
    "be_statbel_datasets": lambda a: {"search": a.search, "format": a.format, "theme": a.theme, "limit": a.limit, "offset": a.offset},
    "bis_sdmx_series": lambda a: {"flow": a.flow, "key": a.key, "start": a.start, "end": a.end},
    "bls_series": lambda a: {"series": a.series, "start_year": a.start_year, "end_year": a.end_year},
    "ca_jobbank_postings_bulk": lambda a: {"month": a.month, "language": a.language, "limit": a.limit, "offset": a.offset},
    "cbs_odata": lambda a: {"table": a.table, "rows": a.rows},
    "comext_flows": lambda a: {"reporter": a.reporter, "partner": a.partner, "product": a.product,
                               "flow": a.flow, "indicators": a.indicators, "time": a.time,
                               "since": a.since, "until": a.until},
    # 0.3.115 E49 (dk_dst_* — the flat values form, positional table on tableinfo)
    "dk_dst_data": lambda a: {"table": a.table, "value_codes": _kv(a.value_codes), "format": a.format,
                              "lang": a.lang, "limit": a.limit, "offset": a.offset},
    "dk_dst_subjects": lambda a: {"lang": a.lang, "subject": a.subject, "recursive": a.recursive,
                                  "include_tables": a.include_tables, "omit_inactive": a.omit_inactive},
    "dk_dst_tableinfo": lambda a: {"table": a.table, "lang": a.lang, "values_limit": a.values_limit},
    "dk_dst_tables": lambda a: {"lang": a.lang, "subject": a.subject, "past_days": a.past_days,
                                "include_inactive": a.include_inactive},
    # 0.3.116 E50 (ecb_data, ecb_dataflow, ecb_dataflows)
    "ecb_data": lambda a: {"flow": a.flow, "key": a.key, "start": a.start, "end": a.end, "first_n": a.first_n, "last_n": a.last_n, "limit": a.limit, "offset": a.offset},
    "ecb_dataflow": lambda a: {"flow": a.flow, "codes": a.codes, "values_limit": a.values_limit},
    "ecb_dataflows": lambda a: {"search": a.search, "limit": a.limit, "offset": a.offset},
    "ecb_fx_rates": lambda a: {"currency": a.currency, "start": a.start, "end": a.end},
    # 0.3.104 E38 (slot: ecb_fx_rates < elexon_bmrs_dataset < elexon_bmrs_datasets < esco_search)
    "elexon_bmrs_dataset": lambda a: {"dataset": a.dataset, "publish_from": a.publish_from,
                                      "publish_to": a.publish_to,
                                      "settlement_date_from": a.settlement_date_from,
                                      "settlement_date_to": a.settlement_date_to,
                                      "time_from": a.time_from, "time_to": a.time_to,
                                      "settlement_period_from": a.settlement_period_from,
                                      "settlement_period_to": a.settlement_period_to,
                                      "settlement_period": a.settlement_period,
                                      "fuel_type": a.fuel_type, "bm_unit": a.bm_unit,
                                      "boundary": a.boundary, "params": a.param,
                                      "limit": a.limit, "offset": a.offset},
    "elexon_bmrs_datasets": lambda a: {"search": a.search, "limit": a.limit, "offset": a.offset},
    # 0.3.95 E32 ESCO (slot: ecb_fx_rates < esco_search < eurostat_table)
    "esco_search": lambda a: {"text": a.text, "type": a.type, "language": a.language,
                               "limit": a.limit, "offset": a.offset},
    # 0.3.108 E42 Eurostat catalogue pair (slot: eurostat_dataflow < eurostat_dataflows < eurostat_table)
    "eurostat_dataflow": lambda a: {"dataflow": a.dataflow},
    "eurostat_dataflows": lambda a: {"search": a.search, "limit": a.limit, "offset": a.offset},
    "eurostat_table": lambda a: {"table": a.table, "geo": a.geo, "time": a.time,
                                 "dims": a.dim, "since": a.since, "until": a.until,
                                 "lang": a.lang},
    "fred_series": lambda a: {"series": a.series, "start": a.start, "end": a.end},
    "gdelt_lastupdate": lambda a: {},
    # 0.3.115 E49 (ie_cso_* — positional since/matrix on collections/metadata)
    "ie_cso_collections": lambda a: {"since": a.since},
    "ie_cso_data": lambda a: {"subject": a.subject, "product": a.product, "table": a.table,
                              "query": _kv(a.query), "format": a.format,
                              "limit": a.limit, "offset": a.offset},
    "ie_cso_metadata": lambda a: {"matrix": a.matrix, "values_limit": a.values_limit},
    "ie_cso_subjects": lambda a: {"theme": a.theme},
    "ie_cso_tables": lambda a: {"subject": a.subject, "product": a.product},
    "ilo_stat_indicator": lambda a: {"indicator": a.indicator, "ref_area": a.ref_area,
                                     "time_from": a.time_from, "time_until": a.time_until,
                                     "sex": a.sex, "classif": a.classif, "source": a.source},
    "imf_sdmx_series": lambda a: {"flow": a.flow, "country": a.country,
                                  "indicator": a.indicator, "frequency": a.frequency,
                                  "start": a.start, "end": a.end},
    # 0.3.114 E48 (PxWebApi v2: no_ssb_*)
    # 0.3.116 E50 (no_norges_bank_data, no_norges_bank_dataflow, no_norges_bank_dataflows)
    "no_norges_bank_data": lambda a: {"flow": a.flow, "key": a.key, "start": a.start, "end": a.end, "first_n": a.first_n, "last_n": a.last_n, "limit": a.limit, "offset": a.offset},
    "no_norges_bank_dataflow": lambda a: {"flow": a.flow, "codes": a.codes, "values_limit": a.values_limit},
    "no_norges_bank_dataflows": lambda a: {"search": a.search, "limit": a.limit, "offset": a.offset},
    "no_ssb_code_lists": lambda a: {"id": a.id, "lang": a.lang},
    "no_ssb_tables": lambda a: {"query": a.query, "past_days": a.past_days,
                                   "include_discontinued": a.include_discontinued,
                                   "page_number": a.page_number, "page_size": a.page_size, "lang": a.lang},
    "no_ssb_tables_data": lambda a: {"id": a.id, "value_codes": _kv(a.value_codes), "codelists": _kv(a.codelist),
                                        "heading": a.heading, "stub": a.stub, "codes": a.codes,
                                        "limit": a.limit, "offset": a.offset, "lang": a.lang},
    "no_ssb_tables_metadata": lambda a: {"id": a.id, "find": a.find, "values_limit": a.values_limit, "lang": a.lang},
    # 0.3.108 E42 (slot: oecd_sdmx_dataflows < oecd_sdmx_series)
    "oecd_sdmx_dataflows": lambda a: {"agency": a.agency, "search": a.search,
                                      "limit": a.limit, "offset": a.offset},
    "oecd_sdmx_series": lambda a: {"flow": a.flow, "key": a.key, "start": a.start, "end": a.end},
    "ons_datasets": lambda a: {"id": a.id, "search": a.search, "limit": a.limit, "offset": a.offset},
    # 0.3.114 E48 (PxWebApi v2: se_scb_*)
    "se_scb_code_lists": lambda a: {"id": a.id, "lang": a.lang},
    "se_scb_tables": lambda a: {"query": a.query, "past_days": a.past_days,
                                   "include_discontinued": a.include_discontinued,
                                   "page_number": a.page_number, "page_size": a.page_size, "lang": a.lang},
    "se_scb_tables_data": lambda a: {"id": a.id, "value_codes": _kv(a.value_codes), "codelists": _kv(a.codelist),
                                        "heading": a.heading, "stub": a.stub, "codes": a.codes,
                                        "limit": a.limit, "offset": a.offset, "lang": a.lang},
    "se_scb_tables_metadata": lambda a: {"id": a.id, "find": a.find, "values_limit": a.values_limit, "lang": a.lang},
    "statcan_tables": lambda a: {"table": a.table, "rows": a.rows},
    "un_comtrade_trade": lambda a: {"reporter": a.reporter, "period": a.period,
                                    "partner": a.partner, "cmd": a.cmd, "flow": a.flow,
                                    "type_code": a.type_code, "freq_code": a.freq_code,
                                    "cl_code": a.cl_code, "max_records": a.max_records,
                                    "partner2": a.partner2, "customs": a.customs, "mot": a.mot},
    "unsd_sdg_indicators": lambda a: {"page": a.page, "per_page": a.per_page, "search": a.search},
    "unsd_sdg_series": lambda a: {"series": a.series, "geo": a.geo, "time": a.time,
                                  "page": a.page, "page_size": a.page_size},
    # 0.3.116 E50 (us_treasury_data, us_treasury_tables)
    "us_onet_database": lambda a: {"table": a.table, "q": a.q, "fields": a.fields,
                                   "limit": a.limit, "offset": a.offset, "count": a.count},
    "us_treasury_data": lambda a: {"table": a.table, "filters": a.filter, "fields": a.fields, "sort": a.sort, "page_size": a.page_size, "page_number": a.page_number},
    "us_treasury_tables": lambda a: {"search": a.search, "dataset": a.dataset, "limit": a.limit, "offset": a.offset},
    "wb_countries": lambda a: {"page": a.page, "per_page": a.per_page},
    "wb_ids_indicators": lambda a: {"page": a.page, "per_page": a.per_page, "search": a.search},
    "wb_wdi_indicators": lambda a: {"source": a.source, "page": a.page,
                                    "per_page": a.per_page, "search": a.search},
    "wb_wdi_values": lambda a: {"country": a.country, "indicator": a.indicator,
                                "date": a.date, "per_page": a.per_page},
    "who_xmart_indicators": lambda a: {"filter": a.filter, "top": a.top, "skip": a.skip,
                                       "search": a.search},
    "who_xmart_values": lambda a: {"indicator": a.indicator, "geo": a.geo, "year": a.year,
                                   "entity_set": a.entity_set, "top": a.top, "skip": a.skip},
}


# 0.3.10 jurisdiction chapter: face -> jurisdiction (default = the issuing authority's
# jurisdiction; institutions covering global phenomena = GLOBAL; vocabulary = ISO-3166 alpha-2
# + EU + GLOBAL) —— merged by the root cli.py into _JURISDICTION
COUNTRY = {
    # 0.3.98 E35: abs AU / cbs NL / ons GB / statcan CA
    "abs_sdmx": "AU",
    # 0.3.104 E38: au_aemo / au_nemweb = AU; elexon_bmrs = GB
    "au_aemo_price_demand": "AU",
    "au_nemweb_current": "AU",
    # 0.3.116 E50 (slot: be_statbel_datasets)
    "be_statbel_datasets": "BE",
    "bis_sdmx_series": "GLOBAL",
    "bls_series": "US",
    "ca_jobbank_postings_bulk": "CA",
    "cbs_odata": "NL",
    "comext_flows": "EU",
    # 0.3.115 E49 (slot: dk_dst_* — DK jurisdiction)
    "dk_dst_data": "DK",
    "dk_dst_subjects": "DK",
    "dk_dst_tableinfo": "DK",
    "dk_dst_tables": "DK",
    # 0.3.116 E50 (slot: ecb_data, ecb_dataflow, ecb_dataflows)
    "ecb_data": "EU",
    "ecb_dataflow": "EU",
    "ecb_dataflows": "EU",
    "ecb_fx_rates": "EU",
    "elexon_bmrs_dataset": "GB",
    "elexon_bmrs_datasets": "GB",
    # 0.3.95 E32 ESCO (slot: ecb_fx_rates < esco_search < eurostat_table — EU jurisdiction)
    "esco_search": "EU",
    # 0.3.108 E42 (slot: eurostat_dataflow < eurostat_dataflows < eurostat_table — EU jurisdiction)
    "eurostat_dataflow": "EU",
    "eurostat_dataflows": "EU",
    "eurostat_table": "EU",
    "fred_series": "US",
    "gdelt_lastupdate": "GLOBAL",
    # 0.3.115 E49 (slot: ie_cso_* — IE jurisdiction)
    "ie_cso_collections": "IE",
    "ie_cso_data": "IE",
    "ie_cso_metadata": "IE",
    "ie_cso_subjects": "IE",
    "ie_cso_tables": "IE",
    "ilo_stat_indicator": "GLOBAL",
    "imf_sdmx_series": "GLOBAL",
    # 0.3.114 E48 (slot: no_ssb_* — NO jurisdiction)
    # 0.3.116 E50 (slot: no_norges_bank_data, no_norges_bank_dataflow, no_norges_bank_dataflows)
    "no_norges_bank_data": "NO",
    "no_norges_bank_dataflow": "NO",
    "no_norges_bank_dataflows": "NO",
    "no_ssb_code_lists": "NO",
    "no_ssb_tables": "NO",
    "no_ssb_tables_data": "NO",
    "no_ssb_tables_metadata": "NO",
    # 0.3.108 E42 (slot: oecd_sdmx_dataflows < oecd_sdmx_series — GLOBAL jurisdiction)
    "oecd_sdmx_dataflows": "GLOBAL",
    "oecd_sdmx_series": "GLOBAL",
    "ons_datasets": "GB",
    # 0.3.114 E48 (slot: se_scb_* — SE jurisdiction)
    "se_scb_code_lists": "SE",
    "se_scb_tables": "SE",
    "se_scb_tables_data": "SE",
    "se_scb_tables_metadata": "SE",
    "statcan_tables": "CA",
    "un_comtrade_trade": "GLOBAL",
    "unsd_sdg_indicators": "GLOBAL",
    "unsd_sdg_series": "GLOBAL",
    # 0.3.116 E50 (slot: us_treasury_data, us_treasury_tables)
    "us_onet_database": "US",
    "us_treasury_data": "US",
    "us_treasury_tables": "US",
    "wb_countries": "GLOBAL",
    "wb_ids_indicators": "GLOBAL",
    "wb_wdi_indicators": "GLOBAL",
    "wb_wdi_values": "GLOBAL",
    "who_xmart_indicators": "GLOBAL",
    "who_xmart_values": "GLOBAL",
}

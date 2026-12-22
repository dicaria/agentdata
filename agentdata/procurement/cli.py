"""procurement cli — domain command-face registration (seventh package, stood up in 0.3.0, born flat — no verb layer).

register(v, g): registers flat commands onto the domain subparser (g = root _leaf_globals factory); FLAT = flat dispatch
table, merged by the root cli for main to use (same shape as the 0.2.6 per-domain split). Face order = lexicographic by
face name (sorting source of truth = the English identifier).
"""
import argparse

def register(v, g):
    # procurement 0.3.0 founding pair (pncp_contracts/co_secop_contracts) + 0.3.6 World Bank + New York State batch
    # (wb_proc/ny_open_data; upstream param names mirrored) — all folded in lexicographically by 0.3.10; 0.3.12 collection
    # round adds the UNGM/NY OGS batch (ungm/ny_open_data) under the same law; 0.3.13 ISO country-prefix machine batch
    # renames pncp_contracts -> br_pncp_contracts and secop_contracts -> co_secop_contracts (provider ids follow the module names)

    f1 = v.add_parser("br_pncp_contracts", parents=[g()],
                      help="Brazil public-procurement contracts (PNCP, keyless)",
                      description="Brazil national procurement contracts (Portal Nacional de Contratações Públicas, "
                                  "keyless): publication-window search over /api/consulta/v1/contratos — every row is "
                                  "buyer CNPJ × supplier CNPJ with the four valor columns; join straight onto the RFB "
                                  "register. data_inicial/data_final (YYYYMMDD or YYYY-MM-DD) and pagina are upstream "
                                  "verbatim (500 rows/page); cnpj_orgao narrows to one buyer. PF (individual) supplier "
                                  "rows carry their identifier and name masked per the PII rule")
    f1.add_argument("--data-inicial", required=True, help="Publication-window start (upstream param: dataInicial; YYYYMMDD or YYYY-MM-DD)")
    f1.add_argument("--data-final", required=True, help="Publication-window end (upstream param: dataFinal)")
    f1.add_argument("--pagina", type=int, default=1, help="Page number (upstream param: pagina, 1-based; 500 rows/page)")
    f1.add_argument("--cnpj-orgao", default=None, help="Buyer CNPJ 14-digit filter (upstream param: cnpjOrgao)")

    # —— 0.3.111 E45 procurement depth (booklets 777 + 781): four developed-economy procurement sources, all folded in lexicographically ——
    fc = v.add_parser("ca_opencanada_ckan", parents=[g()],
                      help="Canada's open-data procurement catalogue (PSPC / CanadaBuys dataset families; keyless)",
                      description="The Government of Canada open data portal's CKAN catalogue (open.canada.ca, "
                                  "keyless): the public procurement dataset families of Public Services and "
                                  "Procurement Canada — CanadaBuys tender notices (12 resources, refreshed daily), "
                                  "CanadaBuys award notices (10, daily), CanadaBuys contract history (24, monthly), "
                                  "the two archived families and the GSIN table — each row a dataset with its "
                                  "licence (Open Government Licence - Canada) and its resource files (CSV / XML / "
                                  "HTML) with URLs. THE CATALOGUE-IS-THE-FACE LAW: the face lists the files and never "
                                  "reads them — the live CanadaBuys CSVs live on canadabuys.canada.ca, whose "
                                  "robots.txt disallows every client but the two search engines. The host asks for "
                                  "Crawl-delay 20, so the SDK sends one request every 20 seconds")
    fc.add_argument("--q", default=None, help="Catalogue search (upstream param: q; default: tender notices)")
    fc.add_argument("--organization", default=None, help="Publisher organization name (upstream param: fq organization:<name>; pwgsc-tpsgc = Public Services and Procurement Canada)")
    fc.add_argument("--sort", default="relevance", choices=["relevance", "modified_desc", "modified_asc", "published_desc"],
                    help="Result order (upstream param: sort; default relevance)")
    fc.add_argument("--limit", type=int, default=20, help="Datasets to return (default 20, cap 100; upstream param: rows)")
    fc.add_argument("--offset", type=int, default=0, help="Offset (upstream param: start)")

    f2 = v.add_parser("co_secop_contracts", parents=[g()],
                      help="Colombia SECOP II electronic contracts (keyless)",
                      description="Colombia SECOP II electronic contracts (datos.gov.co Socrata dataset jbjy-vk9h, "
                                  "keyless): 5.6M+ contracts — buyer NIT × supplier NIT/CC with the valor family; join "
                                  "straight onto the RUES register. where is the raw SoQL $where channel (verbatim "
                                  "pass-through); limit/offset/order mirror $limit/$offset/$order. No total echo — page "
                                  "with offset. Personal-document (Cédula etc.) supplier rows carry their identifier "
                                  "and name masked per the PII rule")
    f2.add_argument("--where", default=None, help="Raw SoQL filter (upstream param: $where; e.g. \"upper(nombre_entidad) like '%%MINISTERIO%%'\")")  # %% escaping: argparse help goes through % interpolation
    f2.add_argument("--limit", type=int, default=20, help="Rows (upstream param: $limit; 1-500 politeness cap)")
    f2.add_argument("--offset", type=int, default=0, help="Row offset (upstream param: $offset; Socrata has no total echo)")
    f2.add_argument("--order", default=None, help="Sort (upstream param: $order; column [ASC|DESC] — no NULLS syntax)")

    fh = v.add_parser("fi_hilma_notices", parents=[g()],
                      help="Hilma, Finland's public procurement notices (keyless search proxy)",
                      description="Hilma, the Finnish national procurement notice service (hankintailmoitukset.fi, "
                                  "keyless): 165,441 notices on 2026-12-16 — contract notices 98,405, contract "
                                  "awards 45,263, prior information 19,255, procurement plans 1,302, "
                                  "modifications 1,016 and national notices 200. --search is the upstream's full-text search (sairaanhoito "
                                  "answers 301), the kind / buyer_id / date-window / value filters are the "
                                  "upstream's own ($filter), paging rides --offset ($skip, ceiling 100,000). An "
                                  "award row names its winners (name + Finnish Business ID); the buyer's "
                                  "business id joins onto the BIS register. Default rows carry the 23-field "
                                  "identity projection; --full adds the descriptions, the lots and the "
                                  "strategic-procurement flags")
    fh.add_argument("--search", default=None, help="Full-text search over the notices (upstream param: search)")
    fh.add_argument("--kind", nargs="+", default=None,
                    choices=["contract_notice", "contract_award", "prior_information", "modification", "procurement_plan",
                             "national_notice"],
                    help="Notice kinds (upstream field mainType: ContractNotices / ContractAwardNotices / PriorInformationNotices / Modification / ProcurementPlan / NationalNotices)")
    fh.add_argument("--buyer-id", dest="buyer_id", default=None, help="Buyer's Finnish Business ID NNNNNNN-N (upstream filter organisationNationalRegistrationNumber; e.g. 3221340-6)")
    fh.add_argument("--small", action="store_true", help="National small-value procurements only (upstream filter isNationalSmallValueProcurement)")
    fh.add_argument("--framework", action="store_true", help="Framework agreements only (upstream filter includesFrameworkAgreement)")
    fh.add_argument("--national", action="store_true", help="National-procedure notices only (upstream filter isNationalProcurement)")
    fh.add_argument("--eu", action="store_true", help="EU-procedure notices only (upstream filter isEuProcurement)")
    fh.add_argument("--min-value", dest="min_value", type=float, default=None, help="Estimated value at least this figure (upstream filter estimatedValue ge)")
    fh.add_argument("--published-from", dest="published_from", default=None, help="Published on or after YYYY-MM-DD (upstream filter datePublished ge)")
    fh.add_argument("--published-to", dest="published_to", default=None, help="Published on or before YYYY-MM-DD (the whole day)")
    fh.add_argument("--deadline-from", dest="deadline_from", default=None, help="Tender deadline on or after YYYY-MM-DD (upstream filter deadline ge) — open tenders")
    fh.add_argument("--sort", default="published_desc", choices=["published_desc", "published_asc", "deadline_asc", "value_desc"],
                    help="Order (upstream param: $orderby; default newest first)")
    fh.add_argument("--full", action="store_true", help="Add the descriptions, buyer address, lots and strategic-procurement flags (57 upstream fields)")
    fh.add_argument("--limit", type=int, default=20, help="Rows to return (default 20, cap 500; upstream param: $top — the upstream caps at 1,000)")
    fh.add_argument("--offset", type=int, default=0, help="Offset (upstream param: $skip; ceiling 100,000)")

    fbc = v.add_parser("fr_boamp_counts", parents=[g()],
                       help="BOAMP notice counts per value — departement, nature, buyer, winner... (keyless)",
                       description="Notice counts for BOAMP, France's official procurement bulletin "
                                  "(1,736,791 notices on 2026-12-16), grouped by one field and ordered by "
                                  "count: by departement, by nature, by buyer (Toulouse Metropole 124 award "
                                  "notices in 2026), by winner (COLAS FRANCE 106)... The same date-window, "
                                  "departement and buyer filters as fr_boamp_ods apply; --by winner counts award "
                                  "notices only. THE AGGREGATION LANE: group_by + count(*) on the publisher's "
                                  "documented OpenDataSoft API (the API host is covered by the human-use API "
                                  "exception — see the fr_boamp_ods description)")
    fbc.add_argument("--by", default="departement",
                    choices=["departement", "nature", "famille", "etat", "perimetre", "contract_type", "procedure", "buyer", "winner"],
                    help="Field to group by (default departement)")
    fbc.add_argument("--departement", nargs="+", default=None, help="INSEE departement codes (e.g. 75 92 974). Departments below 10 are stored by the register without the leading zero, so 01 and 1 both match the same notices; 2A / 2B and 971-988 are accepted")
    fbc.add_argument("--published-from", dest="published_from", default=None, help="Published on or after YYYY-MM-DD (upstream where dateparution)")
    fbc.add_argument("--published-to", dest="published_to", default=None, help="Published on or before YYYY-MM-DD")
    fbc.add_argument("--buyer", default=None, help="Buyer name, substring match (upstream where nomacheteur LIKE)")
    fbc.add_argument("--awards-only", dest="awards_only", action="store_true", help="Count award notices only (notices that name a winner)")
    fbc.add_argument("--limit", type=int, default=100, help="Groups to return (default 100, cap 100; upstream param: limit)")
    fbc.add_argument("--offset", type=int, default=0, help="Group offset (upstream param: offset)")

    fb = v.add_parser("fr_boamp_ods", parents=[g()],
                      help="BOAMP, France's procurement notices — search, filters, paging (keyless)",
                      description="BOAMP, the Bulletin officiel des annonces des marches publics (1,736,791 "
                                  "notices on 2026-12-16; tender notices 1,180,601, award notices 473,657), "
                                  "through the publisher's documented OpenDataSoft API: --q searches the notice "
                                  "object, --buyer / --winner match the buyer and the awarded suppliers, "
                                  "--departement / --famille / --nature and the date windows narrow the corpus, "
                                  "--offset pages inside a 10,000-row window. A row says who bought what from "
                                  "whom — BOAMP carries no contract-value field. The notice form with the buyer's "
                                  "named contact points is never requested (notice_url leads to it). HUMAN-USE "
                                  "API EXCEPTION: the host's robots.txt disallows /api/ for crawlers; this face "
                                  "calls only the API the publisher registers on data.gouv.fr as the official "
                                  "'API BOAMP' (Licence Ouverte) and does no web traversal")
    fb.add_argument("--q", default=None, help="Text search over the notice object (upstream where search(objet, ...))")
    fb.add_argument("--buyer", default=None, help="Buyer name, substring match (upstream where nomacheteur LIKE)")
    fb.add_argument("--winner", default=None, help="Awarded supplier name, substring match (upstream where titulaire LIKE)")
    fb.add_argument("--departement", nargs="+", default=None, help="INSEE departement codes (e.g. 75 92 974). Departments below 10 are stored by the register without the leading zero, so 01 and 1 both match the same notices; 2A / 2B and 971-988 are accepted")
    fb.add_argument("--famille", nargs="+", default=None, choices=["JOUE", "FNS", "MAPA", "DSP", "DIVERS"],
                    help="Notice family: JOUE European-threshold tenders, FNS 90kEUR-to-threshold, MAPA below 90kEUR, DSP public-service delegations, DIVERS")
    fb.add_argument("--nature", nargs="+", default=None,
                    choices=["APPEL_OFFRE", "ATTRIBUTION", "RECTIFICATIF", "INTENTION_CONCLURE", "PRE-INFORMATION", "MODIFICATION", "ANNULATION", "EX_ANTE_VOLONTAIRE", "PERIODIQUE", "AUTRE", "QUALIFICATION"],
                    help="Notice nature: APPEL_OFFRE tender notice, ATTRIBUTION award notice, RECTIFICATIF corrigendum, ...")
    fb.add_argument("--published-from", dest="published_from", default=None, help="Published on or after YYYY-MM-DD (upstream where dateparution)")
    fb.add_argument("--published-to", dest="published_to", default=None, help="Published on or before YYYY-MM-DD")
    fb.add_argument("--deadline-from", dest="deadline_from", default=None, help="Response deadline on or after YYYY-MM-DD (upstream where datelimitereponse) — open tenders")
    fb.add_argument("--awards-only", dest="awards_only", action="store_true", help="Award notices that name a winner only")
    fb.add_argument("--sort", default="published_desc", choices=["published_desc", "published_asc", "deadline_asc", "deadline_desc"],
                    help="Order (upstream param: order_by; default newest first)")
    fb.add_argument("--limit", type=int, default=20, help="Rows to return (default 20, cap 100 — the upstream's page ceiling)")
    fb.add_argument("--offset", type=int, default=0, help="Offset (upstream param: offset; offset + limit must stay within 10,000)")

    # —— 0.3.117 E51: UK Contracts Finder (booklets 763 + 791's queue) — three faces, lexicographic slot fr_boamp_* < gb_cf_* < no_doffin_* ——
    fgc1 = v.add_parser("gb_cf_notice", parents=[g()],
                        help="One Contracts Finder notice — buyer, value, CPV, winners with Companies House numbers (UK; keyless)",
                        description="One published notice of Contracts Finder, the UK's national procurement "
                                    "register (the Cabinet Office, keyless — the API's v2 detail lane): the whole "
                                    "notice (buyer, status, dates, value, CPV codes, regions, suitability flags) "
                                    "plus every award with the winner's name, the per-supplier value and the "
                                    "winner's Companies House number (referenceType COMPANIES_HOUSE). A pre-award "
                                    "notice answers no awards; an unknown id answers not-found (the upstream's "
                                    "HTTP 400 NotFound). The buyer's named contact and the publishing officers' "
                                    "emails are not returned. Take the id from a gb_cf_notices row. Open "
                                    "Government Licence v3.0")
    fgc1.add_argument("--id", required=True, help="Notice GUID (8-4-4-4-12 hex: the id of a gb_cf_notices row)")

    fgc2 = v.add_parser("gb_cf_notices", parents=[g()],
                        help="UK Contracts Finder — keyword search across titles, buyers and suppliers (keyless)",
                        description="Contracts Finder, the UK's national procurement register (the Cabinet "
                                    "Office, keyless), through the site's own keyword search: its session flow "
                                    "(a single-use form token + the session cookie) is replayed statelessly on "
                                    "every call, so the criteria ride the POST and only --page rides the GET. "
                                    "Keywords are REQUIRED and take the site's own grammar verbatim: a space is "
                                    "OR (radio television), a + with no spaces is AND (administration+defence), "
                                    "quotes are a phrase (\"Department of Health\"); they match titles, "
                                    "descriptions, buyers and suppliers. --stage narrows to early_engagement / "
                                    "future_opportunity / opportunity (the default three) or awarded (opt-in — "
                                    "the award notices with their awarded values; \"software\" answered 22,338 on "
                                    "2026-12-18). 20 rows per page; a second identical call is served from a "
                                    "15-minute cache. The host rate-limits its whole site — its ceiling sits "
                                    "between about 15 calls per two minutes (clean) and the bursts it refused "
                                    "(HTTP 429, Retry-After 120) — so the SDK sends one request every ten seconds. "
                                    "Open Government Licence v3.0")
    fgc2.add_argument("--keywords", required=True, help="Keywords (required; the site's grammar verbatim: space = OR, + = AND, quotes = phrase)")
    fgc2.add_argument("--stage", nargs="+", default=None, choices=["early_engagement", "future_opportunity", "opportunity", "awarded"],
                      help="Procurement stage (default: the three pre-award stages; awarded is opt-in)")
    fgc2.add_argument("--page", type=int, default=1, help="Page number, 1-based (20 rows per page)")
    fgc2.add_argument("--limit", type=int, default=20, help="Rows to return (default 20, cap 20 — one upstream page)")

    fgc3 = v.add_parser("gb_cf_ocds_releases", parents=[g()],
                        help="UK Contracts Finder OCDS releases by publication window (keyless)",
                        description="Contracts Finder's OCDS 1.1 releases package (the Cabinet Office, keyless): "
                                    "every release published inside a UTC window — tender, award, awardUpdate, "
                                    "planning — as one row per release with the buyer, the parties (a supplier "
                                    "party id GB-COH-<n> is read into ch_number), the awards and their suppliers, "
                                    "values, CPV code, regions and contract periods. 1-100 releases per call, "
                                    "newest first; walk a window by feeding the returned next_cursor back "
                                    "verbatim (a cursor built any other way answers HTTP 400). The upstream "
                                    "publishes no total — page until next_cursor is null. Give at least one "
                                    "bound: with none, the register answers from now on. Open Government "
                                    "Licence v3.0")
    fgc3.add_argument("--published-from", dest="published_from", default=None, help="Published on or after, UTC instant YYYY-MM-DDThh:mm:ssZ")
    fgc3.add_argument("--published-to", dest="published_to", default=None, help="Published on or before, UTC instant YYYY-MM-DDThh:mm:ssZ")
    fgc3.add_argument("--stage", nargs="+", default=None, choices=["tender", "award", "planning"], help="OCDS stage filter (upstream param: stages)")
    fgc3.add_argument("--limit", type=int, default=100, help="Releases per call (default 100, cap 100 — the upstream's page ceiling)")
    fgc3.add_argument("--cursor", default=None, help="The next_cursor of a previous answer, verbatim")

    fnn = v.add_parser("no_doffin_notice", parents=[g()],
                       help="One DOFFIN notice — winners, tenders received, TED id (Norway; keyless)",
                       description="One notice of DOFFIN, Norway's national procurement register (162,832 "
                                  "notices on 2026-12-16): the notice card carries what a search row has not — "
                                  "awarded (the winners), tenders_received, ted_id, the CPV code family and "
                                  "lots_number. Take the id from a no_doffin_search row. An unknown id answers "
                                  "not-found. The structured e-form with the buyer's named contact points is "
                                  "not returned")
    fnn.add_argument("--id", required=True, help="DOFFIN notice id (e.g. 2024-111295)")

    fns = v.add_parser("no_doffin_search", parents=[g()],
                       help="DOFFIN, Norway's procurement notices — search, facets, paging (keyless)",
                       description="DOFFIN, Norway's national procurement register (162,832 notices on "
                                   "2026-12-16), through the search API its own web application calls: "
                                   "--search is the full-text search (bygg answers 56,488), --status / "
                                   "--notice-type / --contract-nature / --cpv / --location and the "
                                   "published-date window are the register's own facets, --sort orders by "
                                   "publication date, deadline or estimated value. THE THOUSAND-HIT CAP: the "
                                   "register lets a search reach its 1,000 most relevant hits — page x limit "
                                   "must stay within that window, and the SDK refuses a deeper page before the "
                                   "wire (the upstream answers HTTP 400 beyond it). Every answer carries the "
                                   "facet vocabulary; the face echoes its summary")
    fns.add_argument("--search", default=None, help="Full-text search (upstream body searchString)")
    fns.add_argument("--page", type=int, default=1, help="Page number, 1-based (upstream body page)")
    fns.add_argument("--limit", type=int, default=20, help="Rows per page (default 20, cap 200; upstream body numHitsPerPage)")
    fns.add_argument("--sort", default="relevance", choices=["relevance", "published_desc", "published_asc", "deadline", "value_asc", "value_desc"],
                     help="Order (upstream body sortBy; default relevance)")
    fns.add_argument("--status", nargs="+", default=None, choices=["ACTIVE", "EXPIRED", "AWARDED", "CANCELLED"], help="Notice status facet")
    fns.add_argument("--notice-type", dest="notice_type", nargs="+", default=None,
                     choices=["PLANNING", "NOTICE_ON_BUYER_PROFILE", "ADVISORY_NOTICE", "COMPETITION", "QUALIFICATION_SCHEME", "PRE_ANNOUNCEMENT", "ANNOUNCEMENT_OF_COMPETITION", "DYNAMIC_PURCHASING_SCHEME", "RESULT", "ANNOUNCEMENT_OF_INTENT", "ANNOUNCEMENT_OF_CONCLUSION_OF_CONTRACT", "CHANGE_OF_CONCLUSION_OF_CONTRACT", "CANCELLED_OR_MISSING_CONCLUSION_OF_CONTRACT"],
                     help="Notice type facet (e.g. ANNOUNCEMENT_OF_COMPETITION tender notices, ANNOUNCEMENT_OF_CONCLUSION_OF_CONTRACT award notices, PRE_ANNOUNCEMENT prior information)")
    fns.add_argument("--contract-nature", dest="contract_nature", nargs="+", default=None, choices=["WORKS", "SUPPLIES", "SERVICES"], help="Contract nature facet")
    fns.add_argument("--strategic", nargs="+", default=None, choices=["ENVIRONMENT_PROCUREMENT", "SOCIAL_PROCUREMENT", "INNOVATIVE_PROCUREMENT"], help="Strategic procurement label facet")
    fns.add_argument("--cpv", default=None, help="CPV code, 8 digits (facet cpvCodesId; e.g. 45000000)")
    fns.add_argument("--location", default=None, help="Location code (facet location; e.g. NO03, anyw for anywhere)")
    fns.add_argument("--buyer-id", dest="buyer_id", default=None, help="Buyer id (facet buyer; the buyer.id of a search row)")
    fns.add_argument("--published-from", dest="published_from", default=None, help="Published on or after YYYY-MM-DD")
    fns.add_argument("--published-to", dest="published_to", default=None, help="Published on or before YYYY-MM-DD")
    fns.add_argument("--full", action="store_true", help="Add each notice's whole description (the default carries a 200-char excerpt)")

    f3 = v.add_parser("ny_abo_contracts", parents=[g()],
                      help="New York State authority contracts (ABO, keyless)",
                      description="New York State authority contracts (data.ny.gov Socrata dataset ehig-g5x3, "
                                  "keyless): 275k+ rows from the Authorities Budget Office universe — buyer "
                                  "authority_name × vendor_name + full address (no UEI/DUNS; name+address walk), "
                                  "four value columns plus MWBE / NYS-business preference flags. where is the raw SoQL "
                                  "$where channel; limit/offset/order mirror $limit/$offset/$order. No total echo — "
                                  "page with offset")
    f3.add_argument("--where", default=None, help="Raw SoQL filter (upstream param: $where; e.g. \"upper(vendor_name) like '%%DELTA%%'\")")
    f3.add_argument("--limit", type=int, default=20, help="Rows (upstream param: $limit; 1-500 politeness cap)")
    f3.add_argument("--offset", type=int, default=0, help="Row offset (upstream param: $offset; Socrata has no total echo)")
    f3.add_argument("--order", default=None, help="Sort (upstream param: $order; column [ASC|DESC] — no NULLS syntax)")

    f4 = v.add_parser("ny_mta_procurements", parents=[g()],
                      help="New York MTA procurements (keyless)",
                      description="New York MTA procurements (data.ny.gov Socrata dataset twsw-2mqa, keyless): "
                                  "107k+ rows — buyer is always the MTA; vendor_name + value family + "
                                  "vendor_is_nys_or_fbe preference flag. where is the raw SoQL $where channel; "
                                  "limit/offset/order mirror $limit/$offset/$order. No total echo — page with offset")
    f4.add_argument("--where", default=None, help="Raw SoQL filter (upstream param: $where; e.g. \"upper(vendor_name) like '%%SKANSKA%%'\")")
    f4.add_argument("--limit", type=int, default=20, help="Rows (upstream param: $limit; 1-500 politeness cap)")
    f4.add_argument("--offset", type=int, default=0, help="Row offset (upstream param: $offset; Socrata has no total echo)")
    f4.add_argument("--order", default=None, help="Sort (upstream param: $order; column [ASC|DESC] — no NULLS syntax)")

    f5 = v.add_parser("ny_ogs_payments", parents=[g()],
                      help="New York OGS design & construction payments (keyless)",
                      description="New York State Office of General Services design & construction payments "
                                  "(data.ny.gov Socrata dataset rb9h-9fit, keyless): 69k+ payment rows — "
                                  "buyer is always OGS; each row is contractnumber × vendor × paymentamount "
                                  "with fiscalyear/quarter/county (no address columns — name walk). Completes "
                                  "the New York trio (ABO authorities / MTA transport / OGS construction) "
                                  "buyer universe. where is the raw SoQL $where channel; limit/offset/order "
                                  "mirror $limit/$offset/$order. No total echo — page with offset")
    f5.add_argument("--where", default=None, help="Raw SoQL filter (upstream param: $where; e.g. \"upper(vendor) like '%%HIGHLAND%%'\")")
    f5.add_argument("--limit", type=int, default=20, help="Rows (upstream param: $limit; 1-500 politeness cap)")
    f5.add_argument("--offset", type=int, default=0, help="Row offset (upstream param: $offset; Socrata has no total echo)")
    f5.add_argument("--order", default=None, help="Sort (upstream param: $order; column [ASC|DESC] — no NULLS syntax)")

    f6 = v.add_parser("ungm_contract_awards", parents=[g()],
                      help="UN Global Marketplace contract-award search (keyless)",
                      description="United Nations Global Marketplace contract awards (www.ungm.org public "
                                  "search, keyless): ~50k awards across the UN-agency buyer universe "
                                  "(UNDP/UNFPA/ILO/UNOPS...) × global vendors — each row is award id + "
                                  "title/vendor/award date/agency/reference/supplier country. Census "
                                  "2026-12-07: the text/facet filter axis is DEAD upstream — supplier/"
                                  "title/reference/countries/agencies are echoed but match NOTHING anymore "
                                  "(own-row values, common words, ISO3 codes and agency names all return 0 "
                                  "rows; an ignored field would return the baseline page instead); only the "
                                  "award_from/award_to date window, sort_ascending and page_index paging "
                                  "still filter/sort. page_size is a hard wall now (only 15 verified live; "
                                  "25 and 50 draw a bare 400) and sort_field only has AwardDate verified "
                                  "(Supplier draws a bare 500). The ASP.NET anti-forgery session pairing is "
                                  "handled internally (15-minute reuse, auto re-bootstrap on expiry)")
    f6.add_argument("--supplier", default=None, help="Vendor name filter (upstream param: Supplier) — DEAD upstream: own-row vendor exact and prefix forms both return 0 rows (census 2026-12-07); kept for wire fidelity")
    f6.add_argument("--title", default=None, help="Title text filter (upstream param: Title) — DEAD upstream: even single common words from live award titles return 0 rows (census 2026-12-07); kept for wire fidelity")
    f6.add_argument("--reference", default=None, help="Reference filter (upstream param: Reference) — DEAD upstream: the row's own rfx id and unprefixed/numeric forms all return 0 rows (census 2026-12-07); kept for wire fidelity")
    f6.add_argument("--award-from", default=None, help="Award date window start (upstream param: AwardFrom; site picker format dd-MMM-yyyy; verified live 2026-12-07)")
    f6.add_argument("--award-to", default=None, help="Award date window end (upstream param: AwardTo; verified live 2026-12-07 — the bound is EXCLUSIVE: the boundary date's own awards drop out)")
    f6.add_argument("--countries", nargs="+", default=None, help="Project-country filter list (upstream param: Countries[]) — DEAD upstream: the row's own country name and ISO3 forms both return 0 rows (census 2026-12-07); kept for wire fidelity")
    f6.add_argument("--agencies", nargs="+", default=None, help="UN-agency filter list (upstream param: Agencies[]) — DEAD upstream: own-row agency and other agency names (ILO/UNDP) return 0 rows (census 2026-12-07); kept for wire fidelity")
    f6.add_argument("--unspscs", nargs="+", default=None, help="UNSPSC code filter list (upstream param: UNSPSCs[]) — UNSEEDED in the census (no unspsc on award rows); all five sibling facet slots are dead, treat as dead until re-proven")
    f6.add_argument("--page-index", type=int, default=1, help="Page number (upstream param: PageIndex, 1-based; verified live 2026-12-07)")
    f6.add_argument("--page-size", type=int, default=15, help="Page size (upstream param: PageSize) — HARD WALL now: only the default 15 is verified live, 25 and 50 draw a bare upstream 400 (census 2026-12-07; the old 1-100 politeness range is gone)")
    f6.add_argument("--sort-field", default="AwardDate", help="Sort field (upstream param: SortField; default AwardDate — never empty: null makes the upstream 500; only AwardDate verified live now, Supplier draws a bare 500, census 2026-12-07)")
    f6.add_argument("--sort-ascending", action="store_true", help="Sort ascending (upstream param: SortAscending; default false = newest first; verified live 2026-12-07 — ascending flips to the oldest awards)")

    f7 = v.add_parser("wb_procnotices", parents=[g()],
                      help="World Bank procurement notices (keyless)",
                      description="World Bank procurement notice stream (search.worldbank.org /api/v2/procnotices, "
                                  "keyless): 313k+ notices across the MDB buyer universe (IBRD/IDA projects in 100+ "
                                  "countries). notice_type/rows/os are upstream verbatim (default: Contract Award); "
                                  "supplier keys are extracted from the embedded award section into "
                                  "awarded_firms[]{name, supp_id} — firm name + WB supplier id, joinable onto the WB "
                                  "debarred list. notice_text itself is not returned (embedded contact details stay "
                                  "out of the face)")
    f7.add_argument("--notice-type", default="Contract Award", help="Notice type (upstream param: notice_type; e.g. Contract Award, General Procurement Notice)")
    f7.add_argument("--rows", type=int, default=10, help="Page size (upstream param: rows; 1-100 politeness cap)")
    f7.add_argument("--os", type=int, default=0, help="Offset (upstream param: os)")


FLAT = {
    # procurement flat panel (upstream param names verbatim + our defaults; lambdas only shuttle names across namespaces).
    # 0.3.6 additions: the World Bank notice stream + the NY Socrata twin faces; 0.3.12 collection additions: the UNGM award
    # search + the NY OGS third face; 0.3.13 renames pncp_contracts -> br_pncp_contracts, secop_contracts -> co_secop_contracts
    # — all folded in lexicographically
    "br_pncp_contracts": lambda a: {"data_inicial": a.data_inicial, "data_final": a.data_final,
                                 "pagina": a.pagina, "cnpj_orgao": a.cnpj_orgao},
    "ca_opencanada_ckan": lambda a: {"q": a.q, "organization": a.organization,
                                  "sort": a.sort, "limit": a.limit, "offset": a.offset},
    "co_secop_contracts": lambda a: {"where": a.where, "limit": a.limit,
                                  "offset": a.offset, "order": a.order},
    "fi_hilma_notices": lambda a: {"search": a.search, "kind": a.kind, "buyer_id": a.buyer_id,
                                "small": a.small, "framework": a.framework, "national": a.national, "eu": a.eu,
                                "min_value": a.min_value, "published_from": a.published_from,
                                "published_to": a.published_to, "deadline_from": a.deadline_from,
                                "sort": a.sort, "full": a.full, "limit": a.limit, "offset": a.offset},
    "fr_boamp_counts": lambda a: {"by": a.by, "departement": a.departement,
                              "published_from": a.published_from, "published_to": a.published_to,
                              "buyer": a.buyer, "awards_only": a.awards_only, "limit": a.limit, "offset": a.offset},
    "fr_boamp_ods": lambda a: {"q": a.q, "buyer": a.buyer, "winner": a.winner, "departement": a.departement,
                            "famille": a.famille, "nature": a.nature, "published_from": a.published_from,
                            "published_to": a.published_to, "deadline_from": a.deadline_from,
                            "awards_only": a.awards_only, "sort": a.sort, "limit": a.limit, "offset": a.offset},
    # 0.3.117 E51: UK Contracts Finder (slot: fr_boamp_* < gb_cf_notice < gb_cf_notices < gb_cf_ocds_releases < no_doffin_*)
    "gb_cf_notice": lambda a: {"id": a.id},
    "gb_cf_notices": lambda a: {"keywords": a.keywords, "stage": a.stage, "page": a.page,
                                "limit": a.limit},
    "gb_cf_ocds_releases": lambda a: {"published_from": a.published_from, "published_to": a.published_to,
                                      "stage": a.stage, "limit": a.limit, "cursor": a.cursor},
    "no_doffin_notice": lambda a: {"id": a.id},
    "no_doffin_search": lambda a: {"search": a.search, "page": a.page, "limit": a.limit, "sort": a.sort,
                               "status": a.status, "notice_type": a.notice_type,
                               "contract_nature": a.contract_nature, "strategic": a.strategic, "cpv": a.cpv,
                               "location": a.location, "buyer_id": a.buyer_id,
                               "published_from": a.published_from, "published_to": a.published_to, "full": a.full},
    "ny_abo_contracts": lambda a: {"where": a.where, "limit": a.limit,
                                   "offset": a.offset, "order": a.order},
    "ny_mta_procurements": lambda a: {"where": a.where, "limit": a.limit,
                                      "offset": a.offset, "order": a.order},
    "ny_ogs_payments": lambda a: {"where": a.where, "limit": a.limit,
                                  "offset": a.offset, "order": a.order},
    "ungm_contract_awards": lambda a: {"supplier": a.supplier, "title": a.title,
                                       "reference": a.reference, "award_from": a.award_from,
                                       "award_to": a.award_to, "countries": a.countries,
                                       "agencies": a.agencies, "unspscs": a.unspscs,
                                       "page_index": a.page_index, "page_size": a.page_size,
                                       "sort_field": a.sort_field, "sort_ascending": a.sort_ascending},
    "wb_procnotices": lambda a: {"notice_type": a.notice_type, "rows": a.rows, "os": a.os},
}


# 0.3.10 jurisdiction chapter: face -> jurisdiction (default = the issuing authority's jurisdiction; institutions
# covering global phenomena = GLOBAL; vocabulary ISO-3166 alpha-2 + EU + GLOBAL) — merged by the root cli.py
# into _JURISDICTION, the success envelope carries a jurisdiction chapter;
# 0.3.12 collection: +ungm_contract_awards=GLOBAL (a global UN institution), +ny_ogs_payments=US;
# 0.3.13 renames pncp_contracts -> br_pncp_contracts, secop_contracts -> co_secop_contracts (jurisdictions unchanged)
COUNTRY = {
    "br_pncp_contracts": "BR",
    "ca_opencanada_ckan": "CA",
    "co_secop_contracts": "CO",
    "fi_hilma_notices": "FI",
    "fr_boamp_counts": "FR",
    "fr_boamp_ods": "FR",
    # 0.3.117 E51: UK Contracts Finder (slot: fr_boamp_ods < gb_cf_* < no_doffin_notice)
    "gb_cf_notice": "GB",
    "gb_cf_notices": "GB",
    "gb_cf_ocds_releases": "GB",
    "no_doffin_notice": "NO",
    "no_doffin_search": "NO",
    "ny_abo_contracts": "US",
    "ny_mta_procurements": "US",
    "ny_ogs_payments": "US",
    "ungm_contract_awards": "GLOBAL",
    "wb_procnotices": "GLOBAL",
}

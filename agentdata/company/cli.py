"""company cli — domain command face registration (split per domain in 0.2.6, moved in from the root cli.py; purely flat since the 0.3.0 verb-layer + sugar removal).

register(v, g): registers flat commands on the domain subparser (g = the root _leaf_globals factory,
passed in as a parameter to avoid a cli ↔ domain-cli cycle); FLAT = the flat dispatch table, merged by the root cli for main to use.
"""
import argparse

from . import in_sebi_intm  # the 37-category choice list rides the provider's verbatim map
from . import es_cnmv  # the 14-category choice list rides the provider's own map
from .jp_fsa import FAMILIES as jp_fsa_categories  # the 31-register choice list rides the provider's farm map

def register(v, g):
    # —— Flat panel commands (company main face: source-qualified names + upstream params under original names + our defaults; the only face family since 0.3.0) ——
    # —— 0.3.121 E55 Ashby job board (dictionary slot: ashby_jobs < at_wiener_borse_listed — the new FLAT
    # head; the ATS hiring-footprint family beside greenhouse/lever: the board name = the employer's own
    # slug on jobs.ashbyhq.com, no central directory; jurisdiction GLOBAL — offices span the world, the
    # country is a data dimension. The documented Posting API; see the provider docstring for the
    # compliance basis) ——
    f_ash = v.add_parser("ashby_jobs", parents=[g()],
                         help="A company's public Ashby job board (api.ashbyhq.com posting API; keyless; whole board one call)",
                         description="The ATS hiring-footprint face: org = the company's Ashby job-board "
                                     "name — the last path segment of its jobs.ashbyhq.com board (e.g. notion); "
                                     "there is NO central directory of boards, the caller names it, and 404 = "
                                     "not an Ashby board (a miss, never a block). ONE-SHOT-NO-PAGING (notion = "
                                     "174 rows in a single response; no page parameter exists upstream). THE "
                                     "LISTED-ONLY LAW: postings the publisher marks isListed=false are withheld "
                                     "and counted (unlisted_withheld), never listed. Row: title x department x "
                                     "team x location/country x workplace x employment type x published_at x "
                                     "job_url/apply_url; --compensation adds the compensation block per row; "
                                     "--content adds both descriptions verbatim (heavy).")
    f_ash.add_argument("--org", required=True,
                       help="Ashby job-board name (upstream path param: JOB_BOARD_NAME — the last segment of jobs.ashbyhq.com/<org>, e.g. notion)")
    f_ash.add_argument("--compensation", action="store_true",
                       help="Add the compensation block per row (upstream param: includeCompensation=true)")
    f_ash.add_argument("--content", action="store_true",
                       help="Add descriptionPlain and descriptionHtml per row (verbatim; heavy on large boards)")
    # —— 0.3.70 E12 AT/AU exchange universes (dictionary slot: at_wiener_borse_listed < au_asx_listed < br_bacen — the new FLAT head) ——
    f_wb = v.add_parser("at_wiener_borse_listed", parents=[g()],
                        help="Wiener Börse listed equities (AT prime 47 + standard ~26, the segment tables)",
                        description="wienerborse.at server-rendered segment tables — the Austrian "
                                    "listed-equity universe. The ISIN rides the company-page slug "
                                    "(the only per-row structured id); SPAN-STACK LAW: stacked cells "
                                    "(diff.%+abs, date+time, bid/ask price+volume) split on element "
                                    "boundaries; GERMAN NUMBER LAW: verbatim strings ride every row, "
                                    "parsed floats ride *_num (11,7500 / 734,2 Mio. / 2,1 Mrd.). "
                                    "E10 TLS-reversal revival — the factsetdigital cert misconfig "
                                    "was upstream's, fixed same-day.")
    f_wb.add_argument("--segment", default="all", choices=["all", "prime", "standard"],
                      help="Segment: all (default) / prime (47 issuers) / standard (~26)")
    f_wb.add_argument("--code", default=None,
                      help="Courtesy alias — ISIN tail or name head (the table quotes carry no ticker column)")
    f_wb.add_argument("--isin", default=None, help="ISIN exact, AT + 10 alphanumerics (e.g. AT000AGRANA3)")
    f_wb.add_argument("--name", default=None, help="Name substring (case-insensitive)")
    f_asx = v.add_parser("au_asx_listed", parents=[g()],
                         help="ASX listed companies (AU — the exchange's own CSV, 2,060 rows probe day)",
                         description="www.asx.com.au ASXListedCompanies.csv — a THREE-PART shape: "
                                     "line 0 the banner as-at anchor, line 1 blank, line 2 the header "
                                     "(Company name,ASX code,GICS industry group). GICS rides the "
                                     "27-group closed set — Not Applic (303) and Class Pend (19) are "
                                     "LEGAL values, not dirty data. AU's first company-domain face.")
    f_asx.add_argument("--code", default=None, help="ASX code exact, case-insensitive (e.g. BHP)")
    f_asx.add_argument("--name", default=None, help="Company-name substring (case-insensitive)")
    f_asx.add_argument("--gics", default=None, help="GICS industry-group substring (e.g. Materials, Not Applic)")
    f_asx.add_argument("--limit", type=int, default=None, help="Display slice (the full filtered set otherwise)")
    # —— 0.3.38 BR BACEN Olinda registers batch (dictionary slot: br_bacen at the FLAT head, before ch) ——
    f_b1 = v.add_parser("br_bacen_branches", parents=[g()],
                        help="Brazil branch register, whole 13,590-row panel (BACEN Olinda Informes_Agencias)",
                        description="BACEN branch register: 639 IFs x 20 segmentos, two keyless pages pulled whole and scanned locally; CNPJ three-part + joined 14-digit cnpj_full (the RFB whole-library join key), COMPE settlement code (null on 731 rows), posicao panel as-of, data_inicio 1949->")
    f_b1.add_argument("--if-name", dest="if_name", default=None,
                      help="Institution name contains-match (local scan over NomeIf)")
    f_b1.add_argument("--agency", default=None, help="Agency name contains-match (local scan over NomeAgencia)")
    f_b1.add_argument("--compe", default=None, help="3-5 digit COMPE settlement code (exact, leading-zero-tolerant)")
    f_b1.add_argument("--uf", default=None, help="2-letter state code (exact, e.g. SP)")
    f_b1.add_argument("--cnpj-root", dest="cnpj_root", default=None, help="8-digit CNPJ root (exact, = CnpjBase)")
    f_b1.add_argument("--limit", type=int, default=20, help="Rows back (local payload wall; 1-100)")
    f_b2 = v.add_parser("br_bacen_dasfn", parents=[g()],
                        help="Brazil open-data/open-finance API participation directory (BACEN Olinda DASFN)",
                        description="BACEN DASFN directory: 10,419 endpoint rows x 513 institution CNPJs x 4 API kinds (pilar3/canais_atendimento/taxas_cartoes/pix_saque), two keyless pages pulled whole and scanned locally; cnpj is the exact 14-digit whole key; upstream nulls serialised as the literal string None are normalised to null")
    f_b2.add_argument("--cnpj", default=None, help="14-digit whole CNPJ (exact)")
    f_b2.add_argument("--name", default=None, help="Institution name contains-match (local scan)")
    f_b2.add_argument("--api", default=None, choices=["pilar3", "canais_atendimento", "taxas_cartoes", "pix_saque"],
                      help="API kind (the register's own four)")
    f_b2.add_argument("--recurso", default=None, help="Endpoint path contains-match (local scan)")
    f_b2.add_argument("--limit", type=int, default=20, help="Rows back (local payload wall; 1-100)")
    f_b3 = v.add_parser("br_bacen_domains", parents=[g()],
                        help="Brazil verified-domains register — the anti-phishing edge (BACEN Olinda DominiosVerificados)",
                        description="BACEN verified-domains register: 1,892 rows = 1,740 institutions x verified-domain status (own 534 / conglomerate-member 279 — the upstream typo 'intregrante' kept verbatim — / no-verified-domain 1,079 honest negatives stay in the scan); conglomerado = the 635-code conglomerate lineage key")
    f_b3.add_argument("--domain", dest="dominio", default=None,
                      help="Domain contains-match (local scan; no-verified rows never match) — dest dominio, NOT domain: the root parser owns the a.domain slot (the domain selector)")
    f_b3.add_argument("--name", default=None, help="Institution name contains-match (local scan)")
    f_b3.add_argument("--tipo", default=None, choices=["own", "member", "none"],
                      help="Verified-domain status: own|member|none (translates the register's three-value vocabulary)")
    f_b3.add_argument("--conglomerado", default=None, help="Conglomerate code (exact, = CODIGO_DO_CONGLOMERADO)")
    f_b3.add_argument("--limit", type=int, default=20, help="Rows back (local payload wall; 1-100)")
    f_b4 = v.add_parser("br_bacen_institutions", parents=[g()],
                        help="Brazil authorised-institutions register, four families merged (BACEN Olinda Instituicoes_em_funcionamento)",
                        description="BACEN authorised-institutions register: banco 154 / cooperativa 752 / sociedade 704 / consorcio 130 = 1,740 rows, four keyless resources pulled whole and scanned locally; key variants are the register's own (banco SEGMENTO+CARTEIRA_COMERCIAL, cooperativa CLASSE/CATEGCOOPSING/FILIACAO/ASSOCIACAO with no SEGMENTO, sociedade 15-value SEGMENTO, consorcio bare); CNPJ is the 8-digit root")
    f_b4.add_argument("--name", default=None, help="Institution name contains-match (local scan)")
    f_b4.add_argument("--family", default=None, choices=["banco", "cooperativa", "sociedade", "consorcio"],
                      help="Resource family (the four Sedes* resources)")
    f_b4.add_argument("--segmento", default=None, help="Segmento contains-match (local scan; only bites banco/sociedade rows)")
    f_b4.add_argument("--uf", default=None, help="2-letter state code (exact, e.g. SP)")
    f_b4.add_argument("--cnpj-root", dest="cnpj_root", default=None, help="8-digit CNPJ root (exact)")
    f_b4.add_argument("--limit", type=int, default=20, help="Rows back (local payload wall; 1-100)")
    # —— 0.3.60 BR BNDES financing operations (dictionary slot: br_bndes between br_bacen and ca_ccaa) ——
    f_bndes = v.add_parser("br_bndes_financiamento", parents=[g()],
                            help="Brazil BNDES financing operations — the client-side contract/disbursement panel (gateway.apis.bndes.gov.br)",
                            description="BNDES Operações gateway (keyless Solr over the CNPJ-contracted operations): "
                                        "the query runs over the CLIENT-NAME index (cliente_t_p) and the document "
                                        "type is pinned to the CNPJ contracts; the uf / natureza / ano / municipio "
                                        "filters are server-side fq clauses; rows carry the beneficiary, the MASKED "
                                        "client CNPJ (documentoCliente = XXXXXXXXX00146 — only the last five digits "
                                        "survive, so the join key onto a company register is the NAME plus the "
                                        "uf/municipio pair), the financing agent and its UNMASKED CNPJ, the client "
                                        "nature (PRIVADA / PÚBLICA DIRETA / PÚBLICA INDIRETA), the contracted and "
                                        "disbursed values, the interest rate, the instrument/product and the "
                                        "supported sector. The wildcard enumeration (*:*) is refused upstream, so a "
                                        "client name is always required. The gateway's Tomcat rejects raw {}/()/\" in "
                                        "the request target — the facets therefore ride the classic form "
                                        "(facet=true&facet.field=…)")
    f_bndes.add_argument("--name", default=None,
                         help="Client company name (the query term over the client-name index; required)")
    f_bndes.add_argument("--uf", default=None,
                         help="2-letter state code (server-side fq filter, e.g. SP)")
    f_bndes.add_argument("--natureza", default=None,
                         help="Client nature (server-side fq filter: PRIVADA | PÚBLICA DIRETA | PÚBLICA INDIRETA)")
    f_bndes.add_argument("--ano", default=None,
                         help="Contract year (server-side fq filter on anoPosicao, e.g. 2013)")
    f_bndes.add_argument("--municipio", default=None,
                         help="Municipality (server-side fq filter on municipio_sfm)")
    f_bndes.add_argument("--rows", type=int, default=20, help="Rows back (upstream param: rows; 1-500)")
    f_bndes.add_argument("--start", type=int, default=0, help="Row offset (upstream param: start; >=0)")
    f_bndes.add_argument("--facet", action="store_true",
                         help="Ask for the facet panel (the classic facet=true&facet.field=cliente_t_p form)")
    # —— 0.3.43 CA OSB CCAA restructuring roster (dictionary slot: ca_osb between br_bacen and ch_zefix) ——
    f_caosb = v.add_parser("ca_ccaa_records", parents=[g()],
                           help="Canada CCAA large-company restructuring roster — cumulative 2009→2026, 730 proceedings (OSB open data)",
                           description="OSB CCAA records list (keyless XLSX behind an open.canada.ca CKAN "
                                       "package): the LATEST year resource is resolved at call time (the "
                                       "URL rolls quarterly) and scanned locally — one cumulative snapshot "
                                       "per year, 730 proceedings 2009→2026. Each row: court, OSB File "
                                       "Number (the estate key — province in its suffix), initial order "
                                       "date, head office, the full court-appointed-monitor block "
                                       "(KPMG/FTI/PwC/EY/Deloitte with representative, email, employees) "
                                       "and filing amounts where disclosed. NO corporate-number column — "
                                       "join by company name + province. The 1978→today full estate "
                                       "library (Federal Insolvency Records Search) is a paid wall and is "
                                       "NOT this face")
    f_caosb.add_argument("--name", default=None,
                         help="Debtor company name contains-match (local scan; also searches the other-names column)")
    f_caosb.add_argument("--province", default=None,
                         help="CA subnational code from the OSB File Number suffix (AB/BC/MB/NB/NL/NS/NT/NU/ON/PE/QC/SK/YT)")
    f_caosb.add_argument("--monitor", default=None,
                         help="Court-appointed monitor contains-match, e.g. KPMG (local scan)")
    f_caosb.add_argument("--osb", default=None,
                         help="OSB File Number exact match, e.g. 0000875-2026-AB (the estate key)")
    f_caosb.add_argument("--limit", type=int, default=20, help="Rows back (local payload wall; 1-100)")
    # —— 0.3.71 E13 CSE universe + issuer card (dictionary slot: ca_ccaa_records <
    # ca_cse_company < ca_cse_listed < ch_six_fqs_search; thecse.com Next.js head's own
    # /api/webapi/* JSON routes — locale prefix /en + trailing slash MANDATORY: bare
    # path 308s to a 404 target; bad symbol = 200 with a ZERO-byte body) ——
    f_cseco = v.add_parser("ca_cse_company", parents=[g()],
                           help="CSE issuer market card (thecse.com /api/webapi/company/ — quote/trades/depth/CSE2 twin)",
                           description="One CSE symbol's full market card: metadata (listing "
                                       "date, sector, outstanding/reserved shares, market "
                                       "maker, index, SEDAR filings link, website), quote "
                                       "(bid/ask), ticker (OHLC/volume/value), per-trade "
                                       "rows with buy/sell DEALER names, depth by order "
                                       "and by price, the CSE2 twin block, consolidated, "
                                       "and the `legal` disclaimer text. Bad symbol = 200 "
                                       "with a ZERO-BYTE body → found=false (silent-empty "
                                       "law, never fabricated). The deprecated `metatdata` "
                                       "key (upstream removal_date 2022-07-01) is dropped — "
                                       "`metadata` is the live one")
    f_cseco.add_argument("--symbol", required=True, help="CSE ticker exact (e.g. PAU; case-insensitive)")
    f_cselist = v.add_parser("ca_cse_listed", parents=[g()],
                             help="CSE listed universe (thecse.com /api/webapi/listed-companies/ — 739 rows, snake_case verbatim)",
                             description="The Canadian Securities Exchange listed universe, "
                                         "one JSON array: 739 rows probe day, fields verbatim "
                                         "snake_case. Status distribution is the negative-list "
                                         "material: Active 628 / Suspended 85 / Halted Pending "
                                         "Fundamental Change 23 / Delisted 3 — --status filters "
                                         "them. tier 2×731/1×8; security_type Equity 735 / "
                                         "Debenture 2 / ETF 2; currency CAD 733 / USD 6. "
                                         "trading_date is PER-ROW (last trade date, not an "
                                         "as-at anchor). All selectors are LOCAL — the "
                                         "endpoint takes no parameters")
    f_cselist.add_argument("--symbol", default=None, help="Ticker exact, case-insensitive (e.g. PAU)")
    f_cselist.add_argument("--name", default=None, help="Security name substring (case-insensitive)")
    f_cselist.add_argument("--sector", default=None, help="Sector exact, case-insensitive (e.g. Mining)")
    f_cselist.add_argument("--status", default=None,
                           help="Status exact, case-insensitive (Active / Suspended / Halted Pending Fundamental Change / Delisted)")
    f_cselist.add_argument("--security-type", dest="security_type", default=None,
                           help="Security type exact, case-insensitive (Equity / Debenture / ETF)")
    f_cselist.add_argument("--tier", type=int, default=None, help="Tier exact (2 or 1)")
    f_cselist.add_argument("--limit", type=int, default=None, help="Display slice (the FULL filtered total always rides result.total)")
    # —— 0.3.78 E21 TMX Canada directory + GraphQL gateway (dictionary slot: ca_cse_listed <
    # ca_tmx_* < ch_six_fqs_search; ONE provider id over TWO hosts — www.tsx.com directory JSON
    # keyless + app-money.tmx.com Apollo GraphQL POST; dual-stack urllib passes bare-UA, no curl
    # pin; E10's AWS WAF deferral closed — exit-IP reputation windows, not headers) ——
    f_tmxprof = v.add_parser("ca_tmx_company_profile", parents=[g()],
                             help="TMX issuer master card (app-money GraphQL; 41-field selection)",
                             description="One TMX ticker's issuer card: identity/exchange, sector/"
                                         "industry, market cap, PE/dividend family (frequency/yield/"
                                         "amount/ex-date/pay-date/3y/5y), beta/eps/ROE/ROA/debt-"
                                         "equity, share base, long description, contacts, employees. "
                                         "RED LINE AT THE QUERY LEVEL: the upstream 48-field card "
                                         "includes a quote block (price/volume/day range/moving "
                                         "averages/52-week/alpha/vwap) that is never asked — market "
                                         "data stays out of the request itself. GraphQL null → "
                                         "found=false (never fabricated)")
    f_tmxprof.add_argument("--symbol", required=True, help="TMX ticker (RY, BIP.UN form; uppercased)")
    f_tmxdel = v.add_parser("ca_tmx_delisted", parents=[g()],
                            help="TMX delisting event window (rolling ~12 weeks, no pagination)",
                            description="The delisting event window for one board (rows: name/"
                                        "symbol/epoch date). EVENT-WINDOW LAW: a rolling ~12-week "
                                        "window with NO pagination (?page= is ignored upstream, "
                                        "byte-identical rows) — sweep monthly; there is no deep "
                                        "backfill through this door")
    f_tmxdel.add_argument("--exchange", default="tsx", help="Board code (tsx | tsxv; default tsx)")
    f_tmxdir = v.add_parser("ca_tmx_directory_search", parents=[g()],
                            help="TMX listed-company directory prefix search (www.tsx.com keyless JSON)",
                            description="Name/symbol prefix search over one board's listed-company "
                                        "directory (company-level rows {symbol, name, instruments:[…]} — "
                                        "one parent may carry several instrument children: .U USD "
                                        "variants, AB share classes). PREFIX LAW: the match is NAME "
                                        "OR SYMBOL — a single-letter scan carries ~10% name-only "
                                        "rows; dedup on symbol for a universe census. The envelope "
                                        "carries last_updated (epoch census instant) + length (the "
                                        "authoritative count)")
    f_tmxdir.add_argument("--exchange", default="tsx", help="Board code (tsx | tsxv; default tsx)")
    f_tmxdir.add_argument("--q", required=True, help="Name/symbol prefix, 1-40 chars, no path separator (e.g. a, bank)")
    f_tmxdiv = v.add_parser("ca_tmx_dividends", parents=[g()],
                            help="TMX dividend history, paginated (app-money GraphQL)",
                            description="Dividend history rows (exDate/amount/currency/payableDate/"
                                        "declarationDate/recordDate); page forward while "
                                        "has_next_page")
    f_tmxdiv.add_argument("--symbol", required=True, help="TMX ticker (e.g. RY)")
    f_tmxdiv.add_argument("--page", type=int, default=1, help="1-based page (default 1)")
    f_tmxdiv.add_argument("--batch", type=int, default=10, help="Rows per page (1-100, default 10)")
    f_tmxfil = v.add_parser("ca_tmx_filings", parents=[g()],
                            help="TMX regulatory-filings register — METADATA ONLY (app-money GraphQL)",
                            description="Filing register rows (filingDate/description/name/size/"
                                        "urlToPdf). METADATA-ONLY LAW: urlToPdf lands on app."
                                        "quotemedia.com whose robots (Disallow: / with an Allow "
                                        "whitelist not covering /data/) bans the PDF content — the "
                                        "pointer value rides verbatim, never fetched")
    f_tmxfil.add_argument("--symbol", required=True, help="TMX ticker (e.g. RY)")
    f_tmxfil.add_argument("--limit", type=int, default=10, help="Rows back (1-50, default 10)")
    f_tmxidx = v.add_parser("ca_tmx_index_constituents", parents=[g()],
                            help="TMX index constituents + keyData (app-money GraphQL; ^TSX = 215 members)",
                            description="One index's constituent list (symbol/quotedMarketValue/"
                                        "longName/weight/exchange) + the keyData card (adjMarketCap/"
                                        "numConstituents/peRatio/divYield…). Index symbols carry the "
                                        "caret (^TSX). Constituent identity + weights only — no index "
                                        "price history (red line)")
    f_tmxidx.add_argument("--index-symbol", dest="index_symbol", required=True, help="Caret index form (e.g. ^TSX)")
    f_tmxinsa = v.add_parser("ca_tmx_insider_activities", parents=[g()],
                             help="TMX insider AGGREGATES over 3/6/12-month windows (app-money GraphQL)",
                             description="The SEDI aggregated view: per-insider buy/sell aggregates "
                                         "(name/trades/shares/sharesHeld/tradeValue) over three "
                                         "period windows (threeMonths/sixMonths/twelveMonths) + an "
                                         "activitySummary net per period (buyShares/soldShares/"
                                         "netActivity/totalShares). The per-transaction ledger is "
                                         "ca_tmx_insider_transactions")
    f_tmxinsa.add_argument("--symbol", required=True, help="TMX ticker (e.g. RY)")
    f_tmxinst = v.add_parser("ca_tmx_insider_transactions", parents=[g()],
                             help="TMX SEDI insider transaction ledger (app-money GraphQL; depth 1-120 months)",
                             description="One raw row per insider transaction (filer/relationship/"
                                         "securitydesignation/transactionTypeCode/marketvalue/"
                                         "filingdate…). DEPTH LAW: month_duration controls history "
                                         "depth — 12 ≈ ~480 rows, 120 ≈ 4,177 rows ≈ ten years (the "
                                         "SEDI ceiling); clamped 1..120")
    f_tmxinst.add_argument("--symbol", required=True, help="TMX ticker (e.g. RY)")
    f_tmxinst.add_argument("--month-duration", dest="month_duration", type=int, default=12,
                           help="History depth in months (1-120, default 12)")
    f_tmxinsr = v.add_parser("ca_tmx_instrument_search", parents=[g()],
                             help="TMX cross-exchange instrument resolver (app-money GraphQL)",
                             description="Keywords search across instruments (symbol/name/exchange/"
                                         "instrumentType equity|etf) — spans the US cross-listings "
                                         "(A:US NYE forms) that the CA-only directory search never "
                                         "sees")
    f_tmxinsr.add_argument("--keywords", required=True, help="Keywords (1-80 chars, e.g. bank)")
    f_tmxrec = v.add_parser("ca_tmx_recent_listings", parents=[g()],
                            help="TMX new-listing event window (rolling, no pagination)",
                            description="The new-listing event window for one board (rows: name/"
                                        "symbol/epoch date). EVENT-WINDOW LAW: a rolling window with "
                                        "NO pagination — sweep monthly; there is no deep backfill "
                                        "through this door")
    f_tmxrec.add_argument("--exchange", default="tsx", help="Board code (tsx | tsxv; default tsx)")
    f_tmxsi = v.add_parser("ca_tmx_short_interest", parents=[g()],
                           help="TMX biweekly short-interest record (app-money GraphQL)",
                           description="One short-interest record: SHORT_INTEREST shares / "
                                       "SHORTINTERESTPCT / days-to-cover 10|30|90 / BUSINESS_DATE "
                                       "settlement instant. GraphQL null → found=false (biweekly "
                                       "series, sparse for small caps)")
    f_tmxsi.add_argument("--symbol", required=True, help="TMX ticker (e.g. RY)")
    f_tmxsus = v.add_parser("ca_tmx_suspended", parents=[g()],
                            help="TMX suspension present-state register (name/symbol only)",
                            description="The suspension register for one board — PRESENT-STATE only "
                                        "(name/symbol rows, no dates): a snapshot, not an event "
                                        "stream (the TMX analogue of nasdaq_nordic_trading_halt)")
    f_tmxsus.add_argument("--exchange", default="tsx", help="Board code (tsx | tsxv; default tsx)")
    f_tmxwsh = v.add_parser("ca_tmx_wsh_events", parents=[g()],
                            help="TMX corporate-events calendar (Wall Street Horizon sourced; app-money GraphQL)",
                            description="Corporate events: EAD earnings announcement / ECC conference "
                                        "call / CON status, ISIN aboard for the registry join. SHAPE "
                                        "LAW: data.quote.data is the event LIST; event_date is "
                                        "MM/DD/YYYY verbatim (US order, never reformatted)")
    f_tmxwsh.add_argument("--symbol", required=True, help="TMX ticker (e.g. RY)")
    # —— 0.3.68 E10 developed-economy exchange faces (dictionary slots: ch_six_fqs < ch_zefix;
    # ca_tmx deferred 2026-11-18 pm — tsx.com flipped to an AWS WAF JS challenge, probe-e10 p2c-p2e) ——
    f_six = v.add_parser("ch_six_fqs_search", parents=[g()],
                         help="SIX Swiss Exchange reference query (six-group.com /fqs/ref.json command API; 15-min delayed)",
                         description="Command-style query over the SIX listed universe: segments "
                                     "EQ 813 / BO 3,010 / FU 3,207 / IN 2,548 (re-verified "
                                     "2026-11-18). Default column preset = reference data (ISIN / "
                                     "IssuerNameFull / ValorNumber / SBISector(+Desc) / SecTypeDesc "
                                     "/ FirstTradingDate / Currency); price columns "
                                     "(ClosingPriceCHF, NumberInIssue) are OPT-IN via --columns "
                                     "— SIX closing prices carry a commercial-use caveat. Column "
                                     "oracle: an invalid name is 400-rejected verbatim (IssuerName/"
                                     "SecType/ICB/Symbol are INVALID; IssuerNameFull/SecTypeDesc "
                                     "valid — probed); SBISector is EMPTY on most EQ rows (sector "
                                     "codes fill on bonds) — passed through, never fabricated")
    f_six.add_argument("--segment", default="EQ", choices=["EQ", "BO", "FU", "EP", "DE", "IN", "OT"],
                       help="PortalSegment filter (upstream param: where=PortalSegment={seg})")
    f_six.add_argument("--columns", default=None,
                       help="Comma list overriding the default reference preset (upstream param: select; e.g. ISIN,IssuerNameFull,ClosingPriceCHF,NumberInIssue — the opt-in price pair)")
    f_six.add_argument("--order-by", dest="order_by", default="ISIN",
                       help="Sort column (upstream param: orderby; default ISIN)")
    f_six.add_argument("--page", type=int, default=1, help="Page, 1-based (upstream param: page)")
    f_six.add_argument("--pagesize", type=int, default=100, help="Rows per page (upstream param: pagesize; 1-500 politeness cap)")
    # —— 0.3.72 E14 SIX official notices v2 (dictionary slot: ch_six_fqs_search <
    # ch_six_notice_detail < ch_six_official_notices < ch_zefix_firm; own provider id
    # ch_six_onot on the same host — the sheldon notice pipeline vs the FQS reference
    # query, the edgar per-service precedent) ——
    f_onotd = v.add_parser("ch_six_notice_detail", parents=[g()],
                           help="One SIX official notice in full (six-group.com sheldon v2 details/{id}.json — 11-key body)",
                           description="One official notice by noticeId: number/isin/text "
                                       "(the FULL body)/contact/contactPerson/contactPhone/"
                                       "valorNumber + the list-row echoes — person/phone/valor "
                                       "are null on many rows, verbatim. FL first-listing "
                                       "titles are BARE DATE STRINGS — the semantics live in "
                                       "`text`. Published notices freeze (TTL 24h). Unknown id "
                                       "= empty itemList → found=false")
    f_onotd.add_argument("--notice-id", dest="notice_id", required=True, type=int,
                         help="Sequential noticeId (e.g. 371130; from ch_six_official_notices rows)")
    f_onot = v.add_parser("ch_six_official_notices", parents=[g()],
                          help="SIX official notices window (six-group.com sheldon v2 find.json — ~515/week, A dominates)",
                          description="The exchange official-notices stream: A automatic "
                                      "(structured-product barrier events — dominates), M manual, "
                                      "EX ex-dividend, PZ provisional, FL first-listing, DE "
                                      "delisting. The upstream show* type switches are DEAD — "
                                      "--notice-type filters the FETCHED PAGE locally (walk "
                                      "--page for the window's older pages); --issuer rides "
                                      "issuerWords (server-side, alive — but a PAGE-1 "
                                      "SNAPSHOT: partial page + deeper issuer pages garble "
                                      "persistently). pageSize pinned 100 "
                                      "(200 breaks paging, 1000 answers empty). Reachable "
                                      "ceiling ~5 pages/window: keep windows ~1 week; totalCount "
                                      "can exceed the reachable rows (515 vs 415 on the probe "
                                      "window) — documented boundary")
    f_onot.add_argument("--from-date", dest="from_date", default=None,
                        help="Window start YYYYMMDD or ISO yyyy-mm-dd (upstream param: firstDate; default today-7d)")
    f_onot.add_argument("--to-date", dest="to_date", default=None,
                        help="Window end YYYYMMDD or ISO yyyy-mm-dd (upstream param: lastDate; default today)")
    f_onot.add_argument("--type", dest="notice_type", default=None,
                        choices=["A", "M", "EX", "PZ", "FL", "DE"],
                        help="Notice type LOCAL filter over the fetched page (the upstream show* switches are dead)")
    f_onot.add_argument("--issuer", default=None,
                        help="Issuer contains-match (upstream param: issuerWords; server-side, alive — e.g. Vontobel)")
    f_onot.add_argument("--page", type=int, default=1, help="Page, 1-based (upstream param: pageNumber)")
    f_onot.add_argument("--limit", type=int, default=None, help="Display slice (the page's full filtered set always rides result.rows)")
    f1 = v.add_parser("ch_zefix_firm", parents=[g()],
                       help="Swiss firm full profile by ehraid (Zefix /firm/{ehraid}.json)",
                       description="Zefix single record: purpose full text, oldNames history, hasTakenOver/takenOverBy M&A edges with ehraid/uid/chid cross-references (precedessor/successor)")
    f1.add_argument("--ehraid", required=True, help="Registry master id (upstream path param: ehraid; from search rows)")
    # —— 0.3.3 European country registry realtime faces (CH Zefix / NO Brreg / FI YTJ) ——
    f2 = v.add_parser("ch_zefix_firm_search", parents=[g()],
                       help="Swiss commercial register name search (Zefix POST search.json)",
                       description="Zefix firm search: name contains-match (hits historical names too); three registry keys (ehraid/uid/chid) per row; maxEntries/offset honored upstream (echoed back)")
    f2.add_argument("--name", required=True, help="Company name (upstream param: name; contains-match, non-authoritative)")
    f2.add_argument("--max-entries", dest="max_entries", type=int, default=100,
                     help="Rows per page (upstream param: maxEntries; honored upstream; 1-100 our politeness cap)")
    f2.add_argument("--offset", type=int, default=0, help="Offset (upstream param: offset; walk with --offset, cap ~540k upstream maxOffset)")
    # —— 0.3.49 US city-license Socrata trio (dictionary slot: chi_bacp between ch_zefix_firm_search and co_rues — '_'(0x5F)<'i';
    # city faces take the host stem: data.cityofchicago.org → chi_bacp, tx_/wa_ state-axis ruling extended) ——
    f_chi = v.add_parser("chi_bacp_licenses", parents=[g()],
                         help="Chicago BACP business licenses full history (data.cityofchicago.org Socrata r5kz-chrr; keyless)",
                         description="1,210,956-row corpus, 1997→ full history — TWO-LEVEL "
                                     "business key account_number (enterprise across addresses) "
                                     "x site_number (address) + license_id per issuance + id = "
                                     "license_number-expiration compact; legal_name x DBA; "
                                     "license_code/description x business_activity taxonomy; "
                                     "six-date lifecycle; license_status codes verbatim "
                                     "(AAI/AA/AIN/CAN — no guessed variants); Chicago geo "
                                     "stack; payment_date refreshes DAILY. SoQL verbatim "
                                     "channel — no total echo, none faked; :@computed_region_* "
                                     "system columns pass through.")
    f_chi.add_argument("--where", default=None,
                       help="Raw SoQL filter (upstream param: $where; e.g. \"license_description='Consumption on Premises - Incidental Activity' and license_status='AAI'\")")
    f_chi.add_argument("--limit", type=int, default=20,
                       help="Rows to return (upstream param: $limit; 1-500 politeness cap, default 20)")
    f_chi.add_argument("--offset", type=int, default=0,
                       help="Row offset (upstream param: $offset; >=0 — Socrata deep-offset friendly)")
    f_chi.add_argument("--order", default=None,
                       help="Sort column [ASC|DESC] (upstream param: $order; rejects NULLS — e.g. date_issued DESC)")
    # —— 0.3.11 CO RUES + KR hometax dual-country batch ——
    f_co = v.add_parser("co_rues_companies", parents=[g()],
                       help="Colombian business registry master (RUES via datos.gov.co Socrata; --where SoQL)",
                       description="RUES registro mercantil master, 9.4M rows: matricula registry key x NIT tax id x CIIU industry x legal form x representante_legal name edge; base filter keeps NIT-identified (tax entity) rows only — persona natural rows whose id columns are cedulas stay out of the face, and the RL cedula-number column is stripped (names kept)")
    f_co.add_argument("--where", default=None,
                     help="Raw SoQL filter (upstream param: $where; merged with base filter clase_identificacion='NIT' by AND)")
    f_co.add_argument("--limit", type=int, default=20, help="Rows per page (upstream param: $limit; 1-500 our politeness cap)")
    f_co.add_argument("--offset", type=int, default=0, help="Row offset (upstream param: $offset; >=0)")
    f_co.add_argument("--order", default=None, help="Order clause (upstream param: $order; column [ASC|DESC], no NULLS syntax)")
    # —— 0.3.32 CZ ARES economic-entities register batch ——
    f_cz = v.add_parser("cz_ares_ekonomicke_subjekty", parents=[g()],
                        help="Czech economic-entities register record by IČO (ARES; --ico eight digits)",
                        description="ARES single record: IČO [0-9]{8} (validated locally, upstream 400s anything else); structured address with the RUIÁN address-point code, legal form, VAT key (CZ<ico>), NACE-2008 codes and the 16-register status matrix; unknown-but-well-formed IČO → 404 = upstream_not_found")
    f_cz.add_argument("--ico", required=True,
                      help="IČO, exactly eight digits (upstream path param: ico; the ARES surrogate id 'ARES_…' is NOT an IČO)")
    f_cz2 = v.add_parser("cz_ares_ekonomicke_subjekty_vyhledat", parents=[g()],
                         help="Czech economic-entities register name search (ARES POST vyhledat)",
                         description="ARES name search (POST-only): the upstream folds record names to ASCII but not the query — the query is folded here so the match set is the upstream's own; the rows are heterogeneous (ico present only on ROS-family rows, RZP-primary rows carry the unjoinable ARES surrogate icoId)")
    f_cz2.add_argument("--obchodni-jmeno", dest="obchodni_jmeno", required=True,
                       help="Name word to search (upstream body param: obchodniJmeno; folded to ASCII for the upstream index)")
    f_cz2.add_argument("--pocet", type=int, default=10,
                       help="Rows per page (upstream body param: pocet; 1-100 our politeness cap, default 10)")
    f_cz2.add_argument("--start", type=int, default=0,
                       help="Row offset (upstream body param: start; >=0)")
    # —— 0.3.79 E22 DE Frankfurt universe + EQS disclosure wire (dictionary slots:
    # de_bf_* / de_eqs_* between cz_ares_vyhledat and de_inso_register_lookup; de-bf =
    # api.boerse-frankfurt.de Spring REST POST search family (CORS law: never
    # Origin/Referer; recordsTotal drifts DAILY — carried, never pinned; quote blocks
    # stripped at projection; price_information/single + equity_key_data excluded
    # faces), de-eqs = www.eqs-news.com disclosure wire (robots: ~128 named AI-bot
    # UAs banned, the wildcard group Allows / — the SDK's own agentdata UA passes;
    # /search-results/ is the allowed door, /?s= + /search/ + admin-ajax never
    # touched)) ——
    f_bfcrit = v.add_parser("de_bf_criteria", parents=[g()],
                            help="Frankfurt equity-search criteria dictionary (six sections; indices ~21.5k entries)",
                            description="The criteria dictionary behind the Frankfurt equity "
                                        "search (GET equity_search_criteria_data?lang=en): "
                                        "countries/indices/regions/sectors/segments/"
                                        "stockExchanges, entries verbatim ({originalValue, "
                                        "translations} i18n wrappers). Without --section all "
                                        "six sections return (a large result — slice with "
                                        "--section for point lookups). The dictionary drifts "
                                        "slowly (indices 21,499 -> 21,502 in four days)")
    f_bfcrit.add_argument("--section", default=None,
                          choices=["countries", "indices", "regions", "sectors", "segments", "stockExchanges"],
                          help="One section to return (default: all six)")
    f_bfeq = v.add_parser("de_bf_equity_universe", parents=[g()],
                          help="Boerse-Frankfurt equity universe page (identity + keyData + sustainability)",
                          description="One page of the Frankfurt equity universe (recordsTotal "
                                      "14,599 on 2026-11-27 — THE DRIFT LAW: the census moves "
                                      "daily, never pin it; walk with --offset/--limit up to "
                                      "100). Rows are identity (isin/wkn/slug/name) + keyData "
                                      "(dividend/EPS/mktcap/ratio fields) + sustainability "
                                      "(esgRiskScore); the overview/performance quote blocks "
                                      "are STRIPPED (the market-data red line). --index ISIN "
                                      "co-sends stockExchanges:[XFRA] — robust under either "
                                      "upstream filter behaviour (DAX 40/40 on probe day)")
    f_bfeq.add_argument("--offset", type=int, default=0,
                        help="Row offset (>=0; walk pages offset+limit)")
    f_bfeq.add_argument("--limit", type=int, default=25,
                        help="Rows per page (1-100, default 25)")
    f_bfeq.add_argument("--index", default=None,
                        help="Index-member filter: the index ISIN (e.g. DE0008469008 = DAX; co-sends stockExchanges XFRA)")
    f_bfetp = v.add_parser("de_bf_etp_universe", parents=[g()],
                           help="Boerse-Frankfurt ETP universe page (ETF/ETC/ETN identity + fund attributes)",
                           description="One page of the Frankfurt ETP universe (recordsTotal "
                                       "3,662 on 2026-11-27, drifting). Rows carry "
                                       "instrumentType + identity + keyData (benchmark/issuer/"
                                       "replicationMethod/useOfProfits) + the FUND-IDENTITY "
                                       "half of overview (assetsUnderManagement/"
                                       "totalExpenseRatio/sfdr/venue fields). The five quote "
                                       "keys (lastPrice/changeToPrevDay/dateTimeLastPrice/"
                                       "lastPriceIndicator/turnover) and the performance "
                                       "block are stripped — fund identity is not market data")
    f_bfetp.add_argument("--offset", type=int, default=0,
                         help="Row offset (>=0; walk pages offset+limit)")
    f_bfetp.add_argument("--limit", type=int, default=25,
                         help="Rows per page (1-100, default 25)")
    f_bfrank = v.add_parser("de_bf_index_ranking", parents=[g()],
                            help="Frankfurt index ranking blocks (mostTraded/tops/flops; identity-only members)",
                            description="One index's ranking blocks from ranking_data_of_index "
                                        "(DAX DE0008469008 -> 40/40/40 on probe day). Member "
                                        "rows are identity (isin/slug/instrumentName) — "
                                        "lastPrice/turnover/indicator never leave the engine "
                                        "(THE RANKING STRIP). index_name keeps the upstream "
                                        "{originalValue, translations} i18n wrapper verbatim; "
                                        "as_of is the envelope's server time string")
    f_bfrank.add_argument("--index", required=True,
                          help="Index ISIN (e.g. DE0008469008 = DAX)")
    f_bfrank.add_argument("--mic", default="XETR",
                          help="Venue MIC (default XETR)")
    f_bfrank.add_argument("--limit", type=int, default=50,
                          help="Ranking depth asked upstream (1-50, default 50)")
    f_eqsart = v.add_parser("de_eqs_article", parents=[g()],
                            help="EQS disclosure article: title/meta/company-link/ISINs + body as paragraphs + tables",
                            description="One server-rendered EQS article. THE ARTICLE SLICE "
                                        "LAW: body = [news-details__content -> data-news-"
                                        "sidebar), and the body is TABLE-HEAVY — a "
                                        "transaction-in-own-shares note parses to one clean "
                                        "paragraph plus six tables (47-row EUR + 18-row GBP "
                                        "ledgers, an issuer LEI card) — the ledger rides as "
                                        "cell-cleaned data, never flattened text. The h1 "
                                        "company link carries the company_feed coordinates. "
                                        "Pass --url (verbatim from a search row) OR "
                                        "--category/--slug/--uuid")
    f_eqsart.add_argument("--url", default=None,
                          help="Article URL verbatim from a search row (news/{category}/{slug}/{uuid}_en)")
    f_eqsart.add_argument("--category", default=None,
                          help="Path category segment (e.g. uk-regulatory; with --slug/--uuid instead of --url)")
    f_eqsart.add_argument("--slug", default=None,
                          help="Path slug segment (with --category/--uuid instead of --url)")
    f_eqsart.add_argument("--uuid", dest="news_uuid", default=None,
                          help="News UUID (36-char, from the search row's news_uuid field)")
    f_eqsfeed = v.add_parser("de_eqs_company_feed", parents=[g()],
                             help="EQS issuer disclosure feed — the server-rendered 30-item window (page 1 only)",
                             description="One issuer's disclosure feed (/company/{slug}/news/"
                                         "{uuid}). THE FEED WINDOW LAW: a server-rendered "
                                         "30-item window (data-page-limit=30) and NOTHING "
                                         "deeper — deeper pages load via the policy-banned "
                                         "admin-ajax family; sweep over time instead. THE "
                                         "JOIN LAW supplies the coordinates: de_eqs_search's "
                                         "companies section or an article's h1 company link")
    f_eqsfeed.add_argument("--slug", required=True,
                           help="Company slug (e.g. sap-se)")
    f_eqsfeed.add_argument("--uuid", dest="company_uuid", required=True,
                           help="Company UUID (36-char, from the search join or an article's company link)")
    f_eqslate = v.add_parser("de_eqs_latest", parents=[g()],
                             help="EQS home disclosure flow — newest 30 items across the six categories",
                             description="The home-page disclosure flow: the newest 30 items "
                                         "across corporate / ad-hoc (§15 WpHG) / voting-rights "
                                         "(§40) / directors-dealings (§138) / uk-regulatory / "
                                         "other-CMI. Same 30-item window law as the company "
                                         "feed; the daily sweep is the archival duty")
    f_eqssearch = v.add_parser("de_eqs_search", parents=[g()],
                               help="EQS disclosure search (searchword x searchtype; ISIN/WKN join; pagination allowed)",
                               description="The disclosure search over /search-results/ — "
                                           "searchtype is a CLOSED 4-value set (all/news/"
                                           "company/events) validated locally: a wrong value "
                                           "silently degrades to 'all' upstream. THE JOIN "
                                           "LAW: an ISIN/WKN searchword resolves directly "
                                           "(DE0007164600 -> sap-se) and the companies section "
                                           "carries /company/{slug}/news/{uuid} coordinates "
                                           "(empty on searchtype=news by design). THE NOISIN "
                                           "SENTINEL LAW: rows without an ISIN carry "
                                           "data-news-isin=\"noisin{n}\" — surfaced as null. "
                                           "THE MISS LAW: zero hits is an honest empty. Pages "
                                           "2..N ride the plain GET /search-results/page/{N}/ "
                                           "form (allowed; unlike the company feed)")
    f_eqssearch.add_argument("--q", required=True,
                             help="Searchword: ISIN/WKN/company name/word (1-80 chars)")
    f_eqssearch.add_argument("--searchtype", default="all",
                             choices=["all", "news", "company", "events"],
                             help="Result type (closed 4-value set; wrong values degrade to all upstream)")
    f_eqssearch.add_argument("--page", type=int, default=1,
                             help="Result page (1..500; page 1 rides /search-results/, 2..N the /page/N/ form)")
    # —— 0.3.41 DE federal insolvency announcements (dictionary slot: de_inso between cz_ares and fdic) ——
    f_inso_reg = v.add_parser("de_inso_register_lookup", parents=[g()],
                              help="German federal insolvency announcements by register entry (HRB/HRA point lookup)",
                              description="neu.insolvenzbekanntmachungen.de: the register entry "
                                          "lookup — the hard join key against the commercial "
                                          "registers. The upstream demands the entry "
                                          "unambiguously: court + type + number all three (a "
                                          "half-filled entry is rejected: 'Der Registereintrag "
                                          "muss eindeutig belegt sein'). The court is given as "
                                          "the upstream code (R1101) or as the court name "
                                          "('Düsseldorf'; the 149 register courts are embedded). "
                                          "The row grain is the announcement, so one register "
                                          "entry returns several rows (openings, the discharge "
                                          "decision, the distribution list)")
    f_inso_reg.add_argument("--register-court", dest="register_court", required=True,
                            help="Registergericht — the upstream code (e.g. R1101) or the court name (e.g. Düsseldorf)")
    f_inso_reg.add_argument("--register-type", dest="register_type", required=True,
                            choices=["HRA", "HRB", "VR", "PR", "GNR", "GSR"],
                            help="Registerart (HRA/HRB/VR/PR/GNR/GSR)")
    f_inso_reg.add_argument("--register-number", dest="register_number", required=True,
                            help="Register number (the register's own number, e.g. 101036)")
    f_inso_reg.add_argument("--date-from", dest="date_from", default=None,
                            help="Window start YYYY-MM-DD (upstream param: ldi_datumVon; default today — widen it to cover the entity's lifetime)")
    f_inso_reg.add_argument("--date-to", dest="date_to", default=None,
                            help="Window end YYYY-MM-DD (upstream param: ldi_datumBis; default today; the portal published since 2022-01-03)")
    f_inso_reg.add_argument("--limit", type=int, default=20,
                            help="Rows to return (local payload wall 1-2000, default 20; total_matched echoes the full count)")
    f_inso_s = v.add_parser("de_inso_search", parents=[g()],
                            help="German federal insolvency announcements (search face — state/subject/window/name/case number)",
                            description="neu.insolvenzbekanntmachungen.de: a Jakarta Faces "
                                        "postback portal (one GET for the ViewState + the form "
                                        "action that carries the session, one form POST). The "
                                        "name field matches the surname / company designation "
                                        "EXACTLY, case-insensitively ('af-media gmbh' hits, "
                                        "'AF-Media' does not); the row grain is the "
                                        "announcement, not the case (one case carries several "
                                        "announcements on one day). The upstream refuses a "
                                        "window above its own cap ('maximale Trefferzahl "
                                        "beträgt 1000') — that answer comes back as a "
                                        "structured state, and the working grain is ONE STATE x "
                                        "ONE DAY (a state-day renders ~1,050-1,080 rows, a "
                                        "two-day state window is refused). The announcement "
                                        "full text needs a real browser click and is not in "
                                        "this face")
    f_inso_s.add_argument("--state", default=None,
                          choices=["BW", "BY", "BE", "BB", "HB", "HH", "HE", "MV", "NI", "NW",
                                   "RP", "SL", "SN", "ST", "SH", "TH"],
                          help="Bundesland (upstream param: scl_bundesland; the working grain is one state x one day)")
    f_inso_s.add_argument("--subject", default=None,
                          choices=["EROEFF", "ABWMASS", "SICHMASS", "ENT_VERF", "ENT_RSB",
                                   "ENT_AUF_VERF", "INSO_PLAN", "VERTVERZ", "SONST"],
                          help="Gegenstand (upstream param: scl_gegenstand; EROEFF = openings, ENT_RSB = discharge decisions)")
    f_inso_s.add_argument("--date-from", dest="date_from", default=None,
                          help="Window start YYYY-MM-DD (upstream param: ldi_datumVon; default today)")
    f_inso_s.add_argument("--date-to", dest="date_to", default=None,
                          help="Window end YYYY-MM-DD (upstream param: ldi_datumBis; default today)")
    f_inso_s.add_argument("--name", default=None,
                          help="Surname / company designation — matched EXACTLY, case-insensitively (upstream param: litx_firmaNachName)")
    f_inso_s.add_argument("--first-name", dest="first_name", default=None,
                          help="First name (upstream param: litx_vorname; the debtor cell reads 'Nachname, Vorname')")
    f_inso_s.add_argument("--seat", default=None,
                          help="Seat / residence (upstream param: litx_sitzWohnsitz)")
    f_inso_s.add_argument("--az", default=None,
                          help="Case number '<Abteilung> <SIGN> <lfd>/<Jahr>' (upstream param: iaz_aktenzeichen; SIGN in AR/IE/IK/IN; the Abteilung may be absent, e.g. 'IN 261/24')")
    f_inso_s.add_argument("--limit", type=int, default=20,
                          help="Rows to return (local payload wall 1-2000, default 20; total_matched echoes the full count)")
    # —— 0.3.56 DE Unternehmensregister live search (dictionary slot: de_register between de_inso and fdic) ——
    f_dereg = v.add_parser("de_register_search", parents=[g()],
                           help="German Unternehmensregister live search (unternehmensregister.de; --name exact XOR --q fuzzy)",
                           description="THE live DE company register (the offeneregister mirror "
                                       "is frozen at 2018): three-hop keyless chain — /api/"
                                       "search-token (1h validity, cached 45min) → RSC /de/"
                                       "suche → embedded JSON in the text/x-component stream. "
                                       "--name rides the exact channel (companyName + "
                                       "ExactMatch=true — BEST-EFFORT: the same query answered "
                                       "Siemens AG HRB 6684 on 11-02 and Siemens Energy AG "
                                       "HRB 252581 on 11-12; measured both days); --q rides "
                                       "the fuzzy companySearchTerm channel. Rows are the "
                                       "companyDto register entries — euid ('DED2601V.HRB6684')"
                                       " is THE EU interconnection key and register_court_code+"
                                       "register_number the compound join key (an HRB number is "
                                       "only unique per court); the company's publication event "
                                       "stream (announcements, free-PDF encrypted_payload) rides "
                                       "alongside in result.publications. 60 rows/page, "
                                       "--offset paging, 1,000-hit query cap (has_reached_results_"
                                       "limit flags it); deletedFlag = struck-off. The search hop "
                                       "is never cached (the token rides the URL)")
    f_dereg.add_argument("--name", default=None,
                         help="Company name, EXACT channel (upstream param: companyName with companyNameExactMatch=true; best-effort matching)")
    f_dereg.add_argument("--q", default=None,
                         help="Search term, FUZZY channel (upstream param: companySearchTerm; use when --name over-narrows)")
    f_dereg.add_argument("--offset", type=int, default=0,
                         help="Row offset (upstream param: from; 60 rows/page)")
    # —— 0.3.73 E15 DE Deutsche Börse T7 universe + Newsboard (dictionary slot: de_xetra after
    # de_register, before es_borme_day) ——
    f_dxinst = v.add_parser("de_xetra_instruments", parents=[g()],
                            help="Deutsche Börse T7 tradable-instruments master (cashmarket.deutsche-boerse.com; 153 cols verbatim)",
                            description="THE DE exchange universe: the T7 allTradableInstruments "
                                        "CSV — venue=xetra ≈5.5k rows (ETF/CS/ETN/ETC…), "
                                        "venue=frankfurt the bond-heavy ~56k variant (the CSV "
                                        "hangs under the Xetra section at boersefrankfurt; "
                                        "/Tradable-Instruments-Frankfurt/Downloads is a 404 "
                                        "decoy). The blob-hash CSV link re-resolves from the "
                                        "landing page on EVERY fetch (it versions on upload); "
                                        "rows 1-2 of the file carry Market + Date Last Update "
                                        "(the snapshot anchor). ISIN+WKN on every row — the German "
                                        "domestic key WKN joins BaFin disclosures; PAG "
                                        "(Product Assignment Group, AST0-style) is the issuer "
                                        "country pre-grouping. Row counts drift DAILY — every "
                                        "count is a snapshot, never a pinned constant.")
    f_dxinst.add_argument("--venue", default="xetra", choices=["xetra", "frankfurt"],
                          help="Trading venue: xetra (T7 master, default) or frankfurt (the bond-heavy variant, ~56k rows / ~50MB fetch)")
    f_dxinst.add_argument("--instrument-type", dest="instrument_type", default=None,
                          help="Local filter on 'Instrument Type' (ETF/CS/ETN/ETC/FUND/BOND…, exact match, case-insensitive)")
    f_dxinst.add_argument("--pag", default=None,
                          help="Local filter on 'Product Assignment Group' (AST0-style issuer country pre-grouping, exact match, case-insensitive)")
    f_dxinst.add_argument("--isin", default=None,
                          help="Local exact ISIN filter (e.g. AT000000STR1)")
    f_dxinst.add_argument("--limit", type=int, default=None,
                          help="Cap the returned rows (default: all matching rows)")
    f_dxnews = v.add_parser("de_xetra_newsboard", parents=[g()],
                            help="Xetra/Frankfurt Newsboard event stream, rolling window (RSS, latest 100 notices)",
                            description="THE DE exchange event wire: suspension/resumption "
                                        "(Aussetzung/Wiederaufnahme), dividend/interest and "
                                        "delisting notices as a 100-item RSS rolling window "
                                        "(~15h at probe cadence — hourly polling is the "
                                        "no-loss cadence; full history via "
                                        "de_xetra_newsboard_search). Titles carry the venue "
                                        "prefix (XETR:/XFRA:), the event class and the ISIN "
                                        "or mnemonic; all filters run locally on the fetched "
                                        "window.")
    f_dxnews.add_argument("--venue", default=None, choices=["XETR", "XFRA"],
                          help="Local filter on the title venue prefix")
    f_dxnews.add_argument("--event-type", dest="event_type", default=None,
                          help="Local substring filter on the event class (SUSPENSION, DIVIDEND, Aussetzung, Wiederaufnahme…)")
    f_dxnews.add_argument("--isin", default=None,
                          help="Local filter: ISIN (or mnemonic) appearing anywhere in the title")
    f_dxnews.add_argument("--limit", type=int, default=None,
                          help="Cap the returned rows (default: all matching rows of the window)")
    f_dxsrch = v.add_parser("de_xetra_newsboard_search", parents=[g()],
                            help="Newsboard FULL-HISTORY search (delisting notices back to the 2020 number block ride ISINs in the path)",
                            description="The DE exchange event archive: every notice ever "
                                        "posted, 100 hits/page, pageNum stateless. Query by "
                                        "ISIN, mnemonic or event word — the German word "
                                        "(Aussetzung/Wiederaufnahme) hits the native titles; "
                                        "DIVIDEND/INTEREST and INSTRUMENT_SUSPENSION batch "
                                        "notices are the high-volume classes.")
    f_dxsrch.add_argument("--query", required=True,
                          help="Search term (an ISIN, a mnemonic, or an event word — Aussetzung, Wiederaufnahme, delisting, DIVIDEND…)")
    f_dxsrch.add_argument("--page", type=int, default=1,
                          help="Result page, 1-based (100 hits/page)")
    f_dxsrch.add_argument("--limit", type=int, default=None,
                          help="Cap the returned rows")
    # —— 0.3.80 E23 DK short positions (dictionary slot: de_xetra_* < dk_ft_short_positions <
    # es_borme_day — 'de'<'dk'<'es'; dk-ft REUSES the legal-domain provider id: one host
    # www.finanstilsynet.dk one politeness bucket; monthly -ss-over-05-pct.xlsx
    # holder-level file, index-mapped 9 columns, comma-decimal law) ——
    f_dkshort = v.add_parser("dk_ft_short_positions", parents=[g()],
                             help="Danish net short positions — holder-level full history (monthly xlsx; 9,328 rows in the 2026-10 file)",
                             description="Finanstilsynet published net short positions: THE "
                                         "MONTHLY-FILE LAW (the theme page lists exactly the two "
                                         "most recent month-stamped files; latest yyyy-mm rides "
                                         "the fetch — new month = new cache entry); THE "
                                         "INDEX-MAP LAW (9 columns map by position, header "
                                         "strings differ per language sheet); THE COMMA-DECIMAL "
                                         "LAW ('1,47' -> 1.47 plus the raw); dual-CVR (holder "
                                         "CVR carries foreign registry ids verbatim); dd-mm-yyyy "
                                         "string dates; Aktiv/Historisk status column; history "
                                         "back to 2012-11-01 rides the same file")
    f_dkshort.add_argument("--offset", type=int, default=0,
                           help="Row offset after filters (>=0)")
    f_dkshort.add_argument("--limit", type=int, default=100,
                           help="Rows per page (1-10000, default 100)")
    f_dkshort.add_argument("--holder", default=None,
                           help="Position holder substring filter (case-insensitive, client-side)")
    f_dkshort.add_argument("--isin", default=None,
                           help="ISIN exact filter (client-side)")
    f_dkshort.add_argument("--status", default=None,
                           help="Aktiv|Historisk exact filter (client-side)")
    # —— 0.3.45 ES BORME daily gazette register pair（lexicographic slot: es_borme between edgar_fts and es_cnmv）——
    f_borme_day = v.add_parser("es_borme_day", parents=[g()],
                               help="BORME daily gazette inventory (one publication day's notices; no-publication day = published:false)",
                               description="www.boe.es/borme/dias/{y}/{m}/{d}/: the day's <li class=dispo> rows — "
                                           "each carries its BORME-A-*/BORME-B-*/BORME-C-* id (the key; the prefix is "
                                           "the subsection: A = SECCIÓN PRIMERA Empresarios actos inscritos — ids carry "
                                           "the boletin segment, BORME-A-2026-212-03; B = SECCIÓN PRIMERA otros actos "
                                           "publicados; C = SECCIÓN SEGUNDA anuncios — ids without it, BORME-C-2026-5782) "
                                           "and its signed-PDF path. Weekends / gazette holidays answer 404 upstream — "
                                           "structured as published:false, never an error; a future date is refused "
                                           "locally. ids chain into es_borme_notice (the day page carries no xml.php links).")
    f_borme_day.add_argument("--date", required=True,
                             help="Publication day YYYY-MM-DD (REQUIRED, zero-padded; corpus reaches back to 2005 day by day)")
    f_borme_day.add_argument("--kind", default=None, choices=["A", "B", "C"],
                             help="Subsection filter: A (SECCIÓN PRIMERA actos inscritos), B (SECCIÓN PRIMERA otros actos publicados), C (SECCIÓN SEGUNDA anuncios); omit for the whole day")
    f_borme_day.add_argument("--limit", type=int, default=20,
                             help="Rows to return (local slice wall 1-100, default 20; total_matched echoes the day's count; the census always reports the WHOLE day)")
    f_borme_no = v.add_parser("es_borme_notice", parents=[g()],
                              help="one BORME notice, machine-readable XML (A/B: companies+event paragraphs; C: announcement text verbatim)",
                              description="www.boe.es/diario_borme/xml.php?id=…: A/B notices (SECCIÓN PRIMERA Empresarios) parse as "
                                          "companies[] (<p class=articulo>ORDER - NAME.</p> opens; <p class=parrafo> appends events — "
                                          "Constitución/Nombramientos/Reelecciones/…, the trailing «Datos registrales» sheet string; 1:1 "
                                          "measured MADRID 756/756); C notices (SECCIÓN SEGUNDA) are parrafo-only announcement text "
                                          "with a <departamento> heading. NO NIF/registration number in the body — joins ride name + "
                                          "Datos registrales. BORME-S-* summary ids are refused (upstream 400s); unknown ids answer "
                                          "upstream_not_found.")
    f_borme_no.add_argument("--id", required=True,
                            help="Notice id BORME-A-YYYY-N / BORME-C-YYYY-N (REQUIRED; take ids from the es_borme_day face)")
    f_borme_no.add_argument("--name", default=None,
                            help="Company-name substring (local contains, NFKC+casefold, A notices only — the upstream has no query surface)")
    f_borme_no.add_argument("--order", type=int, default=None,
                            help="Articulo ORDER number, exact (e.g. 756 = the 756th company in the notice)")
    f_borme_no.add_argument("--limit", type=int, default=20,
                            help="Companies to return (local slice wall 1-100, default 20; total_matched echoes the notice's company count)")
    # —— 0.3.44 ES CNMV entidades single register face（lexicographic slot: es_cnmv between de_inso and fdic）——
    f_cnmv = v.add_parser("es_cnmv_entities", parents=[g()],
                          help="CNMV supervised-entity register (one category per call, keyless full-list local scan)",
                          description="www.cnmv.es/portal/consultas/listadoentidad.aspx?id=1&tipoent=0..13: "
                                      "FOURTEEN categories, one shot each (no key, no pagination, no POST — "
                                      "te=10's __VIEWSTATE shell is inert under GET). 1,760 entities live "
                                      "2026-11-04; te=4 (EEA investment firms passported, 812) and te=10 (EU "
                                      "credit entities passported, 469) are Spain's view of the European "
                                      "financial passport. The row is <li class=blocks-single> with the "
                                      "entity's own detail href as its key (TEN endpoint×tipo kinds); NIFs "
                                      "come dashed AND bare — normalised for joins; portfolio_managers and "
                                      "eu_credit_subsidiaries_passport are EMPTY categories (the register "
                                      "returns a normal titled page with zero rows). The cookie banner "
                                      "occupies <h1> on the big pages — the title is read from <title>.")
    f_cnmv.add_argument("--category", required=True, choices=list(es_cnmv.CATEGORIES),
                        help="Register category (14-slug closed set, REQUIRED — one GET per category; "
                             "securities_firms 113 / financial_advisers 92 / eea_investment_firms_passport 812 / "
                             "spanish_credit_entities 102 / eu_credit_passport 469 / national_financial_advisers 60 / …)")
    f_cnmv.add_argument("--name", default=None,
                        help="Entity-name substring (local contains, NFKC+casefold — the upstream has no query surface)")
    f_cnmv.add_argument("--nif", default=None,
                        help="Spanish NIF, exact (national entities only; dashed A-83217281 and bare B22526768 forms both accepted, normalised for the match)")
    f_cnmv.add_argument("--numero", default=None,
                        help="Official register number, exact (the passport/branch families key on numero, not NIF)")
    f_cnmv.add_argument("--limit", type=int, default=20,
                        help="Rows to return (local slice wall 1-100, default 20; total_matched echoes the full category count)")
    # —— 0.3.57 ES OEPM industrial-property gazette index（dictionary slot: es_oepm between es_cnmv and fdic）——
    f_oepm = v.add_parser("es_oepm_bopi", parents=[g()],
                          help="OEPM BOPI issue index (one publication day's gazette metadata + the tomo's chapter/modality references)",
                          description="sede.oepm.gob.es/apibopiweb/publicacionesBopiTomoYFecha/{tomo}/"
                                      "{DD-MM-YYYY}: the issue's UCM artifact keys (idPdfUcm/"
                                      "idXmlUcm/idHtmlUcm — the whole issue's documents, a second "
                                      "surface out of scope). id and fechaPublicacion arrive null "
                                      "upstream on every measured issue — kept verbatim. The "
                                      "no-issue negative is a CHANNEL WALL: weekends AND pre-digital "
                                      "dates (1995 measured) answer 200 with a ZERO-BYTE body; the op "
                                      "declares accept:'text' so the empty body passes and surfaces "
                                      "published:false, never an error. The tomo's chapter list "
                                      "([{\"13\": \"1. MARCAS\"}, …]) and modality code map (F "
                                      "transfer / K rename / L license) ride along as reference "
                                      "(cached 7d). Tomo 1 = marcas, tomo 2 = patents / utility "
                                      "models / designs")
    f_oepm.add_argument("--tomo", required=True, type=int, choices=[1, 2],
                        help="BOPI volume (1 = marcas/trademarks, 2 = patents, utility models, designs; REQUIRED)")
    f_oepm.add_argument("--date", required=True,
                        help="Publication day YYYY-MM-DD (REQUIRED, zero-padded, weekdays only — BOPI publishes weekday daily)")
    # —— 0.3.59 EU EIOPA IORP register (letters slot: es_oepm_bopi < eu_eiopa_iorps < fdic_failures) ——
    f_eiopa = v.add_parser("eu_eiopa_iorps", parents=[g()],
                           help="EIOPA IORP register (6,099 occupational pension schemes, POST API)",
                           description="EIOPA register of occupational pension schemes (keyless): per "
                                       "scheme the official name, home/operating country, NCA, "
                                       "address, managing entity (the join key onto insurers), "
                                       "registration window, cross-border status, LEI, id code. "
                                       "Enumeration face — page is 1-BASED (page 0 answers upstream "
                                       "400); sortField hardcoded 'id' (an invalid one silently "
                                       "clamps the register to totalItems 0); no term filter (the "
                                       "data-table filter vocabulary is unmeasured) — enumerate "
                                       "and filter locally")
    f_eiopa.add_argument("--limit", type=int, default=100, help="Rows (upstream body: pageSize; wall 1-100)")
    f_eiopa.add_argument("--page", type=int, default=1, help="Page, 1-BASED (upstream body: page; 0 → upstream 400)")
    # —— 0.3.74 E16 ESEF register (dictionary slot: eu_eiopa_iorps < eu_esef_facts < eu_esef_filings < eu_euronext_instrument_search) ——
    f_esef_fc = v.add_parser("eu_esef_facts", parents=[g()],
                             help="ESEF structured IFRS facts of one annual report (filings.xbrl.org XBRL-JSON → compact rows)",
                             description="The numeric skeleton of one ESEF annual report: every entity-level IFRS "
                                         "fact as a row (concept, value, value_num, decimals, unit, period, entity). "
                                         "Select the report by --filing-id (the numeric id on eu_esef_filings rows) "
                                         "OR by issuer --lei (latest period_end wins; --period-end picks another "
                                         "period). Defaults = the report's own period, annual durations only, "
                                         "entity-level numeric facts; --all-periods / --include-interim / "
                                         "--include-dimensions / --include-text widen it. Concept matching is "
                                         "case-insensitive with a trailing * wildcard — 'Revenue*' catches both "
                                         "ifrs-full:Revenue and RevenueFromContractsWithCustomers (issuers tag "
                                         "revenue variously)")
    f_esef_fc.add_argument("--filing-id", dest="filing_id", default=None,
                           help="Numeric ESEF filing id (from eu_esef_filings rows) — exactly one of --filing-id / --lei")
    f_esef_fc.add_argument("--lei", default=None,
                           help="Issuer LEI, exact — exactly one of --filing-id / --lei; picks the latest period_end filing")
    f_esef_fc.add_argument("--period-end", dest="period_end", default=None,
                           help="Period end YYYY-MM-DD (with --lei: pick that period's filing; default = latest)")
    f_esef_fc.add_argument("--concept", action="append", default=None,
                           help="Concept filter, repeatable, case-insensitive, trailing * wildcard (e.g. Revenue*, ifrs-full:ProfitLoss)")
    f_esef_fc.add_argument("--all-periods", dest="all_periods", action="store_true",
                           help="Keep every period of the filing, not just the report's own period")
    f_esef_fc.add_argument("--include-interim", dest="include_interim", action="store_true",
                           help="Also keep interim (half-year) durations — default annual only")
    f_esef_fc.add_argument("--include-dimensions", dest="include_dimensions", action="store_true",
                           help="Also keep dimensional facts (segment/member breakdowns) — default entity-level only")
    f_esef_fc.add_argument("--include-text", dest="include_text", action="store_true",
                           help="Also keep non-numeric (text) facts — default numeric only")
    f_esef_fc.add_argument("--limit", type=int, default=None,
                           help="Cap the rows (default unlimited — the full fact list of the report)")
    f_esef_fl = v.add_parser("eu_esef_filings", parents=[g()],
                             help="ESEF annual-report register — 27,817 filings / 7,505 EEA issuers (filings.xbrl.org, keyless)",
                             description="The EU Transparency Directive ESEF register: one row per inline-XBRL "
                                         "annual report (period_end, country, fxo_id — suffix -0 original, -1… "
                                         "amended — date_added, processed, error/warning/inconsistency counts + "
                                         "the absolute viewer / package (zip) / report (inline XHTML) / "
                                         "XBRL-JSON URLs). GB 2,982 filings / 806 issuers, DK 2,247, SE 1,841, "
                                         "NO 1,199, FR 1,188…; DE and IE absent. lei is exact "
                                         "(entity.identifier), name a case-insensitive partial match, country "
                                         "repeatable (2-letter). page is 1-BASED; beyond the last page = empty "
                                         "rows with total unchanged")
    f_esef_fl.add_argument("--lei", default=None, help="Issuer LEI, exact (upstream filter: entity.identifier eq)")
    f_esef_fl.add_argument("--name", default=None,
                           help="Issuer name, case-insensitive partial (upstream: entity.name ilike %%..%%)")  # %% — argparse printf-expands help strings
    f_esef_fl.add_argument("--country", action="append", default=None,
                           help="Issuer country, 2-letter, repeatable (upstream: country in [gb, dk, …])")
    f_esef_fl.add_argument("--period-end", dest="period_end", default=None,
                           help="Exact period end YYYY-MM-DD (upstream: period_end eq)")
    f_esef_fl.add_argument("--period-from", dest="period_from", default=None,
                           help="Period-end lower bound YYYY-MM-DD (upstream: period_end ge)")
    f_esef_fl.add_argument("--period-to", dest="period_to", default=None,
                           help="Period-end upper bound YYYY-MM-DD (upstream: period_end le)")
    f_esef_fl.add_argument("--added-from", dest="added_from", default=None,
                           help="date_added lower bound YYYY-MM-DD (upstream: date_added ge)")
    f_esef_fl.add_argument("--added-to", dest="added_to", default=None,
                           help="date_added upper bound YYYY-MM-DD (upstream: date_added le)")
    f_esef_fl.add_argument("--fxo-id", dest="fxo_id", default=None,
                           help="Exact filing key with suffix (e.g. 2138002P5RNKC5W2JZ46-2025-02-28-ESEF-GB-0)")
    f_esef_fl.add_argument("--sort", default="processed",
                           help="processed | period_end | date_added | country | fxo_id | warning_count (order prefix - = desc)")
    f_esef_fl.add_argument("--order", default="desc", help="asc | desc (default desc — newest processed first)")
    f_esef_fl.add_argument("--page", type=int, default=1,
                           help="Page, 1-BASED (upstream param: page[number]; 0 → upstream 400)")
    f_esef_fl.add_argument("--limit", type=int, default=30,
                           help="Rows (upstream param: page[size]; 1-1000; 1001 → upstream 400)")
    # —— 0.3.68 E10 exchange faces (dictionary slot: eu_eiopa < eu_euronext < fdic_failures) ——
    f_eunx = v.add_parser("eu_euronext_instrument_search", parents=[g()],
                          help="Euronext instrument resolver — ISIN / name / mnemonic (live.euronext.com searchJSON; keyless)",
                          description="One query resolves across all seven Euronext markets: rows "
                                      "carry isin/mic/name + the venue-specific symbol (parsed out "
                                      "of the html label) + the detail-page link "
                                      "(/en/product/equities/{ISIN}-{MIC}). One ISIN lists on "
                                      "MULTIPLE venues (Air Liquide FR0000120073 → XPAR + MTAH) — "
                                      "the join key is the ISIN+MIC pair, never the bare ISIN. An "
                                      "unknown q returns a 'No results found' sentinel row "
                                      "upstream; the engine drops it, zero hits is a legal answer")
    f_eunx.add_argument("--q", required=True,
                        help="ISIN, company name, or ticker mnemonic (upstream param: q; e.g. NL0010273215 / 'Air Liquide' / TTE)")
    # —— 0.3.58 FDIC BankFind siblings (dictionary order: fdic_failures < fdic_financials < fdic_history < fdic_institutions < fdic_locations; filters required — the local whole-database safety wall) ——
    f3f = v.add_parser("fdic_failures", parents=[g()],
                       help="US bank failure history 1934→today (FDIC /banks/failures; --filters required)",
                       description="FDIC failures: 4,117 rows 1934→today. filters like 'CERT:3510' or "
                                   "'PSTALP:TX' (the state field on this index is PSTALP — STALP/CITY/"
                                   "NAME text filters answer a SILENT zero); FAILDATE normalized "
                                   "M/D/YYYY→ISO in place; pre-1960 rows carry CERT null (FUND is "
                                   "the then-key)")
    f3f.add_argument("--filters", required=True, help="Structured filter (upstream param: filters; e.g. 'CERT:3510' or 'PSTALP:TX' — state field on this index is PSTALP, STALP answers a silent zero)")
    f3f.add_argument("--fields", default=None, help="Column whitelist override (upstream param: fields; comma-separated — invalid names are SILENTLY DROPPED upstream)")
    f3f.add_argument("--limit", type=int, default=20, help="Rows to return (upstream param: limit; wall 10000 — 400 validate:too_big above)")
    f3f.add_argument("--offset", type=int, default=0, help="Row offset (upstream param: offset; row-based)")
    f3f.add_argument("--sort-by", dest="sort_by", default=None, help="Sort column (upstream param: sort_by, e.g. FAILDATE)")
    f3f.add_argument("--sort-order", dest="sort_order", default=None, choices=["asc", "desc"], help="Sort direction (upstream param: sort_order)")

    f3n = v.add_parser("fdic_financials", parents=[g()],
                       help="US bank quarterly financial statements (FDIC /banks/financials; --filters required)",
                       description="FDIC financials: quarterly statements of financial health (CERT:628 = "
                                   "170 quarters back to 1984, newest first by default). REPDTE 'YYYYMMDD'→ISO "
                                   "in place; ASSET/DEP/EQ/NETINC are $ THOUSANDS — the suite's own convention, "
                                   "passed through verbatim, never rescaled")
    f3n.add_argument("--filters", required=True, help="Structured filter (upstream param: filters; e.g. 'CERT:628'")
    f3n.add_argument("--fields", default=None, help="Column whitelist override (upstream param: fields; 161 columns upstream — invalid names SILENTLY DROPPED)")
    f3n.add_argument("--limit", type=int, default=20, help="Rows to return (upstream param: limit; wall 10000)")
    f3n.add_argument("--offset", type=int, default=0, help="Row offset (upstream param: offset; row-based)")
    f3n.add_argument("--sort-by", dest="sort_by", default=None, help="Sort column (upstream param: sort_by, e.g. REPDTE)")
    f3n.add_argument("--sort-order", dest="sort_order", default=None, choices=["asc", "desc"], help="Sort direction (upstream param: sort_order)")

    f3h = v.add_parser("fdic_history", parents=[g()],
                       help="US bank structural-change log (FDIC /banks/history; --filters required)",
                       description="FDIC history: per-CERT change log, 585,634 rows (CERT:628 = 13,418). "
                                   "CHANGECODE_DESC is the human sentence ('Branch Acquired in Merger/"
                                   "Consolidation/Failure'); EFFDATE ISO; ENDDATE '9999-12-31' sentinel → null "
                                   "= still-open change; INSTNAME/FRM_OFF_NAME the rename pair")
    f3h.add_argument("--filters", required=True, help="Structured filter (upstream param: filters; e.g. 'CERT:628')")
    f3h.add_argument("--fields", default=None, help="Column whitelist override (upstream param: fields; ~140 columns upstream)")
    f3h.add_argument("--limit", type=int, default=20, help="Rows to return (upstream param: limit; wall 10000)")
    f3h.add_argument("--offset", type=int, default=0, help="Row offset (upstream param: offset; row-based)")
    f3h.add_argument("--sort-by", dest="sort_by", default=None, help="Sort column (upstream param: sort_by, e.g. EFFDATE)")
    f3h.add_argument("--sort-order", dest="sort_order", default=None, choices=["asc", "desc"], help="Sort direction (upstream param: sort_order)")

    f3 = v.add_parser("fdic_institutions", parents=[g()],
                      help="US insured-bank master record (FDIC BankFind; --search/--filters raw channels)",
                      description="FDIC institutions: ES search × structured filters are combinable raw channels (search 'NAME:\"…\"' / filters 'CERT:n'); no upstream limit wall (10,000 verified)")
    f3.add_argument("--search", default=None, help="ES full-text (upstream param: search; e.g. 'NAME:\"First National\" AND ST:TX')")
    f3.add_argument("--filters", default=None, help="Structured filter (upstream param: filters; e.g. 'CERT:628' or 'ST:TX AND CITY:Dallas')")
    f3.add_argument("--limit", type=int, default=5, help="Rows to return (upstream param: limit; no wall verified ≤10000, default 5)")

    f3l = v.add_parser("fdic_locations", parents=[g()],
                       help="US bank branch/office roster (FDIC /banks/locations; --filters required)",
                       description="FDIC locations: the branch/office roster (CERT:628 = 5,414 offices). "
                                   "MAINOFF=1 marks the head office; SERVTYPE_DESC the service type; "
                                   "OFFNAME/OFFNUM the office identity; rows verbatim")
    f3l.add_argument("--filters", required=True, help="Structured filter (upstream param: filters; e.g. 'CERT:628' or 'STALP:MI AND MAINOFF:1')")
    f3l.add_argument("--fields", default=None, help="Column whitelist override (upstream param: fields; 37 columns upstream)")
    f3l.add_argument("--limit", type=int, default=20, help="Rows to return (upstream param: limit; wall 10000)")
    f3l.add_argument("--offset", type=int, default=0, help="Row offset (upstream param: offset; row-based)")
    f3l.add_argument("--sort-by", dest="sort_by", default=None, help="Sort column (upstream param: sort_by)")
    f3l.add_argument("--sort-order", dest="sort_order", default=None, choices=["asc", "desc"], help="Sort direction (upstream param: sort_order)")

    # —— 0.3.80 E23 FI FINSA short positions (dictionary slot: fdic_* < fi_finsa_short_positions <
    # fi_ytj_companies — 'f'<'y'; the DataTables payload-shape gate + native server paging) ——
    f_fishort = v.add_parser("fi_finsa_short_positions", parents=[g()],
                             help="Finnish net short positions register (FIN-FSA DataTables; current live or all full history 11,059 rows)",
                             description="finanssivalvonta.fi net short positions: THE "
                                         "PAYLOAD-SHAPE GATE (the datatable answers only the "
                                         "faithful DataTables server-side state — NAMED column "
                                         "keys + per-column searchable/orderable/search "
                                         "sub-fields + global search + order + draw/start/length "
                                         "+ X-Requested-With; numeric keys or a bare payload "
                                         "get HTTP 500; no cookie needed, honest UA passes); "
                                         "THE NATIVE-PAGING LAW (offset/limit map onto "
                                         "start/length — the SERVER pages, total rides "
                                         "recordsTotal). --scope current (live, 32 rows) or all "
                                         "(full history back to 2013); percent values are "
                                         "honest floats (0.51 = 0.51%)")
    f_fishort.add_argument("--scope", default="current", choices=["current", "all"],
                           help="current = live register; all = full holder-level history")
    f_fishort.add_argument("--offset", type=int, default=0,
                           help="Row start (maps to DataTables start — server-side paging)")
    f_fishort.add_argument("--limit", type=int, default=100,
                           help="Rows per page (maps to DataTables length; 1-10000, default 100)")
    f4 = v.add_parser("fi_ytj_companies", parents=[g()],
                       help="Finnish business register records (PRH YTJ v3; --name search XOR --business-id direct)",
                       description="YTJ v3 companies: name contains-match hits historical/branch names; businessId direct lookup; pagination params are silently ignored upstream — fixed ~63-row pages, totalResults is the real total")
    f4.add_argument("--name", default=None, help="Company name (upstream param: name; contains-match incl. historical names)")
    f4.add_argument("--business-id", dest="business_id", default=None,
                     help="Business id, 0194099-3 form (upstream param: businessId; spaces ok)")
    # —— 0.3.58 FR INPI accounting ratios pair (dictionary slot: fi_ytj_companies < fr_inpi_ratios < fr_inpi_ratios_sectors < fr_recherche_search) ——
    f4i = v.add_parser("fr_inpi_ratios", parents=[g()],
                       help="FR company accounting ratios per fiscal year (INPI open data; --siren 9-digit exact)",
                       description="INPI ratios_inpi_bce via data.economie.gouv.fr (ODS v2.1, keyless — the "
                                   "only keyless surface over RNE accounts; data.inpi.fr itself is account+"
                                   "WAF gated): ~6.8M rows of per-SIREN per-fiscal-year ratios — CA/marge "
                                   "brute/EBE/EBIT/résultat net levels + taux d'endettement/liquidité/"
                                   "autonomie/credit clients-fournisseurs jours ratios. Values are € "
                                   "thousands verbatim; confidentiality walled to the register's own four-"
                                   "value disclosure tier (Public/Partiellement confidentiel/RAPCAC/"
                                   "Publication simplifiee)")
    f4i.add_argument("--siren", default=None, help="FR company key, exactly 9 digits (upstream where: siren=\"…\" — quoted by the module; SIRET roots refused)")
    f4i.add_argument("--type-bilan", dest="type_bilan", default=None, help="Balance-sheet kind (upstream where: type_bilan; C=complet, S=simplifié — verbatim)")
    f4i.add_argument("--confidentiality", default=None, help="Disclosure tier (upstream where: confidentiality; closed set Public / Partiellement confidentiel / RAPCAC / Publication simplifiee)")
    f4i.add_argument("--date-cloture", dest="date_cloture", default=None, help="Fiscal-year close date exact (upstream where: date_cloture_exercice; YYYY-MM-DD)")
    f4i.add_argument("--limit", type=int, default=20, help="Rows to return (upstream param: limit; ODS v2.1 ceiling 100)")
    f4i.add_argument("--offset", type=int, default=0, help="Row offset (upstream param: offset)")

    f4s = v.add_parser("fr_inpi_ratios_sectors", parents=[g()],
                       help="FR sector ratio benchmarks at q10-q90 quantiles (INPI open data; --classe-naf NAF class)",
                       description="INPI ratios_inpi_bce_sectors (22,159 rows, 94 columns): the sector "
                                   "benchmark panel — classe_naf (NAF rev.2 class, e.g. 1102) × classe_ca "
                                   "(turnover band, '<2M' spelling verbatim) × exercice, every ratio at "
                                   "q10/q25/q50/q75/q90. The benchmark an individual company's "
                                   "fr_inpi_ratios row compares against — the pairing IS the product")
    f4s.add_argument("--classe-naf", dest="classe_naf", default=None, help="NAF rev.2 class code, 4-digit (upstream where: classe_naf; e.g. 1102)")
    f4s.add_argument("--classe-ca", dest="classe_ca", default=None, help="Turnover band (upstream where: classe_ca; upstream spelling '<2M' verbatim)")
    f4s.add_argument("--exercice", default=None, help="Fiscal year, 4 digits (upstream where: exercice)")
    f4s.add_argument("--limit", type=int, default=20, help="Rows to return (upstream param: limit; ceiling 100)")
    f4s.add_argument("--offset", type=int, default=0, help="Row offset (upstream param: offset)")
    # —— 0.3.4 FR annuaire realtime search face (recherche-entreprises) ——
    # —— 0.3.4 FR annuaire realtime search face (recherche-entreprises) ——
    f5 = v.add_parser("fr_recherche_search", parents=[g()],
                       help="French registry aggregate search (annuaire-entreprises; --q name/officer-name/SIREN)",
                       description="etalab recherche-entreprises: one q for company name, officer name (cross-company mandate search) or SIREN direct lookup; rich rows with dirigeants (person + corporate slots), finances, tva; etat_administratif A=active/C=ceased true filter")
    f5.add_argument("--q", required=True,
                     help="Query: company name / officer name / SIREN (upstream param: q; name search hits historical names, officer names give cross-company mandates)")
    f5.add_argument("--page", type=int, default=None, help="Page, 1-based (upstream param: page; walk while page<=total_pages)")
    f5.add_argument("--per-page", dest="per_page", type=int, default=10,
                     help="Rows per page (upstream param: per_page; hard wall 1-25 upstream-verified, default 10)")
    f5.add_argument("--etat-administratif", dest="etat_administratif", default=None,
                     help="Lifecycle filter (upstream param: etat_administratif; A=active, C=ceased — true filter, ceased rows carry date_fermeture)")
    # —— 0.3.53 FR Regafi ACPR pair (dictionary slot: fr_recherche_search < fr_regafi_authorisations < fr_regafi_entities < gb_*; registration order == FLAT order) ——
    f5a = v.add_parser("fr_regafi_authorisations", parents=[g()],
                       help="French ACPR per-authorisation timeline (regafi.fr ODS v2.1 prd-banque-autorisations; keyless)",
                       description="One row per authorisation the ACPR granted — 31,107 rows live "
                                   "2026-11-10. id_referentiel joins fr_regafi_entities; date_debut "
                                   "runs 1946→today; the *_json columns carry the per-service blocks "
                                   "with their own effective dates (services de paiement, cryptos, "
                                   "cautions réglementées…), parsed in place. nature = the register's "
                                   "own seven-word vocabulary (exact); situation = closed ACTIF/MANDAT "
                                   "pair; categorie passes verbatim.")
    f5a.add_argument("--id-referentiel", dest="id_referentiel", default=None,
                     help="Entity join key (upstream where: id_referentiel=<int> — the register's own key, from fr_regafi_entities rows)")
    f5a.add_argument("--categorie", default=None,
                     help="Authorisation family (upstream where: categorie=…; e.g. Établissement de Crédit; pass verbatim)")
    f5a.add_argument("--nature", default=None,
                     help="Authorisation nature (upstream where: nature_autorisation=…; Agrément/Autorisation/Habilitation/Enregistrement/Approbation/Inscription liste/Exemption d'agrément — exact match)")
    f5a.add_argument("--situation", default=None,
                     help="Lifecycle (upstream where: situation=…; closed pair ACTIF | MANDAT)")
    f5a.add_argument("--limit", type=int, default=20,
                     help="Rows to return (upstream param: limit; 1-100 the ODS v2.1 ceiling, default 20)")
    f5a.add_argument("--offset", type=int, default=0,
                     help="Row offset (upstream param: offset; >=0; total_count is echoed for arithmetic)")
    f5b = v.add_parser("fr_regafi_entities", parents=[g()],
                       help="French ACPR supervised-entity register (regafi.fr ODS v2.1 prd-banque-entites; keyless)",
                       description="The supervised financial-entity roster — 25,890 rows live "
                                   "2026-11-10. id_referentiel is the official key; siren + lei are "
                                   "the dual hard keys (SIREN joins the FR company master, LEI joins "
                                   "GLEIF); id_entite_parente carries the parent edge; nom_commerciaux "
                                   "rides parsed (renaming history); categorie is multi-valued "
                                   "(Agent PSP 22,485 / Entreprise d'Investissement 1,009 / "
                                   "Établissement de Crédit 941 / Etablissement de paiement 584 / "
                                   "Établissement de Monnaie Électronique 320 …).")
    f5b.add_argument("--siren", default=None,
                     help="SIREN exact lookup (upstream where: siren=… — the FR company-master hard key)")
    f5b.add_argument("--lei", default=None,
                     help="LEI exact lookup (upstream where: lei=… — the GLEIF hard key)")
    f5b.add_argument("--categorie", default=None,
                     help="Category filter (upstream where: categorie=…; multi-valued upstream — an OR membership; 24-value vocabulary, pass verbatim)")
    f5b.add_argument("--pays", default=None,
                     help="Country filter (upstream where: pays=…; e.g. FRANCE)")
    f5b.add_argument("--q", default=None,
                     help="Name full-text (upstream where: search(denomination, …) — assembled locally; quotes refused)")
    f5b.add_argument("--limit", type=int, default=20,
                     help="Rows to return (upstream param: limit; 1-100 the ODS v2.1 ceiling, default 20)")
    f5b.add_argument("--offset", type=int, default=0,
                     help="Row offset (upstream param: offset; >=0; total_count is echoed for arithmetic)")
    f6 = v.add_parser("gb_contracts_finder_published_notices", parents=[g()],
                       help="UK below-threshold contracts (Contracts Finder OCDS; bare dates legal here)",
                       description="Sub-threshold UK contracts: publishedFrom/publishedTo are bare dates (opposite of FTS); no window → our rolling 7-day default (upstream returns empty without one); --stages filters tender|award (upstream 400 self-validates); --name = client-side contains filter")
    f6.add_argument("--name", default=None, help="Company name — client-side contains filter (no upstream name-search param exists)")
    f6.add_argument("--stages", default=None,
                     help="OCDS stage filter (upstream param: stages; tender|award — invalid → upstream 400 self-describing; absent = mixed feed; 0.2.9 audit)")
    f6.add_argument("--published-from", dest="published_from", default=None,
                     help="Window start YYYY-MM-DD, bare (upstream param: publishedFrom; default 7 days back)")
    f6.add_argument("--published-to", dest="published_to", default=None,
                     help="Window end YYYY-MM-DD, bare (upstream param: publishedTo; default today)")
    f6.add_argument("--limit", type=int, default=10, help="Rows (upstream param: limit; 1-100; with --name = matches cap, fetch stays 100)")
    f6.add_argument("--cursor", default=None, help="Pagination cursor (upstream param: cursor; pass the same window when walking)")
    # —— 0.3.74 E16 FCA data-API family (dictionary slot: gb_contracts_finder_* < gb_fca_* < gb_fts_*; ONE endpoint,
    # api.data.fca.org.uk/search?index=…, FOUR indexes — dates in YYYY-MM-DD here, converted per index) ——
    f_firds = v.add_parser("gb_fca_firds_search", parents=[g()],
                           help="FCA FIRDS instrument register — 169.6M published+active instruments (api.data.fca.org.uk, keyless)",
                           description="The FCA Financial Instrument Data Search: every UK-reportable instrument "
                                       "line (shares, bonds, ETFs, securitisations, warrants…) with own ISIN, "
                                       "trading venue MIC, issuer LEI, CFI classification and life-cycle dates. "
                                       "Six criteria AND together, each a plain string; --keyword is FREE TEXT and "
                                       "mutually exclusive with the criteria. Default = published + active lines "
                                       "only (--include-inactive adds terminated lines); never-published internal "
                                       "records are always excluded upstream. Dates are publication-window bounds "
                                       "on the --date-field; a bare --from-date is legal (the engine fills the "
                                       "far-future upper bound the index demands)")
    f_firds.add_argument("--fininstrmgnlattrbts-id", dest="fininstrmgnlattrbts_id", default=None,
                         help="Own ISIN of the instrument line (upstream criterion: exact)")
    f_firds.add_argument("--tradgvnrltdattrbts-id", dest="tradgvnrltdattrbts_id", default=None,
                         help="Trading venue MIC, uppercased by the engine (upstream criterion; e.g. XLON)")
    f_firds.add_argument("--isin-sngl-noindx", dest="isin_sngl_noindx", default=None,
                         help="Underlying ISIN for non-equity lines (upstream criterion: exact)")
    f_firds.add_argument("--isin-bskt", dest="isin_bskt", default=None, help="Basket ISIN (upstream criterion: exact)")
    f_firds.add_argument("--issr", default=None, help="Issuer LEI (upstream criterion: exact, uppercased by the engine)")
    f_firds.add_argument("--fininstrmgnlattrbts-clssfctntp", dest="fininstrmgnlattrbts_clssfctntp", default=None,
                         help="CFI classification code, exact 6 chars (e.g. ESVUFR ordinary shares; no wildcard upstream)")
    f_firds.add_argument("--keyword", default=None,
                         help="Free-text search across the register — mutually exclusive with every criterion and date flag")
    f_firds.add_argument("--include-inactive", dest="include_inactive", action="store_true",
                         help="Also return terminated/inactive lines (default: active lines only)")
    f_firds.add_argument("--date-field", dest="date_field", default="publication",
                         help="publication | first_trade | termination — which life-cycle date the window filters")
    f_firds.add_argument("--from-date", dest="from_date", default=None, help="Window start YYYY-MM-DD (upstream form dd/MM/yyyy)")
    f_firds.add_argument("--to-date", dest="to_date", default=None,
                         help="Window end YYYY-MM-DD (upstream form dd/MM/yyyy; --from-date alone is legal — the engine fills the to bound)")
    f_firds.add_argument("--sort", default="fininstrmgnlattrbts_id", help="One of the 9 verified FIRDS sort keys (default fininstrmgnlattrbts_id)")
    f_firds.add_argument("--order", default="asc", help="asc | desc")
    f_firds.add_argument("--offset", type=int, default=0, help="Row offset (upstream body: from; offset+limit ≤ 10,000 window law)")
    f_firds.add_argument("--limit", type=int, default=20,
                         help="Rows (upstream body: size; offset+limit ≤ 10,000 window law; engine caps 5,000)")
    f_nsm = v.add_parser("gb_fca_nsm_search", parents=[g()],
                         help="UK National Storage Mechanism — 5.57M regulatory disclosures (api.data.fca.org.uk, keyless)",
                         description="Every UKLA/FCA-regulated disclosure 2010→today: RNS announcements, annual "
                                     "reports, final terms, major-shareholding notices, PDMR dealings… One row per "
                                     "disclosure with LEI, company, type, dates and the absolute artefact URL "
                                     "(pdf/html/json/csv — Tagged rows also carry inline-XBRL views). Filters AND "
                                     "together; --text switches to the full-text path (document content OR "
                                     "headline, latest versions only) and still ANDs with the LEI/facet filters. "
                                     "Facet values are case-insensitive against a live vocabulary (facets echo in "
                                     "the answer); unknown values answer a silent 0 upstream")
    f_nsm.add_argument("--lei", default=None, help="Issuer LEI, exact (uppercased by the engine)")
    f_nsm.add_argument("--company", default=None,
                       help="Company name — upstream case-insensitive PARTIAL match (a substring, not exact)")
    f_nsm.add_argument("--text", default=None,
                       help="Full-text phrase (searches document content OR headline; latest versions only — historical amendments excluded)")
    f_nsm.add_argument("--text-mode", dest="text_mode", default="match_all_words",
                       help="match_all_words (AND of words) | exact_match (the whole phrase) — default match_all_words")
    f_nsm.add_argument("--type", action="append", default=None,
                       help="Disclosure type, repeatable (e.g. 'Annual Financial Report', 'Final Terms'; facets in the answer carry the live vocabulary)")
    f_nsm.add_argument("--source", action="append", default=None,
                       help="Disclosure source, repeatable, case-SENSITIVE (e.g. RNS, EQS, PRN — stored casing required)")
    f_nsm.add_argument("--document-format", dest="document_format", action="append", default=None,
                       help="Document format, repeatable (pdf, html…)")
    f_nsm.add_argument("--tag-esef", dest="tag_esef", action="store_true",
                       help="Only disclosures tagged with ESEF inline XBRL (the annual-report subset)")
    f_nsm.add_argument("--date-field", dest="date_field", default="publication_date",
                       help="publication_date | submitted_date — which date the window bounds")
    f_nsm.add_argument("--from-date", dest="from_date", default=None, help="Window start YYYY-MM-DD (upstream form full ISO datetime)")
    f_nsm.add_argument("--to-date", dest="to_date", default=None, help="Window end YYYY-MM-DD (one-sided bounds legal)")
    f_nsm.add_argument("--sort", default="publication_date",
                       help="One of the 11 verified NSM sort keys (default publication_date)")
    f_nsm.add_argument("--order", default="desc", help="asc | desc (default desc — newest first)")
    f_nsm.add_argument("--offset", type=int, default=0, help="Row offset (upstream body: from; offset+limit ≤ 10,000 window law)")
    f_nsm.add_argument("--limit", type=int, default=20, help="Rows (upstream body: size; offset+limit ≤ 10,000 window law; engine caps 5,000)")
    f_ol = v.add_parser("gb_fca_official_list", parents=[g()],
                        help="FCA Official List — 15,160 live listed securities across 11 categories (api.data.fca.org.uk, keyless)",
                        description="The Official List kept under FSMA: every security admitted to official UK "
                                    "listing with ISIN, full security name, listing category (equity shares "
                                    "commercial/shell/international/transition, closed/open-ended funds, debt, "
                                    "securitised derivatives, warrants…), status, issuer LEI + name, initial "
                                    "admission date. Rows carry only populated fields upstream (placeholders "
                                    "omit LEI/name; a null admission date is genuine data, not a bug). --text "
                                    "matches ISIN, LEI or issuer name (partial) — NOT the security name")
    f_ol.add_argument("--listing-category", dest="listing_category", action="append", default=None,
                      help="One of the 11 Official List categories, repeatable — stored casing (e.g. 'Equity shares (commercial companies)', 'Debt and debt-like securities')")
    f_ol.add_argument("--lei", default=None, help="Issuer LEI, exact (uppercased by the engine)")
    f_ol.add_argument("--security-isin", dest="security_isin", default=None, help="Security ISIN, exact (uppercased by the engine)")
    f_ol.add_argument("--text", default=None,
                      help="Free text against ISIN, LEI or issuer name — partial, case-insensitive (not security_name)")
    f_ol.add_argument("--from-date", dest="from_date", default=None,
                      help="Initial-admission window start YYYY-MM-DD (upstream form dd/MM/yyyy)")
    f_ol.add_argument("--to-date", dest="to_date", default=None, help="Initial-admission window end YYYY-MM-DD")
    f_ol.add_argument("--sort", default="security_isin",
                      help="security_isin | security_initial_admission_date | security_initial_admission_date,security_isin | lei | last_updated_date")
    f_ol.add_argument("--order", default="asc", help="asc | desc")
    f_ol.add_argument("--offset", type=int, default=0, help="Row offset (upstream body: from; offset+limit ≤ 10,000 window law)")
    f_ol.add_argument("--limit", type=int, default=20, help="Rows (upstream body: size; offset+limit ≤ 10,000 window law; engine caps 5,000)")
    f_ola = v.add_parser("gb_fca_official_list_activity", parents=[g()],
                         help="Official List daily activity — 119,810 admissions/suspensions/restorations/cancellations (keyless)",
                         description="The event log of the Official List: admissions (102,667 all-time), "
                                     "cancellations (16,204), suspensions (733), restorations (206) with effective "
                                     "datetime, ISIN, security name (suspension/cancellation rows), issuer LEI, "
                                     "listing category and pub_seq_id. The four kinds are separate queries — "
                                     "--security-activity is REQUIRED (an unknown value would silently answer "
                                     "the whole log upstream, so it is validated here)")
    f_ola.add_argument("--security-activity", dest="security_activity", required=True,
                       choices=["Admission", "Suspension", "Restoration", "Cancellation"],
                       help="Event kind, REQUIRED (stored casing — Admission | Suspension | Restoration | Cancellation)")
    f_ola.add_argument("--from-date", dest="from_date", default=None,
                       help="Effective-datetime window start YYYY-MM-DD (upstream form full ISO datetime; one-sided legal)")
    f_ola.add_argument("--to-date", dest="to_date", default=None, help="Effective-datetime window end YYYY-MM-DD")
    f_ola.add_argument("--sort", default="security_effective_datetime",
                       help="security_effective_datetime | security_isin (verified subset; default newest first)")
    f_ola.add_argument("--order", default="desc", help="asc | desc")
    f_ola.add_argument("--offset", type=int, default=0, help="Row offset (upstream body: from; offset+limit ≤ 10,000 window law)")
    f_ola.add_argument("--limit", type=int, default=20, help="Rows (upstream body: size; offset+limit ≤ 10,000 window law; engine caps 5,000)")
    f7 = v.add_parser("gb_fts_release_packages", parents=[g()],
                       help="UK above-threshold tenders (Find a Tender OCDS; upstream has no name-search param)",
                       description="WTO-line UK procurement releases: stages/limit/cursor/updatedFrom/updatedTo upstream-verbatim; --name is a client-side contains filter (forces fetch of the full 100-row page, matches buyer or suppliers)")
    f7.add_argument("--name", default=None, help="Company name — client-side contains filter (no upstream name-search param exists)")
    f7.add_argument("--stages", default="award", help="OCDS stage (upstream param: stages; award|tender, default award)")
    f7.add_argument("--limit", type=int, default=10, help="Rows (upstream param: limit; 1-100; with --name = matches cap, fetch stays 100)")
    f7.add_argument("--cursor", default=None, help="Pagination cursor (upstream param: cursor; feed next_cursor)")
    f7.add_argument("--updated-from", dest="updated_from", default=None,
                     help="Window start YYYY-MM-DD or full ISO datetime (upstream param: updatedFrom; bare date gets T00:00:00Z)")
    f7.add_argument("--updated-to", dest="updated_to", default=None,
                     help="Window end (upstream param: updatedTo; bare date gets T23:59:59Z)")
    # —— 0.3.76 E18 LSE exchange universe (dictionary slot: gb_fts_release_packages < gb_lse_* <
    # gg_gfsc_regulated_entities — 'fts'<'lse', 'b'<'g'; apidata.londonstockexchange.com keyless
    # REST + www sitemap/RNS pages + cache-api.lsegissuerservices.com issuer profiles — ONE
    # provider id over THREE hosts, the hk_hkex/edgar_xbrl absolute-path precedent; the quote
    # surfaces (pricing/instrument-summaries/trade-summaries/tmv/tns ticks/OHLCV bars) are
    # MARKET-DATA — licensed goods, deliberately out) ——
    f_lsebond = v.add_parser("gb_lse_bond_details", parents=[g()],
                             help="LSE security-details card (apidata keyless; equities answer too with maturityDate null)",
                             description="The security-details card: isin/sedol/listingDate/"
                                         "fullName/currencyCode/mifirIdentifierCode/maturityDate. "
                                         "LIVE REVERSAL 2026-11-24: the face answers EQUITY tidms "
                                         "too — BARC returns a full card with maturityDate null "
                                         "(the research doc's 'equities answer 404' was wrong; "
                                         "securitybonddetails is the generic security card). An "
                                         "unknown tidm answers the honest 404 → found=false")
    f_lsebond.add_argument("--tidm", required=True,
                           help="LSE ticker symbol (UK form BARC/VOD, international SEDOL form 0A00/01GT; from gb_lse_universe)")
    f_lsefund = v.add_parser("gb_lse_fundamentals", parents=[g()],
                             help="LSE fundamentals keyed by RIC (apidata keyless; PE/EPS/free float/shares/mcap)",
                             description="The fundamentals card: pe_ratio/earnings_per_share/"
                                         "free_float_shares/outstanding_shares/company_market_cap "
                                         "verbatim (UK cards m GBP, international-book cards m EUR — "
                                         "the upstream's own figures, never re-unit-ed). International "
                                         "book XLOM cards answer EUR (AKZO Nobel PE 16.17 precedent)")
    f_lsefund.add_argument("--ric", required=True,
                           help="LSE RIC (BARC.L form; from gb_lse_ric_lookup)")
    f_lseidx = v.add_parser("gb_lse_index_membership", parents=[g()],
                            help="Instrument's FTSE index memberships with weights (apidata keyless; 11 slots)",
                            description="The FTSE memberships as parallel comma lists (indexCode/"
                                        "indexName/indexWeight — 11 slots, an empty slot = not a "
                                        "member; strict zip alignment, rows only for actual "
                                        "memberships; BARC sits in UKX at 2.18%). The full card "
                                        "rides result.card (primaryIndexName/constituentCode/"
                                        "countryOfRegistration)")
    f_lseidx.add_argument("--tidm", required=True,
                          help="LSE ticker symbol (UK form BARC/VOD, international SEDOL form 0A00; from gb_lse_universe)")
    f_lseaddr = v.add_parser("gb_lse_issuer_address", parents=[g()],
                             help="Issuer registered address + website (apidata keyless; issuerCode keyed)",
                             description="The issuer contact card: fullAddress/website/websiteLink. "
                                         "The issuerCode comes off the gb_lse_security_master card "
                                         "(BARC → BASDE)")
    f_lseaddr.add_argument("--issuer-code", dest="issuer_code", required=True,
                           help="nrdp issuerCode (e.g. BASDE; from gb_lse_security_master)")
    f_lseprof = v.add_parser("gb_lse_issuer_profile", parents=[g()],
                             help="Issuer IR card on the LSEG issuer-services cache (issuer-opted coverage)",
                             description="The issuer's own IR card: instruments[] family with "
                                         "tidm+ISIN+type, admissiondate, sector/indices, contacts, "
                                         "reports/events. Coverage is ISSUER-OPTED — VOVOD answers a "
                                         "33-instrument card (admissiondate 1988-10-26), BASDE an "
                                         "honest 404 → found=false, never fabricated; the profile "
                                         "code is the nrdp displayissuercode, NOT the ticker "
                                         "(Vodafone: ticker VOD, issuer code VOVOD); iterate nrdp "
                                         "displayissuercode to find carded issuers")
    f_lseprof.add_argument("--code", required=True,
                           help="nrdp displayissuercode (VOD/AKXRM form; from gb_lse_security_master)")
    f_lseric = v.add_parser("gb_lse_ric_lookup", parents=[g()],
                            help="tidm→RIC bridge (apidata keyless; BARC→BARC.L)",
                            description="The RIC bridge that keys gb_lse_fundamentals (BARC→BARC.L, "
                                        "international 0A00→0A00.L)")
    f_lseric.add_argument("--tidm", required=True,
                          help="LSE ticker symbol (from gb_lse_universe)")
    f_lsernsa = v.add_parser("gb_lse_rns_archive", parents=[g()],
                             help="One month's RNS article index (www sitemap-news; 2024-11 archive floor)",
                             description="The RNS article index for one month (~44k-49k full months, "
                                         "35,272 in-progress probe day): rows {url, category, hash}. "
                                         "The slug is the RNS category (form-8-3 Takeover Code 1%+ "
                                         "disclosures ≈ 2,938/month, form-8-5 EPT ≈ 1,870/month, "
                                         "net-asset-value-s, transaction-in-own-shares, …) but it is "
                                         "a category-company MELT — never read it as a company name. "
                                         "Archive floor 2024-11: older months answer S3 AccessDenied "
                                         "403 (refused locally before the request); the rolling "
                                         "~25-month window is the depth ceiling. --category substring "
                                         "filter, --limit slices (full count always rides result.total)")
    f_lsernsa.add_argument("--month", required=True, help="Month yyyy-MM (2024-11 through current)")
    f_lsernsa.add_argument("--category", default=None,
                           help="Category substring filter on the slug (e.g. form-8-3 — the Takeover Code 1%%+ disclosure family)")  # %% — argparse printf-expands help strings
    f_lsernsa.add_argument("--limit", type=int, default=None, help="Display slice (the FULL filtered total always rides result.total)")
    f_lsernse = v.add_parser("gb_lse_rns_article", parents=[g()],
                             help="RNS article full text (server-embedded articleBody + metadata grid + ISINs)",
                             description="The disclosure body itself: the article page embeds the "
                                         "complete server-rendered HTML as a JS string (articleBody, "
                                         "\\x22/\\uXXXX/\\/ escapes decoded), the RichTextGrid metadata "
                                         "rows (Company information / Released On / Source / RNS "
                                         "Number) parsed, ISINs extracted from the body (UK/IE issuers "
                                         "and NAV notes carry them; US-target form-8-3 bodies "
                                         "legitimately carry none — the upstream's own absence)")
    f_lsernse.add_argument("--url", required=True,
                           help="Article URL verbatim from gb_lse_rns_archive rows (a bare category/hash tail also parses)")
    f_lsenrdp = v.add_parser("gb_lse_security_master", parents=[g()],
                             help="nrdp join-key card (apidata keyless; ISIN/SEDOL/MIC/issuerCode/firstTradingDate)",
                             description="The per-instrument identity card — the universe join key: "
                                         "instrumentId/isinCode/sedol/mic (XLON main board | XLOM "
                                         "international)/issuerCode/firstTradingDate/typology/"
                                         "displayissuercode. The issuerCode feeds gb_lse_issuer_address, "
                                         "the displayissuercode feeds gb_lse_issuer_profile, the tidm "
                                         "feeds the ric bridge")
    f_lsenrdp.add_argument("--tidm", required=True,
                           help="LSE ticker symbol (UK form BARC/VOD, international SEDOL form 0A00; from gb_lse_universe)")
    f_lseuni = v.add_parser("gb_lse_universe", parents=[g()],
                            help="LSE quote-page sitemap enumeration (the TIDM enumeration source; 62,713 pages)",
                            description="The quote-page sitemap for one book: rows {book, tidm, slug, "
                                        "url}. Five books totalling 62,713 pages (equity 5,761 / bonds "
                                        "45,455 / etps 5,471 / others 2,032 / turquoise 3,993 probe "
                                        "week): UK tickers BARC/HSBA form plus international 4-digit "
                                        "SEDOL forms 0A00 (German/Dutch/Swiss issuers ride the LSE "
                                        "international order book). --book one of equity|bonds|etps|"
                                        "others|turquoise, --limit slices (full count rides result.total)")
    f_lseuni.add_argument("--book", default="equity", choices=["equity", "bonds", "etps", "others", "turquoise"],
                          help="Security book (default equity)")
    f_lseuni.add_argument("--limit", type=int, default=None, help="Display slice (the FULL count always rides result.total)")
    # —— 0.3.33 offshore Channel-Islands registers batch (GG GFSC + JE JFSC) ——
    f_gg2 = v.add_parser("gg_gfsc_registered_businesses", parents=[g()],
                         help="Guernsey registered (prescribed) businesses (GFSC full feed, local scan)",
                         description="GFSC Registration of Prescribed Businesses (133 rows): Accountant 74 / Estate Agent 22 / Money Service Providers 20 / Legal Professional 17; 23 refs also appear on the regulated feed (dual-listed entities); same HTML-strip + detail-path rescue as the regulated face")
    f_gg2.add_argument("--name", default=None, help="Business name — client-side contains filter")
    f_gg2.add_argument("--category", default=None,
                       help="Prescribed-business category — contains filter (Accountant / Estate Agent / Money Service Providers / Legal Professional)")
    f_gg2.add_argument("--ref", default=None, help="GFSC ref, digits — exact match (no length assumption)")
    f_gg2.add_argument("--limit", type=int, default=20, help="Rows to return (local payload wall 1-100; default 20)")
    f_gg = v.add_parser("gg_gfsc_regulated_entities", parents=[g()],
                        help="Guernsey regulated-entities register (GFSC full feed, local scan; --licence contains)",
                        description="GFSC regulated entities: the feed ships display fields as HTML links — stripped to ref/name/licence + the register's own detail path. One row per licence group (the same entity on 2+ rows when its groups sit in different states: 26 such refs — entities_matched counts distinct refs); licence labels embed commas ('Secondary Licensee, Pension Provider' is ONE group); surrendered is a '0'/'1' string on the wire → bool; Status null = the register states nothing (1,571 rows); refs not uniformly 7-digit (legacy 5-6-digit)")
    f_gg.add_argument("--name", default=None, help="Entity name — client-side contains filter (the feed has no query surface)")
    f_gg.add_argument("--licence", default=None,
                      help="Licence-group label — contains filter over Filters (labels embed commas: filter on the token, e.g. 'Insurer' or 'Pension Provider')")
    f_gg.add_argument("--status", default=None, choices=["active", "inactive"],
                      help="Register status — exact filter (null-status rows, 41 percent of the feed, match neither)")
    f_gg.add_argument("--surrendered", action=argparse.BooleanOptionalAction, default=None,
                      help="Surrendered flag filter (the revoked/surrendered licence-group rows)")
    f_gg.add_argument("--ref", default=None,
                      help="GFSC ref, digits — exact match, no length assumption (legacy refs are 5-6 digits)")
    f_gg.add_argument("--limit", type=int, default=20,
                      help="Rows to return (local payload wall 1-100 after the full-feed scan; default 20)")
    f8 = v.add_parser("gleif_direct_parent", parents=[g()],
                      help="LEI→direct parent (GLEIF dedicated endpoint)",
                      description="Direct parent card; 404 = honestly no parent (not an error)")
    f8.add_argument("--lei", required=True, help="LEI, 20 chars ISO 17442 (upstream path param: lei)")
    f9 = v.add_parser("gleif_lei_records", parents=[g()],
                      help="LEI→entity profile (GLEIF single-record face)",
                      description="Legal Entity Identifier → entity card (legal name, status, jurisdiction, registration; "
                                  "+ successor LEIs (M&A edge), expiration, legal form, BIC/MIC)")
    f9.add_argument("--lei", required=True, help="LEI, 20 chars ISO 17442 (upstream path param: lei)")
    f10 = v.add_parser("gleif_lei_records_search", parents=[g()],
                      help="Company name→LEI candidates (GLEIF legalName contains; --filter-entity-jurisdiction/--filter-entity-status narrow)",
                      description="Name → LEI candidates (non-authoritative; verify with gleif_lei_records before persisting); "
                                  "jurisdiction/status filters and page[number] walking upstream-verbatim; rows carry registered_as (cross-registry join key)")
    f10.add_argument("--filter-entity-legal-name", dest="filter_entity_legal_name", required=True,
                    help="Company name (upstream param: filter[entity.legalName], bracket-transcribed)")
    f10.add_argument("--filter-entity-jurisdiction", dest="filter_entity_jurisdiction", default=None,
                    help="Jurisdiction filter (upstream param: filter[entity.jurisdiction]; ISO 3166 country or region code, e.g. CH or US-MO — probed US-MO→1 hit; jurisdictionCountry is whitelist-rejected upstream, not mirrored)")
    f10.add_argument("--filter-entity-status", dest="filter_entity_status", default=None,
                    help="Entity status filter (upstream param: filter[entity.status]; ACTIVE/INACTIVE/NULL — entity lifecycle, not registration.status ISSUED/LAPSED/RETIRED)")
    f10.add_argument("--page-number", dest="page_number", type=int, default=None,
                    help="Page, 1-based (upstream param: page[number]; walk while page ≤ result page.lastPage)")
    f10.add_argument("--page-size", dest="page_size", type=int, default=10,
                    help="Candidates cap (upstream param: page[size]; 1-200 hard wall, default 10)")
    f11 = v.add_parser("gleif_ultimate_parent", parents=[g()],
                       help="LEI→ultimate parent (GLEIF dedicated endpoint)",
                       description="Ultimate parent card (top of the control chain); 404 = honestly no parent (not an error)")
    f11.add_argument("--lei", required=True, help="LEI, 20 chars ISO 17442 (upstream path param: lei)")
    # —— 0.3.95 E32 ATS hiring footprint (dictionary slot: gleif_* < greenhouse_jobs <
    # hk_hkex_securities — 'l'<'r'; board token = the company's own slug, no central
    # directory; jurisdiction GLOBAL — offices span the world, the country is a data
    # dimension not a source property) ——
    f_gh = v.add_parser("greenhouse_jobs", parents=[g()],
                        help="A company's public Greenhouse job board (boards-api.greenhouse.io; keyless; whole board one call)",
                        description="The ATS hiring-footprint face: board = the company's "
                                    "Greenhouse token (slug, e.g. stripe — walk by company "
                                    "name lowercase; there is NO central directory of boards, "
                                    "the caller names the token). ONE-SHOT-NO-PAGING (stripe = "
                                    "752 rows in a single response; no page parameter exists "
                                    "upstream). 404 = the token is not a Greenhouse board (a "
                                    "miss, never a block — netflix/brex walk misses measured "
                                    "2026-10-20). Row: title × location × departments × "
                                    "offices × first_published/updated_at × url; --content "
                                    "adds the full JD HTML per row (heavy).")
    f_gh.add_argument("--board", required=True,
                      help="Greenhouse board token (upstream path param: board — the company slug, e.g. stripe)")
    f_gh.add_argument("--content", action="store_true",
                      help="Include the full JD HTML per row (upstream param: content=true; heavy on large boards)")
    # —— 0.3.70 E12 HKEX deep (dictionary slot: gleif_* < hk_hkex_securities < hk_hkexnews_{document,search} < in_sebi_* — '_'<'n'; one provider id over two hosts) ——
    f_hksec = v.add_parser("hk_hkex_securities", parents=[g()],
                           help="HKEX listed-securities universe (ListOfSecurities.xlsx, 17,336 rows)",
                           description="www.hkex.com.hk ListOfSecurities.xlsx — 17,336 rows probe "
                                       "day: 2,812 equities but ALSO 6,908 derivative warrants and "
                                       "5,830 CBBC (--category Equity is the working shape). 18 "
                                       "columns verbatim: column P is the multiline Spread Table "
                                       "legend (rows carry part codes 1/3/5/4/6), column R carries "
                                       "the paired RMB counter code (82805). Stdlib zip+xml parse — "
                                       "the DIMENSION LIE is ignored (<x:dimension ref=A1:R8> "
                                       "understates reality; rows are the truth). Row 2 = the as-at "
                                       "anchor.")
    f_hksec.add_argument("--code", default=None, help="Stock code exact, leading zeros optional both ways (00005/5)")
    f_hksec.add_argument("--name", default=None, help="Name substring (case-insensitive)")
    f_hksec.add_argument("--category", default=None,
                         help="Category exact, case-insensitive (Equity / Debt Securities / DW / CBBC / ETP / REIT)")
    f_hksec.add_argument("--sub-category", dest="sub_category", default=None,
                         help="Sub-category exact, case-insensitive (Ordinary Shares / H Shares / …)")
    f_hksec.add_argument("--limit", type=int, default=None,
                         help="Display slice (the FULL filtered total always rides result.total)")

    # —— 0.3.71 E13 HKEX DI disclosure-of-interests (dictionary slot: hk_hkex_securities <
    # hk_hkexdi_{corp_list,form,ir_summaries} < hk_hkexnews_document — '_'(0x5F)<'d'<'n';
    # di.hkex.com.hk — the SFO Part XV register. The date-axis captcha wall stays closed;
    # the corp/form axes are the keyless route; SDW/CCASS is out of scope by terms §2.3) ——
    f_hkdicorp = v.add_parser("hk_hkexdi_corp_list", parents=[g()],
                              help="HK listed corporation's DI notices (SFO Part XV; ASP.NET session bootstrap + POST)",
                              description="One corporation's substantial-shareholder/director "
                                          "notices on di.hkex.com.hk. The face bootstraps "
                                          "the search form (VIEWSTATE quartet + session "
                                          "cookie cached together 30min), POSTs the stock "
                                          "code once, parses the seven list links off the "
                                          "resolution page (sid/cid/sd/ed verbatim — never "
                                          "invented), then GETs the chosen list WITH the "
                                          "session. --list codes: ns notices · as complete "
                                          "SS · cs consolidated SS · ad complete director · "
                                          "nd director notices · an all notices (default "
                                          "ns). Dates ISO accepted, default window 90d→"
                                          "today; from_date < 2017-07-03 refused (the DION "
                                          "floor — upstream silently clamps earlier asks). "
                                          "Dead session re-bootstraps once. Row form_fn "
                                          "feeds hk_hkexdi_form")
    f_hkdicorp.add_argument("--stock-code", dest="stock_code", required=True,
                            help="HKEX stock code (e.g. 00700; digits-normalized)")
    f_hkdicorp.add_argument("--list", default="ns", choices=["as", "cs", "ns", "ad", "nd", "an"],
                            help="Which of the seven per-corp lists (sa2 code: as/cs/ns/ad/nd/an; default ns notices)")
    f_hkdicorp.add_argument("--from-date", dest="from_date", default=None,
                            help="Window start, YYYY-MM-DD (default today-90d; floor 2017-07-03)")
    f_hkdicorp.add_argument("--to-date", dest="to_date", default=None,
                            help="Window end, YYYY-MM-DD (default today)")
    f_hkdicorp.add_argument("--pg", type=int, default=1, help="Page, 1-based (upstream pg=)")
    f_hkdiform = v.add_parser("hk_hkexdi_form", parents=[g()],
                              help="One DI form's full detail (fn= hard key; NSForm2/NSForm4 routed by serial prefix)",
                              description="A DI notice's complete detail page — fn= {CS|DA|IR}"
                                          "{yyyymmdd}E{seq} (IR serials ride NSForm4, CS/DA "
                                          "ride NSForm2; pure GET, no session). tables "
                                          "carries EVERY table verbatim (CS table count is "
                                          "per-form: 12/13/17 across three live CS "
                                          "probes; the Long/Short/LendingPool "
                                          "three-state block, capacity/derivative code "
                                          "legends 2201/16021…, joint/trust/other/relationship "
                                          "schedules); positions picks the three-state "
                                          "block; controlled_corporations picks the "
                                          "controlled-company chain (the official equity-"
                                          "penetration graph: name/address/%control/direct "
                                          "Y/N/shares)")
    f_hkdiform.add_argument("--fn", required=True,
                            help="Form serial (NSForm4 fn= key, e.g. IR20251107E00012 — from corp_list rows or ir_summaries)")
    f_hkdiir = v.add_parser("hk_hkexdi_ir_summaries", parents=[g()],
                            help="DI C5 'Results of investigations' stream (NSC5Sum.aspx — pure GET, no session)",
                            description="The market-wide daily release stream of SFO Part XV "
                                        "investigation results (C5): 53 rows/page probe day, "
                                        "Total records 281 — serial, release/specified dates, "
                                        "stock code, report name; each row's serial is a hard "
                                        "NSForm4 fn= key feeding hk_hkexdi_form. --pg pages; "
                                        "--stock-code filters client-side")
    f_hkdiir.add_argument("--pg", type=int, default=1, help="Page, 1-based (upstream pg=; 53 rows/page)")
    f_hkdiir.add_argument("--stock-code", dest="stock_code", default=None,
                          help="Stock-code client-side filter (digits-normalized, e.g. 700)")

    f_hkdoc = v.add_parser("hk_hkexnews_document", parents=[g()],
                           help="HKEXnews announcement PDF bytes verbatim (sha256 + content_latin1)",
                           description="www1.hkexnews.hk/listedco/… — the E11 body-fetch pattern: "
                                       "hk_hkexnews_search's full_url (or FILE_LINK) in, the PDF "
                                       "bytes out (sha256, size, content_latin1 which round-trips: "
                                       ".encode('latin-1') == the original bytes; frozen once "
                                       "published, TTL 7d). Wall: /listedco/ paths only — anything "
                                       "else never leaves the process. No --text: PDF is not HTML, "
                                       "text extraction stays on the harvest line.")
    f_hkdoc.add_argument("--url", default=None,
                         help="Full URL https://www1.hkexnews.hk/listedco/… (the search face's full_url) — XOR --link")
    f_hkdoc.add_argument("--link", default=None,
                         help="FILE_LINK path /listedco/… (the search face's rows carry it) — XOR --url")
    f_hksearch = v.add_parser("hk_hkexnews_search", parents=[g()],
                              help="HKEXnews announcements search (stock / title keyword / codebook)",
                              description="titleSearchServlet.do — the disclosure-grade filings "
                                          "corpus (11,189 items on probe day alone, searchable back "
                                          "to 1999-04-01). THREE mutually-exclusive modes: --stock "
                                          "(code or name, resolved to stockId via the prefix.do "
                                          "JSONP, searchType=1) XOR --title (keyword, searchType=0) "
                                          "XOR --codebook (one of the six eds dictionaries verbatim: "
                                          "tierone_e 20 / tiertwo_e 300 / tiertwogrp_e 12 / doc_e "
                                          "17 old-era types / activestock_sehk_e 17,652 {i,c,n,s} "
                                          "resolve map / inactivestock_sehk_e 894 delisted). TWO "
                                          "ERAS: t1/t2/t2g are the post-2007-06-25 headline codes, "
                                          "document_type the pre-2007 era. DATE_TIME keeps the HK "
                                          "DD/MM/YYYY HH:MM shape verbatim; row.full_url feeds "
                                          "hk_hkexnews_document.")
    f_hksearch.add_argument("--stock", default=None,
                            help="Stock code or name (e.g. 00700 or TENCENT — prefix.do resolves to stockId) — XOR --title/--codebook")
    f_hksearch.add_argument("--title", default=None, help="Title keyword (searchType=0) — XOR --stock/--codebook")
    f_hksearch.add_argument("--codebook", default=None,
                            choices=["tierone_e", "tiertwo_e", "tiertwogrp_e", "doc_e",
                                     "activestock_sehk_e", "inactivestock_sehk_e"],
                            help="Fetch one of the six eds codebooks verbatim — XOR --stock/--title")
    f_hksearch.add_argument("--market", default="SEHK", choices=["SEHK", "GEM"],
                            help="Market: SEHK (default) or GEM (691 items in the same probe window)")
    f_hksearch.add_argument("--from-date", dest="from_date", default=None,
                            help="Window start YYYY-MM-DD or YYYYMMDD (optional — the upstream window applies when empty)")
    f_hksearch.add_argument("--to-date", dest="to_date", default=None,
                            help="Window end YYYY-MM-DD or YYYYMMDD")
    f_hksearch.add_argument("--t1", default=None, help="Post-2007 tier-one headline category code (tierone_e)")
    f_hksearch.add_argument("--t2", default=None, help="Post-2007 tier-two headline code (tiertwo_e)")
    f_hksearch.add_argument("--t2g", default=None, help="Post-2007 tier-two group code (tiertwogrp_e)")
    f_hksearch.add_argument("--document-type", dest="document_type", default=None,
                            help="Pre-2007 era document-type code (doc_e; era 1999-03-31 → 2007-06-24)")
    f_hksearch.add_argument("--row-range", dest="row_range", type=int, default=100,
                            help="Page size, 1-1000 (upstream honors up to 1000 — measured)")
    f_hksearch.add_argument("--first", type=int, default=0,
                            help="Offset (first= paging; TOTAL_COUNT rides every row)")
    # —— 0.3.80 E23 HK SFC + IE CBI short positions (dictionary slots: hk_hkexnews_* <
    # hk_sfc_short_positions < ie_cbi_short_positions < in_sebi_* — 'k'<'s', 'ie'<'in';
    # hk-sfc weekly aggregated CSVs newest-first index; ie-cbi sfvrsn-rolled xlsx with the
    # fraction-unit percent trap) ——
    f_hkshort = v.add_parser("hk_sfc_short_positions", parents=[g()],
                             help="SFC aggregated reportable short positions — one weekly CSV (default newest; 742 files back to 2012-08-31)",
                             description="sfc.hk short position reporting: THE NEWEST-FIRST LAW "
                                         "(the index lists newest first — the pick is the max "
                                         "date token, never the last href); THE "
                                         "DETERMINISTIC-URL LAW (/-/media/EN/pdf/spr/{Y}/{M}/{D}/"
                                         "Short_Position_Reporting_Aggregated_Data_{YYYYMMDD}.csv, "
                                         "the ?rev= buster omittable); THE AGGREGATED-ONLY LAW "
                                         "(HK holder-level detail is legally confidential — "
                                         "this is the whole public surface). Rows: Date/Stock "
                                         "Code (NO leading zeros)/Stock Name/Shares/HK$; DD/MM/"
                                         "YYYY as shipped; robots allows /-/media/")
    f_hkshort.add_argument("--date", default=None,
                           help="Weekly file date YYYYMMDD (default: newest in the index; any of the 742 historical files)")
    f_hkshort.add_argument("--offset", type=int, default=0,
                           help="Row offset after filters (>=0)")
    f_hkshort.add_argument("--limit", type=int, default=100,
                           help="Rows per page (1-10000, default 100)")
    f_hkshort.add_argument("--stock-code", dest="stock_code", default=None,
                           help="Stock code exact filter (no leading zeros, e.g. 5 or 700)")
    f_ieshort = v.add_parser("ie_cbi_short_positions", parents=[g()],
                             help="CBI significant net short positions (double-tab xlsx; current 51 or historical 563 rows)",
                             description="centralbank.ie public net short positions: THE SFVRSN "
                                         "ROLL LAW (the xlsx href's Sitecore token rolls on "
                                         "every republish — 973->977 within the probe week; the "
                                         "page is re-scraped each call, the href rides the "
                                         "fetch); THE FRACTION-UNIT TRAP (the '%' column stores "
                                         "a FRACTION — 0.006 = 0.6%; rows carry the raw AND the "
                                         "honest percent); THE STALE-TITLE LAW (the Historical "
                                         "tab's in-sheet title still says 'Current' — the TAB "
                                         "NAME is the scope truth); corner-header shape, "
                                         "trailing empty columns dropped; THE PYTHON-STACK LAW "
                                         "(curl gets 0B on this host)")
    f_ieshort.add_argument("--scope", default="current", choices=["current", "historical"],
                           help="current = live register; historical = the closed book")
    f_ieshort.add_argument("--offset", type=int, default=0,
                           help="Row offset after filters (>=0)")
    f_ieshort.add_argument("--limit", type=int, default=100,
                           help="Rows per page (1-5000, default 100)")
    f_ieshort.add_argument("--holder", default=None,
                           help="Position holder substring filter (case-insensitive, client-side)")
    f_ieshort.add_argument("--isin", default=None,
                           help="ISIN exact filter (client-side)")
    # —— 0.3.35 IN SEBI registers batch (dictionary slot: in_sebi_* between gg_gfsc and je_jfsc) ——
    # —— 0.3.112 E46 job-postings faces (booklets 787 + 788; dictionary slots; the wire laws live in
    # the engine modules) ——
    # —— 0.3.120 E54 IE CRO open-data register (dictionary slot: ie_cbi_* < ie_cro_companies <
    # ie_jobsireland_* — 'b'<'r'<'j'; robots disallows /api/ — the face rides the dataset page and
    # its own resource link only; Crawl-delay 10 prices the host at 0.1 rps) ——
    f_icro = v.add_parser("ie_cro_companies", parents=[g()],
                          help="Ireland's CRO company register as rows (keyless; 832k companies, daily refresh; CC BY 4.0)",
                          description="The whole Companies Registration Office register as one daily CSV "
                                      "(keyless; opendata.cro.ie CKAN dataset companies — 832,348 rows x 21 "
                                      "columns measured 2026-12-23, refreshed 04:00). THE STAY-OFF-THE-API "
                                      "LAW: robots disallows /api/ — the face touches only the dataset page "
                                      "and the resource link that page itself publishes. THE HOST-DUAL-FORM "
                                      "LAW: www.cro.ie 403s scripts; the open-data face lives only on the "
                                      "opendata subdomain. 21 columns verbatim: company_num (the CRO "
                                      "registration number — the strong key), company_name, status/type "
                                      "codes+names, reg/ARD/accounts/dissolution dates, the four-line "
                                      "address, NACE v2 code, eircode. THE WHOLE-REGISTER LAW: the 47.8 MB "
                                      "zip is fetched once, cached 24 h, and scanned per call")
    f_icro.add_argument("--q", default=None, help="Company-name substring, case-insensitive (default = unfiltered scan)")
    f_icro.add_argument("--status", default=None, help="Exact company_status (e.g. Live, Dissolved; normal name from the register)")
    f_icro.add_argument("--limit", type=int, default=20, help="Rows to return (default 20, cap 1000 — a bulk register: iterate with offset)")
    f_icro.add_argument("--offset", type=int, default=0, help="Row offset over MATCHED rows (default 0)")
    f_icro.add_argument("--count", action="store_true", help="Full scan for rows_total")
    f_iejob = v.add_parser("ie_jobsireland_job", parents=[g()],
                           help="One JobsIreland vacancy's card — JD text, application channel, expiration (IE)",
                           description="One vacancy of JobsIreland, Ireland's public job board (keyless): the card "
                                       "carries what the list row does not — the JD text, the application channel "
                                       "(type / URL / authentication flag), the expiration and the remuneration "
                                       "packages. id comes from an ie_jobsireland_jobs row; an unknown id answers "
                                       "not-found. Contact-person surfaces never return (the PII red line)")
    f_iejob.add_argument("--id", required=True, help="Vacancy id, 32 hex characters (a list row's id)")

    f_iejobs = v.add_parser("ie_jobsireland_jobs", parents=[g()],
                            help="Ireland's public vacancy store — one fixed 100-row page per call (keyless)",
                            description="JobsIreland, the national vacancy store run by the Department of Social "
                                        "Protection (keyless): one server-fixed 100-row page per call — pageSize is "
                                        "IGNORED upstream and the wire's q slot is dead (q=nurse and q=zzzzqqqq "
                                        "answer the same total, measured 2026-12-16). Rows carry the employer (name "
                                        "+ company id), the location and the application statistics; the JD text "
                                        "lives on the ie_jobsireland_job card")
    f_iejobs.add_argument("--page", type=int, default=1, help="Page number, 1-based (100 rows per page, server-fixed)")

    f_in1 = v.add_parser("in_sebi_default_brokers", parents=[g()],
                         help="SEBI defaulters & expelled stock brokers (the whole negative register, one page)",
                         description="sebi.gov.in/sebiweb BrokerAction: ONE 1.2MB page, 445 cards, no "
                                     "paging, no search. Cards: Name/Trade Name/Registration No. (INB…)/"
                                     "Exchange Name/Status (Defaulter 80 | Expelled 215 | Defaulter and "
                                     "expelled 150, pinned 2026-11-04); one entity may span multiple "
                                     "cards (one per exchange)")
    f_in2 = v.add_parser("in_sebi_intermediaries", parents=[g()],
                         help="SEBI registered intermediaries by category (--search XOR --regno)",
                         description="sebi.gov.in/sebiweb recognised-intermediaries register: 37 "
                                     "categories verbatim (default = equity-segment stock brokers). "
                                     "Exactly one of --search (substring over names; MOTILAL → 7 cards) "
                                     "or --regno (exact registration-number lookup, INB030484617 → the "
                                     "multi-exchange row set) — an empty search over a full category "
                                     "TIMES OUT server-side (5,011 equity brokers). Card field set "
                                     "varies by category (CRA cards carry Contact Person/Correspondence "
                                     "Address, no Exchange; regno formats differ per class — INB…/INZ…/"
                                     "IN/CRA/…); every title/value pair rides, unknown labels verbatim")
    f_in2.add_argument("--category", default="sb_equity",
                       choices=list(in_sebi_intm.CATEGORIES),
                       help="Intermediary category, 37 verbatim (default sb_equity = Registered Stock "
                            "Brokers in equity segment; the choice list maps slug→intmId)")
    f_in2.add_argument("--search", default=None,
                       help="Name substring over the category (upstream param: search; e.g. MOTILAL → 7 cards)")
    f_in2.add_argument("--regno", default=None,
                       help="Exact registration-number lookup (upstream param: regNo; e.g. INB030484617 → the multi-exchange rows)")
    # —— 0.3.68 E10 exchange faces (dictionary slot: in_sebi_* < it_borsa < je_jfsc) ——
    f_boit = v.add_parser("it_borsa_quote", parents=[g()],
                          help="Borsa Italiana instrument card by ISIN (dati-completi; market cap, 15-min delayed)",
                          description="The dati-completi card: ID Strumento / Codice Alfanumerico "
                                      "(ticker) / Super Sector / Mercato-Segmento / "
                                      "Capitalizzazione di Mercato (IT number format parsed to "
                                      "numeric EUR) / lot / quote stack / 52-week / performance "
                                      "pairs, all 28 label/value pairs verbatim in meta{}. LAWS "
                                      "(probed 2026-11-18): the market path segment is DECORATIVE "
                                      "(wrong segment answers 200 with identical content — only "
                                      "isin/mic are authoritative); mic is optional; an unknown "
                                      "ISIN does NOT 404 — the upstream serves a generic ~118KB "
                                      "page with no metadata table, reported as found=false, "
                                      "never a fabricated card")
    f_boit.add_argument("--isin", required=True,
                        help="ISIN, 12 chars (upstream param: isin; e.g. IT0003132476 = Eni)")
    f_boit.add_argument("--mic", default=None,
                        help="Market MIC, optional (upstream param: mic; e.g. MTAA — omitting it returns the same card, probed)")
    f_jf = v.add_parser("je_jfsc_regulated_entities", parents=[g()],
                        help="Jersey regulated-entities register search (JFSC Umbraco API POST)",
                        description="JFSC regulated entities: site-search rows (Title/Url/Rank) + the official licence text verbatim in LawSection ('Banking (DC) (ref. DC0076), …' → law/code/ref triplets, raw kept). NoResults is a RESULT COUNT, not a zero flag (Keyword Barclays → NoResults=1); Refiners not exposed (space-joined lowercase keys — unstable, rasff precedent); keyword required (empty keyword = whole-register enumeration, unpinned)")
    f_jf.add_argument("--keyword", required=True,
                      help="Entity-name keyword (upstream body param: Keyword; required — the empty-keyword POST enumerates the whole register)")
    f_jf.add_argument("--page-size", dest="page_size", type=int, default=20,
                      help="Rows per page (upstream body param: PageSize; 1-100 our politeness cap, default 20)")
    f_jf.add_argument("--page", type=int, default=1,
                      help="Page, 1-based (upstream body param: PageNumber; walk while page < pages)")
    # —— 0.3.56 J-PlatPat IP search faces, part 1 (dictionary slot: jp_design_search < jp_fsa_licensed) ——
    _JPP_YEAR_SIGN = ["=", ">=", "<=", ">"]

    def _jpp_parser(tool, hint):
        _p = v.add_parser(tool, parents=[g()],
                          help=f"J-PlatPat {tool.split('_')[1]} search (JPO official portal; hash-cookie gate broken zero-credential)",
                          description=f"J-PlatPat {hint}. q = keyword — holder "
                                      "names ride the same simple-keyword face (no dedicated "
                                      "applicant endpoint); katakana must ride FULL-WIDTH, latin "
                                      "self-normalizes ('POWER' matches Ｐｏｗｅｒ rows). year "
                                      "+ year_sign ('='|'>='|'<='|'>') slice the year axis — the "
                                      "SIGN is mandatory (a bare year is silently ignored; "
                                      "measured). Single-call cap 3,000 with AUTO_NARROW reporting "
                                      "the pre-narrow total (free counting); beyond it C90003-E — "
                                      "slice by year/facet. Holder names are NAME-LEVEL joins (no "
                                      "法人番号; align NTA bulk for a hard key). 4s/request "
                                      "politeness — RSLT_CD=8 is the captcha gate, the face raises "
                                      "rather than retries. Searches cached 24h (the hash cookie "
                                      "only needs same-call consistency)")
        _p.add_argument("--q", required=True,
                        help="Keyword (company name, mark, or invention title; katakana FULL-WIDTH)")
        _p.add_argument("--year", type=int, default=None,
                        help="Year value for the year axis (upstream FILTER_INFO COND)")
        _p.add_argument("--year-sign", dest="year_sign", default=None, choices=_JPP_YEAR_SIGN,
                        help="Comparator for --year (upstream COMPAR_COND_SIGN; mandatory with --year)")

    _jpp_parser("jp_design_search",
                "design face — 27-key rows, holder APPN_RIGHT_HOLDER, DESIGN_GOODS + JPN design "
                "classifications, international registration numbers (DM/232315-002) verbatim; "
                "year slices PER_APP_Y_BY")
    # —— 0.3.42 JP FSA licensed/registered institution farm (dictionary slot: jp_fsa between je_jfsc and kz_gbd) ——
    f_jpfsa = v.add_parser("jp_fsa_licensed", parents=[g()],
                           help="FSA licensed/registered institution registers — 31 XLSX, ~4,082 entities (banks/insurers/securities/crypto/trust/FMIs/audit)",
                           description="www.fsa.go.jp/en/regulated/licensed/: thirty-one keyless "
                                       "XLSX registers behind one hub, each with its own as-of "
                                       "stamp and sheet shape — the JCN / Corporate Number / 法人番号 "
                                       "columns are ONE join key under three spellings; the 'Total N "
                                       "banks' subtotal cells ride ON data rows (row stays, class "
                                       "does not change); several registers are FROZEN years back "
                                       "(securities-finance/designated-parent as of Oct 2017, "
                                       "clearing Aug 2016) and each file's own as-of rides the "
                                       "census; the two Japanese sintaku files carry the furigana "
                                       "reading concatenated onto every value (stripped "
                                       "positionally, only there); fafia folds 545 sheet rows into "
                                       "104 audit firms with their '○'-marked foreign-issuer lists; "
                                       "the insurance lists and the FMI four carry NO corporate "
                                       "number. Files fetched once per 24h window, scanned locally "
                                       "— the upstream has NO query surface")
    f_jpfsa.add_argument("--category", required=True, choices=sorted(jp_fsa_categories),
                         help="Which register (the hub's own families as slugs: city_banks 36 / regional_banks 97 / financial_instruments_operators 1,957 / crypto_exchanges 27 / trust_agents 349 / foreign_audit_firms 104 / … — live counts 2026-11-05)")
    f_jpfsa.add_argument("--name", default=None,
                         help="Entity-name contains-match (local scan; NFKC+casefold — full-width alphanumerics unify)")
    f_jpfsa.add_argument("--jcn", default=None,
                         help="13-digit JCN / Corporate Number / 法人番号 (exact, local scan)")
    f_jpfsa.add_argument("--limit", type=int, default=20,
                         help="Rows back (local payload wall 1-100, default 20; total_matched echoes the full count)")
    # —— 0.3.68 E10 exchange faces (dictionary slot: jp_fsa_licensed < jp_jpx_* < jp_patent_search; detail < list, lexicographic) ——
    f_jpxd = v.add_parser("jp_jpx_stock_detail", parents=[g()],
                          help="JPX 57-field issue card by code (qjsonp ctl/stock_detail; ISIN/market cap/shares/EPS history)",
                          description="The per-issue card: ISIN, MKCP market cap (JPY), SHRK "
                                      "shares issued, LOSH trading lot, A_HISTDAYL embedded daily "
                                      "OHLCV block, INDEX_INFOMATION yearly EPS history, 52-week "
                                      "high/low with dates, full quote stack — 57 fields passed "
                                      "through verbatim (7203 = Toyota: MKCP 49,827,287,188,440 "
                                      "JPY, SHRK 14,594,987,460). section1.data is a dict keyed "
                                      "'{code}/T' upstream; the engine takes the single value. An "
                                      "unknown code returns an empty data dict — honest zero, not "
                                      "an error")
    f_jpxd.add_argument("--qcode", required=True,
                        help="JPX issue code, digits with optional /T (upstream param: qcode; e.g. 7203)")
    f_jpxl = v.add_parser("jp_jpx_stock_list", parents=[g()],
                          help="JPX listed-equity universe page (quote.jpx.co.jp qjsonp gateway; keyless + Referer door)",
                          description="One page (up to 100 rows) of the JPX listed universe: "
                                      "hitcount 4,490 / pagecount 45 on probe day; rows "
                                      "self-describe board (LISSE_CNV Prime/Standard/Growth/…) "
                                      "and 33-sector industry (JSEC + English name) alongside "
                                      "code (TTCODE2), JP/EN long names (FLLN/FLLNE), last price "
                                      "(DPP), volume (DV), ROE/PER/PBR. key2=1 walks ALL sections "
                                      "(pass a section code to narrow); page is 1-based. The "
                                      "gateway 503s a bare call naming the missing Referer — the "
                                      "engine pins it (the HTML listing pages are placeholder "
                                      "shells; this gateway is the only data path)")
    f_jpxl.add_argument("--section", default="1",
                        help="Board-section code (upstream param: key2; '1' = all sections — 8 narrower codes exist, rows carry their own board)")
    f_jpxl.add_argument("--page", type=int, default=1, help="Page, 1-based (upstream param: page; pagecount echoes the wall)")
    f_jpxl.add_argument("--maxdisp", type=int, default=100, help="Rows per page (upstream param: maxdisp; 1-100, but values under 25 clamp to a 25-row page — pagecount math follows the clamp, probed)")
    # —— 0.3.56 J-PlatPat IP search faces, part 2 (dictionary slot: jp_fsa_licensed < jp_{patent,trademark}_search < kr_hometax) ——
    _jpp_parser("jp_patent_search",
                "patent face (wsp0103) — 37-key rows, holder APPN_RIGHT_HOLDER, FI facets, "
                "STAGE/DETAILED_EVENT status fields, app/publication/grant numbers "
                "(特願2025-161044) verbatim; year slices KNOWN_Y_BY (公知年)")
    _jpp_parser("jp_trademark_search",
                "trademark face (wst0303) — 41-key rows, holder array APPN_RIGHT_HOLDER_HOLDER, "
                "Nice PER_DIVISION facets, status, dates, app/reg numbers; register reaches 1953 "
                "(full history); year slices PER_APP_Y_BY")
    f_kr = v.add_parser("kr_hometax_biz_status", parents=[g()],
                       help="Korean biz registration status, single lookup (hometax 휴폐업/과세유형; --biz-no)",
                       description="NTS hometax anonymous single-BRN status: four states all legal answers — active (일반/간이/과세특례 taxpayer), closed (ISO closure date extracted), unregistered (result=S, not an error), error; txprNm is always null upstream (no owner-name leak)")
    f_kr.add_argument("--biz-no", dest="biz_no", required=True,
                     help="10-digit business registration number (사업자등록번호; 3-2-5 hyphens optional, e.g. 124-81-00998)")
    # —— 0.3.56 KIPRIS domestic patent·utility-model search (dictionary slot: kr_kipris between kr_hometax and kz_gbd) ——
    f_kip = v.add_parser("kr_kipris_patents", parents=[g()],
                         help="KIPRIS domestic patent·utility-model search (KIPO portal kpat/resulta.do; keyless form-POST)",
                         description="THE KR IP pillar: 84-key rows at up to 2,000 rows/page — "
                                     "and the row field APC is the 사업자등록번호 (business "
                                     "registration number), the IP family's second hard corporate "
                                     "key after AU's ABN (pipe-separated when multiple). q = "
                                     "keyword (삼성전자 → 394,837 rows) or the upstream date DSL "
                                     "verbatim: OPD=[YYYYMMDD~YYYYMMDD] publication / PD "
                                     "application / RPD registration / OD single-day — windows "
                                     "compound across the DSL with spaces. resultCode '98' = "
                                     "ZERO-HIT query mapped to an empty result, NOT an error (a "
                                     "zero-publication day — Sundays measured — a lagging date "
                                     "axis, or an unmatched keyword; a batch walker must not "
                                     "treat 98 as failure); '99' = the 255-page wall (raise; "
                                     "slice by date window instead). Empty cells arrive as the "
                                     "literal '&nbsp;' — kept verbatim; TL titles carry <!HS>/"
                                     "<!HE> highlight tokens. True pagination (page1∩page2 = 0 "
                                     "measured). Polite agentdata UA passes clean (no UA gate)")
    f_kip.add_argument("--q", required=True,
                       help="Keyword or the upstream date DSL verbatim (e.g. 'OPD=[20261103~20261103]'; zero-publication days answer the 98 empty)")
    f_kip.add_argument("--page", type=int, default=1,
                       help="Page, 1-based (upstream param: currentPage; wall 255)")
    f_kip.add_argument("--page-size", dest="page_size", type=int, default=20,
                       help="Rows per page (upstream param: numPerPage; 1-2000 — the family's highest throughput)")
    # —— 0.3.73 E15 KR KRX Global universe + indices (dictionary slot: kr_krx between kr_kipris and kz_gbd;
    # registration lexicographic: kr_krx_indices before kr_krx_listed) ——
    f_krxi = v.add_parser("kr_krx_indices", parents=[g()],
                          help="KRX main-index snapshot (free-OTP GET; KOSPI/KOSDAQ/KOSPI 200/KRX 300/Korea Value-up)",
                          description="The KR index snapshot off the free-OTP family "
                                      "(main.jspx?bld=index_list — plain GET, no OTP dance): "
                                      "idx_nm / clsprc_idx close / cmpr_idx change / cmpr_rt "
                                      "rate / updown. cmpr_rt keeps upstream's raw "
                                      "scientific-notation string verbatim; the index set "
                                      "drifts (5 on the probe day).")
    f_krxl = v.add_parser("kr_krx_listed", parents=[g()],
                          help="KRX Global listed-company universe, one-shot grid (global.krx.co.kr OTP double-step; ~2,769 rows × 10 cols)",
                          description="THE KR exchange universe — and the OPEN portal of the "
                                      "three-sister gate family (data.krx=member wall + Akamai "
                                      "bm_s, kind.krx=WAF sensors, global.krx=robots Allow:/ "
                                      "verbatim). The OTP double-step: GenerateOTP.jspx mints a "
                                      "one-shot base64 code (name=form × the FULL-path bld), "
                                      "posted back 2s later with market_gubun → block1 = the "
                                      "whole universe ONE-SHOT, no paging. Rows: isu_cd (the "
                                      "6-digit listing code) / eng_cor_nm / std_ind_cd + ind_nm "
                                      "(the 2+2+2 six-digit industry hierarchy) / lst_stk_vl / "
                                      "cpt / par_pr (comma strings, *_num int companions) / "
                                      "iso_cd. All=2,769 reconciles with the per-board splits "
                                      "(kospi/kosdaq/konex). The OTP code NEVER enters the "
                                      "cache key (it is one-shot — the grid caches under a "
                                      "code-less hand-rolled key).")
    f_krxl.add_argument("--board", default="all", choices=["all", "kospi", "kosdaq", "konex"],
                        help="Market board (upstream market_gubun: all=0/kospi=1/kosdaq=2/konex=6)")
    f_krxl.add_argument("--industry", default=None,
                        help="Local PREFIX filter on std_ind_cd (2/4/6 digits: 07 wholesale / 0746 / 074604)")
    f_krxl.add_argument("--limit", type=int, default=None,
                        help="Cap the returned rows (default: all matching rows)")
    # —— 0.3.34 KZ GBD_UL master register (data.egov.kz portal-session face) ——
    f_kz = v.add_parser("kz_gbd_ul_companies", parents=[g()],
                        help="Kazakhstan legal-entities master register (GBD_UL; --text server-side name filter)",
                        description="data.egov.kz GBD_UL: bilingual column pairs verbatim (nameru/namekz, okedru/okedkz, statusru/statuskz, addressru/addresskz); bin = the 12-digit hard key but page 1's pre-BIN-era rows (1995-1999) carry bin=null; datereg is tri-modal (bare / +06:00 pre-2024 / +05:00 unified KZ) and verbatim; count is hard-clamped to 20 upstream (walled here); column/order sorts are silently ignored (not shipped); a page past the last silently snaps to the last page — has_more reads the echoed page; the channel needs a portal-session cookie (bootstrapped transparently, reused 15 min)")
    f_kz.add_argument("--text", default=None,
                     help="Name filter — server-side substring over nameru (upstream param: text; omit = the whole register, 1M+ entities)")
    f_kz.add_argument("--page", type=int, default=1, help="Page, 1-based (upstream param: page; past-the-last snaps to the last page — no empty-page signal)")
    f_kz.add_argument("--count", type=int, default=20,
                     help="Rows per page (upstream param: count; 1-20 — the upstream's own hard clamp: count=100 answers 20 rows)")
    # —— 0.3.49 US city-license trio (dictionary slot: lacity between kz_gbd_ul and no_brreg — 'k'<'l'<'n';
    # provider stem 'lacity' NOT 'la_' — 'LA' is ISO alpha-2 Laos and SDK prefixes are country codes) ——
    f_la = v.add_parser("lacity_registrations", parents=[g()],
                        help="LA Office of Finance active-business tax registrations (data.lacity.org Socrata 6rrh-rzua; keyless)",
                        description="632,799-row register — location_account compact key "
                                    "(account-location-segment '0000000108-0001-3', the only "
                                    "join key), naics + primary_naics_description (the "
                                    "three-city batch's only industry-code face), mailing_* "
                                    "family present-only per row, council_district, "
                                    "location_start_date (future dates = advance "
                                    "registrations); NOT a license book — business-tax "
                                    "register. SoQL verbatim channel — no total echo, none "
                                    "faked; :@computed_region_* system columns pass through "
                                    "with per-row count drift (probed 5↔6).")
    f_la.add_argument("--where", default=None,
                      help="Raw SoQL filter (upstream param: $where; e.g. \"naics like '7213%%' and council_district='10'\")")  # %% — argparse printf-expands help strings
    f_la.add_argument("--limit", type=int, default=20,
                      help="Rows to return (upstream param: $limit; 1-500 politeness cap, default 20)")
    f_la.add_argument("--offset", type=int, default=0,
                      help="Row offset (upstream param: $offset; >=0 — Socrata deep-offset friendly)")
    f_la.add_argument("--order", default=None,
                      help="Sort column [ASC|DESC] (upstream param: $order; rejects NULLS — e.g. location_start_date DESC)")
    # —— 0.3.95 E32 ATS hiring footprint (dictionary slot: lacity_registrations <
    # lever_postings < lu_luxse_* — 'a'<'e'<'u'; THE MODE-JSON LAW pinned in the engine;
    # jurisdiction GLOBAL — categories/country span the world) ——
    f_lev = v.add_parser("lever_postings", parents=[g()],
                         help="A company's public Lever posting list (api.lever.co; keyless; whole list one call)",
                         description="The second ATS hiring-footprint face: company = the "
                                     "Lever postings slug (e.g. leverdemo, the official demo "
                                     "board; no central directory — a 404 is a miss, not a "
                                     "block). THE MODE-JSON LAW: without mode=json upstream "
                                     "302s to an HTML shell — the engine pins it on every "
                                     "call. ONE-SHOT-NO-PAGING (leverdemo = 10 rows; no page "
                                     "parameter exists upstream). Row: title × department/team "
                                     "× location/all_locations × commitment × workplace_type × "
                                     "salary_range × created_at; --content adds the full JD "
                                     "plain text per row.")
    f_lev.add_argument("--company", required=True,
                       help="Lever postings slug (upstream path param: company — e.g. leverdemo)")
    f_lev.add_argument("--content", action="store_true",
                       help="Include the full JD plain text per row (descriptionPlain; heavy on large boards)")
    # —— 0.3.83 E26 LuxSE registers (dictionary slot: lacity_registrations < lu_luxse_* <
    # nasdaq_nordic_company_details — 'a'<'u'<'n'; ONE provider lu-luxse on www.luxse.com,
    # six faces; LU the 39th jurisdiction) ——
    f_luidx = v.add_parser("lu_luxse_indices", parents=[g()],
                           help="LuxSE index enumeration (/sitemap/INDICE/0.xml; 43 pages probe day; keyless)",
                           description="The index enumeration — /sitemap/INDICE/0.xml is the WHOLE "
                                       "register (43 index pages on probe day; loc shape "
                                       "/market-overview/luxse-index/{id}). Identity rows only: "
                                       "index VALUES are quote data and stay out (the red line). "
                                       "offset/limit slice the parsed register.")
    f_luidx.add_argument("--offset", type=int, default=0, help="Row offset (client-side slice, >=0)")
    f_luidx.add_argument("--limit", type=int, default=20,
                         help="Rows to return (client-side slice 1-10000, default 20; total echoes the register)")
    f_luisd = v.add_parser("lu_luxse_issuer_detail", parents=[g()],
                           help="LuxSE issuer structured-data card (name/issuer-id/leiCode/country; keyless)",
                           description="The issuer's ld+json card: Organization node with name / "
                                       "'LuxSE issuer ID' / leiCode / PostalAddress (addressCountry "
                                       "hoisted) / url. THE LEI BRIDGE: the ISIN <-> LuxSE issuer ID "
                                       "<-> LEI <-> country chain joins GLEIF for free. Both args ride "
                                       "the lu_luxse_issuers rows; the slug is the upstream camelCase "
                                       "squeeze (GoldmaSachIntBk) and is NEVER re-derived. Unknown "
                                       "pairs answer honest 404/200-without-card -> found=false.")
    f_luisd.add_argument("--slug", required=True,
                         help="Issuer slug from lu_luxse_issuers rows (verbatim camelCase squeeze, e.g. GoldmaSachIntBk)")
    f_luisd.add_argument("--issuer-id", dest="issuer_id", required=True,
                         help="Numeric LuxSE issuer id from lu_luxse_issuers rows (e.g. 71091)")
    f_luiss = v.add_parser("lu_luxse_issuers", parents=[g()],
                           help="LuxSE issuer enumeration (/sitemap/ISSUER/0.xml; 6,342 pages probe day; keyless)",
                           description="The issuer enumeration — /sitemap/ISSUER/0.xml answers the "
                                       "WHOLE book in ONE page (6,342 issuer pages, ~957 KB, probe "
                                       "day; loc shape /issuer/{slug}/{id}). Slugs are upstream "
                                       "camelCase squeezes carried verbatim (the gb_lse RNS slug "
                                       "law). (slug, issuer_id) keys lu_luxse_issuer_detail; "
                                       "offset/limit slice the parsed register.")
    f_luiss.add_argument("--offset", type=int, default=0, help="Row offset (client-side slice, >=0)")
    f_luiss.add_argument("--limit", type=int, default=20,
                         help="Rows to return (client-side slice 1-10000, default 20; total echoes the register)")
    f_luprg = v.add_parser("lu_luxse_programmes", parents=[g()],
                           help="LuxSE debt-programme enumeration (/sitemap/PROGRAMME/0.xml; 2,020 pages probe day; keyless)",
                           description="The debt-programme enumeration — /sitemap/PROGRAMME/0.xml, "
                                       "2,020 programme pages on probe day (slugs like "
                                       "Programme-Romania). Programmes group bond securities "
                                       "(isRelatedTo on the security's ld+json card). offset/limit "
                                       "slice the parsed register.")
    f_luprg.add_argument("--offset", type=int, default=0, help="Row offset (client-side slice, >=0)")
    f_luprg.add_argument("--limit", type=int, default=20,
                         help="Rows to return (client-side slice 1-10000, default 20; total echoes the register)")
    f_lusec = v.add_parser("lu_luxse_securities", parents=[g()],
                           help="LuxSE security enumeration (/sitemap/SECURITY/*; 306,439 rows on 16 pages probe day; keyless)",
                           description="The security enumeration — /sitemap/SECURITY/{page-1}.xml, "
                                       "16 pages x 20,000 locs + a 6,439-row tail = 306,439 "
                                       "securities on probe day (loc shape /security/{ISIN}/{id}, "
                                       "ISIN order). THE PAGE-N-IS-ZERO-BASED LAW: --page is 1-based "
                                       "onto the 0-based sitemap segment; total is PER PAGE (the "
                                       "whole register needs 16 calls — the 20,000/page cap is "
                                       "upstream's). --isin exact-filters the fetched page locally. "
                                       "(isin, security_id) keys lu_luxse_security_detail.")
    f_lusec.add_argument("--page", type=int, default=1,
                         help="Sitemap page, 1-based (upstream segment = page-1; 16 pages probe day; past-the-last answers honest 404)")
    f_lusec.add_argument("--isin", default=None,
                         help="ISIN exact filter (LOCAL over the fetched page, case-insensitive)")
    f_lusec.add_argument("--offset", type=int, default=0, help="Row offset (client-side slice, >=0)")
    f_lusec.add_argument("--limit", type=int, default=20,
                         help="Rows to return (client-side slice 1-10000, default 20; total echoes the fetched page)")
    f_lusd = v.add_parser("lu_luxse_security_detail", parents=[g()],
                          help="LuxSE security structured-data card (FinancialProduct + issuers with LEI + programme; keyless)",
                          description="The security's ld+json card: FinancialProduct (name / "
                                      "'LuxSE security ID' / ISIN) + resolved issuer Organization "
                                      "cards (name/lei_code/country + verbatim PostalAddress — the "
                                      "LEI bridge) + the debt programme (isRelatedTo). provider[]/"
                                      "isRelatedTo refs resolve in-graph. Both args ride the "
                                      "lu_luxse_securities rows. Unknown pairs answer honest 404/"
                                      "200-without-card -> found=false.")
    f_lusd.add_argument("--isin", required=True,
                        help="ISIN from lu_luxse_securities rows (ISO 6166 12-char, e.g. XS3309321639)")
    f_lusd.add_argument("--security-id", dest="security_id", required=True,
                        help="Numeric LuxSE security id from lu_luxse_securities rows (e.g. 507279)")
    # —— 0.3.77 E20 Nasdaq Nordic exchange family + MFN.se disclosure wire (dictionary slots:
    # lacity < nasdaq_nordic_* < no_brreg and ru_cbr < se_mfn_* < sg_datagovsg; api.nasdaq.com/
    # api/nordic keyless screener — ALL ops transport='curl', the first load-bearing curl-channel
    # batch: the JA3 gate blocks python TLS while curl UA-only passes (probe-e20 ctrl.sh dual-stack
    # proof); the quote columns strip at the face layer (red line); mfn.se rides the HTML canonical
    # path only — robots bans the machine feeds; NewsWeb stays egress-blocked, do not force) ——
    f_nncomp = v.add_parser("nasdaq_nordic_company_details", parents=[g()],
                            help="Morningstar company profile by orderbookId (narrative + style/employees/website)",
                            description="The issuer's own Morningstar narrative card: companyProfile "
                                        "(self-description), stockStyle, fiscalYearEnd, employees, "
                                        "website. Keys on the TX orderbookId (the join key — never the "
                                        "ISIN/ticker). An unknown id answers a 200 Drupal shell, not "
                                        "404 — surfaced as found=false (the star shell law)")
    f_nncomp.add_argument("--instrument-id", dest="instrument_id", required=True,
                          help="TX orderbookId (e.g. TX2195 = Maersk A; from nasdaq_nordic_universe/lookup)")
    f_nnetf = v.add_parser("nasdaq_nordic_etf", parents=[g()],
                           help="Nordic ETP board (ETF category — the true enumeration; 32 funds probe day)",
                           description="The ETP screener under its REAL category value ETF — the "
                                       "nordicApiSettings default 'ETP' answers 400 (the "
                                       "settings-default distortion law). One page, pagination "
                                       "block rides; identity columns only, the quote strip is "
                                       "deliberate (red line)")
    f_nnfund = v.add_parser("nasdaq_nordic_fundamentals", parents=[g()],
                            help="Morningstar key-stats card by orderbookId (PE/PB/PS/margins/ROE/debt — nine ratios)",
                            description="The fundamentals card the Nordic family is alone in "
                                        "having: Price/Earning TTM, Price/Book, Price/Sales, Rev "
                                        "Growth, EPS Growth, Operating/Net Margin, ROE, "
                                        "Debt/Equity — verbatim metric/value rows (Maersk TX2195 "
                                        "PE 10.59 probe day). An unknown id answers the 200 "
                                        "Drupal shell — found=false (the star shell law)")
    f_nnfund.add_argument("--instrument-id", dest="instrument_id", required=True,
                          help="TX orderbookId (e.g. TX2195; from nasdaq_nordic_universe/lookup)")
    f_nnidx = v.add_parser("nasdaq_nordic_index_members", parents=[g()],
                           help="Index constituents by IX orderbookId (OMXS30 IX447 = exactly 30)",
                           description="One index's member list keyed on the IX orderbookId from "
                                       "nasdaq_nordic_indexes (OMXS30 = IX447 with exactly 30 "
                                       "members). THE WINDOW LAW: the upstream returns the FIRST "
                                       "100 members and IGNORES offset/size — larger boards "
                                       "(Nordic 120 IX10282) truncate here with no pagination "
                                       "surface; a beyond-100 reach is a documented cap, never a "
                                       "coverage claim")
    f_nnidx.add_argument("--index-id", dest="index_id", required=True,
                         help="IX orderbookId (e.g. IX447 = OMXS30; from nasdaq_nordic_indexes)")
    f_nniidx = v.add_parser("nasdaq_nordic_indexes", parents=[g()],
                            help="Nordic index board (86 indexes, IX-prefixed ids — the index_members enumeration source)",
                            description="The screener's index board: 86 indexes probe day, "
                                        "IX-prefixed orderbookIds with ICB GI/PI classification "
                                        "families; rows carry the index identity only (quote "
                                        "columns stripped). Feed the IX ids to "
                                        "nasdaq_nordic_index_members")
    f_nninfo = v.add_parser("nasdaq_nordic_instrument_info", parents=[g()],
                            help="Instrument master card by orderbookId (symbol/name/exchange/segment/ISIN/currency)",
                            description="The qdHeader master card: symbol, companyName, exchange "
                                        "(Nasdaq Copenhagen/Stockholm/Helsinki/Iceland), segment, "
                                        "marketStatus, ISIN, currency. assetClass=SHARES is "
                                        "MANDATORY upstream (400 10001 'Mandatory field missing' "
                                        "without it — the face always sends it). The embedded "
                                        "quote blocks (primaryData/bid/ask/52-week) are market "
                                        "data and are stripped (red line)")
    f_nninfo.add_argument("--instrument-id", dest="instrument_id", required=True,
                          help="TX orderbookId (e.g. TX2195; from nasdaq_nordic_universe/lookup)")
    f_nnsumm = v.add_parser("nasdaq_nordic_instrument_summary", parents=[g()],
                            help="Share-base card by orderbookId (shares outstanding + series market cap + green flags)",
                            description="The share-base card: shares outstanding, market-cap-of-"
                                        "share-series, ISIN, green-equity flags, liquidity flags "
                                        "(Maersk TX2195: 9,586,488 shares, DKK 188.6bn series cap "
                                        "probe day). assetClass=SHARES mandatory upstream. The "
                                        "day-range/52-week/volume price blocks are market data "
                                        "and are stripped (red line)")
    f_nnsumm.add_argument("--instrument-id", dest="instrument_id", required=True,
                          help="TX orderbookId (e.g. TX2195; from nasdaq_nordic_universe/lookup)")
    f_nnlkp = v.add_parser("nasdaq_nordic_lookup", parents=[g()],
                           help="Company/ticker fragment → instruments (grouped; orderbookId is the join key)",
                           description="The search resolver: data is a LIST of {group, "
                                       "instruments[]} — one company may list on several "
                                       "venues/currencies (Ericsson B: ERIC B/SEK + ERIBR/EUR "
                                       "probe-verified), so the join key is the orderbookId, "
                                       "never the bare name or ISIN. Unknown query = zero "
                                       "groups, found=false (honest)")
    f_nnlkp.add_argument("--q", required=True, help="Company-name or ticker fragment (e.g. Ericsson)")
    f_nnhalt = v.add_parser("nasdaq_nordic_trading_halt", parents=[g()],
                            help="Current TRADING_HALT register (present-state screener; 16 instruments probe day)",
                            description="The knocked-out screener under category=TRADING_HALT — "
                                        "the Nordic analogue of TMX suspended / Euronext "
                                        "Newsboard: a PRESENT-STATE register, not an event "
                                        "stream (probe day 16 rows; the count moves daily). Row "
                                        "quote columns arrive empty and are stripped regardless")
    f_nnuniv = v.add_parser("nasdaq_nordic_universe", parents=[g()],
                            help="Nordic listed-company census (CPH/STO/HEL/ICE one anchor; 1,112 probe day)",
                            description="The screener census across Copenhagen/Stockholm/Helsinki/"
                                        "Iceland in one call: ISIN/orderbookId/symbol/sector/"
                                        "currency/green flags per row (probe day 1,112 total: "
                                        "Main 255+238+210+0 by cap segment + First North 409). "
                                        "THE DEFAULT-SEGMENT TRAP: MAIN_MARKET without segment "
                                        "answers ONLY Large Cap — spell the segment; FIRST_NORTH "
                                        "takes none (no cap split on the growth board). market "
                                        "narrows to one venue or absent = the merged book "
                                        "(lowercase country codes 400). The upstream's quote "
                                        "columns are stripped at the face layer (red line)")
    f_nnuniv.add_argument("--category", default="MAIN_MARKET", choices=["MAIN_MARKET", "FIRST_NORTH"],
                          help="Screener category (default MAIN_MARKET)")
    f_nnuniv.add_argument("--segment", default=None,
                          choices=["LARGE_CAP", "MID_CAP", "SMALL_CAP", "SPAC"],
                          help="Cap segment — REQUIRED-in-practice for MAIN_MARKET (absent = only Large Cap); illegal for FIRST_NORTH")
    f_nnuniv.add_argument("--market", default=None, choices=["CPH", "STO", "HEL", "ICE"],
                          help="Venue filter (absent = the merged Nordic book)")
    # —— 0.3.80 E23 NL AFM disclosure trio (dictionary slot: nasdaq_nordic_* < nl_afm_* <
    # no_brreg_enheter — 'a'<'l'<'o'; block order directors_dealings < short_positions <
    # substantial_holdings; the export.aspx GUID-identity law: one endpoint, the
    # register rides ?type=; cp1252+semicolon+footer-stamp laws) ——
    f_nldir = v.add_parser("nl_afm_directors_dealings", parents=[g()],
                           help="AFM directors' dealings register (koppositie transacties; 9,645 rows)",
                           description="afm.nl directors' dealings: upstream Dutch columns "
                                       "verbatim (Transactie / Uitgevende instelling / "
                                       "Meldingsplichtige / MeldingsPlichtigeAchternaam "
                                       "family); footer stamp rides as updated_at; --issuer "
                                       "substring filter before the offset/limit slice")
    f_nldir.add_argument("--offset", type=int, default=0,
                         help="Row offset after filters (>=0)")
    f_nldir.add_argument("--limit", type=int, default=100,
                         help="Rows per page (1-10000, default 100)")
    f_nldir.add_argument("--issuer", default=None,
                         help="Uitgevende instelling substring filter (client-side)")
    f_nlshort = v.add_parser("nl_afm_short_positions", parents=[g()],
                             help="AFM net short positions (actueel live 737 or historie full 21,949 rows)",
                             description="afm.nl short positions register: THE GUID-IDENTITY LAW "
                                         "(every register is the same /export.aspx?type={GUID}"
                                         "&format=csv — the GUID is the register's identity); "
                                         "THE FOOTER-STAMP LAW (each file ends with a one-field "
                                         "'Datum laatste update' row — stripped, the stamp rides "
                                         "as updated_at); THE DUAL-FORM LAW (csv form only — "
                                         "xml serves US-style dates); rows {holder, issuer, "
                                         "isin, net_short_position, position_date}, dot-decimal "
                                         "percent, ISO dates; holder names carry commas "
                                         "('AQR Capital Management, LLC') — semicolon csv, "
                                         "never comma-split")
    f_nlshort.add_argument("--scope", default="actueel", choices=["actueel", "historie"],
                           help="actueel = live register; historie = full disclosure history")
    f_nlshort.add_argument("--offset", type=int, default=0,
                           help="Row offset after filters (>=0)")
    f_nlshort.add_argument("--limit", type=int, default=100,
                           help="Rows per page (1-10000, default 100)")
    f_nlshort.add_argument("--holder", default=None,
                           help="Positie houder substring filter (case-insensitive, client-side)")
    f_nlshort.add_argument("--isin", default=None,
                           help="ISIN exact filter (client-side)")
    f_nlhold = v.add_parser("nl_afm_substantial_holdings", parents=[g()],
                            help="AFM substantial-holdings register (311,091 rows x 23 Dutch columns; 114 MB, TTL 7d)",
                            description="afm.nl kapitaalbelang register: the heavy face — "
                                        "311,091 rows x 23 upstream Dutch columns on probe day "
                                        "(114 MB, cached 7d, always sliced client-side). THE "
                                        "COMMA-PERCENT LAW: percentage columns are Dutch-"
                                        "formatted ('4,73 %') — carried verbatim, never "
                                        "floated. Kvk-nr is the register key (--kvk exact); "
                                        "the footer stamp rides as updated_at")
    f_nlhold.add_argument("--offset", type=int, default=0,
                          help="Row offset after filters (>=0)")
    f_nlhold.add_argument("--limit", type=int, default=50,
                          help="Rows per page (1-1000, default 50 — the register is heavy)")
    f_nlhold.add_argument("--kvk", default=None,
                          help="Kvk-nr exact filter (the register key, client-side)")
    f_nlhold.add_argument("--issuer", default=None,
                          help="Uitgevende instelling substring filter (client-side)")
    f12 = v.add_parser("no_brreg_enheter", parents=[g()],
                       help="Norwegian registry master record (Enhetsregisteret; --navn search XOR --organisasjonsnummer single)",
                       description="Brønnøysund Enhetsregisteret: navn search with HAL pagination (page/size, 0-based) or orgnr single record; navn is the Norwegian upstream param (?name= 400s)")
    f12.add_argument("--navn", default=None, help="Name search (upstream param: navn — Norwegian, not 'name')")
    f12.add_argument("--organisasjonsnummer", dest="organisasjonsnummer", default=None,
                     help="9-digit org number (upstream path param; spaces ok)")
    f12.add_argument("--page", type=int, default=0, help="Page, 0-based (upstream param: page; search face only)")
    f12.add_argument("--size", type=int, default=20, help="Rows per page (upstream param: size; 1-100 our politeness cap)")
    f13 = v.add_parser("no_brreg_roller", parents=[g()],
                       help="Norwegian registry roles by org number (Enhetsregisteret /roller)",
                       description="Role groups (DAGL CEO / STYR board / REVI auditor): persons carry name+birth date (no national id in the public face), corporate roles (auditors) carry org number; avregistrert=true = retired")
    f13.add_argument("--organisasjonsnummer", dest="organisasjonsnummer", required=True,
                     help="9-digit org number (upstream path param; spaces ok)")
    # —— 0.3.80 E23 NO SSR short positions (dictionary slot: no_brreg_roller < no_ssr_short_positions <
    # nyc_dcwp_licenses — 'b'<'s'<'y'; OpenAPI v2 with the schema-drift nest and the 24-month window) ——
    f_nonav = v.add_parser("no_nav_arbeidsplassen_jobs", parents=[g()],
                           help="Norway's public job board (NAV) — RSC-lane search, one fixed 25-ad page (keyless)",
                           description="NAV Arbeidsplassen, Norway's national job board (keyless): free-text search "
                                       "with the totalAds/totalPositions echo. Rides the site's own RSC lane (an "
                                       "embedded site surface, not a documented JSON API — the terms page names the "
                                       "formal API form); the terms grant use, forwarding and analysis, free of "
                                       "charge. THE FROM LAW: paging rides --from (0-based ad index) — the wire "
                                       "ignores page/offset/side (measured live 2026-12-16); the page size is a "
                                       "server-fixed 25. The ads' contact data stays out (the personal-data condition)")
    f_nonav.add_argument("--q", default=None, help="Free-text search (upstream query param: q)")
    f_nonav.add_argument("--from", dest="from_", type=int, default=0,
                         help="0-based ad index to start at (upstream param: from; page size fixed 25 — page/offset are ignored upstream)")

    f_noshort = v.add_parser("no_ssr_short_positions", parents=[g()],
                             help="Norwegian short sale register (OpenAPI v2; holders 10,521 positions x 127 names or aggregate 3,463 rows)",
                             description="ssr.finanstilsynet.no: THE SPEC-PATH LAW (the OpenAPI "
                                         "2.0.0 doc self-reports /api/v2/instruments/export-csv "
                                         "— the older /api/v2/export-csv 404s); THE SCHEMA-DRIFT "
                                         "LAW (v2 nests instrument->events->activePositions — "
                                         "the remembered v1 shape is gone, the flatten walks "
                                         "events); THE CASE-DUPLICATE LAW (holder names "
                                         "verbatim in both cases — 'AQR CAPITAL' vs 'AQR "
                                         "Capital'); THE 24-MONTH WINDOW LAW (a rolling "
                                         "window, not an archive — full history lives in the "
                                         "FCA/NL faces); form=aggregate carries upstream "
                                         "columns verbatim with US dates as shipped")
    f_noshort.add_argument("--form", default="holders", choices=["holders", "aggregate"],
                           help="holders = flattened holder-level json; aggregate = per-instrument daily csv")
    f_noshort.add_argument("--offset", type=int, default=0,
                           help="Row offset after filters (>=0)")
    f_noshort.add_argument("--limit", type=int, default=100,
                           help="Rows per page (1-10000, default 100)")
    f_noshort.add_argument("--holder", default=None,
                           help="Position holder substring filter (case-insensitive, verbatim case law)")
    f_noshort.add_argument("--isin", default=None,
                           help="ISIN exact filter (client-side)")
    # —— 0.3.49 US city-license trio (dictionary slot: nyc_dcwp between no_brreg_roller and nzco — 'o'<'y'<'z') ——
    f_nyc = v.add_parser("nyc_dcwp_licenses", parents=[g()],
                         help="NYC DCWP license register (data.cityofnewyork.us Socrata w7w3-xahh; keyless)",
                         description="72,452-row corpus — applications+licenses book, NOT "
                                     "the padlocked licensed-locations table; license_nbr = "
                                     "number+agency suffix ('0016371-DCA') over "
                                     "business_unique_id ('BA-1322274-2022' enterprise "
                                     "anchor), business_category x license_type "
                                     "(Premises/Individual), Surrendered rows stay (history "
                                     "not just actives), split address family with borough "
                                     "column, NYC planning geo stack (community_board / "
                                     "council_district / bin / bbl / nta / census); "
                                     "~2.5-month refresh lag. SoQL verbatim channel — no "
                                     "total echo, none faked.")
    f_nyc.add_argument("--where", default=None,
                       help="Raw SoQL filter (upstream param: $where; e.g. \"business_category='Secondhand Dealer - General' and license_status='Active'\")")
    f_nyc.add_argument("--limit", type=int, default=20,
                       help="Rows to return (upstream param: $limit; 1-500 politeness cap, default 20)")
    f_nyc.add_argument("--offset", type=int, default=0,
                       help="Row offset (upstream param: $offset; >=0 — Socrata deep-offset friendly)")
    f_nyc.add_argument("--order", default=None,
                       help="Sort column [ASC|DESC] (upstream param: $order; rejects NULLS — e.g. lic_expir_dd DESC)")
    # —— 0.3.72 E14 NZX SSR dehydrated-state faces (dictionary slot: nyc_dcwp_licenses <
    # nz_nzx_announcements < nz_nzx_company < nz_nzx_listed < nzco_companies — 'y'<'z',
    # '_'<'c'; www.nzx.com is Next.js SSR — robots allows the SSR pages only, /api/ and
    # /search are never touched; every page carries its data in the __NEXT_DATA__
    # TanStack dehydrated state) ——
    f_nzxann = v.add_parser("nz_nzx_announcements", parents=[g()],
                            help="NZX board announcements, newest 200 (www.nzx.com SSR dehydrated state — id-anchored)",
                            description="The announcements snapshot for one board: 200 rows "
                                        "id-desc (the id is the sequential anchor for "
                                        "incremental pulls — max 484034 probe day), rows "
                                        "carry summary/details/attachments verbatim (SHINTR "
                                        "substantial-holder family, price-sensitive flags). "
                                        "THE ?page PARAM IS IGNORED UPSTREAM (page 2 "
                                        "dehydrates page 1) — 200 rows is the whole SSR "
                                        "surface, the deeper API is robots-blocked; "
                                        "documented boundary, final. --code/--type/"
                                        "--price-sensitive are LOCAL filters")
    f_nzxann.add_argument("--board", default="NZSX", choices=["NZSX", "NZDX"],
                          help="Trading board (NZSX equities / NZDX debt)")
    f_nzxann.add_argument("--code", default=None, help="Issuer code exact on summary.companyCode (e.g. MFT)")
    f_nzxann.add_argument("--type", default=None, help="Announcement type exact (e.g. SHINTR — the substantial-holder family)")
    f_nzxann.add_argument("--price-sensitive", dest="price_sensitive", default=None, choices=["true", "false"],
                          help="Local filter on details.isPriceSensitive (e.g. true)")
    f_nzxann.add_argument("--limit", type=int, default=None, help="Display slice (the FULL filtered total always rides result.total)")
    f_nzxco = v.add_parser("nz_nzx_company", parents=[g()],
                           help="NZX issuer governance card (www.nzx.com/companies/{code} SSR — auditor/directors/registry)",
                           description="One issuer's card from FOUR dehydrated panels: "
                                       "summary (financialYearEnd{month,day} + auditor + "
                                       "solicitor + primaryRegistry + primaryListingVenue — "
                                       "the four governance registers), contact (address/"
                                       "website/secretary), directors (the official register "
                                       "verbatim — role/type I|N/isCurrent/start/end + "
                                       "names), instruments (the live quote rows). Bad code "
                                       "= an honest 404 whose dehydrated queries list is "
                                       "EMPTY → found=false (unlike the CSE zero-byte "
                                       "silent-empty shape)")
    f_nzxco.add_argument("--code", required=True, help="NZX issuer code (e.g. TRA; from nz_nzx_listed rows)")
    f_nzxlist = v.add_parser("nz_nzx_listed", parents=[g()],
                             help="NZX whole-exchange master (www.nzx.com/markets/{board} SSR — 427 rows activeInstruments)",
                             description="The active-instruments master: 427 rows probe day "
                                         "× 16 keys (isin/code/name/securityClass/marketType/"
                                         "category/subCategory/companyId/currencyCode/"
                                         "sharesIssued/firstListedDate/lastListedDate/…). The "
                                         "ACTIVE set — delisted instruments drop out (NZX "
                                         "exposes no delisted archive; snapshot diffs are the "
                                         "delisting ledger); lastListedDate 3000-01-01 is the "
                                         "listed sentinel. NZSX and NZDX pages carry the SAME "
                                         "master; the board picks the live quote panel (NZSX "
                                         "178 equities / NZDX 135 bonds, type F securityClass "
                                         "W). --quotes merges the panel quote onto rows")
    f_nzxlist.add_argument("--board", default="NZSX", choices=["NZSX", "NZDX"],
                           help="Trading board (picks the quote panel; the master is identical on both pages)")
    f_nzxlist.add_argument("--code", default=None, help="Instrument code exact (e.g. TRA)")
    f_nzxlist.add_argument("--name", default=None, help="Name substring (case-insensitive)")
    f_nzxlist.add_argument("--security-class", dest="security_class", default=None,
                           help="securityClass exact (E equities / F debt)")
    f_nzxlist.add_argument("--category", default=None, help="category exact (e.g. SHRS)")
    f_nzxlist.add_argument("--quotes", action="store_true",
                           help="Merge the board's live quote panel onto each matching row (row.quote)")
    f_nzxlist.add_argument("--limit", type=int, default=None, help="Display slice (the FULL filtered total always rides result.total)")
    # —— 0.3.30 NZ Companies Office register faces (nzco_companies search + nzco_directors) ——
    f20 = v.add_parser("nzco_companies", parents=[g()],
                       help="NZ Companies Register search (Companies Office; dual keys: company number + NZBN)",
                       description="Name substring over the register index — the canonical parameter set is required (a bare ?q= answers an empty match, pinned). Rows: company number + 16-digit NZBN + the register's own status word (Registered/Removed, not 'Active') + entity type + registered address. Paging = the pager's own start=<row offset> + limit 5|15 (both observed live; other sizes unpinned, not shipped); has_next reads the pager offsets")
    f20.add_argument("--q", required=True, help="Name substring (the register also matches by company number inside the name index)")
    f20.add_argument("--entity-types", dest="entity_types", default="ALL",
                     choices=["ALL", "LTD", "UNLTD", "COOP", "ASIC", "NON_ASIC"],
                     help="Filter form's own checkbox codes: LTD/UNLTD/COOP = NZ companies, ASIC/NON_ASIC = overseas (default ALL)")
    f20.add_argument("--start", type=int, default=0, help="Row offset (the pager's own start=; page N = (N-1)*limit)")
    f20.add_argument("--limit", type=int, default=15, choices=[5, 15],
                     help="Rows per page (both observed in the live pager; other sizes unpinned and not shipped)")
    f21 = v.add_parser("nzco_directors", parents=[g()],
                       help="NZ company current directors by company number (Companies Office directors tab)",
                       description="Current appointments: full legal name + residential address (statutorily public in NZ, partially masked since the privacy-law change — captured verbatim) + appointment date in the register's wording. The page H1 confirms the company (name+number+status; a mismatch refuses to attribute rows). Ceased/former appointments render in a different section and stay out; find the number with nzco_companies (e.g. 104799 = Air New Zealand Limited)")
    f21.add_argument("--company-number", dest="company_number", required=True,
                     help="NZ company number, digits only (from nzco_companies rows)")

    # —— 0.3.92 E30: CMS Open Payments (dictionary slot: open_payments between nzco and ror) ——
    f_op = v.add_parser("open_payments", parents=[g()],
                        help="CMS Open Payments: company payment panel / ownership / catalog",
                        description="The Sunshine Act lane (realtime, local execution; keyless "
                                    "DCAT catalog openpaymentsdata.cms.gov/data.json + direct CSVs "
                                    "on download.cms.gov — the version dir rolls MONTHLY, every "
                                    "fetch re-resolves through the catalog). kind=summary (default): "
                                    "the company panel PBLCTN_SMRY_BY_AMGPO (AMGPO CMS payer entity "
                                    "id × nature of payment × transactions × total; year=None = the "
                                    "all-years rollup 0.8MB); kind=ownership: physicians holding an "
                                    "interest IN the paying company (the reverse-equity edge, 2025 = "
                                    "1.0MB; REQUIRES --payer-id/--payer — the company-view ruling, "
                                    "recipients ride payload only); kind=catalog: the 74-dataset "
                                    "family with current URLs. THE BULK-SCALE HONESTY: general/research "
                                    "detail files are 9.2GB/897MB — harvest lane, pointed at not wrapped")
    f_op.add_argument("--kind", default="summary", choices=["summary", "ownership", "catalog"],
                      help="Lane: summary (company payment panel, default) | ownership (physician equity in the payer) | catalog (the dataset family)")
    f_op.add_argument("--payer-id", dest="payer_id", default=None,
                      help="CMS payer entity id (Applicable_Manufacturer_or_Applicable_GPO_Making_Payment_ID; exact)")
    f_op.add_argument("--payer", default=None, help="Payer name substring (case-insensitive)")
    f_op.add_argument("--year", default=None,
                      help="Program year (e.g. 2025; summary default = the PGYRall rollup, ownership default = newest year)")
    f_op.add_argument("--limit", type=int, default=None,
                      help="Row cap (summary default 500, ownership 200; the scan always runs the whole file so total_matched stays exact)")

    f14 = v.add_parser("ror_organizations", parents=[g()],
                      help="Research-org record (ROR v2; --query search XOR --ror-id single record)",
                      description="Research Organization Registry: query → candidates (fixed 20/page, --page walks), or ror_id → authoritative single record")
    f14.add_argument("--query", default=None, help="Org name search (upstream param: query)")
    f14.add_argument("--ror-id", dest="ror_id", default=None, help="ROR id, 0+8 chars (upstream path: /organizations/{id}; bare or full URL)")
    f14.add_argument("--page", type=int, default=None, help="Page number for --query (upstream param: page; fixed 20 rows/page)")
    f14.add_argument("--all-status", dest="all_status", action="store_true", default=None,
                    help="Include inactive/withdrawn orgs (upstream param: all_status; default upstream=false hides them — 0.2.9 audit)")

    # —— 0.3.37 RU CBR credit-organisations face (dictionary slot: ru_cbr between ror and sec; registration order == FLAT order) ——
    f_ruc = v.add_parser("ru_cbr_credit_orgs", parents=[g()],
                         help="Bank of Russia credit-organisations register (FullCoList)",
                         description="cbr.ru FullCoList: the WHOLE register ships in ONE keyless "
                                     "HTML page (~790KB, 1,897 rows × 9 columns, nightly rebuild "
                                     "— the as-of stamp rides the census), cached 24h and scanned "
                                     "locally. Rows are the 9 upstream columns verbatim; "
                                     "license_status keeps the register's four-status vocabulary "
                                     "(Действующая 358 / Отозванная 282 / Аннулированная 2 / "
                                     "Ликвидация 1,255 — the liquidation wall is the register's "
                                     "largest segment; --status translates the English closed "
                                     "set); kind is null on the 1,746 universal banks (the "
                                     "register's own empty-cell convention); the name cell's "
                                     "/finorg/foinfo/?ogrn= anchor is kept as foinfo_path (the "
                                     "register's own per-entity edge). ОГРН = the ЕГРЮЛ join key "
                                     "(empty on 188 legacy/liquidated rows)")
    f_ruc.add_argument("--name", default=None,
                       help="Org name — substring, case-insensitive (over Наименование)")
    f_ruc.add_argument("--status", default=None,
                       choices=["active", "revoked", "annulled", "liquidation"],
                       help="License status (Статус лицензии: active | revoked | annulled | liquidation — translated from the verbatim Russian)")
    f_ruc.add_argument("--ogrn", default=None,
                       help="ОГРН digit key, exact match (13 digits; the ЕГРЮЛ join key)")
    f_ruc.add_argument("--limit", type=int, default=20,
                       help="Rows to return (local payload wall 1-100, default 20; total_matched echoes the full count)")

    # —— 0.3.80 E23 SE FI aggregate (dictionary slot: ru_cbr_credit_orgs < se_fi_short_positions <
    # se_mfn_article — 'f'<'m'; fi.se is SWEDEN's registrar — aggregate-only after the re-platform) ——
    f_seshort = v.add_parser("se_fi_short_positions", parents=[g()],
                             help="Swedish net-short aggregate per issuer (server-rendered table; 333 LEIs)",
                             description="fi.se blankning register: THE DEAD-ROUTE LAW (the page "
                                         "still renders ~333 Emittent?id={LEI} hrefs but the "
                                         "holder-level detail behind them 404s server-side on "
                                         "every variant after the re-platform — aggregate only; "
                                         "re-probe on bumps); THE LEI-CELL LAW (rows gate on "
                                         "cell[1] matching [A-Z0-9]{20} — no header-text "
                                         "dependence); THE COMMA-DECIMAL LAW ('0,56 %' -> 0.56 "
                                         "plus the raw). Rows {issuer, lei, "
                                         "latest_position_date, sum_short_pct}")
    f_seshort.add_argument("--offset", type=int, default=0,
                           help="Row offset after filters (>=0)")
    f_seshort.add_argument("--limit", type=int, default=100,
                           help="Rows per page (1-5000, default 100)")
    f_seshort.add_argument("--issuer", default=None,
                           help="Issuer name substring filter (client-side)")
    f_seshort.add_argument("--lei", default=None,
                           help="LEI exact filter (20 chars, client-side)")
    # —— 0.3.77 E20 MFN.se disclosure wire (dictionary slot: ru_cbr_credit < se_mfn_* < sg_datagovsg —
    # the canonical paths negotiate to the JSON Feed under the SDK's Accept; author isins/leis/tickers
    # ride per entry; no machine-feed URL is ever touched — the robots ban is on URL suffixes) ——
    f_sead = v.add_parser("se_jobtech_ad", parents=[g()],
                          help="One Swedish job ad's card — structured requirements, apply deep link (SE; keyless)",
                          description="One ad of Sweden's national job-ad search (Arbetsförmedlingen via JobTech, "
                                      "keyless; the data is CC0 by the API's own spec): the card carries the lean row "
                                      "plus the structured description (needs / requirements / conditions / company "
                                      "information), the apply deep link and the removal state. id comes from a "
                                      "se_jobtech_jobsearch row; an unknown id answers not-found. Named contact "
                                      "persons never return (the PII red line)")
    f_sead.add_argument("--id", required=True, help="Ad id (a search row's numeric id, e.g. 31854131)")

    f_sejs = v.add_parser("se_jobtech_jobsearch", parents=[g()],
                          help="Sweden's national job-ad search (JobTech) — employer filter, CC0 data (keyless)",
                          description="Sweden's national job-ad search (Arbetsförmedlingen via JobTech, keyless): "
                                      "free-text search plus the official --employer filter (find a company's "
                                      "vacancies), the occupation concept id, municipality/region and the "
                                      "published-date window. The OpenAPI spec rides the API host itself and "
                                      "declares the data CC0 and the parameter bounds (limit <= 100, offset <= "
                                      "2000 — both walled locally). The apply deep link is the only contact "
                                      "surface; named contact persons never return (the PII red line). --full "
                                      "adds the structured requirements")
    f_sejs.add_argument("--q", default=None, help="Free-text search (upstream param: q)")
    f_sejs.add_argument("--employer", default=None, help="Employer name filter (upstream param: employer — the official 'find a company's vacancies' surface)")
    f_sejs.add_argument("--occupation-name", dest="occupation_name", default=None, help="Occupation concept id (upstream param: occupation-name, e.g. fg7B_yov_smw)")
    f_sejs.add_argument("--municipality", default=None, help="Municipality filter (upstream param: municipality)")
    f_sejs.add_argument("--region", default=None, help="Region filter (upstream param: region)")
    f_sejs.add_argument("--published-after", dest="published_after", default=None, help="Published on or after YYYY-MM-DD (upstream param: published-after)")
    f_sejs.add_argument("--published-before", dest="published_before", default=None, help="Published on or before YYYY-MM-DD (upstream param: published-before)")
    f_sejs.add_argument("--limit", type=int, default=20, help="Rows per call (default 20, cap 100 = the spec's own maximum)")
    f_sejs.add_argument("--offset", type=int, default=0, help="Offset (default 0, cap 2000 = the spec's own maximum)")
    f_sejs.add_argument("--full", action="store_true", help="Add the structured description (needs/requirements/conditions/company_information)")

    f_mfna = v.add_parser("se_mfn_article", parents=[g()],
                          help="MFN disclosure full card — single-item JSON feed (UTC date + issuer isins/leis/tickers + body)",
                          description="One disclosure's full card: content.publish_date (UTC, "
                                      "the authority), title, the issuer card (slug/name/isins/"
                                      "leis/tickers), subjects (multi-issuer disclosures), "
                                      "properties (lang/tags/type/scopes) and the body text+html "
                                      "verbatim. An unknown path answers the honest 404 → "
                                      "found=false; a 200 feed with zero items is the same miss")
    f_mfna.add_argument("--path", required=True,
                        help="Article path verbatim from se_mfn_wire/issuer_feed entries (/channel/a/issuer/title-uuid8)")
    f_mfnf = v.add_parser("se_mfn_issuer_feed", parents=[g()],
                          help="One issuer's MFN feed, 48 entries per offset page (deep history by offset stepping)",
                          description="The per-issuer announcement feed: 48 entries per page, "
                                      "offset-paginated to the full archive (Ambu p1 2026-11 → "
                                      "p2 2025-12→ seamless probe day). An unknown slug answers "
                                      "the SOFT-404 (200, empty-items feed) — returned honestly "
                                      "empty. Each entry's content.publish_date is the UTC "
                                      "authority")
    f_mfnf.add_argument("--slug", required=True,
                        help="MFN issuer slug ([a-z0-9-], e.g. ambu — NOT the stock symbol; from se_mfn_wire entries)")
    f_mfnf.add_argument("--offset", type=int, default=0,
                        help="Pagination offset (48 entries per page; step by len(entries) to walk the archive)")
    f_mfnw = v.add_parser("se_mfn_wire", parents=[g()],
                          help="MFN.se full disclosure stream for one market (48 entries/page, SE/DK/FI/NO issuers)",
                          description="The MFN.se news + IR wire — the aggregated announcement/"
                                      "PDMR stream for Nordic issuers (the harvestable "
                                      "representative of the exchange-line disclosure family; "
                                      "the NewsWeb API stays egress-blocked). THE STREAM-"
                                      "SEGMENT LAW: /all/s 301s to /all/s/nordic — an explicit "
                                      "market always rides. THE NEGOTIATION LAW: the canonical "
                                      "path answers the JSON Feed under the SDK's Accept (live "
                                      "reversal of the HTML-parse plan) — entries carry path/"
                                      "date(UTC)/title/issuer(slug/name/isins/leis/tickers)/"
                                      "subjects/lang/tags/type/scopes/channel; the feed carries "
                                      "no quote metadata at all (the HTML page's tooltip quotes "
                                      "never enter the JSON face)")
    f_mfnw.add_argument("--market", default="nordic",
                        choices=["nordic", "sweden", "denmark", "finland", "norway"],
                        help="Stream market segment (default nordic)")
    # —— 0.3.46 SG data.gov.sg open-data platform (dictionary slot: sg_datagovsg between sec_* and
    # ted_*; _download sorts before _datasets — '_' < 's'; the ACRA register of record rides the
    # national platform as bulk CSV) ——
    f_sgdl = v.add_parser("sg_datagovsg_dataset_download", parents=[g()],
                          help="Minted download coordinates for one dataset (1-hour S3 signed URL; file body rides the batch line)",
                          description="api-open.data.gov.sg /v1/public/api/datasets/<id>/initiate-download → "
                                      "201 with the S3 signed URL immediately (both probe sizes did); a short "
                                      "no-cache poll walk is the fallback when initiate mints nothing. The URL "
                                      "is a 1-hour signature on s3.ap-southeast-1.amazonaws.com — the face "
                                      "parses mint time, the expiry window and the true file title "
                                      "(response-content-disposition filename) out of the signature itself. "
                                      "The file BODY rides the batch line (the ACRA master alone is 234 MB); "
                                      "S3 hop guidance: HEAD 403, GET/Range GET 200/206 with Content-Range "
                                      "total. Unknown id answers upstream_not_found (cz_ares posture).")
    f_sgdl.add_argument("--id", required=True,
                        help="Dataset id d_ + 32 hex (REQUIRED, e.g. d_3f960c10fed6145404ca7b821f263b87 — the ACRA master file; take ids from the sg_datagovsg_datasets face)")
    f_sgds = v.add_parser("sg_datagovsg_datasets", parents=[g()],
                          help="data.gov.sg catalog page (10 rows, local filters; the ACRA corpus's host platform)",
                          description="api-open.data.gov.sg /v2/public/api/datasets?page=N: the national "
                                      "open-data catalog, 4,665 datasets across 467 pages (2026-11-05 probe), "
                                      "datasetId ascending, 10 rows per page. The upstream has NO query "
                                      "surface: only ?page= is honoured — q/pageSize/agency are ALL silently "
                                      "ignored (probed), there is no search route and no single-dataset "
                                      "route. --q/--agency/--format are LOCAL over the fetched page's rows; "
                                      "whole-catalog discovery is an explicit page walk at the polite tier. "
                                      "Beyond the last page the upstream answers 200 with empty rows and "
                                      "zeroed totals — reported honestly. Page < 1 is refused locally (the "
                                      "upstream silently clamps page 0 to page 1). The ACRA register of "
                                      "record (~2.13M entities, UEN keys) rides this platform as bulk CSV.")
    f_sgds.add_argument("--page", type=int, default=1,
                        help="Catalog page (REQUIRED upstream param, default 1; the only honoured query param — 10 rows per page)")
    f_sgds.add_argument("--q", default=None,
                        help="Name/description substring (LOCAL contains over this page's rows — the upstream ignores its own q)")
    f_sgds.add_argument("--agency", default=None,
                        help="Managing-agency substring (LOCAL contains, e.g. 'ACRA' does not exist — ACRA rows say Accounting and Corporate Regulatory Authority)")
    f_sgds.add_argument("--format", dest="fmt", default=None,
                        help="Format exact, case-folded (e.g. CSV; LOCAL over the page)")
    f_sgds.add_argument("--limit", type=int, default=20,
                        help="Rows to return (local slice wall 1-100, default 20; the page is fixed at 10 rows upstream)")
    # —— 0.3.82 E25 SGX exchange-data family (dictionary slot: sg_sgx_* between sg_datagovsg_* and
    # ted_notices_search — 'datagovsg'<'sgx'<'ted'; ONE provider sg-sgx on api.sgx.com, six faces;
    # SG deepening, zero new jurisdictions) ——
    f_sgmy = v.add_parser("sg_mycareersfuture_jobs", parents=[g()],
                          help="Singapore's official job board — search, salary band, employer UEN (keyless)",
                          description="MyCareersFuture, Singapore's official job board (keyless; ~84k postings): "
                                      "free-text search; every row carries the posted company's UEN (the Acra "
                                      "registration number — the join key onto the SG register), the SSOC "
                                      "occupation code and the salary band. The answer echoes total alongside "
                                      "countWithoutFilters; paging is 0-BASED page x limit (the disjunction is "
                                      "measured live). --full adds the JD text and the requirement blocks")
    f_sgmy.add_argument("--search", default=None, help="Free-text search (upstream param: search)")
    f_sgmy.add_argument("--page", type=int, default=0, help="Page number, 0-BASED (upstream param: page)")
    f_sgmy.add_argument("--limit", type=int, default=10, help="Rows per call (default 10, cap 100 politeness)")
    f_sgmy.add_argument("--full", action="store_true", help="Add the JD text and the requirement blocks (working hours, shift pattern, schemes)")

    f_sgxci = v.add_parser("sg_sgx_circulars", parents=[g()],
                           help="SGX circular document index (circulars/v1.0; pagesize cap 250; keyless)",
                           description="The circular document index: 25,363 documents (subject/"
                                       "prospectusType/companyName; documentDate epoch ms verbatim; "
                                       "url pointer carried and never fetched). Pagesize caps at 250 "
                                       "(asked 1000, served 250); --page 1-based; --company filters "
                                       "the fetched page locally (the dead-param law).")
    f_sgxci.add_argument("--page", type=int, default=1,
                         help="Page number, 1-based (upstream pagestart = page-1)")
    f_sgxci.add_argument("--company", default=None,
                         help="Issuer substring filter (LOCAL over the fetched page)")
    f_sgxci.add_argument("--limit", type=int, default=20,
                         help="Rows per page (upstream pagesize 1-250, default 20; total/pages echo the whole register)")
    f_sgxcp = v.add_parser("sg_sgx_companies", parents=[g()],
                           help="SGX issuer profiles, 15 fields incl. business background (corporateinformation page walk; keyless)",
                           description="The issuer-profile register: 731 issuers x 15 fields — "
                                       "companyName/ibmCode 4-char/market/country/incorporatedOn/"
                                       "listedDate ('08 December 2023 on MAINBOARD' as issued)/4-line "
                                       "registeredOffice/tradingCurrency/webAddress/background = the "
                                       "issuer's own business description (the SG twin of JP's "
                                       "bus_summary). THE PAGE-CAP LAW: pagesize caps at 250 server-"
                                       "side and pagestart is a 0-based page INDEX (probed: "
                                       "pagestart=250&pagesize=250 answers empty) — the face walks all "
                                       "pages (3 fetches, cached 24h) and slices after, so offset/limit "
                                       "address the whole register. ibmCode is the join spine to "
                                       "sg_sgx_market_metadata and sg_sgx_corporate_actions.")
    f_sgxcp.add_argument("--company", default=None,
                         help="Issuer substring filter (client-side over companyName/ibmCode)")
    f_sgxcp.add_argument("--offset", type=int, default=0, help="Row offset (client-side slice, >=0)")
    f_sgxcp.add_argument("--limit", type=int, default=20,
                         help="Rows to return (client-side slice 1-10000, default 20; total echoes the full register)")
    f_sgxca = v.add_parser("sg_sgx_corporate_actions", parents=[g()],
                           help="SGX corporate-actions event register (corporateactions/v1.0; pagesize cap 250; keyless)",
                           description="The corporate-actions event register: 40,423 events (anncType "
                                       "INTEREST/DIVIDEND/BONUS/XOTHERSX ...; particulars like 'Rate: "
                                       "SGD 0.01  Per Security'; exDate/datePaid epoch ms verbatim; "
                                       "ibmCode joins the issuer profiles). THE DEAD-PARAM LAW: "
                                       "anncType/companyName server params answer the untouched "
                                       "register (probed side by side) — both filters run LOCALLY over "
                                       "the fetched page. Pagesize caps at 250 (asked 1000, served "
                                       "250).")
    f_sgxca.add_argument("--page", type=int, default=1,
                         help="Page number, 1-based (upstream pagestart = page-1)")
    f_sgxca.add_argument("--company", default=None,
                         help="Issuer substring filter (LOCAL over the fetched page)")
    f_sgxca.add_argument("--annc-type", default=None,
                         help="Announcement-type exact filter (LOCAL, case-folded; e.g. DIVIDEND)")
    f_sgxca.add_argument("--limit", type=int, default=20,
                         help="Rows per page (upstream pagesize 1-250, default 20; total/pages echo the whole register)")
    f_sgxfr = v.add_parser("sg_sgx_financial_reports", parents=[g()],
                           help="SGX financial-report document index (financialreports/v1.0; pagesize up to 1000 honored; keyless)",
                           description="The financial-report document index: 13,728 documents (Annual/"
                                       "Interim/Quarterly/Sustainability/Disclosure Statement ..., "
                                       "cross-border issuers included — FNMA rides it). Rows: title/"
                                       "companyName/securityName/documentDate (epoch ms UTC, carried "
                                       "verbatim)/url — the url is a links.sgx.com POINTER, carried "
                                       "and NEVER fetched (the ca_tmx filings law). THE PAGE-CAP LAW "
                                       "exception: this register honours pagesize up to 1000 (14 "
                                       "pages whole); the other three register faces cap at 250.")
    f_sgxfr.add_argument("--page", type=int, default=1,
                         help="Page number, 1-based (upstream pagestart = page-1; the page-START-IS-A-PAGE-INDEX law)")
    f_sgxfr.add_argument("--company", default=None,
                         help="Issuer substring filter (LOCAL over the FETCHED page — the dead-param law: no server filter exists)")
    f_sgxfr.add_argument("--limit", type=int, default=20,
                         help="Rows per page (upstream pagesize 1-1000, default 20; total/pages echo the whole register)")
    f_sgxmm = v.add_parser("sg_sgx_market_metadata", parents=[g()],
                           help="SGX code-bridge register stockCode/ibmCode/ISIN + chineseName (marketmetadata/v2 single-shot; keyless)",
                           description="The whole-spectrum metadata register in ONE shot (19,325 rows "
                                       "x 20 fields; the meta counter is honest here, unlike "
                                       "securities): stockCode <-> ibmCode <-> isinCode (~19.3k "
                                       "ISIN-bearing) + issuerName + chineseName + ETF descriptors "
                                       "(benchmark/fisn/managementStyle/geographicalFocus). assetClass "
                                       "is mostly null (the non-trading bond tail). ~8.6 MB per fetch, "
                                       "cached 24h — repeat calls ride the cache.")
    f_sgxmm.add_argument("--company", default=None,
                         help="Issuer substring filter (client-side over issuerName/stockCode/ibmCode/chineseName)")
    f_sgxmm.add_argument("--has-isin", action="store_true", default=None,
                         help="Keep only rows with a non-empty isinCode (client-side flag)")
    f_sgxmm.add_argument("--asset-class", default=None,
                         help="Asset-class exact filter (client-side, case-folded; EQUITIES/BONDS/REITS/COMMODITIES/MONEY_MARKET observed)")
    f_sgxmm.add_argument("--offset", type=int, default=0, help="Row offset (client-side slice, >=0)")
    f_sgxmm.add_argument("--limit", type=int, default=20,
                         help="Rows to return (client-side slice 1-10000, default 20; total echoes the filtered count)")
    f_sgxs = v.add_parser("sg_sgx_securities", parents=[g()],
                          help="SGX instrument register, identity core only (securities/v1.1 single-shot; keyless)",
                          description="The whole-board instrument register in ONE shot (1,351 rows "
                                      "x 53 fields upstream, 14 instrument types on probe day): "
                                      "code/name/market/sector-code/currency/type/listing-status. "
                                      "THE META-LIE LAW: meta.totalItems says 1 — the array is the "
                                      "truth. THE RED LINE: securities/v1.1 is upstream's quote panel "
                                      "(bid/ask, OHLC, volumes, change, trading_time) — those stay "
                                      "OUT; the face projects to the identity/status core only. ls: "
                                      "P = listed, S = the upstream's suspended-candidate flag "
                                      "(26 rows, semantics inferred — carried verbatim).")
    f_sgxs.add_argument("--type", default=None,
                        help="Instrument-type exact filter (client-side; e.g. stocks/dlcertificates/structuredwarrants/etfs/adrs/reits — free string, upstream may add types)")
    f_sgxs.add_argument("--market", default=None,
                        help="Market substring filter (client-side; e.g. MAINBOARD)")
    f_sgxs.add_argument("--company", default=None,
                        help="Company substring filter (client-side over name/issuer-name/code)")
    f_sgxs.add_argument("--offset", type=int, default=0, help="Row offset (client-side slice, >=0)")
    f_sgxs.add_argument("--limit", type=int, default=20,
                        help="Rows to return (client-side slice 1-10000, default 20; total echoes the filtered count)")
    f17 = v.add_parser("ted_notices_search", parents=[g()],
                      help="EU procurement notices (TED v3 expert search; --query expert syntax)",
                      description="Tenders Electronic Daily: expert-syntax query via --query (e.g. 'organisation-name-buyer=Siemens* AND organisation-country-buyer=DEU' / classification-cpv=33100000); limit 1-250 is an upstream hard wall")
    f17.add_argument("--query", required=True, help="Expert syntax (upstream param: query; trailing wildcard = prefix match; buyer facets organisation-name-buyer / organisation-country-buyer, CPV via classification-cpv)")
    f17.add_argument("--fields", default=None, help="Comma list of eForms fields (upstream param: fields; wrong names 400 with the full 1,833-field dump)")
    f17.add_argument("--limit", type=int, default=10, help="Notices per page (upstream param: limit; 1-250 hard wall, default 10)")
    f17.add_argument("--page", type=int, default=1, help="Page number (upstream param: page)")
    # —— 0.3.40 TR BDDK authorised-institution card register (dictionary slot: tr_bddk between ted and tr_spk) ——
    f_bddk = v.add_parser("tr_bddk_institutions", parents=[g()],
                          help="BDDK authorised-institution cards (12 category pages, 640 cards live — banks/leasing/factoring/audit/valuation …)",
                          description="www.bddk.org.tr Kurulus/Liste/{id}: twelve server-rendered "
                                      "category pages, each holding its whole category (640 cards live, "
                                      "no paging, no query surface), cached 24h and scanned locally. The "
                                      "cards live in the detayliGor popup button's data-* attributes, not "
                                      "in the table: ad (name), aciklama (event history, sometimes the "
                                      "board decision in prose), isFaaliyette (1 = in operation, 0 = "
                                      "exited), eftKodu (the EFT routing code — the payments join key), "
                                      "isDijital ('(Dijital Banka)' on the six digital banks), telefon, "
                                      "faks, adres, webadresi, sektordenCikisTarihi (exit date; '-' is the "
                                      "placeholder, not a value), kurulKarari (the board decision). The "
                                      "register is a LIFETIME book — the 222 exited cards are the "
                                      "screening surface. Same-name cards are NOT collapsed (640 cards = "
                                      "631 distinct category+name pairs); no registration number, MERSIS "
                                      "key or tax id on the cards")
    f_bddk.add_argument("--name", default=None,
                        help="Institution name — substring, case-insensitive and Turkish-insensitive (over data-ad; no upstream query surface)")
    f_bddk.add_argument("--category", default="all",
                        choices=["all", "bankalar", "finansal_kiralama", "faktoring", "finansman",
                                 "finansal_holding", "varlik_yonetim", "yabanci_temsilcilik",
                                 "bagimsiz_denetim", "degerleme", "derecelendirme", "meslek_birligi",
                                 "tasarruf_finansman"],
                        help="Category page (all = the twelve pages, 640 cards, default; one slug = that page only)")
    f_bddk.add_argument("--eft", default=None,
                        help="EFT routing code, digits (data-eftKodu; the payments join key)")
    f_bddk.add_argument("--status", default="all", choices=["all", "active", "exited"],
                        help="Lifecycle filter (all = both, default; active = isFaaliyette 1; exited = the screening surface)")
    f_bddk.add_argument("--limit", type=int, default=20,
                        help="Rows to return (local payload wall 1-100, default 20; total_matched echoes the full count)")
    # —— 0.3.57 TR KAP company-disclosure platform registers (dictionary slot: tr_kap_disclosures < tr_kap_members, between tr_bddk_institutions and tr_spk_listed) ——
    f_kapd = v.add_parser("tr_kap_disclosures", parents=[g()],
                          help="KAP disclosure stream by date window (POST byCriteria; 2,000-row response cap — narrow the window)",
                          description="www.kap.org.tr POST /tr/api/disclosure/members/byCriteria "
                                      "(JSON body {fromDate, toDate}; keyless — the research-era "
                                      "three-piece key was measured OPEN all four ways 2026-11-12, "
                                      "the bare client ships). Rows are disclosures verbatim "
                                      "(publishDate in the upstream's own TR format '12.11.2026 "
                                      "12:41:43', kapTitle, disclosureClass/Type/Category, subject, "
                                      "summary, relatedStocks, attachmentCount); corpus reaches "
                                      "2009-06, newest-first. THE 2,000-ROW RESPONSE CAP: a 10-day "
                                      "window answers exactly 2,000 rows — no total echo upstream, "
                                      "none fabricated; likely_truncated flags it and the caller "
                                      "narrows the window (the face caps the window at 31 days "
                                      "locally). Egress note: some corporate proxies' exits are "
                                      "TLS-reset for this host — direct connect works")
    f_kapd.add_argument("--from", dest="from_date", required=True,
                        help="Window start YYYY-MM-DD (REQUIRED; ISO — converted to the upstream's channel verbatim)")
    f_kapd.add_argument("--to", dest="to_date", default=None,
                        help="Window end YYYY-MM-DD (default = --from, a single day)")
    f_kapd.add_argument("--limit", type=int, default=20,
                        help="Rows to return (local slice wall 1-100, default 20; total_matched echoes the window's full count)")
    f_kapm = v.add_parser("tr_kap_members", parents=[g()],
                          help="KAP-member issuer register, one segment per call (756 rows IGS/A × 27 keys, local scan)",
                          description="www.kap.org.tr GET /tr/api/company/items/{type}/{state}: the "
                                      "disclosed-issuer register behind the KAP platform. type = the "
                                      "register's own segment code (IGS/YK/PYS/BBDK/IGMS, semantics "
                                      "undocumented upstream — passed verbatim; IGS/A measured 756 "
                                      "rows), state A = the live register. Rows carry the issuer "
                                      "join keys verbatim: taxNo + tradeRegNo + tradeRegOffice (the "
                                      "TR company triple), mkkMemberOid (the MKK depository id), "
                                      "stockCode (the BIST ticker when listed), kapMemberTitle, "
                                      "paidCapital, faaliyetDurumu, cityName. The W-state "
                                      "placeholder row (taxNo 111111111111, tradeRegNo 'A', no "
                                      "title — measured) is DROPPED and counted in "
                                      "census.placeholder_rows, never shipped as an issuer. "
                                      "sgbfOrtaklikYapisi is a structure flag verbatim; NO SGBF "
                                      "member-entity face exists by ruling (fund-manager PII red "
                                      "line)")
    f_kapm.add_argument("--type", dest="type", default="IGS",
                        choices=["IGS", "YK", "PYS", "BBDK", "IGMS"],
                        help="Register segment (the upstream's own codes, passed verbatim; default IGS — 756 rows live state)")
    f_kapm.add_argument("--state", default="A", choices=["A", "P", "W"],
                        help="Register state (A = the live register, default; W answers the placeholder row — dropped, counted)")
    f_kapm.add_argument("--limit", type=int, default=20,
                        help="Rows to return (local slice wall 1-100, default 20; total_matched echoes the segment's full count)")
    # —— 0.3.36 TR SPK listed-companies directory (dictionary slot: tr_spk_listed between ted and usaspending) ——
    f_tr = v.add_parser("tr_spk_listed", parents=[g()],
                        help="SPK publicly-listed companies (Borsa 628 + BorsaDisi 121 one-shot walls, local scan)",
                        description="ws.spk.gov.tr HalkaAcikSirket: two one-shot walls — Borsa "
                                    "(exchange-traded, 628) + BorsaDisi (non-exchange, 121), "
                                    "cached 24h and scanned locally. mersisNo = the 16-digit "
                                    "MERSIS join key (a few rows ship it null); the lifecycle "
                                    "status rides INLINE in unvani ('(İFLAS NEDENİYLE) TASFİYE "
                                    "HALİNDE …' on 16 rows — no separate status column); "
                                    "mkkSicilNo joins the MKK register (arrives as '' or null "
                                    "inconsistently — both null here). --mersis switches to the "
                                    "single-record channel (tur/faaliyetDurumu/street adres, "
                                    "which the lists lack) — sirketVarmi LIES: a MERSIS outside "
                                    "the register also answers true with an all-null shell "
                                    "(pinned 2026-11-04); 'found' mirrors unvani instead")
    f_tr.add_argument("--name", default=None,
                      help="Company name — substring, case-insensitive (over unvani; no upstream query surface)")
    f_tr.add_argument("--segment", default="all", choices=["all", "borsa", "borsadisi"],
                      help="Wall filter (all = both one-shot lists, default; borsa = exchange-traded 628; borsadisi = 121)")
    f_tr.add_argument("--mersis", default=None,
                      help="MERSIS number, exactly 16 digits — the single-record channel (XOR with --name/--segment)")
    f_tr.add_argument("--limit", type=int, default=20,
                      help="Rows to return (local payload wall 1-100, default 20; total_matched echoes the full count)")
    # —— 0.3.81 E24 TW dual-exchange batch (dictionary slot: tw_* between tr_spk_listed and tx_tdlr_licenses —
    # 'r'<'w'<'x'; TW the 38th jurisdiction; four providers tw-mops/tw-tpex-openapi/tw-twse/tw-twse-openapi,
    # ALL declaring ssl='relaxed' — transport extension 12 for THE SKI-LESS CERT LAW: *.twse.com.tw and
    # www.tpex.org.tw serve certificates lacking the Subject Key Identifier extension) ——
    f_twmcs = v.add_parser("tw_mops_company_search", parents=[g()],
                           help="MOPS company keyword search (mops.twse.com.tw Vue-SPA api gateway; keyless)",
                           description="Resolve a code or name fragment to full company names with "
                                       "board/industry grouping and the SPA route. THE SECURITY-STUB "
                                       "PERIMETER: only the /mops/api/* JSON gateway on the main host "
                                       "is live and keyless (robots.txt itself answers an 833B WAF "
                                       "stub — a gate, not a declaration; the legacy Struts tree on "
                                       "mopsov is robots-disallowed, never touched).")
    f_twmcs.add_argument("--keyword", required=True,
                         help="Company code or name fragment (required; e.g. '2330' or 'TSMC-name')")
    f_twmis = v.add_parser("tw_mops_material_info_stream", parents=[g()],
                           help="MOPS today's material information disclosures (TW's TDnet; keyless)",
                           description="Today's material-information disclosures — company, subject, "
                                       "time, and detail join keys. THE SAME-DAY LAW: only the current "
                                       "trading day is served, no date parameter exists — a missed day "
                                       "is gone forever (daily harvest obligation after close). THE "
                                       "DETAIL-404 BOUNDARY: url.parameters are join keys only, the "
                                       "detail endpoint 302s to a 404 keyless.")
    f_twmis.add_argument("--market", default="sii", choices=["sii", "otc"],
                         help="Market board: sii=listed (default) / otc=OTC-quoted")
    f_twpcp = v.add_parser("tw_tpex_company_profiles", parents=[g()],
                           help="TPEx company profile register (openapi mopsfin_t187ap03; keyless)",
                           description="OTC/emerging company profiles (899 + 377 rows on probe day) "
                                       "— the identity spine. THE ENGLISH-SHELL LAW: the same t187ap "
                                       "registers wrapped in an English outer shell "
                                       "(SecuritiesCompanyCode/CompanyName) while line-items stay "
                                       "Chinese — carried verbatim. Zero-parameter latest-period "
                                       "snapshot (ROC dates ride the rows).")
    f_twpcp.add_argument("--market", default="otc", choices=["otc", "emerging"],
                         help="Market board: otc=OTC quoted (default) / emerging=emerging board")
    f_twpcp.add_argument("--offset", type=int, default=0, help="Row offset (client-side slice, >=0)")
    f_twpcp.add_argument("--limit", type=int, default=20,
                         help="Rows to return (client-side slice 1-10000, default 20; total echoes the full count)")
    f_twpdh = v.add_parser("tw_tpex_director_holdings", parents=[g()],
                           help="TPEx director/supervisor shareholdings (openapi mopsfin_t187ap11; keyless)",
                           description="Monthly positional-holdings register (17,658 OTC + 6,947 "
                                       "emerging rows on probe day): company x title x name x "
                                       "shares-at-appointment x current x pledged. Names are public "
                                       "register facts, carried verbatim.")
    f_twpdh.add_argument("--market", default="otc", choices=["otc", "emerging"],
                         help="Market board: otc (default) / emerging")
    f_twpdh.add_argument("--company", default=None,
                         help="Company substring or code filter (client-side, case-insensitive)")
    f_twpdh.add_argument("--offset", type=int, default=0, help="Row offset (client-side slice, >=0)")
    f_twpdh.add_argument("--limit", type=int, default=20,
                         help="Rows to return (client-side slice 1-10000, default 20; total echoes the full count)")
    f_twpfi = v.add_parser("tw_tpex_financials", parents=[g()],
                           help="TPEx quarterly financial statements (openapi mopsfin_t187ap06/07; keyless)",
                           description="Income (06) / balance (07) statements per industry and market "
                                       "(892+892 OTC ci / 48 emerging ci on probe day; 06/07 answer "
                                       "identical row counts — the ROW-IDENTITY cross-check). THE "
                                       "MARKET-CODE LAW: O=OTC, U=emerging financials; the _X "
                                       "public-offering layer lives on the TWSE host only. THE "
                                       "KEY-STYLE SOFTENING LAW: the English shell drifts per face "
                                       "(Year/Season on ap06, Chinese year/season keys on ap07) — "
                                       "carried verbatim.")
    f_twpfi.add_argument("--statement", default="income", choices=["income", "balance"],
                         help="Statement: income=t187ap06 (default) / balance=t187ap07")
    f_twpfi.add_argument("--market", default="otc", choices=["otc", "emerging"],
                         help="Market board: otc (default, code O) / emerging (code U)")
    f_twpfi.add_argument("--industry", default="ci", choices=["basi", "bd", "ci", "fh", "ins", "mim"],
                         help="Industry register: basi/bd/ci (default)/fh/ins/mim")
    f_twpfi.add_argument("--offset", type=int, default=0, help="Row offset (client-side slice, >=0)")
    f_twpfi.add_argument("--limit", type=int, default=20,
                         help="Rows to return (client-side slice 1-10000, default 20; total echoes the full count)")
    f_twph = v.add_parser("tw_tpex_foreign_holdings", parents=[g()],
                          help="TPEx foreign & mainland ownership ranking (openapi tpex_3insti_qfii; keyless)",
                          description="The FULL market foreign-holdings STOCK register (900 rows on "
                                      "probe day — the www face caps at top-400): rank, shares "
                                      "issued, available-to-foreign-invest, currently held, "
                                      "percentage. The trading-flow siblings (net buy/sell) are "
                                      "market data and stay out by the market-data red line.")
    f_twph.add_argument("--offset", type=int, default=0, help="Row offset (client-side slice, >=0)")
    f_twph.add_argument("--limit", type=int, default=20,
                        help="Rows to return (client-side slice 1-10000, default 20; total echoes the full count)")
    f_twtcp = v.add_parser("tw_twse_company_profiles", parents=[g()],
                           help="TWSE company profile register (openapi t187ap03; keyless)",
                           description="Listed (1,098 rows) / public-offering (301) profiles with "
                                       "the 8-digit tax id, chairman, general manager, spokesperson, "
                                       "address, industry code — the identity spine the FIA tax "
                                       "register joins on. Chinese keys verbatim; latest-period "
                                       "snapshot. THE X-ONLY-FINANCIALS LAW: the X code is real on "
                                       "the financial paths only — ap03_X answers the HTML page, so "
                                       "profiles expose listed/public alone.")
    f_twtcp.add_argument("--layer", default="listed", choices=["listed", "public"],
                         help="Layer: listed=L (default) / public=P (X is a financials-only code)")
    f_twtcp.add_argument("--offset", type=int, default=0, help="Row offset (client-side slice, >=0)")
    f_twtcp.add_argument("--limit", type=int, default=20,
                         help="Rows to return (client-side slice 1-10000, default 20; total echoes the full count)")
    f_twtdl = v.add_parser("tw_twse_delisted", parents=[g()],
                           help="TWSE terminated-listing register (rwd suspendListing; keyless)",
                           description="The full 2001-2026 delisting history in one shot (266 rows "
                                       "on probe day, newest first). ROC dates carried verbatim, "
                                       "never converted.")
    f_twtdl.add_argument("--start", default=None,
                         help="Window start YYYYMMDD (default 20010101)")
    f_twtdl.add_argument("--end", default=None,
                         help="Window end YYYYMMDD (default 20261231)")
    f_twtdl.add_argument("--offset", type=int, default=0, help="Row offset (client-side slice, >=0)")
    f_twtdl.add_argument("--limit", type=int, default=20,
                         help="Rows to return (client-side slice 1-10000, default 20; total echoes the full count)")
    f_twtdh = v.add_parser("tw_twse_director_holdings", parents=[g()],
                           help="TWSE director/supervisor shareholdings (openapi t187ap11_L; keyless)",
                           description="The statutory monthly positional-holdings register (27,501 "
                                       "rows, 10.4 MB on probe day): company x title x name x "
                                       "shares-at-appointment x current x pledged-shares/ratio (the "
                                       "insider pledge column). THE TRAILING-SPACE-KEY LAW: upstream "
                                       "keys arrive with stray trailing spaces — stripped in shaping.")
    f_twtdh.add_argument("--company", default=None,
                         help="Company substring or code filter (client-side, case-insensitive)")
    f_twtdh.add_argument("--offset", type=int, default=0, help="Row offset (client-side slice, >=0)")
    f_twtdh.add_argument("--limit", type=int, default=20,
                         help="Rows to return (client-side slice 1-10000, default 20; total echoes the full count)")
    f_twtdv = v.add_parser("tw_twse_dividends", parents=[g()],
                           help="TWSE dividend register (openapi t187ap45_L; keyless)",
                           description="Dividend year/period, board & shareholders-meeting dates, "
                                       "per-distribution cash/stock lines with resolution (proposed) "
                                       "progress (1,280 rows on probe day).")
    f_twtdv.add_argument("--company", default=None,
                         help="Company substring or code filter (client-side, case-insensitive)")
    f_twtdv.add_argument("--offset", type=int, default=0, help="Row offset (client-side slice, >=0)")
    f_twtdv.add_argument("--limit", type=int, default=20,
                         help="Rows to return (client-side slice 1-10000, default 20; total echoes the full count)")
    f_twtfi = v.add_parser("tw_twse_financials", parents=[g()],
                           help="TWSE quarterly financial statements (openapi t187ap06/07; keyless)",
                           description="Income (06) / balance (07) per industry (1,053+1,053 ci rows "
                                       "on probe day — the ROW-IDENTITY cross-check), layer "
                                       "listed/public. THE NO-PARAM SNAPSHOT LAW: latest quarter "
                                       "only, no history parameter exists (ROC dates ride the rows); "
                                       "the public X layer is currently an honest EMPTY TEMPLATE "
                                       "(one all-blank row). Full Chinese statement line-items "
                                       "verbatim.")
    f_twtfi.add_argument("--statement", default="income", choices=["income", "balance"],
                         help="Statement: income=t187ap06 (default) / balance=t187ap07")
    f_twtfi.add_argument("--layer", default="listed", choices=["listed", "public"],
                         help="Layer: listed=L (default) / public=X (currently an empty template)")
    f_twtfi.add_argument("--industry", default="ci", choices=["basi", "bd", "ci", "fh", "ins", "mim"],
                         help="Industry register: basi/bd/ci (default)/fh/ins/mim")
    f_twtfi.add_argument("--offset", type=int, default=0, help="Row offset (client-side slice, >=0)")
    f_twtfi.add_argument("--limit", type=int, default=20,
                         help="Rows to return (client-side slice 1-10000, default 20; total echoes the full count)")
    f_twtlu = v.add_parser("tw_twse_listed_universe", parents=[g()],
                           help="TWSE listed universe + foreign holdings (rwd MI_QFIIS; keyless)",
                           description="The whole listed board (1,375 rows x 12 columns on probe "
                                       "day; drifts daily) with ISIN, issued shares and the "
                                       "foreign/mainland holding stock and ratio columns in one "
                                       "shot. THE ALLBUT0999 LAW: selectType=ALL is a decoy (stat "
                                       "OK, zero rows) — ALLBUT0999 is the universe. THE SAME-DAY "
                                       "WINDOW LAW: without --date the current trading day is "
                                       "served, EMPTY before ~14:00 Taipei (honest empty). Numeric "
                                       "cells arrive as strings with thousands separators, "
                                       "carried verbatim.")
    f_twtlu.add_argument("--date", default=None,
                         help="Session date YYYYMMDD (omit = current trading day — empty before ~14:00 Taipei)")
    f_twtlu.add_argument("--offset", type=int, default=0, help="Row offset (client-side slice, >=0)")
    f_twtlu.add_argument("--limit", type=int, default=20,
                         help="Rows to return (client-side slice 1-10000, default 20; total echoes the full count)")
    f_twtms = v.add_parser("tw_twse_major_shareholders", parents=[g()],
                           help="TWSE >10%% major shareholders (openapi t187ap02_L; keyless)",  # %% — argparse printf-expands help strings
                           description="A NAME-list register (no share counts upstream) of every "
                                       "holder above ten percent, per company (1,072 rows on probe "
                                       "day).")
    f_twtms.add_argument("--company", default=None,
                         help="Company substring or code filter (client-side, case-insensitive)")
    f_twtms.add_argument("--offset", type=int, default=0, help="Row offset (client-side slice, >=0)")
    f_twtms.add_argument("--limit", type=int, default=20,
                         help="Rows to return (client-side slice 1-10000, default 20; total echoes the full count)")
    f_twtmr = v.add_parser("tw_twse_monthly_revenue", parents=[g()],
                           help="TWSE monthly revenue disclosures (openapi t187ap05_L; keyless)",
                           description="Current / previous / prior-year-month revenue with MoM and "
                                       "YoY percent (1,091 rows on probe day), latest-month "
                                       "snapshot (ROC year-month '11510' rides the rows).")
    f_twtmr.add_argument("--company", default=None,
                         help="Company substring or code filter (client-side, case-insensitive)")
    f_twtmr.add_argument("--offset", type=int, default=0, help="Row offset (client-side slice, >=0)")
    f_twtmr.add_argument("--limit", type=int, default=20,
                         help="Rows to return (client-side slice 1-10000, default 20; total echoes the full count)")
    f_twtre = v.add_parser("tw_twse_remuneration", parents=[g()],
                           help="TWSE remuneration tables (openapi t187ap29 A/B/C/D; keyless)",
                           description="THE ap29 TRAP LAW: the bare unsuffixed path answers 200 "
                                       "with an HTML page, never JSON — only A/B/C/D are real. "
                                       "director=980; supervisor=1 (the institution is extinct "
                                       "since the 2019 company-law reform — one sole survivor); "
                                       "director_combined=998 THE TRUE TOTAL (director pay plus "
                                       "the same persons' employee pay, ~2.2x where directors "
                                       "dual-hat); supervisor_combined=1. Company-level "
                                       "aggregates, no individual names; annual snapshot.")
    f_twtre.add_argument("--table", default="director_combined",
                         choices=["director", "supervisor", "director_combined", "supervisor_combined"],
                         help="Table: A=director B=supervisor C=director+employee-pay (TRUE TOTAL, default) D=supervisor+employee-pay")
    f_twtre.add_argument("--offset", type=int, default=0, help="Row offset (client-side slice, >=0)")
    f_twtre.add_argument("--limit", type=int, default=20,
                         help="Rows to return (client-side slice 1-10000, default 20; total echoes the full count)")
    # —— 0.3.48 US state-license Socrata twin batch (dictionary slot: tx_tdlr between tr_spk_listed and usaspending) ——
    f_tx = v.add_parser("tx_tdlr_licenses", parents=[g()],
                        help="Texas TDLR All Licenses register (data.texas.gov Socrata 7358-krk7; keyless)",
                        description="966,778-row corpus, ~40 license types (top: Apprentice "
                                    "Electrician 283,425 / Cosmetology Operator 198,702). "
                                    "license_type x license_number registry key + "
                                    "business_name/owner_name duality + county + subtype family "
                                    "(AE/REG/CER/OP) + MM/DD/YYYY expiration column verbatim + "
                                    "CE flag; TDLR batch-refreshes (~monthly rowsUpdatedAt), not "
                                    "daily. SoQL verbatim channel — no total echo, none faked.")
    f_tx.add_argument("--where", default=None,
                      help="Raw SoQL filter (upstream param: $where; e.g. \"license_type='Cosmetology Operator' and business_county='TRAVIS'\")")
    f_tx.add_argument("--limit", type=int, default=20,
                      help="Rows to return (upstream param: $limit; 1-500 politeness cap, default 20)")
    f_tx.add_argument("--offset", type=int, default=0,
                      help="Row offset (upstream param: $offset; >=0 — Socrata deep-offset friendly)")
    f_tx.add_argument("--order", default=None,
                      help="Sort column [ASC|DESC] (upstream param: $order; rejects NULLS — e.g. license_number DESC)")
    # —— 0.3.80 E23 UK FCA short trio (dictionary slot: tx_tdlr_licenses < uk_fca_* < us_sec_* —
    # 'tx'<'uk'<'us'; block order aggregated < history < reportable; the PUBLICATION host
    # www.fca.org.uk, distinct from E16's gb_fca api.data.fca.org.uk — robots Disallow /*? =
    # bare paths only) ——
    f_ukagg = v.add_parser("uk_fca_short_aggregated", parents=[g()],
                           help="FCA aggregated net-short CSVs (current 431 live or historic 11,700 from the PS26/5 break)",
                           description="www.fca.org.uk aggregated net short positions: "
                                       "scope=current (per-ISIN aggregated LIVE net short) or "
                                       "historic (positions that went historical; starts at the "
                                       "2026-05-01 regime change — THE PS26/5 ERA BREAK: "
                                       "earlier eras live only in uk_fca_short_history). Rows "
                                       "carry upstream columns verbatim (utf-8-sig BOM "
                                       "stripped, DD/MM/YYYY as published). THE DUAL-SOURCE LAG "
                                       "LAW: these CSVs run AHEAD of the daily xlsx")
    f_ukagg.add_argument("--scope", default="current", choices=["current", "historic"],
                         help="current = live aggregate; historic = the historical book from 2026-05-01")
    f_ukhist = v.add_parser("uk_fca_short_history", parents=[g()],
                            help="FCA daily net-short FULL HISTORY — holder-level xlsx (108,851 rows; 602 holders; 2012 onward)",
                            description="www.fca.org.uk short positions daily update: THE "
                                        "NO-QUERYSTRING LAW (robots Disallow /*? — bare paths "
                                        "only); THE PATH TWO-SURNAME LAW (xlsx rides "
                                        "/publication/data/, CSVs /publication/documents/); "
                                        "THE SHEET-STAMP LAW (as_of is the sheet NAME's date — "
                                        "'Historic Disclosures 10.07.2026' — the file is a "
                                        "full re-publish); THE DUAL-SOURCE LAG LAW (this xlsx "
                                        "trails the aggregated CSVs — recent months are "
                                        "authoritative in uk_fca_short_aggregated); THE DRIFT "
                                        "LAW (census moves: 108,851 rows / 602 holders / 921 "
                                        "ISINs on probe day, never pinned)")
    f_ukhist.add_argument("--offset", type=int, default=0,
                          help="Row offset after filters (>=0)")
    f_ukhist.add_argument("--limit", type=int, default=100,
                          help="Rows per page (1-10000, default 100)")
    f_ukhist.add_argument("--holder", default=None,
                          help="Position holder substring filter (case-insensitive, client-side)")
    f_ukhist.add_argument("--isin", default=None,
                          help="ISIN exact filter (client-side)")
    f_ukrep = v.add_parser("uk_fca_short_reportable", parents=[g()],
                           help="UK reportable shares list — the short-selling-ban-exempt universe (1,365 ISINs)",
                           description="www.fca.org.uk UK reportable shares: the universe of "
                                       "shares EXEMPT from the short-selling ban (Share ISIN x "
                                       "Company x Date added x Main/Other class; 1,365 rows on "
                                       "probe day — the short-selling universe anchor for the "
                                       "whole UK short column). Columns verbatim, BOM stripped, "
                                       "TTL 7d")
    # —— 0.3.66 SEC XBRL structured-facts family (dictionary slots: us_sec_companyconcept <
    # us_sec_companyfacts < us_sec_frames < us_sec_fulltext_search — 'c'<'f'; us_sec_tickers after
    # us_sec_submissions; the us_sec_* block sorts between tx_tdlr and usaspending — '_'<'a')
    # —— the quantitative layer under the edgar_cik registry layer; the 2026-10-19 deferral
    # reopened 2026-11-17 (local XBRL bulk lost with the E: drive; MCP/OmniHub surface carries
    # no financial-data paths). The whole cluster was renamed pre-release 2026-11-17 (user
    # ruling: one pass, docs included) — the two faces that had shipped (fulltext_search/
    # submissions) keep suppressed deprecated parsers routed through root cli's _FLAT_ALIAS
    # with a stderr warning; removal slated 0.4.x ——
    # —— 0.3.120 E54 OFLC foreign-labor disclosures (dictionary slot: tx_tdlr_* < us_oflc_* <
    # usaspending_* — '_'<'a'; the Akamai fingerprint gate takes the full browser header suite on
    # EVERY dol.gov layer — page and files, robots.txt 403s unreadable) ——
    f_oflci = v.add_parser("us_oflc_disclosures", parents=[g()],
                           help="The DOL OFLC foreign-labor performance inventory (keyless; 199 XLSX disclosure files: LCA/H-1B, H-2A, H-2B, PERM, PW, CW-1)",
                           description="The disclosure-file inventory of OFLC's performance-data page "
                                       "(keyless; THE INDEX-IS-THE-PAGE LAW: the inventory IS the page's "
                                       "anchor list — no pagination, no JSON side-channel). Program stems: "
                                       "LCA (the modern quarterly H-1B series), H-1B (the FY2019-and-earlier "
                                       "annuals), H-2A, H-2B, PERM, PW/PWD, CW-1/CW, Icert. Rows via "
                                       "us_oflc_rows --file <name>. Akamai gate: the full browser header "
                                       "suite rides every dol.gov call (the default SDK headers 403). "
                                       "Licence: public-domain (DOL copyright page).")
    f_oflci.add_argument("--program", default=None,
                         help="Filter by program stem (e.g. LCA, H-2A, PERM, CW-1; default = all programs)")
    f_oflci.add_argument("--limit", type=int, default=200, help="Files to return (default 200; the 2026-12-23 census is 199)")
    f_oflcr = v.add_parser("us_oflc_rows", parents=[g()],
                           help="One OFLC disclosure XLSX as rows (keyless; EMPLOYER_FEIN strong key; --q whole-sheet substring lookup)",
                           description="One disclosure file's sheet as rows (keyless; THE WHOLE-FILE LAW: the "
                                       "file is fetched whole — modern LCA quarterlies 50-80 MB, the FY2019 "
                                       "H-1B annual 283 MB — cached 24 h, parsed with the standard library "
                                       "only). 98 publisher columns verbatim (THE OPENDATA-VERBATIM LAW: "
                                       "lower snake-case keys, values verbatim INCLUDING Excel serial dates "
                                       "(45930 = 2025-10-01)); the default projection follows the file (THE "
                                       "FILE'S-OWN-CORE LAW, 0.3.121: a narrow sheet projects whole; a wide "
                                       "sheet projects the hiring-signal concepts onto its OWN column names — "
                                       "the LCA sheet resolves to case_number/case_status/dates/visa_class/"
                                       "job_title/soc/employer_name/EMPLOYER_FEIN/city/state/naics, PERM to "
                                       "emp_business_name/emp_fein/pwd_soc_code; `projection` names which "
                                       "ran). --q is a "
                                       "lowercase substring over ANY column (the employer/FEIN lookup; the "
                                       "slow path scans the whole sheet — LCA_FY2025_Q4 = 118,580 data rows "
                                       "x 98 columns, tens of seconds); --count asks for rows_total")
    f_oflcr.add_argument("--file", required=True,
                         help="Disclosure file name from us_oflc_disclosures (e.g. LCA_Disclosure_Data_FY2025_Q4.xlsx)")
    f_oflcr.add_argument("--fields", default=None,
                         help="Comma list of columns to project (default = the file's-own-core projection, THE FILE'S-OWN-CORE LAW; `columns` in the result lists every column of the sheet)")
    f_oflcr.add_argument("--q", default=None, help="Lowercase substring over ANY column (whole-sheet scan; e.g. --q acme or a FEIN 06-1506026)")
    f_oflcr.add_argument("--count", action="store_true", help="Full scan for rows_total (the slow path)")
    f_oflcr.add_argument("--limit", type=int, default=20, help="Rows to return (default 20, cap 500)")
    f_oflcr.add_argument("--offset", type=int, default=0, help="Row offset over MATCHED rows (default 0)")
    # —— 0.3.75 E17 EDGAR holdings-disclosure family (dictionary slots: us_sec_13dg_stakes < us_sec_13f_holdings <
    # us_sec_companyconcept ('1'<'c') and us_sec_filing_document < us_sec_form4_transactions <
    # us_sec_frames ('fi'<'fo'<'fr'); the structured ownership layer: zero new provider buckets,
    # edgar_cik submissions + edgar_arch index/doc) ——
    f15pre = v.add_parser("us_sec_13dg_stakes", parents=[g()],
                          help="SEC Schedule 13D/G activist stakes on one CIK (structured 2022+ schema parsed)",
                          description="Schedule 13D/G under one CIK (issuer OR filer — jointly filed): "
                                      "submissions enumeration over the EIGHT form strings (structured era "
                                      "SCHEDULE 13D/G(/A) + legacy HTML era SC 13D/G(/A)); the 2022+ "
                                      "edgarSubmission XML parses to filer cards (name/type/citizenship/"
                                      "shares/class percent/four voting-dispositive powers), legacy HTML "
                                      "rides parsed=False with doc_url — never a fabricated stake.")
    f15pre.add_argument("--cik", required=True, help="CIK, 1-10 digits (accepts CIK-prefixed) — issuer or filer side both work")
    f15pre.add_argument("--limit", type=int, default=5, help="Newest filings to parse (1-50)")
    # —— 0.3.85 E27 SEC bulk pair (dictionary slots: us_sec_13f_filings < us_sec_13f_holdings
    # ('13f_f'<'13f_h'); us_sec_financial_statements between filing_document and
    # form4_transactions ('file'<'fin'<'for')) ——
    f27a = v.add_parser("us_sec_13f_filings", parents=[g()],
                        help="One quarter's 13F filing roster (EDGAR full-index master — who filed)",
                        description="The EDGAR full-index form.gz master for one quarter, filtered "
                                    "to the 13F family: one row per filing accession (form/company/"
                                    "cik/filed/accession/url). form='13F' is the four-member family "
                                    "(13F-HR + 13F-HR/A + 13F-NT + 13F-NT/A — NT = the zero-holdings "
                                    "activity signal); an exact member name narrows to it. The whole "
                                    "quarter's form census rides back as form_counts. The holdings "
                                    "themselves live in us_sec_13f_holdings (per-filer information "
                                    "table); this face is WHO FILED.")
    f27a.add_argument("--quarter", required=True, help="Filing quarter, 2026q3 shape (year + 1-4)")
    f27a.add_argument("--form", default="13F", help="13F (family, default) / 13F-HR / 13F-HR/A / 13F-NT / 13F-NT/A")
    f27a.add_argument("--cik", default=None, help="Narrow to one filer CIK, 1-10 digits")
    f27a.add_argument("--limit", type=int, default=200, help="Rows to return (1-5000)")
    f15pre2 = v.add_parser("us_sec_13f_holdings", parents=[g()],
                           help="SEC 13F-HR institutional holdings of one filer CIK (information table parsed)",
                           description="13F-HR(/A) under one institution CIK: the information table parsed "
                                       "to position rows (nameOfIssuer/titleOfClass/cusip/value/shares/"
                                       "discretion/voting powers). value_units rides the card: 2023-Q1+ "
                                       "whole USD, earlier periods thousands of USD — the units switch is "
                                       "period-based, never guess from magnitude.")
    f15pre2.add_argument("--cik", required=True, help="Institution CIK, 1-10 digits (accepts CIK-prefixed)")
    f15pre2.add_argument("--limit", type=int, default=1, help="Newest 13F filings to parse (1-50)")
    f15b = v.add_parser("us_sec_companyconcept", parents=[g()],
                        help="SEC single-concept time series (the cheap point query, 404 = never filed)",
                        description="data.sec.gov /api/xbrl/companyconcept — one concept × one "
                                    "taxonomy (18KB vs companyfacts' 4MB); each fact carries accn "
                                    "(the filing it was reported in — joins us_sec_submissions / "
                                    "us_sec_fulltext_search), fy/fp (the FILING's fiscal year — never "
                                    "the fact period's), form, filed, frame.")
    f15b.add_argument("--cik", required=True, help="CIK, 1-10 digits (accepts CIK-prefixed)")
    f15b.add_argument("--concept", required=True, help="Concept tag verbatim (never guessed — a wrong name answers upstream_not_found)")
    f15b.add_argument("--taxonomy", default="us-gaap", help="Taxonomy segment (us-gaap/dei/ffd; default us-gaap)")
    f15b.add_argument("--form", default=None, help="Client-side form filter (e.g. 10-K)")
    f15a = v.add_parser("us_sec_companyfacts", parents=[g()],
                        help="SEC issuer XBRL dump: concept inventory XOR one concept's full series",
                        description="data.sec.gov /api/xbrl/companyfacts — inventory mode (no "
                                    "--concept: taxonomy → concept-name list; names pass through "
                                    "verbatim, they drift across taxonomies: Revenues → "
                                    "RevenueFromContractWithCustomerExcludingAssessedTax after 2018; "
                                    "issuers simply lack some — Apple has no EarningsPerShareDiluted) "
                                    "or concept mode (the tag's full unit-keyed series, form-filterable). "
                                    "fy/fp on a fact are the FILING's fiscal year, never the fact "
                                    "period's — read periods off start/end.")
    f15a.add_argument("--cik", required=True, help="CIK, 1-10 digits (accepts CIK-prefixed)")
    f15a.add_argument("--taxonomy", default=None, help="Filter the inventory to one taxonomy (us-gaap/dei/ffd; concept mode ignores this — the find assigns it)")
    f15a.add_argument("--concept", default=None, help="Concept tag verbatim (e.g. RevenueFromContractWithCustomerExcludingAssessedTax) — switches to concept mode")
    f15a.add_argument("--form", default=None, help="Client-side form filter (e.g. 10-K)")
    # us_sec_filing_document < us_sec_frames — 'fi'<'fr'; the body-fetch face under the same
    # registration-order law (0.3.69 E11)
    f15d = v.add_parser("us_sec_filing_document", parents=[g()],
                        help="Fetch a filed document's bytes from EDGAR Archives (verbatim; --text strips HTML)",
                        description="www.sec.gov/Archives — the body layer under the filing index "
                                    "(submissions), full-text hits (fulltext_search) and XBRL facts: "
                                    "8-K bodies, EX-99 exhibits, 10-K iXBRL. --url (a doc_url from "
                                    "us_sec_fulltext_search) or --cik + --accession; without --filename "
                                    "the submissions primaryDocument is used (older-than-recent-window "
                                    "accessions fall back to --list / explicit --filename). Older "
                                    "filings arrive SGML-wrapped (<DOCUMENT><TYPE>…<TEXT>) — the "
                                    "envelope is split and reported; modern filings are bare iXBRL. "
                                    "--list: the accession directory table (scaffold rows flagged; a "
                                    "scaffold-only dir = bogus accession, upstream_not_found).")
    f15d.add_argument("--cik", default=None, help="CIK, 1-10 digits (accepts CIK-prefixed) — with --accession")
    f15d.add_argument("--accession", default=None, help="Accession number 0001683168-20-000837 (dashes optional)")
    f15d.add_argument("--filename", default=None, help="Document filename (default: submissions primaryDocument; --list shows the candidates)")
    f15d.add_argument("--url", default=None, help="Document URL on www.sec.gov/Archives (the doc_url us_sec_fulltext_search returns) — XOR --cik/--accession")
    f15d.add_argument("--text", action="store_true", default=False,
                      help="Strip HTML to plain text (stdlib parser: script/style skipped, block tags newline)")
    f15d.add_argument("--list", dest="list_mode", action="store_true", default=False,
                      help="Directory mode: the accession's document table instead of one document's body")
    # us_sec_financial_statements slots between filing_document and form4_transactions —
    # 'file'<'fin'<'for' (0.3.85 E27; the DERA quantitative bulk under the XBRL line)
    f27b = v.add_parser("us_sec_financial_statements", parents=[g()],
                        help="One DERA Financial Statement Data Sets quarter (roster, or one CIK's fact rows)",
                        description="The SEC's quarterly financial-statement bulk (www.sec.gov/files/dera/"
                                    "data/financial-statement-data-sets/{Y}q{N}.zip, keyless, ~65MB): "
                                    "roster mode returns the sub.txt filer sheet (adsh/cik/name/sic/"
                                    "period/form/fp/fy/filed); --cik switches to facts mode — that "
                                    "filer's filing card(s) plus the num.txt fact rows joined via adsh "
                                    "(the fact file has no cik column), --tag narrows to one concept "
                                    "(e.g. Revenues). fp/fy are the FILING's fiscal labels — read fact "
                                    "periods off ddate/period. 2009q1 is the first published quarter.")
    f27b.add_argument("--quarter", required=True, help="Filing quarter, 2026q3 shape (year + 1-4; floor 2009q1)")
    f27b.add_argument("--cik", default=None, help="Facts mode: one filer CIK, 1-10 digits")
    f27b.add_argument("--tag", default=None, help="Facts mode: exact concept tag (e.g. Revenues, Assets)")
    f27b.add_argument("--form", default=None, help="Roster mode: exact form filter (e.g. 10-K)")
    f27b.add_argument("--limit", type=int, default=50, help="Rows to return (roster 1-500, facts 1-5000)")
    # us_sec_form4_transactions slots between filing_document and frames — 'fi'<'fo'<'fr' (0.3.75 E17)
    f15pre3 = v.add_parser("us_sec_form4_transactions", parents=[g()],
                           help="SEC Form 4/5 insider transactions under one CIK (ownershipDocument XML parsed)",
                           description="Forms 4/4/A/5/5/A under one CIK (issuer or insider — jointly filed): "
                                       "the ownershipDocument XML parsed to flattened transaction lines "
                                       "(date/code/shares/price/acquired-disposed/post-shares/direct-"
                                       "indirect; derivative lines carry exercise/expiration/underlying "
                                       "security). One row per transaction, owner name carried on it.")
    f15pre3.add_argument("--cik", required=True, help="CIK, 1-10 digits (accepts CIK-prefixed) — issuer or insider side both work")
    f15pre3.add_argument("--form", default="4", help="Form choice: 4 (default) / 4/A / 5 / 5/A")
    f15pre3.add_argument("--limit", type=int, default=5, help="Newest filings to parse (1-100)")
    f15c = v.add_parser("us_sec_frames", parents=[g()],
                        help="SEC cross-section: one concept × unit × frame, every filer in one shot",
                        description="data.sec.gov /api/xbrl/frames — one concept × unit × period "
                                    "cross-section (NetIncomeLoss CY2024 = 6,084 entities probed "
                                    "2026-11-17). Frames: CY<year> (annual duration), CY<year>Q<n> "
                                    "(quarter), CY<year>Q<n>I (instant). Rows verbatim: accn/cik/"
                                    "entityName/loc/start/end/val.")
    f15c.add_argument("--concept", required=True, help="Concept tag verbatim")
    f15c.add_argument("--frame", required=True, help="Period: CY2024 / CY2024Q4 / CY2024Q4I")
    f15c.add_argument("--taxonomy", default="us-gaap", help="Taxonomy segment (default us-gaap)")
    f15c.add_argument("--unit", default="USD", help="Unit segment (default USD)")
    f15c.add_argument("--limit", type=int, default=None, help="Display slice (local; the full cross-section always rides the result)")
    f15c.add_argument("--sort", choices=["val_desc", "val_asc"], default=None, help="Display sort by value (local)")
    f15 = v.add_parser("us_sec_fulltext_search", parents=[g()],
                       help="SEC filing full-text search 2001+ (EDGAR FTS)",
                       description="EDGAR full-text search: q/forms/startdt/enddt upstream-verbatim; a single date end is auto-completed (silently ignored upstream), dateRange=custom always two-ended; total_relation gte = capped at 10k. "
                                   "--census: the full-window sweep (bisection until every leaf window is exact, all pages harvested, adsh-deduped) — the plain mode returns ONE 100-hit page and post-filtering it systematically undercounts; "
                                   "quoted predicates (company:\"X\") are NOT server-side field filters — entity scoping is --census-entity's local post-filter")
    f15.add_argument("--q", required=True, help="Query term (upstream param: q; EDGAR FTS syntax)")
    f15.add_argument("--forms", default=None, help="Form-type filter (upstream param: forms; e.g. 8-K,10-K)")
    f15.add_argument("--startdt", default=None, help="Start date YYYY-MM-DD (upstream param: startdt; single end auto-completed to 2001-01-01)")
    f15.add_argument("--enddt", default=None, help="End date YYYY-MM-DD (upstream param: enddt; single end auto-completed to today)")
    f15.add_argument("--limit", type=int, default=10, help="Rows to return (client-side slice of the 100-hit page; ≤100)")
    f15.add_argument("--census", action="store_true", default=False,
                     help="Full-window census: bisection until every leaf window exact, all pages harvested, _id/adsh deduped (filings_total = the true count the 100-hit page undercounts)")
    f15.add_argument("--census-entity", dest="census_entity", default=None,
                     help="Local entity post-filter (case-insensitive whole-word match over display names — \"IREN\" never hits \"Siren\"/\"DirectIrene\") — rides ONLY with --census; the upstream does not parse company:\"...\" as a field filter")
    f15.add_argument("--census-max-requests", dest="census_max_requests", type=int, default=400,
                     help="Census request budget (default 400; exhaustion raises usage_error with progress — the 5 rps politeness cap makes large budgets slow)")
    # deprecated alias parsers (help suppressed — never advertised; root cli's _FLAT_ALIAS warns
    # to stderr and reroutes; the order/help gates exclude them by name; removal slated 0.4.x)
    f15_alias = v.add_parser("sec_fulltext_search", parents=[g()], help=argparse.SUPPRESS,
                             description="DEPRECATED alias of us_sec_fulltext_search (removal slated 0.4.x)")
    f15_alias.add_argument("--q", required=True)
    f15_alias.add_argument("--forms", default=None)
    f15_alias.add_argument("--startdt", default=None)
    f15_alias.add_argument("--enddt", default=None)
    f15_alias.add_argument("--limit", type=int, default=10)
    f15_alias.add_argument("--census", action="store_true", default=False)
    f15_alias.add_argument("--census-entity", dest="census_entity", default=None)
    f15_alias.add_argument("--census-max-requests", dest="census_max_requests", type=int, default=400)
    f16 = v.add_parser("us_sec_submissions", parents=[g()],
                       help="SEC CIK→registrant card (data.sec.gov submissions)",
                       description="Registrant identity card: legal/former names, tickers·exchanges, EIN, SIC, filing totals (accepts bare/zero-padded/CIK-prefixed input)")
    f16.add_argument("--cik", required=True, help="CIK, 1-10 digits (upstream path param: CIK{cik10}.json)")
    f16_alias = v.add_parser("sec_submissions", parents=[g()], help=argparse.SUPPRESS,
                             description="DEPRECATED alias of us_sec_submissions (removal slated 0.4.x)")
    f16_alias.add_argument("--cik", required=True)
    f16b = v.add_parser("us_sec_tickers", parents=[g()],
                        help="SEC ticker↔CIK directory (10,404 rows; exactly one selector)",
                        description="www.sec.gov /files/company_tickers.json — the reverse-lookup "
                                    "face the submissions card lacks (it only takes CIK input). "
                                    "--ticker exact (case-insensitive) / --name title substring / "
                                    "--cik reverse (all tickers of one registrant — share classes "
                                    "share a CIK: 10,404 rows resolve to 7,997 CIKs, probed "
                                    "2026-11-17). Row keys renamed cik_str→cik, rest verbatim.")
    f16b.add_argument("--ticker", default=None, help="Exact ticker (case-insensitive, e.g. AAPL)")
    f16b.add_argument("--name", default=None, help="Title substring (case-insensitive, e.g. 'bank holding')")
    f16b.add_argument("--cik", default=None, help="Reverse: all tickers of one CIK (1-10 digits)")
    f18 = v.add_parser("usaspending_spending_by_award", parents=[g()],
                      help="US federal awards by recipient (USAspending spending_by_award POST)",
                      description="Federal contracts/grants: recipient name (array upstream, scalar auto-wrapped); award-type codes, time window (single end auto-completed), fields all upstream-verbatim")
    f18.add_argument("--recipient-search-text", dest="recipient_search_text", required=True,
                    help="Recipient name (upstream param: recipient_search_text; array semantics — scalar auto-wrapped)")
    f18.add_argument("--award-type-codes", dest="award_type_codes", default=None,
                    help="Comma list (upstream param: award_type_codes; default A,B,C,D contracts — grants 02/03 etc.)")
    f18.add_argument("--start-date", dest="start_date", default=None,
                    help="Window start YYYY-MM-DD (upstream param: time_period[].start_date; single end auto-completed)")
    f18.add_argument("--end-date", dest="end_date", default=None,
                    help="Window end YYYY-MM-DD (upstream param: time_period[].end_date; single end auto-completed)")
    f18.add_argument("--fields", default=None, help="Comma list of columns (upstream param: fields; default 6 columns)")
    f18.add_argument("--limit", type=int, default=10, help="Rows per page (upstream param: limit; 1-100, default 10)")
    f18.add_argument("--page", type=int, default=1, help="Page number (upstream param: page; walk while has_more)")
    f18.add_argument("--subawards", action=argparse.BooleanOptionalAction, default=False,
                    help="Include subawards (upstream param: subawards; default off)")
    f19 = v.add_parser("vies_vat", parents=[g()],
                      help="EU VAT number check (VIES; INVALID is a valid answer)",
                      description="Official EU VAT validation: member-state prefixed number; INVALID → ok:true with valid=false; '---' masking → null (not missing data)")
    f19.add_argument("--vat", required=True, help="VAT with member-state prefix (upstream path: /ms/{cc}/vat/{number}; e.g. DE811907980)")
    # 0.3.48 second half (dictionary slot: wa_doh after vies_vat — the company tail; 'vi' < 'wa') ——
    f_wa = v.add_parser("wa_doh_credentials", parents=[g()],
                        help="Washington DoH health-care provider credentials (data.wa.gov Socrata qxh8-f4bd; keyless)",
                        description="2,468,860-row corpus, daily refresh — credentialnumber hard "
                                    "key (registrar grammar 'RN.RN.61687583.MSL'), practitioner "
                                    "names, credentialtype (Registered Nurse License 377,103 / …) "
                                    "x status (Active 564,934 / Expired 1,518,554 / …), "
                                    "firstissuedate/lastissuedate/expirationdate three-axis date "
                                    "family. **birthyear column stripped from every row — PII "
                                    "red line (birth year + full name stays out of the face; "
                                    "names in a public register are collectable, no_brreg roller "
                                    "precedent)**. SoQL verbatim channel — no total echo, none faked.")
    f_wa.add_argument("--where", default=None,
                      help="Raw SoQL filter (upstream param: $where; e.g. \"credentialtype='Physician And Surgeon License' and status='Active'\")")
    f_wa.add_argument("--limit", type=int, default=20,
                      help="Rows to return (upstream param: $limit; 1-500 politeness cap, default 20)")
    f_wa.add_argument("--offset", type=int, default=0,
                      help="Row offset (upstream param: $offset; >=0)")
    f_wa.add_argument("--order", default=None,
                      help="Sort column [ASC|DESC] (upstream param: $order; rejects NULLS — e.g. expirationdate ASC)")
    # —— 0.3.121 E55 Workday tenant career sites (dictionary slot: wa_doh_credentials < workday_job <
    # workday_jobs < workday_sites — the new company tail; 'wa' < 'wo'; parsers register in FLAT order). THE SITE-ALLOW LAW: every call
    # reads the tenant's robots.txt first and serves only a site it Allows under User-agent: * — a
    # refused site is refused locally, no request is sent. tenant = <name>.wd<N>, the host of the
    # employer's career site; no central directory (the greenhouse board-token convention); GLOBAL ——
    f_wd1 = v.add_parser("workday_job", parents=[g()],
                         help="One Workday posting's detail: requisition id, ISO posting date, full description (robots-gated like workday_jobs)",
                         description="One Workday posting's detail — title, requisition id, location, "
                                     "country, THE TWO-DATE LAW (start_date is the ISO posting date; the list "
                                     "row's posted_on is human-relative text), whether applications are open, "
                                     "the official URL and the full description HTML verbatim. THE SITE-ALLOW "
                                     "LAW applies as on workday_jobs. path = a row's external_path from "
                                     "workday_jobs. The application-form plumbing keys upstream carries are "
                                     "not projected.")
    f_wd1.add_argument("--tenant", required=True,
                       help="Workday tenant id <name>.wd<N> (e.g. capitalone.wd12, toyota.wd503)")
    f_wd1.add_argument("--path", required=True,
                       help="A row's external_path from workday_jobs (e.g. /job/Plano-TX/Associate--Tech-Operations---Knowledge-Management_R1008137-1)")
    f_wd1.add_argument("--site", default=None,
                       help="Career-site name the tenant's robots.txt Allows (default = the site when the tenant Allows exactly one)")
    f_wdj = v.add_parser("workday_jobs", parents=[g()],
                         help="One page of a Workday career site's job postings (limit 1-20; robots-gated: only a site the tenant Allows is served)",
                         description="One page of a Workday career site's postings — the CXS JSON door "
                                     "behind the career-site page (limit 1-20: upstream answers 400 above "
                                     "20, so page with offset; total is the site's count for the query). THE "
                                     "SITE-ALLOW LAW: the tenant's robots.txt is read first and only a site it "
                                     "Allows under User-agent: * is served — a refused site is refused "
                                     "locally, no request sent; site may be omitted when the tenant Allows "
                                     "exactly one site. --q is upstream's free-text search (it matches "
                                     "descriptions too); --facet name=id takes the ids from this face's own "
                                     "facets[] — the employer-maintained categories with their counts. Row: "
                                     "title x location x time type x posted_on (human-relative text; the ISO "
                                     "date lives in workday_job) x the official job URL.")
    f_wdj.add_argument("--tenant", required=True,
                       help="Workday tenant id <name>.wd<N> (e.g. capitalone.wd12, toyota.wd503)")
    f_wdj.add_argument("--site", default=None,
                       help="Career-site name the tenant's robots.txt Allows (e.g. Capital_One; default = the site when the tenant Allows exactly one)")
    f_wdj.add_argument("--q", default=None, help="Free-text search (upstream param: searchText; matches descriptions too)")
    f_wdj.add_argument("--facet", action="append", default=None, metavar="NAME=ID",
                       help="Facet filter, repeatable (upstream param: appliedFacets; ids come from this face's facets[])")
    f_wdj.add_argument("--limit", type=int, default=20, help="Rows per page (upstream param: limit; 1-20 hard wall, default 20)")
    f_wdj.add_argument("--offset", type=int, default=0, help="Page offset (upstream param: offset; >=0)")
    f_wds = v.add_parser("workday_sites", parents=[g()],
                         help="Which career sites of a Workday tenant its robots.txt opens to crawlers (robots.txt read only; the site-allow gate as a face)",
                         description="THE SITE-ALLOW LAW as a face: reads the tenant's robots.txt only — "
                                     "never a job request — and lists every career site the tenant names "
                                     "with the rule that decides it (Allow / Disallow / no rule) and the "
                                     "sitemap published for it. The step before workday_jobs / workday_job: "
                                     "a site refused here is refused there too, locally. tenant = "
                                     "<name>.wd<N>, the host of the employer's career site "
                                     "(capitalone.wd12, toyota.wd503 — read it off the employer's own "
                                     "careers page). Some tenants answer a Cloudflare challenge to "
                                     "automated clients: their robots.txt is unreadable, the face says so, "
                                     "and nothing is served (a challenge is never solved or bypassed).")
    f_wds.add_argument("--tenant", required=True,
                       help="Workday tenant id <name>.wd<N> (the host name.wdN.myworkdayjobs.com, e.g. capitalone.wd12 or toyota.wd503)")
    # —— 0.3.3 European country registry realtime faces (CH Zefix / NO Brreg / FI YTJ) ——

FLAT = {
    # company 0.2.0 flat panel (upstream params under original names + our defaults; the lambda only ferries names across namespaces)
    # 0.3.70 E12 AT/AU exchange universes (the new FLAT head — at_wiener_borse_listed < au_asx_listed < br_bacen)
    # 0.3.121 E55 Ashby job board (the new FLAT head: ashby_jobs < at_wiener_borse_listed)
    "ashby_jobs": lambda a: {"org": a.org, "compensation": a.compensation, "content": a.content},
    "at_wiener_borse_listed": lambda a: {"segment": a.segment, "code": a.code, "isin": a.isin,
                                         "name": a.name},
    "au_asx_listed": lambda a: {"code": a.code, "name": a.name, "gics": a.gics,
                                "limit": a.limit},
    # 0.3.38 BR BACEN Olinda registers batch (dictionary slot: br_bacen at the FLAT head, before ch)
    "br_bacen_branches": lambda a: {"if_name": a.if_name, "agency": a.agency, "compe": a.compe,
                                    "uf": a.uf, "cnpj_root": a.cnpj_root, "limit": a.limit},
    "br_bacen_dasfn": lambda a: {"cnpj": a.cnpj, "name": a.name, "api": a.api,
                                 "recurso": a.recurso, "limit": a.limit},
    "br_bacen_domains": lambda a: {"domain": a.dominio, "name": a.name, "tipo": a.tipo,
                                   "conglomerado": a.conglomerado, "limit": a.limit},
    "br_bacen_institutions": lambda a: {"name": a.name, "family": a.family, "segmento": a.segmento,
                                        "uf": a.uf, "cnpj_root": a.cnpj_root, "limit": a.limit},
    # 0.3.60 BR BNDES financing operations (dictionary slot: br_bndes between br_bacen and ca_ccaa)
    "br_bndes_financiamento": lambda a: {"name": a.name, "uf": a.uf, "natureza": a.natureza,
                                         "ano": a.ano, "municipio": a.municipio,
                                         "rows": a.rows, "start": a.start, "facet": a.facet},
    # 0.3.43 CA OSB CCAA restructuring roster (dictionary slot: ca_osb between br_bacen and ch_zefix)
    "ca_ccaa_records": lambda a: {"name": a.name, "province": a.province, "monitor": a.monitor,
                                  "osb": a.osb, "limit": a.limit},
    # 0.3.71 E13 CSE universe + issuer card (slot: ca_ccaa_records < ca_cse_company < ca_cse_listed < ch_six_fqs_search)
    "ca_cse_company": lambda a: {"symbol": a.symbol},
    "ca_cse_listed": lambda a: {"symbol": a.symbol, "name": a.name, "sector": a.sector,
                                "status": a.status, "security_type": a.security_type,
                                "tier": a.tier, "limit": a.limit},
    # 0.3.78 E21 TMX Canada directory + GraphQL gateway (slot: ca_cse_listed < ca_tmx_* < ch_six_fqs_search)
    "ca_tmx_company_profile": lambda a: {"symbol": a.symbol},
    "ca_tmx_delisted": lambda a: {"exchange": a.exchange},
    "ca_tmx_directory_search": lambda a: {"exchange": a.exchange, "q": a.q},
    "ca_tmx_dividends": lambda a: {"symbol": a.symbol, "page": a.page, "batch": a.batch},
    "ca_tmx_filings": lambda a: {"symbol": a.symbol, "limit": a.limit},
    "ca_tmx_index_constituents": lambda a: {"index_symbol": a.index_symbol},
    "ca_tmx_insider_activities": lambda a: {"symbol": a.symbol},
    "ca_tmx_insider_transactions": lambda a: {"symbol": a.symbol, "month_duration": a.month_duration},
    "ca_tmx_instrument_search": lambda a: {"keywords": a.keywords},
    "ca_tmx_recent_listings": lambda a: {"exchange": a.exchange},
    "ca_tmx_short_interest": lambda a: {"symbol": a.symbol},
    "ca_tmx_suspended": lambda a: {"exchange": a.exchange},
    "ca_tmx_wsh_events": lambda a: {"symbol": a.symbol},
    # 0.3.68 E10 developed-economy exchange faces (six)
    "ch_six_fqs_search": lambda a: {"segment": a.segment, "columns": a.columns,
                                    "order_by": a.order_by, "page": a.page, "pagesize": a.pagesize},
    # 0.3.72 E14 SIX official notices v2 (ch_six_notice_detail < ch_six_official_notices < ch_zefix_firm)
    "ch_six_notice_detail": lambda a: {"notice_id": a.notice_id},
    "ch_six_official_notices": lambda a: {"from_date": a.from_date, "to_date": a.to_date,
                                          "notice_type": a.notice_type, "issuer": a.issuer,
                                          "page": a.page, "limit": a.limit},
    "ch_zefix_firm": lambda a: {"ehraid": a.ehraid},
    # 0.3.3 European country registry realtime faces (five)
    "ch_zefix_firm_search": lambda a: {"name": a.name, "max_entries": a.max_entries, "offset": a.offset},
    # 0.3.49 US city-license Socrata trio (dictionary slot: chi_bacp between ch_zefix_firm_search and co_rues)
    "chi_bacp_licenses": lambda a: {"where": a.where, "limit": a.limit, "offset": a.offset,
                                    "order": a.order},
    # 0.3.11 CO RUES + KR hometax dual-country batch
    "co_rues_companies": lambda a: {"where": a.where, "limit": a.limit, "offset": a.offset,
                          "order": a.order},
    # 0.3.32 CZ ARES economic-entities register batch
    "cz_ares_ekonomicke_subjekty": lambda a: {"ico": a.ico},
    "cz_ares_ekonomicke_subjekty_vyhledat": lambda a: {"obchodni_jmeno": a.obchodni_jmeno,
                                          "pocet": a.pocet, "start": a.start},
    # 0.3.79 E22 DE Frankfurt universe + EQS disclosure wire (slot: cz_ares_vyhledat <
    # de_bf_* < de_eqs_* < de_inso_register_lookup)
    "de_bf_criteria": lambda a: {"section": a.section},
    "de_bf_equity_universe": lambda a: {"offset": a.offset, "limit": a.limit, "index": a.index},
    "de_bf_etp_universe": lambda a: {"offset": a.offset, "limit": a.limit},
    "de_bf_index_ranking": lambda a: {"index": a.index, "mic": a.mic, "limit": a.limit},
    "de_eqs_article": lambda a: {"url": a.url, "category": a.category, "slug": a.slug,
                                 "news_uuid": a.news_uuid},
    "de_eqs_company_feed": lambda a: {"slug": a.slug, "company_uuid": a.company_uuid},
    "de_eqs_latest": lambda a: {},
    "de_eqs_search": lambda a: {"q": a.q, "searchtype": a.searchtype, "page": a.page},
    # 0.3.41 DE federal insolvency announcements (dictionary slot: de_inso between cz_ares and fdic)
    "de_inso_register_lookup": lambda a: {"register_court": a.register_court,
                                          "register_type": a.register_type,
                                          "register_number": a.register_number,
                                          "date_from": a.date_from, "date_to": a.date_to,
                                          "limit": a.limit},
    "de_inso_search": lambda a: {"state": a.state, "subject": a.subject,
                                 "date_from": a.date_from, "date_to": a.date_to,
                                 "name": a.name, "first_name": a.first_name,
                                 "seat": a.seat, "az": a.az, "limit": a.limit},
    # 0.3.56 DE Unternehmensregister live search (slot: de_inso_search < de_register_search < es_borme_day)
    "de_register_search": lambda a: {"name": a.name, "q": a.q, "offset": a.offset},
    # 0.3.73 E15 Deutsche Börse T7 universe + Newsboard (slot: de_register_search < de_xetra_instruments
    # < de_xetra_newsboard < de_xetra_newsboard_search < es_borme_day)
    "de_xetra_instruments": lambda a: {"venue": a.venue, "instrument_type": a.instrument_type,
                                       "pag": a.pag, "isin": a.isin, "limit": a.limit},
    "de_xetra_newsboard": lambda a: {"venue": a.venue, "event_type": a.event_type,
                                     "isin": a.isin, "limit": a.limit},
    "de_xetra_newsboard_search": lambda a: {"query": a.query, "page": a.page, "limit": a.limit},
    # 0.3.80 E23 DK short positions (slot: de_xetra_* < dk_ft_short_positions < es_borme_day — 'de'<'dk'<'es')
    "dk_ft_short_positions": lambda a: {"offset": a.offset, "limit": a.limit, "holder": a.holder,
                                        "isin": a.isin, "status": a.status},
    "es_borme_day": lambda a: {"date": a.date, "kind": a.kind, "limit": a.limit},
    "es_borme_notice": lambda a: {"notice_id": a.id, "name": a.name, "order": a.order,
                                  "limit": a.limit},
    "es_cnmv_entities": lambda a: {"category": a.category, "name": a.name, "nif": a.nif,
                                   "numero": a.numero, "limit": a.limit},
    # 0.3.57 ES OEPM BOPI index (slot: es_cnmv_entities < es_oepm_bopi < eu_eiopa_iorps)
    "es_oepm_bopi": lambda a: {"tomo": a.tomo, "date": a.date},
    # 0.3.59 EU EIOPA IORP register (slot: es_oepm_bopi < eu_eiopa_iorps < fdic_failures)
    "eu_eiopa_iorps": lambda a: {"limit": a.limit, "page": a.page},
    # 0.3.74 E16 ESEF register (slot: eu_eiopa_iorps < eu_esef_facts < eu_esef_filings < eu_euronext_instrument_search)
    "eu_esef_facts": lambda a: {"filing_id": a.filing_id, "lei": a.lei, "period_end": a.period_end,
                                "concept": a.concept, "all_periods": a.all_periods,
                                "annual_only": not a.include_interim,
                                "include_dimensions": a.include_dimensions,
                                "include_text": a.include_text, "limit": a.limit},
    "eu_esef_filings": lambda a: {"lei": a.lei, "name": a.name, "country": a.country,
                                  "period_end": a.period_end, "period_from": a.period_from,
                                  "period_to": a.period_to, "added_from": a.added_from,
                                  "added_to": a.added_to, "fxo_id": a.fxo_id, "sort": a.sort,
                                  "order": a.order, "page": a.page, "limit": a.limit},
    "eu_euronext_instrument_search": lambda a: {"q": a.q},
    # 0.3.58 FDIC BankFind siblings (dictionary order: fdic_failures < fdic_financials < fdic_history < fdic_institutions < fdic_locations)
    "fdic_failures": lambda a: {"filters": a.filters, "fields": a.fields, "limit": a.limit,
                                "offset": a.offset, "sort_by": a.sort_by, "sort_order": a.sort_order},
    "fdic_financials": lambda a: {"filters": a.filters, "fields": a.fields, "limit": a.limit,
                                  "offset": a.offset, "sort_by": a.sort_by, "sort_order": a.sort_order},
    "fdic_history": lambda a: {"filters": a.filters, "fields": a.fields, "limit": a.limit,
                               "offset": a.offset, "sort_by": a.sort_by, "sort_order": a.sort_order},
    "fdic_institutions": lambda a: {"search": a.search, "filters": a.filters,
                            "limit": a.limit},
    "fdic_locations": lambda a: {"filters": a.filters, "fields": a.fields, "limit": a.limit,
                                 "offset": a.offset, "sort_by": a.sort_by, "sort_order": a.sort_order},
    "fi_finsa_short_positions": lambda a: {"scope": a.scope, "offset": a.offset, "limit": a.limit},
    "fi_ytj_companies": lambda a: {"name": a.name, "business_id": a.business_id},
    # 0.3.58 FR INPI ratios pair (slot: fi_ytj_companies < fr_inpi_ratios < fr_inpi_ratios_sectors < fr_recherche_search)
    "fr_inpi_ratios": lambda a: {"siren": a.siren, "type_bilan": a.type_bilan,
                                 "confidentiality": a.confidentiality, "date_cloture": a.date_cloture,
                                 "limit": a.limit, "offset": a.offset},
    "fr_inpi_ratios_sectors": lambda a: {"classe_naf": a.classe_naf, "classe_ca": a.classe_ca,
                                         "exercice": a.exercice, "limit": a.limit, "offset": a.offset},
    "fr_recherche_search": lambda a: {"q": a.q, "page": a.page, "per_page": a.per_page,
                            "etat_administratif": a.etat_administratif},
    # 0.3.53 FR Regafi ACPR pair (slot: fr_recherche_search < fr_regafi_authorisations < fr_regafi_entities < gb_*)
    "fr_regafi_authorisations": lambda a: {"id_referentiel": a.id_referentiel,
                                           "categorie": a.categorie, "nature": a.nature,
                                           "situation": a.situation, "limit": a.limit,
                                           "offset": a.offset},
    "fr_regafi_entities": lambda a: {"siren": a.siren, "lei": a.lei, "categorie": a.categorie,
                                     "pays": a.pays, "q": a.q, "limit": a.limit,
                                     "offset": a.offset},
    "gb_contracts_finder_published_notices": lambda a: {"name": a.name, "published_from": a.published_from,
                                      "published_to": a.published_to, "stages": a.stages,
                                      "limit": a.limit, "cursor": a.cursor},
    # 0.3.74 E16 FCA data-API family (slot: gb_contracts_finder_published_notices < gb_fca_firds_search <
    # gb_fca_nsm_search < gb_fca_official_list < gb_fca_official_list_activity < gb_fts_release_packages)
    "gb_fca_firds_search": lambda a: {"fininstrmgnlattrbts_id": a.fininstrmgnlattrbts_id,
                                      "tradgvnrltdattrbts_id": a.tradgvnrltdattrbts_id,
                                      "isin_sngl_noindx": a.isin_sngl_noindx, "isin_bskt": a.isin_bskt,
                                      "issr": a.issr,
                                      "fininstrmgnlattrbts_clssfctntp": a.fininstrmgnlattrbts_clssfctntp,
                                      "keyword": a.keyword, "active_only": not a.include_inactive,
                                      "date_field": a.date_field, "from_date": a.from_date,
                                      "to_date": a.to_date, "sort": a.sort, "order": a.order,
                                      "offset": a.offset, "limit": a.limit},
    "gb_fca_nsm_search": lambda a: {"lei": a.lei, "company": a.company, "text": a.text,
                                    "text_mode": a.text_mode, "types": a.type, "sources": a.source,
                                    "formats": a.document_format, "tag_esef": a.tag_esef,
                                    "date_field": a.date_field, "from_date": a.from_date,
                                    "to_date": a.to_date, "sort": a.sort, "order": a.order,
                                    "offset": a.offset, "limit": a.limit},
    "gb_fca_official_list": lambda a: {"listing_category": a.listing_category, "lei": a.lei,
                                       "security_isin": a.security_isin, "text": a.text,
                                       "from_date": a.from_date, "to_date": a.to_date,
                                       "sort": a.sort, "order": a.order, "offset": a.offset,
                                       "limit": a.limit},
    "gb_fca_official_list_activity": lambda a: {"security_activity": a.security_activity,
                                                "from_date": a.from_date, "to_date": a.to_date,
                                                "sort": a.sort, "order": a.order,
                                                "offset": a.offset, "limit": a.limit},
    "gb_fts_release_packages": lambda a: {"name": a.name, "stages": a.stages, "limit": a.limit,
                                 "cursor": a.cursor, "updated_from": a.updated_from,
                                 "updated_to": a.updated_to},
    # 0.3.76 E18 LSE exchange universe (slot: gb_fts_release_packages < gb_lse_* < gg_gfsc_* —
    # 'fts'<'lse'; the ten faces in dictionary order: bond < fundamentals < index < issuer_address
    # < issuer_profile < ric < rns_archive < rns_article < security_master < universe)
    "gb_lse_bond_details": lambda a: {"tidm": a.tidm},
    "gb_lse_fundamentals": lambda a: {"ric": a.ric},
    "gb_lse_index_membership": lambda a: {"tidm": a.tidm},
    "gb_lse_issuer_address": lambda a: {"issuer_code": a.issuer_code},
    "gb_lse_issuer_profile": lambda a: {"code": a.code},
    "gb_lse_ric_lookup": lambda a: {"tidm": a.tidm},
    "gb_lse_rns_archive": lambda a: {"month": a.month, "category": a.category, "limit": a.limit},
    "gb_lse_rns_article": lambda a: {"url": a.url},
    "gb_lse_security_master": lambda a: {"tidm": a.tidm},
    "gb_lse_universe": lambda a: {"book": a.book, "limit": a.limit},
    # 0.3.33 offshore Channel-Islands registers batch
    "gg_gfsc_registered_businesses": lambda a: {"name": a.name, "category": a.category,
                                                "ref": a.ref, "limit": a.limit},
    "gg_gfsc_regulated_entities": lambda a: {"name": a.name, "licence": a.licence,
                                             "status": a.status, "surrendered": a.surrendered,
                                             "ref": a.ref, "limit": a.limit},
    "gleif_direct_parent": lambda a: {"lei": a.lei},
    "gleif_lei_records": lambda a: {"lei": a.lei},
    "gleif_lei_records_search": lambda a: {"filter_entity_legal_name": a.filter_entity_legal_name,
                                           "page_size": a.page_size,
                                           "filter_entity_jurisdiction": a.filter_entity_jurisdiction,
                                           "filter_entity_status": a.filter_entity_status,
                                           "page_number": a.page_number},
    "gleif_ultimate_parent": lambda a: {"lei": a.lei},
    # 0.3.95 E32 ATS (slot: gleif_* < greenhouse_jobs < hk_hkex_securities — 'l'<'r')
    "greenhouse_jobs": lambda a: {"board": a.board, "content": a.content},
    # 0.3.70 E12 HKEX deep (slot: gleif_* < hk_hkex_securities < hk_hkexnews_{document,search}
    # < in_sebi_* — "_" (0x5F) sorts before "n" (0x6E): hk_hkex_securities < hk_hkexn…)
    "hk_hkex_securities": lambda a: {"code": a.code, "name": a.name, "category": a.category,
                                      "sub_category": a.sub_category, "limit": a.limit},
    # 0.3.71 E13 HKEX DI (slot: hk_hkex_securities < hk_hkexdi_{corp_list,form,ir_summaries} < hk_hkexnews_document)
    "hk_hkexdi_corp_list": lambda a: {"stock_code": a.stock_code, "list_code": a.list,
                                      "from_date": a.from_date, "to_date": a.to_date, "pg": a.pg},
    "hk_hkexdi_form": lambda a: {"fn": a.fn},
    "hk_hkexdi_ir_summaries": lambda a: {"pg": a.pg, "stock_code": a.stock_code},
    "hk_hkexnews_document": lambda a: {"url": a.url, "link": a.link},
    "hk_hkexnews_search": lambda a: {"stock": a.stock, "title": a.title, "codebook": a.codebook,
                                      "market": a.market, "from_date": a.from_date,
                                      "to_date": a.to_date, "t1": a.t1, "t2": a.t2, "t2g": a.t2g,
                                      "document_type": a.document_type,
                                      "row_range": a.row_range, "first": a.first},
    # 0.3.35 IN SEBI registers batch
    "hk_sfc_short_positions": lambda a: {"date": a.date, "offset": a.offset, "limit": a.limit,
                                         "stock_code": a.stock_code},
    "ie_cbi_short_positions": lambda a: {"scope": a.scope, "offset": a.offset, "limit": a.limit,
                                         "holder": a.holder, "isin": a.isin},
    "ie_cro_companies": lambda a: {"q": a.q, "status": a.status, "limit": a.limit,
                                   "offset": a.offset, "count": a.count},
    "ie_jobsireland_job": lambda a: {"id": a.id},
    "ie_jobsireland_jobs": lambda a: {"page": a.page},
    "in_sebi_default_brokers": lambda a: {},
    "in_sebi_intermediaries": lambda a: {"category": a.category, "search": a.search,
                                         "regno": a.regno},
    "it_borsa_quote": lambda a: {"isin": a.isin, "mic": a.mic},
    "je_jfsc_regulated_entities": lambda a: {"keyword": a.keyword, "page_size": a.page_size,
                                             "page": a.page},
    # 0.3.56 J-PlatPat IP search, part 1 (slot: jp_design_search < jp_fsa_licensed)
    "jp_design_search": lambda a: {"q": a.q, "year": a.year, "year_sign": a.year_sign},
    # 0.3.42 JP FSA licensed/registered institution farm (dictionary slot: jp_fsa between je_jfsc and kz_gbd)
    "jp_fsa_licensed": lambda a: {"category": a.category, "name": a.name, "jcn": a.jcn,
                                  "limit": a.limit},
    "jp_jpx_stock_detail": lambda a: {"qcode": a.qcode},
    "jp_jpx_stock_list": lambda a: {"section": a.section, "page": a.page, "maxdisp": a.maxdisp},
    # 0.3.56 J-PlatPat IP search, part 2 (slot: jp_fsa_licensed < jp_{patent,trademark}_search < kr_hometax)
    "jp_patent_search": lambda a: {"q": a.q, "year": a.year, "year_sign": a.year_sign},
    "jp_trademark_search": lambda a: {"q": a.q, "year": a.year, "year_sign": a.year_sign},
    "kr_hometax_biz_status": lambda a: {"biz_no": a.biz_no},
    # 0.3.56 KIPRIS domestic patent search (slot: kr_hometax_biz_status < kr_kipris_patents < kz_gbd_ul_companies)
    "kr_kipris_patents": lambda a: {"q": a.q, "page": a.page, "page_size": a.page_size},
    # 0.3.73 E15 KRX Global universe + indices (slot: kr_kipris_patents < kr_krx_indices < kr_krx_listed
    # < kz_gbd_ul_companies — 'i'<'l')
    "kr_krx_indices": lambda a: {},
    "kr_krx_listed": lambda a: {"board": a.board, "industry": a.industry, "limit": a.limit},
    # 0.3.34 KZ GBD_UL master register batch
    "kz_gbd_ul_companies": lambda a: {"text": a.text, "page": a.page, "count": a.count},
    # 0.3.49 US city-license trio (dictionary slot: lacity between kz_gbd_ul and no_brreg — 'k'<'l'<'n')
    "lacity_registrations": lambda a: {"where": a.where, "limit": a.limit, "offset": a.offset,
                                       "order": a.order},
    # 0.3.95 E32 ATS (slot: lacity_registrations < lever_postings < lu_luxse_* — 'a'<'e'<'u')
    "lever_postings": lambda a: {"company": a.company, "content": a.content},
    # 0.3.83 E26 LuxSE registers (dictionary slot: lacity_registrations < lu_luxse_* <
    # nasdaq_nordic_company_details — 'a'<'u'<'n'; six faces in dictionary order:
    # indices < issuer_detail < issuers < programmes < securities < security_detail)
    "lu_luxse_indices": lambda a: {"offset": a.offset, "limit": a.limit},
    "lu_luxse_issuer_detail": lambda a: {"slug": a.slug, "issuer_id": a.issuer_id},
    "lu_luxse_issuers": lambda a: {"offset": a.offset, "limit": a.limit},
    "lu_luxse_programmes": lambda a: {"offset": a.offset, "limit": a.limit},
    "lu_luxse_securities": lambda a: {"page": a.page, "isin": a.isin, "offset": a.offset,
                                      "limit": a.limit},
    "lu_luxse_security_detail": lambda a: {"isin": a.isin, "security_id": a.security_id},
    # 0.3.77 E20 Nasdaq Nordic exchange family (dictionary slot: lacity_registrations <
    # nasdaq_nordic_* < no_brreg_enheter — 'l'<'n'; ALL ops transport='curl' — the first
    # load-bearing curl-channel batch, the JA3 gate blocks python TLS while curl passes;
    # ten faces in dictionary order: company_details < etf < fundamentals < index_members
    # < indexes < instrument_info < instrument_summary < lookup < trading_halt < universe)
    "nasdaq_nordic_company_details": lambda a: {"instrument_id": a.instrument_id},
    "nasdaq_nordic_etf": lambda a: {},
    "nasdaq_nordic_fundamentals": lambda a: {"instrument_id": a.instrument_id},
    "nasdaq_nordic_index_members": lambda a: {"index_id": a.index_id},
    "nasdaq_nordic_indexes": lambda a: {},
    "nasdaq_nordic_instrument_info": lambda a: {"instrument_id": a.instrument_id},
    "nasdaq_nordic_instrument_summary": lambda a: {"instrument_id": a.instrument_id},
    "nasdaq_nordic_lookup": lambda a: {"q": a.q},
    "nasdaq_nordic_trading_halt": lambda a: {},
    "nasdaq_nordic_universe": lambda a: {"category": a.category, "segment": a.segment,
                                         "market": a.market},
    "nl_afm_directors_dealings": lambda a: {"offset": a.offset, "limit": a.limit, "issuer": a.issuer},
    "nl_afm_short_positions": lambda a: {"scope": a.scope, "offset": a.offset, "limit": a.limit,
                                         "holder": a.holder, "isin": a.isin},
    "nl_afm_substantial_holdings": lambda a: {"offset": a.offset, "limit": a.limit, "kvk": a.kvk,
                                              "issuer": a.issuer},
    "no_brreg_enheter": lambda a: {"navn": a.navn, "organisasjonsnummer": a.organisasjonsnummer,
                          "page": a.page, "size": a.size},
    "no_brreg_roller": lambda a: {"organisasjonsnummer": a.organisasjonsnummer},
    "no_nav_arbeidsplassen_jobs": lambda a: {"q": a.q, "from_": a.from_},
    "no_ssr_short_positions": lambda a: {"form": a.form, "offset": a.offset, "limit": a.limit,
                                         "holder": a.holder, "isin": a.isin},
    # 0.3.49 US city-license trio (dictionary slot: nyc_dcwp between no_brreg_roller and nzco — 'o'<'y'<'z')
    "nyc_dcwp_licenses": lambda a: {"where": a.where, "limit": a.limit, "offset": a.offset,
                                    "order": a.order},
    # 0.3.72 E14 NZX SSR faces (nyc_dcwp_licenses < nz_nzx_announcements < nz_nzx_company
    # < nz_nzx_listed < nzco_companies — 'y'<'z', '_'<'c')
    "nz_nzx_announcements": lambda a: {"board": a.board, "code": a.code, "type": a.type,
                                       "price_sensitive": None if a.price_sensitive is None
                                       else a.price_sensitive == "true", "limit": a.limit},
    "nz_nzx_company": lambda a: {"code": a.code},
    "nz_nzx_listed": lambda a: {"board": a.board, "code": a.code, "name": a.name,
                                "security_class": a.security_class, "category": a.category,
                                "quotes": a.quotes, "limit": a.limit},
    "nzco_companies": lambda a: {"q": a.q, "entity_types": a.entity_types,
                                 "start": a.start, "limit": a.limit},
    "nzco_directors": lambda a: {"company_number": a.company_number},
    # 0.3.92 E30 (slot: nzco < open_payments < ror)
    "open_payments": lambda a: {"kind": a.kind, "payer_id": a.payer_id, "payer": a.payer,
                                "year": a.year, "limit": a.limit},
    "ror_organizations": lambda a: {"query": a.query, "ror_id": a.ror_id, "page": a.page,
                                    "all_status": a.all_status},
    # 0.3.37 RU CBR credit-organisations face (dictionary slot: ru_cbr between ror and sg)
    "ru_cbr_credit_orgs": lambda a: {"name": a.name, "status": a.status, "ogrn": a.ogrn,
                                     "limit": a.limit},
    # 0.3.77 E20 MFN.se disclosure wire (dictionary slot: ru_cbr_credit_orgs < se_mfn_* <
    # sg_datagovsg — r<s, 'se'<'sg'; server-rendered HTML only, machine feeds robots-banned;
    # SE joins the jurisdiction set — three faces in dictionary order: article < issuer_feed < wire)
    "se_fi_short_positions": lambda a: {"offset": a.offset, "limit": a.limit, "issuer": a.issuer,
                                        "lei": a.lei},
    "se_jobtech_ad": lambda a: {"id": a.id},
    "se_jobtech_jobsearch": lambda a: {"q": a.q, "employer": a.employer, "occupation_name": a.occupation_name, "municipality": a.municipality, "region": a.region, "published_after": a.published_after, "published_before": a.published_before, "limit": a.limit, "offset": a.offset, "full": a.full},
    "se_mfn_article": lambda a: {"path": a.path},
    "se_mfn_issuer_feed": lambda a: {"slug": a.slug, "offset": a.offset},
    "se_mfn_wire": lambda a: {"market": a.market},
    # 0.3.46 SG data.gov.sg open-data platform (dictionary slot: sg_datagovsg between ru_cbr and ted_*; _download sorts before _datasets — '_' < 's')
    "sg_datagovsg_dataset_download": lambda a: {"dataset_id": a.id},
    "sg_datagovsg_datasets": lambda a: {"page": a.page, "q": a.q, "agency": a.agency,
                                        "fmt": a.fmt, "limit": a.limit},
    # 0.3.82 E25 SGX six (dictionary slot: sg_datagovsg_datasets < sg_sgx_circulars < sg_sgx_companies
    # < sg_sgx_corporate_actions < sg_sgx_financial_reports < sg_sgx_market_metadata < sg_sgx_securities
    # < ted_notices_search — 'cir'<'com'<'cor'<'fin'<'mar'<'sec')
    "sg_mycareersfuture_jobs": lambda a: {"search": a.search, "page": a.page, "limit": a.limit, "full": a.full},
    "sg_sgx_circulars": lambda a: {"page": a.page, "company": a.company, "limit": a.limit},
    "sg_sgx_companies": lambda a: {"company": a.company, "offset": a.offset, "limit": a.limit},
    "sg_sgx_corporate_actions": lambda a: {"page": a.page, "company": a.company,
                                           "annc_type": a.annc_type, "limit": a.limit},
    "sg_sgx_financial_reports": lambda a: {"page": a.page, "company": a.company,
                                           "limit": a.limit},
    "sg_sgx_market_metadata": lambda a: {"company": a.company, "has_isin": a.has_isin,
                                         "asset_class": a.asset_class, "offset": a.offset,
                                         "limit": a.limit},
    "sg_sgx_securities": lambda a: {"type": a.type, "market": a.market, "company": a.company,
                                    "offset": a.offset, "limit": a.limit},
    "ted_notices_search": lambda a: {"query": a.query,
                              "fields": a.fields, "limit": a.limit, "page": a.page},
    # 0.3.40 TR BDDK authorised-institution card register (dictionary slot: tr_bddk between ted and tr_spk)
    "tr_bddk_institutions": lambda a: {"name": a.name, "category": a.category,
                                       "eft": a.eft, "status": a.status, "limit": a.limit},
    # 0.3.57 TR KAP registers (slot: tr_bddk_institutions < tr_kap_disclosures < tr_kap_members < tr_spk_listed)
    "tr_kap_disclosures": lambda a: {"from_date": a.from_date, "to_date": a.to_date,
                                     "limit": a.limit},
    "tr_kap_members": lambda a: {"type": a.type, "state": a.state, "limit": a.limit},
    # 0.3.36 TR SPK listed-companies directory (dictionary slot: tr_spk_listed between ted and usaspending)
    "tr_spk_listed": lambda a: {"name": a.name, "segment": a.segment,
                                "mersis": a.mersis, "limit": a.limit},
    # 0.3.48 US state-license Socrata twin batch (dictionary slot: tx_tdlr between tr_spk_listed and usaspending;
    # wa_doh between usaspending and vies_vat — US sub-national faces take the state code prefix, ny_open_data precedent)
    # 0.3.81 E24 TW dual-exchange (slot: tr_spk_listed < tw_* < tx_tdlr_licenses — 'r'<'w'<'x'; TW 38th jurisdiction)
    "tw_mops_company_search": lambda a: {"keyword": a.keyword},
    "tw_mops_material_info_stream": lambda a: {"market": a.market},
    "tw_tpex_company_profiles": lambda a: {"market": a.market, "offset": a.offset, "limit": a.limit},
    "tw_tpex_director_holdings": lambda a: {"market": a.market, "company": a.company,
                                            "offset": a.offset, "limit": a.limit},
    "tw_tpex_financials": lambda a: {"statement": a.statement, "market": a.market,
                                     "industry": a.industry, "offset": a.offset, "limit": a.limit},
    "tw_tpex_foreign_holdings": lambda a: {"offset": a.offset, "limit": a.limit},
    "tw_twse_company_profiles": lambda a: {"layer": a.layer, "offset": a.offset, "limit": a.limit},
    "tw_twse_delisted": lambda a: {"start": a.start, "end": a.end,
                                   "offset": a.offset, "limit": a.limit},
    "tw_twse_director_holdings": lambda a: {"company": a.company, "offset": a.offset, "limit": a.limit},
    "tw_twse_dividends": lambda a: {"company": a.company, "offset": a.offset, "limit": a.limit},
    "tw_twse_financials": lambda a: {"statement": a.statement, "layer": a.layer,
                                     "industry": a.industry, "offset": a.offset, "limit": a.limit},
    "tw_twse_listed_universe": lambda a: {"date": a.date, "offset": a.offset, "limit": a.limit},
    "tw_twse_major_shareholders": lambda a: {"company": a.company, "offset": a.offset, "limit": a.limit},
    "tw_twse_monthly_revenue": lambda a: {"company": a.company, "offset": a.offset, "limit": a.limit},
    "tw_twse_remuneration": lambda a: {"table": a.table, "offset": a.offset, "limit": a.limit},
    "tx_tdlr_licenses": lambda a: {"where": a.where, "limit": a.limit, "offset": a.offset,
                                   "order": a.order},
    # 0.3.80 E23 UK FCA short trio (slot: tx_tdlr_licenses < uk_fca_* < us_sec_* — 'tx'<'uk'<'us'; GB stamp)
    "uk_fca_short_aggregated": lambda a: {"scope": a.scope},
    "uk_fca_short_history": lambda a: {"offset": a.offset, "limit": a.limit, "holder": a.holder,
                                       "isin": a.isin},
    "uk_fca_short_reportable": lambda a: {},
    "us_oflc_disclosures": lambda a: {"program": a.program, "limit": a.limit},
    "us_oflc_rows": lambda a: {"file": a.file, "fields": a.fields, "q": a.q, "count": a.count,
                               "limit": a.limit, "offset": a.offset},
    # 0.3.75 E17 EDGAR holdings-disclosure family (dictionary slots: us_sec_13dg_stakes < us_sec_13f_holdings <
    # us_sec_companyconcept — '1'<'c'; form4 rides between filing_document and frames — 'fi'<'fo'<'fr')
    "us_sec_13dg_stakes": lambda a: {"cik": a.cik, "limit": a.limit},
    # 0.3.85 E27 SEC bulk pair (slots: 13f_filings < 13f_holdings; financial_statements
    # between filing_document and form4_transactions — 'file'<'fin'<'for')
    "us_sec_13f_filings": lambda a: {"quarter": a.quarter, "form": a.form, "cik": a.cik,
                           "limit": a.limit},
    "us_sec_13f_holdings": lambda a: {"cik": a.cik, "limit": a.limit},
    # 0.3.66 SEC XBRL structured-facts family (dictionary slots: us_sec_companyconcept <
    # us_sec_companyfacts < us_sec_frames < us_sec_fulltext_search — 'c'<'f'; us_sec_tickers after
    # us_sec_submissions; the block slots between tx_tdlr and usaspending — '_'<'a'. Renamed
    # pre-release 2026-11-17: the two faces that had shipped keep deprecated sec_* aliases,
    # routed by root cli's _FLAT_ALIAS — removal slated 0.4.x)
    "us_sec_companyconcept": lambda a: {"cik": a.cik, "concept": a.concept, "taxonomy": a.taxonomy,
                              "form": a.form},
    "us_sec_companyfacts": lambda a: {"cik": a.cik, "taxonomy": a.taxonomy, "concept": a.concept,
                            "form": a.form},
    # 0.3.69 E11 filing-document body fetch (slot: companyfacts < filing_document < frames — 'fi'<'fr')
    "us_sec_filing_document": lambda a: {"cik": a.cik, "accession": a.accession, "filename": a.filename,
                               "url": a.url, "text": a.text, "list_mode": a.list_mode},
    # 0.3.85 E27 — the DERA quantitative bulk (slot: filing_document < financial_statements
    # < form4_transactions — 'file'<'fin'<'for')
    "us_sec_financial_statements": lambda a: {"quarter": a.quarter, "cik": a.cik, "tag": a.tag,
                                    "form": a.form, "limit": a.limit},
    # 0.3.75 E17 (slot: filing_document < form4_transactions < frames — 'fi'<'fo'<'fr')
    "us_sec_form4_transactions": lambda a: {"cik": a.cik, "form": a.form, "limit": a.limit},
    "us_sec_frames": lambda a: {"concept": a.concept, "frame": a.frame, "taxonomy": a.taxonomy,
                      "unit": a.unit},
    "us_sec_fulltext_search": lambda a: {"q": a.q, "forms": a.forms, "startdt": a.startdt,
                            "enddt": a.enddt, "limit": a.limit, "census": a.census,
                            "census_entity": a.census_entity,
                            "census_max_requests": a.census_max_requests},
    "us_sec_submissions": lambda a: {"cik": a.cik},
    "us_sec_tickers": lambda a: {"ticker": a.ticker, "name": a.name, "cik": a.cik},
    "usaspending_spending_by_award": lambda a: {"recipient_search_text": a.recipient_search_text,
                                     "award_type_codes": a.award_type_codes,
                                     "start_date": a.start_date, "end_date": a.end_date,
                                     "fields": a.fields, "limit": a.limit, "page": a.page,
                                     "subawards": a.subawards},
    "vies_vat": lambda a: {"vat": a.vat},
    "wa_doh_credentials": lambda a: {"where": a.where, "limit": a.limit, "offset": a.offset,
                                     "order": a.order},
    # 0.3.121 E55 Workday tenant career sites (the new company tail: workday_job < workday_jobs < workday_sites)
    "workday_job": lambda a: {"tenant": a.tenant, "path": a.path, "site": a.site},
    "workday_jobs": lambda a: {"tenant": a.tenant, "site": a.site, "q": a.q, "facet": a.facet,
                               "limit": a.limit, "offset": a.offset},
    "workday_sites": lambda a: {"tenant": a.tenant},
}


# 0.3.10 jurisdiction chapter: face → jurisdiction (default = the issuing authority's jurisdiction; bodies
# covering global phenomena = GLOBAL; vocabulary = ISO-3166 alpha-2 + EU + GLOBAL) — merged into _JURISDICTION by the root cli.py; success envelopes carry the jurisdiction chapter
COUNTRY = {
    # 0.3.70 E12 AT/AU exchange universes (the map head)
    # 0.3.121 E55 ATS (ashby_jobs + workday x3 — GLOBAL: offices span the world, the country is a data dimension)
    "ashby_jobs": "GLOBAL",
    "at_wiener_borse_listed": "AT",
    "au_asx_listed": "AU",
    "br_bacen_branches": "BR",
    "br_bacen_dasfn": "BR",
    "br_bacen_domains": "BR",
    "br_bacen_institutions": "BR",
    # 0.3.60 BR BNDES financing operations (slot: br_bacen_institutions < br_bndes_financiamento < ca_ccaa_records)
    "br_bndes_financiamento": "BR",
    "ca_ccaa_records": "CA",
    # 0.3.71 E13 CSE (slot: ca_ccaa_records < ca_cse_company < ca_cse_listed < ch_six_fqs_search)
    "ca_cse_company": "CA",
    "ca_cse_listed": "CA",
    # 0.3.78 E21 TMX Canada directory + GraphQL gateway (slot: ca_cse_listed < ca_tmx_* < ch_six_fqs_search)
    "ca_tmx_company_profile": "CA",
    "ca_tmx_delisted": "CA",
    "ca_tmx_directory_search": "CA",
    "ca_tmx_dividends": "CA",
    "ca_tmx_filings": "CA",
    "ca_tmx_index_constituents": "CA",
    "ca_tmx_insider_activities": "CA",
    "ca_tmx_insider_transactions": "CA",
    "ca_tmx_instrument_search": "CA",
    "ca_tmx_recent_listings": "CA",
    "ca_tmx_short_interest": "CA",
    "ca_tmx_suspended": "CA",
    "ca_tmx_wsh_events": "CA",
    # 0.3.68 E10 developed-economy exchange faces (six)
    "ch_six_fqs_search": "CH",
    "ch_six_notice_detail": "CH",
    "ch_six_official_notices": "CH",
    "ch_zefix_firm": "CH",
    "ch_zefix_firm_search": "CH",
    # 0.3.49 US city-license trio (US city sources keep the US jurisdiction stamp — tx_tdlr/wa_doh 0.3.48 ruling;
    # chi_bacp between CH and CO, lacity between KZ and NO, nyc_dcwp between NO and NZ)
    "chi_bacp_licenses": "US",
    "co_rues_companies": "CO",
    "cz_ares_ekonomicke_subjekty": "CZ",
    "cz_ares_ekonomicke_subjekty_vyhledat": "CZ",
    # 0.3.79 E22 DE Frankfurt universe + EQS disclosure wire (slot: cz_ares_* < de_bf_* <
    # de_eqs_* < de_inso_*)
    "de_bf_criteria": "DE",
    "de_bf_equity_universe": "DE",
    "de_bf_etp_universe": "DE",
    "de_bf_index_ranking": "DE",
    "de_eqs_article": "DE",
    "de_eqs_company_feed": "DE",
    "de_eqs_latest": "DE",
    "de_eqs_search": "DE",
    "de_inso_register_lookup": "DE",
    "de_inso_search": "DE",
    # 0.3.56 DE Unternehmensregister live search (slot: de_inso_search < de_register_search < es_borme_day)
    "de_register_search": "DE",
    # 0.3.73 E15 Deutsche Börse T7 universe + Newsboard (DE in-register deepening)
    "de_xetra_instruments": "DE",
    "de_xetra_newsboard": "DE",
    "de_xetra_newsboard_search": "DE",
    # 0.3.80 E23 short-selling/holdings vertical (8 providers 12 faces; dk-ft reused from legal)
    "dk_ft_short_positions": "DK",
    "es_borme_day": "ES",
    "es_borme_notice": "ES",
    "es_cnmv_entities": "ES",
    "es_oepm_bopi": "ES",
    # 0.3.59 EU EIOPA IORP register (slot: es_oepm_bopi < eu_eiopa_iorps < fdic_failures)
    "eu_eiopa_iorps": "EU",
    # 0.3.74 E16 ESEF + FCA family (slots: eu_eiopa_iorps < eu_esef_* < eu_euronext_instrument_search;
    # gb_contracts_finder_published_notices < gb_fca_* < gb_fts_release_packages)
    "eu_esef_facts": "EU",
    "eu_esef_filings": "EU",
    "eu_euronext_instrument_search": "EU",
    # 0.3.58 FDIC BankFind siblings (dictionary order: fdic_failures < fdic_financials < fdic_history < fdic_institutions < fdic_locations)
    "fdic_failures": "US",
    "fdic_financials": "US",
    "fdic_history": "US",
    "fdic_institutions": "US",
    "fdic_locations": "US",
    "fi_finsa_short_positions": "FI",
    "fi_ytj_companies": "FI",
    # 0.3.58 FR INPI ratios pair (slot: fi_ytj_companies < fr_inpi_ratios < fr_inpi_ratios_sectors < fr_recherche_search)
    "fr_inpi_ratios": "FR",
    "fr_inpi_ratios_sectors": "FR",
    "fr_recherche_search": "FR",
    # 0.3.53 FR Regafi ACPR pair (slot: fr_recherche_search < fr_regafi_* < gb_*)
    "fr_regafi_authorisations": "FR",
    "fr_regafi_entities": "FR",
    "gb_contracts_finder_published_notices": "GB",
    # 0.3.74 E16 FCA family (slot: gb_contracts_finder_published_notices < gb_fca_* < gb_fts_release_packages)
    "gb_fca_firds_search": "GB",
    "gb_fca_nsm_search": "GB",
    "gb_fca_official_list": "GB",
    "gb_fca_official_list_activity": "GB",
    "gb_fts_release_packages": "GB",
    # 0.3.76 E18 LSE exchange universe (slot: gb_fts_release_packages < gb_lse_* < gg_gfsc_*)
    "gb_lse_bond_details": "GB",
    "gb_lse_fundamentals": "GB",
    "gb_lse_index_membership": "GB",
    "gb_lse_issuer_address": "GB",
    "gb_lse_issuer_profile": "GB",
    "gb_lse_ric_lookup": "GB",
    "gb_lse_rns_archive": "GB",
    "gb_lse_rns_article": "GB",
    "gb_lse_security_master": "GB",
    "gb_lse_universe": "GB",
    "gg_gfsc_registered_businesses": "GG",
    "gg_gfsc_regulated_entities": "GG",
    "gleif_direct_parent": "GLOBAL",
    "gleif_lei_records": "GLOBAL",
    "gleif_lei_records_search": "GLOBAL",
    "gleif_ultimate_parent": "GLOBAL",
    # 0.3.95 E32 ATS (slot: gleif_* < greenhouse_jobs < hk_hkex_securities)
    "greenhouse_jobs": "GLOBAL",
    # 0.3.70 E12 HKEX deep (slot: gleif_* < hk_hkex_securities < hk_hkexnews_* < in_sebi_*)
    "hk_hkex_securities": "HK",
    # 0.3.71 E13 HKEX DI (slot: hk_hkex_securities < hk_hkexdi_{corp_list,form,ir_summaries} < hk_hkexnews_document)
    "hk_hkexdi_corp_list": "HK",
    "hk_hkexdi_form": "HK",
    "hk_hkexdi_ir_summaries": "HK",
    "hk_hkexnews_document": "HK",
    "hk_hkexnews_search": "HK",
    "hk_sfc_short_positions": "HK",
    "ie_cbi_short_positions": "IE",
    "ie_cro_companies": "IE",
    "ie_jobsireland_job": "IE",
    "ie_jobsireland_jobs": "IE",
    "in_sebi_default_brokers": "IN",
    "in_sebi_intermediaries": "IN",
    "it_borsa_quote": "IT",
    "je_jfsc_regulated_entities": "JE",
    # 0.3.56 J-PlatPat IP search, part 1 (slot: jp_design_search < jp_fsa_licensed)
    "jp_design_search": "JP",
    "jp_fsa_licensed": "JP",
    "jp_jpx_stock_detail": "JP",
    "jp_jpx_stock_list": "JP",
    # 0.3.56 J-PlatPat IP search, part 2 (slot: jp_fsa_licensed < jp_{patent,trademark}_search < kr_hometax)
    "jp_patent_search": "JP",
    "jp_trademark_search": "JP",
    "kr_hometax_biz_status": "KR",
    # 0.3.56 KIPRIS domestic patent search (slot: kr_hometax_biz_status < kr_kipris_patents < kz_gbd_ul_companies)
    "kr_kipris_patents": "KR",
    # 0.3.73 E15 KRX Global universe + indices (KR in-register deepening)
    "kr_krx_indices": "KR",
    "kr_krx_listed": "KR",
    "kz_gbd_ul_companies": "KZ",
    "lacity_registrations": "US",
    # 0.3.95 E32 ATS (slot: lacity_registrations < lever_postings < lu_luxse_*)
    "lever_postings": "GLOBAL",
    # 0.3.83 E26 LuxSE registers (LU the 39th jurisdiction — first LU faces SDK-wide)
    "lu_luxse_indices": "LU",
    "lu_luxse_issuer_detail": "LU",
    "lu_luxse_issuers": "LU",
    "lu_luxse_programmes": "LU",
    "lu_luxse_securities": "LU",
    "lu_luxse_security_detail": "LU",
    # 0.3.77 E20 Nasdaq Nordic exchange family (slot: lacity < nasdaq_nordic_* < no_brreg;
    # the four venues CPH/STO/HEL/IS are one pan-Nordic anchor — stamped EU per the
    # eu_euronext multi-venue precedent, NOT per-venue country codes)
    "nasdaq_nordic_company_details": "EU",
    "nasdaq_nordic_etf": "EU",
    "nasdaq_nordic_fundamentals": "EU",
    "nasdaq_nordic_index_members": "EU",
    "nasdaq_nordic_indexes": "EU",
    "nasdaq_nordic_instrument_info": "EU",
    "nasdaq_nordic_instrument_summary": "EU",
    "nasdaq_nordic_lookup": "EU",
    "nasdaq_nordic_trading_halt": "EU",
    "nasdaq_nordic_universe": "EU",
    "nl_afm_directors_dealings": "NL",
    "nl_afm_short_positions": "NL",
    "nl_afm_substantial_holdings": "NL",
    "no_brreg_enheter": "NO",
    "no_brreg_roller": "NO",
    "no_nav_arbeidsplassen_jobs": "NO",
    "no_ssr_short_positions": "NO",
    "nyc_dcwp_licenses": "US",
    "nz_nzx_announcements": "NZ",
    "nz_nzx_company": "NZ",
    "nz_nzx_listed": "NZ",
    "nzco_companies": "NZ",
    "nzco_directors": "NZ",
    # 0.3.92 E30 (slot: nzco < open_payments < ror)
    "open_payments": "US",
    "ror_organizations": "GLOBAL",
    "ru_cbr_credit_orgs": "RU",
    # 0.3.77 E20 MFN.se disclosure wire (slot: ru_cbr_credit_orgs < se_mfn_* < sg_datagovsg;
    # the source is Modular Finance's Swedish platform — SE joins the jurisdiction set 36→37,
    # the wire face covers SE/DK/FI/NO issuers but stamps the SOURCE's jurisdiction)
    "se_fi_short_positions": "SE",
    "se_jobtech_ad": "SE",
    "se_jobtech_jobsearch": "SE",
    "se_mfn_article": "SE",
    "se_mfn_issuer_feed": "SE",
    "se_mfn_wire": "SE",
    "sg_datagovsg_dataset_download": "SG",
    "sg_datagovsg_datasets": "SG",
    # 0.3.82 E25 SGX exchange-data family (SG deepening — zero new jurisdictions)
    "sg_mycareersfuture_jobs": "SG",
    "sg_sgx_circulars": "SG",
    "sg_sgx_companies": "SG",
    "sg_sgx_corporate_actions": "SG",
    "sg_sgx_financial_reports": "SG",
    "sg_sgx_market_metadata": "SG",
    "sg_sgx_securities": "SG",
    "ted_notices_search": "EU",
    "tr_bddk_institutions": "TR",
    "tr_kap_disclosures": "TR",
    "tr_kap_members": "TR",
    "tr_spk_listed": "TR",
    # 0.3.81 E24 TW dual-exchange (TW the 38th jurisdiction; tw_* slots between tr and tx — 'w'<'x')
    "tw_mops_company_search": "TW",
    "tw_mops_material_info_stream": "TW",
    "tw_tpex_company_profiles": "TW",
    "tw_tpex_director_holdings": "TW",
    "tw_tpex_financials": "TW",
    "tw_tpex_foreign_holdings": "TW",
    "tw_twse_company_profiles": "TW",
    "tw_twse_delisted": "TW",
    "tw_twse_director_holdings": "TW",
    "tw_twse_dividends": "TW",
    "tw_twse_financials": "TW",
    "tw_twse_listed_universe": "TW",
    "tw_twse_major_shareholders": "TW",
    "tw_twse_monthly_revenue": "TW",
    "tw_twse_remuneration": "TW",
    # 0.3.48 US state-license Socrata twin batch (US sub-national sources keep the US jurisdiction stamp;
    # tx_tdlr slots before usaspending ('tr'<'tx'<'us'), wa_doh is the company tail ('vi'<'wa'))
    "tx_tdlr_licenses": "US",
    # 0.3.80 E23 UK short trio ('uk' sorts between tx and us_* — 'k'<'s'; GB stamp, house gb_fca precedent)
    "uk_fca_short_aggregated": "GB",
    "uk_fca_short_history": "GB",
    "uk_fca_short_reportable": "GB",
    # 0.3.66 SEC XBRL structured-facts family (us_sec_* slots between tx_tdlr and usaspending — '_'<'a';
    # renamed pre-release 2026-11-17 — the two shipped faces keep deprecated sec_* aliases, removal 0.4.x)
    "us_oflc_disclosures": "US",
    "us_oflc_rows": "US",
    # 0.3.75 E17 EDGAR holdings-disclosure family (13dg/13f sort before companyconcept — '1'<'c';
    # form4 between filing_document and frames — 'fi'<'fo'<'fr')
    "us_sec_13dg_stakes": "US",
    # 0.3.85 E27 SEC bulk pair (13f_filings < 13f_holdings; financial_statements
    # between filing_document and form4_transactions)
    "us_sec_13f_filings": "US",
    "us_sec_13f_holdings": "US",
    "us_sec_companyconcept": "US",
    "us_sec_companyfacts": "US",
    # 0.3.69 E11 filing-document body fetch (www.sec.gov/Archives — same US SEC family)
    "us_sec_filing_document": "US",
    "us_sec_financial_statements": "US",
    "us_sec_form4_transactions": "US",
    "us_sec_frames": "US",
    "us_sec_fulltext_search": "US",
    "us_sec_submissions": "US",
    "us_sec_tickers": "US",
    "usaspending_spending_by_award": "US",
    "vies_vat": "EU",
    "wa_doh_credentials": "US",
    "workday_job": "GLOBAL",
    "workday_jobs": "GLOBAL",
    "workday_sites": "GLOBAL",
}

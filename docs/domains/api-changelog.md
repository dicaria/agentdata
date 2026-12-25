# Cross-Domain External API Master Contract — Changelog Archive (api)

- 2026-12-03 (entry 121): **0.3.84 — the discovery-contract machinery batch: 0 new
  faces (369 unchanged), the converged plan of docs/sdk-discovery-dx-r2.md (the
  2026-12-02 HKEX false-negative postmortem — an agent concluded "cannot query HKEX"
  from a stale 256-face count while the installed wheel had the faces).** Root-cause
  class: the capabilities surface carried no version stamp and folded every failure
  into one shape, so stale numbers read as authoritative. The contract, four pieces:
  ① the `catalog` watermark block on every JSON capabilities render (`sdk_version`,
  face count, domain list, `scope`) — counts and "no such face" verdicts must cite
  it; a domain package that fails to import degrades to `scope=partial` + named
  `missing_domains` instead of silently dropping faces. ② De-cascade: the surface
  assembles per-domain lazily (importlib + try/except per domain) so one broken
  domain no longer kills discovery; byte-parity with the aggregate tree is pinned by
  tests/test_meta_faces_freshness.py. ③ Error-chain honesty: MCP `initialize`
  reports the real SDK version; the `agentdata_capabilities` tool passes remote
  SdkErrors through as themselves (code/status/message + the local catalog stamp)
  instead of folding 404/auth/network into "meta unavailable"; SdkError.to_dict now
  carries `status` when set (a latent drop fixed). ④ Dual projection: the generator
  (service/shared/gateway/gen-meta-faces.mjs) writes the full gateway artifact
  service/meta/faces.json AND the slim in-package sdk/python/agentdata/faces.json
  (shipped in the wheel via package-data, stamped with the wheel's version) — same
  generator, `--check` validates both. Gates: the monorepo pytest freshness test
  (live reflection vs both artifacts + the hk_hkexnews accident nail + the parity
  nail), `gen-meta-faces --check` (field-level), and on the OSS mirror
  `scripts/check_catalog.py` (README badge + in-package catalog vs live reflection)
  plus a wheel smoke step reading faces.json from the installed wheel. Repo-root
  AGENTS.md (root-whitelisted 2026-12-03) signposts the discovery truth order (this
  install → quick grep → operational truth → human docs), the face naming law, and
  the version-stamp rule. Prose fixed-counts retired (zh README "176 面" from the
  0.3.52 era, service/README "230 面"): counts live only in version-stamped
  artifacts. ⑤ P1 rides the same MR (acceptance passed): `--query` free-text discovery —
  whitespace terms AND-ed over face name/summary/description/jurisdiction, 4+-char latin
  token prefix either direction ("disclosures" ~ "disclosure-grade"), curated aliases from
  the wheel-shipped `agentdata/_aliases.json` (港交所/台证所/空头持仓-style names the English
  summaries lack; 19 aliases, 128 face links, alias-keyed on disk, drift-gated both sides —
  pytest test_discovery_query.py + check_catalog.py reject stale targets); zero-hit answers
  carry `zero_hits` (sdk_version + the exact filter scope + the upgrade hint) OUTSIDE the
  catalog block; query × remote rejected explicitly (usage_error, exit 2), never silently
  ignored. Acceptance: `HKEX disclosures` → hk_hkexnews_search; `港交所披露` → the six
  HKEX-group faces. Both artifacts regenerated after the version bump in this same MR
  (ordering law: bump then regen — reverse freezes the old version into new
  artifacts). **Changelog window close**: entry 112 moved verbatim to
  `docs/domains/api-changelog.md` (window 113–121).

- 2026-11-30 (entry 120): **0.3.83 batch E26 — the LuxSE exchange-universe six: six
  faces, ONE new provider (+6 faces born flat, 363→369; 203→204 providers, company
  186→192; LUXEMBOURG IS THE SDK's 39TH JURISDICTION — the first LU faces SDK-wide;
  keyless, live-probed end-to-end 2026-11-30 tmp/probe-e26/, 6/6 green)** — the
  Luxembourg Stock Exchange vertical on www.luxse.com (keyless Next.js SSR — no REST or
  auth surface, everything rides server-rendered pages + the public sitemap family), the
  developed-economy axis' bond-heavy European volume (after E18 LSE, E20 Nasdaq Nordic,
  E21 TMX, E22 Frankfurt+EQS, E25 SGX; Luxembourg = Europe's bond-listing hub, the
  306,439-security register overwhelmingly bonds/programmes). THE SITEMAP-IS-THE-UNIVERSE
  LAW — /sitemapIndex.xml enumerates the /sitemap/{FAM}/{N}.xml business families
  (INDICE/ISSUER/PROGRAMME/SECURITY; the 20th entry siteplan.xml is site navigation, not
  a family) and the runtime never fetches the index itself. ① `lu_luxse_indices`
  (INDICE 0.xml, 43 rows) — the index-page enumeration; the loc targets are
  /market-overview/luxse-index/{id} quote pages — THE MARKET-DATA RED LINE: identity
  only (loc/lastmod/changefreq verbatim), points/changes never fetched. ②
  `lu_luxse_issuers` (ISSUER 0.xml) — THE SINGLE-PAGE-FAMILY LAW: 6,342 issuer pages
  (~957KB) answer in ONE fetch, offset/limit slice locally; rows carry (slug,
  issuer_id); the degrade-transient law (an empty first read re-asks once no-cache
  before declaring upstream_unavailable). ③ `lu_luxse_programmes` (PROGRAMME 0.xml) —
  2,020 bond-issuance programme pages; programmes resolve INSIDE the security card
  (isRelatedTo → programme_id/name), no separate detail face. ④ `lu_luxse_securities`
  (SECURITY {page}.xml) — THE PAGE-N-IS-ZERO-BASED LAW (--page is 1-based, wire page-1)
  + the per-page-total law (20,000-loc upstream cap; probe day 16 pages × 20,000 + 6,439
  tail = 306,439; a full walk is 16 client-paced fetches ~38MB, never summed or
  parallel); --isin filters the fetched page locally with fail-fast pre-wire
  validation; --page capped at 1000 locally, past-the-end pages answer the upstream 404
  (honest empty). ⑤ `lu_luxse_issuer_detail` (/issuer/{slug}/{issuer_id}) — THE LD+JSON
  LAW: the page's single luxse-structured-data block carries the whole card in its
  @graph (Organization #issuer-{id}); THE SLUG LAW — the upstream camelCase squeezes
  ride verbatim, never re-derived (the gb_lse RNS slug law); THE LEI BRIDGE — the
  Organization carries leiCode + address.addressCountry (ISIN↔issuer-ID↔LEI↔country
  joins GLEIF for free; census: GoldmaSachIntBk/71091 = GOLDMAN SACHS INTERNATIONAL
  BANK, LEI N9FYJ29MC81JI74MJE92, GB). ⑥ `lu_luxse_security_detail`
  (/security/{isin}/{security_id}) — the FinancialProduct node matched by the ISIN +
  'LuxSE security ID' dual identifier key (upstream's own schema.org propertyIDs);
  provider[]/isRelatedTo resolve in-graph to issuers[]/programme; the found=false
  three-path honesty law (honest 404 / 200-without-card after one no-cache re-ask /
  dual-key mismatch — never fabricated); census: XS3309321639/507279 = 'BNPParibasIssu
  04/04/2029 Veolia Environnement', issuer BNP PARIBAS ISSUANCE BV (LEI
  7245009UXRIGIRYOBR48, NL), programme 14292. Politeness 1/2 (client-declared; no
  published limit); robots posture: robots.txt answers 200 with ONLY /pdf-viewer/ and
  /api/editing/ disallowed — sitemaps, issuer and security pages all open; TTLs sitemap
  faces 1d / detail faces 7d; rate-limits v1.70 (204 providers / 369 faces); offline
  nails tests/test_flat_0383.py (30) — the honest-miss envelope regression (the
  found=False path referenced the stripped _meta and would have KeyError'd — caught
  pre-ship), the fail-fast + degrade-sequence + reference-call-inside-the-mock laws
  pinned offline.
  ATHEX (GR) deferred live: the json_data_files family soft-404s after the site
  redesign — re-probe trigger = the redesign settles (§5 of the company design册).
  Acceptance: full live probe (6/6) + the offline suite green + the three docs-app
  gates.

- 2026-11-30 (entry 119): **0.3.82 batch E25 — the SGX exchange-data six: six faces, ONE
  new provider (+6 faces born flat, 357→363; 202→203 providers, company 180→186; SG pure
  deepening — 38 held; keyless, live-probed end-to-end 2026-11-30 tmp/probe-e25/, 6/6
  green)** — the Singapore Exchange vertical on api.sgx.com (plain GET, no Origin header
  needed), the completeness axis' SG volume after sg_datagovsg (0.3.46). ①
  `sg_sgx_securities` (securities/v1.1): THE META-LIE LAW — the envelope's
  meta.totalItems says 1 while the array carries the whole register (1,351 rows × 14
  instrument types × 53 fields on probe day; drifts daily) — the array is the truth, the
  counter is decoration; THE ENVELOPE-DRIFT LAW — the 11-20 build answered a flat list,
  the 11-30 build answers {meta, data:{prices:[...]}} — both accepted, rows wherever
  they sit; THE MARKET-DATA RED LINE — securities/v1.1 IS upstream's quote panel
  (bid/ask, OHLC/last, volumes, change-vs-prev-close, trading_time — 45 of 53 fields),
  the SDK projects the identity core 8 (code/name/issuer/market/sector-code/currency/
  type/listing-status; ls P = listed, S = the upstream's suspended-candidate flag, 26
  rows, semantics inferred — carried verbatim). ② `sg_sgx_companies`
  (corporateinformation/v1.0) — the 731-issuer 15-field profile register: THE PAGE-CAP
  LAW 250, THE PAGE-START-IS-A-PAGE-INDEX LAW (pagestart is a 0-based page NUMBER —
  pagestart=250&pagesize=250 answers empty, probed; a row offset it is not), the
  whole-register walk (3 pages) completes BEFORE --company filters and offset/limit
  slice; background = the issuer's own multi-paragraph business description (the JP
  bus_summary twin), listedDate rides as issued ('20 September 1999 on SGX Mainboard'),
  the 4-char ibmCode is the join spine to mm2 + corpact. ③ `sg_sgx_market_metadata`
  (marketmetadata/v2) — the code-bridge register: stockCode ↔ ibmCode ↔ isinCode (19,256
  ISIN-bearing rows at the 11-20 probe) + chineseName + the ETF descriptor set, ONE
  ~8.6 MB single-shot cached 24h; the HONEST-COUNTER mirror law — this register's
  totalItems matches the row count (the anti-securities); assetClass mostly null (the
  non-trading bond tail), rows carry NO quote fields (metadata, not market data — off
  the red line). ④ `sg_sgx_financial_reports` (financialreports/v1.0) — 13,728 disclosure
  documents: THE PAGE-CAP EXCEPTION (this register honours pagesize to 1000 — 14 pages;
  the other three cap at 250), --page 1-based mapping pagestart = page-1 SERVER-SIDE
  (the one register with real server pagination), url = links.sgx.com POINTER carried
  never fetched (the ca_tmx filings law), cross-border issuers ride the register
  (FEDERAL NATIONAL MORTGAGE ASSOCIATION verified on-page), upstream bookkeeping
  (createdBy SHAREPOINT\system) rides rows verbatim. ⑤ `sg_sgx_corporate_actions`
  (corporateactions/v1.0) — 40,423 dividend/interest/bonus events: THE DEAD-PARAM LAW,
  the source specimen (anncType/companyName as server params answer the untouched
  register — nonsense param, plausible filter and bare ask byte-similar, probed side by
  side; every filter runs on the fetched page), particulars carry rates ('Rate: SGD 0.01
  Per Security'), three epoch date fields (exDate/datePaid/recDate + dateAnnc), page cap
  250 (asked 1000, served 250), anncType a free-value column (first 250-row page shows
  6: INTEREST 103 / DIVIDEND 76 / ENTITLEMENT 41 / XOTHERSX 23 / RIGHTS 6 / OFFER 1). ⑥
  `sg_sgx_circulars` (circulars/v1.0) — 25,363 prospectuses/circulars/supplements:
  subject full-text titles (CDC's €5,000,000,000 SECURED EURO MEDIUM TERM NOTE
  PROGRAMME), the rows carry NO url (the evidence url is the ask pointer — the reason
  string's url claim was exposed by the capture and fixed pre-ship), duplicate rows are
  the upstream norm (MACQUARIE Call Warrants twice same-day, ids 58698/58699 — carried
  verbatim, never deduped). Politeness 1/2 (client-declared; no published limit);
  robots posture: api.sgx.com robots.txt answers 403 (no declaration — the keyless GET
  surface treated as open), api2.sgx.com robots Disallow:/ — NEVER TOUCHED (no SDK
  route resolves there); TTLs securities 4h / market_metadata 1d (~8.6 MB) / companies
  1d / corpact 1d / finrep 1d / circulars 1d; rate-limits v1.69 (203 providers / 363
  faces); offline nails tests/test_flat_0382.py (26) — the company-kwarg shadow law
  held (all six faces take the method-local engine import), the META-LIE projection +
  the page-index walk + the dead-param byte-similarity are pinned offline. TASE (IL)
  deferred live: api.tase.co.il answers Incapsula 403 on every channel — re-probe
  trigger = egress change (§5 of the company design册); the structure-warrants register
  answered 0 rows probe day — dropped. Acceptance: full live probe (6/6) + the offline
  suite green + the three docs-app gates.

- 2026-11-30 (entry 118): **0.3.81 batch E24 — the TW dual-exchange first batch: fifteen
  faces on four new providers (+15 faces born flat, 342→357; 198→202 providers, company
  165→180; TAIWAN IS THE SDK's 38TH JURISDICTION — the first TW faces SDK-wide; all
  keyless, live-probed end-to-end 2026-11-30 tmp/probe-e24/, 15/15 green)** — the TWSE +
  TPEx + MOPS vertical, the developed-economy axis' East-Asia volume (after E18 LSE, E20
  Nasdaq Nordic, E21 TMX, E22 Frankfurt+EQS, E23 short/holdings). `tw-twse` rides
  www.twse.com.tw /rwd/zh: `tw_twse_listed_universe` — THE ALLBUT0999 DECOY LAW
  (selectType=ALL answers stat OK with ZERO rows; ALLBUT0999 is the universe), the
  dual-shape drift law (tables[].data old form or top-level data/fields current form,
  both accepted), the same-day window law (no --date serves the current trading day —
  empty before ~14:00 Taipei is an honest empty); census 1,375 rows × 12 cols (ISIN +
  issued shares + foreign-ownership ratio). `tw_twse_delisted` — the one-shot 25-year
  full history (266 rows back to 2001, ROC dates verbatim, never converted).
  `tw-twse-openapi` rides openapi.twse.com.tw /v1/opendata — the t187ap register family:
  `tw_twse_company_profiles` (THE X-ONLY-FINANCIALS LAW: ap03_X answers HTML — profiles
  expose listed/public only; the 8-digit business id is the FIA tax-register join spine),
  `tw_twse_director_holdings` (the trailing-space-key law: one upstream key carries a
  trailing space — keys stripped in row shaping; 27,501 rows / 10.4MB monthly),
  `tw_twse_major_shareholders` (the pure-roster law: no share counts upstream, every
  >10% holder recorded verbatim; TSMC=0 is an honest empty), `tw_twse_monthly_revenue`
  (latest-month snapshot, ROC '11510' rides the rows), `tw_twse_dividends` (resolution
  progress status per distribution), `tw_twse_financials` (the path-code law:
  06=income 07=balance × L=listed X=public × six industry codes — all in the path; X is
  currently an honest empty template; the no-parameter snapshot law — latest quarter
  only), `tw_twse_remuneration` (THE ap29 TRAP: the bare unsuffixed path returns 200
  HTML, only A/B/C/D are real — A=directors 980 / B=supervisors 1 (the supervisor
  institution effectively died with the 2019 company-law reform) / C=998 the true total /
  D=1). `tw-tpex-openapi` rides www.tpex.org.tw /openapi/v1: `tw_tpex_company_profiles`
  (THE ENGLISH-SHELL LAW: English outer keys with Chinese line items),
  `tw_tpex_financials` (the key-style softening law: the income register answers
  Year/Season while the balance register answers the Chinese pair for the same cells —
  carried verbatim; the market-code law: _O=OTC _R=emerging, _U=emerging financials, _X
  lives on the TWSE host only; the row-identity law: 06/07 answer identical row counts
  per industry — a cross-check anchor, never pinned), `tw_tpex_director_holdings`
  (dual-shell filter keys — English and Chinese generations coexist in one register),
  `tw_tpex_foreign_holdings` (the all-market 900-row QFII STOCK register — the www
  face's top-400 cut is the contrast; the two exchanges' defaults are OPPOSITE: TPEx
  omits the category selector entirely). `tw-mops` rides mops.twse.com.tw /mops/api —
  THE SECURITY-STUB PERIMETER (robots.txt itself is an 833-byte WAF stub — the gate is
  not the declaration; the old Struts tree moved to mopsov and is robots-banned,
  untouched; only /mops/api/* lives and is keyless): `tw_mops_company_search`
  (queryFunction:False always sent; groups + SPA routes verbatim),
  `tw_mops_material_info_stream` (THE TODAY-ONLY LAW: t05sr01_1 answers the current
  trading day only, no date parameter — a missed day is lost forever, the daily-file
  duty is the harvest side's; the detail-404 boundary: row url.parameters carried as
  join keys only — the detail endpoint 302s into a 404; TW's TDnet). BORN HERE:
  transport extension (12) ssl='relaxed' — THE SKI-LESS CERT LAW: all four TW hosts
  serve certificates lacking a Subject Key Identifier; Python's OpenSSL rejects them
  outright (CERTIFICATE_VERIFY_FAILED), curl passes bare GETs on www.twse.com.tw but
  the MOPS POST handshake dies exit 35 — urllib + a relaxed context (CERT_NONE +
  check_hostname False, a module-level singleton) is the only working stack, landed as
  a provider-level "ssl": "relaxed" declaration threaded into _send on every call path
  (undeclared providers untouched — not a global downgrade). The market-data red line
  holds: the three-institution daily trading-flow faces are OUT; the QFII holdings
  register is a disclosure fact (E23's short-percentages' sibling) and is IN. ROC
  dates ride rows verbatim, never converted. Rate limits: tw-twse / tw-twse-openapi /
  tw-tpex-openapi / tw-mops each 1/1; TTLs mops search 1d / stream 10m, tpex
  profiles/directors/financials 1d / qfii 4h, twse profiles/directors/dividends/
  financials/majors/revenue 1d / universe 4h / delisted/remuneration 7d; rate-limits
  v1.68 (202 providers / 357 faces); offline pins tests/test_flat_0381.py — the
  company-kwarg shadow bug in five faces (a `company=None` kwarg lexically shadowing
  the package import for the whole method body) was caught by these offline tests
  before ship, fixed with method-local engine imports. Acceptance: full live probe
  (2026-11-30) + the offline suite green.

- 2026-11-27 (entry 117): **0.3.80 batch E23 — the short-selling/holdings vertical: twelve
  faces on seven new providers plus the FIRST cross-domain provider id reuse (+12 faces born
  flat, 330→342; 191→198 providers, company 153→165; pure deepening across GB/NL/IE/NO/DK/FI/
  SE/HK — zero new jurisdictions, the 37-stamp set holds; the EU SSR 236/2012 + UK SR
  2011/1261 holder-level public disclosure layer, all keyless; live-probed end-to-end
  2026-11-27 tmp/probe-e23/, 18/18 green)** — the Atlantic counterpart of the E17 EDGAR
  holdings family. `uk-fca` rides www.fca.org.uk, the PUBLICATION host (distinct from E16's
  api.data.fca.org.uk — one host one provider): THE NO-QUERYSTRING LAW (robots Disallow:/*? —
  every face URL a bare static path); the path two-surname law (the daily xlsx under
  /publication/data/ while the CSVs under /publication/documents/); the sheet-stamp law (the
  single sheet's NAME carries the as-of — 'Historic Disclosures 10.07.2026' — a full
  re-publish, not an append); the dual-source lag (the xlsx trails the aggregated CSVs — recent
  months authoritative in the CSVs); the PS26/5 era break (the historic aggregate starts
  2026-05-01); the BOM law (utf-8-sig + DD/MM/YYYY verbatim); the drift law (aggregated historic
  11,190→11,700 in four days — counts carried as totals, never pinned). Census: history 108,851
  rows / 602 holders / 921 ISINs / 2012-10-31 onward, aggregate 431 + 11,700, reportable 1,365.
  `nl-afm` rides www.afm.nl — THE GUID-IDENTITY LAW (four registers share one /export.aspx,
  the GUID is the register's identity, the transport cache key folds sorted params so each
  caches independently; robots bans only /sitecore — query strings legal here, the FCA
  contrast); the cp1252-semicolon law (holder names contain commas — stdlib csv delimiter=';',
  never comma-split; 'à' verbatim); the footer-stamp law (each file ends with a 'Datum laatste
  update' row — stripped, rides as updated_at); the dual-form law (csv ISO dates vs xml US
  dates — csv only); the comma-percent law ('4,73 %' verbatim, never floated). Census: short
  735 + 21,949, holdings 311,091 rows × 23 cols (114MB, TTL 7d, always sliced client-side,
  default page 50), directors 9,645. `ie-cbi` rides www.centralbank.ie — the sfvrsn roll law
  (the xlsx href's Sitecore token rolls on every republish, 973→977 within the probe week —
  the page is re-scraped before every file fetch, the full href rides the file op, pinning the
  token serves stale forever); the stale-title law (the Historical tab's in-sheet title still
  reads 'Current' — the TAB NAME is the scope truth); the corner-header shape; the
  fraction-unit trap (the % column stores a fraction — 0.006 = 0.6%, rows carry raw + honest
  percent); the serial-date law (1899-12-30 epoch); the python-stack law (curl gets 0B — the
  urllib transport is the only working client). Census: current 51 (4 at the mid-day republish
  census) + historical 563. `no-ssr` rides ssr.finanstilsynet.no (OpenAPI 2.0.0 self-describing)
  — the spec-path law (/api/v2/instruments/export-csv; the older /api/v2/export-csv 404s); the
  schema-drift law (v2 nests THREE levels instrument→events→activePositions — the v1 remembered
  shape is gone, re-verify on every wrap bump); the 24-month rolling window (not an archive —
  full history lives in the FCA/NL faces); the case-duplicate law (holder names verbatim in
  both cases); the US-date law (the aggregate csv MM/DD/YYYY verbatim). Census: 106 instruments
  json 1.5MB, 10,521 flattened holder positions × 127 holders, aggregate 3,463 rows.
  `dk_ft_short_positions` is the FIRST CROSS-DOMAIN PROVIDER ID REUSE — one host one politeness
  bucket beats domain purity: www.finanstilsynet.dk already holds its legal-domain bucket at
  0.25 rps / burst 2 and the company module declares the legal module's 0.25/2 verbatim (the
  in_sebi/tr_spk precedent was same-agency different-bucket; dk-ft is the same-bucket true
  reuse); its own laws: the monthly-file law (the theme page lists the two most recent
  {yyyy-mm}-ss-over-05-pct.xlsx holder-level files, latest rides the fetch — new month new
  cache entry; the -01 aggregate decoy never matched), the four-sheet law (English parsed,
  Dansk index-identical fallback), the index-map law (9 columns by position), the dual-CVR law
  (foreign registry ids verbatim), comma-decimal '1,47'→1.47+raw. Census: 2026-10 file 9,328
  rows with history back to 2012-11-01. `fi-finsa` rides www.finanssivalvonta.fi — THE
  PAYLOAD-SHAPE GATE (the DataTables endpoint answers ONLY the faithful named-column
  server-side state + X-Requested-With: XMLHttpRequest — numeric column keys or a bare payload
  get HTTP 500; no cookie/Referer needed, the honest agentdata UA passes) and the native-paging
  law (offset/limit map onto start/length — the SERVER pages, total rides recordsTotal; percent
  values are honest floats, the IE fraction contrast). Census: current 32, all 11,059 back to
  2013. `se-fi` rides www.fi.se — SWEDEN's registrar, not Finland (fi-finsa is the Finnish
  supervisor) — the dead-route law (the page still renders ~333 Emittent?id={LEI} hrefs but the
  holder-level detail behind them 404s SERVER-SIDE on every variant post-re-platform —
  aggregate only until FI.SE rebuilds, re-probe on bumps) and the LEI-cell law (rows gate on
  cell[1] matching [A-Z0-9]{20} — no header-text dependence). Census: 333 distinct LEIs, the
  dead-route verified on four href variants with cookie warm. `hk-sfc` rides www.sfc.hk — the
  robots-path law (robots bans /dod/ /sfcprd/ /dodWeb/ /publicregWeb/ /productlistWeb/ but
  ALLOWS /-/media/ — the weekly CSVs are open; the page path is case-sensitive canonical,
  copied verbatim); the newest-first law (the index lists newest first — the pick is the max
  date token, never the last href, which is the 2012-08-31 oldest); the deterministic-URL law
  (the ?rev= buster is omittable — the scraped href is split at '?'); the aggregated-only law
  (HK holder-level detail is legally confidential — this is the whole public surface); Stock
  Codes carry NO leading zeros, utf-8-sig BOM, DD/MM/YYYY verbatim. Census: 742 weekly files
  back to 2012-08-31, latest file 1,269 rows, the 2012-08-31 file 98 rows. Rate limits
  uk-fca/nl-afm/ie-cbi/no-ssr/fi-finsa/se-fi/hk-sfc each 1/1, dk-ft the shared 0.25/2 bucket;
  TTLs uk-fca history 1d / aggregated 1h / reportable 7d, nl-afm short 1h / holdings 7d /
  directors 1d, ie-cbi/no-ssr/fi-finsa/se-fi 1h, dk-ft/hk-sfc 1d; rate-limits v1.67 (198
  providers / 342 faces); offline pins tests/test_flat_0380.py (23 tests — every engine's
  transformation laws covered offline via law-faithful fixtures: the in-test xlsx builder, the
  BOM CSVs, the cp1252 semicolon bodies, the sfvrsn page+xlsx pair, the v2 nest JSON, the
  DataTables payload-shape asserts, the LEI-cell HTML, the newest-first index; the per-engine
  test files are CONSCIOUSLY SKIPPED this batch — the flat FacesSmoke already pins each
  engine's laws offline, the E22 test_de_bf/test_de_eqs pattern is not replicated). Pinned
  live: the FCA history census 108,851/602/921, the aggregate 431+11,700, reportable 1,365,
  the AFM quartet 735+21,949+311,091+9,645, the CBI 51+563 with the sfvrsn roll observed, the
  SSR 10,521+3,463, the DK 2026-10 file 9,328, the FI 32+11,059, the SE 333 LEIs, the SFC 742
  files / 1,269 rows latest. Acceptance: full live probe (2026-11-27) + the offline suite
  green.

- 2026-11-27 (entry 116): **0.3.79 batch E22 — the Frankfurt search-family universe +
  the EQS disclosure wire: eight faces on TWO new providers (+8 faces born flat,
  322→330; 189→191 providers, company 145→153; DE pure deepening, zero new
  jurisdictions — the 37-stamp set holds; providers `de-bf` + `de-eqs`, both keyless;
  live-probed end-to-end 2026-11-27 tmp/probe-e22/, 18/18 green)** — `de-bf` rides
  api.boerse-frankfurt.de, the Spring Boot REST search family behind no gate (THE
  CORS LAW: Origin/Referer NEVER sent — the stack 403s cross-origin lookalikes, the
  honest agentdata UA answers 200 bare; the search family is POST-only, a
  {lang,offset,limit} JSON body — GET query strings are not the contract; the
  quote-block strip — the red line at the projection level: equity rows project to
  identity+keyData+sustainability with overview/performance dropped, ETP rows keep
  the fund-identity half of overview (AUM/TER/SFDR/venue) and drop the five quote
  keys + performance; the drift law: recordsTotal moves daily — equity 15,664→14,599
  in four days — carried as total, never pinned, the total_count endpoint is
  redundant; the index-filter co-send law: --index ISIN co-sends
  stockExchanges:["XFRA"], DAX 40/40; the ranking strip: members →
  {isin,slug,instrumentName}; the public-shell law: non-search data endpoints answer
  200 with a 2-byte {} — price_information/single + equity_key_data alpha/beta are
  EXCLUDED faces, recorded never wrapped; the criteria dictionary is a 1.86MB
  six-section list, indices 21,502 — slice with --section). `de-eqs` rides
  www.eqs-news.com, a 26-year WordPress disclosure wire over six categories
  (corporate / ad-hoc §15 WpHG / voting-rights §40 / directors-dealings §138 /
  uk-regulatory / other-CMI) — THE ROBOTS STANCE: ~128 named AI-bot UA groups are
  Disallow:/ while the wildcard User-agent: * carries Allow: / — the SDK's honest UA
  is not a named bot, the wildcard governs (verified live; never the admin-ajax POST
  family, the charts-gateway Bearer door, or the tenant static keys); the
  search-surface law (/search-results/ is the only query door; searchtype a closed
  4-set validated locally — wrong values silently degrade to "all"; pagination rides
  the plain GET /search-results/page/{N}/); the item-anchor law (rows = <a
  data-api-type="news"> carrying news/company UUIDs + isin + a single-quoted-JSON
  languages dict; the noisin{n} sentinel → null); the join law (an ISIN/WKN
  searchword resolves directly — DE0007164600 → sap-se; the companies section
  carries the company_feed coordinates); the article slice law (the sidebar marker
  sits INSIDE an opening tag — the cut lands at the last unterminated tag-open); the
  table-heavy law (a transaction-in-own-shares note = 1 clean paragraph + 6 tables —
  a 47-row EUR and an 18-row GBP ledger, the issuer-LEI and ISIN cards; projection =
  paragraphs + cell-cleaned tables, the ledger rides as data); the feed-window law
  (company_feed/latest are server-rendered 30-item windows, data-page-limit=30,
  page 1 only — deeper pages ride the banned admin-ajax; sweep over time); the miss
  law (no-hit = 200 with zero rows, honest empty). Rate limits de-bf 1/1, de-eqs
  1/1; TTLs equity/etp search 1d, ranking 1h, criteria 7d (eqs: search 1h, article
  1d, feed 1h, latest 10min); rate-limits v1.66 (191 providers / 330 faces);
  offline pins tests/test_flat_0379.py (16) + the engine laws test_de_bf.py (12) +
  test_de_eqs.py (19). Pinned live: equity p1 recordsTotal 14,599, ETP 3,662, DAX
  ranking 40/40/40, criteria indices 21,502, the sap search 25 rows, the
  DE0007164600 → sap-se join, the page-2 walk, the Cairn Homes article 6 tables/84
  rows with LEI 635400DPX6WP2KKDOA83, the SAP feed 30/30, the home 30.
- 2026-11-27 (entry 115): **0.3.78 batch E21 — the TMX Canada directory + GraphQL
  gateway family: thirteen faces, ONE provider over TWO hosts (+13 faces born
  flat, 309→322; 188→189 providers, company 132→145; CA pure deepening, zero new
  jurisdictions — the 37-stamp set holds; provider `ca-tmx` keyless — www.tsx.com
  /json/company-directory/* JSON for the four directory faces + app-money.tmx.com
  Apollo GraphQL POST for the nine gateway faces (absolute-path ops, the
  hk_hkex/edgar_xbrl/gb_lse precedent; Origin/Referer ride only on the gateway;
  introspection production-OFF — contracts excavated from webpack chunks);
  live-probed end-to-end 2026-11-27 tmp/probe-e21/)** — **the E10 deferral CLOSES**:
  tsx.com's 2026-11-18 AWS WAF JS challenge keyed on EXIT-IP REPUTATION WINDOWS,
  not headers (the 2026-11-23 and 2026-11-27 egresses answered clean 14/14) and
  the dual-stack probe passed bare-UA urllib on BOTH hosts — NOTHING curl-pinned
  (the nasdaq-nordic contrast). Directory laws: the prefix search is
  NAME-OR-SYMBOL (single-letter scans carry ~10% name-only rows; rows are
  company-level with multi-instrument children — .U variants and AB classes, 17
  of 140 TSX "a" rows; the envelope {last_updated,length,results,isHttpError}
  with length authoritative and last_updated the census instant shared by all
  four ops); recent/delisted are ROLLING ~12-week windows with NO pagination
  (?page byte-identical — monthly sweep is the archival duty) while suspended is
  a PRESENT-STATE register (name/symbol only, the nasdaq_nordic_trading_halt
  analogue). Gateway laws: the profile face pins a 41-field selection STRIPPED AT
  THE QUERY LEVEL (the quote block — prices/volumes/ranges/52-week/moving-averages
  — never enters the request; WORD-level, priceToBook/priceToCashFlow are kept
  fields; RY 39 live keys + 2 null); short interest rides the bi-weekly register
  (RY 2026-11-25: 11,960,786); insider_transactions runs monthDuration 1..120
  (12≈480 rows, 120≈4,177 rows ≈ ten years, the SEDI ceiling) with
  insider_activities as the three-window aggregate; index constituents take
  ^-prefixed symbols (^TSX 215 members + the keyData ratio card — index price
  history stays out); WSH events keep the data.quote.data event-LIST shape with
  MM/DD/YYYY dates verbatim (Wall Street Horizon upstream, ISIN aboard); filings
  are METADATA-ONLY (urlToPdf lands on app.quotemedia.com whose robots bans
  /data/ — the pointer kept, never fetched); dividends paginate page
  1..500/batch 1..100; instrument search is the cross-exchange resolver (keywords
  1..80, includes US cross-listings). **Carried fix disclosed**: E20's
  nasdaq_nordic engine dropped cache/no_cache on every call — the ten faces' TTLs
  never engaged; threading fixed in this batch for BOTH modules, pinned by the
  cache-threading law test. Politeness: ca-tmx 1 rps; TTLs profile/dir_search/
  dividends/insider/insider_activities/constituents/instr_search 24h,
  delisted/recent/suspended/short_interest/filings/wsh 1h; rate-limits v1.65 (189
  providers / 322 faces). Offline nails `tests/test_flat_0378.py` +
  `tests/test_ca_tmx.py`; company-thirdparty-api-design.md §4.55; command-naming
  rows 310-322; mapping/company.md 13 booklets)
- 2026-11-24 (entry 114): **0.3.77 batch E20 — the Nasdaq Nordic four-venue screener family +
  the MFN Nordic disclosure wire: thirteen faces, two providers (+13 faces born flat, 296→309;
  186→188 providers, company 119→132; SE is jurisdiction #37 — the first new stamp since E15;
  provider `nasdaq-nordic` keyless on api.nasdaq.com/api/nordic — the Akamai JA3 gate makes
  transport="curl" LOAD-BEARING for the first time, ten ops all curl, envelope {data,messages,status};
  400-10003 not-found law (notFound=[400], a ledger first); star-family 200-shell; 100-row window;
  default-segment trap (MAIN_MARKET needs segment, FIRST_NORTH takes none); 42-key superset row law
  (23 quote/volume columns stripped, the red line) + the summary strip as a live key census
  (sharePriceChange×6 + priceNotation caught in-batch, never shipped); provider `se-mfn` keyless on
  mfn.se — JSON Feed content-negotiation reversal (Accept: application/json answers the spec, HTML
  to browsers; robots bans URL suffixes only), wire/issuer_feed/article three faces, soft-404 vs
  honest-404 double; five-venue census Σ=1,112; live-probed end-to-end 2026-11-24 tmp/probe-e20/;
  offline nails tests/test_flat_0377.py + tests/test_nasdaq_nordic.py + tests/test_se_mfn.py;
  rate-limits v1.64; company-thirdparty-api-design.md §4.54; command-naming rows 297-309 + tally
  (E18 tally debt repaid same batch); mapping/company.md 13 booklets; SE the 37th jurisdiction
  stamp)
- 2026-11-24 (entry 113): **0.3.76 batch E18 — the LSE exchange-universe family: ten
  faces, ONE provider over THREE hosts (+10 faces born flat, 286→296; 185→186
  providers, company 109→119; provider `gb_lse` keyless — apidata.londonstockexchange.com
  REST + www.londonstockexchange.com + cache-api.lsegissuerservices.com under ONE id,
  the ext-10 multi-host precedent; module id `gb_lse`; live-probed end-to-end
  2026-11-24 tmp/probe-e18/)** — GB pure deepening, zero new jurisdictions (36 held);
  the G7 exchange-universe axis COMPLETES SEVEN OF SEVEN (US/JP/FR/IT/DE + now
  GB-LSE; the 0.3.74 note "GB rides the FCA regulator's Official List/NSM/FIRDS, not
  an LSE exchange feed" is superseded — LSE's own surface is keyless and
  company-axis; CA remains CSE-only, TMX WAF-gated). The quote surfaces stay OUT —
  instrument-summaries, trade-summaries, rdp/v1/pricing, cmdf/v1/tmv, tradingstatus,
  validate, AIM advisers, the fdc/token→samllogin→tns tick chain and OHLCV bars are
  MARKET-DATA (licensed goods, the red line). ① `gb_lse_universe` walks five sitemap
  books — 62,713 quote pages (probe-day split: equity 5,761 / bonds 45,455 / etps
  5,471 / others 2,032 / turquoise 3,993); the quote-page URL IS the tidm
  enumeration (UK ticker BARC + international SEDOL 0A00 forms). ② The apidata card
  faces (`gb_lse_security_master` / `gb_lse_bond_details` / `gb_lse_ric_lookup` /
  `gb_lse_index_membership` / `gb_lse_fundamentals`) ride the ENVELOPE LAW (every
  answer is {"statusCode":200,"message":…,"data":…} — the SDK unwraps data, non-200
  surfaced honest) and the 200-EMPTY TRANSIENT law (an empty payload re-asks once
  no-cache before an honest upstream_unavailable — never read as a coverage
  boundary). Live: BARC security card (ISIN GB0031348658); bond card with
  maturityDate null — LIVE REVERSAL: securitybonddetails is the GENERIC security
  card, equities answer too (the research doc's "equities answer 404" was wrong);
  unknown tidm = honest upstream 404 → found=false; ric BARC→BARC.L; index
  membership = indexCode/indexName/indexWeight parallel comma lists strict-zipped
  with a length-mismatch guard (BARC 9/11 slots, UKX 2.23% — weights drift daily,
  never pinned); fundamentals PE 8.13 / mcap 52,831.47. ③
  `gb_lse_issuer_address`/`gb_lse_issuer_profile` — LIVE REVERSAL #2: the profile
  code is the nrdp displayissuercode NOT the ticker (VOVOD = Vodafone — 33
  instruments, admissiondate 1988-10-26; VOD and BASDE honest 404/empty →
  found=false, never fabricated — BASDE is BARCLAYS' OWN issuerCode, so the
  profile miss doubles as proof the IR-card coverage is issuer-opted; the
  issuer_address card answers live: 1 Churchill Place E14 5HP +
  www.barclays.com). ④
  `gb_lse_rns_archive`/`gb_lse_rns_article` ride the www news-article pages:
  archive floor 2024-11 (older months = S3 AccessDenied 403, refused LOCALLY, never
  sent); the slug is the category-company melt parsed via rpartition; articleBody
  is a JS-string regex with \x22/\uXXXX/\/ decode; metadata rides the RichTextGrid
  (Company information / RNS Number / Released On / Source); ISIN
  [A-Z]{2}[A-Z0-9]{9}\d; form-8-3 ≈5,077 filings live 2026-10; the form-8-3
  easyJet/Hudson Bay article live 54,674 chars with full metadata. Batch laws, all
  probe-pinned: HEADER-FINGERPRINT INTERMITTENT (bare UA answered 200 where the
  2026-11-23 probe demanded Accept+Referer — the headers ride anyway, zero
  downside); WWW DEGRADE-TRANSIENT (a degraded 200 with articleBody absent re-asks
  once no-cache — the same URL answered the full 165KB page minutes later under
  EVERY header combo incl. the SDK's own UA; the fresh answer overwrites a poisoned
  cache entry; a page that stays body-less is a genuinely removed article);
  PATH_SAFE (the article op's {url} template carries category/hash slashes —
  default quoting mangles the path into %2F → a 200 shell without articleBody;
  op-level path_safe:"/", the TNA 0.3.7 document_uri law); META-THREADING (every
  face return carries a truthy `_meta` — _flat_env filters None but an EMPTY metas
  list crashes enrich_source; honest-404 returns carry _observed_meta, the nz_nzx
  law). Docs fix-forward disclosed: the 0.3.75 §9.6 roll had shipped as a DUPLICATE
  (a compressed draft between 0.3.73 and 0.3.74 + the full block) — the draft
  removed in this batch. Politeness: gb_lse 1 rps; TTLs bond/ric/address/article
  1d, fundamentals/index/profile/master/universe/archive 1h; rate-limits v1.63 (186
  providers / 296 faces). Offline nails `tests/test_flat_0376.py`. Verified:
  offline suite + live calls (2026-11-24, all ten faces green end-to-end incl. the
  honest-404 pair and the 2024-09 floor refusal). **Changelog window close
  (eighteenth)**: entry 101 moved verbatim to `docs/domains/api-changelog.md`.

- 2026-11-23 (entry 112): **0.3.75 batch E17 — the EDGAR holdings-disclosure family:
  three faces, ZERO new providers (+3 faces born flat, 283→286; providers hold 185,
  company 106→109; reuses `edgar_cik` submissions + `edgar_arch` Archives index/doc,
  both keyless; module id `edgar_ownership`; live-probed end-to-end 2026-11-23
  tmp/probe-e17/)** — US pure deepening, zero new jurisdictions (36 held); the
  ownership layer under the filings line (submissions = index, fts = hits, xbrl =
  facts, arch = bytes, ownership = WHO OWNS WHOM). ① `us_sec_13f_holdings` parses
  the 13F-HR informationTable (Berkshire Q3-2026 live: 89 positions, value sum
  $304,196,581,325, ALLY carried on two rows by two joint managers — other_manager
  is the joint-filing surface); ② `us_sec_form4_transactions` parses the Form 4
  ownershipDocument (Upstart live: 2026-11-20 officer sales, S-code rows with
  price/shares/post-holdings, non_derivative first then derivative); ③
  `us_sec_13dg_stakes` parses both structured eras of Schedule 13D/G (Inseego live:
  Royce 13G/A 30,000 sh .18% AND the Nokia group 13D 2,721,196 sh 14.2% — twin
  namespaces schedule13g/schedule13d, twin filer layouts, issuerCik vs issuerCIK
  spelling; legacy SC 13D/G HTML-era filings ride parsed=False with doc_url —
  metadata only, never fabricated). Batch laws, all probe-pinned: XSL-SHELL
  (primaryDocument points at the human rendering shell for 13F and 13D/G — the raw
  XML sits at the accession root via the index op, never via primaryDocument; Form 4
  is the exception, its primaryDocument IS root-level); ROOT-XML PICK (13F table =
  root xml minus primary_doc.xml, 'info'-named preferred, ambiguous → usage_error
  naming candidates); NAMESPACE (localname matching throughout — the three schemas
  mix default namespaces and no-namespace); VALUE-UNITS (13F value thousands→whole
  USD at 2023-Q1, judged on reportDate, value_units rides the card); FORM-STRING
  (13D/G enumeration = the eight-string SCHEDULE∪SC union — submissions carries both
  families, Royce's window holding 121 + 727); PTR NEGATIVE (STOCK Act forms
  PD/PTXA/PTR answer zero in EDGAR — congressional trading disclosures live in the
  House PDPC/Senate EFD systems, out of this batch); GRANDCHILD-VALUE (Form 4 wraps
  transaction fields <X><value>…</value></X> — postTransactionAmounts TWICE, the
  count sitting in the grandchild; natureOfOwnership likewise value-wrapped).
  Shared-helper fix-forward
  disclosed: edgar_arch.index_rows' is_document regex widened to include .xml —
  13F accessions are XML-ONLY directories and the htm/html/txt-only regex had
  misclassified a REAL filing as the bogus-accession scaffold shape (the scaffold
  gate itself is untouched: ghost rows are .htm/.txt; the E11 fixtures verified
  safe). Volume pins 2026-10-01..11-23: 13F-HR 9,606 filings; SCHEDULE 13D 496 +
  13D/A 366 + 13G 2,545 + 13G/A 1,826; Form 4 ~270 per trading day. Politeness: no
  new bucket — the family rides the existing 5/5 www.sec.gov family buckets
  (submissions + arch) inside the official 10 req/s; TTLs 7d both (filed documents
  and the recent-window index are frozen history); rate-limits v1.62 (185
  providers / 286 faces — edition bump carries the face counts, no new bucket). Offline nails `tests/test_flat_0375.py`. Verified: offline
  suite + live calls (2026-11-23, 13F 89-row Berkshire card / Form 4 Upstart /
  13D/G Inseego issuer-side + Royce filer-side, all green; the Form 4 smoke
  re-run after the fixture-driven parser fix — post_shares 38,963 live on the
  Upstart row). Three release-blocking
  bugs caught and fixed before release: the 13G filer-card
  extractor used a value-inner probe that answers None on every field (filers[{}]
  empty cards — the fields are direct-text children and the four powers live INSIDE
  a wrapper), the 13D twin layout + issuerCIK spelling was unhandled (filers[]
  empty + issuer_cik null), and the Form 4 post_shares probe stopped one level
  short of the grandchild <value> (the field silently vanished — the fixture run
  caught it, the live smoke row0 had shipped without it). **Changelog window close (seventeenth)**: entry 100
  moved verbatim to `docs/domains/api-changelog.md`.
- 2026-11-23 (entry 111): **0.3.74 batch E16 — the UK FCA data-API family + the EU ESEF
  register: six faces, two providers (+6 faces born flat, 277→283; 183→185 providers,
  company 100→106; providers `gb_fca` + `eu_esef`, both keyless, live-probed end-to-end
  2026-11-23 tmp/probe-e16/)** — GB/EU pure deepening, zero new jurisdictions (36 held);
  with the FCA Official List the G7 exchange-universe axis stands at six of seven (the
  GB source is the FCA regulator's Official List/NSM/FIRDS, not an LSE exchange feed;
  CA remains CSE-only with TMX WAF-gated — the E15 "CLOSES" wording was an overclaim,
  corrected across the docs in this batch). ① `gb_fca_firds_search`/`gb_fca_nsm_search`/
  `gb_fca_official_list`/`gb_fca_official_list_activity` ride api.data.fca.org.uk —
  POST /search?index=<idx> over four indexes (nsm-search 5,570,535 regulatory notices /
  official-list-main 15,160 / official-list-daily-activity 119,810 / firds-view 169.6M
  reference-data records) behind a shared ERROR-SHAPE law: a malformed body = 404
  "Unable to search the data" re-raised upstream_unavailable, while a WRONG FACET VALUE
  = a silent 200 with total 0 (never a fabricated empty — filters are validated locally
  against the measured vocabularies: 138 NSM types, 11 listing categories strict, 4
  activity kinds required, 6 FIRDS criteria keys). Per-index date laws: NSM and
  activity take full ISO `YYYY-MM-DDTHH:mm:ssZ` while OL/FIRDS take dd/MM/yyyy, and
  FIRDS REQUIRES a to-bound (the SDK fills 31/12/2099 FAR_FUTURE). The 10,000 window
  law (from+size ≤ 10,000 checked locally; SDK page cap 5,000). Rows carry populated
  fields only — nulls are omitted per row (a settled Barclays OL row shows 8 keys, a
  placeholder Dorada row 5). NSM is TWO-PATH (text needs latestFlag:"Y" +
  primarySearch [{document_content,[mode,phrase]},{headline,…}] while criteriaObj
  members are LIST-typed: lei/type/source/format/tag_esef/company); activity takes
  its date criteria as the OBJECT securityActivityDateCriteria (not a criteriaObj
  member) and security_activity is a locally-validated closed set of four; FIRDS is
  keyword XOR criteria (the keyword body is {from,size,keyword} only), always carries
  techattrbts_nvrpblshd=false (the never-published records stay unexposed) plus
  active_flag=Y unless --include-inactive; MIC/LEI/ISIN/CFI are uppercased with shape
  validation; artefact links are absolutized under data.fca.org.uk/artefacts/.
  Compliance posture: robots Content-Signals search=yes/ai-train=no/use=reference; the
  NSM UI's click-through disclaimer is a UI gate only — the keyless data API is the
  open channel; the SPA's collectAnalytics endpoint and its honeypot URL are NEVER
  called, and a Range header is NEVER sent to data.fca.org.uk (10054 connection
  reset — measured). ② `eu_esef_filings`/`eu_esef_facts` ride filings.xbrl.org — the
  ESEF filings corpus (27,817 filings / 7,505 issuers / 28 countries; GB 2,982
  filings / 806 issuers, DE/IE absent) as a JSON:API where filter is a JSON list
  [{name,op,val}] compactly serialized plus a MANDATORY sort; page[size] ≤ 1000 and
  beyond-last-page = 200 with an empty data[] and unchanged meta.count (an honest
  empty page, not an error). The fxo_id shape is
  {LEI}-{YYYY-MM-DD}-ESEF-{CC}-{seq} (-0 original, -1+ amended — the amendment flag
  parses off the tail); the facts face picks by-LEI the latest-processed same-period
  filing WITH a json_url, rides the filing's ABSOLUTE json_url (host-guarded), and
  applies the XBRL-JSON period law (durations are END-EXCLUSIVE; a midnight instant =
  the day after → inclusive end = raw − 1 day) with a wildcard concept filter that
  matches the taxonomy-agnostic local name (Revenue* catches ifrs-full:Revenue);
  `published` is null on every GB row (not exposed). Politeness: gb_fca 0.5/2; eu_esef
  0.1/2 — the upstream clamps at ~10 requests/min with 429s (measured), so the SDK
  rides a polite 0.1 rps, and the upstream's contact-UA request is left to end users
  (AGENTDATA_CONTACT; the default UA stays agentdata/<version>); TTLs nsm 15min /
  official_list 6h / activity 1h / firds 6h / esef filings 6h / filing 1h / facts 7d;
  rate-limits v1.61 (185 providers / 283 faces); offline nails
  `tests/test_flat_0374.py` (28). Verified: offline suite + one live call per face
  (2026-11-23, 6/6 green). Three fix-forward bugs caught by the offline tests before
  release: firds_search dropped its date_field forwarding (the CLI flag would have
  been silently ignored), the ESEF wildcard matched the prefixed concept only, and
  faces.gb_fca_nsm_search's `company` filter param shadowed the package import.
  **Changelog window close (sixteenth)**: entry 99 moved verbatim to
  `docs/domains/api-changelog.md`.

- 2026-11-20 (entry 110): **0.3.73 batch E15 — the Xetra/Frankfurt T7 universe trio + the
  KRX Global pair: five faces, two providers (+5 faces born flat, 272→277; 181→183
  providers, company 95→100; providers `de_xetra` + `kr_krx`, both keyless, live-probed
  end-to-end 2026-11-20 tmp/probe-e15/)** — DE/KR pure deepening, zero new jurisdictions
  (36 held); de_xetra takes the G7 exchange-universe axis to five of seven (after
  CH/CA-via-CSE/IT/JP/AT/AU/HK/NZ; GB has no exchange feed and TMX is WAF-gated —
  "CLOSES" was an overclaim, corrected in 0.3.74)
  and kr_krx is Korea's fifth pillar (its first exchange face). ①
  `de_xetra_instruments`/`de_xetra_newsboard`/`de_xetra_newsboard_search` ride
  cashmarket.deutsche-boerse.com (the site self-describes "formerly xetra.com"; robots
  zero Disallow): the T7 allTradableInstruments CSV lives at a BLOB-HASH path
  (/resource/blob/{id}/{hash}/data/t7-*.csv) that VERSIONS on every upload — the link is
  re-parsed from its landing page on EVERY fetch (page TTL 1h < CSV TTL 6h); the Frankfurt
  variant hangs UNDER the Xetra section (…/Tradable-Instruments-Xetra/boersefrankfurt,
  filename t7-xfra-BF-…) while /Tradable-Instruments-Frankfurt/Downloads is a 404 DECOY;
  the {blob_path} op substitutes a FULL https URL (extension 10 — the edgar_xbrl tickers
  precedent); CSV shape: ';' separated, rows 1-2 metadata (Market + Date Last Update — the
  snapshot anchor), row 3 the header, 153 columns VERBATIM, a BOM present on some fetches
  only (transport's text channel decodes plain utf-8 — the parser strips \ufeff as the
  backstop, offline-pinned), and counts drift DAILY (ETF 3,204 vs 3,179 three days apart —
  never pinned; XETR ≈5.5k rows, XFRA ≈56k bond-heavy); api.live.deutsche-boerse.com is a
  CATCH-ALL {} shell (every endpoint answers 200 with a 2-byte {}, null paths echo the
  same shape — the null-path contrast law; negative, never touched). The Newsboard RSS
  (4091644!rss) is a 100-item ROLLING window (~15h — hourly polling is the no-loss
  cadence) with venue-prefixed titles (XETR:/XFRA: + event class + ISIN or mnemonic —
  venue/event split off the title, all filters local and combinable); the search face
  (4091644!search) is FULL HISTORY (delisting notices back to the 2020 number block ride
  ISINs in the href paths), pageNum rides STATELESSLY (page 1 answers without the
  gzip+base64 state token the page emits), 100 hits/page, and each hit is an
  anchor-wrapped quad (href/date/tagline/text — the link lives OUTSIDE the
  search-result-content div). ② `kr_krx_listed`/`kr_krx_indices` ride global.krx.co.kr —
  the OPEN portal of the three-sister gate family (data.krx.co.kr is a member wall +
  Akamai bm_s; kind.krx.co.kr is WAF-gated; global robots `Allow: /` verbatim — one
  institution, one policy per portal; enumerate the family before declaring an exchange
  dead). The listed universe runs the OTP DOUBLE-STEP: POST GenerateOTP.jspx (name=form ×
  bld) mints a one-shot base64 code, posted back 2s later with {market_gubun, code,
  bldcode} → block1 = the whole universe ONE-SHOT (~2,769 rows × 10 cols, no paging; All
  reconciles with kospi 781 + kosdaq 1,834 + konex 154). THE BLD IS THE FULL PATH FORM
  GLB/03/0308/0308010000/glb0308010000 (off the hosting page's <form data-bld>) — the
  endpoint name GLB99000001 is the form ACTION, not the bld; a wrong pair answers 200
  with ZERO BYTES (the silent-empty law — re-verified live during the probe: bld as the
  endpoint name → 0 bytes). The one-shot code NEVER enters the cache key (it would defeat
  the cache — every call re-mints): the grid caches under a hand-rolled code-less key
  (cache_key_for "grid" × {market_gubun, bldcode}), the OTP mint always rides cache=None,
  and a repeat listed() call is a pure cache hit with zero OTP mints (offline-pinned).
  Numbers keep verbatim comma strings + lst_stk_vl_num/cpt_num/par_pr_num int companions
  (the Wiener decimal law's Korean sibling); std_ind_cd is a 2+2+2 six-digit hierarchy
  filtered by PREFIX ('07'/'0746'/'074604' all legal); the indices face rides the FREE-OTP
  family (main.jspx?bld=index_list — a plain GET, no OTP dance) with cmpr_rt kept as
  upstream's raw scientific-notation string VERBATIM (never re-formatted; the index set
  drifts — 5 on the probe day). Politeness 1/1 both (kr_krx concurrency 1 — the OTP pair
  is two calls back-to-back with the measured 2s gap); TTLs CSV 6h / landing 1h / RSS
  30min / search 1h / grid 6h (the universe turns over slowly) / indices 15min;
  rate-limits v1.60 (183 providers / 277 faces); offline nails `tests/test_flat_0373.py`
  (27). Verified: offline suite + one live call per face (2026-11-20, 5/5 green).
  **Changelog window close (fifteenth)**: entry 98 moved verbatim to
  `docs/domains/api-changelog.md`.

- 2026-11-19 (entry 109): **0.3.72 batch E14 — the NZX dehydrated-state trio + the SIX

  official-notices pair: five faces, two providers (+5 faces born flat, 267→272; 179→181

  providers, company 90→95; providers `nz_nzx` + `ch_six_onot`, both keyless, live-probed

  2026-11-19 tmp/probe-e14/)** — the completeness axis continues; NZ and CH both held

  (36 jurisdictions — zero new); NZ gains its EXCHANGE-family face alongside the nzco

  register face, and ch_six_onot is the SECOND provider on the six-group.com host (the

  sheldon notice pipeline vs ch_six_fqs's reference query — a service-family split, the

  edgar per-service precedent). ① `nz_nzx_listed`/`nz_nzx_company`/`nz_nzx_announcements`

  ride the Next.js SSR DEHYDRATED STATE (props.pageProps.dehydratedState.queries inside

  __NEXT_DATA__) — robots.txt disallows /api/ and /search, so the SDK touches SSR pages

  ONLY (the compliant surface IS the whole surface); the MASTER IDENTITY LAW: q0

  ["activeInstruments"] = the whole-exchange master 427 rows ×16 keys IDENTICAL on the

  NZSX/NZDX pages (the board picks only the quote panel — 178 equities / 135 bonds

  type F securityClass W; the master's F-class filter = 164); lastListedDate 3000-01-01

  = the CURRENT sentinel (the master is the ACTIVE set — delisted instruments vanish;

  snapshot-diffing is the harvest side's delisting ledger); the company face's four

  panels are labelled by their queryKey TAILS (k[1] for company/*, "instruments" for

  ["instruments","company",code] — the label-collision fix), summary carries the four

  governance anchors financialYearEnd{month,day} + auditor + solicitor + primaryRegistry

  + primaryListingVenue (TRA live: Staples Rodway / Chapman Tripp / Computershare),

  directors ride the official register verbatim (the 3000-01-01 endDate sentinel =

  current); a bad code = an HONEST 404 with EMPTY queries → found=false (the meta is

  the observation moment, never a fabricated body); the announcements face: ?page=2 is

  IGNORED server-side (every page dehydrates page 1) so NEWEST-200 = the whole SSR

  surface (max id 484034 probe day; --code/--type/--price-sensitive compose locally).

  ② `ch_six_official_notices`/`ch_six_notice_detail` ride the sheldon v2 endpoints

  (find.json + details/{noticeId}.json): the show* TYPE SWITCHES ARE DEAD (an

  8-combination matrix answered the identical bare window — server-side type filtering

  is gone; noticeType filters the fetched page locally and show* is never sent — the

  old recipe's show* semantics are stale); issuerWords IS ALIVE but a PAGE-1 SNAPSHOT

  (page 1 answers a partial 43 rows against totalCount 143, deeper issuer pages garble

  PERSISTENTLY — four retries all non-JSON); pageSize pinned 100 (200 breaks paging;

  1000 answers an empty itemList while totalCount still echoes — the silent-over-cap

  shape); the reachable ceiling is ~5 pages/window (totalCount 515 vs 415 reachable on

  the probe window) so windows stay ~1 week for full coverage; TRANSIENT FAILURES BOTH

  WAYS — garbled 200s (retry after 4s) and issuerWords 502s (retry after 8s), one

  no-cache patient retry each, a garbled body never cached as good; the DD-MM-YYYY

  shape is REFUSED (dash-stripping it yields a legal-looking 8-digit string with the

  day/year swapped — found by the module's own test, not by a live incident); the

  detail face's itemList[0] = 11 keys with the full text (person/phone/valor often

  null, verbatim), FL (first-listing) titles are BARE DATE STRINGS (the semantics live

  in text), an empty itemList → found=false. Rate-limits v1.59 (181 providers / 272

  faces); offline pins test_flat_0372.py (25). Verified: offline suite + one live call

  per face (2026-11-19, 5/5 green + both negatives).



- 2026-11-19 (entry 108): **0.3.71 batch E13 — the CSE exchange pair + the HKEX

  Disclosure-of-Interests deep: five faces, two providers (+5 faces born flat, 262→267;

  company 85→90; providers `ca_cse` + `hk_hkexdi` — all keyless, live-probed end-to-end

  2026-11-19 tmp/probe-e13/)** — continuing the developed-economy mandate

  (the user's "keep building the APIs" ruling): the Canadian Securities Exchange gets its exchange-family pair

  (the 739-row listed universe + the issuer market card) and the user's hkex-deep ruling

  gains its second HKEX provider (di.hkex.com.hk — Disclosure of Interests): per-corp

  notice lists (six list faces as/cs/ns/ad/nd/an), the form body (fn= CS/DA/IR serials —

  tables verbatim + the Long/Short/LendingPool positions block + the

  controlled-corporations equity-penetration chain), and the C5 investigation-results

  stream (281 records probe morning, 313 by afternoon the same day — the stream grows;

  each serial a hard NSForm4 key feeding the form face; the 00700 filter answers an

  honest zero — Tencent is not under investigation). CA/HK

  already in-register, zero new jurisdictions, 36 held. `ca_cse_*`: Next.js head over

  WordPress, data rides the site's own /api/* JSON (build-manifest discovery); /en

  prefix + trailing slash MANDATORY (bare 308 → slashless 404 target); bad symbol = 200

  ZERO-BYTE body → found=false (the silent-empty law); `metatdata` [sic] dead upstream

  (removal_date 2022-07-01); trading_date per-row last trade. `hk_hkexdi_*`: the SESSION

  QUARTET ({__VIEWSTATE/__EVENTVALIDATION/__VIEWSTATEGENERATOR/cookie}) cached TOGETHER

  30min (the jp_jftc session-bound law generalized); corpn rides the six list links (the

  resolution page echoes only the stock code); the caption RIDES THE HEADER ROW'S FIRST

  CELL (anchor the first known header cell — never cells[0]); leading zeros are digits

  (digits+lstrip("0") both sides — "00700"≠"700" plain); the C5 banner rides its own row

  (the serial-shape guard); the positions signature "Total number of shares" runs before

  the generic header split; the DION floor 2017-07-03 refused locally. Two faces stay

  out on principle: the date-axis captcha wall (NSSrchDate — market-level anti-abuse;

  the corp/person axes are the legitimate keyless route) and SDW/CCASS searchsdw.aspx

  (upstream terms §2.3 forbid programmatic access). TMX re-probed 2026-11-19 — still the

  AWS WAF challenge, stays deferred. Rates ca_cse 1/1, hk_hkexdi 1/1 concurrency 1; TTL

  CSE listed 1h / company 5min; DI corp lists+session 30min / C5 1h / forms 24h.

  Rate-limits v1.58 (179 providers / 267 faces); offline pins test_flat_0371.py (27).

- 2026-11-18 (entry 107): **0.3.70 batch E12 — the developed-economy exchange
  universes + the HKEX deep: five faces, three providers (+5 faces born flat,
  257→262; company 80→85; providers `at_wiener` + `au_asx` + `hk_hkex` — all
  keyless, live-probed 2026-11-18 tmp/probe-e12/)** — under the user's "go deep on hkex" ruling (the ruling that also opened HK as the SDK's 36th jurisdiction — AT/AU were already in-register, HK carried no SDK face before; measured, not assumed) the batch pairs two missing exchange universes (AT/AU — **AU's first
  company-domain face**) with a three-face HKEX deep (universe / announcements
  search / announcement PDF bytes); AT/AU/HK all already in-register, zero new
  jurisdictions, 35 held. `at_wiener_borse_listed` (the E10 TLS deferral REVIVED
  same-day — the morning's *.factsetdigitalsolutions.com mis-chain was upstream's
  own, the afternoon re-probe got the clean DigiCert chain; the same-day-reversal
  law applied as written): the wienerborse.at segment tables carry the SPAN-STACK
  law (one td stacks values in nested spans/divs/<br> — Diff.%+abs, date+time,
  bid/ask price+volume; split on element boundaries or date+time glue into
  "18.11.202612:03:29"), the ISIN rides the company-page slug with a trailing
  slash, German numbers (comma decimals / dot thousands / Mio.×1e6 / Mrd.×1e9)
  parse into *_num with verbatim alongside. `au_asx_listed`: the THREE-PART CSV
  (banner as-at anchor / blank / header / data) where GICS Not Applic (303) and
  Class Pend (19) are legal values, not dirty data. `hk_hkex_securities`: the
  ListOfSecurities.xlsx universe (17,336 rows — 2,812 equities + 6,908 derivative
  warrants + 5,830 CBBC, hence securities not listed) parsed with stdlib zip+xml;
  the 18-column header verified verbatim — column P's header is a MULTILINE
  spread-table legend (the probe's stray-"4" reading was a probe artifact the
  header wall caught on the first live call — the wall working as designed,
  disclosed not laundered); the DIMENSION LIE (<x:dimension ref="A1:R8">
  understates reality — rows are the truth); column R the paired RMB counter code.
  `hk_hkexnews_search`: titleSearchServlet.do's DOUBLE-ENCODED JSON ({"result":
  "<escaped array>"} — two json.loads), three mutually-exclusive modes (stock —
  prefix.do JSONP resolves to stockId / title / codebook — the six eds codebooks
  GROW: tierone_e 15 probe → 20 live, lengths never pinned), market SEHK|GEM, two
  eras (t1/t2/t2g from 2007-06-25, document_type before — back to 1999-04-01),
  first/rowRange paging, full_url joined for the document face.
  `hk_hkexnews_document`: the E11 body-fetch pattern on /listedco/{link} (sha256 +
  content_latin1 lossless round-trip; 748,377B live anchor byte-identical with
  curl) and the birthplace of the PATH_SAFE law: an op whose {link} substitution
  carries slashes must declare path_safe="/" or build_url's quote glues the path
  into the HOST (www1.hkexnews.hk%2Flistedco…) and the proxy answers 400 Tunnel
  connection failed — a host-shaped URL bug, not a proxy bug (curl green on the
  same URL is the tell); SSRF prefix walls on both entry forms; no --text (PDF is
  not HTML — text extraction stays on the harvest line). One provider id, two
  hosts (www.hkex.com.hk + www1.hkexnews.hk), each with its own polite bucket —
  the edgar_xbrl precedent. Rates at_wiener/au_asx 1/2, hk_hkex 2/2; TTL
  securities 1d / search+codebooks 1h / documents 7d. Rate-limits v1.57 (177
  providers / 262 faces); offline pins test_flat_0370.py (38).
- 2026-11-18 (entry 106): **0.3.69 batch E11 — the SEC Archives body fetch: the
  `us_sec_filing_document` face (+1 face born flat, 256→257; company 79→80; provider
  `edgar_arch` keyless — the fair-access family's fourth member at 5/5 sharing the
  www.sec.gov host bucket with edgar_cik submissions and the edgar_xbrl tickers op;
  live-probed 2026-11-18 tmp/probe-e11/)** — the user asked "the US-listed-company 8-K/EX-99 body layer ⚠️ —
  indexes only, no body text: does our API really have no bodies?": verified in two layers (SDK faces =
  index / hit-metadata / XBRL facts only; the raw corpus line 8-K/10-Q/6-K is
  index-only too) and answered with the body-fetch face; the raw 6-K/8-K corpus
  harvest goes to the next batch plan. Laws: the SGML envelope two shapes (older
  filings wrap documents — fields run to end of line, inner = first <TEXT> to LAST
  </TEXT> so an embedded literal </TEXT> in quoted content still leaves the true
  outer close last; modern filings serve bare iXBRL — detection = body starts with
  <DOCUMENT>); index.json is a PURE DIRECTORY LISTING on every era (the type column
  is an icon name — text.gif/compressed.gif — not a document type; no
  isPrimaryDocument field even on 2026 filings, so the primary document comes from
  the submissions recent window via the edgar_cik provider — the cross-module
  precedent); the scaffold law ({adsh}-index-headers.html / -index.html / .txt ride
  every dir and the ghost “filename1.htm” placeholder marks the BOGUS-accession
  shape: the upstream answers 200 with a scaffold-only listing → upstream_not_found,
  never laundered as a legal empty dir; a document fetch on a bogus accession 404s
  honestly); the CIK path segment is mandatory (accession-only path 403s); the
  resolution ladder explicit --filename > submissions primaryDocument > index single
  candidate > usage_error naming candidates (accessions older than the ~1000-row
  recent window must disambiguate); accept='bytes' rides ext-9 latin-1 lossless,
  sha256 over raw bytes, decode chain declared charset→utf-8→cp1252→utf-8-replace,
  --text strips HTML with a stdlib HTMLParser (zero dependency); --list is the same
  face's directory mode (--list/--text mutually exclusive); TTL 7d (filed documents
  freeze).
- 2026-11-18 (entry 105): **0.3.68 batch E10 — the developed-economy exchange faces: five
  listed-universe/quote faces across SIX / Euronext / Borsa Italiana / JPX (+5 faces born flat,
  251→256; company 74→79; providers `ch_six_fqs` + `eu_euronext` + `it_borsa` + `jp_jpx`,
  169→173; jurisdictions 35 held, the FIRST Italian company face; all keyless, live-probed
  2026-11-18 tmp/probe-e10/)** — the developed-economy completeness axis (listed-company data
  first). ① `ch_six_fqs_search`: the SIX FQS command API — the COLUMN ORACLE (an invalid
  select name is 400-rejected verbatim; IssuerName/Symbol/ICB/MarketCapitalization invalid,
  IssuerNameFull/SecTypeDesc valid) is enforced LOCALLY, known-bad names never leave the
  process; price columns (ClosingPriceCHF/NumberInIssue) are opt-in under SIX's
  commercial-use caveat — never in the default reference preset; EQ's SBISector is empty on
  most rows (honest passthrough, never fabricated); TTL 15 min aligns delayMinutes.
  ② `eu_euronext_instrument_search`: the live venue resolver — one ISIN lists on MANY MICs
  (Air Liquide FR0000120073 → XPAR+MTAH+DPAR×2+ETLX), the join key is ISIN+MIC, the
  venue-specific symbol parses out of the html label, and the zero-hit answer is a single
  SENTINEL row ("No results found", empty isin/mic) the engine drops rather than counts.
  ③ `it_borsa_quote`: the dati-completi card by ISIN — SLUG-DECORATIVE (the {market} path
  segment is ignored upstream, only isin/mic are authoritative), lang pinned it (lang=en
  serves a different generic page), the SILENT-ERROR shape (unknown ISIN / mismatched mic →
  200 generic page with no metadata table → found=false, never a fabricated card), IT number
  parsing (dots-thousands, comma-decimals), and the extraction lesson of the batch: the
  page's first <strong> is the breadcrumb — a lazy .*? label BRIDGES to the first table pair,
  fusing a mega-label the ≤40 cap drops (found=false with the card in hand); a
  single-text-node label ([^<]*) cannot bridge, and the falsified content-negotiation theory
  is documented so nobody retries it. ④ `jp_jpx_stock_list` / `jp_jpx_stock_detail`: the
  qjsonp gateway behind its REFERER door (a bare call answers 503 リファラー; the engine pins
  the Referer on every call, ext-8) — the 4,490-name universe page by page (board + 33-sector
  industry on every row; maxdisp carries an upstream floor of 25) and the 57-field issue card
  keyed "{code}/T" (ISIN, MKCP market cap ¥49.8T, SHRK shares, embedded A_HISTDAYL daily
  OHLCV, EPS history; an unknown code answers an empty dict — honest zero). TWO SAME-DAY
  upstream flips deferred with probe evidence: Wiener Börse (both hosts serve a
  *.factsetdigitalsolutions.com cert — TLS hostname mismatch, p1b/p1c) and TMX (tsx.com
  answered green all morning — search/a 45 rows, recent 107, delisted 11, suspended/tsxv 71 —
  then flipped to an AWS WAF JS challenge by afternoon: every matrix variant 202
  x-amzn-waf-action=challenge including the morning's working UA, a 6-minute-cooloff re-probe
  still challenged; urllib cannot execute challenge JS — the engine was written,
  live-verified, then unwired the same day; re-probe when upstream relents). Pinned by
  tests/test_flat_0368.py (19 tests); rate-limits v1.55 (173 providers / 256 faces).

- 2026-11-17 (entry 104): **0.3.67 batch E9 — the premium §9.6 fix ticket executed: the
  `us_sec_fulltext_search` census mode (+0 faces — a mode on an existing face; 251 faces / 169
  providers / 35 jurisdictions all held, company 74 unchanged; three pagination laws live-probed
  2026-11-17 tmp/probe-e9/)**. The plain mode returns ONE 100-hit page and post-filtering it
  systematically undercounts (the pollution behind the published IREN×Nvidia 37); `--census` is the
  full-window sweep — adaptive date bisection until every leaf window is exact, every page harvested
  (a from-offset walk, 100/page), rows deduped by _id and filings by adsh — `filings_total` is the
  number workbuddy had to hand-roll (and still get scope-filtered). Three laws: ① PAGINATION — the
  upstream ES honors `from` as a true offset (first_id shifts) and ignores page/offset/start entirely,
  hard-caps the page at 100 (the size param is ignored), and the result window is 10,000: from=9900
  still answers 100 rows, from=9999 answers 200 + empty hits + NO hits.total — the SILENT over-window
  shape a naive reader scores as a legal empty; census never sends from beyond 9900 and treats a
  missing total as "bisect deeper", never zero. ② QUOTED-PREDICATE — q='company:"X"' is NOT a
  server-side field filter (the prefix rides as a plain full-text term; 3,923 vs the bare query's
  10,000-gte, first hit an NPORT primary_doc): entity scoping is `--census-entity`, a LOCAL
  post-filter — case-insensitive whole-word over display names (the substring filter's 26 Siren ETF
  Trust fund filings drop exactly; infixes like DirectIrene never match) — riding ONLY with --census
  (an entity flag on the plain mode would pretend to filter a 100-hit page). ③ BISECTION/OVERFLOW —
  a gte or >10k window splits at its date midpoint; a single-day leaf still at the floor lands in
  overflow_windows (counted as ≥10k, excluded from the totals, complete=false) — never silently
  dropped; `--census-max-requests` (default 400) exhausts into a usage_error carrying progress (the
  5 rps politeness cap is the real clock). Regression anchors at the workbuddy reference date
  2026-11-16, all complete:true and equal to independent manual windowed re-runs (the ticket's
  acceptance): IREN×Nvidia **87 filings / 19,255 docs**, CoreWeave×OpenAI **37 / 395**, APLD×Nvidia
  **54 / 20,111** — each a strict superset of the hand counts 47/33/43 with transparent composition:
  IREN 87 = 50 current-name + 37 old-name "Iris Energy Ltd" filings (one issuer, the ticker
  annotation (IREN) rides old display names and the whole-word filter claims them); CoreWeave 37 =
  34 issuer + 3 co-filed 425 (Core Scientific co-registrant, matched through the multi-name display
  list); APLD 54 = one name family, the hand 43 had dropped the S-1/S-1A/S-3 registration family —
  narrower scopes reproduce via `--forms` and a longer `--census-entity` needle. The deprecated
  sec_fulltext_search alias carries the same three flags (parity pinned). Docs: the f15 help and the
  face docstring carry the two §9.6 lines (quoted predicates not server-filtered; the 100-hit page
  undercounts); rate-limits edgar-fts row notes the census walk burns the same 5/5 bucket (an IREN
  sweep = 199 requests); mapping/company.md card carries the three laws; the site card's notes and
  boundary rewritten. Pinned by tests/test_flat_0367.py (10 tests: canned-transport bisection
  recursion, the silent no-total shape, single-day overflow, budget exhaustion, the word-boundary
  filter, entity-without-census XOR, card wiring, plain-mode unchanged, CLI flags + alias parity);
  full suite 1,829 passed / 25 skipped.

- 2026-11-17 (entry 103): **0.3.66 batch E8 — the 2026-10-19 structured-facts deferral
  REOPENED: the SEC XBRL structured-filings family joins the SDK (+4 faces born flat, 247→251;
  company 70→74; provider `edgar_xbrl` new — data.sec.gov host with an ABSOLUTE-PATH op on
  www.sec.gov; providers 168→169, jurisdictions 35 held)**. The deferral (api.md §1
  supplement 1) rested on three premises — the local quarterly XBRL bulk is fresher/cheaper,
  the MCP surface covers financial point-queries, and keyless was not on the table — and all
  three collapsed on 2026-11-17: the E: drive loss took the local XBRL snapshots, the MCP
  hub.py PATH_ALLOWLIST carries no financial-data paths, and the user ruled "keyless, same as
  the other APIs". The whole SEC cluster was renamed pre-release in the same pass (2026-11-17
  user ruling — one pass, docs included): all six faces carry the us_ jurisdiction prefix like
  every other face — us_sec_companyconcept / us_sec_companyfacts / us_sec_frames /
  us_sec_tickers born under these names, and the two faces that had shipped keep working
  deprecated aliases (sec_submissions → us_sec_submissions, sec_fulltext_search →
  us_sec_fulltext_search; Python DeprecationWarning + delegation, CLI suppressed parsers
  rerouted with a stderr warning) slated for removal at 0.4.x — provider ids stay untouched
  (edgar_cik/edgar_fts/edgar_xbrl are transport-layer ids, not user-facing names). Four faces: ① `us_sec_companyconcept` (single-concept server-side time series,
  18KB vs the 4MB dump; 404 = the issuer never filed this concept = a legal answer
  upstream_not_found); ② `us_sec_companyfacts` (the whole-issuer dump; inventory mode without
  --concept — taxonomy→concept names, the drift-discovery surface — XOR concept mode across
  taxonomies, form-filterable); ③ `us_sec_frames` (one concept × unit × frame, the whole market in
  one shot — NetIncomeLoss CY2024 = 6,084 entities); ④ `us_sec_tickers` (the ticker↔CIK directory,
  10,404 rows ↔ 7,997 CIKs — share classes share a CIK; three mutually-exclusive selectors,
  bare enumeration rejected locally — bulk belongs to the corpus line). Three laws baked into
  the client and the ledgers: the FY/FP law (a fact's fy/fp stamp the FILING's fiscal year,
  never the fact period's — Apple's FY2026 10-K carries the FY2025 comparative stamped fy=2026;
  read periods off start/end); the CONCEPT-DRIFT law (Revenues died after 2018 →
  RevenueFromContractWithCustomerExcludingAssessedTax; Apple has no EarningsPerShareDiluted; an
  absent concept is a usage_error carrying the inventory and a drift example, not an upstream
  error); the FRAME law (CY<year> / CY<year>Q<n> / CY<year>Q<n>I only — a local closed-set
  wall, no quota spent). The tickers op is the first ABSOLUTE-PATH op
  (https://www.sec.gov/files/company_tickers.json passes through build_url unprefixed; each
  host keeps its own host bucket). Quota: edgar_cik 5 + edgar_xbrl 5 = 10 req/s flush to the
  line — the third member of the rate-limits §7 exception register (v1.54: 169 providers /
  251 faces). Compliance: the SEC fair-access policy pinned verbatim from tmp/probe-e8/
  (the 10 req/s line, the declared-UA duty, data.sec.gov's automated-access note) — 🟢+1,
  ledger v2.8. Pinned by tests/test_flat_0366.py (21 tests); full suite green; live probe
  2026-11-17 (Apple companyfacts 3.86MB, concept card 120 facts, latest $478,834,000,000
  filed 2026-11-03; tickers 10,404 rows).

- 2026-11-17 (entry 102): **0.3.65 API-expansion batch E7 — single-face deepening: the US CFTC
  OGC Opinions & Adjudicatory Orders register (+1 face born flat, 246→247; providers 168 and
  jurisdictions 35 held; legal 86→87 — US deepened only)**. `us_cftc_opinions` reads the OGC's
  reparations-appeals register — the layer above the dispositions court, parties-first captions
  ("Eric Thompson, … v. …"), ≈87 decisions over 9 pages (0..8), date-descending 2012→2025,
  extending us_cftc in place (the third in-place extension — actions 0.3.51, redlist+dispositions
  0.3.64). Three live laws baked in: (1) the register anchors DUAL-ERA PDF paths — recent rows
  /sites/default/files/YYYY/MM/ alongside the legacy /idc/groups/public/
  %40lropinionsandadjudicaryorders/documents/legalpleading/ kept verbatim (%40 is the encoded
  @ and "adjudicary" is the upstream's own misspelling, never normalized — normalizing breaks
  the link); (2) the PLURAL-DOCKET LIST law — multi-docket rows caption "CFTC Docket Nos.
  20-R007; 20-R008; …; and 20-R025" and the whole semicolon list is captured as ONE docket_no
  string (the singular regex alone would grab the stray "s" of "Nos"; no-space semicolons
  "18-R019;18-R020" capture whole too); (3) the LEGACY-DOCKET TOLERANCE law — older rows drop
  the "CFTC " prefix ("Docket No. 10-R015"), dockets are not always R-numbered ("11-E-01"),
  and NFA-arbitration rows carry a space-separated pair ("CRAA 12-03") — all captured by the
  opinions-only tolerant singular (dispositions' shared _DOCKET_RE stays CFTC-anchored), while
  the two 2012 rows with no docket caption report None honestly. The docket rides INLINE in
  the anchor caption (unlike dispositions' br placement) so titles keep it verbatim; same
  host browser-suite gate as the other three views; TTL 24h; rate-limits v1.53. Same-day
  survey negatives recorded: kr_ftc's site reorganized onto NEOCMS boards (the 위반결정 board
  out of the nav — parked), CFTC staff letters JS-rendered with no tbody (dropped), TED v3
  search instant-429s with key risk (out per the keyless-only ruling), and Climate TRACE
  turned out already shipped since the 0.2.6 era on v7 — the roadmap row was stale, not a
  candidate. Pinned by tests/test_flat_0365.py; full suite green; live one-shot per face
  2026-11-17.

- 2026-11-16 (entry 101): **0.3.64 API-expansion batch E6 — the negative-list batch: the UK
  NMW naming-scheme pair + the US CFTC RED List & reparation decisions (+4 faces born flat,
  242→246; legal 82→86; providers `gb_nmw` new + `us_cftc` extended in place — both keyless,
  live-probed 2026-11-16 tmp/probe-e6/)** — GB/US pure deepening, zero new jurisdictions
  (35 held). ① `gb_nmw_rounds`/`gb_nmw_round` read the government's "named and shamed"
  underpayment register: the discovery face PINS the gov.uk search API to the register's own
  query (`"named and shamed" "minimum wage"` + press_release — q/filter_format/order are the
  register's fixed semantics, not user params; 41 results live, Round 22 newest at 2026-01-19
  with 492 employers / £6M repaid, the full history back to Round 1/2013 walks through
  --start offsets); the dossier face fetches the press-release HTML because the content API
  body is EMPTY for these pages (the attachment lives only in the HTML — the
  empty-content-API law), extracting title/description/published/updated plus the
  named-employers xlsx download coordinates — attachment names carry NO year suffix
  (…_16_October.xlsx; hand-assembling a year-suffixed name 404s with a 41B JSON body), the
  --slug must come from a rounds row (gov.uk's own slug redirects collide), and the xlsx
  list bodies ride the batch line, never the JSON face (the EUASL coordinate precedent;
  Round 22 = 492 employers × 15 columns with three-tier ONS SIC codes, arrears £, workers,
  period). ② `us_cftc_redlist` (the RED List of unregistered foreign entities — 284 over 29
  pages ALPHABETICAL with Date-Entered scattered 2015→2023, not a sort key; items_per_page
  is decorative — a widened ask answers zero rows, page size stays 10, last page 4;
  complementary to OFAC CSL, a non-sanctions negative register) and `us_cftc_dispositions`
  (the administrative reparation decisions — complainant v. registrant captions like "David
  Kaminski v. TradeStation Securities, Inc.", 46 pages × 10 ≈ 456 rows newest-first
  2026-10-26 live top; each row's anchor IS the decision PDF at /sites/default/files/YYYY/MM/
  with the docket riding the blurb cell after a br) extend the us_cftc provider in place
  behind its permanent browser-suite UA gate. ③ Same-day re-probes negative: uk_ico's
  Cloudflare managed challenge now covers the main-site sitemap (was keyless 2026-10-30) and
  us_fcc still answers the 387B Access-Denied stub — both stay deferred; polite tiers gb_nmw
  1/2, us_cftc stays 0.5/2 (the new ops ride the provider's existing tier); TTL rounds 24h /
  round 7d / redlist 7d (slow-moving negative register) / dispositions 24h (enforcement
  keeps 12h); rate-limits v1.52 (168 providers / 246 faces); compliance ledger v2.6
  (🔴16/🟡23/🟢92/⚪37 — gb_nmw 🟢 OGL v3.0; this entry also restores the rate-limits
  changelog paragraph and legal-heading tail the 0.3.63 commit missed, marked one-batch-late
  in that file); pinned by tests/test_flat_0364.py; cards byte-verified against the live
  CLI captures in sdk/python/tmp/captures-e6/.

- 2026-11-16 (entry 100): **0.3.63 API-expansion batch E5 — the depth wave: the JP JFTC
  decision pair + the IN CCI register pair + the AU ACCC actions feed (+5 faces born flat,
  237→242; legal 77→82; providers `jp_jftc` + `in_cci` + `au_accc` — all three keyless,
  live-probed 2026-11-16)** — AU/IN/JP pure deepening, zero new jurisdictions (35 held);
  Japan's first legal faces. ① `jp_jftc_decisions`/`jp_jftc_decision` read the JFTC 審決
  database behind a UA gate and the CSRF {token, cookie} pair dance (the token is scraped
  per session and both must ride together); the era tables (R/H/S → 2019-… mapping) and
  full-width event numbers are kept verbatim, and case_id is the hard key across the pair.
  ② `in_cci_antitrust_orders`/`in_cci_combinations` ride the CCI's DataTables registers:
  the orders face uses the POST search channel while its GET twin answers 405 (the pair
  trap), tokens MISALIGN across the two registers so column offsets never transfer, the XYZ
  placeholder party names ship verbatim (upstream's own masking), and combination rows keep
  their raw HTML soup byte-exact. ③ `au_accc_actions` rides the lazy-views two-hop (GET
  /views/ajax with view_path=/node/162342, f[] ARRAY form, bare JSON command envelope; page
  is 0-based): the ROWS WINDOW is WAF-gated — ~50 rapid calls close it (even an exact replay
  answers the 64KB shell) and it self-heals after ~25 minutes; the RSS feed was rejected (no
  topic/type filters). Polite tiers: au_accc 0.5/2, in_cci 0.5/2, jp_jftc 0.3/1 concurrency
  1; rate-limits v1.51 (167 providers / 242 faces); compliance ledger v2.5 (🔴16/🟡23/🟢91/⚪37
  — in_cci joins the prior-permission family). Offline nails `tests/test_flat_0363.py` (14).

- 2026-11-16 (entry 99): **0.3.62 API-expansion batch E4 — the depth wave: the NL ACM
  publications pair + the ES CNMV sanction register + the KR FSS sanction register (+4 faces
  born flat, 233→237; legal 73→77; providers `nl_acm` + `es_cnmv_sanctions` + `kr_fss` — all
  three keyless, live-probed 2026-11-16)** — NL/ES/KR pure deepening, zero new jurisdictions
  (35 held). ① `nl_acm_publications`/`nl_acm_publication` read the Dutch competition authority's
  decision archive where the list page's JS window does not widen (measured), so the SITEMAP is
  the channel: /sitemap.xml is a 9-page index of itself (?page=1..9), one list call sweeps index
  + 9 submaps all cached 12h — 13,401 URLs 2003→. The category taxonomy is a slug-SUBSTRING
  heuristic (word-boundary misses compounds: kartelafspraken counts as kartel — 175 vs 54
  false-negative; the research pins match: concentratie ≈2,275, boete/onderzoek 457 each). The
  detail page's Partijen rides a NESTED second `<h3>` inside the Zaak content block (every h3
  pairs with the span up to the next h3). ② `es_cnmv_sanctions` serves with a Referer contract
  and its 5-year window SLIDES (19 pages pinned 2026-10-19 → 18 on 2026-11-16): the tail page is
  always DISCOVERED from page-0 links, never hardcoded — beyond-tail answers local not_found;
  severity plural-word wall, comma-chain suffix split, boe_ref rows join the ES BOE face; it
  rides a SECOND provider id beside the 0.3.44 company face `es_cnmv` (wb/wb_proc/us_occ
  precedent; www.cnmv.es host already in the ledger). ③ `kr_fss_sanctions` is the tree's FIRST
  POST × bytes combination (urlencoded excelDown POST → 270 KB xlsx, ext-7 × ext-9, 5,804 rows)
  with the header-misalignment law: the header row reads 제재조치일… but data rows carry
  A=entity/B=date/C-D-E=three sanction layers/F=department — cells are LETTER-KEYED in the sheet
  XML (`<c r="A2">`), never order-keyed (empty cells drop out); 1,245 rows carry their content in
  a PDF attachment, not the xlsx (honest null, not fabricated); edate=today rolls the cache key
  daily. Polite tiers: nl_acm 0.5/2, es_cnmv_sanctions 0.5/2, kr_fss 0.2/1 concurrency 1;
  rate-limits v1.50 (164 providers / 237 faces); compliance ledger v2.4 (🔴15/🟡23/⚪37/🟢89 —
  es_cnmv ⚪→🟡, removal-warehouse entry 36). Offline nails `tests/test_flat_0362.py` (17).
- 2026-11-16 (entry 98): **0.3.61 API-expansion batch E3 — judgment archives + enforcement
  database: the FR administrative-courts judgment pair + the US OCC EASearch face (+3 faces born
  flat, 230→233; legal 70→73; providers `fr_court` + `us_occ` — both keyless, live-probed
  2026-11-16)** — FR/US pure deepening, zero new jurisdictions (35 held). ①
  `fr_court_judgments`/`fr_court_judgment` read the administrative-courts portal's MONTHLY zip
  archives at fixed directory paths (/DCE/{yyyy}/{mm}/CE_{ym}.zip Conseil d'État, /DCA/…/
  CAA_{ym}.zip appeal courts) that stay live even though the data.gouv dataset page lags years
  behind (a dead-looking registry is not a dead source — the BR CEIS 302 direct-URL family); the
  zip rides the bytes channel behind an Accept wall that only takes `*/*` (ext-9 latin-1
  lossless round trip, stdlib zipfile), one namespace-free XML per judgment; the 2026-10 census
  measured CE 791 / CAA 2,340. **The CAA archives carry NO Numero_ECLI element** (measured 0/24
  in the 2026-10 zip) — ecli answers None on CAA rows and the single-judgment face keys on the
  archive file stem, where a CE ECLI maps onto the same stem (ECLI:FR:CECHR:2026:503183.20261001
  → DCE_503183_20261001); a month with no zip answers upstream_unavailable, never a fabricated
  empty. ② `us_occ_ea_search` is the OCC EASearch structured database — the 0.3.28 news-release
  face's TWIN under a second provider id (`occ` keeps its slot; the face name
  us_occ_enforcements was taken, the new face takes the upstream path segment EASearch — §4
  collision-avoidance precedent): the FULL history 1989→2026 (~6,072 actions) answers UNFILTERED
  in one 1.2 MB shot, so the face refuses filter-less calls locally (usage_error — bulk stays
  bulk) and the filters are combinable (q institution-name substring "Wells Fargo" → 164 incl.
  National City Bank / ISO startDteMin/Max though the UI renders MM/DD/YYYY / activeOnly /
  terminatedOnly → 2,344 / indOnly / instOnly as "true" flags); rows carry CharterNumber (the
  bank-register join key) and StartDocuments (AA-ENF-YYYY-NN dockets — the ea{docket}.pdf
  download key, the SAME docket key the 0.3.28 face parses out of prose). Polite tiers: fr_court
  0.2/2 concurrency 1 (a CAA month zip alone is 11.3 MB), us_occ 0.5/4; rate-limits v1.49 (161
  providers / 233 faces); compliance ledger v2.3 (🟢87→89). Offline nails `tests/test_flat_0361.py`.
  **Count audit rider (2026-11-16)**: the audit behind the 0.3.62 docs batch found entry 97's
  "zero new countries (33 held)" was measured wrong — batch E2 brought DK and PL (33→35); the
  runtime `COUNTRY` truth is the denominator and `tests/test_readme_counts.py` now gates the
  headline counts against it. **Changelog window close (thirteenth + fourteenth)**: entries 87
  and 88 moved verbatim to `docs/domains/api-changelog.md`.
- 2026-11-13 (entry 97): **0.3.60 API-expansion batch E2 — the rulings/registers cluster: the AU
  Federal Register of Legislation titles + the BR CADE competition-case register + the CA CBSA
  advance-rulings pair + the DE Bundestag lobby register + the DK Finanstilsynet supervision
  archive + the IT AGCM proceedings/rating/detail trio + the PL UOKiK decisions pair + the US CBP
  CROSS rulings pair, plus the BR BNDES financing operations (+14 faces born flat, 216→230; legal
  57→70, company 69→70; providers `au_frl` + `br_cade` + `ca_cbsa` + `de_lobbyregister` + `dk_ft`
  + `it_agcm` + `pl_uokik` + `us_cbp` + `br_bndes` — all nine keyless, live-probed 2026-11-13
  tmp/probe-e2/)** — the sixth API-expansion batch under the deepen-only ruling; **the legal
  domain gains its first AU, DE, DK and PL faces with ZERO new countries** (all four
  jurisdictions pre-exist the ledger through other domains — AU via healthcare, DE via company;
  33 held), while BR's third and US's third legal faces and IT's second deepen the majors.
  ① `au_frl_titles` rides the Federal Register of Legislation's OData v1 on the PROD host
  api.prod.legislation.gov.au/v1 (the bare host api.legislation.gov.au RESETS TLS — the base URL
  is pinned to prod): the $-prefixed OData option names must NOT be percent-encoded (%24top →
  400) — the option names are baked into the op path and only the VALUE tokens encode; the
  collections are closed sets measured live — Act 13,754 rows / Notifiable Legislation ≈700 /
  Compilation ≈1,600; the title id is the canonical FRL key (one title = its current
  compilation, titleId + asAtSpecification='latest'). ② `br_cade_pesquisa_avancada` is the
  antitrust authority's advanced-search form POST, one module per shot — a closed set (apac 90 /
  tcc 476 / consulta 74): EVERY scalar in the answer rides base64 whose decoded bytes are MIXED
  UTF-8/cp1252 (decoder = UTF-8 strict, cp1252 fallback); a no-match answers error=true +
  base64 "Sua pesquisa não encontrou nenhum protocolo correspondente!" = an EMPTY answer, not a
  failure (JBS → 2, PETROBRAS → 0); the date fields are DECORATIVE upstream (a fixed
  01/12/2014→01/01/2030 window echoed whatever is sent) — not sent. ③ `ca_cbsa_rulings`/
  `ca_cbsa_ruling` read the CBSA advance-rulings register: lang=en is MANDATORY (absent = 400);
  the list answers the WHOLE register in one shot — 1,234 rulings; the text fields use "&&" as
  the line separator plus HTML entities (unescaped locally); rulingsId is a STRING
  ("8000001670"); the detail's applicant block line 2 = the importer company (8000001670 → Bed
  Bath & Beyond, HS 5702.42.00.00). ④ `de_lobbyregister_entries` takes the Bundestag lobby
  register's /sucheJson export — the WHOLE 18 MB register (7,044 entries, 6,690 ORGANIZATION),
  NO server-side filter, read once, cached 24 h and filtered locally; the official REST v1/v2 is
  ApiKey-gated → off route (the keyless-only ruling) — the export is the machine-readable
  surface; the money columns (expenses/donations/membership fees) are the lobbying-law
  disclosure itself. ⑤ `dk_ft_inspektionsredegoerelser_og_afgoerelser` replays the Danish FSA's
  gbapi POST: a Referer header is REQUIRED (400 "Incorrect request referer header" without);
  userInput is a NESTED OBJECT (a plain string → 400) and the archive page's data-config
  attribute is echoed back VERBATIM; 4,038 items / 2025 → 214 / "Danske Bank" → 1,651; 10 per
  page. ⑥ `it_agcm_ricerca_provvedimenti`/`it_agcm_rating`/`it_agcm_dettaglio` walk the
  competition authority's Domino endpoints behind a Cloudflare gate that is IP-BOUND, not
  fingerprint-bound (direct egress 403 Cf-Mitigated: challenge on every UA; proxy egress 200 —
  never retried, a gate is not rate limiting); words is a SINGLE token (a multi-word term →
  Domino HTTP 5000, refused locally); the replica/agent pair rides inside urlStr — measured
  dbconc vw0401 12,878 / vw0301 944 / vw0201 1,132, dbcons vw0301 8,508, dbrating 17,669 — and
  the rating rows carry codice fiscale + legal seat = the Italian company join surface. ⑦
  `pl_uokik_decisions`/`pl_uokik_decision` read the consumer watchdog's decision register: the
  host RESETS TLS on ~half the requests (the transport retry absorbs it); the index is ONE
  15.1 MB XML view enumeration (22,344 decisions × 12 practices × 216 years; 2026 → 408) with
  NO server-side filter — cached whole 12 h, year/practice/party filtered locally (the lv_knab
  posture); the upstream brackets every value INSIDE the escaped markup (label = the text
  between brackets). ⑧ `us_cbp_ruling`/`us_cbp_stat`: the CROSS service's /api/search sits
  behind a reCAPTCHA Enterprise gate (403) so ONLY /api/ruling/{n} + /api/stat/lastupdate are on
  route — the register's size comes from the stat stamp, 222,344 rulings; the body is
  CRLF-padded plain text whose header block = the contact line then the importer company
  (954699: "Mr. Y. Yoneyama" → Sumitomo Corporation of America); the url field is a pre-signed
  S3 link EXPIRING in 900 s (X-Amz-Expires=900) — the text body is the payload, the binary a
  batch concern. ⑨ `br_bndes_financiamento` (company) is the development bank's Solr gateway
  over the client-name index (PETROBRAS → 82 operations): the client CNPJ is MASKED upstream
  (documentoCliente "XXXXXXXXX00146") while the financing agent's CNPJ rides full — the company
  join key is client name + uf/municipio, NOT the CNPJ; the *:* wildcard enumeration is refused
  (403) so the face always asks a named term; the Tomcat gateway rejects raw {}/()/" in the
  request target (a raw json.facet body → 400 "Invalid character found in the request target")
  — the facets ride the classic form. Rate-limits v1.48 (159 providers / 230 faces); offline
  pins test_flat_0360.py (37), full suite 1715 passed / 25 skipped.

- 2026-11-13 (entry 96): **0.3.59 API-expansion batch E1 — the enforcement/party-finance cluster,
  first slice: the FR AMF sanction/transaction pair + the CJEU judgment search + the LV KNAB
  party-finance pair + the CH EFK party-financing tree + the India Code statute search + the CH
  FINMA enforcement-news search + the EU EIOPA IORP pension register (+9 faces born flat,
  207→216; company 68→69, legal 49→57; providers `fr_amf` + `eu_cijeu` + `lv_knab` + `ch_efk` +
  `ch_finma` + `in_indiacode` + `eu_eiopa` — all seven keyless, live-probed 2026-11-13
  tmp/probe-sdk-0359/)** — the fifth API-expansion batch under the deepen-only ruling; the legal
  domain gains its first CH, EU and LV faces (LV new to the whole ledger — distinct jurisdictions
  32→33; FR's second legal authority and IN's second legal face deepen the two majors). ①
  `fr_amf_sanction`/`fr_amf_transaction` ride the amf-france.org site's own embedded Drupal REST
  (/fr/rest/listing_sanction|listing_transaction/{theme}/{from}/{to}): SINGLE-SHOT full JSON, no
  pagination protocol — the theme/date pair rides the path (Drupal tid or 'all', unix seconds,
  'all/all' ≡ 0/9999999999); the body answers {"data": [cards]} with the infos block nested one
  level down (the 11-03 booklet shape moved — today's live law: sanctions 454 rows, transactions
  138); theme-name sugar resolves locally against the measured 12-tid map; <br/>-split party
  lists, HTML-amount text verbatim, recours oui/non → bool, relative PDF paths absolutized,
  transactions add text_acteur + a NUMERIC-STRING total ('15000'). ② `eu_cijeu_search` replays
  the Curia SPA's own Elasticsearch DSL BYTE-EQUAL (a drifted body answers a 78-byte 'An error
  occurred' 500): pageNumber 0-based while from/to is the 1-based display window
  (from = p*size+1), language UPPER ('en'→'EN', lowercase = 500), pageSize 1-100; hits return
  camelCase (logicDocId…) camelized locally; evidence rides the CELEX→EUR-Lex bridge;
  totalHits 5,049 live. ③ `lv_knab_parties`/`lv_knab_payments` are the Latvian integrity bureau's
  Vite-bundle API (info.knab.gov.lv): 112 parties (registrationNumber = the LV company-registry
  join key) + a 78,081-row transaction-level donation ledger rolling daily to yesterday; limit
  echoed VERBATIM with NO clamp (500 answered), page 1-based, NO server-side term filter
  (?search= silently ignored — the SPA filters locally) while payments filter server-side on
  party_public_id; donation names in the clear by statute, personCode state-masked
  '211186*****' — masked verbatim, never un-masked; totals {EUR, LVL} ride every page (LVL the
  pre-2014 legacy currency). ④ `ch_efk_party_financings` walks the Federal Finance
  Administration's trilingual party-financing portal ({lang} de/fr/it path segment MANDATORY,
  segmentless = 404): a THREE-LEVEL TREE (tree_roots year → actor → form) flattened locally into
  disclosure-form rows with client-side year/actor filters and per-row absolutized
  download_path (the PDF binary a batch concern); the 2025 tree live, the empty 2024 root a real
  answer. ⑤ `in_indiacode_search` is the DSpace 7 discover kernel behind indiacode.gov.in: q
  REQUIRED, page 0-based, size to 100, three-deep _embedded nesting walked, hitHighlights as
  first-highlight-per-key, 20+ dc.* metadata keys verbatim ('companies act' → 13,530 items).
  ⑥ `ch_finma_enforcement_news` replays FINMA's site search: form-urlencoded POST with the Skip
  cursor riding THE URL (a body Skip silently ignored), query NON-EMPTY mandatory (empty = Count
  0 — a live law walled locally), ds={GUID} a page-embedded public constant (the wb_debarred/
  dgcomp family), extra Referer/Origin headers, ResultsPerPage 20, MaxResultCount 1000 capping
  deep Skip; Count 125 live. ⑦ `eu_eiopa_iorps` is company's EIOPA IORP pension register — the
  POST-only live query channel over the register already harvested raw as
  eu-eiopa-iorps-pensions (the eu_fts/eutl dual-track precedent): GET = 404, page 1-BASED
  (0 = upstream HTTP 400 measured), pageSize ≤100, sortField PINNED 'id' locally (an invalid
  value silently clamps totalItems to 0 — measured, never surfaced), 18 camelCase columns →
  snake locally, 'DD/MM/YYYY' registration dates verbatim; totalItems 6,099. Rate-limits v1.47
  (150 providers / 216 faces); offline pins test_flat_0359.py (28).


- 2026-11-13 (entry 95): **0.3.58 API-expansion batch D — same-stack widening: the FDIC BankFind
  sibling quartet + the FR INPI accounting-ratios pair + the CA ASC enforcement library + the CA
  BCSC Disciplined List + the BR CNES establishment register (+9 faces born flat, 198→207; company
  62→68, legal 47→49, healthcare 33→34; providers `fdic-bankfind` (extended, no new module) +
  `fr_inpi` + `ca_asc` + `ca_bcsc` + `br_cnes` — all keyless, live-probed 2026-11-13
  tmp/probe-sdk-0358/)** — the fourth API-expansion batch under the deepen-only ruling (no new
  jurisdictions, 31 held; US/FR/CA/BR deepened only). ① The FDIC quartet extends the existing
  fdic-bankfind provider onto the sibling endpoints of the same BankFind Suite host:
  `fdic_failures` (the 4,117-row failure history 1934→today; FAILDATE arrives M/D/YYYY with
  SINGLE-digit months legal, '5/28/1934'; pre-1960 rows carry CERT null — FUND is the then-key),
  `fdic_history` (the per-CERT structural-change log, 585,634 rows; the '9999-12-31T00:00:00'
  ENDDATE sentinel = still-open change → null, the ENDEFYMD 9999 family in datetime flavour),
  `fdic_locations` (the branch/office roster; MAINOFF=1 marks the head office) and
  `fdic_financials` (quarterly statements back to 1984; REPDTE 'YYYYMMDD' → ISO; ASSET/DEP/EQ/
  NETINC are $ THOUSANDS — the suite's own convention, passed through never rescaled). All four
  share the institutions contract (filters/fields/sort_by/sort_order/limit ≤10000/row offset;
  invalid field names are SILENTLY DROPPED upstream — a typo costs a column without an error
  signal, so the curated whitelists are the guard) and a filters-required local wall (the
  whole-database enumeration belongs to the corpus line). ② The FR INPI pair rides the Ministry's
  data.economie.gouv.fr ODS mirror of INPI's accounting-ratio datasets — the only keyless financial
  surface over RNE accounts (data.inpi.fr itself sits behind an account gate + Cloudflare WAF;
  measured, then routed around): `fr_inpi_ratios` serves per-SIREN per-fiscal-year ratios (~6.8M
  rows; SIREN must be QUOTED upstream — where=siren="844516393" — the module walls 9 digits and
  assembles the quotes; confidentiality is the register's own closed four-value disclosure-tier
  vocabulary, group_by-measured) and `fr_inpi_ratios_sectors` serves the 22,159-row sector
  benchmark panel (classe_naf × classe_ca × exercice; every ratio at q10–q90) — the pairing IS the
  product (a company's ratio vs its sector median). ③ `ca_asc_enforcement` walks the ASC's keyless
  Coveo headless chain (token JWT cached 12h → org decoded locally → the CLOUD search endpoint
  directly; the on-site proxy is 404): 7,304 documents 2001→today, every document answered 3× per
  page (deduped by clickUri with duplicates_dropped counted), legacy file-path titles kept verbatim
  and flagged, and cm.asc.ca PDFs answering 403 make it a metadata-only face by boundary note.
  ④ `ca_bcsc_disciplined` replays the BCSC site's own Disciplined List DataTable exactly: a
  form-urlencoded POST (JSON body → 500) whose body carries SearchFields[] THREE times — the
  transport urlencoded channel gained **doseq list→repeated-key encoding** for this (scalars encode
  identically, so every existing urlencoded op is inert) — with the measured quirk that an EMPTY
  search[value] string is the full-library carrier while OMITTING the key silently answers an empty
  page; 1,834 rows, party-type facet 'Company'→532. ⑤ `br_cnes_facilities` is healthcare's first
  BR face (the national facility register): single-card and roster channels answer the SAME
  37-field row (verified identical key sets), numero_cnpj_entidade is the 14-digit company join,
  uf=SP-style 2-letter codes are SILENTLY IGNORED upstream (codigo_uf is the IBGE int, SP=35),
  limit is hard-capped at 20 upstream with silent clamping (walled locally instead), no total is
  echoed (a short page = end of data), and the professionals panel stays un-faced (PII red line).
  ca_amf (Québec) deferred at the verify gate: lautorite.qc.ca CF-403s non-browser clients from
  this egress (the tr_ekap precedent). Rate-limits v1.46 (143 providers / 207 faces).

- 2026-11-12 (entry 94): **0.3.57 API-expansion batch C — the major-power axis II: the ES BOE
  daily gazette table of contents + the ES OEPM IP-gazette index + the TR KAP member/disclosure
  pair (+4 faces born flat, 194→198; company 59→62, legal 46→47; providers `es_boe` + `es_oepm` +
  `tr_kap` — all three keyless, live-probed 2026-11-12 tmp/probe-sdk-0357/)** — the third
  API-expansion batch under the deepen-only ruling (no new jurisdictions, 31 held; ES/TR deepened).
  `es_boe_sumario` (legal) reads one publication day's full BOE table of contents through the
  official open-data API: the JSON channel rides content negotiation (the SDK's default Accept
  header), every container level arrives dict-OR-list (the singleton-collapse family) and items
  nest in four measured shapes — all collected with a seccion/departamento/epigrafe breadcrumb plus
  a depth-blind census that reconciles against the parsed rows, so a drifted nesting shape surfaces
  as a ROW-SHAPE-DRIFT warning instead of vanishing rows; identificador (BOE-A-…) is THE key,
  szBytes/szKBytes arrive as strings and are coerced; a no-publication day (Saturday) answers 404
  XML and surfaces as published=false; the archive reaches back to 1965. The www.boe.es host bucket
  is shared with `es_borme` across domains (the first same-host cross-domain provider pair since
  tr_spk/tr_spk_borsa). `es_oepm_bopi` (company) is the industrial-property gazette issue index:
  the no-issue negative is a channel wall — a weekend AND a pre-digital (pre-1995) date both answer
  HTTP 200 with a ZERO-BYTE body, carried as "" through the accept:'text' channel (the kr_law
  posture) and structured as published=false; id/fechaPublicacion arrive null upstream BY DESIGN —
  the UCM artifact keys are the real keys (the whole issue's documents are a second surface, out of
  scope); the chapter list and modality code map (F transfer / K rename / L license) ride along as
  the tomo's decoding dictionaries. The `tr_kap_members`/`tr_kap_disclosures` pair (company) covers
  the Turkish public disclosure platform: the gate measured open all four ways (cookie/referer/
  neither — the research-era three-piece key no longer enforced), so the bare client ships with the
  drift documented; the member register carries the TR company triple taxNo+tradeRegNo+
  tradeRegOffice plus mkkMemberOid and the BIST stockCode, with the W-state fake placeholder row
  (taxNo 111111111111 / tradeRegNo 'A') filtered and counted, never shipped; the disclosure stream
  caps at EXACTLY 2,000 rows per window with no total echo — likely_truncated flags the cap, the
  window is walled at 31 days locally, and publishDate keeps the upstream's own TR date format
  verbatim. sgbfOrtaklikYapisi stays a structure flag — no SGBF member-entity face by ruling
  (fund-manager PII red line). tr_ekap deferred at the verify gate: the human-verification gate is
  ON (status endpoint → enabled:true) and the federation endpoint was renamed (dashed). Rate-limits
  v1.45 (139 providers / 198 faces).

- 2026-11-12 (entry 93): **0.3.56 API-expansion batch B — the major-power axis I: the DE
  Unternehmensregister search + the J-PlatPat IP trio + KR KIPRIS patents + the JP MHLW facility
  search + the KR law.go.kr pair (+8 faces born flat, 186→194; company 54→59, healthcare 32→33,
  legal 44→46; providers `de_register` + `jp_jplatpat` + `kr_kipris` + `jp_navii` + `kr_law` —
  all five keyless, live-probed 2026-11-12 tmp/probe-sdk-0356/)** — the second API-expansion
  batch (NO new jurisdictions — 31 held; DE/JP/KR deepened only, per the user ruling). ①
  `de_register_search` (the Unternehmensregister three-hop keyless chain): the session token is
  cached 45 minutes while the search hop is NEVER cached; the exact-match channel is best-effort
  drift (2026-11-02 Siemens AG HRB 6684 vs the 2026-11-13 capture of Siemens Energy AG HRB 252581
  — both live); 60 rows/page rides --offset; flags verbatim (is_restricted_search /
  has_reached_results_limit); pressetext publications ride the row (2 real 2026-11-11 de/en);
  euid is THE join key (DED2601V.HRB252581 — the court-code compound). ② the J-PlatPat trio
  (jp_trademark_search / jp_patent_search / jp_design_search): the request hash gate Z =
  sha256(UA + "ja" + ECKEY) reversed from the site JS (ECRL 105), RSLT_CD=8 raises, the year
  filter REQUIRES its sign, 3,000 hits auto-narrow, katakana full-width normalization; one --q
  fans into three hit surfaces and name-level rows join nta_houjin. ③ `kr_kipris_patents`
  (form-POST): "98" = legal zero-hit, "99" = the 255-page wall, `&nbsp;` arrives as the literal
  empty string, TL rides <!HS>/<!HE> verbatim, APC is the 사업자등록번호 hard join key to
  kr_hometax; page-size cap 2000, date DSL OPD/PD/RPD. ④ `jp_navii_facilities` (the 医盂情報
  ネット three-hop session chain): the S2300 cookie jar lives 20 minutes, the 検索ID is
  session-bound and never cached, S2400 is 0-based TRUE pagination; keyword_type 3 = 診療科目
  (内科 → 59,281), pharmacy rides kikanKbn=5. ⑤ the kr_law pair (kr_law_statutes /
  kr_law_precedents): accept:"text" HTML fragments (the WAF mis-flag pass is plain-text
  negotiation, not browser emulation); statutes key on the (lsi_seq, effective_date) compound
  (283839 answers TWICE with different effective dates — the live proof), law_number parses only
  from 법률 bodies (21445), total stays None by design, efYd 99990101 = the not-yet-in-force
  sentinel; precedents (~119,970) parse the decision struct from the title attribute else None
  (prec_seq is the only stable key). Offline pinned by tests/test_flat_0356.py; rate-limits v1.44
  (136 providers / 194 faces); compliance register v1.8.

- 2026-11-12 (entry 92): **0.3.55 API-expansion batch A — the MX legal pair + the NL Rechtspraak
  case-law search + the MX SGM mining cadastre (+4 faces born flat, 182→186; legal 41→44, esg 7→8;
  providers `mx_cnv` + `mx_sabg` + `nl_rechtspraak` + `mx_sgm` — all four keyless, live-probed
  2026-11-12 tmp/probe-sdk-0355/)** — the first batch of the API-expansion roadmap (deepen existing
  countries with live upstream query faces; the SDK's first NL-legal and first MX legal/esg
  jurisdictions, 30→32 — MX debuts in legal AND esg the same day). ① `mx_cnv_sanctions` (the CNBV
  financial-sanctions register through Azure APIM): **keyless by publication** — the subscription
  key is hardcoded in the public React bundle (the AU ACMA family; the OpenAI key leaked in the
  same bundle is someone else's credential and is deliberately not carried); **the pagination
  lives in the RESPONSE headers** — the body is a bare row array, totals ride
  x-total-items/x-total-pages — which is why **transport extension 11 (`resp_headers`)** exists
  (an op declaring resp_headers surfaces the response headers on the cache-miss return); the
  entire paging state rides REQUEST headers (X-Page-Number 0-based, X-Page-Size 10-1000,
  X-Order-Field/X-Order-Type — imposedOn verified both directions), so **the op is never cached
  by design**: the URL is identical for every page and a cache replay carries no headers (totals
  answer None, never fabricated — `totals_from_headers({})→(None,None)`); headers_sent strips the
  APIM key (pinned: the key string never appears anywhere in the envelope JSON). 11,593 rows live
  (drifted from 11,597 on 2026-11-10 — sanctions enter and leave); coverage since the 2014
  Lineamientos includes the non-regulated AML faces (centros cambiarios / transmisores de
  dinero / SOFOMES E.N.R.) no other MX register carries; obligatedSubject is the company join
  key. ② `mx_sabg_sanctioned_servants` (the in-force sanctioned-public-servants snapshot, SABG
  monthly): the **CKAN datastore bypass** (the direct CSV download is Akamai-403 on every stack;
  the datastore inlines the whole 435-row register as JSON), 13 statutory columns verbatim with
  inicio→fin the live barring window, q full-text (Abuso→78) × filters JSON exact-match
  ({"ley": "LFRASP"}→364); the historical already-unbarred archive sits behind the PDN S3
  ZenEdge challenge — another case, not this face. ③ `nl_rechtspraak_search` (~479k published
  judgments, the register reaches 1847): a strict-shape POST where **every PascalCase body key
  must ride and Field must stay zt0** or the upstream answers 200 with an Angular error page
  instead of JSON; TitelEmphasis IS the ECLI, pdf_url is derived per row (colons→underscores,
  /api/pdfdownload/) without fetching, and **CorrelationId is the deterministic md5 of the
  request body** (required-but-uncorrelated telemetry: a per-call uuid would shatter the cache
  key — pinned by two identical calls through a shared cache = 1 wire call); facets=True rides
  the same call for the six-axis FacetCounts. ④ `mx_sgm_concesiones` (the SGM mining-concession
  cadastre, ArcGIS FeatureServer layer 49, 19,840 concessions): at-least-one-filter wall (a bare
  scan is batch-pipeline territory — the epa_frs precedent), total from a same-where
  returnCountOnly second call cached separately (24h), and inicio_de_ an **Excel-base epoch-ms
  whose NEGATIVE values are legal** (titulo 76659 → 1829-12-28 — the register reaches the
  1820s). Offline pinned by tests/test_flat_0355.py (26 tests: wire shapes, rows derivation,
  walls, envelope, CLI order); rate-limits v1.43 (131 providers / 186 faces); compliance
  register v1.7.

- 2026-11-11 (entry 91): **0.3.54 catch-up — the machine gates re-derived from DOMAIN_ORDER + README.en.md
  caught up to 182-face truth (0 new faces, 182 unchanged)** — the 0.3.54 audit found the ninth domain
  passing a hollow green: four test files hand-copied the old eight-domain tuple
  (`test_face_docs_coverage.py` / `test_face_nail_coverage.py` / `test_domain_layout.py` /
  `replay_docs_examples.py`), so the transportation faces' en-README commands, design-card commands and
  L4 replay were never actually checked (not-checked ≠ checked — the same disease family as the 0.3.23
  economy batch). This batch derives all six hand-copied domain constants (the four above +
  `test_rate_compliance._DOMAINS_SWEEP` + `test_mapping_card_integrity.DOMAINS`, both correct today but
  equally hand-copied) from `agentdata.cli.DOMAIN_ORDER` — the single source the 0.3.54 batch already
  extended — and adds the filesystem tripwire `test_domain_order_covers_every_domain_package`
  (DOMAIN_ORDER ≡ the `agentdata/` subpackage set; a future domain founding without extending the order
  goes red instead of silently escaping every gate). Red→green proof: with the gates re-derived,
  `test_every_face_has_en_readme_command` went red on exactly the nine missing transportation commands
  and `test_documented_commands_parse` went red on one stale `agentdata esg paris_mou_bans` line the
  0.3.54 migration had left inside `transportation-thirdparty-api-design.md` §2's prefix note — the old
  gate never scanned the ninth domain's card, which is how it slipped through; the note is reworded to a
  non-command form. README.en.md caught up from its 166-face era: badge `166_commands-8_domains` →
  `182_commands-9_domains`; intro counts 182 datasets / 127 providers / 30 jurisdictions (the
  per-jurisdiction distribution re-derived from capabilities.mjs); the Coverage table re-ordered into
  DOMAIN_ORDER with counts re-derived (company 54, esg 7, legal 41, plus the transportation row 9) and
  the 0.3.50/51/53 source additions it had missed; the full command index blocks reordered into
  DOMAIN_ORDER (the 0.3.10 dual ruling: documentation registration follows the runtime order), the six
  stale-prefix lines re-homed, and the new `# transportation (9)` block inserted verbatim from README.md;
  the 0.3.54 Releases entry (en mirror of the zh 版本 line). No `agentdata/` runtime code touched — the
  wheel is identical to 0.3.54; the version stays 0.3.54.

> Split off `api.md` §Changelog on 2026-11-05 (entry 75 housekeeping): the master contract file must
> stay readable. Entries below are **1–91** (1–68 at the split + entry 69 at the first window close
> when entry 76 opened + entries 70–73 at the second when entry 77 opened + entries 74–77 at the third when entry 85 opened + entry 78 at the fourth when entry 86 opened + entry 79 at the fifth when entry 87 opened + entry 80 at the sixth when entry 88 opened + entry 81 at the seventh when entry 91 opened + entry 82 at the eighth when entry 92 opened + entry 83 at the ninth when entry 93 opened + entry 84 at the tenth when entry 94 opened + entry 85 at the eleventh when entry 95 opened + entry 86 at the twelfth when entry 96 opened + entries 87–88 at the thirteenth–fourteenth when entries 98–99 opened + entry 89 at the fifteenth when entry 100 opened + entry 90 at the sixteenth when entry 101 opened + entry 91 at the seventeenth when entry 102 opened) plus the five unnumbered 2026-10-13/16/20 entries,
> newest-first, verbatim as they stood in `api.md` (the early era reused entry
> numbers across scheme resets — kept as-is); long paragraphs are soft-wrapped, the rendered text is
> unchanged. Current entries live in `docs/domains/api.md` §Changelog (current batch window only);
> when a window there closes, its oldest entries move to the top of this file.

- 2026-11-10 (entry 90): **0.3.54 the transportation domain founding (+2 faces born flat, 180→182;
  the ninth domain — seven faces migrated unrenamed: esg→transportation `euasl_datasets` +
  `paris_mou_detentions`/`paris_mou_bans`/`paris_mou_low_performance_companies`/`paris_mou_inspections`
  + `thetis_mrv_datasets` (esg 13→7, back to E+S proper), company→transportation
  `us_fmcsa_carriers` (company 55→54); +`ca_ccar_search`/`ca_ccar_aircraft` new — the Transport
  Canada CCAR pair, keyless, 0.5/2 polite tier, live-probed 2026-11-10 tmp/probe-ca-ccar/; no new
  jurisdiction vocabulary entry — CA pre-exists via ca_dpd/ca_mdall/ca_ccaa)** — the founding is a
  consolidation, not a rename: the 0.3.22 ledger line literally said "transport compliance
  euasl_datasets", so the axis has lived in production under two wrong roofs since 0.3.5. Face
  names, CLI commands and jurisdictions all unchanged; an `agentdata esg paris_mou_bans`
  invocation now fails with a usage_error naming the transportation domain (the domain guard
  fires at call time — the MRO mixes every Faces class into every domain object, so the moved
  methods are absent nowhere and wrong-roofed everywhere until called). CCAR measured shape: the
  POST search form 302-redirects to a stateless pipe-wrapped GET
  (`RchSimpRes.aspx?cn=|..|&mn=|..|&sn=|..|&on=|owner|&m=|mark|&rfr=RchSimp.aspx&print=y`),
  every criterion a contains match (the form's Anywhere mode; Ending/Exact/Beginning never surface
  in the result URL), no ViewState, no cookies; print=y carries the whole result set in one page
  (269 rows/365KB for an AIR CANADA anywhere-match; the interactive page shows 10/page with no
  pager links) — no paging protocol, total_matched always the true count, rows capped by the
  local 1-500 politeness wall; at least one criterion required (a bare empty query would drag
  the whole register — walled locally). `ca_ccar_aircraft` = ADet.aspx?id= four blocks
  (aircraft/manufacturer/registration/registered owner) flattened into one dict, unmapped labels
  ride along snake_cased under extra_fields (never dropped, never guessed); the ~500k ADet id
  space has holes — a not-found id is a legal empty, ids come from search rows, never guessed;
  owner name+address verbatim from the public register (the us_fmcsa company_officer_1/2
  precedent). Offline pinned by tests/test_flat_transportation.py (the migrated regression
  classes moved with their faces, zero assertion drift; the CCAR pair pinned to the probe
  captures); rate-limits v1.42 (127 providers/182 faces); compliance register v1.6.

- 2026-11-10 (entry 89): **0.3.53 FR Regafi pair + UK FHRS + US NPPES (+4 faces born flat,
  176→180; company 53→55, esg 12→13 — **the esg domain's first GB face**, healthcare 31→32; providers
  `fr_regafi` + `uk_fhrs` + `us_npi` — all three keyless, fr_regafi 0.5/2 and uk_fhrs/us_npi 1/2
  polite tiers; no new jurisdiction; live-probed 2026-11-10, tmp/probe-sdk0352/)** —
  `fr_regafi_entities` / `fr_regafi_authorisations` / `uk_fhrs_establishments` / `us_npi_organizations`.
  Regafi is the ACPR's official financial-sector register (regafi.fr — the React shell's real backend
  is the Opendatasoft Explore API v2.1, keyless and gate-free): a 25,890-row supervised-entity roster
  (SIREN + LEI dual hard keys, the parent edge rides every row, nom_commerciaux carries renaming
  history) and its 31,107-row per-authorisation timeline (date_debut 1946→today; the ~40 *_json
  columns carry per-service grants with their own effective dates — ODS serialises them sometimes as
  strings, sometimes pre-parsed, and the face normalises in place; the seven-word nature vocabulary
  and the ACTIF/MANDAT situation pair are facet-measured and walled). The first live smoke caught the
  str(None)→"None" join bug — absent filters never join the where clause, now wall-tested offline.
  FHRS is the FSA food-hygiene register (~615,098 establishments, daily refresh): the x-api-version: 2
  header is the only gate, postcode= is 403-walled as a query param on the full /establishments
  endpoint (three encodings measured) while the four real parameters all answer 200 — the PostCode
  field rides every row; the face rides the fast ElasticSearch endpoint, not the 45-50s legacy basic
  pager. NPPES pins version=2.1 + enumerationType=Organizational: org-name search is exact-phrase,
  limit>200 is silently clamped upstream (250 → result_count 200, measured — 1-200 walled locally),
  and NPI-1 rows still mix in — filtered client-side with result_count vs count shipped as the honest
  never-reconciled pair. Offline tests test_flat_0353.py (20 vectors); rate-limits v1.41 (126
  providers / 180 faces); compliance book v1.5 registers all three sources.

- 2026-11-10 (entry 88): **0.3.52 discovery-surface machinery batch (0 new faces, 176 unchanged)
  — `agentdata capabilities` + three CLI repairs + cache keys pinned to the upstream host.**
  ① The capability table is RENDERED from the argparse command tree (new module
  `agentdata/capabilities.py`), never hand-maintained: every realtime face carries its one-line
  `help=` summary, long description, jurisdiction, execution=local, key_required=false, and
  per-parameter flag/required/type/default/closed-set — set equality with `_FLAT_DISPATCH` is
  asserted by tests, so the table cannot drift and re-ships with every release for free. CLI:
  `agentdata capabilities --format json|md --domain-filter <domain> --face <face>`; runs offline,
  branching before any Client/PAT is constructed. The corpus family search/read merges per domain
  into one entry marked execution=hosted + key_required=true — discovery is not paywalled;
  premium = entitlement depth visible in the listing (§9.7).
  ② 32 faces in economy/research/security regained their `help=` catalog lines (a face registered
  without help= is invisible in the domain listing — those three domains used to show NO catalog
  at all); the verb layer takes metavar="FACE" so a domain usage line no longer spells every face
  name (legal's 38-name line was 2,000+ chars) — the per-face catalog lines carry them instead.
  ③ allow_abbrev=False covers root + every domain + verb layer (argparse does not inherit it into
  subparsers: `--api-k` used to silently become `--api-key` — now rejected).
  ④ `cache_key_for(op, params, scope=)` pins the cache key to the provider's baseUrl (the same
  provider id repointed at another upstream — Comext's dedicated root vs plain Eurostat — must not
  answer from the old host's entry); call_provider + the eudamed/de_inso recompute sites moved to
  the scoped form; the historical two-argument call shape stays compatible.
  Offline pins test_capabilities.py (20 tests); full suite 1497 passed / 25 skipped. The
  server-side capability surface is a P2 byproduct — §9.7 records the three clauses.
- 2026-11-09 (entry 87): **0.3.51 legal enforcement tier-2 trio + company FMCSA carrier census
  (+4 faces born flat, 172→176; legal 38→41, company 52→53; providers `fr_adlc` + `it_arera` +
  `us_cftc` + `us_fmcsa` — all four keyless, 0.5/2 polite tier (us_fmcsa 1/2 the big-portal
  Socrata family tier); **the SDK's first IT jurisdiction** (29→30); live-probed 2026-11-09,
  tmp/probe-sdk0350/l5/)** — `fr_adlc_sanctions` / `it_arera_decisions` / `us_cftc_enforcement` /
  `us_fmcsa_carriers`.
  ① The Autorité de la concurrence register is a **two-hop resource chain**: the dataset op (TTL
  1h) resolves the latest csv resource whose URL is build-stamped (`/20261108-110109/` — it rolls
  with every Autorité update and is never hardcoded), then the ext-10 absolute-URL op (TTL 24h,
  timeout 120s) pulls the whole 1,208-row × 5-col register in ONE shot; decimal-string amounts →
  float locally (the ee_erjk precedent); BOM U+FEFF lstripped; **the case total ≠ the row sum —
  two official figures shipped, never recombined** (26-D-05 rows sum 15,260,000 vs the register's
  own 12,670,000; the largest line 15-D-19 €672,332,000 — Geodis/SNCF €196,062,000 each over La
  Poste €99,186,000); filters all local (entreprise casefold substring / id-decision exact / year
  column), limit 1-200 a local slice.
  ② ARERA is a **bare TYPO3 list — no gate, no WAF** (the ARCEP/CRE cousin but gate-free): the
  anno+numero form is ONE deterministic document page (anno=2022&numero=312&tipologia=Delibera
  live-verified single card); tipologia a nine-word closed set matched exactly (Delibera 11,851 …
  Altro 27, pinned per word); the anno wall 1996→current; the count lives in the pager string
  "Numero pagine: 1560 per 15599 risultati" (thousand-dots stripped); rows are server-rendered
  cards measured on five quantities (detail anchor / tipologia / DD-MM-YYYY verbatim / sigla hard
  key NNN/YYYY + SETTORE / oggetto html.unescape); **the PDF path is NOT assembled from the sigla**
  (fileadmin naming drifts across epochs — 398-2026-A.pdf vs 3-96.pdf — the row's own href is the
  only truth); **no limit parameter upstream, none fabricated** (the browsing face is the fixed
  10-row page, --page only); TTL 12h.
  ③ CFTC carries a **UA-fingerprint gate with same-day drift**: the bare agentdata UA answered 200
  at research and 403 the SAME DAY (p04-vs-p08), so the ext-8 full browser document suite is
  PERMANENT in the provider (the afdb/us_ferc family); ?page is 0-based, 0..260 live (page 260
  ends at 1995-07-27, ~10 rows/page ≈ 2,610 actions 1995→); the year dropdown runs
  1995→current and **skips 1998 entirely** — a historical broken year, refused locally with the
  evidence; ?year=YYYY filter (2023 live-verified, releases 8845-23…8809-23); TTL 12h.
  ④ FMCSA is the **Company Census full-history mirror** on data.transportation.gov az4n-8mr2:
  4,528,322 rows (2026-11-09 count), the SoQL verbatim channel ($where raw / $limit 1-500 /
  $offset / $order, no total echo none faked); the 53-column view ships Socrata's per-row null
  omission (a bare carrier row carries ~20 keys); **DUNS "0" is the upstream's placeholder, not a
  value** → honest null; the legacy SAFER dataset 4a2k-zf79 answers dead — walked away, the census
  contract only; TTL 7d (batch-refresh census posture).
  Rate-limits v1.40 (123 providers / 176 faces); offline pins test_flat_legal_0351.py +
  test_flat_company_us_fmcsa.py.

- 2026-11-09 (entry 86): **0.3.50 legal enforcement/party-assets realtime tier-one sextet (+6
  faces born flat, 166→172; legal 32→38; providers `us_ferc` + `ie_sipo` + `ee_erjk` + `ua_nazk`
  — all four keyless, 0.5/2 polite tier; **the SDK's first EE and UA jurisdictions** (27→29);
  live-probed 2026-11-09, tmp/probe-sdk0350/ (15 paced shots, on top of the 2026-11-05 recipe
  round tmp/probe-us-wcluster/))** — `us_ferc_elibrary` / `ie_sipo_lobbying` /
  `ee_erjk_quarterly_reports` / `ee_erjk_election_reports` / `ua_nazk_parties` /
  `ua_nazk_party_reports`.
  ① FERC eLibrary AdvancedSearch is a **POST behind a Cloudflare UA-fingerprint gate** (the
  polite agentdata UA = 403; the Chrome-UA + Origin + Referer suite passes — the afdb ext-8
  family's fifth pinned member): searchText empty = the upstream's own literal "*", docket
  sub-docket suffixes verbatim (CP17-101-007), date_type a four-value closed set whose bounds
  come together, resultsPerPage honoured to **1000** (probed), totalHits **4,722,924** over
  1980→, and **acesssionNumber keeps the upstream's own triple-s** as the official key (the PDF
  rides the download endpoint, out of scope); TTL 12h.
  ② The SIPO register search **404s unless all THIRTEEN parameters ride the query string** —
  explicit empty strings (the face assembles the full set); **returnDateFrom/To are DD-MM-YYYY
  and an ISO date is answered HTTP 500** (the wall is local, before the wire); Total 123,591;
  Lobbyist.CompanyRegistrationNumber is the CRO join key (populated on 43.6% of registrants).
  ③ ERJK paths are **/et/-prefixed** (the bare /api is a 301): the receipts matrix is one shot
  (455 rows, party × period × category, the amount column a decimal string), and the election
  face resolves the organisation's slots, takes the MAIN Põhiaruanne (every slot rides
  available_reports), and flattens report bodies keyed "NAME DD.MM.YYYY" where **reg_code is a
  direct RIK registry code on legal-person payers — and is reused by the register for the
  payer's birthdate on natural-person rows (23.06.1986 live), kept verbatim**.
  ④ NAZK politdata is **all-POST** (GET = 404) with a datatables {page, pageSize, draw} body
  and a **server-side pageSize clamp (send 10 → 20 come back)** — the face asks verbatim and
  reports the clamped reality via count; 321 parties (count echo), each report row embedding
  public_summary (the zero-extra-call money view).
  Rate-limits v1.39 (119 providers / 172 faces); 42 offline pins in test_flat_legal_0350.py.

- 2026-11-06 (entry 85): **0.3.49 company US city-license Socrata trio (+3 faces born flat,
  163→166; company 49→52; providers `chi_bacp` + `lacity` + `nyc_dcwp` — all three keyless SoQL
  verbatim channels (the co_rues contract: $where raw SoQL / $limit 1-500 / $offset>=0
  deep-friendly — Chicago probed past 1,210,000 / $order rejects NULLS, no total echo and none
  faked), conservative anonymous tier 1/2, TTL chi 24h (payment_date refreshes daily) / lacity 7d /
  nyc_dcwp 7d); live-probed 2026-11-05, tmp/probe-us-citylicense-0349/ (rows + counts + facet
  groups on all three city hosts, on top of the research evidence tmp/probe-us-citylicense/)** —
  `chi_bacp_licenses` / `lacity_registrations` / `nyc_dcwp_licenses`; **the state-axis ruling
  extended to the city axis, faces named on the host/locality stem** (`lacity` deliberately not
  `la_` — LA is ISO-3166 alpha-2 Laos, and SDK prefixes are country codes). ① chi_bacp =
  data.cityofchicago.org r5kz-chrr: 1,210,956 rows, full history back to 1997; the two-level
  account_number×site_number key + license_id + the compact id form '2993638-20261216'
  (license_number-expiration); legal_name×DBA duality; license_code/description ×
  business_activity taxonomy; the six-date lifecycle; license_status verbatim (AAI/AA/AIN/CAN);
  the Chicago geo stack; `:@computed_region_*` system columns pass through verbatim. ② lacity =
  data.lacity.org 6rrh-rzua: 632,799 rows; location_account ('0000000108-0001-3') the only join
  key; naics+primary_naics_description the only industry-code face; mailing_* present-only;
  council_district; location_start_date future-dated rows = advance registrations — NOT a
  license book; the computed_region count drifts per row (5↔6). ③ nyc_dcwp =
  data.cityofnewyork.us w7w3-xahh: 72,452 rows — the DCWP applications+licenses book, NOT the
  padlocked licensed-locations table (research pinned); license_nbr '0016371-DCA' (number +
  agency suffix) over business_unique_id 'BA-1322274-2022'; business_category × license_type
  (Premises/Individual); Surrendered rows stay in the book (a history register, not a live
  roster); borough column + the NYC planning geo stack (community_board/council_district/bin/
  bbl/nta/census_tract/census_block_2010_); this host ships NO computed_region columns;
  ~2.5-month refresh lag → TTL 7d. Rate-limits v1.38 (115 providers / 166 faces).

- 2026-11-05 (entry 84): **0.3.48 company US state-license Socrata twin (+2 faces born flat,
  161→163; company 47→49; providers `tx_tdlr` + `wa_doh` — both keyless SoQL verbatim channels (the
  co_rues contract: $where raw SoQL / $limit 1-500 / $offset>=0 / $order rejects NULLS, no total
  echo and none faked), conservative anonymous tier 1/2, TTL TX 7d / WA 24h); live-probed
  2026-11-05, tmp/probe-us-state-license-0348/ (rows + counts + four facet groups, on top of the
  research evidence tmp/probe-us-statelicense/ with view metadata 26/11 columns pinned)** —
  `tx_tdlr_licenses` / `wa_doh_credentials`; **the SDK's first US sub-national state-axis faces,
  named on the state-code prefix** (the ny_open_data procurement precedent). ① tx_tdlr =
  data.texas.gov 7358-krk7 (TDLR All Licenses): 966,778 rows × 26 view columns (18 real + 8
  :@computed_region_* system columns; Socrata omits null fields per row — a bare A/C Technician row
  ships 9 keys, an establishment row carries the business_address/telephone family); license_type ×
  license_number registry key + business_name/owner_name duality + county + subtype family (AE
  287,713 / OP 198,702 / MA 71,351 / REG 57,612) + MM/DD/YYYY expiration column verbatim (the column
  name advertises it: license_expiration_date_mmddccyy); ~40 types, top Apprentice Electrician
  283,425 / Cosmetology Operator 198,702 / Cosmetology Manicurist 71,351; rowsUpdatedAt ≈2026-10-18
  — TDLR batch-refreshes (~monthly) → TTL 7d. ② wa_doh = data.wa.gov qxh8-f4bd (Health Care Provider
  Credential Data): 2,468,860 rows × 11 text-typed columns, daily refresh — the count moved +1 past
  the research probe the SAME day (drift made visible in the row); credentialnumber hard key in the
  registrar's own grammar ('RN.RN.61687583.MSL'; the 1983-vintage 'RN.RN.00079891' rows predate the
  suffix) + credentialtype (Registered Nurse License 377,103 / Nursing Assistant Registration
  296,694 top) × status (Expired 1,518,554 / Active 564,934 / Suspended 6,511) + the
  firstissuedate/lastissuedate/expirationdate three-axis date family + ceduedate. ③ **birthyear
  stripped from every row — PII red line** (birth year + full name is exactly the combination the
  recipe rules out for person-level entity building, the LEIE precedent; names stay, birth years do
  not). Rate-limits v1.37 (112 providers / 163 faces).
- 2026-11-05 (entry 83): **0.3.47 legal AT RIS OGD pair (+2 faces born flat, 159→161; legal 30→32;
  provider `at_ris` — keyless with no published quota and no gate on the API host data.bka.gv.at
  (www.ris.bka.gv.at is the MyraCloud-WAF web shell, never touched; ogd.ris.bka.gv.at serves full
  texts whose URLs the API rows already carry — the SDK stays coordinates-only), polite 0.5/2, TTL
  24h both); live-probed 2026-11-05, tmp/probe-at-ris-0347/ (8 paced shots: Vwgh p1/p2/p3 window,
  GmbH BrKons, Geschaeftszahl 2 Ob 52/16k, '+'≡'%20' byte-control, beyond-last-page)** —
  `at_ris_judgments` / `at_ris_statutes`; **the SDK's first AT jurisdiction** — the Austrian federal
  legal information system, the EU's largest single-source keyless case-law API surface per the
  research register. ① **parameter walls, not rate lines**: Applikation is CASE-SENSITIVE (Vwgh
  answers 200 with 357,857 live documents; VWGH is answered HTTP 200 with an OgdSearchResult.Error
  body whose Message self-exposes the whole schema dictionary; the boolean-flag form ?Vwgh=true is
  SILENTLY ignored and quietly answers the Justiz shard — the deadliest posture of the three) → a
  local exact-case 16-value closed-set wall sits before the wire; DokumenteProSeite is enumerated to
  the pinned default 20 (3/10/50/100 all fail schema validation — page size is an upstream constant,
  --limit a 1-100 local slice); beyond the last page the upstream answers HTTP 500 soap:Client →
  upstream_unavailable, never an empty page, so callers read total from any response and page inside
  ceil(total/20). ② '+' and '%20' encode spaces identically (byte-identical responses, probed); the
  response is an XML→JSON cast (single values arrive wrapped as {"item": v}, Hits totals live in
  #text beside @pageNumber/@pageSize). ③ census: Judikatur 16 shards = 1,008,601 documents (Justiz
  138,516 merged default / Vwgh 357,857 live-drifting daily / Bvwg 292,078 / Lvwg 78,286 / AsylGH
  53,113 / Uvs 25,939 / Vfgh 24,177 / Normenliste 14,676 / Verg 8,143 / Dok 4,873 / Ubas 4,052 /
  Pvak 2,550 / Dsk 1,891 / Gbk 1,067 / Bks 745 / Umse 742) + Bundesrecht/BrKons 442,058 consolidated
  federal-law documents. Rate-limits v1.36 (108 providers / 161 faces).

- 2026-11-05 (entry 82): **0.3.46 company SG data.gov.sg platform pair (+2 faces born flat, 157→159;
  company 45→47; provider `sg_datagovsg` — keyless on the ONE clean host api-open.data.gov.sg
  (www.data.gov.sg and api-production.data.gov.sg answer Cloudflare 403 to non-browser agents —
  never touched), polite 0.5/2, TTL catalog 24h / initiate 1800 s / poll 60 s); live-probed
  2026-11-05, tmp/probe-sg-datagovsg-0346/ (catalog p1 + initiate/poll on the 3.2 MB others-UEN file
  AND the 234 MB ACRA master + a Range GET on the minted URL)** — `sg_datagovsg_datasets` /
  `sg_datagovsg_dataset_download`; **the SDK's first SG jurisdiction** — the ACRA register of record
  rides the national platform as bulk CSV (the keyless-only ruling holds: BizFile per-entity views
  are a paid wall, excluded). ① the catalog is ONE page per call (10 rows; 4,665 datasets across 467
  pages — whole-catalog discovery is an explicit ~467-call page walk) with ONLY ?page= honoured
  upstream (q/pageSize/agency silently ignored, probed same-rows; no search route, no single-dataset
  route) → --q/--agency/--format are LOCAL filters over the fetched page. ② beyond the last page the
  upstream answers 200 with EMPTY rows and ZEROED totals → beyond_range; page 0 is silently clamped
  to 1 upstream → refused locally. ③ the download is a two-step mint: initiate-download answers 201
  with the S3 signed URL IMMEDIATELY (both probe sizes), poll is fallback-only; the minted URL is a
  1-hour signature (X-Amz-Expires=3600) whose mint time, window and true filename are parsed out of
  the signature itself — no S3 roundtrip; **the file BODY rides the batch line (coordinates-only —
  the ACRA master alone is 234 MB)**. ④ an unknown id answers 404 {"error": "No table found for
  dataset ID: …"} → upstream_not_found (the cz_ares posture). Rate-limits v1.35 (107 providers / 159
  faces).

- 2026-11-05 (entry 81): **0.3.45 company ES BORME daily-gazette pair (+2 faces born flat, 155→157;
  company 43→45; provider `es_borme` — keyless with no gate of any kind on www.boe.es (its OWN host,
  no family bucket), polite 0.5/2, TTL day 24h / notice 7d); live-probed 2026-11-05,
  tmp/probe-es-borme-0345/ (day 2026-11-04 = 56/56 rows exact 33A+1B+22C — the primera B subsection
  «Otros actos publicados en el Registro Mercantil» carries BORME-B-* ids; A notice a28.xml MADRID
  756 companies articulo↔parrafo 1:1; C notice c5782.xml CONVOCATORIAS parrafo-only)** —
  `es_borme_day` / `es_borme_notice`. ① the day row is `<li class=dispo>` whose id IS the key and
  whose PREFIX carries the section (BORME-A-*=SECCIÓN PRIMERA empresarios actos inscritos,
  BORME-B-*=«Otros actos publicados», BORME-C-*=SECCIÓN SEGUNDA anuncios); the row TITLE cannot be
  kind-guessed (C rows can be provinces too). ② **the no-publication day is an HTTP 404** (weekends
  / gazette holidays, measured 2026-11-01 Sunday) — declared via notFound and mapped to a structured
  published=false answer, never an error, never retried; a FUTURE date is refused locally so "not
  yet published" never masquerades as "no issue". ③ BORME-S-* summary ids answer 400 upstream —
  refused by the local id wall. ④ the notice is frozen once published (TTL 7d; fecha_actualizacion
  rides the result so a corrected republication is visible); NO NIF/registration number exists in an
  A-notice body — joins ride name + the «Datos registrales» sheet string. ⑤ the upstream has NO
  query surface → --kind A|B|C local section filter / --name NFKC+casefold / --order exact articulo
  number / limit 1-100 local slice. Rate-limits v1.34 (106 providers / 157 faces).

- 2026-11-05 (entry 80): **0.3.44 company ES CNMV entidades register single face (+1 face born flat,
  154→155; company 42→43; provider `es_cnmv` — keyless, polite 0.5/2, the upstream publishes no rate
  window, TTL 24h); live-probed 2026-11-04, tmp/probe-es-cnmv/ (all 14 category pages 200, offline
  re-parse over every evidence file: 1,760/1,760 rows exact, zero unmapped key kinds); **the company
  master register's 27th jurisdiction: ES — Spain's first company face** (legal/economy already
  carry ES faces; the CNMV sanctions register is the same NIF keyspace in the legal domain). The
  register's own grammar, all measured: FOURTEEN categories behind ONE endpoint
  (listadoentidad.aspx?id=1&tipoent=0..13 — securities_firms 113 / portfolio_managers 0 (the SGC
  list moved to its own ListadoGestorasFTA page) / financial_advisers 92 /
  eea_investment_firms_branch 46 / eea_investment_firms_passport 812 / non-eea 1+11 /
  spanish_credit_entities 102 / eu_credit_branches 50+1 / eu_credit_passport 469 /
  eu_credit_subsidiaries_passport 0 (empty category) / non_eu_credit_passport 3 /
  national_financial_advisers 60); the ROW is `<li class="blocks-single">` with one `<a href>`
  wrapping `<span class="tit-small">` — NOT a table, NOT a bare li sweep (936-5,243 li per page, 193
  navigation); the href IS the key with TEN (endpoint,tipo) kinds measured — a kind off the map is
  COUNTED (census.unmapped_key_kinds) never guessed; NIF double form (dashed A-83217281 / bare
  B22526768) normalised for joins, --nif accepts both spellings, raw form kept as a census fact; the
  cookie banner occupies `<h1>` on the 800-row pages so the page title is read from `<title>`; empty
  categories answer a titled page with ZERO rows — honest category emptiness never an error;
  case-sensitivity trap: /portal/Consultas.aspx 403s both capitalisations (a title-less row-less
  page is upstream_unavailable with the path hint); NO query surface → --name (NFKC+casefold) /
  --nif (normalised exact) / --numero (exact) / --limit 1-100 are local scans; the detail-page
  families (esis/esisextranjeraslp/esisentcredito, 150-223KB, keyless 200) are the recipe's phase 2
  — this face carries each row's own detail href so a detail face can compose later;
  roster↔sanctions (datosentidad.aspx, same NIF keyspace) is the licence-lifecycle join, named in
  the reason.

- 2026-11-05 (entry 79): **0.3.43 company CA OSB CCAA restructuring-roster single face (+1 face born
  flat, 153→154; company 41→42; provider `ca_osb` — keyless TWO-HOST pair, catalog on open.canada.ca
  + resource on ised-isde.canada.ca, 0.5/2 polite tier, TTL 24h both ops); live-probed 2026-11-05,
  tmp/probe-ca-osb-0343/ (catalog 200 14KB JSON + latest 2026-Q2 XLSX 200 285,271 bytes PK, zero
  parse failures; the 2016-era 17-column evidence file re-parsed offline); **transport extension 10
  lands here: absolute-URL path ops** — a substituted param value that is itself a full http(s)://
  URL goes in RAW (no quoting, no base prefix) so a catalog-resolved resource URL on another host
  rides verbatim (the ic.gc.ca archives carry '.../$file/x.xlsx', which quoting would mangle to
  %24file); ext-9 bytes re-used for the xlsx (sharedStrings, stdlib unzip); **rider fix disclosed:
  0.3.42 shipped `jp_fsa` missing from company/__init__'s eager-import list** — the attribute only
  resolved in processes that had imported the submodule directly; a fresh interpreter hit
  AttributeError on `company.jp_fsa`; fixed forward with a regression pin (a subprocess
  fresh-interpreter check in test_flat_company_ca_osb.py)**; CA was already a jurisdiction via
  healthcare (company master register 25→26 jurisdictions); the paid Federal Insolvency Records
  Search (1978→today full estates) is excluded per the keyless-only ruling and carried as a
  disclosure in the face's reason.
- 2026-11-05 (entry 78): **0.3.42 company JP FSA licensed-institution farm single face (+1 face born
  flat, 152→153; company 40→41; provider `jp_fsa` — keyless on its OWN host www.fsa.go.jp, 0.5/2
  polite tier, TTL 24h per file; **the SDK's first JP jurisdiction** (23→24 jurisdictions, the
  company master register's 25th jurisdiction); live-probed 2026-11-04/05, tmp/probe-jp-fsa-0342/,
  the hub + all 31 workbooks 200 + PK + sharedStrings with zero parse failures, honest agentdata UA
  4.5s apart)** — `jp_fsa_licensed` over www.fsa.go.jp/en/regulated/licensed/: THIRTY-ONE separate
  registers behind one hub, each with its own as-of stamp and its own sheet shape, ~4,082 entities
  live 2026-11-05 (city_banks 36 = title's own "Total 36 banks" / foreign_banks 57 / regional_banks
  97 (register says 61+34, we count 62+34+1 — honest +1 kept) / bank_holding 31 /
  credit_associations 255 / shinkumi 144 / keito 1 (the Norinchukin Bank alone, its footnote row
  dropped) / trust_business 61 / trust_companies 37 / self_trust 3 / trust_agents 349 (eleven bureau
  【Number：N】 sections summing exactly 349) / foreign_bank_agents 46 (plus 97 nameless
  permission-HISTORY rows counted in the census, never as entities, plus ~3,468 empty spacers) /
  financial_instruments_operators 1,957 (34 without a JCN) / financial_intermediaries 678 /
  high_speed_traders 54 (JCN mostly '―' → null) / crypto_exchanges 27 (Kanto 25 + Kinki 2) /
  electronic_payment_issuers 2 / fx_analysis 3 / clearing_organizations 7 (fico 3 + foreign_fico 4 —
  the one TWO-file category) / fund_clearing 1 / book_entry 2 / trade_repositories 1 / credit_rating
  8 (**a live correction of the research volume: the live cra.xlsx DOES carry the 法人番号 column**) /
  SFBA 2 (no JCN column at all) / securities_finance 1 / designated_parent 2 / exchange_operators 2
  / life_insurers 41 / nonlife_insurers 59 (domestic 35 + branches 24) / insurance_holdings 14
  (register says 15 — honest −1 kept) / foreign_audit_firms 104 (a 545-sheet-row ACCUMULATING
  register folded to the firms)). ① **the channel is transport extension 9 again (accept:'bytes')**
  — the xlsx body ships as a lossless latin-1 string, re-encoded and unzipped with stdlib zipfile;
  these workbooks are sharedStrings, unlike ru_cbr's inline-only sheets (both kinds resolved). ②
  **ONE key under three spellings**: JCN / Corporate Number / 法人番号 map to one field; '―'/'－'
  (full-width dashes) are the register's "not applicable" → null, never a value; the insurance lists
  and the FMI four carry NO corporate number (honest nulls). ③ **the 'Total N banks' subtotal cells
  ride ON DATA ROWS** (bank_holding's "Total 31 companies" sits on the Hokuhoku row) — the row
  stays, the category does NOT change (a subtotal is not a class). ④ **four date decodes coexist**:
  Excel serials (43007 = 2017-09-29 — the first crypto registrations, the register's own history
  corroborating the decode), 平成/令和 era strings ('令和６年４月１日' → 2024-04-01 through NFKC full-width
  folding; base year −1), d/m/yyyy strings (hst's '21/6/2018' — the 21 proves the day leads), and
  English abbreviated months including fafia's 'Aug 7, 2008（Dec 6, 2024）' carrying notification AND
  updating dates. ⑤ **the two Japanese-language sintaku registers concatenate the furigana reading
  onto every value** ('北海道財務局/【計17店】ホッカイドウ…' — kanji, '/', reading): the strip is positional (a
  trailing katakana run), applied ONLY on those two files, never on the romanised ones; the bureau's
  own 【計N社/店】 count rides census.sections. ⑥ **fafia is an ACCUMULATING register** — a firm row
  followed by continuation rows (address fragments + '○'-prefixed foreign-issuer lines) folded into
  the firm; 545 sheet rows → 104 firms, issuers_listed riding the census. ⑦ **the crypto/EP
  registers carry NO header on the bureau column** — the 【Number：N】 counts ride it positionally
  (NFKC turns the full-width colon ASCII; the regex eats both) with the bureau forward-filled; on
  the headerless credit-association sheets the DIGIT JCN is the entity marker (the label rows carry
  a name but no number — without the rule sfc's one-company register would swallow its own title
  row). ⑧ **several registers are FROZEN years back** (securities-finance/designated-parent as-of
  Oct 2017, clearing Aug 2016, fund-clearing Feb 2021, trade-repository Jan 2015, book-entry Dec
  2013) — each file's OWN as-of rides the census and the reason carries the FROZEN warning, so a
  stale snapshot never masquerades as a live list. ⑨ header-shape drift or a missing sheet →
  upstream_unavailable, never a guessed parse (the 表头驱动 anchors + first-claim-wins column mapping —
  'Permission' alone must not swallow the 'Date of Permission' column, the kawase trap). 26 offline
  tests in test_flat_company_jp_fsa.py. Rate-limits v1.31 (105 providers / 153 faces).

- 2026-11-04 (entry 77): **0.3.41 company DE federal insolvency announcements pair (+2 faces born
  flat, 150→152; company 38→40; provider `de_inso` — keyless, polite 0.5/2, TTL 12h for a settled
  window / 1h while the window includes today (the courts publish during the working day); **the
  SDK's first DE jurisdiction** (22→23 jurisdictions); live-probed 2026-11-04,
  tmp/probe-de-insolvency-0341/, ten paced shots + the SDK's own two L4 shots, honest agentdata UA +
  direct egress)** — `de_inso_search` / `de_inso_register_lookup` over
  neu.insolvenzbekanntmachungen.de/ap/suche.jsf. ① **THE PORTAL IS A JAVASX FACES POSTBACK APP, NOT
  A QUERY API** — the chain is GET (the ViewState token + the form action) → POST (the form
  urlencoded); the form action CARRIES THE SESSION ("/ap/suche.jsf;jsessionid=…") and the SDK
  transport keeps NO cookie jar, so the action must be echoed VERBATIM (probed with and without a
  cookie jar: identical 1,077 rows); the ViewState is a ONE-SHOT postback token (a stale one
  silently re-renders the empty search form), so the GET+POST pair is always re-bootstrapped; the
  POST carries Origin + Referer (transport ext-⑦ form-urlencoded + ext-⑧ per-request headers). ②
  **THE ROW GRAIN IS THE ANNOUNCEMENT, NOT THE CASE** — one case carries several announcements on
  one day ("255 IK 107/25" three times on NW 2026-11-02) and the rows are never deduped: NW
  2026-11-02 = 1,077 rows = 676 distinct cases = 675 debtors, 401 duplicate case rows kept. ③ the
  Register cell "<court>, <TYPE> <number>" (HRA/HRB/VR/PR/GNR/GSR) is the HARD JOIN KEY against the
  commercial registers and rides only ~9% of the rows (98 of 1,077) — an empty cell is an honest gap
  (null), never a dash. ④ the Aktenzeichen is a quartet "<Abteilung> <AR|IE|IK|IN> <lfd>/<Jahr>";
  the Abteilung may be absent ("IN 261/24" → the upstream's "ohne Abteilung" checkbox — measured:
  with the checkbox 1 hit, without it 0) and the number may carry a trailing decoration ("810 IN
  1046/26 K-33-"). ⑤ the name field matches the SURNAME / company designation EXACTLY,
  case-insensitively ("af-media gmbh" → 1 hit, "AF-Media" → 0) — the upstream's own semantics, not
  ours; the first name and the seat have their own fields. ⑥ the Insolvenzgericht select is INERT —
  asking for R3101 (Aachen) returned rows from Wuppertal / Gera / Charlottenburg / Darmstadt /
  Dortmund / Osterode / Frankfurt / Potsdam (32 rows, none of them Aachen) — so the face does NOT
  expose it; the wildcard select changes the matching operator but never makes a partial token
  match. ⑦ the upstream REFUSES WIDE WINDOWS: "Ihre Suche ergab zu viele Treffer. Die maximale
  Trefferzahl beträgt 1000. Bitte schränken Sie Ihre Suche ein." — a single state-day still renders
  above the stated cap (NW 2026-11-02 = 1,077; 2026-11-03 = 1,063) while a two-day state window and
  an 8-day Berlin window are both refused, so the working grain is ONE STATE x ONE DAY; the refusal
  is NOT an error — it comes back as a structured state with the upstream's verbatim German sentence
  plus the narrowing hint. ⑧ the register lookup demands the entry UNAMBIGUOUSLY (court + type +
  number all three; a half-filled entry is rejected upstream with "Der Registereintrag muss
  eindeutig belegt sein") and the 149 register courts are embedded (the upstream code R1101 or the
  court name "Düsseldorf"). ⑨ KNOWN BOUNDARY: the announcement full text is the row's zoom popup and
  needs a REAL BROWSER CLICK (a plain form post re-renders the list, an AJAX partial response
  carries an empty ihd_text, and GET /ap/text.xhtml stays empty) — the face returns the six
  announcement cells only. ⑩ a form-validation error surfaces as usage_error with the upstream's own
  German sentence ("Fehler in Feld '…'") and an unexpected page shape as upstream_unavailable; the
  caching is LOGICAL (the transport's own key would carry the per-session jsessionid, so the
  provider caches the parsed payload under the filter key). The transport grew one line for this
  face: the urlencoded POST branch now drops the path-template parameters from the body (the JSON
  branch already did) — the session rides the path and the upstream form carries no such field. 37
  offline tests in test_flat_company_de_inso.py. Rate-limits v1.30 (104 providers / 152 faces) —
  **merge provenance 2026-11-06**: renumbered from entry 74 (main's 0.3.36–0.3.40 audit took 74 and
  the housekeeping pair 75/76, so the 0.3.41–0.3.44 chain renumbers +3); entries 81–84 pay the
  0.3.45–0.3.48 changelog debt at this merge, and the rate-limits ledger renumbered in step (+1, its
  v1.29 taken by the audit rider).

- 2026-11-05 (entry 76): **MAPPING.md per-domain split (0 new faces, 150→150; no version number — a
  ledger-housekeeping batch, plan A of the codex-debated design, C kept as-is, B deferred with triggers)** —
  the internal upstream-mapping ledger, grown to 150 face cards in one file, is split into eight booklets
  `sdk/python/mapping/<domain>.md` (strict one-domain-one-booklet — security's 4 faces keep their own booklet,
  mirroring the tests/ eight-booklet isomorphism; no small-domain merging) + a slim `MAPPING.md` holding the
  discipline clauses, the version-line batch window (5 lines, 0.3.36–0.3.40) and a static eight-line
  hand-written index (no generator) + `sdk/python/MAPPING-changelog.md` archiving the 25 older version lines
  verbatim (the api.md entry-75 window policy mirrored). ① **migration**: a one-shot Python script
  (tmp/probe-mapping-split/split.py, reads the git HEAD blob and asserts worktree==HEAD before touching
  anything) moved every card verbatim under byte-level conservation assertions — per-domain and global card
  counts, card-body multiset equality, prose multiset equality, version-line round-trip 30=5+25, slim file
  zero card-level headings. ② **three classes of pre-existing defects repaired in passing**: the
  nzco_companies/nzco_directors pair (company 0.3.30 faces) stranded after appendix B is repatriated into the
  company booklet; card-order inversions (company kr/kz plus healthcare/legal/procurement/economy block
  reordering) are restored to the card-level lexicographic discipline; non-face 迁移表 blocks pinned at
  section ends — esg/research/security booklets are byte-untouched. ③ **gates rewritten to directory scan**:
  `test_mapping_card_integrity.py` 3→7 checks (adds domain-attribution — the nzco class now machine-red,
  orphan-card, booklet-sortedness at card level with the A/B one-card-two-faces identity, slim-index shape)
  and `test_face_docs_coverage.py` check 4 retargeted to `mapping/<域>.md`; pytest full suite **1,135 passed
  / 25 skipped / 320 subtests**. ④ **OSS exclusion**: `mapping/` and `MAPPING-changelog.md` added to the
  opensource whitelist excludes in directory-prefix form (the MAPPING.md internal-jargon ruling, tests/
  precedent — future booklets auto-blocked). ⑤ **pointers retargeted and grepped clean**: registration point
  4 in face-acceptance.md, the research/security/healthcare design books and research.md, command-naming §二,
  README fast-start + semantics notes, tests/README L1 row, the agentdata `__init__` comment — no live
  pointer still cites the pre-split card location; historical narratives (api-changelog entries, README
  version ladders, MAPPING discipline-clause pointers, which stay valid in the slim file) deliberately
  untouched. ⑥ **B deferred with triggers** (the codex verdict, archived tmp/probe-audit-0340/
  codex-mapping-verdicts.md): generator-style derivation waits for ≥2 semantic drifts per batch or >200
  faces with a derivable-row majority; pilot = the ILO family (the timeuntil/timeto drift precedent).

- 2026-11-05 (entry 75): **docs/rules housekeeping batch (0 new faces, 150→150; no version number — the
  in-flight 0.3.41 DE-insolvency pair belongs to a separate stacked branch).** ① Changelog archive split:
  entries 1–68 (plus the five unnumbered 2026-10-13/16/20 entries) moved verbatim to
  `docs/domains/api-changelog.md` (newest-first, soft-wrapped — rendered text unchanged); this section keeps
  only the current batch window (69–75) under a window-policy note. Trigger: the master contract had grown to
  296,664 chars with 43 physical lines over 2,000 chars (longest 38,706 — the §9.6 lineage narrative, now
  soft-wrapped in place), past what tooling and review can read. Cross-file pointers that cited archived
  entries by number were retargeted (face-acceptance.md / rate-limits.md / README.md release history). ②
  faces.py thin-method freeze ruling (2026-11-05, codified in `sdk/python/tests/README.md` §四): face methods
  stay thin — validation + delegation + docstring; ALL provider-interaction logic (header suites, challenge
  gates, parsing, pagination, shaping) lives in per-provider modules; no new inline implementations in
  faces.py, legacy migrates opportunistically (the 0.3.x provider-module pattern made formal). Gates re-run:
  pytest 1,131 passed / 25 skipped / 320 subtests; gen + build + check 0 errors. No registration points
  touched (no new faces/providers/domains).

- 2026-11-04 (entry 74): **0.3.36–0.3.40 acceptance audit (twelve new faces, 138→150; the nine of
  0.3.37–0.3.40 live-replayed with from_cache=false) — one live defect found and fixed: the RU CBR credit
  register sits behind a DDoS-Guard JS challenge** — audited against `docs/domains/face-acceptance.md` v1.0
  (five dimensions × four machine gates × ten registration points). **A. the live defect**:
  `company ru_cbr_credit_orgs` answers HTTP 403 with a **DDoS-Guard JS-challenge stub** (902 bytes, "Checking
  your browser before accessing", `/.well-known/ddos-guard/js-challenge/`) — the `/banking_sector/` +
  `/finorg/` HTML tree refuses the **default agentdata UA**, so the 0.3.37 channel note ("honest agentdata UA + direct egress = 200", observed at research time) no longer holds on this host; measured 2026-11-04,
  tmp/probe-ru-cbr-0340/: default UA **403 ×2**, **full browser document suite → 200 ×2** (1,897 rows, as-of
  04.11.2026) — the ext-8 per-request override family (afdb/ungm). **fix**: the provider now sends the browser
  document suite, and a challenge page arriving with 2xx is refused as `upstream_unavailable` instead of being
  parsed as an empty register (accept:'text' would otherwise hand the stub to the parser and answer "0 of 0
  rows" — a false negative on a screening face). Post-fix live run: 1,897 rows scanned, four-status census
  Действующая 358 / Отозванная 282 / Аннулированная 2 / Ликвидация 1,255, as-of 04.11.2026. **the gate is
  path-tree scoped** — the sibling legal `ru_cbr_warning_list` export surface (`/Queries/UniDbQuery/`) is not
  challenged and re-verified live (from_cache=false). Errata recorded in the design card §4.22 (fifth pit) and
  rate-limits v1.29 (the v1.25→v1.26 "no gate of any kind" reading is marked falsified; rates and TTLs
  unchanged — a UA-fingerprint gate is not a rate line). **B. the four machine gates**: pytest full suite
  **1,129 passed / 25 skipped / 320 subtests** (the audit itself added 26 nails — upstream-echo + domain-gate
  pins on seven faces, four new docs-coverage checks, and the new MAPPING card-integrity gate); L4 replay of
  the nine new faces with **`--no-cache`** (the cache-hit form only proves the envelope shape, not the wire) →
  **8/9 PASS with from_cache=false**, the one FAIL = the CBR defect above → fixed → re-verified live;
  `check-params` **166 faces / 684 domain-specific flags / 0 missing curation / 0 stale / 0 broken copy**;
  site build + check **0 errors, 1 known benign warning** (SDK_TAG v0.3.25 ≠ internal v0.3.40 — release-window
  normal). **C. the whole-batch registration debts, closed**: the 0.3.36–0.3.40 batch had shipped with
  registration points ④⑤⑥⑧ **entirely missing** for all twelve faces, and the existing gates could not see it
  (they only checked the design card and the Chinese README) — ④ MAPPING.md: 12 face cards + 5 version lines
  (0.3.40→0.3.36) added; ⑤ README.en.md: the English command index rebuilt (157 command lines, 150 faces, 103
  public APIs, 22 jurisdictions); ⑥ command-naming.md §9: 12 rows (137–148) added, head/tail counts 138→150
  with the trajectory 138→141→143→148→149→150; ⑧ tests/<域>.md: company booklet 31→38 faces, legal 25→30 faces.
  Those four blind spots are now machine-enforced — `test_face_docs_coverage.py` gains four checks (MAPPING
  card / README.en command / §9 row / booklet row), so a future batch can no longer pass the gates with
  registration undone. **D. a pre-existing defect found on the way**: six MAPPING cards (`ch_zefix_firm` /
  `ch_zefix_firm_search` / `fr_recherche_search` / `fi_ytj_companies` / `no_brreg_enheter` / `no_brreg_roller`)
  had **headings but no card body** — the 2026-10-29/30 merge resolutions (9dc0bba6 / 22c01abf) moved each
  table (rows reversed, header row pushed to the end) under a neighbouring card, so a "heading exists" gate
  saw them as present; not a regression from this batch, and the six bodies were restored verbatim from
  8ecfd316 — the new gate `test_mapping_card_integrity.py` (card has its own body / no two cards share a body
  / rows not reversed) makes merge-displacement red on sight. **E. the ten registration points, ticked**: ①
  `service/shared/gateway/capabilities.mjs` — all twelve face names present ✓ ② this entry + §9.6 ✓ ③ domain
  design cards — face section + fenced command + upstream reconciliation table per new source (company §12: TR
  SPK / RU CBR / BR BACEN ×4 / TR BDDK; legal §17: SEBI / RU CBR warning / BR BACEN regimes+complaints / TR
  SPK) ✓ ④ MAPPING.md ✓ ⑤ README.md + README.en.md ✓ ⑥ command-naming.md §9 ✓ ⑦ rate-limits.md — eight new
  provider rows + head count 103 + v1.29 ✓ ⑧ tests/company.md + tests/legal.md + tests/README.md §五 baseline ✓
  ⑨ site gen partition + `_params` ✓ ⑩ L4 DOMAINS — N/A this batch (no new domain; RU joined as jurisdiction
  21→22 at 0.3.37, BR was already in through the procurement face) ✓. **F. the batch process** (`face-acceptance.md`
  §批级流程): ① pytest full green ② `npm run gen` check-params green ③ `node site/build.mjs` +
  `node site/check.mjs` 0 errors ④ L4 live one-shot per face, from_cache=false, all recorded ⑤ the ten points
  ticked into this entry ⑥ side-branch MR pending user review. **G. the compliance book, extended**: the eight
  new providers were registered in `docs/compliance/thirdparty-api-compliance.md` **v1.2** (89→97 providers;
  eight rows all ⚪ 待核 — no terms page was fetched this round, and per the 2026-11-04 ruling *no terms ≠ 🔴*; 形态
  A unaffected: we ship query code, not data, and charge no fee), and §2.3's 形态 A census was corrected to 97
  sources with the browser-simulation tier 4→**5** (ru_cbr_credit joins afdb/ungm/rasff/nzco). **H. a
  batch-wide date error, swept**: every `2026-11-05` stamp in the batch's files was a future date (all the
  commits are 2026-11-04 +08:00) — normalised to 2026-11-04 across the design cards, the rate ledger, MAPPING,
  both READMEs, the provider modules and the five test files, without touching genuine data-range dates.

- 2026-11-04 (entry 73): **0.3.40 company TR BDDK authorised-institution cards (+1 face born flat, 149→150;
  company 37→38; provider `tr_bddk` — keyless on its OWN host www.bddk.org.tr (NOT the SPK family on
  ws.spk.gov.tr), 0.5/2, TTL 24h; live-probed 2026-11-04, tmp/probe-tr-bddk-0340/, honest agentdata UA +
  direct egress, twelve paced category pages)** — the BDDK (Türkiye banking regulator) authorised-institution
  card register: TWELVE server-rendered category pages, each carrying its whole category (640 cards live:
  banks 67 / financial-leasing 86 / factoring 118 / financing 31 / financial-holding 3 / asset-management 44 /
  foreign-bank representatives 36 / independent audit 73 / valuation 169 / credit-rating 1 / professional
  associations 3 / savings-financing 9), no paging, no query surface — one fetch per category per TTL window,
  local scan, limit 1-100 local slice. ① **the cards are NOT in the table**: the page shows four contact lines
  and the register lives in the detayliGor popup button's 13 data-* attributes (ad / aciklama / isFaaliyette /
  eftKodu / isDijital / telefon / faks / adres / webadresi / sektordenCikisTarihi / kurulKarari). ② **"-" is
  the upstream's placeholder, not a value** (426 exit dates, 79 decisions and 2 descriptions carry it) →
  honest null, never a dash and never 0. ③ **a lifetime book** — 418 in operation / 222 exited cards; the
  exited cards are the screening surface, and 8 of them carry no exit date while 79 carry no decision number
  (honest gaps). ④ the board decision number lives in two places — kurulKarari's trailing digits ("01.10.2009 - 3373" / "01.09.2022/10318", two separators in the wild) or the prose of aciklama ("… 1695 sayılı Kararı";
  158 cards carry prose, 85 a number). ⑤ **same-name cards are NOT collapsed**: 640 cards = 631 distinct
  category+name pairs, and the 9 duplicate groups are NOT all the same record (ZİRAAT FİNANSAL KİRALAMA
  appears twice — once active, once exited with decision 8276; VFS twice exited with the same decision written
  two ways) → the register is kept as published and the census reports duplicate_name_groups. ⑥ eftKodu = the
  EFT routing code on 343 cards (the payments join key), isDijital = "(Dijital Banka)" on the six digital
  banks; NO registration number, MERSIS key or tax id on the cards — the join to the SPK register is by name +
  domain. ⑦ the name filter folds Turkish diacritics (ASCII "ISBANK" finds "İŞ BANKASI"). 29 offline tests in
  test_flat_company_tr_bddk.py. Rate-limits v1.28 (103 providers / 150 faces).

- 2026-11-04 (entry 72): **0.3.39 legal BR BACEN rdrweb complaints (+1 face born flat, 148→149; legal 29→30;
  provider `br_bacen_complaints` — keyless on its OWN host bucket www3.bcb.gov.br (NOT the olinda family),
  0.5/4 polite publication posture, TTL 24h both ops; live-probed 2026-11-04, tmp/probe-br-bacen-0339/, honest
  agentdata UA + direct egress)** — the RDR (Reclamações - Demandas Reclamadas) ranking: the citizen
  complaints BACEN received, analysed and closed per reference period. ① TWO ops: catalog
  `GET /rdrweb/rest/ext/ranking` (13 years 2014→2026; periodicidades shift across eras — MENSAL 2014-15,
  BIMESTRAL 2016, TRIMESTRAL banks / SEMESTRAL consortiums from 2017) + `GET /rdrweb/rest/ext/ranking/arquivo`
  (one ';' cp1252 CSV per (ano, periodicidade, periodo, tipo); the 2nd accept:'bytes' consumer after
  ru_cbr_warning_list — latin-1 lossless round-trip, cp1252 decode in-module). ② **catalog-as-axis**: a
  combination the catalog does not list answers HTTP 204 with a 0-byte body (live-verified), so the wall sits
  BEFORE the wire — usage_error lists the available combos straight from the catalog (the dgcomp closed-set
  posture); the offline fake catalog raises "the catalog wall leaked" if any ghost combo ever reaches the
  wire. ③ **resolution order = year FIRST** (the live `--periodo 4` trap: cross-year slot resolution silently
  landed on 2016 BIMESTRAL p4 panels with rc=0 — now periodicidade/periodo validate WITHIN the resolved year,
  default year = the latest year carrying the tipo, errors append "older panels: pass an explicit --ano"). ④
  schema drifts by tipo/era, keys present-only (the institutions-register precedent): banks 2019+ 15 cols
  (Categoria Top 15/Demais, Tipo Conglomerado/Banco-financeira, CNPJ IF 8-digit root only on Banco/financeira
  rows, Índice honestly blank on unranked rows — 73/221 carry one in 2026-T3,
  answered/upheld/upheld_extrapolated/analyzed, clients CCS+SCR/CCS/SCR, trailing ';' phantom column); banks
  2014-18 16 cols (size-band Categoria, regulated_upheld/regulated_other/unregulated/complaints_total, clients + FGC, Mês period); consortiums 11 cols (CNPJ AC root on EVERY row — the only full-key branch,
  Administradora naming, clients = consorciados). ⑤ `_num()`: digits→int, pt-BR comma→float ("859.383,75" →
  859383.75 = live max, the MW IP small-base payment conglomerate), blank→None never 0; labels (3º, 1º, Mês)
  verbatim. ⑥ live anchors: banks 2026-T3 221 rows ITAU 43.2 / consortiums 2026-S1 85 rows / 2015 MENSAL p6 73
  rows AGIPLAN; 29 offline tests in test_flat_legal_br_bacen_complaints.py. Rate-limits v1.27 (102 providers /
  149 faces).

- 2026-11-04 (entry 71): **0.3.38 legal+company BR BACEN Olinda quintet (+5 faces born flat, 143→148; legal
  28→29, company 33→37, two new keyless providers — NOT a new jurisdiction: BR was already in the SDK through
  procurement br_pncp_contracts, so the SDK stays at 22 jurisdictions)** — the research volume
  br-bacen-olinda-recipe (册 236) landed as two provider modules sharing one host (olinda.bcb.gov.br, one
  host-layer bucket, 0.5/4 polite publication posture, TTL 24h every op). ① `br_bacen_institutions`: FOUR
  resources merged (SedesBancoComMultCE 154 / SedesCooperativas 752 / SedesSociedades 704 / SedesConsorcios
  130 = 1,740 rows), the per-family key variants kept verbatim (cooperativa carries NO SEGMENTO — its own
  CLASSE/CATEGCOOPSING/FILIACAO/ASSOCIACAO instead); CNPJ is the 8-digit root. ② `br_bacen_branches`: 13,590
  rows across TWO $top=10000/$skip=10000 pages ($inlinecount is a 400 — the register size is what you pull);
  three-part CNPJ + the joined 14-digit cnpj_full (the RFB join key); COMPE missing on 731 rows → null. ③
  `br_bacen_domains`: 1,892 rows of verified-domain status — the anti-phishing edge with 1,079 honest
  negatives kept in the scan and the upstream typo 'intregrante' kept verbatim. ④ `br_bacen_dasfn`: 10,419
  per-endpoint rows × 513 CNPJs × 4 API kinds; the upstream serialises null Argumento as the literal string
  'None' (normalised to null, pinned offline); **path trap pinned live: /DASFN/versao/v1/ is the live service
  — the recipe's /DASFN/v1 form answers 403 (Olinda's malformed-service response, NOT a gate: honest UA + zero
  extra headers = 200 on the versao path)**. ⑤ `br_bacen_regimes` (legal): the 25-row special-regimes register
  — all LIQUIDAÇÃO EXTRAJUDICIAL, Inicio 2013→2026, the liquidation contact block on every row, --cnpj
  accepting root or whole key. Channel: honest agentdata UA + direct egress + zero extra headers = 200
  everywhere; %24top percent-encoding passes verbatim through urlencode (pinned live). Offline pins
  test_flat_company_br_bacen.py (27 tests / 111 assertions, incl. the two-page $skip assembly + the %24
  channel) + test_flat_legal_br_bacen_regimes.py (14 tests / 60 assertions).

- 2026-11-04 (entry 70): **0.3.37 legal+company RU CBR duo (+2 faces born flat, 141→143; legal 27→28, company
  32→33, two new providers ru_cbr_warning (legal) / ru_cbr_credit (company) — keyless, 0.2/1 (the
  static-heavy-file posture), TTL 24h register posture — the SDK's first RU jurisdiction, 21→22; live-probed
  2026-11-04, tmp/probe-ru-cbr-0337/, honest agentdata UA + direct egress)** [**the credit face's channel note
  was falsified at the 2026-11-04 acceptance audit — the /banking_sector/ tree sits behind a DDoS-Guard JS
  challenge for the default UA (the export surface was not); see entry 74**] — ① `ru_cbr_credit_orgs` (the
  Bank of Russia credit-organisations register, `GET /banking_sector/credit/FullCoList/`: ONE ~790KB HTML page
  = 1,897 rows × 9 columns verbatim, no paging no query surface → local scan name/status/ОГРН; the as-of stamp
  lives in the `<title>` and moves with the nightly rebuild — it rides the census; **four license statuses
  verbatim** Действующая 358 / Отозванная 282 / Аннулированная 2 / **Ликвидация 1,255** — the research volume
  named only two, the probe corrected it, and the liquidation wall is the register's LARGEST segment, not edge
  noise; kind is EMPTY on the 1,746 universal banks — the register's own convention, kept null, six named
  kinds for the rest; **ОГРН = the ЕГРЮЛ join key, empty on 188 legacy/liquidated rows**; the name cell
  anchors /finorg/foinfo/?ogrn=… — the register's own per-entity edge, kept as foinfo_path; reg_date
  DD.MM.YYYY verbatim 1989→2026). ② `ru_cbr_warning_list` (the warning list of entities with signs of illegal
  financial activity,
  `GET /Queries/UniDbQuery/DownloadExcel/123126?FromDate=01/01/2014&ToDate={today-UTC}&posted=False`: ONE
  ~3.1MB xlsx = 27,635 rows × 12 columns verbatim, span 2021-02→, nightly rebuild — the daily ToDate rolls the
  cache key; American date order, %2F-encoded query passes untouched; **six canonical violation kinds verbatim
  Russian** (pyramid 14,054 / illegal securities professional 7,356 / illegal lender 2,567 / investment
  solicitation 116 / platform operator 16 / insurance 57 — rows keep the comma/newline-joined wording
  including two rows with embedded raw
, the filter splits per part); **six record types** (Интернет-проект 22,798 — four fifths of the register /
  Юридическое лицо 3,030 / Точка присутствия 924 / Компания 818 / ИП 64 / Прочее 1); **ИНН on only 3,094
  rows** (internet projects ship none); **internet-project rows carry their t.me/*/workers.dev fronts in the
  ADDRESS column** — `--site` matches site AND address for that reason; Дополнительно semantics unpublished —
  kept verbatim, not interpreted; PII = the FZ 115 statutory public register, the co_sic_sanctions/ie_revenue
  posture. **Transport extension 9 shipped here: `accept:'bytes'`** — op-declared binary channel; the body
  arrives as a LOSSLESS latin-1 string (1 byte = 1 char — utf-8-replace would poison a ZIP with U+FFFD), the
  provider re-encodes `.encode('latin-1')` and parses with stdlib zipfile (inline strings only, no
  sharedStrings.xml; Excel serials epoch 1899-12-30 → ISO); the curl subprocess text-decodes its body →
  intercepted as usage_error (same as POST+curl); an EMPTY 2xx body on a bytes op raises the dedicated
  upstream_unavailable error (the ilo_stat empty-200 lesson). Same-host pair: www.cbr.ru carries both
  providers on the shared host-layer bucket. Trap ledger: xlsx parses as zip+xml (BIFF .xls siblings deferred
  to a later round); the register has no query surface — all filters are local). L4 live-fire: company
  `--name "СБЕР"` → 8/1,897 (l4/credit_sber.json), legal `--violation pyramid` → 14,666/27,635
  (l4/warning_pyramid.json).

- 2026-11-04 (entry 69): **0.3.36 legal+company TR SPK trio (+3 faces born flat, 138→141; legal 25→27, company
  31→32, two new providers tr_spk (legal) / tr_spk_borsa (company) — keyless, polite 0.5/2 both; the SDK's
  FIRST Turkey-jurisdiction batch, 20→21 jurisdictions; probe corpus tmp/probe-tr-spk-0336/ 2026-11-04, ten
  spaced shots + the SDK smoke, four L4 live shots)** — ① `tr_spk_fines` (the whole administrative-fine
  register in ONE 1.3MB GET — 2,281 rows × 14 verbatim columns, karar years 2016→2026; **1,281 subjects are
  individuals with a masked mkkSicilNo** ("28***449********" — the person-detail endpoint keys on the UNMASKED
  MKK number, not public → person rows ship two-column, no fabricated detail); davaBilgisi Var 682 with
  yargilamaAsamasi filled exactly on the Var rows — the lawsuit stage rides along; tutar = the fine in TL, min
  9,321 → max 362,123,139.86; a census (persons/firms/dava_var/year span) rides the reason and zero hits =
  clean screening); ② `tr_spk_bans` (both trading-ban walls in one call — 295 persons + 3 companies keyed by
  the 16-digit MERSIS, each company auto-enriched with its ban edges via a detail GET: pay = the banned
  issuer, payKodu = the BIST ticker, karar no./date — the substance of a ban; name screening covers
  person/company/**banned-issuer** names); ③ `tr_spk_listed` (the publicly-listed directory, two one-shot
  walls Borsa 628 + BorsaDisi 121 scanned locally; mersisNo = the MERSIS join key with 8 empty→null rows; the
  lifecycle state rides INLINE in unvani — "(İFLAS NEDENİYLE) TASFİYE HALİNDE…" on 16 rows, no separate status
  column; the `--mersis` single-record channel adds tur/faaliyetDurumu/street-address, and **sirketVarmi
  LIES** — an off-register MERSIS also answers true with an all-null sirket shell (pinned live), so found
  mirrors unvani being set). **Channel falsified live**: the research volume's Chrome-UA + proxy + Referer
  suite is unnecessary at the SDK layer — honest agentdata UA + direct egress + zero extra headers = 200 on
  all seven endpoints (the kr_hometax/in_sebi precedent); **the Swagger v2 lists expose no query surface**
  (the POST IdariParaCezalari yil body is silently ignored, pinned dead) so name/year/type are local filters —
  payload walls (one fetch per TTL window), not rate lines; both providers share the host-layer bucket on
  ws.spk.gov.tr (the www.sebi.gov.in one-host-two-providers precedent); TTL 24h every op; rate-limits v1.24
  (97 providers/141 faces, the §3/company/legal heading counts also caught up — the 0.3.35 round had left them
  stale); offline pins test_flat_legal_tr_spk.py + test_flat_company_tr_spk.py.

- 2026-11-04 (entry 68): **0.3.35 legal+company IN SEBI trio (+3 faces born flat, 135→138; legal 24→25,
  company 29→31, two new providers in_sebi (legal) / in_sebi_intm (company) — keyless, polite 0.5/2 each, the
  upstream publishes no rate window, both share the www.sebi.gov.in host-layer bucket; **the SDK's first
  India-jurisdiction faces — legal's first IN face and the company master register's 20th jurisdiction**;
  probe corpus tmp/probe-legal-0335/ 2026-11-04, three probe rounds ip1/ip2/ip3 + smoke)** — `in_sebi_orders`
  (the SEBI enforcement-orders corpus over POST www.sebi.gov.in/sebiweb/ajax/home/getnewslistinfo.jsp — a
  form-urlencoded AJAX-fragment channel, transport extension ⑦ + accept text + the ext-⑧ XHR header trio; **11
  categories verbatim as the register's own sid/smid/sText/ssText/smText quintet carries them** (member_orders
  smid=2 "Orders of Chairperson/Members" 6,433 default · ao_orders smid=6 "Orders of AO" 12,020 · sat_orders 1
  · settlement_board 3 · settlement_court 146 · rti_aa 4 · schemes 5 · court_orders 7 · special_courts 77 ·
  quasi_judicial 133 · regulation_30a 138); **one stateless channel serves paging + search + date windows**:
  the full 16-field body is always sent (nextValue=1, deptId=0, sid=2, ssid=9, ssidhidden=9, intmid=-1,
  sText="Enforcement", ssText="Orders", smid + smText=the official category name, fromDate/toDate DD-MM-YYYY,
  search) plus `next="n"` + `doDirect=str(page-1)` zero-based — the fresh-search marker `next="s"` IGNORES
  doDirect and is never needed, and the public listing's GET paging params are ignored (册 231); the fragment
  answers hidden inputs first (**totalpage's value= is UNQUOTED**, nextDel=25-or-0 page size,
  nextValue=1-based echo) → the footer `<p>&nbsp;1 to 25 of 6433 records</p>` →
  `<tr role='row' class='odd|even'>` rows (date, PDF-anchored title) → the `#@#` breadcrumb; **a page past the
  last answers the CLEAN empty page** (`No record(s) available.`, nextDel=0, total→None) — no snap-back, the
  kz_gbd_ul opposite; two research claims falsified live: the proxy+Chrome-UA channel is unnecessary (the
  honest agentdata UA + direct egress passes everywhere — the kr_hometax precedent) and「缺一即异常」is false for
  smText (a body missing it answered the identical 25 rows) though the full body is always sent
  belt-and-braces; search walled ≤200 chars, dates walled DD-MM-YYYY, page ≥1; row = {date, title, url} with
  total/pages/page/count/has_more; TTL 12h) · `in_sebi_intermediaries` (the recognised-intermediaries register
  over POST /sebiweb/ajax/other/getrecognisedintm.jsp body {intmId, search, regNo} — a card-table fragment, no
  paging, every matching card in one response; **37 categories verbatim intmId** — sb_equity intmId=30 the
  default, aif 16, cra 7, fpi 29, mutual_funds 23, portfolio_managers 33, investment_adviser 13,
  research_analyst 14 …; **search XOR regno is a hard local wall** — an empty search over a full category
  TIMES OUT server-side (intmId=30 = 5,011 equity brokers, 240s+ no answer, measured; the no_brreg navn XOR
  organisasjonsnummer precedent), so both→usage_error mutually-exclusive and neither→usage_error citing the
  timeout evidence; **the card field set varies by category** (an equity-broker card carries Trade Name +
  Exchange Name; a CRA card carries Contact Person + Correspondence Address with registration_no
  IN/CRA/001/1999 and no exchange — per-class regno formats INB…/INZ…/IN/CRA/…), so every title/value span
  pair is harvested with a known-label map (Name/Trade Name/Registration
  No./Type/E-mail/Telephone/Address/Contact Person/Correspondence Address/Validity/Exchange Name/Status) and
  unknown labels verbatim; E-mail arrives HTML-entity-encoded (`&#64;`/`&#46;`) → unescaped; **a trailing
  EMPTY skeleton card** (serial number only, zero pairs) is skipped; one entity multi-exchange = multi-cards
  (the dedupe key is regno+exchange downstream); TTL 12h) · `in_sebi_default_brokers` (the
  defaulters-&-expelled negative register over GET /sebiweb/broker/BrokerAction.do?doBroker=yes — one shot, a
  1.24MB page, 445 cards, no paging, no search, Accept text/html to mirror the live shot; labels carry
  trailing spaces ("Trade Name ") — normalized; Status census: Defaulter 80 / Expelled 215 / "Defaulter and
  expelled" 150 across 12 exchanges (NSE 189 / BSE 67 / MSE 55 …); TTL 24h — a frozen-ish historical negative
  roster). Jurisdictions IN×3; v1.23 (95 sources / 138 faces); per-face offline pins
  test_flat_legal_in_sebi.py + test_flat_company_in_sebi.py; live acceptance one shot per face 2026-11-04
  (tmp/probe-legal-0335/l4/); the legal design book §4.24 + §17 and the company design book §4.20 + §12 /
  MAPPING / README / capabilities / _params / company.mjs + legal.mjs all carry the batch. —
  **十处登记（face-acceptance v1.0 维度 5）**：① `service/shared/gateway/capabilities.mjs` 三行（company 31 / legal 25）✅②
  本册 §9.6 三行 + lineage 138 面 + 本条 ✅③ legal 设计书 §4.24 面卡 + §17 对账表、company 设计书 §4.20 三处（含坑 ⑤ 属性引号随面漂移与 MOTILAL
  8 渲染行=7 真卡两处勘误）+ §12 对账表 ✅④ `sdk/python/MAPPING.md` 三张面卡（上游原参 verbatim）+ 版本行 0.3.35 ✅⑤
  `sdk/python/README.md`（138 面 + 命令索引三条 + 版本梯 0.3.35；同批修两处陈旧计数——healthcare 节 24→31、legal 节 19→25）+
  `README.en.md`（138 命令 / 95 源 / 20 辖域 + 印度 3 + legal 25/company 31 域表行 + 「经纪商被除名了吗」问答行）✅⑥
  `docs/domains/command-naming.md` §9 表行 134-136（头尾计数 138 面；in_sebi/in_sebi_intm 同机关跨域双 provider 的 wb/wb_proc
  先例）✅⑦ `docs/domains/rate-limits.md` v1.23（95 源 / 138 面 + in_sebi + in_sebi_intm 两行 + legal/company 面分组重计）✅⑧
  `sdk/python/tests/company.md`（31 面逐面锚 + in_sebi_intm 限流行——同主机共享桶）+ `tests/legal.md`（25 面逐面锚 + in_sebi
  限流行——无门控诚实 UA 全通）+ 本批离线钉 test_flat_legal_in_sebi.py 20 tests / test_flat_company_in_sebi.py 19 tests ✅⑨
  `site/docs-app/gen/_params.mjs`（8 旗标策展：brokers 零参 / intermediaries 3 / orders 5 + 三条 ONE_LINERS）+
  `gen/company.mjs`（两张 FACES 卡真机输出 verbatim + FACE_ORDER 入位）+ `gen/legal.mjs`（一张 FACES 卡 + FACE_ORDER 入位 +
  CAPTURED 延至 11-04）+ openapi v0.3.35（pyproject + `__init__.__version__` 同步双升）✅⑩ 新域？否——legal/company
  已登记（域漏登闸门照扫）。**批级流程**：pytest 938 passed / 25 skipped / 296 subtests / 0 failed（+39=本批两档离线钉；同批收口
  test_face_order_jurisdiction 两处 census 债 135→138）；`npm run gen` 参数策展闸门 154 面 626 域特有旗标 缺策展 0 陈旧 0（company
  104 / legal 139）；`node site/build.mjs` + `node site/check.mjs` 全过（1 警告=发版窗 SDK_TAG 差自释）；L4 活体每面一发 2026-11-04
  tmp/probe-legal-0335/l4/（orders Adani=17 令 p1/1；intermediaries MOTILAL=7 卡——线上证实 8 渲染行=7 真卡勘误；brokers=445
  卡普查 Defaulter 80/双料 150/Expelled 215——线上证实引号修复后的普查值）。

- 2026-11-04 (entry 67): **0.3.34 company KZ GBD_UL master-register single face (+1 face born flat, 134→135;
  company 28→29, one new provider kz_gbd_ul — keyless, polite 0.5/2, the upstream publishes no rate window;
  **the company master register's 19th jurisdiction and the first Central-Asian jurisdiction (Kazakhstan
  KZ)**; probe corpus tmp/probe-company-0334/ 2026-11-04, four probe rounds t1-t27)** — `kz_gbd_ul_companies`
  (the ГБД ЮЛ legal-entities master register over GET
  data.egov.kz/datasets/getdata?index=gbd_ul&version=v1&page&count[&text] — the whole ~1,000,989-subject
  register paged at 20 rows, the 12-digit BIN hard key, the bilingual column pairs verbatim (nameru/namekz,
  okedru/okedkz, statusru/statuskz, addressru/addresskz); **the portal-session cookie gate IS the channel** —
  a cookieless getdata, cookies alone, or the XHR header pair alone ALL answer the HTTP 404 stub (t1-t13); the
  working channel bootstraps via GET /datasets/view?index=gbd_ul (minting
  OPENDATA_PORTAL_FLASH/OPENDATA_PORTAL_SESSION/cookiesession1) then calls getdata with Cookie +
  X-Requested-With + Accept + Referer (t12/t21) — **same-day overturn of the research recipe 册 209's「免
  cookie」claim**; the ungm session-bootstrap pattern rides again: the pairing is cached 15 min under
  cache.get("kz_gbd_ul","portal_session"), and a 404 on search means the pairing expired → re-minted exactly
  once, a still-404 raises; **count is hard-clamped to 20 upstream** (count=100 answers 20 rows with
  totalPages recomputed — walled locally 1-20 with the clamp evidence); **column/order sort params are
  silently ignored** (byte-identical rows to the unsorted baseline — not shipped, a param that does nothing is
  a fake param); **a page past the last silently SNAPS to the last page** (page=200199 at count=5 answered
  currentPage=200198 with the final 4 rows — no empty-page signal exists, so has_more reads the ECHOED
  currentPage, never the requested page); **datereg is tri-modal within one page** (bare dates / +06:00
  pre-2024-03 Almaty / +05:00 unified KZ after — kept verbatim, never normalized); missing values arrive as ""
  never null → mapped to None; **the pre-BIN era** (page 1's 1995-1999 registrants) carries bin="" → null —
  the register's own statement, not a gap; duplicate rows with the same bin exist (ВЕЛЛЕТ bin 151240002243 =
  two rows, one per datereg shape and OKED/address variant); version=v1 is mandatory (missing = Play 500
  "null"); text is a server-side name filter and totalCount reflects it (ВЕЛЛЕТ → 2 of ~1M); totalCount drifts
  live (1,000,786→1,000,989 within a day, measured) — the register is a live mirror, never pin assertions to
  the total; TTL 12h). Jurisdiction KZ; v1.22 (+1 provider row, 93 sources / 135 faces); per-face offline pins
  test_flat_company_kz_gbd_ul.py, 22 tests (the two-step channel with the header set + version always v1 /
  pairing reuse 1 boot per 2 gets / the 404 re-bootstrap exactly once ["boot","get","boot","get"], still-404
  raises / the no-cookie bootstrap raises upstream_unavailable "portal session" / the count 1-20 wall with
  "hard clamp" evidence / the page 1-based wall / the past-last snap with has_more off the echoed page / the
  tri-modal datereg verbatim + duplicate bins / the pre-BIN null shape / the filtered ВЕЛЛЕТ totals / the
  envelope reason with comma-grouped "1,000,989 entities" / the domain gate / the CLI registration FLAT +
  COUNTRY "KZ"); live acceptance one shot 2026-11-04: `--text "ВЕЛЛЕТ" --count 5` = 2 entities both bin
  151240002243 (the Ekibastuz row datereg 2015-12-03 + the Karaganda row datereg 2015-12-03+06:00 — the
  duplicate-bin and tri-modal traps visible in one answer, observed 2026-11-04T03:29:46.502Z); the company
  design book §4.19 + §12 / MAPPING / README / capabilities / _params / company.mjs all carry the batch. —
  **十处登记（face-acceptance v1.0 维度 5）**：① `service/shared/gateway/capabilities.mjs` 一行（company 29）✅② 本册 §9.6 一行 + lineage 135 面 + 本条 ✅③ `docs/domains/company-thirdparty-api-design.md` §4.19 面卡（中亚破零，含 fenced 可跑命令）+ §12
  对账表 ✅④ `sdk/python/MAPPING.md` 一张面卡（上游原参 verbatim）+ 版本行 ✅⑤ `sdk/python/README.md`（135 面 + 命令索引一条 + 版本梯
  0.3.34）+ `README.en.md`（135 命令 / 93 源 / 19 辖域 + company 29 行 + 国别注册册行——同批修正文「18 jurisdictions」陈旧计数）✅⑥
  `docs/domains/command-naming.md` §9 表行 133（头尾计数 135 面；kz_gbd_ul 前缀=国码+上游自己的数据集代号 gbd_ul
  原样不展开成长名，companies=主体语义段）✅⑦ `docs/domains/rate-limits.md` v1.22（93 源 / 135 面 + kz_gbd_ul 行 B 级 + company 面分组
  20→21 + §3 总表头重计 92→93）✅⑧ `sdk/python/tests/company.md`（29 面逐面锚 + kz_gbd_ul 限流行——每配对省一发 + 五钉陷阱条：会话门/硬钳
  20/吸回末页/datereg 三态/缺值 ""→null 与前史 bin）✅⑨ `site/docs-app/gen/_params.mjs`（3 旗标策展 + 一条 ONE_LINERS）+
  `site/docs-app/gen/company.mjs`（一张 FACES 卡真机输出 verbatim + FACE_ORDER 入位 + CAPTURED_RANGE 延至 11-04）✅⑩
  新域？否——company 已登记（域漏登闸门照扫）。**批级流程**：pytest 899 passed / 25 skipped / 290 subtests / 0 failed（本批离线钉
  test_flat_company_kz_gbd_ul.py 单档 22 tests 全绿，收口时 docs 四闸门由本批登记补平归零）；`npm run gen` 参数策展闸门 151 面 618 旗标 缺策展 0
  陈旧 0（company 101 旗标 / 29 面）；`node site/build.mjs` + `node site/check.mjs` 全过（1 警告=发版窗 SDK_TAG 差自释）；L4
  活体一发（2026-11-04 tmp/probe-company-0334/l4/vellet.json）。

- 2026-11-04 (entry 66): **0.3.33 company offshore Channel-Islands regulated-registers trio (+3 faces born
  flat, 131→134; company 25→28, two new providers gg_gfsc/je_jfsc — keyless, polite 0.5/2 each, neither
  upstream publishes a rate window; **the company master register's 17th and 18th jurisdictions and the first
  offshore financial-centre jurisdictions (Crown Dependencies — Guernsey GG / Jersey JE, both official ISO
  3166-1 alpha-2 codes)**; probe corpus tmp/probe-company-0333/ 2026-11-04)** — `gg_gfsc_regulated_entities`
  (the Guernsey GFSC regulated-entities register, the one-shot full-feed local scan — the afdb debarment
  posture: GET www.gfsc.gg/gfsc-company/feed/regulated ships the whole register as one 2.4MB JSON (the site
  search's own backing store), 3,795 rows fetched once, TTL-cached 24h, then scanned locally; **the display
  fields arrive HTML-embedded** (name/GFSC_x0020_Ref/Licences/View each an `<a href="…">text</a>` wrapper,
  name even carrying a leading tab) — stripped locally with the href rescued as the register's own detail path
  (/commission/regulated-entities/<ref> → the evidence url https://www.gfsc.gg<detail_path>); **one row per
  licence group, not per entity** — the same entity appears on 2+ rows when its groups sit in different states
  (26 such refs; 1818 Venture Capital ref 2293247 carries a revoked Primary Licensee row surrendered=true
  beside an active Investment Licensee row surrendered=false — both Status=Active), so the envelope counts
  total_matched rows AND entities_matched distinct refs side by side with a dup_note when they diverge;
  **licence labels embed commas** ("Secondary Licensee, Pension Provider" is ONE combined group of 43 rows,
  not two licences — the filter is contains, never split); surrendered is a "0"/"1" **string** on the wire →
  bool; Status is null on 1,571 rows (the register states nothing — carried as null, never invented) beside
  Active 1,579 / Inactive 645; **refs are not uniformly 7-digit** (legacy 5-6-digit refs 16020/80277/134767 —
  the ref filter matches exactly with no length assumption); GreenFund/Natural_Capital_Fund "Yes" → bool; row
  = {id, ref, name, licence, status, surrendered, green_fund, natural_capital_fund, detail_path}; filters
  --name contains / --licence contains / --status active|inactive / --surrendered tri-state / --ref exact /
  --limit 1-100 local slice) · `gg_gfsc_registered_businesses` (the same GFSC feed family, the
  prescribed-businesses register /gfsc-company/feed/registeredbusiness — 133 rows, the same HTML-embedded
  shape minus the licence-group fields; Accountant 74 / Estate Agent 22 / Money Service Providers 20 / Legal
  Professional 17; 23 refs dual-listed on the regulated feed = the same firm holding both a licence and a
  prescribed-business registration, the cross-register edge; row = {id, ref, name, category, detail_path}) ·
  `je_jfsc_regulated_entities` (the Jersey JFSC public register — a POST site-search over
  www.jerseyfsc.org/umbraco/api/RegulatedEntitiesSearch/GetResults, body
  {"Keyword","PageSize","PageNumber","Refiners":[]} with the Refiners array always empty verbatim; **NoResults
  is a RESULT COUNT, not a zero flag** — Keyword "Barclays" answers NoResults=1 WITH the one row (the total
  lives in a key that reads like an error state; a zero-hit keyword answers NoResults=0 with empty Results —
  both states pinned); rows are site-search rows (Title/Url/Rank) with the official licence text verbatim in
  Properties[0].LawSection parsed into law/code/ref triplets (raw law_section_text kept alongside — Barclays =
  five sections Banking DC0076 / Fund Services Business FSB2190 / General Insurance Mediation GIMB0207 /
  Investment Business IB0209 / Money Service Business MSB0107) and entity_id = the numeric tail of the
  register Url; **Refiners are not exposed** — the facet option values are space-joined lowercase keys, a
  lossy spelling that would break on any reword (the rasff precedent); keyword is required locally (the
  empty-keyword POST enumerates the whole register — unpinned, harvest-side) and PageSize walled 1-100 as our
  politeness cap; closed-form paging total/pages/page/has_more; row = {entity_id, name, type, url,
  law_section_text, law_sections[], rank}). Licence gates: the GFSC /copyright page sets no reuse restriction,
  the JFSC privacy policy acknowledges third-party access to the public register (gate 6 both). Jurisdictions
  GG×2 + JE; TTL 24h×3; per-face offline pins test_flat_company_gg_je.py, 19 tests (HTML-embedded field
  stripping with the href rescue / the dual-count envelope with dup_note on the 1818 revoked-group pair / the
  comma-bearing licence label kept whole / surrendered string→bool / Status null passthrough / the non-7-digit
  ref filter / the rb cross-register shape / NoResults-both-states / the LawSection triplet parse with raw
  kept / keyword-required + PageSize wall / CLI registration); live acceptance one shot per face 2026-11-04:
  --licence insurer = 426 matched / 426 distinct entities of 3,795 scanned, top 2771296 1Edge Insurance PCC
  Limited (Insurer, status null, surrendered false, observed 2026-11-04T02:32:17.187Z), --category accountant
  = 74 of 133 scanned, top 3083959 492 Accounting and Tax Limited (02:32:42.903Z), --keyword Barclays = 1 hit,
  entity 7262 Barclays Bank plc, Jersey Branch with the five law sections (Rank 0.957777, 02:32:58.422Z); the
  company design book §4.18 + §12 / MAPPING / README / capabilities / _params / company.mjs all carry the
  batch. — **十处登记（face-acceptance v1.0 维度 5）**：① `service/shared/gateway/capabilities.mjs` 三行（company 28）✅② 本册
  §9.6 三行 + lineage 134 面 ✅③ `docs/domains/company-thirdparty-api-design.md` §4.18 面卡（GFSC 一源双面 + JFSC 一面，含
  fenced 可跑命令）+ §12 对账表两上游 ✅④ `sdk/python/MAPPING.md` 三张面卡（上游原参 verbatim）+ 版本行 ✅⑤ `sdk/python/README.md`（134 面 + 命令索引三条 + 版本梯 0.3.33）+ `README.en.md`（134 命令 / 92 源 / 18 辖域 + company 28 行 + 门面表；同批修承继陈旧计数——徽章 131→134、辖域
  15→18、辖区清单缺 Czechia 第 2 面）✅⑥ `docs/domains/command-naming.md` §9 表行 130-132（头尾计数 134 面；gg_/je_ 前缀=ISO 3166-1
  官方 Crown Dependency 码；GG 双面分别取上游 feed 名、JFSC 取上游 RegulatedEntities 词而 umbraco/api 技术段不进名）✅⑦
  `docs/domains/rate-limits.md` v1.21（92 源 / 134 面 + gg_gfsc/je_jfsc 两行 B 级 + company 面分组 18→20 + §3 总表头重计
  91→92）✅⑧ `sdk/python/tests/company.md`（28 面逐面锚 + gg_gfsc/je_jfsc 限流行 + GG 双计数与逗号标签、JE NoResults 语义反转两陷阱条）✅⑨
  `site/docs-app/gen/_params.mjs`（13 旗标策展，--surrendered/--no-surrendered 合并键 + 三条 ONE_LINERS）+
  `site/docs-app/gen/company.mjs`（三张 FACES 卡真行取样 + FACE_ORDER 两处入位）✅⑩ 新域？否——company
  已登记（域漏登闸门照扫）。**批级流程**：pytest 884 passed / 25 skipped / 288 subtests / 0 failed（+19=本批离线钉）；`npm run gen`
  参数策展闸门 150 面 615 旗标 缺策展 0 陈旧 0（company 98 旗标 / 28 面）；`node site/build.mjs` + `node site/check.mjs` 全过（1
  警告=发版窗 SDK_TAG 差自释）；L4 活体每面一发（2026-11-04 tmp/probe-company-0333/l4/）。

- 2026-11-03 (entry 65): **0.3.32 company CZ ARES economic-entities register pair (+2 faces born flat,
  129→131; company 23→25, one new provider cz_ares — keyless, polite 0.5/2, the upstream publishes no rate
  window; **the company master register's 16th country and the first Central-European jurisdiction**; probe
  corpus tmp/probe-company-0332/ 2026-11-03, six spaced shots)** — `cz_ares_ekonomicke_subjekty` (the single
  record by IČO over GET https://ares.gov.cz/ekonomicke-subjekty-v-be/rest/ekonomicke-subjekty/{ico} — **the
  path parameter is validated against the upstream's own regex [0-9]{8}**: a malformed IČO is refused locally
  with the upstream's regex quoted (upstream it would answer HTTP 400 with the teaching body
  {"kod":"CHYBA_VSTUPU","subKod":"VSTUP_NEVALIDNI_FORMAT_ICO"}), and the ARES surrogate id "ARES_00358750" —
  which the search face's RZP-primary rows carry in icoId — is **NOT an IČO** and is refused by the same
  validator (measured 400 live); an unknown but well-formed IČO answers HTTP 404
  {"kod":"NENALEZENO","subKod":"VYSTUP_SUBJEKT_NENALEZEN"} carried as upstream_not_found — a clean round trip,
  not an error; the record surfaces the structured address with the full administrative code ladder
  (**kodAdresnihoMista = the RUIÁN address-point code**, the address-graph join key, harder than the
  textovaAdresa text), the legal form in two slots (pravniForma / pravniFormaRos — never merged), the VAT key
  dic = CZ<ico>, the founding and last-update dates, the CZ-NACE 2008 list (czNace2008) beside the coarser
  czNace list, the **16-register status matrix** seznamRegistraci
  (ROS/VR/RES/RZP/NRPZS/RPSH/RCNS/SZR/DPH/SKDPH/SD/IR/CEU/RS/RED/MONITOR — each register's own state:
  AKTIVNI/HISTORICKY/NEEXISTUJICI/ZANIKLY, so one register being ZANIKLY is not a dissolved company and the
  matrix is never collapsed into a single status), and dalsiUdaje projected into sources[] — the same
  subject's variant in each register, the court source carrying its file number spisovaZnacka; TTL 7d, the
  register's own datumAktualizace moving slowly) · `cz_ares_ekonomicke_subjekty_vyhledat` (the name search
  over POST .../ekonomicke-subjekty/vyhledat — **the search endpoint is POST-only**, GET answers 400; the JSON
  body carries the upstream's own camelCase keys {"obchodniJmeno","pocet","start"}; **the upstream folds the
  record names to ASCII but not the query** — "ČEZ" verbatim answers the 30 "EZ …" names (the leading
  character dropped) while the ASCII "cez" answers the 46 names containing ČEZ (both measured live), so the
  face folds the query itself (NFKD + diacritic strip) and echoes both the original and the folded form; a
  query that folds to an empty ASCII string is refused locally — the upstream index is ASCII-folded so a
  non-Latin name cannot be searched; pocetCelkem is the real total, not the page size; pocet walled to 1-100
  as our politeness cap (the upstream publishes no maximum) and start floored at 0; **the rows do not share
  one join key** — `ico` is present only on the rows whose primary source carries the trade-register
  identifier, an RZP-primary row carries just the ARES surrogate icoId ("ARES_00358750") which the
  single-record face's validator refuses, and icoId equals the IČO only for the ROS-family rows, so ico is
  null for the others and the reason states how many rows of the page are joinable; the rows are heterogeneous
  on the wire (three distinct key sets in a 10-row page) so nothing is assumed present; TTL 12h, new entities
  landing in the index). Jurisdiction CZ×2; v1.20 (+1 provider row, 91 sources / 131 faces); per-face offline
  pins test_flat_company_cz_ares.py, 14 tests (the IČO wall quoting the upstream's own regex incl. the
  surrogate refusal and padding-trimmed-not-refused / the POST body carrying the camelCase key + the fold with
  both forms echoed / pocetCelkem as the real total vs the page count / the heterogeneous row keys with the
  RZP-primary ico=null and icoId=ARES_… / the 16-register matrix / the court file number in sources[]); live
  acceptance one shot per face 2026-11-03: 45274649 = ČEZ, a. s. (6/16 registers active, address point
  25583697, 29 NACE-2008 codes, sources res/ros/rzp/vr with the court file number B 1581/MSPH on the vr
  variant), "ČEZ" = 46 matches with the fold echoed (obchodniJmeno=CEZ on the wire, query_name_original=ČEZ in
  the envelope); the company design book §4.17 + §12 reconciliation table / MAPPING / README / capabilities /
  _params / company.mjs all carry the batch. — **十处登记（face-acceptance v1.0 维度 5）**：①
  `service/shared/gateway/capabilities.mjs` 两行（company 25）✅② 本册 §9.6 两行 + lineage 131 面 ✅③
  `docs/domains/company-thirdparty-api-design.md` §4.17 两张面卡（含 fenced 可跑命令）+ §12 对账表（16 行负空间）✅④
  `sdk/python/MAPPING.md` 两张面卡（上游原参 verbatim）+ 版本行 ✅⑤ `sdk/python/README.md`（131 面 + 命令索引两条）+ `README.en.md`（131
  命令 / 91 源 / 16 辖域 + company 25 行 + 门面表两处）✅⑥ `docs/domains/command-naming.md` §9 表行 128-129（头尾计数 131
  面；cz_ares 前缀=国码+机关缩写、资源段取上游官方复数名原样、检索面加上游自己的操作词 vyhledat 分立）✅⑦ `docs/domains/rate-limits.md` v1.20（91 源 /
  131 面 + cz_ares 行 B 级 + company 面分组 18→19）✅⑧ `sdk/python/tests/company.md`（25 面逐面锚 + cz_ares 限流行 + 四陷阱）+
  `tests/README.md` 八册计数 ✅⑨ `site/docs-app/gen/_params.mjs`（4 旗标策展 + 两条 ONE_LINERS）+
  `site/docs-app/gen/company.mjs`（两张 FACES 卡 + FACE_ORDER 入位）✅⑩ 新域？否——company 已登记（域漏登闸门照扫）。**批级流程**：pytest 865
  passed / 25 skipped / 282 subtests / 0 failed（+14=本批离线钉）；`npm run gen` 参数策展闸门 147 面 602 旗标 缺策展 0 陈旧 0；`node site/build.mjs` + `node site/check.mjs` 全过（1 警告=发版窗 SDK_TAG 差自释）；L4 活体每面一发（2026-11-03 tmp/probe-company-0332/l4/）。

- 2026-11-03 (entry 64): **0.3.31 legal CFPB consumer-complaint pair (+2 faces born flat, 127→129; legal
  22→24, one new provider cfpb — keyless, polite 0.5/2, the upstream publishes no rate window; probe corpus
  tmp/probe-0331/ 2026-11-03)** — `cfpb_complaints` (the US CFPB Consumer Complaint Database search over
  consumerfinance.gov/data-research/consumer-complaints/search/api/v1/— keyless, CC0, 18,879,284 complaints
  re-indexed daily; the OpenSearch envelope parsed into total/relation/count/rows + the _meta block (license
  CC0, last_updated, last_indexed, total_record_count, is_data_stale, has_data_issue, break_points) with the
  15 official complaint fields as the row whitelist; **four upstream traps pinned live**: ① `company=` is
  EXACT and case-sensitive — `company=TRANSUNION` = 0 hits, the corpus' own spelling "TRANSUNION INTERMEDIATE
  HOLDINGS, INC." = 2,591,659 — so the typeahead is the resolution channel and a brand name is NOT the corpus
  key; ② `term=` is a DEAD parameter (accepted and silently ignored: `field=company&term=Discover` answers the
  whole corpus, 18,879,284 hits, every score 1.0) — the live name is `search_term`; ③ `no_aggs=false` (the
  upstream default) costs ~380KB and ~20s per call — the face takes the lean path (`no_aggs=true`) and
  `--aggregations` opts in explicitly; ④ the aggregation block's per-field doc_count is NOT reliably
  filter-scoped (a 0-hit filter collapsed product/state to 0 while company still reported the whole corpus; a
  2,591,659-hit filter left state at 18,879,284) — it is a corpus-wide VALUE CENSUS, not a facet count, and
  the face says so in its reason; closed sets measured corpus-wide from the aggregation census of 2026-11-03
  (the bucket counts sum to the whole corpus, so the value domain is complete): timely {Yes,No} /
  submitted_via {Web,Referral,Phone,Postal mail,Fax,Email} / company_response 8 values / state 63 codes —
  `issue` (179 values), `company_public_response` (10 buckets, ~55% coverage), `tags` and `zip_code` are
  deliberately NOT walled; `--field` without `--search-term` is refused as the silent no-op it is (it would
  answer the whole corpus); the array filters explode into repeated keys upstream (explode:true) and a string
  value is NEVER comma-split (the corpus' company names carry commas); upstream param names verbatim on the
  wire
  (search_term/field/company/product/issue/state/zip_code/submitted_via/timely/company_response/company_public_response/tags/date_received_min/max/company_received_min/max/frm/size/sort/search_after/no_aggs);
  `search_after` = "<score>_<id>" built from `_meta.break_points`; walls: size 1-100 (the upstream hard max),
  frm 0-100000, dates YYYY-MM-DD, the four closed sets; TTL 6h (the corpus is re-indexed daily) ·
  `cfpb_suggest_company` (the company typeahead over …/search/api/v1/_suggest_company/ — the wire param is
  `text` (the spec's `suggest_text` gets a 400 {"text": ["This field is required."]}), the live wire is a BARE
  JSON array of company strings (the spec models a SuggestResult object — both shapes parsed); it resolves a
  name to the corpus' own spelling, the key the complaints face's exact company filter needs; TTL 24h).
  Jurisdiction US×2; v1.19; per-face offline pins test_flat_legal_cfpb.py, 23 tests; live acceptance one shot
  per face 2026-11-03: search_term=Discover+field=company = 44,503 matches / 3 rows (DISCOVER BANK —
  Mortgage/NV · Debt collection/CA · Credit card/VA), the typeahead = 3 spellings (DISCOVER BANK / Account
  Discovery Systems, LLC / Discovery Auto Sales LLC); **this overturns the design book §5 "CFPB 投诉 API — 排除
  wrap（API 域 egress 封锁族）" ruling** — the CCDB search API is keyless and ungated from this egress (the ban was
  about the API *domain* house, not this host); the legal domain doc §4.23 + §17 / MAPPING / README /
  capabilities / _params / legal.mjs all carry the batch. — **十处登记（face-acceptance v1.0 维度 5）**：①
  `service/shared/gateway/capabilities.mjs` 两行 ✅② 本册 §9.6 两行 + lineage 129 面 ✅③
  `docs/domains/legal-thirdparty-api-design.md` §4.23 面卡 + §5 翻案 + §8 限流行 + §16 真机用例 + §17 对账表 ✅④
  `sdk/python/MAPPING.md` 两张面卡（上游原参 verbatim）+ 版本行 ✅⑤ `sdk/python/README.md`（129 面 + 命令索引两条）+ `README.en.md`（129
  命令/90 源/15 辖域 + 门面表 legal 24）✅⑥ `docs/domains/command-naming.md` §9 表行 126-127（129 面）✅⑦
  `docs/domains/rate-limits.md` v1.19（90 源/129 面 + cfpb 行 + legal 面分组 18→19）✅⑧ `sdk/python/tests/legal.md`（24
  面逐面锚 + cfpb 限流行 + 四陷阱）+ `tests/README.md` 八册计数 ✅⑨ `site/docs-app/gen/_params.mjs`（legal 23 旗标策展 + 两条
  ONE_LINERS）+ `site/docs-app/gen/legal.mjs`（两张 FACES 卡 + FACE_ORDER 入位）✅⑩ 新域？否——legal
  已登记（域漏登闸门照扫）。**批级流程**：pytest 851 passed / 25 skipped / 278 subtests / 0 failed；`npm run gen` 参数策展闸门 145 面
  598 旗标 缺策展 0 陈旧 0；`node site/build.mjs` + `node site/check.mjs` 全过（1 警告=发版窗 SDK_TAG 差自释）；L4
  活体每面一发（2026-11-03 tmp/probe-0331/l4/）。

- 2026-11-03 (entry 63): **0.3.30 company NZ Companies Office register pair (+2 faces born flat, 125→127;
  company 21→23, one new provider nzco — keyless, polite 0.5/2, the register is a UI surface with no published
  rate; probe corpora tmp/probe-nzco/ (research) + tmp/probe-company-0330/ (implementation, 2026-11-03))** —
  `nzco_companies` (the register search GET
  app.companiesoffice.govt.nz/companies/app/ui/pages/companies/search in the accept:"text" channel — the
  canonical parameter set is REQUIRED: a bare ?q= answers the empty-match page, so
  mode=standard&type=entities&q&advancedPanel=true&entityTypes=ALL always travels (first page OMITS
  start/limit — omission is the upstream default of 15 rows, not 0/15 sent); rows are server-rendered blocks
  anchored by javascript:viewCompanyDetails('<number>') carrying the dual official keys (company number +
  16-digit NZBN), the register's own status words Registered/Removed verbatim (never translated to "Active"),
  a nested entityType span and an optional address div; has_next is derived from the pager's own start=
  offsets (no total echo is invented); entityTypes is closed to the filter form's own checkbox codes
  ALL/LTD/UNLTD/COOP/ASIC/NON_ASIC; --limit walls to the two live-observed page sizes {5, 15} — other sizes
  are unpinned upstream and not shipped; an unseen entityInfo shape keeps the official number and nulls the
  rest, never fabricating; zero-hit = an empty page, not an error) · `nzco_directors` (the directors tab GET
  .../companies/<number>/directors, 404 carried as upstream_not_found, --company-number digits-only with the
  worked example 104799 = Air New Zealand Limited inside the wall text; the page H1 carries "<name> (<number>)
  <status>" as a triple confirmation — a number mismatch raises upstream_error "refusing to attribute rows
  across companies"; current appointments only: each td.director block yields the whitespace-collapsed full
  legal name, the statutory-public residential address verbatim whatever the register shows (partially masked
  since the privacy-law change — carried, not reconstructed), and the appointment date in the register's own
  wording ("01 May 2025"); the ceased/former section renders in different markup and never enters the blocks;
  TTL search 12h / directors 24h; the honest agentdata UA passes with no gate — the occ.gov posture, ext-8
  extra_headers is the documented remedy if the site ever UA-gates). Research volume self-scored P1 7/7 — the
  company master register's 15th country, first South-Pacific jurisdiction; live acceptance one shot per face
  2026-11-03: "air new zealand" = 15 rows page 1 + more pages (116030 AIR NEW ZEALAND HOLIDAYS LIMITED NZBN
  9429032058956 Removed / 102153 Registered), 104799 = AIR NEW ZEALAND LIMITED (Registered) 8 current
  directors (Neal Anthony BARCLAY appointed 01 May 2025); jurisdictions NZ×2; v1.18; per-face offline pins
  test_flat_company_nzco.py, 13 tests; the company domain doc §4.1 + changelog / thirdparty design book §4.16
  / MAPPING / README / capabilities / _params / company.mjs all carry the batch.

- 2026-11-03 (entry 62): **0.3.29 economy BLS statistical-series face (+1 face born flat, 124→125; economy
  17→18, one new provider bls — keyless, polite 0.5/2; probe corpus tmp/probe-economy-0329/ 2026-11-03, four
  shots + the v2 signature doc cross-check)** — `bls_series` (POST api.bls.gov/publicAPI/v2/timeseries/data/
  with a JSON body {seriesid:[], startyear, endyear}, years as four-digit strings; the US federal
  statistical-series face symmetrical with fred_series — anchors CUUR0000SA0 = CPI-U, LNS14000000 =
  unemployment rate, CES0000000001 = nonfarm payrolls; documented keyless caps 25 series × 10-year window ×
  500 queries/day pinned live; the INVERTED CLAMP is walled locally — a >10-year window is not rejected
  upstream, endyear is silently reduced to startyear+9 keeping the EARLIEST ten years (2010..2026 answered
  2010..2019, one message line), so the face refuses with evidence before the wire; years travel together
  (half windows unpinned upstream, not shipped); omitting both years = the latest ~3 calendar years (33 obs
  per series, pinned); a bogus id is NOT an error (200/REQUEST_SUCCEEDED + a message line + empty data →
  series_without_data, upstream_not_found only when every id is invalid);
  catalog/calculations/annualaverage/aspects are key-gated options (catalog:true on the keyless tier answers
  "The catalog has been disabled for this request.") and are never sent; string values → float with "." =
  null; latest marker + compact footnotes (P=preliminary) ride along; upstream ships newest-first, the SDK
  sorts ascending (series, year, period); live acceptance one shot 2026-11-03 = 99 observations (3 series ×
  33); jurisdiction US; v1.17; offline pins test_flat_economy_bls.py, 15 tests; the BLS flat-file line
  (download.bls.gov/pub/, headerless CP437) stays out — batch-line territory, not a face)

- 2026-11-03 (entry 61): **0.3.28 legal OCC bank-enforcement face (+1 face born flat, 123→124; legal 21→22,
  one new provider occ — keyless, polite 0.5/2; probe corpus tmp/probe-legal-0328/ 2026-11-03)** —
  `us_occ_enforcements` (the OCC monthly bank-enforcement releases: by-year listing → title-filter
  "Enforcement Actions" → release body in two schemas both parsed (`form` echoes which) — sentence form 2024+
  (bank `<li>` rows with action_types/violations/cmp_amount scaled from the "million/billion"
  wording/dockets/order PDFs on action_docs, IAP prohibition rows through the ", for "/", based on " dual
  hinge, multi-entity variant exploded per bank with holder triple + abbreviated dockets verbatim) and table
  form ≤2020 (`<h2>` sections over No./Name-Bank-City/State/Date tables, who split at the last comma, ea_no
  anchoring action_docs); month selection title-first with date-column fallback across eras, missing month =
  upstream_not_found with the actual months; year floor 2005 (EASearch 1989+ out of scope, docket = official
  join key); no transport gate (bare urllib 200 pinned); live anchors: October 2026 = 4 sentence rows (Amex
  $350M + BoA $750M + 2 IAPs), February 2020 = 20 table orders). Jurisdiction US; v1.16 (+1 provider row);
  per-face offline pins test_flat_legal_0328.py (10 tests); the legal design book §4.22 + §8 + §15 / MAPPING /
  README / capabilities / _params / legal.mjs all carry the batch.

- 2026-11-03 (entry 60): **0.3.27 legal gazette/IE-defaulters pair (+2 faces born flat, 121→123; legal 19→21,
  two new providers gazette / ie_revenue — keyless; probe corpus tmp/probe-legal-0327/ 2026-11-03)** —
  `gb_gazette_notices` (The Gazette official-record search, the London/Edinburgh/Belfast official journal, OGL
  licence — the gazette recipe's insolvency chapter as an SDK face; **two dead upstream params pinned**:
  `noticecode=` is silently ignored (the real filter is `noticetypes`, +-joined) and `categorycode=` returns
  empty — event filtering is by notice code only; on the corporate-insolvency codes `title` = the company
  name, `f:name`+`f:familyName` = the placing party (the liquidator, or the edition when filed centrally;
  legacy 2002 migration rows carry title=category with placed_by="User Migration" — the company name lives in
  content), `geo:Point` = registered-office coordinates, `f:total` arrives as a STRING converted locally; the
  `--insolvency` preset expands the 13-code chapter 2404..2702 unioned with explicit noticetypes; a bare
  search is the 4,887,099-notice bulk wall walled locally with the evidence; page-size hard cap 100 with
  arbitrary values honored, sort closed set latest-date/oldest-date; live anchor text=acme+insolvency = 25
  notices / 5 rows, noticetypes=2432 total = 157,792) · `ie_revenue_defaulters` (the Irish Revenue statutory
  quarterly tax-defaulters publication — index→CSV two-step: the index.aspx links the current year only
  (quarters × parts × pdf/xlsx/xls/csv siblings, locally only the .csv matches; March part 1 ships .xls as a
  one-off), the quarter defaults to the latest on the index, year+month both-or-neither; **Accept 406 gate
  pinned live**: the transport's default application/json is refused on BOTH endpoints, the ext-8 "text/html,
  */*" override passes — the ca_sema content-negotiation family's fourth member; **the two parts are two
  different tables** (a live-acceptance overturn of the pre-implementation probe, which had captured only the
  part-2 shape): part 1 = penalties determined by a court (Issue Type / Fine Amount € / Sentence Imposed / No.
  of Charges — the header's € byte arrives as the U+FFFD replacement char, the file's own mojibake, collapsed
  in header normalization; fines carry trailing .00 dropped), part 2 = Revenue settlements
  (Tax/Interest/Penalties/Total/Unpaid), a `kind` field echoing which schema the rows follow; UTF-8 BOM +
  trailing-space headers normalized; amounts are quoted comma-thousands with surcharge annotations dropped to
  the leading number, empty Unpaid = settled None vs a plain 0 fact; individuals and companies share one list;
  the PII stance follows the co_sic precedent — a statutory court-settled publication, names and addresses
  carried verbatim; missing quarter = upstream_not_found listing what the index has; live anchor june 2026
  part 1 = 55 court rows (COLLINS, FIONNUALA fine €24,172; COSS, JOHN 0 fine + 6 MONTHS IMPRISONMENT), part 2
  = 20 settlement rows (3 ROCKECO LIMITED Total €1,266,198; ALLEN RECRUITMENT total €4,147,088 all unpaid)).
  Jurisdictions GB + IE; v1.15 (+2 provider rows); per-face offline pins test_flat_legal_0327.py (11 tests);
  the legal design book §4.20/§4.21 + §8 / MAPPING / README / capabilities / _params / legal.mjs all carry the
  batch.

- 2026-11-03 (entry 59): **0.3.26 economy two-overturn expansion batch (+2 faces born flat, 119→121; economy
  15→17, two new providers comext / oecd_sdmx — keyless, polite 0.5/2; probe corpus tmp/probe-economy-0326/
  2026-11-03)** — `comext_flows` (the Eurostat Comext annual HS2-4-6 bilateral trade mirror since 2002 on the
  **dedicated comext dissemination root**
  `ec.europa.eu/eurostat/api/comext/dissemination/statistics/1.0/data/ds-059341` — the plain Eurostat root
  404s the ds- datasets ("not available for dissemination"), the URL must insert the `comext/` segment;
  JSON-stat 2.0, the same grid contract as eurostat, decoder imported from the sibling; **this overturns 册
  84's "doc-only" ruling which predated the economy domain** — the same overturn pattern as 册 91 in 0.3.25;
  **the filterless call is HTTP 413 "Full extraction forbidden"** (31.3 billion cells, a 5M-cell single-query
  cap) → at least one filter is walled locally with the evidence; multi-value = repeated parameters, the same
  "+"/comma trap family as eurostat; flow = 1 imports / 2 exports; reporter aggregates EU/EU27_2020/EA/EA21
  sit alongside country codes; live anchor DE×CN×HS85×2024 imports = 29,698,131,086 EUR, the EU27_2020
  aggregate cell = 161,062,221,373 EUR) · `oecd_sdmx_series` (the OECD SDMX public REST
  `sdmx.oecd.org/public/rest` — **this overturns the design book §5 "OECD needs a key" misdiagnosis**: the
  whole service is keyless, the observed wall was request form — ① the flow reference must be the catalog
  spelling `agency,DSD@DF[,version]` (e.g. OECD.ECO.MAD,DSD_EO@DF_EO,1.5; the bare DF id answers 404 "Could
  not find Dataflow and/or DSD related with this data request" — a not-found semantic, not a gate); ② the key
  must carry EXACTLY one dot-separated segment per DSD dimension (DSD_EO is REF_AREA.MEASURE.FREQ = 3; a short
  key is a 403 "Not enough key values in query, expecting 12 got 6" on the bigger DSDs; an empty segment is
  the wildcard) — so the face **walks the structure first**
  (/datastructure/{agency}/{DSD}/{version}?references=none via the SDMX-JSON Accept, cached 7 days) and
  validates the segment count locally with the dimension order spelled out in the usage_error, converting both
  walls before any data call; the data rides the SDMX generic-CSV channel shared with imf_sdmx/bis (Accept
  `application/vnd.sdmx.data+csv;version=1.0.0`; the columns between DATAFLOW and TIME_PERIOD are the
  dimensions, attributes ride along); live anchors EO 119 `DEU..` 2024-2027 = 238,358 B CSV (MEASURE FBGSQ in
  PT_B1GQ) and DSD_NAAG@DF_NAAG_I `A.DEU...` = 28 rows with B1GQ_R_POP DEU 2025 = 61,900.5 USD_PPP_PS).
  Jurisdictions EU + GLOBAL; v1.14 (+2 provider rows); **the batch starts the per-face offline-test debt
  paydown** — the 0.3.23/24 economy fifteen shipped with structural gates only, this batch adds
  test_flat_economy_comext_oecd.py (8 tests: 413 filter wall · repeated-params wire mirror · comma→repeated
  normalization · flow-form walls · segment-count validated structure-first with the data call never formed ·
  the two-call URL shape with both Accept headers asserted · CSV row shaping · 404 carried as
  upstream_not_found); same-batch exclusion recorded: UN WPP (population.un.org/dataportalapi — the
  location/indicator catalogs answer keyless but the data endpoint returns 401 with zero bytes across every
  path shape and browser headers; keyless-only ruling → watch, the population denominator stays with
  wb_wdi_values SP.POP.TOTL); the economy domain doc / design-book cards + overturn index / MAPPING / README /
  capabilities / _params / flat-domains / economy.mjs all carry the batch.

- 2026-11-03 (entry 58): **0.3.25 security EUVD two-face batch (+2 faces born flat, 117→119; security 2→4, one
  new provider euvd — keyless, polite 0.5/2; probe corpus tmp/probe-euvd-0325/ 2026-11-03)** —
  `euvd_vulnerability` (ENISA EUVD point lookup by CVE or EUVD code — **the real API host
  euvdservices.enisa.europa.eu hides behind the SPA shell**: /api/v1/* on the public host euvd.enisa.europa.eu
  answers shell HTML, the base came out of main.61fcf30f.js; the record is richer than the NVD public face —
  CVSS vector+score+version, EPSS inline, exploitedSince, CVE+GHSA aliases newline-joined, structured
  vendor×product×version ranges, attached EU member-state CSAF advisories (source is an enum dict, e.g.
  csaf_certbund → advisory URLs point at the EUVD record page, not a per-source guess); **dates arrive in Java
  "MMM d, yyyy, h:mm:ss AM" format and are ISO-normalized locally with a fixed month table** — strptime %b is
  locale-bound, the GBK console broke on it; unknown id = HTTP 404 {"error":"EUVD not found"} carried as
  upstream_not_found) · `euvd_exploited` (the EU KEV rolling window — in-the-wild exploited vulnerabilities
  per ENISA/CSA network tracking, 4 rows at probe, grows continuously; --limit is a local slice, cisa-kev
  posture; **the 399,311-row euvd_id↔cve_id full mapping is a raw-side 12MB CSV dump
  (/api/dump/cve-euvd-mapping), deliberately NOT a face**). Jurisdictions EU×2; **the same batch corrects 册
  91's stale "registry 未立项不开面" ruling — security has been a standing domain since 0.2.2 (registry.json truth
  source), so EUVD is an existing-domain expansion, not a domain founding**; v1.13 (+1 provider row); the
  security domain doc / thirdparty-api-design cards / MAPPING / README / capabilities / _params all carry the
  batch.

- 2026-11-03 (entry 57): **0.3.23 face-acceptance standard round (0 new faces of its own — landing on top of
  0.3.24's 117-face roster; the user's 2026-11-03 ruling "every batch gets its own acceptance against a
  written standard, five dimensions" codified + applied to the already-merged 0.3.23 economy round as its
  first full acceptance; base = main 94a64be5)** — **A. the standard**: `docs/domains/face-acceptance.md` v1.0
  — five dimensions (① parameters ② upstream completeness as an explicit negative space ③ rate limits ④ tests
  ⑤ registration) × evidence artifacts × machine gates; the seven-place registration checklist upgraded to
  **ten places** (+command-naming §9 rows, +tests/<域>.md booklet anchor, +new-domain DOMAINS lists in the four
  gate files); per-batch execution, any red gate = batch incomplete, the acceptance record = this changelog
  entry + the MR description (no separate ledger — parallel-batch write conflicts). **B. four machine gates
  closing the blind spots the 0.3.23 round proved real**: (1) `replay_docs_examples.py` DOMAINS += economy —
  L4 had been blind to the whole domain (§8's ten commands were never replayed; the file also gains `--domain`
  for per-batch segment runs and stderr-JSON failure attribution — error envelopes go to stderr by CLI
  convention); (2) new `test_face_nail_coverage.py` — every flat face must appear word-boundary-anchored in ≥1
  tests/*.py (a face without an offline nail goes red; the ten economy faces had shipped with zero); (3)
  `test_rate_compliance.py` sweep widened to all eight domains + a new ledger-coverage gate (rate-limits.md
  provider rows ≡ introspected provider ids, 78=78 — "no row, no merge" goes from process to machine; the
  header row excluded via lookahead); (4) `test_face_docs_coverage.py` gains
  `test_every_face_has_card_command` (a card command per face = L4's pickup input), with the eight legacy
  company faces (0.3.3-0.3.14 cards written before the card-command convention) fixed forward in the same
  batch. **C. the economy round's first full acceptance**: `tests/test_flat_economy.py` — offline nails across
  ten provider families (45 from the round +14 fix-forward pins for the five 0.3.24 faces, 58 in the file)
  (the six mirror rules + the economy transport specials: ECB's Accept-header/csvdata bake, FRED's cosd/coed,
  Comtrade's ISO3→numeric two-call flow, xMart's directory→geo→values three-call flow); the
  **upstream-parameter reconciliation table** §9 in the economy design book — seven upstreams, every known
  upstream parameter → adopted/not + evidence tier (A=official doc page / B=first-hand probe /
  C=inferred-unprobed) + date, documented-but-dead parameters named (ILO `timeuntil`: accepted but silently
  ignored, caught by the row-count cross-check 612 vs 306; MAPPING.md's `timeuntil`→`timeto` typo fixed with
  it); the **WB rate adjudication** (the official helpdesk read end-to-end 2026-11-03: no per-window request
  figure exists anywhere — only structural caps, 60 indicators/call · 1,500 chars between slashes · 4,000-char
  URL · SDMX 15,000 points/call; the third-party "500 req/5min" approximation stays out of the ledger;
  rate-limits v1.12 row C→B — the rider renumbers v1.11→v1.12 because 0.3.24's own bump took v1.11 first, the
  house rule again); the registration debts closed — both rounds' — (command-naming §9 rows 101-110 for 0.3.23
  **plus rows 111-115 fix-forward for the five 0.3.24 faces main had left unregistered in §9**, tally 117;
  tests/economy.md booklet 10→15 faces; this L4 DOMAINS entry). **Merge-time fix-forward for the five 0.3.24
  faces** (the standard's first enforcement on an already-merged batch: the nail gate came up red for all five
  — zero offline pins anywhere on main — so pins were written in the same merge after reading the provider
  modules, per 「闸门红=批未完」). **A product bug the acceptance found and fixed**: the silent 0-clamp family —
  `int(x or N)` swallowed a legal 0 into the default (wb `per_page`, comtrade `maxRecords`, xmart `$top` — six
  spots across three providers) → `int(x) if x is not None else N`, pinned by the 0-side wall nails. **L4
  first contact caught a docs bug on its first run**: the economy card's summary-table command for
  `ecb_fx_rates` lacked the window argument the face itself requires — exactly the "document not
  copy-pasteable" failure the gate exists for; fixed in the card, then 10/10 PASS (one fresh live call per
  face — 9 fresh on the first segment run, ecb fresh on the rerun with the other 9 cache hits, zero network).
  Post-merge the economy segment replays **15 faces — 15/15 PASS, 14 cache hits** (0.3.24's own live one-shots
  were still inside TTL — the per-face one-shot discipline counts them) **+ one fresh** imf_sdmx call; the
  cache-priority rule meant zero redundant network across the merge. Acceptance: pytest 705 passed / 25
  skipped / 254 subtests (the standard round's own base ran 691 — was 644; +14 fix-forward pins post-merge);
  ledger 81 rows / 80 keys set-equal (the wb key sits on two rows, legal debarred_firms + economy,
  set-normalized); `npm run gen` green under check-params; site build + check 0 warnings; the ten-place
  checklist ticked item by item in the MR description.

- 2026-11-03 (entry 56): **0.3.24 economy expansion five-face batch (+5 faces born flat, 112→117; economy
  10→15, three new providers imf_sdmx / bis / unsd_sdg — all keyless, all polite 0.5/2; probe corpus
  tmp/probe-economy-0324/ 2026-11-03)** — `imf_sdmx_series` (the IMF SDMX 2.1 generic-CSV ride — **country AND
  indicator are both required in the series key**: a single-segment key is the every-country multi-megabyte
  wall, walled locally; a JSON Accept is silently answered as XML so the Accept is pinned to the SDMX 1.0.0
  CSV mime; the dimension columns are the ones between DATAFLOW and TIME_PERIOD and differ per dataflow; the
  old dataservices.imf.org host is dead — the live host is api.imf.org) · `bis_sdmx_series` (the BIS SDMX
  ride, same skeleton — **a key of ≥2 segments** for the same wall (WS_CBPOL `M.US` / WS_DSR `Q.US.N` / WS_XRU
  `M.CN.CNY.E`); a wrong key is not a block but a 404 carrying an SDMX code-100 error body (carried
  not-found); the DSD id is not the flow-id prefix (WS_XRU→BIS_XR) — the CSV columns carry the dimensions so
  no DSD call is needed) · `unsd_sdg_indicators` (the 251-indicator catalog with per-indicator series codes
  nested; --search is a local scan of the whole catalog) · `unsd_sdg_series` (the observations of ONE series —
  **the upstream `area` parameter is decorative** (byte-identical with and without it) so the geo filter is
  local; `timePeriod` is the one upstream filter that works; the series face is seriesCode-granularity only
  because the Indicator/Data cut is the 3.2M-row beast that is never called) · `wb_ids_indicators` (the World
  Bank IDS debt-statistics catalog riding the existing wb provider — the catalog pins source=6 (the 577 DT.*
  indicators) while the DT.* values are served by wb_wdi_values WITHOUT --source: with source=6 the value
  endpoint falls back to source 2 and answers a 175 indicator-was-not-found body). Jurisdictions GLOBAL×5;
  rate-limits v1.11 (+3 provider rows); the economy domain doc / MAPPING / README / capabilities / _params /
  cli-reference all carry the batch.

- 2026-11-02 (entry 55): **0.3.23 economy domain-founding ten-face batch (+10 faces born flat, 102→112, seven
  domains → **eight**; the eighth axis `sdk/python/agentdata/economy/` — the **country-level denominator
  layer**: the subject is the country, never the company, so these faces emit no company fact, occupy no
  rec_type and never enter the db main ledger; the raw/harvest layer keeps the reference-layer posture per the
  2026-10-13 ruling, and the SDK axis is a separate thing; the seven providers are all keyless public
  statistical services; probe corpus `sdk/tmp/probe-economy/` (upstream reconnaissance) + face-level
  acceptance captures `tmp/probe-economy/` 2026-11-02)** — ① `wb_wdi_values` (World Bank WDI:
  `/v2/country/{country}/indicator/{indicator}` — **one indicator code per call**, the upstream rejects
  several codes at once with a `120 Invalid value` message inside the body (not an HTTP error); several
  countries may be joined by `;`; a missing observation is null, never zero) ② `wb_wdi_indicators` (the
  indicator catalog — **`source=2` is WDI**, without it the catalog is every World Bank source at once (29,544
  rows); `--search` is a local scan over the returned page, not an upstream filter) ③ `wb_countries` (the
  296-entry reference — the income band is the buyer-screen dimension; aggregate regions sit in the same table
  as sovereign states) ④ `eurostat_table` (the JSON-stat grid decoded row-major into flat rows — **multi-value
  filters must repeat the parameter** (`+` is a 400, the comma form silently returns zero cells); a geo
  outside the table returns zero cells with no upstream error; a 500,000-cell local safety wall) ⑤
  `ecb_fx_rates` (the ECB euro reference rate on the live SDMX csvdata endpoint — **the historical eurofxref
  CSV is a stale 2010-02-14 snapshot** that much of the web still points at; the value means units of {CCY}
  per 1 EUR) ⑥ `fred_series` (one FRED series per call — **several ids answer a ZIP archive** (binary wall,
  0.3.22 ruling) so the SDK walls it locally; an unknown series id answers an HTML error page, caught by a
  header magic-number check) ⑦ `who_xmart_indicators` (the 1,561-row WHO directory, each row carrying
  IND_URI_API = the per-indicator entity set) ⑧ `who_xmart_values` (the observations — **the geography key is
  the M49 code, not ISO-3** (translated through the multilingual REF_GEO_WIDE table, which needs
  `TERM_LANG eq 'en'`), and **a multi-entity-set indicator is never auto-picked** — the candidate list goes to
  the caller) ⑨ `un_comtrade_trade` (the Comtrade preview mirror — **the reporter/partner must be the numeric
  area code** (ISO-3 is translated through a reference table whose historical and duplicate rows make a naive
  map wrong: USA is 842, not 840 or 841), and the preview answers at most 500 records) ⑩ `ilo_stat_indicator`
  (one ILOSTAT indicator for one country — **`format=json` is a query parameter, not a path suffix**, and
  **the local curl stack answers an empty 200 while the urllib channel returns 612 rows every time**: a
  client-stack issue, not an upstream one — the AU ABS node precedent). Jurisdictions GLOBAL×7 (wb×3 /
  ilo_stat / un_comtrade / who_xmart×2) + EU×2 (eurostat / ecb) + US×1 (fred); rate tiers 1/2 (wb, eurostat,
  fred) and 0.5/2 (ecb, who_xmart, un_comtrade, ilo_stat) — all polite, no published quota anywhere; TTLs 12h
  / 24h / 7d per family; registration in all seven places (capabilities.mjs / this §9.6 + lineage + changelog
  / the domain design book / README + README.en + MAPPING / the verify gate face set / rate-limits v1.10) plus
  the site partition `site/docs-app/gen/economy.mjs`; the domain also enters `docs/domains/registry.json` v2
  as the eighth closed domain code (`docs/domains/economy.md` = the human-readable source).

- 2026-11-02 (entry 54): **parameter-curation round (0 new faces — the 102-face roster unchanged; the 0.3.21
  legal debarment batch's curation debt closed + a machine gate so the next batch cannot repeat it)** — the
  user's question was "are the docs actually telling people how to pass each parameter, and are those
  parameters tested?"; the audit answer was: **6 of 7 domains at 100% curation, legal at 82% (16 flags)** —
  the 0.3.21 batch wrote the four faces but never wrote their `_params.mjs` entries, and the renderer's
  documented fallback ("a missing curated entry falls back to the argparse help string") meant the build
  stayed green while 16 flag descriptions shipped raw dev-voice into both the zh and en pages ("local payload
  wall", "upstream value domain", "politeness cap"). Fixed: `_params.mjs` + 16 entries for the four faces
  (afdb 4 / ca_sema 3 / idb 5 / wb 4), **English authored first, Chinese derived** — each says what the flag
  takes (shape, default, bound, upstream key name), not just what it is called. **Gate added** (`site/docs-app/gen/check-params.mjs`,
  wired as the first step of `npm run gen`): every domain-specific flag must have a non-empty zh **and** en
  curated entry (the 5 global transport flags stay documented once on the CLI reference page), stale entries —
  flags or faces the SDK no longer has — are also red; it exits 1 before any page is written, so a future
  batch's omission becomes a build failure rather than silent dev-voice. Current state: 116 rendered faces /
  456 domain-specific flags / 0 missing / 0 stale / 0 raw leaks. **Face-count drift closed** (three places
  still said 101 or 97 after 0.3.22 landed): `command-naming.md` §9 header + tally + the new row #100 for
  `euasl_datasets`, `api.md` §"flat main-face lineage" (101→102), `sdk/python/README.md` (97→102 ×2). **Nine
  offline pins added** for the flags that were implemented but never asserted (the systematic pattern: a
  paired bound was pinned on one side only — `filed_after`/`filed_before`, `ec_valid_date_from`/`ec_valid_date_to`,
  `updated_from`/`updated_to` — plus UNGM's `award_from`/`award_to`/`unspscs`, ctgov's `query.cond`/`filter.advanced`,
  Paris MoU's `ism_company_name`): company `gb_fts_release_packages --updated-to` (the to end gets 23:59:59Z,
  the from end 00:00:00Z — the asymmetry is the point), esg `paris_mou_inspections --ism-company-name`,
  healthcare `ctgov_studies --query.cond` + `--filter.advanced` and `rasff_notifications --ec-valid-date-to`,
  legal `courtlistener_opinions_search --filed-before`, procurement `ungm_contract_awards --award-from`/`--award-to`/`--unspscs`.
  Acceptance: pytest 644 passed / 25 skipped / 222 subtests (was 638 — six new test methods covering the nine
  flags); `npm run gen` green under the new gate; `node site/build.mjs` + `node site/check.mjs` green (0
  warnings); re-audit: 102 faces / 386 domain-specific flags / curation 386 / 0 missing / 0 stale / 0 zh-en
  gap / 0 raw leak / 0 flags without an offline test hit / 0 faces without an api.md live-shot record.

- 2026-11-02 (entry 53): **0.3.22 esg transport-compliance single-face batch (+1 face born flat, 101→102, esg
  11→12; the batch set was originally EUASL + Tokyo MoU APCIS — APCIS excluded on a byte-wall verdict, EUASL
  ships alone, the 0.3.4 fr_recherche_search single-face precedent)** — `euasl_datasets`: the EU Air Safety
  List's official download catalog (transport.ec.europa.eu/transport-themes/eu-air-safety-list_en, keyless,
  zero params; the pre-migration /aviation-policy path is dead 404): one call returns all 25 files — the
  machine-readable XLSX master (Annex A = ~188 third-country carriers under an operating ban; Annex B =
  restrictions/conditions, AIR KORYO / IRAN AIR) sorted first plus 24 official-language PDF renditions;
  `master` echoes the xlsx row for direct machine consumption; `download_path` is a site path (prepend the
  transport.ec.europa.eu host). Pits pinned: **the document UUIDs are publish-time content ids that rotate on
  every republication** — reconcile harvests against this listing, never guess filenames; the href tail
  carries the `?filename=…` query, so the parser splits the query off before the language split — otherwise
  the hr rendition's `_2` filename suffix poisons the split (language="2.pdf") and the en row swallows the
  query (language="en?filename=…"); language token = last path segment (ISO-639-1). **Binary-wall architecture
  ruling**: the SDK transport is JSON-only (lossy utf-8/replace decode + json.dumps/loads cache would corrupt
  the xlsx body irreversibly) — a Python-only bytes channel would break the Node alignment discipline, so the
  face is a coordinates/catalog face (the eutl_datasets/thetis_mrv_datasets posture: "this SDK does not proxy
  large-file downloads") and the roster itself travels the batch pipeline; the sheet's ~71 self-closing `<c/>`
  cells mean the batch parser must read cell references (r="A<n>"), not positions. **Same-batch exclusion:
  Tokyo MoU APCIS** (Asia-Pacific port-state-control inspections, the Paris MoU sister register) — three
  independent time budgets (90s/180s/590s, two different months) all stall at the same ~48.8KB byte wall
  (48,760-48,870B) with the connection held silently — a byte wall, not a slow stream and not a poisoned row;
  no paging; the live form's filter selects (authSel/flagSel) ship only placeholder options so filter codes
  are undiscoverable → any month with ≥40 rows would be silently truncated in an SDK face; the research note
  workplace-safety.md's "slow server, 10 minutes" attribution is corrected to a byte wall (registration
  pending on the main checkout). Jurisdiction: EU. Registrations: §9.6 +1 row, capabilities.mjs +1 (esg 12 /
  102 total), design doc §12 live case + §5 exclusion note, README 0.3.22 + command-index face, MAPPING
  version pair, rate-limits.md v1.9 (71 sources / 102 faces), tests/esg.md row, site gen `esg.mjs` FACES +
  FACE_ORDER + intro five-block, `_params.mjs` + one-liner. Acceptance: offline pins in test_flat_esg.py
  (E1Euasl0322Catalog — parse / master-first / language split with the hr `_2` nail / zero params one-shot GET
  / no-links = abnormal state not legal empty); test_flat_esg 58 passed; one live call green (2026-11-02,
  fresh no-cache capture: 25 rows / xlsx first / 24 languages / jurisdiction EU, observed_at
  2026-11-02T07:44:03.071Z).

- 2026-11-02 (entry 52): **0.3.21 legal debarment-roster line four-face batch (+4 faces born flat, 97→101,
  legal 15→19; from the researched inventory — legal-enforcement.md line 91's "debarment-roster line batches
  with WB-debar" is exactly this batch; **entry 51 / version 0.3.20 / rate-limits v1.7 explicitly reserved for
  the !169 esg audit batch — reservation fulfilled: !169 merged first (ce2157be) exactly on the reserved
  numbers, this batch kept 0.3.21**; four keyless providers (`afdb`/`ca_sema`/`idb`/`wb`), probe corpus
  tmp/probe-debar-0321/)** — (1) `afdb_debarred_entities` (African Development Bank debarment register,
  afdb.org `/en/debarred-entities-json-feed`: one-shot bare-JSON-array full dump, 1,440 rows × 7 columns
  verbatim — Type FIRM 1,196/INDIVIDUAL 244, Name, Nationality, From, To (**empty = ongoing**, 169 rows),
  Basis, Notes ∈ ONGOING/INDEFINITE/empty; **Basis is the cross-debarment edge self-evidenced but upstream
  punctuation is inconsistent** — `CROSS DEBARMENT : WBG` 653 (spaced) vs `CROSS-DEBARMENT: ADB` 377
  (hyphenated) vs `DEBARMENT:AFDB` 120 — so the basis filter is a contains-match on the bank token
  (WBG/ADB/IDB/EBRD); **Cloudflare UA-fingerprint gate pinned by a three-way controlled experiment**: default
  agentdata UA passes then flakily 403s on repeat, bare `Mozilla/5.0` is refused outright, the full browser
  document suite (Chrome 131 UA + text/html Accept + Referer + Sec-Fetch document/navigate + sec-ch-ua trio)
  passes twice in a row regardless of pacing → ext-8 full-suite override, the UNGM 0.3.12 family, not a rate
  gate and not an egress block). (2) `ca_sema_sanctions` (Canada Consolidated Autonomous Sanctions List under
  SEMA, international.gc.ca `sema-lmes.xml` 2.9MB: **live 5,708 records** — persons 3,526 via
  GivenName×LastName / entities+ships 2,181 via EntityOrShip, of which **731 ships carry an IMO number = the
  join key onto the THETIS-MRV shipping family**; the census-era 11,328 counted cumulative history; **Accept
  content-negotiation gate**: the static XML asset answers 406 to `Accept: application/json` while text/xml
  and `*/*` pass with any UA → the op declares `accept:'text'` + an ext-8 `Accept: text/xml, */*` override;
  tags are bilingual paired names (Country-Pays, ShipIMONumber-NumeroOMIDuNavire … 11 keys) and values are
  bilingual too ("Syria / Syrie"; the `|` in ship types separates language halves), all verbatim; kind derived
  per record — IMO present=ship / EntityOrShip=entity / else person; aliases semicolon-split; name screening
  contains-matches name + aliases with matched_on echoing the hit face). (3) `idb_debarred_entities`
  (Inter-American Development Bank sanctioned-firms register, data.iadb.org CKAN DataStore
  `cd0bd9ac-18c6-44bc-8592-9be468c2efd9`, official title "Dataset of Sanctioned firms and individuals" CC BY
  4.0, **live total 1,343** (census 2,603 = cumulative); **the batch's only server-side face**: q full-text
  (rank echo), filters = JSON field→value exact matches, offset paging, sort "From desc", include_total always
  — all upstream-verbatim; the quartet carries the full sent params; pits: the `/dataset/download/<id>/csv`
  sibling serves the dataset-metadata CSV, not row data; From arrives as nanosecond text "2009-07-09
  00:00:00.000000000" kept verbatim; Country/Prohibited Practice ship leading spaces — stripped at the mapping
  layer; Source carries the cross-debarment markers `ADB/WBG cross debarment`). (4) `wb_debarred_firms` (World
  Bank debarred-firms register, apigwext SAP gateway
  `/dvsvc/v1.0/json/APPLICATION/ADOBE_EXPRNCE_MGR/FIRM/SANCTIONED_FIRM`: single-shot full dump 1.77MB, no
  paging — row count drifts as the live register regenerates (1,546 admission → 1,540 acceptance); **the
  gateway apikey is a browser-public constant embedded in the page's inline script** (`var propApiKey` — every
  visitor sends the same key; NOT a registration credential, the dgcomp CS_PROD_ODSE_PROD class, a module
  constant per precedent with the argument left in the module docstring); pinned: plain agentdata UA + this
  key = 200, no UA override; rows narrowed from 45 SAP fields to the twelve golden ones (SUPP_ID the supplier
  key / SUPP_TYPE_CODE F 1,268 · I 269 · U 8 · C 1 / LAND1+COUNTRY_NAME / SUPP_ELIG_STAT DEBARRED 890 ·
  X-DEBARRED 656 / DEBAR_TO_DATE **2999-12-31 = the indefinite sentinel kept verbatim** / DEBAR_REASON the
  guidelines clause or the cross-debarment marker); **DNB/REGISTER identifier fields exist in the schema but
  measure empty — name × country is the join channel** (country contains over COUNTRY_NAME or exact LAND1,
  China and CN both hit); China leads at 392 firms). Local-scan trio contract: upstream has no query surface →
  whole register cached 24h → local contains-scan; limit wall 1-100 = local payload wall; total_matched exact;
  **no quartet on the three local-scan faces (the csl precedent — nothing upstream to replay)**.
  **Cross-register corroboration landed live**: wb's China Railway 20th Bureau row (X-DEBARRED,
  `Cross Debarment: AfDB`, 2026-10-16→2027-10-23) matches afdb's same-name row (`DEBARMENT:AFDB`,
  To=2027-10-23). Jurisdictions: afdb/idb/wb=GLOBAL (cross-national MDB registers, wb_procnotices precedent),
  ca_sema=CA. Exclusions recorded in the same batch: EBRD deferred (row gate — the listing endpoint requires a
  parentPath param; CDP round two), ADB deferred (SPA shell — no static machine-readable face), EUASL left for
  the transport-compliance batch (xlsx parser; AOC/ICAO dual key joins THETIS-MRV). Registrations: §9.6 +4
  rows, capabilities.mjs +4 (legal 19 / 101 total), design doc §4.16-4.19 + §5 three exclusions + §8 four rate
  rows + §13 four live cases, README 0.3.21 + four command-index faces, README.en badge 90→101 + domains table
  (healthcare 24→31 stale count fixed as the 0.3.19 debt, legal 15→19), tests/legal.md 19 faces,
  command-naming §9 +4, rate-limits.md v1.8 (70 sources / 101 faces), MAPPING four cards, site `_params.mjs` +
  flat-domains four faces. **Rider: the 0.3.19-batch latent version-ladder double-assignment fixed** —
  `agentdata/__init__.py` kept older `__version__` assignments live below the new one, so `cli --version` and
  the transport UA actually reported 0.3.18 on the shipped 0.3.19; since this batch the ladder's older entries
  are commented and only the top line is live (the oss packaging round on main has since deleted the ladder
  outright — single live line + test_version_sync.py pyproject==runtime pin). Acceptance: offline pins
  test_debarment_rosters.py (19 tests, families B1-B7 — B7 pins the three ext-8 header-override shapes: wb
  apikey / afdb full browser suite / ca_sema Accept); full pytest 623 passed / 25 skipped / 220 subtests; one
  live call per face, all four green (2026-11-02).

- 2026-11-02 (entry 51): **0.3.20 esg post-birth parameter-fidelity audit round + FDA family rate-group rider
  (0 new faces, 97→97 on base 5a66a7cc = main 0.3.19 already merged — the eleventh collision resolved by the
  user merge order (!170 merged first), this entry renumbered 50→51 and rate-limits v1.6→v1.7 on top; the
  number sits above the R6-owed 0.3.17 — skipped numbers harmless per the 0.3.12 precedent; probe anchors
  tmp/probe-esg-audit/, 2026-11-02)** — the esg domain's post-0.2.9 faces audited one round (the standing
  per-domain improvement axis: param checking + rate control + usability): ① `epa_frs_facilities` gains three
  filter columns — `--country-name` (a live filter column that **unlocks the non-US facility slice**:
  GERMANY=110 rows, UNITED STATES=3,129,491 measured — FRS is not a US-only registry), `--site-type-name`
  (STATIONARY=4,725,914 of 5,602,878), `--epa-region-code` (region 10=214,197; the value form is the
  zero-padded two-digit string '03'); all three are `=` exact and AND-combinable with the four 0.3.2 columns,
  riding the same three-segment path form; four columns (state/country/site-type/region) tolerate lowercase
  input, uppercased locally against the stored forms; `interest_status_code`/`operating_status` measured
  permanently null on the master table (they live on the interest subtables) — not exposed; the endpoint's
  intermittent 30-60s first-byte stalls (recovering 1.6-2.2s on retry) recorded as env-class, not a column
  problem. ② `paris_mou_inspections` gains the **regime wall**: `psc_inspection_regime=1` is the only live
  value (0 → 200 poisoned-empty total=0, 2 → HTTP 500, both measured in the Jan-2026 window) — non-1 values
  raise usage_error citing the evidence, fired after date validation and before any request leaves; the
  **limit-cap reversal documented** (the 500 cap is the local politeness tier; the upstream honors 1000 —
  1,000 rows of a 1,395-total window measured); `ism_company_imo_number` padded/unpadded both accepted
  upstream (0052193 and 52193 both total=1) — passed verbatim, no normalization. ③ **FDA family rate-group
  rider** (closing the rate-limits.md §5-6 ledger debt, the "before any bulk sweep" clause): the five
  api.fda.gov hosters (fda_recalls/fda_crl/fda_drugs/fda_devices/shortages at 2rps/5burst each stack to 10rps > the 240/min keyless family line per IP) now share the `fda` group bucket —
  `GROUP_LIMITS['fda']=3.9rps/6burst`, the minute-window quota form 6+3.9×60=240.0 exactly, each of the five
  providers declaring `rate.group="fda"`; the keyless 1,000/day upstream cap stays a documented stance, not a
  local wall. +9 offline nails (FRS trio path segments / lowercase normalization / quartet echo / seven-column
  wall enumeration; regime 0/2 double wall + wall-before-wire; FDA group inline + any-60s-window simulation).
  Registrations: MAPPING two cards + version line, README 0.3.20 + panel head, design doc
  [esg-thirdparty-api-design.md](esg-thirdparty-api-design.md) face sections, rate-limits.md v1.7 (§5-6 debt
  closed + FDA group row + day-quota stance note; the v1.7 label renumbers onto main's v1.6 0.3.19 round),
  tests/esg.md rows, site `_params.mjs` three new flags; §9.6 unchanged (no roster change). Acceptance: full
  offline pytest 586 passed / 25 skipped / 194 subtests; wheel venv smoke; one live shot epa_frs_facilities
  --country-name GERMANY (the non-US slice verified live through the SDK).

- 2026-11-02 (entry 50): **0.3.19 healthcare CA + EU product-safety four-source seven-face batch (+7 faces
  born flat, 90→97, healthcare 24→31; the CA+EU cluster from the researched inventory, implemented per the
  user's split-of-duties ruling — research happens in the dedicated session, this batch only implements; the
  number follows main's merged 0.3.18 GLEIF round (d3e21b35) as the sequential next — R6 still owes 0.3.17
  (feat/sdk-0316-naming-schemes), skipped numbers harmless per the 0.3.12 precedent)** — (1)
  `ca_dpd_companies` (Canada Health Drug Product Database company register `/api/drug/company/`, keyless:
  5,253 rows one shot, no pagination surface on the host — limit/skip is a local post-slice over the cached
  full shot; company_code = the DPD join key, company_type = the DIN OWNER family, full postal address). (2)
  `ca_dpd_drug_products` (DPD drug products `/api/drug/drugproduct/?status=<n>`; **status required, Read Me
  closed set 1|2|3|4|6 — 1=Approved 2=Marketed 3=Cancelled Pre-Market 4=Cancelled Post-Market 6=Dormant, no 5;
  any other value is silently ignored upstream and the endpoint dumps the whole 15MB ~55k-row register (the
  silent-filter-ignored trap, Socrata family) — walled SDK-side; measured status=3 → 4,116 rows; company_code
  is NOT echoed on this face, join via company_name or the company face**). (3) `ca_mdall_companies` (MDALL
  medical-device company register, same host, 7,682 rows: company_id join key, A/I status,
  country_cd/region_cd — a two-country register where US manufacturers dominate the volume). (4)
  `ca_mdall_licence` (MDALL single-licence dossier via LIMH `/mdall-limh/information` — a stateless GET: the
  search POST is a PRG dance needing a CSRF pairing but the information page it redirects to is session-free,
  the face skips the dance; server-rendered HTML regex parse: Licence No./Type/Device
  class/first-issue-date/Licence name label→span pairs, the Manufacturer block with Company ID, and the
  device-identifier table whose `td headers="datedevN namedevN idname"` attribute joins each identifier row to
  its `namedevN` device group (the group index is the join); **licence_type active|archived are separate
  upstream indexes — a 200 page without the Licence No. block = upstream_not_found with the archived hint; the
  index param echoes under its upstream name "type" while the dossier's own licence_type = the page's Type:
  field (Device Family), two keys side by side**; the `/api/medical-devices/device/` endpoint has NO working
  server-side filter (licence_no ignored → full 22.8MB dump), which is why the device face is the LIMH point
  lookup, not a listing — do not widen). (5) `rasff_notifications` (EU RASFF Window food-safety alert search —
  **the ungm two-step session handshake reused**: GET `/rasff-window/screen/search` mints JSESSIONID cached 15
  min → POST `/rasff-window/backend/public/notification/search/consolidated/en/` with Origin+Referer+Cookie
  all mandatory; **the path needs the language segment AND a trailing slash — dropping either returns 404, not
  an empty set**; body `{"parameters":{...}}`; dates go in the SPA's own `dd-MM-yyyy 00:00:00` format (ISO
  rejected 400 upstream, converted locally); **the enum-shaped filters
  (notifyingCountry/productCategory/riskDecision etc.) stay unexposed — every object shape probed was rejected
  with the same generic [ERR-1003], guessing burns requests for a silent near-miss; v1 ships the three proven
  filters subject/notificationReference/ecValidDateFrom-To + pageNumber (1-based) + itemsPerPage 1-200**; a
  400/403 mid-flight = dead session → one fresh re-mint and resend; corpus 33,256 notifications / 11,086
  pages). (6) `safety_gate_alerts` (EU Safety Gate weekly-report index
  `/safety-gate-alerts/api/download/weeklyReport/list/xml/en`, keyless XML: **the report_id joins via the
  index URLs `/detail/xml/(\d+)` — it appears nowhere else in the feed**; year filter = local post-filter over
  the cached index; 1,120 weekly reports measured). (7) `safety_gate_report` (single weekly report detail
  `detail/xml/{report_id}` — **the query string is byte-baked into the path per the ukec whole-path precedent
  (`WEB_REPORT%7C:%7C<id>,`), no urlencode re-encode risk; entry elements are named `<notifications>` — there
  is no `<alert>` tag; each detail row's reference field is the `alertDetail/(\d+)` path shape, a second regex
  distinct from the index one; 22-field rows incl.
  case_number/alert_id/category/risk_type/level/notifying_country/country_of_origin; measured report 10000329
  = W43/2026, 67 notifications**). Jurisdiction stamps CA ×4 / EU ×3. Registrations: §9.6 +7 rows,
  capabilities.mjs +7 (healthcare 31 / 97 total), design doc §8.2 seven sections, README 0.3.19 + seven
  command-index faces, tests/healthcare.md 31 faces, command-naming §9 +7, rate-limits.md v1.6 +4 providers,
  site `_params.mjs` + flat-domains seven faces. Acceptance: offline pins test_ca_eu_product_safety.py (29
  tests, families B1-B10: mirror discipline / walls / row shapes incl. the rowspan-group join and the dual
  regexes / quartet replay / id cleaning / URL shape nails incl. the two-step handshake and the 400 re-mint /
  domain gate / empty-page not_found); full pytest 606 passed / 25 skipped / 208 subtests (re-run on the
  merged base after the 0.3.18 collection); one live call per face, all seven green (2026-11-02).

- 2026-11-02 (entry 49): **0.3.18 company GLEIF param-fidelity deepening round (0 new faces, 90→90 on base
  819e8cce; the number sits above the now-merged 0.3.16 (!161, the legal co_sic + healthcare gb_mhra batch, +3
  faces 87→90) and the R6 naming-schemes batch still owed 0.3.17 per the shared-ledger yield note — skipped
  numbers harmless per the 0.3.12 precedent, renumber at merge if the order breaks; probe anchors
  tmp/probe-gleif2/, 2026-10-30)** — the four GLEIF faces have been healthy since 0.2.0; this round deepens
  them without touching the roster: ① `gleif_lei_records_search` gains three upstream-verbatim passthroughs —
  `--filter-entity-jurisdiction` (`filter[entity.jurisdiction]`: ISO 3166-1 country **and** ISO 3166-2 region
  codes; probed CH→14 Nestlé hits, US-MO→1 hit = Nestlé Purina `registeredAs=00007498`; the sibling
  `filter[entity.jurisdictionCountry]` is whole-filter whitelist-rejected upstream with a 400, not mirrored),
  `--filter-entity-status` (`filter[entity.status]`: ACTIVE/INACTIVE/NULL = entity lifecycle; LAPSED lives in
  `registration.status`, a different field — the enum confusion trap), `--page-number` (`page[number]`,
  1-based; the walk bound is `result.page.lastPage`, surfaced honestly — bare "Nestle" total 140 @ perPage 15
  → lastPage 10 probed). ② Candidate rows surface `registered_as` (upstream `entity.registeredAs` — the
  national-registry id = the cross-registry join key, the roadmap GLEIF line's whole point), and the result
  carries `page{currentPage,perPage,from,to,total,lastPage}`. ③ The `gleif_lei_records` card gains five slots:
  `successor_entities` (successor LEI list = the M&A successor edge; upstream names are null in practice —
  resolve each LEI via the same face), `expiration{date,reason}`, `legal_form{id,other}` (GLEIF ELF code + raw
  local text), `bic`/`mic` (top-level record attributes, null unless the LOU captured them). CLI f10 three new
  flags (bracket transcription, naming convention §5 — the first face's `filter[entity.legalName]`→`filter_entity_legal_name`
  now joined by both siblings); +5 offline nails (wire mirror / registered_as+lastPage / card five fields /
  conformance parse+plumb+echo); rate unchanged 1/2 fair-use polite tier. Acceptance: full offline pytest
  (553), wheel venv smoke, one live shot gleif_lei_records_search (name=Nestlé, jurisdiction=CH — filter shape
  verified live).

- 2026-10-30 (entry 48): **0.3.16 legal + healthcare three-face batch (+3 faces born flat, 87→90; the two R5
  roadmap quick wins — zero new exploration, both admitted from existing probe corpora; originally claimed
  0.3.14, renumbered to 0.3.15 — then the TNA English-truth collection round landed 0.3.15 on main first, so
  the landing number moves to 0.3.16, keeping the release version monotonic)** — (1) `co_sic_sanctions`
  (legal, Colombia SIC firm-sanctions register, datos.gov.co Socrata `73dx-n59j` "Sanciones impuestas en firme
  por la SIC", keyless: 3,938 firm sanctions 2013→ measured via $select=count; row =
  radicado/res_sancion/fecha_emitida/**multado** (the sanctioned party)/**valor** (fine, COP)/**conducta**
  (the violation)/**sector** — the company × fine × violation × industry quartet for negative-signal
  screening; $where raw SoQL/$limit 1-500/$offset/$order column[ ASC|DESC] verbatim, the same Socrata
  $-channel contract as co_secop_contracts; **no PII-masking slot carries over** — this register has no
  document-number column, the sanctioned names are the SIC's own public record and a name join onto
  co_rues_companies NITs is the corpus line's job, not this face's). (2) `gb_mhra_alerts` (healthcare, UK MHRA
  medicines & medical-device safety-alert search, gov.uk search API with `filter_format=medical_safety_alert`
  fixed; q/count/start verbatim; total 1,462 live alerts; **q= is a company-name penetration channel** —
  Abbott → 160 alerts across 2019-2026, measured; **pit nailed: rows returned under a q= query drop the link
  field — the base_path then lives only in _id (link ≡ _id ≡ base_path on this API); the row mapper reads link
  first, falling back to _id**). (3) `gb_mhra_alert` (healthcare, single-alert dossier, gov.uk content API:
  content_id UUID stable key; alert_type/issued_date surface from details.metadata
  (medicines-recall-notification / device-field-safety-notice); attachments = the notice PDF family; **pit
  nailed: the content API has no .json variant — /api/content<base_path>.json serves the gov.uk 404 HTML page
  (a silent near-miss, not an error body); the op path carries no suffix and a pasted slug with a trailing
  .json is stripped**). Same host and contract family as the legal gb_cma case chain; jurisdiction stamps CO /
  GB / GB. **Riders in the same batch**: the planned TNA-anglicization rider was dropped as redundant — main's
  0.3.15 TNA English-truth collection round landed the same content (the debt carried since !153 is settled
  there); rate-limits.md v1.4 adds the two new providers (the v1.3 catch-ups — the TNA row, the gb_cma relabel
  — landed with the 0.3.14 round); two 0.3.13 stragglers fixed (tests/legal.md + test_procurement.py still
  referencing test_uk_cma). Registrations: §9.6 +3 rows, capabilities.mjs +3 (healthcare 24 / legal 15),
  MAPPING two provider cards + version line, README 0.3.16 + three command-index faces, tests/legal.md 15
  faces + tests/healthcare.md 24 faces, command-naming table rows 86-88 + count chain, site `_params.mjs` +
  flat-domains three faces. Acceptance: offline pins test_co_sic.py + test_gb_mhra.py (nine/eight assertion
  families, mirror discipline + both pits pinned); full pytest + one live call per face + full site pipeline.

- 2026-10-30 (entry 47): **0.3.15 legal TNA caselaw English-truth collection round (0 new faces, 87→87; the
  seventh+eighth collision landing)** — the original 0.3.8 batch (feat/sdk-038, !149) held its number through
  six collision rounds; while its collection round was in flight, the 0.3.13 ISO-prefix machine batch — built
  directly on the 0.3.8 tip — merged to main first, carrying the TNA faces in with the `gb_` prefix and their
  original Chinese public strings. The 0.3.14 re-landing was then overtaken again — the CO/KR company batch
  (originally 0.3.11, !148) renumbered onto 0.3.14 with +2 faces (85→87) and merged first, its rate-limits
  catch-up already carrying the `gb_tna_caselaw` row; this round drops its own rate-limits delta and lands the
  collection deltas on top of the 87 roster: ① public strings re-based onto the English truth (the
  gb_tna_caselaw provider module docstrings/errors/comments, the 12 offline nails in
  tests/test_gb_tna_caselaw.py, legal faces.py reason/evidence/docstrings, two legal cli.py comments); ②
  **!154's leak fixed in the same batch** — procurement ungm_contract_awards/ny_ogs_payments docstrings
  Englished (they generate the EN site SDK-reference rows; the Chinese docstrings had been rendering Chinese
  rows on the EN page); ③ the `gb_tna_caselaw` rate-limits row (the first keyless-but-licence source — Open
  Justice Licence: commercial reuse allowed, unlicensed bulk computational analysis forbidden, directed search
  only) landed via the CO/KR batch's ledger catch-up, so this round adds no rate-limits delta of its own; ④
  the verify gate's face set follows the 87 roster under the ISO names (+2 gb_tna_caselaw CHECKS +2 GB
  jurisdiction needles; the semantic-needle third state restored from the live gate: env WARN / upstream-403
  BLOCK). Face roster, order, jurisdiction chapter: zero change (the 0.3.14 state). Acceptance: offline
  pytest; full site pipeline regen; wheel 0.3.15 venv smoke; the live shot gb_tna_caselaw_search
  (party=Barclays, GB stamp verified in the seventh-collision round) is not repeated — one shot per face per
  round, the face itself is unchanged.

- 2026-10-30 (entry 46): **0.3.14 company CO RUES + KR hometax dual-country batch (+2 faces born flat, 85→87
  faces; originally claimed 0.3.11 — renumbered to land as 0.3.14 after 0.3.12/0.3.13 merged first, keeping
  the release version monotonic (skipped numbers harmless, 0.3.12 same precedent); two keyless provider
  modules (`co_rues`/`kr_hometax`), 2026-10-30 probe anchors tmp/probe-co-kr/)** — ① `co_rues_companies`
  (Colombia RUES commercial-registry master, datos.gov.co Socrata `c82u-588k`: **9,436,330-row corpus**, 36
  columns with per-row null omission (natural-person rows carry no NIT/RL columns, legal-entity rows surface
  the three-column RL family); matricula x camara registry key + numero_identificacion (clase='NIT' rows =
  corporate tax id) + digito_verificacion + CIIU primary/secondary industries +
  tipo_sociedad/organizacion_juridica two-level legal form + estado_matricula status family +
  representante_legal officer-name edge; **PII double gate** — default base filter
  `clase_identificacion='NIT'` (on persona natural rows numero_identificacion **equals the nit column = cedula
  personal id**, observed 7174354; the company-domain face admits tax-entity rows only, the user where is
  AND-merged in parentheses with the base filter) + row shaping strips
  `num_identificacion_representante_legal` (RL cedula number; the representante_legal name is kept = no_brreg
  roller precedent); Socrata $-param contract same as ny_open_data/co_secop ($where raw SoQL / $limit 1-500 /
  $offset>=0 / $order rejects NULLS / no fake total); no address column (premises file nb3d-v3n7 is a
  bulk-line candidate); CC-BY-SA licence — contagious redistribution on its own rail; TTL 7d, 1rps). ②
  `kr_hometax_biz_status` (Korea NTA hometax 사업자등록상태 (휴폐업/tax type) anonymous single-shot: **bare domain**
  `hometax.go.kr/wqAction.do?actionId=ATTABZAA001R08` query string + seven-field flat JSON body (dongCode =
  middle-2 digits of the 10-digit number / txprDscmNo = the 10-digit business number); biz_no 3-2-5 hyphens
  normalized; **all four states are legitimate result=S answers** — operating (일반/간이/과세특례 tax-type family) /
  closed (폐업일자 ISO regex-extracted into closed_date) / unregistered (registered=False, same family as VIES
  INVALID) / error passthrough verbatim, never self-answered; txprNm stays null when anonymous — no owner-name
  leak; **two SDK-layer reversals (elimination probe 2026-10-30, superseding the harvest recipe)** — the
  EverSafe trailing token is NOT required (bare POST without it returns 200 with the correct state; the
  hometaxbot k4 confusion is a smokescreen) + a browser UA is NOT required (urllib default passes; not in the
  FAA/JFTC header-fingerprint gate family); the response is UTF-8 JSON (Content-Type self-evident; the old
  cp949 observation belonged to a different action); positioning = status-column enrichment over lists, not a
  roster source (the batch-100-건 actionId has drifted, unexplored); TTL 7d, 0.5rps). **Zero
  transport-extension batch** (no new dependencies after the two KR reversals). Registration: §9.6 +2 rows,
  capabilities.mjs +2 (company 19→21, 60 providers total), design doc §4.15, MAPPING two cards, README 0.3.14
  (execution-axis census 58→60, capabilities-aligned), tests/company.md 21 faces, command-naming §9 +2 (table
  rows 84-85), rate-limits.md v1.3 +2 rows plus two catch-ups (uk_cma→gb_cma rename missed by 0.3.13; the
  0.3.8 gb_tna_caselaw row — ledger flush with the 87-face roster), site `_params.mjs`/flat-domains.mjs +2.
  Acceptance: offline pytest newly pinned test_company_co_kr (base-filter merge / PII stripping / four-state
  normalization / walls / domain gate) + one live shot per face (anchors: co where BANCOL, kr 124-81-00998).

- 2026-10-30 (entry 45): **0.3.13 nine-face ISO country-prefix unification (0 new faces, 83→83 standalone — 85
  after the 0.3.12 collection and the stacked 0.3.8 batch; GB direction ruled by the user)** —
  country-specific faces always take an ISO 3166-1 alpha-2 lowercase prefix (US/EU/global faces keep their
  source names untouched): legal `uk_cma_case`→`gb_cma_case`, `uk_cma_cases`→`gb_cma_cases`,
  `tna_caselaw_search`→`gb_tna_caselaw_search`, `tna_caselaw_judgment`→`gb_tna_caselaw_judgment`; research
  `gtr_projects`→`gb_gtr_projects`; healthcare `tga_artg`→`au_tga_artg`, `tga_manufacturers`→`au_tga_manufacturers`;
  procurement `pncp_contracts`→`br_pncp_contracts`, `secop_contracts`→`co_secop_contracts`. Provider ids /
  module names / envelope `source.provider` renamed in sync (the module-name = provider-id contract holds);
  jurisdiction chapter unchanged (already fully ISO); no alias transition for old names (0.3.x pre-release
  convention); natural-language prose keeps "UK CMA"/"TGA" spellings. Registrations: capabilities.mjs provider
  column, MAPPING nine cards + version line, README 0.3.13, command-naming table, four design books, four test
  books, site `_params.mjs` + four gen artifacts. Acceptance: full pytest + one live call per renamed face
  (legal/healthcare six faces re-evidenced) + full site pipeline green. **Background**: the 0.3.10
  jurisdiction chapter is already fully ISO (GB 9/EU 6/GLOBAL 23…), but at the face-name prefix layer
  `uk_cma_*` and `gb_*` both meant the UK (user-flagged 2026-10-30) and seven country faces lacked a country
  prefix — the rule is settled once, here.

- 2026-10-30 (entry 44): **0.3.8 legal TNA caselaw two faces (+2 faces born flat, 81→83; the six-round
  version-number collision ends — 0.3.7 yielded to !139/!141, 0.3.9 = the UNGM+NY OGS batch (!143) took it
  first, 0.3.10 = the face-order+jurisdiction batch (!141) holds it now; 0.3.8 keeps its number under the
  "in-review face batch keeps its number" rule)** — (1) `gb_tna_caselaw_search` (UK caselaw search
  `caselaw.nationalarchives.gov.uk/atom.xml`, keyless: eight upstream-verbatim params — party/judge whole-word
  match, query full text, court/tribunal explode repeated keys, order ±date/±updated/±transformation,
  minimum_availability three states, per_page polite range 1-50 = upstream default; rows carry
  neutral_citation + uri machine-stable key + fcid + contenthash; total pages from the feed header link
  rel=last; **the first keyless-but-licence gate** — the Open Justice Licence permits commercial reuse and
  expressly forbids bulk computational analysis without a (free) licence, so this face is a targeted-retrieval
  / rolling-monitoring compliant face, not a full-register enumeration). (2) `gb_tna_caselaw_judgment` (single
  judgment, Akoma Ntoso `data.xml` full record: document_uri accepts all three shapes (legacy court/year/seq
  containing slashes, d-<uuid>, tna.<fclid>), neutral_citation official key, parties→roles official edge
  parties[{name,role}], judges, body as plain text; **pit nailed: FRBRname/FRBRthis values live in the value
  attribute, not element text** — reading element text always comes back empty). (3) transport two small
  extensions in the same batch: `build_url path_safe` (path params keep /, first case of a document_uri
  containing slashes, otherwise %2F poisons it) + list-param `doseq` serialization (explode repeated keys).
  (4) **!141 face-order+jurisdiction machinery absorbed** (rebased onto main 0.3.10: legal cli.py register
  block / FLAT / COUNTRY three tables slotted in dictionary order — the tna faces sit between sipri and
  gb_cma, jurisdiction GB; capabilities.mjs two rows with jurisdiction; guard
  tests/test_face_order_jurisdiction.py count 81→83). Registrations: §9.6 +2 rows, capabilities.mjs +2, design
  book §4.14 + §11 two live cases, MAPPING two provider cards + version line, README 0.3.8 + two command-index
  faces, tests/legal.md 14 faces, command-naming table rows 80-81 + count chain, site `_params.mjs` +
  flat-domains two faces. Acceptance: offline pytest 519 passed + 25 skipped + 83 subtests; L4 replay 82/83
  PASS (1 WARN = courtlistener egress 401, environmental); L4 live one-shot gb_tna_caselaw_search
  (party=Barclays).

- 2026-10-30 (entry 43): **0.3.12 procurement UNGM+NY OGS collection batch landing (originally number 0.3.9 —
  the 0.3.10 face-order+jurisdiction machinery batch !145 merged to main first (dd3517b), then 0.3.11 was
  claimed by the company CO/KR two-country batch (feat/sdk-0311-co-kr-company); yielded twice and renumbered
  0.3.12; +2 faces born flat, 81→83 faces; provider `ungm` newly established + `ny_open_data` third op, probed
  and anchored live 2026-10-30)** — ① `ungm_contract_awards` (the UN Global Marketplace award search
  `www.ungm.org/Public/ContractAward/PublicSearch`: **~50,035 awards in the full set, the UN-agency buyer
  universe** (UNDP/UNFPA/ILO/UNOPS…) × global vendors — the first multilateral-organization procurement face;
  three gates reverse-engineered in full: the **UA fingerprint gate** (the default UA gets a 403 stub, full
  browser UAs get 200 — the FAA family, overridden inside the provider) + the **ASP.NET anti-forgery pairing**
  (GET collects the Set-Cookie `__RequestVerificationToken` + the in-page hidden-field token → the POST
  carries the Cookie+RequestVerificationToken header pair; a bare POST = 400; the provider caches the pairing
  for 15 minutes and re-collects once automatically on a 400) + **the request body must be the browser
  buildOptions() full 15-field shape with SortField never empty** (null = a server-side 500; the "AwardDate"
  default pinned); the response = the HTML row family parsed by regex — the `data-contractawardid` key + six
  slots (title/vendor/award_date/agency/reference/supplier_country; vendor and agency share a class and are
  told apart by slot order; empty slots = None, no impersonation) + the trailing script `#searchTotal` total
  echo; TTL 7 days, 0.5rps). ② `ny_ogs_payments` (NY OGS design & construction payments, Socrata `rb9h-9fit`:
  69,221 rows × seven columns — contractnumber×vendor×paymentamount + fiscalyear (a "2014-2015"-form
  string)/quarter/county; **no address columns, a name-walk single key**; the buyer is always OGS, completing
  the New York State three-buyer universe alongside ABO/MTA; TTL 7 days (payment history is fact)). ③
  **transport extension ⑧** (`extra_headers` per-request headers + `set_cookie` response capture:
  `call_provider(..., extra_headers=)` → the `_send` seventh positional argument — passed only when declared,
  zero disturbance to the golden-vector four-argument signature; `http_json` merges them over the default
  UA/Accept and cache-miss responses carry the set_cookie list; curl channel + extra_headers = usage_error,
  intercepted up front) — first use: the UNGM two-step flow (the bootstrap GET's browser-UA header override +
  the POST's header pair). **§5 anti-relitigation index corrected**: 0.3.6 mis-recorded UNGM as "already
  covered in the company domain" — the company domain never had this face; it enters procurement. Version
  numbers 0.3.7/0.3.8 stay empty (the in-flight batches' collision-and-yield sequence: this batch originally
  took 0.3.9; the 0.3.10 machinery batch merged to main first, and the collection round renumbered the batch
  0.3.12 for landing). Registration: §9.6 +2 rows, capabilities.mjs +2 (procurement 5→7), design doc §4.4
  extended to three faces + §4.5 new card + §5 corrected + §6/§7/§8, MAPPING two cards, README 0.3.12
  (including two stale 78-face counts corrected to 83), tests/procurement.md 7 faces, command-naming table
  rows 80-81, site `_params.mjs` + flat-domains two faces. Collection round: the two faces enter their
  dictionary-order slots + jurisdiction stamps (ungm_contract_awards=GLOBAL, ny_ogs_payments=US — union 83
  faces GLOBAL 24/US 36), the §9.6 table in eight-column shape with the jurisdiction column, the guard's seven
  tests extended with the union. Acceptance: offline pytest 11 new nails + one live shot per face (anchors:
  ungm supplier=DELTA, ogs HIGHLAND where).

- 2026-10-29 (entry 42): **0.3.10 face-order dictionary sort + jurisdiction chapter (the original 0.3.3 batch
  renumbered after six rounds of yielding — !129/!130 took numbers 0.3.3/0.3.4, the !133 esg port-states batch
  (e76d9ad) took 0.3.5, the !137 procurement World Bank + New York State batch (5745188, already merged into
  main) took 0.3.6, the TNA judgment-line batch (feat/sdk-038-legal-tna-caselaw, !142=88090e5) took 0.3.8, and
  the UNGM/OGS procurement batch (feat/sdk-039-ungm-nyogs, !143) took number 0.3.9; this batch 67→67 with no
  new faces, merged union = 81 faces — !137's three faces absorbed into the order and stamped in this MR's
  merge round)** — ① **face-order dual ruling**: across domains, `DOMAIN_ORDER` dictionary order (declared in
  the root cli.py as the source of truth, with build_parser / the site navigation / the CLI reference all
  following), and within a domain, face-name dictionary order (the seven domains' cli.py register() blocks
  reordered + FLAT/COUNTRY kept in the same order; under two-segment naming, dictionary order = automatic
  grouping by source); **the ordering source of truth = the English identifier**. ② **jurisdiction chapter**:
  the success envelopes of all 81 faces gain a `jurisdiction` stamp (default = the issuing authority's
  jurisdiction; institutions covering global phenomena = GLOBAL; vocabulary = ISO-3166 alpha-2 + EU + GLOBAL —
  union breakdown: GLOBAL 23 / EU 6 / US 35 / GB 7 / AU 2 / BR 1 / CO 1 / CH 2 / NO 2 / FI 1 / FR 1); source
  of truth = each domain cli.py's `COUNTRY` (same face set as FLAT, coverage asserted by the root merge's
  `_JURISDICTION`); search/read (hosted, mixed-jurisdiction) get no stamp. ③ **the !129/!130 six faces
  absorbed** (ch_zefix both faces / no_brreg both faces / fi_ytj / fr_recherche entered the order + stamped
  with the jurisdiction chapter — §9.6 in eight-column shape with jurisdiction column CH/CH/NO/NO/FI/FR,
  capabilities.mjs gaining the `jurisdiction` field, company cli.py 19 faces with three tables in the same
  order). ④ **the !133 five faces absorbed** (the esg port-states axis: thetis_mrv_datasets=EU + the four
  paris_mou faces=GLOBAL entering the order and stamped — §9.6 +5 rows in eight-column shape, capabilities.mjs
  +5 rows carrying jurisdiction, esg cli.py 11 faces with three tables in the same order; the main-side
  changelog's (entry 36) backfill entry was a duplicate, deduplicated in this merge). ⑤ **visible on four
  channels**: the CLI envelope / the §9.6 jurisdiction column / the capabilities.mjs `jurisdiction` field /
  the docs-site domain-page overview jurisdiction column + the CLI-reference jurisdiction row (introspect
  exports jurisdiction + domain_order). ⑥ **the !137 three faces absorbed** (the procurement World Bank + NY
  batch: wb_procnotices=GLOBAL + ny_abo_contracts/ny_mta_procurements=US entering their dictionary-order slots
  and stamped — §9.6 procurement 2→5 rows in eight-column shape, capabilities.mjs +3 rows carrying
  jurisdiction, procurement cli.py 5 faces with three tables in the same order; the TNA judgment-line batch
  (feat/sdk-038-legal-tna-caselaw, !142=88090e5) holds number 0.3.8, this batch yielded six times down to
  0.3.10). Guard `tests/test_face_order_jurisdiction.py` (seven tests: dual order / registration order == FLAT
  order / COUNTRY coverage / vocabulary / mjs synchronized on both sides — at the 81-face union roster).
  Registration: command-naming §3 +2 disciplines (jurisdiction chapter / command-face ordering), README 0.3.8,
  MAPPING version line, tests/README §4 contract line. Acceptance: offline pytest 505 passed + 25 skipped +
  170 subtests (union baseline); L3/L4 reuse the two batches' live anchors (73 faces = this 0.3.5 line's
  tmp/sdk020/verify-0.3.5.log + docs-replay-0.3.5.log; 5 faces = the !133 esg batch's one live shot each); one
  union-sampled live shot: thetis_mrv_datasets envelope carrying the EU stamp in this batch's round (this
  batch is pure renumbering + union with no face-level behavior change); one sampled live shot in the !137
  absorption round: wb_procnotices envelope carrying the GLOBAL stamp (absorption verification of a new face
  mounted on the jurisdiction machine, a keyless live shot from_cache=false).

- 2026-10-29 (entry 41): **0.3.6 procurement World Bank + New York State batch (+3 faces born flat, 78→81
  faces; two keyless provider modules (`wb_proc`/`ny_open_data`), probed and anchored live 2026-10-29 at
  tmp/probe-wb-ny/)** — ① `wb_procnotices` (the World Bank award-notice stream
  `search.worldbank.org/api/v2/procnotices`: **313,071 rows in the full set, the MDB buyer universe**
  (IBRD/IDA development projects in 100+ countries) — an exclusive face beyond the country-level procurement
  faces; notice_type/rows/os mirrored under their original names, the `total` string echo converted to int;
  **the supplier key hides in an embedded segment of notice_text** — `Awarded Firm(s): NAME (SUPP_ID)`
  regex-extracted into `awarded_firms[]{name, supp_id}` (vendor name + World Bank supplier number, the same
  SUPP_ID key as the World Bank debarment list = an "award stream × debarment" cross-reference); the
  notice_text body itself is not returned (the embedded contact addresses/phones never enter the face); TTL 7
  days (immutable after Published), 1rps). ② `ny_abo_contracts` (NY state-authority contracts, data.ny.gov
  Socrata `ehig-g5x3`: 275,763 rows — buyer authority_name × vendor_name + full address (**no UEI/DUNS, a
  name+address walk**) + four amount columns + the MWBE/NYS preferential-procurement flag family; TTL 24h,
  1rps). ③ `ny_mta_procurements` (NY MTA procurement `twsw-2mqa`: 107,503 rows — the buyer is always MTA, the
  `vendor_is_nys_or_fbe` preferential-procurement flag, and the transaction_number Socrata float-coercion
  scientific-notation trap recorded; TTL 24h, 1rps). The two NY faces share secop's Socrata $-parameter
  contract ($where raw SoQL pass-through / $limit 1-500 / $offset / $order does not accept NULLS). First
  verification that keyless state-level sources exist (overturning the old "no state-level" record).
  Registration: §9.6 +3 rows, capabilities.mjs +3 (procurement 2→5), design doc §4.3/§4.4 + §5 two exclusions + §7 table expansion + §8 three use cases, MAPPING three cards, README 0.3.6, tests/procurement.md 5 faces,
  site flat-domains.mjs three faces + intro. Acceptance: offline pytest newly pinned + one live shot per face
  (anchors: wb rows=5 os=20, abo DELTA where, mta SKANSKA where).

- 2026-10-29 (entry 40): **0.3.5 esg port-state emissions/supervision batch (+5 faces born flat, 73→78
  faces)** — ① `thetis_mrv_datasets` (THETIS-MRV versioned bulk-file catalog of ship emission reports:
  `mrv.emsa.europa.eu/api/public-emission-report/`, two calls composed — reporting-periods ×
  downloadable-files — 8 reporting periods (2018-2025) × versioned XLSX published files; **version counts jump
  as they roll** (the 2025 file at v76 / the 2024 file at v254, changing at nine-day scale) so harvesting
  reconciles against the catalog instead of guessing file names; the download_path template route serves the
  bulk line, the ~9.5MB file bodies are not proxied — same terms as the eutl coordinates face; zero upstream
  parameters, TTL 1 day). ② the four `paris_mou` faces (EMSA Liferay portlet same-origin REST
  `portal.emsa.europa.eu/o/portlet-public/rest/*` — parismou.org itself is all iframe shells; the data front
  door is only here; `paris_mou_detentions` currently-detained snapshot of 53 ships rolling within the day,
  TTL 1h / `paris_mou_bans` 486-row ban list, **ismCompany flattened from its nest = the official
  ship×management-company edge** (310 rows carry the company IMO number as a zero-padded 7-digit string), TTL
  6h — the ~1MB file pins op timeout 45s (the default 20s measured as a read timeout) /
  `paris_mou_low_performance_companies` rolling 6-month window of 65 companies **100% carrying the IMO company
  number**, TTL 6h / `paris_mou_inspections` historical inspection-stream window search, TTL 30min — **strict
  dd/mm/yyyy + window ≤3 years local wall + page as the paging switch** (without it the upstream ignores limit
  and dumps the whole window — measured limit=25 returning 1,202 rows; the face always sends page) +
  ismCompanyImoNumber/Name for direct company lookup + resume window statistics
  (ships/inspections/detentions/ism_deficiencies); rolling the 3-year window back = the full Atlantic PSC
  inspection history is collectible). ③ **transport extension ⑦ form-urlencoded channel** (op declares
  `urlencoded: True`: body = `urllib.parse.urlencode(params)` + Content-Type x-www-form-urlencoded;
  idempotency declaration same as extension ③, the curl+POST pre-intercept stance unchanged) — first use
  paris_mou inspections: **a JSON body silently dropped by the upstream = a 200 with the whole window at 0
  rows, a poisoned account** (measured 2026-10-29; a new member of the silent-empty-response family). Provider
  modules `thetis_mrv.py`/`paris_mou.py` (filename = id contract). Cross-ledger correction: provider count on
  the execution axis forty-four → fifty (the old figure stale since 0.3.1; settled by an import census).
  Registration: §9.6 +5 rows, capabilities.mjs +5, design doc §11 live-machine use cases, MAPPING five cards,
  README 0.3.5 (esg 6→11 faces), tests/esg.md 11 faces, site `_params.mjs` +5 commands. Acceptance: one live
  shot per face, all five green (inspections company filter 1-row hit + a legally-empty narrow window, both
  states verified); offline pytest +11 (mrv two-call composition / nested flattening / urlencoded body shape /
  three walls / resume perspective). **Version yield executed**: the original number 0.3.3 collided with the
  company European-registries batch (!129), and !130 (FR recherche) stacked 0.3.4 on top — this batch rebased
  onto the 0.3.4 baseline and took the next number 0.3.5 (73→78 faces; version line/lineage/count
  chain/README/MAPPING/capabilities rewritten in sync, following the 87cf054 "esg batch yields again"
  precedent).

- 2026-10-29 (entry 39): **0.3.4 company FR annuaire real-time search face (+1 face born flat, 72→73 faces;
  provider `fr_recherche` keyless, probed and anchored live 2026-10-29 at tmp/probe-fr-recherche/)** —
  `fr_recherche_search` (etalab recherche-entreprises.api.gouv.fr = the API behind the annuaire-entreprises
  official aggregate search engine; **the keyless flip of key-demanding api.insee.fr**): ① **the single q
  parameter covers name / executive person name / SIREN** (person-name search = a one-hop cross-company
  appointment graph — "BERNARD DE SAINT AFFRIQUE" → 37 companies with appointments, verified live; q=552032534
  → total 1 exact direct lookup; zero hits is a legitimate answer). ② Rows are a rich 30-key shape:
  **dirigeants dual slots** (personne physique = person name + **year-month-granularity birthday** ("1964-12",
  lighter than Brreg's full date) + qualite + nationalite; personne morale = `{siren, denomination}` =
  **company×company director edge** (Parfums Christian Dior, 4 legal-person director rows verified live) + the
  statutory auditor slot Commissaire aux comptes in the same shape) + `finances{year:{ca,resultat_net}}`
  annual panel + `tva` (the full "FR…" VAT number — a column the SIRENE monthly bulk line lacks) +
  `siren_conserve` predecessor key (not hit in the sample; passed through) + the complements est_* flag family + siege full address with lat/long + siret. ③ Contract surface: **per_page has an explicit upstream hard
  wall of 1-25** (default 10; over the limit returns a French self-describing erreur — local pre-validation
  saves one call), closed-form pagination page+total_pages+total_results, and `etat_administratif` A active/C
  closed as a true filter (danone 447→165 verified live; C rows carry date_fermeture). ④ Rate limiting is
  real: burst-style 429 "Too Many Requests." plain-text body + intermittent Connection reset on the same host
  — politeness level 0.5 rps/burst 2 + transport backoff; TTL 7 days (date_mise_a_jour observed updating daily
  at T-1). PII line: no national ID numbers on the public face (person slots carry year-month-granularity
  birthdays, same standard as Brreg). Registration: §9.6 +1 row, command-naming §9 +1 (71), capabilities.mjs
  +1 (company 18→19), design doc §4.14, MAPPING one card, README 0.3.4, tests/company.md 19 faces. Acceptance:
  offline pytest +8 (four gates — empty q / per_page wall / etat value domain / 1-based page — plus dual-slot
  projection + PII assertion + CLI registration); one live shot per face. Acceptance anchor: q=danone (SIREN
  552032534 total 1 exact, GE+dirigeants rows).

- 2026-10-29 (entry 38): **0.3.3 company European country-registry real-time faces (+5 faces born flat, 67→72
  faces; three keyless provider modules, probed and anchored live 2026-10-29 at tmp/probe-eu-reg-faces/)** — ①
  `ch_zefix_firm_search` + `ch_zefix_firm` (Swiss Zefix same-origin REST: POST firm/search.json (name is
  substring-style, including historical names; maxEntries/offset echoed and honored upstream, maxOffset ~540k
  = the offset wall) + GET firm/{ehraid}.json single-record full card — purpose full text / oldNames name
  history / **hasTakenOver (predecessor) / wasTakenOverBy (successor) M&A both-direction edges with
  ehraid+uid+chid triple keys pointing at each other**; the triple keys = ehraid master record / uid CHE
  enterprise identifier / chid registry id; officers are not on the public face). ② `no_brreg_enheter` +
  `no_brreg_roller` (Norway Enhetsregisteret: **the real parameter is `?navn=` (`?name=` returns 400
  valideringsfeil — the parameter is Norwegian)**; the navn search face (HAL `size`+`page` 0-based paging with
  totalElements/totalPages echoed) XOR the 9-digit organization-number single-record face (404 = no such
  number); the roles face rollegrupper (DAGL CEO / STYR board / REVI auditor groups): **person rows = person
  name + date of birth (no national ID numbers on the public face — the PII line holds)**, auditors are often
  company organization numbers; avregistrert = resignation marker / rekkefolge = order within group). ③
  `fi_ytj_companies` (Finland PRH YTJ v3: name search face XOR businessId direct-lookup face (two query shapes
  on one endpoint; names[] name-history versions, type 1 primary name / 3 branch name + trilingual
  descriptions taking en/fi); **the paging parameters are silently ignored upstream — resultsFrom/maxResults
  byte-identical in testing (p63≡p200), page size constantly ~63 rows, totalResults is the true total — large
  families cannot be fetched whole; narrow with a more precise name or a businessId, and the face does not
  expose fake paging parameters**). Registration: §9.6 +5 rows, command-naming §9 +5 (66-70), capabilities.mjs
  +5 (company 13→18), design doc §4.13, MAPPING five cards, README 0.3.3, tests/company.md 18 faces.
  Acceptance: offline pytest +17 (POST body kept off the query string / navn native name / XOR dual query /
  PII no-national-ID assertion / fake paging parameters not exposed); one live shot per face. Acceptance
  anchors: Brreg Equinor orgnr 923609016 (roller three groups), Zefix ehraid 347554 (GELOESCHT with
  both-direction edges), YTJ businessId 0194099-3.

- 2026-10-29 (entry 37): **0.3.2 esg domain expansion batch (+2 faces born flat, 65→67 faces)** — ①
  `eutl_datasets` (EU carbon registry official bulk-download catalog:
  `union-registry-data.ec.europa.eu/api/data-download`, keyless, zero parameters, one call returns 15 files —
  4 Azure daily-refresh extraction csv.gz + 1 Transactions register + 10 climate.ec.europa.eu annual files
  (Compliance/Verified Emissions 2021-2025); **the esg design doc §5 claim "EUTL has no point-query API face"
  is hereby overturned** — the catalog API itself is the query face, while file bodies still go through the
  bulk line; the type-A boundary is unchanged; cadence family split daily/yearly). ② `epa_frs_facilities` (EPA
  FRS facilities master frs_facility_site, 5,602,878 rows, point query: the four filter columns
  registry_id/primary_name/state_code/city_name under their upstream names, **all `=` exact and combinable
  with AND** + `start/size` closed-interval paging; registry_id = the authoritative facility key where
  ECHO/TRI/GHGRP converge (the shared master-record anchor for esg-domain facilities); **all five efservice
  traps pinned** (measured 2026-10-29) — the three-segment separated-operator form `/COL/=/VALUE/`, table
  names must be lowercase, `ROWS/{start}:{end}` is a closed interval and **when end<start the upstream
  silently dumps unboundedly** (locally always computed as end=start+size−1), the `~`/LIKE operators silently
  return 0 (name = exact match), and values containing `%` trigger nginx 403; the real host is data.epa.gov
  (enviro same path 301, ofmpub 404 retired); each call = rows + COUNT, two requests merged into the
  total_matches envelope; 52 columns projected to 18; this table has no coordinate columns). Local safety
  wall: at least one of the four filters (a 5.6M bare scan is served by the bulk line's national_single.zip).
  Provider modules `eutl.py`/`epa_frs.py` (filename = id contract). Registration: §9.6 +2 rows,
  capabilities.mjs +2, design doc §4.3/§4.4 + §5 overturn note + §10 live-machine use cases, MAPPING two
  cards, README 0.3.2, tests/esg.md 6 faces, site `_params.mjs` +2 commands. Acceptance: offline pytest +8
  (path-segment mirroring / closed-interval paging / bare-scan wall / two-call envelope / 18-column row
  projection / EUTL cadence split); one live shot per face as acceptance.

- 2026-10-29 (entry 36; backfill from the !125 wave-batch merge era — that batch's changelog entry was never
  recorded, this batch fills it in): **0.3.1 healthcare openFDA query-face expansion batch Wave 10b (+7 faces
  born flat, 58→65 faces)** — `fda_drug_approvals` (drugsfda 29,420: company key sponsor_name — the
  applicant_name documentation illusion overturned via `_exists_`) / `fda_drug_catalog` (ndc 138k+, updated
  daily; the dead NSDE path merged in — /drug/nsde.json returns Cannot GET) / `fda_orangebook` (48,865:
  company key lives in the inner products[].application_full_name) / `fda_device_510k` (176,466) /
  `fda_device_pma` (12,896) / `fda_device_registrations` (336,946, quarterly; the search fields all live in
  the registration.* namespace — nine consecutive top-field 404s ≠ a dead endpoint) /
  `fda_device_classification` (dictionary face, no default sort, pinned to null). **keyword case-sensitive
  anchor-value trap**: sponsor_name only hits with the archived fully-uppercase form (TEVA), and .exact is
  dead for that field — probe anchor values must copy the row's original value form (tests/healthcare.md §3).
  Three PII slots dropped (510k contact person name / pma ao_statement long text / registrations
  us_agent+official_correspondent). Acceptance: offline 453 tests + 65 subtests; targeted re-verification of
  all seven faces green.

- 2026-10-29 (entry 35): **0.3.0 procurement domain established as an axis (seventh domain, 56→58 faces) +
  0.2.x compatibility debt cleared (verb layer / frozen aliases / sugar parameters all removed — the "removed
  in 0.3.0" contract honored)** — ① **procurement package established** `sdk/python/agentdata/procurement/`
  (faces/cli + pncp/secop two providers, born flat: no verb layer, no sugar, no frozen aliases; design card
  [procurement-thirdparty-api-design.md](procurement-thirdparty-api-design.md), selection source of truth
  api-expansion-roadmap P0, both pieces keyless, probe tmp/probe-procurement-face/): `pncp_contracts` (Brazil
  nationwide procurement contract window PNCP `/api/consulta/v1/contratos` — federal + state + municipal,
  three jurisdictions, one portal; 175,533 contracts measured in the 2026-09 single-month window;
  data_inicial/data_final (both YYYYMMDD and YY-MM-DD accepted) / pagina (500 per page) / cnpj_orgao under
  their original names; **a self-made tamanhoPagina value returns 400 — do not use it** (the spec has the
  parameter, but inventing a value is a 400 — the default 500 just works; the face does not expose it); PF
  individual-supplier rows have CPF + person name set to None + `fornecedorMascarado:true` (PII red line); TTL
  7d, 1rps) + `secop_contracts` (Colombia SECOP II electronic contracts, datos.gov.co Socrata `jbjy-vk9h` —
  5,665,176 contracts in the full database; `where` = the raw SoQL `$where` passed through verbatim (same
  pattern as the dgcomp raw-DSL precedent) / limit 1-500 politeness level / offset paging (**Socrata echoes no
  total** — no fake total) / order does not accept NULLS syntax; individual-document-type (CC etc.) supplier
  rows masked the same way; TTL 24h, 1rps). The two-sided keys (buyer CNPJ/NIT × supplier CNPJ/NIT/CC) join
  directly with the company-domain registries (RFB bulk line / RUES face); transfer ruling protected from
  relitigation: TED/FTS/CF/UNGM/CanadaBuys stay in the company domain without duplicate faces, COMPRASMX SPA
  gap deferred. ② **Removal list**: the verb layer resolve/related/fulltext/trials/label/evidence (including
  `_related_legal`/`_related_esg` and the deprecated patcher); frozen aliases `csl_screening`→`csl_screening_list`,
  `grants`→`research`; 18 sugar/legacy-alias parameters (16 `[sugar-coat · deprecated]` + 2 `--query` aliases)
  — the original-name channel is the sole entry point. Retained: unmarked legacy sugar in esg/legal (eiti
  `--name`/`--eiti-id`, dgcomp `--name`/`--instrument`, sipri `--supplier`/`--recipient`) and the gb_fts/gb_cf
  `--name` client-side filter (§8 living contract). Registration: §9.6 +2 procurement rows + the header column
  changed to "removed", command-naming §9 +2, capabilities.mjs +2 (seven domains, 58 faces), MAPPING +2 cards + removal settlement, README 0.3.0 (seven-domain 58-face command index + sugar examples switched to the
  original-name channel), 13 stale examples across six domain design cards rewritten in sync (the
  test_face_docs_coverage gate checks each one), tests/procurement.md domain doc newly established.
  Acceptance: offline 440 tests all green (verb tests repointed at removal anchors + flat-equivalence
  carriers); one live shot per face (pncp 2026-09 window / secop MINISTERIO where).

- 2026-10-29 (entry 34): **0.2.11 legal domain +UK CMA two faces (54→56 faces, born flat; gov.uk
  search/content APIs keyless, probed and anchored live 2026-10-29 at tmp/probe-cma-face/)** — ①
  `uk_cma_cases` (case-base search: `--q` case name/description keyword under its original name goes straight
  in, `--count` politeness level 1-100 (**no upstream wall** — count=1000 measured returning the full 1000
  rows; the wall is the local politeness level, not an upstream clamp), `--start` offset paging; with q
  defaulted, enumerating the full base yields ~2,591 live cases; filter_format=cma_case is a fixed semantic
  parameter of the face, not a user parameter; case name = the parties' "A / B" form, which itself makes this
  a party-search face). ② `uk_cma_case` (single-case full record: content_id = UUID stable key (nexfibre case
  6757eb5e-…); change_history evolution stream runs **new→old** ([0] = most recent, last = First published — a
  reading-order trap); attachments = direct links to the decision/notice PDF family (18 for nexfibre);
  body_html = case-page summary; a whole pasted base_path is auto-stripped of its prefix). Two traps recorded:
  the search row's `_id` ≡ base_path, **not a UUID** (the UUID lives only in the content API — the row mapping
  does not pass itself off as content_id); gov.uk **parameter minimalism** (the organisations/order
  combination returns 422 — the face accepts only q/count/start and does not expand; expanding parameters
  requires live probing per combination). Registration: §9.6 +2 rows, command-naming §9 53-54,
  capabilities.mjs +2 (legal 10→12), design doc §10 +2 use cases, MAPPING two cards, README 0.2.11,
  tests/legal.md +2 anchors. **Settled in the same batch: the US CBP CROSS candidate face is not established**
  (2026-10-20 recipe measured keyless direct access → from 2026-10-27 /api/search requires the browser-minted
  `X-ReCAPTCHA-Token` + `X-ReCAPTCHA-Action: cross_public_search` header pair (forensics from the new Angular
  bundle's recaptchaService; stat/lastupdate and app-config remain ungated, 222,144 live rows) — rejected by
  real-time-face admission gate ②'s automation wall, downgraded to watch; the research doc customs-rulings.md
  records the regime change). Acceptance: offline pytest all green (newly pinned test_uk_cma.py); one live
  shot per face (cases q=google 24 cases / case nexfibre full record).

- 2026-10-28 (entry 33): **0.2.10 healthcare openFDA query-face expansion batch (Wave 10 first four faces,
  50→54 faces; 2026-10-28 user ruling: "complete the openFDA family on query faces")** — all four faces **born
  flat** (only search/limit/skip/sort under upstream names, zero sugar, zero deprecation debt):
  `fda_drug_recalls` (drug/enforcement 18,010 rows: recalling_firm.exact + event_id stable key linking to the
  bulk events line; the drug line has no separate recall endpoint) / `fda_device_recalls` (device/recall, the
  **RES system**, 59,618 rows: firm_fei_number + k_numbers as the hub; two separate systems from the bulk
  device/enforcement press-release face, with RES as the current standard including Ongoing; the
  additional_info_contact PII slot is not returned) / `fda_food_recalls` (food/enforcement 29,485 rows, same
  schema) / `fda_crl_letters` (transparency/crl 458 rows: company_name search = the approval-negative-events
  line; the company_rep + approver_name person-name dual slots and text OCR are not returned — PII red line
  aligned with the PhilGEPS precedent). Same-family contract reuses shortages: zero-hit 404 = empty-set
  envelope, not cached / limit 1-1000 hard wall / search mandatory, a local wall / default sort overridable.
  Registration: §9.6 +4 rows, command-naming §9 49-52, capabilities.mjs +4, design doc §4.11 (reverted at the
  MR !116 spot to prevent conflict, carried by this batch), MAPPING four cards, README 0.2.10. In-batch fix:
  limit=0 was swallowed by `or` into the default — now explicitly rejected (caught by a test). Acceptance:
  offline 407 tests green (+19: PII-slot-drop assertions / gates / 404 not cached / quartet replayable / CLI
  registration); one live shot per face following the shortages pattern.

- 2026-10-27 (entry 32): **0.2.6 per-domain repackaging (purely mechanical migration; command
  faces/envelope/cache/rate limiting unchanged)** — the flat `agentdata/providers/` directory split into six
  domain packages: `agentdata/<domain>/<provider>.py`, one file per source (healthcare 9 / company 10 / esg 2
  / legal 8 / research 8 / security 2; `kev.py`→`security/cisa_kev.py` normalized in passing under the
  filename = id convention, the `provider["id"]` string untouched). `_Domain` in `client.py` split per domain
  into faces mixins (`<domain>/faces.py`, assembled via six-class MRO; guards like `_hc_only` move with their
  domain; no `__init__`, globally unique method names = guardrail pin); **the frozen verb faces
  (resolve/evidence/trials/label/related/fulltext/search/read + the csl_screening alias) stay on the root
  class** (removed together with the verb layer in 0.3.0); `cli.py` split per domain into `register(v, g)` +
  the `FLAT` dispatch table (833→201 lines; the root keeps shared pieces + verb dispatch + the grants alias +
  search/read). Guardrail `tests/test_domain_layout.py`: anchored on capabilities.mjs registration rows (a
  provider must live in the row's declared domain package + filename = id with underscores + `provider["id"]`
  consistent + no orphans in either direction + providers/ stays dead) + no collisions among faces mixins +
  offline class-attribute reconciliation of the 50 flat faces + FLAT key-set reconciliation across six
  domains. Three helpers `resolve_execution`/`enrich_source`/`_tty_tag` moved to `transport.py` (re-exported
  under their client-facing names). Motivation (user ruling + codex consultation converged): the directory
  structure mirrors parallel-modification boundaries — a new face or source fix within a domain touches only
  that domain's files, and the two hotspots client.py at 2,919 lines / cli.py at 833 lines stop being dragged
  into every domain batch. Acceptance: offline 371 tests green, wheel-install smoke 50/50 faces + CLI seven
  subcommands; acceptance-gate full log tmp/sdk020/verify-0.2.6-r2.log (main 74/78 + semantic 63/63, no code
  regression — 2 BLOCK = lda.gov upstream 403, 2 WARN = FTS gateway timeout, both environmental; the r1 log
  retained as case law for a stale probe anchor: the frozen 0.2.0 short names correctly rejected by argparse
  in 25 cases, the anchor since aligned with the current two-segment long names). The branch was originally
  based on 84bd3ca; after !105 merged into main it was rebased and absorbed (research/security domain exe
  registration + rate reconciliation landed in the new paths via rename detection), and the rebuilt wheel
  smoke-re-verified 7/7 exe + version-line reconciliation.

- 2026-10-27 (entry 31): **§9.6 and capabilities.mjs registration convention flipped to flat main faces (user
  ruling A)** — previously the table body registered existing faces under verb rows (a bookkeeping choice of
  "the flat command and the verb row are the same op, no separate row"), so a reader saw the resolve/related
  verb layer as the design, misaligned with the main faces since 0.2.0 (42→50 flat commands). Flip: in the
  §9.6 table, the "capability" column of all 50 rows switched to flat command names + a new "old verb face
  (frozen for compatibility → removed in 0.3.0)" comparison column (the two splits, parent/uk_political_funds,
  each noted as merged faces; the 16 born-flat faces annotated); `capabilities.mjs` CAPABILITIES synchronized
  to 50 rows of flat names + a `legacy` field (15 faces have no legacy; csl_screening_list carries the 0.1.16
  old-name frozen alias); the post-table flat-panel popup note rewritten as a short lineage note. **Zero code
  changes** (the verb compatibility layer still removed in 0.3.0 as planned). The site/docs-app capability
  matrix is absorbed automatically when regenerated from the snapshot source of truth.

- 2026-10-27 (entry 30): **0.2.5 rate-limit compliance fix (no command-face changes) — the rate-limit census
  newly established as [rate-limits.md](rate-limits.md) (per-source evidence grading A/B/C of upstream
  official limits + reconciliation against our own settings; the six research new sources' own settings
  registered in §3, official-page evidence pending) surfaced two places where our settings exceeded the
  upstream published limits, deliberately tightened**: ① `lda` 0.5 rps/burst 2 → **14/60 rps/burst 1**
  (hugging the ToS anonymous tier's 15/min line — the quota-semantics general formula `burst+rps×W`:
  1+14=15≤15, effective throughput 30/min→14/min; the `capabilities.mjs` snapshot synchronized 0.5→0.23 rps);
  ② `nih_reporter` burst 5 → **1** (the official "no more than one per second" = spacing semantics, adjacent
  intervals ≥1s; the old burst=5 fired a full bucket's consecutive shots at the first instant, a violation;
  the provider-level declaration holds for both the projects/publications faces). Added
  `sdk/python/tests/test_rate_compliance.py`: a virtual clock (`transport.time` stand-in) drives TokenBucket
  to verify the sliding-window general formula + three layers of live-declaration invariants pins (any
  declaration drift turns red). Design ruling v1.0 (self-review + codex R2 adversarial review, 9 accepted / 3
  rejected) and the 0.2.6 quota mechanism batch (CourtListener 30/day provisional, env dual knobs, limit
  machine-readable declaration as the sole config source) are in that doc's §7. Number-collision note: this
  batch was originally 0.2.4 and yielded to the same-day research domain batch (d2af49e). Acceptance
  discipline recorded in the same batch: lda.gov Akamai returns empty-body 403 to this egress (from
  2026-10-27, both direct and via proxy) — timing closely follows the 0.2.3 over-speed level (0.5 rps = 2× the
  anonymous tier) and two full acceptance-gate rounds; acceptance switched to **one live shot per face, the
  gate run once with the full log landed and not rerun** (recorded in rate-limits.md §5).

- 2026-10-26 (entry 29): **0.2.4 research domain established as an axis — grants→research rename + 8 new faces
  (42→50 faces, MR !101)**. The rename carried over `nsf_awards`/`nih_reporter_projects` (the old name grants
  = CLI hidden alias group + Client attribute, dual-track frozen until 0.3.0, envelopes always returning the
  canonical name, following the csl_screening precedent); the nih-reporter source moved home from healthcare
  to research (registry + README domain line). All eight new faces keyless, live-probed:
  `nih_reporter_publications` (funding↔paper bridge: criteria recognizes only pmids/appl_ids as the sole two
  keys, everything else silently ignored = an 8.3M dump; closed key set + at-least-one-parameter wall) /
  `openalex_works` + `openalex_institutions` (institution candidates do not auto-take the first hit = explicit
  ROR disambiguation, select forcibly merges core fields, per-page≤200) / `crossref_works` (award_number
  depends on funder) / `gtr_projects` (s≥10, q mandatory) / `icite_pubs` (**the real path is
  icite.od.nih.gov/api/pubs?pmids=**, the documented path api.ncbi…/ihdb/pubs/v3 is 404;
  cited_by/cited_by_clin are dimension-reduced counts of pmid arrays) / `biorxiv_details` (messages
  count-string normalization, has_more judged conservatively at the boundary) / `opencitations_citations`
  (COCI silently ignores limit; no fake paging). Registration inventory (done in full in this batch): §9.6
  table 2 rows renamed with notes + 8 new rows, flat-panel popup column 42→50, command-naming.md §9
  synchronized, capabilities.mjs snapshot +8 rows (the 2 grants rows from batch 28 synchronized to research),
  domain doc research.md + design doc renamed via git mv, MAPPING §research ten cards. Acceptance: offline 364
  tests green (research+security 39), CLI live fire + frozen-alias dual-track green, check-domains 76 sources
  / 7 domains.

- 2026-10-26 (entry 28): **0.2.2/0.2.3 five-new-face registration settlement (three cross-cutting spots
  back-registered)** — after !95 (grants/security domains established +4 faces) / !96 (legal +courtlistener)
  merged to main, the domain docs and SDK README had been updated with their batches, but three cross-cutting
  registrations were missed: this document's §9.6 table +5 rows (`nsf_awards`/`nih_reporter_projects`/`osv_vulns`/`cisa_kev_catalog`/`courtlistener_opinions_search`,
  all flat-command rows) and the flat-panel popup column 37→42; the [command-naming.md](command-naming.md) §9
  table +5 rows (36-40, all "added (born flat)", including the §8 frozen note about nih search's simplified
  tail); the `service/shared/gateway/capabilities.mjs` snapshot +5 rows (capability = flat command name,
  2026-10-23 ruling; rate/ttl reconciled against the Python provider declarations meta-023). The site/docs-app
  capability matrix is absorbed automatically the next time it regenerates from the snapshot source of truth —
  not hand-copied.

- 2026-10-26 (entry 27): **Node thirdparty twin layer withdrawn; real-time queries converge on the Python
  single stack (user ruling)** — the consumer inventory settled it: the Node layer's only consumers =
  `service/cli.mjs` + 13 test files (a self-referential loop); the public gateway `service/http.mjs` connects
  only to the corpus bridge, and `harvest/` references it zero times — no external users. Two dual-stack
  divergences (0.1.6 behavior; the 0.2.1 naming batch's names drifted the very day it merged) falsified the
  maintainability of the "dual stacks do not diverge" red line — the red line treated the symptom; two
  implementations were the root cause. Withdrawn: `service/<4 domains>/thirdparty/`, `service/cli.mjs`,
  `service/shared/thirdparty/`, 13 Node thirdparty test files (`service/healthcare/free-snapshot.json` is a
  gateway free-layer data file, retained). `service/` converged to the corpus service surface (`http.mjs` +
  `shared/gateway/`); the CLI unified as `agentdata`; future HTTP/MCP serving of real-time queries wraps
  client.py in a thin shell — no second implementation. Synchronized: §9.5/§9.6 switched to single-stack + the
  0.2.1 names (37 faces), command-naming.md applicable lines, the company-api.md CLI example, withdrawal notes
  in four design docs, and .gitignore dropped the thirdparty.db line (the Node sqlite cache died with the
  layer).

- 2026-10-26 (entry 26): **§9.6 gains two Wave 8 capabilities `legal ecfr_search` / `ecfr_titles` (eCFR, the
  codified current state of US federal regulation; both stacks landed the same day, agentdata 0.1.17) — the
  second born-flat case**. eCFR = the official daily-updated consolidated edition of the CFR ("where the
  current provisions are"), forming a paired two-face set with Wave 3's `legal fulltext` (Federal Register =
  "what changed each day"): FR is the daily publication stream; eCFR is the codified current state. First-hand
  probe shape (tmp/probe-ecfr/, first probed 2026-10-26): ①
  `GET /api/search/v1/results?query=&per_page=&page=` **recognizes only query/per_page/page** —
  limit/max_results/agencies each get a 400 "Found unpermitted parameter" self-exposure (the error body is the
  documentation, same as the TED 1833-field case); page=3 verified as truly bound via the meta.current_page
  echo + total_pages self-consistency. ② A hit row is **section-level current state**, not a plain document:
  seven-level code coordinates hierarchy{title,chapter,part,subpart,section,appendix} + headings in named
  form; starts_on~ends_on = that version's effective window (section-level change semantics; meta.description
  says so itself — "Changes to sections matching…"); headings/excerpt carry `<strong>` highlight markup —
  excerpt kept as-is (HTML face), stripped clean at the evidence citation layer. ③ `titles.json` is a 50-title
  catalog carrying up_to_date_as_of, the whole-library daily refresh watermark (measured T-2); **reserved
  titles have null there — check for null and skip, don't compare sizes** (a max() direct-compare TypeError
  trap). ④ Both faces 24h TTL (code-updates-daily cadence), politeness level 0.5 rps. Acceptance: offline Node
  108 pass (Wave 8 +6) / Python 190 OK (+7); CLI live fire green on both stacks (asbestos 1,436 section hits,
  page 1/718; 50 titles / 49 current; usage gate; cache second hop from_cache=true). Details:
  [legal-thirdparty-api-design.md](legal-thirdparty-api-design.md) §4.12, research doc
  [ecfr](../research/domain-data-source-research/legal/ecfr.md) (absorbed on first probe; the doc's
  disposition line updated in the same batch).

- 2026-10-23 (entry 25): **§9.6 gains the first Wave 7 capability `legal csl_screening` (US consolidated
  screening list; both stacks landed the same day, agentdata 0.1.16) — this SDK's first flat command (with the
  verb layer abolished, new capabilities are born flat)**. Same-day user ruling: "the resolve/related verb
  layer is meaningless; `<domain> <specific API>` connects directly": new capabilities no longer enter the
  verb closed set; the capability registration is the flat name; the existing verb faces
  (resolve/evidence/trials/label/related/fulltext) migrate wholesale to flat as a separate project (mirroring
  the healthcare 0.2.0 remediation scheduling method). The capability itself: the US CSL single CSV
  (data.trade.gov, keyless, 16.8MB; 12 list families — SDN 19,457 / EL 3,419 / DPL 1,596 / ITAR 801 / SSI 286,
  etc., ~26k rows) is **fetched whole, cached 24h, then scanned locally over the full list** — the upstream
  search.trade.gov search face demands a key (excluded under keyless-only), so local filtering = the keyless
  equivalent of a screening face without quota; name substring matching hits both the name and alt_names
  surfaces (matched_on/matched_value echo the hit surface), source = list-family substring filter, type =
  Entity|Individual|Vessel|Aircraft (EL/ACN rows may have empty type); **zero hits = a legitimate negative
  screening answer** (stated in reason); total_matched exact over the local full set + scanned_rows audit echo
  (live list 26,173 rows, official rolling updates). First use of the Node `commands` flat table (cli.mjs
  dual-table dispatch: commands|verbs) + the Python `_Domain.csl_screening` flat method (cli subcommand
  `legal csl_screening`). Acceptance: offline Node 102 pass (Wave 7 +6) / Python 183 OK (+8); CLI live fire
  green on both stacks (VTB BANK 15 consecutive hits / negative Zijin / usage gate / domain gate). Details:
  [legal-api.md](legal-api.md) + changelog, [legal-thirdparty-api-design.md](legal-thirdparty-api-design.md)
  §4.11, research doc [sanctions-cluster](../research/domain-data-source-research/legal/sanctions-cluster.md).

- 2026-10-23 (entry 24): **§9.6 gains two Wave 6 capabilities `healthcare related kind=artg_register` /
  `mis_manufacturers` (Australian TGA eBS public face; both stacks landed the same day, agentdata 0.1.15)** —
  the ARTG drug/device register, 97,988 rows of products × **Sponsor company edge** (the Australian market
  authorization holder) + the MIS Australian manufacturer license register, 444 Licence×Manufacturer rows.
  First-hand probe shape (tmp/probe-wave5/tga/): ① the search face is a Domino `SearchView` **HTML surface** (`outputformat=json`
  not recognized) — **core gained an `accept:'text'` op channel** (a 2xx HTML body is the expected payload,
  not a WAF challenge; all three paths — fetch/urllib/curl on both stacks — return full text, and the provider
  layer parses it itself), the first HTML-face provider; a quoted Query phrase = exact (Sun Pharma ANZ
  measured 100/100 all hits), bare words = AND across all fields; the leading sort-icon td is not a data
  column and must be stripped (first-version column-misalignment lesson); Count=100/page, Start=skip for
  continuation. ② The enumeration face `?ReadViewEntries&outputformat=json` (raw bulk line: Count≤15000,
  100k→500 OOM) serves whole-register collection; the MIS state column's real name is **SiteState** (the
  portal config's ColTitles saying State is a false face — column names go by the viewentry @name). ③ Host
  split: ebs.tga.gov.au fully open, www.tga.gov.au dead from this egress — gating is by host, not by domain
  (the Nth case). Acceptance: offline Node 96 pass (Wave 6 +6) / Python 175 OK (+13); CLI live fire green on
  both stacks (sponsor/query/state three usages + kind closed set). Details:
  [healthcare-api.md](healthcare-api.md) §6.1 + changelog,
  [healthcare-thirdparty-api-design.md](healthcare-thirdparty-api-design.md) §4.10, research doc
  [au-tga-artg](../research/domain-data-source-research/healthcare/au-tga-artg.md) (doc 86).

- 2026-10-23 (entry 23): **§9.6 gains the first Wave 5 capability `healthcare related kind=drug_shortages`
  (openFDA drug shortage face; both stacks landed the same day, agentdata 0.1.14)** — manufacturer/drug
  name/status → FDA shortage record rows (a supply-risk event stream: pipeline × safety × supply converging on
  three faces). First-hand probe shape (tmp/probe-wave5/ds-*.json): the search face's three segments combine
  with AND (manufacturer via the normalization-layer exact phrase `openfda.manufacturer_name.exact:"…"` / drug
  name as a `generic_name:"…"` phrase / `status:` with the measured enumeration Current|Resolved|To Be
  Discontinued); **zero hits = HTTP 404 `No matches found!` is a legitimate answer** (openFDA convention) —
  the op `notFound:[404]` hands off to `upstream_not_found`, converted to an empty set at this layer (notFound
  is not cached; meta is minted on the spot, preserving from_cache semantics); limit cap 100,
  `sort=update_date:desc`; both company-edge columns kept (`company_name` the shortage-list registrant +
  `manufacturers` the openFDA normalized manufacturer, possibly inconsistent). **The openFDA deferral ruling
  does not apply** (the 2026-10-16 deferral covers only the locally ingested FAERS/MAUDE faces; shortages is
  an event-stream face not harvested locally — the §9.6 note rewritten in the same batch). Also probed and
  confirmed ungated doc-only faces in the same batch: SBTi three xlsx (climate-targets research doc), UN
  Comtrade preview (trade-flows doc candidate), NADAC (data.medicaid.gov DKAN); CURIA/Akamai gating, two
  negatives recorded. Acceptance: offline Node 90 pass (Wave 5 +5) / Python 137 pass (+10); two real defects
  fixed in-batch: the `_related_legal` KINDS closed-set string had drug_shortages mixed in (the legal domain
  wrongly collected it), and the healthcare-related parser-layer tests built on an obsolete premise were
  voided in favor of a client-layer closed set. Details: [healthcare-api.md](healthcare-api.md) §6.1 +
  changelog, [healthcare-thirdparty-api-design.md](healthcare-thirdparty-api-design.md) §4.9.

- 2026-10-23 (entry 22): **§9.6 gains four Wave 4 capabilities (company-domain EU/UK procurement + VAT faces;
  both stacks landed the same day, agentdata 0.1.13)** — the user named six sources for evaluation
  (TED/FTS/CF/VIES/Comext/CH bulk); four landed: ① `resolve kind=vat` (VIES official VAT validation; INVALID =
  a legitimate answer, not an error; masked name/address `---` normalized to null; EL passed through, not GR;
  TTL 7 days). ② `related kind=eu_tenders` (TED v3 expert search **overturned** — the old 429/key-required
  verdict applies only to the old face; POST-only, fields must be eForms enums, no leading wildcards, language
  dictionary flattened; TTL 24h). ③ `related kind=uk_tenders` (Find a Tender, the OCDS above-threshold face;
  dates must be full ISO timestamps, auto-completed by the SDK; no name-search parameter → always fetch the
  full 100-row page and match both sides; TTL 24h). ④ `related kind=uk_cf_tenders` (Contracts Finder, the OCDS
  below-threshold face; the real working face is `/Published/Notices/OCDS/Search` — the bare path 404s, it is
  not a block; defaults to the last-7-days window; GB-COH/GB-CFS dual keys; TTL 24h). Two evaluated sources
  recorded as not blocked: Comext (macro aggregation with no entity key → trade-flows research doc, doc-only)
  and the CH bulk API face (key-required → excluded under keyless-only; the bulk-file face unaffected).
  Acceptance: offline Node 85 pass (Wave 4 +10) / Python 127 pass (+13), verify gate 38 main checks + 35
  semantic probes; capabilities.mjs 28 rows (the Wave 3 five rows back-filled). Details:
  [company-thirdparty-api-design.md](company-thirdparty-api-design.md) §4.12, [company-api.md](company-api.md)
  changelog (entry 7).

- 2026-10-23 (entry 21): **§9.6 back-registers five Wave 3 capabilities (four domains each showing its face;
  both stacks landed the same day, agentdata 0.1.12)** — a face-filling batch driven by the competitor domain
  inventory (1stauthor, 30 datasets in seven groups): ① `esg resolve kind=trace_owner` +
  `related kind=trace_sources` (Climate TRACE v7: `owners?name=` yields E-key candidates → `sources?ownerIds=`
  gives facility-level tCO2e; complementary to EUTL — TRACE for global point sources, EUTL as the EU legal
  instrument; v7's openapi.json serves YAML, don't json.load it; v6 assets already cut). ②
  `healthcare resolve kind=mesh_term` (MeSH controlled vocabulary: **the search parameter is label** — passing
  term/descriptor both earn a bare 400; synonyms pool at the preferred position + qualifiers as sub-anchors,
  annual releases, 30-day TTL). ③ `company resolve kind=ror` (ROR v2: **the top-level name/country are dead**
  — display name from names[ror_display], country via locations; the single-record endpoint returns a bare
  record that must be wrapped in items; the parent edge comes out directly = the research world's GLEIF
  counterpart). ④ `legal fulltext` (**this domain's first fulltext**, the Federal Register 1994+ daily
  publication stream; document_number as the stable key, single-record raw_text_url for the corpus bulk line;
  dates passed as a pair — a lone end silently stops working, same disease as EDGAR FTS). Acceptance: offline
  Node 48 pass (+7) / Python 135 OK (+9), 25 live probes all green (+4: ROR name search + id record, MeSH, FR
  fulltext, TRACE two-hop chain). The domain-code closed set unchanged — ROR/MeSH land inside the existing
  company/healthcare domains; new verticals like CVE/OSV/NHTSA/eCFR go through the research docs, not
  established as projects.

- 2026-10-22 (entry 20): **P1-1/P1-2 absorbed (the in-flight cm-esglegal patches merged into the mainline,
  agentdata 0.1.11, both stacks fixed)** — ① **P1-1 fix (company resolve cik)**: the business address gains
  **code/readable-name dual slots side by side** — `state_or_country` (code: CA/P7, with the foreign-state
  semantics of foreignStateTerritory sharing the slot) + `state_or_country_name` (readable name:
  stateOrCountryDescription, ASML P7→Netherlands; foreign rows fall back to country=United Kingdom); the live
  errata patch's terms across three entities: the `country` key genuinely exists (Shell actual value United
  Kingdom/countryCode X0), so the esglegal draft's "countryCode always null, drop country" does not hold —
  **country retained**. Added `filings_total` (recent always truncated at ~1000 + files[].filingCount for
  historical paging; the two numbers must not be mixed). ② **P1-2 fix (healthcare device_eu)**:
  `manufacturerStatus` is a `{code}` object — both stacks' tails uniformly accept both shapes (object/bare
  string), and `manufacturer.status` now shows `active`; fixtures trued to the live machine (the old canned
  bare-string shape had kept the always-null bug's tests green), with the tail's two shapes entering the
  offline dual tests. ③ The verify.py cik probe upgraded to dual-slot dual assertions. Acceptance: Node
  69/0/2, Py 126 OK/21 skip, verify 28/28 + semantic 20/20. Details:
  [healthcare-thirdparty-api-design.md](healthcare-thirdparty-api-design.md) §4.8,
  [company-api.md](company-api.md) changelog (entry 5).

- 2026-10-22 (entry 19): **Audit batch D #20 (healthcare device_eu, EUDAMED, agentdata 0.1.10, batch D
  finale)** — ① **P1-2 in-flight record**: upstream `manufacturerStatus` is a
  `{code:"refdata.actor-status.active"}` object (two real rows, Corin/Boston Scientific, both this shape),
  which both stacks read bare into null — the patch lives on the cm-esglegal worktree; this batch does not fix
  it twice, it heals on merge. ② **P3-23 (live-sample DI drift)**: the doc-and-probe sample DI
  `00889024163300` (Zimmer CLS® MIS) **has been delisted from the EUDAMED catalog** (both fetches empty + the
  tradeName face proving the catalog alive) — the SDK behaves correctly (an honest structured not_found); the
  real damage is to the live probes and example cards: verify.py's two probes + both READMEs + the site
  example card, three places, switched to the durable DI `00191506004682` (WATCHMAN FLX™, Boston Scientific,
  class-iii, EU authorized representative IE-AR). ③ Settled: the empty-page envelope's degenerate shape (`size:0`+`pageable:"INSTANCE"`
  vs non-empty `size:5`); value domains deviceStatusType=on-the-market / riskClass i-iii /
  actor-status.active; seven unmapped keys recorded; the cold 54s/hot 11.5s latency re-verified as holding;
  the empty-page account-discard mechanism (0.1.8) re-verified in place. Details:
  [healthcare-thirdparty-api-design.md](healthcare-thirdparty-api-design.md) §4.8.

- 2026-10-22 (entry 18): **Audit batch D #19 (healthcare device_di, AccessGUDID, agentdata 0.1.10, both stacks
  fixed)** — ① **P2-12 fix**: v2 carries the upstream's 2021-07 deprecation notice (claiming removal after
  2022-12-31, unenforced for four years past due, still 200) while **the v3 family is live** →
  endpoint/reason/evidence URL migrated to v3 on both stacks (same DI 10198459305313 field-by-field diff,
  values all identical; v3 only adds the three gmdnTerms keys; 404 shape/WAF behavior the same; v3
  additionally accepts `udi=`/`record_key=` parameters, recorded). ② The 0.1.7 field-name fixes
  (MRISafetyStatus/deviceRecordStatus) re-verified on both v2/v3; the top-level `productCodes` bare-array
  strong shape (five fields) vs the `device.productCodes.fdaProductCode` weak shape, guarded against mixed
  reading. ③ Value domains settled: MRISafetyStatus is a phrase domain (the documentation's example body "MR
  Conditional"); deviceRecordStatus on the lookup face is always Published; the DI `00000000000000` is a real
  Leica record — do not treat it as a 404 stub. Pure mapping split out as `card_from_upstream` (Node 70 tests,
  Py golden 28 tests); the verify live probe moved to the v3 URL. Details:
  [healthcare-thirdparty-api-design.md](healthcare-thirdparty-api-design.md) §4.4.

- 2026-10-22 (entry 17): **Audit batch D #18 (healthcare trials, CT.gov v2, agentdata 0.1.10, pure
  adjudication, no code defects)** — six faces re-verified, all green: `countTotal=true` → totalCount with
  visible truncation, the existing behavior in place; `AREA[OverallStatus]` case-insensitive
  (completed/COMPLETED hit identically); `designModule.phases` entirely absent for non-phased studies (960
  observational rows) → phase null, honest; pageSize truly capped at 1000 (1001 silently clamped +
  nextPageToken unconsumed); `startDateStruct.type` {ACTUAL,ESTIMATED} and partial dates passed through raw,
  recorded, not mapped; the zero-hit sponsor exact-match hint (FIX-3) re-verified in place. Details:
  [healthcare-thirdparty-api-design.md](healthcare-thirdparty-api-design.md) §4.7.

- 2026-10-22 (entry 16): **Audit batch D #17 (healthcare label, DailyMed, agentdata 0.1.10, both stacks
  fixed)** — ① **P2-11 fix**: `metadata.total_elements`, the full-set count (atorvastatin 406), was entirely
  dropped by the old face, and the reason "N documents hit" passed off the in-page row count as the total
  (same shape as P1-3) → `total` surfaced + reason reworded to "T documents hit, returning the first N" with
  both numbers. ② **P3-22 fix**: `published_date` is 'MMM dd, yyyy' ('Oct 19, 2026'), not ISO, and was laid
  down raw (same family as batch C #10's MDY) → normalized via `usDateToIso`. ③ Value domains settled:
  pagesize truly capped at 100 (1000 silently clamped back to 100); zero hits = total_elements 0 + data[] → ok + empty set; the metadata paging empties are the string 'null', not JSON null (unconsumed, recorded as a
  guard). Pure mappings split out as `rowFromUpstream`/`usDateToIso` (Node 67, Py golden 28). verify live
  probe on total. Details: [healthcare-thirdparty-api-design.md](healthcare-thirdparty-api-design.md) §4.6.

- 2026-10-22 (entry 15): **Audit batch D #16 (healthcare evidence, Europe PMC, agentdata 0.1.10, both stacks
  fixed)** — ① **P2-10 fix**: `url` recognized only pmid → **PMC-only rows (pmcid set, pmid null; AstraZeneca
  has 187) and PPR preprint rows all null, breaking the evidence chain's "source"** — reconciled against the
  core `fullTextUrlList` self-description to fix the official shapes: pmcid rows =
  `europepmc.org/articles/{pmcid}` (MED/PMC same form), PPR = `article/PPR/{id}`, **PAT patents have no EPMC
  page** (upstream only gives SureChembl/EPO external links) → honest null. ② **P3-21**: on PMC-only new
  records `pubYear` can be null while `firstPublicationDate` has a value → year fallback. ③ Value domains
  settled: pageSize truly capped at **1-1000** (1001 → an errCode-404-shaped error; our politeness level is
  50, truncation made visible via hitCount); zero hits = hitCount 0 + result[] → ok + empty set, re-verified
  in place. Pure mapping split out as `rowFromUpstream` (Node 66/66, Py golden 27/27). verify live probe on
  articles/{pmcid}. Details: [healthcare-thirdparty-api-design.md](healthcare-thirdparty-api-design.md) §4.2.

- 2026-10-22 (entry 14): **Audit batch D opens (Batch D healthcare #14/#15, RxNav two faces, agentdata 0.1.10,
  both stacks fixed)** — ① **P3-18 fix**: `properties.synonym` is often an **empty string, not null** (Lipitor
  153165 synonym:""), and `?? null` cannot keep the empty string from being laid down raw for the user — empty
  strings normalized to null (second case of the batch C #11 EDGAR empty-string disease). ② **P3-19 fix**:
  `tty` (concept level: BN = brand name / IN = ingredient name) and `suppress` (a quality flag) were unmapped
  — tty enters the drug_name card + reason carries a level tag ("brand-name level / ingredient-name level"). ③
  **ATC attaches only at the ingredient-name level, settled** (the core of #15): Lipitor 153165 (BN) querying
  ATC returns `{}` with the whole propConceptGroup absent, while atorvastatin 83367 (IN) yields C10AA05 — when
  a brand-name hit goes through `resolve kind=atc` and comes back empty, the reason carries the "drop to the
  ingredient-name level and query again" hint instead of a bare empty; an empty set = an honest answer,
  semantics unchanged. ④ Re-verified in place: zero hits `idGroup:{}` → the honest `upstream_not_found` path,
  multi-hit all_matches, and the division of labor between the singular `property` and plural `properties`
  ops. Pure mappings split out as `cardFromProps`/`atcFromUpstream` (Node 65/65, Py golden 26/26). verify live
  probe on tty. Details: [healthcare-thirdparty-api-design.md](healthcare-thirdparty-api-design.md) §4.1.

- 2026-10-22 (entry 13): **Audit batch C #13 (company related fed_awards, USAspending, agentdata 0.1.10, both
  stacks fixed, batch C closed)** — ① **P3-17 fix**: `total_estimate` renamed `page_metadata` — that upstream
  field **has no total** (only the hasNext/last_record_* paging cursors; the endpoint gives no count), so the
  old name was a bad check; visible truncation now goes through `has_more` (hasNext), with reason appending
  "(more available)". ② **Window semantics settled**: `time_period` = the award period **overlapping** the
  window (the FY2021 window measured as returning cross-window multi-year contracts starting 2018), not
  "starting within the window" — docs notes amended (the example-card data was already live evidence of this
  semantics). ③ Re-verified in place: the recipient_search_text array shape (the 422 lesson), both-end
  completion and date_range echo, and contract types A/B/C/D; the autocomplete uei/duns always-null
  re-verified as holding (the new key recipient_level unmapped). Pure mapping split out as
  `awardsFromUpstream` (Node 21/21, Py 36). verify live probe on has_more. Details:
  [company-thirdparty-api-design.md](company-thirdparty-api-design.md) §4.3.

- 2026-10-22 (entry 12): **Audit batch C #12 (company fulltext, EDGAR FTS, agentdata 0.1.10, both stacks
  fixed)** — ① **Three re-verified**: both-end date completion (0.1.4), the `total_relation` gte truncation
  marker, and the `limit_applied` echo (0.1.9) all in place with correct semantics; the upstream default page
  size 100 (the response's `query` echoing `"size":100`) aligns with our clamp. ② **P3-16 fix**: `company`
  laid down the upstream `display_names[0]` parenthetical-tail noise raw (`"Texas Mineral Resources Corp.  (TMRC)  (CIK 0001445942)"`
  — double spaces + a CIK tail duplicating the card's `cik` field side by side) → tail stripped to the clean
  legal name (mid-string parentheses, e.g. former names, untouched); the docs example card switched to the
  clean name in sync. ③ The doc_url construction measured 200 reachable (CIK de-zeroed + adsh de-hyphenated +
  the filename after the `_id` colon). Pure function `cleanDisplayName` split out, offline-testable on both
  stacks (Node 20/20, Py 36). verify live probe on the doc_url structure.

- 2026-10-22 (entry 11): **Audit batch C #11 (company resolve cik, EDGAR submissions, agentdata 0.1.10, both
  stacks fixed)** — ① **P2-9 fix**: business-address state-key erratum (upstream is `stateOrCountry`; the old
  read of `state` was always null; the foreign-state semantics of `foreignStateTerritory` share the slot,
  Shell plc=DC). ② **P3-15 fix**: the `ein 000000000` foreign-owned sentinel → null; empty-string value
  domains on the person face normalized to null. ③ Value domains settled: `entityType` has two values
  {operating, other} (a natural person = other); `fiscalYearEnd` in MMDD format. Pure mapping split out for
  offline testing (Node 19/19, Py 35); verify live probe. Details: [company-api.md](company-api.md) changelog
  (entry 4).

- 2026-10-22 (entry 10): **Audit batch C #10 (company resolve cert, FDIC BankFind, agentdata 0.1.10, both
  stacks fixed)** — ① **Three value domains settled**: null-valued fields are omitted entirely by the upstream
  (absence and null are indistinguishable); **active rows carry the `ENDEFYMD='12/31/9999'` sentinel** (laid
  down raw = every live row marked with a 9999 end); all dates are MDY strings (`03/10/2023`, easily misread
  across locales). ② **P3-14 fix**: the institution card lacked `established_date`/`end_date` — both stacks
  added the three date columns (FIELDS extended with ESTYMD/ENDEFYMD) + `mdyToIso` normalization + the pure
  mapping `institutionFromUpstream` (8-key card, sentinel→null; the ENDEFYMD reading =
  failure/withdrawal-from-insurance/M&A exit all take the same path, SVB=2023-03-10); reason appends the end
  date for already-concluded rows. ③ The docs-site cert example card switched to real values (BofA established
  1904-10-17); verify live probe; offline dual tests +1 each (Node 18/18, Py 34). Details:
  [company-thirdparty-api-design.md](company-thirdparty-api-design.md) §4.4.

- 2026-10-21 (entry 9): **Audit batch C #9 (company related parent, GLEIF control chains, agentdata 0.1.10,
  both stacks fixed)** — ① **Three value states settled**: the parent relationship has three shapes (a real
  parent company via `lei-records` / **self-reported no-parent = reporting-exceptions** / absent; the
  direct-children/isins relationships also surfaced, unimplemented). ② **P1-4 fix**: the old include= route
  laid a reporting-exception id (`LEI|7|<sha>|DIRECT_ACCOUNTING_CONSOLIDATION_PARENT|`) before the user as an
  LEI (Equinor real damage confirmed; `direct_parent.lei` and reason both hit; both stacks had the disease) —
  rerouted to the dedicated endpoints `/lei-records/{lei}/direct-parent|ultimate-parent` (each returning the
  parent's full card; no parent 404 → honest null), and the N+1 follow-up lookups disappeared (3 calls → 2);
  Node split out the pure mapping `parentCardFromUpstream`. ③ docs-site parent notes/boundary updated
  (dedicated endpoints come out directly; self-reported no-parent → honest null); verify live probe; offline
  dual tests rewritten for the reroute +1 each. Details:
  [company-thirdparty-api-design.md](company-thirdparty-api-design.md) §4.1.

- 2026-10-21 (entry 8): **Audit batch C #8 (company resolve name, GLEIF name reverse lookup, agentdata 0.1.9,
  both stacks fixed)** — ① **Matching semantics settled**: `filter[entity.legalName]` is **token-level
  matching, not substring containment** ("Fond" 3,498 hits vs "ond" only 4; word order irrelevant; diacritics
  folded; %/_ are wildcards within a token) — a different gate from EITI's substring LIKE; the docs faces
  write them separately. ② **P3-12 fix**: page[size] truly caps at **200** (live probe 201→400, 200 fully
  returned) — the former clamp of 100 plus the CLI help's "true limit 100" was a misrecord (the eiti `_size`
  misrecord being the same lesion, second case); both stacks re-clamped to 200 + CLI help corrected; **Node
  gained the `limit_applied` echo** (Python already had it; the dual-stack divergence closed). ③ docs-site
  resolve-name gained the token semantics/wildcards/200 cap, the example gained limit_applied; verify live
  probe. Offline dual tests +1 each (Node 15/15, Py 32 pass).

- 2026-10-21 (entry 7): **Audit batch C opens (Batch C company face #7, GLEIF resolve lei, agentdata 0.1.9,
  both stacks fixed)** — ① **P2-8 fix**: `registration.last_update` used to read the upstream-nonexistent
  `lastUpdate` key → always null (the real key is `lastUpdateDate`; EQUINOR ASA's actual value
  2026-09-16T13:20:00Z as proof; the field on all 3.46M LEI cards was 100% affected); fixed on both stacks,
  with Node splitting out the pure mapping `cardFromUpstream` for offline testing (Py/Node +1 test each). ②
  Value domains live-probed (filter-total probes): `entity.status` two values, `registration.status` six
  values (TRANSFERRED illegal), `entity.category` four values; a live example of one card with two readings:
  Equinor Fond (registration=LAPSED / entity=ACTIVE). ③ The docs-site resolve-lei example gained a
  `last_update` real-value row, and notes gained one line, "entity_status is the operating-status reading vs
  registration.status the issuance-status reading"; verify live probe "last_update not null". Probes:
  tmp/probe-agentdata-sdk/batch-c/. Details:
  [company-thirdparty-api-design.md](company-thirdparty-api-design.md) §4.1; audit ledger AUDIT-LEDGER.md
  batch C.

- 2026-10-21 (entry 6): **Audit batch B closes (Batch B esg two faces, EITI Datasette, agentdata 0.1.9, both
  stacks fixed)** — ① **P1-3 fix**: the `esg related eiti_payments` reason used to pass off the in-page sum as
  the company total (Equinor's full set 358 rows ≈ $128.7B; a 50-row page covers only 14%, scaling with limit
  up to 4,820× understatement), reworded to "N rows on this page / T rows upstream in total (USD ~$X is this
  page's subtotal, not the full set)" — T obtained via Datasette's official `_extra=count` as the unbounded
  total, **with count itself capping at 10,001** (flagged by the `count_truncated` bit, displayed as `>10000`);
  the resolve face synchronously echoes `total_matches` (candidate truncation made visible). ② Errata:
  **Datasette `_size` has no 100 cap** (the 0.1.8 "upstream true limit 100" was a misrecord; measured 11,000
  rows per call, delivered unclamped) — our politeness level moved to 1,000 with the `limit_applied` echo; the
  doc note "23% of rows have project level" was stale (Equinor slice measured 50.6%); "estma_id is Canadian
  companies only" inaccurate (90 reporting entities include foreign-funded enterprises operating in Canada);
  the companies face's `hq_country_name` fill rate is only 62/10,201. ③ Filled in: Python
  `esg resolve --limit` pass-through (Node already had it). Offline dual tests (Py/Node +1 each) + verify
  semantic probes ×2 ("this page's subtotal, not the full set", "22 matches upstream in total"), 28/28 main
  checks PASS (semantic 6/8; the only two FAILs = parallel-session P1-1/P1-2 patches not yet in main, known).
  Details: [esg-thirdparty-api-design.md](esg-thirdparty-api-design.md) §4.1; audit ledger AUDIT-LEDGER.md
  batch B.

- 2026-10-21 (entry 5): **Third-party wrapper fidelity audit opens (Batch A legal four faces + the limit
  contract foundation, agentdata 0.1.9, both stacks fixed)** — born of the "parameter deviates from upstream"
  defect class found by the CAPABILITIES-0.1.8 probes; established a three-layer reconciliation protocol
  (transport / parameter value domains / field mapping) and four gates (enum live-probing discipline /
  full-field truth-value assertions / upstream self-description reconciliation / visible truncation). Two
  landings this batch: ① **dgcomp `--instrument` closed set gained DMA** (P2-5): upstream distinct live-probed
  `{AT, M, SA, InstrumentDMA}` (2026-10-21) — the raw DMA value carries the `Instrument` prefix, and the
  closed set induced in 0.1.6 from first-seen samples had missed the entire Digital Markets Act category (55
  cases unfilterable); the alias `DMA` is now accepted and normalized into the term, the row-level
  `instrument` passes the upstream literal through + `instrument_kind` is a stable short code, and the
  closed-set comment carries the probe date. ② **The `limit_applied` visible-truncation baseline** (P3-7):
  eight silently-truncated faces — fulltext / eiti both faces / dgcomp / sipri / lda / ukec both faces — now
  echo the actually-applied page size; the numeric caps stay at each upstream's own true limit rather than
  being unified — only "truncation must be visible" is unified. The release-gate verify.py expanded to 26
  capability checks + 3 field-semantic assertions (live assertions such as DMA rows must contain the upstream
  literal InstrumentDMA), 27/27 PASS. Same day (entry 4), batch A closed: ③ us_lobbying passed reconciliation
  against the official OpenAPI self-description (/filings/ 35 filter parameters, the filing_type 57-value
  closed set, filing_year enumerated 1999–2026) — the name filter proven to be containment matching; the
  zero-hit hint went from the mislabeled "exact filter" to "containment match" (P3-11), and rows gained
  filing_type_display/termination_date; ④ uk_political_funds fixed **P2-7: loan rows have no LenderName key**
  (the counterparty is in LoanParticipantName, the type in LoanType) — before 0.1.9 the loan face's lender
  name was always null; ⑤ arms_trade upstream revived (the earlier TCP-death verdict was an intermittent
  fault); the docs example switched to a real live positive, Soviet Union→Angola, with zh/en excerpts added; ⑥
  the documentation-conformance inventory ran all 18 runnable examples one by one — fixed
  `company resolve --kind name --limit` (docs ahead of implementation, CLI rejected it) and added
  tests/test_docs_conformance.py as a gate. verify.py expanded to 28 items + 6 semantic probes (live
  assertions such as lda containment match / ukec loan counterparty name / sipri historical rows), 27/28 PASS
  (the only FAIL = EUDAMED P1-2, parallel patch not yet in main, known). Details:
  [legal-thirdparty-api-design.md](legal-thirdparty-api-design.md) §4.1–§4.4/§8; audit ledger AUDIT-LEDGER.md.

- 2026-10-21 (entry 4): **§9.6 back-registers two Wave 2 capabilities (healthcare + company; both stacks
  landed the same day, agentdata 0.1.8)** — `healthcare resolve kind=device_eu` (EUDAMED EU device master:
  manufacturer SRN + EU authorized-representative SRN, both sides; the SPA endpoint's admission gate — three
  criteria met + one-vote veto + an exit mechanism — codified with the case, stability observed at two points
  2026-10-17/10-20) and `company resolve kind=cik` (SEC EDGAR submissions: CIK→registered-entity identity
  card, same source as edgar-fts but a different face). **Cache primitives extended**: `cacheDelete`/`cacheKeyFor`
  on both stacks (key construction exported to prevent drift) — born of the EUDAMED empty-page
  poisoned-account damage (the upstream occasionally returns a 200 with an entire empty page, which was cached
  as authoritative for 7 days producing false negatives; the fix = the provider, on seeing empty, discards the
  cached account and refetches once; an empty set is never a cache authority); the Python CLI error envelope's
  `request_id:null` gained a real value (matching Node's dual-state outflow). The version number jumped
  0.1.5→0.1.8 in three steps: 0.1.6 (esg/legal twin !69) and 0.1.7 (version-line unification) merged first, so
  the number was taken in sequence. Details: [healthcare-api.md](healthcare-api.md) §6.1 /
  [company-api.md](company-api.md) §8.

- 2026-10-21 (entry 3): **Python SDK 0.1.7 version-line unification (the 0.1.5 fixes absorbed into the 0.1.6
  capability faces; both stacks fixed)** — WorkBuddy live testing found that 0.1.6 (esg/legal twin) was built
  off main and lacked the parallel verification batch's 0.1.5 wheel fixes, forking the two envs (default =
  0.1.6 missing fixes / smoke = 0.1.5 missing esg/legal). 0.1.7 absorbed both strands: ① `daterange` local
  validation (`fulltext`/`fed_awards` reversed/illegal date ranges intercepted locally as usage_error — the
  upstream raises no error, it just silently returns wrong results: EDGAR reversed returns total 0,
  USAspending reversed returns **out-of-window data**); ② GUDID v2 live-tested field names `MRISafetyStatus`/`deviceRecordStatus`
  (old names silently null). **The Node side got the same fixes in the same batch** (the shared
  `service/shared/thirdparty/daterange.mjs` + the `gudid.mjs` field names — the 0.1.5 fixes had owed the Node
  twin side all along; this time the dual stacks did not diverge). Regression: Python 98 tests + Node
  thirdparty three suites 21 tests all green + release gate verify.py 22/23 PASS (the only FAIL = SIPRI
  upstream down, the SDK correctly reporting upstream_unavailable); the 0.1.7 wheel installed into both
  WorkBuddy envs.

- 2026-10-20 (entry 2): **§9.6 back-registers the esg/legal Wave 1 six capabilities + Python SDK 0.1.6
  dual-stack closure** — esg `resolve kind=eiti_name`/`related kind=eiti_payments` (the EITI
  extractive-payments face, Datasette magic-parameter filtering); legal `related kind=eu_competition` (DG COMP
  75,220 cases) / `us_lobbying` (LDA client/registrant both sides) / `uk_political_funds` (UK EC donations +
  loans, missing parameters auto-completed to prevent Total=-1 fake success) / `arms_trade` (SIPRI country
  face). The Node baseline landed first (MR !67); the Python externally-authoritative implementation was
  ported in the same batch (agentdata 0.1.6: transport gained the **form channel, extension ④** — the POST
  body is a single-field multipart with an embedded JSON blob, control parameters ride the query string;
  dgcomp the first user); **channel gating splits by client stack**: lda.gov/ukec are gated on the Node side's
  undici and must go through curl, while Python urllib measured 200 direct from this machine — transport
  declarations are verified live per stack, do not copy across stacks. Offline 94 tests all green + five live
  probes (all five sources keyless) verified; the 0.1.5 number segment left for the parallel fix batch.
  Details: [legal-thirdparty-api-design.md](legal-thirdparty-api-design.md) /
  [esg-thirdparty-api-design.md](esg-thirdparty-api-design.md).

- 2026-10-20 (entry 2): **WorkBuddy live-testing, three fixes (both stacks fixed, agentdata 0.1.4)** — ①
  `fulltext` single-end date silently ignored (P1): the EDGAR FTS upstream applies the range only when both
  startdt/enddt are given; a lone end is silently ignored with `ok:true` and no signal whatsoever (signature
  values: total pinned at 10000 + `relation:"gte"` + out-of-window file_date) — changed so that either end
  being given triggers completion (missing startdt completed with the coverage start 2001-01-01, missing enddt
  with the current day), with rows echoing `date_range`, the actually-applied interval, and the
  `total_relation` truncation marker; ② `related kind=fed_awards` gained the `date_range` echo in the same
  batch (completion already existed; the missing echo was the same-shaped hazard); ③ the Python CLI's global
  options "between domain and verb" were silently swallowed by argparse subparser defaults (a 0.1.1 leftover)
  — `_leaf_globals` switched to `argparse.SUPPRESS` + `getattr` merging; ④ `trials` zero-hit sponsor lookups
  gained an exact-match hint (AREA[LeadSponsorName] matches exactly; querying the short form against the full
  form returns 0, indistinguishable from "truly no trials"). The same EDGAR single-end bug was fixed on the
  Node side in the same batch (no dual-stack divergence); regression vectors entered the tests on both stacks
  (Python: completion three states / envelope echo / CLI three positions / zero-hit hint + Node: dateWindow).

- 2026-10-20: **§8.1 keyless trial layer landed (the competitor's free tier aligned on all four items, closing
  the effort)** — the public gateway gained `GET /v1/{domain}/facets` and `GET /v1/{domain}/free_samples`
  PAT-exempt: a static single-file snapshot (facets+samples atomic, per batch), redaction boundary = tier1,
  low-cardinality facet selection, no rate limiting (static, zero cost); healthcare's first snapshot landed
  with the batch (853,448-row base); company's empty database hard-refused a fake snapshot (to be generated
  after promote). Loader layer `free-layer.mjs` + generator `gen-free-snapshot.mjs` + integration regression
  (four keyless vectors + corpus verbs still 401 + snapshot writes no internal paths). With this, the
  competitor's free tier (/domains, /{domain}, /facets, free_samples) is fully aligned on all four items.

- 2026-10-19 (entry 3): **§9.6 back-registers the company Wave 1 five capabilities + Python SDK 0.1.3
  dual-stack closure** — `resolve kind=name/cert` (GLEIF name candidate reverse lookup / FDIC CERT→institution
  card), `related kind=parent/fed_awards` (GLEIF control chains / USAspending federal awards), `fulltext`
  (EDGAR FTS 2001+). The Node baseline had landed with the company doc's Wave 1 (this table missed registering
  it that day; back-filled here); the Python externally-authoritative implementation was ported in the same
  batch (agentdata 0.1.3: transport gained POST-read semantics — declaration-based idempotency; the curl
  channel has no JSON-body face, so POST+curl is pre-intercepted as usage_error, USAspending the first user),
  with offline 60 tests all green + six live probes (four sources keyless) verified. The domain capability
  registration is detailed in [company-api.md](company-api.md) §8.

- 2026-10-16 (entry 2): **§9.6 healthcare Wave 1 three capabilities landed** (user-ruling scope: openFDA
  deferred — FAERS/MAUDE already ingested locally; everything else taken) — `resolve kind=atc` (the rxnav
  property face, permanent TTL), `trials` (ctgov v2 API, 7 days), and `label` (dailymed SPL search, 7 days),
  both stacks (Python externally authoritative + Node baseline), live-tested into the table; the RxNav
  interaction API is offline (404; an honest negative result does not enter the capability axis).
  §9.1/§9.2/§9.3 upstream names and the provider enumeration synchronized.

- 2026-10-16: **Added §9 third-party real-time queries (enrichment capability axis, cross-domain contract)**
  (codex, two rounds of adversarial review converged + user ruling: "users don't notice the third party /
  users query locally, the rate limiting is their own") — ① §1 gained the narrowing ruling: the three verbs'
  scope of applicability formally limited to the **in-repo corpus query model**; resolve/evidence are a domain
  capability axis, not a fourth/fifth verb, and do not map back onto corpus retrieval semantics; ② §9.2
  execution-location dichotomy `local|hosted` (local = keyless sunk into the SDK, executing on the spot on the
  user's machine, **the rate limiting is the user's own**, default locked to the most polite level, adjustable
  only downward; hosted = central key, executed by our proxy, never shipped down to the SDK) + the
  `execution:"local"|"hosted"|"auto"` parameter and the no-silent-rerouting rule for auto; ③ §9.3 row shape
  split along the axis: corpus rows' `backend:"db"|"staging"` unchanged, enrichment rows
  `source={provider, execution, from_cache, observed_at|fetched_at}` — **cache is not a backend** (`backend:"cache"`
  abolished), cache TTL declaration-based; ④ §9.4's four error codes entered the §8.3 closed set (`thirdparty_upstream_unavailable`
  502 / `thirdparty_rate_limited` **503**, not 429 — 429 always reserved for our own bucket /
  `capability_unavailable` 503 / `resolve_kind_unknown` 400); ⑤ §9.5 `request_id` entered the contract,
  latency_ms diagnostic-only optional, single authoritative implementation (Phase 1 Node internal baseline →
  Phase 2 Python externally authoritative, real-transport verification as the acceptance bar); ⑥ §9.6
  capability registration snapshot (healthcare three providers P0/P1 ✅ + company GLEIF P1 pending). The former
  §9-§12 (ask/subscription/versioning/doc publishing) shifted down to §10-§13. The Node SDK envelope switched
  to the new shape the same day (service/).

- 2026-10-14 (entry 3): **Added §7 domain structure and regulatory regime partition** — the three-type
  criteria (multi-regime / multi-country / single-region), by schema consistency rather than source count; the
  URL conventions for multi-regime partitions (side mandatory + deliberate asymmetric sub-resources +
  cross-side alignment not bypassing the ceiling); every side must carry compliance_envelope (healthcare §2.1
  as the first example, CN/US/cross). The former §7-§11 shifted down to §8-§12. The registry.json `partition`
  field awaits later addition per domain (not in this commit).

- 2026-10-14 (entry 2): **Design completion (user ruling: design + docs first, implementation pending
  review)** — added §8 P2 HTTP contract (endpoints/response envelope/error-code closed set/authentication), §9
  ask design boundary (LLM confined to the rewriting layer), §10 subscription delivery, §11 versioning and
  compatibility policy, §12 API documentation publishing (docs-as-code + VitePress/Starlight/Redoc selection,
  closed-source SaaS rejected); §5's P1 marker updated to the "local, pending review" reality (MR23 closed,
  branch `feat/domain-api-p1` retained).

- 2026-10-14: P1 CLI landed. Engine + company (full db functionality) / healthcare (staging-scan) dual-domain
  adapters; db gained qualification/doc hot-path indexes; the "in-spec means filterable" closed-set 400 gate
  took effect.

- 2026-10-13: Document established. codex/agy, two rounds of adversarial review converged: three verbs as the
  sole operation model (screening/notices as search modes + HTTP aliases), T1 carrying short evidence anchors,
  six-state matching + coverage_assertion, the country split, --filter-json as the sole authoritative DSL
  entry point.

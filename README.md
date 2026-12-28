# agentdata

[![PyPI](https://img.shields.io/pypi/v/agentdata)](https://pypi.org/project/agentdata/)
[![License](https://img.shields.io/badge/license-Apache--2.0-blue)](https://github.com/dicaria/agentdata/blob/main/LICENSE)
[![Python](https://img.shields.io/badge/python-3.10%2B-blue)](https://www.python.org)
[![MCP](https://img.shields.io/badge/MCP-server-blue)](#install)
[![Commands](https://img.shields.io/badge/546_commands-10_domains-teal)](https://github.com/dicaria/agentdata/blob/main/docs/domains/api.md)

**One MCP server over 546 public datasets — company registries, sanctions
lists, procurement awards, drug approvals — with no API keys and no accounts.**

Government data holds the decisive facts about companies, but it is scattered
across 294 public APIs, each with its own pagination, rate limits, and
undocumented quirks. **agentdata puts 546 of those datasets behind one MCP
server**: a pure-standard-library Python package across 40 jurisdictions. Every
upstream gotcha we hit live is already pinned — politeness, rate limiting, and
caching are built in.

## Install (one line, one MCP entry)

```bash
claude mcp add agentdata -- uvx agentdata
```

Bare `agentdata` starts the MCP server (stdio) — that is the package's primary
surface. Claude Desktop / Cursor / Windsurf: one JSON block, same command.
Python must be reachable via [uv](https://docs.astral.sh/uv/) (uv downloads a
managed Python if missing). Prefer pip? `pip install agentdata` then run
`agentdata-mcp`.

The server exposes eleven tools: ten domain tools (`agentdata_company`,
`agentdata_healthcare`, … — each takes an `op` plus parameters) and
`agentdata_capabilities` (lists every op and its exact parameter names). Set
`AGENTDATA_API_KEY` (a dicaria-issued token) to unlock the hosted corpus tools.

## Two execution planes

| Plane | Where it runs | Credentials | Cost |
|---|---|---|---|
| **Enrichment** (546 faces) | Locally — your machine calls the public government / open-data APIs directly; our cloud is never in the path | none | free |
| **Corpus** (hosted) | dicaria-hosted service — the data exists nowhere else as an API; we ETL it from bulk archives into a queryable corpus | dicaria-issued token | per service agreement |

Enrichment is the bulk of the catalog: no configuration, no keys, no account.
Corpus tools appear automatically when `AGENTDATA_API_KEY` is set — contact
**contact@dicaria.com** for a token.

## Install the Python library (for scripts and pipelines)

The same package is a zero-dependency library if you drive data from code
instead of an agent:

```bash
python -m pip install agentdata
```

Pin the release: `pip install agentdata==0.3.128`. Install from a release
tarball, from git, or track the latest release:

```bash
python -m pip install https://github.com/dicaria/agentdata/archive/refs/tags/v0.3.128.tar.gz
python -m pip install git+https://github.com/dicaria/agentdata.git@v0.3.128
python -m pip install --force-reinstall https://github.com/dicaria/agentdata/releases/latest/download/agentdata-latest.tar.gz
```

## What can you ask it?

Operations follow `<domain> <source>_<dataset>` — one op per upstream dataset,
parameters kept under their upstream names. Through the MCP server every row
below is one tool call: `agentdata_<domain>` with
`op="<source>_<dataset>"` and the op's parameters. From Python the same call is
`c.<domain>.<op>(…)`.

| Question | Commands |
|---|---|
| Is this company sanctioned? | `legal csl_screening_list` · `legal co_sic_sanctions` · `legal wb_debarred_firms` · `legal ca_sema_sanctions` · `legal ru_cbr_warning_list` |
| Do consumers complain about this company? | `legal cfpb_complaints` · `legal cfpb_suggest_company` · `legal br_bacen_complaints` |
| Who owns or controls it? | `company gleif_direct_parent` · `company no_brreg_roller` · `company fr_recherche_search` |
| Did it win public contracts? | `procurement br_pncp_contracts` · `procurement ungm_contract_awards` · `procurement wb_procnotices` |
| Is its drug or device approved — or recalled? | `healthcare fda_drug_approvals` · `healthcare gb_mhra_alerts` · `healthcare fda_drug_recalls` |
| What does this facility or fleet emit? | `esg climatetrace_sources` · `transportation thetis_mrv_datasets` · `transportation paris_mou_detentions` |
| Which aircraft does this registration mark belong to? | `transportation ca_ccar_search` · `transportation ca_ccar_aircraft` |
| Pull a company card from a national registry | `company ch_zefix_firm` · `company co_rues_companies` · `company kr_hometax_biz_status` · `company kz_gbd_ul_companies` · `company cz_ares_ekonomicke_subjekty` · `company in_sebi_intermediaries` · `company tr_spk_listed` · `company tr_bddk_institutions` · `company ru_cbr_credit_orgs` · `company br_bacen_institutions` · `company br_bacen_branches` · `company br_bacen_domains` · `company br_bacen_dasfn` |
| Has its broker been expelled, or its regulator fined it? | `legal in_sebi_orders` · `company in_sebi_default_brokers` |
| Has the regulator fined it, banned it, or put it under a special regime? | `legal tr_spk_fines` · `legal tr_spk_bans` · `legal br_bacen_regimes` |
| How big is the country it operates in? | `economy wb_wdi_values` · `economy eurostat_table` · `economy fred_series` |
| Convert an EUR amount, or read a bilateral trade flow | `economy ecb_fx_rates` · `economy un_comtrade_trade` |

## Quick start

Through the MCP server the same calls are one tool invocation per row; the
block below drives the Python library directly (scripts and pipelines):

```python
from agentdata import Client

c = Client()  # zero config: enrichment commands work immediately

c.healthcare.fda_drug_recalls(search='recalling_firm.exact:"SV Labs Toronto Corporation"')
c.company.gleif_lei_records(lei="5493001KJTIIGC8Y1R12")           # LEI -> entity identity card (GLEIF)
c.company.ch_zefix_firm_search(name="siemens")                    # Swiss commercial registry (Zefix)
c.esg.climatetrace_sources(owner_ids="E100000001492", year=2023)  # owner -> facility-level emissions
c.transportation.paris_mou_inspections(period_min="01/12/2025", period_max="31/12/2025", ism_company_imo_number="0052193")  # port-state inspection flow by management company (Paris MoU; dd/mm/yyyy window up to 3 years)
c.legal.csl_screening_list(name="VTB BANK")                       # sanctions screening (US CSL)
c.research.openalex_works(search="vaccine", ror="01xdqrp08")
c.research.epmc_literature(query="transformer attention")  # Europe PMC literature w/ abstracts (resultType=core — lite has none)
c.procurement.br_pncp_contracts(data_inicial="20260901", data_final="20260930", pagina=1)
c.security.osv_vulns(package="lodash", ecosystem="npm", version="4.17.15")
c.economy.wb_wdi_values(country="CHN", indicator="NY.GDP.MKTP.CD", date="2020:2023")  # World Bank indicator values
c.economy.ecb_fx_rates(currency="USD", start="2026-10-01", end="2026-10-31")  # euro reference rate (1 EUR = X)
```

Corpus calls use the same shape with hosted credentials:

```python
c2 = Client(base_url="https://…", api_key="mk_live_…")  # PAT issued by dicaria
c2.company.read(id=1476, level="tier2")
```

## Show me a response

Real output of `agentdata healthcare rxnav_rxcui_by_name --name atorvastatin` —
every command returns this shape:

```json
{
  "ok": true,
  "domain": "healthcare",
  "tool": "rxnav_rxcui_by_name",
  "input": { "name": "atorvastatin" },
  "from_cache": false,
  "reason": "RxNav normalization: drug name 'atorvastatin' → RxCUI 83367 (ingredient level)",
  "result": {
    "rxcui": "83367",
    "normalized_name": "atorvastatin",
    "tty": "IN"
  },
  "evidence": [
    {
      "quote": "RxCUI 83367 = atorvastatin",
      "url": "https://rxnav.nlm.nih.gov/REST/rxcui/83367/properties.json"
    }
  ],
  "source": {
    "provider": "rxnav",
    "execution": "local",
    "observed_at": "2026-11-02T03:28:22.213Z"
  },
  "request_id": "3f343e2f-3b08-46e8-ac69-8ee05adce548",
  "jurisdiction": "US"
}
```

A plain-language `reason`, `evidence` rows with a checkable quote and source
URL, provenance in `source`, the issuing authority in `jurisdiction`, and a
`request_id` for support — your code parses one shape across all datasets.
Cached responses are identical, with `from_cache: true`.

## Why not just call the APIs yourself?

You can — and then you get to rediscover what is already pinned here:

- **Quirks are pre-solved, not rediscovered.** Every command encodes traps we
  hit against the live API: anti-forgery token dances, Socrata parameters that
  are silently ignored, registries that clamp your page size without an error.
- **One envelope across all 546 commands.** Query echo, `reason`, `evidence`,
  source metadata, `jurisdiction` — your code parses one shape.
- **Upstream parameter names, verbatim.** What the official API docs call a
  parameter is what the SDK takes — no invented vocabulary to unlearn.
- **Polite by default.** Per-source rate limits are enforced before every
  request ([rate-limits ledger](https://github.com/dicaria/agentdata/blob/main/docs/domains/rate-limits.md)),
  and a cache hit costs no rate budget.
- **Zero dependencies.** Python 3.10+ standard library only.

## Coverage

**546 datasets · 294 upstream providers · 40 jurisdictions:** US 116 · global 72 · UK 51 · EU 43 · Canada 33 · Germany 19 · Taiwan 15 · France 15 · Netherlands 12 · Brazil 10 · Japan 9 · Singapore 9 · Australia 9 · Switzerland 8 · Finland 8 · Sweden 12 · Hong Kong 7 · Korea 7 · Spain 6 · India 6 · Luxembourg 6 · Norway 13 · Turkey 6 · Ireland 11 · Italy 5 · New Zealand 5 · Austria 4 · Colombia 3 · Mexico 3 · Czechia 2 · Denmark 6 · Guernsey 2 · Russia 2 · Estonia 2 · Latvia 2 · Poland 2 · Ukraine 2 · Jersey 1 · Kazakhstan 1 · Belgium 1.

| Domain | Commands | Sources |
|---|---|---|
| `company` | 210 | GLEIF, SEC EDGAR (registry, full-text search, the XBRL structured-facts family, the filing-document body fetch & the holdings-disclosure trio: 13F institutional holdings, Form 4 insider transactions, Schedule 13D/G activist stakes), FDIC, USAspending, TED, VIES, UK Contracts Finder & FTS, Zefix (CH), Brreg (NO), YTJ (FI), recherche-entreprises (FR), RUES (CO), Hometax (KR), ROR, NZ Companies Office, ARES (CZ), GFSC (GG), JFSC (JE), GBD_UL (KZ), SEBI intermediaries (IN), SPK public-company register (TR), BDDK licensed institutions (TR), CBR credit institutions (RU), BACEN institutions, branches, verified domains & open-finance API directory (BR), federal insolvency announcements (DE), FSA licensed-institution registers (JP), CCAA restructuring roster (CA), CNMV supervised entities & BORME gazette (ES), data.gov.sg platform (SG), TDLR licenses (TX) & DOH credentials (WA), Chicago BACP business licenses, LA City business register, NYC DCWP licenses, ACPR Regafi financial-sector register (FR), J-PlatPat IP trio & KIPRIS patents (JP/KR), Unternehmensregister register search (DE), KAP members & disclosures (TR), OEPM BOPI gazette index (ES), INPI accounting ratios (FR), EIOPA IORP pension register (EU), BNDES financing operations (BR), NZX SSR listed/issuer/announcements trio (NZ), SIX official notices & detail (CH), Deutsche Börse T7 universe & Newsboard (DE), KRX Global universe & indices (KR), FCA data-API family: NSM search, Official List + daily activity, FIRDS instruments (GB), ESEF filings & facts (EU), the LSE exchange-universe family: sitemap universe, nrdp master, bond/security card, RIC bridge, FTSE index membership, fundamentals, issuer address & IR profile, RNS archive & full-text articles (GB), the TMX Canada family: directory prefix search + recent/delisted/suspended registers (www.tsx.com JSON) + the GraphQL gateway (company profile 41-field selection, short interest, insider ledger & aggregate, index constituents, WSH events, filings metadata, dividends, instrument search) (CA), the E23 short-selling/holdings vertical: FCA net-short publications (daily history xlsx, aggregated CSV pair, reportable list), AFM short positions + substantial holdings + directors' dealings, Central Bank of Ireland short positions, Norwegian SSR short positions (holder + aggregate), Danish FSA monthly short-position files (dk-ft, the first cross-domain id reuse), Finnish FIN-FSA short positions, Swedish FI.SE net-short register, SFC Hong Kong weekly aggregated shorts (GB/NL/IE/NO/DK/FI/SE/HK), the E24 TW dual-exchange family: the TWSE listed universe + the 25-year delisted register + the t187ap register set (profiles, director holdings, major shareholders, monthly revenue, dividends, financials, remuneration), TPEx OTC/emerging profiles + financials + director holdings + the all-market QFII foreign-holdings register, MOPS keyword company search + the today-only material-info stream (TW), the E25 SGX exchange-data family: the instrument register projected to the identity core (the META-LIE law — the envelope counter lies, the array is the truth), the 731-issuer corporate-information register, the code-bridge market metadata, and the financial-reports / corporate-actions / circulars document indexes (SG), the E26 LuxSE exchange-universe family: the four sitemap-family enumerations (indices 43 / issuers 6,342 / programmes 2,020 / securities 306,439 — sitemap-is-the-universe, --page zero-based wire mapping, totals counted per page) + the ld+json issuer & security detail cards with the camelCase-slug law and the LEI bridge (LU), the E27 SEC quarterly-bulk pair: the EDGAR full-index 13F filing roster + the DERA financial-statement data sets (US), the E30 CMS Open Payments sunshine-act register: DCAT catalog + company payment panel + physician-equity lane with the payer-filter wall (US), the E32 ATS hiring-footprint pair: Greenhouse job boards + Lever posting lists (whole board one call, board token = the company slug; GLOBAL) |
| `economy` | 57 | Macro indicators, official statistics, reference rates and the trade mirror — ABS/CBS/ONS/StatCan national statistics, Statistics Sweden and Statbank Norway (PxWebApi v2), Denmark's StatBank API and Ireland's CSO PxStat, the ECB Data API catalogue, Norges Bank's SDMX API, U.S. Treasury Fiscal Data, Statistics Belgium's open-data catalogue, ECB/FRED/BIS/IMF/OECD SDMX, Eurostat (+ Comext), GDELT, AEMO NEM price & demand, the Elexon BMRs dataset catalogue (84 keys), the Eurostat dataflow catalogue + metadata card and the OECD SDMX dataflow catalogue |
| `esg` | 25 | Facility-level emissions (Climate TRACE), payments to governments (EITI), the flood-monitoring station register, point weather forecasts, the Copernicus product catalogue, GB grid carbon intensity + generation mix (NESO), US watches/warnings + point forecasts + station observations (NWS) + GHCN daily climate summaries (NCEI), GBIF species / occurrence / dataset search (in-band licences), DWD open-data directories + federal-state climate averages |
| `healthcare` | 38 | US FDA approvals & recalls, ClinicalTrials.gov, RxNav, DailyMed, AccessGUDID, UK MHRA alerts, Health Canada DPD & MDALL, EUDAMED, RASFF & Safety Gate (EU), TGA (AU), Europe PMC, MeSH, US NPPES provider organizations, NAVII facility search (JP), CNES facility register (BR), EMA EPAR medicine cards (EU), Merck Manual lab reference ranges (US), NICE guidance chapter maps (UK), USPSTF graded recommendations (US) |
| `legal` | 96 | US consolidated screening list, eCFR, Federal Register, LDA filings, CourtListener, DG COMP, UK CMA cases, UK Electoral Commission, The Gazette, Irish Revenue defaulters, US OCC enforcement, TNA case law, SIPRI, SIC sanctions (CO), MDB debarment rosters (WB/AfDB/IDB), Canada SEMA, CFPB consumer complaints, SEBI enforcement orders (IN), SPK administrative fines & trading bans (TR), CBR illegal-finance warning register (RU), BACEN special regimes & complaint rankings (BR), RIS case law & consolidated federal law (AT), FERC eLibrary (US), French competition-authority fines (FR), Italian ARERA decisions (IT), CFTC enforcement actions (US), Irish lobbying register (IE), Estonian party-finance disclosures (EE), Ukrainian party-asset register (UA), CNBV sanctions & disciplined servants (MX), Rechtspraak case law (NL), KR statutes & court precedents, BOE gazette table of contents (ES), ASC enforcement & BCSC disciplined (CA), AMF sanctions & transactions (FR), CJEU case-law search (EU), KNAB party finance (LV), EFK party financings & FINMA enforcement news (CH), India Code (IN), Federal Register of Legislation (AU), CADE competition cases (BR), CBSA advance rulings (CA), Bundestag lobby register (DE), Danish FSA supervision archive, AGCM proceedings trio (IT), UOKiK decisions (PL), CBP CROSS rulings (US), administrative-courts judgment archives (FR), OCC EASearch enforcement database (US), ACM publications (NL), CNMV sanctions (ES), FSS sanctions (KR), JFTC decision database (JP), CCI antitrust orders & combinations registers (IN), ACCC actions feed (AU), NMW naming-scheme rounds & single-round dossiers (UK), CFTC RED List & reparation decisions (US), CFTC OGC opinions & adjudicatory orders (US), BIS Entity List + UVL/MEU screening (US), the UK legislation data format, the Swedish Riksdag SFS corpus, the German federal law bulk XML + index and the ASIC documents index |
| `procurement` | 16 | PNCP (BR), SECOP II (CO), UNGM, World Bank, New York Authorities / MTA / OGS (US), DOFFIN notices & notice cards (NO), Hilma notices (FI), BOAMP records & counts (FR), the Canada open-data procurement catalogue (CA), Contracts Finder keyword search, notice detail with the winners' Companies House numbers and OCDS releases (UK) |
| `research` | 26 | OpenAlex (works/institutions/sources), NIH RePORTER, NSF, Crossref, UKRI GtR, iCite, bioRxiv/medRxiv, OpenCitations, Europe PMC (literature search with abstracts, full-text section maps, citing lists), ar5iv arXiv full-text section maps, DataCite DOIs, DOAJ articles, Hugging Face daily papers, Unpaywall OA copies, EconStor OAI-PMH working-paper walker + record/PDF pointers, Crossref retraction lane (double-link DOI verdict + notice search), Stack Exchange advanced question search (300/day/IP shared pool; CC BY-SA per row), Wikidata entity cards (CC0 structured data), PubChem PUG-View compound slices (CID-addressed, public-domain computed blocks), EBI UniProtKB protein records (two lanes, CC BY 4.0) |
| `security` | 17 | CVE records (CVE.org AWG) + NVD search + CISA KEV + CISA ADP Vulnrichment (SSVC decisions, exploited stamps), OSV package queries, MITRE ATT&CK snapshots, ENISA EUVD, the GitHub Advisory Database (server-filtered, 60-req/h anonymous budget), and the national-CERT feed family — AT CERT.at, NL NCSC-NL index + advisories, SE CERT-SE, FR CERT-FR, EU CERT-EU, CA Cyber Centre archive, CH BACS warnings |
| `training` | 27 | Education, skills and qualifications as public reference data — the ESCO occupations/skills taxonomy (search + the 19-table bulk bundle), the O*NET occupational database (47 tables), France compétences' RNCP + Répertoire spécifique, Ofqual's Register of Regulated Qualifications (awarding organisations + qualifications), NCES IPEDS (institution directory, completions, CIP 2020 + the CIP→SOC crosswalk), the College Scorecard field-of-study outcomes and the DOL Registered Apprenticeship sponsor register (personal-contact columns withheld) — since 0.3.125 extended with Ofqual's unit table (305,132 units, the register's teaching granularity) and the qualification<->unit join; since 0.3.126 deepened with four more IPEDS complete-data files (admissions, institutional characteristics, student financial aid, graduation rates); since 0.3.127 with the U.S. Department of Education's DAPIP accreditation register (accredited institutions and their locations, accreditation records, accreditation actions, the recognized accrediting agencies — personal-contact columns withheld); since 0.3.124 the same domain code also carries the hosted training-content tools (`training.*` over MCP, RFC-004) |
| `transportation` | 34 | Canada TC civil aircraft register (CCAR) + DriveBC road events (Open511), EU Air Safety List, Paris MoU port-state control, THETIS-MRV (EU shipping), US FMCSA motor-carrier census + US DOT Socrata catalog/rows + NHTSA vPIC vehicle decoder and registers (VIN decode as a card or as rows, WMI cards, makes, models, manufacturer details, the variable dictionary and its values), TfL Unified API (line routes / road status / stop search), Fintraffic Digitraffic road/marine/rail (gzip-mandatory, weather v1 sunset 2027-04-13), NL NDW open-data index + the emission-zone map (the second human-use-API exception-law face) + the Dexter bicycle-count GIS |

## Full operation index

> **MCP is the interface (since 0.3.83):** the full operation catalog arrives
> as MCP tools — install once with `claude mcp add agentdata -- uvx agentdata`
> (`agentdata-mcp` is the same server for any other MCP client). Op names and
> parameters are identical across both surfaces; the shell form below is a
> deprecated compatibility surface slated for removal in 0.4.x. `agentdata
> token` and `agentdata capabilities` stay as setup/diagnostic utilities.

One operation per upstream dataset, parameters kept under their upstream
names — and 546 dataset operations in total. The block below is the complete
index, grouped by domain in `DOMAIN_ORDER` (the package's registration order,
the 0.3.10 ordering ruling); each line maps 1:1 to an MCP tool call
(`agentdata_<domain>` tool, `op` + `params`).

Two setup utilities sit outside the operation catalog: `agentdata capabilities`
(discovery, since 0.3.52 — renders the full face table offline; the MCP server
exposes the same catalog as the `agentdata_capabilities` tool) and the
`agentdata hub` family (PAT → short-lived subject JWT, see above).

Every JSON capabilities render carries a `catalog` watermark block (`sdk_version`,
face count, domain list, `scope`) — cite it whenever quoting a face count or
concluding "no such face"; a domain package that fails to import flips
`scope=partial` and names `missing_domains` instead of silently dropping faces.
`--query` free-text search covers face names/summaries/descriptions/jurisdictions
plus the curated aliases in `agentdata/_aliases.json` (translated and market-shorthand
names the English summaries lack; terms are AND-ed; intersects with `--domain-filter`;
not combinable with `--remote`), and a zero-hit answer returns a `zero_hits` block
naming the wheel's version and the query scope — an empty result is an evidenced
conclusion, not silence. A per-face machine catalog also ships inside the wheel as
`agentdata/faces.json`, stamped with that wheel's version: you read the catalog of
the version you installed, and when docs disagree with your install, your install
is behind — `pip install -U agentdata`.

```bash
agentdata capabilities --format md

# company (210)
agentdata company se_jobtech_jobsearch --q systemutvecklare --limit 3
agentdata company se_jobtech_ad --id 31854131
agentdata company ie_jobsireland_jobs --page 1
agentdata company ie_cro_companies --q "acme" --limit 5
agentdata company ie_jobsireland_job --id 31854131
agentdata company no_nav_arbeidsplassen_jobs --q utvikler
agentdata company sg_mycareersfuture_jobs --search engineer --limit 3
agentdata company gleif_lei_records --lei 5493001KJTIIGC8Y1R12
agentdata company gleif_lei_records_search --filter-entity-legal-name Nestle --filter-entity-jurisdiction CH --page-size 5
agentdata company gleif_direct_parent --lei 5493001KJTIIGC8Y1R12
agentdata company gleif_ultimate_parent --lei 5493001KJTIIGC8Y1R12
agentdata company greenhouse_jobs --board stripe
agentdata company lever_postings --company leverdemo
agentdata company eu_eiopa_iorps --limit 5
agentdata company fdic_failures --filters PSTALP:TX --limit 5
agentdata company fdic_financials --filters CERT:628 --sort-by REPDTE --sort-order desc
agentdata company fdic_history --filters CERT:628 --limit 3
agentdata company fdic_institutions --filters CERT:628
agentdata company fdic_locations --filters STALP:TX --limit 5
agentdata company us_sec_submissions --cik 320193
agentdata company us_sec_companyconcept --cik 320193 --concept RevenueFromContractWithCustomerExcludingAssessedTax
agentdata company us_sec_companyfacts --cik 320193
agentdata company us_sec_filing_document --cik 790526 --accession 0001683168-20-000837 --filename radnet_8k-ex9901.htm --text
agentdata company us_sec_frames --concept NetIncomeLoss --frame CY2024
agentdata company us_sec_tickers --ticker AAPL
agentdata company ror_organizations --query EMBL
agentdata company vies_vat --vat DE811907980
agentdata company us_oflc_disclosures --program LCA
agentdata company us_oflc_rows --file LCA_Disclosure_Data_FY2025_Q4.xlsx --limit 5
agentdata company usaspending_spending_by_award --recipient-search-text "Lockheed Martin" --start-date 2024-01-01 --end-date 2024-12-31 --limit 3
agentdata company ted_notices_search --query 'organisation-name-buyer=Siemens* AND organisation-country-buyer=DEU' --limit 5
agentdata company gb_fts_release_packages --name nhs --updated-from 2026-10-01 --updated-to 2026-10-27 --limit 5
agentdata company gb_contracts_finder_published_notices --name council --published-from 2026-10-20 --published-to 2026-10-27 --limit 5
agentdata company us_sec_fulltext_search --q "artificial intelligence" --forms 8-K --limit 5
agentdata company ch_zefix_firm_search --name "Nestle" --max-entries 3
agentdata company ch_zefix_firm --ehraid 347554
agentdata company no_brreg_enheter --navn equinor --size 2
agentdata company no_brreg_roller --organisasjonsnummer 923609016
agentdata company nzco_companies --q "air new zealand" --limit 15
agentdata company nzco_directors --company-number 104799
agentdata company fi_ytj_companies --name nokia
agentdata company fr_inpi_ratios --siren 844516393 --limit 5
agentdata company fr_inpi_ratios_sectors --classe-naf 1102 --exercice 2019
agentdata company fr_recherche_search --q danone
agentdata company fr_recherche_search --q "552032534" --per-page 25 --etat-administratif A
agentdata company fr_regafi_entities --q Lille --limit 3
agentdata company fr_regafi_entities --siren 265907741
agentdata company fr_regafi_authorisations --id-referentiel 79 --limit 3
agentdata company co_rues_companies --where "razon_social like '%BANCOL%'" --limit 5
agentdata company kr_hometax_biz_status --biz-no 124-81-00998
agentdata company kr_kipris_patents --q 삼성전자 --page-size 3
agentdata company kz_gbd_ul_companies --text "ВЕЛЛЕТ" --count 5
agentdata company cz_ares_ekonomicke_subjekty --ico 45274649
agentdata company cz_ares_ekonomicke_subjekty_vyhledat --obchodni-jmeno "ČEZ" --pocet 5
agentdata company gg_gfsc_registered_businesses --category accountant --limit 5
agentdata company gg_gfsc_regulated_entities --licence "Investment Licensee" --status active --limit 5
agentdata company je_jfsc_regulated_entities --keyword Barclays --page-size 5
agentdata company in_sebi_intermediaries --category sb_equity --search MOTILAL
agentdata company in_sebi_default_brokers
agentdata company tr_spk_listed --segment borsadisi --name AKSEL
agentdata company tr_spk_listed --mersis 0470003286100012
agentdata company ru_cbr_credit_orgs --name "ДЕМО" --status active --limit 5
agentdata company ru_cbr_credit_orgs --ogrn 1037700000001
agentdata company br_bacen_institutions --family banco --segmento múltiplo --limit 5
agentdata company br_bacen_branches --if-name CAIXA --uf SP --limit 5
agentdata company br_bacen_domains --tipo none --limit 5
agentdata company br_bacen_dasfn --api pix_saque --limit 5
agentdata company br_bndes_financiamento --name PETROBRAS --rows 5
agentdata company tr_bddk_institutions --category bankalar --limit 5
agentdata company tr_bddk_institutions --status exited --limit 5
agentdata company tr_kap_members --type IGS --state A
agentdata company tr_kap_disclosures --from 2026-11-01 --to 2026-11-10 --limit 5
agentdata company de_inso_search --state NW --date-from 2026-11-02 --date-to 2026-11-02 --limit 5
agentdata company de_inso_register_lookup --register-court "Düsseldorf" --register-type HRB --register-number 101036 --date-from 2026-11-02 --date-to 2026-11-02 --limit 5
agentdata company de_register_search --q "Siemens Energy AG"
agentdata company jp_fsa_licensed --category crypto_exchanges --limit 5
agentdata company jp_fsa_licensed --category trust_agents --name 北洋 --limit 5
agentdata company jp_design_search --q ソニー
agentdata company jp_patent_search --q ソニー --year 2024 --year-sign ">="
agentdata company jp_trademark_search --q ソニー
agentdata company ca_ccaa_records --province QC --limit 5
agentdata company ca_ccaa_records --name "MTE Logistix"
agentdata company ca_ccaa_records --monitor KPMG --province AB --limit 5
agentdata company es_borme_day --date 2026-11-04 --limit 5
agentdata company es_borme_day --date 2026-11-04 --kind A --limit 3
agentdata company es_borme_notice --id BORME-A-2026-181 --order 2
agentdata company es_borme_notice --id BORME-C-2026-5782
agentdata company es_cnmv_entities --category securities_firms --limit 5
agentdata company es_cnmv_entities --category securities_firms --nif A-83217281
agentdata company es_cnmv_entities --category eea_investment_firms_passport --name Goldman --limit 3
agentdata company es_oepm_bopi --tomo 1 --date 2026-11-04
agentdata company sg_datagovsg_datasets --limit 5
agentdata company sg_datagovsg_datasets --q ACRA --limit 5
agentdata company sg_datagovsg_dataset_download --id d_3f960c10fed6145404ca7b821f263b87
agentdata company sg_datagovsg_dataset_download --id d_b1d2b840ab9e993570c037b706b39bb8
agentdata company tx_tdlr_licenses --limit 3
agentdata company tx_tdlr_licenses --where "license_type='Cosmetology Operator' and business_county='TRAVIS'" --limit 3
agentdata company wa_doh_credentials --limit 3
agentdata company wa_doh_credentials --where "credentialtype='Physician And Surgeon License' and status='Active'" --limit 3
agentdata company workday_job --tenant capitalone.wd12 --path /job/Plano-TX/Associate--Tech-Operations---Knowledge-Management_R1008137-1
agentdata company workday_jobs --tenant capitalone.wd12 --q engineer --limit 5
agentdata company workday_sites --tenant toyota.wd503
agentdata company chi_bacp_licenses --where "license_description='Consumption on Premises - Incidental Activity' and license_status='AAI'" --limit 3
agentdata company lacity_registrations --where "naics like '7213%' and council_district='10'" --limit 3
agentdata company nyc_dcwp_licenses --where "business_category='Secondhand Dealer - General' and license_status='Active'" --limit 3
agentdata company ch_six_fqs_search --segment EQ --pagesize 5
agentdata company eu_euronext_instrument_search --q "air liquide"
agentdata company it_borsa_quote --isin IT0003132476
agentdata company jp_jpx_stock_detail --qcode 7203
agentdata company jp_jpx_stock_list --section 1 --maxdisp 50
agentdata company ashby_jobs --org notion --compensation
agentdata company at_wiener_borse_listed --segment prime --isin AT000AGRANA3
agentdata company au_asx_listed --code BHP
agentdata company hk_hkex_securities --category Equity --code 700
agentdata company hk_hkexnews_search --stock 00700 --row-range 20
agentdata company hk_hkexnews_document --url https://www1.hkexnews.hk/listedco/listconews/sehk/2026/1118/2026111800448.pdf
agentdata company ca_cse_listed --status Active --limit 20
agentdata company ca_cse_company --symbol PAU
agentdata company ca_tmx_directory_search --exchange tsx --q bank
agentdata company ca_tmx_recent_listings --exchange tsx
agentdata company ca_tmx_delisted --exchange tsx
agentdata company ca_tmx_suspended --exchange tsxv
agentdata company ca_tmx_company_profile --symbol RY
agentdata company ca_tmx_short_interest --symbol RY
agentdata company ca_tmx_insider_transactions --symbol RY --month-duration 12
agentdata company ca_tmx_insider_activities --symbol RY
agentdata company ca_tmx_index_constituents --index-symbol ^TSX
agentdata company ca_tmx_wsh_events --symbol RY
agentdata company ca_tmx_filings --symbol RY --limit 10
agentdata company ca_tmx_dividends --symbol RY --page 1 --batch 10
agentdata company ca_tmx_instrument_search --keywords bank
agentdata company hk_hkexdi_corp_list --stock-code 00700 --list an --from-date 2025-01-01
agentdata company hk_hkexdi_form --fn IR20261118E00140
agentdata company hk_hkexdi_ir_summaries --stock-code 02656
agentdata company ch_six_official_notices --type EX --limit 5
agentdata company ch_six_notice_detail --notice-id 371045
agentdata company nz_nzx_listed --board NZSX --code TRA --quotes
agentdata company nz_nzx_company --code TRA
agentdata company nz_nzx_announcements --code MFT --price-sensitive true --limit 5
agentdata company de_xetra_instruments --instrument-type ETC --limit 5
agentdata company de_xetra_newsboard --venue XFRA
agentdata company de_xetra_newsboard_search --query Aussetzung --page 2
agentdata company kr_krx_listed --board kosdaq --limit 5
agentdata company kr_krx_indices
agentdata company eu_esef_filings --country GB --limit 5
agentdata company eu_esef_facts --lei 2138002P5RNKC5W2JZ46 --concept "Revenue*"
agentdata company gb_fca_firds_search --isin-sngl-noindx GB0008847096
agentdata company gb_fca_nsm_search --company "GRAINGER PLC" --limit 5
agentdata company gb_fca_official_list --security-isin GB0031348658
agentdata company gb_fca_official_list_activity --security-activity Admission --limit 5
agentdata company us_sec_13dg_stakes --cik 1022652
agentdata company us_sec_13f_holdings --cik 1067983
agentdata company us_sec_form4_transactions --cik 1833851
agentdata company gb_lse_universe --book equity --limit 5
agentdata company gb_lse_security_master --tidm BARC
agentdata company gb_lse_bond_details --tidm BARC
agentdata company gb_lse_ric_lookup --tidm BARC
agentdata company gb_lse_fundamentals --ric BARC.L
agentdata company gb_lse_index_membership --tidm BARC
agentdata company gb_lse_issuer_address --issuer-code BASDE
agentdata company gb_lse_issuer_profile --code VOVOD
agentdata company gb_lse_rns_archive --month 2026-10 --category form-8-3 --limit 5
agentdata company gb_lse_rns_article --url https://www.londonstockexchange.com/en/news/article/form-8-3-easyjet-plc/aa77-b0-c2-4e-8b-441fb9
agentdata company nasdaq_nordic_universe --market CPH --segment LARGE_CAP
agentdata company nasdaq_nordic_universe --category FIRST_NORTH
agentdata company nasdaq_nordic_indexes
agentdata company nasdaq_nordic_index_members --index-id IX447
agentdata company nasdaq_nordic_instrument_info --instrument-id TX2195
agentdata company nasdaq_nordic_instrument_summary --instrument-id TX2195
agentdata company nasdaq_nordic_fundamentals --instrument-id TX2195
agentdata company nasdaq_nordic_company_details --instrument-id TX2195
agentdata company nasdaq_nordic_trading_halt
agentdata company nasdaq_nordic_etf
agentdata company nasdaq_nordic_lookup --q Ericsson
agentdata company se_mfn_wire --market sweden
agentdata company se_mfn_issuer_feed --slug ambu --offset 48
agentdata company se_mfn_article --path /nir/a/ambu/transactions-under-ambus-share-buyback-program-eccc77cf
agentdata company de_bf_equity_universe --offset 25 --limit 50
agentdata company de_bf_equity_universe --index DE0008469008
agentdata company de_bf_etp_universe --limit 50
agentdata company de_bf_index_ranking --index DE0008469008 --mic XETR --limit 10
agentdata company de_bf_criteria --section indices
agentdata company de_eqs_search --q sap
agentdata company de_eqs_search --q DE0007164600 --searchtype news --page 2
agentdata company de_eqs_article --url https://www.eqs-news.com/news/uk-regulatory/cairn-homes-plc-transaction-in-own-shares/7e17e007-5ef4-43c9-a5c6-8980dbafa29c_en
agentdata company de_eqs_company_feed --slug sap-se --uuid 5b70fd47-ea7c-11e8-902f-2c44fd856d8c
agentdata company de_eqs_latest
agentdata company uk_fca_short_history --offset 0 --limit 50 --holder marshall
agentdata company uk_fca_short_aggregated --scope historic
agentdata company uk_fca_short_reportable
agentdata company nl_afm_short_positions --scope historie --offset 0 --limit 50
agentdata company nl_afm_substantial_holdings --offset 0 --limit 50
agentdata company nl_afm_directors_dealings --offset 0 --limit 50
agentdata company ie_cbi_short_positions
agentdata company no_ssr_short_positions --form aggregate
agentdata company dk_ft_short_positions --offset 0 --limit 50
agentdata company fi_finsa_short_positions --scope all --offset 0 --limit 50
agentdata company se_fi_short_positions --offset 0 --limit 50
agentdata company hk_sfc_short_positions --date 20261120 --offset 0 --limit 50
agentdata company tw_mops_company_search --keyword 2330
agentdata company tw_mops_material_info_stream --market otc
agentdata company tw_tpex_company_profiles --market emerging
agentdata company tw_tpex_director_holdings --company 5483
agentdata company tw_tpex_financials --statement balance --industry bd
agentdata company tw_tpex_foreign_holdings --limit 5
agentdata company tw_twse_company_profiles --layer public
agentdata company tw_twse_delisted --start 20200101 --end 20261130
agentdata company tw_twse_director_holdings --company 2330
agentdata company tw_twse_dividends --company 2330
agentdata company tw_twse_financials --statement balance --layer public
agentdata company tw_twse_listed_universe --date 20261127
agentdata company tw_twse_major_shareholders --company 2330
agentdata company tw_twse_monthly_revenue --company 2330
agentdata company tw_twse_remuneration --table director
agentdata company sg_sgx_securities --type stocks --limit 3
agentdata company sg_sgx_companies --company DBS
agentdata company sg_sgx_market_metadata --company WILLAS-ARRAY --limit 2
agentdata company sg_sgx_financial_reports --page 2 --limit 5
agentdata company sg_sgx_corporate_actions --annc-type DIVIDEND --limit 3
agentdata company sg_sgx_circulars --limit 3
agentdata company lu_luxse_indices --limit 5
agentdata company lu_luxse_issuers --limit 5
agentdata company lu_luxse_programmes --limit 5
agentdata company lu_luxse_securities --page 2 --isin FI4000549308
agentdata company lu_luxse_issuer_detail --slug GoldmaSachIntBk --issuer-id 71091
agentdata company lu_luxse_security_detail --isin XS3309321639 --security-id 507279
agentdata company us_sec_13f_filings --quarter 2026q3 --limit 5
agentdata company us_sec_financial_statements --quarter 2026q3 --cik 320193 --tag Revenues --limit 5
agentdata company open_payments --kind summary --payer-id 100000000167 --year 2025 --limit 5
# economy (57)
agentdata economy ca_jobbank_postings_bulk --month 2026-11 --limit 3
agentdata economy abs_sdmx --search "population projection" --limit 5
agentdata economy au_aemo_price_demand --month 202611 --region NSW1 --limit 5
agentdata economy au_nemweb_current --folder TradingIS_Reports --limit 5
agentdata economy cbs_odata --table 85948NED --rows 3
agentdata economy be_statbel_datasets --search population --format xlsx --limit 5
agentdata economy bis_sdmx_series --flow WS_CBPOL --key M.US --start 2026-01-01
agentdata economy bls_series --series CUUR0000SA0,LNS14000000,CES0000000001 --start-year 2025 --end-year 2026
agentdata economy comext_flows --reporter DE --partner CN --product 85 --time 2024
agentdata economy ecb_data EST B.EU000A2QQF08.CI --start 2026-11-01
agentdata economy ecb_dataflow EXR --codes CURRENCY --values-limit 5
agentdata economy ecb_dataflows --search exchange
agentdata economy ecb_fx_rates --currency USD --start 2026-10-01 --end 2026-10-31
agentdata economy dk_dst_data FOLK1A --value-codes OMRÅDE=000 --value-codes KØN=TOT --value-codes ALDER=IALT --value-codes CIVILSTAND=TOT --value-codes Tid=(-n+3)
agentdata economy dk_dst_subjects --lang en --subject 3401
agentdata economy dk_dst_tableinfo FOLK1A --lang en
agentdata economy dk_dst_tables --lang en --subject 1
agentdata economy elexon_bmrs_datasets --search fuel
agentdata economy elexon_bmrs_dataset --dataset FUELHH --settlement-date-from 2026-12-08 --settlement-date-to 2026-12-08 --limit 5
agentdata economy eurostat_dataflows --search "unemployment" --limit 5
agentdata economy eurostat_dataflow --dataflow demo_pjan
agentdata economy eurostat_table --table nama_10_a64 --geo DE --time 2023
agentdata economy fred_series --series GDP --start 2024-01-01 --end 2026-11-01
agentdata economy gdelt_lastupdate
agentdata economy ie_cso_collections 2026-12-01
agentdata economy ie_cso_data --subject 79 --product FSA --table PFSA01 --query STATISTIC=PFSA01C01 --query "TLIST(A1)=2023,2024"
agentdata economy ie_cso_metadata PFSA01
agentdata economy ie_cso_subjects
agentdata economy ie_cso_tables --subject 79 --product FSA
agentdata economy ilo_stat_indicator --indicator EMP_TEMP_SEX_ECO_NB_A --ref-area USA --time-from 2020 --time-until 2024
agentdata economy imf_sdmx_series --flow WEO --country USA --indicator NGDP_RPCH --start 2023 --end 2026
agentdata economy oecd_sdmx_dataflows --agency OECD.SDD.NAD --limit 5
agentdata economy oecd_sdmx_series --flow OECD.ECO.MAD,DSD_EO@DF_EO,1.5 --key DEU.. --start 2024 --end 2027
agentdata economy no_norges_bank_data EXR B.EUR.NOK.SP --last-n 5
agentdata economy no_norges_bank_dataflow EXR --codes TENOR --values-limit 5
agentdata economy no_norges_bank_dataflows --search rate
agentdata economy no_ssb_tables --query "consumer price index" --page-size 5
agentdata economy no_ssb_tables_metadata --id 14710 --values-limit 5
agentdata economy no_ssb_tables_data --id 14710 --value-codes "ContentsCode=KpiIndMnd" --value-codes "Tid=top(12)"
agentdata economy no_ssb_code_lists --id agg_KommFylker
agentdata economy se_scb_tables --query "consumer price index" --page-size 5
agentdata economy se_scb_tables_metadata --id TAB6596 --values-limit 5
agentdata economy se_scb_tables_data --id TAB6596 --value-codes "ContentsCode=00000808,00000804" --value-codes "Tid=top(12)"
agentdata economy se_scb_code_lists --id "vs_RegionLän07EjAggr"
agentdata economy ons_datasets --search "labour market" --limit 1000
agentdata economy un_comtrade_trade --reporter USA --period 2023 --partner DEU --cmd TOTAL --flow X
agentdata economy statcan_tables --table 14100287 --rows 5
agentdata economy unsd_sdg_indicators --search poverty
agentdata economy unsd_sdg_series --series DC_ODA_POVLG --geo China --time 2020
agentdata economy us_treasury_data debt_to_penny --sort=-record_date --page-size 3 --fields record_date,tot_pub_debt_out_amt
agentdata economy us_treasury_tables --search debt --limit 5
agentdata economy wb_countries --per-page 300
agentdata economy wb_ids_indicators --search "external debt"
agentdata economy wb_wdi_indicators --source 2 --search GDP
agentdata economy wb_wdi_values --country CHN --indicator NY.GDP.MKTP.CD --date 2020:2023
agentdata economy who_xmart_indicators --search tuberculosis --top 20
agentdata economy who_xmart_values --indicator TB_ppm_enrol_tx_prct --geo PAK --year 2023

# esg (25)
agentdata esg eiti_companies --name Equinor
agentdata esg eiti_payments --name Equinor
agentdata esg climatetrace_owners --name Gazprom
agentdata esg climatetrace_sources --owner-ids E100000001492 --year 2023 --limit 20
agentdata esg copernicus_cdse_products --collection SENTINEL-2 --since 2026-12-07T00:00:00.000Z --limit 3
agentdata esg de_dwd_opendata_index --path climate_environment/CDC/regional_averages_DE/monthly
agentdata esg de_dwd_regional_averages --resolution monthly --variable air_temperature_mean --period 12
agentdata esg epa_frs_facilities --state-code DE --city-name MILTON --size 3
agentdata esg eutl_datasets
agentdata esg gb_carbon_intensity_generation
agentdata esg gb_carbon_intensity_intensity
agentdata esg gb_carbon_intensity_regional_intensity --from 2026-12-08T00:00Z --to 2026-12-08T23:30Z --limit 2
agentdata esg gb_environment_agency_stations --search Bourton --limit 2
agentdata esg gbif_dataset_search --q iNaturalist --limit 3
agentdata esg gbif_occurrence_search --taxon-key 2878688 --limit 3
agentdata esg gbif_species_search --q "quercus robur" --rank SPECIES --status ACCEPTED --limit 3
agentdata esg met_no_weatherapi_locationforecast --lat 51.5074 --lon -0.1278
agentdata esg met_no_weatherapi_sunrise --lat 59.91 --lon 10.75 --date 2026-12-08
agentdata esg mx_sgm_concesiones --titulo 214536
agentdata esg uk_fhrs_establishments --name "pret a manger" --address london --pagesize 3
agentdata esg us_ncei_daily_summaries --stations USW00023174 --start-date 2026-01-01 --end-date 2026-01-05 --units metric
agentdata esg us_nws_alert_counts
agentdata esg us_nws_alerts --severity Severe --limit 5
agentdata esg us_nws_forecast --lat 38.8894 --lon -77.0352 --units si
agentdata esg us_nws_station_observation --station KIAD

# healthcare (38)
agentdata healthcare rxnav_rxcui_by_name --name atorvastatin
agentdata healthcare rxnav_rxcui_atc --rxcui 83367
agentdata healthcare mesh_descriptor --label aspirin
agentdata healthcare gudid_devices --di 10198459305313
agentdata healthcare eudamed_devices_udi_di_data --primary-di 00191506004682
agentdata healthcare epmc_search --search 'AFF:"AstraZeneca"' --page-size 40
agentdata healthcare ctgov_studies --query.term 'AREA[LeadSponsorName]("Pfizer")' --page-size 3
agentdata healthcare ctgov_studies --query.titles aspirin --agg-filters phase:3 --page-size 3
agentdata healthcare dailymed_spls --search atorvastatin
agentdata healthcare ema_epar --slug comirnaty
agentdata healthcare fda_drug_shortages --search 'openfda.manufacturer_name.exact:"Fresenius Kabi USA, LLC" AND status:Current' --limit 3
agentdata healthcare fda_drug_recalls --search 'recalling_firm.exact:"SV Labs Toronto Corporation"'
agentdata healthcare fda_device_recalls --search 'recalling_firm:"Sedecal"' --limit 5
agentdata healthcare fda_food_recalls --search 'classification:"Class I" AND status:Ongoing' --limit 5
agentdata healthcare fda_crl_letters --search 'company_name:"InnoPharma"'
agentdata healthcare fda_drug_approvals --search 'sponsor_name:"TEVA"' --limit 5
agentdata healthcare fda_drug_catalog --search 'labeler_name:"pfizer"' --limit 5
agentdata healthcare fda_orangebook --search 'products.application_full_name:"Teva"' --limit 5
agentdata healthcare fda_device_510k --search 'applicant:"Medtronic"' --limit 5
agentdata healthcare fda_device_pma --search 'applicant:"Medtronic"' --limit 5
agentdata healthcare fda_device_registrations --search 'registration.name:"PLANET (ANHUI) INTERNATIONAL"' --limit 5
agentdata healthcare fda_device_classification --search 'device_name:"syringe"' --limit 5
agentdata healthcare gb_mhra_alerts --q Abbott --count 3
agentdata healthcare gb_mhra_alert --slug class-2-medicines-recall-xeal-pharma-clopidogrel-oral-liquids-all-strengths-el-26-a-slash-43
agentdata healthcare au_tga_artg --query '"Sun Pharma ANZ Pty Ltd"' --limit 5

agentdata healthcare au_tga_manufacturers --state QLD
agentdata healthcare br_cnes_facilities --codigo-uf 35 --limit 5
agentdata healthcare ca_dpd_companies --limit 5
agentdata healthcare ca_dpd_drug_products --status 3 --limit 5
agentdata healthcare ca_mdall_companies --limit 5
agentdata healthcare ca_mdall_licence --licence-id 111577
agentdata healthcare rasff_notifications --subject aflatoxin --items-per-page 5
agentdata healthcare safety_gate_alerts --year 2026 --limit 5
agentdata healthcare safety_gate_report --report-id 10000329 --limit 5
agentdata healthcare us_npi_organizations --organization-name "Mayo Clinic" --state MN --limit 3
agentdata healthcare jp_navii_facilities --q 内科
agentdata healthcare merck_labtest
agentdata healthcare nice_guidance --slug ng12
agentdata healthcare uspstf_recommendation --slug breast-cancer-screening

# legal (96)
agentdata legal us_govinfo_hearings_index --year 2024
agentdata legal us_govinfo_hearing --id CHRG-118hhrg54582
agentdata legal afdb_debarred_entities --name "CHINA RAILWAY" --limit 3
agentdata legal ca_asc_enforcement --q Thomson --limit 5
agentdata legal ca_bcsc_disciplined --q Posen --limit 3
agentdata legal ca_cbsa_ruling --rulings-id 8000001670
agentdata legal ca_cbsa_rulings --limit 5
agentdata legal ca_sema_sanctions --country Syria --limit 3
agentdata legal ch_efk_party_financings --lang de --year 2025
agentdata legal ch_finma_enforcement_news --q "Julius Bär"
agentdata legal co_sic_sanctions --limit 3 --order "fecha_emitida DESC"
agentdata legal csl_screening_list --name "VTB BANK" --limit 3
agentdata legal de_lobbyregister_entries --identity ORGANIZATION --limit 5
agentdata legal de_gesetze_law --abbr stgb --limit 5
agentdata legal de_gesetze_laws --letter S --q stgb
agentdata legal ecfr_search --q asbestos --limit 5
agentdata legal ecfr_titles
agentdata legal dgcomp_cases_search --name Google --instrument SA
agentdata legal dk_ft_inspektionsredegoerelser_og_afgoerelser --year 2025 --page 1
agentdata legal idb_debarred_entities --q SHANDONG --limit 3
agentdata legal lda_filings --client-name "Google LLC" --limit 25
agentdata legal gb_ec_donations --query Sainsbury --limit 3
agentdata legal gb_ec_loans --query bank --limit 2
agentdata legal sipri_trades_search --supplier "United States" --type delivered --limit 3
agentdata legal eu_cijeu_search --q "state aid"
agentdata legal federalregister_documents --q asbestos --startdt 2026-01-01 --enddt 2026-09-30 --limit 3
agentdata legal courtlistener_opinions_search --q asbestos
agentdata legal fr_amf_sanction --theme all
agentdata legal fr_amf_transaction --theme all
agentdata legal gb_cma_cases --q google --count 5
agentdata legal gb_cma_case --slug nexfibre-slash-substantial-merger-inquiry
agentdata legal gb_tna_caselaw_search --party Barclays --per-page 3
agentdata legal gb_tna_caselaw_judgment --document-uri ewhc/admin/2026/2298
agentdata legal wb_debarred_firms --name "CHINA RAILWAY" --country CN --limit 3
agentdata legal gb_gazette_notices --insolvency --text "acme" --page-size 5
agentdata legal gb_legislation_data --uri ukpga/2010/25 --limit 5
agentdata legal gb_nmw_round --slug 6-million-repaid-to-workers-as-government-cracks-down-on-employers-underpaying-their-staff
agentdata legal gb_nmw_rounds --count 5
agentdata legal ie_revenue_defaulters --part 1
agentdata legal us_occ_enforcements --year 2026 --month October
agentdata legal cfpb_complaints --search-term Discover --field company --size 3
agentdata legal cfpb_suggest_company --text Discover
agentdata legal in_indiacode_search --q "companies act"
agentdata legal in_sebi_orders --search Adani
agentdata legal tr_spk_fines --name "FERUDUN" --year 2025
agentdata legal tr_spk_bans --type company
agentdata legal ru_cbr_warning_list --violation pyramid --limit 5
agentdata legal se_riksdagen_sfs --sok skatte --limit 5
agentdata legal ru_cbr_warning_list --site t.me --type internet_project --limit 5
agentdata legal br_bacen_regimes --cnpj 33171211
agentdata legal br_bacen_complaints --name ITAU --limit 5
agentdata legal br_bacen_complaints --tipo consortiums --name ADEMICON
agentdata legal br_cade_pesquisa_avancada --name PETROBRAS --limit 5
agentdata legal at_ris_judgments --court Justiz --case-number "2 Ob 52/16k" --limit 3
agentdata legal at_ris_statutes --q GmbH --limit 3
agentdata legal au_frl_titles --collection Act --top 5
agentdata legal ee_erjk_quarterly_reports --party-id 162 --limit 5
agentdata legal ee_erjk_election_reports --report-id 494641 --limit 10
agentdata legal es_boe_sumario --date 2026-11-10 --limit 5
agentdata legal ie_sipo_lobbying --query-text energy --limit 5
agentdata legal ua_nazk_parties --limit 5
agentdata legal ua_nazk_party_reports --party-id d0f1e224-e3de-45a2-8d12-43e4e9faee92 --limit 5
agentdata legal us_ferc_elibrary --docket CP17-101 --limit 5
agentdata legal fr_adlc_sanctions --id-decision 26-D-05 --limit 5
agentdata legal it_agcm_dettaglio --uid 0636576186F0C551C1258D5B0054C6E8 --replica dbconc
agentdata legal it_agcm_rating --words Telecom --maxresults 5
agentdata legal it_agcm_ricerca_provvedimenti --words Telecom --maxresults 5
agentdata legal it_arera_decisions --anno 2022 --numero 312
agentdata legal us_cbp_ruling --ruling-number 954699
agentdata legal us_cbp_stat
agentdata legal us_cftc_dispositions --page 0
agentdata legal us_cftc_enforcement --year 1995 --page 260
agentdata legal us_cftc_opinions --page 0
agentdata legal us_cftc_redlist --page 0
agentdata legal lv_knab_parties --limit 100
agentdata legal lv_knab_payments --party-public-id <public_id>
agentdata legal mx_cnv_sanctions --page-size 3 --order-field imposedOn --order-type DESC
agentdata legal mx_sabg_sanctioned_servants --q Abuso --limit 3
agentdata legal nl_rechtspraak_search --q onrechtmatige --page-size 3
agentdata legal pl_uokik_decision --unid EA4EB25AA6D1956FC1258EA3003605A7
agentdata legal pl_uokik_decisions --year 2026 --limit 5
agentdata legal kr_law_precedents --q 부가가치세 --page-size 3
agentdata legal kr_law_statutes --q 상속세 --page-size 3
agentdata legal fr_court_judgments --year 2026 --month 10 --court ce
agentdata legal fr_court_judgment --doc-id ECLI:FR:CECHR:2026:503183.20261001
agentdata legal us_occ_ea_search --q "Wells Fargo" --start-dte-min 2020-01-01
agentdata legal nl_acm_publications --category kartel --limit 5
agentdata legal nl_acm_publication --doc-id 896
agentdata legal es_cnmv_sanctions --party Sapiens
agentdata legal kr_fss_sanctions --layer institution --limit 5
agentdata legal au_accc_actions --limit 5
agentdata legal au_asic_documents --number 26-299MR
agentdata legal in_cci_antitrust_orders --q electricity --limit 5
agentdata legal in_cci_combinations --status Approved --form-type I --limit 5
agentdata legal jp_jftc_decision --case-id R080220R07G05000194K
agentdata legal jp_jftc_decisions --subject ソニー --limit 5
agentdata legal us_bis_entity_list --name HiSilicon --limit 5
agentdata legal us_bis_744_supplements --source-list MEU --country "CHINA, PEOPLE'S REPUBLIC OF" --limit 5

# procurement (16)
agentdata procurement br_pncp_contracts --data-inicial 20260901 --data-final 20260930 --pagina 1
agentdata procurement ca_opencanada_ckan --organization pwgsc-tpsgc --limit 3
agentdata procurement co_secop_contracts --where "upper(nombre_entidad) like '%MINISTERIO%'" --limit 5
agentdata procurement fi_hilma_notices --kind contract_award --limit 5
agentdata procurement fr_boamp_counts --by departement --published-from 2026-01-01 --limit 10
agentdata procurement fr_boamp_ods --q pavage --limit 5
agentdata procurement wb_procnotices --rows 5
agentdata procurement ny_abo_contracts --where "upper(vendor_name) like '%DELTA%'" --limit 5
agentdata procurement ny_mta_procurements --where "upper(vendor_name) like '%SKANSKA%'" --limit 5
agentdata procurement ungm_contract_awards --supplier DELTA
agentdata procurement ny_ogs_payments --where "upper(vendor) like '%HIGHLAND%'" --limit 5
agentdata procurement gb_cf_notice --id 152533cb-d870-4f27-ba44-9882d402bb6f
agentdata procurement gb_cf_notices --keywords software --limit 5
agentdata procurement gb_cf_ocds_releases --published-from 2026-12-18T10:00:00Z --published-to 2026-12-18T11:00:00Z --limit 20
agentdata procurement no_doffin_notice --id 2024-111295
agentdata procurement no_doffin_search --search vei --limit 5

# research (26)
agentdata research nih_reporter_projects --org-name "Stanford University" --fiscal-year 2024 --limit 3
agentdata research nih_reporter_publications --appl-ids 10491636
agentdata research nsf_awards --keyword "rare earth" --rpp 3
agentdata research openalex_institutions --search pfizer --per-page 3
agentdata research openalex_works --search aspirin --per-page 3
agentdata research openalex_sources --search nature --per-page 3
agentdata research crossref_works --funder 10.13039/100000001 --award-number OAC-1730655
agentdata research crossref_retractions --doi 10.1177/1758835919874651
agentdata research epmc_literature --query "transformer attention" --page-size 3
agentdata research epmc_citations --id PMC8371605 --page-size 3
agentdata research epmc_fulltext --pmcid PMC13227603
agentdata research gb_gtr_projects --q lithium --s 10
agentdata research icite_pubs --pmid 26017442
agentdata research biorxiv_details --from-date 2026-10-01 --to-date 2026-10-07 --server medrxiv
agentdata research opencitations_citations --doi 10.1038/nature12373
agentdata research stackexchange_search_advanced --q "asset management" --site stackoverflow --pagesize 3
agentdata research ar5iv_fulltext_html --arxiv-id 2409.05591v2
agentdata research datacite_dois --query climate --page-size 3
agentdata research doaj_articles --query vaccine --page-size 3
agentdata research econstor_search --from 2026-11-01 --until 2026-11-30
agentdata research econstor_pdf --identifier 10419/344184
agentdata research hf_papers_daily
agentdata research unpaywall_doi --doi 10.1038/nature12373
agentdata research wikidata_entity --qid Q42
agentdata research pubchem_compound --cid 2244
agentdata research ebi_proteins --accession P38398

# security (17)
agentdata security at_certat_feed --cve CVE-2026-145717 --full
agentdata security attack_stix --matrix enterprise --type technique --limit 5
agentdata security cisa_kev_catalog --limit 5
agentdata security ca_cccs_alerts --serial AV23-413
agentdata security certeu_advisories --limit 5
agentdata security ch_bacs_warnungen --slug warnung-java-2-de
agentdata security cisa_vulnrichment --cve CVE-2024-3400
agentdata security fr_certfr_feed --limit 5
agentdata security github_advisories --ghsa GHSA-qw8j-4xj7-6f28
agentdata security cve_records --id CVE-2024-3094
agentdata security euvd_exploited --limit 5
agentdata security euvd_vulnerability --id CVE-2024-3400
agentdata security nl_ncscnl_advisories_index --q F5 --limit 3
agentdata security nl_ncscnl_advisory --id NCSC-2026-0561
agentdata security nvd_cves --keyword ransomware --limit 5
agentdata security osv_vulns --package lodash --ecosystem npm
agentdata security se_certse_feed --q Exchange --full

# training (27)
agentdata training esco_search --text "sales manager" --limit 3
agentdata training eu_esco_bundle
agentdata training eu_esco_occupation_skills --occupation "data analyst" --limit 5
agentdata training eu_esco_occupations --q "data analyst" --limit 5
agentdata training eu_esco_skills --skill-type knowledge --q statistic --limit 5
agentdata training eu_esco_table --table skillGroups_en --limit 5
agentdata training fr_rncp_certifications --level NIV6 --q qualité --limit 3
agentdata training fr_rs_records --q CACES --limit 3
agentdata training gb_ofqual_organisations --status Recognised --limit 3
agentdata training gb_ofqual_qualification_units --qn 100/0001/X --limit 5
agentdata training gb_ofqual_qualifications --apprenticeship --limit 3
agentdata training gb_ofqual_units --level "Level 3" --live --q "health" --limit 5
agentdata training us_dapip_accreditation_actions --action "show cause" --since 2025-01-01 --limit 3
agentdata training us_dapip_accreditation_records --unitid 100663 --limit 3
agentdata training us_dapip_agencies --type institutional --gatekeeper --limit 3
agentdata training us_dapip_institutions --state AL --type Institution --limit 3
agentdata training us_ipeds_admissions --year 2023 --unitid 100654
agentdata training us_ipeds_characteristics --year 2024 --unitid 100654
agentdata training us_ipeds_cip --q "data science" --limit 5
agentdata training us_ipeds_cip_soc --q 11-3021 --limit 5
agentdata training us_ipeds_completions --q 01.0999 --limit 5
agentdata training us_ipeds_financial_aid --unitid 100654
agentdata training us_ipeds_graduation_rates --unitid 100654 --grtype 2
agentdata training us_ipeds_institutions --state AL --limit 3
agentdata training us_onet_database --table occupation_data --limit 5
agentdata training us_ra_sponsors --state TX --limit 3
agentdata training us_scorecard_field_of_study --unitid 100654 --cipcode 0109

# transportation (34)
agentdata transportation ca_ccar_aircraft --id 538042
agentdata transportation ca_ccar_search --owner "AIR CANADA" --limit 3
agentdata transportation ca_drivebc_areas
agentdata transportation ca_drivebc_events --limit 5
agentdata transportation euasl_datasets
agentdata transportation fi_digitraffic_marine_locations --limit 5
agentdata transportation fi_digitraffic_marine_vessels --limit 5
agentdata transportation fi_digitraffic_rail_locations --limit 5
agentdata transportation fi_digitraffic_road_weather --limit 5
agentdata transportation fi_digitraffic_roadworks --limit 5
agentdata transportation nl_ndw_opendata_index --limit 5
agentdata transportation nl_ndw_emission_zones --county almere
agentdata transportation nl_ndw_fiets_gis --authority PGL08 --limit 3
agentdata transportation paris_mou_bans
agentdata transportation paris_mou_detentions
agentdata transportation paris_mou_inspections --period-min 01/12/2025 --period-max 31/12/2025 --ism-company-imo-number 0052193
agentdata transportation paris_mou_low_performance_companies
agentdata transportation thetis_mrv_datasets
agentdata transportation tfl_line_routes --modes tube,dlr
agentdata transportation tfl_road_status
agentdata transportation tfl_stop_point_search --query Waterloo
agentdata transportation us_dot_catalog --q railroads --limit 5
agentdata transportation us_dot_resource_rows --id az4n-8mr2 --where "dot_number='963305'"
agentdata transportation us_fmcsa_carriers --where "dot_number='963305'" --limit 3
agentdata transportation us_nhtsa_makes
agentdata transportation us_nhtsa_makes_for_manufacturer --name TOYOTA
agentdata transportation us_nhtsa_manufacturer_details --name TOYOTA
agentdata transportation us_nhtsa_models --make Honda
agentdata transportation us_nhtsa_variable_values --variable "Body Class"
agentdata transportation us_nhtsa_variables
agentdata transportation us_nhtsa_vin_decode --vin 1FTFW1ET5DFC10212
agentdata transportation us_nhtsa_vin_decode_long --vin 1FTFW1ET5DFC10212
agentdata transportation us_nhtsa_wmi_decode --wmi 1FT
agentdata transportation us_nhtsa_wmis_for_manufacturer --name TOYOTA
```

## Caching

Every response is cached in a per-user SQLite cache shared across processes —
cache hits cost no rate budget, and entry lifetimes follow the per-source TTL
table in the [rate-limits ledger](https://github.com/dicaria/agentdata/blob/main/docs/domains/rate-limits.md);
immutable lookups (e.g. drug name → RxCUI) are cached permanently. A fresh
install in a new virtual environment will reuse entries written by earlier
runs on the same machine — that is by design.

| | |
|---|---|
| Default | `%LOCALAPPDATA%\agentdata\cache.db` (Windows) · `~/.cache/agentdata/cache.db` (macOS/Linux) |
| Override | `AGENTDATA_CACHE_DIR` env var · `--cache-dir` (CLI) |
| Bypass / clear | `--no-cache` (CLI) · `no_cache=True` (Python) · delete the file |

## Documentation

- [docs/domains/api.md](https://github.com/dicaria/agentdata/blob/main/docs/domains/api.md) —
  the API contract of the release you installed: the two families,
  request/response envelope, parameter conventions
- [docs/domains/rate-limits.md](https://github.com/dicaria/agentdata/blob/main/docs/domains/rate-limits.md) —
  per-source rate-limit facts this release enforces
- [docs/publishing.md](https://github.com/dicaria/agentdata/blob/main/docs/publishing.md) —
  maintainer setup, package checks, and PyPI releases
- Hosted-corpus per-domain guides: contact **contact@dicaria.com**

## Releases

Newest first; one entry per batch, describing what changed for users of the SDK. Batches can
stack inside a release window: entries are added as each batch lands and published together at
the next release, so the versions in between are never published on their own and the newest
entries can sit ahead of the live package — PyPI shows what has actually shipped.

### 0.3.128 — the MCP import-crash hotfix (546 faces held; ships together with the unreleased 0.3.125 / 0.3.126 / 0.3.127 batches)

Production shape: on a server whose CPython was built from source without libsqlite3-dev (no `_sqlite3` extension), the `agentdata-mcp` subprocess died with exit code 1 before writing its first log line — every plane (free and hosted) down. Two import-time landmines removed: the top-level `import sqlite3` is deferred into `_open_or_none`, so the package — CLI, MCP server, capabilities — imports everywhere, and the missing module now fails only the cache-backed op that actually needs it, with an actionable hint (`--no-cache` / `AGENTDATA_NO_CACHE=1`); an `AGENTDATA_MCP_REMOTE_TIMEOUT` that is empty or non-numeric falls back to the default 15 s instead of a bare `float()` crash at import. Zero face changes: 546 faces, providers 294, licence keys 122, 40 jurisdictions held.

### 0.3.127 — the U.S. accreditation register: `us_dapip_institutions`, `us_dapip_accreditation_records`, `us_dapip_accreditation_actions` and `us_dapip_agencies` (training 23 → 27; 542 → 546 faces)

The Database of Accredited Postsecondary Institutions and Programs (DAPIP), published by the U.S. Department of Education's Office of Postsecondary Education — who is accredited, by whom, since when, and what happened to them — on a new keyless `us_dapip` provider. THE ONE-ZIP LAW: the app's own download control builds one archive per request (18–22 seconds; three CSVs — 45,971 institution / location rows, 65,889 accreditation records, 91,542 accreditation actions); the three file faces share that one cached download, so the second and the third cost no network. THE JOIN LAW: an IPEDS UNITID or a state reaches the two accreditation files through the institutions file of the same zip. THE DERIVED-STATE LAW: the institutions file has no state column — `state` is parsed off the address tail and returned beside the verbatim address. THE PHRASE LAW: `--action` is a lowercase phrase over the publisher's composite labels ('show cause' returns both the adverse actions and their lifting). The three CSVs are pure ASCII with the publisher's apostrophes already written as '?' — returned as found. THE PII RED LINE: the campus administrator's name, phone and email and the agencies feed's staff login are never projected — `withheld_columns` names them. No licence statement found — no licence key. Faces 542 → 546, providers 293 → 294, training 23 → 27; licence keys 122 and 40 jurisdictions held.

### 0.3.126 — the IPEDS depth four: admissions, institutional characteristics, student financial aid and graduation rates (training 19 → 23; 538 → 542 faces)

Four more complete-data files of the same NCES IPEDS survey, on the existing `us_ipeds` provider — same host, same laws (two-path, `Accept: */*`), no new provider. `us_ipeds_admissions` (ADM: applicants, admits, enrolled, SAT / ACT percentile bands), `us_ipeds_characteristics` (IC: program offerings, award levels, calendar system, open-admission flag, full/part-time headcounts, distance education), `us_ipeds_financial_aid` (SFA: any aid, grant, Pell and loan counts, percentages, average amounts) and `us_ipeds_graduation_rates` (GR: the published LONG form — institution x cohort type x chart status x section; codes ride verbatim, no label invented, no rate derived). THE REVISED-MEMBER LAW: where a zip carries an original and a revised member (`ic2024.csv` / `ic2024_rv.csv`), the revised one wins. Faces 538 → 542; providers 293, licence keys 122 and 40 jurisdictions held.

### 0.3.125 — the Ofqual unit tables: `gb_ofqual_units` and `gb_ofqual_qualification_units` (training 17 → 19; a domain move at 0.3.124, so the counters read 536 → 538)

Two faces on the existing gb_ofqual provider — the register's own nightly flat files, same host, same Open Government Licence v3.0. `gb_ofqual_units` is the teaching granularity behind the regulated qualifications: 305,132 units (unit key, owner, title, level, guided learning hours, credit value, withdrawal date, sector) with Learning Outcomes under `--text` (bounded at 4000 characters; 35% of units carry none). THE STREAMING LAW: the 111 MB nightly file is scanned in a single pass and only the requested slice is materialised; `--live` drops withdrawn units. `gb_ofqual_qualification_units` is the join (816,544 rows): every unit x every qualification referencing it — `--unit` and `--qn` filter exactly, and together they answer "is this unit part of this qualification". Faces 536 → 538, licence keys 120 → 122; providers and jurisdictions held.

### 0.3.124 — the training domain's local founding: seventeen education, skills and qualification faces move from company and economy into training (a domain move — 536 faces held; company 218 → 210, economy 66 → 57, training 0 → 17)

A domain move, not an addition. The user's ruling (2026-12-25): the education / skills / qualification faces added in 0.3.120–0.3.123 belong under `training`, and the free local plane can carry the same domain code as the hosted training-content tools — the two sides do not conflict. `training` was a hub-only domain code (RFC-004, the hosted `training.*` MCP tools); from 0.3.124 it also has seventeen local keyless faces, zero renames — only the command prefix changed (the us_fmcsa_carriers precedent, 0.3.54): ESCO (`esco_search` + the five `eu_esco_*` bulk faces), O*NET (`us_onet_database`), France compétences (`fr_rncp_certifications`, `fr_rs_records`), Ofqual (`gb_ofqual_organisations`, `gb_ofqual_qualifications`), IPEDS (`us_ipeds_institutions`, `us_ipeds_completions`, `us_ipeds_cip`, `us_ipeds_cip_soc`), College Scorecard (`us_scorecard_field_of_study`) and the DOL Registered Apprenticeship sponsors (`us_ra_sponsors`, personal-contact columns still withheld). **Breaking for published commands:** `agentdata economy esco_search` (since 0.3.95) and `agentdata economy us_onet_database` (since 0.3.120) now answer usage_error — call them under `training`; the other fifteen had not been released under the old prefix. The MCP server exposes a tenth domain tool, `agentdata_training`. 536 faces / 293 providers / 120 licence keys / 40 jurisdictions all held; `registry.json` drops training's `hub_only` flag (v4).

### 0.3.123 — the apprenticeship and qualification-register batch: the Registered Apprenticeship sponsors, Ofqual's Register of Regulated Qualifications and France's certification registers (company 215 → 218, economy 64 → 66)

Five faces on three new providers. `us_ra_sponsors` is the U.S. Department of Labor's Registered Apprenticeship sponsor register — the one CSV the Partner Finder page links (55,676 sponsors, rebuilt daily): organisation, type, address and registration date; the source's three personal-contact columns (contact person, email, phone) are withheld from every row and named in `withheld_columns`. `gb_ofqual_organisations` and `gb_ofqual_qualifications` are Ofqual's Register of Regulated Qualifications — the flat files GOV.UK publishes (352 awarding organisations; 53,448 qualifications with their level, EQF level, status and the Apprenticeship Standard they map to). `fr_rncp_certifications` and `fr_rs_records` are France's Répertoire national des certifications professionnelles (26,048 certifications with the European qualification level, NSF field codes and ROME occupation codes) and Répertoire spécifique (5,109 short-training certificates with the SIRET of their certificateurs), read from the newest daily export of the data.gouv.fr open dataset. Licences: public-domain for the DOL register (the DOL copyright statement); Open Government Licence v3.0 for Ofqual; Licence Ouverte 2.0 for France compétences — all attribution-class, licence keys grow 115 → 120.

### 0.3.122 — the training-line batch: the IPEDS higher-education files, the College Scorecard outcomes and the ESCO classification as a bulk dataset (company 215 → 220, economy 64 → 69)

Ten faces on three new providers. `us_ipeds_institutions`, `us_ipeds_completions`, `us_ipeds_cip` and `us_ipeds_cip_soc` are the NCES IPEDS files (the directory head HD<year> with UNITID / EIN / OPEID, the completions C<year>_A — 313,566 rows x 64 columns, default projection the 14-column core with awlevel_label beside the code — the CIP 2020 program classification with its definitions, and the CIP 2020 → SOC 2018 crosswalk that bridges completions to the O*NET occupation table). The complete files moved to the new complete-data-files path; the legacy datacenter path still answers 200 for 2005-2023 only, so the face tries the new path first and falls back on 404. `us_scorecard_field_of_study` is the College Scorecard most-recent-cohorts field-of-study file (institution x CIP x credential with the debt and earnings outcomes; the zip name carries the release date and the face reads the current link from the data page; `PS` privacy-suppressed cells stay `PS`). `eu_esco_bundle`, `eu_esco_occupations`, `eu_esco_skills`, `eu_esco_occupation_skills` and `eu_esco_table` are the ESCO classification as one English CSV bundle (v1.2.1: 19 tables, 181,562 rows — 3,043 occupations, 13,960 skills, 126,051 occupation→skill relations — the version read from the portal page and riding the cache key). Licences: the five ESCO faces are free-with-attribution under Commission Decision 2011/833/EU (the FAQ statement; licence keys grow 110 → 115); no licence statement was found for IPEDS or the Scorecard (the U.S. Department of Education notices page answers an Azure WAF 403), so no licence key is pinned for them.

### 0.3.121 — the ATS job-board batch: Ashby's posting API and Workday tenant career sites (company 206 → 210)

Four faces on two new providers, all keyless, plus one correction. `ashby_jobs` reads a company's whole Ashby job board through the documented Posting API (notion = 174 postings in one response; --compensation adds the compensation block per row, --content the two descriptions verbatim); postings the publisher marks unlisted are withheld and counted, never listed. The API host answers an unauthenticated robots.txt request with 401 — the gateway's reply on every non-public route, not an open file; the posting endpoint itself is the documented public surface. Workday is served only through its robots file: `workday_sites` reads a tenant's robots.txt and lists every career site with the rule that decides it; `workday_jobs` returns one page of a site's postings (limit 1-20, free-text search, facets by the ids the face itself returns); `workday_job` returns one posting's detail with the ISO posting date and the full description. THE SITE-ALLOW LAW: every call reads the tenant's robots.txt first, and a site the tenant disallows, a site with no allow rule, and a tenant whose robots.txt cannot be read are refused locally — no job request leaves the machine (Toyota opens 6 of 9 sites; Capital One lists 1,983 postings). No licence statement was found for either ATS, so no licence key is pinned. Correction: the default projection of `us_oflc_rows` now follows the file — the LCA sheet still resolves to its fourteen columns, PERM reads its own column names (emp_business_name, emp_fein), and the narrow appendix sheets project whole instead of as rows of nulls.

### 0.3.120 — the hiring-signal register batch: OFLC foreign-labor disclosures, Ireland's CRO register and the O*NET occupational database (company 203 → 206, economy 58 → 59)

Four faces on three new providers, all keyless. `us_oflc_disclosures` is the inventory of DOL's foreign-labor performance page (199 XLSX files; the LCA quarterly series is the modern cadence) and `us_oflc_rows` reads one file as rows — 98 columns verbatim with EMPLOYER_FEIN, the federal employer identification number, direct in every row (the strong key); dates stay Excel serials (the mirror law), --q scans the whole sheet and --count asks for rows_total. dol.gov sits behind an Akamai fingerprint gate: the full browser header suite rides every call (even robots.txt 403s). `ie_cro_companies` is Ireland's whole company register as one daily CSV — 832,348 rows x 21 columns (CRO registration number = the strong key); the robots disallow /api/, so the face rides the dataset page and its own resource link; the active status is `Normal` (with a trailing space in the raw column — the filter strips both sides). `us_onet_database` is the O*NET occupational database — the 47-table csv bundle, versioned from the page's own link; the occupation table's mixed-case header names (O*NET-SOC Code / Title / Description) are the row keys, verbatim. Licences: public-domain x2 (DOL copyright page) and CC BY 4.0 x2 (O*NET declared twice in band; the catalogue licence keys grow from 106 to 110).

### 0.3.119 — the vPIC depth lanes: the long-form decode, WMI cards and the variable dictionary (transportation 28 → 34)

Six faces on the NHTSA provider that 0.3.118 introduced, all keyless. `us_nhtsa_vin_decode_long`
is the card face's decode expressed as rows — one row per variable with its stable variable id,
so the decode joins onto `us_nhtsa_variables` (the 145-variable dictionary of the decode card,
with each variable's type, group and description) and its categorical values join onto
`us_nhtsa_variable_values` (the valid values of one lookup variable — Body Class answers 71);
`--extended` answers 145 rows, adding the four NCSA rows. `us_nhtsa_wmi_decode` is the card for a
World Manufacturer Identifier — the three-character prefix that anchors a VIN to its
manufacturer — and `us_nhtsa_wmis_for_manufacturer` lists every WMI a manufacturer holds
(TOYOTA: 34). `us_nhtsa_makes_for_manufacturer` is the manufacturer→makes join: TOYOTA answers 21
rows across four makes — TOYOTA 14, LEXUS 5, MAZDA 1 through the joint venture, SUBARU 1. The
decode laws of 0.3.118 hold row-wise (HTTP 200 is never read as a clean decode; a garbage VIN
carries the decoder's own correction in its Suggested VIN row), an unknown WMI, make or variable
name is an honest empty answer, and every face carries the same public-domain grant.

### 0.3.118 — NHTSA vPIC and NCEI daily summaries: the U.S. pair (transportation 24 → 28, esg 24 → 25)

Five faces on two new providers. NHTSA vPIC is the U.S. vehicle decoder and registry:
`us_nhtsa_vin_decode` is one VIN's 154-variable card — `--extended` answers the same 154
variables and fills three of them with the NCSA classification names (body type, make, model).
The decoder never refuses: it answers HTTP 200 for garbage too, so the face surfaces the
verdict (`ErrorText`, `error_codes`) verbatim and reports `decoded_clean` only when the message
starts `0 -`; a null in the card means NHTSA has no data on that variable, never that the
vehicle lacks the feature (the upstream's own note rides the envelope). `us_nhtsa_makes` is the
12,491-make register or the makes of one vehicle type (`--vehicle-type car` → 195);
`us_nhtsa_models` and `us_nhtsa_manufacturer_details` are contains-match searches — Honda
answers 362 model rows across two registered makes, TOYOTA answers 15 manufacturers including
the MAZDA TOYOTA joint venture; an unknown name or type is an honest empty answer. NOAA NCEI:
`us_ncei_daily_summaries` is the GHCN daily-summaries rows of one or more stations over a date
window — `--units standard|metric`, and without units the raw GHCN tenths strings; an unknown
element is dropped silently, an unknown station is an empty answer (there is no station-lookup
face), and the whole window arrives in one body (limit/offset are local slices; no row ceiling
was met at 10,959 rows). Licences read first-hand: NHTSA's Terms of Use say the information on
its site "is considered public information and may be distributed or copied" (public domain);
NCEI states nothing for the data service, so its row carries a note and no licence key.

### 0.3.117 — UK Contracts Finder and the ASIC documents index (procurement 13 → 16, legal 95 → 96)

Four faces on two new providers, both out of the research queue. Contracts Finder, the UK's
national procurement register: `gb_cf_notices` is the site's own keyword search — titles,
descriptions, buyers AND suppliers — with the grammar the site itself documents (a space is OR,
`+` is AND, quotes are a phrase). The search is session-stateful: a single-use form token and a
session cookie, the criteria riding the POST and only the page number riding the GET — so the SDK
replays the flow on every call and serves a repeated search from a 15-minute cache, and an empty
keyword is refused before the wire (the upstream faults on it rather than answering zero rows).
`--stage awarded` opts into the award notices with their values and winners. `gb_cf_notice` is one
notice through the API's v2 lane: the buyer, dates, value, CPV codes, and every award with the
winner's name and Companies House number (the buyer's named contact and the publishing officers'
email addresses are dropped). `gb_cf_ocds_releases` is the OCDS 1.1 releases package by
publication window, walked with the returned cursor. The host rate-limits its whole site — its
ceiling sits between about 15 calls per two minutes (clean) and the bursts it refused with a
2-minute Retry-After — so the SDK sends one request every ten seconds. ASIC (Australia):
`au_asic_documents` is the documents index behind the site's search — 9,925 media releases,
reports, regulatory guides, consultation papers, information sheets, forms, legislative
instruments and news items with their document numbers (26-299MR, RG 271, CP 343 …); every filter
is local. Licences read first-hand: Open Government Licence v3.0 at Contracts Finder (footer,
terms page and the OCDS envelope's own license field); CC BY 4.0 at ASIC for the document classes
its copyright page names — the two it does not name (speech, article) carry a
permission-required licence and are left out unless `--include-unlicensed` is given. Held for a
ruling, measured but not shipped: the UK Financial Ombudsman Service decisions search (its legal
page forbids reproducing or storing any part of the site in a retrieval system without prior
permission, and the decisions pages state no exception).

### 0.3.116 — central banks, the U.S. Treasury and Statbel (economy 49 → 58)

Nine faces, three of them on a provider that already existed. The ECB Data API beyond the
reference rates: `ecb_dataflows` lists the 106 dataflows, `ecb_dataflow` gives one flow's
dimensions in key order with the codelist each draws on (codes on request, one codelist per call —
the everything-at-once form is 22–23 MB on some flows), and `ecb_data` returns the observations of
any flow as rows; a key is required, because a flow asked without one ran 121 seconds and timed
out. Norges Bank's SDMX API: `no_norges_bank_dataflows`, `no_norges_bank_dataflow`,
`no_norges_bank_data` — there the `format=` parameter decides the representation, and an empty
result is a 404 that the face tells from an unknown flow. The U.S. Treasury's Fiscal Data:
`us_treasury_tables` is the 184-endpoint catalogue frozen from the publisher's own table (no wire
call) and `us_treasury_data` queries one table with filters, columns and sort — every invalid
request upstream answers the same 404, so the table, the page bounds and the filter grammar are
checked before the call, and an impossible date (which upstream silently reads as "no data") is
refused. Statistics Belgium: `be_statbel_datasets` is the open-data catalogue as DCAT — 489
datasets with titles in three languages, periods, keywords and download links; Belgium is the
SDK's 40th jurisdiction. Licences were read first-hand at all four (the ECB's reuse conditions,
Norges Bank's copyright terms, the Treasury's open-data statement, Statbel's CC BY 4.0) and the
`ecb_fx_rates` row now carries the ECB's statement. Worth knowing: write `--sort=-record_date`
joined (a detached `-record_date` reads as an option); when Statbel resets the connection, look at
the egress before the host — direct connections answer 200 while a proxy's exit is reset (measured
same-second on 2026-12-18; the file host's "time windows" of the day before were one proxy sampled
over time). The face retries and reports unavailable honestly; `NO_PROXY=doc.statbel.be` takes a
proxy out of the path.

### 0.3.115 — Denmark's and Ireland's statistical offices: StatBank API v1 + CSO PxStat (economy 40 → 49)

Nine faces on two new providers, keyless, in two already-held jurisdictions. Denmark:
`dk_dst_subjects` / `dk_dst_tables` / `dk_dst_tableinfo` / `dk_dst_data` — the StatBank API v1
(all four endpoints POST; the body is the flat values form — the PxWebApi nested selection shape
is silently ignored here and reads as "no values selected") with the documented expressions
(`*`, `(1)`, `(-n+3)`, `>=A<=B`, `*K1`, `sum(a;b)`), a 1,000,000-cell ceiling for the
non-streaming formats (`bulk` is the streaming escape the ceiling does not touch), and NO status
channel: a withheld figure arrives as the table's suppressedDataValue literal — the metadata face
names it, the data face never re-interprets it. Note that plain `json` is NOT a StatBank format
(the parseable set here is jsonstat/csv/bulk). Ireland: `ie_cso_subjects` /
`ie_cso_collections` / `ie_cso_tables` / `ie_cso_metadata` / `ie_cso_data` — the CSO PxStat
JSON-RPC navigation plus the PxAPIv1 lane the CSO documents as emulating Statistics Sweden's:
`ie_cso_collections` answers every cube updated since a date (the release-tracking lane; the
undated collection is a 13,329-cube monolith), metadata carries the note footnotes with the
contact person stripped, and an unknown value code answers HTTP 200 with an EMPTY extract — the
face reports it as not-found, never as data. Both offices licence their statistics CC BY 4.0
(verbatim: Denmark's statement lives on the API manual itself, api.statbank.dk; Ireland's on the
Copyright Policy page).

### 0.3.114 — PxWebApi v2 pair: Statbank Norway + the SCB Statistical Database (economy 32 → 40)

Eight faces on two new providers, keyless, in two already-held jurisdictions — and ONE piece of
software behind both: PxTools/PxWebApi v2, apiVersion 2.3.2 measured on each host. Sweden:
`se_scb_tables` searches the Statistical Database catalogue (2,846 tables in English, 4,320 in
Swedish — the English catalogue is a subset, so --lang is never hidden) and `se_scb_tables_data`
extracts with the documented expressions (`*`, `top(n)`, `from(CODE)`, `*`/`?` masks), turning
JSON-stat 2.0 into labelled rows. Norway: `no_ssb_tables` / `no_ssb_tables_metadata` /
`no_ssb_tables_data` / `no_ssb_code_lists` — the same API on Statbank Norway (3,792 live
tables; the office's guide asks to avoid the 07:55–08:15 release peak and states 800,000 cells
and 30 queries a minute per IP; SCB states 150,000 cells and 30 calls per 10 seconds). Both
offices licence their statistics CC BY 4.0 (verbatim on their terms pages). Walls worth knowing
before you call: every variable whose metadata says elimination=false must be selected (the
measure always is), a withheld figure is null with a marker under status, an unknown codelist
id answers an empty-body 500, and a selection that outgrows the URL is POSTed as the JSON body
the API documents. v1 (the booklet's lanes) stays available for a transition period; v2 is the
documented present.

### 0.3.113 — the govinfo hearings pair, completed (legal 93 → 95)

Two faces on one new provider, keyless, in an already-held jurisdiction. The pair's first merge to
main (MR !513, on the unreleased 0.3.112 line) was UNUSABLE through the SDK, so 0.3.113
is its first release: all three endpoints answer XML or HTML, and an operation that does
not declare `accept: "text"` is judged "2xx non-JSON" by the transport and fails on every call — with
a message that blames a WAF bot challenge. The probe decoded the bodies itself and the offline tests
mocked the layer that decides, so neither saw it; the tests now stub the socket and run the real
transport above it. The live door then found four more defects under a green first run: a title that
carried its own tag, a witnesses field that held a two-line heading, a year floor and a package range
copied from the research booklet without being measured (1994 answers 80 packages; the years before
1993 are sparse), and honorific-plus-surname mentions counted as speaking turns.
`us_govinfo_hearings_index` lists one year's Congressional hearing packages from govinfo.gov's
collection-year sitemap (933 for 2024; 1,359 for 2010) — a year without a sitemap answers not-found.
`us_govinfo_hearing` returns one hearing's card: the publisher's structured metadata (MODS — title,
congress, chamber, the date held, the committee and subcommittee, the bills, the serial), the
witnesses named in the MODS record, and the transcript's speaking turns by speaker, each resolved as
witness / committee member / neither (the MODS committee list is the roster, not the attendance;
154 turns by 12 speakers on the measured hearing). Lean rows carry everything except the transcript
text and the roster; `--full` adds them. The face states nothing about reuse rights: no publisher
licence statement was read.

Three defects found while clearing the 0.3.112 test debt are fixed in the same release. **A cut body no
longer escapes as a traceback**: when an upstream closes mid-body (`http.client.IncompleteRead`) or breaks
off in the status line, the call is retried like a connection reset and then answers
`upstream_unavailable` — before, the raw exception passed through the SDK's error contract. **The four
LuxSE sitemap enumerations refuse an invalid `--offset` / `--limit` before any request** (they used to
download the sitemap first — about 1 MB for the issuers). **`de_xetra_newsboard` refuses an unknown
`--venue` before any request** (it used to download the RSS feed first).

### 0.3.112 — the job-postings septet (company 197 → 203, economy 31 → 32)

Seven faces on five new providers, all keyless, in five already-held jurisdictions. Sweden:
`se_jobtech_jobsearch` searches the national job-ad register with the official employer filter and
`se_jobtech_ad` returns one ad's card — the data is CC0 by the API's own OpenAPI spec, and named
contact persons never enter a row. Ireland: `ie_jobsireland_jobs` pages the public vacancy store
(a server-fixed 100 rows per call — pageSize is ignored upstream) and `ie_jobsireland_job` returns
the vacancy card with the JD text and the application channel. Norway:
`no_nav_arbeidsplassen_jobs` searches NAV's board through the site's own RSC lane (an embedded site
surface, stated as such), paged by `from` — 25 ads a page. Singapore: `sg_mycareersfuture_jobs`
searches MyCareersFuture with the employer's UEN (the Acra registration number) on every row.
Canada: `ca_jobbank_postings_bulk` fetches one month of the national Job Bank's open-data archive —
65 verbatim columns, the employer anonymized by the publisher (a snapshot id stands in), so it is
a labour-market face in the economy domain. Licence keys: the Swedish faces (CC0, declared by the
spec itself) and the Canadian archive (Open Government Licence - Canada). Two booklet-queued faces
were held back: SmartRecruiters and Ashby both sit behind walls (robots disallow / unreadable) and
their terms licence no third-party board reading — the evidence is archived pending a ruling.

### 0.3.111 — the procurement depth sextet (procurement 7 → 13)

Six faces on four new providers, all keyless, all in already-held jurisdictions.
Norway, DOFFIN: `no_doffin_search` rides the search API the register's own web
application builds — text search, the register's facet filters, the published-date
window — and `no_doffin_notice` returns one notice's card: the winners, the
tenders received, the TED id and the CPV code family. A search can reach its
1,000 most relevant hits and the SDK refuses a deeper page before the wire.
Finland, Hilma: `fi_hilma_notices` searches the 165,441-notice corpus with the
upstream's own OData filters — kind, buyer business id (the Y-tunnus that joins
the BIS register), value and date windows — and award rows parse the winners
string into name + business id; `--full` adds descriptions, lots (each with its
own award figures and winners) and the thirteen strategic-procurement flags.
France, BOAMP: `fr_boamp_ods` searches the 1.74-million-notice bulletin through
the publisher's documented OpenDataSoft API — the third human-use-API-exception
face: the host's robots.txt disallows /api/ for crawlers, while the publisher
registers this exact API on data.gouv.fr under the Licence Ouverte — and
`fr_boamp_counts` groups the same corpus by nine fields (department, nature,
buyer, winner…). Department codes follow the register's own spelling: departments
below 10 are stored without the leading zero and Corsica is 20A / 20B, so both
spellings are sent and an INSEE code finds the same notices. Canada:
`ca_opencanada_ckan` lists the open-data procurement dataset families (the
CanadaBuys tender, award and contract-history registers among them) with their
licences and their resource files — the catalogue lists the files and never reads
them. Politeness: open.canada.ca declares Crawl-delay: 20, so both Canadian
providers share one request per 20 seconds — the slowest tier in the SDK.
Licence keys: BOAMP (Licence Ouverte) and the Canadian catalogue (Open Government
Licence - Canada); DOFFIN and Hilma state no reuse terms and carry none.

### 0.3.110 — the legal legislation quartet (legal 89 → 93)

Four faces on three new providers. Germany, Gesetze im Internet: `de_gesetze_law` returns one
federal law's norms in document order with a kind for each (section, heading, repealed
placeholder, table of contents, the law-level record; the path is case-sensitive and a norm's
text is read from its text block only), and `de_gesetze_laws` is the A-Z law index — 6,002 laws
across 26 pages, every entry carrying its URL abbreviation, its official abbreviation and its
full title, with a local search over all three. The UK, legislation.gov.uk: `gb_legislation_data`
returns one Act's or statutory instrument's provisions from the official data.xml — one row per
provision with its number, its heading and the part it sits in; `--full` adds the text. A
document published as PDF only answers its metadata and no rows. The SDK paces this host at one
request every five seconds, as its robots.txt asks; the data are under the Open Government
Licence v3.0. Sweden, the Riksdag: `se_riksdagen_sfs` searches the statute corpus server-side,
pages through it and returns one statute's card with its whole text; free reuse with the
Riksdagen stated as the source. The German statute texts are official works under §5 UrhG (no
copyright). The host of the Riksdagen data intermittently resets connections — the SDK retries.

### 0.3.109 — six new security faces (security 11 → 17)

The Canada Cyber Centre alerts-and-advisories archive (`ca_cccs_alerts` — 6,600+ records back to
2016 in one payload; serial / type / state filters are local, and the derived text stops at the
upstream's English/French seam), the CERT-EU advisory feed (`certeu_advisories`), the Swiss BACS
warnings (`ch_bacs_warnungen` — the language sitemap is the index, `--slug` fetches one page into
a card), CISA's ADP Vulnrichment records (`cisa_vulnrichment` — SSVC decision options, CVSS
metrics and exploited stamps; a CVE without an enrichment record answers not-found), the CERT-FR
advisory feed (`fr_certfr_feed`) and the GitHub Advisory Database (`github_advisories` —
server-side severity / type / ecosystem / CVE / affects filters and the GHSA card). Three faces
carry licence keys (GitHub Advisory Database CC-BY-4.0, CISA Vulnrichment CC0, CERT-FR under the
Etalab open licence); the Canada, CERT-EU and Swiss faces state their terms as licence notes.
Probed live 2026-12-14.

### 0.3.108 — the economy catalogue trio (economy 28 → 31)

`eurostat_dataflows` (the Eurostat dataflow catalogue, 8,200+ flows in one payload; search and
slicing are local), `eurostat_dataflow` (one flow's metadata card — names in en / fr / de, the
DOI, the observation count, the period span, the update stamps and the metadata links) and
`oecd_sdmx_dataflows` (the OECD SDMX catalogue, 1,557 flows over 52 agencies; each row's
`flow_ref` is the catalog form `oecd_sdmx_series --flow` takes). Licences: the Eurostat faces
carry Eurostat's own free-reuse notice; the OECD face carries no licence key (its terms page is
not readable from our egress). Probed live 2026-12-11/14.

### 0.3.107 — the Dutch NDW API family depth (transportation 22 → 24)

`nl_ndw_emission_zones` — the Dutch zero-emission and environmental zones (gazette regulation
ids, vehicle exemptions, validity windows and geometry; the upstream's robots.txt disallows all
crawling while its own documentation publishes this exact endpoint under a CC0 1.0 open-data
licence, so the SDK calls the documented endpoint only) and `nl_ndw_fiets_gis` — the
bicycle-count GIS snapshot (it has grown tenfold since the first survey as authorities keep
onboarding; the licence is two layers: a per-record licence category over the NDW domain CC0).
Both faces refetch on every call — the upstream sends no-store / no-cache. Probed live
2026-12-11.

### 0.3.106 — the national-CERT fill (security 7 → 11)

The Dutch NCSC advisory index and single advisory (the SPA's own data file; CSAF exists only
from 2024 and older advisories fall back to the PGP-signed text — read, signature not verified;
CC0), Austria's CERT.at five-feeds-as-one face (the operator states no reuse licence, so the
face carries no licence key) and Sweden's CERT-SE full-text feed (free use with the source
stated, per the parent authority's terms). Both feed faces carry a lean default — the lead and
derived CVE ids; `--full` adds the whole text — and every filter is local. Probed live
2026-12-11.

### 0.3.105 — the esg fill (esg 15 → 24)

US National Weather Service alerts, point forecasts and station observations (the first face
shipped under a documented exception: the upstream's robots.txt disallows crawlers while its own
documentation publishes the API "free for use for any purpose" — the SDK calls the documented
endpoints only; the API requires an identifying User-Agent — set `AGENTDATA_CONTACT`), GBIF
species / occurrence / dataset search (every row carries its licence URL; the occurrence face
returns open licences only by default and reports the unrestricted query's licence split), and
the German DWD regional averages (a 145-year monthly series; CC BY 4.0 + EU high-value dataset).

### 0.3.104 — the energy depth round (esg 12 → 15, economy 24 → 28)

NESO grid carbon intensity x3 (half-hourly national intensity, generation mix, regional
intensity; CC BY 4.0), the Elexon Balancing Mechanism dataset catalogue + data door (84 datasets;
unknown parameter names are refused locally because the upstream silently ignores them; BSC Open
Data Licence), AEMO's monthly NEM price & demand files (a 25-year archive with era-aware
parsing) and the NEMweb rolling report directory.

### 0.3.103 — the transportation road-infrastructure axis (transportation 9 → 22)

Transport for London x3 (OGL v2.0), Fintraffic Digitraffic x5 (CC BY 4.0; gzip is mandatory on
this host and the weather v1 family retires 2027-04-13), the Dutch NDW open-data file index
(CC0), DriveBC Open511 x2 (OGL-BC) and the US DOT Socrata catalog + resource-rows doors. The
first licence-gated hold: OpenSky reads clean technically but its terms restrict for-profit use,
so no face ships for it.

### 0.3.102 — parameter-census repairs (company)

The Singapore Exchange faces moved to the curl transport (an upstream TLS-fingerprint gate the
stdlib stack cannot pass while curl answers the same requests). Company census completed: zero
dead parameters found across the domain.

### 0.3.101 — parameter-census repairs (legal)

A Korean sanctions excel lane that started answering a WAF block page now fails cleanly instead
of crashing, a Polish decision register behind a WAF page now reports the gate instead of an
honest-looking zero, and the CourtListener search gate is documented (the anonymous lane is
dead; bulk history still rides the S3 archives).

### 0.3.100 — the esg environmental trio (esg 8 → 12)

The Copernicus Data Space product catalogue, the England flood-monitoring station register
(OGL v3) and the MET Norway point-forecast and sun-times faces (NLOD 2.0 + CC BY 4.0; their
terms require a self-identifying User-Agent — set `AGENTDATA_CONTACT`).

### 0.3.99 — healthcare parameter-census repairs

`dailymed_spls --sections` now answers the standard section trio as documented, and
`ca_mdall_licence` parses French-label dossiers into the same canonical fields as the English
ones.

### 0.3.98 — four new national-statistics providers (economy 20 → 24)

The ABS (Australia) SDMX dataflow catalogue, CBS StatLine OData (Netherlands), the ONS datasets
directory (UK) and the Statistics Canada product bundles. All four carry licence keys (CC BY
4.0 / OGL).

### 0.3.97 — three new research providers (research 23 → 26)

Wikidata entity cards, PubChem compound slices and UniProtKB protein records via the EBI
Proteins API.

### 0.3.96 — the security trio (security 4 → 7) + per-face licence keys

The MITRE ATT&CK STIX snapshots, the authoritative CVE Record 5.x point lookup and the NVD CVE
API 2.0 search. This release also introduced per-face licence keys (`license` /
`license_note` / `license_evidence`) in the packaged face catalogue.

### 0.3.95 — the ATS + occupations batch (company 195 → 197, research 22 → 23)

The Greenhouse and Lever public job-board pairs, the EU ESCO skills/occupations taxonomy and
Stack Exchange advanced search (per-site CC BY-SA carried verbatim on every row).

### 0.3.94 — parameter-census fixes

FHRS paging uses the upstream's real parameter name (`pageNumber` — page 2 used to come back as
page 1) and UGM contract awards answer an honest `?` when the upstream stops echoing totals
(page_size is walled to 15 live).

### 0.3.93 — abstracts and weakened-upstream repairs

Europe PMC twins default to full records (abstracts included), Crossref / BioRxiv / DataCite
abstracts ride verbatim, NIH RePORTER rows are enriched (grant numbers, budgets, terms), the
UKRI GtR path is repaired after their rebuild and Unpaywall now carries every open-access copy.

### 0.3.92 — the Open Payments + retraction pair (company 194 → 195, research 21 → 22)

The CMS Open Payments sunshine register (catalog / summary / ownership modes) and the Crossref
retraction checker (one DOI GET, three states, the notice corpus searchable).

### 0.3.91 — seven keyless research/healthcare faces (research 19 → 21, healthcare 34 → 38)

EconStor search + PDF, the GDELT rolling-window manifest, the EMA EPAR identity card, the Merck
Manual lab-test matrix, NICE guidance and the USPSTF recommendations.

### 0.3.90 — OpenAlex usage repairs

`--select` accepts friendly field aliases and refuses unknown keys locally, rows gain `pdf_url`
and `relevance_score`, and upstream error bodies now surface inside the SDK's error messages.

### 0.3.89 — ClinicalTrials.gov parameter repairs

Status and dates populate on every row, `--fields` accepts comma-separated SDK names with local
translation to the upstream tokens, and slim projections ride verbatim.

### 0.3.88 — the research read + enrichment layer (research 11 → 19)

arXiv full-text sections via ar5iv, Europe PMC citations and full text, DataCite DOIs, DOAJ
articles, Hugging Face daily papers, OpenAlex venues and Unpaywall open-access copies.
PubMed's eutils gate is documented as a negative.

### 0.3.87 — release-infrastructure repair (no SDK changes)

The catalog freshness gate now works in both repository layouts.

### 0.3.86 — the research discovery repair

Free-text search with curated aliases (Chinese and English topic words route to the right
face), OpenAlex abstracts and venues projected, date / work-type / sort filters, and a new
Europe PMC literature face. arXiv is documented as out (robots).

### 0.3.85 — the US pillar (company 192 → 194, legal 87 → 89)

The SEC 13F filing roster, the SEC DERA quarterly financial-statement data sets, and the BIS
EAR Part 744 entity list + supplements.

### 0.3.84 — the discovery contract

Every capabilities answer is version-stamped, `--query` free-text search with curated aliases
(Chinese and English), and per-domain degradation instead of cascading failures.

### 0.3.83 — the Luxembourg Stock Exchange family (company 186 → 192; the SDK's 39th
jurisdiction)

Indices, issuers, bond programmes, the securities universe and issuer/security detail cards
with LEI bridges.

### 0.3.82 — the Singapore Exchange family (company 180 → 186)

Securities, corporate info, corporate actions, circulars, financial reports and short-sell
data — identity projections only (the market-data red line).

### 0.3.81 — the Taiwan first batch (company 165 → 180; the SDK's 38th jurisdiction)

TWSE listed/delisted universes and seven openapi registers, TPEx profiles / financials /
directors / foreign holdings, and the MOPS company search + material-info stream. A transport
extension for SKI-less certificates lands here.

### 0.3.80 — the short-selling / holdings vertical (company 153 → 165)

Holder-level short positions across the UK FCA, NL AFM, IE CBI, NO SSR, FI FIN-FSA, DK FSA,
SE FI and HK SFC registers, plus substantial holdings and directors' dealings.

### 0.3.79 — the Frankfurt search family + the EQS disclosure wire (company 145 → 153)

The Boerse-Frankfurt equity / ETP universes, index ranking and criteria dictionary, and the EQS
news search, articles, company feeds and latest wire.

### 0.3.78 — the TMX Canada family (company 132 → 145)

The TSX company directory (search / recent listings / delisted / suspended), the profile card,
short interest, insiders, index constituents, filings metadata, dividends, instrument search
and the Wall Street Horizon events gateway — plus a fix that lets the Nasdaq Nordic engines'
cache settings engage.

### 0.3.77 — the Nasdaq Nordic screener family + the MFN disclosure wire (company 119 → 132;
the SDK's 37th jurisdiction)

The four-venue universe (Copenhagen / Stockholm / Helsinki / Iceland), indexes and members,
instrument cards, fundamentals, trading halts, ETFs and the group resolver — plus Modular
Finance's Nordic news wire.

### 0.3.76 — the London Stock Exchange family (company 109 → 119)

The 62,713-page security universe, security master cards with ISIN / SEDOL / MIC, RIC lookups,
fundamentals, issuer addresses and profiles, the RNS archive and full RNS article text.

### 0.3.75 — the SEC holdings-disclosure trio (company 106 → 109)

Institutional 13F holdings, insider Form 4 transactions and Schedule 13D/G activist stakes.

### 0.3.74 — the UK FCA data-API family + the EU ESEF register (company 100 → 106, legal
87 → 89)

The FCA's four search indexes (NSM, Official List, daily activity, FIRDS) and the European
single-electronic-format filings corpus with per-LEI facts.

### 0.3.73 — the Xetra/Frankfurt universe trio + the KRX Global pair (company 95 → 100)

The Deutsche Börse T7 all-tradable-instruments CSV, the rolling newsboard and full-history
search, and the KRX Global listed universe and indices.

### 0.3.72 — the NZX trio + the SIX official-notices pair (company 90 → 95)

The New Zealand exchange master and company cards, and the SIX Swiss Exchange notices
pipeline.

### 0.3.71 — the CSE exchange pair + the HKEX disclosure-of-interests deep dive (company
85 → 90)

The Canadian Securities Exchange listed universe and company cards, and the HKEXs'
disclosure-of-interests filters.

### 0.3.70 — the exchange universes + the HKEX deep dive (company 80 → 85; 35 → 36
jurisdictions — Hong Kong joins)

The Wiener Börse universe (German number parsing), the ASX three-band CSV, the HKEX securities
list (17,336 rows) and the HKEXnews search + document faces.

### 0.3.69 — the SEC filing-document body fetch (company 79 → 80)

Raw 8-K / 10-K / exhibit bytes by URL or by CIK + accession.

### 0.3.68 — the exchange faces (company 74 → 79)

The SIX Swiss command API, the Euronext venue resolver, the Borsa Italiana quote card and the
JPX listed universe + issue cards.

### 0.3.67 — SEC full-text search census mode

Exact whole-window sweeps with a budget, entity filters and overflow reporting.

### 0.3.66 — the SEC XBRL structured-facts family (company 70 → 74)

Company concept, company facts, market-wide frames and the ticker ↔ CIK directory.

### 0.3.65 — the CFTC opinions & adjudicatory orders register (legal 86 → 87).

### 0.3.64 — the negative lists (legal 82 → 86)

The UK NMW named-and-shamed rounds and the CFTC RED List + reparation decisions.

### 0.3.63 — the enforcement depth wave (legal 77 → 82)

The JP JFTC decision pair, the IN CCI antitrust / combination registers and the AU ACCC actions
feed.

### 0.3.62 — the legal depth wave (legal 73 → 77)

The NL ACM publications pair, the ES CNMV sanctions register and the KR FSS sanctions excel
lane.

### 0.3.61 — FR administrative-courts judgments + the US OCC enforcement database (legal
70 → 73).

### 0.3.60 — the rulings / registers cluster (legal 57 → 70, company 69 → 70)

AU legislation titles, BR CADE cases, CA CBSA advance rulings, the DE Bundestag lobby register,
the DK FSA supervision archive, the IT AGCM trio, the PL UOKiK decisions pair, the US CBP CROSS
rulings and BR BNDES financing.

### 0.3.59 — the enforcement / party-finance first slice (legal 49 → 57)

The EU CJEU case-law search, the FR AMF sanctions / transactions pair, the LV KNAB party-finance
pair, CH EFK party financings + FINMA enforcement news and the IN India Code search.

### 0.3.58 — same-stack widening (company 62 → 68, legal 47 → 49, healthcare 33 → 34)

The FDIC BankFind sibling quartet, the FR INPI accounting-ratio pair, the CA ASC enforcement +
BCSC disciplined faces and BR CNES facilities.

### 0.3.57 — the gazette axis (company 59 → 62, legal 46 → 47)

The ES BOE table of contents, the ES OEPM IP gazette and the TR KAP member / disclosure pair.

### 0.3.56 — the register / IP axis (company 54 → 59, legal 44 → 46, healthcare 32 → 33)

The DE company register search, the JP trademark / patent / design trio, KR patents, the JP
NAVII facility directory and the KR statutes / precedents pair.

### 0.3.55 — the MX legal pair + NL case law + the MX mining cadastre (legal 41 → 44, esg
7 → 8)

The MX CNV sanctions and SABG barred-servants registers, the NL Rechtspraak case-law search
and the SGM mining concessions.

### 0.3.54 — the transportation domain is chartered (the SDK's ninth domain; 180 → 182 faces)

The transport-compliance faces move to their own command namespace (names and parameters
unchanged), plus the Canada civil-aircraft register search and aircraft dossier pair.

### 0.3.53 — the FR Regafi register + UK FHRS + US NPPES (company 53 → 55, healthcare
31 → 32)

The ACPR financial-sector register and authorisation timelines, the UK Food Hygiene Rating
search and the US NPPES organisation registry.

### 0.3.52 — the discovery surface

`agentdata capabilities` renders the whole face table straight from the command tree (it cannot
drift), with catalog lines, metavar fixes and abbreviations disabled.

### 0.3.51 — the enforcement tier-two trio + the US carrier census (legal 38 → 41, company
52 → 53)

The FR competition fine ledger via its official mirror, the IT ARERA decision library, the US
CFTC enforcement table and the FMCSA carrier census (4.5M rows, full history).

### 0.3.50 — the enforcement / party-assets sextet (legal 32 → 38; the SDK's first EE and UA
jurisdictions)

The US FERC eLibrary, the IE lobbying register, the EE ERJK pair and the UA NAZK pair.

### 0.3.49 — the US city-license trio (company 49 → 52)

The Chicago, Los Angeles and NYC license registers (SoQL verbatim channels).

### 0.3.48 — the US state-license pair (company 47 → 49)

The Texas TDLR all-licenses register and the Washington DOH credential register (birth years
stripped — the PII red line).

### 0.3.47 — the Austrian RIS open-data pair (legal 30 → 32)

Sixteen judgment shards (1,008,601 documents) and the consolidated federal law (442,058
documents).

- The **code** in this repository is licensed under the license in
  [LICENSE](https://github.com/dicaria/agentdata/blob/main/LICENSE).
- The **data** returned by the SDK is governed by the terms of each upstream
  source; the SDK grants no data rights. See
  [TERMS.md](https://github.com/dicaria/agentdata/blob/main/TERMS.md).

## Contact

- Questions, bug reports, and data-coverage requests:
  [GitHub issues](https://github.com/dicaria/agentdata/issues) or
  **contact@dicaria.com** (see
  [CONTRIBUTING.md](https://github.com/dicaria/agentdata/blob/main/CONTRIBUTING.md))
- Hosted-corpus credentials: self-serve — sign up at <https://dicaria.com/console> and
  create an API key; service inquiries: **contact@dicaria.com**
- Security reports: **contact@dicaria.com** — please don't open a public
  issue; see [SECURITY.md](https://github.com/dicaria/agentdata/blob/main/SECURITY.md)
- Conduct issues: **contact@dicaria.com** (see
  [CODE_OF_CONDUCT.md](https://github.com/dicaria/agentdata/blob/main/CODE_OF_CONDUCT.md))

"""research cli — domain command-face registration (split per domain in 0.2.6, migrated from the root cli.py).

register(v, g): registers verb-compat faces + flat commands onto the domain subparser (g = root _leaf_globals
factory, passed in as a parameter to avoid a cli <-> domain-cli cycle); FLAT = flat dispatch table, merged by
the root cli for main to use.
"""
import argparse

def register(v, g):
    f1 = v.add_parser("ar5iv_fulltext_html", parents=[g()],
                      help="arXiv full text via the ar5iv LaTeXML conversion (section map)",
                      description="arXiv full text via the ar5iv LaTeXML conversion (realtime, local execution; /html/{arxiv_id}; THE COMPLIANT arXiv READING GATE — ar5iv is robots-clean (only /log/ banned) where arXiv itself is blanket Disallow:/; the face returns a SECTION MAP (title + abstract + h2 headings), not the 283 KB body — the html_url hands the raw page to whoever needs it whole; two id shapes: new-style YYMM.NNNNN[vN] (2409.05591v2) and old-style category/NNNNNNN[vN] (cs/0112017); unknown ids 404 = upstream_not_found)")
    f1.add_argument("--arxiv-id", dest="arxiv_id", required=True,
                    help="arXiv id (2409.05591v2 or cs/0112017; arXiv:/abs-URL wrappers are stripped)")

    f2 = v.add_parser("biorxiv_details", parents=[g()],
                      help="bioRxiv/medRxiv preprint metadata window stream",
                      description="bioRxiv/medRxiv preprint metadata window stream (realtime, local execution; /details/{server}/{from}/{to}/{cursor}; 0.3.88 E28 parameterizes the server segment — closed set biorxiv|medrxiv; authors arrive as a semicolon-joined string and jatsxml is a full-text XML URL, not inline — full-text bulk belongs to the jatsxml_url links; message counts are strings upstream, normalized here)")
    f2.add_argument("--from-date", dest="from_date", required=True, help="Window start YYYY-MM-DD")
    f2.add_argument("--to-date", dest="to_date", required=True, help="Window end YYYY-MM-DD")
    f2.add_argument("--cursor", type=int, default=0,
                    help="Row start offset, NOT a page index (census 2026-12-07 raw-probed: cursor=1 shifts one row, cursor=30 skips 30 rows to a disjoint page; page through with cursor += count of the previous page)")
    f2.add_argument("--server", default="biorxiv", help="Upstream server (closed set: biorxiv|medrxiv; 0.3.88 E28)")

    # —— 0.3.92 E30: the retraction lane (slot: crossref_retractions < crossref_works) ——
    f3 = v.add_parser("crossref_retractions", parents=[g()],
                      help="Crossref retraction lane: DOI verdict + notice search",
                      description="Retraction checking over the DOI registry (realtime, local "
                                  "execution; filter=update-type:retraction, 82,421 notices "
                                  "2026-12-07). --doi → THE DOUBLE-LINK VERDICT: one GET "
                                  "/works/{doi} answers status retracted (updated-by carries the "
                                  "notices) / retraction_notice (this DOI IS one) / not_marked, "
                                  "plus the publisher's 'RETRACTED:' title stamp; entries carry "
                                  "source retraction-watch (w/ record-id) | publisher verbatim. "
                                  "--query → notice search (query.bibliographic), each row's "
                                  "update_to[] pointing at the original work(s); a bare call "
                                  "browses newest notices. THE ENUM-FIRST LAW: type:retraction "
                                  "and relation-type:is-retraction-of both 400 — update-type is "
                                  "the only door (booklet 756)")
    f3.add_argument("--doi", default=None,
                    help="The work to check (e.g. 10.1177/1758835919874651) — verdict mode")
    f3.add_argument("--query", default=None, help="Title-shaped search over retraction notices")
    f3.add_argument("--rows", type=int, default=25, help="Notice rows (1-100)")
    f3.add_argument("--cursor", default=None,
                    help="Deep-pager cursor ('*' first page, then next_cursor; bypasses the 10,000 wall)")
    f3.add_argument("--from-pub-date", dest="from_pub_date", default=None,
                    help="Notice window start YYYY-MM-DD (upstream filter: from-pub-date)")

    f3b = v.add_parser("crossref_works", parents=[g()],
                       help="Crossref works search with funder bridge",
                       description="Crossref works search with funder bridge (realtime, local execution; query full-text × funder DOI (filter=funder:) × award_number (filter=award.number:, requires --funder) × from/to publication window combine AND; award numbers live only inside rows' funders[].award — select cannot fetch them (probe: select-not-available); offset+rows ≤ 10,000 documented upstream wall — deep paging switches to --cursor, the official deep-pager channel (0.2.9 audit)")
    f3b.add_argument("--query", default=None, help="Full-text query")
    f3b.add_argument("--funder", default=None, help="Funder DOI (e.g. 10.13039/100000001 = NSF)")
    f3b.add_argument("--award-number", dest="award_number", default=None,
                     help="Award/grant number (requires --funder)")
    f3b.add_argument("--from-pub-date", dest="from_pub_date", default=None,
                     help="Publication window start YYYY-MM-DD (upstream filter: from-pub-date; 0.2.9 audit)")
    f3b.add_argument("--to-pub-date", dest="to_pub_date", default=None,
                     help="Publication window end YYYY-MM-DD (upstream filter: until-pub-date; 0.2.9 audit)")
    f3b.add_argument("--rows", type=int, default=25, help="Rows (upstream param: rows; 1-100 politeness, upstream doc cap 1000)")
    f3b.add_argument("--offset", type=int, default=0, help="Result offset (offset+rows ≤ 10,000; mutually exclusive with --cursor)")
    f3b.add_argument("--cursor", default=None,
                     help="Deep-pager cursor ('*' for first page, then feed next_cursor; bypasses the 10,000 offset wall; 0.2.9 audit)")

    f4 = v.add_parser("datacite_dois", parents=[g()],
                      help="DataCite DOI metadata search (datasets/software/preprints)",
                      description="DataCite DOI metadata search (realtime, local execution; GET /dois?query=&page[size]=&page[number]= — the bracket pagination is upstream verbatim and the %5B%5D encoding is live-accepted; the outputs Crossref does not mint: datasets, software, preprints, images; creators[].affiliation rides the rows; query required — a bare /dois walk spans the whole 643k+ registry, bulk semantics; page_size 1-1000 upstream wall)")
    f4.add_argument("--query", required=True, help="DataCite search term (e.g. climate)")
    f4.add_argument("--page-size", dest="page_size", type=int, default=25,
                    help="Results per page (upstream param: page[size]; 1-1000)")
    f4.add_argument("--page", type=int, default=1, help="Page number (upstream param: page[number]; 1-based)")

    f5 = v.add_parser("doaj_articles", parents=[g()],
                      help="DOAJ open-access-journal article search",
                      description="DOAJ open-access-journal article search (realtime, local execution; GET /api/search/articles/{q}?pageSize=&page= — the query is a PATH segment, verbatim upstream shape; THE CLAMP LAW: pageSize=101 requested answers 200 with pageSize 50 — upstream clamps silently, so the local wall is 1-50; bibjson quirks served: identifiers typed doi/pissn/eissn, journal a nested block, fulltext link pulled out of link[] type=fulltext; robots /search prefix does not touch /api/search/)")
    f5.add_argument("--query", required=True, help="DOAJ article search term")
    f5.add_argument("--page-size", dest="page_size", type=int, default=25,
                    help="Results per page (upstream param: pageSize; 1-50 — a requested 101 is silently served as 50)")
    f5.add_argument("--page", type=int, default=1, help="Page number (upstream param: page; 1-based)")

    # —— 0.3.97 E34 the entity/compound/protein trio (dictionary slot: doaj_articles <
    # ebi_proteins < econstor_pdf — 'do'<'eb'<'ec'; jurisdiction GLOBAL) ——
    f_ebi = v.add_parser("ebi_proteins", parents=[g()],
                         help="UniProtKB protein entries (EBI Proteins API; accession point lookup XOR gene search)",
                         description="UniProtKB protein entries (realtime, local execution; "
                                     "www.ebi.ac.uk/proteins/api). TWO LANES, XOR: --accession is the "
                                     "point lookup (P38398 = full Swiss-Prot entry: 313 features, 342 "
                                     "dbReferences); --gene is the ACCESSION-ORDERED search — THE "
                                     "TWO-LANE LAW: the canonical Swiss-Prot entry is NOT guaranteed "
                                     "on page one (BRCA1 page one = TrEMBL fragments A0A087WTT3…), "
                                     "info.type on every row is the quality signal, --taxid narrows "
                                     "to one organism. Rows carry identity + names/genes + keywords "
                                     "+ feature/db-reference type counts; the sequence body never "
                                     "rides. Data CC BY 4.0 (UniProt), EBI layer expects "
                                     "attribution; official 200 req/s/user, pinned 0.5/2 polite.")
    f_ebi.add_argument("--accession", default=None,
                       help="UniProtKB accession, point lane (upstream path: /proteins/{accession}; 6 or 10 chars — P38398, A0A087WTT3; gene names refused here)")
    f_ebi.add_argument("--gene", default=None,
                       help="Gene name, search lane (upstream param: gene; e.g. BRCA1 — accession-ordered, check entry_type per row)")
    f_ebi.add_argument("--taxid", type=int, default=None,
                       help="NCBI taxonomy id filter for the gene lane (upstream param: taxid; 9606 = human)")
    f_ebi.add_argument("--limit", type=int, default=10,
                       help="Rows per page, gene lane (upstream param: size; 1-100)")
    f_ebi.add_argument("--offset", type=int, default=0,
                       help="Row offset, gene lane (upstream param: offset)")

    f5a = v.add_parser("econstor_pdf", parents=[g()],
                       help="EconStor record + PDF pointer (OAI GetRecord + citation_pdf_url)",
                       description="EconStor record + PDF pointer (realtime, local execution; OAI GetRecord then the handle page's citation_pdf_url meta — double-evidenced against the visible bitstream href; the record carries THREE identifier systems verbatim (gbv-ppn / hdl.handle.net / RePEc — the RePEc handle joins the economics citation graph) plus title/creators/abstract/series/publisher; identifier = oai:econstor.eu:10419/<N> | 10419/<N> | <N>; robots bans only the DSpace UI search paths, /oai/ and /handle/ are open)")
    f5a.add_argument("--identifier", required=True,
                     help="EconStor OAI id / handle / bare number (e.g. 10419/73976)")

    f5b = v.add_parser("econstor_search", parents=[g()],
                       help="EconStor OAI-PMH harvest walker (economics working papers)",
                       description="EconStor OAI-PMH harvest walker (realtime, local execution; ListIdentifiers, 100 ids/page; the ZBW economics repository — OAI has NO keyword query: --from/--until (YYYY-MM-DD) window by datestamp, --set restricts to a setSpec, --token resumes a previous page; resumptionToken is EXCLUSIVE — any date/set riding along is refused locally (the upstream badArgument); each row carries the 10419/<N> handle number for econstor_pdf)")
    f5b.add_argument("--from", dest="from_date", default=None,
                     help="Window start by datestamp (upstream param: from; YYYY-MM-DD)")
    f5b.add_argument("--until", dest="until_date", default=None,
                     help="Window end by datestamp (upstream param: until; YYYY-MM-DD)")
    f5b.add_argument("--set", default=None, help="setSpec restriction (e.g. open_access, ddc:330, doc-type:workingPaper)")
    f5b.add_argument("--token", default=None, help="resumptionToken from the previous page (EXCLUSIVE — omit dates/sets)")

    f6 = v.add_parser("epmc_citations", parents=[g()],
                      help="Europe PMC citing list for one record",
                      description="Europe PMC citing list for one record (realtime, local execution; GET /{SRC}/{ID}/citations?format=json; THE ID-FORM LAW: bare digits = PMID → MED/{digits}, PMC\\d+ → PMC/PMC\\d+, explicit SRC/ID passes through; a WRONG form answers a SILENT hitCount=0 upstream — /PMC/8371605 returned 0 while /PMC/PMC8371605 returned 36,206 for the same paper (probed 2026-12-04), so the PMC-vs-bare-digits mix is refused locally; read-layer 7d cache)")
    f6.add_argument("--id", required=True,
                    help="Europe PMC record id (34265844 | PMC8371605 | MED/34265844 | PMC/PMC8371605)")
    f6.add_argument("--page-size", dest="page_size", type=int, default=25,
                    help="Results per page (upstream param: pageSize; 1-1000)")
    f6.add_argument("--offset", type=int, default=0,
                    help="DEAD upstream (census 2026-12-07: /citations ignores every row-start spelling — offset/offSet/start all echo offSet:0 and answer page 1 raw-probed ×3; kept on wire for the day it returns)")

    f7 = v.add_parser("epmc_fulltext", parents=[g()],
                      help="Europe PMC full-text section map (JATS XML, parsed)",
                      description="Europe PMC full-text section map (realtime, local execution; GET /{PMCID}/fullTextXML → JATS XML parsed here with stdlib ElementTree — title/journal/year/abstract plus one {heading, text} entry per body <sec>; one call reads the paper; THE NON-OA 500 LAW: articles without a fulltext on record answer a DETERMINISTIC upstream 500 (probed PMC11492715 — not transient, a retry cannot fix it); unknown PMCIDs join the 500 family (direct probes: both 500) = upstream_unavailable; read-layer 7d cache)")
    f7.add_argument("--pmcid", required=True, help="PMCID (PMC13227603 or bare digits)")

    f8 = v.add_parser("epmc_literature", parents=[g()],
                      help="Europe PMC topic literature search (abstracts included)",
                      description="Europe PMC topic literature search (realtime, local execution; /search Europe PMC all-field syntax; result_type=core by default — the lite rows carry NO abstractText (probed 2026-12-04: abstract length 0) while core carries the full abstract plus journalTitle/pubYear/pmid/doi/pubType; since 0.3.93 the healthcare epmc_search face defaults core too (medical-course team feedback) — same provider id, one politeness bucket; pageSize 1-1000 upstream wall; sort is a free upstream string, e.g. 'CITED desc')")
    f8.add_argument("--query", required=True,
                     help="Europe PMC all-field query (e.g. 'transformer attention')")
    f8.add_argument("--result-type", dest="result_type", default="core",
                     help="Upstream resultType (closed set: core|lite|full|idlist; default core — core is the only shape that carries abstracts)")
    f8.add_argument("--page-size", dest="page_size", type=int, default=25,
                     help="Results per page (upstream param: pageSize; 1-1000)")
    f8.add_argument("--cursor-mark", dest="cursor_mark", default="*",
                     help="Cursor mark ('*' = first page, then feed next_cursor_mark)")
    f8.add_argument("--sort", default=None,
                     help="Upstream sort string (free-form, e.g. 'CITED desc')")

    f9 = v.add_parser("gb_gtr_projects", parents=[g()],
                      help="UK UKRI Gateway to Research projects",
                      description="UK UKRI Gateway to Research projects (realtime, local execution; /projects?q=&s=&p=; s ≥ 10 is an upstream 400 wall; upstream sends no total — full page signals more via has_more; organisation edges live one hop deeper in detail links.link[] rel=LEAD_ORG, this face is the list only)")
    f9.add_argument("--q", required=True, help="Search term")
    f9.add_argument("--s", type=int, default=20, help="Page size (upstream param: s; ≥10)")
    f9.add_argument("--p", type=int, default=1, help="Page number (upstream param: p)")

    f10 = v.add_parser("hf_papers_daily", parents=[g()],
                       help="Hugging Face daily papers (social-signal corpus)",
                       description="Hugging Face daily papers (realtime, local execution; GET /api/papers?q= — upvotes = what the AI community is actually reading, a facet no scholarly index carries; ai_summary is HF's own gloss, carried verbatim; THE TWO-DAY WINDOW LAW: the response is the fixed current window (~50 rows), NO pagination, NO history walk — a count IS the whole answer)")
    f10.add_argument("--q", default=None,
                     help="DEAD upstream (census 2026-12-07: /api/papers ignores q — 'attention' and a nonsense seed both return the identical day list; the day list itself is the whole answer)")

    f11 = v.add_parser("icite_pubs", parents=[g()],
                       help="NIH iCite citation-impact card for a PubMed paper",
                       description="NIH iCite citation-impact card for a PubMed paper (realtime, local execution; /api/pubs?pmids= single record; RCR/FCR/citation counts — the impact hop after nih_reporter_publications hands you a pmid)")
    f11.add_argument("--pmid", required=True, help="PubMed id (digits only, e.g. 26017442)")

    f12 = v.add_parser("nih_reporter_projects", parents=[g()],
                       help="NIH RePORTER project search",
                       description="NIH RePORTER project search (realtime, local execution; POST /v2/projects/search; criteria=snake_case hard-bound upstream — wrong shapes are silently ignored, so bare passthrough is not exposed; org match is exact, not fuzzy; offset+limit cap 15,000; rows carry the 0.3.93 enrichment axis: grant numbers, start/end + budget dates, direct/indirect costs, terms, spending categories, public-health relevance, detail url, active status)")
    f12.add_argument("--org-name", dest="org_name", default=None,
                     help="Receiving organization name (exact match upstream; scalar auto-wrapped into org_names array)")
    f12.add_argument("--fiscal-year", dest="fiscal_year", type=int, default=None,
                     help="Fiscal year (goes into fiscal_years array)")
    f12.add_argument("--limit", type=int, default=25, help="Page size (upstream param: limit; 1-500)")
    f12.add_argument("--offset", type=int, default=0, help="Result offset (offset+limit ≤ 15,000)")

    f13 = v.add_parser("nih_reporter_publications", parents=[g()],
                       help="NIH funding↔publication bridge",
                       description="NIH funding↔publication bridge (realtime, local execution; POST /v2/publications/search; criteria recognizes ONLY pmids/appl_ids — every other key is silently ignored upstream and dumps the whole 8.3M table, so the local gate requires one of the two and no other criteria is passed through; rows are a 3-key bridge {coreproject, pmid, applid}; zero rows = no linkage on record, sparseness is a real answer)")
    f13.add_argument("--pmids", dest="pmids", default=None,
                     help="Comma list of PubMed ids (criteria.pmids)")
    f13.add_argument("--appl-ids", dest="appl_ids", default=None,
                     help="Comma list of NIH application ids from nih_reporter_projects (criteria.appl_ids)")
    f13.add_argument("--limit", type=int, default=25, help="Page size (upstream param: limit; 1-500)")
    f13.add_argument("--offset", type=int, default=0, help="Result offset")

    f14 = v.add_parser("nsf_awards", parents=[g()],
                       help="US NSF awards search",
                       description="US NSF awards search (realtime, local execution; keyword full-text XOR id point lookup; rpp 1-200 per upstream doc; upstream sends no total — full page signals more via has_more)")
    f14.add_argument("--keyword", default=None, help="Full-text search keyword (XOR --id)")
    f14.add_argument("--id", default=None, help="NSF award id, point lookup (XOR --keyword)")
    f14.add_argument("--rpp", type=int, default=25, help="Results per page (upstream param: rpp; 1-200)")
    f14.add_argument("--offset", type=int, default=0, help="Result offset for pagination")

    f15 = v.add_parser("openalex_institutions", parents=[g()],
                       help="Research-institution candidate search",
                       description="Research-institution candidate search (realtime, local execution; /institutions?search=; same-name multi-country clones coexist — the candidate list is NOT auto-picked: choose the ROR explicitly, then query output via openalex_works --ror)")
    f15.add_argument("--search", required=True, help="Institution name (e.g. pfizer)")
    f15.add_argument("--per-page", dest="per_page", type=int, default=25,
                     help="Results per page (upstream param: per-page; 1-200)")

    f16 = v.add_parser("openalex_sources", parents=[g()],
                       help="Journal/venue candidate search (OpenAlex)",
                       description="Journal/venue candidate search (realtime, local execution; /sources?search=; issn_l joins back to unpaywall's journal_issn_l and DOAJ's journal.issns; works_count/cited_by_count gauge venue weight; is_in_doaj marks the DOAJ-indexed OA journals — a doaj_articles companion)")
    f16.add_argument("--search", required=True, help="Journal/venue name (e.g. nature)")
    f16.add_argument("--per-page", dest="per_page", type=int, default=25,
                     help="Results per page (upstream param: per-page; 1-200)")

    f17 = v.add_parser("openalex_works", parents=[g()],
                       help="Global scholarly works search",
                       description="Global scholarly works search (realtime, local execution; api.openalex.org/works; search full-text × ror institution edge × doi × title_search combine AND into filter=; per_page 1-200 (explicit upstream 400 wall); cursor pagination via meta.next_cursor — the cursor encodes paging only, so re-send the same constraints when continuing; select is force-merged with core fields so slimming cannot strip id/doi/display_name/authorships/open_access; THE SEARCH-x-SORT LAW (0.3.90): search alone ranks by upstream relevance — a citation/date sort over the fuzzy full-text pool surfaces mega-cited unrelated papers (the EHT black-hole paper answered a finance query at #3, drill 2026-12-04), ranking classics = --title-search × --sort cited_by_count; rows carry pdf_url (best_oa_location's direct OA copy, null on closed rows) and relevance_score (search-time) since 0.3.90; select accepts the row names as aliases — abstract->abstract_inverted_index, venue->primary_location — and refuses unknown keys locally against upstream's own closed set (69 fields)")
    f17.add_argument("--search", default=None,
                     help="Full-text search term (upstream relevance-ranked when no --sort is given; don't stack --sort cited_by_count on this fuzzy pool — use --title-search for that)")
    f17.add_argument("--ror", default=None, help="ROR id (bare 01xdqrp08 or full https://ror.org/… → filter=institutions.ror:)")
    f17.add_argument("--doi", default=None, help="DOI exact match (filter=doi:)")
    f17.add_argument("--title-search", dest="title_search", default=None,
                     help="Title substring match (filter=title.search:)")
    f17.add_argument("--per-page", dest="per_page", type=int, default=25,
                     help="Results per page (upstream param: per-page; 1-200)")
    f17.add_argument("--cursor", default=None,
                     help="Pagination cursor from next_cursor (constraints must be re-sent; the '*' bootstrap works — but token continuation is gated upstream right now: raw-probed 2026-12-07 three encodings + mailto, every continuation 401s, so per-page offset paging is the working channel)")
    f17.add_argument("--select", default=None,
                     help="Comma list of extra fields (core fields are force-merged, never stripped; friendly names alias through: abstract->abstract_inverted_index, venue->primary_location; unknown keys refused locally against upstream's own closed set — 69 fields; 0.3.90)")
    f17.add_argument("--from-publication-date", dest="from_publication_date", default=None,
                     help="Publication window start YYYY-MM-DD (upstream filter: from_publication_date:; 0.3.86 DX2)")
    f17.add_argument("--to-publication-date", dest="to_publication_date", default=None,
                     help="Publication window end YYYY-MM-DD (upstream filter: to_publication_date:; 0.3.86 DX2)")
    f17.add_argument("--work-type", dest="work_type", default=None,
                     help="Work type filter (upstream's OWN 25-type closed set captured from its 400 text: article, book, book-chapter, book-review, conference-abstract, conference-paper, data-paper, dataset, dissertation, editorial, erratum, letter, other, paratext, peer-review, preprint, reference-entry, report, retraction, review, software, software-paper, standard, study-registration, supplementary-materials; 0.3.86 DX2)")
    f17.add_argument("--sort", default=None,
                     help="Sort order (relevance_score|publication_date|publication_year|cited_by_count, optional :asc|:desc suffix defaulting to desc; don't pair with --search — the fuzzy pool then surfaces mega-cited noise; classics = --title-search × --sort cited_by_count; 0.3.86 DX2, law 0.3.90)")

    f18 = v.add_parser("opencitations_citations", parents=[g()],
                       help="OpenCitations COCI citing-DOI list",
                       description="OpenCitations COCI citing-DOI list (realtime, local execution; /index/v1/citations/{doi}; doi: prefix and doi.org URLs are normalized away — upstream 400s otherwise; upstream limit param is silently ignored (probe: ?limit=3 still returns all 217) so no fake pagination, the full list comes back with a count)")
    f18.add_argument("--doi", required=True, help="Cited DOI (doi: prefix auto-stripped)")

    # —— 0.3.97 E34 pubchem_compound (dictionary slot: opencitations_citations <
    # pubchem_compound < stackexchange_search_advanced — 'o'<'p'<'s'; jurisdiction US) ——
    f_pc = v.add_parser("pubchem_compound", parents=[g()],
                        help="PubChem compound record slice (PUG-View; CID-addressed — name→CID via wikidata_entity P661)",
                        description="PubChem compound record slice (realtime, local execution; "
                                    "/rest/pug_view/data/compound/{cid}/JSON). THE ROBOTS DOOR "
                                    "LAW: /rest/pug/ (PUG-REST — including the name→CID resolver) "
                                    "is Disallow'd and the robots comment carves /rest/pug_view/ "
                                    "back in, so the face rides pug_view only. THE CID-ONLY LAW "
                                    "(upstream docs): PUG-View takes only CID — names/InChIKeys "
                                    "do not address this endpoint; resolve via wikidata_entity "
                                    "--prop P661 first. heading slices ONE TOC subtree off a "
                                    "1.8MB-scale record (default 'Computed Properties' = the "
                                    "PubChem-computed identity block; formula/SMILES live under "
                                    "'Names and Identifiers' — unknown heading on a known CID "
                                    "404s clean, the docs' 'not all records will have all "
                                    "possible headings'). Official USAGE POLICY 5 req/s for the "
                                    "shared pool — pinned 1/3; 503 may answer as HTML "
                                    "(transient). License: US federal work (computed blocks); "
                                    "third-party annotations ride their deposit terms.")
    f_pc.add_argument("--cid", required=True,
                      help="PubChem CID (upstream path: /compound/{cid}; integer — 2244 = aspirin)")
    f_pc.add_argument("--heading", default="Computed Properties",
                      help="TOC heading to slice (upstream param: heading; default 'Computed Properties'; e.g. 'Molecular Formula', 'Experimental Properties')")
    f_pc.add_argument("--limit", type=int, default=50,
                      help="Value rows kept (local slice over the flattened heading subtree; 1-500)")

    # —— 0.3.95 E32 Stack Exchange advanced search (dictionary slot: opencitations_citations <
    # stackexchange_search_advanced < unpaywall_doi — 'o'<'s'<'u'; jurisdiction GLOBAL — the
    # network spans the world, site is the per-row data dimension) ——
    f_se = v.add_parser("stackexchange_search_advanced", parents=[g()],
                        help="Stack Exchange question search, advanced endpoint (api.stackexchange.com; keyless)",
                        description="Practitioner Q&A evidence (book-761 class ②): question "
                                    "search across any SE site. The ADVANCED endpoint "
                                    "precisely because sort=relevance exists only here (the "
                                    "plain /search has no relevance ordering). THE QUOTA LAW: "
                                    "the anonymous pool is 300/day/IP and SHARED — "
                                    "quota_remaining rides the envelope, the engine caches 24h "
                                    "and never fans out; local execution only. Every row "
                                    "carries content_license verbatim (CC BY-SA 3.0 on "
                                    "stackoverflow, 4.0 on workplace — per-site; "
                                    "redistribution inherits that licence). owner is a "
                                    "pseudonymous account payload — the face queries "
                                    "QUESTIONS, not persons.")
    f_se.add_argument("--q", required=True, help="Free-text term (upstream param: q; advanced operators [tag] and \"exact phrase\" apply)")
    f_se.add_argument("--site", required=True, help="SE site slug (upstream param: site; e.g. stackoverflow, workplace, serverfault)")
    f_se.add_argument("--sort", default="relevance", help="Sort: relevance | activity | votes | creation (upstream param: sort; relevance is advanced-only)")
    f_se.add_argument("--order", default="desc", help="Order: desc | asc (upstream param: order)")
    f_se.add_argument("--tagged", default=None, help="Semicolon-joined tag list (upstream param: tagged; AND-joined)")
    f_se.add_argument("--pagesize", type=int, default=None, help="Rows per page (upstream param: pagesize; 1-100; upstream default 30)")
    f_se.add_argument("--page", type=int, default=None, help="Page number (upstream param: page; >=1)")

    f19 = v.add_parser("unpaywall_doi", parents=[g()],
                       help="Unpaywall open-access copy lookup by DOI",
                       description="Unpaywall open-access copy lookup by DOI (realtime, local execution; GET /{doi}?email=; THE EMAIL LAW: the email parameter is REQUIRED upstream (422 without — probed 2026-12-04), a documented placeholder ships by default, pass your own for volume use; best_oa carries the one link that resolves (url/url_for_pdf/license/version/evidence/host_type); journal_issn_l joins back to openalex_sources; unknown DOIs answer upstream_not_found — not indexed is a real answer)")
    f19.add_argument("--doi", required=True, help="DOI (10.1038/nature12373; doi:/doi.org wrappers stripped)")
    f19.add_argument("--email", default=None,
                     help="Contact email for the Unpaywall polite pool (pass your own; a documented placeholder is sent by default)")

    # —— 0.3.97 E34 wikidata_entity (dictionary slot: unpaywall_doi < wikidata_entity —
    # 'u'<'w'; jurisdiction GLOBAL — a global knowledge graph, not a source country) ——
    f_wd = v.add_parser("wikidata_entity", parents=[g()],
                        help="Wikidata entity card (Special:EntityData JSON; CC0 structured data)",
                        description="Wikidata entity card (realtime, local execution; "
                                    "/wiki/Special:EntityData/{qid}.json — THE ENTITYDATA LAW: the "
                                    "only robots-clean door on the host; the REST /w/ route is "
                                    "blanket-disallowed while the EntityData lane is explicitly "
                                    "Allowed back in). qid: a Q<digits> id (Q42). THE "
                                    "MISSING-ENGLISH-LABEL LAW: an entity can carry 75 labels and "
                                    "not one 'en' (Q42 proves it) — the label falls back exact "
                                    "lang → regional variants → the {lang}wiki sitelink title, "
                                    "label_source records which lane answered. prop drills ONE "
                                    "property to full rows (rank/qualifiers/reference counts) "
                                    "instead of the compact {prop: [values]} map. Claims are the "
                                    "CC0 identifier bridge — P661 resolves name→PubChem CID for "
                                    "pubchem_compound. Entity JSON = CC0 structured data; "
                                    "namespace prose (CC BY-SA) never rides this endpoint.")
    f_wd.add_argument("--qid", required=True,
                      help="Wikidata entity id (upstream path: /wiki/Special:EntityData/{qid}.json; Q42)")
    f_wd.add_argument("--lang", default="en",
                      help="Projection language (labels/descriptions/aliases + the {lang}wiki sitelink lane; default en)")
    f_wd.add_argument("--prop", default=None,
                      help="Drill one property to full claim rows (P31, P661…; default = the compact property→values map)")

FLAT = {
    # research (grants axis stood up in 0.2.2, renamed research with 8 more faces in 0.2.4;
    # 0.3.88 E28 read layer + enrichment quartet) / security 0.2.2 flat panel
    # (upstream param names verbatim + our defaults; lambdas only shuttle names across namespaces)
    "ar5iv_fulltext_html": lambda a: {"arxiv_id": a.arxiv_id},
    "biorxiv_details": lambda a: {"from_date": a.from_date, "to_date": a.to_date,
                                  "cursor": a.cursor, "server": a.server},
    # 0.3.92 E30 (slot: crossref_retractions < crossref_works)
    "crossref_retractions": lambda a: {"doi": a.doi, "query": a.query, "rows": a.rows,
                                       "cursor": a.cursor, "from_pub_date": a.from_pub_date},
    "crossref_works": lambda a: {"query": a.query, "funder": a.funder, "award_number": a.award_number,
                                 "rows": a.rows, "offset": a.offset, "cursor": a.cursor,
                                 "from_pub_date": a.from_pub_date, "to_pub_date": a.to_pub_date},
    "datacite_dois": lambda a: {"query": a.query, "page_size": a.page_size, "page": a.page},
    "doaj_articles": lambda a: {"query": a.query, "page_size": a.page_size, "page": a.page},
    # 0.3.97 E34 (slot: doaj_articles < ebi_proteins < econstor_pdf)
    "ebi_proteins": lambda a: {"accession": a.accession, "gene": a.gene, "taxid": a.taxid,
                               "limit": a.limit, "offset": a.offset},
    "econstor_pdf": lambda a: {"identifier": a.identifier},
    "econstor_search": lambda a: {"from_date": a.from_date, "until_date": a.until_date,
                                   "set": a.set, "token": a.token},
    "epmc_citations": lambda a: {"id": a.id, "page_size": a.page_size, "offset": a.offset},
    "epmc_fulltext": lambda a: {"pmcid": a.pmcid},
    "epmc_literature": lambda a: {"query": a.query, "result_type": a.result_type,
                                   "page_size": a.page_size, "cursor_mark": a.cursor_mark,
                                   "sort": a.sort},
    "gb_gtr_projects": lambda a: {"q": a.q, "s": a.s, "p": a.p},
    "hf_papers_daily": lambda a: {"q": a.q},
    "icite_pubs": lambda a: {"pmid": a.pmid},
    "nih_reporter_projects": lambda a: {"org_name": a.org_name, "fiscal_year": a.fiscal_year,
                                        "limit": a.limit, "offset": a.offset},
    "nih_reporter_publications": lambda a: {"pmids": [int(x) for x in (a.pmids or "").split(",") if x.strip()] or None,
                                            "appl_ids": [int(x) for x in (a.appl_ids or "").split(",") if x.strip()] or None,
                                            "limit": a.limit, "offset": a.offset},
    "nsf_awards": lambda a: {"keyword": a.keyword, "id": a.id, "rpp": a.rpp, "offset": a.offset},
    "openalex_institutions": lambda a: {"search": a.search, "per_page": a.per_page},
    "openalex_sources": lambda a: {"search": a.search, "per_page": a.per_page},
    "openalex_works": lambda a: {"search": a.search, "ror": a.ror, "doi": a.doi,
                                 "title_search": a.title_search,
                                 "from_publication_date": a.from_publication_date,
                                 "to_publication_date": a.to_publication_date,
                                 "work_type": a.work_type, "sort": a.sort,
                                 "per_page": a.per_page,
                                 "cursor": a.cursor, "select": a.select},
    "opencitations_citations": lambda a: {"doi": a.doi},
    # 0.3.97 E34 (slot: opencitations_citations < pubchem_compound < stackexchange_search_advanced)
    "pubchem_compound": lambda a: {"cid": a.cid, "heading": a.heading, "limit": a.limit},
    # 0.3.95 E32 Stack Exchange (slot: opencitations_citations < stackexchange_search_advanced
    # < unpaywall_doi — 'o'<'s'<'u')
    "stackexchange_search_advanced": lambda a: {"q": a.q, "site": a.site, "order": a.order,
                                                "sort": a.sort, "tagged": a.tagged,
                                                "pagesize": a.pagesize, "page": a.page},
    "unpaywall_doi": lambda a: {"doi": a.doi, "email": a.email},
    # 0.3.97 E34 (slot: unpaywall_doi < wikidata_entity)
    "wikidata_entity": lambda a: {"qid": a.qid, "lang": a.lang, "prop": a.prop},
}


# 0.3.10 jurisdiction chapter: face → jurisdiction (default = issuing authority's jurisdiction; institutions
# covering global phenomena = GLOBAL; vocabulary ISO-3166 alpha-2 + EU + GLOBAL) —— merged by the root cli.py
# into _JURISDICTION, the success envelope carries a jurisdiction chapter
COUNTRY = {
    "ar5iv_fulltext_html": "GLOBAL",
    "biorxiv_details": "GLOBAL",
    # 0.3.92 E30 (slot: crossref_retractions < crossref_works)
    "crossref_retractions": "GLOBAL",
    "crossref_works": "GLOBAL",
    "datacite_dois": "GLOBAL",
    "doaj_articles": "GLOBAL",
    # 0.3.97 E34 (slot: doaj_articles < ebi_proteins < econstor_pdf — the UniProt data
    # lane rides the EBI infrastructure: a global archive, GLOBAL per the epmc precedent)
    "ebi_proteins": "GLOBAL",
    "econstor_pdf": "GLOBAL",
    "econstor_search": "GLOBAL",
    "epmc_citations": "GLOBAL",
    "epmc_fulltext": "GLOBAL",
    "epmc_literature": "GLOBAL",
    "gb_gtr_projects": "GB",
    "hf_papers_daily": "GLOBAL",
    "icite_pubs": "US",
    "nih_reporter_projects": "US",
    "nih_reporter_publications": "US",
    "nsf_awards": "US",
    "openalex_institutions": "GLOBAL",
    "openalex_sources": "GLOBAL",
    "openalex_works": "GLOBAL",
    "opencitations_citations": "GLOBAL",
    # 0.3.97 E34 (slot: opencitations_citations < pubchem_compound < stackexchange_search_advanced
    # — pubchem.ncbi.nlm.nih.gov is a US federal resource, jurisdiction US per the icite/nsf precedent)
    "pubchem_compound": "US",
    # 0.3.95 E32 Stack Exchange (slot: opencitations_citations < stackexchange_search_advanced
    # < unpaywall_doi)
    "stackexchange_search_advanced": "GLOBAL",
    "unpaywall_doi": "GLOBAL",
    # 0.3.97 E34 (slot: unpaywall_doi < wikidata_entity)
    "wikidata_entity": "GLOBAL",
}

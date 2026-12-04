"""research cli — domain command-face registration (split per domain in 0.2.6, migrated from the root cli.py).

register(v, g): registers verb-compat faces + flat commands onto the domain subparser (g = root _leaf_globals
factory, passed in as a parameter to avoid a cli <-> domain-cli cycle); FLAT = flat dispatch table, merged by
the root cli for main to use.
"""
import argparse

def register(v, g):
    f1 = v.add_parser("biorxiv_details", parents=[g()],
                      help="bioRxiv preprint metadata window stream",
                      description="bioRxiv preprint metadata window stream (realtime, local execution; /details/biorxiv/{from}/{to}/{cursor}; authors arrive as a semicolon-joined string and jatsxml is a full-text XML URL, not inline — full-text bulk belongs to the jatsxml_url links; message counts are strings upstream, normalized here)")
    f1.add_argument("--from-date", dest="from_date", required=True, help="Window start YYYY-MM-DD")
    f1.add_argument("--to-date", dest="to_date", required=True, help="Window end YYYY-MM-DD")
    f1.add_argument("--cursor", type=int, default=0, help="Page index (0-based)")

    f2 = v.add_parser("crossref_works", parents=[g()],
                      help="Crossref works search with funder bridge",
                      description="Crossref works search with funder bridge (realtime, local execution; query full-text × funder DOI (filter=funder:) × award_number (filter=award.number:, requires --funder) × from/to publication window combine AND; award numbers live only inside rows' funders[].award — select cannot fetch them (probe: select-not-available); offset+rows ≤ 10,000 documented upstream wall — deep paging switches to --cursor, the official deep-pager channel (0.2.9 audit)")
    f2.add_argument("--query", default=None, help="Full-text query")
    f2.add_argument("--funder", default=None, help="Funder DOI (e.g. 10.13039/100000001 = NSF)")
    f2.add_argument("--award-number", dest="award_number", default=None,
                    help="Award/grant number (requires --funder)")
    f2.add_argument("--from-pub-date", dest="from_pub_date", default=None,
                    help="Publication window start YYYY-MM-DD (upstream filter: from-pub-date; 0.2.9 audit)")
    f2.add_argument("--to-pub-date", dest="to_pub_date", default=None,
                    help="Publication window end YYYY-MM-DD (upstream filter: until-pub-date; 0.2.9 audit)")
    f2.add_argument("--rows", type=int, default=25, help="Rows (upstream param: rows; 1-100 politeness, upstream doc cap 1000)")
    f2.add_argument("--offset", type=int, default=0, help="Result offset (offset+rows ≤ 10,000; mutually exclusive with --cursor)")
    f2.add_argument("--cursor", default=None,
                    help="Deep-pager cursor ('*' for first page, then feed next_cursor; bypasses the 10,000 offset wall; 0.2.9 audit)")

    f3 = v.add_parser("epmc_literature", parents=[g()],
                       help="Europe PMC topic literature search (abstracts included)",
                       description="Europe PMC topic literature search (realtime, local execution; /search Europe PMC all-field syntax; result_type=core by default — the lite rows carry NO abstractText (probed 2026-12-04: abstract length 0) while core carries the full abstract plus journalTitle/pubYear/pmid/doi/pubType; the healthcare epmc_search face searches by company affiliation (AFF:\"…\") and keeps lite — same provider id, one politeness bucket; pageSize 1-1000 upstream wall; sort is a free upstream string, e.g. 'CITED desc')")
    f3.add_argument("--query", required=True,
                     help="Europe PMC all-field query (e.g. 'transformer attention')")
    f3.add_argument("--result-type", dest="result_type", default="core",
                     help="Upstream resultType (closed set: core|lite|full|idlist; default core — core is the only shape that carries abstracts)")
    f3.add_argument("--page-size", dest="page_size", type=int, default=25,
                     help="Results per page (upstream param: pageSize; 1-1000)")
    f3.add_argument("--cursor-mark", dest="cursor_mark", default="*",
                     help="Cursor mark ('*' = first page, then feed next_cursor_mark)")
    f3.add_argument("--sort", default=None,
                     help="Upstream sort string (free-form, e.g. 'CITED desc')")

    f4 = v.add_parser("gb_gtr_projects", parents=[g()],
                      help="UK UKRI Gateway to Research projects",
                      description="UK UKRI Gateway to Research projects (realtime, local execution; /projects?q=&s=&p=; s ≥ 10 is an upstream 400 wall; upstream sends no total — full page signals more via has_more; organisation edges live one hop deeper in detail links.link[] rel=LEAD_ORG, this face is the list only)")
    f4.add_argument("--q", required=True, help="Search term")
    f4.add_argument("--s", type=int, default=20, help="Page size (upstream param: s; ≥10)")
    f4.add_argument("--p", type=int, default=1, help="Page number (upstream param: p)")

    f5 = v.add_parser("icite_pubs", parents=[g()],
                      help="NIH iCite citation-impact card for a PubMed paper",
                      description="NIH iCite citation-impact card for a PubMed paper (realtime, local execution; /api/pubs?pmids= single record; RCR/FCR/citation counts — the impact hop after nih_reporter_publications hands you a pmid)")
    f5.add_argument("--pmid", required=True, help="PubMed id (digits only, e.g. 26017442)")

    f6 = v.add_parser("nih_reporter_projects", parents=[g()],
                      help="NIH RePORTER project search",
                      description="NIH RePORTER project search (realtime, local execution; POST /v2/projects/search; criteria=snake_case and include_fields=camelCase are separately hard-bound upstream — wrong shapes are silently ignored, so bare passthrough is not exposed; org match is exact, not fuzzy; offset+limit cap 15,000)")
    f6.add_argument("--org-name", dest="org_name", default=None,
                    help="Receiving organization name (exact match upstream; scalar auto-wrapped into org_names array)")
    f6.add_argument("--fiscal-year", dest="fiscal_year", type=int, default=None,
                    help="Fiscal year (goes into fiscal_years array)")
    f6.add_argument("--include-fields", dest="include_fields", default=None,
                    help="Comma list of camelCase fields (upstream include_fields; wrong names are silently ignored upstream)")
    f6.add_argument("--limit", type=int, default=25, help="Page size (upstream param: limit; 1-500)")
    f6.add_argument("--offset", type=int, default=0, help="Result offset (offset+limit ≤ 15,000)")

    f7 = v.add_parser("nih_reporter_publications", parents=[g()],
                      help="NIH funding↔publication bridge",
                      description="NIH funding↔publication bridge (realtime, local execution; POST /v2/publications/search; criteria recognizes ONLY pmids/appl_ids — every other key is silently ignored upstream and dumps the whole 8.3M table, so the local gate requires one of the two and no other criteria is passed through; rows are a 3-key bridge {coreproject, pmid, applid}; zero rows = no linkage on record, sparseness is a real answer)")
    f7.add_argument("--pmids", dest="pmids", default=None,
                    help="Comma list of PubMed ids (criteria.pmids)")
    f7.add_argument("--appl-ids", dest="appl_ids", default=None,
                    help="Comma list of NIH application ids from nih_reporter_projects (criteria.appl_ids)")
    f7.add_argument("--limit", type=int, default=25, help="Page size (upstream param: limit; 1-500)")
    f7.add_argument("--offset", type=int, default=0, help="Result offset")

    f8 = v.add_parser("nsf_awards", parents=[g()],
                      help="US NSF awards search",
                      description="US NSF awards search (realtime, local execution; keyword full-text XOR id point lookup; rpp 1-200 per upstream doc; upstream sends no total — full page signals more via has_more)")
    f8.add_argument("--keyword", default=None, help="Full-text search keyword (XOR --id)")
    f8.add_argument("--id", default=None, help="NSF award id, point lookup (XOR --keyword)")
    f8.add_argument("--rpp", type=int, default=25, help="Results per page (upstream param: rpp; 1-200)")
    f8.add_argument("--offset", type=int, default=0, help="Result offset for pagination")

    f9 = v.add_parser("openalex_institutions", parents=[g()],
                      help="Research-institution candidate search",
                      description="Research-institution candidate search (realtime, local execution; /institutions?search=; same-name multi-country clones coexist — the candidate list is NOT auto-picked: choose the ROR explicitly, then query output via openalex_works --ror)")
    f9.add_argument("--search", required=True, help="Institution name (e.g. pfizer)")
    f9.add_argument("--per-page", dest="per_page", type=int, default=25,
                    help="Results per page (upstream param: per-page; 1-200)")

    f10 = v.add_parser("openalex_works", parents=[g()],
                      help="Global scholarly works search",
                      description="Global scholarly works search (realtime, local execution; api.openalex.org/works; search full-text × ror institution edge × doi × title_search combine AND into filter=; per_page 1-200 (explicit upstream 400 wall); cursor pagination via meta.next_cursor — the cursor encodes paging only, so re-send the same constraints when continuing; select is force-merged with core fields so slimming cannot strip id/doi/display_name/authorships/open_access)")
    f10.add_argument("--search", default=None, help="Full-text search term")
    f10.add_argument("--ror", default=None, help="ROR id (bare 01xdqrp08 or full https://ror.org/… → filter=institutions.ror:)")
    f10.add_argument("--doi", default=None, help="DOI exact match (filter=doi:)")
    f10.add_argument("--title-search", dest="title_search", default=None,
                    help="Title substring match (filter=title.search:)")
    f10.add_argument("--per-page", dest="per_page", type=int, default=25,
                    help="Results per page (upstream param: per-page; 1-200)")
    f10.add_argument("--cursor", default=None, help="Pagination cursor from next_cursor (constraints must be re-sent)")
    f10.add_argument("--select", default=None,
                    help="Comma list of extra fields (core fields are force-merged, never stripped)")
    f10.add_argument("--from-publication-date", dest="from_publication_date", default=None,
                     help="Publication window start YYYY-MM-DD (upstream filter: from_publication_date:; 0.3.86 DX2)")
    f10.add_argument("--to-publication-date", dest="to_publication_date", default=None,
                     help="Publication window end YYYY-MM-DD (upstream filter: to_publication_date:; 0.3.86 DX2)")
    f10.add_argument("--work-type", dest="work_type", default=None,
                     help="Work type filter (upstream's OWN 25-type closed set captured from its 400 text: article, book, book-chapter, book-review, conference-abstract, conference-paper, data-paper, dataset, dissertation, editorial, erratum, letter, other, paratext, peer-review, preprint, reference-entry, report, retraction, review, software, software-paper, standard, study-registration, supplementary-materials; 0.3.86 DX2)")
    f10.add_argument("--sort", default=None,
                     help="Sort order (relevance_score|publication_date|publication_year|cited_by_count, optional :asc|:desc suffix defaulting to desc; 0.3.86 DX2)")

    f11 = v.add_parser("opencitations_citations", parents=[g()],
                      help="OpenCitations COCI citing-DOI list",
                      description="OpenCitations COCI citing-DOI list (realtime, local execution; /index/v1/citations/{doi}; doi: prefix and doi.org URLs are normalized away — upstream 400s otherwise; upstream limit param is silently ignored (probe: ?limit=3 still returns all 217) so no fake pagination, the full list comes back with a count)")
    f11.add_argument("--doi", required=True, help="Cited DOI (doi: prefix auto-stripped)")

FLAT = {
    # research (grants axis stood up in 0.2.2, renamed research with 8 more faces in 0.2.4) / security 0.2.2 flat panel
    # (upstream param names verbatim + our defaults; lambdas only shuttle names across namespaces)
    "biorxiv_details": lambda a: {"from_date": a.from_date, "to_date": a.to_date, "cursor": a.cursor},
    "crossref_works": lambda a: {"query": a.query, "funder": a.funder, "award_number": a.award_number,
                                 "rows": a.rows, "offset": a.offset, "cursor": a.cursor,
                                 "from_pub_date": a.from_pub_date, "to_pub_date": a.to_pub_date},
    "epmc_literature": lambda a: {"query": a.query, "result_type": a.result_type,
                                   "page_size": a.page_size, "cursor_mark": a.cursor_mark,
                                   "sort": a.sort},
    "gb_gtr_projects": lambda a: {"q": a.q, "s": a.s, "p": a.p},
    "icite_pubs": lambda a: {"pmid": a.pmid},
    "nih_reporter_projects": lambda a: {"org_name": a.org_name, "fiscal_year": a.fiscal_year,
                                        "include_fields": [x for x in (a.include_fields or "").split(",") if x.strip()] or None,
                                        "limit": a.limit, "offset": a.offset},
    "nih_reporter_publications": lambda a: {"pmids": [int(x) for x in (a.pmids or "").split(",") if x.strip()] or None,
                                            "appl_ids": [int(x) for x in (a.appl_ids or "").split(",") if x.strip()] or None,
                                            "limit": a.limit, "offset": a.offset},
    "nsf_awards": lambda a: {"keyword": a.keyword, "id": a.id, "rpp": a.rpp, "offset": a.offset},
    "openalex_institutions": lambda a: {"search": a.search, "per_page": a.per_page},
    "openalex_works": lambda a: {"search": a.search, "ror": a.ror, "doi": a.doi,
                                 "title_search": a.title_search,
                                 "from_publication_date": a.from_publication_date,
                                 "to_publication_date": a.to_publication_date,
                                 "work_type": a.work_type, "sort": a.sort,
                                 "per_page": a.per_page,
                                 "cursor": a.cursor, "select": a.select},
    "opencitations_citations": lambda a: {"doi": a.doi},
}


# 0.3.10 jurisdiction chapter: face → jurisdiction (default = issuing authority's jurisdiction; institutions
# covering global phenomena = GLOBAL; vocabulary ISO-3166 alpha-2 + EU + GLOBAL) —— merged by the root cli.py
# into _JURISDICTION, the success envelope carries a jurisdiction chapter
COUNTRY = {
    "biorxiv_details": "GLOBAL",
    "crossref_works": "GLOBAL",
    "epmc_literature": "GLOBAL",
    "gb_gtr_projects": "GB",
    "icite_pubs": "US",
    "nih_reporter_projects": "US",
    "nih_reporter_publications": "US",
    "nsf_awards": "US",
    "openalex_institutions": "GLOBAL",
    "openalex_works": "GLOBAL",
    "opencitations_citations": "GLOBAL",
}

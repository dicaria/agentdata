"""security cli — domain command registration (split per domain in 0.2.6, moved in from the root cli.py).

register(v, g): registers the flat commands on the domain subparser (g = the root _leaf_globals factory,
passed in to avoid a cli↔domain-cli cycle); FLAT = the flat dispatch table, merged by the root cli for main.
"""
import argparse

def register(v, g):
    # —— 0.3.106 E40 national-CERT fill (research booklet 786, re-probed live 2026-12-11, tmp/probe-security-03106/) — four faces in dictionary order: at_certat_feed < attack_stix … nl_ncscnl_advisories_index < nl_ncscnl_advisory < nvd_cves … osv_vulns < se_certse_feed ——
    f_at = v.add_parser("at_certat_feed", parents=[g()],
                        help="CERT.at (Austria) feed window — advisories by default, local filters",
                        description="CERT.at Atom feed window (realtime, local execution; the feeds page's five feeds warnings|blog|daily|current|specials, each a fixed newest-first window with no paging — warnings = the advisories, 50 entries live 2026-12-11; entries carry no Atom id, so the canonical URL is the key; --q/--cve/--since are local post-filters over the window and the feeds take no query parameters; rows carry the lead (excerpt) of each entry and --full adds the whole text and markup; cve_ids is a derived scan — the feed does not tag CVEs; the feed text is German; the operator (CERT.at GmbH) states no reuse licence)")
    f_at.add_argument("--feed", default="warnings",
                      choices=["warnings", "blog", "daily", "current", "specials"],
                      help="Feed from the feeds page (default warnings = the advisories)")
    f_at.add_argument("--q", default=None, help="Local substring filter over title + text")
    f_at.add_argument("--cve", default=None, help="Local exact CVE-id filter (e.g. CVE-2026-145717)")
    f_at.add_argument("--since", default=None, help="Local lower bound on published (YYYY-MM-DD)")
    f_at.add_argument("--full", action="store_true",
                      help="Add the whole text and the verbatim markup to every row (the reference links ride in the markup)")
    f_at.add_argument("--limit", type=int, default=50, help="Rows to return (default 50; a local slice)")
    f_at.add_argument("--offset", type=int, default=0, help="Local slice offset")

    f1 = v.add_parser("attack_stix", parents=[g()],
                      help="MITRE ATT&CK STIX knowledge base — techniques/groups/software per matrix",
                      description="MITRE ATT&CK STIX knowledge base (realtime, local execution; one immutable {matrix, version} snapshot from the mitre-attack/attack-stix-data repo — enterprise-attack-20.1.json is 55MB/26,699 objects; versions resolve through the repo index, versions[0] is latest; type is a closed set validated locally; --limit is a local slice over a locally sorted walk, ONE-SHOT-NO-PAGING)")
    f1.add_argument("--matrix", default="enterprise", choices=["enterprise", "mobile", "ics"],
                    help="ATT&CK matrix (default enterprise)")
    f1.add_argument("--version", default=None,
                    help="Snapshot version (default = latest from the repo index, e.g. 20.1; validated locally)")
    f1.add_argument("--type", default=None,
                    choices=["technique", "group", "software", "mitigation", "campaign",
                             "tactic", "matrix", "relationship"],
                    help="Object type filter (default = the six core content types)")
    f1.add_argument("--limit", type=int, default=50,
                    help="Rows to return (default 50; v20.1 enterprise core = 2,230 objects — raise --limit to walk)")

    f2 = v.add_parser("cisa_kev_catalog", parents=[g()],
                      help="CISA Known Exploited Vulnerabilities catalog — static feed ~1.8MB",
                      description="CISA Known Exploited Vulnerabilities catalog (realtime, local execution; static feed ~1.8MB; --cve and --ransomware are local post-filters, upstream stays empty-param pure; catalog updates weekly, catalogVersion echoed in reason)")
    f2.add_argument("--cve", default=None, help="CVE id exact lookup (local filter, e.g. CVE-2021-44228)")
    f2.add_argument("--ransomware", action="store_true",
                    help="Only entries with known ransomware campaign use (local filter)")
    f2.add_argument("--limit", type=int, default=50, help="Rows to return (default 50; full catalog ~1,756 rows — page instead of dumping)")

    f3 = v.add_parser("cve_records", parents=[g()],
                      help="CVE Record 5.x authoritative point lookup (CVE.org AWG)",
                      description="CVE Record 5.x authoritative point lookup (realtime, local execution; CVE.org AWG API; CNA + ADP containers merged; CVSS scanned across V4/V3.1/V3.0/V2 schemes; unknown id = 404 carried clean; the AWG list/search endpoints are key-gated and NOT a face — search rides nvd_cves)")
    f3.add_argument("--id", required=True, help="CVE id (e.g. CVE-2024-3094)")

    f4 = v.add_parser("euvd_exploited", parents=[g()],
                      help="ENISA EU KEV rolling window — exploited in the wild per EU tracking",
                      description="ENISA EU KEV rolling window — vulnerabilities currently exploited in the wild per EU tracking (realtime, local execution; the window refreshes continuously; the 399,311-row full EUVD↔CVE mapping is a raw-side 12MB dump, not this face; --limit is a local slice)")
    f4.add_argument("--limit", type=int, default=50, help="Rows to return (default 50; the rolling window is small but grows)")

    f5 = v.add_parser("euvd_vulnerability", parents=[g()],
                      help="ENISA EUVD single-vulnerability full record by CVE or EUVD code",
                      description="ENISA EUVD single-vulnerability full record by CVE or EUVD code (realtime, local execution; richer than the NVD public face — CVSS vector+version, EPSS inline, exploitedSince, CVE+GHSA aliases, vendor×product×version ranges, EU member-state CSAF advisories; dates are Java-format upstream and ISO-normalized locally; unknown id = 404 carried as not-found)")
    f5.add_argument("--id", required=True,
                    help="CVE or EUVD code (e.g. CVE-2024-3400 or EUVD-2024-31989)")

    f_nl_i = v.add_parser("nl_ncscnl_advisories_index", parents=[g()],
                          help="NCSC-NL advisory index — 11,356 advisories with the kans/schade levels",
                          description="Dutch NCSC advisory index (realtime, local execution; advisories.ncsc.nl ships its whole index as ONE data file, /advisories.json — 11,356 rows live 2026-12-11, ids NCSC-YYYY-NNNN back to 2014, newest first; each row is a six-tuple [id, revision, title, date, kans, schade] and kans (likelihood) / schade (impact) are the SPA's own low|medium|high levels; --q/--since/--until/--kans/--schade are local filters and --limit/--offset a local slice; level_counts is the kans x schade grid over the whole index; rows carry the derived html/txt/pdf/csaf URLs; CC0)")
    f_nl_i.add_argument("--q", default=None, help="Local substring filter over the title (case-insensitive)")
    f_nl_i.add_argument("--since", default=None, help="Local lower bound on the publish date (YYYY-MM-DD)")
    f_nl_i.add_argument("--until", default=None, help="Local upper bound on the publish date (YYYY-MM-DD)")
    f_nl_i.add_argument("--kans", default=None, choices=["low", "medium", "high"],
                       help="Likelihood level (kans) filter")
    f_nl_i.add_argument("--schade", default=None, choices=["low", "medium", "high"],
                       help="Impact level (schade) filter")
    f_nl_i.add_argument("--limit", type=int, default=50,
                       help="Rows to return (default 50, cap 500; a local slice of the one index file)")
    f_nl_i.add_argument("--offset", type=int, default=0, help="Local slice offset")

    f_nl_a = v.add_parser("nl_ncscnl_advisory", parents=[g()],
                          help="NCSC-NL advisory body — CSAF JSON from 2024 on, the signed text before",
                          description="One Dutch NCSC advisory (realtime, local execution; format auto answers the CSAF v2.0 document for advisories from 2024 on — vulnerabilities with CVSS vectors, the product tree, revision history — and the PGP-signed text for the earlier years, where no CSAF document exists (clean 404); csaf/text force one representation; the revision defaults to the current one off the index; the signed text is read, its PGP signature is not verified; the advisory text is Dutch; CC0)")
    f_nl_a.add_argument("--id", dest="advisory_id", required=True,
                        help="Advisory id (NCSC-YYYY-NNNN, e.g. NCSC-2026-0561 — take ids from nl_ncscnl_advisories_index)")
    f_nl_a.add_argument("--revision", default=None,
                       help="Revision string as the index spells it (e.g. 1.0.3); omitted = the current revision")
    f_nl_a.add_argument("--format", default="auto", choices=["auto", "csaf", "text"],
                        help="auto (default) = CSAF when the era allows, else the signed text")

    f6 = v.add_parser("nvd_cves", parents=[g()],
                      help="NVD CVE API 2.0 search — cve/keyword/publication-window lanes",
                      description="NVD CVE API 2.0 search (realtime, local execution; anonymous lane pinned 5 requests/30s; cve point lane, keyword lane, or publication-window lane with a <=120-day local check; total_results echoes the corpus gauge; page with --start-index)")
    f6.add_argument("--cve", default=None, help="CVE id point lookup (e.g. CVE-2024-3094)")
    f6.add_argument("--keyword", default=None, help="Keyword search across the record text")
    f6.add_argument("--pub-start", dest="pub_start", default=None,
                    help="Publication window start (YYYY-MM-DD, expanded to UTC midnight locally, or full ISO-8601)")
    f6.add_argument("--pub-end", dest="pub_end", default=None,
                    help="Publication window end (YYYY-MM-DD, expanded to UTC 23:59:59.999 locally)")
    f6.add_argument("--limit", type=int, default=50,
                    help="resultsPerPage (default 50, upstream cap 2000)")
    f6.add_argument("--start-index", dest="start_index", type=int, default=0,
                    help="Paging offset into total_results")

    f7 = v.add_parser("osv_vulns", parents=[g()],
                      help="Open-source package vulnerability query",
                      description="Open-source package vulnerability query (realtime, local execution; OSV /v1/query POST; ecosystem is a closed set validated locally because upstream silently returns empty for unknown values; version omitted = all known vulns for the package)")
    f7.add_argument("--package", required=True, help="Package name (e.g. lodash)")
    f7.add_argument("--ecosystem", required=True,
                    help="OSV ecosystem (npm/PyPI/Go/Maven/crates.io/RubyGems/NuGet/Packagist/Debian/Alpine/Linux/OSS-Fuzz/Hex/Pub/Conda/Android/GitHub Actions)")
    f7.add_argument("--version", default=None, help="Package version (omit = all known vulns)")
    f7.add_argument("--page-token", dest="page_token", default=None,
                    help="Continuation token from a prior response's result.next_page_token (upstream paginates at >1000 vulns or >20s)")

    f_se = v.add_parser("se_certse_feed", parents=[g()],
                        help="CERT-SE (Sweden) advisory feed — full text on request, local filters",
                        description="CERT-SE Atom feed window (realtime, local execution; https://www.cert.se/feed/atom.xml — 20 entries live 2026-12-11, newest first, no paging; the feed text is Swedish and there is no English edition; --q/--cve/--since are local post-filters over the window and the feed takes no query parameters; rows carry the lead (excerpt) of each advisory and --full adds the whole text and the markup with the source links; cve_ids is a derived scan — the feed does not tag CVEs; free use with the source stated, per the terms of the parent authority FRA)")

    # Upstream takes zero params: the three filters + the slice + --full are local
    f_se.add_argument("--q", default=None, help="Local substring filter over title + text")
    f_se.add_argument("--cve", default=None, help="Local exact CVE-id filter (e.g. CVE-2026-145717)")
    f_se.add_argument("--since", default=None, help="Local lower bound on published (YYYY-MM-DD)")
    f_se.add_argument("--full", action="store_true",
                      help="Add the whole text and the verbatim markup to every row (the source links ride in the markup)")
    f_se.add_argument("--limit", type=int, default=50, help="Rows to return (default 50; a local slice)")
    f_se.add_argument("--offset", type=int, default=0, help="Local slice offset")

FLAT = {
    "at_certat_feed": lambda a: {"feed": a.feed, "q": a.q, "cve": a.cve, "since": a.since,
                                 "full": a.full, "limit": a.limit, "offset": a.offset},
    "attack_stix": lambda a: {"matrix": a.matrix, "version": a.version, "type": a.type,
                              "limit": a.limit},
    "cisa_kev_catalog": lambda a: {"cve": a.cve, "ransomware": a.ransomware, "limit": a.limit},
    "cve_records": lambda a: {"id": a.id},
    "euvd_exploited": lambda a: {"limit": a.limit},
    "euvd_vulnerability": lambda a: {"id": a.id},
    "nl_ncscnl_advisories_index": lambda a: {"q": a.q, "since": a.since, "until": a.until,
                                             "kans": a.kans, "schade": a.schade, "limit": a.limit,
                                             "offset": a.offset},
    "nl_ncscnl_advisory": lambda a: {"advisory_id": a.advisory_id, "revision": a.revision,
                                     "format": a.format},
    "nvd_cves": lambda a: {"cve": a.cve, "keyword": a.keyword, "pub_start": a.pub_start,
                            "pub_end": a.pub_end, "limit": a.limit, "start_index": a.start_index},
    "osv_vulns": lambda a: {"package": a.package, "ecosystem": a.ecosystem,
                            "version": a.version, "page_token": a.page_token},
    "se_certse_feed": lambda a: {"q": a.q, "cve": a.cve, "since": a.since, "full": a.full,
                                 "limit": a.limit, "offset": a.offset},
}


# 0.3.10 jurisdiction chapter: face -> jurisdiction (default = the issuing authority's jurisdiction;
# institutions covering global phenomena = GLOBAL; vocabulary = ISO-3166 alpha-2 + EU + GLOBAL) — the root cli.py merges this into _JURISDICTION; the success envelope carries a jurisdiction chapter
COUNTRY = {
    "at_certat_feed": "AT",
    "attack_stix": "GLOBAL",
    "cisa_kev_catalog": "US",
    "cve_records": "GLOBAL",
    "euvd_exploited": "EU",
    "euvd_vulnerability": "EU",
    "nl_ncscnl_advisories_index": "NL",
    "nl_ncscnl_advisory": "NL",
    "nvd_cves": "US",
    "osv_vulns": "GLOBAL",
    "se_certse_feed": "SE",
}

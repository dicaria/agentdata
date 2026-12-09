"""security cli — domain command registration (split per domain in 0.2.6, moved in from the root cli.py).

register(v, g): registers the flat commands on the domain subparser (g = the root _leaf_globals factory,
passed in to avoid a cli↔domain-cli cycle); FLAT = the flat dispatch table, merged by the root cli for main.
"""
import argparse

def register(v, g):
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

FLAT = {
    "attack_stix": lambda a: {"matrix": a.matrix, "version": a.version, "type": a.type,
                              "limit": a.limit},
    "cisa_kev_catalog": lambda a: {"cve": a.cve, "ransomware": a.ransomware, "limit": a.limit},
    "cve_records": lambda a: {"id": a.id},
    "euvd_exploited": lambda a: {"limit": a.limit},
    "euvd_vulnerability": lambda a: {"id": a.id},
    "nvd_cves": lambda a: {"cve": a.cve, "keyword": a.keyword, "pub_start": a.pub_start,
                            "pub_end": a.pub_end, "limit": a.limit, "start_index": a.start_index},
    "osv_vulns": lambda a: {"package": a.package, "ecosystem": a.ecosystem,
                            "version": a.version, "page_token": a.page_token},
}


# 0.3.10 jurisdiction chapter: face -> jurisdiction (default = the issuing authority's jurisdiction;
# institutions covering global phenomena = GLOBAL; vocabulary = ISO-3166 alpha-2 + EU + GLOBAL) — the root cli.py merges this into _JURISDICTION; the success envelope carries a jurisdiction chapter
COUNTRY = {
    "attack_stix": "GLOBAL",
    "cisa_kev_catalog": "US",
    "cve_records": "GLOBAL",
    "euvd_exploited": "EU",
    "euvd_vulnerability": "EU",
    "nvd_cves": "US",
    "osv_vulns": "GLOBAL",
}

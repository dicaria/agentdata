"""security faces — flat face-method mixin (split per domain in 0.2.6, moved in from client.py _Domain).

Mixed into the root _Domain (assembled via MRO, see client.py); discipline: no __init__, depends only on the
root internals (_flat_env/_c/_request…), method names globally unique across domains (a collision
would shadow another domain's face).
"""
from ..errors import SdkError


import json  # the vulnrichment evidence quotes the SSVC options verbatim

from .. import security  # domain-module path call (historical shape, kept for minimal disturbance)

class SecurityFaces:
    def _security_only(self, tool: str):
        if self.name != "security":
            raise SdkError("usage_error", detail=f"{tool} is a security-domain capability (not available on the {self.name} domain)")

    def osv_vulns(self, *, package, ecosystem, version=None, page_token=None,
                  execution=None, no_cache=None):
        """security osv_vulns: open-source package vulnerability query (OSV /v1/query POST with verbatim
        param names; ecosystem closed-set check — upstream silently returns empty for unknown values, so the
        false-negative guard lives locally; version may be omitted = all known vulns;
        paging: a next_page_token present in the response = more to fetch, pass page_token back verbatim to
        continue — upstream paginates past >1000 vulns or >20s (probed 2026-10-28: Linux/Kernel 2719 rows
        with a token)."""
        self._security_only("osv_vulns")
        r = security.osv.query_raw(package, ecosystem, version=version, page_token=page_token,
                                    cache=self._c._cache,
                                    no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        pk = r["params"]["package"]
        ver = r["params"].get("version")
        top = (result["vulns"] or [None])[0]
        return self._flat_env(
            tool="osv_vulns",
            input={"package": pk["name"], "ecosystem": pk["ecosystem"],
                   "version": ver, "page_token": r["params"].get("page_token")},
            reason=(f"OSV: {pk['ecosystem']} package \"{pk['name']}\""
                    + (f"@{ver} " if ver else "")
                    + f" has {result['count']} known vulnerabilities"
                    + (f", top concern {top['id']} ({top['summary'] or '—'})" if top else " (zero hits = no known vulnerabilities recorded for this version)")
                    + (" (more available — pass result.next_page_token back as --page-token to continue)" if result.get("next_page_token") else "")),
            result=result,
            evidence=[{"quote": f"{v['id']} = {v['summary'] or '—'}"
                                + (f" (alias {'/'.join(v['aliases'][:2])})" if v["aliases"] else ""),
                       "url": v["advisory_url"] or f"https://osv.dev/vulnerability/{v['id']}"}
                      for v in result["vulns"][:5]],
            provider_id="osv", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    def euvd_vulnerability(self, *, id, execution=None, no_cache=None):
        """security euvd_vulnerability: ENISA EUVD point lookup by CVE or EUVD code (the real API
        host euvdservices.enisa.europa.eu hides behind the SPA shell — /api/v1/* on the public host
        answers shell HTML; record richer than the NVD public face: CVSS vector+score+version, EPSS
        inline, exploitedSince, CVE+GHSA aliases, structured vendor×product×version ranges, and
        attached EU member-state CSAF advisories; dates arrive in Java "MMM d, yyyy, h:mm:ss AM"
        format and are ISO-normalized locally; unknown id = HTTP 404 carried as upstream_not_found
        — probed 2026-11-03)."""
        self._security_only("euvd_vulnerability")
        r = security.euvd.vulnerability_raw(id, cache=self._c._cache,
                                            no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        row = r["row"]
        top_adv = (row["advisories"] or [None])[0]
        top_prod = (row["products"] or [{}])[0]
        exploited = "in the wild since " + row["exploited_since"][:10] if row["exploited_since"] else "no in-the-wild exploitation recorded"
        return self._flat_env(
            tool="euvd_vulnerability",
            input={"id": r["params"]["id"]},
            reason=(f"EUVD {row['euvd_id']} ({', '.join(row['aliases'][:2]) or 'no aliases'}): "
                    f"CVSS {row['base_score']} ({row['base_score_version']}), EPSS {row['epss']}, {exploited}"
                    + (f", {len(row['advisories'])} EU member-state advisory(ies)"
                       + (f" (top: {top_adv['id']} / {top_adv['source']})" if top_adv else "") if row["advisories"] else "")),
            result=row,
            evidence=[{"quote": f"{top_prod.get('vendor') or '—'} {top_prod.get('product') or '—'} {top_prod.get('version') or ''}".strip()
                                + f" — CVSS {row['base_score']}, EPSS {row['epss']}",
                       "url": f"https://euvd.enisa.europa.eu/vulnerabilities/{row['euvd_id']}"}]
                     + [{"quote": f"CSAF advisory {a['id']} ({a['source']}, {a['date_published'] or '—'})",
                         "url": f"https://euvd.enisa.europa.eu/vulnerabilities/{row['euvd_id']}"}
                          for a in row["advisories"][:2]],
            provider_id="euvd", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    def euvd_exploited(self, *, limit=50, execution=None, no_cache=None):
        """security euvd_exploited: the ENISA EU KEV rolling window — vulnerabilities currently
        exploited in the wild per ENISA/CSA network tracking (probed 2026-11-02: 4 rows; the window
        grows continuously). The full 399,311-row euvd_id↔cve_id mapping is a raw-side 12MB dump,
        NOT this face; limit is a local slice (cisa kev posture)."""
        self._security_only("euvd_exploited")
        r = security.euvd.exploited_raw(limit=limit,
                                        cache=self._c._cache,
                                        no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        rows = r["rows"]
        top = rows[0] if rows else None
        return self._flat_env(
            tool="euvd_exploited",
            input={"limit": int(limit)},
            reason=(f"EU KEV rolling window: {r['total']} in-the-wild exploited vulnerabilit{'y is' if r['total'] == 1 else 'ies are'} currently tracked by ENISA"
                    + (f", returning {len(rows)}" if len(rows) < r["total"] else "")
                    + (f" — top concern {top['euvd_id']} ({', '.join(top['aliases'][:1]) or '—'}) CVSS {top['base_score']}, exploited since {(top['exploited_since'] or '')[:10]}"
                       if top else " — the window is currently empty")),
            result={"count": r["count"], "total": r["total"], "vulnerabilities": rows},
            evidence=[{"quote": f"{v['euvd_id']} ({', '.join(v['aliases'][:1]) or '—'}): "
                                f"{(v['vendors'] or ['—'])[0]} — CVSS {v['base_score']}, EPSS {v['epss']}, "
                                f"exploited since {(v['exploited_since'] or '—')[:10]}",
                       "url": f"https://euvd.enisa.europa.eu/vulnerabilities/{v['euvd_id']}"}
                      for v in rows[:5]],
            provider_id="euvd", metas=[r["_meta"]],
            query={"source": "raw", "upstream": {}},
        )

    def cisa_kev_catalog(self, *, cve=None, ransomware=None, limit=50,
                         execution=None, no_cache=None):
        """security cisa_kev_catalog: the CISA catalog of vulnerabilities exploited in the wild (static feed
        ~1.8MB; cve exact lookup / ransomware=True lists only known ransomware use — both are local
        post-filters, upstream always stays pure with empty params; the catalog updates weekly, catalogVersion
        goes into reason)."""
        self._security_only("cisa_kev_catalog")
        r = security.cisa_kev.catalog_raw(cache=self._c._cache,
                                      no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        all_rows = r["vulnerabilities"]
        rows = all_rows
        if ransomware:
            rows = [v for v in rows if v["known_ransomware_campaign_use"] == "Known"]
        cv = str(cve or "").strip().upper() or None
        if cv:
            rows = [v for v in rows if (v["cve_id"] or "").upper() == cv]
        rows = rows[:max(1, int(limit))]
        result = {"catalog_version": r["catalog_version"], "date_released": r["date_released"],
                  "count_total": r["count_total"], "count": len(rows), "vulnerabilities": rows}
        filters = []
        if cv:
            filters.append(f"CVE {cv}")
        if ransomware:
            filters.append("ransomware use on record")
        return self._flat_env(
            tool="cisa_kev_catalog",
            input={"cve": cve, "ransomware": bool(ransomware), "limit": int(limit)},
            reason=(f"CISA KEV catalog v{r['catalog_version']} (released {r['date_released'] or '—'}, "
                    f"{r['count_total']} entries in total)"
                    + (f", {len(rows)} entries matching {'+'.join(filters)}" if filters else f", returning the first {len(rows)} entries")
                    + " — proven exploitation in the wild = the highest CVE priority tier"),
            result=result,
            evidence=[{"quote": f"{v['cve_id']} = {v['vendor_project'] or '—'} {v['product'] or '—'}: "
                                f"{v['vulnerability_name'] or '—'}"
                                + (" (ransomware use on record)" if v["known_ransomware_campaign_use"] == "Known" else ""),
                       "url": f"https://nvd.nist.gov/vuln/detail/{v['cve_id']}"}
                      for v in result["vulnerabilities"][:5]],
            provider_id="cisa-kev", metas=[r["_meta"]],
            query=({**({"source": "assembled", "assembled_from": {"cve": cv, "ransomware": bool(ransomware)}}),
                    "upstream": {}} if (cv or ransomware) else {"source": "raw", "upstream": {}}),
        )

    def cve_records(self, *, id, execution=None, no_cache=None):
        """security cve_records: the authoritative CVE Record 5.x point lookup (CVE.org AWG
        API, cveawg.mitre.org) — CNA container + NVD-published ADP containers merged; CVSS
        scanned heterogeneous schemes (V4→V3.1→V3.0→V2, "other" text as severity_text);
        unknown id = 404 CVE_RECORD_DNE carried clean. The list/search endpoints are a
        CVE-API-ORG/USER/KEY gate — NOT a face; search rides nvd_cves (probed 2026-12-08)."""
        self._security_only("cve_records")
        r = security.cve.record_raw(id, cache=self._c._cache,
                                    no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        row = r["row"]
        cv = row["cvss"]
        score = (f"CVSS {cv['base_score']} ({cv['scheme']}, {cv['base_severity']})" if cv
                 else (row["severity_text"] or "no structured score on record"))
        ev = [{"quote": f"{row['cve_id']} = {row['title'] or '—'}: "
                        f"{(row['description'] or '—')[:120]}",
               "url": f"https://www.cve.org/CVERecord?id={row['cve_id']}"}]
        if row["affected"]:
            a = row["affected"][0]
            ev.append({"quote": f"affects {a['package'] or '—'}"
                                + (f" ({'; '.join(a['versions'][:3])})" if a["versions"] else ""),
                       "url": f"https://www.cve.org/CVERecord?id={row['cve_id']}"})
        return self._flat_env(
            tool="cve_records",
            input={"id": r["params"]["cve_id"]},
            reason=(f"CVE Record {row['cve_id']} ({row['state']}, assigner {row['assigner'] or '—'}): "
                    f"{row['title'] or '—'} — {score}"
                    + (f", published {row['published'][:10]}" if row["published"] else "")
                    + (f", {len(row['affected'])} affected package(s)" if row["affected"] else "")),
            result=row,
            evidence=ev,
            provider_id="cve", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    def nvd_cves(self, *, cve=None, keyword=None, pub_start=None, pub_end=None,
                 limit=50, start_index=0, execution=None, no_cache=None):
        """security nvd_cves: the NVD CVE API 2.0 search face — cve_id point lane, keyword
        lane, or publication-window lane (≤120-day local check; YYYY-MM-DD expanded to UTC
        day bounds). Anonymous keyless lane is pinned 5 requests/30s (an apikey lifts to
        50/30s but keys never ride this SDK); total_results rides as the corpus gauge
        (probed 2026-12-08: ransomware=22)."""
        self._security_only("nvd_cves")
        r = security.nvd.cves_raw(cve_id=cve, keyword_search=keyword,
                                  pub_start_date=pub_start, pub_end_date=pub_end,
                                  results_per_page=limit, start_index=start_index,
                                  cache=self._c._cache,
                                  no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        rows = r["rows"]
        top = rows[0] if rows else None
        lanes = [x for x in (f"CVE {r['params'].get('cveId')}" if cve else None,
                             f"keyword \"{keyword}\"" if keyword else None,
                             "publication window" if (pub_start or pub_end) else None) if x]
        return self._flat_env(
            tool="nvd_cves",
            input={"cve": cve, "keyword": keyword, "pub_start": pub_start, "pub_end": pub_end,
                   "limit": int(limit), "start_index": int(start_index)},
            reason=(f"NVD: {r['total_results']} records match {' + '.join(lanes) or 'the unfiltered corpus'}"
                    + (f", returning rows {r['start_index']}..{r['start_index'] + len(rows) - 1}"
                       if rows and len(rows) < r["total_results"] else
                       (f", returning {len(rows)}" if rows else " — zero hits"))
                    + (f" — top hit {top['cve_id']} ({(top['description'] or '—')[:80]})"
                       if top else "")),
            result={"count": r["count"], "total_results": r["total_results"],
                    "start_index": r["start_index"], "results_per_page": r["results_per_page"],
                    "vulnerabilities": rows},
            evidence=[{"quote": f"{v['cve_id']} ({v['vuln_status']}): "
                                f"{(v['description'] or '—')[:100]}"
                                + (f" — CVSS {v['cvss']['base_score']} {v['cvss']['base_severity']}"
                                   if v["cvss"] else ""),
                       "url": f"https://nvd.nist.gov/vuln/detail/{v['cve_id']}"}
                      for v in rows[:5]],
            provider_id="nvd", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    def attack_stix(self, *, matrix="enterprise", version=None, type=None, limit=50,
                    execution=None, no_cache=None):
        """security attack_stix: the MITRE ATT&CK STIX knowledge base (mitre-attack/
        attack-stix-data repo; the booklet's `cti` repo is RENAMED — REPO-DRIFT probed
        2026-12-08). One immutable {matrix, version} snapshot; versions resolve through the
        repo index (INDEX-VERSIONS-DESCENDING: versions[0] is latest — 20.1 at probe; v20.1
        enterprise = 26,699 objects, 2,230 core content). type: closed set
        technique|group|software|mitigation|campaign|tactic|matrix|relationship (default =
        the six core content types; relationships carry source_ref/target_ref STIX ids);
        limit is a local slice over a locally sorted (attack_id) walk — ONE-SHOT-NO-PAGING."""
        self._security_only("attack_stix")
        r = security.mitre_attack.bundle_raw(matrix, version=version, type=type, limit=limit,
                                       cache=self._c._cache,
                                       no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        rows = r["rows"]
        top = rows[0] if rows else None
        return self._flat_env(
            tool="attack_stix",
            input={"matrix": r["matrix"], "version": r["version"], "type": type,
                   "limit": int(limit)},
            reason=(f"ATT&CK {r['matrix'].upper()} v{r['version']}: {r['count_total']} objects"
                    f"{' of type ' + str(type) if type else ' of core content'} in the snapshot"
                    + (f", returning the first {len(rows)} (locally sorted by ATT&CK id — raise "
                       f"--limit, the snapshot is one immutable file)" if len(rows) < r["count_total"] else "")
                    + (f" — top {top['attack_id'] or '—'} {top['name'] or '—'}" if top else "")),
            result={"count": r["count"], "count_total": r["count_total"],
                    "matrix": r["matrix"], "version": r["version"],
                    "type_counts": r["type_counts"], "objects": rows},
            evidence=[{"quote": f"{v['attack_id'] or v['type']} {v['name'] or '—'}: "
                                f"{(v['description'] or '—')[:100]}",
                       "url": v["url"] or "https://attack.mitre.org/"}
                      for v in rows[:5]],
            provider_id="mitre-attack", metas=[r["_meta"], r["_index_meta"]],
            query={"source": "raw", "upstream": {"matrix": r["matrix"], "version": r["version"]}},
        )

    # ---------- 0.3.106 E40 national-CERT fill (booklet 786; probed live 2026-12-11, tmp/probe-security-03106/) ----------

    @staticmethod
    def _local_query(local, upstream):
        """Local post-filters make the answer an ASSEMBLED view (the cisa_kev posture): the
        upstream call itself took only the path parameters."""
        if local:
            return {"source": "assembled", "assembled_from": dict(local), "upstream": dict(upstream)}
        return {"source": "raw", "upstream": dict(upstream)}

    def nl_ncscnl_advisories_index(self, *, q=None, since=None, until=None, kans=None, schade=None,
                                   limit=50, offset=0, execution=None, no_cache=None):
        """security nl_ncscnl_advisories_index: the Dutch NCSC advisory index — ONE data file
        (11,356 rows live 2026-12-11), each row a six-tuple whose last two slots are the SPA's
        own kans / schade levels (THE TUPLE LAW); every filter is local; CC0."""
        self._security_only("nl_ncscnl_advisories_index")
        r = security.nl_ncscnl.index_raw(q, since, until, kans, schade, limit=limit, offset=offset,
                                         cache=self._c._cache,
                                         no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        rows = result["rows"]
        top = (rows or [None])[0]
        flt = ", ".join(f"{k}={v}" for k, v in result["params"].items()) or "no filter"
        newest = result.get("newest") or {}
        return self._flat_env(
            tool="nl_ncscnl_advisories_index",
            input={"q": q, "since": since, "until": until, "kans": kans, "schade": schade,
                   "limit": int(limit), "offset": int(offset)},
            reason=(f"NCSC-NL advisory index ({flt}): {result['total']} of {result['index_total']} advisories "
                    f"match ({result['count']} on this slice; newest in the index {newest.get('id')} at "
                    f"{str(newest.get('published_at') or '—')[:10]})"
                    + (f"; e.g. {top['id']} [{top['kans']}/{top['schade']}] {top['title']} "
                       f"({str(top['published_at'])[:10]})" if top else
                       " — zero matches (a legal empty: no advisory carries that combination)")
                    + "; kans/schade are the SPA's own low|medium|high levels; take the id into "
                      "nl_ncscnl_advisory; CC0"),
            result=result,
            evidence=[{"quote": f"{x['id']} [{x['kans']}/{x['schade']}] {x['title']} "
                                f"({str(x['published_at'])[:10]})", "url": x["urls"]["html"]}
                      for x in rows[:5]],
            provider_id="nl_ncscnl", metas=[r["_meta"]],
            query=self._local_query(result["params"], {}),
        )

    def nl_ncscnl_advisory(self, *, advisory_id, revision=None, format="auto",
                           execution=None, no_cache=None):
        """security nl_ncscnl_advisory: one Dutch NCSC advisory — the CSAF v2.0 document for
        advisories from 2024 on, the PGP-signed text for the earlier years (THE CSAF-ERA LAW);
        the signed text is read, its signature is not verified; CC0."""
        self._security_only("nl_ncscnl_advisory")
        r = security.nl_ncscnl.advisory_raw(advisory_id, revision=revision, format=format,
                                            cache=self._c._cache,
                                            no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        if result["format"] == "csaf":
            cv = result.get("cvss") or []
            lead = "; ".join(f"{c['cve']} {c['base_score']} ({c['base_severity']})" for c in cv[:3]) \
                or "no CVSS vector on record"
            body = (f"CSAF v{result.get('csaf_version')}, {len(result['cve_ids'])} CVE(s) — {lead}; "
                    f"{len(result.get('products') or [])} affected product(s); published "
                    f"{str(result.get('initial_release_date') or '—')[:10]}; status {result.get('status') or '—'}")
            ev = [{"quote": f"{c['cve']} CVSS {c['base_score']} {c['base_severity']} [{c['scheme']}]",
                   "url": f"https://www.cve.org/CVERecord?id={c['cve']}"} for c in cv[:3]] or [
                {"quote": f"{result.get('title') or '—'} — {len(result['cve_ids'])} CVE id(s) on record",
                 "url": result["urls"]["csaf"] or result["urls"]["html"]}]
        else:
            fields = result.get("fields") or {}
            body = (f"signed text, {len(result['cve_ids'])} CVE id(s) on record; sections "
                    f"{', '.join(result.get('sections') or []) or '—'}")
            ev = [{"quote": f"{result.get('title') or fields.get('Titel') or '—'} — CVE ID "
                            f"{fields.get('CVE ID') or '—'}; Uitgiftedatum {fields.get('Uitgiftedatum') or '—'}",
                   "url": result["urls"]["text"] or result["urls"]["html"]}]
        return self._flat_env(
            tool="nl_ncscnl_advisory",
            input={"advisory_id": result["id"], "revision": revision, "format": format},
            reason=(f"NCSC-NL {result['id']} revision {result['revision']} ({result['format']}; "
                    f"kans {result.get('kans') or '—'} / schade {result.get('schade') or '—'}): "
                    f"{result.get('title') or (result.get('fields') or {}).get('Titel') or '—'}; {body}"
                    + ("; this advisory predates the CSAF era — the signed text is read, its PGP "
                       "signature is not verified" if result["format"] == "text" else "")
                    + "; the advisory text is Dutch; CC0"),
            result=result,
            evidence=ev,
            provider_id="nl_ncscnl", metas=[r["_meta"]],
            query={"source": "raw", "upstream": {"advisory_id": result["id"],
                                                 "revision": str(result["revision"])}},
        )

    def at_certat_feed(self, *, feed="warnings", q=None, cve=None, since=None, full=False,
                       limit=50, offset=0, execution=None, no_cache=None):
        """security at_certat_feed: one CERT.at feed window (five feeds on the feeds page,
        warnings = the advisories; fixed newest-first window, no paging); the filters are local
        post-filters; rows carry the lead unless full=True (THE LEAN-DEFAULT LAW); the operator
        states no reuse licence."""
        self._security_only("at_certat_feed")
        r = security.at_certat.feed_raw(feed, q=q, cve=cve, since=since, full=full, limit=limit,
                                        offset=offset, cache=self._c._cache,
                                        no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        reason, evidence = self._feed_readout(
            result, f"{result['feed']} feed — {result['feed_title'] or result['feed']}", full,
            lead="CERT.at", tail="; the feed text is German; the operator (CERT.at GmbH) states no reuse licence")
        return self._flat_env(
            tool="at_certat_feed",
            input={"feed": feed, "q": q, "cve": cve, "since": since, "full": bool(full),
                   "limit": int(limit), "offset": int(offset)},
            reason=reason,
            result=result,
            evidence=evidence,
            provider_id="at_certat", metas=[r["_meta"]],
            query=self._local_query(result["params"], {"feed": result["feed"]}),
        )

    def se_certse_feed(self, *, q=None, cve=None, since=None, full=False, limit=50, offset=0,
                       execution=None, no_cache=None):
        """security se_certse_feed: the CERT-SE advisory feed window (20 entries live
        2026-12-11, Swedish, no paging); the filters are local post-filters; rows carry the lead
        unless full=True (THE LEAN-DEFAULT LAW); free use with the source stated (the terms of
        the parent authority FRA)."""
        self._security_only("se_certse_feed")
        r = security.se_certse.feed_raw(q=q, cve=cve, since=since, full=full, limit=limit,
                                        offset=offset, cache=self._c._cache,
                                        no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        reason, evidence = self._feed_readout(
            result, "advisory feed", full,
            lead="CERT-SE", tail="; the feed text is Swedish; free use with the source stated (FRA website terms)")
        return self._flat_env(
            tool="se_certse_feed",
            input={"q": q, "cve": cve, "since": since, "full": bool(full),
                   "limit": int(limit), "offset": int(offset)},
            reason=reason,
            result=result,
            evidence=evidence,
            provider_id="se_certse", metas=[r["_meta"]],
            query=self._local_query(result["params"], {}),
        )

    # ---------- 0.3.109 E43: the security queue-drain sextet ----------

    def ca_cccs_alerts(self, *, serial=None, cccs_type=None, state=None, q=None, full=False,
                       limit=50, offset=0, execution=None, no_cache=None):
        """security ca_cccs_alerts: the Canadian Cyber Centre archive (the /api/cccs/threats
        endpoint the site's own Angular TransferState names — 6,623 records in one payload,
        back to 2016); every filter local; the body carries the English advisory then the
        French one and the derived text stops at the upstream's END ADVISORY -English- seam;
        canada.ca terms: non-commercial reproduction with attribution, commercial needs
        written permission (carried as a licence note, no key)."""
        self._security_only("ca_cccs_alerts")
        r = security.cccs.alerts_raw(serial, cccs_type, state, q, full=full, limit=limit,
                                     offset=offset, cache=self._c._cache,
                                     no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        rows = result["rows"]
        top = (rows or [None])[0]
        flt = ", ".join(f"{k}={v}" for k, v in result["params"].items()) or "no filter"
        reason = (f"Cyber Centre alerts & advisories ({flt}): {result['total']} of the "
                  f"{result['catalogue_count']} records match ({result['count']} on this slice)"
                  + (f"; e.g. {top['serial_number']} — {top['title'][:90]} ({top['type']}, "
                     f"{top['date_modified']})" if top else " — zero matches")
                  + ("; rows carry the English text and markup" if full else
                     "; rows carry the lead of the English advisory only — --full adds the text and markup")
                  + "; the Canada.ca terms permit non-commercial reproduction with attribution")
        return self._flat_env(
            tool="ca_cccs_alerts",
            input={"serial": serial, "type": cccs_type, "state": state, "q": q, "full": bool(full),
                   "limit": int(limit), "offset": int(offset)},
            reason=reason, result=result,
            evidence=[{"quote": f"{x['serial_number']} — {str(x['title'])[:140]} "
                                f"({x['type']}, {x['date_modified']})",
                       "url": x["url"]} for x in rows[:5]],
            provider_id="cccs", metas=[r["_meta"]],
            query=self._local_query(result["params"], {}),
        )

    def certeu_advisories(self, *, q=None, cve=None, since=None, full=False, limit=50, offset=0,
                          execution=None, no_cache=None):
        """security certeu_advisories: the CERT-EU advisory RSS window (10 items live
        2026-12-14; THE RSS-IS-THE-LANE LAW — the host's pages answer 502 to this egress while
        the feed answers 200); the filters are local post-filters; no licence statement is
        readable from this egress."""
        self._security_only("certeu_advisories")
        r = security.cert_eu.feed_raw(q=q, cve=cve, since=since, full=full, limit=limit,
                                      offset=offset, cache=self._c._cache,
                                      no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        reason, evidence = self._feed_readout(
            result, f"{result['feed_title'] or 'CERT-EU advisories'}", full,
            lead="CERT-EU", tail="; the feed text is English; no licence statement is readable from this egress")
        return self._flat_env(
            tool="certeu_advisories",
            input={"q": q, "cve": cve, "since": since, "full": bool(full),
                   "limit": int(limit), "offset": int(offset)},
            reason=reason, result=result, evidence=evidence,
            provider_id="cert_eu", metas=[r["_meta"]],
            query=self._local_query(result["params"], {}),
        )

    def ch_bacs_warnungen(self, *, lang="de", slug=None, q=None, full=False, limit=50, offset=0,
                          execution=None, no_cache=None):
        """security ch_bacs_warnungen: the Swiss NCSC warnings on the BACS host (the default
        lane is the language sitemap's warnung-* index; --slug fetches one SSR page into a
        card); the NCSC->BACS migration law; no reuse licence is stated on the site."""
        self._security_only("ch_bacs_warnungen")
        r = security.bacs.warnungen_raw(lang, slug, q, full=full, limit=limit, offset=offset,
                                        cache=self._c._cache,
                                        no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        if slug:
            card = result["page"]
            reason = (f"BACS warning {result['slug']} — {card['title']}"
                      + (f" ({card['published']})" if card.get("published") else "")
                      + (f", {len(card.get('sections') or [])} sections" if card.get("sections") else "")
                      + ("; rows carry the main-region text and markup" if full
                         else "; the card carries the lead — --full adds the text and markup")
                      + "; no reuse licence is stated on the site")
            evidence = [{"quote": f"{card['title']}", "url": f"https://www.bacs.admin.ch/{lang}/{result['slug']}"}]
            return self._flat_env(
                tool="ch_bacs_warnungen",
                input={"lang": lang, "slug": slug, "full": bool(full)},
                reason=reason, result=result, evidence=evidence,
                provider_id="bacs", metas=[r["_meta"]],
                query={"source": "raw", "upstream": {}},
            )
        rows = result["rows"]
        top = (rows or [None])[0]
        flt = ", ".join(f"{k}={v}" for k, v in result["params"].items()) or "no filter"
        reason = (f"BACS warnings index, {lang} sitemap ({flt}): {result['total']} of the "
                  f"{result['catalogue_count']} warnung pages match ({result['count']} on this slice)"
                  + (f"; e.g. {top['slug']}" if top else " — zero matches")
                  + "; --slug fetches one page into a card")
        return self._flat_env(
            tool="ch_bacs_warnungen",
            input={"lang": lang, "slug": slug, "q": q, "full": bool(full),
                   "limit": int(limit), "offset": int(offset)},
            reason=reason, result=result,
            evidence=[{"quote": x["slug"], "url": x["url"]} for x in rows[:5]],
            provider_id="bacs", metas=[r["_meta"]],
            query=self._local_query({k: v for k, v in result["params"].items() if k != "lang"},
                                    {"lang": lang}),
        )

    def cisa_vulnrichment(self, *, cve=None, execution=None, no_cache=None):
        """security cisa_vulnrichment: one CISA ADP Vulnrichment record through the repo
        contents API (THE BUCKET LAW: vpath = {year}/{serial[0]}xxx/{CVE}.json assembled
        locally, one call); a 404 (no ADP enrichment for the id) is reported as not-found;
        CC0."""
        self._security_only("cisa_vulnrichment")
        r = security.github.vulnrichment_raw(cve, cache=self._c._cache,
                                             no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        card = result["record"]
        ssvc = card.get("ssvc") or {}
        opts = ", ".join(f"{list(o.keys())[0]}={list(o.values())[0]}"
                         for o in (ssvc.get("options") or [])[:3]) if ssvc else None
        reason = (f"CISA Vulnrichment {result['cve']} — {card['state'] or 'state unknown'}"
                  + (f", SSVC {opts}" if opts else ", no SSVC decision in the record")
                  + (f", {len(card['metrics'])} CVSS metric entr{'ies' if len(card['metrics']) != 1 else 'y'}"
                     if card["metrics"] else "")
                  + (f", timestamps {len(card['timestamps'])}" if card.get("timestamps") else "")
                  + f" (vpath {r['params']['vpath']}); CC0")
        return self._flat_env(
            tool="cisa_vulnrichment",
            input={"cve": result["cve"]},
            reason=reason, result=result,
            evidence=[{"quote": f"{card['cve_id']} — SSVC "
                                f"{json.dumps(ssvc.get('options'))[:160] if ssvc else 'absent'}",
                       "url": f"https://github.com/cisagov/vulnrichment/blob/develop/{r['params']['vpath']}"}],
            provider_id="github", metas=[r["_meta"]],
            query={"source": "raw", "upstream": {"vpath": r["params"]["vpath"]}},
        )

    def fr_certfr_feed(self, *, q=None, cve=None, since=None, full=False, limit=50, offset=0,
                       execution=None, no_cache=None):
        """security fr_certfr_feed: the CERT-FR (ANSSI) advisory RSS window (40 items live
        2026-12-14, French); the filters are local post-filters; the Etalab Licence Ouverte
        per the site's mentions légales — free reuse with the source stated."""
        self._security_only("fr_certfr_feed")
        r = security.cert_fr.feed_raw(q=q, cve=cve, since=since, full=full, limit=limit,
                                      offset=offset, cache=self._c._cache,
                                      no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        reason, evidence = self._feed_readout(
            result, f"{result['feed_title'] or 'CERT-FR'}", full,
            lead="CERT-FR", tail="; the feed text is French; the Etalab Licence Ouverte applies "
                                 "(free reuse with the source stated)")
        return self._flat_env(
            tool="fr_certfr_feed",
            input={"q": q, "cve": cve, "since": since, "full": bool(full),
                   "limit": int(limit), "offset": int(offset)},
            reason=reason, result=result, evidence=evidence,
            provider_id="cert_fr", metas=[r["_meta"]],
            query=self._local_query(result["params"], {}),
        )

    def github_advisories(self, *, severity=None, adv_type=None, ecosystem=None, cve=None,
                          affects=None, ghsa=None, per_page=30, page=1,
                          execution=None, no_cache=None):
        """security github_advisories: the GitHub Advisory Database (api.github.com — THE RATE
        LAW: 60 anonymous requests/hour SHARED across the host; lookup-shaped). severity / type
        / ecosystem / cve / affects are SERVER parameters; per_page + page are the server's own
        paging; --ghsa switches to the card lane (THE CVE-404 LAW: the card takes GHSA ids
        only). The database is CC-BY-4.0."""
        self._security_only("github_advisories")
        r = security.github.advisories_raw(severity=severity, adv_type=adv_type,
                                           ecosystem=ecosystem, cve=cve, affects=affects,
                                           ghsa=ghsa, per_page=per_page, page=page,
                                           cache=self._c._cache,
                                           no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        rows = result["rows"]
        top = (rows or [None])[0]
        flt = ", ".join(f"{k}={v}" for k, v in result["params"].items() if k not in ("per_page", "page")) \
            or "no filter"
        lane = f"card lane {r['params']['ghsa']}" if ghsa else f"list (page {result['paging']['page']})"
        reason = (f"GitHub Advisory Database, {lane} ({flt}): {result['count']} rows"
                  + (f"; e.g. {top['ghsa_id']} ({top['severity']}, {top['cve_id'] or 'no CVE'}) — "
                     f"{str(top['summary'])[:90]}" if top else " — zero rows")
                  + "; the anonymous budget is 60 requests/hour on this host — lookup-shaped"
                  + "; the database is CC-BY-4.0")
        return self._flat_env(
            tool="github_advisories",
            input={"severity": severity, "type": adv_type, "ecosystem": ecosystem, "cve": cve,
                   "affects": affects, "ghsa": ghsa, "per_page": int(per_page), "page": int(page)},
            reason=reason, result=result,
            evidence=[{"quote": f"{x['ghsa_id']} ({x['severity']}) — {str(x['summary'])[:140]}",
                       "url": x["url"]} for x in rows[:5]],
            provider_id="github", metas=[r["_meta"]],
            query={"source": "raw", "upstream": result["params"]},
        )

    @staticmethod
    def _feed_readout(result, feed_label, full, *, lead, tail):
        """The shared reason + evidence of the two feed faces (same window shape, same lean-default law)."""
        rows = result["rows"]
        top = (rows or [None])[0]
        flt = ", ".join(f"{k}={v}" for k, v in (result.get("params") or {}).items()) or "no filter"
        newest = ((result.get("span") or {}).get("newest") or {}).get("published")

        def tag(x):
            return (f"{x['title']} ({str(x['published'])[:10]})"
                    + (f" — {', '.join(x['cve_ids'][:3])}" if x["cve_ids"] else ""))

        reason = (f"{lead} {feed_label} ({flt}): {result['total']} of the {result['window']} entries "
                  f"in the window match ({result['count']} on this slice"
                  + (f"; newest match {str(newest)[:10]}" if newest else "") + ")"
                  + (f"; e.g. {tag(top)}" if top else
                     " — zero matches (a legal empty: nothing in the window carries it)")
                  + ("; rows carry the whole text and markup" if full else
                     "; rows carry the lead only — --full adds the whole text and markup")
                  + tail)
        evidence = [{"quote": tag(x), "url": x["url"]} for x in rows[:5]]
        return reason, evidence

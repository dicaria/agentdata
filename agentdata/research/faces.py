"""research faces — flat face-method mixin (0.2.6 domain split, migrated from client.py _Domain).

Mixes into the root _Domain (assembled via MRO, see client.py); discipline: no __init__,
depend only on root internals (_flat_env/_c/_request…), method names globally unique across
domains (a collision would shadow another domain's face).
"""
from ..errors import SdkError


from .. import research  # call through the domain module (historical shape, kept for minimal churn)

class ResearchFaces:
    def _research_only(self, tool: str):
        if self.name != "research":
            raise SdkError("usage_error", detail=f"{tool} is a research-domain capability (not available on the {self.name} domain)")

    def nsf_awards(self, *, keyword=None, id=None, rpp=25, offset=0,
                    execution=None, no_cache=None):
        """research nsf_awards: NSF funding search (awards.json verbatim four params; keyword
        full-text × id point lookup, XOR enforced locally; rpp 1-200 upstream doc wall; upstream
        sends no total — a full page signals more via has_more)."""
        self._research_only("nsf_awards")
        r = research.nsf.awards_raw(keyword, id=id, rpp=rpp, offset=offset,
                                     cache=self._c._cache,
                                     no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        top = (result["rows"] or [None])[0]
        q = keyword or id
        return self._flat_env(
            tool="nsf_awards", input={"keyword": keyword, "id": id,
                                      "rpp": r["params"]["rpp"], "offset": r["params"]["offset"]},
            reason=(f"NSF: '{q}' — {result['count']} rows this page"
                    + (" (full page, likely more — continue with --offset)" if result.get("has_more") else "")
                    + (f", top hit {top['id']} {top['title'] or '—'}"
                       f" ({top['institution'] or '—'}, ${top['amount'] or '—'})" if top else ", zero hits")),
            result=result,
            evidence=[{"quote": f"{a['id'] or '—'} = {a['title'] or '—'}"
                                f" ({a['institution'] or '—'}, PI {a['principal_investigator'] or '—'})",
                       "url": a["award_notice_url"] or "https://www.nsf.gov/awardsearch/"}
                      for a in result["rows"][:5]],
            provider_id="nsf", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    def nih_reporter_projects(self, *, org_name=None, fiscal_year=None,
                              limit=25, offset=0, execution=None, no_cache=None):
        """research nih_reporter_projects: NIH funded-project search (/v2/projects/search POST;
        at least one of org_name/fiscal_year (local safety wall); criteria=snake_case hard-bound
        upstream (a wrong shape is silently ignored — bare params are not passed through);
        offset+limit ≤15,000 upstream deep-paging wall. 0.3.93: the include_fields passthrough
        is removed (upstream reads it as a whitelist TRIM — a 1-field payload — and the old
        projection turned that into all-null rows); the fixed row now carries the enrichment
        axis it was dropping: grant numbers, start/end + budget dates, direct/indirect costs,
        terms/pref_terms, spending_categories_desc, phr_text, funding_mechanism,
        agency_ic_admin, program_officers, project_detail_url, is_active/is_new/covid_response)."""
        self._research_only("nih_reporter_projects")
        r = research.nih_reporter.projects_raw(org_name, fiscal_year=fiscal_year,
                                                limit=limit, offset=offset,
                                                cache=self._c._cache,
                                                no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        top = (result["rows"] or [None])[0]
        crit = r["params"]["criteria"]
        who = ""
        if crit.get("org_names"):
            who += f"org '{crit['org_names'][0]}' "
        if crit.get("fiscal_years"):
            who += f"FY{crit['fiscal_years'][0]} "
        if result["total"] is None:
            reason = f"NIH RePORTER: {result['count']} items returned"
        else:
            reason = (f"NIH RePORTER: {who}— {result['total']} items in total, {result['count']} on this page"
                      + (f", top hit {top['appl_id']} {top['project_title'] or '—'}"
                         f" ({top['org_name'] or '—'})" if top else "")
                      + (f" — human-readable search page {result['search_url']}" if result.get("search_url") else ""))
        return self._flat_env(
            tool="nih_reporter_projects",
            input={"org_name": org_name, "fiscal_year": fiscal_year,
                   "limit": r["params"]["limit"],
                   "offset": r["params"]["offset"]},
            reason=reason,
            result=result,
            evidence=[{"quote": f"{p['appl_id'] or '—'} = {p['project_title'] or '—'}"
                                f" ({p['org_name'] or '—'}, "
                                f"{'/'.join(x['full_name'] or '—' for x in p['pis'][:2]) or '—'})",
                       "url": p.get("project_detail_url") or f"https://reporter.nih.gov/project-details/{p['appl_id']}"}
                      for p in result["rows"][:5]],
            provider_id="nih-reporter", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    # —— 0.2.4 research new faces (OpenAlex/Crossref/GtR/NIH bridge/iCite/bioRxiv/OpenCitations) ——

    def openalex_works(self, *, search=None, ror=None, doi=None, title_search=None,
                       from_publication_date=None, to_publication_date=None,
                       work_type=None, sort=None,
                       per_page=25, cursor=None, select=None, execution=None, no_cache=None):
        """research openalex_works: global scholarly output search (/works verbatim name;
        search full-text × ror institution edge × doi × title_search — four constraints combined
        with AND; per_page 1-200 explicit upstream 400 wall; the cursor encodes paging only —
        when continuing, the constraint parameters must be re-sent unchanged; select is
        force-merged with the core fields (adversarial-review constraints 2/3); 0.3.86 DX2 adds
        the narrowing filters (publication-date window, upstream's work-type vocabulary, sort
        order) and the abstract/venue projection — a paper found here can now be read). THE
        CURSOR-CONTINUATION GATE (census 2026-12-07): the '*' bootstrap works and hands a
        token, but every token continuation 401s upstream from our egress (raw-probed three
        encodings + mailto; the SDK channel identical) — not a param death, a gate; per-page
        offset paging is the working channel while it stands."""
        self._research_only("openalex_works")
        r = research.openalex.works_raw(search, ror=ror, doi=doi, title_search=title_search,
                                         from_publication_date=from_publication_date,
                                         to_publication_date=to_publication_date,
                                         work_type=work_type, sort=sort,
                                         per_page=per_page, cursor=cursor, select=select,
                                         cache=self._c._cache,
                                         no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        top = (result["rows"] or [None])[0]
        cons = []
        if search:
            cons.append(f"full-text '{search}'")
        if r["params"].get("filter"):
            cons.append("filter " + r["params"]["filter"])
        if r["params"].get("sort"):
            cons.append("sort " + r["params"]["sort"])
        return self._flat_env(
            tool="openalex_works",
            input={"search": search, "ror": ror, "doi": doi, "title_search": title_search,
                   "from_publication_date": from_publication_date,
                   "to_publication_date": to_publication_date,
                   "work_type": work_type, "sort": sort,
                   "per_page": r["params"]["per-page"], "cursor": cursor, "select": select},
            reason=(f"OpenAlex: {' × '.join(cons)} — {result['total']:,} works hit, {result['count']} rows this page"
                    + (f", top hit {top['display_name'] or '—'}"
                       f" ({top['publication_year']}, cited {top['cited_by_count']}"
                       + (f", venue {top['venue']}" if top.get("venue") else "")
                       + (f", abstract {len(top['abstract'])} chars" if top.get("abstract") else ", no abstract")
                       + ")" if top else "")
                    + (" — continue with next_cursor (re-send the constraint parameters unchanged)" if result.get("next_cursor") else "")),
            result=result,
            evidence=[{"quote": f"{w['display_name'] or '—'} ({w['publication_year']}, "
                                + "; ".join((a["institutions"] or [{}])[0].get("display_name")
                                            or (a["raw_author_name"] or a["author"] or "—")
                                            for a in w["authorships"][:2])
                                + f", cited {w['cited_by_count']}"
                                + (f", venue {w['venue']}" if w.get("venue") else "")
                                + (f", abstract {len(w['abstract'])} chars" if w.get("abstract") else ""),
                       "url": w["doi"] or w["id"]}
                      for w in result["rows"][:5]],
            provider_id="openalex", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    def openalex_institutions(self, *, search=None, per_page=25, execution=None, no_cache=None):
        """research openalex_institutions: institution candidate search (/institutions?search=
        verbatim name; same-name clones in different countries coexist (a pfizer probe returned
        24 candidates incl. US/UK/FR) — **the candidate list is never auto-picked**: choose the
        ROR explicitly, then query output via openalex_works (adversarial-review constraint 1))."""
        self._research_only("openalex_institutions")
        r = research.openalex.institutions_raw(search, per_page=per_page,
                                                cache=self._c._cache,
                                                no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        top = (result["rows"] or [None])[0]
        return self._flat_env(
            tool="openalex_institutions",
            input={"search": search, "per_page": r["params"]["per-page"]},
            reason=(f"OpenAlex institution candidates: '{search}' hit {result['total']}, {result['count']} rows this page"
                    + (f", top relevance {top['display_name']} ({top['ror']}, {top['type']}, "
                       f"{top['works_count']:,} works) — same-name clones in different countries: "
                       "pick the ROR manually, then query output via openalex_works --ror" if top else ", zero hits")),
            result=result,
            evidence=[{"quote": f"{i['display_name']} ({i['ror']}, {i['country_code']} {i['type']}, "
                                f"{i['works_count']:,} works, cited {i['cited_by_count']:,})",
                       "url": i["id"]}
                      for i in result["rows"][:5]],
            provider_id="openalex", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    def crossref_retractions(self, doi=None, *, query=None, rows=25, cursor=None,
                             from_pub_date=None, execution=None, no_cache=None):
        """research crossref_retractions: the retraction lane over the DOI registry
        (filter=update-type:retraction, 82,421 notices; doi → THE DOUBLE-LINK VERDICT —
        one GET /works/{doi}: status retracted (updated-by carries the notices) /
        retraction_notice (this DOI IS one) / not_marked, plus the publisher's own
        'RETRACTED:' title stamp; query → notice search over query.bibliographic, each
        row's update_to[] pointing at the original(s); entries carry source
        'retraction-watch' (w/ record-id) | 'publisher' verbatim — a both-sides marking
        appears once per source; the enum-first law: type:retraction /
        relation-type:is-retraction-of both 400, update-type is the only door)."""
        self._research_only("crossref_retractions")
        cache, nc = self._c._cache, self._c.no_cache if no_cache is None else bool(no_cache)
        if doi:
            v = research.crossref.work_retraction_status(doi, cache=cache, no_cache=nc)
            verdict = {"retracted": "RETRACTED", "retraction_notice": "itself a retraction notice",
                       "not_marked": "no retraction marking"}[v["status"]]
            n_by = len(v["updated_by"])
            rw_sources = sorted({x["source"] for x in v["updated_by"]} | {x["source"] for x in v["update_to"]})
            result = {k: x for k, x in v.items() if k != "_meta"}
            return self._flat_env(
                tool="crossref_retractions",
                input={"doi": result["doi"]},
                reason=(f"Crossref retraction verdict for {result['doi']}: {verdict}"
                        + (f" — {n_by} notice link(s), sources {', '.join(str(s) for s in rw_sources)}"
                           if n_by else "")
                        + (f"; title carries the publisher's 'RETRACTED:' stamp" if result["retracted_prefix"] else "")
                        + (f" ({result['title'][:80]}…)" if result["title"] else "")),
                result=result,
                evidence=[{"quote": f"{x.get('label') or x.get('type')} by {x.get('source')}"
                                    + (f" (record {x.get('record_id')})" if x.get("record_id") else "")
                                    + (f", updated {x.get('updated')}" if x.get("updated") else ""),
                           "url": f"https://doi.org/{x['doi']}"}
                          for x in (v["updated_by"] + v["update_to"])[:5]],
                provider_id="crossref", metas=[v["_meta"]],
                query={"source": "raw", "upstream": {"doi": result["doi"]}},
            )
        r = research.crossref.retractions_raw(query, rows=rows, cursor=cursor,
                                              from_pub_date=from_pub_date,
                                              cache=cache, no_cache=nc)
        result = {k: x for k, x in r.items() if k != "_meta"}
        top = (result["rows"] or [None])[0]
        return self._flat_env(
            tool="crossref_retractions",
            input={"query": query, "rows": r["params"]["rows"], "cursor": cursor,
                   "from_pub_date": from_pub_date},
            reason=(f"Crossref retraction notices: {result['total']:,} in the corpus"
                    + (f", title-search '{query}'" if query else "")
                    + (f", notices since {from_pub_date}" if from_pub_date else "")
                    + f" — {result['count']} rows this page"
                    + (f", top {top['title'] or '—'} retracts {top['update_to'][0]['doi']}"
                       + f" (record {top['update_to'][0].get('record_id')})"
                       if top and top.get("update_to") else "")
                    + (" (cursor continuation available)" if result.get("next_cursor") else "")),
            result=result,
            evidence=[{"quote": f"{x['title'] or '—'} → retracts "
                                + ", ".join(u["doi"] for u in x["update_to"][:2]),
                       "url": f"https://doi.org/{x['doi']}"}
                      for x in result["rows"][:5]],
            provider_id="crossref", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    def crossref_works(self, *, query=None, funder=None, award_number=None, rows=25,
                       offset=0, cursor=None, from_pub_date=None, to_pub_date=None,
                       execution=None, no_cache=None):
        """research crossref_works: DOI registry paper search (/works verbatim name; query
        full-text × funder (funder DOI→filter=funder:, the funder-output bridge) × award_number
        (filter=award.number: combined with funder narrows exactly to the award number) ×
        from/to_pub_date (publication window adopted in 0.2.9) combine with AND;
        cursor=deep-pager is the proper deep-paging channel (adopted 0.2.9, "*" for the first
        page/next_cursor to continue, mutually exclusive with offset — the offset channel is
        the way around the 10,000 wall); awards live only inside rows and cannot be selected —
        probe-confirmed)."""
        self._research_only("crossref_works")
        r = research.crossref.works_raw(query, funder=funder, award_number=award_number,
                                         rows=rows, offset=offset, cursor=cursor,
                                         from_pub_date=from_pub_date, to_pub_date=to_pub_date,
                                         cache=self._c._cache,
                                         no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        top = (result["rows"] or [None])[0]
        cons = []
        if query:
            cons.append(f"full-text '{query}'")
        if funder:
            cons.append(f"funder {funder}")
            if award_number:
                cons.append(f"award {award_number}")
        if from_pub_date or to_pub_date:
            cons.append(f"pub window {from_pub_date or '…'}~{to_pub_date or '…'}")
        return self._flat_env(
            tool="crossref_works",
            input={"query": query, "funder": funder, "award_number": award_number,
                   "rows": r["params"]["rows"],
                   "offset": r["params"].get("offset"), "cursor": cursor,
                   "from_pub_date": from_pub_date, "to_pub_date": to_pub_date},
            reason=(f"Crossref: {' × '.join(cons) or 'hits'} — {result['total']:,} works in total, {result['count']} rows this page"
                    + (f", top hit {top['title'] or '—'} ({top['container_title'] or top['type']}, {top['year']})"
                       if top else ", zero hits")
                    + (", cursor continuation available" if result.get("next_cursor") else
                       (" (cursor last page)" if cursor else ""))),
            result=result,
            evidence=[{"quote": f"{w['title'] or '—'} ({w['container_title'] or w['type'] or '—'}, {w['year']}, "
                                + ("; ".join(f"{f['name']} award {'/'.join(f['award'][:2])}" for f in w["funders"])
                                   if w["funders"] else "no funder block in row") + ")",
                       "url": w["url"] or f"https://doi.org/{w['doi']}"}
                      for w in result["rows"][:5]],
            provider_id="crossref", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    def gb_gtr_projects(self, *, q=None, s=20, p=1, execution=None, no_cache=None):
        """research gb_gtr_projects: UK UKRI funded-project search (/projects?q= verbatim three
        params; s≥10 upstream 400 wall (probe showed a friendly error); upstream sends no
        total — a full page signals more via has_more; the organisation edge is a second hop
        in detail (links.link[] rel=LEAD_ORG), this face is the list only)."""
        self._research_only("gb_gtr_projects")
        r = research.gb_gtr.projects_raw(q, s=s, p=p,
                                       cache=self._c._cache,
                                       no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        top = (result["rows"] or [None])[0]
        return self._flat_env(
            tool="gb_gtr_projects",
            input={"q": q, "s": r["params"]["s"], "p": r["params"]["p"]},
            reason=(f"UKRI GtR: '{q}' — {result['count']} rows this page"
                    + (" (full page, likely more — continue with --p)" if result.get("has_more") else "")
                    + (f", top hit {top['title'] or '—'} ({top['status'] or '—'}, "
                       f"{top['start'] or '?'}→{top['end'] or '?'}, {top['lead_funder'] or '—'})"
                       if top else ", zero hits")),
            result=result,
            evidence=[{"quote": f"{x['title'] or '—'} ({x['status'] or '—'}, "
                                f"{x['start'] or '?'}→{x['end'] or '?'})",
                       "url": x["href"]}
                      for x in result["rows"][:5]],
            provider_id="gb_gtr", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    def nih_reporter_publications(self, *, pmids=None, appl_ids=None, limit=25, offset=0,
                                  execution=None, no_cache=None):
        """research nih_reporter_publications: NIH funding↔paper bridge table
        (/v2/publications/search POST; criteria accepts exactly two keys, pmids/appl_ids —
        every other key is **silently ignored** upstream and the whole 8.3M table gets dumped
        (probe-confirmed), hence the local wall = at least one of the two, and no other
        criteria is passed through; rows = the 3-key bridge {coreproject,pmid,applid};
        0 rows = no linkage on record for that project (sparseness is a real answer; Yale
        FY2018 probed with zero linked papers))."""
        self._research_only("nih_reporter_publications")
        r = research.nih_reporter.publications_raw(pmids, appl_ids=appl_ids,
                                                    limit=limit, offset=offset,
                                                    cache=self._c._cache,
                                                    no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        top = (result["rows"] or [None])[0]
        crit = r["params"]["criteria"]
        who = f"pmid {'/'.join(str(x) for x in crit['pmids'])}" if "pmids" in crit \
            else f"appl {crit['appl_ids'][0]}" + (f" and {len(crit['appl_ids'])} items" if len(crit["appl_ids"]) > 1 else "")
        return self._flat_env(
            tool="nih_reporter_publications",
            input={"pmids": r["params"]["criteria"].get("pmids"),
                   "appl_ids": r["params"]["criteria"].get("appl_ids"),
                   "limit": r["params"]["limit"], "offset": r["params"]["offset"]},
            reason=(f"NIH RePORTER bridge: {who} — {result['total']} linked records in total, {result['count']} rows this page"
                    + (f", top hit applid {top['applid']} → pmid {top['pmid']} ({top['coreproject']})"
                       if top else " — 0 rows = no linkage on record for that project (sparse linkage is a real answer, not a failed query)")),
            result=result,
            evidence=[{"quote": f"applid {x['applid']} ↔ pmid {x['pmid']} ({x['coreproject']})",
                       "url": f"https://reporter.nih.gov/project-details/{x['applid']}"}
                      for x in result["rows"][:5]],
            provider_id="nih-reporter", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    def icite_pubs(self, *, pmid=None, execution=None, no_cache=None):
        """research icite_pubs: PubMed paper citation-impact card (/pubs?pmids= query-parameter
        single record; RCR/FCR/clinical citations (is_clinical/cited_by_clin_count; the upstream
        cited_by is a pmid array already reduced to a count) — the final impact hop after
        nih_reporter_publications yields a pmid)."""
        self._research_only("icite_pubs")
        r = research.icite.pub_raw(pmid, cache=self._c._cache,
                                    no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        cb = result["cited_by_count"]
        cb_txt = f"{cb:,}" if isinstance(cb, int) else "—"   # empty card (pmid not in iCite): None must not crash
        rcr = result["relative_citation_ratio"]
        return self._flat_env(
            tool="icite_pubs",
            input={"pmid": result["pmid"]},
            reason=(f"iCite: pmid {result['pmid']} ({result['journal'] or '—'} {result['year'] or '—'}) "
                    f"cited {cb_txt}, RCR {rcr if rcr is not None else '—'}"
                    + (" (incl. clinical citations — cited_by_clin on record)" if result.get("cited_by_clin_count") else "")),
            result=result,
            evidence=[{"quote": f"{(result['title'] or '—')[:80]} (cited {cb_txt}, "
                                f"RCR {rcr if rcr is not None else '—'})",
                       "url": f"https://pubmed.ncbi.nlm.nih.gov/{result['pmid']}/"}],
            provider_id="icite", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    def biorxiv_details(self, *, from_date=None, to_date=None, cursor=0, server="biorxiv",
                        execution=None, no_cache=None):
        """research biorxiv_details: bioRxiv/medRxiv preprint interval metadata stream
        (/details/{server}/{from}/{to}/{cursor} verbatim name; 0.3.88 E28 parameterizes the
        server segment — closed set biorxiv|medrxiv; authors is a semicolon-joined string,
        jatsxml = a full-text XML link, not inline — the full-text bulk path goes through
        jatsxml_url, this face is metadata only; the messages count strings are already
        normalized). THE ROW-OFFSET CURSOR LAW (census 2026-12-07): the {cursor} segment is
        a row start offset, not a page index — cursor=1 shifts one row, cursor=30 skips 30;
        page through with cursor += previous count."""
        self._research_only("biorxiv_details")
        r = research.biorxiv.details_raw(from_date, to_date, cursor=cursor, server=server,
                                          cache=self._c._cache,
                                          no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        top = (result["rows"] or [None])[0]
        sv = r["params"]["server"]
        return self._flat_env(
            tool="biorxiv_details",
            input={"from_date": from_date, "to_date": to_date, "cursor": r["params"]["cursor"],
                   "server": sv},
            reason=(f"{sv}: {from_date}→{to_date} interval holds {result['total']:,} papers, "
                    f"cursor {r['params']['cursor']} page has {result['count']} rows"
                    + (" (a non-empty page may not be the end — continue with --cursor)" if result.get("has_more") else " (empty page = interval exhausted)")
                    + (f", top hit {top['title'] or '—'} ({top['category'] or '—'}, "
                       f"{top['author_corresponding_institution'] or '—'})" if top else ", zero hits")),
            result=result,
            evidence=[{"quote": f"{x['title'] or '—'} ({x['category'] or '—'}, {x['date']}, "
                                f"{x['author_corresponding_institution'] or '—'})",
                       "url": f"https://doi.org/{x['doi']}"}
                      for x in result["rows"][:5]],
            provider_id="biorxiv", metas=[r["_meta"]],
            query={"source": "raw", "upstream": {"server": sv, "from_date": from_date,
                                                 "to_date": to_date,
                                                 "cursor": r["params"]["cursor"]}},
        )

    def opencitations_citations(self, *, doi=None, execution=None, no_cache=None):
        """research opencitations_citations: open citation index COCI (/index/v1/citations/{doi}
        — the full list for one DOI, verbatim name; the doi: prefix is auto-stripped (the
        upstream 400 wall reports the format itself); the upstream limit parameter is silently
        ignored (probe: ?limit=3 still returned all 217 rows) — no fake pagination, the full
        list comes back)."""
        self._research_only("opencitations_citations")
        r = research.opencitations.citations_raw(doi, cache=self._c._cache,
                                                  no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        top = (result["rows"] or [None])[0]
        return self._flat_env(
            tool="opencitations_citations",
            input={"doi": result["doi"]},
            reason=(f"OpenCitations COCI: {result['doi']} cited {result['count']} times (full list; "
                    "the upstream limit is silently ignored, no fake pagination)"
                    + (f", latest {top['citing']} ({top['creation']})" if top else " — zero citations is a legitimate answer")),
            result=result,
            evidence=[{"quote": f"{x['citing']} → {x['cited']} ({x['creation']}, OCI {x['oci']})",
                       "url": f"https://doi.org/{x['citing']}"}
                      for x in result["rows"][:5]],
            provider_id="opencitations", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    # ---------- 0.3.86 DX2: the research literature face (Europe PMC, topic search) ----------

    def epmc_literature(self, *, query=None, result_type="core", page_size=25,
                        cursor_mark="*", sort=None, execution=None, no_cache=None):
        """research epmc_literature: Europe PMC topic literature search (realtime, local
        execution; /search Europe PMC all-field syntax; result_type=core by default — the
        lite rows carry NO abstractText (probed 2026-12-04: abstract length 0) while core
        carries the full abstract plus journalTitle/pubYear/pmid/doi/pubType; since 0.3.93
        the healthcare epmc_search face defaults core too (medical-course team feedback —
        the abstract is the row's payload); same provider id, one politeness bucket, two
        domain faces (the dk-ft precedent); pageSize 1-1000 upstream wall; sort is a free
        upstream string ("CITED desc"))."""
        self._research_only("epmc_literature")
        r = research.epmc.literature_raw(query, result_type=result_type, page_size=page_size,
                                          cursor_mark=cursor_mark, sort=sort,
                                          cache=self._c._cache,
                                          no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        top = (result["rows"] or [None])[0]
        return self._flat_env(
            tool="epmc_literature",
            input={"query": query, "result_type": result_type,
                   "page_size": r["page_size"], "cursor_mark": cursor_mark, "sort": sort},
            reason=(f"Europe PMC: '{result['query']}' — {result['hitCount']:,} hits, "
                    f"{result['count']} rows this page (resultType={result_type})"
                    + (f", top hit {top['title'] or '—'} ({top['journal'] or '—'}, {top['pub_year'] or '—'}"
                       + (f", abstract {len(top['abstract'])} chars" if top.get("abstract") else ", no abstract")
                       + ")" if top else ", zero hits")
                    + (" — continue with next_cursor_mark" if result.get("next_cursor_mark") else "")),
            result=result,
            evidence=[{"quote": f"{w['title'] or '—'} ({w['journal'] or '—'}, {w['pub_year'] or '—'})"
                                + (f" — {(w['abstract'] or '')[:180]}" if w.get("abstract") else ""),
                       "url": w.get("url") or (f"https://doi.org/{w['doi']}" if w.get("doi") else None)}
                      for w in result["rows"][:5]],
            provider_id="epmc", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    # ---------- 0.3.88 E28: the read layer + the enrichment quartet ----------

    def epmc_fulltext(self, *, pmcid=None, execution=None, no_cache=None):
        """research epmc_fulltext: Europe PMC full-text section map (GET /{PMCID}/fullTextXML
        → JATS XML parsed HERE with stdlib ElementTree — title/journal/year/abstract plus one
        {heading, text} entry per body <sec>; one call reads the paper). THE NON-OA 500 LAW:
        articles without a fulltext on record answer a deterministic upstream 500 (probed
        PMC11492715 — not transient, a retry cannot fix it); unknown PMCIDs join the
        500 family too (2026-12-04 direct probes: PMC123/PMC00000001 both 500) →
        upstream_unavailable — the op's notFound:[404] stays as a defensive pin only."""
        self._research_only("epmc_fulltext")
        r = research.epmc.fulltext_raw(pmcid, cache=self._c._cache,
                                        no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        return self._flat_env(
            tool="epmc_fulltext",
            input={"pmcid": result["pmcid"]},
            reason=(f"Europe PMC fulltext: {result['pmcid']} — '{result['title'] or '—'}' "
                    f"({result['journal'] or '—'}, {result['year'] or '—'}), "
                    f"{result['n_sections']} sections, {result['body_chars']:,} chars of body text"
                    + (f", abstract {len(result['abstract'])} chars" if result.get("abstract") else ", no abstract block")),
            result=result,
            evidence=[{"quote": f"{s['heading']} — {s['text'][:160]}",
                       "url": result["html_url"]}
                      for s in result["sections"][:5]],
            provider_id="epmc", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    def epmc_citations(self, *, id=None, page_size=25, offset=0, execution=None, no_cache=None):
        """research epmc_citations: Europe PMC citing list for one record (GET
        /{SRC}/{ID}/citations?format=json). THE ID-FORM LAW: bare digits → MED/{digits},
        PMC\\d+ → PMC/PMC\\d+; a WRONG form answers a SILENT hitCount=0 upstream (probed:
        /PMC/8371605 → 0 while /PMC/PMC8371605 → 36,206), so the PMC-vs-bare-digits mix is
        refused locally. THE DEAD-OFFSET LAW (census 2026-12-07): upstream ignores every
        row-start spelling here — offset/offSet/start all echo offSet:0 and answer page 1
        (raw ×3 spellings ×3 offsets); pageSize works, deep paging is gone from this
        endpoint; offset stays on the wire for the day it returns."""
        self._research_only("epmc_citations")
        r = research.epmc.citations_raw(id, page_size=page_size, offset=offset,
                                         cache=self._c._cache,
                                         no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        top = (result["rows"] or [None])[0]
        return self._flat_env(
            tool="epmc_citations",
            input={"id": f"{result['source']}/{result['ext_id']}",
                   "page_size": result["page_size"], "offset": result["offset"]},
            reason=(f"Europe PMC citations: {result['source']}/{result['ext_id']} cited "
                    f"{result['hitCount']:,} times, {result['count']} rows this page"
                    + (f", top citing {top['title'] or '—'} ({top['source']}, {top['pub_year'] or '—'})"
                       if top else " — zero citations is a legitimate answer")),
            result=result,
            evidence=[{"quote": f"{x['title'] or '—'} ({x['journal_abbreviation'] or '—'}, "
                                f"{x['pub_year'] or '—'}, cited {x['cited_by_count'] or 0})",
                       "url": x["url"]}
                      for x in result["rows"][:5]],
            provider_id="epmc", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    def ar5iv_fulltext_html(self, *, arxiv_id=None, execution=None, no_cache=None):
        """research ar5iv_fulltext_html: arXiv full text via the ar5iv LaTeXML conversion
        (GET /html/{arxiv_id} → HTML parsed HERE into a section map: title + abstract +
        h2 headings — the COMPLIANT arXiv reading gate, ar5iv robots-clean where arXiv
        itself is blanket-banned). THE SECTION MAP, not the body (283 KB live — the
        html_url hands the raw page to whoever needs it whole). Two id shapes: new-style
        YYMM.NNNNN[vN], old-style category/NNNNNNN[vN] (cs/0112017)."""
        self._research_only("ar5iv_fulltext_html")
        r = research.ar5iv.fulltext_html_raw(arxiv_id, cache=self._c._cache,
                                              no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        return self._flat_env(
            tool="ar5iv_fulltext_html",
            input={"arxiv_id": result["arxiv_id"]},
            reason=(f"ar5iv: {result['arxiv_id']} — '{result['title'] or '—'}', "
                    f"{result['n_sections']} sections (headings map below), "
                    f"{result['html_bytes']:,} bytes of HTML upstream"
                    + (f", abstract {len(result['abstract'])} chars" if result.get("abstract") else ", no abstract block")),
            result=result,
            evidence=[{"quote": s, "url": result["html_url"]}
                      for s in result["sections"][:8]],
            provider_id="ar5iv", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    def openalex_sources(self, *, search=None, per_page=25, execution=None, no_cache=None):
        """research openalex_sources: journal/venue candidate search (/sources?search=
        verbatim name; issn_l joins back to unpaywall's journal_issn_l and DOAJ's
        journal.issns; works_count/cited_by_count gauge venue weight; is_in_doaj marks the
        DOAJ-indexed OA journals — a doaj_articles companion)."""
        self._research_only("openalex_sources")
        r = research.openalex.sources_raw(search, per_page=per_page,
                                           cache=self._c._cache,
                                           no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        top = (result["rows"] or [None])[0]
        return self._flat_env(
            tool="openalex_sources",
            input={"search": search, "per_page": r["params"]["per-page"]},
            reason=(f"OpenAlex venues: '{search}' hit {result['total']:,}, {result['count']} rows this page"
                    + (f", top {top['display_name']} ({top['issn_l']}, {top['country_code']} "
                       f"{top['type']}, {top['works_count']:,} works"
                       + (", in DOAJ" if top.get("is_in_doaj") else "") + ")"
                       if top else ", zero hits")),
            result=result,
            evidence=[{"quote": f"{i['display_name']} ({i['issn_l'] or '—'}, {i['country_code'] or '—'} "
                                f"{i['type'] or '—'}, {i['works_count']:,} works, cited {i['cited_by_count']:,})",
                       "url": i["homepage_url"] or i["id"]}
                      for i in result["rows"][:5]],
            provider_id="openalex", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    def unpaywall_doi(self, *, doi=None, email=None, execution=None, no_cache=None):
        """research unpaywall_doi: open-access copy lookup by DOI (GET /{doi}?email=; THE
        EMAIL LAW — the email parameter is REQUIRED upstream (422 without), a documented
        placeholder ships by default, pass your own for volume use). best_oa carries the one
        link that resolves (url/url_for_pdf/license/version/evidence/host_type); journal_issn_l
        joins back to openalex_sources; unknown DOIs answer upstream_not_found (not indexed
        is a real answer)."""
        self._research_only("unpaywall_doi")
        r = research.unpaywall.doi_raw(doi, email=email, cache=self._c._cache,
                                        no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        best = result["best_oa"] or {}
        return self._flat_env(
            tool="unpaywall_doi",
            input={"doi": result["doi"], "email": r["params"]["email"]},
            reason=(f"Unpaywall: {result['doi']} — '{result['title'] or '—'}' "
                    f"({result['journal_name'] or '—'}) is "
                    + ("OPEN ACCESS" if result.get("is_oa") else "not open access")
                    + (f" ({result['oa_status']})" if result.get("oa_status") else "")
                    + (f", best copy {best.get('version') or '?'} @ {best.get('host_type') or '?'}"
                       f" license {best.get('license') or '—'}" if best else "")
                    + (f", {result['n_oa_locations']} copies total" if result.get("n_oa_locations") else "")),
            result=result,
            evidence=[{"quote": (f"{result['title'] or result['doi']} — OA status "
                                 f"{result['oa_status'] or '—'}"
                                 + (f", best {best.get('url')}" if best else "")),
                       "url": (best.get("url") or result["doi"] and f"https://doi.org/{result['doi']}") or None}],
            provider_id="unpaywall", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    def datacite_dois(self, *, query=None, page_size=25, page=1, execution=None, no_cache=None):
        """research datacite_dois: DataCite DOI metadata search (GET /dois?query=&page[size]=&
        page[number]= — the bracket pagination is upstream verbatim; datasets/software/
        preprints/images, the outputs Crossref does not mint; creators[].affiliation rides the
        rows). query required (a bare /dois walk spans the whole registry — bulk semantics);
        page_size 1-1000 upstream wall."""
        self._research_only("datacite_dois")
        r = research.datacite.dois_raw(query, page_size=page_size, page=page,
                                        cache=self._c._cache,
                                        no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        top = (result["rows"] or [None])[0]
        return self._flat_env(
            tool="datacite_dois",
            input={"query": query, "page_size": r["params"]["page[size]"], "page": r["params"]["page[number]"]},
            reason=(f"DataCite: '{query}' — {result['total']:,} DOIs hit, {result['count']} rows this page"
                    + (f", top {top['doi']} '{(top['title'] or '—')[:60]}' "
                       f"({top['resource_type'] or '—'}, {top['publication_year'] or '—'})"
                       if top else ", zero hits")
                    + (f" — continue with --page {result['next_page']}" if result.get("next_page") else "")),
            result=result,
            evidence=[{"quote": f"{x['doi']} = {(x['title'] or '—')[:80]} "
                                f"({x['resource_type'] or '—'}, {x['publisher'] or '—'}, "
                                f"{x['publication_year'] or '—'})",
                       "url": x["url"] or (f"https://doi.org/{x['doi']}" if x["doi"] else None)}
                      for x in result["rows"][:5]],
            provider_id="datacite", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    def doaj_articles(self, *, query=None, page_size=25, page=1, execution=None, no_cache=None):
        """research doaj_articles: DOAJ article search (GET /api/search/articles/{q}?pageSize=
        &page= — the query is a PATH segment, verbatim upstream shape). THE CLAMP LAW:
        pageSize=101 requested answers 200 with pageSize 50 — upstream clamps silently, so
        the local wall is 1-50; bibjson quirks served (identifiers typed doi/pissn/eissn,
        journal nested block, fulltext link pulled out of link[] type=fulltext)."""
        self._research_only("doaj_articles")
        r = research.doaj.articles_raw(query, page_size=page_size, page=page,
                                        cache=self._c._cache,
                                        no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        top = (result["rows"] or [None])[0]
        return self._flat_env(
            tool="doaj_articles",
            input={"query": query, "page_size": r["params"]["pageSize"], "page": r["params"]["page"]},
            reason=(f"DOAJ: '{query}' — {result['total']:,} articles hit, {result['count']} rows this page"
                    + (f", top {top['doi'] or '—'} '{(top['title'] or '—')[:60]}' "
                       f"({top['journal']['title'] or '—'}, {top['year'] or '—'})"
                       if top else ", zero hits")),
            result=result,
            evidence=[{"quote": f"{x['title'] or '—'} ({x['journal']['title'] or '—'}, "
                                f"{x['year'] or '—'}, {x['journal']['country'] or '—'})",
                       "url": x["fulltext_url"] or (f"https://doi.org/{x['doi']}" if x["doi"] else None)}
                      for x in result["rows"][:5]],
            provider_id="doaj", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    # —— 0.3.91 EconStor OAI pair (the economics working-paper full-text lane; booklet 752) ——

    def econstor_search(self, from_date=None, until_date=None, set=None, token=None,
                        *, execution=None, no_cache=None):
        """research econstor_search: EconStor OAI-PMH harvest walker (ListIdentifiers, 100
        ids/page; the ZBW economics repository — working papers the journal indexes never
        full-texted). OAI has NO keyword query: from/until (YYYY-MM-DD) window by datestamp,
        set restricts to a setSpec, token resumes; resumptionToken is EXCLUSIVE (dates/sets
        riding along are refused locally — the upstream badArgument). Each row carries the
        10419/<N> handle number, so econstor_pdf resolves the record + PDF next."""
        self._research_only("econstor_search")
        r = research.econstor.search_raw(from_date, until_date, set, token,
                                         cache=self._c._cache,
                                         no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        top = (result["rows"] or [None])[0]
        return self._flat_env(
            tool="econstor_search",
            input={"from_date": from_date, "until_date": until_date, "set": set,
                   "token": result["params"].get("resumptionToken")},
            reason=(f"EconStor OAI: {result['count']} identifiers this page"
                    + (f", whole list ≈ {result['complete_list_size']}"
                       if result.get("complete_list_size") else "")
                    + (f" [{result['params'].get('from') or '…'}→{result['params'].get('until') or '…'}]"
                       if not result["params"].get("resumptionToken") else " (resumed)")
                    + (f", top {top['number']} ({top['datestamp'][:10]}, {len(top['sets'])} sets)"
                       if top else "")
                    + ("; another page waits — pass token=resumption_token" if result["resumption_token"]
                       else "; last page")),
            result=result,
            evidence=[{"quote": f"10419/{x['number']} — {x['datestamp'][:10]} · "
                               f"{', '.join(s for s in x['sets'] if not s.startswith(('com_', 'col_'))) or '—'}",
                       "url": x["handle"]}
                      for x in result["rows"][:5]],
            provider_id="econstor", metas=[r["_meta"]],
            query={"source": "raw", "upstream": {k: v for k, v in result["params"].items()
                                                 if k != "resumptionToken"}},
        )

    def econstor_pdf(self, identifier=None, *, execution=None, no_cache=None):
        """research econstor_pdf: EconStor record + PDF pointer (OAI GetRecord + the handle
        page's citation_pdf_url, double-evidenced against the visible bitstream href). The
        record carries THREE identifier systems verbatim (gbv-ppn / hdl.handle.net / RePEc —
        the RePEc handle joins the economics citation graph) plus the full oai_dc card
        (title/creators/abstract/series/publisher). identifier = oai:econstor.eu:10419/<N> |
        10419/<N> | <N>."""
        self._research_only("econstor_pdf")
        r = research.econstor.pdf_raw(identifier, cache=self._c._cache,
                                      no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        rec = result["record"]
        repec = next((i for i in (rec.get("identifier") or []) if i.startswith("RePEc:")), None)
        return self._flat_env(
            tool="econstor_pdf",
            input={"identifier": identifier},
            reason=(f"EconStor 10419/{result['number']}: '{(rec.get('title') or '—')[:70]}'"
                    + (f", {rec.get('date') or '—'}" if rec.get("date") else "")
                    + (f" by {', '.join((rec.get('creator') or [])[:2])}" if rec.get("creator") else "")
                    + (f" [{next((s for s in (rec.get('type') or '').split(':') if s.strip()), '')}]"
                       if rec.get("type") else "")
                    + (f"; PDF {'resolved' if result['pdf_url'] else 'NOT resolved (no citation_pdf_url)'}")
                    + (f"; RePEc {repec}" if repec else "")),
            result=result,
            evidence=[{"quote": f"{result['pdf_title'] or rec.get('title') or '—'} — "
                               f"{(rec.get('description') or '—')[:160]}",
                       "url": result["pdf_url"] or result["handle"]}],
            provider_id="econstor", metas=[r["_meta"]],
            query={"source": "raw", "upstream": {"identifier": f"oai:econstor.eu:10419/{result['number']}"}},
        )

    def hf_papers_daily(self, *, q=None, execution=None, no_cache=None):
        """research hf_papers_daily: Hugging Face daily papers (GET /api/papers?q= — the
        social-signal corpus: upvotes = what the AI community is actually reading, a facet
        no scholarly index carries; ai_summary is HF's own gloss, carried verbatim). THE
        TWO-DAY WINDOW LAW: the response is the fixed current window (~50 rows), NO
        pagination, NO history walk — a count IS the whole answer. THE DEAD-Q LAW (census
        2026-12-07): upstream ignores q — 'attention' and a nonsense seed both answer the
        identical day list; the window is the answer, filter client-side."""
        self._research_only("hf_papers_daily")
        r = research.hf.papers_raw(q, cache=self._c._cache,
                                    no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        top = (result["rows"] or [None])[0]
        return self._flat_env(
            tool="hf_papers_daily",
            input={"q": q},
            reason=(f"HF daily papers: {result['count']} rows in the current window"
                    + (f", q='{q}' sent upstream but ignored (DEAD-Q LAW)" if q else ", unfiltered")
                    + (" (the window is fixed — no history walk upstream)" if not q else "")
                    + (f", top {top['arxiv_id']} '{(top['title'] or '—')[:60]}' ({top['upvotes']} upvotes)"
                       if top else ", zero rows")),
            result=result,
            evidence=[{"quote": f"{x['title'] or '—'} ({x['upvotes']} upvotes, "
                                f"{', '.join(x['authors'][:2]) or '—'})"
                                + (f" — {(x['ai_summary'] or '')[:140]}" if x.get("ai_summary") else ""),
                       "url": x["url"]}
                      for x in result["rows"][:5]],
            provider_id="hf", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    # —— 0.3.95 E32: practitioner Q&A evidence (book-761 class ②; local execution only —
    #    the 300/day/IP anonymous pool is shared and CC BY-SA redistribution is heavy) ——

    def stackexchange_search_advanced(self, *, q, site, order="desc", sort="relevance",
                                      tagged=None, pagesize=None, page=None,
                                      execution=None, no_cache=None):
        """research stackexchange_search_advanced: Stack Exchange question search
        (/2.3/search/advanced — the advanced endpoint precisely because sort=relevance exists
        only there; the plain /search has no relevance ordering). q is the free-text term
        (upstream advanced operators [tag] / "exact phrase" apply); site = the SE site slug
        (stackoverflow, workplace, serverfault…); tagged = the AND-joined semicolon list;
        paging = page/pagesize (upstream default pagesize=30, bound 100). THE QUOTA LAW: the
        anonymous pool is 300/day/IP and SHARED — quota_remaining rides the envelope, the
        engine caches 24h and never fans out. Every row carries content_license verbatim
        (CC BY-SA 3.0 on stackoverflow, 4.0 on workplace — per-site; redistribution inherits
        that licence and its obligations). owner is a pseudonymous account payload — the face
        queries QUESTIONS, not persons."""
        self._research_only("stackexchange_search_advanced")
        r = research.stackexchange.search_advanced_raw(
            q, site=site, order=order, sort=sort, tagged=tagged, pagesize=pagesize, page=page,
            cache=self._c._cache,
            no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        rows = result["rows"]
        top = (rows or [None])[0]
        return self._flat_env(
            tool="stackexchange_search_advanced",
            input={"q": result["params"]["q"], "site": result["params"]["site"],
                   "sort": result["params"]["sort"], "order": result["params"]["order"],
                   "tagged": result["params"].get("tagged"), "page": result["page"],
                   "pagesize": result["pagesize"]},
            reason=(f"Stack Exchange {result['params']['site']}: {result['count']} question(s)"
                    + (f", top '{top.get('title') or '—'}' (score {top.get('score')}, "
                       f"{top.get('answer_count')} answers)" if top else ", zero rows")
                    + (" — more pages available" if result.get("has_more") else "")
                    + f" — quota {result.get('quota_remaining')}/{result.get('quota_max')} left "
                      "on the shared 300/day/IP pool"),
            result=result,
            evidence=[{"quote": f"{x.get('title') or '—'} · {x.get('score')} pts · "
                                f"{x.get('answer_count')} answers"
                                + (f" · {x.get('content_license')}" if x.get("content_license") else ""),
                       "url": x.get("link") or "https://api.stackexchange.com/"}
                      for x in rows[:5]],
            provider_id="stackexchange", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    # —— 0.3.97 E34: the entity/compound/protein trio (robots-clean doors only; the
    #    eutils + PUG-REST lanes stay OUT on the robots band) ———

    def ebi_proteins(self, *, accession=None, gene=None, taxid=None, limit=10, offset=0,
                     execution=None, no_cache=None):
        """research ebi_proteins: UniProtKB protein entries (EBI Proteins API; two lanes
        XOR — --accession is the point lookup (Swiss-Prot grade: P38398 = 313 features,
        342 dbReferences), --gene the ACCESSION-ORDERED search (THE TWO-LANE LAW: the
        canonical Swiss-Prot entry is NOT guaranteed on page one — TrEMBL fragments sort
        first; info.type on every row is the quality signal, --taxid narrows to one
        organism). Rows carry identity + names/genes + keywords + feature/db-reference
        type counts — the sequence body never rides (facts, not payload). Data CC BY 4.0
        (UniProt), EBI layer expects attribution; official rate 200 req/s/user, pinned
        0.5/2 polite."""
        self._research_only("ebi_proteins")
        r = research.ebi.proteins_raw(accession=accession, gene=gene, taxid=taxid,
                                      limit=limit, offset=offset,
                                      cache=self._c._cache,
                                      no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        top = (result["rows"] or [None])[0]
        if result["lane"] == "accession":
            reason = (f"EBI Proteins: accession {r['params']['accession']} — "
                      + (f"{top['entry_id']} ({top['organism']}, {top['sequence_length']} aa, "
                         f"{top['features_total']} features, {top['entry_type']})"
                         if top else "no entry object upstream"))
            input_ = {"accession": r["params"]["accession"]}
        else:
            reason = (f"EBI Proteins: gene '{r['params']['gene']}'"
                      + (f" @taxid {r['params'].get('taxid')}" if r["params"].get("taxid") else "")
                      + f" — {result['count']} rows this page"
                      + (" (full page, likely more — continue with --offset)" if result.get("has_more") else "")
                      + (f", top {top['accession']} {top['entry_id']} ({top['entry_type']}, "
                         f"{top['organism']})" if top else " (zero hits)"))
            input_ = {"gene": r["params"]["gene"], "taxid": r["params"].get("taxid"),
                      "limit": r["limit"], "offset": r["offset"]}
        return self._flat_env(
            tool="ebi_proteins", input=input_, reason=reason, result=result,
            evidence=[{"quote": f"{x['accession']} = {x['protein_name'] or x['entry_id'] or '—'}"
                                f" ({x['organism'] or '—'}, {x['sequence_length']} aa, "
                                f"{x['entry_type'] or '—'})",
                       "url": x["url"]}
                      for x in result["rows"][:5]],
            provider_id="ebi", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    def pubchem_compound(self, *, cid, heading=None, limit=50, execution=None, no_cache=None):
        """research pubchem_compound: PubChem compound record slice (PUG-View; THE
        ROBOTS DOOR LAW — /rest/pug/ is Disallowed and the robots comment carves
        /rest/pug_view/ back in, so this face rides pug_view and PUG-REST stays out;
        THE CID-ONLY LAW upstream's own docs confirm — names do not address this
        endpoint, resolve name→CID via wikidata_entity --prop P661 first). cid: a
        PubChem CID (2244 = aspirin); heading: the TOC heading to slice (default
        "Computed Properties" — MW/XLogP3/H-bond/TPSA…; formula/SMILES live under
        "Names and Identifiers", e.g. --heading "Molecular Formula"; unknown heading
        on a known CID 404s clean). Every value row carries its source attribution
        (the "Computed by PubChem <release>" stamps ride the reference field)."""
        self._research_only("pubchem_compound")
        r = research.pubchem.compound_raw(cid, heading=heading, limit=limit,
                                          cache=self._c._cache,
                                          no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        top = (result["values"] or [None])[0]
        return self._flat_env(
            tool="pubchem_compound",
            input={"cid": result["cid"], "heading": result["heading"], "limit": limit},
            reason=(f"PubChem {result['record_title'] or result['cid']} (CID {result['cid']}): "
                    f"{result['count']} value rows for heading '{result['heading']}'"
                    + (" (more — raise --limit)" if result.get("values_truncated") else "")
                    + (f", e.g. {top['toc_heading']} = "
                       f"{(top['strings'] or top['numbers'] or ['—'])[0]}"
                       f"{(' ' + top['unit']) if top.get('unit') else ''}" if top else ", empty slice")),
            result=result,
            evidence=[{"quote": f"{v['toc_heading']}: "
                                f"{', '.join(map(str, v['strings'] or v['numbers'] or ['—']))}"
                                f"{(' ' + v['unit']) if v.get('unit') else ''}"
                                f" — {v.get('source') or '—'}",
                       "url": r["url"]}
                      for v in result["values"][:5]],
            provider_id="pubchem", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    def wikidata_entity(self, *, qid, lang="en", prop=None, execution=None, no_cache=None):
        """research wikidata_entity: Wikidata entity card (Special:EntityData — THE
        ENTITYDATA LAW: the only robots-clean door on the host; the REST /w/ route is
        blanket-disallowed, the EntityData lane explicitly Allowed back in). qid: a
        Q<digits> id (Q42); lang: the projection language — THE MISSING-ENGLISH-LABEL
        LAW: an entity can carry 75 labels and not one "en" (Q42 proves it), so the
        label falls back labels[lang] → regional variants → the {lang}wiki sitelink
        title and label_source records which lane answered; prop: drill ONE property
        to full rows (rank/qualifiers/reference counts) instead of the compact
        {prop: [values]} map. Claims are the CC0 identifier bridge — P661 resolves
        name→PubChem CID for pubchem_compound."""
        self._research_only("wikidata_entity")
        r = research.wikidata.entity_raw(qid, lang=lang, prop=prop,
                                         cache=self._c._cache,
                                         no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        return self._flat_env(
            tool="wikidata_entity",
            input={"qid": r["params"]["qid"], "lang": r["lang"],
                   "prop": r["params"].get("prop")},
            reason=(f"Wikidata {result['qid']}: '{result.get('label') or '—'}'"
                    f" (label via {result.get('label_source') or 'none'}) — "
                    f"{result['properties_total']} properties / {result['claims_total']} claims, "
                    f"{result['sitelinks_count']} sitelinks"
                    + (f", description '{(result.get('description') or '—')[:80]}'"
                       if result.get("description") else "")
                    + (f", prop {result['prop']}: {result['claims_shown']} claim row(s)"
                       if result.get("prop") else "")),
            result=result,
            evidence=[{"quote": f"{result['qid']} = {result.get('label') or '—'} — "
                                f"{(result.get('description') or '—')[:120]}",
                       "url": f"https://www.wikidata.org/wiki/{result['qid']}"}]
            + ([{"quote": f"{result['prop']} = {row.get('value')} (rank {row.get('rank')}, "
                          f"{row.get('references')} reference(s))",
                 "url": f"https://www.wikidata.org/wiki/{result['qid']}#{result['prop']}"}
                for row in result.get("prop_rows", [])[:4]]),
            provider_id="wikidata", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    # ---------- 0.2.2 flat panel commands (security: OSV / CISA KEV) ----------

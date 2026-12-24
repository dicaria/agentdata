"""economy faces — flat face-method mixin (the eighth domain, stood up in 0.3.23).

Mixed into the root _Domain (MRO assembly, see client.py); discipline: no __init__, depends only
on root internals (_flat_env/_c/_request…), method names globally unique across domains (a
collision would shadow another domain's face).

The economy domain is the country-level denominator layer: macro indicators, reference rates,
official statistics and the trade mirror — the numbers the other five domains normalise against
(TAM denominators, amount conversion, income-band buyer screens). The subject is the country
(ISO code), never the company: these faces emit no company fact and occupy no rec_type.
"""
from ..errors import SdkError


from .. import economy  # call via the domain-module path (historical shape, kept to minimize churn)

class EconomyFaces:
    def _economy_only(self, tool: str):
        if self.name != "economy":
            raise SdkError("usage_error", detail=f"{tool} is an economy-domain capability (unavailable on the {self.name} domain)")

    # —— 0.3.112 E46: Job Bank monthly bulk (the labour-market face; the no-employer-column law) ——

    def ca_jobbank_postings_bulk(self, month=None, *, language="en", limit=20, offset=0,
                                 execution=None, no_cache=None):
        """economy ca_jobbank_postings_bulk: one month of Canada's national Job Bank as the
        open-data bulk file (65 columns, verbatim) — the labour-market face: occupation x region
        x wage for everything advertised nationally. THE NO-EMPLOYER-COLUMN LAW: the file
        anonymizes the employer (a snapshot id stands in), so this face cannot search by company;
        the whole 62 MB file is fetched once and cached for 24 h under its month/language key."""
        self._economy_only("ca_jobbank_postings_bulk")
        r = economy.ca_jobbank.postings_raw(
            month, language=language, limit=limit, offset=offset, cache=self._c._cache,
            no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        res = {k: x for k, x in r.items() if k != "_meta"}
        rows = res["rows"]
        scope = f" ({res['month']}" if res.get("month") else " (newest month"
        reason = (f"Job Bank monthly archive{scope}, {res['language']}): {res['rows_total']:,} postings advertised nationally — "
                  f"offset {res['offset']} returned {len(rows)}; the file anonymizes the employer (a snapshot id stands in), "
                  f"so this is the labour-market face (occupation x region x wage), not a company face"
                  + (f" — e.g. {rows[0].get('job_title') or '—'} in {rows[0].get('province') or '—'}"
                     f" ({rows[0].get('noc21_name') or '—'})" if rows else ""))
        ev = [{"quote": f"{x.get('job_title') or '—'} — {x.get('province') or '—'} · {x.get('noc21_name') or '—'}"
                        + (f" · {x.get('salary_minimum')}–{x.get('salary_maximum')} {x.get('salary_per') or ''}"
                           if x.get("salary_minimum") else ""), "url": "https://open.canada.ca/data/dataset/ea639e28-c0fc-48bf-b5dd-b8899bd43072"}
              for x in rows[:3]]
        return self._flat_env(tool="ca_jobbank_postings_bulk",
                              input={"month": month, "language": language, "limit": limit, "offset": offset},
                              reason=reason, result=res, evidence=ev, provider_id="ca_jobbank",
                              metas=[r["_meta"]], query={"source": "raw", "upstream": r["params"]})

    # —— 0.3.114 E48: PxWebApi v2 pair — Statbank Norway (no_ssb_*) and the SCB Statistical
    # Database (se_scb_*); the mechanics and the laws live in economy/_pxwebapi.py ——

    def _px_nc(self, no_cache):
        return self._c.no_cache if no_cache is None else bool(no_cache)

    @staticmethod
    def _px_show(v, width=44):
        """a value for a sentence: a number bare, a string quoted"""
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            return str(v)
        return repr(str(v)[:width])

    def _px_tables(self, tool, mod, office, *, query, past_days, include_discontinued, page_number,
                   page_size, lang, no_cache):
        r = mod.tables_raw(query=query, past_days=past_days, include_discontinued=include_discontinued,
                           page_number=page_number, page_size=page_size, lang=lang,
                           cache=self._c._cache, no_cache=self._px_nc(no_cache))
        res = {k: x for k, x in r.items() if k != "_meta"}
        rows, pg = res["rows"], res["page"]
        base = mod.provider["baseUrl"].rstrip("/")
        scope = (f"the search '{query}'" if query else "the whole catalogue")
        if past_days:
            scope += f", updated within the last {past_days} days"
        if include_discontinued:
            scope += ", discontinued tables included"
        top = rows[0] if rows else None
        disc = sum(1 for x in rows if x.get("discontinued"))
        reason = (f"{office} table catalogue, language {lang} — {scope}: {pg['total_elements']} tables "
                  f"match, page {pg['page_number']} of {pg['total_pages']} returned {len(rows)}"
                  + (f"; e.g. {top['id']} — {str(top['label'])[:110]} ({top['first_period']}–"
                     f"{top['last_period']}, {str(top['time_unit']).lower()})" if top
                     else " — nothing on this page (the catalogue is listed per language: the English "
                          "list is a subset, so --lang may find more)")
                  + (f"; {disc} of them discontinued" if disc else ""))
        ev = [{"quote": f"{x['id']} = {str(x['label'])[:120]} ({x['first_period']}–{x['last_period']})",
               "url": f"{base}/tables/{x['id']}/metadata?lang={lang}"}
              for x in rows[:5]]
        return self._flat_env(tool=tool,
                              input={"query": query, "past_days": past_days,
                                     "include_discontinued": bool(include_discontinued),
                                     "page_number": page_number, "page_size": page_size, "lang": lang},
                              reason=reason, result=res, evidence=ev, provider_id=mod.provider["id"],
                              metas=[r["_meta"]], query={"source": "raw", "upstream": r["params"]})

    def _px_metadata(self, tool, mod, office, *, id, find, values_limit, lang, no_cache):
        r = mod.tables_metadata_raw(id, find=find, values_limit=values_limit, lang=lang,
                                    cache=self._c._cache, no_cache=self._px_nc(no_cache))
        res = {k: x for k, x in r.items() if k != "_meta"}
        dims = res["dimensions"]
        base = mod.provider["baseUrl"].rstrip("/")
        must = [d["code"] for d in dims if d["elimination"] is False]
        free = [d["code"] for d in dims if d["elimination"] is not False]
        lists = [(d["code"], c["id"]) for d in dims for c in d.get("codelists") or []]
        reason = (f"{office} table {res['id']} — {str(res['label'])[:120]}: {len(dims)} variables, "
                  f"{res['cell_count']:,} cells in the whole table, updated {str(res['updated'])[:10]}"
                  + (f"; codes matching '{find}': " + ", ".join(f"{d['code']} {d['matches']}" for d in dims)
                     if find else "")
                  + f"; must be selected: {', '.join(must)}"
                  + (f"; may be left out (aggregated away upstream): {', '.join(free)}" if free else "")
                  + "; codes: " + ", ".join(f"{d['code']} {d['value_count']}" for d in dims[:8])
                  + (f"; codelists offer other groupings: " + ", ".join(f"{v}={c}" for v, c in lists[:6])
                     + (" …" if len(lists) > 6 else "") if lists else ""))
        ev = [{"quote": f"{d['code']} ({str(d['label'])}, {d['value_count']} codes): "
                        + "; ".join(f"{v['code']} = {str(v['label'])[:40]}" for v in d["values"][:3]),
               "url": f"{base}/tables/{res['id']}/metadata?lang={lang}"} for d in dims[:5]]
        return self._flat_env(tool=tool,
                              input={"id": res["id"], "find": find, "values_limit": values_limit, "lang": lang},
                              reason=reason, result=res, evidence=ev, provider_id=mod.provider["id"],
                              metas=[r["_meta"]], query={"source": "raw", "upstream": r["params"]})

    def _px_data(self, tool, mod, office, *, id, value_codes, codelists, heading, stub, codes, limit,
                 offset, lang, no_cache):
        r = mod.tables_data_raw(id, value_codes=value_codes, codelists=codelists, heading=heading,
                                stub=stub, codes=codes, limit=limit, offset=offset, lang=lang,
                                cache=self._c._cache, no_cache=self._px_nc(no_cache))
        res = {k: x for k, x in r.items() if k != "_meta"}
        rows, shp = res["rows"], res["shape"]
        base = mod.provider["baseUrl"].rstrip("/")
        shape = " x ".join(f"{v}[{shp['size'][i]}]" for i, v in enumerate(shp["id"]))
        top = rows[0] if rows else None
        eg = ("; e.g. " + ", ".join(f"{k}={self._px_show(v)}" for k, v in top.items() if k != "status")
              + (f" (status {top['status']})" if top.get("status") else "")) if top else ""
        reason = (f"{office} table {res['id']} — {str(res['label'])[:110]}: an extract of "
                  f"{res['count']:,} observations ({shape}), offset {res['offset']} returned "
                  f"{res['rows_returned']}{eg}"
                  + (f"; withheld or not-applicable figures carry their marker instead of a number: "
                     + ", ".join(f"{v['value']} x {v['count']}" for v in [dict(value=k, count=n)
                                                                         for k, n in res["status_markers"].items()])
                     if res.get("status_markers") else "")
                  + ("" if res["rows_returned"] < res["count"] - res["offset"] else "")
                  + (f"; {res['count'] - res['offset'] - res['rows_returned']:,} more rows in this extract "
                     f"(walk --offset)" if res["offset"] + res["rows_returned"] < res["count"] else ""))
        ev = [{"quote": " · ".join(f"{k}={v}" for k, v in x.items() if k != "status")
                     + (f" · {x['status']}" if x.get("status") else ""),
               "url": f"{base}/tables/{res['id']}/metadata?lang={lang}"} for x in rows[:3]]
        return self._flat_env(tool=tool,
                              input={"id": res["id"], "value_codes": value_codes, "codelists": codelists,
                                     "heading": heading, "stub": stub, "codes": bool(codes),
                                     "limit": limit, "offset": offset, "lang": lang},
                              reason=reason, result=res, evidence=ev, provider_id=mod.provider["id"],
                              metas=[r["_meta"]], query={"source": "raw", "upstream": r["params"]})

    def _px_code_lists(self, tool, mod, office, *, id, lang, no_cache):
        r = mod.code_lists_raw(id, lang=lang, cache=self._c._cache, no_cache=self._px_nc(no_cache))
        res = {k: x for k, x in r.items() if k != "_meta"}
        base = mod.provider["baseUrl"].rstrip("/")
        vals = res["values"]
        reason = (f"{office} codelist {res['id']} — {res['label']} ({res['type']}, {res['count']} values)"
                  + (f"; e.g. {vals[0]['code']} = {vals[0]['label']}"
                     + (f" gathers {len(vals[0]['value_map'])} codes" if len(vals[0].get("value_map") or []) > 1 else "")
                     if vals else "")
                  + (f"; national-letter ids are percent-encoded on the path" if any(ord(ch) > 127 for ch in str(res["id"])) else ""))
        ev = [{"quote": f"{v['code']} = {v['label']}" + (f" ({len(v['value_map'])} codes)" if len(v.get("value_map") or []) > 1 else ""),
               "url": f"{base}/codeLists/{res['id']}?lang={lang}"} for v in vals[:5]]
        return self._flat_env(tool=tool, input={"id": res["id"], "lang": lang}, reason=reason, result=res,
                              evidence=ev, provider_id=mod.provider["id"], metas=[r["_meta"]],
                              query={"source": "raw", "upstream": r["params"]})

    def no_ssb_code_lists(self, *, id=None, lang="en", execution=None, no_cache=None):
        """economy no_ssb_code_lists: one codelist of Statbank Norway (PxWebApi v2
        /codeLists/{id}) — an aggregation (counties over municipalities, five-year age groups)
        or a value set; use its id with --codelist VAR=LIST_ID on no_ssb_tables_data."""
        self._economy_only("no_ssb_code_lists")
        return self._px_code_lists("no_ssb_code_lists", economy.no_ssb, "SSB (Statistics Norway)",
                                   id=id, lang=lang, no_cache=no_cache)

    def no_ssb_tables(self, *, query=None, past_days=None, include_discontinued=False, page_number=1,
                      page_size=20, lang="en", execution=None, no_cache=None):
        """economy no_ssb_tables: the Statbank Norway catalogue (PxWebApi v2 /tables) — the
        upstream's own search, a recency window and paging. THE ENGLISH-SUBSET LAW: the catalogue
        is listed per language, so a search that finds nothing in English may hit in Norwegian."""
        self._economy_only("no_ssb_tables")
        return self._px_tables("no_ssb_tables", economy.no_ssb, "SSB (Statistics Norway)", query=query,
                               past_days=past_days, include_discontinued=include_discontinued,
                               page_number=page_number, page_size=page_size, lang=lang, no_cache=no_cache)

    def no_ssb_tables_data(self, *, id=None, value_codes=None, codelists=None, heading=None, stub=None,
                           codes=False, limit=500, offset=0, lang="en", execution=None, no_cache=None):
        """economy no_ssb_tables_data: one extract of a Statbank Norway table (PxWebApi v2
        /tables/{id}/data), as labelled rows — every dimension a column, the figure as the
        upstream sends it, a marker where a figure is withheld. THE MANDATORY-VARIABLE LAW, THE
        EXPRESSION LAW and THE CELL-CEILING LAW are stated in economy/_pxwebapi.py."""
        self._economy_only("no_ssb_tables_data")
        return self._px_data("no_ssb_tables_data", economy.no_ssb, "SSB (Statistics Norway)", id=id,
                             value_codes=value_codes, codelists=codelists, heading=heading, stub=stub,
                             codes=codes, limit=limit, offset=offset, lang=lang, no_cache=no_cache)

    def no_ssb_tables_metadata(self, *, id=None, find=None, values_limit=100, lang="en", execution=None,
                               no_cache=None):
        """economy no_ssb_tables_metadata: one Statbank Norway table's variables and value codes
        (PxWebApi v2 /tables/{id}/metadata) — which variables must be selected, which may be left
        out, and the codelists that offer other groupings. --find locates codes by text."""
        self._economy_only("no_ssb_tables_metadata")
        return self._px_metadata("no_ssb_tables_metadata", economy.no_ssb, "SSB (Statistics Norway)",
                                 id=id, find=find, values_limit=values_limit, lang=lang, no_cache=no_cache)

    def se_scb_code_lists(self, *, id=None, lang="en", execution=None, no_cache=None):
        """economy se_scb_code_lists: one codelist of the SCB Statistical Database (PxWebApi v2
        /codeLists/{id}) — an aggregation or a value set; use its id with --codelist
        VAR=LIST_ID on se_scb_tables_data."""
        self._economy_only("se_scb_code_lists")
        return self._px_code_lists("se_scb_code_lists", economy.se_scb, "SCB (Statistics Sweden)",
                                   id=id, lang=lang, no_cache=no_cache)

    def se_scb_tables(self, *, query=None, past_days=None, include_discontinued=False, page_number=1,
                      page_size=20, lang="en", execution=None, no_cache=None):
        """economy se_scb_tables: the SCB Statistical Database catalogue (PxWebApi v2 /tables) —
        the upstream's own search, a recency window and paging. THE ENGLISH-SUBSET LAW: 2,846
        tables were listed in English against 4,320 in Swedish on 2026-12-17 — a search that finds
        nothing in English may hit in Swedish."""
        self._economy_only("se_scb_tables")
        return self._px_tables("se_scb_tables", economy.se_scb, "SCB (Statistics Sweden)", query=query,
                               past_days=past_days, include_discontinued=include_discontinued,
                               page_number=page_number, page_size=page_size, lang=lang, no_cache=no_cache)

    def se_scb_tables_data(self, *, id=None, value_codes=None, codelists=None, heading=None, stub=None,
                           codes=False, limit=500, offset=0, lang="en", execution=None, no_cache=None):
        """economy se_scb_tables_data: one extract of an SCB table (PxWebApi v2 /tables/{id}/data),
        as labelled rows — every dimension a column, the figure as the upstream sends it. THE
        MANDATORY-VARIABLE LAW, THE EXPRESSION LAW and THE CELL-CEILING LAW are stated in
        economy/_pxwebapi.py."""
        self._economy_only("se_scb_tables_data")
        return self._px_data("se_scb_tables_data", economy.se_scb, "SCB (Statistics Sweden)", id=id,
                             value_codes=value_codes, codelists=codelists, heading=heading, stub=stub,
                             codes=codes, limit=limit, offset=offset, lang=lang, no_cache=no_cache)

    def se_scb_tables_metadata(self, *, id=None, find=None, values_limit=100, lang="en", execution=None,
                               no_cache=None):
        """economy se_scb_tables_metadata: one SCB table's variables and value codes (PxWebApi v2
        /tables/{id}/metadata) — which variables must be selected, which may be left out, and the
        codelists that offer other groupings. --find locates codes by text."""
        self._economy_only("se_scb_tables_metadata")
        return self._px_metadata("se_scb_tables_metadata", economy.se_scb, "SCB (Statistics Sweden)",
                                 id=id, find=find, values_limit=values_limit, lang=lang, no_cache=no_cache)

    # ---------- World Bank WDI (global, keyless) ----------

    # —— 0.3.115 E49: the Danish and Irish statistical offices — Danmarks Statistik's StatBank
    # API v1 (dk_dst_*) and the CSO PxStat JSON-RPC + PxAPIv1 lane (ie_cso_*); each provider is
    # self-contained (the laws live in the two modules) ——

    def dk_dst_subjects(self, *, lang="en", subject=None, recursive=False, include_tables=False,
                        omit_inactive=False, execution=None, no_cache=None):
        """economy dk_dst_subjects: the Danmarks Statistik subject tree (StatBank API v1 POST
        /subjects) — top level, a subtree (--subject, repeatable), or the whole wood
        (--recursive). Without --subject the answer is the ten top subjects with their children
        NOT expanded (the upstream's own shape)."""
        self._economy_only("dk_dst_subjects")
        r = economy.dk_dst.subjects_raw(
            lang=lang, subject=subject, recursive=recursive, include_tables=include_tables,
            omit_inactive=omit_inactive, cache=self._c._cache,
            no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        res = {k: x for k, x in r.items() if k != "_meta"}
        rows = res["rows"]
        scope = (f"the whole tree, recursive" if res["recursive"] else
                 f"subject {', '.join(res['subject_ids'])}" if res["subject_ids"] else
                 f"the {res['top_count']} top subjects (children not expanded)")
        reason = (f"Danmarks Statistik subject tree, language {res['lang']} — {scope}: "
                  f"{len(rows)} subject nodes"
                  + (f", tables embedded on request" if res["include_tables"] else "")
                  + ("; e.g. " + ", ".join(f"{x['id']} {str(x['description'])[:40]}"
                     for x in rows[:4]) if rows else ""))
        ev = [{"quote": f"{x['id']} {x['description']}",
               "url": "https://api.statbank.dk/v1/subjects"} for x in rows[:3]]
        return self._flat_env(tool="dk_dst_subjects",
                              input={"lang": res["lang"], "subject": res["subject_ids"],
                                     "recursive": res["recursive"], "include_tables": res["include_tables"],
                                     "omit_inactive": res["omit_inactive"]},
                              reason=reason, result=res, evidence=ev, provider_id="dk_dst",
                              metas=[r["_meta"]], query={"source": "raw", "upstream": r["params"]})

    def dk_dst_tables(self, *, lang="en", subject=None, past_days=None, include_inactive=False,
                      execution=None, no_cache=None):
        """economy dk_dst_tables: the Danmarks Statistik table catalogue (StatBank API v1 POST
        /tables) — a --subject filter, a --past-days recency window, --include-inactive. The
        catalogue's period bounds are spelled per --lang (en 2008Q1, da 2008K1); the data face
        takes the metadata codes, never these display forms."""
        self._economy_only("dk_dst_tables")
        r = economy.dk_dst.tables_raw(
            lang=lang, subject=subject, past_days=past_days, include_inactive=include_inactive,
            cache=self._c._cache, no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        res = {k: x for k, x in r.items() if k != "_meta"}
        rows = res["rows"]
        scope = (f"subject {', '.join(res['subject_ids'])}" if res["subject_ids"] else "the whole catalogue")
        if res["past_days"]:
            scope += f", updated within the last {res['past_days']} days"
        if res["include_inactive"]:
            scope += ", inactive tables included"
        top = rows[0] if rows else None
        reason = (f"Danmarks Statistik table catalogue, language {res['lang']} — {scope}: "
                  f"{res['count']} tables"
                  + (f"; e.g. {top['id']} — {str(top['text'])[:110]} ({top['first_period']}–"
                     f"{top['last_period']}, {str(top['unit'])})" if top else "")
                  + "; a table id rides the tableinfo / data faces — there is no per-table GET "
                    "(the {id} segment on /tables is ignored and the whole list comes back)")
        ev = [{"quote": f"{x['id']} = {str(x['text'])[:120]} ({x['first_period']}–{x['last_period']}, "
                        f"{x['unit']})", "url": "https://api.statbank.dk/v1/tables"} for x in rows[:5]]
        return self._flat_env(tool="dk_dst_tables",
                              input={"lang": res["lang"], "subject": res["subject_ids"],
                                     "past_days": res["past_days"],
                                     "include_inactive": res["include_inactive"]},
                              reason=reason, result=res, evidence=ev, provider_id="dk_dst",
                              metas=[r["_meta"]], query={"source": "raw", "upstream": r["params"]})

    def dk_dst_tableinfo(self, table=None, *, lang="en", values_limit=100, execution=None,
                         no_cache=None):
        """economy dk_dst_tableinfo: one Danmarks Statistik table's variables, elimination flags
        and value codes (StatBank API v1 POST /tableinfo; GET--with-params answers 400 — the
        tableinfo endpoint is POST-only). Which variables may be left out (aggregated away
        upstream), which must be selected (time), and the suppressedDataValue literal a withheld
        figure arrives as. --table is positional."""
        self._economy_only("dk_dst_tableinfo")
        r = economy.dk_dst.tableinfo_raw(
            table, lang=lang, values_limit=values_limit, cache=self._c._cache,
            no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        res = {k: x for k, x in r.items() if k != "_meta"}
        tab = res["table"]
        dims = tab["dimensions"]
        must = [d["code"] for d in dims if d["elimination"] is False]
        free = [d["code"] for d in dims if d["elimination"] is not False]
        reason = (f"Danmarks Statistik table {tab['id']} — {str(tab['text'])[:120]}: "
                  f"{len(dims)} variables, updated {str(tab['updated'])[:10]}"
                  + f"; must be selected: {', '.join(must)}"
                  + (f"; may be left out (aggregated away upstream): {', '.join(free)}" if free else "")
                  + (f"; a withheld figure arrives as the literal {tab['suppressed_value']!r} "
                     f"(THE SUPPRESSED-AS-LITERAL LAW — indistinguishable from a true "
                     f"{tab['suppressed_value']!r} at the data face)" if tab.get("suppressed_value") else "")
                  + "; codes: " + ", ".join(f"{d['code']} {d['value_count']}" for d in dims))
        ev = [{"quote": f"{d['code']} ({str(d['text'])}, {d['value_count']} codes): "
                        + "; ".join(f"{v['code']} = {str(v['label'])[:40]}" for v in d["values"][:3]),
               "url": "https://api.statbank.dk/v1/tableinfo"} for d in dims[:5]]
        return self._flat_env(tool="dk_dst_tableinfo",
                              input={"table": tab["id"], "lang": res["lang"],
                                     "values_limit": res["values_limit"]},
                              reason=reason, result=res, evidence=ev, provider_id="dk_dst",
                              metas=[r["_meta"]], query={"source": "raw", "upstream": r["params"]})

    def dk_dst_data(self, table=None, *, value_codes=None, format="jsonstat", lang="en",
                    limit=500, offset=0, execution=None, no_cache=None):
        """economy dk_dst_data: one Danmarks Statistik extract as labelled rows (StatBank API v1
        POST /data; the flat values form — THE FLAT-VALUES LAW: the PxWebApi nested selection is
        silently ignored here). --value-codes VAR=v1,v2 repeatable; expressions *, (1), (-n+3),
        '>=A<=B', '*K1', sum(a;b) ride verbatim. THE CELL-CEILING LAW: 1,000,000 cells for
        non-streaming formats — format=bulk is the streaming escape. --format jsonstat|csv|bulk
        (plain 'json' is NOT a StatBank format); --limit/--offset are a LOCAL slice; count is
        the whole."""
        self._economy_only("dk_dst_data")
        r = economy.dk_dst.data_raw(
            table, value_codes=value_codes, fmt=format, lang=lang, limit=limit, offset=offset,
            cache=self._c._cache, no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        res = {k: x for k, x in r.items() if k != "_meta"}
        rows = res["rows"]
        top = rows[0] if rows else None
        reason = (f"Danmarks Statistik extract from {res['table']} "
                  + (f"— {str(res['label'])[:100]}: " if res.get("label") else ": ")
                  + f"{res['count']:,} observations over {len(res['columns'])} columns "
                    f"({', '.join(res['columns'][:6])}"
                  + ("…)" if len(res['columns']) > 6 else ")")
                  + f", offset {res['offset']} returned {res['rows_returned']}"
                  + ("; e.g. " + ", ".join(f"{k}={self._px_show(v)}" for k, v in top.items()) if top else "")
                  + (f"; {res['count'] - res['offset'] - res['rows_returned']:,} more rows in this "
                     f"extract (walk --offset)" if res["offset"] + res["rows_returned"] < res["count"] else ""))
        ev = [{"quote": " · ".join(f"{k}={v}" for k, v in x.items()),
               "url": "https://api.statbank.dk/v1/data"} for x in rows[:3]]
        return self._flat_env(tool="dk_dst_data",
                              input={"table": res["table"], "value_codes": value_codes,
                                     "format": res["format"], "lang": r["params"]["lang"],
                                     "limit": res["limit"], "offset": res["offset"]},
                              reason=reason, result=res, evidence=ev, provider_id="dk_dst",
                              metas=[r["_meta"]], query={"source": "raw", "upstream": r["params"]})

    def ie_cso_subjects(self, *, theme=None, execution=None, no_cache=None):
        """economy ie_cso_subjects: the CSO PxStat subject list (JSON-RPC
        Subject_API.Read) — 107 subjects with their theme and product count. THE
        NAVIGATION-FILTER-IGNORED LAW: the upstream ignores its ThmCode parameter (byte-identical
        answers measured), so the face sends no filter; --theme is a LOCAL keyword scan over the
        theme names of the fetched list."""
        self._economy_only("ie_cso_subjects")
        r = economy.ie_cso.subjects_raw(
            cache=self._c._cache, no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        res = {k: x for k, x in r.items() if k != "_meta"}
        rows = res["rows"]
        flt = str(theme).strip() if theme else None
        if flt:
            needle = flt.lower()
            rows = [x for x in rows if needle in str(x.get("theme") or "").lower()
                    or needle in str(x.get("subject") or "").lower()]
            res["rows"], res["theme_filter"], res["count_unfiltered"] = rows, flt, res["count"]
            res["count"] = len(rows)
        themes = sorted({str(x.get("theme")) for x in rows if x.get("theme")})
        reason = (f"CSO PxStat subjects: {res['count']}"
                  + (f" of {res['count_unfiltered']} (local theme scan '{flt}')" if flt else "")
                  + f" across {len(themes)} themes — the navigation-filter-ignored law: the "
                  f"upstream's own ThmCode parameter is not applied (byte-identical answers "
                  f"measured), so the list arrives whole and the theme rides per row"
                  + ("; e.g. " + ", ".join(f"{x['code']} {str(x['subject'])[:36]} ({x['theme']})"
                     for x in rows[:3]) if rows else ""))
        ev = [{"quote": f"{x['code']} {x['subject']} — {x['theme']} ({x['product_count']} products)",
               "url": "https://ws.cso.ie/public/api.jsonrpc"} for x in rows[:3]]
        return self._flat_env(tool="ie_cso_subjects", input={"theme": flt},
                              reason=reason, result=res, evidence=ev, provider_id="ie_cso",
                              metas=[r["_meta"]], query={"source": "raw", "upstream": r["params"]})

    def ie_cso_collections(self, since=None, *, execution=None, no_cache=None):
        """economy ie_cso_collections: every CSO cube UPDATED since a date (RESTful ReadCollection
        {datefrom}/{lang}) — the release-tracking lane. --since YYYY-MM-DD required (a malformed
        date answers HTTP 500 upstream; the SDK walls it locally). Rows are the slim projection:
        matrix, label, updated, roles — the upstream item carries the full dimension dump the
        face drops."""
        self._economy_only("ie_cso_collections")
        r = economy.ie_cso.collections_raw(
            since, cache=self._c._cache,
            no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        res = {k: x for k, x in r.items() if k != "_meta"}
        rows = res["rows"]
        reason = (f"CSO PxStat cubes updated since {res['since']}: {res['count']} — the "
                  f"release-tracking lane (the undated collection is the 13,329-cube / 24.8 MB "
                  f"monolith; a date keeps it sized)"
                  + ("; e.g. " + ", ".join(f"{x['matrix']} {str(x['label'])[:44]} ({str(x['updated'])[:10]})"
                     for x in rows[:3]) if rows else " — nothing changed in this window"))
        ev = [{"quote": f"{x['matrix']} {str(x['label'])[:110]} — updated {str(x['updated'])[:10]}",
               "url": f"https://ws.cso.ie/public/api.restful/PxStat.Data.Cube_API.ReadCollection/{res['since']}/en"}
              for x in rows[:3]]
        return self._flat_env(tool="ie_cso_collections", input={"since": res["since"]},
                              reason=reason, result=res, evidence=ev, provider_id="ie_cso",
                              metas=[r["_meta"]], query={"source": "raw", "upstream": r["params"]})

    def ie_cso_tables(self, subject=None, product=None, *, execution=None, no_cache=None):
        """economy ie_cso_tables: the live CSO tables of one product (PxAPIv1 GET
        /en/{subject}/{product}) — the documented lane that emulates Statistics Sweden's
        navigation: subjects -> products -> tables."""
        self._economy_only("ie_cso_tables")
        r = economy.ie_cso.tables_raw(
            subject, product, cache=self._c._cache,
            no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        res = {k: x for k, x in r.items() if k != "_meta"}
        rows = res["rows"]
        reason = (f"CSO PxStat tables for subject {res['subject']} / product {res['product']}: "
                  f"{res['count']} live tables"
                  + ("; e.g. " + ", ".join(f"{x['id']} {str(x['text'])[:56]}" for x in rows[:3]) if rows else
                     " — an unknown subject/product answers 404 'NotFound' (8 bytes); find ids on "
                     "ie_cso_subjects"))
        ev = [{"quote": f"{x['id']} = {str(x['text'])[:120]}",
               "url": f"https://ws.cso.ie/public/api.restful/PxStat.Data.Cube_API.PxAPIv1/en/{res['subject']}/{res['product']}"}
              for x in rows[:3]]
        return self._flat_env(tool="ie_cso_tables",
                              input={"subject": res["subject"], "product": res["product"]},
                              reason=reason, result=res, evidence=ev, provider_id="ie_cso",
                              metas=[r["_meta"]], query={"source": "raw", "upstream": r["params"]})

    def ie_cso_metadata(self, matrix=None, *, values_limit=100, execution=None, no_cache=None):
        """economy ie_cso_metadata: one CSO table's JSON-stat 2.0 metadata (RESTful
        ReadMetadata/{matrix}/{lang}) — dimensions with role/value codes, the note footnotes, the
        extension minus the contact person (THE CONTACT-STRIPPING LAW: extension.contact carries
        a name, email and phone — never projected). --matrix is positional; the table id IS the
        matrix code."""
        self._economy_only("ie_cso_metadata")
        r = economy.ie_cso.metadata_raw(
            matrix, values_limit=values_limit, cache=self._c._cache,
            no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        res = {k: x for k, x in r.items() if k != "_meta"}
        tab = res["table"]
        dims = tab["dimensions"]
        reason = (f"CSO PxStat table {tab['matrix']} — {str(tab['label'])[:120]}: {len(dims)} "
                  f"dimensions, size {' x '.join(str(s) for s in tab['size'] or [])}, updated "
                  f"{str(tab['updated'])[:10]}"
                  + "; roles: " + ", ".join(f"{d['code']}={d['role']}" for d in dims if d["role"])
                  + "; codes: " + ", ".join(f"{d['code']} {d['value_count']}" for d in dims)
                  + "; contact person stripped (THE CONTACT-STRIPPING LAW)")
        ev = [{"quote": f"{d['code']} ({str(d['label'])}, {d['value_count']} codes): "
                        + "; ".join(f"{v['code']} = {str(v['label'])[:40]}" for v in d["values"][:3]),
               "url": f"https://ws.cso.ie/public/api.restful/PxStat.Data.Cube_API.ReadMetadata/{tab['matrix']}/en"}
              for d in dims[:5]]
        return self._flat_env(tool="ie_cso_metadata",
                              input={"matrix": tab["matrix"], "values_limit": res["values_limit"]},
                              reason=reason, result=res, evidence=ev, provider_id="ie_cso",
                              metas=[r["_meta"]], query={"source": "raw", "upstream": r["params"]})

    def ie_cso_data(self, subject=None, product=None, table=None, *, query=None,
                    format="json-stat2", limit=500, offset=0, execution=None, no_cache=None):
        """economy ie_cso_data: one CSO extract as labelled rows (PxAPIv1 POST — the GET ?query=
        and POST body answer byte-identical, so the face POSTs and the URL-length wall never
        forms). --query VAR=v1,v2 repeatable: named dimensions filter, unnamed ones ride whole.
        THE SILENT-EMPTY LAW: an unknown value code answers HTTP 200 with an EMPTY extract — the
        face raises not-found saying so, never reports empty as data. --format json-stat2 (2.0,
        array indexes) | json-stat (the 1.x wrapper, object indexes) | csv; the tokens are
        CASE-SENSITIVE and 'jsonstat'/'json-stat-2' are invalid (400 'Validation failed');
        --limit/--offset are a LOCAL slice; count is the whole."""
        self._economy_only("ie_cso_data")
        r = economy.ie_cso.data_raw(
            subject, product, table, query=query, fmt=format, limit=limit, offset=offset,
            cache=self._c._cache, no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        res = {k: x for k, x in r.items() if k != "_meta"}
        rows = res["rows"]
        top = rows[0] if rows else None
        reason = (f"CSO PxStat extract from {res['table']} "
                  + (f"— {str(res['label'])[:100]}: " if res.get("label") else ": ")
                  + f"{res['count']:,} observations"
                  + (f" (size {' x '.join(str(s) for s in res['shape'])})" if res.get("shape") else "")
                  + f", offset {res['offset']} returned {res['rows_returned']}"
                  + ("; e.g. " + ", ".join(f"{k}={self._px_show(v)}" for k, v in top.items()) if top else "")
                  + (f"; {res['count'] - res['offset'] - res['rows_returned']:,} more rows in this "
                     f"extract (walk --offset)" if res["offset"] + res["rows_returned"] < res["count"] else ""))
        ev = [{"quote": " · ".join(f"{k}={v}" for k, v in x.items()),
               "url": f"https://ws.cso.ie/public/api.restful/PxStat.Data.Cube_API.PxAPIv1/en/{r['params']['subject']}/{r['params']['product']}/{res['table']}"}
              for x in rows[:3]]
        return self._flat_env(tool="ie_cso_data",
                              input={"subject": r["params"]["subject"], "product": r["params"]["product"],
                                     "table": res["table"], "query": query, "format": res["format"],
                                     "limit": res["limit"], "offset": res["offset"]},
                              reason=reason, result=res, evidence=ev, provider_id="ie_cso",
                              metas=[r["_meta"]], query={"source": "raw", "upstream": r["params"]})

    # —— 0.3.116 E50: central banks, the U.S. Treasury and Statbel — ecb_* (three more faces on the
    # ECB Data API provider), no_norges_bank_* (SDMX 2.1 REST), us_treasury_* (Fiscal Data),
    # be_statbel_datasets (DCAT); each provider is self-contained ——

    def _e50_local_page(self, res, search, keys, limit, offset):
        """a local keyword scan over a fetched catalogue + a local slice; count is the whole"""
        needle = str(search).strip().lower() if search else None
        rows = [x for x in res["rows"]
                if not needle or needle in " ".join(str(x.get(k) or "") for k in keys).lower()]
        off = max(0, int(offset or 0))
        lim = max(1, min(int(limit or 50), 20000))
        res.update(rows=rows[off:off + lim], count=len(rows), offset=off, limit=lim, search=needle)
        return res

    def be_statbel_datasets(self, *, search=None, format=None, theme=None, limit=50, offset=0,
                            execution=None, no_cache=None):
        """economy be_statbel_datasets: Statistics Belgium's open-data catalogue as DCAT (the TTL
        file the open-data page links, parsed) — every dataset with its titles, period, keywords,
        licence and download links. --search / --format / --theme are LOCAL filters. The files
        themselves (xlsx / zip) are documents for the harvest line; this face names them."""
        self._economy_only("be_statbel_datasets")
        r = economy.be_statbel.datasets_raw(search=search, fmt=format, theme=theme, limit=limit,
                                             offset=offset, cache=self._c._cache, no_cache=self._px_nc(no_cache))
        res = {k: x for k, x in r.items() if k != "_meta"}
        rows = res["rows"]
        cat = res["catalogue"]
        scope = "".join((f", search '{res['params']['search']}'" if res["params"]["search"] else "")
                        + (f", format {res['params']['format']}" if res["params"]["format"] else "")
                        + (f", theme {res['params']['theme']}" if res["params"]["theme"] else ""))
        reason = (f"Statbel open-data catalogue (DCAT, {cat['datasets']} datasets / "
                  f"{cat['distributions']} distributions{scope}): {res['count']:,} datasets match, "
                  f"offset {res['offset']} returned {len(rows)}; every dataset is CC BY 4.0"
                  + ("; e.g. " + "; ".join(f"{x['title'][:60]} ({', '.join(x['formats'])})" for x in rows[:2])
                     if rows else " — nothing matches these filters"))
        ev = [{"quote": f"{x['title']} — {', '.join(x['formats'])} · period "
                       f"{(x['periods'][0]['start'] or '?')[:4]}–{(x['periods'][-1]['end'] or '?')[:4]}",
               "url": (x["distributions"][0]["url"] if x["distributions"] else x["uri"])}
              for x in rows[:3]]
        return self._flat_env(tool="be_statbel_datasets",
                              input={"search": search, "format": format, "theme": theme,
                                      "limit": res["limit"], "offset": res["offset"]},
                              reason=reason, result=res, evidence=ev, provider_id="be_statbel",
                              metas=[r["_meta"]], query={"source": "raw", "upstream": r["params"]})

    def ecb_dataflows(self, *, search=None, limit=50, offset=0, execution=None, no_cache=None):
        """economy ecb_dataflows: the ECB Data API dataflow catalogue (/dataflow/ECB, SDMX-ML XML
        parsed) — every flow with its name and the DataStructure it uses. --search is a LOCAL
        keyword scan over id and name."""
        self._economy_only("ecb_dataflows")
        r = economy.ecb.dataflows_raw(cache=self._c._cache, no_cache=self._px_nc(no_cache))
        res = self._e50_local_page({k: x for k, x in r.items() if k != "_meta"}, search,
                                   ("id", "name", "dsd"), limit, offset)
        rows = res["rows"]
        reason = (f"ECB Data API dataflow catalogue: {res['count']} flows"
                  + (f" matching '{res['search']}'" if res["search"] else "")
                  + f", offset {res['offset']} returned {len(rows)}; the catalogue is XML only"
                    " (format=sdmx-json is ignored, a JSON Accept answers 406)"
                  + ("; e.g. " + ", ".join(f"{x['id']} = {x['name']} ({x['dsd']})" for x in rows[:3])
                     if rows else " — nothing matches"))
        ev = [{"quote": f"{x['id']} = {x['name']} — structure {x['dsd']}",
               "url": "https://data-api.ecb.europa.eu/service/dataflow/ECB/"} for x in rows[:3]]
        return self._flat_env(tool="ecb_dataflows",
                              input={"search": res["search"], "limit": res["limit"], "offset": res["offset"]},
                              reason=reason, result=res, evidence=ev, provider_id="ecb",
                              metas=[r["_meta"]], query={"source": "raw", "upstream": r["params"]})

    def ecb_dataflow(self, flow, *, codes=None, values_limit=100, execution=None, no_cache=None):
        """economy ecb_dataflow: one ECB dataflow's structure (Dataflow + DataStructure, XML) — the
        dimensions in key order with the codelist each draws on, the time dimension, the
        attributes. --codes DIM[,DIM] fetches those codelists' codes one call at a time (the
        descendants form of this query is 22-23 MB on EST / YC / CISS). --flow is positional."""
        self._economy_only("ecb_dataflow")
        r = economy.ecb.dataflow_raw(flow, codes=codes, values_limit=values_limit,
                                     cache=self._c._cache, no_cache=self._px_nc(no_cache))
        res = {k: x for k, x in r.items() if k != "_meta"}
        st = res["structure"]
        dims = st["dimensions"]
        reason = (f"ECB dataflow {st['id']} — {st['name']} (structure {st['dsd']['id']} "
                  f"{st['dsd']['version']}): key order {st['key_order']}; "
                  + ", ".join(f"{d['id']}({d['codelist']})" for d in dims)
                  + f"; time {st['time_dimension']}, measure {st['measure']}"
                  + (f"; codes fetched for {', '.join(res['codes_fetched'])}: "
                     + "; ".join(f"{d['id']} {d['value_count']} values" for d in dims if d["id"] in res["codes_fetched"])
                     if res["codes_fetched"] else
                     "; --codes DIM fetches a dimension's codes (one codelist per call)")
                  + f"; build the key in that order for ecb_data")
        ev = [{"quote": f"{d['id']} (position {d['position']}) draws on {d['codelist']}"
                    + (": " + "; ".join(f"{v['code']} = {v['label']}" for v in d["values"][:3]) if d["values"] else ""),
               "url": f"https://data-api.ecb.europa.eu/service/dataflow/ECB/{st['id']}/latest?references=children"}
              for d in dims[:5]]
        return self._flat_env(tool="ecb_dataflow",
                              input={"flow": st["id"], "codes": codes, "values_limit": res["values_limit"]},
                              reason=reason, result=res, evidence=ev, provider_id="ecb",
                              metas=[r["_meta"]], query={"source": "raw", "upstream": r["params"]})

    def ecb_data(self, flow, key, *, start=None, end=None, first_n=None, last_n=None,
                 limit=500, offset=0, execution=None, no_cache=None):
        """economy ecb_data: observations of any ECB dataflow as rows (csvdata) — --flow and --key
        positional; a key segment may be * or empty = every value. THE FLOW-ONLY WALL: a key is
        required (EXR without one ran 121 s and timed out). THE EMPTY-200 LAW: a query that
        matches nothing is an honest empty result upstream — 200 with a zero-byte body."""
        self._economy_only("ecb_data")
        r = economy.ecb.data_raw(flow, key, start=start, end=end, first_n=first_n, last_n=last_n,
                                 limit=limit, offset=offset, cache=self._c._cache, no_cache=self._px_nc(no_cache))
        res = {k: x for k, x in r.items() if k != "_meta"}
        rows = res["rows"]
        top = rows[0] if rows else None
        reason = (f"ECB {res['flow']} series {res['key']}: {res['count']:,} observations"
                  + (f" (startPeriod {r['params']['startPeriod']})" if r["params"].get("startPeriod") else "")
                  + (f" (endPeriod {r['params']['endPeriod']})" if r["params"].get("endPeriod") else "")
                  + f", offset {res['offset']} returned {res['rows_returned']}"
                  + ("; e.g. " + ", ".join(f"{k}={self._px_show(v, 24)}" for k, v in top.items()
                                          if k in ("TIME_PERIOD", "OBS_VALUE", "OBS_STATUS") or k == "TITLE")
                     if top else " — an empty result is HTTP 200 with a zero-byte body on this API "
                                "(nothing matched the key / window)")
                  + (f"; {res['count'] - res['offset'] - res['rows_returned']:,} more rows in this "
                     f"answer (walk --offset)" if res["offset"] + res["rows_returned"] < res["count"] else ""))
        ev = [{"quote": f"{x.get('TIME_PERIOD')} = {x.get('OBS_VALUE')}"
                    + (f" ({x['OBS_STATUS']})" if x.get("OBS_STATUS") else "")
                    + (f" · {x['TITLE'][:60]}" if x.get("TITLE") else ""),
               "url": f"https://data-api.ecb.europa.eu/service/data/{res['flow']}/{res['key']}"}
              for x in rows[:3]]
        return self._flat_env(tool="ecb_data",
                              input={"flow": res["flow"], "key": res["key"], "start": start, "end": end,
                                      "first_n": first_n, "last_n": last_n, "limit": res["limit"],
                                      "offset": res["offset"]},
                              reason=reason, result=res, evidence=ev, provider_id="ecb",
                              metas=[r["_meta"]], query={"source": "raw", "upstream": r["params"]})

    def no_norges_bank_dataflows(self, *, search=None, limit=50, offset=0, execution=None, no_cache=None):
        """economy no_norges_bank_dataflows: Norges Bank's dataflow catalogue (/dataflow/ALL,
        SDMX-JSON) — every flow with its names and the DataStructure it uses. --search is a LOCAL
        keyword scan."""
        self._economy_only("no_norges_bank_dataflows")
        r = economy.no_norges_bank.dataflows_raw(cache=self._c._cache, no_cache=self._px_nc(no_cache))
        res = self._e50_local_page({k: x for k, x in r.items() if k != "_meta"}, search,
                                   ("id", "name", "name_no"), limit, offset)
        rows = res["rows"]
        reason = (f"Norges Bank dataflow catalogue: {res['count']} flows"
                  + (f" matching '{res['search']}'" if res["search"] else "")
                  + f", offset {res['offset']} returned {len(rows)}; format=sdmx-json is the "
                    "lane (the Accept header is ignored on this API)"
                  + ("; e.g. " + ", ".join(f"{x['id']} = {x['name']} ({(x['dsd'] or {}).get('id')})" for x in rows[:3])
                     if rows else " — nothing matches"))
        ev = [{"quote": f"{x['id']} = {x['name']} / {x['name_no']}",
               "url": f"https://data.norges-bank.no/api/dataflow/NB/{x['id']}/{x['version']}?format=sdmx-json"}
              for x in rows[:3]]
        return self._flat_env(tool="no_norges_bank_dataflows",
                              input={"search": res["search"], "limit": res["limit"], "offset": res["offset"]},
                              reason=reason, result=res, evidence=ev, provider_id="no_norges_bank",
                              metas=[r["_meta"]], query={"source": "raw", "upstream": r["params"]})

    def no_norges_bank_dataflow(self, flow, *, codes=None, values_limit=100, execution=None, no_cache=None):
        """economy no_norges_bank_dataflow: one Norges Bank dataflow's structure (the version comes
        from the catalogue row) — dimensions in key order with the codelist each draws on, the
        attributes. --codes DIM[,DIM] fetches those codelists (references=descendants returns them
        as empty stubs). --flow is positional."""
        self._economy_only("no_norges_bank_dataflow")
        r = economy.no_norges_bank.dataflow_raw(flow, codes=codes, values_limit=values_limit,
                                                cache=self._c._cache, no_cache=self._px_nc(no_cache))
        res = {k: x for k, x in r.items() if k != "_meta"}
        st = res["structure"]
        dims = st["dimensions"]
        fl = st["flow"]
        reason = (f"Norges Bank dataflow {fl['id']} — {fl['name']} / {fl['name_no']} (structure "
                  f"{(fl['dsd'] or {}).get('id')}, version {fl['version']}): key order "
                  f"{st['key_order']}; "
                  + ", ".join(f"{d['id']}({d['codelist']})" for d in dims)
                  + (f"; codes fetched for {', '.join(res['codes_fetched'])}: "
                     + "; ".join(f"{d['id']} {d['value_count']} values" for d in dims if d["id"] in res["codes_fetched"])
                     if res["codes_fetched"] else
                     "; --codes DIM fetches a dimension's codes (one codelist per call)")
                  + f"; build the key in that order for no_norges_bank_data")
        ev = [{"quote": f"{d['id']} (position {d['position']}) draws on {d['codelist']}"
                    + (": " + "; ".join(f"{v['code']} = {v['label']}" for v in d["values"][:3]) if d["values"] else ""),
               "url": f"https://data.norges-bank.no/api/codelist/NB/{d['codelist']}?format=sdmx-json"}
              for d in dims[:5]]
        return self._flat_env(tool="no_norges_bank_dataflow",
                              input={"flow": fl["id"], "codes": codes, "values_limit": res["values_limit"]},
                              reason=reason, result=res, evidence=ev, provider_id="no_norges_bank",
                              metas=[r["_meta"]], query={"source": "raw", "upstream": r["params"]})

    def no_norges_bank_data(self, flow, key=None, *, start=None, end=None, first_n=None, last_n=None,
                            limit=500, offset=0, execution=None, no_cache=None):
        """economy no_norges_bank_data: observations of a Norges Bank dataflow as rows (csvdata) —
        --flow positional, --key optional (a segment * or empty = every value; without a key the
        whole flow is asked — legal and fast here, unlike the ECB API). THE EMPTY-404 LAW: an
        empty result answers 404; the face tells it from an unknown flow through the catalogue."""
        self._economy_only("no_norges_bank_data")
        r = economy.no_norges_bank.data_raw(flow, key=key, start=start, end=end, first_n=first_n,
                                            last_n=last_n, limit=limit, offset=offset,
                                            cache=self._c._cache, no_cache=self._px_nc(no_cache))
        res = {k: x for k, x in r.items() if k != "_meta"}
        rows = res["rows"]
        top = rows[0] if rows else None
        reason = (f"Norges Bank {res['flow']} series {res['key'] or '(every series)'}: "
                  f"{res['count']:,} observations"
                  + "".join(f" ({k} {v})" for k, v in r["params"].items()
                            if k in ("startPeriod", "endPeriod", "lastNObservations", "firstNObservations"))
                  + f", offset {res['offset']} returned {res['rows_returned']}"
                  + ("; e.g. " + ", ".join(f"{k}={self._px_show(v, 24)}" for k, v in top.items()
                                          if k in ("TIME_PERIOD", "OBS_VALUE") or k in tuple(res["columns"][:2]))
                     if top else " — no observation carried a value")
                  + (f"; {res['count'] - res['offset'] - res['rows_returned']:,} more rows in this "
                     f"answer (walk --offset)" if res["offset"] + res["rows_returned"] < res["count"] else ""))
        ev = [{"quote": " · ".join(f"{k}={v}" for k, v in x.items() if k in tuple(res["columns"][:3]) + ("TIME_PERIOD", "OBS_VALUE")),
               "url": f"https://data.norges-bank.no/api/data/{res['flow']}/{res['key'] or ''}?format=csvdata"}
              for x in rows[:3]]
        return self._flat_env(tool="no_norges_bank_data",
                              input={"flow": res["flow"], "key": res["key"], "start": start, "end": end,
                                      "first_n": first_n, "last_n": last_n, "limit": res["limit"],
                                      "offset": res["offset"]},
                              reason=reason, result=res, evidence=ev, provider_id="no_norges_bank",
                              metas=[r["_meta"]], query={"source": "raw", "upstream": r["params"]})

    def us_treasury_tables(self, *, search=None, dataset=None, limit=50, offset=0,
                           execution=None, no_cache=None):
        """economy us_treasury_tables: the U.S. Treasury Fiscal Data endpoint catalogue — 184
        endpoints in 53 datasets, FROZEN from the publisher's own List of Endpoints (no wire
        call). --search / --dataset are local filters; the endpoint column is what
        us_treasury_data --table takes (a unique tail such as debt_to_penny is enough)."""
        self._economy_only("us_treasury_tables")
        r = economy.us_treasury.tables_raw(search=search, dataset=dataset, limit=limit, offset=offset)
        res = {k: x for k, x in r.items() if k != "_meta"}
        rows = res["rows"]
        cat = res["catalogue"]
        reason = (f"U.S. Treasury Fiscal Data endpoint catalogue (frozen {cat['frozen']} from the "
                  f"publisher's table): {cat['endpoints']} endpoints in {cat['datasets']} datasets; "
                  f"{res['count']} match, offset {res['offset']} returned {len(rows)}"
                  + ("; e.g. " + "; ".join(f"{x['endpoint']} = {x['table_name'][:44]}" for x in rows[:2])
                     if rows else " — nothing matches")
                  + "; every endpoint is versioned in its path and the API answers any invalid "
                    "request with the same 404")
        ev = [{"quote": f"{x['endpoint']} — {x['table_name']}",
               "url": f"https://api.fiscaldata.treasury.gov/services/api/fiscal_service{x['endpoint']}"}
              for x in rows[:3]]
        return self._flat_env(tool="us_treasury_tables",
                              input={"search": search, "dataset": dataset, "limit": res["limit"],
                                      "offset": res["offset"]},
                              reason=reason, result=res, evidence=ev, provider_id="us_treasury",
                              # the frozen-snapshot lane: no fetch rode the call (the elexon_bmrs_datasets precedent)
                              metas=[], query={"source": "frozen-snapshot", "frozen": cat["frozen"],
                                               "upstream": r["params"]})

    def us_onet_database(self, *, table=None, q=None, fields=None, limit=20, offset=0, count=None,
                         execution=None, no_cache=None):
        """economy us_onet_database: the O*NET Resource Center occupational database — the whole CSV
        bundle (db_31_1_csv.zip, 16.2 MB, 47 tables) fetched whole and cached 7 days under its
        version key (THE CSV-VARIANT LAW: ten variants are published; this face rides the csv one).
        Without --table: the table inventory (name, file, bytes, header row). With --table: the
        table verbatim — the publisher's own mixed-case header names are the row keys (O*NET-SOC
        Code / Title / Description on occupation_data), values verbatim; --q is a lowercase
        substring over any column; --fields projects. THE VERSION-IS-ON-THE-PAGE LAW: the version
        is parsed from the page's own bundle link, never hardcoded. Licence: cc-by-4.0 declared
        twice in band (the licence page and the database page's JSON-LD license field)."""
        self._economy_only("us_onet_database")
        r = economy.us_onet.database_raw(table=table, q=q, fields=fields, limit=limit, offset=offset,
                                         count=bool(count), cache=self._c._cache,
                                         no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        if "tables" in result:
            tables = result["tables"]
            top = (tables or [None])[0]
            reason = (f"O*NET {result['version']} csv bundle: {result['count']} table(s)"
                      + (f", top {top['table']} ({top['bytes']} B)" if top else ""))
            return self._flat_env(
                tool="us_onet_database",
                input={"table": None, "limit": result["params"]["limit"]},
                reason=reason,
                result=result,
                evidence=[{"quote": f"{x['table']} · {x['bytes']} B · {', '.join(x['header'][:4])}..."}
                          for x in tables[:5]],
                provider_id="us_onet", metas=[r["_meta"]],
                query={"source": "raw", "upstream": r["params"]},
            )
        rows = result["rows"]
        top = (rows or [None])[0]
        if result.get("rows_total") is not None:
            size = f"{result['rows_total']} data rows in the table"
        else:
            size = "fast path — rows_total unknown without --count/--q"
        reason = (f"O*NET {result['version']} {result['table']}: {result['count']} row(s) — {size}"
                  + (f", top {str(list(top.values())[:2])}" if top else ""))
        return self._flat_env(
            tool="us_onet_database",
            input={"table": result["table"], "q": result["params"]["q"],
                   "limit": result["limit_applied"], "offset": result["offset"]},
            reason=reason,
            result=result,
            evidence=[{"quote": " · ".join(str(v)[:60] for v in list(x.values())[:3])}
                      for x in rows[:5]],
            provider_id="us_onet", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )
    def us_treasury_data(self, table, *, filters=None, fields=None, sort=None, page_size=100,
                         page_number=1, execution=None, no_cache=None):
        """economy us_treasury_data: one U.S. Treasury Fiscal Data table — --filter
        field:operator:value (repeatable, AND), --fields, --sort, paging. THE ONE-WALL LAW: every
        invalid request upstream answers the same 404, so the table, the page bounds and the
        filter grammar are walled before the wire. THE STRING-VALUE LAW: every value arrives as
        a string and travels with its column labels and data types. --table is positional."""
        self._economy_only("us_treasury_data")
        r = economy.us_treasury.data_raw(table, filters=filters, fields=fields, sort=sort,
                                         page_size=page_size, page_number=page_number,
                                         cache=self._c._cache, no_cache=self._px_nc(no_cache))
        res = {k: x for k, x in r.items() if k != "_meta"}
        rows = res["rows"]
        top = rows[0] if rows else None
        reason = (f"U.S. Treasury Fiscal Data {res['endpoint']}: page {res['page_number']} of "
                  f"{res['total_pages']} — {res['count']} of {(res['total_count'] or 0):,} rows"
                  + (f" (next: --page-number {res['next_page']})" if res["next_page"] else "")
                  + ("; e.g. " + ", ".join(f"{k}={self._px_show(v, 26)}" for k, v in list(top.items())[:3])
                     if top else " — no row matches (a filter that matches nothing answers 200 "
                                "with total-count 0, not an error)")
                  + f"; columns: {', '.join(list(res['columns'])[:8])}"
                  + (" …" if len(res["columns"]) > 8 else ""))
        ev = [{"quote": " · ".join(f"{k}={v}" for k, v in list(x.items())[:3]),
               "url": "https://api.fiscaldata.treasury.gov/services/api/fiscal_service" + res["endpoint"]}
              for x in rows[:3]]
        return self._flat_env(tool="us_treasury_data",
                              input={"table": res["endpoint"], "filters": filters, "fields": fields,
                                      "sort": sort, "page_size": res["page_size"],
                                      "page_number": res["page_number"]},
                              reason=reason, result=res, evidence=ev, provider_id="us_treasury",
                              metas=[r["_meta"]], query={"source": "raw", "upstream": r["params"]})

    def wb_wdi_values(self, *, country=None, indicator=None, date=None, per_page=100,
                      execution=None, no_cache=None):
        """economy wb_wdi_values: World Bank WDI indicator values for one or more countries
        (/v2/country/{country}/indicator/{indicator}; country = ISO3, several codes joined by
        ';'; indicator = ONE WDI code — the upstream rejects several codes in one call
        ("120 Invalid value"); date = "YYYY" or "YYYY:YYYY"; a missing observation is null)."""
        self._economy_only("wb_wdi_values")
        r = economy.wb.wdi_values_raw(country, indicator, date=date, per_page=per_page,
                                       cache=self._c._cache,
                                       no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        top = (result["rows"] or [None])[0]
        return self._flat_env(
            tool="wb_wdi_values",
            input={"country": country, "indicator": indicator, "date": date,
                   "per_page": r["params"]["per_page"]},
            reason=(f"World Bank WDI: {r['params']['country']} × {r['params']['indicator']} — "
                    f"{result['count']} rows"
                    + (f" (total {result['total']})" if result.get("total") is not None else "")
                    + (f", last updated {result['last_updated']}" if result.get("last_updated") else "")
                    + (f", top {top['country_iso3']} {top['year']} = {top['value']}" if top else ", zero rows")),
            result=result,
            evidence=[{"quote": f"{x['country_iso3']} {x['year']} = {x['value']} ({x['indicator_name'] or x['indicator_code']})",
                       "url": f"https://data.worldbank.org/indicator/{x['indicator_code']}?locations={x['country_iso3']}"}
                      for x in result["rows"][:5]],
            provider_id="wb", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    def wb_wdi_indicators(self, *, source=2, page=1, per_page=500, search=None,
                          execution=None, no_cache=None):
        """economy wb_wdi_indicators: the World Bank indicator catalog (/v2/indicator;
        source = the World Bank source id, 2 = WDI — without it the catalog is every source at
        once (29,544 rows); search = a LOCAL keyword scan over the returned page, not an
        upstream filter)."""
        self._economy_only("wb_wdi_indicators")
        r = economy.wb.wdi_indicators_raw(source=source, page=page, per_page=per_page,
                                           search=search, cache=self._c._cache,
                                           no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        top = (result["rows"] or [None])[0]
        return self._flat_env(
            tool="wb_wdi_indicators",
            input={"source": r["params"]["source"], "page": r["params"]["page"],
                   "per_page": r["params"]["per_page"], "search": search},
            reason=(f"World Bank indicator catalog (source {r['params']['source']}) — "
                    f"{result['total']:,} indicators in total, {result['count']} on this page"
                    + (f", top {top['indicator_code']} = {top['name']}" if top else "")
                    + (" — the keyword filter is a local scan over this page" if search else "")),
            result=result,
            evidence=[{"quote": f"{x['indicator_code']} = {x['name']} ({x['source_name']})",
                       "url": f"https://data.worldbank.org/indicator/{x['indicator_code']}"}
                      for x in result["rows"][:5]],
            provider_id="wb", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    def wb_countries(self, *, page=1, per_page=100, execution=None, no_cache=None):
        """economy wb_countries: the World Bank country reference (/v2/country — ISO3 / ISO2 /
        region / income level / lending type; the income band is the buyer-screen dimension
        and the 296 entries include the aggregate regions)."""
        self._economy_only("wb_countries")
        r = economy.wb.countries_raw(page=page, per_page=per_page, cache=self._c._cache,
                                      no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        top = (result["rows"] or [None])[0]
        return self._flat_env(
            tool="wb_countries",
            input={"page": r["params"]["page"], "per_page": r["params"]["per_page"]},
            reason=(f"World Bank country reference — {result['total']} entries in total, "
                    f"{result['count']} on this page"
                    + (f", top {top['iso3']} {top['name']} ({top['income_level']})" if top else "")),
            result=result,
            evidence=[{"quote": f"{x['iso3']} {x['name']} ({x['income_level']}, {x['region_name']})",
                       "url": f"https://data.worldbank.org/country/{x['iso3']}"}
                      for x in result["rows"][:5]],
            provider_id="wb", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    def wb_ids_indicators(self, *, page=1, per_page=600, search=None,
                          execution=None, no_cache=None):
        """economy wb_ids_indicators: the World Bank International Debt Statistics catalog
        (/v2/indicator with source pinned to 6 = IDS — 577 indicators in seven debt families:
        DOD stocks / INT interest / AMT disbursements / DIS / NFL net flows / NTR / TDS service
        plus the balance-of-payments mirrors; the per-page default 600 holds the whole catalog
        in one page). The VALUES of the DT.* codes are served by wb_wdi_values WITHOUT a source
        parameter — the value endpoint breaks with source=6 ("175 indicator was not found";
        the API silently falls back to sourceid 2)."""
        self._economy_only("wb_ids_indicators")
        r = economy.wb.wdi_indicators_raw(source=6, page=page, per_page=per_page,
                                          search=search, cache=self._c._cache,
                                          no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        top = (result["rows"] or [None])[0]
        return self._flat_env(
            tool="wb_ids_indicators",
            input={"page": r["params"]["page"], "per_page": r["params"]["per_page"],
                   "search": search},
            reason=(f"World Bank International Debt Statistics catalog (source 6) — "
                    f"{result['total']} indicators in total, {result['count']} on this page"
                    + (f", top {top['indicator_code']} = {top['name']}" if top else "")
                    + (" — the keyword filter is a local scan over this page" if search else "")
                    + " — the DT.* values are served by wb_wdi_values WITHOUT --source"),
            result=result,
            evidence=[{"quote": f"{x['indicator_code']} = {x['name']}",
                       "url": f"https://data.worldbank.org/indicator/{x['indicator_code']}"}
                      for x in result["rows"][:5]],
            provider_id="wb", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    # ---------- Eurostat (EU) ----------

    def eurostat_dataflow(self, *, dataflow=None, execution=None, no_cache=None):
        """economy eurostat_dataflow: one Eurostat dataflow's metadata card (the SDMX 2.1
        structure lane /dataflow/ESTAT/{dataflow}/latest?references=none — the names in
        en / fr / de, the descriptions, the data structure reference, the DOI, the observation
        count, the overall period span, the update stamps and the ESMS metadata links; an
        unknown code answers 404 and is reported as not-found)."""
        self._economy_only("eurostat_dataflow")
        r = economy.eurostat.dataflow_raw(dataflow, cache=self._c._cache,
                                          no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        d = result["dataflow"]
        span = ""
        if d.get("period_oldest") or d.get("period_latest"):
            span = f" {d.get('period_oldest') or '?'}–{d.get('period_latest') or '?'}"
        evidence = [{"quote": f"{d['id']} = {d['name'] or '—'}",
                     "url": f"https://ec.europa.eu/eurostat/databrowser/view/{d['id']}/default/table?lang=en"}]
        if d.get("doi_url"):
            evidence.append({"quote": f"DOI {d['doi']}", "url": d["doi_url"]})
        if d.get("esms_html"):
            evidence.append({"quote": "ESMS explanatory texts (metadata)", "url": d["esms_html"]})
        return self._flat_env(
            tool="eurostat_dataflow",
            input={"dataflow": r["params"]["dataflow"]},
            reason=(f"Eurostat dataflow {d['id']} — {d['name'] or '—'}"
                    + (f" (DOI {d['doi']})" if d.get("doi") else "")
                    + (f", {d['obs_count']:,} observations{span}" if d.get("obs_count") is not None else "")
                    + f", data updated {d.get('data_updated') or '—'}"
                    + f", structure updated {d.get('structure_updated') or '—'}"
                    + (f", DSD {d['dsd']['id']} v{d['dsd']['version']}" if d.get("dsd", {}).get("id") else "")),
            result=result,
            evidence=evidence,
            provider_id="eurostat", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    def eurostat_dataflows(self, *, search=None, limit=50, offset=0, execution=None, no_cache=None):
        """economy eurostat_dataflows: the Eurostat dataflow catalogue (the SDMX 2.1 structure
        lane /dataflow/ESTAT/all/latest?detail=allstubs — every series family in one SDMX-ML
        payload, 8,201 dataflows on probe day; THE NO-LANG LAW: lang=EN is a 400 on this lane,
        so none is sent; THE ACCEPT LAW: the call carries the SDMX-ML Accept). search is a LOCAL
        substring over id + name, limit / offset slice locally; the data itself rides
        eurostat_table."""
        self._economy_only("eurostat_dataflows")
        r = economy.eurostat.dataflows_raw(search, limit=limit, offset=offset,
                                           cache=self._c._cache,
                                           no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        local = {k: v for k, v in r["params"].items() if k in ("search",) and v}
        top = (result["rows"] or [None])[0]
        return self._flat_env(
            tool="eurostat_dataflows",
            input={"search": r["params"]["search"], "limit": r["params"]["limit"],
                   "offset": r["params"]["offset"]},
            reason=(f"Eurostat dataflow catalogue — {result['catalogue_count']:,} dataflows in the index"
                    + (f", {result['total']} match '{r['params']['search']}'" if r["params"]["search"] else "")
                    + f", showing {result['count']}"
                    + (f" from offset {r['params']['offset']}" if r["params"]["offset"] else "")
                    + (f"; top {top['id']} v{top['version']} — {top['name'][:110]}" if top and top["name"]
                       else (f"; top {top['id']} v{top['version']}" if top else " — zero rows"))),
            result=result,
            evidence=[{"quote": f"{x['id']} (v{x['version']}) = {(x['name'] or '—')[:160]}", "url": x["url"]}
                      for x in result["rows"][:5]],
            provider_id="eurostat", metas=[r["_meta"]],
            # THE FIXED-WINDOW LAW: nothing rides the wire — the local filters are named as assembled_from
            query=({"source": "assembled", "assembled_from": local, "upstream": {}}
                   if local else {"source": "raw", "upstream": {}}),
        )

    def eurostat_table(self, *, table=None, geo=None, time=None, dims=None, since=None,
                       until=None, lang="EN", execution=None, no_cache=None):
        """economy eurostat_table: one Eurostat table through the filters you give
        (/data/{table}; geo / time / dims = the upstream dimension filters — several values
        are REPEATED parameters; dims = the table-specific dimension ids as k=v pairs;
        since / until = the upstream sinceTimePeriod / untilTimePeriod window; the JSON-stat
        grid is decoded row-major into flat rows)."""
        self._economy_only("eurostat_table")
        r = economy.eurostat.table_raw(table, geo=geo, time=time, dims=dims, since=since,
                                        until=until, lang=lang, cache=self._c._cache,
                                        no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        top = (result["rows"] or [None])[0]
        # The dimension dictionary carries every code -> label pair (tens of KB for a wide
        # table), so the reason line names the dimension ids and their code counts, and the
        # top cell spells out the dimension codes it sits at.
        dims_shown = ", ".join(
            f"{k} ({len(d.get('codes') or [])} code{'s' if len(d.get('codes') or []) != 1 else ''})"
            for k, d in (result.get("dimensions") or {}).items() if k not in ("geo", "time"))
        top_dims = ""
        if top:
            extra = " ".join(f"{k}={v}" for k, v in top.items()
                             if k not in ("geo", "time", "value", "status"))
            top_dims = f" {extra}" if extra else ""
        return self._flat_env(
            tool="eurostat_table",
            input={"table": table, "geo": geo, "time": time, "dims": dims,
                   "since": since, "until": until, "lang": lang},
            reason=(f"Eurostat {result.get('label') or table} — {result['count']} cells"
                    + (f" (table holds {result['total']:,})" if result.get("total") else "")
                    + (f", updated {result['updated']}" if result.get("updated") else "")
                    + (f", dims {dims_shown}" if dims_shown else "")
                    + (f", top {top.get('geo', '—')} {top.get('time', '—')}{top_dims} = {top.get('value')}"
                       if top else ", zero cells")
                    + (" — a geo outside the table yields zero cells and NO upstream error" if not result["count"] else "")),
            result=result,
            evidence=[{"quote": " ".join(f"{k}={v}" for k, v in x.items() if k != "value") + f" = {x.get('value')}",
                       "url": f"https://ec.europa.eu/eurostat/databrowser/view/{table}/default/table?lang=en"}
                      for x in result["rows"][:5]],
            provider_id="eurostat", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    # ---------- Comext trade mirror (EU) ----------

    def comext_flows(self, *, reporter=None, partner=None, product=None, flow=None,
                     indicators=None, time=None, since=None, until=None,
                     execution=None, no_cache=None):
        """economy comext_flows: Eurostat Comext annual HS2-4-6 trade mirror since 2002 (the
        DEDICATED comext dissemination root — the plain Eurostat root 404s the ds- datasets;
        at least one filter is required — the filterless mirror is a 413 "Full extraction
        forbidden" with a 5-million-cell single-query cap; flow = 1 imports / 2 exports;
        indicators defaults to VALUE_EUR; the reporter aggregates EU / EU27_2020 / EA / EA21
        live alongside the country codes; the monthly CN8 detail travels the raw side)."""
        self._economy_only("comext_flows")
        r = economy.comext.flows_raw(reporter=reporter, partner=partner, product=product,
                                     flow=flow, indicators=indicators, time=time,
                                     since=since, until=until, cache=self._c._cache,
                                     no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        top = (result["rows"] or [None])[0]

        def _dims(x):
            return ", ".join(f"{k}={v}" for k, v in x.items()
                             if k not in ("value", "status", "labels"))

        return self._flat_env(
            tool="comext_flows",
            input={"reporter": reporter, "partner": partner, "product": product,
                   "flow": flow, "indicators": r["params"].get("indicators"),
                   "time": time, "since": since, "until": until},
            reason=(f"Comext annual HS mirror — {result['count']} cells"
                    + (f" of {result['total']:,} in the grid" if result.get("total") else "")
                    + (f", top {_dims(top)} = {top['value']}" if top else ", zero cells")
                    + (f" (updated {result['updated']})" if result.get("updated") else "")),
            result=result,
            evidence=[{"quote": f"{_dims(x)} = {x['value']}"
                             + (f" [{x['status']}]" if x.get("status") else ""),
                       "url": "https://ec.europa.eu/eurostat/api/comext/dissemination/statistics/1.0/data/ds-059341"}
                      for x in result["rows"][:5]],
            provider_id="comext", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    # ---------- ECB reference rates (EU) ----------

    def ecb_fx_rates(self, *, currency=None, start=None, end=None, execution=None, no_cache=None):
        """economy ecb_fx_rates: the ECB euro reference rate for one currency
        (/EXR/D.{CCY}.EUR.SP00.A, csvdata; the value is units of {currency} per 1 EUR; start /
        end = the upstream startPeriod / endPeriod window; the historical eurofxref CSV is a
        stale 2010 snapshot and is NOT used — this live SDMX endpoint is)."""
        self._economy_only("ecb_fx_rates")
        r = economy.ecb.fx_rates_raw(currency, start=start, end=end, cache=self._c._cache,
                                      no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        # the ECB rows are sorted ASCENDING by date — the latest observation is the LAST row
        top = (result["rows"] or [None])[-1]
        return self._flat_env(
            tool="ecb_fx_rates",
            input={"currency": r["params"]["currency"], "start": start, "end": end},
            reason=(f"ECB reference rate {r['params']['currency']}/EUR — {result['count']} daily observations"
                    + (f" {r['params']['start']}→{r['params']['end']}" if r["params"].get("start") or r["params"].get("end") else "")
                    + (f", latest {top['date']} = {top['rate']}" if top else ", zero observations")),
            result=result,
            evidence=[{"quote": f"{x['date']}: 1 EUR = {x['rate']} {x['currency']}",
                       "url": "https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/index.en.html"}
                      for x in result["rows"][:5]],
            provider_id="ecb", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    # ---------- FRED (US) ----------

    def fred_series(self, *, series=None, start=None, end=None, execution=None, no_cache=None):
        """economy fred_series: one FRED series over a date window (/fredgraph.csv?id=;
        ONE series id per call — several ids answer a ZIP archive, which the JSON transport
        cannot carry; start / end = the upstream cosd / coed window; an unknown series id
        answers an HTML error page and is reported as not-found)."""
        self._economy_only("fred_series")
        r = economy.fred.series_raw(series, start=start, end=end, cache=self._c._cache,
                                    no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        # the FRED rows are sorted ASCENDING by date — the latest observation is the LAST row
        top = (result["rows"] or [None])[-1]
        return self._flat_env(
            tool="fred_series",
            input={"series": r["params"]["series"], "start": start, "end": end},
            reason=(f"FRED {r['params']['series']} — {result['count']} observations"
                    + (f", first {result['rows'][0]['date']}, latest {top['date']} = {top['value']}"
                       if top else ", zero observations")),
            result=result,
            evidence=[{"quote": f"{x['date']}: {x['value']} ({x['series']})",
                       "url": f"https://fred.stlouisfed.org/series/{x['series']}"}
                      for x in result["rows"][:5]],
            provider_id="fred", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    # ---------- 0.3.91 GDELT v2 lastupdate manifest (the global-events file lane; booklet 753) ----------

    def gdelt_lastupdate(self, *, execution=None, no_cache=None):
        """economy gdelt_lastupdate: the GDELT v2 rolling-window manifest (lastupdate.txt,
        3 lines = "<bytes> <md5> <url>"). THE MANIFEST-IS-THE-CONTRACT law: the byte count
        is an a-priori integrity check (a HEAD Content-Length disagreeing with the manifest
        means a torn window) and the md5 verifies post-download; the URLs are http:// (a
        https-anchored regex silently drops all three). Rows: export (event table) /
        mentions / gkg (global knowledge graph), each with the YYYYMMDDHHMMSS window stamp
        parsed to ISO. Pointers only — the quarter-hourly bulk is harvest-lane."""
        self._economy_only("gdelt_lastupdate")
        r = economy.gdelt.lastupdate_raw(cache=self._c._cache,
                                         no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        rows = result["rows"]
        return self._flat_env(
            tool="gdelt_lastupdate",
            input={},
            reason=(f"GDELT v2 window {result['window'] or '—'}: three manifest lines — "
                    + ", ".join(f"{x['kind']} {x['bytes']:,}B" for x in rows)
                    + " (md5-checked, byte-count-verified a priori); "
                    "the 15-minute window rolls — this face returns pointers, the archives ride the harvest line"),
            result=result,
            evidence=[{"quote": f"{x['kind']}: {x['bytes']:,} bytes · md5 {x['md5'][:12]}… · {x['window']}",
                       "url": x["url"]}
                      for x in rows],
            provider_id="gdelt", metas=[r["_meta"]],
            query={"source": "raw", "upstream": {"path": "/gdeltv2/lastupdate.txt"}},
        )

    # ---------- WHO xMart (global) ----------

    def who_xmart_indicators(self, *, filter=None, top=500, skip=0, search=None,
                              execution=None, no_cache=None):
        """economy who_xmart_indicators: the WHO xMart indicator directory
        (IND_DIRECTORY_WIDE — 1,561 indicators, each row carrying IND_URI_API, the per-indicator
        API diameter, and IND_URI_WEB; filter = the raw upstream OData $filter; search = a LOCAL
        keyword scan over the returned page)."""
        self._economy_only("who_xmart_indicators")
        r = economy.who_xmart.indicator_directory_raw(filter=filter, top=top, skip=skip,
                                                       search=search, cache=self._c._cache,
                                                       no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        top = (result["rows"] or [None])[0]
        filtered = bool(r["params"].get("filter"))
        head = (f"WHO xMart indicator directory — {result['total']} indicators "
                + ("match the upstream $filter" if filtered else "in the catalog"))
        return self._flat_env(
            tool="who_xmart_indicators",
            input={"filter": r["params"]["filter"], "top": r["params"]["top"],
                   "skip": r["params"]["skip"], "search": search},
            reason=(f"{head}, {result['count']} on this page"
                    + (f", top {top['IND_NAME']} — {top.get('IND_NAME_FULL') or top.get('IND_UNIT')}" if top else "")
                    + (" — the keyword filter is a local scan over this page" if search else "")),
            result=result,
            evidence=[{"quote": f"{x['IND_NAME']} — {x.get('IND_NAME_FULL') or x.get('IND_UNIT') or ''}".strip(),
                       "url": x.get("IND_URI_WEB") or f"https://xmart-api-public.who.int/DATA_/IND_DIRECTORY_WIDE"}
                      for x in result["rows"][:5]],
            provider_id="who_xmart", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    def who_xmart_values(self, *, indicator=None, geo=None, year=None, entity_set=None,
                         top=500, skip=0, execution=None, no_cache=None):
        """economy who_xmart_values: the observations of one WHO indicator
        (DATA_/{entity set}; the entity set comes from the directory row's IND_URI_API — when
        several entity sets carry the same indicator name the candidate list is NOT auto-picked;
        geo = an ISO-3 country (translated through REF_GEO_WIDE into the M49 code the value
        tables use) or a raw M49 code; year = the DIM_TIME value (a string, so it is quoted)."""
        self._economy_only("who_xmart_values")
        code = str(indicator or "").strip()
        if not code:
            raise SdkError("usage_error", provider="who_xmart",
                           detail="who_xmart_values requires --indicator (the indicator code, "
                                  "e.g. TB_ppm_enrol_tx_prct — list them with who_xmart_indicators)")
        metas = []
        es = str(entity_set or "").strip().strip("/")
        if not es:
            rows, dir_meta = economy.who_xmart.entity_sets_for_indicator(
                code, cache=self._c._cache,
                no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
            metas.append(dir_meta)
            if not rows:
                raise SdkError("upstream_not_found", provider="who_xmart",
                               detail=f"No WHO xMart indicator named '{code}' — list the catalog "
                                      "with who_xmart_indicators")
            sets = []
            for row in rows:
                uri = row.get("IND_URI_API") or ""
                name = uri.rstrip("/").split("/")[-1]
                if name and name not in sets:
                    sets.append(name)
            if len(sets) > 1:
                raise SdkError("usage_error", provider="who_xmart",
                               detail=f"The indicator '{code}' is published in {len(sets)} entity "
                                      f"sets ({', '.join(sets)}) — pick one explicitly with "
                                      "--entity-set (the candidate list is never auto-picked)")
            es = sets[0]
        geo_value = None
        geo_meta = None
        if geo:
            g = str(geo).strip()
            if g.isdigit():
                geo_value = g
            else:
                m49, geo_rows, geo_meta = economy.who_xmart.m49_for_iso3(
                    g, cache=self._c._cache,
                    no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
                if not m49:
                    raise SdkError("upstream_not_found", provider="who_xmart",
                                   detail=f"No WHO geography row for '{g}' (REF_GEO_WIDE has no "
                                          "such ISO-3 code)")
                geo_value = m49
        odata = [f"IND_CODE eq '{code}'"]
        if year:
            odata.append(f"DIM_TIME eq '{str(year).strip()}'")
        if geo_value:
            odata.append(f"DIM_GEO_CODE_M49 eq '{geo_value}'")
        r = economy.who_xmart.indicator_values_raw(es, filter=" and ".join(odata), top=top,
                                                    skip=skip, cache=self._c._cache,
                                                    no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        metas.append(r["_meta"])
        if geo_meta:
            metas.append(geo_meta)
        result = {k: x for k, x in r.items() if k != "_meta"}
        top_row = (result["rows"] or [None])[0]
        return self._flat_env(
            tool="who_xmart_values",
            input={"indicator": code, "geo": geo, "year": year, "entity_set": es,
                   "top": r["params"]["top"], "skip": r["params"]["skip"]},
            reason=(f"WHO xMart {code} (entity set {es}) — {result['count']} observations"
                    + (f", geo {geo_value}" if geo_value else "")
                    + (f", {year}" if year else "")
                    + (f", top {top_row['DIM_TIME']} {top_row['DIM_GEO_CODE_M49']} = {top_row['VALUE_NUMERIC']}"
                       if top_row else ", zero observations")),
            result=result,
            evidence=[{"quote": f"{x.get('DIM_TIME')} {x.get('DIM_GEO_CODE_M49')} {x.get('DIM_MEMBER_1_CODE') or ''} = {x.get('VALUE_NUMERIC')}".strip(),
                       "url": f"https://xmart-api-public.who.int/DATA_/{es}"}
                      for x in result["rows"][:5]],
            provider_id="who_xmart", metas=metas,
            query={"source": "raw", "upstream": r["params"]},
        )

    # ---------- UN Comtrade (global) ----------

    def un_comtrade_trade(self, *, reporter=None, period=None, partner=None, cmd=None,
                          flow=None, type_code="C", freq_code="A", cl_code="HS",
                          max_records=500, partner2=None, customs=None, mot=None,
                          execution=None, no_cache=None):
        """economy un_comtrade_trade: the UN Comtrade trade mirror (public preview API;
        reporter / partner = an ISO-3 code or the numeric area code — the ISO3 is translated
        through the area reference, whose historical rows and duplicate ISO3 entries make a
        naive map wrong (USA is 842, not 840 or 841); period = 2023 / 202301; cmd = the
        commodity code (a comma list, TOTAL = all goods); flow = X / M / "X,M")."""
        self._economy_only("un_comtrade_trade")
        r = economy.un_comtrade.trade_raw(reporter, period=period, partner=partner, cmd=cmd,
                                          flow=flow, type_code=type_code, freq_code=freq_code,
                                          cl_code=cl_code, max_records=max_records,
                                          partner2=partner2, customs=customs, mot=mot,
                                          cache=self._c._cache,
                                          no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        top = (result["rows"] or [None])[0]
        return self._flat_env(
            tool="un_comtrade_trade",
            input={"reporter": reporter, "period": period, "partner": partner, "cmd": cmd,
                   "flow": flow, "type_code": type_code, "freq_code": freq_code,
                   "cl_code": cl_code, "max_records": max_records},
            reason=(f"UN Comtrade {reporter} × {partner or 'World'} — {period}, "
                    f"cmd {cmd or 'TOTAL'}, flow {flow or 'all'}: {result['count']} rows"
                    + (f", top {top['flow_name']} {top['cmd_code']} = {top['primary_value']} USD"
                       if top else ", zero rows")),
            result=result,
            evidence=[{"quote": f"{x['period']} {x['reporter_iso3']} → {x['partner_iso3']} "
                                f"{x['flow_name']} {x['cmd_code']} = {x['primary_value']} USD",
                       "url": "https://comtradeplus.un.org/"}
                      for x in result["rows"][:5]],
            provider_id="un_comtrade", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    # ---------- ILOSTAT (global) ----------

    def ilo_stat_indicator(self, *, indicator=None, ref_area=None, time_from=None,
                           time_until=None, sex=None, classif=None, source=None,
                           execution=None, no_cache=None):
        """economy ilo_stat_indicator: one ILOSTAT indicator for one country
        (/data/indicator/; indicator = the ILOSTAT code; ref_area = the ISO-3 country — the
        world-wide answer is orders of magnitude bigger, so the country is required;
        time_from / time_until = the year bounds; sex / classif / source = the upstream
        dimension filters)."""
        self._economy_only("ilo_stat_indicator")
        r = economy.ilo_stat.indicator_raw(indicator, ref_area=ref_area, time_from=time_from,
                                           time_until=time_until, sex=sex, classif=classif,
                                           source=source, cache=self._c._cache,
                                           no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        top = (result["rows"] or [None])[0]     # the rows are sorted newest year first
        top_dims = ""
        if top:
            bits = [str(top.get("sex") or ""), str(top.get("classif1") or "")]
            top_dims = " " + " ".join(b for b in bits if b)
        win = ""
        if r["params"].get("time_from") and r["params"].get("time_until"):
            win = f" {r['params']['time_from']}→{r['params']['time_until']}"
        elif r["params"].get("time_from"):
            win = f" from {r['params']['time_from']}"
        elif r["params"].get("time_until"):
            win = f" until {r['params']['time_until']}"
        return self._flat_env(
            tool="ilo_stat_indicator",
            input={"indicator": r["params"]["indicator"], "ref_area": r["params"]["ref_area"],
                   "time_from": time_from, "time_until": time_until, "sex": sex,
                   "classif": classif, "source": source},
            reason=(f"ILOSTAT {r['params']['indicator']} × {r['params']['ref_area']} — "
                    f"{result['count']} observations{win}"
                    + (f", latest {top['time']}{top_dims} = {top['obs_value']}" if top else ", zero observations")),
            result=result,
            evidence=[{"quote": f"{x['time']} {x.get('sex') or ''} {x.get('classif1') or ''} = {x['obs_value']}".strip(),
                       "url": f"https://rshiny.ilo.org/dataexplorer50/?lang=en&id={r['params']['indicator']}"}
                      for x in result["rows"][:5]],
            provider_id="ilo_stat", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    # ---------- IMF SDMX 2.1 (global) ----------

    def imf_sdmx_series(self, *, flow=None, country=None, indicator=None, frequency=None,
                        start=None, end=None, execution=None, no_cache=None):
        """economy imf_sdmx_series: one IMF dataflow series (/external/sdmx/2.1/data/{flow}/
        {COUNTRY.INDICATOR[.FREQUENCY]}, the SDMX 2.1 generic-CSV channel; flow = WEO / GDD /
        CPI …; country AND indicator are both required — the country-only key is the
        multi-megabyte wall; the key shape fits the WEO/GDD/CPI family, NOT UNFCCC whose
        dimensions insert INDUSTRY/GAS_TYPE before the indicator; start / end = the upstream
        startPeriod / endPeriod bounds; OBS_VALUE carries the true value — SCALE is only a
        display hint)."""
        self._economy_only("imf_sdmx_series")
        r = economy.imf_sdmx.sdmx_series_raw(flow, country, indicator, frequency=frequency,
                                             start=start, end=end, cache=self._c._cache,
                                             no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        # the rows are sorted ascending by period — the latest observation is the LAST row
        top = (result["rows"] or [None])[-1]
        win = (f" {r['params']['start']}→{r['params']['end']}"
               if r["params"].get("start") and r["params"].get("end")
               else (f" from {r['params']['start']}" if r["params"].get("start")
                     else (f" until {r['params']['end']}" if r["params"].get("end") else "")))
        return self._flat_env(
            tool="imf_sdmx_series",
            input={"flow": r["params"]["flow"], "country": r["params"]["country"],
                   "indicator": r["params"]["indicator"], "frequency": r["params"]["frequency"],
                   "start": start, "end": end},
            reason=(f"IMF SDMX {r['params']['flow']} {result['key']} — {result['count']} observations{win}"
                    + (f", first {result['rows'][0]['period']}, latest {top['period']} = {top['value']}"
                       if top else ", zero observations")
                    + (f" ({top['series_name']})" if top and top.get("series_name") else "")),
            result=result,
            evidence=[{"quote": f"{x['period']} {x['value']}"
                             + (f" ({', '.join(f'{k}={v}' for k, v in x['dims'].items())})" if x["dims"] else ""),
                       "url": f"https://api.imf.org/external/sdmx/2.1/data/{r['params']['flow']}/{result['key']}"}
                      for x in result["rows"][:5]],
            provider_id="imf_sdmx", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    # ---------- BIS SDMX (global) ----------

    def bis_sdmx_series(self, *, flow=None, key=None, start=None, end=None,
                        execution=None, no_cache=None):
        """economy bis_sdmx_series: one BIS dataflow series (/api/v1/data/{flow}/{key}/all, the
        SDMX 2.1 generic-CSV channel; key = the raw dot-separated series key with at least two
        segments — the segment order is flow-specific: WS_CBPOL FREQ.REF_AREA (M.US), WS_DSR
        FREQ.BORROWERS_CTY.DSR_BORROWERS (Q.US.N), WS_XRU FREQ.REF_AREA.CURRENCY.COLLECTION
        (M.CN.CNY.E); a one-segment key is every area at once — the multi-megabyte wall; a
        wrong key answers 404 with an SDMX error, it is not a block; start / end = the
        upstream startPeriod / endPeriod bounds)."""
        self._economy_only("bis_sdmx_series")
        r = economy.bis.sdmx_series_raw(flow, key, start=start, end=end, cache=self._c._cache,
                                        no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        # the rows are sorted ascending by period — the latest observation is the LAST row
        top = (result["rows"] or [None])[-1]
        win = (f" {r['params']['start']}→{r['params']['end']}"
               if r["params"].get("start") and r["params"].get("end")
               else (f" from {r['params']['start']}" if r["params"].get("start")
                     else (f" until {r['params']['end']}" if r["params"].get("end") else "")))
        return self._flat_env(
            tool="bis_sdmx_series",
            input={"flow": r["params"]["flow"], "key": r["params"]["key"],
                   "start": start, "end": end},
            reason=(f"BIS {r['params']['flow']} {result['key']} — {result['count']} observations{win}"
                    + (f", first {result['rows'][0]['period']}, latest {top['period']} = {top['value']}"
                       if top else ", zero observations")
                    + (f" ({top['title']})" if top and top.get("title") else "")),
            result=result,
            evidence=[{"quote": f"{x['period']} {x['value']}"
                             + (f" ({', '.join(f'{k}={v}' for k, v in x['dims'].items())})" if x["dims"] else ""),
                       "url": f"https://stats.bis.org/api/v1/data/{r['params']['flow']}/{result['key']}/all"}
                      for x in result["rows"][:5]],
            provider_id="bis", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    # ---------- OECD SDMX (global) ----------

    def oecd_sdmx_dataflows(self, *, agency=None, search=None, limit=50, offset=0,
                            execution=None, no_cache=None):
        """economy oecd_sdmx_dataflows: the OECD SDMX dataflow catalogue
        (/public/rest/dataflow/all/all/latest?detail=allstubs — every series family in one
        SDMX-JSON payload, 1,557 dataflows over 52 agencies on probe day; THE FIXED-WINDOW LAW:
        one fixed URL and agency / search / limit / offset are all local filters). Each row's
        flow_ref is the catalog form oecd_sdmx_series --flow takes; the external references
        the catalogue lists (ESTAT, IAEG-SDGs) carry plain ids and are catalogue entries only."""
        self._economy_only("oecd_sdmx_dataflows")
        r = economy.oecd_sdmx.dataflows_raw(agency, search, limit=limit, offset=offset,
                                            cache=self._c._cache,
                                            no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        local = {k: v for k, v in r["params"].items() if k in ("agency", "search") and v}
        top = (result["rows"] or [None])[0]
        return self._flat_env(
            tool="oecd_sdmx_dataflows",
            input={"agency": r["params"]["agency"], "search": r["params"]["search"],
                   "limit": r["params"]["limit"], "offset": r["params"]["offset"]},
            reason=(f"OECD dataflow catalogue — {result['catalogue_count']:,} dataflows in the index over "
                    f"{len(result['agencies'] or {})} agencies"
                    + (f", agency {r['params']['agency']} ({result['agencies'].get(r['params']['agency'])} in the index)"
                       if r["params"]["agency"] and result["agencies"].get(r["params"]["agency"]) else "")
                    + (f", {result['total']} match '{r['params']['search']}'" if r["params"]["search"] else "")
                    + f", showing {result['count']}"
                    + (f" from offset {r['params']['offset']}" if r["params"]["offset"] else "")
                    + (f"; top {top['id']} (v{top['version']}) — {top['name'][:110]}" if top and top["name"]
                       else (f"; top {top['id']} (v{top['version']})" if top else " — zero rows"))),
            result=result,
            evidence=[{"quote": f"{x['id']} (v{x['version']}) = {(x['name'] or '—')[:160]}", "url": x["url"]}
                      for x in result["rows"][:5]],
            provider_id="oecd_sdmx", metas=[r["_meta"]],
            # THE FIXED-WINDOW LAW: nothing rides the wire — the local filters are named as assembled_from
            query=({"source": "assembled", "assembled_from": local, "upstream": {}}
                   if local else {"source": "raw", "upstream": {}}),
        )

    def oecd_sdmx_series(self, *, flow=None, key=None, start=None, end=None,
                         execution=None, no_cache=None):
        """economy oecd_sdmx_series: one OECD dataflow series (/public/rest/data/{flow}/{key}/all,
        the SDMX generic-CSV channel; flow = the CATALOG form agency,DSD@DF[,version] — the
        bare DF spelling answers 404; key = dot-separated with EXACTLY one segment per DSD
        dimension, an empty segment is the wildcard — the segment count is validated against
        the DSD structure before the data call, so the short-key 403 never forms; start / end
        = the upstream startPeriod / endPeriod bounds)."""
        self._economy_only("oecd_sdmx_series")
        r = economy.oecd_sdmx.sdmx_series_raw(flow, key, start=start, end=end,
                                              cache=self._c._cache,
                                              no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        # the rows are sorted ascending by period — the latest observation is the LAST row
        top = (result["rows"] or [None])[-1]
        win = (f" {r['params']['start']}→{r['params']['end']}"
               if r["params"].get("start") and r["params"].get("end")
               else (f" from {r['params']['start']}" if r["params"].get("start")
                     else (f" until {r['params']['end']}" if r["params"].get("end") else "")))
        return self._flat_env(
            tool="oecd_sdmx_series",
            input={"flow": r["params"]["flow"], "key": r["params"]["key"],
                   "start": start, "end": end},
            reason=(f"OECD SDMX {r['params']['flow']} {r['params']['key']} — "
                    f"{result['count']} observations{win}"
                    + (f", first {result['rows'][0]['period']}, latest {top['period']} = {top['value']}"
                       if top else ", zero observations")
                    + (f" ({top['unit_measure']})" if top and top.get("unit_measure") else "")),
            result=result,
            evidence=[{"quote": f"{x['period']} {x['value']}"
                             + (f" ({', '.join(f'{k}={v}' for k, v in x['dims'].items())})" if x["dims"] else "")
                             + (f" [{x['unit_measure']}]" if x.get("unit_measure") else ""),
                       "url": f"https://sdmx.oecd.org/public/rest/data/{r['params']['flow']}/{r['params']['key']}/all"}
                      for x in result["rows"][:5]],
            provider_id="oecd_sdmx", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    # ---------- UNSD SDG (global) ----------

    def unsd_sdg_indicators(self, *, page=1, per_page=50, search=None,
                            execution=None, no_cache=None):
        """economy unsd_sdg_indicators: the UN SDG indicator catalog (/Indicator/List — 251
        indicators over the 17 goals, each row carrying its series codes (713 in total) nested
        inside; the upstream answers the whole catalog in one payload — page / per_page slice
        it locally and search is a LOCAL keyword scan over the whole catalog, never an
        upstream filter)."""
        self._economy_only("unsd_sdg_indicators")
        r = economy.unsd_sdg.indicators_raw(page=page, per_page=per_page, search=search,
                                            cache=self._c._cache,
                                            no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        top = (result["rows"] or [None])[0]
        return self._flat_env(
            tool="unsd_sdg_indicators",
            input={"page": r["params"]["page"], "per_page": r["params"]["per_page"],
                   "search": search},
            reason=(f"UNSD SDG indicator catalog — {result['total']} indicators "
                    + ("match the keyword" if search else "over the 17 goals")
                    + f", {result['count']} on this page"
                    + (f", top {top['code']} (goal {top['goal']}, {top['series_count']} series) = "
                       f"{(top['description'] or '')[:80]}" if top else "")),
            result=result,
            evidence=[{"quote": f"{x['code']} (goal {x['goal']}) — {(x['description'] or '')[:80]}"
                              + f" [{', '.join(x['series_codes'][:3])}{'…' if len(x['series_codes']) > 3 else ''}]",
                       "url": f"https://unstats.un.org/SDGAPI{x['uri']}" if x.get("uri")
                       else "https://unstats.un.org/SDGAPI/v1/sdg/Indicator/List"}
                      for x in result["rows"][:5]],
            provider_id="unsd_sdg", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    def unsd_sdg_series(self, *, series=None, geo=None, time=None, page=1, page_size=100,
                        execution=None, no_cache=None):
        """economy unsd_sdg_series: the observations of ONE SDG series (/Series/Data?
        seriesCode=… — series granularity only: the whole-indicator endpoint is a 3.2M-row
        wall that is never formed; geo = a LOCAL filter over the fetched page matching the
        geoAreaCode or geoAreaName — the upstream `area` parameter is DECORATIVE,
        byte-identical with and without it; time = the upstream timePeriod filter, the one
        upstream filter that works on this endpoint)."""
        self._economy_only("unsd_sdg_series")
        r = economy.unsd_sdg.series_raw(series, geo=geo, time=time, page=page,
                                        page_size=page_size, cache=self._c._cache,
                                        no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        top = (result["rows"] or [None])[0]
        total_bits = (f" of {result['total']:,} total" if result.get("total") is not None else "")
        return self._flat_env(
            tool="unsd_sdg_series",
            input={"series": r["params"]["series"], "geo": geo, "time": r["params"]["time"],
                   "page": r["params"]["page"], "page_size": r["params"]["page_size"]},
            reason=(f"UNSD SDG series {r['params']['series']} — {result['count']} rows on this "
                    f"page{total_bits}"
                    + (f", geo {r['params']['geo']} (local filter)" if r["params"].get("geo") else "")
                    + (f", period {r['params']['time']}" if r["params"].get("time") else "")
                    + (f", top {top['geo_area_name']} {top['period']} = {top['value']}" if top
                       else ", zero rows on this page")),
            result=result,
            evidence=[{"quote": f"{x['geo_area_name']} ({x['geo_area_code']}) {x['period']} = {x['value']}",
                       "url": f"https://unstats.un.org/SDGAPI/v1/sdg/Series/Data?seriesCode={r['params']['series']}"}
                      for x in result["rows"][:5]],
            provider_id="unsd_sdg", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    def bls_series(self, *, series=None, start_year=None, end_year=None,
                   execution=None, no_cache=None):
        """economy bls_series: BLS v2 series observations (POST /publicAPI/v2/timeseries/data/
        — up to 25 series ids over one <= 10-year window on the keyless tier; catalog/
        calculations/annualaverage/aspects are key-gated options and are never sent; a window
        wider than 10 years is refused locally because the upstream clamp keeps the EARLIEST
        ten years (startyear-anchored, pinned 2026-11-03); a bogus id answers 200 and surfaces
        as series_without_data; omitting both years answers the latest ~3 calendar years)."""
        self._economy_only("bls_series")
        r = economy.bls.series_raw(series, start_year=start_year, end_year=end_year,
                                   cache=self._c._cache,
                                   no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        rows = result["rows"]
        top = rows[0] if rows else None
        dead = (f"; {len(result['series_without_data'])} of {len(result['series'])} series "
                f"returned no data ({'; '.join(result['series_without_data'])})"
                if result["series_without_data"] else "")
        return self._flat_env(
            tool="bls_series",
            input={"series": result["series"], "start_year": start_year, "end_year": end_year},
            reason=(f"BLS series {', '.join(result['series'])} — {result['count']} observations"
                    + (f", window {r['params']['startyear']}..{r['params']['endyear']}"
                       if r["params"]["startyear"] else ", latest ~3 years (default window)")
                    + dead
                    + (f"; first {top['series']} {top['year']}-{top['period']} = {top['value']}"
                       if top else ", zero observations")),
            result=result,
            evidence=[{"quote": f"{x['series']} {x['year']}-{x['period']} ({x['period_name']}) = {x['value']}",
                       "url": "https://api.bls.gov/publicAPI/v2/timeseries/data/"}
                      for x in rows[:5]],
            provider_id="bls", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    # —— 0.3.95 E32: EU skills/occupations taxonomy (book-761 class ②; the reference
    #    vocabulary for mapping ATS postings — company greenhouse_jobs/lever_postings) ——

    def esco_search(self, *, text, type="occupation", language="en", limit=20, offset=0,
                    execution=None, no_cache=None):
        """economy esco_search: ESCO taxonomy search (ec.europa.eu/esco/api — NOT
        esco.ec.europa.eu, the new portal domain whose /api/* is a styled HTML 404, THE HOST
        LAW). text matches labels in the requested language; type is SINGULAR from
        occupation|skill|competence (plurals 400 with a body naming no enum; competence is
        accepted-but-empty upstream — total=None honestly); occupation rows carry the
        ISCO-anchored code + broaderOccupation parent URI, skill rows carry NO code and point
        up via broaderHierarchyConcept (ISCED-F) + hasSkillType/hasReuseLevel;
        preferred_label is the multilingual dict verbatim. HAL response; limit/offset paging
        (5 and 20 observed honored live)."""
        self._economy_only("esco_search")
        r = economy.esco.search_raw(text, type=type, language=language, limit=limit,
                                    offset=offset, cache=self._c._cache,
                                    no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        rows = result["rows"]
        top = (rows or [None])[0]
        total = result.get("total")
        return self._flat_env(
            tool="esco_search",
            input={"text": result["text"], "type": result["type"],
                   "language": result["language"], "limit": result["limit"],
                   "offset": result["offset"]},
            reason=(f"ESCO {result['type']} search '{result['text']}' ({result['language']}): "
                    + (f"{total:,} taxonomy node(s)" if isinstance(total, int)
                       else "total=None (the competence shelf answers empty — an upstream "
                            "property, not an error)")
                    + f", {len(rows)} rows from offset {result['offset']}"
                    + (f", top {top.get('title') or '—'}" + (f" [{top.get('code')}]" if top.get("code") else "") if top else "")),
            result=result,
            evidence=[{"quote": f"{x.get('title') or '—'}"
                                + (f" [{x.get('code')}]" if x.get("code") else "")
                                + (f" · hit: {x.get('search_hit')}" if x.get("search_hit") else ""),
                       "url": x.get("detail_url") or "https://ec.europa.eu/esco/api/search"}
                      for x in rows[:5]],
            provider_id="esco", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    # ---------- 0.3.98 E35 booklet-764 economy depth: ABS / CBS / ONS / StatCan ----------

    # ---------- 0.3.104 E38: booklet-769 energy depth (re-probed live 2026-12-09/10,
    # tmp/probe-energy-03104/): AEMO price & demand + NEMweb directory + the Elexon BMRs pair ----------

    def au_aemo_price_demand(self, month, region="NSW1", *, limit=50, offset=0,
                             execution=None, no_cache=None):
        """economy au_aemo_price_demand: AEMO NEM price & demand monthly file per region
        (five columns, one row per settlement interval; archive 2000-01 ->, era drift
        30-minute -> 5-minute)."""
        self._economy_only("au_aemo_price_demand")
        r = economy.au_aemo.price_demand_raw(month, region, limit=limit, offset=offset,
                                              cache=self._c._cache,
                                              no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        rows = result["rows"]
        top = (rows or [None])[0]
        gran = ("5-minute" if result["total"] > 6000 else "30-minute") if result["total"] else "—"
        return self._flat_env(
            tool="au_aemo_price_demand",
            input={"month": result["month"], "region": result["region"], "limit": limit, "offset": offset},
            reason=(f"AEMO NEM price & demand {result['month']} {result['region']}: {result['total']} settlement "
                    f"rows ({gran} granularity; slice {result['count']} from offset {result['offset']})"
                    + (f"; e.g. {top['settlement_date']} demand {top['totaldemand']} MW, RRP {top['rrp']} $/MWh "
                       f"({top['periodtype']})" if top else "")
                    + "; RRP is the market operator's post-event settlement statistic, not an exchange quote; "
                      "settlement_time is naive NEM market time (no zone asserted); AEMO general permission "
                      "(attribution: Australian Energy Market Operator)"),
            result=result,
            evidence=[{"quote": f"{x['settlement_date']}: demand {x['totaldemand']} MW, RRP {x['rrp']} $/MWh "
                                f"({x['periodtype']})",
                       "url": f"https://www.aemo.com.au/aemo/data/nem/priceanddemand/"
                              f"PRICE_AND_DEMAND_{result['month']}_{result['region']}.csv"}
                      for x in rows[:5]],
            provider_id="au_aemo", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    def au_nemweb_current(self, folder=None, *, limit=50, offset=0, execution=None, no_cache=None):
        """economy au_nemweb_current: AEMO NEMweb /Reports/CURRENT/ directory — the 106 report
        families, or one family's entries (IIS listing parsed to rows; bodies ride the batch
        pipeline)."""
        self._economy_only("au_nemweb_current")
        r = economy.au_nemweb.current_raw(folder, limit=limit, offset=offset,
                                          cache=self._c._cache,
                                          no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        rows = result["rows"]
        top = (rows or [None])[0]
        n_dirs = sum(1 for x in rows if x["is_dir"])
        where = f"/Reports/CURRENT/{result['folder']}" if result.get("folder") else "/Reports/CURRENT/"
        return self._flat_env(
            tool="au_nemweb_current",
            input={"folder": folder, "limit": limit, "offset": offset},
            reason=(f"NEMweb {where}: {result['total']} entries (slice {result['count']} from offset "
                    f"{result['offset']}: {n_dirs} folders, {len(rows) - n_dirs} files)"
                    + (f"; e.g. {top['name']}" + (" (folder)" if top["is_dir"] else
                         f" — {top['size_bytes']} B, modified {top['modified']}") if top else "")
                    + "; the report bodies (zipped MMS tables) ride the batch pipeline, this face gives "
                      "coordinates; AEMO general permission (attribution)"),
            result=result,
            evidence=[{"quote": f"{x['name']}" + (" [folder]" if x["is_dir"] else
                                                  f" — {x['size_bytes']} B, {x['modified']}"),
                       "url": x["href"]}
                      for x in rows[:5]],
            provider_id="au_nemweb", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    def elexon_bmrs_dataset(self, dataset, publish_from=None, publish_to=None,
                            settlement_date_from=None, settlement_date_to=None,
                            time_from=None, time_to=None,
                            settlement_period_from=None, settlement_period_to=None,
                            settlement_period=None, fuel_type=None, bm_unit=None, boundary=None,
                            params=None, *, limit=50, offset=0, execution=None, no_cache=None):
        """economy elexon_bmrs_dataset: any of the 84 Elexon BMRs datasets with its
        spec-declared parameters (the dead-param trap walled locally; no-store honoured)."""
        self._economy_only("elexon_bmrs_dataset")
        r = economy.elexon_bmrs.dataset_raw(
            dataset, publish_from=publish_from, publish_to=publish_to,
            settlement_date_from=settlement_date_from, settlement_date_to=settlement_date_to,
            time_from=time_from, time_to=time_to,
            settlement_period_from=settlement_period_from, settlement_period_to=settlement_period_to,
            settlement_period=settlement_period, fuel_type=fuel_type, bm_unit=bm_unit,
            boundary=boundary, params=params, limit=limit, offset=offset)
        result = {k: x for k, x in r.items() if k != "_meta"}
        rows = result["rows"]
        top = (rows or [None])[0]
        sent = result["params"]
        window = (", ".join(f"{k}={v}" for k, v in sent.items()) or
                  "the default window (the current settlement day so far)")
        return self._flat_env(
            tool="elexon_bmrs_dataset",
            input={"dataset": result["dataset"], "publish_from": publish_from, "publish_to": publish_to,
                   "settlement_date_from": settlement_date_from, "settlement_date_to": settlement_date_to,
                   "time_from": time_from, "time_to": time_to,
                   "settlement_period_from": settlement_period_from,
                   "settlement_period_to": settlement_period_to,
                   "settlement_period": settlement_period, "fuel_type": fuel_type,
                   "bm_unit": bm_unit, "boundary": boundary, "params": params,
                   "limit": limit, "offset": offset},
            reason=(f"Elexon BMRs {result['dataset']}"
                    + (f" — {result['summary']}" if result.get("summary")
                       else " (not in the frozen catalogue — passed through unvalidated)")
                    + f": {result['total']} rows (slice {result['count']} from offset {result['offset']}); "
                      f"sent {window}"
                    + (("; first row " + ", ".join(f"{k}={top[k]}" for k in list(top)[:6]))
                       if isinstance(top, dict) and top else "")
                    + ("; an empty answer with a filter may be a silent-enum miss — check fuel/boundary values"
                       if not rows and sent else "")
                    + "; cache-control: no-store honoured (never cached); BSC Open Data Licence "
                      "(attribution: Contains BSC information licensed under the BSC Open Data Licence.)"),
            result=result,
            evidence=[{"quote": ", ".join(f"{k}={x[k]}" for k in list(x)[:6]),
                       "url": f"https://data.elexon.co.uk/bmrs/api/v1/datasets/{result['dataset']}"}
                      for x in rows[:5]],
            provider_id="elexon_bmrs", metas=[r["_meta"]],
            query={"source": "raw", "upstream": sent},
        )

    def elexon_bmrs_datasets(self, search=None, *, limit=50, offset=0, execution=None, no_cache=None):
        """economy elexon_bmrs_datasets: the frozen Elexon BMRs catalogue — 84 dataset keys with
        the upstream's own summaries and declared parameters (offline snapshot of the OpenAPI
        spec, zero network)."""
        self._economy_only("elexon_bmrs_datasets")
        r = economy.elexon_bmrs.catalogue_raw(search, limit=limit, offset=offset)
        result = {k: x for k, x in r.items() if k != "_meta"}
        rows = result["rows"]
        top = (rows or [None])[0]
        return self._flat_env(
            tool="elexon_bmrs_datasets",
            input={"search": search, "limit": limit, "offset": offset},
            reason=(f"Elexon BMRs catalogue (frozen {result['captured']} from the upstream OpenAPI spec): "
                    f"{result['total']} datasets match (slice {result['count']} from offset {result['offset']})"
                    + (f"; e.g. {top['dataset']} — {top['summary']} [{', '.join(top['params']) or 'no parameters'}]"
                       if top else " — zero matches (a legal empty for the search)")
                    + "; every key is queryable through elexon_bmrs_dataset with exactly these parameter names "
                      "(unknown names are silently ignored upstream); BSC Open Data Licence"),
            result=result,
            evidence=[{"quote": f"{x['dataset']} — {x['summary']} [{', '.join(x['params']) or 'no parameters'}]",
                       "url": f"https://data.elexon.co.uk/bmrs/api/v1/datasets/{x['dataset']}"}
                      for x in rows[:5]],
            provider_id="elexon_bmrs",
            # the offline-snapshot lane: no fetch rode the call (the ema_epar universe precedent)
            metas=[], query={"source": "frozen-snapshot", "spec_url": result["spec_url"],
                             "captured": result["captured"]},
        )

    def abs_sdmx(self, *, search=None, limit=50, offset=0, execution=None, no_cache=None):
        """economy abs_sdmx: the ABS (Australia) Data API dataflow catalogue
        (/rest/dataflow/ABS/all/latest?detail=allstubs — every series family in one SDMX-ML
        payload, 1229 rows on probe day; THE HOST LAW: data.api.abs.gov.au is live,
        api.data.abs.gov.au is a dead vhost; THE ROBOTS-4XX LAW: robots.txt 403 = RFC 9309
        no-restrictions). search is a LOCAL substring over id + name; the data itself rides
        the harvest line."""
        self._economy_only("abs_sdmx")
        r = economy.abs.sdmx_dataflows_raw(search, limit=limit, offset=offset,
                                            cache=self._c._cache,
                                            no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        top = (result["rows"] or [None])[0]
        return self._flat_env(
            tool="abs_sdmx",
            input={"search": r["params"]["search"], "limit": r["params"]["limit"],
                   "offset": r["params"]["offset"]},
            reason=(f"ABS dataflow catalogue — {result['total']} flows in the index"
                    + (f", {result['count']} match '{r['params']['search']}'" if r["params"]["search"] else "")
                    + (f", top {top['id']} v{top['version']} — {top['name'][:110]}" if top else ", zero rows")),
            result=result,
            evidence=[{"quote": f"{x['id']} (v{x['version']}) = {x['name'][:160]}", "url": x["url"]}
                      for x in result["rows"][:5]],
            provider_id="abs", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    def cbs_odata(self, *, table=None, rows=0, execution=None, no_cache=None):
        """economy cbs_odata: the CBS (Statistics Netherlands) StatLine OData service.
        rows=0 answers the table card: TableInfos row (title/period/modified/language) +
        the navigation list (TypedDataSet / DataProperties / CategoryGroups + the
        per-dimension code tables). rows>0 answers a $top HEAD SLICE of TypedDataSet —
        THE SKIP LAW: $skip answers upstream 500 on the ODataApi (ODataFeed-only, measured),
        so there is no offset. THE CODED-KEYS LAW: dimension keys ride verbatim
        (Geslacht T001038, Perioden 2007SJ00) — nothing is joined."""
        self._economy_only("cbs_odata")
        r = economy.cbs.odata_table_raw(table, rows=rows, cache=self._c._cache,
                                         no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k not in ("_meta", "_meta_info")}
        info = result.get("info") or {}
        title = info.get("Title") or info.get("ShortTitle") or r["table"]
        if r["params"]["rows"] == 0:
            reason = (f"CBS StatLine {r['table']} — {str(title)[:110]} (modified {info.get('Modified')}, "
                      f"period {info.get('Period')}) — {len(result.get('navigation') or [])} "
                      "navigation members (TypedDataSet / DataProperties / code tables)")
            input_ = {"table": r["table"], "rows": 0}
        else:
            nrows = result.get("rows") or []
            top = (nrows or [None])[0]
            reason = (f"CBS StatLine {r['table']} — {str(title)[:90]} — {result['count']} rows "
                      f"$top head slice ($skip is ODataApi-unsupported upstream, 500)"
                      + (f", first ID {top.get('ID')}" if top else ""))
            input_ = {"table": r["table"], "rows": r["params"]["rows"]}
        metas = [r["_meta"], r["_meta_info"]]
        return self._flat_env(
            tool="cbs_odata", input=input_, reason=reason, result=result,
            evidence=[{"quote": f"{info.get('Title') or r['table']} · {info.get('Period') or '—'}",
                       "url": f"https://opendata.cbs.nl/ODataApi/odata/{r['table']}/TableInfos"}]
                     + [{"quote": f"nav: {x.get('name')}", "url": x.get("url")}
                        for x in (result.get("navigation") or [])[:4]],
            provider_id="cbs", metas=metas,
            query={"source": "raw", "upstream": r["params"]},
        )

    def ons_datasets(self, *, id=None, search=None, limit=100, offset=0,
                     execution=None, no_cache=None):
        """economy ons_datasets: the ONS dataset catalogue (api.beta.ons.gov.uk/v1/datasets).
        THE DEAD-SEARCH LAW: the upstream ?search= is decorative (byte-identical lists,
        measured 2026-12-08) — never sent; the keyword scan is LOCAL over the fetched page.
        THE ONE-PAGE CATALOGUE LAW: 339 datasets on probe day, limit=1000 holds the whole
        catalogue (5000 answers 400). --id answers the detail card verbatim (contacts /
        methodologies / qmi / links.latest_version)."""
        self._economy_only("ons_datasets")
        r = economy.ons.datasets_raw(id, search, limit=limit, offset=offset,
                                      cache=self._c._cache,
                                      no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        if "dataset" in result:
            d = result["dataset"]
            lv = ((d.get("links") or {}).get("latest_version") or {})
            return self._flat_env(
                tool="ons_datasets",
                input={"id": d.get("id")},
                reason=(f"ONS dataset '{d.get('id')}' — {d.get('title')} ({d.get('release_frequency')}, "
                        f"state {d.get('state')}, unit {d.get('unit_of_measure') or '—'}, "
                        f"latest version {lv.get('id') or '—'})"),
                result=result,
                evidence=[{"quote": f"{d.get('id')} = {d.get('title')} — {str(d.get('description') or '')[:160]}",
                           "url": ((d.get("links") or {}).get("self") or {}).get("href")
                                  or "https://api.beta.ons.gov.uk/v1/datasets"}],
                provider_id="ons", metas=[r["_meta"]],
                query={"source": "raw", "upstream": r["params"]},
            )
        rows = result["rows"]
        top = (rows or [None])[0]
        return self._flat_env(
            tool="ons_datasets",
            input={"search": r["params"]["search"], "limit": r["params"]["limit"],
                   "offset": r["params"]["offset"]},
            reason=(f"ONS catalogue — {result['total']} datasets total, {result['page_count']} on this "
                    f"upstream page, {len(rows)} match '{r['params']['search']}' locally"
                    + (f", top {top['id']} — {str(top.get('title'))[:90]}" if top
                       else " (no match on this page — widen the scan or walk --offset)")),
            result=result,
            evidence=[{"quote": f"{x['id']} = {x.get('title')} ({x.get('release_frequency') or '—'})",
                       "url": f"https://api.beta.ons.gov.uk/v1/datasets/{x['id']}"}
                      for x in rows[:5]],
            provider_id="ons", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    def statcan_tables(self, *, table=None, rows=20, execution=None, no_cache=None):
        """economy statcan_tables: the Statistics Canada table bundle
        (www150.statcan.gc.ca/n1/tbl/csv/{table}-eng.zip, parsed in memory). THE ZIP-ONLY
        LAW: the wildcard robots group bans /*.csv$ /*.txt$ but NOT .zip — only the -eng.zip
        URL is ever formed. THE STREAM LAW: the data member can reach 1.18GB and is streamed
        (head slice only, row total never claimed). The answer carries the full metadata card
        (cube / dimensions / member counts + sample / symbol legend / survey / subjects) plus
        the data head slice; bulk rides the harvest line."""
        self._economy_only("statcan_tables")
        r = economy.statcan.table_raw(table, rows=rows, cache=self._c._cache,
                                       no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        meta = result.get("meta") or {}
        cube = meta.get("cube") or {}
        data = result.get("data") or {}
        mb = (data.get("uncompressed_bytes") or 0) / 1e6
        heavy = " — THE 1.18GB-class member: head slice only, bulk rides the harvest line" if mb > 100 else ""
        title = cube.get("Cube Title") or r["table"]
        top = ((data.get("rows") or [None])[0])
        zip_url = cube.get("URL") or f"https://www150.statcan.gc.ca/n1/tbl/csv/{r['table']}-eng.zip"
        return self._flat_env(
            tool="statcan_tables",
            input={"table": r["table"], "rows": r["params"]["rows"]},
            reason=(f"StatCan {r['table']} — {str(title)[:110]} (CANSIM {cube.get('CANSIM Id') or '—'}, "
                    f"{cube.get('Frequency') or '—'}, {cube.get('Start Reference Period') or '—'}.."
                    f"{cube.get('End Reference Period') or '—'}, archive {cube.get('Archive Status') or '—'}) — "
                    f"{len(meta.get('dimensions') or [])} dimensions, {meta.get('members_total')} members, "
                    f"zip {result['zip_bytes']/1e6:.1f}MB, data member {mb:.0f}MB{heavy}"
                    + (f", head slice {data.get('rows_returned')} rows" if data.get("rows_returned") else "")),
            result=result,
            evidence=[{"quote": f"{cube.get('Cube Title') or r['table']} · {cube.get('CANSIM Id') or '—'} · "
                                f"{cube.get('Archive Status') or '—'}",
                       "url": zip_url},
                      {"quote": "dimensions: " + ", ".join(str(d.get("name")) for d in (meta.get("dimensions") or [])),
                       "url": zip_url}]
                     + [{"quote": f"{x.get('REF_DATE')} {x.get('GEO') or ''} = {x.get('VALUE')}",
                         "url": zip_url}
                        for x in (data.get("rows") or [])[:3]],
            provider_id="statcan", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

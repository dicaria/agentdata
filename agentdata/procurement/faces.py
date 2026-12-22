"""procurement faces — flat face-method mixin (0.3.0 seventh package, born flat).

Mixes into the root _Domain (assembled via MRO, see client.py); discipline: no __init__,
depend only on root internals (_flat_env/_c/_request…), method names globally unique across
domains (a collision would shadow another domain's face).
"""
from . import ca_opencanada, fi_hilma, fr_boamp, gb_cf, ny_open_data, br_pncp, co_secop, no_doffin, ungm, wb_proc
from ..errors import SdkError


class ProcurementFaces:
    def _pr_only(self, tool: str):
        if self.name != "procurement":
            raise SdkError("usage_error", detail=f"{tool} is a procurement-domain capability (not available on the {self.name} domain)")

    def ca_opencanada_ckan(self, q=None, *, organization=None, sort="relevance", limit=20, offset=0,
                           execution=None, no_cache=None):
        """procurement ca_opencanada_ckan: the Government of Canada open-data catalogue's procurement
        dataset families (open.canada.ca CKAN package_search; q / organization / sort / limit / offset).
        Rows = one dataset each: publisher, licence (Open Government Licence - Canada) and its
        resource files with URLs. THE CATALOGUE-IS-THE-FACE LAW: the files are listed and never read
        (the live CanadaBuys CSVs sit behind a wildcard robots disallow). The host asks for
        Crawl-delay 20 — the SDK sends one request every 20 seconds."""
        self._pr_only("ca_opencanada_ckan")
        r = ca_opencanada.search_raw(q, organization=organization, sort=sort, limit=limit, offset=offset,
                                    cache=self._c._cache, no_cache=no_cache if no_cache is not None else self._c.no_cache)
        res = {k: v for k, v in r.items() if k != "_meta"}
        rows = res["rows"]
        total = res.get("total")
        total_str = f"{total:,}" if isinstance(total, int) else "count not echoed"
        p = res["params"]
        scope = f", publisher {p['organization']}" if p.get("organization") else ""
        if rows:
            tops = "; ".join(f"{x['title']} ({x['num_resources']} files)" for x in rows[:3])
            reason = (f"Canada open-data catalogue ({p['q']!r}{scope}): {total_str} datasets, offset {res['offset']} "
                      f"returned {len(rows)} — {tops}; every package declares {rows[0].get('license_title') or 'its licence'}; "
                      f"the files are listed with their URLs and never read (Crawl-delay 20 paces this host)")
        else:
            reason = (f"Canada open-data catalogue ({p['q']!r}{scope}): 0 datasets — a narrower catalogue search "
                      f"is the move (total {total_str})")
        ev = [{"quote": f"{x['title']} — {x.get('organization_name') or '—'} — {x.get('num_resources')} files — "
                        f"{', '.join(sorted({str(y.get('format')) for y in x.get('resources') or [] if y.get('format')})) or '—'}",
               "url": f"https://open.canada.ca/data/en/dataset/{x.get('id')}"}
              for x in rows[:3]]
        return self._flat_env(tool="ca_opencanada_ckan",
                              input={"q": q, "organization": organization, "sort": sort,
                                     "limit": limit, "offset": offset},
                              reason=reason, result=res, evidence=ev, provider_id="ca_opencanada",
                              metas=[r["_meta"]],
                              query={"source": "raw", "upstream": r["params"]})

    def br_pncp_contracts(self, data_inicial, data_final, *, pagina=1, cnpj_orgao=None,
                       execution=None, no_cache=None):
        """procurement br_pncp_contracts: Brazil national procurement contract window
        (PNCP /api/consulta/v1/contratos; data_inicial/data_final/pagina mirrored verbatim,
        cnpj_orgao optional buyer filter — pinned by the SpringDoc spec).
        Rows = buyer CNPJ × supplier CNPJ bilateral + the four amount columns; PF supplier rows
        are masked per the PII red line."""
        self._pr_only("br_pncp_contracts")
        r = br_pncp.contracts_raw(data_inicial, data_final, pagina=pagina, cnpj_orgao=cnpj_orgao,
                               cache=self._c._cache, no_cache=no_cache if no_cache is not None else self._c.no_cache)
        res = {k: v for k, v in r.items() if k != "_meta"}
        rows = res["rows"]
        n_masked = sum(1 for x in rows if x.get("fornecedorMascarado"))
        org = rows[0]["orgaoEntidade"] if rows else {}
        w = f"{r['params']['dataInicial']}–{r['params']['dataFinal']}"
        if rows:
            reason = (f"PNCP contract window {w}: {res['total']:,} contracts in the window over "
                      f"{res['total_paginas']} pages (500 rows/page), page {pagina} returned {len(rows)} rows "
                      f"(sample buyer {org.get('razaoSocial') or '—'}) — buyer × supplier CNPJ joins straight onto the RFB register"
                      + (f"; {n_masked} PF (individual) supplier rows masked per the PII red line" if n_masked else ""))
        else:
            reason = f"PNCP contract window {w}: page {pagina} returned 0 rows — an empty window or an out-of-range page is a legitimate answer (total={res['total']})"
        ev = [{"quote": f"{x['numeroControlePNCP']} — {x['orgaoEntidade'].get('razaoSocial') or '—'} × "
                        f"{x.get('nomeRazaoSocialFornecedor') or '(PF masked)'} — "
                        f"{x.get('valorGlobal')} BRL",
               "url": "https://pncp.gov.br/api/consulta/v1/contratos"}
              for x in rows[:3] if x.get("numeroControlePNCP")]
        return self._flat_env(tool="br_pncp_contracts",
                              input={"data_inicial": data_inicial, "data_final": data_final,
                                     "pagina": pagina, "cnpj_orgao": cnpj_orgao},
                              reason=reason, result=res, evidence=ev, provider_id="br_pncp",
                              metas=[r["_meta"]],
                              query={"source": "raw", "upstream": r["params"]})

    def co_secop_contracts(self, where=None, *, limit=20, offset=0, order=None,
                        execution=None, no_cache=None):
        """procurement co_secop_contracts: Colombia SECOP II electronic contracts (datos.gov.co
        Socrata jbjy-vk9h; where→$where raw SoQL verbatim channel, limit/offset/order mirrored
        by the same names). 5.66M contracts corpus-wide; rows = buyer NIT × supplier NIT
        bilateral + the amount family; personal-document supplier rows are masked per the PII
        red line."""
        self._pr_only("co_secop_contracts")
        r = co_secop.contracts_raw(where, limit=limit, offset=offset, order=order,
                                cache=self._c._cache, no_cache=no_cache if no_cache is not None else self._c.no_cache)
        res = {k: v for k, v in r.items() if k != "_meta"}
        rows = res["rows"]
        n_masked = sum(1 for x in rows if x.get("proveedorMascarado"))
        if rows:
            reason = (f"SECOP II electronic contracts: {len(rows)} rows returned (from offset={offset}; "
                      f"Socrata sends no total echo) — buyer NIT × supplier NIT joins straight onto "
                      f"the RUES register (sample {rows[0].get('nombre_entidad') or '—'})"
                      + (f"; {n_masked} personal-document (CC etc.) supplier rows masked per the PII red line" if n_masked else ""))
        else:
            reason = "SECOP II: 0 rows — either the where filter has no match or offset is past the end; both are legitimate answers (not errors)"
        ev = [{"quote": f"{x.get('id_contrato')} — {x.get('nombre_entidad') or '—'} × "
                        f"{x.get('proveedor_adjudicado') or '(personal masked)'} — "
                        f"{x.get('valor_del_contrato')} COP",
               "url": "https://datos.gov.co/resource/jbjy-vk9h.json"}
              for x in rows[:3] if x.get("id_contrato")]
        return self._flat_env(tool="co_secop_contracts",
                              input={"where": where, "limit": limit, "offset": offset, "order": order},
                              reason=reason, result=res, evidence=ev, provider_id="co_secop",
                              metas=[r["_meta"]],
                              query={"source": "raw", "upstream": r["params"]})

    def fi_hilma_notices(self, search=None, *, kind=None, buyer_id=None, small=False, framework=False,
                         national=False, eu=False, min_value=None, published_from=None, published_to=None,
                         deadline_from=None, sort="published_desc", full=False, limit=20, offset=0,
                         execution=None, no_cache=None):
        """procurement fi_hilma_notices: Hilma, Finland's public procurement notices
        (hankintailmoitukset.fi search proxy — an Azure Search index behind an OData front:
        search= / $filter / $skip / $orderby / $select). 165,441 notices; kind / buyer_id /
        date-window / value filters are the upstream's own; award rows name the winners (name +
        Finnish Business ID); the buyer's business id joins onto the BIS register."""
        self._pr_only("fi_hilma_notices")
        r = fi_hilma.search_raw(search, kind=kind, buyer_id=buyer_id, small=small, framework=framework,
                                national=national, eu=eu, min_value=min_value, published_from=published_from,
                                published_to=published_to, deadline_from=deadline_from, sort=sort, full=full,
                                limit=limit, offset=offset, cache=self._c._cache,
                                no_cache=no_cache if no_cache is not None else self._c.no_cache)
        res = {k: v for k, v in r.items() if k != "_meta"}
        rows = res["rows"]
        total = res.get("total")
        total_str = f"{total:,}" if isinstance(total, int) else "count not echoed"
        p = res["params"]
        bits = []
        if p.get("search"):
            bits.append(f"search '{p['search']}'")
        if p.get("kinds"):
            bits.append("kinds " + ", ".join(p["kinds"]))
        if p.get("buyer_id"):
            bits.append(f"buyer {p['buyer_id']}")
        if p.get("published_from") or p.get("published_to"):
            bits.append(f"published {p.get('published_from') or '…'}..{p.get('published_to') or '…'}")
        if p.get("deadline_from"):
            bits.append(f"deadline from {p['deadline_from']}")
        for flag, word in (("small", "small-value"), ("framework", "framework agreements"), ("national", "national procedure"), ("eu", "EU procedure")):
            if p.get(flag):
                bits.append(word)
        scope = f" ({'; '.join(bits)})" if bits else ""
        n_winners = sum(len(x.get("winners") or []) for x in rows)
        if rows:
            top = rows[0]
            who = top.get("buyer") or "—"
            what = (top.get("title_fi") or top.get("title_en") or top.get("title_sv") or "—")[:70]
            reason = (f"Hilma notices{scope}: {total_str} notices in the corpus, offset {res['offset']} returned "
                      f"{len(rows)} rows — e.g. {top.get('id')} '{what}' ({who}"
                      + (f", business id {top['buyer_id']}" if top.get("buyer_id") else "") + ")"
                      + (f"; this page names {n_winners} winners (name + business id parsed from the award string)" if n_winners else "")
                      + ("; rows carry descriptions, lots and the strategic flags" if full else
                         "; rows carry the identity projection — --full adds descriptions, lots and strategic flags"))
        else:
            reason = (f"Hilma notices{scope}: 0 rows — no notice matches these filters at this offset "
                      f"(a legitimate answer; total {total_str})")
        ev = [{"quote": f"{x.get('id')} — {(x.get('title_fi') or x.get('title_en') or '—')[:80]} — "
                        f"{x.get('buyer') or '—'}"
                        + (f" → {' / '.join(w['name'] for w in x['winners'][:2])}" if x.get("winners") else ""),
               "url": "https://www.hankintailmoitukset.fi/search/eformnotices"}
              for x in rows[:3]]
        return self._flat_env(tool="fi_hilma_notices",
                              input={"search": search, "kind": kind, "buyer_id": buyer_id, "small": small,
                                     "framework": framework, "national": national, "eu": eu,
                                     "min_value": min_value, "published_from": published_from,
                                     "published_to": published_to, "deadline_from": deadline_from,
                                     "sort": sort, "full": full, "limit": limit, "offset": offset},
                              reason=reason, result=res, evidence=ev, provider_id="fi_hilma",
                              metas=[r["_meta"]],
                              query={"source": "raw", "upstream": r["params"]})

    def fr_boamp_counts(self, by="departement", *, departement=None, published_from=None,
                        published_to=None, buyer=None, awards_only=False, limit=100, offset=0,
                        execution=None, no_cache=None):
        """procurement fr_boamp_counts: notice counts for BOAMP (France's procurement bulletin) per
        value of one field — departement / nature / famille / etat / perimetre / contract_type /
        procedure / buyer / winner — on the publisher's documented OpenDataSoft API (group_by +
        count(*), ordered by count). Rides the human-use API exception (robots disallows /api/ for
        crawlers; the publisher registers this API as the official 'API BOAMP' on data.gouv.fr)."""
        self._pr_only("fr_boamp_counts")
        r = fr_boamp.counts_raw(by, departement=departement, published_from=published_from,
                                published_to=published_to, buyer=buyer, awards_only=awards_only,
                                limit=limit, offset=offset, cache=self._c._cache,
                                no_cache=no_cache if no_cache is not None else self._c.no_cache)
        res = {k: v for k, v in r.items() if k != "_meta"}
        groups = res["groups"]
        total = res.get("total")
        total_str = f"{total:,}" if isinstance(total, int) else "count not echoed"
        p = res["params"]
        scope = []
        if p.get("published_from") or p.get("published_to"):
            scope.append(f"published {p.get('published_from') or '…'}..{p.get('published_to') or '…'}")
        if p.get("departement"):
            scope.append("departements " + " ".join(p["departement"]))
        if p.get("buyer"):
            scope.append(f"buyer contains '{p['buyer']}'")
        if p.get("awards_only"):
            scope.append("award notices only")
        tail = f" ({'; '.join(scope)})" if scope else ""
        if groups:
            top = "; ".join(f"{g.get('value') or '(none)'} {g.get('count'):,}" for g in groups[:4] if isinstance(g.get("count"), int))
            reason = (f"BOAMP notice counts by {res['by']}{tail}: {total_str} values, offset {res['offset']} returned "
                      f"{len(groups)} — top {top}")
        else:
            reason = f"BOAMP notice counts by {res['by']}{tail}: 0 values — no notice matches the filters (a legitimate answer)"
        ev = [{"quote": f"{res['by']} = {g.get('value') or '(none)'} — {g.get('count'):,} notices" if isinstance(g.get("count"), int)
                        else f"{res['by']} = {g.get('value')}", "url": "https://www.boamp.fr/"}
              for g in groups[:3]]
        return self._flat_env(tool="fr_boamp_counts",
                              input={"by": by, "departement": departement, "published_from": published_from,
                                     "published_to": published_to, "buyer": buyer, "awards_only": awards_only,
                                     "limit": limit, "offset": offset},
                              reason=reason, result=res, evidence=ev, provider_id="fr_boamp",
                              metas=[r["_meta"]],
                              query={"source": "raw", "upstream": r["params"]})

    def fr_boamp_ods(self, q=None, *, buyer=None, winner=None, departement=None, famille=None, nature=None,
                     published_from=None, published_to=None, deadline_from=None, awards_only=False,
                     sort="published_desc", limit=20, offset=0, execution=None, no_cache=None):
        """procurement fr_boamp_ods: BOAMP, France's procurement bulletin, through the publisher's
        documented OpenDataSoft API (1,736,791 notices): --q searches the notice object, --buyer /
        --winner match the buyer and the awarded suppliers, --departement / --famille / --nature and
        the date windows narrow the corpus; a 23-field projection is always sent — the notice form
        with its named contact points is never requested. --departement takes INSEE codes (01-95,
        2A / 2B, 971-988): departments below 10 are sent in both spellings because the register
        stores them without the leading zero. Rides the human-use API exception."""
        self._pr_only("fr_boamp_ods")
        r = fr_boamp.records_raw(q, buyer=buyer, winner=winner, departement=departement, famille=famille,
                                nature=nature, published_from=published_from, published_to=published_to,
                                deadline_from=deadline_from, awards_only=awards_only, sort=sort, limit=limit,
                                offset=offset, cache=self._c._cache,
                                no_cache=no_cache if no_cache is not None else self._c.no_cache)
        res = {k: v for k, v in r.items() if k != "_meta"}
        rows = res["rows"]
        total = res.get("total")
        total_str = f"{total:,}" if isinstance(total, int) else "count not echoed"
        p = res["params"]
        bits = []
        if p.get("q"):
            bits.append(f"object text '{p['q']}'")
        if p.get("buyer"):
            bits.append(f"buyer contains '{p['buyer']}'")
        if p.get("winner"):
            bits.append(f"winner contains '{p['winner']}'")
        if p.get("departement"):
            bits.append("departements " + " ".join(p["departement"]))
        if p.get("famille"):
            bits.append("famille " + " ".join(p["famille"]))
        if p.get("nature"):
            bits.append("nature " + " ".join(p["nature"]))
        if p.get("published_from") or p.get("published_to"):
            bits.append(f"published {p.get('published_from') or '…'}..{p.get('published_to') or '…'}")
        if p.get("deadline_from"):
            bits.append(f"deadline from {p['deadline_from']}")
        if p.get("awards_only"):
            bits.append("award notices naming a winner")
        scope = f" ({'; '.join(bits)})" if bits else ""
        if rows:
            top = rows[0]
            who = f"{top.get('buyer') or '—'}"
            if top.get("winners"):
                who += f" → {' / '.join(top['winners'][:2])}"
            deps = " ".join(top.get("departements") or []) or "—"
            reason = (f"BOAMP notices{scope}: {total_str} notices match, offset {res['offset']} returned {len(rows)} rows — "
                      f"e.g. {top.get('idweb')} '{(top.get('objet') or '')[:70]}' ({who}, {top.get('nature_label') or '—'}, "
                      f"{deps}); BOAMP carries no contract-value field")
        else:
            reason = (f"BOAMP notices{scope}: 0 rows — no notice matches these filters at this offset "
                      f"(a legitimate answer; total {total_str})")
        ev = [{"quote": f"{x.get('idweb')} — {(x.get('objet') or '—')[:80]} — {x.get('buyer') or '—'}"
                        + (f" → {' / '.join(x['winners'][:2])}" if x.get("winners") else ""),
               "url": x.get("notice_url") or "https://www.boamp.fr/"}
              for x in rows[:3]]
        return self._flat_env(tool="fr_boamp_ods",
                              input={"q": q, "buyer": buyer, "winner": winner, "departement": departement,
                                     "famille": famille, "nature": nature, "published_from": published_from,
                                     "published_to": published_to, "deadline_from": deadline_from,
                                     "awards_only": awards_only, "sort": sort, "limit": limit, "offset": offset},
                              reason=reason, result=res, evidence=ev, provider_id="fr_boamp",
                              metas=[r["_meta"]],
                              query={"source": "raw", "upstream": r["params"]})

    # —— 0.3.117 E51: UK Contracts Finder (booklets 763 + 791's queue) — three faces, lexicographic slot ——

    def gb_cf_notice(self, id=None, *, execution=None, no_cache=None):
        """procurement gb_cf_notice: one published notice of Contracts Finder, the UK's national
        procurement register (the Cabinet Office; keyless; the API's v2 detail lane): the whole
        notice — buyer, status, dates, value, CPV codes, regions — plus every award with the
        winner's name and its Companies House number (awards[].referenceType COMPANIES_HOUSE).
        A tender-stage notice answers no awards; an unknown GUID answers not-found (the
        upstream's HTTP 400 NotFound). The buyer's named contact and the publishing officers'
        email addresses are not returned. Take the id from a gb_cf_notices row. OGL v3.0."""
        self._pr_only("gb_cf_notice")
        r = gb_cf.notice_raw(id, cache=self._c._cache,
                             no_cache=no_cache if no_cache is not None else self._c.no_cache)
        res = {k: v for k, v in r.items() if k != "_meta"}
        n = res["notice"]
        awards = n.get("awards") or []
        winners = sorted({(a.get("supplier"), a.get("ch_number")) for a in awards if a.get("supplier")})
        head = (f"Contracts Finder notice {n.get('identifier') or n['id']}: {n.get('status')} — buyer "
                f"{n.get('buyer') or '—'}")
        value = n.get("value") or {}
        tail = f", {value['low']:,} GBP" if value.get("low") is not None else ""
        if awards:
            reason = (f"{head}, {len(awards)} award(s) — {sum(1 for a in awards if a.get('ch_number'))} with a "
                      f"Companies House number: "
                      + "; ".join(f"{s} (CH {c})" if c else s for s, c in winners[:3]) + tail)
        else:
            reason = f"{head}, no awards on this notice (a pre-award stage), deadline {n.get('deadline') or '—'}{tail}"
        ev = [{"quote": f"{n.get('title')}", "url": n.get("url")}]
        ev += [{"quote": f"award to {a.get('supplier')}"
                       + (f" — Companies House {a.get('ch_number')}" if a.get("ch_number") else ""),
                "url": n.get("url")} for a in awards[:2]]
        return self._flat_env(tool="gb_cf_notice",
                              input={"id": r["id"]},
                              reason=reason, result=res, evidence=ev, provider_id="gb_cf",
                              metas=[r["_meta"]],
                              query={"source": "raw", "upstream": r["params"]})

    def gb_cf_notices(self, keywords=None, *, stage=None, page=1, limit=20,
                      execution=None, no_cache=None):
        """procurement gb_cf_notices: Contracts Finder, the UK's national procurement register
        (the Cabinet Office; keyless), through the site's own keyword search — its session flow
        replayed statelessly (a single-use form token + the session cookie; the criteria ride the
        POST and only the page number rides the GET). Keywords are required and take the site's
        own grammar verbatim (space = OR, `+` = AND, quotes = phrase) across titles, descriptions,
        buyers AND suppliers; --stage narrows to early_engagement / future_opportunity /
        opportunity (the default three) or awarded (opt-in: the award notices with their values);
        20 rows per page. A second identical call is served from a 15-minute cache with zero
        network work. OGL v3.0."""
        self._pr_only("gb_cf_notices")
        r = gb_cf.notices_raw(keywords, stage=stage, page=page, limit=limit, cache=self._c._cache,
                              no_cache=no_cache if no_cache is not None else self._c.no_cache)
        res = {k: v for k, v in r.items() if k != "_meta"}
        rows = res["rows"]
        p = res["params"]
        scope = ", ".join(p.get("stage") or [])
        total = res["total"]
        tstr = f"{total:,}" if isinstance(total, int) else "count not echoed"
        if rows:
            s = rows[0]
            reason = (f"Contracts Finder search {p['keywords']!r} ({scope}): {tstr} notices over "
                      f"{res['pages']} page(s) of {res['page_size']}, page {res['page']} returned "
                      f"{res['count']} — e.g. {s.get('title') or '—'} ({s.get('buyer') or '—'}, "
                      f"{s.get('stage') or '—'}, {s.get('value') or 'no value given'})")
        elif total:
            reason = (f"Contracts Finder search {p['keywords']!r} ({scope}): {tstr} notices but page "
                      f"{res['page']} is past the last page ({res['pages']}) — a legitimate empty answer")
        else:
            reason = (f"Contracts Finder search {p['keywords']!r} ({scope}): 0 notices — the keyword grammar is "
                      f"term-based (space = OR, `+` = AND, quotes = phrase); a narrower or plainer term is the move")
        ev = [{"quote": f"{x.get('title') or '—'} — {x.get('buyer') or '—'} — {x.get('stage') or '—'}"
                       + (f" — {x.get('value')}" if x.get("value") else ""),
               "url": x.get("url")} for x in rows[:3]]
        return self._flat_env(tool="gb_cf_notices",
                              input={"keywords": keywords, "stage": stage, "page": page, "limit": limit},
                              reason=reason, result=res, evidence=ev, provider_id="gb_cf",
                              metas=r["_meta"],
                              query={"source": "raw", "upstream": p})

    def gb_cf_ocds_releases(self, published_from=None, published_to=None, *, stage=None, limit=100,
                            cursor=None, execution=None, no_cache=None):
        """procurement gb_cf_ocds_releases: Contracts Finder's OCDS 1.1 releases package
        (the Cabinet Office; keyless): every release published inside a UTC window — tender,
        award, awardUpdate, planning — flattened to one row per release with the buyer, the
        parties (a supplier party id GB-COH-<n> read into ch_number), the awards and their
        suppliers. 1–100 releases per call, newest first; walk a window with the returned
        next_cursor (feed it back verbatim). The upstream publishes no total — page until
        next_cursor is null. OGL v3.0."""
        self._pr_only("gb_cf_ocds_releases")
        r = gb_cf.ocds_releases_raw(published_from, published_to, stage=stage, limit=limit, cursor=cursor,
                                    cache=self._c._cache,
                                    no_cache=no_cache if no_cache is not None else self._c.no_cache)
        res = {k: v for k, v in r.items() if k != "_meta"}
        rows = res["rows"]
        p = res["params"]
        window = f"{p.get('publishedFrom') or '…'} → {p.get('publishedTo') or '…'}"
        n_ch = sum(1 for x in rows for a in x["awards"] for s in a["suppliers"] if s.get("ch_number"))
        tags = {}
        for x in rows:
            for t in x["tags"]:
                tags[t] = tags.get(t, 0) + 1
        if rows:
            reason = (f"Contracts Finder OCDS releases {window}"
                      + (f" [{p['stages']}]" if p.get("stages") else "")
                      + f": {len(rows)} releases (tags {tags}), {n_ch} supplier link(s) carrying a Companies "
                        f"House number — e.g. {(rows[0]['tender'] or {}).get('title') or '—'} "
                        f"({(rows[0]['buyer'] or {}).get('name') or '—'}); "
                      + ("more pages follow (next_cursor)" if res.get("next_cursor") else "last page"))
        else:
            reason = (f"Contracts Finder OCDS releases {window}: 0 releases — an empty window is a legitimate "
                      f"answer (the register publishes in UK working hours; a weekend window is empty)")
        ev = [{"quote": f"{(x['tender'] or {}).get('title') or '—'} — {(x['buyer'] or {}).get('name') or '—'} — "
                        f"{','.join(x['tags'])}",
               "url": f"{gb_cf.provider['baseUrl']}/notice/{(x['release_id'] or '').rsplit('-', 1)[0]}"} for x in rows[:3]]
        return self._flat_env(tool="gb_cf_ocds_releases",
                              input={"published_from": published_from, "published_to": published_to,
                                     "stage": stage, "limit": limit, "cursor": cursor},
                              reason=reason, result=res, evidence=ev, provider_id="gb_cf",
                              metas=[r["_meta"]],
                              query={"source": "raw", "upstream": p})

    def no_doffin_notice(self, id=None, *, execution=None, no_cache=None):
        """procurement no_doffin_notice: one DOFFIN notice (Norway's national procurement register):
        the card carries what a search row has not — awarded (the winners), tenders_received, ted_id,
        the CPV code family and lots_number. Take the id from a no_doffin_search row; an unknown id
        answers not-found. The structured e-form with the buyer's named contact points is not returned."""
        self._pr_only("no_doffin_notice")
        r = no_doffin.notice_raw(id, cache=self._c._cache,
                                no_cache=no_cache if no_cache is not None else self._c.no_cache)
        res = {k: x for k, x in r.items() if k != "_meta"}
        card = res["card"]
        reason = (f"DOFFIN notice {res['id']} — {(card.get('heading') or '—')[:90]}: "
                  f"{' / '.join(x.get('name') or '—' for x in (card.get('buyer') or [])[:2]) or 'buyer not named'}"
                  + (f" → awarded to {' / '.join(card['awarded'][:3])}" if card.get("awarded") else " (no winner named)")
                  + (f", {len(card['awarded'])} winners" if len(card.get("awarded") or []) > 3 else "")
                  + (f"; tenders received {', '.join(str(t.get('total')) + ' ' + str(t.get('type')) for t in card['tenders_received'])}" if card.get("tenders_received") else "")
                  + (f"; TED {card['ted_id']}" if card.get("ted_id") else "")
                  + (f"; {len(card['cpv'].get('direct') or [])} direct CPV codes" if (card.get("cpv") or {}).get("direct") else "")
                  + (f"; lots {card['lots_number']}" if card.get("lots_number") else "")
                  + (f"; published {card['published']}" if card.get("published") else ""))
        return self._flat_env(tool="no_doffin_notice",
                              input={"id": id}, reason=reason, result=res,
                              evidence=[{"quote": f"{res['id']} — {(card.get('heading') or '—')[:120]}"
                                        + (f" → {' / '.join(card['awarded'][:2])}" if card.get("awarded") else ""),
                                        "url": f"https://api.doffin.no/webclient/api/v2/notices-api/notices/{res['id']}"}],
                              provider_id="no_doffin", metas=[r["_meta"]],
                              query={"source": "raw", "upstream": r["params"]})

    def no_doffin_search(self, search=None, *, page=1, limit=20, sort="relevance", status=None,
                         notice_type=None, contract_nature=None, strategic=None, cpv=None, location=None,
                         buyer_id=None, published_from=None, published_to=None, full=False,
                         execution=None, no_cache=None):
        """procurement no_doffin_search: DOFFIN, Norway's national procurement register (162,832
        notices), through the search API its own web application calls: --search is the register's
        full-text search, the facet filters and the published-date window are its own, --sort orders
        by relevance / publication date / deadline / estimated value. THE THOUSAND-HIT CAP: page x
        limit must stay inside the register's 1,000-hit accessible window (walled before the wire)."""
        self._pr_only("no_doffin_search")
        r = no_doffin.search_raw(search, page=page, limit=limit, sort=sort, status=status,
                                 notice_type=notice_type, contract_nature=contract_nature, strategic=strategic,
                                 cpv=cpv, location=location, buyer_id=buyer_id,
                                 published_from=published_from, published_to=published_to, full=full,
                                 cache=self._c._cache,
                                 no_cache=no_cache if no_cache is not None else self._c.no_cache)
        res = {k: x for k, x in r.items() if k != "_meta"}
        rows = res["rows"]
        p = res["params"]
        bits = []
        if p.get("search"):
            bits.append(f"search '{p['search']}'")
        for key, word in (("status", "status"), ("notice_type", "type"), ("contract_nature", "nature"),
                          ("strategic", "strategic"), ("cpv", "CPV"), ("location", "location"), ("buyer_id", "buyer")):
            if p.get(key):
                bits.append(f"{word} {' '.join(p[key]) if isinstance(p[key], list) else p[key]}")
        if p.get("published_from") or p.get("published_to"):
            bits.append(f"published {p.get('published_from') or '…'}..{p.get('published_to') or '…'}")
        scope = f" ({'; '.join(bits)})" if bits else ""
        if rows:
            top = rows[0]
            who = " / ".join(x.get("name") or "—" for x in (top.get("buyer") or [])[:2]) or "—"
            val = (top.get("value") or {}).get("amount")
            reason = (f"DOFFIN notices{scope}: {res['total']:,} matches in the register, page {res['page']} of "
                      f"{res['pages']:,} returned {len(rows)} rows — e.g. {top.get('id')} '{(top.get('heading') or '')[:70]}' "
                      f"({who}" + (f", {top['status'].lower()}" if top.get("status") else "")
                      + (f", {val:,.0f} {(top.get('value') or {}).get('currency') or ''}".strip() if val is not None else "")
                      + (f", deadline {str(top.get('deadline'))[:10]}" if top.get("deadline") else "") + ")"
                      + (f"; the search can reach {res['accessible']:,} of them — narrow it to go deeper" if res.get("total", 0) > res.get("accessible", 0) else "")
                      + ("; rows carry whole descriptions" if full else "; rows carry a 200-char excerpt — --full adds the description"))
        else:
            reason = (f"DOFFIN notices{scope}: 0 rows on page {res['page']} — no notice matches, or the page is "
                      f"past the last one (both legitimate answers; total {res['total']:,})")
        ev = [{"quote": f"{x.get('id')} — {(x.get('heading') or '—')[:80]} — "
                        f"{' / '.join(y.get('name') or '—' for y in (x.get('buyer') or [])[:1]) or '—'}",
               "url": "https://doffin.anskaffelser.no/"}
              for x in rows[:3]]
        return self._flat_env(tool="no_doffin_search",
                              input={"search": search, "page": page, "limit": limit, "sort": sort, "status": status,
                                     "notice_type": notice_type, "contract_nature": contract_nature,
                                     "strategic": strategic, "cpv": cpv, "location": location,
                                     "buyer_id": buyer_id, "published_from": published_from,
                                     "published_to": published_to, "full": full},
                              reason=reason, result=res, evidence=ev, provider_id="no_doffin",
                              metas=[r["_meta"]],
                              query={"source": "raw", "upstream": r["params"]})

    def wb_procnotices(self, notice_type="Contract Award", *, rows=10, os=0,
                       execution=None, no_cache=None):
        """procurement wb_procnotices: World Bank procurement notice stream (search.worldbank.org /api/v2/procnotices;
        notice_type/rows/os mirrored verbatim, default = award notices). 313k notices in full — the MDB buyer universe
        (IBRD/IDA development projects in 100+ countries); supplier keys are extracted from the embedded notice_text
        section (awarded_firms[]{name, supp_id} — firm name + WB supplier id), notice_text itself is not returned
        (embedded contact addresses/phones stay out of the face)."""
        self._pr_only("wb_procnotices")
        r = wb_proc.procnotices_raw(notice_type, rows=rows, os_=os,
                                    cache=self._c._cache, no_cache=no_cache if no_cache is not None else self._c.no_cache)
        res = {k: v for k, v in r.items() if k != "_meta"}
        prows = res["rows"]
        n_firms = sum(len(x["awarded_firms"]) for x in prows)
        if prows:
            total_str = f"{res['total']:,}" if res["total"] is not None else "not echoed upstream"
            reason = (f"World Bank procurement notices ({r['params']['notice_type']}): {total_str} notices in full, "
                      f"offset {os} returned {len(prows)} rows — this page extracted {n_firms} awarded suppliers "
                      f"(firm name + WB supplier id supp_id, cross-checkable against the WB debarred list on the same key)")
        else:
            reason = (f"World Bank procurement notices ({r['params']['notice_type']}): 0 rows — "
                      f"an out-of-range os or a notice_type with no such value is a legitimate answer (total={res['total']})")
        ev = [{"quote": f"{x['id']} — {x['project_ctry_name']} — {x['project_id']} — "
                        f"{' / '.join(f['name'] + ' (' + f['supp_id'] + ')' for f in x['awarded_firms']) or '(no award section in notice)'}",
               "url": "https://search.worldbank.org/api/v2/procnotices"}
              for x in prows[:3] if x.get("id")]
        return self._flat_env(tool="wb_procnotices",
                              input={"notice_type": notice_type, "rows": rows, "os": os},
                              reason=reason, result=res, evidence=ev, provider_id="wb_proc",
                              metas=[r["_meta"]],
                              query={"source": "raw", "upstream": r["params"]})

    def ny_abo_contracts(self, where=None, *, limit=20, offset=0, order=None,
                         execution=None, no_cache=None):
        """procurement ny_abo_contracts: New York State authority contracts (data.ny.gov Socrata ehig-g5x3;
        where→$where raw SoQL verbatim channel, limit/offset/order mirrored by the same names). 276k rows corpus-wide —
        authority_name buyer authority × vendor_name + full-address supplier (no UEI/DUNS, name walk),
        four value columns + the MWBE/NYS procurement-preference flag family."""
        self._pr_only("ny_abo_contracts")
        r = ny_open_data.abo_contracts_raw(where, limit=limit, offset=offset, order=order,
                                           cache=self._c._cache, no_cache=no_cache if no_cache is not None else self._c.no_cache)
        res = {k: v for k, v in r.items() if k != "_meta"}
        rows = res["rows"]
        if rows:
            reason = (f"NY State authority contracts (ABO): returned {len(rows)} rows (from offset={offset}; Socrata sends no total echo)"
                      f" — buyer authority_name × supplier vendor_name + full address (name+address walk)"
                      f" (sample {rows[0].get('authority_name') or '—'} × {rows[0].get('vendor_name') or '—'})")
        else:
            reason = "NY ABO: 0 rows — either the where filter has no match or offset is past the end; both are legitimate answers (not errors)"
        ev = [{"quote": f"{x.get('authority_name') or '—'} × {x.get('vendor_name') or '—'} — "
                        f"{x.get('contract_amount') or '—'} USD (awarded {x.get('award_date') or '—'})",
               "url": "https://data.ny.gov/resource/ehig-g5x3.json"}
              for x in rows[:3] if x.get("vendor_name")]
        return self._flat_env(tool="ny_abo_contracts",
                              input={"where": where, "limit": limit, "offset": offset, "order": order},
                              reason=reason, result=res, evidence=ev, provider_id="ny_open_data",
                              metas=[r["_meta"]],
                              query={"source": "raw", "upstream": r["params"]})

    def ny_mta_procurements(self, where=None, *, limit=20, offset=0, order=None,
                            execution=None, no_cache=None):
        """procurement ny_mta_procurements: New York MTA procurements (data.ny.gov Socrata twsw-2mqa;
        where→$where raw SoQL verbatim channel, limit/offset/order mirrored by the same names). 107k rows corpus-wide —
        buyer is always the MTA, vendor_name supplier + value family + vendor_is_nys_or_fbe preference flag."""
        self._pr_only("ny_mta_procurements")
        r = ny_open_data.mta_procurements_raw(where, limit=limit, offset=offset, order=order,
                                              cache=self._c._cache, no_cache=no_cache if no_cache is not None else self._c.no_cache)
        res = {k: v for k, v in r.items() if k != "_meta"}
        rows = res["rows"]
        if rows:
            reason = (f"NY MTA procurements: returned {len(rows)} rows (from offset={offset}; Socrata sends no total echo)"
                      f" — supplier vendor_name + full address (buyer is always the MTA)"
                      f" (sample {rows[0].get('vendor_name') or '—'} — {rows[0].get('contract_amount') or '—'} USD)")
        else:
            reason = "NY MTA: 0 rows — either the where filter has no match or offset is past the end; both are legitimate answers (not errors)"
        ev = [{"quote": f"MTA × {x.get('vendor_name') or '—'} — {x.get('contract_amount') or '—'} USD"
                        f" (awarded {x.get('award_date') or '—'}, {x.get('status') or '—'})",
               "url": "https://data.ny.gov/resource/twsw-2mqa.json"}
              for x in rows[:3] if x.get("vendor_name")]
        return self._flat_env(tool="ny_mta_procurements",
                              input={"where": where, "limit": limit, "offset": offset, "order": order},
                              reason=reason, result=res, evidence=ev, provider_id="ny_open_data",
                              metas=[r["_meta"]],
                              query={"source": "raw", "upstream": r["params"]})

    def ungm_contract_awards(self, supplier=None, *, title=None, reference=None,
                             award_from=None, award_to=None, countries=None, agencies=None,
                             unspscs=None, page_index=1, page_size=15, sort_field="AwardDate",
                             sort_ascending=False, execution=None, no_cache=None):
        """procurement ungm_contract_awards: UN Global Marketplace contract-award search
        (www.ungm.org/Public/ContractAward PublicSearch; Supplier/Title/Reference/AwardFrom/
        AwardTo/Countries/Agencies/UNSPSCs under their upstream names, page_index/page_size
        paging). Full corpus ~50k awards — the UN-agency buyer universe (UNDP/UNFPA/ILO/
        UNOPS…) × global suppliers (vendor name + supplier country); rows = id (the award
        key) + six slots. Census 2026-12-07: the text/facet filter axis is dead upstream —
        supplier/title/reference/countries/agencies match nothing (only the date window,
        sort direction and page_index still act; page_size hard-walled to 15, sort_field
        only AwardDate live). The anti-forgery pairing session is reused for 15 minutes and
        re-collected on a 400; the browser-UA gate is built into the provider layer."""
        self._pr_only("ungm_contract_awards")
        r = ungm.awards_raw(supplier, title=title, reference=reference, award_from=award_from,
                            award_to=award_to, countries=countries, agencies=agencies,
                            unspscs=unspscs, page_index=page_index, page_size=page_size,
                            sort_field=sort_field, sort_ascending=sort_ascending,
                            cache=self._c._cache,
                            no_cache=no_cache if no_cache is not None else self._c.no_cache)
        res = {k: v for k, v in r.items() if k != "_meta"}
        rows = res["rows"]
        n_vendor = sum(1 for x in rows if x.get("vendor"))
        # total comes from the trailing #searchTotal script and is None when the echo is absent
        # upstream (2026-12-07 census: baseline crashed here with a bare TypeError on {total:,}
        # before this guard — mirrors transportation/faces.py total_s precedent); "?" = not
        # echoed, never fabricated
        total = res.get("total")
        total_s = f"{total:,}" if isinstance(total, int) else "?"
        if rows:
            reason = (f"UNGM award search: {total_s} total hits, page {page_index} returned {len(rows)} rows"
                      f" ({n_vendor} rows carry a vendor name) — UN-agency buyers × global suppliers"
                      + (f", supplier=\"{supplier}\"" if supplier else "")
                      + f" (sample {rows[0].get('agency') or '—'} × {rows[0].get('vendor') or '—'}, "
                        f"awarded {rows[0].get('award_date') or '—'})")
        else:
            reason = (f"UNGM award search: 0 rows — no filter match or a past-the-end page number, "
                      f"both legitimate answers (total={total_s})")
        ev = [{"quote": f"{x['id']} — {x.get('agency') or '—'} × {x.get('vendor') or '—'} — "
                        f"{x.get('supplier_country') or '—'} ({x.get('award_date') or '—'})",
               "url": f"https://www.ungm.org/Public/ContractAward/{x['id']}"}
              for x in rows[:3] if x.get("id")]
        return self._flat_env(tool="ungm_contract_awards",
                              input={"supplier": supplier, "title": title, "reference": reference,
                                     "award_from": award_from, "award_to": award_to,
                                     "countries": countries, "agencies": agencies,
                                     "unspscs": unspscs, "page_index": page_index,
                                     "page_size": page_size, "sort_field": sort_field,
                                     "sort_ascending": sort_ascending},
                              reason=reason, result=res, evidence=ev, provider_id="ungm",
                              metas=[r["_meta"]],
                              query={"source": "raw", "upstream": r["params"]})

    def ny_ogs_payments(self, where=None, *, limit=20, offset=0, order=None,
                        execution=None, no_cache=None):
        """procurement ny_ogs_payments: New York State OGS D&C payments (data.ny.gov Socrata
        rb9h-9fit; where→$where the bare-SoQL upstream-name channel, limit/offset/order
        mirrored under the same names). Full corpus ~69k rows — the buyer is always OGS,
        rows = contractnumber×vendor×paymentamount + fiscalyear/quarter/county (no address
        column; a name walk with a single key); pairs with the ABO/MTA faces to complete
        the New York State three-buyer universe."""
        self._pr_only("ny_ogs_payments")
        r = ny_open_data.ogs_dc_payments_raw(where, limit=limit, offset=offset, order=order,
                                             cache=self._c._cache,
                                             no_cache=no_cache if no_cache is not None else self._c.no_cache)
        res = {k: v for k, v in r.items() if k != "_meta"}
        rows = res["rows"]
        if rows:
            reason = (f"NY OGS D&C payments: returned {len(rows)} rows (from offset={offset}; Socrata sends no total echo)"
                      f" — the buyer is always OGS, contractnumber×vendor×paymentamount three pillars"
                      f" (sample {rows[0].get('vendor') or '—'} — {rows[0].get('paymentamount') or '—'} USD, "
                      f"{rows[0].get('fiscalyear') or '—'} Q{rows[0].get('quarter') or '—'})")
        else:
            reason = "NY OGS: 0 rows — the where filter has no match or offset is past the end, both legitimate answers (not errors)"
        ev = [{"quote": f"OGS × {x.get('vendor') or '—'} — {x.get('paymentamount') or '—'} USD"
                        f" ({x.get('contractnumber') or '—'}, {x.get('fiscalyear') or '—'} Q{x.get('quarter') or '—'})",
               "url": "https://data.ny.gov/resource/rb9h-9fit.json"}
              for x in rows[:3] if x.get("vendor")]
        return self._flat_env(tool="ny_ogs_payments",
                              input={"where": where, "limit": limit, "offset": offset, "order": order},
                              reason=reason, result=res, evidence=ev, provider_id="ny_open_data",
                              metas=[r["_meta"]],
                              query={"source": "raw", "upstream": r["params"]})

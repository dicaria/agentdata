"""healthcare faces — flat face methods mixed in (moved out of client.py's _Domain in the 0.2.6 domain split).

Mixin root _Domain (MRO assembly, see client.py); discipline: no __init__, it may only depend on root internals
(_flat_env/_c/_request…), method names are globally unique across domains (a collision would shadow another domain's face).
"""
from ..errors import SdkError
from ..transport import _tty_tag
import urllib.error
import urllib.parse
import urllib.request


from .. import healthcare  # the domain module is called by path (the historical shape, kept for the least-perturbation C2)

class HealthcareFaces:
    def _hc_only(self, tool: str):
        if self.name != "healthcare":
            raise SdkError("usage_error", detail=f"{tool} is a healthcare domain capability (not available in the {self.name} domain)")
    def rxnav_rxcui_by_name(self, *, name, execution=None, no_cache=None):
        """healthcare rxnav_rxcui_by_name: drug/brand name → an RxCUI normalization card (the upstream rxcuiByName single-record face, no paging)."""
        self._hc_only("rxnav_rxcui_by_name")
        v = str(name or "").strip()
        if not v:
            raise SdkError("usage_error", provider="rxnav", detail="rxnav_rxcui_by_name needs name (a drug or brand name)")
        r = healthcare.rxnav.resolve_drug_name(v, cache=self._c._cache,
                                              no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        metas = [m for m in (r["_meta"].get("lookup"), r["_meta"].get("props")) if m]
        return self._flat_env(
            tool="rxnav_rxcui_by_name", input={"name": v},
            reason=f"RxNav normalization: drug name '{v}' → RxCUI {r['rxcui']}{_tty_tag(r.get('tty'))}",
            result=result,
            evidence=[{"quote": f"RxCUI {r['rxcui']} = {result.get('normalized_name') or v}",
                       "url": f"https://rxnav.nlm.nih.gov/REST/rxcui/{r['rxcui']}/properties.json"}],
            provider_id="rxnav", metas=metas,
            query={"source": "raw", "upstream": {"name": v}},
        )

    def rxnav_rxcui_atc(self, *, rxcui, execution=None, no_cache=None):
        """healthcare rxnav_rxcui_atc: RxCUI → ATC code (the upstream property.json?propName=ATC; run rxnav_rxcui_by_name first for drug names)."""
        self._hc_only("rxnav_rxcui_atc")
        v = str(rxcui or "").strip()
        if not v.isdigit():
            raise SdkError("usage_error", provider="rxnav",
                           detail="rxnav_rxcui_atc needs rxcui (a numeric string; normalize drug names first with rxnav_rxcui_by_name)")
        at = healthcare.rxnav.get_atc(v, cache=self._c._cache,
                                     no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        codes = at["atc"]
        return self._flat_env(
            tool="rxnav_rxcui_atc", input={"rxcui": v},
            reason=(f"RxNav ATC: RxCUI {v} → {'/'.join(codes) if codes else 'no ATC (this concept carries no ATC level — ATC attaches to the ingredient level, and brand-name concepts are usually empty)'}"),
            result={"rxcui": v, "atc": codes},
            evidence=[{"quote": f"RxCUI {v} ATC = {', '.join(codes) or '(empty)'}",
                       "url": f"https://rxnav.nlm.nih.gov/REST/rxcui/{v}/property.json?propName=ATC"}],
            provider_id="rxnav", metas=[at["_meta"]],
            query={"source": "raw", "upstream": {"rxcui": v, "propName": "ATC"}},
        )

    def mesh_descriptor(self, *, label, match="contains", limit=10, execution=None, no_cache=None):
        """healthcare mesh_descriptor: drug/disease term → MeSH descriptor candidates + the preferred record's synonym pool (the upstream names label/match/limit;
        the name mirrors the /mesh/lookup/descriptor path segment — the verb face resolve kind=mesh_term stays frozen)."""
        self._hc_only("mesh_descriptor")
        v = str(label or "").strip()
        if not v:
            raise SdkError("usage_error", provider="mesh", detail="mesh_descriptor needs label (a drug/disease name, etc.)")
        m = str(match or "contains").strip()
        if m not in ("contains", "exact", "startswith"):
            raise SdkError("usage_error", provider="mesh",
                           detail=f"the match closed set is contains|exact|startswith (the real upstream limit), got '{m}'")
        size = min(50, max(1, int(limit)))
        cache, nc = self._c._cache, self._c.no_cache if no_cache is None else bool(no_cache)
        r = healthcare.mesh.search_descriptors(v, match=m, limit=size, cache=cache, no_cache=nc)
        result = {k: x for k, x in r.items() if k != "_meta"}
        top = (result["candidates"] or [None])[0]
        top_descriptor, dmeta = None, None
        if top:  # details of the preferred record: synonym pool + qualifier anchors (a fixed two-hop cost, the vocabulary is released yearly)
            d = healthcare.mesh.descriptor_details(top["mesh_ui"], cache=cache, no_cache=nc)
            top_descriptor = {"mesh_ui": d["descriptor"], "label": top["label"],
                              "preferred_term": d["preferred_term"], "synonyms": d["synonyms"],
                              "qualifiers": d["qualifiers"], "seealso": d["seealso"]}
            dmeta = d["_meta"]
        return self._flat_env(
            tool="mesh_descriptor", input={"label": v, "match": m, "limit": size},
            reason=(f"MeSH normalization: '{v}' → {top_descriptor['mesh_ui']} {top_descriptor['label']}"
                    f" ({len(top_descriptor['synonyms'])} synonyms, authoritative name {top_descriptor['preferred_term'] or '—'})"
                    if top_descriptor else
                    f"MeSH zero hits: '{v}' is not in the controlled vocabulary (an empty result is a legal answer; for a brand name try the ingredient name)"),
            result={**result, "top_descriptor": top_descriptor},
            evidence=[{"quote": f"{c['mesh_ui'] or '—'} = {c['label'] or '—'}",
                       "url": c["descriptor_uri"] or "https://id.nlm.nih.gov/mesh/lookup/descriptor"}
                      for c in result["candidates"][:5]],
            provider_id="mesh", metas=[r["_meta"], dmeta],
            query={"source": "raw", "upstream": {"label": v, "match": m, "limit": size}},
        )

    def gudid_devices(self, *, di=None, udi=None, record_key=None, execution=None, no_cache=None):
        """healthcare gudid_devices: the US device master record (AccessGUDID v3, a single endpoint with exactly one of di/udi/record_key)."""
        self._hc_only("gudid_devices")
        r = healthcare.gudid.lookup_device(di=di, udi=udi, record_key=record_key,
                                          cache=self._c._cache,
                                          no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        key = r["by"]
        return self._flat_env(
            tool="gudid_devices", input={k: v for k, v in (("di", di), ("udi", udi), ("record_key", record_key)) if v},
            reason=(f"AccessGUDID v3 master record: {key}={r[key]} → {r.get('brand_name') or '(no brand name)'}"
                    f" / {r.get('company_name') or '(no manufacturer name)'}"),
            result=result,
            evidence=[{"quote": (r.get("device_description") or f"{key}={r[key]}")[:200],
                       "url": f"https://accessgudid.nlm.nih.gov/api/v3/devices/lookup.json?{key}={r[key]}"}],
            provider_id="gudid", metas=[r["_meta"]],
            query={"source": "raw", "upstream": {key: r[key]}},
        )

    # —— 0.3.58 BR CNES healthcare-establishment register (dictionary slot in the FLAT table:
    # au_tga_* < br_cnes_facilities < ca_dpd_*; the domain's first BR face) ——
    def br_cnes_facilities(self, codigo_cnes=None, *, codigo_uf=None, codigo_municipio=None,
                           codigo_tipo_unidade=None, status=None, centro_cirurgico=None,
                           centro_obstetrico=None, data_atualizacao=None, limit=20, offset=0,
                           execution=None, no_cache=None):
        """healthcare br_cnes_facilities: Brazil CNES establishment register (apidadosabertos
        .saude.gov.br, keyless; the national facility roster — codigo_cnes exact lookup OR
        filtered roster; numero_cnpj_entidade is the company join; uf=SP-style 2-letter codes
        are SILENTLY IGNORED upstream — codigo_uf is the IBGE int, SP=35)."""
        self._hc_only("br_cnes_facilities")
        raw_code = str(codigo_cnes or "").strip() or None
        if raw_code:
            r = healthcare.br_cnes.facility_raw(raw_code, cache=self._c._cache,
                                                no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
            row = r["row"]
            return self._flat_env(
                tool="br_cnes_facilities",
                input={"codigo_cnes": r["params"]["codigo_cnes"]},
                reason=(f"CNES card {r['params']['codigo_cnes']} → {row.get('nome_razao_social') or '—'}"
                        + (f" ({row.get('nome_fantasia')})" if row.get("nome_fantasia") else "")
                        + f" · maintainer CNPJ {row.get('numero_cnpj_entidade') or '—'}"
                        + f" · updated {row.get('data_atualizacao') or '—'}"),
                result={"row": row, "params": r["params"]},
                evidence=[{"quote": f"{row.get('nome_razao_social') or '—'} · {row.get('endereco_estabelecimento') or '—'}"}],
                provider_id="br_cnes", metas=[r["_meta"]],
                query={"source": "raw", "upstream": {"codigo_cnes": r["params"]["codigo_cnes"]}},
            )
        r = healthcare.br_cnes.facilities_raw(codigo_uf=codigo_uf, codigo_municipio=codigo_municipio,
                                              codigo_tipo_unidade=codigo_tipo_unidade, status=status,
                                              centro_cirurgico=centro_cirurgico, centro_obstetrico=centro_obstetrico,
                                              data_atualizacao=data_atualizacao, limit=limit, offset=offset,
                                              cache=self._c._cache,
                                              no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        rows = result["rows"]
        top = (rows or [None])[0]
        return self._flat_env(
            tool="br_cnes_facilities",
            input={"codigo_uf": codigo_uf, "codigo_municipio": codigo_municipio,
                   "codigo_tipo_unidade": codigo_tipo_unidade, "status": status,
                   "centro_cirurgico": centro_cirurgico, "centro_obstetrico": centro_obstetrico,
                   "data_atualizacao": data_atualizacao,
                   "limit": result["params"]["limit"], "offset": result["params"]["offset"]},
            reason=(f"CNES roster: {result['count']} rows returned"
                    + (f", top {top['nome_razao_social'] or '—'} (CNES {top['codigo_cnes']}, maintainer CNPJ {top['numero_cnpj_entidade'] or '—'})" if top
                       else " — zero rows (a short page is the end-of-data signal upstream — no total is echoed; loosen the filters or walk offset)")),
            result=result,
            evidence=[{"quote": f"CNES {x['codigo_cnes']} · {x['nome_razao_social'] or '—'} · CNPJ {x['numero_cnpj_entidade'] or '—'}"
                                + (f" · {x['nome_fantasia']}" if x.get("nome_fantasia") else ""),
                       "url": "https://apidadosabertos.saude.gov.br/cnes/estabelecimentos"} for x in rows[:5]],
            provider_id="br_cnes", metas=[r["_meta"]],
            query={"source": "raw", "upstream": {k: v for k, v in result["params"].items() if k not in ("limit", "offset")}},
        )

    def jp_navii_facilities(self, q, *, keyword_type="3", pharmacy=False, page=0,
                            execution=None, no_cache=None):
        """healthcare jp_navii_facilities: Japan 医療機能情報 facility search (NAVII, 厚労省
        statutory publication system www.iryou.teikyouseido.mhlw.go.jp, keyless; ~105k 医療機関
        + ~61k 薬局 — the JP pillar of healthcare facility directories). THREE-HOP SESSION
        CHAIN transparent to the caller: the warm initialize mints the AWSALB/SESSION jar
        (cached 20min), the keyword search answers a SESSION-BOUND 検索ID (never cached — a
        stale session just means a fresh search, never a replay), and the S2400 page renders
        20-row pagination, page 0-BASED upstream (TRUE pagination measured 2026-11-12:
        page0∩page1 kikanCd overlap = 0; WEAKENED 2026-12-08: any page value renders page 0 —
        deep pages currently unreachable, the row set itself stays true). keyword_type:
        1=自由語 2=施設名 3=診療科目
        (default — the 科目 walk is the enumeration channel: 内科 → 59,281 measured
        2026-11-12) 4=所在地. pharmacy=True rides the 薬局 corpus (initializeYakk/
        yakkyokuSearch/iyakuKbn=2 — VERIFIED on the shared S2400 page, rows kikanKbn=5,
        60,634 件中; the 薬局 corpus rejects keyword_type=3 — pair with 1/2). Rows: the prefCd×kikanCd (9-10 digit 保険医療機関コード)×kikanKbn
        three-key grain, name, 〒 address, (昼)/(夜) telephone (split when they share one
        row), website, and the exact S2430 detail-URL — the 732KB/1,375-field detail page is
        a second surface out of this face's scope; residual dl-row text rides verbatim as
        details_text."""
        self._hc_only("jp_navii_facilities")
        r = healthcare.jp_navii.search_raw(q, keyword_type=keyword_type, pharmacy=bool(pharmacy),
                                           page=page, cache=self._c._cache,
                                           no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        rows = result["rows"]
        corpus = "薬局" if result["params"]["pharmacy"] else "医療機関"
        if rows:
            top = rows[0]
            reason = (f"NAVII {corpus}: {result['total']:,} 件中 {result['shown_from']}〜{result['shown_to']} 件を表示"
                      f" (page {result['params']['page']} 0-based, 20-row true pagination)"
                      f" — sample {top['name']} [{top['pref_cd']}×{top['kikan_cd']}×{top['kikan_kbn']}]"
                      + (f" · {(top['address'] or '—')[:60]}" if top.get("address") else "")
                      + " — the (prefCd,kikanCd,kikanKbn) triple keys the S2430 detail page")
        else:
            reason = (f"NAVII {corpus}: zero rows on page {result['params']['page']} for "
                      f"\"{result['params']['q']}\" (keyword_type {result['params']['keyword_type']}) — "
                      "a page past the end or a keyword/axis combo with no match (科目 spelling must "
                      "match the upstream vocabulary, e.g. 内科 not 内科系)")
        return self._flat_env(
            tool="jp_navii_facilities",
            input={"q": result["params"]["q"], "keyword_type": result["params"]["keyword_type"],
                   "pharmacy": result["params"]["pharmacy"], "page": result["params"]["page"]},
            reason=reason, result=result,
            evidence=[{"quote": f"{x['name']} · {(x['address'] or '—')[:60]}"
                                f" · {(x['tel_day'] or '—')}",
                       "url": x["detail_url"]}
                      for x in rows[:5]],
            provider_id="jp_navii", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    def eudamed_devices_udi_di_data(self, *, primary_di, page=0, page_size=5, iso2_code="en",
                       execution=None, no_cache=None):
        """healthcare eudamed_devices_udi_di_data: the EU device master record (an EUDAMED primaryDi exact lookup + paging under the upstream names page/pageSize/iso2Code)."""
        self._hc_only("eudamed_devices_udi_di_data")
        r = healthcare.eudamed.query_udi_di(primary_di, page=page, page_size=page_size, iso2_code=iso2_code,
                                           cache=self._c._cache,
                                           no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        mfr = result.get("manufacturer") or {}
        ar = result.get("authorised_representative")
        return self._flat_env(
            tool="eudamed_devices_udi_di_data",
            input={"primary_di": str(primary_di).strip(), "page": int(page),
                   "page_size": int(page_size), "iso2_code": str(iso2_code)},
            reason=(f"EUDAMED master record: DI {result.get('primary_di')} → {result.get('trade_name') or '(no brand name)'}"
                    f" ({mfr.get('name') or '—'}, SRN {mfr.get('srn') or '—'}"
                    + (f"; authorised rep {ar['srn']}" if ar and ar.get("srn") else "")
                    + f", {result.get('risk_class') or '—'}) — total_elements={result.get('total_elements')}"
                    f" (page={result.get('page')}, page_size={result.get('page_size')})"),
            result=result,
            evidence=[{"quote": (f"{result.get('primary_di')} = {result.get('trade_name') or '—'} / "
                                 f"{mfr.get('name') or '—'} (SRN {mfr.get('srn') or '—'})"),
                       "url": (f"https://ec.europa.eu/tools/eudamed/api/devices/udiDiData"
                               f"?primaryDi={result.get('primary_di')}&page={int(page)}&pageSize={int(page_size)}")}],
            provider_id="eudamed", metas=[r["_meta"]],
            query={"source": "raw",
                   "upstream": {"primaryDi": str(primary_di).strip(), "page": int(page),
                                "pageSize": int(page_size), "size": int(page_size),
                                "iso2Code": str(iso2_code)}},
        )

    def epmc_search(self, *, search=None,
                      result_type="core", page_size=25, cursor_mark="*", sort=None,
                      execution=None, no_cache=None):
        """healthcare epmc_search: literature evidence search (Europe PMC; search=query is the verbatim param channel, AFF: for affiliation search).
        0.3.93: default result_type=core — lite ships no abstractText; the abstract is the
        row's payload (medical-course team feedback; lite stays available via result_type="lite")."""
        self._hc_only("epmc_search")
        q = str(search or "").strip() or None
        if not q:
            raise SdkError("usage_error", provider="epmc",
                           detail="epmc_search needs search (the expression uses the upstream name, e.g. AFF:\"Novartis\")")
        r = healthcare.epmc.search_raw(q, result_type=result_type, page_size=page_size,
                                      cursor_mark=cursor_mark, sort=sort,
                                      cache=self._c._cache,
                                      no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        rows = r["rows"]
        top = (rows or [None])[0]
        top_clause = ""
        if top:
            top_clause = f", top hit {top['title'] or '—'}"
            if top["journal"] or top["pub_year"]:   # PAT/PPR rows carry neither — no empty parens
                top_clause += f" ({top['journal'] or '—'}, {top['pub_year'] or '—'})"
            top_clause += (f", abstract {len(top['abstract'])} chars" if top.get("abstract")
                           else ", no abstract")
        quartet = {"source": "raw", "search": q,
                   "upstream": {"query": q, "format": "json", "resultType": str(result_type),
                                "pageSize": r["page_size"], "cursorMark": str(cursor_mark or "*"),
                                **({"sort": str(sort)} if sort else {})}}
        return self._flat_env(
            tool="epmc_search",
            input={"search": q,
                   "result_type": result_type, "page_size": r["page_size"],
                   "cursor_mark": str(cursor_mark or "*"), "sort": sort},
            reason=(f"Europe PMC: {r['hitCount']} hits, {len(rows)} returned"
                    + f" (expression {q})"
                    + top_clause
                    + (f", next page cursorMark={r['next_cursor_mark']}" if r.get("next_cursor_mark") else "")),
            result={"hitCount": r["hitCount"], "count": len(rows), "rows": rows,
                    "next_cursor_mark": r.get("next_cursor_mark"), "page_size": r["page_size"]},
            evidence=[{"quote": f"{x['title'] or '—'}"
                                + (f" ({x['journal'] or '—'}, {x['pub_year'] or '—'})"
                                   if (x["journal"] or x["pub_year"]) else "")
                                + (f" — {(x['abstract'] or '')[:180]}" if x.get("abstract") else ""),
                       **({"url": x["url"]} if x["url"] else {}),  # PAT rows have no EPMC page — omit the key rather than emitting null (0.2.8)
                       "pmid": x["pmid"], "cited_by": x["cited_by"]}
                      for x in rows[:5]],
            provider_id="epmc", metas=[r["_meta"]],
            query=quartet,
        )

    def ctgov_studies(self, *, query_term=None, query_titles=None, query_intr=None,
                     query_cond=None, filter_advanced=None, agg_filters=None, fields=None,
                     page_size=20, page_token=None, sort=None,
                     count_total=True, execution=None, no_cache=None):
        """healthcare ctgov_studies: clinical-trial search (CT.gov v2; query_term is the query.term verbatim channel,
        query_titles/query_intr/agg_filters/fields are independent upstream params that combine with any of them (opened by probing on 2026-10-28),
        query_cond/filter_advanced likewise; a bare call = the first page of the whole database, which is legal)."""
        self._hc_only("ctgov_studies")
        qt = str(query_term or "").strip() or None
        r = healthcare.ctgov.search_raw(query_term=qt, query_titles=query_titles, query_intr=query_intr,
                                       query_cond=query_cond, filter_advanced=filter_advanced,
                                       agg_filters=agg_filters, fields=fields,
                                       page_size=page_size, page_token=page_token, sort=sort,
                                       count_total=count_total, cache=self._c._cache,
                                       no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        rows = r["rows"]
        total = r["total"] if r["total"] is not None else len(rows)
        reason = f"CT.gov: {total} hits, {len(rows)} returned"
        if r.get("next_page_token"):
            reason += f" (next page page_token={r['next_page_token']})"
        quartet = {"source": "raw", "upstream": r["params"]}
        if qt:
            quartet["search"] = qt
        return self._flat_env(
            tool="ctgov_studies",
            input={"query_term": qt, "query_titles": query_titles, "query_intr": query_intr,
                   "query_cond": query_cond, "filter_advanced": filter_advanced,
                   "agg_filters": agg_filters, "fields": fields,
                   "page_size": r["page_size"], "page_token": page_token, "sort": sort,
                   "count_total": bool(count_total)},
            reason=reason,
            result={"total": r["total"], "count": len(rows), "rows": rows,
                    "next_page_token": r.get("next_page_token"), "page_size": r["page_size"]},
            evidence=healthcare.ctgov.evidence_rows(rows, fields_set=bool(fields)),
            provider_id="ctgov", metas=[r["_meta"]],
            query=quartet,
        )

    def dailymed_spls(self, *, search=None, manufacturer=None, setid=None,
                       page=None, pagesize=None, sort=None, sections=None,
                       execution=None, no_cache=None):
        """healthcare dailymed_spls: SPL labeling metadata (the six DailyMed spls.json params under their upstream names;
        search→drug_name; manufacturer/setid/page/pagesize/sort combine freely). 0.3.92 section
        lane: sections + setid → the SPL full-text SECTION PROJECTION off /spls/{setid}.xml
        (titles matched numbering-stripped case-insensitive; text flattened incl. nested
        subsections, 24k-char cap; default trio DRUG INTERACTIONS / DOSAGE AND ADMINISTRATION /
        GERIATRIC USE — the interactions question after the RxNav interaction API's retirement)."""
        self._hc_only("dailymed_spls")
        drug_name = str(search or "").strip() or None
        if sections not in (None, [], ""):
            if not setid:
                raise SdkError("usage_error", provider="dailymed",
                               detail="the section projection needs setid (resolve the label "
                                      "first via the list lane: dailymed_spls --search <drug>)")
            if isinstance(sections, str) and sections.strip().lower() == "default":
                wanted = None          # the documented literal → the standard trio (engine-side)
            elif isinstance(sections, str):
                wanted = [x.strip() for x in sections.split(",") if x.strip()] or None
            else:
                wanted = [str(x).strip() for x in sections if str(x).strip()] or None
            r = healthcare.dailymed.sections_raw(setid, wanted,
                                                 cache=self._c._cache,
                                                 no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
            result = {k: x for k, x in r.items() if k != "_meta"}
            s0 = (result["sections"] or [None])[0]
            return self._flat_env(
                tool="dailymed_spls",
                input={"setid": result["setid"], "sections": result["requested"]},
                reason=(f"DailyMed SPL sections ({result['title'] or result['setid']}): "
                        f"{result['matched_count']} of {len(result['requested'])} requested "
                        + (f"— top {s0['title']} [{s0['display_name'] or s0['code']}] "
                           f"{s0['chars']:,} chars" if s0 else "— zero matched (this label "
                           "does not carry them: an honest zero, try another spelling)")),
                result=result,
                evidence=[{"quote": f"{x['title']} [{x['display_name'] or x['code'] or '—'}]: "
                                    f"{x['text'][:160]}{'…' if len(x['text']) > 160 else ''}",
                           "url": f"https://dailymed.nlm.nih.gov/dailymed/services/v2/spls/{result['setid']}.xml"}
                          for x in result["sections"][:3]],
                provider_id="dailymed", metas=[r["_meta"]],
                query={"source": "raw", "upstream": {"setid": result["setid"],
                                                     "sections": result["requested"]}},
            )
        r = healthcare.dailymed.spls_raw(drug_name=drug_name, manufacturer=manufacturer, setid=setid,
                                        page=page, pagesize=pagesize, sort=sort,
                                        cache=self._c._cache,
                                        no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        rows = r["rows"]
        # Silent-clamp visibility: empty pagination values in metadata are the string 'null' — compare only when both ends parse as integers
        clamp_note = ""
        if pagesize is not None:
            try:
                epp = int(str(r["elements_per_page"]))
                clamp_note = f", upstream actually sent elements_per_page={epp}" + (" (silently clamped to 100 — a larger value has no effect)" if epp < int(pagesize) else "")
            except (TypeError, ValueError):
                clamp_note = f", elements_per_page={r['elements_per_page']}"
        quartet = {"source": "raw", "upstream": r["params"]}
        if drug_name:
            quartet["search"] = drug_name
        return self._flat_env(
            tool="dailymed_spls",
            input={"search": drug_name, "manufacturer": manufacturer, "setid": setid,
                   "page": page, "pagesize": pagesize, "sort": sort},
            reason=f"DailyMed SPL: {r['total']} labels hit, {len(rows)} returned{clamp_note}",
            result={"total": r["total"], "count": len(rows), "rows": rows,
                    "page": r["page"], "elements_per_page": r["elements_per_page"]},
            evidence=[{"quote": x["title"], "url": x["url"], "setid": x["setid"],
                       "published_date": x["published_date"]} for x in rows[:5]],
            provider_id="dailymed", metas=[r["_meta"]],
            query=quartet,
        )

    def fda_drug_shortages(self, *, search=None,
                           limit=20, skip=0, sort="update_date:desc", execution=None, no_cache=None):
        """healthcare fda_drug_shortages: a single lookup of FDA drug shortages (openFDA;
        the search channel uses the upstream name (e.g. openfda.manufacturer_name.exact:"…" / generic_name:"…" / status:Current);
        limit 1-1000 is the upstream hard limit)."""
        self._hc_only("fda_drug_shortages")
        q = str(search or "").strip() or None
        if not q:
            raise SdkError("usage_error", provider="shortages",
                           detail="fda_drug_shortages needs search (the expression uses the upstream name, e.g. generic_name:\"bupivacaine\")")
        r = healthcare.shortages.search_raw(q, limit=limit, skip=skip, sort=sort,
                                           cache=self._c._cache,
                                           no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        quartet = {"source": "raw", "search": q, "upstream": {"search": q, "limit": result["limit_applied"],
                                                               **({"skip": result["skip"]} if result["skip"] else {}),
                                                               **({"sort": r["sort"]} if r.get("sort") else {})}}
        return self._flat_env(
            tool="fda_drug_shortages",
            input={"search": q,
                   "limit": result["limit_applied"], "skip": result["skip"], "sort": r.get("sort")},
            reason=(f"openFDA drug shortages: {result['total']} hits (update_date descending), {result['count']} returned"
                    + (f", next page skip={result['skip'] + result['count']}" if result.get("has_more") else "")
                    + " — manufacturer names match the openFDA normalization layer (exact phrase); parent and subsidiary groups are not merged, so narrow by NDC/application_number before storing"
                    if result["total"] else
                    f"openFDA drug shortages: zero hits (zero hits is a legal answer — this manufacturer/drug name has no shortage registration)"),
            result=result,
            evidence=[{"quote": (f"{row['generic_name'] or '—'} = "
                                 f"{row['company_name'] or (row['manufacturers'] or ['—'])[0]}"
                                 f" ({row['availability'] or '—'} / {row['status'] or '—'}, updated {row['update_date'] or '—'})"),
                       "url": f"https://api.fda.gov/drug/shortages.json?search={urllib.parse.quote(q, safe='')}",
                       "package_ndc": row["package_ndc"]}
                      for row in result["rows"][:5]],
            provider_id="shortages", metas=[r["_meta"]],
            query=quartet,
        )

    def _fda_recall_face(self, tool, face, *, search, limit, skip, sort, evidence_fmt, lead, no_cache=None):
        """The envelope shared by the three Wave 10 recall faces (born flat: the upstream param names search/limit/skip/sort, zero sugar, zero deprecations)."""
        raw = str(search or "").strip() or None
        r = healthcare.fda_recalls.search(face, raw, limit=limit, skip=skip, sort=sort,
                                      cache=self._c._cache,
                                      no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        quartet = {"source": "raw", "search": result["search"],
                   "upstream": {"search": result["search"], "limit": result["limit_applied"],
                                **({"skip": result["skip"]} if result["skip"] else {}),
                                **({"sort": r["sort"]} if r.get("sort") else {})}}
        return self._flat_env(
            tool=tool,
            input={"search": raw, "limit": result["limit_applied"], "skip": result["skip"], "sort": r.get("sort")},
            reason=(f"{lead}: {result['total']} hits ({r.get('sort') or 'default order'}), {result['count']} returned"
                    + (f", next page skip={result['skip'] + result['count']}" if result.get("has_more") else "")
                    + " — firm names follow the registration convention (each subsidiary is recorded separately), so group due diligence must aggregate before searching"
                    if result["total"] else
                    f"{lead}: zero hits (an openFDA 404=NOT_FOUND is a legal answer — this expression has no recall registration)"),
            result=result,
            evidence=[{"quote": evidence_fmt(row),
                       "url": f"https://api.fda.gov{healthcare.fda_recalls.provider['ops'][face]['path']}"
                              f"?search={urllib.parse.quote(result['search'], safe='')}"}
                      for row in result["rows"][:5]],
            provider_id=healthcare.fda_recalls.provider["id"], metas=[r["_meta"]],
            query=quartet,
        )

    def fda_drug_recalls(self, *, search=None, limit=20, skip=0, sort=None, execution=None, no_cache=None):
        """healthcare fda_drug_recalls: FDA drug recalls (openFDA drug/enforcement;
        search passes through under the upstream name, e.g. recalling_firm.exact:"Firm Name"; limit 1-1000 is a hard limit; the default is report_date descending)."""
        self._hc_only("fda_drug_recalls")
        return self._fda_recall_face(
            "fda_drug_recalls", "drug", search=search, limit=limit, skip=skip, sort=sort,
            evidence_fmt=lambda row: (f"{row['recall_number'] or '—'} · {row['recalling_firm'] or '—'}"
                                      f" ({row['classification'] or '—'} / {row['status'] or '—'}, "
                                      f"recall initiated {row['recalled_on'] or '—'})"),
            lead="openFDA drug recalls (the drug/enforcement press-release face, 2012+)", no_cache=no_cache)

    def fda_device_recalls(self, *, search=None, limit=20, skip=0, sort=None, execution=None, no_cache=None):
        """healthcare fda_device_recalls: FDA device recalls (openFDA device/recall = the RES system;
        firm search uses the phrase form recalling_firm:"Firm Name" (.exact is unverified); it is a different system from the bulk device/enforcement face)."""
        self._hc_only("fda_device_recalls")
        return self._fda_recall_face(
            "fda_device_recalls", "device", search=search, limit=limit, skip=skip, sort=sort,
            evidence_fmt=lambda row: (f"{row['res_event_number'] or '—'} · {row['recalling_firm'] or '—'}"
                                      f" ({row['recall_status'] or '—'}, initiated {row['initiated_on'] or '—'})"),
            lead="openFDA device recalls (the device/recall RES face, including the full Ongoing lifecycle)", no_cache=no_cache)

    def fda_food_recalls(self, *, search=None, limit=20, skip=0, sort=None, execution=None, no_cache=None):
        """healthcare fda_food_recalls: FDA food recalls (openFDA food/enforcement;
        search passes through under the upstream name, e.g. recalling_firm.exact:"Firm Name"; the default is report_date descending)."""
        self._hc_only("fda_food_recalls")
        return self._fda_recall_face(
            "fda_food_recalls", "food", search=search, limit=limit, skip=skip, sort=sort,
            evidence_fmt=lambda row: (f"{row['recall_number'] or '—'} · {row['recalling_firm'] or '—'}"
                                      f" ({row['classification'] or '—'} / {row['status'] or '—'}, "
                                      f"recall initiated {row['recalled_on'] or '—'})"),
            lead="openFDA food recalls (the food/enforcement face, 2012+)", no_cache=no_cache)

    def fda_crl_letters(self, *, search=None, limit=20, skip=0, sort="letter_date:desc",
                        execution=None, no_cache=None):
        """healthcare fda_crl_letters: FDA Complete Response Letters (openFDA transparency/crl;
        company_name:"Firm Name" finds the company's negative-approval events; company_rep/approver_name (person names, PII) and text (OCR noise) are not returned)."""
        self._hc_only("fda_crl_letters")
        raw = str(search or "").strip() or None
        r = healthcare.fda_crl.search(raw, limit=limit, skip=skip, sort=sort,
                                  cache=self._c._cache,
                                  no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        quartet = {"source": "raw", "search": result["search"],
                   "upstream": {"search": result["search"], "limit": result["limit_applied"],
                                **({"skip": result["skip"]} if result["skip"] else {}),
                                **({"sort": r["sort"]} if r.get("sort") else {})}}
        return self._flat_env(
            tool="fda_crl_letters",
            input={"search": raw, "limit": result["limit_applied"], "skip": result["skip"], "sort": r.get("sort")},
            reason=(f"openFDA CRLs: {result['total']} letters hit (letter_date descending), {result['count']} returned"
                    + (f", next page skip={result['skip'] + result['count']}" if result.get("has_more") else "")
                    + " — the negative-approval event stream (approval_status = the application outcome after the letter)"
                    if result["total"] else
                    "openFDA CRLs: zero hits (an openFDA 404=NOT_FOUND is a legal answer — this company has no CRL registration or is not covered)"),
            result=result,
            evidence=[{"quote": f"{row['company_name'] or '—'} ({row['letter_date'] or '—'}, "
                                f"outcome {row['approval_status'] or '—'})",
                       "url": f"https://api.fda.gov/transparency/crl.json"
                              f"?search={urllib.parse.quote(result['search'], safe='')}"}
                      for row in result["rows"][:5]],
            provider_id=healthcare.fda_crl.provider["id"], metas=[r["_meta"]],
            query=quartet,
        )

    def _fda_wave10b_face(self, tool, mod, face, *, search, limit, skip, sort, evidence_fmt, lead, no_cache=None):
        """The envelope shared by the seven Wave 10b faces (born flat: the upstream param names search/limit/skip/sort, zero sugar, zero deprecations;
        mod = the fda_drugs|fda_devices provider module; the same shape as _fda_recall_face but parameterised by module)."""
        raw = str(search or "").strip() or None
        r = mod.search(face, raw, limit=limit, skip=skip, sort=sort,
                       cache=self._c._cache,
                       no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        quartet = {"source": "raw", "search": result["search"],
                   "upstream": {"search": result["search"], "limit": result["limit_applied"],
                                **({"skip": result["skip"]} if result["skip"] else {}),
                                **({"sort": r["sort"]} if r.get("sort") else {})}}
        return self._flat_env(
            tool=tool,
            input={"search": raw, "limit": result["limit_applied"], "skip": result["skip"], "sort": r.get("sort")},
            reason=(f"{lead}: {result['total']} hits ({r.get('sort') or 'default order'}), {result['count']} returned"
                    + (f", next page skip={result['skip'] + result['count']}" if result.get("has_more") else "")
                    + " — company names follow the registration convention (each subsidiary is recorded separately), so group due diligence must aggregate before searching"
                    if result["total"] else
                    f"{lead}: zero hits (an openFDA 404=NOT_FOUND is a legal answer — this expression has no registration record)"),
            result=result,
            evidence=[{"quote": evidence_fmt(row),
                       "url": f"https://api.fda.gov{mod.provider['ops'][face]['path']}"
                              f"?search={urllib.parse.quote(result['search'], safe='')}"}
                      for row in result["rows"][:5]],
            provider_id=mod.provider["id"], metas=[r["_meta"]],
            query=quartet,
        )

    def fda_drug_approvals(self, *, search=None, limit=20, skip=0, sort=None, execution=None, no_cache=None):
        """healthcare fda_drug_approvals: FDA drug application/approval dossiers (openFDA drug/drugsfda;
        sponsor_name:\"TEVA\" finds the company (applicant_name is a documentation illusion, measured with _exists_ on 2026-10-29; the keyword field is case-sensitive — only all-caps matches); the default is the latest submission date descending)."""
        self._hc_only("fda_drug_approvals")
        return self._fda_wave10b_face(
            "fda_drug_approvals", healthcare.fda_drugs, "approvals", search=search, limit=limit, skip=skip, sort=sort,
            evidence_fmt=lambda row: (f"{row['application_number'] or '—'} · {row['sponsor_name'] or '—'}"
                                      f" ({(row['submissions'] or [{}])[0].get('submission_status') or '—'}, "
                                      f"{(row['submissions'] or [{}])[0].get('submission_status_date') or '—'})"),
            lead="openFDA drug application dossiers (drug/drugsfda, 29,420 applications)", no_cache=no_cache)

    def fda_drug_catalog(self, *, search=None, limit=20, skip=0, sort=None, execution=None, no_cache=None):
        """healthcare fda_drug_catalog: the NDC catalogue (openFDA drug/ndc; labeler_name finds the labeler;
        it includes the marketing_start/end_date + marketing_category merged in from NSDE — the standalone NSDE endpoint died, measured 2026-10-29)."""
        self._hc_only("fda_drug_catalog")
        return self._fda_wave10b_face(
            "fda_drug_catalog", healthcare.fda_drugs, "catalog", search=search, limit=limit, skip=skip, sort=sort,
            evidence_fmt=lambda row: (f"{row['product_ndc'] or '—'} · {row['labeler_name'] or '—'}"
                                      f" ({row['brand_name'] or '—'} / {row['marketing_category'] or '—'}, "
                                      f"marketed {row['marketing_start_date'] or '—'})"),
            lead="openFDA NDC drug catalogue (drug/ndc, daily refresh)", no_cache=no_cache)

    def fda_orangebook(self, *, search=None, limit=20, skip=0, sort=None, execution=None, no_cache=None):
        """healthcare fda_orangebook: Orange Book approved drugs (the openFDA drug/orangebook API face;
        the company key is products[].application_name/_full_name (the top-level applicant fields do not exist, measured); the default is approval date descending)."""
        self._hc_only("fda_orangebook")
        return self._fda_wave10b_face(
            "fda_orangebook", healthcare.fda_drugs, "orange_book", search=search, limit=limit, skip=skip, sort=sort,
            evidence_fmt=lambda row: (f"{(row['products'] or [{}])[0].get('application_number') or '—'} · "
                                      f"{(row['products'] or [{}])[0].get('application_full_name') or '—'}"
                                      f" ({(row['products'] or [{}])[0].get('application_type') or '—'}, "
                                      f"approved {row['approval_date'] or '—'})"),
            lead="openFDA Orange Book (drug/orangebook, 48,865 rows, the therapeutic-equivalence reference face)", no_cache=no_cache)

    def fda_device_510k(self, *, search=None, limit=20, skip=0, sort=None, execution=None, no_cache=None):
        """healthcare fda_device_510k: device premarket notification 510(k) (openFDA device/510k; applicant finds the company
        (the same name as pma; applicant_name is a documentation illusion); contact (person names, PII) is not returned; the default is decision_date descending)."""
        self._hc_only("fda_device_510k")
        return self._fda_wave10b_face(
            "fda_device_510k", healthcare.fda_devices, "clearance_510k", search=search, limit=limit, skip=skip, sort=sort,
            evidence_fmt=lambda row: (f"{row['k_number'] or '—'} · {row['applicant'] or '—'}"
                                      f" ({row['decision_code'] or '—'}, {row['decision_date'] or '—'})"),
            lead="openFDA device 510(k) clearances (device/510k, 176,466 rows)", no_cache=no_cache)

    def fda_device_pma(self, *, search=None, limit=20, skip=0, sort=None, execution=None, no_cache=None):
        """healthcare fda_device_pma: device premarket approval PMA (openFDA device/pma; applicant finds the company;
        the ao_statement long text and street addresses are not returned; the default is decision_date descending)."""
        self._hc_only("fda_device_pma")
        return self._fda_wave10b_face(
            "fda_device_pma", healthcare.fda_devices, "pma", search=search, limit=limit, skip=skip, sort=sort,
            evidence_fmt=lambda row: (f"{row['pma_number'] or '—'}{row['supplement_number'] or ''} · "
                                      f"{row['applicant'] or '—'} ({row['decision_code'] or '—'}, "
                                      f"{row['decision_date'] or '—'})"),
            lead="openFDA device PMA approvals (device/pma, 12,896 rows)", no_cache=no_cache)

    def fda_device_registrations(self, *, search=None, limit=20, skip=0, sort=None, execution=None, no_cache=None):
        """healthcare fda_device_registrations: the device establishment register (openFDA device/registrationlisting;
        company search is registration.name:\"Firm Name\" (every field lives in the registration.* namespace; the top-level fields all 404, measured);
        us_agent/official_correspondent (person names, PII) are not returned; the default is the registration expiry year descending)."""
        self._hc_only("fda_device_registrations")
        return self._fda_wave10b_face(
            "fda_device_registrations", healthcare.fda_devices, "registrations", search=search, limit=limit, skip=skip, sort=sort,
            evidence_fmt=lambda row: (f"{row['registration_number'] or '—'} · {row['firm_name'] or '—'}"
                                      f" ({row['iso_country_code'] or '—'}, expires {row['reg_expiry_date_year'] or '—'})"),
            lead="openFDA device establishment register (device/registrationlisting, 336,946 rows, quarterly)", no_cache=no_cache)

    def fda_device_classification(self, *, search=None, limit=20, skip=0, sort=None, execution=None, no_cache=None):
        """healthcare fda_device_classification: the device product-code taxonomy face (openFDA device/classification;
        device_name:\"syringe\" finds the category; no date field means no default sort; product_code links to the 510k/pma/recall faces)."""
        self._hc_only("fda_device_classification")
        return self._fda_wave10b_face(
            "fda_device_classification", healthcare.fda_devices, "classification", search=search, limit=limit, skip=skip, sort=sort,
            evidence_fmt=lambda row: (f"{row['product_code'] or '—'} · {row['device_name'] or '—'}"
                                      f" (Class {row['device_class'] or '—'} / "
                                      f"{row['medical_specialty_description'] or '—'}, 21 CFR {row['regulation_number'] or '—'})"),
            lead="openFDA device product-code classification (device/classification)", no_cache=no_cache)

    # ---------- 0.3.16 UK MHRA safety-alert twin faces (gov.uk search/content API; the same contract family as the legal gb_cma case chain) ----------

    def gb_mhra_alerts(self, q=None, *, count=20, start=0, execution=None, no_cache=None):
        """healthcare gb_mhra_alerts: UK MHRA safety-alert search (gov.uk search API, filter_format=
        medical_safety_alert fixed; q/count/start go through with verbatim names — count politeness
        wall 1-100 (family cap as gb_cma), start = offset paging. q= is a company-name penetration
        channel into the alert corpus (Abbott → 160 alerts 2019-2026, measured 2026-10-30)."""
        self._hc_only("gb_mhra_alerts")
        term = str(q or "").strip() or None
        r = healthcare.gb_mhra.alerts_raw(q=term, count=count, start=start,
                                          cache=self._c._cache,
                                          no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        return self._flat_env(
            tool="gb_mhra_alerts",
            input={"q": term, "count": result["limit_applied"], "start": start},
            reason=(f"UK MHRA safety-alert register: {result['total']} alerts hit, returning {len(result['rows'])} rows"
                    + (f" (query \"{term}\")" if term else " (full-register enumeration)")
                    + " — drug alerts, device alerts (MDA) and the weekly field-safety-notice digests in one stream; "
                      "for the single-alert dossier use gb_mhra_alert (slug from the row)"
                    if result["rows"] else
                    f"UK MHRA zero hits (an empty result is a legitimate answer — query too narrow or no alert on record; enumerate the full register of {result['total']} alerts by omitting q)"),
            result=result,
            evidence=[{"quote": f"{c['title'] or '—'} (updated {c['public_timestamp'] or '—'})",
                       "url": c["url"] or "https://www.gov.uk/search/all?keywords=&order=updated-newest"}
                      for c in result["rows"][:5]],
            provider_id="gb_mhra", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    def gb_mhra_alert(self, slug, *, execution=None, no_cache=None):
        """healthcare gb_mhra_alert: the full UK MHRA single-alert dossier (gov.uk content API; content_id =
        the UUID stable key; alert_type/issued_date are the MHRA metadata fields — medicines-recall-notification,
        device-field-safety-notice …; attachments = the notice PDF family — the manufacturer × product × action
        detail face). The content API has no .json variant — a trailing .json serves the gov.uk 404 page (the
        pasted-slug form with it gets it stripped)."""
        self._hc_only("gb_mhra_alert")
        if not str(slug or "").strip():
            raise SdkError("usage_error", provider="gb_mhra",
                           detail="gb_mhra_alert requires slug (the alert-page tail segment, echoed verbatim from "
                                  "gb_mhra_alerts rows; a pasted full base_path also gets its prefix stripped)")
        r = healthcare.gb_mhra.alert_raw(slug, cache=self._c._cache,
                                         no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        latest = (result["change_history"] or [{}])[0]  # upstream order = newest→oldest ([0] = latest, last = First published)
        return self._flat_env(
            tool="gb_mhra_alert",
            input={"slug": result["slug"]},
            reason=(f"UK MHRA single alert: {result['title'] or result['slug']}"
                    + (" (withdrawn)" if result["withdrawn"] else "")
                    + f" — type {result['alert_type'] or '—'}, issued {result['issued_date'] or '—'}"
                    + f", {len(result['change_history'])} change-history entries (latest: {latest.get('note') or '—'})"
                    + f", {len(result['attachments'])} notice PDFs; first published {result['first_published_at'] or '—'}")
            if result["content_id"] else "gov.uk content API returned empty (slug not in the register — go back to the search face and check the spelling)",
            result=result,
            evidence=[{"quote": f"{a['title'] or '—'} ({a['content_type'] or '—'})",
                       "url": a["url"] or result["url"]}
                      for a in result["attachments"][:5]]
            or [{"quote": latest.get("note") or result["title"] or result["slug"], "url": result["url"]}],
            provider_id="gb_mhra", metas=[r["_meta"]],
            query={"source": "raw", "upstream": {"path": f"/api/content/drug-device-alerts/{result['slug']}"}},
        )

    def au_tga_artg(self, *, query=None, limit=20, skip=0,
                          execution=None, no_cache=None):
        """healthcare au_tga_artg: search of the AU ARTG register (the TGA eBS Domino face;
        query=Query is a verbatim all-fields AND channel (a quoted phrase also matches the Sponsor column exactly))."""
        self._hc_only("au_tga_artg")
        raw = str(query or "").strip() or None
        size = min(max(1, int(limit or 20)), 100)  # SearchView Count measured 100/page (the real upstream limit)
        r = healthcare.au_tga.search_art_register(None, raw, limit=size, skip=skip,
                                              cache=self._c._cache,
                                              no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        who = f"search '{raw}'" if raw else "the whole database"
        if result["count"] == 0:
            reason = f"TGA ARTG register: {who} zero hits (zero hits is a legal answer — a quoted phrase matches exactly; if the full name does not match, try all-field words)"
        else:
            more = " — full page, there may be more (continue with --skip)" if result.get("has_more") else ""
            reason = f"TGA ARTG register: {who} {result['count']} hits (this page, self-evident from the Sponsor column){more}"
        quartet = {"source": "raw",
                   "search": result["query"],
                   "upstream": {"SearchView": "", "Query": result["query"], "Count": result["limit_applied"],
                                "charset": "utf-8", **({"Start": result["skip"]} if result["skip"] else {})}}
        return self._flat_env(
            tool="au_tga_artg",
            input={"query": raw, "limit": result["limit_applied"], "skip": result["skip"]},
            reason=reason, result=result,
            evidence=[{"quote": (f"{row['artg_id'] or '—'} {row['product_name'] or '—'} = "
                                 f"{row['sponsor'] or '—'} ({row['product_type'] or '—'})"),
                       "url": row["doc_url"]}
                      for row in result["rows"][:5]],
            provider_id="au_tga", metas=[r["_meta"]],
            query=quartet,
        )

    def au_tga_manufacturers(self, *, state=None, limit=100, execution=None, no_cache=None):
        """healthcare au_tga_manufacturers: the AU manufacturer licence register (MIS: 444 licences in one full shot + a state filter; limit ≤500 is the upstream single-page hard limit)."""
        self._hc_only("au_tga_manufacturers")
        size = min(max(1, int(limit or 100)), 500)
        r = healthcare.au_tga.list_manufacturers(state, limit=size, cache=self._c._cache,
                                             no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        by_state = {}
        for row in result["rows"]:
            by_state[row.get("state") or "—"] = by_state.get(row.get("state") or "—", 0) + 1
        state_note = " / ".join(f"{k} {v}" for k, v in by_state.items())
        return self._flat_env(
            tool="au_tga_manufacturers",
            input={"state": state, "limit": result["limit_applied"]},
            reason=(f"TGA MIS licence register: {result['total']} licences in the register, {result['count']} returned"
                    + (f" (state filter {state})" if state else "")
                    + (f" — {state_note}" if state_note else "")),
            result=result,
            evidence=[{"quote": f"{row['licence_number'] or '—'} = {row['manufacturer'] or '—'} ({row['state'] or '—'})",
                       "url": "https://www.ebs.tga.gov.au/ebs/ANZTPAR/PublicWeb.nsf/luPortalManufacturers"
                              "?ReadViewEntries&outputformat=json&count=500"}
                      for row in result["rows"][:5]],
            provider_id="au_tga", metas=[r["_meta"]],
            query={"source": "raw",
                   # state is a local post-filter (not an upstream param): it is echoed in input.state while upstream stays purely what was sent
                   "upstream": {"ReadViewEntries": "", "outputformat": "json", "count": 500, "charset": "utf-8"}},
        )

    # ---------- 0.2.0 flat panel commands (the company main face: source-qualified name + upstream param names + our defaults) ----------

    # ---------- 0.3.19 CA + EU product-safety faces (ca_dpd / ca_mdall / rasff / safety_gate; born flat, probed 2026-11-02) ----------

    def ca_dpd_companies(self, *, limit=200, skip=0, execution=None, no_cache=None):
        """healthcare ca_dpd_companies: the Health Canada DPD company register, one full shot
        (5,253 DIN owners measured 2026-11-02; company_code is the DPD join key; limit/skip is a
        local post-slice over the single cached register — the upstream has no paging)."""
        self._hc_only("ca_dpd_companies")
        r = healthcare.ca_dpd.companies_raw(limit=limit, skip=skip,
                                           cache=self._c._cache,
                                           no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        return self._flat_env(
            tool="ca_dpd_companies",
            input={"limit": result["count"], "skip": skip},
            reason=(f"DPD company register: {result['total']} companies in the one-shot register, "
                    f"{result['count']} returned (this slice) — DIN OWNER / import-type rows with the "
                    "full postal address; join into ca_dpd_drug_products via company_name"),
            result=result,
            evidence=[{"quote": f"{row['company_code']} {row['company_name'] or '—'} ({row['company_type'] or '—'}) "
                                f"— {(row['address'] or {}).get('city_name') or '—'}",
                       "url": "https://health-products.canada.ca/api/drug/company/?lang=en&type=json"}
                      for row in result["rows"][:5]],
            provider_id="ca_dpd", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    def ca_dpd_drug_products(self, *, status, limit=200, skip=0, execution=None, no_cache=None):
        """healthcare ca_dpd_drug_products: DPD drug products by market status — status is the Read Me
        closed set 1|2|3|4|6 (1=Approved 2=Marketed 3=Cancelled Pre-Market 4=Cancelled Post-Market
        6=Dormant), REQUIRED: an unknown value is silently ignored upstream and dumps the whole 15MB
        register. Rows carry DIN + brand + company_name inline; limit/skip is a local post-slice."""
        self._hc_only("ca_dpd_drug_products")
        r = healthcare.ca_dpd.drug_products_raw(status, limit=limit, skip=skip,
                                                cache=self._c._cache,
                                                no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        return self._flat_env(
            tool="ca_dpd_drug_products",
            input={"status": result["status"], "limit": result["count"], "skip": skip},
            reason=(f"DPD drug products (status {result['status']} = {result['status_label']}): "
                    f"{result['total']} products in the register, {result['count']} returned — "
                    "DIN + brand + company rows; company_code is not echoed on this face (join via company_name)"),
            result=result,
            evidence=[{"quote": f"{row['din']} {row['brand_name'] or '—'} = {row['company_name'] or '—'} ({row['class_name'] or '—'})",
                       "url": f"https://health-products.canada.ca/api/drug/drugproduct/?status={result['status']}&lang=en&type=json"}
                      for row in result["rows"][:5]],
            provider_id="ca_dpd", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    def ca_mdall_companies(self, *, limit=200, skip=0, execution=None, no_cache=None):
        """healthcare ca_mdall_companies: the Health Canada MDALL company register, one full shot
        (7,682 medical-device companies measured 2026-11-02 — a two-country register, US manufacturers
        carry country_cd US; company_id is the MDALL join key; limit/skip is a local post-slice)."""
        self._hc_only("ca_mdall_companies")
        r = healthcare.ca_mdall.companies_raw(limit=limit, skip=skip,
                                              cache=self._c._cache,
                                              no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        return self._flat_env(
            tool="ca_mdall_companies",
            input={"limit": result["count"], "skip": skip},
            reason=(f"MDALL company register: {result['total']} companies in the one-shot register, "
                    f"{result['count']} returned (this slice) — active/inactive device makers and "
                    "importers with postal addresses; the licence edge lives in ca_mdall_licence"),
            result=result,
            evidence=[{"quote": f"{row['company_id']} {row['company_name'] or '—'} ({row['company_status'] or '—'}) "
                                f"— {(row['address'] or {}).get('city') or '—'}, {(row['address'] or {}).get('country_cd') or '—'}",
                       "url": "https://health-products.canada.ca/api/medical-devices/company/?lang=en&type=json"}
                      for row in result["rows"][:5]],
            provider_id="ca_mdall", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    def ca_mdall_licence(self, *, licence_id, licence_type="active", lang="eng",
                         execution=None, no_cache=None):
        """healthcare ca_mdall_licence: the MDALL single-licence dossier (the LIMH information page —
        a stateless GET, the PRG dance is not needed). licence_id = the numeric MDALL licence number;
        licence_type active|archived are SEPARATE upstream indexes (an inactive licence must be asked
        for under archived); the dossier carries the manufacturer block + Company ID + device class +
        the device-identifier family)."""
        self._hc_only("ca_mdall_licence")
        r = healthcare.ca_mdall.licence_raw(licence_id, licence_type=licence_type, lang=lang,
                                            cache=self._c._cache,
                                            no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        mfg = result.get("manufacturer") or {}
        lic_url = (f"https://health-products.canada.ca/mdall-limh/information"
                   f"?licenceId={result['licence_id']}&type={result['type']}&lang=eng")
        return self._flat_env(
            tool="ca_mdall_licence",
            input={"licence_id": result["licence_id"], "licence_type": result["type"], "lang": lang},
            reason=(f"MDALL licence {result['licence_no'] or result['licence_id']} "
                    f"({result.get('licence_type') or '—'}): {result.get('licence_name') or '—'} — "
                    f"class {result.get('device_class') or '—'}, first issued {result.get('first_issue_date') or '—'}, "
                    f"{len(result.get('device_identifiers') or [])} device identifiers; manufacturer "
                    f"{mfg.get('name') or '—'} (Company ID {mfg.get('company_id') or '—'})"),
            result=result,
            evidence=[{"quote": f"{d.get('device_name') or '—'} = {d.get('device_identifier') or '—'}",
                       "url": lic_url}
                      for d in (result.get("device_identifiers") or [])[:5]]
            or [{"quote": f"{mfg.get('name') or '—'} — licence {result['licence_no']}", "url": lic_url}],
            provider_id="ca_mdall", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    def rasff_notifications(self, subject=None, *, notification_reference=None,
                            ec_valid_date_from=None, ec_valid_date_to=None,
                            page_number=1, items_per_page=25, execution=None, no_cache=None):
        """healthcare rasff_notifications: the EU RASFF food-safety alert window (the consolidated
        English backend). Three filters are exposed — the proven ones (subject free text /
        ecValidDateFrom-To window, dates dd-MM-yyyy) + paging; notificationReference rides verbatim
        but was WEAKENED upstream 2026-12-08 (the portal answers the unfiltered default page,
        total_elements=full corpus — kept for the day it returns); the
        enum-shaped country/category filters stay unprobed upstream (every object shape tried was
        rejected with a generic error), so this face does not guess them."""
        self._hc_only("rasff_notifications")
        r = healthcare.rasff.search_raw(subject, notification_reference=notification_reference,
                                        ec_valid_date_from=ec_valid_date_from,
                                        ec_valid_date_to=ec_valid_date_to,
                                        page_number=page_number, items_per_page=items_per_page,
                                        cache=self._c._cache,
                                        no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        return self._flat_env(
            tool="rasff_notifications",
            input={"subject": subject, "notification_reference": notification_reference,
                   "ec_valid_date_from": ec_valid_date_from, "ec_valid_date_to": ec_valid_date_to,
                   "page_number": page_number, "items_per_page": result["count"]},
            reason=(f"RASFF window: {result['total_elements']} notifications in the corpus "
                    f"({result['total_pages']} pages), {result['count']} returned on page {page_number}"
                    + (f" (subject '{subject}')" if subject else "")
                    + (f" (reference '{notification_reference}')" if notification_reference else "")
                    + " — notifying country × product × risk rows; the subject line is the "
                      "company/product penetration channel"),
            result=result,
            evidence=[{"quote": f"{row['reference']} {row['notifying_country'] or '—'}: {row['subject'] or '—'} "
                                f"({row['risk_decision'] or '—'})",
                       "url": "https://webgate.ec.europa.eu/rasff-window/screen/search"}
                      for row in result["rows"][:5]],
            provider_id="rasff", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    def safety_gate_alerts(self, *, year=None, limit=200, skip=0, execution=None, no_cache=None):
        """healthcare safety_gate_alerts: the EU Safety Gate weekly-report index (1,122 reports
        2005→now, one cached XML). year is a local post-filter (the upstream index always serves the
        whole list); report_id in each row is the join key into safety_gate_report."""
        self._hc_only("safety_gate_alerts")
        r = healthcare.safety_gate.weekly_list_raw(year=year, limit=limit, skip=skip,
                                                   cache=self._c._cache,
                                                   no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        newest = (result["rows"] or [{}])[0]
        return self._flat_env(
            tool="safety_gate_alerts",
            input={"year": year, "limit": result["count"], "skip": skip},
            reason=(f"Safety Gate weekly-report index: {result['total']} reports in the full index"
                    + (f" matching year {year}" if year else "")
                    + f", {result['count']} returned — newest {newest.get('reference') or '—'} "
                      f"({newest.get('publication_date') or '—'}); drill into a week with safety_gate_report (report_id)"),
            result=result,
            evidence=[{"quote": f"{row['reference']} — published {row['publication_date']} (report_id {row['report_id']})",
                       "url": row["url"] or "https://ec.europa.eu/safety-gate-alerts/api/download/weeklyReport/list/xml/en"}
                      for row in result["rows"][:5]],
            provider_id="safety_gate", metas=[r["_meta"]],
            query={"source": "raw", "upstream": {"path": "/safety-gate-alerts/api/download/weeklyReport/list/xml/en",
                                                 **({"year": year} if year else {})}},
        )

    def safety_gate_report(self, *, report_id, limit=200, skip=0, execution=None, no_cache=None):
        """healthcare safety_gate_report: one Safety Gate weekly report's alerts (the detail XML —
        67 alerts for 2026-W43). Rows carry caseNumber/riskType/level/notifyingCountry/
        countryOfOrigin/onlineTrader — the company-relevant edges of the non-food product-safety
        regime; report_id comes verbatim from safety_gate_alerts rows."""
        self._hc_only("safety_gate_report")
        r = healthcare.safety_gate.weekly_detail_raw(report_id, limit=limit, skip=skip,
                                                     cache=self._c._cache,
                                                     no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        return self._flat_env(
            tool="safety_gate_report",
            input={"report_id": result["report_id"], "limit": result["count"], "skip": skip},
            reason=(f"Safety Gate report {result['report_id']} (week {result.get('report_week') or '—'} "
                    f"{result.get('report_year') or '—'}, published {result.get('report_date') or '—'}): "
                    f"{result['count']} alerts returned — product × risk × measure rows with "
                    "notifying country and country of origin; alert_id joins into the alert-detail screen"),
            result=result,
            evidence=[{"quote": f"{row['case_number'] or '—'} {row['category'] or '—'}: {row['risk_type'] or '—'} "
                                f"({row['level'] or '—'}, origin {row['country_of_origin'] or '—'})",
                       "url": row["alert_url"] or "https://ec.europa.eu/safety-gate-alerts/"}
                      for row in result["rows"][:5]],
            provider_id="safety_gate", metas=[r["_meta"]],
            query={"source": "raw", "upstream": {"path": f"/safety-gate-alerts/api/download/weeklyReport/detail/xml/{result['report_id']}"}},
        )

    # —— 0.3.53 US NPPES organizational face (the provider-master axis; NPI bridges Open Payments / LEIE) ——

    def us_npi_organizations(self, number=None, organization_name=None,
                             taxonomy_description=None, city=None, state=None,
                             postal_code=None, *, limit=20, skip=0,
                             execution=None, no_cache=None):
        """healthcare us_npi_organizations: US NPPES NPI registry, organizational records
        (npiregistry.cms.hhs.gov v2.1, keyless; enumerationType pinned to Organizational and
        rows client-filtered to NPI-2 — the registry has been observed mixing individual
        records under that flag). organization_name is the company-enrichment channel and an
        EXACT-phrase match ("Mayo" answers zero, "Mayo Clinic" answers); number is the
        deterministic exact lookup (10 digits); taxonomy_description×state is the enumeration
        walker. limit is walled 1-200 (the API SILENTLY CLAMPS >200 to 200 — measured live);
        no total echo — result_count is the page row count, enumeration walks skip to an empty
        page (skip=1200 verified live). The monthly bulk files ride the raw harvest line, not
        this face."""
        self._hc_only("us_npi_organizations")
        r = healthcare.us_npi.search_raw(number, organization_name, taxonomy_description,
                                         city, state, postal_code, limit=limit, skip=skip,
                                         cache=self._c._cache,
                                         no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        flt = ", ".join(f"{k}={v}" for k, v in
                        (("number", number), ("organization_name", organization_name),
                         ("taxonomy_description", taxonomy_description), ("city", city),
                         ("state", state), ("postal_code", postal_code)) if v)
        if result["rows"]:
            top = result["rows"][0]
            basic = top.get("basic") or {}
            tx = next((t for t in (top.get("taxonomies") or []) if t.get("primary")), None)
            reason = (f"NPPES organizational registry: {result['count']} NPI-2 rows on this page"
                      + (f" for {flt}" if flt else "")
                      + f" (skip {result['params']['skip']}, page ceiling {result['params']['limit']}); "
                        f"no total echo — enumeration walks skip to an empty page; NPI "
                        f"{top.get('number')} = {basic.get('organization_name') or '—'}"
                        + (f" ({tx.get('desc')})" if tx else "")
                        + f", status {basic.get('status') or '—'}; the authorized official and the "
                          f"state-license taxonomy blocks ride each row")
        else:
            reason = (f"NPPES organizational registry: zero NPI-2 rows"
                      + (f" for {flt}" if flt else "")
                      + " — organization_name is an exact-phrase match (a short stem answers zero; "
                        "the bulk file line covers full-corpus walks)")
        return self._flat_env(
            tool="us_npi_organizations",
            input={"number": number, "organization_name": organization_name,
                   "taxonomy_description": taxonomy_description, "city": city,
                   "state": state, "postal_code": postal_code,
                   "limit": result["params"]["limit"], "skip": result["params"]["skip"]},
            reason=reason,
            result=result,
            evidence=[{"quote": f"NPI {x.get('number')} — {(x.get('basic') or {}).get('organization_name') or '—'}"
                                + (f" · {(x.get('basic') or {}).get('status') or '—'}"
                                   f" · enumerated {str((x.get('basic') or {}).get('enumeration_date') or '—')[:10]}"),
                       "url": f"https://npiregistry.cms.hhs.gov/registry/provider-record/{x.get('number')}"}
                      for x in result["rows"][:5]],
            provider_id="us_npi", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    # —— 0.3.91 wrap batch E29: the four by-slug/static clinical faces (booklets 752/753) ——

    def ema_epar(self, slug=None, *, execution=None, no_cache=None):
        """healthcare ema_epar: EMA human EPAR — by-slug medicine identity card, or the
        universe index when slug is omitted (0.3.92: the 2,365-slug snapshot ships with
        the package, sitemap-swept booklet 754, drift-free re-verified 2026-12-07; the
        index call is offline). The card carries the EU-authoritative identity: active
        substance/INN, therapeutic areas (MeSH), EMA product number (EMEA/H/C/<n>), the
        marketing-authorisation-holder COMPANY name + full address, opinion/issued/
        revision dates, plus the Overview narrative and the EN EPAR-overview PDF pointer
        (49 PDFs on keytruda, language variants in pdf_urls). Point-query tiering: TOP
        of the by-slug family — the sitemap paged index enumerates the EPAR universe and
        the snapshot rides along."""
        self._hc_only("ema_epar")
        if slug in (None, ""):
            u = healthcare.ema.universe_raw()
            return self._flat_env(
                tool="ema_epar",
                input={"slug": None},
                reason=(f"EMA human EPAR universe: {u['count']} medicines ({u['first']} … "
                        f"{u['last']}), sitemap-swept {u['swept']}, drift-free re-verified "
                        f"{u['verified_drift_free']} — feed any slug back through ema_epar "
                        "--slug for the identity card"),
                result={k: x for k, x in u.items()},
                evidence=[{"quote": f"{u['count']} human EPAR slugs (alphabetical, "
                                   f"{u['first']} → {u['last']})",
                           "url": "https://www.ema.europa.eu/en/medicines/human/EPAR"}],
                provider_id="ema", metas=[],
                query={"source": "offline", "upstream": {"snapshot": u["sync_hint"]}},
            )
        r = healthcare.ema.epar_raw(slug, cache=self._c._cache,
                                    no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        card = result["card"]
        mah = result.get("mah") or {}
        return self._flat_env(
            tool="ema_epar",
            input={"slug": slug},
            reason=(f"EMA EPAR {result['slug']}: {result['title'] or card.get('name of medicine') or '—'}"
                    + (f" — active substance {card.get('active substance')}"
                       if card.get("active substance") else "")
                    + (f", {card.get('ema product number')}" if card.get("ema product number") else "")
                    + (f"; MAH {mah.get('name')}" if mah.get("name") else "")
                    + (f", issued {card.get('marketing authorisation issued')}"
                       if card.get("marketing authorisation issued") else "")
                    + (f"; overview PDF {'in hand' if result['overview_pdf'] else 'MISSING'}"
                       f" (+{result['pdf_count']} PDFs)")),
            result=result,
            evidence=[{"quote": (result["overview"] or "—")[:220]
                               + (f" — indications: {'; '.join(result['indications'][:3])}"
                                  if result["indications"] else ""),
                       "url": result["overview_pdf"]
                              or f"https://www.ema.europa.eu/en/medicines/human/EPAR/{result['slug']}"}],
            provider_id="ema", metas=[r["_meta"]],
            query={"source": "raw", "upstream": {"slug": result["slug"]}},
        )

    def merck_labtest(self, *, execution=None, no_cache=None):
        """healthcare merck_labtest: Merck Manual Professional laboratory reference ranges
        (the static surface of /professional/resources/normal-laboratory-values/
        laboratory-reference-ranges, keyless server-rendered). Returns the COMMONLY-USED-
        PANELS matrix (23 tests × CMP/RFP/BMP/ELEC/HFPA/LPP/AHP membership) and the
        THERAPEUTIC DRUG MONITORING table (8 drugs × low/high × critical-high, ≥/≤
        verbatim) plus the review card (Full Review, datePublished/Modified, authors).
        HONEST-SCOPE (the JS-shell law, 2026-12-04 probe): the analyte-level Blood/Urine/CSF
        reference-range tab is client-side lazy and the 78 consumer per-test pages are JS
        shells — neither is wrapped; this face returns the COMPLETE static surface."""
        self._hc_only("merck_labtest")
        r = healthcare.merck.ranges_raw(cache=self._c._cache,
                                        no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        tdm0 = (result["tdm"] or [{}])[0]
        p0 = (result["panels"] or [{}])[0]
        return self._flat_env(
            tool="merck_labtest",
            input={},
            reason=(f"Merck Manual Professional lab reference ranges ("
                    + (f"Full Review {result['full_review']}" if result["full_review"]
                       else (f"published {result['published']}" if result["published"] else "no review card"))
                    + f"): "
                    f"{result['panels_count']}-test panel matrix (e.g. {p0.get('test', '—')} "
                    f"CMP={p0.get('cmp', '—')}) + {result['tdm_count']}-drug TDM table"
                    + (f" (e.g. {list(tdm0.values())[0]} {list(tdm0.values())[1]}"
                       f"–{list(tdm0.values())[2]})" if len(tdm0) >= 3 else "")
                    + "; analyte-level tab is JS-lazy — out of scope, honestly"),
            result=result,
            evidence=[{"quote": f"{x.get('test', '—')}: CMP={x.get('cmp', '—')} RFP={x.get('rfp', '—')} "
                               f"BMP={x.get('bmp', '—')} HFPA={x.get('hfpa', '—')}",
                       "url": result["url"]}
                      for x in result["panels"][:5]],
            provider_id="merck", metas=[r["_meta"]],
            query={"source": "raw",
                   "upstream": {"path": "/professional/resources/normal-laboratory-values/laboratory-reference-ranges"}},
        )

    def nice_guidance(self, slug=None, *, execution=None, no_cache=None):
        """healthcare nice_guidance: NICE guidance landing card, by-slug (/guidance/<id>,
        keyless server-rendered; ng/ta/cg/es/ph/sg families). Returns the title, published/
        last-updated dates and the CHAPTER MAP (the readable section surface,
        /guidance/<id>/chapter/<name>). HONEST-INDEX: no keyless guidance enumeration exists
        (?page=2 → 403, sitemap without guidance) — a strict point query; the caller names
        the guidance id."""
        self._hc_only("nice_guidance")
        r = healthcare.nice.guidance_raw(slug, cache=self._c._cache,
                                         no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        ch0 = (result["chapters"] or [{}])[0]
        return self._flat_env(
            tool="nice_guidance",
            input={"slug": slug},
            reason=(f"NICE {result['slug']}: '{result['title'] or '—'}'"
                    + (f", last updated {result['last_updated']}" if result["last_updated"] else "")
                    + (f" — {result['chapters_count']} chapters readable"
                       + (f" (first: {ch0.get('title', '—')})" if ch0 else ""))
                    + "; honest-index: no keyless enumeration — the caller names the id"),
            result=result,
            evidence=[{"quote": c["title"], "url": f"https://www.nice.org.uk{c['path']}"}
                      for c in result["chapters"][:5]]
                     or [{"quote": result["title"] or "—", "url": result["url"]}],
            provider_id="nice", metas=[r["_meta"]],
            query={"source": "raw", "upstream": {"slug": result["slug"]}},
        )

    def uspstf_recommendation(self, slug=None, *, execution=None, no_cache=None):
        """healthcare uspstf_recommendation: USPSTF graded recommendation statement,
        by-slug (/uspstf/recommendation/<slug>, keyless server-rendered). Returns the graded
        summary rows (Population | Recommendation | Grade — A/B/C/D/I verbatim, never
        re-scored) and datePublished off the ld+json Article card. HONEST-INDEX: the lowest
        by-slug tier — sitemaps double-404, no enumeration door at all; the caller names the
        topic."""
        self._hc_only("uspstf_recommendation")
        r = healthcare.uspstf.recommendation_raw(slug, cache=self._c._cache,
                                                 no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        s0 = (result["summary"] or [{}])[0]
        return self._flat_env(
            tool="uspstf_recommendation",
            input={"slug": slug},
            reason=(f"USPSTF {result['slug']}: '{result['title'] or '—'}'"
                    + (f" (published {result['date_published']})" if result["date_published"] else "")
                    + (f" — {len(result['summary'])} graded population bands, grades "
                       f"{', '.join(result['grades']) or '—'}"
                       + (f"; band 1: {s0.get('population', '—')} → {s0.get('grade', '—')}"
                          if s0 else ""))
                    + "; honest-index: sitemaps double-404 — the caller names the topic"),
            result=result,
            evidence=[{"quote": f"{x['population']} — Grade {x['grade']}: "
                               f"{(x['recommendation'] or '—')[:150]}",
                       "url": result["url"]}
                      for x in result["summary"][:5]]
                     or [{"quote": result["title"] or "—", "url": result["url"]}],
            provider_id="uspstf", metas=[r["_meta"]],
            query={"source": "raw", "upstream": {"slug": result["slug"]}},
        )


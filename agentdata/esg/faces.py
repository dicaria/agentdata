"""esg faces — flat face-method mixin (0.2.6 per-domain split, moved out of client.py _Domain).

Mixed into the root _Domain (MRO assembly, see client.py); discipline: no __init__, depends only on root
internals (_flat_env/_c/_request…), method names globally unique across domains (a collision
would shadow another domain's face).
"""
import json

from ..errors import SdkError


from .. import esg  # call via the domain-module path (historical shape, kept to minimize churn)

class EsgFaces:
    def _esg_only(self, tool: str):
        if self.name != "esg":
            raise SdkError("usage_error", detail=f"{tool} is an esg-domain capability (unavailable on the {self.name} domain)")

    def eiti_companies(self, *, company_name__like=None, name=None, size=10,
                       execution=None, no_cache=None):
        """esg eiti_companies: extractives filer company candidates (EITI Datasette view_companies;
        company_name__like verbatim (%/_ yours to manage) XOR name sugar (%contains%) — same slot)."""
        self._esg_only("eiti_companies")
        deps, assembled_from = [], None
        raw_like = str(company_name__like or "").strip() or None
        nm = str(name or "").strip() or None
        if raw_like and nm:
            raise SdkError("usage_error", provider="eiti",
                           detail="company_name__like (raw channel: %/_ yours to manage) and name (sugar: %contains%) share one slot and are mutually exclusive — give only one")
        if not raw_like and not nm:
            raise SdkError("usage_error", provider="eiti",
                           detail="eiti_companies requires at least one of company_name__like or name")
        if nm:
            assembled_from = {"name": nm}
            deps.append("name sugar assembles company_name__like=%…% (contains) — retained sugar (not deprecated); "
                        "the raw channel is company_name__like (%/_ metacharacters yours to manage)")
            raw_like = f"%{nm}%"
        r = esg.eiti.companies_raw(raw_like, size=size, cache=self._c._cache,
                                         no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        top = (result["candidates"] or [None])[0]
        matched = esg.eiti.total_display(result.get("total_matches"), result.get("total_matches_capped"))
        quartet = {"source": "assembled" if assembled_from else "raw", "upstream": r["params"]}
        if assembled_from:
            quartet["assembled_from"] = assembled_from
        return self._flat_env(
            tool="eiti_companies",
            input={"company_name__like": company_name__like, "name": nm,
                   "size": result["limit_applied"]},
            reason=(f"EITI name search: {len(result['candidates'])} candidates on this page / {matched} total upstream matches, "
                    f"top {top['company_name'] or '—'}"
                    f" ({top['hq_country'] or '—'}, reported {top['first_year_reported'] or '?'}–{top['last_year_reported'] or '?'}) — candidates are not authoritative normalization"
                    if top else f"EITI name search zero hits: not in the extractives filer universe (EITI has 10,200 companies; an empty result is a legal answer)"),
            result=result,
            evidence=[{"quote": f"{c['company_name'] or '—'} ({c['hq_country'] or '—'}, {c['sectors'] or '—'})",
                       "url": "https://eiti-database.eiti.org/eiti_database/view_companies.json"}
                      for c in result["candidates"][:5]],
            provider_id="eiti", metas=[r["_meta"]],
            query=quartet, deprecations=deps or None,
        )

    def eiti_payments(self, *, eiti_id_company__exact=None, eiti_id=None,
                      company_name__like=None, name=None, size=50,
                      execution=None, no_cache=None):
        """esg eiti_payments: company->government payment rows (EITI view_payments_detailed;
        id channel eiti_id_company__exact verbatim XOR eiti_id sugar (adds the eiti_id_company: prefix),
        name channel company_name__like verbatim XOR name sugar (%contains%) — the two channels may combine, XOR within each slot)."""
        self._esg_only("eiti_payments")
        deps, assembled_from = [], {}
        raw_eid = str(eiti_id_company__exact or "").strip() or None
        raw_like = str(company_name__like or "").strip() or None
        eid = str(eiti_id or "").strip() or None
        nm = str(name or "").strip() or None
        if raw_eid and eid:
            raise SdkError("usage_error", provider="eiti",
                           detail="eiti_id_company__exact (raw channel) and eiti_id (sugar: auto-adds the eiti_id_company: prefix) share one slot and are mutually exclusive — give only one")
        if raw_like and nm:
            raise SdkError("usage_error", provider="eiti",
                           detail="company_name__like (raw channel) and name (sugar: %contains%) share one slot and are mutually exclusive — give only one")
        if not (raw_eid or raw_like or eid or nm):
            raise SdkError("usage_error", provider="eiti",
                           detail="eiti_payments requires at least one of the id channel (eiti_id_company__exact / eiti_id) "
                                  "or the name channel (company_name__like / name)"
                                  "(local safety wall: a bare scan of all 104,484 rows is served by the batch pipeline)")
        if eid:
            assembled_from["eiti_id"] = eid
            deps.append("eiti_id sugar assembles eiti_id_company__exact=eiti_id_company:<UUID> (official values carry the prefix) — "
                        "retained sugar (not deprecated); the raw channel is eiti_id_company__exact")
            raw_eid = esg.eiti._norm_id(eid)
        if nm:
            assembled_from["name"] = nm
            deps.append("name sugar assembles company_name__like=%…% (contains) — retained sugar (not deprecated); "
                        "the raw channel is company_name__like")
            raw_like = f"%{nm}%"
        r = esg.eiti.payments_raw(eiti_id_company__exact=raw_eid, company_name__like=raw_like,
                                        size=size, cache=self._c._cache,
                                        no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        countries = sorted({p["country_iso3"] for p in result["rows"] if p["country_iso3"]})
        usd = sum(p["payment_value_usd"] for p in result["rows"]
                  if isinstance(p["payment_value_usd"], (int, float)))
        total = esg.eiti.total_display(result.get("total_rows"), result.get("total_rows_capped"))
        quartet = {"source": "assembled" if assembled_from else "raw", "upstream": r["params"]}
        if assembled_from:
            quartet["assembled_from"] = assembled_from
        return self._flat_env(
            tool="eiti_payments",
            input={"eiti_id_company__exact": eiti_id_company__exact, "eiti_id": eid,
                   "company_name__like": company_name__like, "name": nm,
                   "size": result["limit_applied"]},
            reason=(f"EITI payments face: {len(result['rows'])} rows on this page / {total} total upstream rows"
                    f" ({'/'.join(countries) or '—'}; USD ~${round(usd):,} is this page's subtotal, not the full total; GFS-classified figures are comparable across batches)"
                    if result["rows"] else "EITI payments face zero hits (an empty result is a legal answer — not a filer, or the name did not match)"),
            result=result,
            evidence=[{"quote": f"{p['company_name'] or '—'} {p['year'] or '—'} -> {p['gov_entity'] or '—'}: "
                                f"{p['revenue_stream'] or '—'}" + (f" (${p['payment_value_usd']})" if p["payment_value_usd"] else ""),
                       "url": "https://eiti-database.eiti.org/eiti_database/view_payments_detailed"}
                      for p in result["rows"][:5]],
            provider_id="eiti", metas=[r["_meta"]],
            query=quartet, deprecations=deps or None,
        )

    def climatetrace_owners(self, *, name, limit=10, offset=None, execution=None, no_cache=None):
        """esg climatetrace_owners: emissions-owner candidates (Climate TRACE v7 owners;
        name/limit/offset straight through under upstream names — zero hits = empty candidates, the upstream 404 JSON is already mapped to a legal empty)."""
        self._esg_only("climatetrace_owners")
        v = str(name or "").strip()
        if not v:
            raise SdkError("usage_error", provider="climatetrace",
                           detail="climatetrace_owners requires name (company name, upstream param name)")
        r = esg.climatetrace.owners_raw(v, limit=limit, offset=offset,
                                              cache=self._c._cache,
                                              no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        top = (result["candidates"] or [None])[0]
        return self._flat_env(
            tool="climatetrace_owners", input={"name": v, "limit": result["limit_applied"],
                                               "offset": offset},
            reason=(f"Climate TRACE owner search: {len(result['candidates'])} candidates, top {top['owner_name'] or '—'}"
                    f" ({top['trace_owner_id'] or '—'}) — candidates are not authoritative normalization, the rows face trusts owner_ids; "
                    f"ordering is unstable across limits (measured 2026-10-23), fetch enough in one go"
                    if top else f"Climate TRACE zero hits: '{v}' is not in the emissions-owner universe"
                                f" (point-source sectors such as oil & gas, mining, heavy industry, power; an empty result is a legal answer)"),
            result=result,
            evidence=[{"quote": f"{c['trace_owner_id'] or '—'} = {c['owner_name'] or '—'}",
                       "url": f"https://api.climatetrace.org/v7/owners?name={v}"}
                      for c in result["candidates"][:5]],
            provider_id="climatetrace", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    def climatetrace_sources(self, *, owner_ids=None, owner_name=None, year=None, gas=None,
                             limit=50, offset=None, sectors=None, subsectors=None,
                             gadm_id=None, city_id=None, country_group=None, continent=None,
                             execution=None, no_cache=None):
        """esg climatetrace_sources: emissions-owner -> facility/aggregate emission rows (Climate TRACE v7 sources;
        owner_ids -> ownerIds verbatim (comma-joined = union with dedup) XOR owner_name sugar (resolves the first
        candidate) — two channels, one of the two required; year has no local wall for out-of-window values (upstream
        returns null, not an error); gas straight through under its own name — a non-co2e basis switches the row key
        to emissions_quantity.
        0.2.9 audit parameter expansion (2026-10-28 openapi + live probing): offset paging, sectors closed set
        validated locally (invalid values make the upstream silently return the whole corpus = a false negative),
        subsectors pass-through (upstream 400 self-validates), four location params gadm_id/city_id/
        country_group/continent pass-through (mutual exclusion upstream-proven by a 400); at least one of
        owner_ids / a filter param (soft wall against bare corpus scans)."""
        self._esg_only("climatetrace_sources")
        deps, assembled_from = [], None
        oids = str(owner_ids or "").strip() or None
        nm = str(owner_name or "").strip() or None
        if oids and nm:
            raise SdkError("usage_error", provider="climatetrace",
                           detail="owner_ids (raw channel: ownerIds comma union) and owner_name (sugar: resolves the first candidate) are mutually exclusive — give only one")
        has_filter = any(x not in (None, "") for x in
                         (sectors, subsectors, gadm_id, city_id, country_group, continent))
        if not oids and not nm and not has_filter:
            raise SdkError("usage_error", provider="climatetrace",
                           detail="climatetrace_sources requires at least one of owner_ids (E key), owner_name (company name), "
                                  "or a filter param (sectors/subsectors/gadm_id/city_id/country_group/continent)"
                                  " — a bare whole-corpus scan goes through the batch pipeline service "
                                  "(upstream allows it, but this face's politeness tier intercepts bulk corpus scans)")
        cache, nc = self._c._cache, self._c.no_cache if no_cache is None else bool(no_cache)
        metas = []
        if nm and not oids:
            s = esg.climatetrace.owners_raw(nm, limit=5, cache=cache, no_cache=nc)
            metas.append(s["_meta"])
            if not s["candidates"]:
                return self._flat_env(
                    tool="climatetrace_sources", input={"owner_ids": oids, "owner_name": nm,
                                                        "year": year, "gas": gas, "limit": limit,
                                                        "offset": offset, "sectors": sectors,
                                                        "subsectors": subsectors, "gadm_id": gadm_id,
                                                        "city_id": city_id, "country_group": country_group,
                                                        "continent": continent},
                    reason=(f"Climate TRACE emissions face zero hits: owner name '{nm}' has no candidates"
                            f" (an empty result is a legal answer — not a point-source-sector owner; use the owner_ids raw channel on the rows face)"),
                    result={"rows": [], "count": 0, "resolved_owner": None,
                            "year": year, "gas": gas or "co2e_100yr", "matched_on": None},
                    evidence=[], provider_id="climatetrace", metas=metas,
                    query={"source": "assembled", "assembled_from": {"owner_name": nm},
                           "upstream": s["params"]},
                    deprecations=["owner_name sugar resolves the first owners candidate (not authoritative normalization)",
                                  "— the raw channel is owner_ids"],
                )
            oids = s["candidates"][0]["trace_owner_id"]
            assembled_from = {"owner_name": nm, "resolved_first_candidate": oids}
            deps.append("owner_name sugar resolves the first owners candidate (not authoritative normalization) — the raw channel is owner_ids")
        r = esg.climatetrace.sources_raw(oids, year=year, gas=gas, limit=limit, offset=offset,
                                         sectors=sectors, subsectors=subsectors,
                                         gadm_id=gadm_id, city_id=city_id,
                                         country_group=country_group, continent=continent,
                                         cache=cache, no_cache=nc)
        metas.append(r["_meta"])
        result = {k: x for k, x in r.items() if k != "_meta"}
        countries = sorted({x["country"] for x in result["rows"] if x["country"]})
        is_tco2e = result.get("gas") == "co2e_100yr"
        rkey = "emissions_tco2e" if is_tco2e else "emissions_quantity"
        skey = f"{rkey}_sum"
        unit = "tCO2e (co2e_100yr basis)" if is_tco2e \
            else f"{result.get('gas')} native unit (not tCO2e — row key emissions_quantity)"
        yr_note = "" if (result["year"] or 0) >= 2021 else \
            f"; year={result['year']} is outside the data window (2021 onward) — upstream returns empty, not an error (measured 2026-10-23)"
        quartet = {"source": "assembled" if assembled_from else "raw", "upstream": r["params"]}
        if assembled_from:
            quartet["assembled_from"] = assembled_from
        return self._flat_env(
            tool="climatetrace_sources",
            input={"owner_ids": owner_ids, "owner_name": owner_name,
                   "year": result["year"], "gas": result.get("gas"), "limit": r["params"]["limit"],
                   "offset": offset, "sectors": sectors, "subsectors": subsectors,
                   "gadm_id": gadm_id, "city_id": city_id,
                   "country_group": country_group, "continent": continent},
            reason=(f"Climate TRACE emissions face: {len(result['rows'])} sources for {result['year']}"
                    f" totalling {result[skey]:,.2f} {unit}"
                    f" ({'/'.join(countries[:3]) or '—'}{'…' if len(countries) > 3 else ''}){yr_note}"
                    if result["rows"] else
                    f"Climate TRACE emissions face zero hits (an empty result is a legal answer — not a point-source-sector "
                    f"owner, or no data for that year; aggregate surfaces have source_type != point-source){yr_note}"),
            result=result,
            evidence=[{"quote": f"{x['name'] or '—'} ({x['country'] or '—'}, {x['sector'] or '—'}): "
                                + (f"{round(x[rkey]):,}" if x.get(rkey) is not None else "—")
                                + f" ({x['gas'] or ''}) {x['year'] or ''}",
                       "url": "https://api.climatetrace.org/v7/sources"}
                      for x in result["rows"][:5]],
            provider_id="climatetrace", metas=metas,
            query=quartet, deprecations=deps or None,
        )

    def eutl_datasets(self, *, execution=None, no_cache=None):
        """esg eutl_datasets: EU carbon registry official bulk-download catalog (EUTL data-download;
        zero upstream params, the whole catalog in one response — two families: Azure daily extracts x climate.ec.europa.eu yearly files; the file bodies go through the batch pipeline)."""
        self._esg_only("eutl_datasets")
        r = esg.eutl.datasets_raw(cache=self._c._cache,
                                  no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        azure = [x for x in result["rows"] if x["cadence"] == "daily"]
        yearly = [x for x in result["rows"] if x["cadence"] == "yearly"]
        static = [x for x in result["rows"] if x["cadence"] == "static"]
        top = (result["rows"] or [None])[0]
        return self._flat_env(
            tool="eutl_datasets", input={},
            reason=(f"EUTL official bulk-download catalog: {result['count']} files — {len(azure)} Azure daily extracts"
                    f" (accounts/operators/holdings csv.gz) + {len(yearly)} European Commission yearly files"
                    f" (compliance/verified emissions 2021-2025) + {len(static)} transactions file — a coordinates face, the file bodies go through the batch pipeline"
                    if result["rows"] else "EUTL catalog empty (the portal has no files — an abnormal state, not the legal-empty semantics)"),
            result=result,
            evidence=[{"quote": f"{x['name'] or '—'} ({x['cadence']}): {x['url'] or '—'}",
                       "url": "https://union-registry-data.ec.europa.eu/api/data-download"}
                      for x in result["rows"][:5]],
            provider_id="eutl", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    def epa_frs_facilities(self, *, registry_id=None, primary_name=None, state_code=None,
                           city_name=None, country_name=None, site_type_name=None, epa_region_code=None,
                           start=0, size=50, execution=None, no_cache=None):
        """esg epa_frs_facilities: FRS facility master point query (Envirofacts efservice frs_facility_site;
        seven filter columns under upstream names (all `=` exact, combinable AND) + start/size closed-interval
        paging — born flat, zero sugar; 0.3.20 audit added country_name/site_type_name/epa_region_code,
        country_name unlocking the non-US facility slice GERMANY=110)."""
        self._esg_only("epa_frs_facilities")
        r = esg.epa_frs.facilities_raw(registry_id=registry_id, primary_name=primary_name,
                                       state_code=state_code, city_name=city_name,
                                       country_name=country_name, site_type_name=site_type_name,
                                       epa_region_code=epa_region_code,
                                       start=start, size=size, cache=self._c._cache,
                                       no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k not in ("_meta", "_count_meta")}
        top = (result["rows"] or [None])[0]
        total = result.get("total_matches")
        total_s = f"{total:,}" if isinstance(total, int) else "?"
        exact_note = ("; primary_name is an exact match (the upstream contains/~ operators silently return 0 — fuzzy facility names go through the ECHO face)"
                      if primary_name else "")
        return self._flat_env(
            tool="epa_frs_facilities",
            input={"registry_id": registry_id, "primary_name": primary_name,
                   "state_code": (state_code or "").strip().upper() if state_code else None,
                   "city_name": city_name,
                   "country_name": (country_name or "").strip().upper() if country_name else None,
                   "site_type_name": (site_type_name or "").strip().upper() if site_type_name else None,
                   "epa_region_code": (epa_region_code or "").strip().upper() if epa_region_code else None,
                   "start": result["offset"],
                   "size": result["limit_applied"]},
            reason=(f"FRS facility master registry: {result['count']} rows on this page / {total_s} total matches"
                    f", top {top['primary_name'] or '—'} ({top['registry_id'] or '—'}, "
                    f"{top['std_full_address'] or top['location_address'] or '—'}) — "
                    f"registry_id is the authoritative ECHO/TRI/GHGRP convergence key{exact_note}"
                    if top else f"FRS facility master registry zero hits: 0 rows on this page / {total_s} total matches"
                                f" (an empty result is a legal answer — the name did not match, or the state has no facilities){exact_note}"),
            result=result,
            evidence=[{"quote": f"{x['registry_id'] or '—'} = {x['primary_name'] or '—'}"
                                f" ({x['std_full_address'] or x['location_address'] or '—'})",
                       "url": "https://data.epa.gov/efservice/frs_facility_site"}
                      for x in result["rows"][:5]],
            provider_id="epa_frs", metas=[r["_meta"], r["_count_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    # —— 0.3.55 MX SGM mining cadastre (dictionary slot: mx_sgm between eutl and uk_fhrs) ——

    def mx_sgm_concesiones(self, titular=None, estado=None, municipio=None, titulo=None, *,
                           limit=50, offset=0, geometry=False, execution=None, no_cache=None):
        """esg mx_sgm_concesiones: Mexican mining-concession cadastre (SGM CartoMinMex ArcGIS
        FeatureServer layer 49, keyless). 19,840 concessions live 2026-11-12 — titulo is the exact
        concession number, ctithomolo the holder company (6,117 distinct), municipio/estado the
        geography, superfic_2 hectares (8.70M ha total), inicio_de_ an epoch-ms date on the
        1899-12-30 base whose negative values reach the 1890s (inicio_fecha is the derived ISO
        date). titular/estado/municipio are case-insensitive contains; at least one filter
        required (a bare cadastre scan is a batch concern). total comes from a returnCountOnly
        call on the same where; exceeded_transfer_limit says whether more rows follow. The
        property-chain card (property-chain tarjetarpm CSV per titulo) is a batch-pipeline concern."""
        self._esg_only("mx_sgm_concesiones")
        r = esg.mx_sgm.concesiones_raw(titular, estado, municipio, titulo,
                                       limit=limit, offset=offset, geometry=geometry,
                                       cache=self._c._cache,
                                       no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k not in ("_meta", "_count_meta")}
        flt = ", ".join(f"{k}={v}" for k, v in
                        (("titular", titular), ("estado", estado), ("municipio", municipio),
                         ("titulo", titulo)) if v)
        if result["rows"]:
            top = result["rows"][0]
            ha = f"{top.get('superfic_2'):,.0f} ha" if isinstance(top.get("superfic_2"), (int, float)) else "—"
            reason = (f"SGM mining concessions: {result['total'] if result['total'] is not None else '?'} match ({flt})"
                      + f", {len(result['rows'])} returned from offset {result['offset']}"
                      + (" — MORE ROWS FOLLOW (exceededTransferLimit)" if result["exceeded_transfer_limit"] else "")
                      + f" — sample titulo {top.get('titulo') or '—'} · {top.get('ctithomolo') or '—'} · "
                        f"{top.get('municipio') or '—'}, {top.get('estado') or '—'} · {ha}"
                      + (f" · desde {top.get('inicio_fecha')}" if top.get("inicio_fecha") else "")
                      + " — ctithomolo is the holder-company join key (MX has no public RFC register key; name join, the CL/CO family)")
        else:
            reason = (f"SGM mining concessions: zero rows for ({flt}) — a legitimate empty filter "
                      "(an exact titulo that is not on the register, or a contains filter that matched nothing)")
        return self._flat_env(
            tool="mx_sgm_concesiones",
            input={"titular": titular, "estado": estado, "municipio": municipio, "titulo": titulo,
                   "limit": result["limit_applied"], "offset": offset, "geometry": bool(geometry)},
            reason=reason,
            result=result,
            evidence=[{"quote": f"titulo {x.get('titulo') or '—'} · {x.get('ctithomolo') or '—'} · "
                                f"{x.get('municipio') or '—'}, {x.get('estado') or '—'} · "
                                + (f"{x.get('superfic_2'):,.0f} ha" if isinstance(x.get("superfic_2"), (int, float)) else "—")
                                + (f" · desde {x.get('inicio_fecha')}" if x.get("inicio_fecha") else ""),
                       "url": "https://srvprodarcgisp.economia.gob.mx/portal/"}
                      for x in result["rows"][:5]],
            provider_id="mx_sgm", metas=[r["_meta"], r["_count_meta"]],
            query={"source": "raw", "upstream": {"path": "/FeatureServer/49/query", "where": result["where"]}},
        )

    # —— 0.3.53 UK FHRS food-hygiene live search (the food-safety axis joins the esg facility family) ——

    def uk_fhrs_establishments(self, name=None, address=None, rating_key=None,
                               local_authority_id=None, *, page=1, pagesize=20,
                               execution=None, no_cache=None):
        """esg uk_fhrs_establishments: UK Food Hygiene Rating Scheme live search
        (api.ratings.food.gov.uk, keyless, x-api-version 2). ~615,098 establishments live
        2026-11-10 — England/Wales/NI 0-5 ratings plus the Scottish Pass/FHIS scheme in one
        corpus, daily refresh. FHRSID is the hard key; the company join is BusinessName+
        PostCode (a weak key — no CH number rides the register). Rows carry the 26-field
        record: address + PostCode, geocode, the three sub-scores, RatingValue/Key/Date,
        RightToReply, SchemeType. Walls (measured live): postcode is NOT a query parameter —
        the endpoint answers 403 for any postcode= value while name/address/ratingKey/
        localAuthorityId all answer 200; the PostCode FIELD rides every row (filter locally).
        The face rides the fast ElasticSearch endpoint, not the slow legacy basic pager."""
        self._esg_only("uk_fhrs_establishments")
        r = esg.uk_fhrs.establishments_raw(name, address, rating_key, local_authority_id,
                                           page=page, pagesize=pagesize,
                                           cache=self._c._cache,
                                           no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        flt = ", ".join(f"{k}={v}" for k, v in
                        (("name", name), ("address", address), ("rating_key", rating_key),
                         ("local_authority_id", local_authority_id)) if v)
        if result["rows"]:
            top = result["rows"][0]
            sc = top.get("scores") or {}
            reason = (f"FHRS establishments: {result['total_count']:,} match"
                      + (f" ({flt})" if flt else " (unfiltered walk of the whole register)")
                      + f" — page {result['page']:,} of {result['total_pages']:,} ({result['count']} rows); "
                        f"FHRSID is the hard key, the company join is BusinessName+PostCode (weak); "
                        f"sample {top.get('BusinessName') or '—'} = {top.get('RatingValue') or '—'}"
                        f" (hygiene {sc.get('Hygiene')}, structural {sc.get('Structural')})")
        else:
            reason = (f"FHRS establishments: zero rows"
                      + (f" for {flt}" if flt else "")
                      + f" on page {result['page']} — a legitimate empty filter, or a page past the end "
                        f"(the corpus carries {result['total_count']:,} establishments)")
        return self._flat_env(
            tool="uk_fhrs_establishments",
            input={"name": name, "address": address, "rating_key": rating_key,
                   "local_authority_id": local_authority_id,
                   "page": result["page"], "pagesize": result["page_size"]},
            reason=reason,
            result=result,
            evidence=[{"quote": f"[{x.get('FHRSID')}] {x.get('BusinessName') or '—'}"
                                + f" — {x.get('BusinessType') or '—'} · {x.get('RatingValue') or '—'}"
                                  f" ({str(x.get('RatingDate') or '—')[:10]}) · {x.get('PostCode') or '—'}",
                       "url": f"https://ratings.food.gov.uk/business/{x.get('FHRSID')}"}
                      for x in result["rows"][:5]],
            provider_id="uk_fhrs", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    # —— 0.3.100 E36 environmental trio (lexicographic like the FLAT table: copernicus_cdse_products <
    #    gb_environment_agency_stations < met_no_weatherapi_locationforecast < met_no_weatherapi_sunrise;
    #    naming law + upstream evidence in cli.py's register header) ——
    def copernicus_cdse_products(self, collection=None, since=None, until=None, *,
                                 limit=10, offset=0, execution=None, no_cache=None):
        """esg copernicus_cdse_products: Sentinel product-catalogue search (CDSE OData v1 /Products,
        keyless). collection rides the NAVIGATION property Collection/Name (bare CollectionName makes
        the upstream 400 self-report the "Parameters should start with $" enum — 枚举先问律); an unknown
        collection VALUE also 400s self-describing ("Invalid value: SENTINEL-99"), so it passes through
        verbatim with no local closed set. since/until bound ContentDate/Start; rows carry S3Path (the
        DIRECT object path /eodata/…) + Checksum + Footprint; $orderby=PublicationDate desc pinned
        (freshness use case) — offset walks $skip, next_page mirrors the upstream @odata.nextLink."""
        self._esg_only("copernicus_cdse_products")
        r = esg.copernicus_cdse.products_raw(collection, since, until, limit=limit, offset=offset,
                                             cache=self._c._cache,
                                             no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        flt = ", ".join(f"{k}={v}" for k, v in
                        (("collection", collection), ("since", since), ("until", until)) if v)
        if result["rows"]:
            top = result["rows"][0]
            reason = (f"CDSE product catalogue: {result['count']} rows from offset {result['offset']} ({flt})"
                      + (" — MORE FOLLOW (@odata.nextLink -> walk --offset)" if result["next_page"] else "")
                      + f" — sample {top.get('Name') or '—'}"
                        f" ({(top.get('ContentLength') or 0):,} B, published {str(top.get('PublicationDate') or '—')[:19]})"
                      + (f", S3Path {top.get('S3Path') or '—'}" if top.get("S3Path") else "")
                      + " — S3Path is the direct object path (the download coordinate), Id the stable UUID")
        else:
            reason = (f"CDSE product catalogue: zero rows ({flt}) — a legitimate empty window/collection"
                      " (or the collection value is misspelled: invalid values 400 self-describing, not empty)")
        return self._flat_env(
            tool="copernicus_cdse_products",
            input={"collection": collection, "since": since, "until": until,
                   "limit": result["limit_applied"], "offset": result["offset"]},
            reason=reason,
            result=result,
            evidence=[{"quote": f"{x.get('Name') or '—'} · pub {str(x.get('PublicationDate') or '—')[:19]}"
                                + (f" · {x.get('S3Path')}" if x.get("S3Path") else ""),
                       "url": "https://catalogue.dataspace.copernicus.eu/odata/v1/Products"}
                      for x in result["rows"][:5]],
            provider_id="copernicus_cdse", metas=[r["_meta"]],
            query={"source": "raw", "upstream": {"odata": result["params"]}},
        )

    def gb_environment_agency_stations(self, search=None, catchment_name=None, river_name=None,
                               town=None, *, limit=20, offset=0, execution=None, no_cache=None):
        """esg gb_environment_agency_stations: England river/sea monitoring-station register search
        (Environment Agency flood-monitoring /id/stations, JSON-LD, keyless). 5,559 stations live
        2026-12-09; stationReference (e.g. 1029TH) + RLOIid are the hard keys, measures[] rides
        every row (parameter + unitName + period — the readings vocabulary). search= is the
        text-search channel; catchmentName/riverName/town are EXACT string matches (riverName
        values carry the 'River ' prefix — 'River Dikler', not 'Dikler'). THE JOIN-BUDGET LAW
        (measured 2026-12-09): upstream _limit/_offset count station×measure join rows, not
        stations — so limit/offset are LOCAL slices over one fetch per filter set and `total` is
        the exact number of matching stations. THE READINGS WALL (measured 2026-12-08):
        /data/readings answers bare latest/parameter filters but every station/measure URI
        filter is dead (bare notation 500, full URI 200 items:[], csv mirror 0 B, _since 500) —
        a readings face would be a false-negative trap, so the corpus rides the batch pipeline;
        this face is the register/entity keys."""
        self._esg_only("gb_environment_agency_stations")
        r = esg.gb_environment_agency.stations_raw(search, catchment_name, river_name, town,
                                                   limit=limit, offset=offset, cache=self._c._cache,
                                                   no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        flt = ", ".join(f"{k}={v}" for k, v in
                        (("search", search), ("catchment_name", catchment_name),
                         ("river_name", river_name), ("town", town)) if v)
        scope = flt or "the whole register"
        total, count, off = result["total"], result["count"], result["offset"]
        if result["rows"]:
            top = result["rows"][0]
            ms = top.get("measures") or []
            reason = (f"EA monitoring stations: {count} of {total} matching ({scope}), slice at offset {off}"
                      + (" — MORE FOLLOW (walk --offset; every slice rides the one cached fetch)"
                         if off + count < total else " — complete")
                      + "; stationReference is the hard key, measures[] rides every row; "
                        f"sample {top.get('label') or '—'} [{top.get('stationReference') or '—'}] "
                        f"({top.get('riverName') or '—'}, {top.get('catchmentName') or '—'}) "
                        f"with {len(ms)} measure(s)"
                      + " — the readings channel is NOT a face (station/measure URI filters dead upstream, "
                        "200-empty/500 measured 2026-12-08): take readings through the batch pipeline")
        elif total:
            reason = (f"EA monitoring stations: offset {off} is past the {total} matching stations ({scope}) — "
                      "an empty SLICE, not an empty register (walk from --offset 0)")
        else:
            reason = (f"EA monitoring stations: zero matching ({scope}) — a legitimate empty (filters are EXACT "
                      "matches; riverName is matched verbatim — most values carry the 'River ' prefix, e.g. 'River Dikler'; "
                      "walk unfiltered or use --search)")
        return self._flat_env(
            tool="gb_environment_agency_stations",
            input={"search": search, "catchment_name": catchment_name,
                   "river_name": river_name, "town": town,
                   "limit": result["limit_applied"], "offset": off},
            reason=reason,
            result=result,
            evidence=[{"quote": f"[{x.get('stationReference') or '—'}] {x.get('label') or '—'}"
                                f" — {x.get('riverName') or '—'} · {x.get('catchmentName') or '—'}"
                                f" · {len(x.get('measures') or [])} measures"
                                + (f" · {x.get('town')}" if x.get("town") else ""),
                       "url": str(x.get("@id") or "https://environment.data.gov.uk/flood-monitoring/id/stations")}
                      for x in result["rows"][:5]],
            provider_id="gb_environment_agency", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    def met_no_weatherapi_locationforecast(self, lat, lon, *, execution=None, no_cache=None):
        """esg met_no_weatherapi_locationforecast: global point forecast (MET Norway locationforecast
        2.0/compact, GeoJSON, keyless). units self-carries the properties.meta.units dict (air_temperature
        celsius, precipitation_amount mm, …); timeseries[] verbatim (~90 hourly steps) each with
        data.instant.details + next_1_hours/next_6_hours summaries. lat/lon rounded to 4 decimals
        locally (the upstream's own grid rule). nowcast 2.0 is NOT here: its data path serves its
        documentation page byte-identical (200 text/html, any point, any Accept — the doc-page shadow,
        measured 2026-12-08; 3.0 unsupported) — locationforecast 2.0 + sunrise 3.0 are the live pair."""
        self._esg_only("met_no_weatherapi_locationforecast")
        r = esg.met_no.locationforecast_raw(lat, lon, cache=self._c._cache,
                                                    no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        ts = result["timeseries"]
        first = ts[0] if ts else None
        det = ((first or {}).get("data") or {}).get("instant") or {}
        units = result.get("units") or {}
        u = ", ".join(f"{k} {units[k]}" for k in list(units)[:3])
        return self._flat_env(
            tool="met_no_weatherapi_locationforecast",
            input={"lat": result["lat"], "lon": result["lon"]},
            reason=(f"MET Norway locationforecast: {len(ts)} hourly steps for ({result['lat']}, {result['lon']})"
                    + (f" — units self-carried ({u}…)" if u else "")
                    + (f"; first step {str((first or {}).get('time') or '—')[:16]} "
                       f"{json.dumps(det.get('details') or {}, ensure_ascii=False)[:80]}" if first else " — empty timeseries (abnormal, not the legal-empty semantics)")),
            result=result,
            evidence=[{"quote": f"{str((x.get('time') or '—'))[:16]} instant "
                                + json.dumps((((x.get("data") or {}).get("instant") or {}).get("details") or {}),
                                             ensure_ascii=False)[:110],
                       "url": f"https://api.met.no/weatherapi/locationforecast/2.0/compact?lat={result['lat']}&lon={result['lon']}"}
                      for x in ts[:5]],
            provider_id="met_no", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    def met_no_weatherapi_sunrise(self, lat, lon, date, *, offset=None, execution=None, no_cache=None):
        """esg met_no_weatherapi_sunrise: per-date sun times for a point (MET Norway sunrise 3.0/sun,
        keyless). date = YYYY-MM-DD (required); offset = +HH:MM UTC offset (optional — the API answered
        200 without it, measured 2026-12-08). 3.0 speaks JSON only under Accept: application/json
        (declared op-level); sunrise 2.0 is end-of-lifed with the honest 404 self-report. licenseURL
        self-carries https://api.met.no/license_data.html (NLOD 2.0 + CC BY 4.0)."""
        self._esg_only("met_no_weatherapi_sunrise")
        r = esg.met_no.sunrise_raw(lat, lon, date, offset=offset,
                                           cache=self._c._cache,
                                           no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        sun = result.get("sun") or {}
        sr = (sun.get("sunrise") or {}).get("time") or "—"
        ss = (sun.get("sunset") or {}).get("time") or "—"
        return self._flat_env(
            tool="met_no_weatherapi_sunrise",
            input={"lat": result["lat"], "lon": result["lon"], "date": result["date"],
                   "offset": offset},
            reason=(f"MET Norway sunrise: {sr} -> {ss} at ({result['lat']}, {result['lon']}) on {result['date']}"
                    f" — licence self-carried ({result.get('licenseURL') or '—'})"),
            result=result,
            evidence=[{"quote": f"sunrise {sr} / sunset {ss} / solarnoon "
                                f"{(sun.get('solarnoon') or {}).get('time') or '—'}",
                       "url": f"https://api.met.no/weatherapi/sunrise/3.0/sun?lat={result['lat']}&lon={result['lon']}&date={result['date']}"},
                      {"quote": f"licenseURL {result.get('licenseURL') or '—'} (NLOD 2.0 + CC BY 4.0, credit MET Norway)",
                       "url": "https://api.met.no/doc/License"}],
            provider_id="met_no", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    # ---------- 0.2.0 flat face commands (legal: source-qualified names + upstream param names verbatim + our defaults) ----------

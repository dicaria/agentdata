"""training faces — flat face-method mixin (the tenth local domain, 0.3.124).

The education / skills / qualification cluster, consolidated from company (8) and economy (9) — the user's
2026-12-25 ruling that these faces belong under training (the Hub training.* content tools ride the same
domain, RFC-004). Zero renames: only the domain prefix of the command changed (the us_fmcsa_carriers
precedent, 0.3.54). THE PII RED LINE rides with us_ra_sponsors: the source's personal-contact columns
are never projected.

Mixed into the root _Domain (MRO assembly, see client.py); discipline: no __init__, depends only on root
internals (_flat_env/_c/_request…), method names globally unique across domains (a collision
would shadow another domain's face).
"""
from ..errors import SdkError

from .. import training  # call via the domain-module path (historical shape, kept to minimize churn)

class TrainingFaces:
    def _training_only(self, tool: str):
        if self.name != "training":
            raise SdkError("usage_error", detail=f"{tool} is a training-domain capability (unavailable on the {self.name} domain)")

    # ---------- 0.3.95 E32 ESCO taxonomy search (the EU skills/occupations vocabulary; THE HOST LAW in the module) ----------

    def esco_search(self, *, text, type="occupation", language="en", limit=20, offset=0,
                    execution=None, no_cache=None):
        """training esco_search: ESCO taxonomy search (ec.europa.eu/esco/api — NOT
        esco.ec.europa.eu, the new portal domain whose /api/* is a styled HTML 404, THE HOST
        LAW). text matches labels in the requested language; type is SINGULAR from
        occupation|skill|competence (plurals 400 with a body naming no enum; competence is
        accepted-but-empty upstream — total=None honestly); occupation rows carry the
        ISCO-anchored code + broaderOccupation parent URI, skill rows carry NO code and point
        up via broaderHierarchyConcept (ISCED-F) + hasSkillType/hasReuseLevel;
        preferred_label is the multilingual dict verbatim. HAL response; limit/offset paging
        (5 and 20 observed honored live)."""
        self._training_only("esco_search")
        r = training.esco.search_raw(text, type=type, language=language, limit=limit,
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

    # ---------- 0.3.122 E56 ESCO bulk bundle (19 tables / 181,562 rows; v1.2.1) ----------

    def eu_esco_bundle(self, *, execution=None, no_cache=None):
        """training eu_esco_bundle: the ESCO classification as a bulk dataset — the inventory of the
        19 CSV tables of the official English bundle (v1.2.1: 181,562 rows — occupations 3,043,
        skills 13,960, occupationSkillRelations 126,051, skillSkillRelations 5,818, skillGroups
        640, skillsHierarchy 640, ISCOGroups 619, the collections …). THE BUNDLE-NAME LAW: the
        version is read from the portal's download page and rides the cache key; the bundle is
        fetched whole (10.0 MB) and cached 7 days. Licence: free-with-attribution (ESCO FAQ,
        Commission Decision 2011/833/EU — the acknowledgement statement must be published)."""
        self._training_only("eu_esco_bundle")
        r = training.eu_esco.bundle_raw(cache=self._c._cache,
                                       no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        tables = result["tables"]
        top = max(tables, key=lambda t: t["rows"]) if tables else None
        reason = (f"ESCO {result['version']} English bundle: {result['tables_total']} table(s), "
                  f"{result['rows_total']:,} rows"
                  + (f" — largest {top['table']} ({top['rows']:,} rows, {top['columns']} cols)" if top else ""))
        return self._flat_env(
            tool="eu_esco_bundle", input={"language": "en", "format": "csv"},
            reason=reason, result=result,
            evidence=[{"quote": f"{t['table']} · {t['rows']:,} rows · {t['columns']} cols",
                       "url": result["source_url"]} for t in tables[:5]],
            provider_id="eu_esco", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    def eu_esco_occupation_skills(self, *, occupation=None, relation_type=None, q=None, limit=20, offset=0,
                                  execution=None, no_cache=None):
        """training eu_esco_occupation_skills: the ESCO occupation->skill relation table (126,051
        rows) — occupationUri, occupationLabel, relationType (hasEssentialSkill /
        hasOptionalSkill), skillType, skillUri, skillLabel. occupation matches the occupationLabel
        exactly (case-insensitive); relation_type filters; q is a lowercase substring over any
        cell. Licence: free-with-attribution (the ESCO FAQ statement)."""
        self._training_only("eu_esco_occupation_skills")
        r = training.eu_esco.occupation_skills_raw(
            occupation=occupation, relation_type=relation_type, q=q, limit=limit, offset=offset,
            cache=self._c._cache, no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        rows = result["rows"]
        top = (rows or [None])[0]
        reason = (f"ESCO {result['version']} occupation->skill relations"
                  + (f" for {result['params']['occupation']!r}" if result["params"].get("occupation") else "")
                  + (f" ({result['params']['relation_type']})" if result["params"].get("relation_type") else "")
                  + f": {result['count']} of {result['matched_total']:,}"
                  + (f", top {top.get('skill_label') or '—'} · {top.get('relation_type') or '—'}" if top else " (none)")
                  + f" — {result['rows_total']:,} rows")
        return self._flat_env(
            tool="eu_esco_occupation_skills",
            input={"occupation": result["params"]["occupation"], "relation_type": result["params"]["relation_type"],
                   "q": result["params"]["q"], "limit": result["params"]["limit"], "offset": result["params"]["offset"]},
            reason=reason, result=result,
            evidence=[{"quote": f"{x.get('occupation_label') or '—'} · {x.get('relation_type') or '—'} · "
                                f"{x.get('skill_label') or '—'}", "url": x.get("skilluri") or result["source_url"]}
                      for x in rows[:5]],
            provider_id="eu_esco", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    def eu_esco_occupations(self, *, q=None, fields=None, limit=20, offset=0, execution=None, no_cache=None):
        """training eu_esco_occupations: the ESCO occupations table (3,043 rows) — conceptUri,
        iscoGroup, preferredLabel, altLabels, status, description, definition, code (the
        ISCO-anchored ESCO code), naceCode. q is a lowercase substring over any row (slow path);
        fields projects. Licence: free-with-attribution (the ESCO FAQ statement)."""
        self._training_only("eu_esco_occupations")
        r = training.eu_esco.occupations_raw(q=q, fields=fields, limit=limit, offset=offset, cache=self._c._cache,
                                            no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        rows = result["rows"]
        top = (rows or [None])[0]
        reason = (f"ESCO {result['version']} occupations: {result['count']} of {result['matched_total']:,}"
                  + (f" matching {result['params']['q']!r}" if result["params"].get("q") else "")
                  + (f", top {top.get('preferred_label') or '—'} [{top.get('code') or '—'}]" if top else " (none)")
                  + f" — {result['rows_total']:,} occupations")
        return self._flat_env(
            tool="eu_esco_occupations",
            input={"q": result["params"]["q"], "fields": result["params"]["fields"],
                   "limit": result["params"]["limit"], "offset": result["params"]["offset"]},
            reason=reason, result=result,
            evidence=[{"quote": f"{x.get('preferred_label') or '—'} [{x.get('code') or '—'}] · "
                                f"{(x.get('description') or '')[:100]}", "url": x.get("concepturi") or result["source_url"]}
                      for x in rows[:5]],
            provider_id="eu_esco", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    def eu_esco_skills(self, *, skill_type=None, q=None, fields=None, limit=20, offset=0,
                       execution=None, no_cache=None):
        """training eu_esco_skills: the ESCO skills table (13,960 rows) — conceptUri, skillType
        (knowledge / skill / attitude), reuseLevel (transversal / cross-sector / occupation-specific /
        sector-specific), preferredLabel, altLabels, description, definition. skill_type filters
        exactly; q is a lowercase substring over any row; fields projects. Licence:
        free-with-attribution (the ESCO FAQ statement)."""
        self._training_only("eu_esco_skills")
        r = training.eu_esco.skills_raw(skill_type=skill_type, q=q, fields=fields, limit=limit, offset=offset,
                                       cache=self._c._cache,
                                       no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        rows = result["rows"]
        top = (rows or [None])[0]
        reason = (f"ESCO {result['version']} skills"
                  + (f" ({result['params']['skill_type']})" if result["params"].get("skill_type") else "")
                  + f": {result['count']} of {result['matched_total']:,}"
                  + (f" matching {result['params']['q']!r}" if result["params"].get("q") else "")
                  + (f", top {top.get('preferred_label') or '—'} · {top.get('skill_type') or '—'} · "
                     f"{top.get('reuse_level') or '—'}" if top else " (none)")
                  + f" — {result['rows_total']:,} rows")
        return self._flat_env(
            tool="eu_esco_skills",
            input={"skill_type": result["params"]["skill_type"], "q": result["params"]["q"],
                   "fields": result["params"]["fields"], "limit": result["params"]["limit"],
                   "offset": result["params"]["offset"]},
            reason=reason, result=result,
            evidence=[{"quote": f"{x.get('preferred_label') or '—'} · {x.get('skill_type') or '—'} · "
                                f"{x.get('reuse_level') or '—'}", "url": x.get("concepturi") or result["source_url"]}
                      for x in rows[:5]],
            provider_id="eu_esco", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    def eu_esco_table(self, *, table, q=None, fields=None, limit=20, offset=0, execution=None, no_cache=None):
        """training eu_esco_table: any one table of the ESCO bundle as rows (eu_esco_bundle lists
        them) — e.g. skillGroups_en, skillsHierarchy_en, ISCOGroups_en, broaderRelationsOccPillar_en,
        skillSkillRelations_en, the skill collections. The publisher's header names folded to snake
        case; q is a lowercase substring over any cell; fields projects. Licence:
        free-with-attribution (the ESCO FAQ statement)."""
        self._training_only("eu_esco_table")
        r = training.eu_esco.table_raw(table, q=q, fields=fields, limit=limit, offset=offset, cache=self._c._cache,
                                      no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        rows = result["rows"]
        top = (rows or [None])[0]
        reason = (f"ESCO {result['version']} {result['table']}: {result['count']} of {result['matched_total']:,} row(s)"
                  + (f" matching {result['params']['q']!r}" if result["params"].get("q") else "")
                  + (f", top {' · '.join(str(v) for v in list(top.values())[:3] if v)}" if top else " (none)")
                  + f" — {result['rows_total']:,} rows")
        return self._flat_env(
            tool="eu_esco_table",
            input={"table": result["table"], "q": result["params"]["q"], "fields": result["params"]["fields"],
                   "limit": result["params"]["limit"], "offset": result["params"]["offset"]},
            reason=reason, result=result,
            evidence=[{"quote": " · ".join(str(v)[:80] for v in list(x.values())[:3] if v),
                       "url": result["source_url"]} for x in rows[:5]],
            provider_id="eu_esco", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    # ---------- 0.3.123 E57 France compétences certification registers (RNCP + Répertoire spécifique) ----------

    def fr_rncp_certifications(self, *, q=None, level=None, state=None, text=False, limit=20, offset=0,
                               execution=None, no_cache=None):
        """training fr_rncp_certifications: France's Répertoire national des certifications
        professionnelles (26,048 fiches in the 2026-12-24 export) — numero_fiche (RNCP11106),
        intitule, type, the European qualification level (NIV6), NSF field codes, ROME occupation
        codes, the awarding bodies. THE LATEST-EXPORT LAW: the newest export-fiches-rncp-*.zip is
        read off the data.gouv.fr dataset record and its date rides the result. THE STREAMING LAW:
        the 487 MB XML is parsed element by element; --q scans the whole register (seconds).
        level filters the niveau exactly (NIV3 … NIV8); state on ETAT_FICHE; --text adds the long
        narrative fields. Licence: free-with-attribution (Licence Ouverte 2.0)."""
        self._training_only("fr_rncp_certifications")
        r = training.fr_rncp.certifications_raw(q=q, level=level, state=state, text=text, limit=limit, offset=offset,
                                              cache=self._c._cache,
                                              no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        rows = result["rows"]
        top = (rows or [None])[0]
        reason = (f"RNCP ({result['export_date']} export): {result['count']} of {result['matched_total']:,} certification(s)"
                  + (f" at {result['params']['level']}" if result["params"].get("level") else "")
                  + (f" ({result['params']['state']})" if result["params"].get("state") else "")
                  + (f" matching {result['params']['q']!r}" if result["params"].get("q") else "")
                  + (f", top {top.get('numero_fiche')} · {(top.get('intitule') or '—')[:60]} · "
                     f"{top.get('niveau_libelle') or '—'}" if top else " (none)")
                  + f" — {result['rows_total']:,} fiches in the register")
        return self._flat_env(
            tool="fr_rncp_certifications",
            input={"q": result["params"]["q"], "level": result["params"]["level"], "state": result["params"]["state"],
                   "limit": result["params"]["limit"], "offset": result["params"]["offset"]},
            reason=reason, result=result,
            evidence=[{"quote": f"{x.get('numero_fiche')} · {(x.get('intitule') or '—')[:70]} · "
                                f"{x.get('niveau') or '—'} · {(x.get('certificateurs') or [{}])[0].get('nom') or '—'}",
                       "url": "https://www.data.gouv.fr/fr/datasets/repertoire-national-des-certifications-professionnelles-et-repertoire-specifique/"}
                      for x in rows[:5]],
            provider_id="fr_rncp", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    def fr_rs_records(self, *, q=None, state=None, text=False, limit=20, offset=0, execution=None, no_cache=None):
        """training fr_rs_records: the Répertoire spécifique (5,109 fiches in the 2026-12-24 export) —
        the certificates of short training courses: numero_fiche (RS5101), intitule, FORMACODE
        training-subject codes, NSF codes, the certificateurs with their SIRET, the partner training
        organisations (count and the first five: name + SIRET + habilitation). THE LATEST-EXPORT
        LAW and THE STREAMING LAW as on fr_rncp_certifications. Licence: free-with-attribution
        (Licence Ouverte 2.0)."""
        self._training_only("fr_rs_records")
        r = training.fr_rncp.records_raw(q=q, state=state, text=text, limit=limit, offset=offset, cache=self._c._cache,
                                       no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        rows = result["rows"]
        top = (rows or [None])[0]
        reason = (f"Répertoire spécifique ({result['export_date']} export): {result['count']} of {result['matched_total']:,} record(s)"
                  + (f" ({result['params']['state']})" if result["params"].get("state") else "")
                  + (f" matching {result['params']['q']!r}" if result["params"].get("q") else "")
                  + (f", top {top.get('numero_fiche')} · {(top.get('intitule') or '—')[:60]}" if top else " (none)")
                  + f" — {result['rows_total']:,} fiches in the register")
        return self._flat_env(
            tool="fr_rs_records",
            input={"q": result["params"]["q"], "state": result["params"]["state"],
                   "limit": result["params"]["limit"], "offset": result["params"]["offset"]},
            reason=reason, result=result,
            evidence=[{"quote": f"{x.get('numero_fiche')} · {(x.get('intitule') or '—')[:70]}",
                       "url": "https://www.data.gouv.fr/fr/datasets/repertoire-national-des-certifications-professionnelles-et-repertoire-specifique/"}
                      for x in rows[:5]],
            provider_id="fr_rncp", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    # ---------- 0.3.123 E57 Ofqual register of regulated qualifications (organisations + qualifications) ----------
    def gb_ofqual_units(self, *, level=None, owner=None, ssa=None, q=None, text=False, fields=None,
                        live=False, limit=20, offset=0, execution=None, no_cache=None):
        """training gb_ofqual_units: the register's unit table as rows - 305,132 units behind the
        regulated qualifications (the teaching/assessment granularity the qualification rows
        only name): unit key, owner, title, level, GLH, credit value, withdrawal date, sector
        (SSA). THE STREAMING LAW: the 111 MB nightly file is scanned in a single pass, only the
        slice is materialised. Default projection = the 12-column core; --text adds Learning
        Outcomes (bounded 4000 chars, 35% carry none); --fields projects any of the 13. Licence:
        Open Government Licence v3.0."""
        self._training_only("gb_ofqual_units")
        r = training.gb_ofqual.units_raw(level=level, owner=owner, ssa=ssa, q=q, text=text,
                                         fields=fields, live=live, limit=limit, offset=offset,
                                         cache=self._c._cache,
                                         no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        rows = result["rows"]
        why = (", live only" if live else "") + (", text" if text else "")
        return self._flat_env(
            tool="gb_ofqual_units",
            input={"level": level, "owner": owner, "ssa": ssa, "q": q, "text": bool(text),
                   "fields": fields, "live": bool(live), "limit": limit, "offset": offset},
            reason=(f"Ofqual units register{why}: {result['matched_total']} of {result['rows_total']} units "
                    f"matched - offset {result['params']['offset']} returned {len(rows)} "
                    f"(projection {result['projection']})"),
            result=result,
            evidence=[{"quote": f"{x.get('unit_key')} - {x.get('title')} - {x.get('unit_level')}"
                               + (f" - SSA {x.get('unit_ssa')}" if x.get("unit_ssa") else ""),
                       "url": "https://www.gov.uk/find-a-regulated-qualification"} for x in rows[:5]],
            provider_id="gb_ofqual", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    def gb_ofqual_qualification_units(self, *, unit=None, qn=None, q=None, limit=20, offset=0,
                                      execution=None, no_cache=None):
        """training gb_ofqual_qualification_units: the qualification <-> unit join of the register
        (816,544 rows; 305,132 units x 46,078 qualifications) - every Unit Key x every
        Qualification Number that references it. unit/qn filter exactly; together they answer
        "is this unit part of this qualification". q is a lowercase substring over either
        column. Licence: Open Government Licence v3.0."""
        self._training_only("gb_ofqual_qualification_units")
        r = training.gb_ofqual.qualification_units_raw(unit=unit, qn=qn, q=q, limit=limit, offset=offset,
                                                       cache=self._c._cache,
                                                       no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        rows = result["rows"]
        return self._flat_env(
            tool="gb_ofqual_qualification_units",
            input={"unit": unit, "qn": qn, "q": q, "limit": limit, "offset": offset},
            reason=(f"Ofqual qualification-unit join: {result['matched_total']} of {result['rows_total']} rows "
                    f"matched - offset {result['params']['offset']} returned {len(rows)}"),
            result=result,
            evidence=[{"quote": f"{x.get('unit_key')} -> {x.get('qualification_number')}",
                       "url": "https://www.gov.uk/find-a-regulated-qualification"} for x in rows[:5]],
            provider_id="gb_ofqual", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )


    def gb_ofqual_organisations(self, *, status=None, q=None, limit=20, offset=0, execution=None, no_cache=None):
        """training gb_ofqual_organisations: Ofqual's Register of Regulated Qualifications — the
        awarding organisations (352 x 19 columns: recognition number RN, name, legal name, acronym,
        website, head office, Ofqual status and recognition dates, CCEA status). THE
        DOWNLOADS-ARE-THE-REGISTER LAW: the flat files GOV.UK's find-a-regulated-qualification page
        publishes. status filters Ofqual Status exactly (Recognised / Surrendered …). Licence:
        free-with-attribution (Open Government Licence v3.0, the GOV.UK footer statement)."""
        self._training_only("gb_ofqual_organisations")
        r = training.gb_ofqual.organisations_raw(status=status, q=q, limit=limit, offset=offset, cache=self._c._cache,
                                               no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        rows = result["rows"]
        top = (rows or [None])[0]
        reason = (f"Ofqual awarding organisations: {result['count']} of {result['matched_total']}"
                  + (f" ({result['params']['status']})" if result["params"].get("status") else "")
                  + (f" matching {result['params']['q']!r}" if result["params"].get("q") else "")
                  + (f", top {top.get('recognition_number')} · {top.get('name') or '—'} · {top.get('ofqual_status') or '—'}"
                     if top else " (none)")
                  + f" — {result['rows_total']} in the register")
        return self._flat_env(
            tool="gb_ofqual_organisations",
            input={"status": result["params"]["status"], "q": result["params"]["q"],
                   "limit": result["params"]["limit"], "offset": result["params"]["offset"]},
            reason=reason, result=result,
            evidence=[{"quote": f"{x.get('recognition_number')} · {x.get('name') or '—'} · {x.get('ofqual_status') or '—'}",
                       "url": x.get("website") or "https://www.gov.uk/find-a-regulated-qualification"} for x in rows[:5]],
            provider_id="gb_ofqual", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    def gb_ofqual_qualifications(self, *, org=None, status=None, level=None, apprenticeship=None, q=None, fields=None,
                                limit=20, offset=0, execution=None, no_cache=None):
        """training gb_ofqual_qualifications: the regulated qualifications (53,448 x 36 columns): the
        qualification number (QAN), title, owner organisation (by recognition number), level and
        EQF level, type, credits, sector subject area, status and dates — and the Apprenticeship
        Standard a qualification maps to (ST0072 Customer service practitioner …). THE PROJECTION
        LAW: default = the 20-column core; --fields projects any subset. org / status / level filter
        exactly; apprenticeship=true keeps only qualifications carrying a standard. Licence:
        free-with-attribution (Open Government Licence v3.0)."""
        self._training_only("gb_ofqual_qualifications")
        r = training.gb_ofqual.qualifications_raw(org=org, status=status, level=level, apprenticeship=apprenticeship,
                                                q=q, fields=fields, limit=limit, offset=offset, cache=self._c._cache,
                                                no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        rows = result["rows"]
        top = (rows or [None])[0]
        reason = (f"Ofqual qualifications: {result['count']} of {result['matched_total']:,}"
                  + (f" by {result['params']['org']}" if result["params"].get("org") else "")
                  + (f" ({result['params']['level']})" if result["params"].get("level") else "")
                  + (f" ({result['params']['status']})" if result["params"].get("status") else "")
                  + (" (with an Apprenticeship Standard)" if result["params"].get("apprenticeship") else "")
                  + (f" matching {result['params']['q']!r}" if result["params"].get("q") else "")
                  + (f", top {top.get('qualification_number')} · {(top.get('qualification_title') or '—')[:60]} · "
                     f"{top.get('qualification_level') or '—'}" if top else " (none)")
                  + f" — {result['rows_total']:,} in the register; projection {result['projection']}")
        return self._flat_env(
            tool="gb_ofqual_qualifications",
            input={"org": result["params"]["org"], "status": result["params"]["status"], "level": result["params"]["level"],
                   "apprenticeship": result["params"]["apprenticeship"], "q": result["params"]["q"],
                   "limit": result["params"]["limit"], "offset": result["params"]["offset"]},
            reason=reason, result=result,
            evidence=[{"quote": f"{x.get('qualification_number')} · {(x.get('qualification_title') or '—')[:70]} · "
                                f"{x.get('owner_organisation_name') or '—'}",
                       "url": "https://www.gov.uk/find-a-regulated-qualification"} for x in rows[:5]],
            provider_id="gb_ofqual", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    # ---------- 0.3.127 E61 U.S. Department of Education DAPIP — the accreditation register: one cached
    # download (three CSVs) + the agencies feed; THE PII RED LINE (campus administrator contact columns and
    # the agencies feed's staff login are never projected); THE DERIVED-STATE and JOIN laws ----------

    def us_dapip_accreditation_actions(self, *, dapip_id=None, agency_id=None, action=None, since=None,
                                       unitid=None, state=None, q=None, fields=None, limit=20, offset=0,
                                       execution=None, no_cache=None):
        """training us_dapip_accreditation_actions: the accreditation history of the U.S. Department of
        Education's DAPIP as rows (AccreditationActions.csv: 91,542 rows x 11 columns) — Renewal of
        Accreditation (37,006), Additional Location Closed (10,078), '… : Show Cause' (1,319) … with
        the action date and the agency's justification. dapip_id / agency_id filter exactly; action is
        a lowercase phrase over the label (THE PHRASE LAW — the vocabulary is composite); --since
        (YYYY-MM-DD) keeps the actions dated on or after that day; --unitid / --state resolve through
        the institutions file of the same download (THE JOIN LAW — an IPEDS UNITID reaches the
        accreditation history). Dates stay as published. Licence: no statement found — no licence key."""
        self._training_only("us_dapip_accreditation_actions")
        r = training.us_dapip.accreditation_actions_raw(dapip_id=dapip_id, agency_id=agency_id, action=action,
                                                        since=since, unitid=unitid, state=state, q=q, fields=fields,
                                                        limit=limit, offset=offset, cache=self._c._cache,
                                                        no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        rows = result["rows"]
        top = (rows or [None])[0]
        p = result["params"]
        reason = (f"DAPIP accreditation actions: {result['count']} of {result['matched_total']:,} action(s)"
                  + (f" on institution {p['dapip_id']}" if p.get("dapip_id") else "")
                  + (f" by agency {p['agency_id']}" if p.get("agency_id") else "")
                  + (f" matching the action phrase {p['action']!r}" if p.get("action") else "")
                  + (f" since {p['since']}" if p.get("since") else "")
                  + (f" for IPEDS UNITID {p['unitid']} ({len(result['joined_dapip_ids'])} DAPIP id(s))"
                     if p.get("unitid") else "")
                  + (f" in {p['state']}" if p.get("state") else "")
                  + (f" matching {p['q']!r}" if p.get("q") else "")
                  + (f", top {top.get('action_description')} · {top.get('action_date')} · "
                     f"{top.get('agency_name') or '—'}" if top else " (none)")
                  + f" — {result['rows_total']:,} actions in the file")
        return self._flat_env(
            tool="us_dapip_accreditation_actions",
            input={"dapip_id": p["dapip_id"], "agency_id": p["agency_id"], "action": p["action"], "since": p["since"],
                   "unitid": p["unitid"], "state": p["state"], "q": p["q"], "limit": p["limit"], "offset": p["offset"]},
            reason=reason, result=result,
            evidence=[{"quote": f"{x.get('dapip_id')} · {x.get('action_description')} · {x.get('action_date')}",
                       "url": training.us_dapip._APP} for x in rows[:5]],
            provider_id="us_dapip", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    def us_dapip_accreditation_records(self, *, dapip_id=None, agency_id=None, status=None, unitid=None,
                                       state=None, q=None, fields=None, limit=20, offset=0,
                                       execution=None, no_cache=None):
        """training us_dapip_accreditation_records: who accredits what in U.S. higher education — the
        DAPIP accreditation records as rows (AccreditationRecords.csv: 65,889 rows x 13 columns): one
        row per institution x accrediting agency x program with the accreditation date, status
        (Accredited / Preaccredited / Denied Accreditation), next review date and end date. dapip_id /
        agency_id / status filter exactly; --unitid / --state resolve through the institutions file of
        the same download (THE JOIN LAW). Dates stay as published. Licence: no statement found — no
        licence key."""
        self._training_only("us_dapip_accreditation_records")
        r = training.us_dapip.accreditation_records_raw(dapip_id=dapip_id, agency_id=agency_id, status=status,
                                                        unitid=unitid, state=state, q=q, fields=fields,
                                                        limit=limit, offset=offset, cache=self._c._cache,
                                                        no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        rows = result["rows"]
        top = (rows or [None])[0]
        p = result["params"]
        reason = (f"DAPIP accreditation records: {result['count']} of {result['matched_total']:,} record(s)"
                  + (f" on institution {p['dapip_id']}" if p.get("dapip_id") else "")
                  + (f" by agency {p['agency_id']}" if p.get("agency_id") else "")
                  + (f" ({p['status']})" if p.get("status") else "")
                  + (f" for IPEDS UNITID {p['unitid']} ({len(result['joined_dapip_ids'])} DAPIP id(s))"
                     if p.get("unitid") else "")
                  + (f" in {p['state']}" if p.get("state") else "")
                  + (f" matching {p['q']!r}" if p.get("q") else "")
                  + (f", top {top.get('agency_name')} · {top.get('program_name') or '—'} · "
                     f"{top.get('accreditation_status')} · since {top.get('accreditation_date') or '—'}" if top else " (none)")
                  + f" — {result['rows_total']:,} records in the file")
        return self._flat_env(
            tool="us_dapip_accreditation_records",
            input={"dapip_id": p["dapip_id"], "agency_id": p["agency_id"], "status": p["status"],
                   "unitid": p["unitid"], "state": p["state"], "q": p["q"], "limit": p["limit"], "offset": p["offset"]},
            reason=reason, result=result,
            evidence=[{"quote": f"{x.get('dapip_id')} · {x.get('agency_name')} · {x.get('accreditation_status')} · "
                                f"since {x.get('accreditation_date') or '—'}",
                       "url": training.us_dapip._APP} for x in rows[:5]],
            provider_id="us_dapip", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    def us_dapip_agencies(self, *, type=None, gatekeeper=False, status=None, q=None, fields=None, limit=20,
                          offset=0, execution=None, no_cache=None):
        """training us_dapip_agencies: the accrediting agencies the U.S. Department of Education
        recognizes (GET /dapip/api/agencies: 77 rows — 30 institutional, 47 programmatic) with the Title
        IV gate-keeper flag, the active code, the FSA agency code and the Department's recognition page.
        --type and --status take the publisher's code or its label; --gatekeeper keeps the Title IV
        gate-keepers; --q is a lowercase substring over the projected row. THE PII RED LINE: the feed's
        staff login column is never projected and is named in withheld_columns. Licence: no statement
        found — no licence key."""
        self._training_only("us_dapip_agencies")
        r = training.us_dapip.agencies_raw(type=type, gatekeeper=gatekeeper, status=status, q=q, fields=fields,
                                           limit=limit, offset=offset, cache=self._c._cache,
                                           no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        rows = result["rows"]
        top = (rows or [None])[0]
        p = result["params"]
        reason = (f"DAPIP recognized accrediting agencies: {result['count']} of {result['matched_total']}"
                  + (f" of type {p['type']}" if p.get("type") else "")
                  + (" (Title IV gate-keepers)" if p.get("gatekeeper") else "")
                  + (f" ({p['status']})" if p.get("status") else "")
                  + (f" matching {p['q']!r}" if p.get("q") else "")
                  + (f", top {top.get('agency_name')} · {top.get('agency_type_label') or '—'} · "
                     f"{top.get('active_cd_label') or '—'}" if top else " (none)")
                  + f" — {result['rows_total']} agencies in the feed")
        return self._flat_env(
            tool="us_dapip_agencies",
            input={"type": p["type"], "gatekeeper": p["gatekeeper"], "status": p["status"], "q": p["q"],
                   "limit": p["limit"], "offset": p["offset"]},
            reason=reason, result=result,
            evidence=[{"quote": f"{x.get('agency_id')} · {x.get('agency_name')} · "
                                f"{x.get('agency_type_label') or '—'} · {x.get('active_cd_label') or '—'}",
                       "url": training.us_dapip._APP} for x in rows[:5]],
            provider_id="us_dapip", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    def us_dapip_institutions(self, *, type=None, state=None, unitid=None, dapip_id=None, ope_id=None, q=None,
                              fields=None, limit=20, offset=0, execution=None, no_cache=None):
        """training us_dapip_institutions: the accredited postsecondary institutions and their locations
        (InstitutionCampus.csv of the U.S. Department of Education's DAPIP: 45,971 rows x 14 columns —
        10,379 institutions, 33,916 additional locations, 1,676 sites) with DapipId, OPE ID, IPEDS
        UNITID(s), parent institution and address. THE DERIVED-STATE LAW: state is parsed off the
        address tail and returned beside the verbatim address. THE PII RED LINE: the campus
        administrator's name / phone / email are never projected and are named in withheld_columns.
        type / dapip_id / ope_id / unitid / state filter exactly; --fields projects any other subset.
        Licence: no statement found — no licence key."""
        self._training_only("us_dapip_institutions")
        r = training.us_dapip.institutions_raw(type=type, state=state, unitid=unitid, dapip_id=dapip_id, ope_id=ope_id,
                                               q=q, fields=fields, limit=limit, offset=offset, cache=self._c._cache,
                                               no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        rows = result["rows"]
        top = (rows or [None])[0]
        p = result["params"]
        reason = (f"DAPIP accredited institutions and locations: {result['count']} of {result['matched_total']:,} record(s)"
                  + (f" in {p['state']}" if p.get("state") else "")
                  + (f" ({p['type']})" if p.get("type") else "")
                  + (f" for IPEDS UNITID {p['unitid']}" if p.get("unitid") else "")
                  + (f" (DAPIP {p['dapip_id']})" if p.get("dapip_id") else "")
                  + (f" (OPE ID {p['ope_id']})" if p.get("ope_id") else "")
                  + (f" matching {p['q']!r}" if p.get("q") else "")
                  + (f", top {top.get('dapip_id')} · {(top.get('location_name') or '—')[:60]} · "
                     f"{top.get('location_type')} · {top.get('state') or '—'}" if top else " (none)")
                  + f" — {result['rows_total']:,} rows in the file")
        return self._flat_env(
            tool="us_dapip_institutions",
            input={"type": p["type"], "state": p["state"], "unitid": p["unitid"], "dapip_id": p["dapip_id"],
                   "ope_id": p["ope_id"], "q": p["q"], "limit": p["limit"], "offset": p["offset"]},
            reason=reason, result=result,
            evidence=[{"quote": f"{x.get('dapip_id')} · {(x.get('location_name') or '—')[:60]} · "
                                f"{x.get('location_type')} · {x.get('state') or '—'}",
                       "url": training.us_dapip._APP} for x in rows[:5]],
            provider_id="us_dapip", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    # ---------- 0.3.122 E56 IPEDS (CIP 2020 + the CIP->SOC crosswalk + completions + the directory head file) ----------

    def us_ipeds_admissions(self, *, year=None, unitid=None, q=None, fields=None, limit=20, offset=0,
                            execution=None, no_cache=None):
        """training us_ipeds_admissions: the IPEDS admissions file ADM<year> as rows (1,973 rows x 101
        columns): applicants, admitted and enrolled first-time first-year students and the SAT / ACT
        percentile bands of the cohort. Default projection = the 23-column core; --fields projects any
        subset. THE REVISED-MEMBER LAW: the _RV member of the zip wins. Licence: no statement found."""
        self._training_only("us_ipeds_admissions")
        r = training.us_ipeds.admissions_raw(year=year, unitid=unitid, q=q, fields=fields, limit=limit, offset=offset,
                                             cache=self._c._cache,
                                             no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        rows = result["rows"]
        return self._flat_env(
            tool="us_ipeds_admissions",
            input={"year": result["year"], "unitid": unitid, "q": q, "limit": limit, "offset": offset},
            reason=(f"IPEDS admissions ADM{result['year']}: {result['matched_total']} of {result['rows_total']} "
                    f"institutions matched - offset {result['params']['offset']} returned {len(rows)} "
                    f"(projection {result['projection']})"),
            result=result,
            evidence=[{"quote": f"{x.get('unitid')} - applicants {x.get('applcn')} / admits {x.get('admssn')} / enrolled {x.get('enrlt')}",
                       "url": training.us_ipeds._NEW + f"ADM{result['year']}.zip"} for x in rows[:5]],
            provider_id="us_ipeds", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    def us_ipeds_characteristics(self, *, year=None, unitid=None, q=None, fields=None, limit=20, offset=0,
                                 execution=None, no_cache=None):
        """training us_ipeds_characteristics: the IPEDS institutional characteristics file IC<year>
        as rows (5,963 rows x 111 columns): program offerings, award levels, calendar system,
        open-admission flag, full/part-time headcounts, distance education, disability percentage,
        athletics. Default projection = the 25-column core; --fields projects any subset. THE
        REVISED-MEMBER LAW: the _rv member wins. Licence: no statement found."""
        self._training_only("us_ipeds_characteristics")
        r = training.us_ipeds.characteristics_raw(year=year, unitid=unitid, q=q, fields=fields, limit=limit,
                                                  offset=offset, cache=self._c._cache,
                                                  no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        rows = result["rows"]
        return self._flat_env(
            tool="us_ipeds_characteristics",
            input={"year": result["year"], "unitid": unitid, "q": q, "limit": limit, "offset": offset},
            reason=(f"IPEDS institutional characteristics IC{result['year']}: {result['matched_total']} of "
                    f"{result['rows_total']} institutions matched - offset {result['params']['offset']} "
                    f"returned {len(rows)} (projection {result['projection']})"),
            result=result,
            evidence=[{"quote": f"{x.get('unitid')} - calendar {x.get('calsys')}, open admission {x.get('openadmp')}, "
                               f"FT undergrad {x.get('ft_ug')}, distance-ed offerings {x.get('distcrs')}",
                       "url": training.us_ipeds._NEW + f"IC{result['year']}.zip"} for x in rows[:5]],
            provider_id="us_ipeds", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    def us_ipeds_cip(self, *, q=None, level=None, limit=20, offset=0, execution=None, no_cache=None):
        """training us_ipeds_cip: the CIP 2020 instructional-program classification (CIPCode2020.csv,
        2,848 rows: 50 two-digit series, 473 four-digit, 2,325 six-digit) — code, title, definition,
        cross references. level filters the code length (2|4|6); q is a lowercase substring over
        any cell. THE CIP-QUOTED-CSV LAW: the `="01.0000"` Excel wrapper is stripped from the
        codes. Licence: no statement found — no licence key pinned."""
        self._training_only("us_ipeds_cip")
        r = training.us_ipeds.cip_raw(q=q, level=level, limit=limit, offset=offset, cache=self._c._cache,
                                     no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        rows = result["rows"]
        top = (rows or [None])[0]
        reason = (f"CIP 2020: {result['count']} of {result['matched_total']:,} code(s)"
                  + (f" at level {level}" if level else "")
                  + (f" matching {result['params']['q']!r}" if result["params"].get("q") else "")
                  + (f", top {top.get('cipcode')} · {top.get('ciptitle') or '—'}" if top else " (none)")
                  + f" — {result['rows_total']:,} codes in the file")
        return self._flat_env(
            tool="us_ipeds_cip",
            input={"q": result["params"]["q"], "level": result["params"]["level"],
                   "limit": result["params"]["limit"], "offset": result["params"]["offset"]},
            reason=reason, result=result,
            evidence=[{"quote": f"{x.get('cipcode')} · {x.get('ciptitle') or '—'} · "
                                f"{(x.get('cipdefinition') or '')[:90]}", "url": result["source_url"]} for x in rows[:5]],
            provider_id="us_ipeds", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    def us_ipeds_cip_soc(self, *, sheet="CIP-SOC", q=None, limit=20, offset=0, execution=None, no_cache=None):
        """training us_ipeds_cip_soc: the CIP 2020 -> SOC 2018 crosswalk (xlsx, six data sheets:
        CIP-SOC 6,097 / SOC-CIP 6,093 / New CIP / New SOC / Added Matches / Unmatched CIP Codes /
        Unmatched SOC Codes) — cip2020code, cip2020title, soc2018code, soc2018title. NO MATCH rows
        carry the sentinel codes 99-9999 / 99.9999. sheet picks the view; q is a lowercase
        substring over any cell. The bridge from IPEDS completions to the O*NET occupation table.
        Licence: no statement found — no licence key pinned."""
        self._training_only("us_ipeds_cip_soc")
        r = training.us_ipeds.cip_soc_raw(q=q, sheet=sheet, limit=limit, offset=offset, cache=self._c._cache,
                                         no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        rows = result["rows"]
        top = (rows or [None])[0]
        first = list(top.values())[:4] if top else []
        reason = (f"CIP->SOC crosswalk [{result['sheet']}]: {result['count']} of {result['matched_total']:,} row(s)"
                  + (f" matching {result['params']['q']!r}" if result["params"].get("q") else "")
                  + (f", top {' · '.join(str(v) for v in first if v)}" if top else " (none)")
                  + f" — {result['rows_total']:,} rows on the sheet")
        return self._flat_env(
            tool="us_ipeds_cip_soc",
            input={"sheet": result["sheet"], "q": result["params"]["q"],
                   "limit": result["params"]["limit"], "offset": result["params"]["offset"]},
            reason=reason, result=result,
            evidence=[{"quote": " · ".join(str(v) for v in list(x.values())[:4] if v),
                       "url": result["source_url"]} for x in rows[:5]],
            provider_id="us_ipeds", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    def us_ipeds_completions(self, *, year=2025, q=None, fields=None, limit=20, offset=0,
                             execution=None, no_cache=None):
        """training us_ipeds_completions: the IPEDS completions file (C<year>_A) as rows — awards by
        institution x CIP program x award level (UNITID, CIPCODE, MAJORNUM, AWLEVEL, CTOTALT, the
        race/ethnicity totals). THE COMPLETIONS-PROJECTION LAW: default = the 14-column core (the
        race-by-sex block is left out); fields projects; THE CODE-LABEL LAW: awlevel_label beside
        the verbatim awlevel code (3 Associate's, 5 Bachelor's, 7 Master's, 17/18/19 Doctor's,
        20/21/2/4 Certificates, 6 Postbac, 8 Post-master's). q is a lowercase substring over any
        cell (slow whole-file scan). Licence: no statement found — no licence key pinned."""
        self._training_only("us_ipeds_completions")
        r = training.us_ipeds.completions_raw(year=year, q=q, fields=fields, limit=limit, offset=offset,
                                            cache=self._c._cache,
                                            no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        rows = result["rows"]
        top = (rows or [None])[0]
        reason = (f"IPEDS {result['file']}: {result['count']} of {result['matched_total']:,} award row(s)"
                  + (f" matching {result['params']['q']!r}" if result["params"].get("q") else "")
                  + (f", top UNITID {top.get('unitid')} · CIP {top.get('cipcode')} · "
                     f"{top.get('awlevel_label') or top.get('awlevel')} · {top.get('ctotalt')} award(s)" if top
                     else " (none)")
                  + f" — {result['rows_total']:,} rows in the file; projection {result['projection']}")
        return self._flat_env(
            tool="us_ipeds_completions",
            input={"year": result["year"], "q": result["params"]["q"], "fields": result["params"]["fields"],
                   "limit": result["params"]["limit"], "offset": result["params"]["offset"]},
            reason=reason, result=result,
            evidence=[{"quote": f"{x.get('unitid')} · CIP {x.get('cipcode')} · {x.get('awlevel_label') or '—'} · "
                                f"{x.get('ctotalt')} award(s)", "url": result["source_url"]} for x in rows[:5]],
            provider_id="us_ipeds", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    def us_ipeds_financial_aid(self, *, year=None, unitid=None, q=None, fields=None, limit=20, offset=0,
                               execution=None, no_cache=None):
        """training us_ipeds_financial_aid: the IPEDS student financial aid file SFA<ay> as rows
        (5,575 rows x 183 columns): undergraduate headcount, students receiving any aid / grants /
        Pell / loans (counts, percentages, average amounts). --year is the academic-year stem (2223,
        2324). Default projection = the 28-column core; --fields projects any subset. Licence: no
        statement found."""
        self._training_only("us_ipeds_financial_aid")
        r = training.us_ipeds.financial_aid_raw(year=year, unitid=unitid, q=q, fields=fields, limit=limit,
                                                offset=offset, cache=self._c._cache,
                                                no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        rows = result["rows"]
        return self._flat_env(
            tool="us_ipeds_financial_aid",
            input={"year": result["year"], "unitid": unitid, "q": q, "limit": limit, "offset": offset},
            reason=(f"IPEDS student financial aid SFA{result['year']}: {result['matched_total']} of "
                    f"{result['rows_total']} institutions matched - offset {result['params']['offset']} "
                    f"returned {len(rows)} (projection {result['projection']})"),
            result=result,
            evidence=[{"quote": f"{x.get('unitid')} - {x.get('scugrad')} undergrads, {x.get('anyaidp')}% on any aid, "
                               f"avg grant ${x.get('agrnt_a')}, {x.get('ufloanp')}% with loans",
                       "url": training.us_ipeds._NEW + f"SFA{result['year']}.zip"} for x in rows[:5]],
            provider_id="us_ipeds", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    def us_ipeds_graduation_rates(self, *, year=None, unitid=None, grtype=None, section=None, q=None,
                                  fields=None, limit=20, offset=0, execution=None, no_cache=None):
        """training us_ipeds_graduation_rates: the IPEDS graduation rates file GR<year> in its
        published LONG form (51,011 rows x 66 columns): one row per institution x cohort type
        (GRTYPE) x chart status (CHRTSTAT) x section (SECTION/COHORT). THE CODES-VERBATIM LAW: the
        codes ride as published - the zip carries no value labels, so no label is invented and no
        rate is derived here. --grtype / --section filter the codes exactly. Licence: no statement found."""
        self._training_only("us_ipeds_graduation_rates")
        r = training.us_ipeds.graduation_rates_raw(year=year, unitid=unitid, grtype=grtype, section=section,
                                                   q=q, fields=fields, limit=limit, offset=offset,
                                                   cache=self._c._cache,
                                                   no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        rows = result["rows"]
        scope = (f", GRTYPE {grtype}" if grtype not in (None, "") else "") + (f", SECTION {section}" if section not in (None, "") else "")
        return self._flat_env(
            tool="us_ipeds_graduation_rates",
            input={"year": result["year"], "unitid": unitid, "grtype": grtype, "section": section, "q": q,
                   "limit": limit, "offset": offset},
            reason=(f"IPEDS graduation rates GR{result['year']} (long form{scope}): {result['matched_total']} of "
                    f"{result['rows_total']} rows matched - offset {result['params']['offset']} returned {len(rows)} "
                    f"(codes verbatim; no rate derived)"),
            result=result,
            evidence=[{"quote": f"{x.get('unitid')} - GRTYPE {x.get('grtype')} CHRTSTAT {x.get('chrtstat')} "
                               f"SECTION {x.get('section')}: cohort {x.get('grtotlt')}",
                       "url": training.us_ipeds._NEW + f"GR{result['year']}.zip"} for x in rows[:5]],
            provider_id="us_ipeds", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    def us_ipeds_institutions(self, *, year=2025, state=None, q=None, limit=20, offset=0,
                              execution=None, no_cache=None):
        """training us_ipeds_institutions: the NCES IPEDS directory head file (HD<year>.zip) as rows
        — UNITID, EIN, OPEID (three official keys), institution name and address, control, sector,
        Carnegie class, system. THE TWO-PATH LAW: the new complete-data-files path first, the legacy
        datacenter path on 404 (the legacy path answers 200 for 2005-2023 only). state filters on
        STABBR (exact, case-insensitive); q is a lowercase substring over any cell. THE VERBATIM
        LAW: the publisher's column names, values verbatim. Licence: no statement found (ED's
        notices page answers an Azure WAF 403) — no licence key pinned."""
        self._training_only("us_ipeds_institutions")
        r = training.us_ipeds.institutions_raw(year=year, state=state, q=q, limit=limit, offset=offset,
                                             cache=self._c._cache,
                                             no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        rows = result["rows"]
        top = (rows or [None])[0]
        reason = (f"IPEDS {result['file']}: {result['count']} of {result['matched_total']:,} institution(s)"
                  + (f" in {result['params']['state']}" if result["params"].get("state") else "")
                  + (f" matching {result['params']['q']!r}" if result["params"].get("q") else "")
                  + (f", top {top.get('instnm') or '—'} · {top.get('city') or '—'}, {top.get('stabbr') or '—'}"
                     f" · EIN {top.get('ein') or '—'}" if top else " (none)")
                  + f" — {result['rows_total']:,} rows in the file; {result['source_url'].split('/ipeds/')[-1][:26]}")
        return self._flat_env(
            tool="us_ipeds_institutions",
            input={"year": result["year"], "state": result["params"]["state"], "q": result["params"]["q"],
                   "limit": result["params"]["limit"], "offset": result["params"]["offset"]},
            reason=reason, result=result,
            evidence=[{"quote": f"{x.get('unitid')} · {x.get('instnm')} · {x.get('city') or '—'}, "
                                f"{x.get('stabbr') or '—'} · EIN {x.get('ein') or '—'} · OPEID {x.get('opeid') or '—'}",
                       "url": result["source_url"]} for x in rows[:5]],
            provider_id="us_ipeds", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    # ---------- 0.3.120 E54 O*NET occupational database (47 tables; CC BY 4.0) ----------

    def us_onet_database(self, *, table=None, q=None, fields=None, limit=20, offset=0, count=None,
                         execution=None, no_cache=None):
        """training us_onet_database: the O*NET Resource Center occupational database — the whole CSV
        bundle (db_31_1_csv.zip, 16.2 MB, 47 tables) fetched whole and cached 7 days under its
        version key (THE CSV-VARIANT LAW: ten variants are published; this face rides the csv one).
        Without --table: the table inventory (name, file, bytes, header row). With --table: the
        table verbatim — the publisher's own mixed-case header names are the row keys (O*NET-SOC
        Code / Title / Description on occupation_data), values verbatim; --q is a lowercase
        substring over any column; --fields projects. THE VERSION-IS-ON-THE-PAGE LAW: the version
        is parsed from the page's own bundle link, never hardcoded. Licence: cc-by-4.0 declared
        twice in band (the licence page and the database page's JSON-LD license field)."""
        self._training_only("us_onet_database")
        r = training.us_onet.database_raw(table=table, q=q, fields=fields, limit=limit, offset=offset,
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

    # ---------- 0.3.123 E57 DOL Registered Apprenticeship sponsors — THE PII RED LINE (the source's contact person / email / phone columns are never projected) — and the College Scorecard field-of-study outcomes ----------

    def us_ra_sponsors(self, *, state=None, type=None, q=None, limit=20, offset=0,
                       execution=None, no_cache=None):
        """training us_ra_sponsors: the U.S. Department of Labor Office of Apprenticeship's
        Registered Apprenticeship sponsor register as rows — the one CSV the Partner Finder page
        links (55,676 sponsors x 12 columns, rebuilt daily). THE PII RED LINE: the source's three
        personal-contact columns (CONTACT PERSON, EMAIL, PHONE) are never projected and are named
        in withheld_columns. state and type filter exactly; q is a lowercase substring over the
        projected columns. Licence: public-domain (the DOL copyright statement)."""
        self._training_only("us_ra_sponsors")
        r = training.us_ra.sponsors_raw(state=state, type=type, q=q, limit=limit, offset=offset,
                                      cache=self._c._cache,
                                      no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        rows = result["rows"]
        top = (rows or [None])[0]
        reason = (f"Registered Apprenticeship sponsors: {result['count']} of {result['matched_total']:,}"
                  + (f" in {result['params']['state']}" if result["params"].get("state") else "")
                  + (f" ({result['params']['type']})" if result["params"].get("type") else "")
                  + (f" matching {result['params']['q']!r}" if result["params"].get("q") else "")
                  + (f", top {(top.get('organization_name') or '—').strip()} · {top.get('city') or '—'}, "
                     f"{top.get('state') or '—'}" if top else " (none)")
                  + f" — {result['rows_total']:,} rows in the register")
        return self._flat_env(
            tool="us_ra_sponsors",
            input={"state": result["params"]["state"], "type": result["params"]["type"],
                   "q": result["params"]["q"], "limit": result["params"]["limit"], "offset": result["params"]["offset"]},
            reason=reason, result=result,
            evidence=[{"quote": f"{(x.get('organization_name') or '—').strip()} · {x.get('city') or '—'}, "
                                f"{x.get('state') or '—'} · registered {x.get('registered_date') or '—'}",
                       "url": "https://www.apprenticeship.gov/partner-finder"} for x in rows[:5]],
            provider_id="us_ra", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )

    def us_scorecard_field_of_study(self, *, q=None, unitid=None, cipcode=None, credlev=None, fields=None,
                                    limit=20, offset=0, execution=None, no_cache=None):
        """training us_scorecard_field_of_study: the College Scorecard most-recent-cohorts
        field-of-study file (institution x CIP program x credential level, with the debt and
        earnings outcomes; 223,587 rows x 230 columns). THE VERSION-IS-IN-THE-NAME LAW: the current
        zip URL is read from the scorecard data page (cached 24 h) — never hardcoded. THE
        FIELD-OF-STUDY PROJECTION LAW: default = the 23-column identity+outcome core; fields takes
        any subset; unitid / cipcode (4 digits, no dot) / credlev filter exactly; q is a lowercase
        substring over the projected row. Values verbatim, INCLUDING the `PS` privacy-suppression
        code. Licence: no statement found (ED notices page Azure WAF 403) — no licence key pinned."""
        self._training_only("us_scorecard_field_of_study")
        r = training.us_scorecard.field_of_study_raw(
            q=q, unitid=unitid, cipcode=cipcode, credlev=credlev, fields=fields, limit=limit, offset=offset,
            cache=self._c._cache, no_cache=self._c.no_cache if no_cache is None else bool(no_cache))
        result = {k: x for k, x in r.items() if k != "_meta"}
        rows = result["rows"]
        top = (rows or [None])[0]
        reason = (f"College Scorecard {result['file']}: {result['count']} of {result['matched_total']:,} field-of-study row(s)"
                  + (f" (unitid {unitid})" if unitid else "") + (f" (CIP {cipcode})" if cipcode else "")
                  + (f" matching {result['params']['q']!r}" if result["params"].get("q") else "")
                  + (f", top {top.get('instnm') or '—'} · {top.get('cipdesc') or '—'} · {top.get('creddesc') or '—'}"
                     f" · debt median {top.get('debt_all_stgp_any_mdn') or '—'}" if top else " (none)")
                  + f" — projection {result['projection']}")
        return self._flat_env(
            tool="us_scorecard_field_of_study",
            input={"q": result["params"]["q"], "unitid": result["params"]["unitid"],
                   "cipcode": result["params"]["cipcode"], "credlev": result["params"]["credlev"],
                   "limit": result["params"]["limit"], "offset": result["params"]["offset"]},
            reason=reason, result=result,
            evidence=[{"quote": f"{x.get('instnm') or '—'} · {x.get('cipdesc') or '—'} · {x.get('creddesc') or '—'} · "
                                f"debt median {x.get('debt_all_stgp_any_mdn') or '—'} · earnings 1yr "
                                f"{x.get('earn_mdn_hi_1yr') or '—'}", "url": result["source_url"]} for x in rows[:5]],
            provider_id="us_scorecard", metas=[r["_meta"]],
            query={"source": "raw", "upstream": r["params"]},
        )


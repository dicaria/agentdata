"""training cli — domain command-face registration (the tenth local domain, 0.3.124 founding: the seventeen
education / skills / qualification faces registered verbatim from their company / economy homes; purely flat).

register(v, g): registers the flat commands on the domain subparser (g = the root _leaf_globals factory, passed
in as a parameter to avoid a cli <-> domain-cli cycle); FLAT = the flat dispatch table, merged by the root cli for
main to use.

Face order = lexicographic over the English identifiers (the 0.3.12 contract guard): registration order == FLAT
order. The Hub side of the same domain (the nine training.* content tools over MCP, RFC-004) is not a CLI face.
"""


def register(v, g):
    # —— 0.3.95 E32 ESCO taxonomy search (the training head: esco_search < eu_esco_* < fr_* < gb_ofqual_* < us_*;
    # jurisdiction EU — the provider's own name already carries the EU scope, no eu_ prefix stacked) ——
    f_es = v.add_parser("esco_search", parents=[g()],
                        help="ESCO occupations/skills taxonomy search (ec.europa.eu/esco/api; keyless)",
                        description="The EU skills-and-occupations reference vocabulary "
                                    "(book-761 class ②): the standard taxonomy for mapping ATS "
                                    "postings (company greenhouse_jobs/lever_postings) and CVs "
                                    "onto occupations/skills/competences. THE HOST LAW: the API "
                                    "answers at ec.europa.eu/esco/api — esco.ec.europa.eu (the "
                                    "new portal domain) answers a styled HTML 404. type is "
                                    "SINGULAR occupation|skill|competence (plurals 400 with a "
                                    "body that names no enum; competence is accepted-but-empty "
                                    "upstream, total=None). Occupation rows carry the "
                                    "ISCO-anchored code + broaderOccupation parent; skill rows "
                                    "carry NO code and point up via broaderHierarchyConcept "
                                    "(ISCED-F) + hasSkillType/hasReuseLevel. preferred_label is "
                                    "the multilingual dict verbatim; HAL response, limit/offset "
                                    "paging.")
    f_es.add_argument("--text", required=True, help="Free-text term matched against labels (e.g. 'project management')")
    f_es.add_argument("--type", default="occupation", help="Taxonomy type: occupation | skill | competence (SINGULAR — upstream 400s on plurals)")
    f_es.add_argument("--language", default="en", help="Label language (upstream param: language; default en)")
    f_es.add_argument("--limit", type=int, default=20, help="Rows per page (upstream param: limit; 5 and 20 observed honored live)")
    f_es.add_argument("--offset", type=int, default=0, help="Row offset (upstream param: offset; >=0)")
    # —— 0.3.122 E56 ESCO bulk (esco_search < eu_esco_bundle < eu_esco_occupation_skills < eu_esco_occupations
    # < eu_esco_skills < eu_esco_table < fr_rncp_* — 'eu_' > 'esco_' since 'u' > 's' at the 3rd char) ——
    f_esb = v.add_parser("eu_esco_bundle", parents=[g()],
                         help="The ESCO classification as a bulk dataset — the 19-table English bundle inventory (keyless; v1.2.1: 181,562 rows)",
                         description="The inventory of the ESCO English CSV bundle (10.0 MB, 19 tables: occupations "
                                     "3,043, skills 13,960, occupationSkillRelations 126,051, skillSkillRelations "
                                     "5,818, skillGroups 640, skillsHierarchy 640, ISCOGroups 619, the collections …). "
                                     "THE BUNDLE-NAME LAW: the version is read from the portal's download page and "
                                     "rides the cache key; the bundle is cached 7 days. Licence: free-with-attribution "
                                     "(ESCO FAQ, Commission Decision 2011/833/EU).")
    f_esos = v.add_parser("eu_esco_occupation_skills", parents=[g()],
                          help="ESCO occupation->skill relations (keyless; 126,051 rows: essential or optional skill per occupation)",
                          description="The ESCO occupation->skill relation table: occupationUri, occupationLabel, "
                                      "relationType (hasEssentialSkill / hasOptionalSkill), skillType, skillUri, "
                                      "skillLabel. --occupation matches occupationLabel exactly (case-insensitive); "
                                      "--relation-type filters; --q is a lowercase substring over any cell.")
    f_esos.add_argument("--occupation", default=None, help="Exact occupationLabel (case-insensitive, e.g. 'data analyst')")
    f_esos.add_argument("--relation-type", dest="relation_type", default=None, help="hasEssentialSkill | hasOptionalSkill")
    f_esos.add_argument("--q", default=None, help="Lowercase substring over any cell")
    f_esos.add_argument("--limit", type=int, default=20, help="Rows to return (default 20, cap 1000)")
    f_esos.add_argument("--offset", type=int, default=0, help="Row offset over matched rows (default 0)")
    f_esoc = v.add_parser("eu_esco_occupations", parents=[g()],
                          help="ESCO occupations (keyless; 3,043 rows: code, ISCO group, preferred label, description, definition)",
                          description="The ESCO occupations table (3,043 rows): conceptUri, iscoGroup, preferredLabel, "
                                      "altLabels, status, description, definition, code (the ISCO-anchored ESCO code), "
                                      "naceCode. --q is a lowercase substring over any row; --fields projects.")
    f_esoc.add_argument("--q", default=None, help="Lowercase substring over any row (e.g. 'data analyst')")
    f_esoc.add_argument("--fields", default=None, help="Comma list of columns to project")
    f_esoc.add_argument("--limit", type=int, default=20, help="Rows to return (default 20, cap 1000)")
    f_esoc.add_argument("--offset", type=int, default=0, help="Row offset over matched rows (default 0)")
    f_esok = v.add_parser("eu_esco_skills", parents=[g()],
                          help="ESCO skills (keyless; 13,960 rows: knowledge/skill/attitude, reuse level, description)",
                          description="The ESCO skills table (13,960 rows): conceptUri, skillType (knowledge / skill / "
                                      "attitude), reuseLevel (transversal / cross-sector / occupation-specific / "
                                      "sector-specific), preferredLabel, altLabels, description, definition. "
                                      "--skill-type filters exactly; --q is a lowercase substring; --fields projects.")
    f_esok.add_argument("--skill-type", dest="skill_type", default=None, help="Exact skillType (knowledge / skill / attitude)")
    f_esok.add_argument("--q", default=None, help="Lowercase substring over any row")
    f_esok.add_argument("--fields", default=None, help="Comma list of columns to project")
    f_esok.add_argument("--limit", type=int, default=20, help="Rows to return (default 20, cap 1000)")
    f_esok.add_argument("--offset", type=int, default=0, help="Row offset over matched rows (default 0)")
    f_esot = v.add_parser("eu_esco_table", parents=[g()],
                          help="Any one table of the ESCO bundle as rows (keyless; skillGroups, skillsHierarchy, ISCOGroups, collections …)",
                          description="Any one table of the ESCO bundle (eu_esco_bundle lists them) as rows — "
                                      "skillGroups_en, skillsHierarchy_en, ISCOGroups_en, broaderRelationsOccPillar_en, "
                                      "skillSkillRelations_en, the skill collections. The publisher's header names "
                                      "folded to snake case; --q is a lowercase substring; --fields projects.")
    f_esot.add_argument("--table", required=True, help="Bundle table name without the language suffix (e.g. skillGroups_en, ISCOGroups_en, skillsHierarchy_en)")
    f_esot.add_argument("--q", default=None, help="Lowercase substring over any cell")
    f_esot.add_argument("--fields", default=None, help="Comma list of columns to project")
    f_esot.add_argument("--limit", type=int, default=20, help="Rows to return (default 20, cap 1000)")
    f_esot.add_argument("--offset", type=int, default=0, help="Row offset over matched rows (default 0)")
    # —— 0.3.123 E57 France compétences certification registers (FR; fr_rncp_certifications < fr_rs_records <
    # gb_ofqual_* — the daily exports of the data.gouv.fr open dataset; Licence Ouverte 2.0) ——
    f_frn = v.add_parser("fr_rncp_certifications", parents=[g()],
                         help="RNCP — France's national register of professional certifications (keyless; 26,048 fiches: level, NSF, ROME codes)",
                         description="The Répertoire national des certifications professionnelles (26,048 fiches in the "
                                     "2026-12-24 export): numero_fiche (RNCP11106), intitule, type, the European "
                                     "qualification level (NIV6), NSF field codes, ROME occupation codes, the awarding "
                                     "bodies. THE LATEST-EXPORT LAW: the newest export-fiches-rncp-*.zip is read off "
                                     "the data.gouv.fr dataset record. THE STREAMING LAW: the 487 MB XML is parsed "
                                     "element by element; --q scans the whole register (seconds). --level filters the "
                                     "niveau exactly (NIV3 … NIV8); --state on ETAT_FICHE; --text adds the long "
                                     "narrative fields. Licence: Licence Ouverte 2.0.")
    f_frn.add_argument("--q", default=None, help="Lowercase substring over the record (whole-register scan)")
    f_frn.add_argument("--level", default=None, help="Exact niveau (e.g. NIV5, NIV6)")
    f_frn.add_argument("--state", default=None, help="Exact ETAT_FICHE (e.g. Publiée, Archivée)")
    f_frn.add_argument("--text", action="store_true", help="Add the long narrative fields (activities, capacities, objectives …)")
    f_frn.add_argument("--limit", type=int, default=20, help="Rows to return (default 20, cap 500)")
    f_frn.add_argument("--offset", type=int, default=0, help="Row offset over matched rows (default 0)")
    f_frs = v.add_parser("fr_rs_records", parents=[g()],
                         help="Répertoire spécifique — short-training certificates (keyless; 5,109 fiches: FORMACODE, SIRET certificateurs, partners)",
                         description="The Répertoire spécifique (5,109 fiches in the 2026-12-24 export) — the "
                                     "certificates of short training courses: numero_fiche (RS5101), intitule, FORMACODE "
                                     "training-subject codes, NSF codes, the certificateurs with their SIRET, the partner "
                                     "training organisations (count and the first five: name + SIRET + habilitation). "
                                     "Licence: Licence Ouverte 2.0.")
    f_frs.add_argument("--q", default=None, help="Lowercase substring over the record (whole-register scan)")
    f_frs.add_argument("--state", default=None, help="Exact ETAT_FICHE (e.g. Publiée)")
    f_frs.add_argument("--text", action="store_true", help="Add the long narrative fields")
    f_frs.add_argument("--limit", type=int, default=20, help="Rows to return (default 20, cap 500)")
    f_frs.add_argument("--offset", type=int, default=0, help="Row offset over matched rows (default 0)")
    # —— 0.3.123 E57 Ofqual register of regulated qualifications (GB; gb_ofqual_organisations <
    # gb_ofqual_qualification_units < gb_ofqual_qualifications < gb_ofqual_units < us_*; the
    # flat files GOV.UK's find-a-regulated-qualification page publishes; OGL v3.0; the two
    # unit tables joined at 0.3.125 E59) ——
    f_ofqo = v.add_parser("gb_ofqual_organisations", parents=[g()],
                          help="Ofqual awarding organisations (keyless; the register's organisations file: 352 x 19 columns)",
                          description="Ofqual's Register of Regulated Qualifications — the awarding organisations "
                                      "(Organisations.csv: recognition number RN, name, legal name, acronym, website, head "
                                      "office, Ofqual status and recognition dates, CCEA status). --status filters Ofqual "
                                      "Status exactly (Recognised / Surrendered …); --q is a lowercase substring. "
                                      "Licence: Open Government Licence v3.0.")
    f_ofqo.add_argument("--status", default=None, help="Exact Ofqual Status (e.g. Recognised, Surrendered)")
    f_ofqo.add_argument("--q", default=None, help="Lowercase substring over any column")
    f_ofqo.add_argument("--limit", type=int, default=20, help="Rows to return (default 20, cap 1000)")
    f_ofqo.add_argument("--offset", type=int, default=0, help="Row offset over matched rows (default 0)")
    f_ofqqu = v.add_parser("gb_ofqual_qualification_units", parents=[g()],
                          help="Qualification <-> unit join (keyless; 816,544 rows: every unit x every qualification referencing it)",
                          description="The join table of Ofqual's register (QualificationUnits.csv: 816,544 rows x 2 "
                                      "columns) — 305,132 units x 46,078 qualifications. --unit and --qn filter "
                                      "exactly; together they answer \"is this unit part of this qualification\"; "
                                      "--q is a lowercase substring over either column. Licence: Open Government "
                                      "Licence v3.0.")
    f_ofqqu.add_argument("--unit", default=None, help="Unit Key, exact (e.g. RN5133/A/100/0010)")
    f_ofqqu.add_argument("--qn", default=None, help="Qualification Number, exact (e.g. 100/0001/X)")
    f_ofqqu.add_argument("--q", default=None, help="Lowercase substring over either column")
    f_ofqqu.add_argument("--limit", type=int, default=20, help="Rows to return (default 20, cap 1000)")
    f_ofqqu.add_argument("--offset", type=int, default=0, help="Row offset over matched rows (default 0)")
    f_ofqq = v.add_parser("gb_ofqual_qualifications", parents=[g()],
                          help="Regulated qualifications (keyless; 53,448 x 36 columns: QAN, title, owner, level, status, apprenticeship standard)",
                          description="The regulated qualifications of England and Northern Ireland (Qualifications.csv: "
                                      "53,448 rows x 36 columns) — qualification number (QAN), title, owner organisation "
                                      "(by recognition number), level and EQF level, type, credits, sector subject area, "
                                      "status and dates, and the Apprenticeship Standard a qualification maps to. Default "
                                      "projection = the 20-column core; --fields projects any subset (the publisher's column "
                                      "names, snake-cased). --org / --status / --level filter exactly; "
                                      "--apprenticeship keeps only qualifications carrying a standard; --q is a lowercase "
                                      "substring. Licence: Open Government Licence v3.0.")
    f_ofqq.add_argument("--org", default=None, help="Owner organisation recognition number, exact (e.g. RN5133)")
    f_ofqq.add_argument("--status", default=None, help="Exact Qualification Status (e.g. Recognised, No longer awarded)")
    f_ofqq.add_argument("--level", default=None, help="Exact Qualification Level (e.g. 'Level 3')")
    f_ofqq.add_argument("--apprenticeship", action="store_true", help="Only qualifications carrying an Apprenticeship Standard")
    f_ofqq.add_argument("--q", default=None, help="Lowercase substring over the projected row")
    f_ofqq.add_argument("--fields", default=None, help="Comma list of columns to project (snake-cased publisher names)")
    f_ofqq.add_argument("--limit", type=int, default=20, help="Rows to return (default 20, cap 1000)")
    f_ofqq.add_argument("--offset", type=int, default=0, help="Row offset over matched rows (default 0)")
    f_ofqu = v.add_parser("gb_ofqual_units", parents=[g()],
                         help="Unit table (keyless; 305,132 units x 13 columns: key, owner, title, level, GLH, credit, withdrawal, SSA, learning outcomes)",
                         description="The unit table of Ofqual's register (Units.csv, 305,132 rows x 13 columns) — "
                                     "the teaching/assessment granularity behind the regulated qualifications: unit "
                                     "key, owner (RN + name), title, owner reference, level and sub level, guided "
                                     "learning hours, credit value, withdrawal date, sector (SSA) and Learning "
                                     "Outcomes. THE STREAMING LAW: the 111 MB nightly file is scanned in a single "
                                     "pass, only the requested slice is materialised. Default projection = the "
                                     "12-column core; --text adds Learning Outcomes (bounded at 4000 chars, 35% of "
                                     "units carry none); --fields projects any subset of the 13; --live drops "
                                     "withdrawn units. Licence: Open Government Licence v3.0.")
    f_ofqu.add_argument("--level", default=None, help="Unit Level, exact (e.g. Level 3, Entry Level)")
    f_ofqu.add_argument("--owner", default=None, help="Owner recognition number, exact (e.g. RN5112)")
    f_ofqu.add_argument("--ssa", default=None, help="Lowercase substring over the sector column (Unit SSA)")
    f_ofqu.add_argument("--q", default=None, help="Lowercase substring over the projected row")
    f_ofqu.add_argument("--text", action="store_true", help="Add the Learning Outcomes field")
    f_ofqu.add_argument("--fields", default=None, help="Comma list of columns to project (any of the 13; publisher names snake-cased)")
    f_ofqu.add_argument("--live", action="store_true", help="Drop units carrying a Date of Withdrawal")
    f_ofqu.add_argument("--limit", type=int, default=20, help="Rows to return (default 20, cap 1000)")
    f_ofqu.add_argument("--offset", type=int, default=0, help="Row offset over matched rows (default 0)")
    # —— 0.3.127 E61 U.S. Department of Education DAPIP — the accreditation register (US; us_dapip_accreditation_actions
    # < us_dapip_accreditation_records < us_dapip_agencies < us_dapip_institutions < us_ipeds_*; gb_ofqual_* < us_*).
    # THE ONE-ZIP LAW: the three file faces share one cached download (three CSVs); the agencies face rides its
    # own GET. THE PII RED LINE: the campus administrator contact columns and the agencies feed's staff login are
    # never projected. THE DERIVED-STATE LAW and THE JOIN LAW: state is parsed off the address tail; --unitid /
    # --state on the two accreditation files resolve through the institutions file of the same zip. No licence key ——
    f_daa = v.add_parser("us_dapip_accreditation_actions", parents=[g()],
                         help="Accreditation history (keyless; 91,542 actions: renewal, probation, show cause, closure — date + justification)",
                         description="The accreditation history of the U.S. Department of Education's DAPIP "
                                     "(AccreditationActions.csv: 91,542 rows x 11 columns) — Renewal of Accreditation "
                                     "(37,006), Additional Location Closed (10,078), 'Probation or Equivalent or a More "
                                     "Severe Status: Show Cause' (1,319) … with the action date and the agency's "
                                     "justification. dapip_id / agency_id filter exactly; --action is a lowercase "
                                     "phrase over the label (THE PHRASE LAW — the 47 labels are composite: 'show cause' "
                                     "returns the adverse actions and their lifting); --since (YYYY-MM-DD) keeps the "
                                     "actions dated on or after that day. THE JOIN LAW: --unitid (an IPEDS UNITID) and "
                                     "--state resolve through the institutions file of the same download. Dates stay "
                                     "as published (U.S. M/D/YYYY strings). --q is a lowercase substring over the "
                                     "projected row; --fields projects any subset. Licence: no statement found — no "
                                     "licence key.")
    f_daa.add_argument("--dapip-id", default=None, help="DapipId, exact (6-9 digits; the key of this file — read it off us_dapip_institutions)")
    f_daa.add_argument("--agency-id", default=None, help="AgencyId, exact (e.g. 1 = Middle States Commission on Higher Education)")
    f_daa.add_argument("--action", default=None, help="Lowercase phrase over ActionDescription (e.g. 'show cause', probation, 'renewal of accreditation')")
    f_daa.add_argument("--since", default=None, help="Keep actions dated on or after this day (YYYY-MM-DD)")
    f_daa.add_argument("--unitid", default=None, help="IPEDS UNITID — resolved through the institutions file (THE JOIN LAW)")
    f_daa.add_argument("--state", default=None, help="Two-letter state/territory code — resolved through the institutions file")
    f_daa.add_argument("--q", default=None, help="Lowercase substring over the projected row")
    f_daa.add_argument("--fields", default=None, help="Comma list of columns to project (any of the 11; publisher names snake-cased)")
    f_daa.add_argument("--limit", type=int, default=20, help="Rows to return (default 20, cap 2000)")
    f_daa.add_argument("--offset", type=int, default=0, help="Row offset over matched rows (default 0)")
    f_dar = v.add_parser("us_dapip_accreditation_records", parents=[g()],
                         help="Accreditation records (keyless; 65,889 rows: institution x agency x program — date, status, review, end date)",
                         description="Who accredits what in U.S. higher education — the DAPIP accreditation records "
                                     "(AccreditationRecords.csv: 65,889 rows x 13 columns): one row per institution x "
                                     "accrediting agency x program with the accreditation date, status (Accredited / "
                                     "Preaccredited / Denied Accreditation), next review date and end date. dapip_id / "
                                     "agency_id / status filter exactly; THE JOIN LAW: --unitid (an IPEDS UNITID) and "
                                     "--state resolve through the institutions file of the same download (the IPEDS "
                                     "faces and this register meet on UNITID). Dates stay as published (U.S. M/D/YYYY "
                                     "strings). --q is a lowercase substring over the projected row; --fields projects "
                                     "any subset. Licence: no statement found — no licence key.")
    f_dar.add_argument("--dapip-id", default=None, help="DapipId, exact (6-9 digits; read it off us_dapip_institutions)")
    f_dar.add_argument("--agency-id", default=None, help="AgencyId, exact (e.g. 1 = Middle States Commission on Higher Education)")
    f_dar.add_argument("--status", default=None, help="AccreditationStatus, exact (Accredited / Preaccredited / Denied Accreditation)")
    f_dar.add_argument("--unitid", default=None, help="IPEDS UNITID — resolved through the institutions file (THE JOIN LAW)")
    f_dar.add_argument("--state", default=None, help="Two-letter state/territory code — resolved through the institutions file")
    f_dar.add_argument("--q", default=None, help="Lowercase substring over the projected row")
    f_dar.add_argument("--fields", default=None, help="Comma list of columns to project (any of the 13; publisher names snake-cased)")
    f_dar.add_argument("--limit", type=int, default=20, help="Rows to return (default 20, cap 2000)")
    f_dar.add_argument("--offset", type=int, default=0, help="Row offset over matched rows (default 0)")
    f_dag = v.add_parser("us_dapip_agencies", parents=[g()],
                         help="Recognized accrediting agencies (keyless; 77 rows: type, Title IV gate-keeper flag, active code, recognition page)",
                         description="The accrediting agencies the U.S. Department of Education recognizes "
                                     "(GET /dapip/api/agencies: 77 rows — 30 institutional, 47 programmatic by the "
                                     "publisher's own value set) with the Title IV gate-keeper flag, the active code, "
                                     "the FSA agency code and the Department's recognition page. --type and --status "
                                     "take the publisher's code or its label (I / institutional; A / active); "
                                     "--gatekeeper keeps the Title IV gate-keepers; --q is a lowercase substring over "
                                     "the projected row; --fields projects any subset. THE PII RED LINE: the feed's "
                                     "staff login column is withheld from every row and named in withheld_columns. "
                                     "Licence: no statement found — no licence key.")
    f_dag.add_argument("--type", default=None, help="AgencyType code or label (I / P / H; institutional / programmatic)")
    f_dag.add_argument("--gatekeeper", action="store_true", help="Only Title IV gate-keeper agencies")
    f_dag.add_argument("--status", default=None, help="ActiveCD code or label (A Active, C Closed, M Merged, I Inactive)")
    f_dag.add_argument("--q", default=None, help="Lowercase substring over the projected row")
    f_dag.add_argument("--fields", default=None, help="Comma list of columns to project (the feed's key names snake-cased)")
    f_dag.add_argument("--limit", type=int, default=20, help="Rows to return (default 20, cap 500)")
    f_dag.add_argument("--offset", type=int, default=0, help="Row offset over matched rows (default 0)")
    f_dai = v.add_parser("us_dapip_institutions", parents=[g()],
                         help="Accredited institutions and locations (keyless; 45,971 rows: DapipId, OPE ID, IPEDS UNITID, parent, address)",
                         description="The accredited postsecondary institutions and their locations — the institutions "
                                     "file of the U.S. Department of Education's DAPIP (InstitutionCampus.csv: 45,971 "
                                     "rows x 14 columns — 10,379 institutions, 33,916 additional locations, 1,676 sites): "
                                     "DapipId, OPE ID, IPEDS UNITID(s), location name, parent institution, location "
                                     "type, address and phone. THE DERIVED-STATE LAW: the file has no state column — "
                                     "state is parsed off the address tail and returned beside the verbatim address. "
                                     "THE PII RED LINE: the campus administrator's name, phone and email columns are "
                                     "withheld from every row and named in withheld_columns. --type / --dapip-id / "
                                     "--ope-id / --unitid / --state filter exactly; --q is a lowercase substring over "
                                     "the projected row; --fields projects any other subset. Licence: no statement "
                                     "found — no licence key.")
    f_dai.add_argument("--type", default=None, help="LocationType, exact (Institution, Additional Location, Site)")
    f_dai.add_argument("--state", default=None, help="Two-letter state/territory code parsed off the address, exact and case-insensitive (e.g. AL, TX)")
    f_dai.add_argument("--unitid", default=None, help="IPEDS UNITID, exact — one token of the comma-separated IpedsUnitIds")
    f_dai.add_argument("--dapip-id", default=None, help="DapipId, exact (6-9 digits; the key of the two accreditation files)")
    f_dai.add_argument("--ope-id", default=None, help="OpeId, exact as published (8 characters, e.g. 00105200; empty on most additional locations)")
    f_dai.add_argument("--q", default=None, help="Lowercase substring over the projected row")
    f_dai.add_argument("--fields", default=None, help="Comma list of columns to project (any of the 14 plus the derived state; publisher names snake-cased)")
    f_dai.add_argument("--limit", type=int, default=20, help="Rows to return (default 20, cap 2000)")
    f_dai.add_argument("--offset", type=int, default=0, help="Row offset over matched rows (default 0)")
    # —— 0.3.122 E56 IPEDS (US; us_ipeds_cip < us_ipeds_cip_soc < us_ipeds_completions < us_ipeds_institutions
    # < us_onet_*) ——
    # —— 0.3.126 E60 IPEDS depth four (admissions < characteristics < cip < cip_soc < completions
    # < financial_aid < graduation_rates < institutions; same survey, same host, same laws) ——
    f_adm = v.add_parser("us_ipeds_admissions", parents=[g()],
                         help="IPEDS admissions (keyless; ADM<year>: applicants, admits, enrolled, SAT/ACT percentiles)",
                         description="The IPEDS admissions file ADM<year> (default 2023; 1,973 rows x 101 columns): "
                                     "applicants, admitted and enrolled first-time first-year students (total, men, "
                                     "women, full/part-time) and the SAT / ACT percentile bands of the cohort. Default "
                                     "projection = the 23-column core (the X* imputation flags stay out); --fields "
                                     "projects any subset of the 101. THE REVISED-MEMBER LAW: the _RV member of the zip "
                                     "wins over the original. Licence: no statement found — no licence key.")
    f_adm.add_argument("--year", type=int, default=None, help="Collection year (default 2023; 2023 verified on the complete-data-files path)")
    f_adm.add_argument("--unitid", default=None, help="UNITID, exact (e.g. 100654)")
    f_adm.add_argument("--q", default=None, help="Lowercase substring over the projected row")
    f_adm.add_argument("--fields", default=None, help="Comma list of columns to project (any of the 101)")
    f_adm.add_argument("--limit", type=int, default=20, help="Rows to return (default 20, cap 500)")
    f_adm.add_argument("--offset", type=int, default=0, help="Row offset over matched rows (default 0)")
    f_ich = v.add_parser("us_ipeds_characteristics", parents=[g()],
                         help="IPEDS institutional characteristics (keyless; IC<year>: offerings, levels, calendar, open admission, distance ed)",
                         description="The IPEDS institutional characteristics file IC<year> (default 2024; 5,963 rows x 111 "
                                     "columns): program offerings, award levels, calendar system, open-admission flag, "
                                     "full/part-time headcounts, distance-education offerings, disability percentage, "
                                     "athletics association and student services. Default projection = the 25-column "
                                     "core; --fields projects any subset of the 111. THE REVISED-MEMBER LAW: the _rv "
                                     "member of the zip wins over the original. Licence: no statement found — no "
                                     "licence key.")
    f_ich.add_argument("--year", type=int, default=None, help="Collection year (default 2024; 2023-2025 verified on the complete-data-files path)")
    f_ich.add_argument("--unitid", default=None, help="UNITID, exact (e.g. 100654)")
    f_ich.add_argument("--q", default=None, help="Lowercase substring over the projected row")
    f_ich.add_argument("--fields", default=None, help="Comma list of columns to project (any of the 111)")
    f_ich.add_argument("--limit", type=int, default=20, help="Rows to return (default 20, cap 500)")
    f_ich.add_argument("--offset", type=int, default=0, help="Row offset over matched rows (default 0)")
    f_ipc = v.add_parser("us_ipeds_cip", parents=[g()],
                         help="The CIP 2020 instructional-program classification (keyless; 2,848 codes: code, title, definition)",
                         description="The Classification of Instructional Programs, 2020 edition (CIPCode2020.csv, "
                                     "2,848 rows: 50 two-digit series, 473 four-digit, 2,325 six-digit) — code, "
                                     "title, definition, cross references. --level filters the code length "
                                     "(2|4|6); --q is a lowercase substring over any cell. Codes are unquoted from "
                                     "the Excel =\"…\" wrapper. Licence: no statement found — no licence key.")
    f_ipc.add_argument("--q", default=None, help="Lowercase substring over any cell (e.g. 'data science')")
    f_ipc.add_argument("--level", default=None, help="Code length: 2 (series) | 4 | 6")
    f_ipc.add_argument("--limit", type=int, default=20, help="Rows to return (default 20, cap 2000)")
    f_ipc.add_argument("--offset", type=int, default=0, help="Row offset (default 0)")
    f_ips = v.add_parser("us_ipeds_cip_soc", parents=[g()],
                         help="The CIP 2020 -> SOC 2018 crosswalk (keyless; xlsx, six sheets; 6,097 CIP-SOC rows)",
                         description="The CIP 2020 -> SOC 2018 occupation crosswalk (CIP2020_SOC2018_Crosswalk.xlsx; "
                                     "six data sheets: CIP-SOC 6,097 / SOC-CIP 6,093 / New CIP / New SOC / Added "
                                     "Matches / Unmatched CIP Codes / Unmatched SOC Codes) — cip2020code, "
                                     "cip2020title, soc2018code, soc2018title. NO MATCH rows carry the sentinel codes "
                                     "99-9999 / 99.9999. --sheet picks the view; --q is a lowercase substring. The "
                                     "bridge from IPEDS completions to the O*NET occupation table.")
    f_ips.add_argument("--sheet", default="CIP-SOC", help="Sheet: CIP-SOC (default) | SOC-CIP | New CIP | New SOC | Added Matches | Unmatched CIP Codes | Unmatched SOC Codes")
    f_ips.add_argument("--q", default=None, help="Lowercase substring over any cell (e.g. 11-3021 or 'data science')")
    f_ips.add_argument("--limit", type=int, default=20, help="Rows to return (default 20, cap 2000)")
    f_ips.add_argument("--offset", type=int, default=0, help="Row offset (default 0)")
    f_ipcm = v.add_parser("us_ipeds_completions", parents=[g()],
                          help="IPEDS completions (awards) rows by institution x CIP program x award level (keyless; C<year>_A)",
                          description="The IPEDS completions file C<year>_A: awards by institution x CIP program x "
                                      "award level (313,566 rows x 64 columns for 2025). Default projection = the "
                                      "14-column core (UNITID, CIPCODE, MAJORNUM, AWLEVEL, the award totals, the "
                                      "race/ethnicity totals — the race-by-sex block is left out); --fields projects. "
                                      "awlevel_label rides beside the verbatim awlevel code (3 Associate's, 5 "
                                      "Bachelor's, 7 Master's, 17/18/19 Doctor's, 20/21/2/4 Certificates, 6 Postbac, "
                                      "8 Post-master's). --q is a lowercase substring over any cell (slow whole-file "
                                      "scan). THE TWO-PATH LAW: the new complete-data-files path first, the legacy "
                                      "datacenter path on 404. Licence: no statement found — no licence key.")
    f_ipcm.add_argument("--year", type=int, default=2025, help="Collection year (default 2025; 2005-2023 legacy path)")
    f_ipcm.add_argument("--q", default=None, help="Lowercase substring over any cell (slow whole-file scan; e.g. 01.0999)")
    f_ipcm.add_argument("--fields", default=None, help="Comma list of columns to project (default = the 14-column core)")
    f_ipcm.add_argument("--limit", type=int, default=20, help="Rows to return (default 20, cap 500)")
    f_ipcm.add_argument("--offset", type=int, default=0, help="Row offset over matched rows (default 0)")
    f_sfa = v.add_parser("us_ipeds_financial_aid", parents=[g()],
                         help="IPEDS student financial aid (keyless; SFA2324: aid, grant, Pell and loan counts, percentages, averages)",
                         description="The IPEDS student financial aid file SFA<ay> (default 2324 = 2023-24; 5,575 rows x "
                                     "183 columns): undergraduate headcount, students receiving any aid / grants / Pell / "
                                     "loans (counts, percentages, average amounts). --year is the ACADEMIC-YEAR stem "
                                     "(2223 or 2324). Default projection = the 28-column core; --fields projects any "
                                     "subset of the 183. Licence: no statement found — no licence key.")
    f_sfa.add_argument("--year", type=int, default=None, help="Academic-year stem (default 2324; 2223 and 2324 verified)")
    f_sfa.add_argument("--unitid", default=None, help="UNITID, exact (e.g. 100654)")
    f_sfa.add_argument("--q", default=None, help="Lowercase substring over the projected row")
    f_sfa.add_argument("--fields", default=None, help="Comma list of columns to project (any of the 183)")
    f_sfa.add_argument("--limit", type=int, default=20, help="Rows to return (default 20, cap 500)")
    f_sfa.add_argument("--offset", type=int, default=0, help="Row offset over matched rows (default 0)")
    f_gr = v.add_parser("us_ipeds_graduation_rates", parents=[g()],
                        help="IPEDS graduation rates, long form (keyless; GR<year>: institution x GRTYPE x CHRTSTAT x SECTION cohort rows)",
                        description="The IPEDS graduation rates file GR<year> (default 2024; 51,011 rows x 66 columns) in "
                                    "its published LONG form: one row per institution x cohort type (GRTYPE) x chart "
                                    "status (CHRTSTAT) x section (SECTION/COHORT). THE CODES-VERBATIM LAW: the codes are "
                                    "returned as published - the zip carries no value labels, so no label is invented and "
                                    "no rate is derived here; --grtype / --section filter the codes exactly. Default "
                                    "projection = the 8-column key core; --fields projects any subset of the 66. "
                                    "Licence: no statement found — no licence key.")
    f_gr.add_argument("--year", type=int, default=None, help="Collection year (default 2024; 2023-2024 verified)")
    f_gr.add_argument("--unitid", default=None, help="UNITID, exact (e.g. 100654)")
    f_gr.add_argument("--grtype", default=None, help="Cohort type code, exact (e.g. 2)")
    f_gr.add_argument("--section", default=None, help="Section / cohort code, exact (e.g. 2)")
    f_gr.add_argument("--q", default=None, help="Lowercase substring over the projected row")
    f_gr.add_argument("--fields", default=None, help="Comma list of columns to project (any of the 66)")
    f_gr.add_argument("--limit", type=int, default=20, help="Rows to return (default 20, cap 500)")
    f_gr.add_argument("--offset", type=int, default=0, help="Row offset over matched rows (default 0)")
    f_ipci = v.add_parser("us_ipeds_institutions", parents=[g()],
                          help="The IPEDS directory head file HD<year> (keyless; 5,985 institutions x 70 columns; UNITID+EIN+OPEID)",
                          description="The NCES IPEDS directory head file HD<year>.zip (5,985 institutions x 70 "
                                      "columns for 2025; 6,072 x 72 for 2024): UNITID, EIN, OPEID (three official keys), "
                                      "institution name and address, control, sector, Carnegie class, system. THE "
                                      "TWO-PATH LAW: the new complete-data-files path first, the legacy datacenter "
                                      "path on 404 (the legacy path answers 200 for 2005-2023 only). --state filters "
                                      "STABBR exactly (case-insensitive); --q is a lowercase substring over any cell. "
                                      "Licence: no statement found — no licence key.")
    f_ipci.add_argument("--year", type=int, default=2025, help="Collection year (default 2025)")
    f_ipci.add_argument("--state", default=None, help="STABBR filter, exact and case-insensitive (e.g. AL, TX)")
    f_ipci.add_argument("--q", default=None, help="Lowercase substring over any cell")
    f_ipci.add_argument("--limit", type=int, default=20, help="Rows to return (default 20, cap 2000)")
    f_ipci.add_argument("--offset", type=int, default=0, help="Row offset over matched rows (default 0)")
    # —— 0.3.120 E54 O*NET occupational database (us_ipeds_* < us_onet_database < us_ra_sponsors; the csv bundle
    # variant of ten published formats; CC BY 4.0 declared twice in band — licence page + JSON-LD license
    # field on the database page) ——
    f_onet = v.add_parser("us_onet_database", parents=[g()],
                          help="The O*NET occupational database bundle (keyless; 47 tables: occupations, tasks, skills, education; CC BY 4.0)",
                          description="The O*NET Resource Center database as one CSV bundle (keyless; "
                                      "db_31_1_csv.zip, 16.2 MB — ten variants are published and this face "
                                      "rides the csv one; THE CSV-VARIANT LAW). Without --table: the table "
                                      "inventory (name, file, bytes, header row). With --table: the table "
                                      "verbatim — the publisher's own mixed-case header names are the row "
                                      "keys (O*NET-SOC Code / Title / Description on occupation_data), "
                                      "values verbatim; --q is a lowercase substring over any column; "
                                      "--fields projects. THE VERSION-IS-ON-THE-PAGE LAW: the version is "
                                      "parsed from the page's own bundle link, never hardcoded; the bundle "
                                      "cache key carries the version (7-day TTL), so a quarterly bump is a "
                                      "fresh fetch, not a stale answer. Licence: cc-by-4.0 declared twice "
                                      "in band (the licence page and the database page's JSON-LD license "
                                      "field)")
    f_onet.add_argument("--table", default=None, help="Bundle table, snake case (e.g. occupation_data, task_statements, software_skills; default = the table inventory)")
    f_onet.add_argument("--q", default=None, help="Lowercase substring over ANY column (whole-table scan)")
    f_onet.add_argument("--fields", default=None, help="Comma list of columns to project (default = the table's own columns verbatim)")
    f_onet.add_argument("--limit", type=int, default=20, help="Rows to return (default 20, cap 1000)")
    f_onet.add_argument("--offset", type=int, default=0, help="Row offset over MATCHED rows (default 0)")
    f_onet.add_argument("--count", action="store_true", help="Full scan for rows_total")
    # —— 0.3.123 E57 Registered Apprenticeship sponsors (US; us_onet_database < us_ra_sponsors <
    # us_scorecard_* — the training tail; the one CSV the DOL Partner Finder page links; public-domain;
    # the three personal-contact columns are never projected — THE PII RED LINE) ——
    f_ra = v.add_parser("us_ra_sponsors", parents=[g()],
                        help="Registered Apprenticeship sponsor register (keyless; 55,676 sponsors: organisation, type, address, registration date)",
                        description="The U.S. Department of Labor Office of Apprenticeship's Registered Apprenticeship "
                                    "sponsor register — the one CSV the Partner Finder page links (55,676 rows x 12 "
                                    "columns, rebuilt daily): organisation name, type, URL, address, city, state, ZIP, "
                                    "county, registered date. THE PII RED LINE: the source's contact-person, email and "
                                    "phone columns are withheld from every row and named in withheld_columns. --state "
                                    "and --type filter exactly; --q is a lowercase substring. Licence: public-domain "
                                    "(the DOL copyright statement).")
    f_ra.add_argument("--state", default=None, help="STATE code, exact and case-insensitive (e.g. TX)")
    f_ra.add_argument("--type", default=None, help="ORGANIZATION TYPE, exact (e.g. Business, Educators, Joint Apprenticeship Committee)")
    f_ra.add_argument("--q", default=None, help="Lowercase substring over the projected columns")
    f_ra.add_argument("--limit", type=int, default=20, help="Rows to return (default 20, cap 2000)")
    f_ra.add_argument("--offset", type=int, default=0, help="Row offset over matched rows (default 0)")
    f_sco = v.add_parser("us_scorecard_field_of_study", parents=[g()],
                         help="College Scorecard field-of-study outcomes (keyless; institution x CIP x credential; debt and earnings)",
                         description="The College Scorecard most-recent-cohorts field-of-study file (223,587 rows x "
                                     "230 columns): institution x CIP program x credential level with the debt and "
                                     "earnings outcomes. THE VERSION-IS-IN-THE-NAME LAW: the current zip URL is read "
                                     "from the scorecard data page (cached 24 h). Default projection = the 23-column "
                                     "identity+outcome core; --fields takes any subset; --unitid / --cipcode (4 "
                                     "digits, no dot) / --credlev filter exactly; --q is a lowercase substring over "
                                     "the projected row. Values verbatim, including the PS privacy-suppression code. "
                                     "Licence: no statement found — no licence key.")
    f_sco.add_argument("--q", default=None, help="Lowercase substring over the projected row (slow: reads the whole file)")
    f_sco.add_argument("--unitid", default=None, help="Exact UNITID (e.g. 100654)")
    f_sco.add_argument("--cipcode", default=None, help="Exact CIPCODE as written upstream (4 digits, no dot, e.g. 0109)")
    f_sco.add_argument("--credlev", default=None, help="Exact credential level code (3 Bachelor's, 5 Master's …)")
    f_sco.add_argument("--fields", default=None, help="Comma list of columns to project (any subset of the 230)")
    f_sco.add_argument("--limit", type=int, default=20, help="Rows to return (default 20, cap 500)")
    f_sco.add_argument("--offset", type=int, default=0, help="Row offset over matched rows (default 0)")

FLAT = {
    # 0.3.95 E32 ESCO search
    "esco_search": lambda a: {"text": a.text, "type": a.type, "language": a.language,
                               "limit": a.limit, "offset": a.offset},
    # 0.3.122 E56 ESCO bulk
    "eu_esco_bundle": lambda a: {},
    "eu_esco_occupation_skills": lambda a: {"occupation": a.occupation, "relation_type": a.relation_type,
                                            "q": a.q, "limit": a.limit, "offset": a.offset},
    "eu_esco_occupations": lambda a: {"q": a.q, "fields": a.fields, "limit": a.limit, "offset": a.offset},
    "eu_esco_skills": lambda a: {"skill_type": a.skill_type, "q": a.q, "fields": a.fields,
                                 "limit": a.limit, "offset": a.offset},
    "eu_esco_table": lambda a: {"table": a.table, "q": a.q, "fields": a.fields, "limit": a.limit,
                                "offset": a.offset},
    # 0.3.123 E57 France compétences
    "fr_rncp_certifications": lambda a: {"q": a.q, "level": a.level, "state": a.state, "text": a.text,
                                         "limit": a.limit, "offset": a.offset},
    "fr_rs_records": lambda a: {"q": a.q, "state": a.state, "text": a.text, "limit": a.limit, "offset": a.offset},
    # 0.3.123 E57 Ofqual
    "gb_ofqual_organisations": lambda a: {"status": a.status, "q": a.q, "limit": a.limit, "offset": a.offset},
    "gb_ofqual_qualification_units": lambda a: {"unit": a.unit, "qn": a.qn, "q": a.q, "limit": a.limit, "offset": a.offset},
    "gb_ofqual_qualifications": lambda a: {"org": a.org, "status": a.status, "level": a.level,
                                          "apprenticeship": a.apprenticeship, "q": a.q, "fields": a.fields,
                                          "limit": a.limit, "offset": a.offset},
    "gb_ofqual_units": lambda a: {"level": a.level, "owner": a.owner, "ssa": a.ssa, "q": a.q,
                                 "text": a.text, "fields": a.fields, "live": a.live,
                                 "limit": a.limit, "offset": a.offset},
    # 0.3.127 E61 DAPIP
    "us_dapip_accreditation_actions": lambda a: {"dapip_id": a.dapip_id, "agency_id": a.agency_id,
                                            "action": a.action, "since": a.since, "unitid": a.unitid,
                                            "state": a.state, "q": a.q, "fields": a.fields,
                                            "limit": a.limit, "offset": a.offset},
    "us_dapip_accreditation_records": lambda a: {"dapip_id": a.dapip_id, "agency_id": a.agency_id,
                                             "status": a.status, "unitid": a.unitid, "state": a.state,
                                             "q": a.q, "fields": a.fields, "limit": a.limit,
                                             "offset": a.offset},
    "us_dapip_agencies": lambda a: {"type": a.type, "gatekeeper": a.gatekeeper, "status": a.status,
                                    "q": a.q, "fields": a.fields, "limit": a.limit, "offset": a.offset},
    "us_dapip_institutions": lambda a: {"type": a.type, "state": a.state, "unitid": a.unitid,
                                       "dapip_id": a.dapip_id, "ope_id": a.ope_id, "q": a.q,
                                       "fields": a.fields, "limit": a.limit, "offset": a.offset},
    # 0.3.122 E56 IPEDS
    "us_ipeds_admissions": lambda a: {"year": a.year, "unitid": a.unitid, "q": a.q, "fields": a.fields,
                                   "limit": a.limit, "offset": a.offset},
    "us_ipeds_characteristics": lambda a: {"year": a.year, "unitid": a.unitid, "q": a.q, "fields": a.fields,
                                          "limit": a.limit, "offset": a.offset},
    "us_ipeds_cip": lambda a: {"q": a.q, "level": a.level, "limit": a.limit, "offset": a.offset},
    "us_ipeds_cip_soc": lambda a: {"sheet": a.sheet, "q": a.q, "limit": a.limit, "offset": a.offset},
    "us_ipeds_completions": lambda a: {"year": a.year, "q": a.q, "fields": a.fields, "limit": a.limit,
                                       "offset": a.offset},
    "us_ipeds_financial_aid": lambda a: {"year": a.year, "unitid": a.unitid, "q": a.q, "fields": a.fields,
                                    "limit": a.limit, "offset": a.offset},
    "us_ipeds_graduation_rates": lambda a: {"year": a.year, "unitid": a.unitid, "grtype": a.grtype,
                                           "section": a.section, "q": a.q, "fields": a.fields,
                                           "limit": a.limit, "offset": a.offset},
    "us_ipeds_institutions": lambda a: {"year": a.year, "state": a.state, "q": a.q, "limit": a.limit,
                                        "offset": a.offset},
    # 0.3.120 E54 O*NET
    "us_onet_database": lambda a: {"table": a.table, "q": a.q, "fields": a.fields,
                                   "limit": a.limit, "offset": a.offset, "count": a.count},
    # 0.3.123 E57 DOL Registered Apprenticeship + 0.3.122 E56 College Scorecard
    "us_ra_sponsors": lambda a: {"state": a.state, "type": a.type, "q": a.q, "limit": a.limit, "offset": a.offset},
    "us_scorecard_field_of_study": lambda a: {"q": a.q, "unitid": a.unitid, "cipcode": a.cipcode,
                                               "credlev": a.credlev, "fields": a.fields, "limit": a.limit,
                                               "offset": a.offset},
}

COUNTRY = {
    "esco_search": "EU",
    "eu_esco_bundle": "EU",
    "eu_esco_occupation_skills": "EU",
    "eu_esco_occupations": "EU",
    "eu_esco_skills": "EU",
    "eu_esco_table": "EU",
    "fr_rncp_certifications": "FR",
    "fr_rs_records": "FR",
    "gb_ofqual_organisations": "GB",
    "gb_ofqual_qualification_units": "GB",
    "gb_ofqual_qualifications": "GB",
    "gb_ofqual_units": "GB",
    "us_dapip_accreditation_actions": "US",
    "us_dapip_accreditation_records": "US",
    "us_dapip_agencies": "US",
    "us_dapip_institutions": "US",
    "us_ipeds_admissions": "US",
    "us_ipeds_characteristics": "US",
    "us_ipeds_cip": "US",
    "us_ipeds_cip_soc": "US",
    "us_ipeds_completions": "US",
    "us_ipeds_financial_aid": "US",
    "us_ipeds_graduation_rates": "US",
    "us_ipeds_institutions": "US",
    "us_onet_database": "US",
    "us_ra_sponsors": "US",
    "us_scorecard_field_of_study": "US",
}

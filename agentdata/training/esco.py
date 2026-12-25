"""esco — European Skills, Competences, Qualifications and Occupations taxonomy search
(ec.europa.eu/esco/api; keyless).

The occupations/skills ontology face (0.3.95, book-761 class ②; moved from economy to the training domain at
its 0.3.124 founding, batch E58): ESCO is the EU's multilingual
classification — the reference vocabulary for mapping job postings (see company greenhouse_jobs/
lever_postings) and CVs onto a standard skills taxonomy.

THE HOST LAW (probed 2026-12-07, tmp/probe-ats-0394/): the live API answers at
ec.europa.eu/esco/api — NOT esco.ec.europa.eu (that is the new portal domain; its /api/* answers
a styled HTML 404, content-negotiated by UA — a probe trap, not a dead API).

THE TYPE LAW: `type` takes SINGULAR values from the closed set occupation|skill|competence —
plural `occupations` 400s with a body that names no enum ("Illegal/Unknown type parameter
values"); competence is accepted but returns total=None (an empty shelf upstream). Repeated
keys (?type=occupation&type=skill → total 2201) work but are a probe observation, not shipped —
one call, one type. Response is HAL (_embedded.results); limit/offset echo back (both 5 and 20
observed honored live).

jurisdiction EU (naming §三.2: esco's official name already carries the EU scope — no eu_
prefix stacked).
"""

from ..errors import SdkError

provider = {
    "id": "esco",
    "baseUrl": "https://ec.europa.eu",
    "rate": {"rps": 0.5, "burst": 1},
    "ops": {
        "search": {"path": "/esco/api/search", "ttl": 30 * 24 * 3600},
    },
}

# closed set measured live (plurals 400; competence accepted-but-empty — shipped because it is
# upstream's own vocabulary, callers see total=None honestly)
TYPES = ("occupation", "skill", "competence")


def _norm_text(text):
    if text is None or not str(text).strip():
        raise SdkError("usage_error", provider="esco",
                       detail="esco_search requires --text (a free-text term, e.g. 'project "
                              "management' — matched against labels in the requested language)")
    return str(text).strip()


def _norm_type(type_):
    t = str(type_ or "occupation").strip().lower()
    if t not in TYPES:
        raise SdkError("usage_error", provider="esco",
                       detail=f"type must be one of {list(TYPES)} (SINGULAR — upstream 400s on "
                              f"plurals with a body that names no enum; probed 2026-12-07), "
                              f"got {type_!r}")
    return t


def _to_int(v, name):
    try:
        return int(str(v).strip())
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="esco",
                       detail=f"{name} must be an integer, got {v!r}")


def _result_row(r: dict) -> dict:
    """One taxonomy node → the evidence row. Occupations carry code (the ISCO-anchored ESCO
    code, e.g. '1221.3.2.1') + broaderOccupation (the parent URI); skills carry NO code and
    point up via broaderHierarchyConcept (ISCED-F) + hasSkillType/hasReuseLevel — both shapes
    ride one projection, absent fields honestly None. preferredLabel is the multilingual label
    dict VERBATIM (the whole point of ESCO; language keys like 'en-us' are upstream's own)."""
    return {
        "uri": r.get("uri"),
        "code": r.get("code"),
        "title": r.get("title"),  # the label in the requested language
        "preferred_label": r.get("preferredLabel"),  # multilingual dict, verbatim
        "search_hit": r.get("searchHit"),  # the label fragment that matched
        "class_name": r.get("className"),  # Occupation | Skill | Competence
        "class_id": r.get("classId"),
        "broader_occupation": r.get("broaderOccupation"),  # occupation rows: parent URI list
        "broader_hierarchy_concept": r.get("broaderHierarchyConcept"),  # skill rows: ISCED-F URI list
        "has_skill_type": r.get("hasSkillType"),  # skill rows: knowledge/skill/attitude URI list
        "has_reuse_level": r.get("hasReuseLevel"),  # skill rows: transversal..sector-specific URI list
        "detail_url": ((r.get("_links") or {}).get("self") or {}).get("href"),
    }


def search_raw(text, *, type="occupation", language="en", limit=20, offset=0,
               cache=None, no_cache=False) -> dict:
    """→ {total, count, rows[], offset, limit, text, language, type, params, _meta}.

    total is upstream's match count (competence searches return None — an empty shelf); paging
    is limit/offset (both echoed upstream; 5 and 20 observed honored live)."""
    from ..transport import call_provider

    term = _norm_text(text)
    t = _norm_type(type)
    lang = str(language or "en").strip() or "en"
    lim = _to_int(limit, "limit") if limit not in (None, "") else 20
    off = _to_int(offset, "offset") if offset not in (None, "") else 0
    if lim < 1:
        raise SdkError("usage_error", provider="esco", detail=f"limit must be >= 1, got {lim!r}")
    if off < 0:
        raise SdkError("usage_error", provider="esco", detail=f"offset must be >= 0, got {off!r}")
    params = {"text": term, "language": lang, "type": t, "limit": lim}
    if off:
        params["offset"] = off
    r = call_provider(provider, "search", params, cache=cache, no_cache=no_cache)
    data = r["data"] or {}
    rows = (data.get("_embedded") or {}).get("results") or []
    # the type echo rides as a LIST upstream (its multi-type vocabulary: ?type=a&type=b joins) —
    # this face ships one type per call, so the single requested value is what the envelope reports
    t_echo = data.get("type")
    if isinstance(t_echo, list):
        t_echo = t_echo[0] if t_echo else t
    return {
        "total": data.get("total"),
        "count": len(rows),
        "rows": [_result_row(x) for x in rows],
        "offset": data.get("offset", off),
        "limit": data.get("limit", lim),
        "text": data.get("text", term),
        "language": data.get("language", lang),
        "type": t_echo if t_echo else t,
        "params": params,
        "_meta": r,
    }

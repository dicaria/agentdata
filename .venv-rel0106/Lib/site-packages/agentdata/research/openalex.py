"""openalex — OpenAlex API (global scholarly output and institution profiles; keyless).

No key needed (official polite pool 10 rps, self-imposed polite tier of 5 rps). Two faces
(probed 2026-10-26): works = paper rows (filter=institutions.ror: reaches the institution
edge; rows link back through authorships[].institutions[].ror); institutions = institution
candidates (search= is a fuzzy name search, same-name clones in different countries coexist —
the candidate list is never auto-picked, pick the ROR explicitly and then query output on the
works face, adversarial-review constraint 1).
Three traps: per-page>200 is an explicit 400 (an honest wall, enforced locally); select must
force-merge the core fields (stripping them drops the edges, adversarial-review constraint 2);
the cursor (meta.next_cursor) encodes paging only, not the conditions — when continuing you
must re-send the constraint parameters unchanged (adversarial-review constraint 3; this
wrapper satisfies it naturally by requiring at least one constraint).

0.3.86 DX2 (the 2026-12-04 research-line audit): the row projection was too thin — upstream
carries the abstract (as an inverted index) and the venue (primary_location.source), the
face returned neither, so a paper could be found but not read. Both are now force-merged
into the core select and projected as `abstract` (text rebuilt from the inverted index) and
`venue` (the source's display_name). The face also gained the narrowing filters the audit
found missing: a publication-date window, upstream's work-type vocabulary, and a sort order.

0.3.90 research fix (the 2026-12-04 usage drill, tmp/probe-research-0289/): THE PROJECTION-IS-
ADDITIVE LAW — row names are conveniences layered ON TOP of the upstream record, never a wall
in front of it. Concretely: (1) `select` accepts the row's own friendly names as ALIASES
(abstract->abstract_inverted_index, venue->primary_location — they used to 400 verbatim) and
refuses unknown keys LOCALLY with upstream's own closed set (68 fields, captured verbatim from
the upstream 400 text); (2) rows gain `pdf_url` (best_oa_location.pdf_url — the one OA copy
that resolves; landing stays in open_access.oa_url) and `relevance_score` (returned only
alongside a `search`, the transparency for the ranking); (3) THE SEARCH-x-SORT LAW: --search
ranks by upstream relevance when no sort is sent (drill P1: on-topic top-5) — stacking
--sort cited_by_count over the fuzzy full-text pool surfaces mega-cited unrelated papers
(drill P2: the EHT black-hole paper answered a finance query at #3); to rank classics, pair
--title-search (precise pool) with --sort cited_by_count.
"""
provider = {
    "id": "openalex",
    "baseUrl": "https://api.openalex.org",
    "rate": {"rps": 5, "burst": 5},  # quota semantics 5+5=10 ≤ the official 10 req/s (with burst 10 the 10+5=15 would exceed the cap, fixed on re-check in 0.2.5)
    "ops": {
        "works": {"path": "/works", "method": "GET", "idempotent": True},
        "institutions": {"path": "/institutions", "method": "GET", "idempotent": True},
        # 0.3.88 E28: the venue facet (journals as entities — issn_l is the join key back
        # to unpaywall's journal_issn_l and DOAJ's journal.issns)
        "sources": {"path": "/sources", "method": "GET", "idempotent": True},
    },
    "ttl": {"works": 24 * 3600, "institutions": 24 * 3600, "sources": 24 * 3600},
}

_PER_PAGE_CAP = 200  # per-page>200 gets an explicit upstream 400 (probe 2026-10-26)
# 0.3.86 DX2: abstract_inverted_index + primary_location joined the force-merged core — the
# projection gap (works rows carried 8 fields, abstract and venue never returned though
# upstream has both) was diagnosis-layer 2 of the 2026-12-04 research-line audit.
# 0.3.90: best_oa_location joins too — its pdf_url is the one downloadable OA copy a row can
# hand back (probe 2026-12-04: the key selects 200, gold-OA rows carry a direct pdf link,
# closed rows carry null — an honest answer, not an absence).
_CORE_FIELDS = ("id,doi,display_name,publication_year,type,cited_by_count,"
                "open_access,authorships,abstract_inverted_index,primary_location,"
                "best_oa_location")

# 0.3.90: the row's friendly names alias THROUGH to the upstream select keys — they used to
# be passed verbatim and 400'd (usage drill P3: --select abstract answered "Upstream 400" with
# the explanation body discarded). Aliases, never renames: the upstream keys stay first-class.
_SELECT_ALIASES = {"abstract": "abstract_inverted_index", "venue": "primary_location"}

# 0.3.90: upstream's OWN select closed set, captured verbatim from the 400 error text
# (probe 2026-12-04, tmp/probe-research-0289/p3_select_closed_set.py: select=bogus_key_xyz ->
# "'bogus_key_xyz' is not a valid select field. Valid fields for select are: ...").
_SELECT_FIELDS = frozenset((
    "id", "doi", "title", "display_name", "alternate_titles", "relevance_score", "rerank_score",
    "publication_year", "publication_date", "publication_date_precision", "ids", "language",
    "primary_location", "parent_works", "lineage", "child_works_count", "pull_notice_works",
    "sources", "type", "is_traditional", "type_crossref", "indexed_in", "open_access",
    "authorships", "institution_assertions", "institutions", "countries_distinct_count",
    "institutions_distinct_count", "corresponding_author_ids", "corresponding_institution_ids",
    "apc_list", "apc_paid", "fwci", "is_authors_truncated", "has_fulltext", "fulltext_origin",
    "cited_by_count", "reviewed_by_count", "citation_normalized_percentile",
    "cited_by_percentile_year", "biblio", "is_retracted", "is_pulled", "is_paratext", "is_xpac",
    "primary_topic", "topics", "keywords", "concepts", "mesh", "locations_count", "locations",
    "best_oa_location", "sustainable_development_goals", "study_designs", "awards", "funders",
    "datasets", "versions", "has_content", "content_urls", "referenced_works_count",
    "referenced_works", "related_works", "abstract_inverted_index", "cited_by_api_url",
    "counts_by_year", "updated_date", "created_date"))

# 0.3.86 DX2: upstream's OWN closed vocabulary, captured from the 400 error text (probe
# 2026-12-04, tmp/probe-dx2-research/p5_vocab.py: type:bogus → "'bogus' is not a work type.
# The work types are: article, book, …, supplementary-materials") — not a hand-picked subset.
_TYPE_SET = frozenset((
    "article", "book", "book-chapter", "book-review", "conference-abstract", "conference-paper",
    "data-paper", "dataset", "dissertation", "editorial", "erratum", "letter", "other",
    "paratext", "peer-review", "preprint", "reference-entry", "report", "retraction", "review",
    "software", "software-paper", "standard", "study-registration", "supplementary-materials"))
# 0.3.86 DX2: sort fields probed live 2026-12-04 (bogus_field → 400 "not a valid field");
# directions asc|desc both measured working (publication_year:desc, cited_by_count:asc).
_SORT_FIELDS = frozenset(("relevance_score", "publication_date", "publication_year", "cited_by_count"))
_SORT_DIRS = ("asc", "desc")


def _norm_date(value, flag):
    """YYYY-MM-DD shape wall (fromisoformat rejects 2020-13-01 — a malformed date must fail
    LOCALLY, not as an upstream 400 the caller can't attribute)."""
    import datetime
    from ..errors import SdkError
    v = str(value or "").strip()
    if not v:
        return None
    try:
        datetime.date.fromisoformat(v)
    except ValueError:
        raise SdkError("usage_error", provider="openalex",
                       detail=f"{flag} must be an ISO date YYYY-MM-DD, got '{v}'")
    return v


def _norm_sort(sort):
    from ..errors import SdkError
    v = str(sort or "").strip()
    if not v:
        return None
    field, _, direction = v.partition(":")
    field = field.strip()
    direction = (direction or "desc").strip().lower()
    if field not in _SORT_FIELDS:
        raise SdkError("usage_error", provider="openalex",
                       detail=f"sort field closed set is {'|'.join(sorted(_SORT_FIELDS))} "
                              "(probed 2026-12-04: any other field is an upstream 400), "
                              f"got '{field}'")
    if direction not in _SORT_DIRS:
        raise SdkError("usage_error", provider="openalex",
                       detail=f"sort direction is asc|desc, got '{direction}'")
    return f"{field}:{direction}"


def _norm_ror(ror):
    """ROR normalization: both the bare 15-char form (01xdqrp08) and the full URL
    (https://ror.org/01xdqrp08) are accepted, both normalize to the full URL."""
    v = str(ror or "").strip()
    if not v:
        return None
    if v.startswith("https://ror.org/"):
        return v
    if v.startswith("ror.org/"):
        return "https://" + v
    return f"https://ror.org/{v}"


def _abstract_from_inverted(inv):
    """OpenAlex ships abstracts as an inverted index (word → positions), not text — rebuild
    by position order (probe 2026-12-04: a 1,136-char abstract on a NeurIPS row)."""
    if not isinstance(inv, dict) or not inv:
        return None
    pos = {}
    for word, idxs in inv.items():
        if not isinstance(word, str):
            continue
        for i in idxs or []:
            try:
                pos[int(i)] = word
            except (TypeError, ValueError):
                continue
    if not pos:
        return None
    return " ".join(pos[i] for i in sorted(pos))


def _work_row(w):
    loc = w.get("primary_location") or {}
    oa = w.get("best_oa_location") or {}
    return {
        "id": w.get("id"), "doi": w.get("doi"), "display_name": w.get("display_name"),
        "publication_year": w.get("publication_year"), "type": w.get("type"),
        "cited_by_count": w.get("cited_by_count"),
        "open_access": w.get("open_access") or {},
        # 0.3.90: the downloadable OA copy (null on closed rows — an honest answer); the
        # landing page stays in open_access.oa_url. relevance_score rides only when a
        # `search` ran (upstream computes it for that query alone).
        "pdf_url": oa.get("pdf_url"),
        "relevance_score": w.get("relevance_score"),
        "abstract": _abstract_from_inverted(w.get("abstract_inverted_index")),
        "venue": (loc.get("source") or {}).get("display_name"),
        "authorships": [{"position": a.get("author_position"),
                         "author": (a.get("author") or {}).get("display_name"),
                         "raw_author_name": a.get("raw_author_name"),
                         "is_corresponding": a.get("is_corresponding"),
                         "institutions": [{"ror": i.get("ror"), "display_name": i.get("display_name"),
                                           "country_code": i.get("country_code")}
                                          for i in a.get("institutions") or []],
                         "countries": a.get("countries")}
                        for a in w.get("authorships") or []],
    }


def works_raw(search=None, *, ror=None, doi=None, title_search=None,
              from_publication_date=None, to_publication_date=None,
              work_type=None, sort=None,
              per_page=25, cursor=None, select=None, cache=None, no_cache=False):
    """→ {total, count, rows, next_cursor, params, _meta}; /works direct, verbatim name.
    search full-text × ror (exact institutions.ror) × doi × title_search (title.search) — the
    four constraints combine with AND into filter; at least one constraint (local wall: a
    cursor is not a constraint, and a date/type window alone is still a whole-corpus slice —
    the scan is served by the bulk pipeline); 0.3.86 DX2 adds the narrowing filters
    from/to_publication_date (ISO YYYY-MM-DD), work_type (upstream's own 25-type closed set),
    and sort (relevance_score|publication_date|publication_year|cited_by_count :asc|desc);
    per_page 1-200 (explicit upstream 400 wall); cursor=meta.next_cursor to continue (it
    encodes paging only, the constraint parameters must be re-sent unchanged); select is
    force-merged with the core fields, accepts the row's friendly names as aliases
    (abstract/venue) and refuses unknown keys locally against upstream's own closed set
    (0.3.90 — they used to pass through verbatim and 400 with the explanation discarded).

    THE SEARCH-x-SORT LAW (0.3.90 usage drill): `search` alone ranks by upstream relevance —
    never stack a citation/date sort on the fuzzy full-text pool (mega-cited unrelated papers
    surface; the EHT black-hole paper answered a finance query at #3). Ranking classics =
    title_search (precise pool) x sort=cited_by_count. Rows carry pdf_url (the OA copy) and
    relevance_score (search-time) since 0.3.90."""
    from ..transport import call_provider
    from ..errors import SdkError

    q = str(search or "").strip() or None
    r_v = _norm_ror(ror)
    d_v = str(doi or "").strip() or None
    t_v = str(title_search or "").strip() or None
    if not (q or r_v or d_v or t_v):
        raise SdkError("usage_error", provider="openalex",
                       detail="openalex_works requires at least one of search/ror/doi/title_search"
                              " (a cursor is not a constraint; date/type filters narrow but do not"
                              " anchor — local safety wall: a bare whole-corpus "
                              "scan is served by the bulk pipeline)")
    pp = int(per_page)
    if not 1 <= pp <= _PER_PAGE_CAP:
        raise SdkError("usage_error", provider="openalex",
                       detail=f"per_page must be 1-{_PER_PAGE_CAP} (explicit upstream 400 wall, confirmed by probing 2026-10-26)")
    fd_v = _norm_date(from_publication_date, "from_publication_date")
    td_v = _norm_date(to_publication_date, "to_publication_date")
    ty_v = str(work_type or "").strip() or None
    if ty_v and ty_v not in _TYPE_SET:
        raise SdkError("usage_error", provider="openalex",
                       detail=f"work_type closed set is upstream's own vocabulary "
                              f"({len(_TYPE_SET)} types, captured from the upstream 400 error text, "
                              f"probed 2026-12-04), got '{ty_v}'")
    s_v = _norm_sort(sort)
    filters = []
    if r_v:
        filters.append(f"institutions.ror:{r_v}")
    if d_v:
        filters.append(f"doi:{d_v}")
    if t_v:
        filters.append(f"title.search:{t_v}")
    if fd_v:
        filters.append(f"from_publication_date:{fd_v}")
    if td_v:
        filters.append(f"to_publication_date:{td_v}")
    if ty_v:
        filters.append(f"type:{ty_v}")
    params = {"per-page": pp}
    if q:
        params["search"] = q
    if filters:
        params["filter"] = ",".join(filters)
    if s_v:
        params["sort"] = s_v
    cur = str(cursor or "").strip() or None
    if cur:
        params["cursor"] = cur
    sel = {x.strip() for x in (select if isinstance(select, (list, tuple))
                               else str(select or "").split(",")) if x and str(x).strip()}
    sel = {_SELECT_ALIASES.get(x, x) for x in sel}
    unknown = sel - _SELECT_FIELDS
    if unknown:
        raise SdkError("usage_error", provider="openalex",
                       detail=(f"unknown select field(s) {sorted(unknown)} — the closed set is "
                               f"upstream's own ({len(_SELECT_FIELDS)} fields, captured verbatim "
                               "from the upstream 400 error text, probed 2026-12-04); the row's "
                               "friendly names alias through: abstract->abstract_inverted_index, "
                               "venue->primary_location"))
    core = set(_CORE_FIELDS.split(","))
    if q:
        core.add("relevance_score")   # upstream computes the score only alongside a search
    params["select"] = ",".join(sorted(sel | core))
    r = call_provider(provider, "works", params, cache=cache, no_cache=no_cache)
    data = r["data"] or {}
    meta = data.get("meta") or {}
    rows = [_work_row(w) for w in data.get("results") or []]
    return {"total": meta.get("count"), "count": len(rows), "rows": rows,
            "next_cursor": meta.get("next_cursor"), "params": params, "_meta": r}


def _institution_row(i):
    return {
        "id": i.get("id"), "ror": i.get("ror"), "display_name": i.get("display_name"),
        "country_code": i.get("country_code"), "type": i.get("type"),
        "works_count": i.get("works_count"), "cited_by_count": i.get("cited_by_count"),
        "relevance_score": i.get("relevance_score"),
        "homepage_url": i.get("homepage_url"),
    }


def institutions_raw(search, *, per_page=25, cache=None, no_cache=False):
    """→ {total, count, rows, params, _meta}; /institutions?search= direct, verbatim name.
    search required (local wall); per_page 1-200 (same wall as works).
    Rows = institution candidate cards (ror/type/works_count); same-name clones in different
    countries coexist (a pfizer probe returned 24 candidates incl. US/UK/FR) — the first one is
    never auto-picked; pick the ROR explicitly and then query output via openalex_works
    (adversarial-review constraint 1)."""
    from ..transport import call_provider
    from ..errors import SdkError

    q = str(search or "").strip()
    if not q:
        raise SdkError("usage_error", provider="openalex", detail="openalex_institutions requires search (institution name)")
    pp = int(per_page)
    if not 1 <= pp <= _PER_PAGE_CAP:
        raise SdkError("usage_error", provider="openalex",
                       detail=f"per_page must be 1-{_PER_PAGE_CAP} (explicit upstream 400 wall)")
    params = {"search": q, "per-page": pp}
    r = call_provider(provider, "institutions", params, cache=cache, no_cache=no_cache)
    data = r["data"] or {}
    meta = data.get("meta") or {}
    rows = [_institution_row(i) for i in data.get("results") or []]
    return {"total": meta.get("count"), "count": len(rows), "rows": rows,
            "params": params, "_meta": r}


# ---------- 0.3.88 E28: the venue facet ----------

def _source_row(s):
    return {
        "id": s.get("id"), "issn_l": s.get("issn_l"), "issn": s.get("issn"),
        "display_name": s.get("display_name"),
        "host_organization_name": s.get("host_organization_name"),
        "country_code": s.get("country_code"), "type": s.get("type"),
        "works_count": s.get("works_count"), "cited_by_count": s.get("cited_by_count"),
        "is_oa": s.get("is_oa"), "is_in_doaj": s.get("is_in_doaj"),
        "homepage_url": s.get("homepage_url"),
        "first_publication_year": s.get("first_publication_year"),
        "last_publication_year": s.get("last_publication_year"),
        "alternate_titles": s.get("alternate_titles"),
    }


def sources_raw(search, *, per_page=25, cache=None, no_cache=False):
    """→ {total, count, rows, params, _meta}; /sources?search= direct, verbatim name.
    search required (local wall, same candidate-search semantics as institutions); per_page
    1-200 (same wall as works). Rows = journal/venue cards — issn_l joins back to unpaywall's
    journal_issn_l and DOAJ's journal.issns; works_count/cited_by_count gauge the venue's
    weight; is_in_doaj marks the DOAJ-indexed OA journals (a doaj_articles companion)."""
    from ..transport import call_provider
    from ..errors import SdkError

    q = str(search or "").strip()
    if not q:
        raise SdkError("usage_error", provider="openalex",
                       detail="openalex_sources requires search (journal/venue name)")
    pp = int(per_page)
    if not 1 <= pp <= _PER_PAGE_CAP:
        raise SdkError("usage_error", provider="openalex",
                       detail=f"per_page must be 1-{_PER_PAGE_CAP} (explicit upstream 400 wall)")
    params = {"search": q, "per-page": pp}
    r = call_provider(provider, "sources", params, cache=cache, no_cache=no_cache)
    data = r["data"] or {}
    meta = data.get("meta") or {}
    rows = [_source_row(i) for i in data.get("results") or []]
    return {"total": meta.get("count"), "count": len(rows), "rows": rows,
            "params": params, "_meta": r}

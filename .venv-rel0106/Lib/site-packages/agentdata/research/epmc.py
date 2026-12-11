"""epmc — Europe PMC (research-domain topic literature search; keyless).

The RESEARCH twin of healthcare's epmc provider (0.3.86 DX2): same provider id "epmc", one
politeness bucket — the cross-domain id-reuse precedent is dk-ft (company + legal, 0.3.80).
Why a second face for one source: the healthcare face searches by COMPANY AFFILIATION
(AFF:"…" — company evidence), this one searches by TOPIC and must carry abstracts.

THE CORE LAW (probed 2026-12-04, tmp/probe-dx2-research/p3_epmc.py): resultType=lite returns
NO abstractText (length 0) while resultType=core returns the full abstractText (1,086-2,063
chars on live rows) plus journalTitle/pubYear/pmid/doi/pubType. BOTH faces default to core
since 0.3.93 — the healthcare twin used to keep lite (0.3.86 ruling: "it wants affiliation
rows"; a medical-course team's feedback flipped it: the abstract is the row's payload, not an
extra). lite stays one flag away.

The URL-chain row projection is single-sourced from healthcare (one law, not two copies):
PPR preprints = article/PPR/{id}, pmcid = articles/{pmcid}, PAT has no EPMC page → None.
"""

provider = {
    # "epmc" (same id as healthcare/epmc.py — one host, one politeness bucket; module
    # filename = id with underscores so test_domain_layout's registry row resolves here)
    "id": "epmc",
    "baseUrl": "https://www.ebi.ac.uk/europepmc/webservices/rest",
    "rate": {"rps": 2, "burst": 4},
    "ops": {
        "search": {"path": "/search", "ttl": 24 * 3600},
        # 0.3.88 E28: the read layer. fulltext = JATS XML (accept:"text" — the payload is the
        # raw document string, parsed HERE with stdlib ElementTree, aligned with the Node text
        # faces); citations = the per-record citation list. Both are read-layer (stable
        # documents) → 7d TTL, vs the search's 24h.
        "fulltext": {"path": "/{pmcid}/fullTextXML", "accept": "text", "ttl": 7 * 24 * 3600,
                     "idempotent": True, "notFound": [404], "timeout": 60.0,
                     # THE CONTENT-NEGOTIATION LAW (live 2026-12-04): fullTextXML 406s on the
                     # transport default Accept: application/json — the endpoint wants a
                     # document-neutral */* (the probe's header-less urllib call is the same
                     # semantics); the only accept:'text' op so far that negotiates at all
                     "headers": {"Accept": "*/*"}},
        "citations": {"path": "/{src}/{ext_id}/citations", "ttl": 7 * 24 * 3600,
                      "idempotent": True},
    },
}


def _literature_row(x: dict, row_from_upstream) -> dict:
    """Healthcare's URL-chain row + the literature additions (doi/pub_type).

    The abstract AND the journal both ride the BASE row since 0.3.93 — healthcare's
    row_from_upstream carries abstractText verbatim and the CORE-SHAPE JOURNAL LAW fallback
    (lite: flat journalTitle; core: journalInfo.journal.title) — one law, not two copies;
    inline HTML entities like &lt;i&gt; arrive verbatim too, never stripped."""
    row = row_from_upstream(x)
    row["doi"] = x.get("doi")
    row["pub_type"] = x.get("pubTypeList") or None
    return row


def literature_raw(query, *, result_type="core", page_size=25, cursor_mark="*", sort=None,
                   fmt="json", cache=None, no_cache=False) -> dict:
    """→ {hitCount, count, rows[], next_cursor_mark, page_size, query, _meta}.

    Same wire contract as healthcare's search_raw (query/resultType/pageSize/cursorMark/sort
    verbatim + our defaults) — since 0.3.93 both twins default result_type=core (abstracts are
    the point). Walls shared with the twin: resultType closed set
    lite|core|full|idlist; format json only; pageSize 1-1000 (1001 → upstream errCode 404
    «Invalid page size», measured 2026-10-23); sort is a free upstream string ("CITED desc"
    measured working, echoed back in nextPageUrl)."""
    from ..transport import call_provider
    from ..errors import SdkError
    from ..healthcare.epmc import row_from_upstream

    q = str(query or "").strip()
    if not q:
        raise SdkError("usage_error", provider="epmc",
                       detail="query requires a search expression (Europe PMC all-field syntax)")
    rt = str(result_type or "core").strip()
    if rt not in ("lite", "core", "full", "idlist"):
        raise SdkError("usage_error", provider="epmc",
                       detail=f"the resultType closed set is lite|core|full|idlist, got '{rt}'")
    if str(fmt or "json").strip() != "json":
        raise SdkError("usage_error", provider="epmc",
                       detail="format supports only json (this stack parses JSON; for the xml face fetch it yourself along the evidence url)")
    ps = int(page_size)
    if not 1 <= ps <= 1000:
        raise SdkError("usage_error", provider="epmc",
                       detail=f"pageSize must be 1-1000 (upstream 1001 → errCode 404 Invalid page size, measured 2026-10-23), got {ps}")
    params = {"query": q, "format": "json", "resultType": rt,
              "pageSize": ps, "cursorMark": str(cursor_mark or "*")}
    if sort:
        params["sort"] = str(sort)
    r = call_provider(provider, "search", params, cache=cache, no_cache=no_cache)
    data = r["data"] or {}
    rows = ((data.get("resultList") or {}).get("result")) or []
    return {
        "hitCount": data.get("hitCount", len(rows)),
        "count": len(rows),
        "rows": [_literature_row(x, row_from_upstream) for x in rows],
        "next_cursor_mark": data.get("nextCursorMark"),
        "page_size": ps, "query": q, "params": params,
        "_meta": r,
    }


# ---------- 0.3.88 E28: the read layer (fulltext + citations) ----------

def _norm_pmcid(pmcid):
    """bare digits or PMC\\d+ → the PMC{digits} wire form (fullTextXML lives under the PMC
    prefix; a bare number 404s)."""
    from ..errors import SdkError
    v = str(pmcid or "").strip()
    if v.lower().startswith("pmc"):
        v = "PMC" + v[3:]
    if v.isdigit():
        v = "PMC" + v
    if not (v.startswith("PMC") and v[3:].isdigit()):
        raise SdkError("usage_error", provider="epmc",
                       detail=f"pmcid must be PMC\\d+ or bare digits (e.g. PMC13227603), got '{pmcid}'")
    return v


def _jats_text(el):
    """all text under an element, whitespace-collapsed (JATS inline tags — <xref>, <italic>,
    <sub>… — interleave itertext fragments; the join must not glue words together)."""
    return " ".join("".join(el.itertext()).split())


def _jats_section_map(xml_text):
    """JATS XML → (title, journal, year, abstract, sections[]).

    stdlib ElementTree; tag matching is namespace-blind (JATS sometimes carries xsi/
    xlink declarations on the root — the local names are what matter). Sections are the
    body's <sec><title> blocks (probed live PMC13227603: 26 sections, 143 KB XML); each
    carries heading + text — one call reads the paper. An article without <sec> blocks
    degrades to a single "(body)" section; abstract-less ones answer None."""
    import xml.etree.ElementTree as ET
    from ..errors import SdkError
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError as e:
        raise SdkError("upstream_unavailable", provider="epmc",
                       detail=f"fullTextXML did not parse as XML ({e}) — upstream shape drifted; "
                              "fetch it yourself via europepmc.org before retrying")
    title = journal = year = abstract = None
    front = root.find("front")
    if front is not None:
        tg = front.find(".//article-meta/title-group/article-title")
        if tg is not None:
            title = _jats_text(tg)
        jt = front.find(".//journal-meta/journal-title-group/journal-title")
        if jt is not None:
            journal = _jats_text(jt)
        yel = front.find(".//article-meta/pub-date/year")
        if yel is not None:
            year = (yel.text or "").strip() or None
        abst = front.find(".//article-meta/abstract")
        if abst is not None:
            abstract = _jats_text(abst)
            # the block's own <title>Abstract</title> is layout, not content
            if abstract[:8].lower() == "abstract":
                abstract = abstract[8:].strip() or None
    sections = []
    body = root.find("body")
    if body is not None:
        for sec in body.iter():
            if not sec.tag.endswith("sec"):
                continue
            tel = sec.find("title")
            if tel is None:
                continue  # untitled wrapper secs contribute through their titled children
            # own text only: the nested <sec> children would double-count and the sec's own
            # <title> is already the heading — clone without both
            clone = ET.Element(sec.tag)
            for child in sec:
                if child.tag.endswith("sec") or child.tag.endswith("title"):
                    continue
                clone.append(child)
            sections.append({"heading": _jats_text(tel), "text": _jats_text(clone)})
        if not sections:
            sections = [{"heading": "(body)", "text": _jats_text(body)}]
    return title, journal, year, abstract, sections


def fulltext_raw(pmcid, *, cache=None, no_cache=False) -> dict:
    """→ {pmcid, found, title, journal, year, abstract, sections[], n_sections, body_chars,
    html_url, params, _meta}; GET /{PMCID}/fullTextXML → JATS XML, parsed here into a
    section map (heading + text per <sec>).

    THE NON-OA 500 LAW (probed 2026-12-04, PMC11492715 repro): articles without a fulltext
    on record answer a DETERMINISTIC upstream 500 (JSON error body, not transient) — the
    error carries status 500 and the retry cannot fix a non-OA article; unknown PMCIDs join
    the 500 family too (2026-12-04 direct probes: PMC123 malformed and PMC00000001
    well-formed-but-absent BOTH 500) — the op's notFound:[404] stays as a defensive pin, no
    live 404 has ever been observed on this endpoint."""
    from ..transport import call_provider

    pid = _norm_pmcid(pmcid)
    params = {"pmcid": pid}
    r = call_provider(provider, "fulltext", params, cache=cache, no_cache=no_cache)
    title, journal, year, abstract, sections = _jats_section_map(r["data"] or "")
    body_chars = sum(len(s["text"]) for s in sections)
    return {
        "pmcid": pid, "found": True,
        "title": title, "journal": journal, "year": year, "abstract": abstract,
        "sections": sections, "n_sections": len(sections), "body_chars": body_chars,
        "html_url": f"https://europepmc.org/articles/{pid}",
        "params": params, "_meta": r,
    }


def _norm_epmc_record_id(record_id):
    """THE ID-FORM LAW (probed 2026-12-04): the citations endpoint addresses records as
    {SRC}/{ID} and a WRONG form answers a SILENT hitCount=0 — bare digits under the PMC
    source ('/PMC/8371605') returned 0 while '/PMC/PMC8371605' and '/MED/34265844' both
    returned 36,206 for AlphaFold. Normalization: bare digits → MED/{digits}; PMC\\d+ →
    PMC/PMC\\d+; explicit SRC/ID passes through with the PMC-vs-bare-digits guard."""
    import re
    from ..errors import SdkError
    v = str(record_id or "").strip()
    if v.isdigit():
        return "MED", v
    if re.fullmatch(r"PMC\d+", v, re.IGNORECASE):
        return "PMC", "PMC" + v[3:]
    m = re.fullmatch(r"([A-Z]{2,5})/(.+)", v)
    if m:
        src, rid = m.group(1), m.group(2)
        if src == "PMC" and not re.fullmatch(r"PMC\d+", rid):
            raise SdkError("usage_error", provider="epmc",
                           detail=f"the PMC source addresses records as PMC/PMC\\d+ — '{v}' is the "
                                  "bare-digit form that upstream answers with a SILENT hitCount=0 "
                                  "(probed 2026-12-04: /PMC/8371605 → 0, /PMC/PMC8371605 → 36,206); "
                                  "pass the pmcid with its PMC prefix")
        return src, rid
    raise SdkError("usage_error", provider="epmc",
                   detail="record id forms: bare digits (PMID→MED), PMC\\d+, or SRC/ID "
                          "(e.g. MED/34265844, PMC/PMC8371605); got '%s'" % record_id)


def citations_raw(record_id, *, page_size=25, offset=0, cache=None, no_cache=False) -> dict:
    """→ {hitCount, count, rows[], page_size, offset, source, ext_id, params, _meta};
    GET /{SRC}/{ID}/citations?format=json — the citing list of one record (rows: title/
    source/pub_year/journal_abbreviation/volume/page_info/author_string/citation_type/
    cited_by_count; the row id composes the europepmc.org article url). Read-layer 7d TTL.
    THE DEAD-OFFSET LAW (census 2026-12-07): upstream ignores every row-start spelling on
    /citations — offset/offSet/start all echo offSet:0 and answer page 1 (raw-probed ×3
    spellings ×3 offsets on MED/26017442); pageSize still works, deep paging is simply
    gone from this endpoint — the offset param stays on the wire for the day it returns."""
    from ..transport import call_provider
    from ..errors import SdkError

    src, rid = _norm_epmc_record_id(record_id)
    ps = int(page_size)
    if not 1 <= ps <= 1000:
        raise SdkError("usage_error", provider="epmc",
                       detail=f"page_size must be 1-1000 (same pageSize wall as the search), got {ps}")
    off = int(offset)
    if off < 0:
        raise SdkError("usage_error", provider="epmc", detail=f"offset must be ≥0, got {off}")
    params = {"src": src, "ext_id": rid, "format": "json", "pageSize": ps, "offSet": off}
    r = call_provider(provider, "citations", params, cache=cache, no_cache=no_cache)
    data = r["data"] or {}
    rows = ((data.get("citationList") or {}).get("citation")) or []
    out_rows = [{
        "id": c.get("id"), "source": c.get("source"), "title": c.get("title"),
        "pub_year": c.get("pubYear"), "journal_abbreviation": c.get("journalAbbreviation"),
        "volume": c.get("volume"), "page_info": c.get("pageInfo"),
        "author_string": c.get("authorString"), "citation_type": c.get("citationType"),
        "cited_by_count": c.get("citedByCount"),
        "url": (f"https://europepmc.org/article/{c.get('source')}/{c.get('id')}"
                if c.get("source") and c.get("id") else None),
    } for c in rows]
    return {
        "hitCount": data.get("hitCount", len(out_rows)),
        "count": len(out_rows),
        "rows": out_rows,
        "page_size": ps, "offset": off, "source": src, "ext_id": rid,
        "params": params, "_meta": r,
    }

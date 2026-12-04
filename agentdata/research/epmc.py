"""epmc — Europe PMC (research-domain topic literature search; keyless).

The RESEARCH twin of healthcare's epmc provider (0.3.86 DX2): same provider id "epmc", one
politeness bucket — the cross-domain id-reuse precedent is dk-ft (company + legal, 0.3.80).
Why a second face for one source: the healthcare face searches by COMPANY AFFILIATION
(AFF:"…" — company evidence), this one searches by TOPIC and must carry abstracts.

THE CORE LAW (probed 2026-12-04, tmp/probe-dx2-research/p3_epmc.py): resultType=lite returns
NO abstractText (length 0) while resultType=core returns the full abstractText (1,086-2,063
chars on live rows) plus journalTitle/pubYear/pmid/doi/pubType. The healthcare face keeps
lite (it wants affiliation rows); this face defaults to core — an abstract-less literature
search is the finding this face exists to fix.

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
    },
}


def _literature_row(x: dict, row_from_upstream) -> dict:
    """Healthcare's URL-chain row + the literature additions (abstract/doi/pub_type/journal).

    abstractText arrives with inline HTML entities on some rows (e.g. &lt;i&gt;) — carried
    verbatim, never stripped: the SDK passes upstream text through, it does not edit it.

    THE CORE-SHAPE JOURNAL LAW (probed 2026-12-04): lite rows carry the flat journalTitle,
    core rows NULL it and nest the journal at journalInfo.journal.title (pub types likewise
    move to pubTypeList) — the fallback chain serves both shapes."""
    row = row_from_upstream(x)
    row["journal"] = (x.get("journalTitle")
                      or ((x.get("journalInfo") or {}).get("journal") or {}).get("title")
                      or row.get("journal"))
    row["abstract"] = x.get("abstractText") or None
    row["doi"] = x.get("doi")
    row["pub_type"] = x.get("pubTypeList") or None
    return row


def literature_raw(query, *, result_type="core", page_size=25, cursor_mark="*", sort=None,
                   fmt="json", cache=None, no_cache=False) -> dict:
    """→ {hitCount, count, rows[], next_cursor_mark, page_size, query, _meta}.

    Same wire contract as healthcare's search_raw (query/resultType/pageSize/cursorMark/sort
    verbatim + our defaults) — the ONE behavioral difference is the default result_type=core
    (abstracts are the point here). Walls shared with the twin: resultType closed set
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

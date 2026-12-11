"""ons — UK Office for National Statistics datasets API (api.beta.ons.gov.uk; keyless).

One face: datasets — the ONS dataset catalogue (/v1/datasets) in two lanes:
  * --id: the detail card of one dataset (the full object verbatim — contacts /
    methodologies / qmi / related_datasets / links with the latest-version pointer).
  * --search (+ --limit / --offset): a LOCAL keyword scan over the fetched page.

Channel decisions (verified first-hand 2026-12-08, tmp/probe-economy-0398/):
  * THE ROBOTS-4XX LAW: api.beta.ons.gov.uk/robots.txt answers 404 — RFC 9309 treats an
    unreachable robots (4xx) as NO restrictions; the host is in the compliance band clean.
  * THE DEAD-SEARCH LAW (proven byte-identical): the upstream ?search= parameter is
    DECORATIVE — /v1/datasets?search=labour+market answers the same list as the bare call
    (measured 2026-12-08). The face never sends it; --search is a local case-insensitive
    substring over title / description / id / keywords on the fetched page.
  * THE ONE-PAGE CATALOGUE LAW: the whole catalogue is 339 datasets on probe day —
    limit=1000 holds it in one payload. Upstream honors limit/offset (envelope
    {items, count, offset, limit, total_count}; offset beyond the end answers an empty
    items, not an error); limit=5000 answers 400 — the local cap is 1000.
Rate: no published per-second limit -> polite tier 0.5 rps / burst 2.
TTL: 24h (the catalogue moves on ONS release days).
License: OGL v3 — "Most content on this website is available under the Open Government
Licence (OGL)" verbatim on ons.gov.uk/help/termsandconditions (fetched 2026-12-08).
"""
from ..errors import SdkError

provider = {
    "id": "ons",
    "baseUrl": "https://api.beta.ons.gov.uk",
    "rate": {"rps": 0.5, "burst": 2},
    "ops": {
        "datasets": {"path": "/v1/datasets", "notFound": [404], "timeout": 60.0},
        "dataset": {"path": "/v1/datasets/{id}", "notFound": [404], "timeout": 60.0},
    },
    "ttl": {"datasets": 24 * 3600, "dataset": 24 * 3600},
}

_MAX_LIMIT = 1000   # upstream answers 400 beyond this (measured limit=5000 -> 400)

_CARD_KEYS = ("id", "title", "description", "keywords", "last_updated", "release_frequency",
              "state", "unit_of_measure", "national_statistic", "next_release")


def _call(op, params=None, cache=None, no_cache=False):
    from ..transport import call_provider
    return call_provider(provider, op, params or {}, cache=cache, no_cache=no_cache)


def _norm_id(dsid):
    t = str(dsid or "").strip()
    if not t:
        raise SdkError("usage_error", provider="ons",
                       detail="ons_datasets --id requires a dataset id (list them with "
                              "ons_datasets --search, e.g. wellbeing-quarterly)")
    return t


def datasets_raw(dsid=None, search=None, *, limit=100, offset=0, cache=None, no_cache=False):
    """-> id lane: {dataset, params, _meta} (the detail object verbatim);
    search lane: {total, count, rows, params, _meta} — rows are trimmed catalogue cards,
    the keyword scan is LOCAL (THE DEAD-SEARCH LAW: upstream ?search= is decorative and
    is never sent)."""
    tp = int(limit)
    sk = int(offset)
    if tp < 1 or tp > _MAX_LIMIT:
        raise SdkError("usage_error", provider="ons",
                       detail=f"--limit must be 1-{_MAX_LIMIT} (the upstream answers 400 beyond; "
                              f"limit={_MAX_LIMIT} holds the whole catalogue)")
    if sk < 0:
        raise SdkError("usage_error", provider="ons", detail="--offset must be >= 0")
    if dsid:
        if search:
            raise SdkError("usage_error", provider="ons",
                           detail="--id and --search are exclusive lanes (the id lane is the "
                                  "detail card; the search lane scans the catalogue)")
        r = _call("dataset", {"id": _norm_id(dsid)}, cache=cache, no_cache=no_cache)
        d = r["data"]
        if not isinstance(d, dict) or "id" not in d:
            raise SdkError("upstream_unavailable", provider="ons",
                           detail=f"The ONS dataset detail is not a dataset object: "
                                  f"{str(d)[:160]!r}")
        return {"dataset": d, "params": {"id": d.get("id")}, "_meta": r}
    q = str(search or "").strip()
    if not q:
        raise SdkError("usage_error", provider="ons",
                       detail="ons_datasets needs one lane: --id (detail card) or --search "
                              "(catalogue scan)")
    r = _call("datasets", {"limit": tp, "offset": sk}, cache=cache, no_cache=no_cache)
    env = r["data"]
    if not isinstance(env, dict) or "items" not in env:
        raise SdkError("upstream_unavailable", provider="ons",
                       detail=f"The ONS catalogue answer is not the envelope shape "
                              f"{{items, count, offset, limit, total_count}}: {str(env)[:160]!r}")
    needle = q.lower()

    def _hit(x):
        hay = " ".join([str(x.get(k) or "") for k in ("title", "description", "id")]
                       + [str(kw) for kw in (x.get("keywords") or [])]).lower()
        return needle in hay

    rows = [{k: x.get(k) for k in _CARD_KEYS} for x in env["items"] if _hit(x)]
    return {"total": int(env.get("total_count") or 0),
            "count": len(rows), "rows": rows,
            "page_count": int(env.get("count") or 0),
            "params": {"search": q, "limit": tp, "offset": sk}, "_meta": r}

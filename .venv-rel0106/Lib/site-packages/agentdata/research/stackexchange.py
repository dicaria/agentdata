"""stackexchange — Stack Exchange /2.3/search/advanced (question search across the network;
keyless).

The practitioner-Q&A evidence face (0.3.95, book-761 class ②): searches questions on any SE
site (stackoverflow, workplace, serverfault, ...) with the advanced operator set — this is the
/advanced endpoint precisely because `sort=relevance` is advanced-only (the plain /search
endpoint has no relevance ordering).

THE QUOTA LAW (live 2026-12-07): anonymous requests draw a 300/day/IP pool (quota_max=300 in
every response; the probe burned 300→289 across five calls) — a SHARED pool for every caller
on this machine. The engine is quota-aware: rate 0.25 rps, cache TTL 24h (aligned to the daily
quota window), and NO fan-out walks — repeated queries answer from cache. quota_remaining
rides every envelope so the caller can see the burn.

THE GZIP LAW (measured 2026-12-07): SE gzips ONLY when the client advertises Accept-Encoding.
The house transport (stdlib urllib, no Accept-Encoding header) receives identity JSON — no
decompression anywhere in this engine. Book-761's "gzip mandatory" was a probe-stack artifact
(the probe client sent its own Accept-Encoding).

THE LICENSE LAW: every row carries content_license verbatim (observed CC BY-SA 4.0 on
workplace, CC BY-SA 3.0 on stackoverflow — the version is per-site). Redistributing row
content inherits that license and its attribution/share-alike obligations — the caller's duty;
this face never strips or rewrites the field.

PII note: owner is a pseudonymous account payload (display_name + user_id + reputation) — the
face queries QUESTIONS, not persons; owner rides as attribution metadata only.

jurisdiction GLOBAL (naming §三.3: the network spans the world; `site` is the per-row data
dimension — stackoverflow/superuser/... — not a source country).
"""

from datetime import datetime, timezone

from ..errors import SdkError

provider = {
    "id": "stackexchange",
    "baseUrl": "https://api.stackexchange.com",
    "rate": {"rps": 0.25, "burst": 1},  # THE QUOTA LAW — polite against the 300/day/IP pool
    "ops": {
        "search": {"path": "/2.3/search/advanced", "ttl": 24 * 3600},
    },
}

# /advanced sort values (relevance is advanced-only — the reason this face exists)
SORTS = ("relevance", "activity", "votes", "creation")
ORDERS = ("desc", "asc")


def _norm_site(site):
    if site is None or not str(site).strip():
        raise SdkError("usage_error", provider="stackexchange",
                       detail="stackexchange_search_advanced requires --site (an SE site slug, "
                              "e.g. stackoverflow, workplace, serverfault)")
    return str(site).strip()


def _norm_sort(sort):
    s = str(sort or "relevance").strip().lower()
    if s not in SORTS:
        raise SdkError("usage_error", provider="stackexchange",
                       detail=f"sort must be one of {list(SORTS)} (relevance is advanced-only — "
                              f"the plain /search endpoint has no such ordering), got {sort!r}")
    return s


def _norm_order(order):
    o = str(order or "desc").strip().lower()
    if o not in ORDERS:
        raise SdkError("usage_error", provider="stackexchange",
                       detail=f"order must be one of {list(ORDERS)}, got {order!r}")
    return o


def _to_int(v, name):
    try:
        return int(str(v).strip())
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="stackexchange",
                       detail=f"{name} must be an integer, got {v!r}")


def _iso(epoch):
    """SE unix epoch → ISO UTC (deterministic, no locale); None-safe."""
    if isinstance(epoch, (int, float)) and epoch > 0:
        return datetime.fromtimestamp(epoch, tz=timezone.utc).isoformat().replace("+00:00", "Z")
    return None


def _item_row(i: dict) -> dict:
    """One question → the evidence row. accepted_answer_id appears only on answered questions
    (default filter, no custom filter param — content_license/last_edit_date ride it too)."""
    owner = i.get("owner") or {}
    return {
        "question_id": i.get("question_id"),
        "title": i.get("title"),
        "link": i.get("link"),
        "score": i.get("score"),
        "answer_count": i.get("answer_count"),
        "view_count": i.get("view_count"),
        "is_answered": i.get("is_answered"),
        "accepted_answer_id": i.get("accepted_answer_id"),
        "tags": i.get("tags"),
        "creation_date": _iso(i.get("creation_date")),
        "last_activity_date": _iso(i.get("last_activity_date")),
        "last_edit_date": _iso(i.get("last_edit_date")),
        "content_license": i.get("content_license"),  # verbatim, per-site version (THE LICENSE LAW)
        "owner": {  # pseudonymous attribution payload — not a persons panel
            "display_name": owner.get("display_name"),
            "user_id": owner.get("user_id"),
            "reputation": owner.get("reputation"),
            "user_type": owner.get("user_type"),
        },
    }


def search_advanced_raw(q, *, site, order="desc", sort="relevance", tagged=None,
                        pagesize=None, page=None, cache=None, no_cache=False) -> dict:
    """→ {count, rows[], has_more, quota_max, quota_remaining, backoff?, page, pagesize,
    params, _meta}. q is a free-text term (advanced operators like [tag] "exact" accepted
    upstream); tagged is the AND-joined semicolon list; paging is page/pagesize (upstream
    default pagesize=30); has_more drives the next page; quota_remaining is the shared
    300/day/IP pool after this call (THE QUOTA LAW)."""
    from ..transport import call_provider

    if q is None or not str(q).strip():
        raise SdkError("usage_error", provider="stackexchange",
                       detail="stackexchange_search_advanced requires --q (a free-text term; "
                              "upstream advanced operators like [tag] and \"exact phrase\" apply)")
    params = {"q": str(q).strip(), "site": _norm_site(site),
              "order": _norm_order(order), "sort": _norm_sort(sort)}
    if tagged is not None and str(tagged).strip():
        params["tagged"] = str(tagged).strip()
    if pagesize not in (None, ""):
        ps = _to_int(pagesize, "pagesize")
        if ps < 1 or ps > 100:
            raise SdkError("usage_error", provider="stackexchange",
                           detail=f"pagesize must be 1..100 (upstream's own bound), got {pagesize!r}")
        params["pagesize"] = ps
    if page not in (None, "", 1):
        pg = _to_int(page, "page")
        if pg < 1:
            raise SdkError("usage_error", provider="stackexchange",
                           detail=f"page must be >= 1, got {page!r}")
        params["page"] = pg
    r = call_provider(provider, "search", params, cache=cache, no_cache=no_cache)
    data = r["data"] or {}
    rows = data.get("items") or []
    out = {
        "count": len(rows),
        "rows": [_item_row(i) for i in rows],
        "has_more": data.get("has_more"),
        "quota_max": data.get("quota_max"),
        "quota_remaining": data.get("quota_remaining"),
        "page": int(params.get("page", 1)),
        "pagesize": int(params.get("pagesize", 30)),
        "params": params,
        "_meta": r,
    }
    if data.get("backoff") is not None:
        out["backoff"] = data.get("backoff")  # upstream's throttle signal, surfaced verbatim
    return out

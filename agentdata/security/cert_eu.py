"""cert_eu — CERT-EU (the interinstitutional EU computer emergency response team) advisory feed
(cert.europa.eu; keyless).

security national-CERT face (0.3.109 = batch E43; admitted from research booklet 776
security-sweep, re-probed live 2026-12-14, tmp/probe-security-03109/ probe1/2/3).

THE RSS-IS-THE-LANE LAW: /publications/security-advisories-rss answers an RSS 2.0 channel
(10 items live 2026-12-14, newest first, items carry title / link / description (escaped HTML,
"2026-027: …" numbering in the titles) / pubDate / guid). THE HTML PAGES of the same host
answered 502 to this egress on every path tried (home, the publications list, /legal-notice —
three tries each on 2026-12-14) while the RSS answered 200 throughout — the feed is the lane;
no page-scraping face is formed here.

Robots (2026-12-14): cert.europa.eu/robots.txt is `Allow: /` with two static-resource
disallows (/files/css/*, /files/js/*) — the RSS path is open (read BEFORE any call).

THE WINDOW LAW: a fixed newest-first window (10 items live) with no paging and no query
parameters — q / cve / since are LOCAL post-filters (the shared trio) and --limit/--offset a
local slice. Feed language is English. The advisories are numbered 2026-0xx in the titles and
their links are the publication pages.

Licence: NOT READABLE from this egress — the host's page paths answer 502 and the RSS channel
carries no rights element, so this face carries no licence key (honest-uncovered; CERT-EU is
an EU body and an EU default licence is NOT assumed without a readable statement).
Rate: no published quota -> 0.5 rps. The feed rolls as advisories publish -> TTL 15 min.
"""
from ..errors import SdkError
from ._feed import check_cve, check_date, cve_counts, parse_rss, project, select, span

_LICENCE = "not readable from this egress — the host's pages answer 502 and the RSS carries no rights element"
_BASE = "https://cert.europa.eu"

provider = {
    "id": "cert_eu",
    "baseUrl": _BASE,
    "rate": {"rps": 0.5, "burst": 2},
    "ops": {
        "rss": {"path": "/publications/security-advisories-rss", "accept": "text", "ttl": 900,
                "timeout": 60.0},
    },
    "ttl": {},
}

_LIMIT_CAP = 100


def _slice(limit, offset):
    try:
        lim, off = int(limit), int(offset)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="cert_eu",
                       detail=f"limit must be an integer 1-{_LIMIT_CAP} and offset an integer >= 0, "
                              f"got limit={limit!r} offset={offset!r}")
    if not 1 <= lim <= _LIMIT_CAP:
        raise SdkError("usage_error", provider="cert_eu",
                       detail=f"limit must be 1-{_LIMIT_CAP} (a local slice — the feed is one fixed "
                              f"window, there is no upstream limit parameter), got {limit!r}")
    if off < 0:
        raise SdkError("usage_error", provider="cert_eu",
                       detail=f"offset must be >= 0 (a local slice offset), got {offset!r}")
    return lim, off


def feed_raw(q=None, cve=None, since=None, *, full=False, limit=50, offset=0,
             cache=None, no_cache=False):
    """→ {feed_title, feed_url, window, total, count, offset, limit_applied, span, cve_counts,
    licence, full, body_hint?, rows[], params, _meta}. The CERT-EU advisory RSS window (10 items
    live 2026-12-14, newest first). q / cve / since are LOCAL filters; THE LEAN-DEFAULT LAW: rows
    carry the lead (excerpt) of the teaser; full=True adds the whole teaser text and markup."""
    from ..transport import call_provider

    lim, off = _slice(limit, offset)
    qv = str(q or "").strip()
    cv = check_cve(cve, "cert_eu")
    sv = check_date(since, "since", "cert_eu")
    r = call_provider(provider, "rss", {}, cache=cache, no_cache=no_cache)
    try:
        doc = parse_rss(r["data"] if isinstance(r["data"], str) else "")
    except ValueError as e:
        raise SdkError("upstream_unavailable", provider="cert_eu",
                       detail=f"cert.europa.eu did not answer the RSS feed: {e}")
    entries = doc["entries"]
    kept = select(entries, q=qv, cve=cv, since=sv)
    params = {k: v for k, v in (("q", qv or None), ("cve", cv), ("since", sv)) if v}
    out = {"feed_title": doc["feed_title"], "feed_url": f"{_BASE}/publications/security-advisories-rss",
           "window": len(entries), "total": len(kept), "count": len(kept[off:off + lim]),
           "offset": off, "limit_applied": lim, "span": span(kept),
           "cve_counts": cve_counts(kept), "licence": _LICENCE, "full": bool(full),
           "rows": [project(e, key=e["id"], text=e["summary_text"], html=e["summary_html"],
                            full=bool(full))
                    for e in kept[off:off + lim]],
           "params": params, "_meta": r}
    if not full:
        out["body_hint"] = ("rows carry the lead (excerpt) of each item — full=True adds the "
                            "whole teaser text and markup")
    return out

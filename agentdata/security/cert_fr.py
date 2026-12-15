"""cert_fr — CERT-FR, the ANSSI computer emergency response team feed
(www.cert.ssi.gouv.fr; keyless).

security national-CERT face (0.3.109 = batch E43; admitted from research booklet 776
security-sweep, re-probed live 2026-12-14, tmp/probe-security-03109/ probe1/2/3/11).

THE RSS-NOT-ATOM LAW: /feed/ answers an RSS 2.0 channel (40 items live 2026-12-14, newest
first) — not the Atom form the E40 national-CERT feeds carry; the shared _feed helper gained a
parse_rss branch so select / span / project / cve_counts behave identically across the family.
Items carry title / link / description (escaped HTML) / pubDate / guid; the description is the
advisory teaser (the full advisory lives on the linked avis page — a different door, not
formed here).

THE LINK-DOMAIN NOTE: the feed's links point at cert.cyber.gouv.fr (the avis pages moved to
the newer ANSSI cyber.gouv.fr family) while the feed itself lives on cert.ssi.gouv.fr — both
are ANSSI services; the rows carry the feed's own links verbatim.

THE WINDOW LAW: a fixed newest-first window of 40 items with no paging and no query
parameters — q / cve / since are LOCAL post-filters (the shared trio) and --limit/--offset a
local slice. Feed language is French.

Robots (2026-12-14): www.cert.ssi.gouv.fr/robots.txt allows `*` with five path disallows
(/pdf, /tar, /js, /fonts, /fiche/) — /feed/ is not among them (read BEFORE any call).
Licence (2026-12-14, the site's mentions légales verbatim): "les contenus présents sur le site
internet du CERT-FR sont couverts par la Licence Ouverte" (the Etalab Licence Ouverte v2.0 link
rides the sentence) — the open-licence family: free reuse WITH the source stated, so the row
carries free-with-attribution and the note names the Etalab licence.
Rate: no published quota -> 0.5 rps. The feed rolls several times a week -> TTL 15 min.
"""
from ..errors import SdkError
from ._feed import check_cve, check_date, cve_counts, parse_rss, project, select, span

_LICENCE = ("free-with-attribution — the ANSSI mentions légales state the CERT-FR contents are "
            "covered by the Etalab Licence Ouverte (v2.0): reuse permitted with the source stated")
_BASE = "https://www.cert.ssi.gouv.fr"

provider = {
    "id": "cert_fr",
    "baseUrl": _BASE,
    "rate": {"rps": 0.5, "burst": 2},
    "ops": {
        "feed": {"path": "/feed/", "accept": "text", "ttl": 900, "timeout": 60.0},
    },
    "ttl": {},
}

_LIMIT_CAP = 100


def _slice(limit, offset):
    try:
        lim, off = int(limit), int(offset)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="cert_fr",
                       detail=f"limit must be an integer 1-{_LIMIT_CAP} and offset an integer >= 0, "
                              f"got limit={limit!r} offset={offset!r}")
    if not 1 <= lim <= _LIMIT_CAP:
        raise SdkError("usage_error", provider="cert_fr",
                       detail=f"limit must be 1-{_LIMIT_CAP} (a local slice — the feed is one fixed "
                              f"window, there is no upstream limit parameter), got {limit!r}")
    if off < 0:
        raise SdkError("usage_error", provider="cert_fr",
                       detail=f"offset must be >= 0 (a local slice offset), got {offset!r}")
    return lim, off


def feed_raw(q=None, cve=None, since=None, *, full=False, limit=50, offset=0,
             cache=None, no_cache=False):
    """→ {feed_title, feed_url, window, total, count, offset, limit_applied, span, cve_counts,
    licence, full, body_hint?, rows[], params, _meta}. The CERT-FR RSS window (40 items live
    2026-12-14, newest first) in the feed's own order. q (substring over title + text), cve
    (exact CVE id against the derived cve_ids) and since (published on/after, leading-date
    compare on the feed's own pubDate) are LOCAL filters; THE LEAN-DEFAULT LAW: rows carry the
    lead (excerpt) of the teaser; full=True adds the whole teaser text and markup."""
    from ..transport import call_provider

    lim, off = _slice(limit, offset)
    qv = str(q or "").strip()
    cv = check_cve(cve, "cert_fr")
    sv = check_date(since, "since", "cert_fr")
    r = call_provider(provider, "feed", {}, cache=cache, no_cache=no_cache)
    try:
        doc = parse_rss(r["data"] if isinstance(r["data"], str) else "")
    except ValueError as e:
        raise SdkError("upstream_unavailable", provider="cert_fr",
                       detail=f"www.cert.ssi.gouv.fr did not answer the RSS feed: {e}")
    entries = doc["entries"]
    kept = select(entries, q=qv, cve=cv, since=sv)
    params = {k: v for k, v in (("q", qv or None), ("cve", cv), ("since", sv)) if v}
    out = {"feed_title": doc["feed_title"], "feed_url": f"{_BASE}/feed/",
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

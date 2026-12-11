"""se_certse — CERT-SE (Sweden's national CSIRT) Atom feed (www.cert.se; keyless).

security national-CERT face (0.3.106 = batch E40; admitted from research booklet 786
security-cert-sweep, re-probed live 2026-12-11, tmp/probe-security-03106/ probe1/2/8-10).

THE ONE-FEED LAW: https://www.cert.se/feed/atom.xml is the full-text feed — 20 entries (live
2026-12-11, published 2026-11-06 -> 2026-12-10), xml:lang="sv-SE", feed-level <updated> present,
every entry carrying <id> (the canonical article URL), <summary type="html"> (the lead) and
<content type="html"> (the whole advisory: impact, affected products, recommendations and a
"Källor" section with the vendor / CISA links). The sibling /feed/rss.xml is a 7.5 KB teaser
feed; /feed/json and /rss.xml are 404. There is no English edition: /en/feed/atom.xml and
?lang=en answer the SAME Swedish document byte for byte (105,798 B) — one feed, Swedish text.

THE WINDOW LAW: the feed is a fixed newest-first window with NO paging and takes no query
parameters — `--q` / `--cve` / `--since` are local post-filters over the window and
--limit/--offset a local slice.

THE LEAD-OF-CONTENT LAW: in every entry (20 of 20 live 2026-12-11) the <summary> is the lead
paragraph(s) of <content> — an exact prefix — so a row needs only the content.

THE LEAN-DEFAULT LAW: rows carry the identity fields, the derived `cve_ids` and the lead of the
body (`excerpt`); full=True adds `text` (the visible text, derived: tags dropped, entities
decoded, one line per block) and `html` (verbatim — the Källor links ride in it). `cve_ids` is a
derived field too: a CVE-YYYY-NNNN+ scan over title + markup, since the feed does not tag CVEs.

Licence: the parent authority's terms — free use with the source stated. www.cert.se/om-cert-se
verbatim (live 2026-12-11): "CERT-SE:s verksamhet bedrivs vid Nationellt cybersäkerhetscenter
(NCSC), som är en del av Försvarets radioanstalt (FRA)." and "Den 1 juli 2026 övergick
cyberverksamheten från Myndigheten för civilt försvar (MCF) till Nationellt cybersäkerhetscenter
(NCSC) vid Försvarets radioanstalt (FRA)." — the site's own footer links fra.se for its legal
pages. FRA's "Om webbplatsen" (https://www.fra.se/omfra/omwebbplatsen) verbatim:
"Informationen som finns på FRA:s webbplats är öppen men omfattas av lagen om upphovsrätt. Det
går bra att använda texter från FRA:s webbplats under förutsättning att källan anges."
(photographs and some digitised publications are protected — not this text). GAP, stated: the
permission stands on fra.se; cert.se carries no terms page of its own and the feed has no
<rights> element.
Robots (2026-12-11): www.cert.se/robots.txt 404 = no rules. No published quota -> 0.5 rps;
the feed rolls several times a day -> TTL 15 min.
"""
from ..errors import SdkError
from ._feed import cve_counts, parse_atom, project, select, span

_LIMIT_CAP = 100  # a local slice cap (envelope size, not upstream politeness)
_LICENCE = "FRA website terms — texts may be used provided the source is stated (attribution)"
_ATTRIBUTION = "state the source, e.g. Källa: CERT-SE (cert.se)"
BODY_HINT = "rows carry the lead (excerpt) of each entry — full=True adds the whole text and markup"
_BASE = "https://www.cert.se"

provider = {
    "id": "se_certse",
    "baseUrl": _BASE,
    "rate": {"rps": 0.5, "burst": 2},
    "ops": {
        "feed": {"path": "/feed/atom.xml", "accept": "text", "ttl": 900, "timeout": 60.0},
    },
    "ttl": {},
}


def _slice(limit, offset):
    try:
        lim, off = int(limit), int(offset)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="se_certse",
                       detail=f"limit must be an integer 1-{_LIMIT_CAP} and offset an integer >= 0, "
                              f"got limit={limit!r} offset={offset!r}")
    if not 1 <= lim <= _LIMIT_CAP:
        raise SdkError("usage_error", provider="se_certse",
                       detail=f"limit must be 1-{_LIMIT_CAP} (a local slice — the feed is one fixed "
                              f"window, there is no upstream limit parameter), got {limit!r}")
    if off < 0:
        raise SdkError("usage_error", provider="se_certse",
                       detail=f"offset must be >= 0 (a local slice offset), got {offset!r}")
    return lim, off


def _row(e, full):
    # THE LEAD-OF-CONTENT LAW: content already opens with the summary's text
    return project(e, key=e["id"], text=e["content_text"], html=e["content_html"], full=full)


def feed_raw(q=None, cve=None, since=None, *, full=False, limit=50, offset=0, cache=None,
             no_cache=False):
    """→ {feed_title, feed_id, feed_url, feed_lang, feed_updated, window, total, count, offset,
    limit_applied, span, cve_counts, licence, attribution, full, body_hint?, rows[], params,
    _meta}. The CERT-SE advisory feed window (live 2026-12-11: 20 entries) in the feed's own
    order; q (substring over title + text), cve (exact CVE id against the derived cve_ids) and
    since (published on/after) are LOCAL filters over the window. THE LEAN-DEFAULT LAW: rows
    carry the lead (excerpt) of the advisory; full=True adds the whole text (derived) and the
    markup (verbatim — the Källor links ride in it)."""
    from ..transport import call_provider
    from ._feed import check_cve, check_date

    lim, off = _slice(limit, offset)
    qv = str(q or "").strip()
    cv = check_cve(cve, "se_certse")
    sv = check_date(since, "since", "se_certse")
    r = call_provider(provider, "feed", {}, cache=cache, no_cache=no_cache)
    try:
        doc = parse_atom(r["data"] if isinstance(r["data"], str) else "")
    except ValueError as e:
        raise SdkError("upstream_unavailable", provider="se_certse",
                       detail=f"www.cert.se did not answer the Atom feed: {e}")
    entries = doc["entries"]
    kept = select(entries, q=qv, cve=cv, since=sv)
    params = {k: v for k, v in (("q", qv or None), ("cve", cv), ("since", sv)) if v}
    out = {"feed_title": doc["feed_title"], "feed_id": doc["feed_id"],
           "feed_url": f"{_BASE}/feed/atom.xml", "feed_lang": doc["feed_lang"],
           "feed_updated": doc["feed_updated"], "window": len(entries), "total": len(kept),
           "count": len(kept[off:off + lim]), "offset": off, "limit_applied": lim,
           "span": span(kept), "cve_counts": cve_counts(kept), "licence": _LICENCE,
           "attribution": _ATTRIBUTION, "full": bool(full),
           "rows": [_row(e, bool(full)) for e in kept[off:off + lim]], "params": params, "_meta": r}
    if not full:
        out["body_hint"] = BODY_HINT
    return out

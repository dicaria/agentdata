"""at_certat — CERT.at (Austria's computer emergency response team) Atom feeds
(www.cert.at; keyless).

security national-CERT face (0.3.106 = batch E40; admitted from research booklet 786
security-cert-sweep, re-probed live 2026-12-11, tmp/probe-security-03106/ probe1/2/7-9).

THE FEED-FAMILY LAW: CERT.at documents its machine feeds on ONE page
(https://www.cert.at/de/services/feeds) — five feeds, each offered as RSS 2.0 and Atom 1.0
(the page's own order and wording):
  warnings  /cert-at.de.warnings.atom_1.0.xml  Warnungen      "alle Warnungen von www.CERT.at"
  blog      /cert-at.de.blog.atom_1.0.xml      Blog           "Der deutschsprachige Blog von CERT.at"
  daily     /cert-at.de.daily.atom_1.0.xml     Tagesberichte  "Alle Tagesberichte von CERT.at"
  current   /cert-at.de.current.atom_1.0.xml   Aktuelles      "Aktuelles von CERT.at"
  specials  /cert-at.de.specials.atom_1.0.xml  Spezielles     "Spezielle Themen von www.CERT.at"
This face pins the Atom 1.0 representation (one format, parsed locally); `feed` is a closed set
validated locally — the feed name rides the PATH, so an unknown name must never reach the wire.

THE NO-ID LAW: CERT.at's entries carry no Atom <id> and no <category>; they add Dublin Core
children (dc:creator, dc:date) — elements are matched by local name and the entry's alternate
link is the stable key (`id` in every row IS the canonical URL). The feed has no feed-level
<updated>; each entry carries published + updated.

THE FULL-BODY NOTE: in the warnings feed the <summary type="html"> is the WHOLE advisory
(sections Beschreibung / Auswirkungen / Betroffene Systeme / Lösung …, 3-10 KB of text, 207
vendor-reference anchors across the 50 entries live 2026-12-11) — the feed is the advisory body
itself, not a teaser.

THE LEAN-DEFAULT LAW: the whole warnings window is ~164 KB of text + ~236 KB of markup (the
blog and daily windows ~285 KB each) — too much to read as a list. Rows therefore carry the
identity fields, the derived `cve_ids` and the lead of the body (`excerpt`); full=True adds
`text` (the visible text, derived: tags dropped, entities decoded, one line per block) and
`html` (verbatim — the reference links ride in it). `cve_ids` is a derived field too: a
CVE-YYYY-NNNN+ scan over title + markup, since the feed does not tag CVEs.

THE WINDOW LAW: every feed is a fixed newest-first window with NO paging — 50 entries for
warnings / blog / daily / current and 12 for specials (live 2026-12-11; warnings reach back to
2023-10-31, daily to 2026-09-30, specials to 2013-07-17). The feeds take no query parameters:
`--q` / `--cve` / `--since` are local post-filters over the window and --limit/--offset a local
slice.

Licence: NOT STATED. The operator is a company (Impressum: "CERT.at GmbH ist eine Tochterfirma
der nic.at GmbH."; footer "2021 CERT.at GmbH") and the Impressum, Leitbild, Datenschutzerklärung
and the feeds page carry no reuse licence (all four read live 2026-12-11) — so this face carries
no licence key in the registry (honest-uncovered: the precedent for a private body that states
no licence) and the envelope says `licence: not stated`. The feeds are offered publicly for
subscription on the feeds page.
Robots (2026-12-11): www.cert.at/robots.txt is `User-agent: *` / `Disallow:` (24 B verbatim —
empty = full allow; the apex cert.at redirects to www). No published quota -> 0.5 rps; the feeds
roll several times a day -> TTL 15 min.
"""
from ..errors import SdkError
from ._feed import cve_counts, parse_atom, project, select, span

# the feeds page's own order (www.cert.at/de/services/feeds)
FEEDS = ("warnings", "blog", "daily", "current", "specials")
FEED_LABELS = {"warnings": "Warnungen", "blog": "Blog", "daily": "Tagesberichte",
               "current": "Aktuelles", "specials": "Spezielles"}
_LIMIT_CAP = 100  # a local slice cap (envelope size, not upstream politeness)
_LICENCE = "not stated — CERT.at GmbH publishes no reuse licence"
BODY_HINT = "rows carry the lead (excerpt) of each entry — full=True adds the whole text and markup"
_BASE = "https://www.cert.at"

provider = {
    "id": "at_certat",
    "baseUrl": _BASE,
    "rate": {"rps": 0.5, "burst": 2},
    "ops": {
        "feed": {"path": "/cert-at.de.{feed}.atom_1.0.xml", "accept": "text", "ttl": 900,
                 "timeout": 60.0},
    },
    "ttl": {},
}


def _slice(limit, offset):
    try:
        lim, off = int(limit), int(offset)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="at_certat",
                       detail=f"limit must be an integer 1-{_LIMIT_CAP} and offset an integer >= 0, "
                              f"got limit={limit!r} offset={offset!r}")
    if not 1 <= lim <= _LIMIT_CAP:
        raise SdkError("usage_error", provider="at_certat",
                       detail=f"limit must be 1-{_LIMIT_CAP} (a local slice — the feed is one fixed "
                              f"window, there is no upstream limit parameter), got {limit!r}")
    if off < 0:
        raise SdkError("usage_error", provider="at_certat",
                       detail=f"offset must be >= 0 (a local slice offset), got {offset!r}")
    return lim, off


def _row(e, full):
    """THE NO-ID LAW: the canonical URL is the key. No content element in this family."""
    return project(e, key=e["url"], text=e["summary_text"], html=e["summary_html"], full=full)


def feed_raw(feed="warnings", q=None, cve=None, since=None, *, full=False, limit=50, offset=0,
             cache=None, no_cache=False):
    """→ {feed, feed_title, feed_subtitle, feed_url, feed_updated, window, total, count, offset,
    limit_applied, span, cve_counts, licence, full, body_hint?, rows[], params, _meta}. One
    CERT.at feed window (default warnings — the advisories; live 2026-12-11: 50 entries) in the
    feed's own order. `feed` is the closed set warnings|blog|daily|current|specials; q
    (substring over title + text), cve (exact CVE id against the derived cve_ids) and since
    (published on/after) are LOCAL filters over the window. THE LEAN-DEFAULT LAW: rows carry the
    lead (excerpt) of the advisory; full=True adds the whole text (derived) and the markup
    (verbatim — the vendor-reference links ride in it)."""
    from ..transport import call_provider
    from ._feed import check_cve, check_date

    f = str(feed or "warnings").strip().lower()
    if f not in FEEDS:
        raise SdkError("usage_error", provider="at_certat",
                       detail=f"feed must be one of {list(FEEDS)} (the feeds page's five feeds: "
                              f"warnings = advisories), got {feed!r}")
    lim, off = _slice(limit, offset)
    qv = str(q or "").strip()
    cv = check_cve(cve, "at_certat")
    sv = check_date(since, "since", "at_certat")
    r = call_provider(provider, "feed", {"feed": f}, cache=cache, no_cache=no_cache)
    try:
        doc = parse_atom(r["data"] if isinstance(r["data"], str) else "")
    except ValueError as e:
        raise SdkError("upstream_unavailable", provider="at_certat",
                       detail=f"www.cert.at did not answer the Atom feed: {e}")
    entries = doc["entries"]
    kept = select(entries, q=qv, cve=cv, since=sv)
    params = {k: v for k, v in (("q", qv or None), ("cve", cv), ("since", sv)) if v}
    out = {"feed": f, "feed_title": doc["feed_title"], "feed_subtitle": doc["feed_subtitle"],
           "feed_url": f"{_BASE}/cert-at.de.{f}.atom_1.0.xml", "feed_updated": doc["feed_updated"],
           "window": len(entries), "total": len(kept), "count": len(kept[off:off + lim]),
           "offset": off, "limit_applied": lim, "span": span(kept),
           "cve_counts": cve_counts(kept), "licence": _LICENCE, "full": bool(full),
           "rows": [_row(e, bool(full)) for e in kept[off:off + lim]], "params": params, "_meta": r}
    if not full:
        out["body_hint"] = BODY_HINT
    return out

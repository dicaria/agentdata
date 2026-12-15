"""bacs — BACS (the Swiss National Cyber Security Centre's warnings service,
www.bacs.admin.ch; keyless).

security national-CERT face (0.3.109 = batch E43; admitted from research booklet 779
security-sweep, re-probed live 2026-12-14, tmp/probe-security-03109/ probe2/5/8).

THE NCSC->BACS MIGRATION LAW: the Swiss NCSC's warnings moved to the BACS host —
ncsc.admin.ch is now a Nuxt SPA whose sitemap.xml points at sitemap/<lang>.xml on
www.bacs.admin.ch (the booklet's discovery path, re-verified live). The face rides the new
host only.

THE SITEMAP-IS-INDEX LAW: the warnings index is the language sitemap itself —
sitemap/de.xml held 988 locs of which 38 are warnung-* pages (en.xml: 947 locs / 7 warnungs —
the non-German sites are partial; the counts drift with publications and no <lastmod> rides
the locs). The index lane parses the sitemap locally (slug / url), filters warnung-* — the
rest of the sitemap (site chrome) is not the warnings corpus.

THE DETAIL LANE: one warnung page is a Nuxt SSR document with the real content server-rendered
(155 KB live): the h1 title, a meta description + hero lead, the publish stamp
("Veröffentlicht am 18. November 2026" in the meta-info item) and the body sections. The face
returns title / published (the meta-info item text verbatim) / description / sections (the
h2 list) and — THE LEAN-DEFAULT LAW — the lead of the body (excerpt); full=True adds the whole
main-region text.

Robots (2026-12-14): www.bacs.admin.ch/robots.txt is `User-agent: *` / `Disallow:` (empty =
full allow) + the Sitemap line — read BEFORE any call, on the EXACT host (the apex
bacs.admin.ch answers the same; the sitemap locs carry www).
Licence: NOT STATED — the BACS pages carry no reuse licence and their only footer links are
the newsletter and the federal admin.ch rechtliches page, which names no BACS clause; this
face carries no licence key (honest-uncovered).
Rate: no published quota -> 0.5 rps. TTL: sitemap 6h, pages 7 days.
"""
import re

from ..errors import SdkError
from ._feed import excerpt, html_to_text

_BASE = "https://www.bacs.admin.ch"
_LANGS = ("de", "en", "fr", "it")
_LOC_RE = re.compile(r"<loc>\s*([^<]+)</loc>")
_H1_RE = re.compile(r"<h1[^>]*>(.*?)</h1>", re.S)
_META_RE = re.compile(r'<meta name="description" content="([^"]*)"')
_H2_RE = re.compile(r"<h2[^>]*>(.*?)</h2>", re.S)
_MAIN_RE = re.compile(r'<main id="main-content"')
_TAG_RE = re.compile(r"<[^>]+>")
_LIMIT_CAP = 200

provider = {
    "id": "bacs",
    "baseUrl": _BASE,
    "rate": {"rps": 0.5, "burst": 2},
    "ops": {
        "sitemap": {"path": "/sitemap/{lang}.xml", "accept": "text", "ttl": 6 * 3600},
        "page": {"path": "{page_url}", "accept": "text", "notFound": [404], "timeout": 60.0},
    },
    "ttl": {"page": 7 * 86400},
}


def _slice(limit, offset):
    try:
        lim, off = int(limit), int(offset)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="bacs",
                       detail=f"limit must be an integer 1-{_LIMIT_CAP} and offset an integer >= 0, "
                              f"got limit={limit!r} offset={offset!r}")
    if not 1 <= lim <= _LIMIT_CAP:
        raise SdkError("usage_error", provider="bacs",
                       detail=f"limit must be 1-{_LIMIT_CAP} (a local slice over the sitemap index), "
                              f"got {limit!r}")
    if off < 0:
        raise SdkError("usage_error", provider="bacs", detail="offset must be >= 0")
    return lim, off


def _lang_of(value):
    v = str(value or "de").strip().lower()
    if v not in _LANGS:
        raise SdkError("usage_error", provider="bacs",
                       detail=f"lang must be one of {list(_LANGS)} (the language sitemaps), "
                              f"got {value!r}")
    return v


def warnungen_raw(lang="de", slug=None, q=None, *, full=False, limit=50, offset=0,
                  cache=None, no_cache=False):
    """→ index lane: {lang, total, count, catalogue_count, rows[{slug, url, lang}], params, _meta}.
    → detail lane (--slug): {lang, slug, page{title, published, description, sections, excerpt,
    text?, html?}, params, _meta}. The index is the language sitemap's warnung-* locs (38 de /
    7 en live 2026-12-14); q is a LOCAL substring over the slug; --slug fetches the SSR page and
    extracts the card (THE LEAN-DEFAULT LAW: excerpt by default, full=True adds the main-region
    text and — the sections' h2 headings always ride the card)."""
    from ..transport import call_provider

    lng = _lang_of(lang)
    lim, off = _slice(limit, offset)
    qv = str(q or "").strip().lower()
    sl = str(slug or "").strip().strip("/")
    if sl and not re.fullmatch(r"[a-z0-9\-]+", sl):
        raise SdkError("usage_error", provider="bacs",
                       detail=f"slug takes the page slug from the sitemap index (e.g. "
                              f"warnung-java-2-de), got {slug!r}")
    if sl:  # the detail lane
        page_url = f"{_BASE}/{lng}/{sl}"
        r = call_provider(provider, "page", {"page_url": page_url}, cache=cache, no_cache=no_cache)
        doc = r["data"] if isinstance(r["data"], str) else ""
        card = _parse_page(doc)
        if full:
            mm = _MAIN_RE.search(doc)
            card["text"] = html_to_text(doc[mm.start():]) if mm else None
            card["html"] = doc[mm.start():] if mm else None
        card["lang"] = lng
        card["slug"] = sl
        return {"lang": lng, "slug": sl, "page": card, "params": {"lang": lng, "slug": sl},
                "_meta": r}
    r = call_provider(provider, "sitemap", {"lang": lng}, cache=cache, no_cache=no_cache)
    doc = r["data"] if isinstance(r["data"], str) else ""
    if "<urlset" not in doc:
        raise SdkError("upstream_unavailable", provider="bacs",
                       detail=f"the bacs {lng} sitemap is not a urlset (head {doc[:120]!r})")
    locs = [u.strip() for u in _LOC_RE.findall(doc)]
    warns = [u for u in locs if "warnung" in u]
    if not warns:
        raise SdkError("upstream_unavailable", provider="bacs",
                       detail=f"the bacs {lng} sitemap holds no warnung pages ({len(locs)} locs)")
    kept = [u for u in warns if qv in u.rsplit("/", 1)[-1].lower()]
    rows = [{"slug": u.rsplit("/", 1)[-1], "url": u, "lang": lng} for u in kept[off:off + lim]]
    return {"lang": lng, "total": len(kept), "count": len(rows),
            "catalogue_count": len(warns), "rows": rows,
            "params": {k: v for k, v in (("lang", lng), ("q", qv or None)) if v}, "_meta": r}


def _plain(html):
    return " ".join(html_to_text(html).split()) or None


def _parse_page(doc):
    m = _H1_RE.search(doc)
    title = _plain(m.group(1)) if m else None
    dm = _META_RE.search(doc)
    description = dm.group(1).strip() if dm else None
    published = None
    pm = re.search(r'class="meta-info__item">([^<]*)</span>', doc)
    if pm:
        published = " ".join(pm.group(1).split()) or None
    sections = [_plain(h) for h in _H2_RE.findall(doc)]
    sections = [s for s in sections if s]
    mm = _MAIN_RE.search(doc)
    text = html_to_text(doc[mm.start():]) if mm else None
    card = {"title": title, "published": published, "description": description,
            "sections": sections, "excerpt": excerpt(text, 320)}
    return card

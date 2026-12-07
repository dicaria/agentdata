"""nice — NICE guidance landing pages, by-slug (nice.org.uk; keyless).

healthcare clinical-guidance lane (0.3.91; admitted from wrap-readiness booklet 752, probed
live 2026-12-04, pln5/). NICE guidance landing pages are fully server-rendered (ng28 =
26.8 KB) and carry the guidance identity: title, last-updated date and the chapter map
(/guidance/<id>/chapter/<slug> — the readable section surface). HONEST-INDEX (the point-query
law, booklet 752 §2): there is NO keyless full index — ?page=2 on /guidance/published answers
403 (a pagination bot gate) and the sitemap carries no guidance enumeration — so the face is
strictly by-slug: the caller must already know the guidance id (ng28/ta905/cg186/ph41/es5/sg15
families). The tiering law ranks NICE below EMA (whose sitemap index enumerates the universe)
— this face says so rather than staying silent.

Measured contract (live 2026-12-04): /guidance/<slug> answers 200 server-rendered; the h1
carries the guidance title; "Last updated:  <date>" rides a definition-style label (also
"Published date:" on some families); the chapter links follow
href="/guidance/<slug>/chapter/<Title-Case-name>" (~22 self-links on ng28); a bogus slug
answers the NICE 404 page. Chapter URLs carry no checksum — slugs travel verbatim.
No published quota → 1/2 polite, TTL 24h (guidance updates ride a months cadence).
"""
provider = {
    "id": "nice",
    "baseUrl": "https://www.nice.org.uk",
    "rate": {"rps": 1, "burst": 2},
    "ops": {
        "guidance": {"path": "/guidance/{slug}", "timeout": 45.0, "accept": "text"},
    },
    "ttl": {"guidance": 24 * 3600},
}

import html as _html
import re as _re

_SLUG_RE = _re.compile(r"(?:ng|ta|cg|es|ph|sg)\d+[a-z]*")


def _txt(s):
    return _re.sub(r"\s+", " ", _html.unescape(_re.sub(r"<[^>]+>", "", s or ""))).strip()


def guidance_raw(slug, *, cache=None, no_cache=False):
    """→ {found, slug, title, last_updated, published, chapters[], url, _meta}. chapters =
    the section map [{title, path}] read off the landing page; a slug outside the measured
    families (ng/ta/cg/es/ph/sg + digits) is refused locally; honest-index: no keyless
    enumeration exists — this is a point query, the caller names the guidance id."""
    from ..errors import SdkError
    from ..transport import call_provider

    s = str(slug or "").strip().lower()
    if not _re.fullmatch(_SLUG_RE, s):
        raise SdkError("usage_error", provider="nice",
                       detail=f"slug must be a NICE guidance id of the measured families "
                              f"(ng|ta|cg|es|ph|sg + digits, e.g. ng28), got {slug!r}")

    r = call_provider(provider, "guidance", {"slug": s}, cache=cache, no_cache=no_cache)
    page = r["data"]
    h1 = _re.search(r"<h1[^>]*>(.*?)</h1>", page, _re.S)
    title = _txt(h1.group(1)) if h1 else None
    if not title or "Page not found" in (title or ""):
        raise SdkError("upstream_not_found", provider="nice",
                       detail=f"guidance {s} has no landing page on nice.org.uk")

    # the dates ride <time datetime="YYYY-MM-DD"> a tag-hop after the label (&nbsp; + an
    # opening <time> tag — closing-tag alternation alone misses them); bounded window keeps
    # the pair local even when the label repeats further down the page
    _DT = r'<time[^>]*datetime="([0-9]{4}-[0-9]{2}-[0-9]{2})"'
    lu = _re.search(r"Last updated:.{0,200}?" + _DT, page, _re.S)
    pd = _re.search(r"Published:.{0,200}?" + _DT, page, _re.S)
    chapters = []
    for m in _re.finditer(r'href="(/guidance/%s/chapter/[^"]+)"[^>]*>(.*?)</a>' % _re.escape(s),
                          page, _re.S):
        chapters.append({"title": _txt(m.group(2)), "path": m.group(1)})
    seen = set()
    chapters = [c for c in chapters if c["title"] and not (c["path"] in seen or seen.add(c["path"]))]

    return {
        "found": True,
        "slug": s,
        "title": title,
        "last_updated": _txt(lu.group(1)) if lu else None,
        "published": _txt(pd.group(1)) if pd else None,
        "chapters": chapters,
        "chapters_count": len(chapters),
        "url": provider["baseUrl"] + "/guidance/" + s,
        "index_note": "honest-index: NICE has no keyless guidance enumeration (pagination 403, "
                      "sitemap without guidance) — by-slug point query only",
        "_meta": r,
    }

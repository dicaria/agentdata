"""uspstf — US Preventive Services Task Force recommendation statements, by-slug (keyless).

healthcare preventive-medicine lane (0.3.91; admitted from wrap-readiness booklet 752, probed
live 2026-12-04, tmp/probe-wrap-e29/). The USPSTF recommendation statement page is fully
server-rendered (~193 KB) and carries the graded recommendation itself: the summary table
(Population | Recommendation | Grade — the A/B/C/D/I grading the clinical-decision world keys
on) plus the FAQ rendering and an ld+json Article card with datePublished. HONEST-INDEX (the
point-query law, booklet 752 §2): sitemap.xml and sitemap_index.xml both answer 404 and the
robots file declares none — the lowest tier of the by-slug family (below NICE, far below
EMA): the caller must already know the topic slug; the face names the missing door.

Measured contract (live 2026-12-04):
/uspstf/recommendation/<slug> answers 200 server-rendered (breast-cancer-screening); the
title reads "Recommendation: <Topic> | USPSTF"; the FIRST table on the page is the graded
summary (4 rows for breast cancer: one per population band, Grade B/C/D/I verbatim); the
ld+json Article carries datePublished (2024-04-30); the FAQ table follows. Grade cells travel
as bare letters — carried verbatim, never re-scored. A bogus slug answers the Drupal 404.
No published quota → 1/2 polite, TTL 24h (recommendations revise on a years cadence).
"""
provider = {
    "id": "uspstf",
    "baseUrl": "https://www.uspreventiveservicestaskforce.org",
    "rate": {"rps": 1, "burst": 2},
    "ops": {
        "recommendation": {"path": "/uspstf/recommendation/{slug}", "timeout": 60.0, "accept": "text"},
    },
    "ttl": {"recommendation": 24 * 3600},
}

import html as _html
import json as _json
import re as _re


def _txt(s):
    return _re.sub(r"\s+", " ", _html.unescape(_re.sub(r"<[^>]+>", "", s or ""))).strip()


def recommendation_raw(slug, *, cache=None, no_cache=False):
    """→ {found, slug, title, date_published, summary[], grades, url, _meta}. summary = the
    graded rows [{population, recommendation, grade}] from the page's first table; grades =
    the distinct grade letters; a slug outside ^[a-z0-9-]+$ is refused locally; honest-index:
    no sitemap exists (both sitemap.xml and sitemap_index.xml 404) — by-slug point query only."""
    from ..errors import SdkError
    from ..transport import call_provider

    s = str(slug or "").strip().lower()
    if not _re.fullmatch(r"[a-z0-9][a-z0-9-]{2,99}", s):
        raise SdkError("usage_error", provider="uspstf",
                       detail=f"slug must be the lowercased hyphenated topic name "
                              f"(e.g. breast-cancer-screening), got {slug!r}")

    r = call_provider(provider, "recommendation", {"slug": s}, cache=cache, no_cache=no_cache)
    page = r["data"]
    title_m = _re.search(r"<title>([^<]*)</title>", page)
    title = _txt(title_m.group(1)) if title_m else None
    if not title or "Page not found" in (title or ""):
        raise SdkError("upstream_not_found", provider="uspstf",
                       detail=f"recommendation {s} has no page on uspreventiveservicestaskforce.org")

    published = None
    for blob in _re.findall(r'<script type="application/ld\+json">(.*?)</script>', page, _re.S):
        try:
            j = _json.loads(blob)
        except ValueError:
            continue
        if isinstance(j, dict) and j.get("datePublished"):
            published = j["datePublished"]
            break

    # the graded summary is the FIRST table: header Population|Recommendation|Grade
    summary = []
    first = _re.search(r"<table[^>]*>(.*?)</table>", page, _re.S)
    if first:
        hdrs = [_txt(h).lower() for h in _re.findall(r"<th[^>]*>(.*?)</th>", first.group(1), _re.S)]
        if hdrs[:3] == ["population", "recommendation", "grade"]:
            for tr in _re.findall(r"<tr[^>]*>(.*?)</tr>", first.group(1), _re.S):
                cells = [_txt(c) for c in _re.findall(r"<td[^>]*>(.*?)</td>", tr, _re.S)]
                if len(cells) >= 3:
                    # the grade cell travels as a bare letter (measured); take its last token so a
                    # decorated variant still resolves — carried verbatim, never re-scored
                    tokens = cells[2].split()
                    summary.append({"population": cells[0], "recommendation": cells[1],
                                    "grade": tokens[-1] if tokens else cells[2].strip()})

    return {
        "found": True,
        "slug": s,
        "title": title.split(" | ")[0].replace("Recommendation: ", ""),
        "page_title": title,
        "date_published": published,
        "summary": summary,
        "grades": sorted({row["grade"] for row in summary if row["grade"]}),
        "url": provider["baseUrl"] + "/uspstf/recommendation/" + s,
        "index_note": "honest-index: USPSTF sitemaps are double-404 — by-slug point query only, "
                      "the caller names the topic",
        "_meta": r,
    }

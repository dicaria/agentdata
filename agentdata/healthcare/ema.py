"""ema — European Medicines Agency human EPAR medicine pages, by-slug (ema.europa.eu; keyless).

healthcare medicine-identity lane (0.3.91; admitted from wrap-batch2 booklet 753, probed live
2026-12-04, pln6/). The EPAR (European Public Assessment Report) page is the authoritative EU
medicine identity card: Name of medicine, Active substance (INN), Therapeutic area (MeSH
terms), EMA product number (EMEA/H/C/<nnnnnn>), Marketing-authorisation holder (the MAH
company name + full address — a company-adjacent edge), Opinion adopted / Marketing
authorisation issued / Revision dates, plus the Overview narrative and the EPAR-overview PDF
family. robots is the Drupal standard (bans /core/, /profiles/ etc.; content paths open) and
declares a sitemap — THE POINT-QUERY TIERING LAW (booklet 753 §2): EMA is the top tier of the
by-slug family because the sitemap paged index (?page=N x 2000 urls) enumerates the whole
EPAR universe; since 0.3.92 the universe ships WITH the face — the 2,365-slug snapshot in
_ema_epar_slugs.py (sweep booklet 754, 2026-12-04; re-verified drift-free 2026-12-07, zero
added/removed) — so the face answers BOTH the universe index (slug=None) and the by-slug
detail.

Measured contract (live 2026-12-04): /en/medicines/human/EPAR/<slug> answers 200 fully
server-rendered (~455 KB for keytruda), slug = the lowercased hyphenated medicine name
(keytruda); the identity card is a regular <dt><div>KEY</div></dt><dd><div>VALUE</div></dd>
definition list (address travels as a <p> with <br /> line breaks inside the dd); the Overview
section is an intro paragraph plus an indication <ul>; 49 distinct PDF hrefs ride the page,
the first being /en/documents/overview/<slug>-epar-medicine-overview_en.pdf (the EN EPAR
overview — language variants _bg/_es/_fr/... follow it).
No published quota → 1/2 polite, TTL 24h (EPAR cards revise on months, not days).
"""
provider = {
    "id": "ema",
    "baseUrl": "https://www.ema.europa.eu",
    "rate": {"rps": 1, "burst": 2},
    "ops": {
        "epar": {"path": "/en/medicines/human/EPAR/{slug}", "timeout": 60.0, "accept": "text"},
    },
    "ttl": {"epar": 24 * 3600},
}

import html as _html
import re as _re


def _txt(s):
    return _re.sub(r"\s+", " ", _html.unescape(_re.sub(r"<[^>]+>", "", s or ""))).strip()


def epar_raw(slug, *, cache=None, no_cache=False):
    """→ {found, slug, title, card{}, mah{}, therapeutic_areas[], overview, indications[],
    overview_pdf, pdf_count, _meta}. card is the dt/dd identity dict verbatim
    (name_of_medicine/active_substance/inn/ema_product_number/.../dates); mah carries the
    marketing-authorisation-holder company name + address lines; overview_pdf is the EN EPAR
    overview pointer (language variants ride pdf_urls). A bogus slug answers a Drupal 404 →
    upstream_not_found (honest, never fabricated)."""
    from ..errors import SdkError
    from ..transport import call_provider

    s = str(slug or "").strip().lower()
    if not _re.fullmatch(r"[a-z0-9][a-z0-9-]{1,79}", s):
        raise SdkError("usage_error", provider="ema",
                       detail=f"slug must be the lowercased hyphenated medicine name "
                              f"(e.g. keytruda), got {slug!r}")

    r = call_provider(provider, "epar", {"slug": s}, cache=cache, no_cache=no_cache)
    page = r["data"]
    if "EPAR" not in page[:20000] and "ema" not in page[:20000].lower():
        raise SdkError("upstream_unavailable", provider="ema",
                       detail="the EPAR answer does not look like an EMA page (shape drift)")

    title_m = _re.search(r"<title>([^<]*)</title>", page)
    title = _txt(title_m.group(1)) if title_m else None

    card = {}
    for m in _re.finditer(r"<dt[^>]*>\s*<div>([^<]+)</div>\s*</dt>\s*<dd[^>]*>\s*<div>(.*?)</div>\s*</dd>",
                          page, _re.S):
        key = _txt(m.group(1)).lower()
        val_html = m.group(2)
        if "<ul" in val_html:
            card[key] = [_txt(x) for x in _re.findall(r"<li[^>]*>(.*?)</li>", val_html, _re.S)]
        else:
            card[key] = _txt(val_html)

    # the MAH card: <div>Company</div><p>line<br />line<br />line</p> inside its dd
    mah = {}
    mah_m = _re.search(r"<dt[^>]*>\s*<div>Marketing authorisation holder</div>\s*</dt>\s*"
                       r"<dd[^>]*>\s*<div>\s*([^<]+?)\s*(?:<p>(.*?)</p>)?\s*</div>\s*</dd>", page, _re.S)
    if mah_m:
        mah = {"name": _txt(mah_m.group(1)),
               "address": [ln.strip() for ln in
                           _html.unescape(_re.sub(r"<br\s*/?>", "\n", mah_m.group(2) or "")).splitlines()
                           if ln.strip()]}

    intro_m = _re.search(r'ema-medicine__field-ema-introduction[^"]*"[^>]*>(.*?)</div>', page, _re.S)
    overview, indications = None, []
    if intro_m:
        seg = intro_m.group(1)
        paras = _re.findall(r"<p[^>]*>(.*?)</p>", seg, _re.S)
        overview = _txt(paras[0]) if paras else None
        indications = [_txt(x) for x in _re.findall(r"<li[^>]*>(.*?)</li>", seg, _re.S)]

    pdfs = [p for p in _re.findall(r'href="([^"]+\.pdf[^"]*)"', page) if p.startswith("/")]
    en_overview = next((p for p in pdfs if f"/overview/{s}-epar-medicine-overview_en.pdf" in p), None)

    return {
        "found": True,
        "slug": s,
        "title": title,
        "card": card,
        "mah": mah,
        "overview": overview,
        "indications": indications,
        "overview_pdf": (provider["baseUrl"] + en_overview) if en_overview else None,
        "pdf_urls": [provider["baseUrl"] + p for p in pdfs[:20]],
        "pdf_count": len(pdfs),
        "_meta": r,
    }


def universe_raw():
    """→ {count, slugs[], first, last, swept, verified, sync_hint} — the human-EPAR universe
    index, offline (no request rides this call): the 2,365 slugs snapshotted from the
    sitemap paged index (booklet 754: the EPAR block concentrates on pages 155-156 — the
    BLOCK-CONCENTRATION law; re-verified drift-free 2026-12-07). Alphabetical; slugs feed
    epar_raw directly. Re-sync = re-walk sitemap.xml?page=155/156 (two requests) or the
    next harvest sweep — new medicines land monthly, removals are rare."""
    from ._ema_epar_slugs import EPAR_SLUGS

    return {"count": len(EPAR_SLUGS), "slugs": list(EPAR_SLUGS),
            "first": EPAR_SLUGS[0], "last": EPAR_SLUGS[-1],
            "swept": "2026-12-04", "verified_drift_free": "2026-12-07",
            "sync_hint": "sitemap.xml?page=155 and ?page=156 (the EPAR block)"}

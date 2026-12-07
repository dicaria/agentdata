"""merck — Merck Manual Professional laboratory reference ranges (merckmanuals.com; keyless).

healthcare lab-reference lane (0.3.91; admitted from wrap-readiness booklet 752 — whose
consumer-page reading is CORRECTED here by the 2026-12-04 live probe,
tmp/probe-wrap-e29/): the booklet's plan (78 consumer lab-test pages → per-test reference
tables) does NOT hold — the 78 consumer /home/multimedia/lab-tests/ pages are JS SHELLS
(642 chars of visible text, the medical content never rides the HTML), same family as the
CDC Weekly shell. THE STATIC TREASURE is elsewhere: the Professional edition appendix
"Normal Laboratory Values / Laboratory Reference Ranges" is fully server-rendered (~456 KB)
and carries two real tables plus the review card.

Measured contract (live 2026-12-04): /professional/resources/normal-laboratory-values/
laboratory-reference-ranges (the /professional/appendixes/normal-laboratory-values path serves
identical bytes) answers 200 server-rendered: (a) the COMMONLY-USED-PANELS matrix — 23 rows,
Test × CMP/RFP/BMP/ELEC/HFPA/LPP/AHP, Yes/No membership (which panel orders which analyte);
(b) the THERAPEUTIC DRUG MONITORING table — 8 rows, drug × Low/High reference range ×
Critical-high value (carries ≥/≤ entities); rows travel as <tr data-testid="TopicTableBodyView">
with <td data-testid="TopicTableCellView"> cells; the review card rides ld+json (headline,
datePublished, dateModified, author) and the visible "Full Review: <Month YYYY>" line; the
version stamp v1645725 rides the dehydrated state. HONEST-SCOPE (the JS-shell law): the big
analyte-level "Blood, Urine, and CSF Tests: Reference Ranges" tab is client-side lazy (anchor
tabs, the table never rides the static HTML nor the dehydrated ViewModel — 231 cells in the
ViewModel are exactly the two static tables); it is NOT wrapped, and the consumer per-test
pages are NOT wrapped (shells). What this face returns is the complete static surface.
No published quota → 1/2 polite, TTL 24h (the appendix revises with the May review cycle).
"""
provider = {
    "id": "merck",
    "baseUrl": "https://www.merckmanuals.com",
    "rate": {"rps": 1, "burst": 2},
    "ops": {
        "ranges": {"path": "/professional/resources/normal-laboratory-values/laboratory-reference-ranges",
                   "timeout": 60.0, "accept": "text"},
    },
    "ttl": {"ranges": 24 * 3600},
}

import html as _html
import json as _json
import re as _re


def _cell_text(td):
    # cell text rides BOTH span kinds: topicText (plain values) and topicDrugText/resolvedDrug
    # (the TDM drug names — a topicText-only harvest silently blanks the whole drug column);
    # React/DOM comments (<!--$!-->) are dropped before the tag strip
    s = _re.sub(r"<!--.*?-->", "", td, flags=_re.S)
    return _re.sub(r"\s+", " ", _html.unescape(_re.sub(r"<[^>]+>", "", s))).strip()


def ranges_raw(*, cache=None, no_cache=False):
    """→ {title, full_review, published, modified, panels[], tdm[], scope_note, _meta}.
    panels = 23 {test, cmp, rfp, bmp, elec, hfpa, lpp, ahp} (Yes/No panel membership —
    header spellings carried verbatim);
    tdm = 8 rows keyed by the upstream headers (therapeutic drug / low reference ranges /
    high reference ranges / critical high values — ≥/≤ carried verbatim);
    scope_note states the honest scope — the analyte-level reference-range tab and the
    consumer per-test pages are JS-rendered and out of scope."""
    from ..errors import SdkError
    from ..transport import call_provider

    r = call_provider(provider, "ranges", {}, cache=cache, no_cache=no_cache)
    page = r["data"]

    ld = _re.findall(r'<script type="application/ld\+json">(.*?)</script>', page, _re.S)
    card = {}
    for blob in ld:
        try:
            j = _json.loads(blob)
        except ValueError:
            continue
        if isinstance(j, dict) and j.get("headline"):
            card = j
            break
    # 'Full Review:' sits inside a TopicHead revision span — the date rides a nested
    # <span class="downloadContent…"> tag between the label and the value (skip tags)
    fr = _re.search(r"Full Review:\s*(?:<[^>]+>\s*)*([A-Z][a-z]+ \d{4})", page)

    # the two static tables ride as separate <table> blocks in stable order: panels matrix,
    # then therapeutic drug monitoring — each parsed with its OWN header run (no positional
    # heuristics across tables)
    tables = _re.findall(r"<table[^>]*>(.*?)</table>", page, _re.S)
    if len(tables) != 2:
        raise SdkError("upstream_unavailable", provider="merck",
                       detail=f"expected the panels + TDM table pair, found {len(tables)} — shape drift")

    def parse_table(tb):
        hdrs = [_re.sub(r"\s+", " ", _html.unescape(_re.sub(r"<[^>]+>", "", h))).strip().lower()
                for h in _re.findall(r"<th[^>]*>(.*?)</th>", tb, _re.S)]
        rows = []
        for tr in _re.findall(r'<tr[^>]*data-testid="TopicTableBodyView"[^>]*>(.*?)</tr>', tb, _re.S):
            cells = [_cell_text(td) for td in
                     _re.findall(r'<td[^>]*data-testid="TopicTableCellView"[^>]*>.*?</td>', tr, _re.S)]
            if cells:
                rows.append(cells)
        return hdrs, rows

    p_hdrs, p_rows = parse_table(tables[0])
    t_hdrs, t_rows = parse_table(tables[1])
    if not any(h in p_hdrs for h in ("cmp", "bmp")) or not t_hdrs:
        raise SdkError("upstream_unavailable", provider="merck",
                       detail=f"table headers drifted (panels={p_hdrs[:4]!r}, tdm={t_hdrs[:4]!r})")
    panels = [dict(zip(p_hdrs, row)) for row in p_rows if len(row) >= len(p_hdrs)]
    tdm = [dict(zip(t_hdrs, row)) for row in t_rows if len(row) >= len(t_hdrs)]

    return {
        "found": True,
        "title": card.get("headline") or "Laboratory Reference Ranges",
        "url": provider["baseUrl"] + "/professional/resources/normal-laboratory-values/laboratory-reference-ranges",
        "full_review": fr.group(1) if fr else None,
        "published": card.get("datePublished"),
        "modified": card.get("dateModified"),
        "authors": [a.get("name") for a in (card.get("author") or []) if isinstance(a, dict)],
        "panels": panels,
        "panels_count": len(panels),
        "tdm": tdm,
        "tdm_count": len(tdm),
        "scope_note": "static surface only: the analyte-level Blood/Urine/CSF reference-range tab is "
                      "client-side lazy and the consumer per-test pages are JS shells — neither is wrapped",
        "_meta": r,
    }

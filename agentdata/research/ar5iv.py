"""ar5iv — ar5iv.labs.arxiv.org LaTeXML HTML (arXiv full-text section map; keyless).

THE COMPLIANT arXiv READING GATE (0.3.88 E28): arXiv itself is out (export.arxiv.org robots
blanket Disallow:/ — the compliance band, re-confirmed twice on 2026-12-04), but ar5iv — the
arXiv Foundation's own LaTeXML conversion service — is robots-clean (only /log/ banned) and
serves the same papers as structured HTML. This face returns the SECTION MAP (title +
abstract + h2 headings), not the raw HTML — the progressive-reading entry the raw page is
too big to answer directly (probed 2409.05591v2: 283 KB, 10 sections).

TWO ID SHAPES both work upstream (probed 2026-12-04): the new-style YYMM.NNNNN with an
optional version suffix (2409.05591, 2409.05591v2) and the old-style category/NNNNNNN
(cs/0112017 — 39 KB, 3 sections, no ltx_section classes on the old LaTeXML build). Unknown
ids 404 → upstream_not_found (a clean round trip).
"""
import re
from html.parser import HTMLParser

provider = {
    "id": "ar5iv",
    "baseUrl": "https://ar5iv.labs.arxiv.org",
    "rate": {"rps": 1, "burst": 2},
    "ops": {
        # path_safe="/": old-style ids carry a category slash (cs/0112017 — the TNA
        # document_uri precedent for slash-bearing path params)
        "html": {"path": "/html/{arxiv_id}", "accept": "text", "ttl": 7 * 24 * 3600,
                 "idempotent": True, "notFound": [404], "path_safe": "/", "timeout": 60.0},
    },
}

# old-style archives are lowercase (cs, cond-mat) but subcategories carry uppercase and
# dots (math.GT/0309136, nlin.CD/0211042) — the category wall must not refuse them
_ID_RE = re.compile(r"(\d{4}\.\d{4,5})(v\d+)?$"
                    r"|([a-z][a-z-]*(?:\.[A-Za-z][A-Za-z-]*)*/\d{6,7})(v\d+)?$")


def norm_arxiv_id(arxiv_id):
    """strip the arXiv: prefix / abs-URL wrappers, then the two-shape id wall (new-style
    YYMM.NNNNN[vN] | old-style category/NNNNNNN[vN]); anything else is refused LOCALLY —
    a garbage id must not spend the 1 rps bucket on a foregone 404."""
    from ..errors import SdkError
    v = str(arxiv_id or "").strip()
    v = re.sub(r"^(arXiv:)", "", v, flags=re.IGNORECASE)
    v = re.sub(r"^(https?://)?(arxiv\.org|www\.arxiv\.org)/abs/", "", v, flags=re.IGNORECASE)
    v = v.strip("/")
    if not _ID_RE.fullmatch(v):
        raise SdkError("usage_error", provider="ar5iv",
                       detail=f"arxiv_id must be new-style YYMM.NNNNN[vN] (2409.05591v2) or "
                              f"old-style category/NNNNNNN[vN] (cs/0112017), got '{arxiv_id}'")
    return v


class _Ar5ivMapParser(HTMLParser):
    """collects the document title (first h1), the section headings (h2 texts) and the
    ltx_abstract block text — the section map without the 283 KB body. convert_charrefs
    (default True) folds the HTML entities; script/style content is skipped; the literal
    'Abstract' heading inside the abstract block is stripped."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title = None
        self.abstract_parts = []
        self.sections = []
        self._in_h = None          # "h1" | "h2" while inside a heading
        self._h_buf = []
        self._abstract_depth = 0   # >0 while inside the ltx_abstract div
        self._skip = 0             # script/style depth

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self._skip += 1
            return
        if self._skip:
            return
        if tag == "div":
            cls = (dict(attrs).get("class") or "").split()
            if "ltx_abstract" in cls:
                self._abstract_depth += 1
            elif self._abstract_depth:
                self._abstract_depth += 1
            return
        if tag in ("h1", "h2") and self._in_h is None and not self._abstract_depth:
            self._in_h = tag
            self._h_buf = []

    def handle_endtag(self, tag):
        if tag in ("script", "style") and self._skip:
            self._skip -= 1
            return
        if self._skip:
            return
        if tag == "div" and self._abstract_depth:
            self._abstract_depth -= 1
            return
        if tag == self._in_h:
            text = " ".join("".join(self._h_buf).split())
            if text:
                if self._in_h == "h1" and self.title is None:
                    self.title = text
                elif self._in_h == "h2":
                    self.sections.append(text)
            self._in_h = None
            self._h_buf = []

    def handle_data(self, data):
        if self._skip:
            return
        if self._in_h:
            self._h_buf.append(data)
        elif self._abstract_depth:
            self.abstract_parts.append(data)


def _parse_map(html_text):
    p = _Ar5ivMapParser()
    p.feed(html_text)
    abstract = " ".join(" ".join(p.abstract_parts).split())
    # drop the block's own heading word ("Abstract." — live shape: an h6 inside the
    # ltx_abstract div) — it is layout, not content; the period/space after it goes too
    abstract = re.sub(r"(?i)^abstract\b[.:—\-\s]*", "", abstract).strip()
    return p.title, (abstract or None), p.sections


def fulltext_html_raw(arxiv_id, *, cache=None, no_cache=False) -> dict:
    """→ {arxiv_id, found, title, abstract, sections[], n_sections, html_bytes, html_url,
    params, _meta}; GET /html/{arxiv_id} → LaTeXML HTML, parsed HERE (stdlib html.parser)
    into a section map. THE SECTION MAP, not the body: the full HTML (283 KB live) is too
    big for an envelope; the html_url hands the raw page to whoever needs it whole."""
    from ..transport import call_provider

    aid = norm_arxiv_id(arxiv_id)
    params = {"arxiv_id": aid}
    r = call_provider(provider, "html", params, cache=cache, no_cache=no_cache)
    html_text = r["data"] or ""
    title, abstract, sections = _parse_map(html_text)
    return {
        "arxiv_id": aid, "found": True,
        "title": title, "abstract": abstract,
        "sections": sections, "n_sections": len(sections),
        "html_bytes": len(html_text.encode("utf-8")),
        "html_url": f"https://ar5iv.labs.arxiv.org/html/{aid}",
        "params": params, "_meta": r,
    }

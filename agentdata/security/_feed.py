"""security feed helpers — Atom parsing, HTML -> text and the local filter trio shared by the
national-CERT feed faces (at_certat / se_certse; batch E40, 0.3.106). No provider declaration:
a private helper, not a source (the layout gate polices modules that declare one).

Parsing notes measured 2026-12-11 (tmp/probe-security-03106/):
  * CERT.at's Atom entries carry NO <id> element and no <category>; they add Dublin Core children
    (dc:creator, dc:date) — elements are matched by LOCAL name, and the entry's alternate link
    is the stable key (the provider module decides what `id` is).
  * CERT-SE's Atom entries carry <id>, <summary type="html"> and <content type="html">.
  * An html-typed element holds escaped markup (the parser decodes it); an xhtml-typed one holds
    real child elements (re-serialised, namespace decorations dropped).
  * CVE ids are a DERIVED field: a case-insensitive CVE-YYYY-NNNN+ scan over title + summary +
    content — neither feed tags them.
  * Timestamps stay verbatim (CERT.at "…Z", CERT-SE "…+01:00"); the since filter compares the
    feed's own publish timestamps by their leading date.
"""
import re
import xml.etree.ElementTree as ET
from html.parser import HTMLParser

_CVE_RE = re.compile(r"CVE-\d{4}-\d{4,}", re.I)
_BLOCK = {"p", "br", "div", "li", "ul", "ol", "h1", "h2", "h3", "h4", "h5", "h6", "tr", "table",
          "section", "article", "blockquote", "pre"}


class _Text(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.skip = [], 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.skip += 1
        elif tag in _BLOCK:
            self.out.append("\n")

    def handle_startendtag(self, tag, attrs):
        if tag in _BLOCK:
            self.out.append("\n")

    def handle_endtag(self, tag):
        if tag in ("script", "style") and self.skip:
            self.skip -= 1
        elif tag in _BLOCK:
            self.out.append("\n")

    def handle_data(self, data):
        if not self.skip:
            self.out.append(data)


def html_to_text(html):
    """Visible text of an HTML fragment: tags dropped, entities decoded, one line per block
    element (a derived reading aid — the verbatim markup rides `*_html`)."""
    p = _Text()
    try:
        p.feed(html or "")
        p.close()
    except (ValueError, AssertionError, RecursionError):  # malformed fragment — keep what was collected
        pass
    lines = [re.sub(r"[^\S\n]+", " ", ln).strip() for ln in "".join(p.out).split("\n")]
    return "\n".join(ln for ln in lines if ln)


def _local(tag):
    return tag.rsplit("}", 1)[-1] if isinstance(tag, str) else ""


def _children(elem, name):
    return [c for c in elem if _local(c.tag) == name]


def _first(elem, name):
    return next(iter(_children(elem, name)), None)


def _text(elem, name):
    c = _first(elem, name)
    return (c.text or "").strip() if c is not None else None


def _link(elem, rel="alternate"):
    """The link of the given rel; an entry link without rel IS the alternate link (RFC 4287)."""
    for c in elem:
        if _local(c.tag) == "link" and (c.get("rel") or "alternate") == rel and c.get("href"):
            return c.get("href")
    return None


def _xhtml_children(elem):
    """The re-serialised children of an xhtml-typed element: the namespace decorations dropped
    (ElementTree invents prefixes such as html: or ns0: for the XHTML default namespace)."""
    parts = []
    for c in elem:
        s = ET.tostring(c, encoding="unicode")
        s = re.sub(r"\s+xmlns(?::\w+)?=\"[^\"]*\"", "", s)
        s = re.sub(r"<(/?)[A-Za-z_][\w.-]*:", r"<\1", s)
        parts.append(s)
    return "".join(parts)


def _html_of(elem):
    """The markup an html/xhtml content element carries (None when the element is absent)."""
    if elem is None:
        return None
    if len(elem):  # xhtml-typed: real child elements
        kids = list(elem)
        # RFC 4287 wraps xhtml content in ONE div — the wrapper itself is not content
        if len(kids) == 1 and _local(kids[0].tag) == "div" and len(kids[0]):
            elem = kids[0]
        return _xhtml_children(elem).strip() or None
    return (elem.text or "").strip() or None


def parse_atom(xml_text):
    """Atom document -> {feed_id, feed_title, feed_subtitle, feed_updated, feed_lang, feed_url,
    rights, entries[]}. Entries: {id, title, url, published, updated, author, summary_html,
    summary_text, content_html, content_text, categories, cve_ids}. `id` is the Atom <id> or None
    (the provider module supplies the fallback key); url is the alternate link. Raises ValueError
    when the body is not an Atom feed (an HTML shell, a soft error page)."""
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError as e:
        raise ValueError(f"atom feed XML parse failed: {e}")
    if _local(root.tag) != "feed":
        raise ValueError(f"unexpected root element {_local(root.tag)!r} (expected an Atom feed)")
    entries = []
    for e in _children(root, "entry"):
        summary = _first(e, "summary")
        content = _first(e, "content")
        summary_html, content_html = _html_of(summary), _html_of(content)
        title = _text(e, "title")
        author = _first(e, "author")
        author_name = None
        if author is not None:
            author_name = ((_text(author, "name") or "") or (author.text or "")).strip() or None
        haystack = " ".join(x for x in (title, summary_html, content_html) if x)
        entries.append({
            "id": _text(e, "id"),
            "title": title,
            "url": _link(e),
            "published": _text(e, "published"),
            "updated": _text(e, "updated"),
            "author": author_name,
            "summary_html": summary_html,
            "summary_text": html_to_text(summary_html) if summary_html else None,
            "content_html": content_html,
            "content_text": html_to_text(content_html) if content_html else None,
            "categories": sorted({c.get("term") for c in _children(e, "category") if c.get("term")}),
            "cve_ids": sorted({m.upper() for m in _CVE_RE.findall(haystack or "")}),
        })
    return {"feed_id": _text(root, "id"), "feed_title": _text(root, "title"),
            "feed_subtitle": _text(root, "subtitle"), "feed_updated": _text(root, "updated"),
            "feed_lang": root.get("{http://www.w3.org/XML/1998/namespace}lang"),
            "feed_url": _link(root, "self"), "rights": _text(root, "rights"),
            "entries": entries}


def parse_rss(xml_text):
    """RSS 2.0 channel -> the same envelope shape as parse_atom, so the feed faces reuse
    select / span / project / cve_counts unchanged. Entries: {id (guid or link), title,
    url (link), published (pubDate verbatim), updated (None — RSS has no per-item update stamp
    in this family), author (dc:creator when present), summary_html (the escaped markup the
    description carries, decoded once by the XML parser), summary_text, content_html (None),
    content_text (None), categories, cve_ids}. Raises ValueError when the body is not an RSS
    channel (an HTML shell, a soft error page)."""
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError as e:
        raise ValueError(f"rss feed XML parse failed: {e}")
    if _local(root.tag) != "rss":
        raise ValueError(f"unexpected root element {_local(root.tag)!r} (expected an RSS channel)")
    ch = _first(root, "channel")
    if ch is None:
        raise ValueError("rss document carries no channel element")
    entries = []
    for e in _children(ch, "item"):
        desc = _first(e, "description")
        desc_html = _html_of(desc)
        title = _text(e, "title")
        link = _text(e, "link") or _link(e)
        guid = _text(e, "guid")
        author = None
        creator = _first(e, "creator")
        if creator is not None:
            author = (creator.text or "").strip() or None
        haystack = " ".join(x for x in (title, desc_html) if x)
        entries.append({
            "id": guid or link,
            "title": title,
            "url": link,
            "published": _text(e, "pubDate") or _text(e, "date"),
            "updated": None,
            "author": author,
            "summary_html": desc_html,
            "summary_text": html_to_text(desc_html) if desc_html else None,
            "content_html": None,
            "content_text": None,
            "categories": sorted({c.text.strip() for c in _children(e, "category") if c.text}),
            "cve_ids": sorted({m.upper() for m in _CVE_RE.findall(haystack or "")}),
        })
    return {"feed_id": _text(ch, "link"), "feed_title": _text(ch, "title"),
            "feed_subtitle": _text(ch, "description"), "feed_updated": _text(ch, "pubDate")
            or _text(ch, "lastBuildDate"),
            "feed_lang": ch.get("{http://www.w3.org/XML/1998/namespace}lang"),
            "feed_url": _link(ch, "self"), "rights": _text(ch, "copyright") or _text(ch, "rights"),
            "entries": entries}


def check_date(value, name, provider_id):
    """A since/until bound must start as a date (YYYY-MM-DD) or a full timestamp."""
    v = str(value or "").strip()
    if v and not re.match(r"^\d{4}-\d{2}-\d{2}", v):
        from ..errors import SdkError
        raise SdkError("usage_error", provider=provider_id,
                       detail=f"{name} takes a date (YYYY-MM-DD, or a full timestamp), got {value!r}")
    return v or None


def check_cve(value, provider_id):
    """A CVE id in the canonical form (case-insensitive in, uppercased out)."""
    v = str(value or "").strip().upper()
    if v and not re.match(r"^CVE-\d{4}-\d{4,}$", v):
        from ..errors import SdkError
        raise SdkError("usage_error", provider=provider_id,
                       detail=f"cve takes a CVE id (form CVE-2026-145717), got {value!r}")
    return v or None


def select(entries, q=None, cve=None, since=None):
    """The local filter trio over parsed entries (the feeds take NO query parameters — every
    filter is a local post-filter over the window). q = case-insensitive substring over the
    title + summary + content text; cve = exact match against the derived cve_ids; since =
    published on or after the date (leading-date compare on the feed's own timestamps)."""
    qv = str(q or "").strip().lower()
    out = []
    for e in entries:
        if qv:
            hay = " ".join(str(e.get(k) or "") for k in ("title", "summary_text", "content_text",
                                                          "summary_html", "content_html")).lower()
            if qv not in hay:
                continue
        if cve and cve not in (e.get("cve_ids") or []):
            continue
        if since and str(e.get("published") or "")[:len(since)] < since:
            continue
        out.append(e)
    return out


def span(entries):
    """{newest, oldest} by the feed's own order (both feeds publish newest first)."""
    if not entries:
        return {"newest": None, "oldest": None}
    a, b = entries[0], entries[-1]
    return {"newest": {"title": a.get("title"), "published": a.get("published"), "url": a.get("url")},
            "oldest": {"title": b.get("title"), "published": b.get("published"), "url": b.get("url")}}


def excerpt(text, chars=320):
    """The lead of a body: whitespace-collapsed, cut at a word boundary, an ellipsis marks the cut."""
    flat = " ".join(str(text or "").split())
    if len(flat) <= chars:
        return flat or None
    cut = flat[:chars]
    sp = cut.rfind(" ")
    if sp > chars // 2:
        cut = cut[:sp]
    return cut.rstrip(" ,;:") + "…"


def project(entry, *, key, text, html, full, chars=320):
    """One entry -> the row the feed faces return. THE LEAN-DEFAULT LAW: a row carries the
    identity fields + the derived cve_ids + the lead (excerpt) of the body; full=True adds the
    whole derived text and the verbatim markup. (The windows are 20-50 advisories of 3-9 KB
    each — a default call that shipped every body would answer 160-290 KB of text, more than a
    reader can use as a list; the body is one flag away and the filters narrow it.)"""
    row = {"id": key, "title": entry.get("title"), "url": entry.get("url"),
           "published": entry.get("published"), "updated": entry.get("updated"),
           "author": entry.get("author"), "cve_ids": entry.get("cve_ids") or [],
           "excerpt": excerpt(text, chars)}
    if full:
        row["text"] = text
        row["html"] = html
    return row


def cve_counts(entries):
    """How many entries of the window mention each CVE (derived; most-mentioned first)."""
    counts = {}
    for e in entries:
        for c in e.get("cve_ids") or []:
            counts[c] = counts.get(c, 0) + 1
    return dict(sorted(counts.items(), key=lambda kv: (-kv[1], kv[0])))

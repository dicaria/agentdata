"""gb_legislation — legislation.gov.uk data format (The National Archives; keyless).

legal legislation face (0.3.110 = batch E44; admitted from research booklet 774
legal-sweep, re-probed live 2026-12-15, tmp/probe-legal-03110/ probe1/2/4/5/6/7/8).

THE DATA-FORMAT DOOR: one law = one data.xml at the ELI path —
GET https://www.legislation.gov.uk/{uri}/data.xml (788,466 B for ukpga/2010/25, a whole Act;
175,504 B for uksi/2020/1, a statutory instrument; the largest revised Acts run to 15 MB
uncompressed — ukpga/2006/46 answered 15,193,689 B in 36.8 s). The uri is the ELI path
WITHOUT the /data.xml suffix (ukpga/2010/25 = type/year/number). A sub-URI answers the same
shape holding only that fragment's provisions: ukpga/2010/25/section/2 (1 provision),
/part/1 (19), /schedule/2 (43), /body (64) — the card's number_of_provisions stays the whole
document's count (the root attribute), total counts the rows in this answer.

THE P1-IS-THE-PROVISION LAW: a provision is a <P1> element. Count(<P1>) equals the root's
NumberOfProvisions on every one of the 33 documents measured — 28 with provisions, 5 without
(221 / 28 / 143 / 16 / 3 ... 2,123 for ukpga/2006/46; 17 instrument types: ukpga, uksi, ssi,
wsi, nisi, nisr, anaw, mwa, asc, eur, eudr, eudn, apni, nia, ukcm, ukmd, aosp) — while elements
NAMED Section / Article / Regulation never carry provisions in this view (the 55 <Section>
elements of ukpga/1974/37 sit in the effects tables). Elements
named Part / Chapter / Schedule are containers, not provisions — the first cut of this face
enumerated them and answered 35 skeleton rows for a 221-provision Act and ZERO rows for a
statutory instrument.

THE ID-VOCABULARY LAW: a provision's kind is the last vocabulary token of its id — section-1
(an Act), article-1 (the statutory-instrument form: the upstream says article whatever the
instrument calls its provisions), regulation-3 (the 1998 and 2023 forms),
schedule-2-paragraph-28 (a schedule paragraph -> Paragraph). An id outside the vocabulary
(p00322, SchemaVersion 2.0) or no id at all is text an amendment provision inserts into
another Act: every such <P1> measured sits under a BlockAmendment -> kind InsertedText (it
carries no DocumentURI).

THE HEADING-IS-THE-GROUP LAW: no <P1> carries its own Title. The heading is the Title of the
innermost <P1group> when that group holds exactly one P1 (the 1:1 case on every revised
document measured); a group holding several P1s shares its Title as context (kind Group).
Provisions straight under a ScheduleBody or a cross-heading (Pblock) have no heading.

THE TWO-NOT-FOUND LAW: a well-formed id that names no document answers 404 Page Not Found; an
id outside the upstream's valid ranges (ukpga/1235/1, ukpga/1535/3) answers 400 Invalid
Request (an HTML page). Both mean no document has this id -> both raise upstream_not_found
(the HTTP status rides the error).

THE SHELL LAW: NumberOfProvisions="0" with <Metadata> only is a document published as PDF
only (ssi/2023/1, wsi/2023/1): the card is complete, text_available is false, rows are empty
and card.alternatives names the PDFs — each flagged robots_disallowed when the robots rules
forbid it — and this face never fetches any of them.

THE FRAGMENT LAW: /contents (a ready table of contents) and /introduction carry no numbered
provisions — total is 0 while card.number_of_provisions still counts the whole document, and
the note says so. A whole document whose NumberOfProvisions is 0 although it does hold text
(aosp/1693/23, an unnumbered early statute) answers the unnumbered note. EU-derived
instruments (eur, eudr, eudn) carry their provisions under <EURetained>/<EUBody>.

THE ROBOTS-EXCEPT-XML LAW: www.legislation.gov.uk/robots.txt disallows exactly */data.pdf,
*/data.docx and /defralex — the data.xml format is NOT among them (the official data format
is the sanctioned machine lane; read before any call).
THE ACCEPT LAW (extension 8b; found by the live check, invisible to curl probes): the
transport's default Accept: application/json draws 406 Not Acceptable from this host's
content negotiation on some documents — uksi/2020/1/data.xml answers 406 with it and 200
without, while ukpga/2010/25/data.xml answers 200 either way — so the op declares
Accept: */* (the Europe PMC precedent of E42).
THE CRAWL-DELAY LAW: the same file's `*` group carries Crawl-delay: 5 -> the provider is
pinned 0.2 rps / burst 1 (the open_payments precedent: robots-pegged, the SDK's slowest tier).
The first read of this robots file in the batch looked at the Disallow lines only and pinned
0.5 rps; the number audit re-read the whole file.

THE LEAN-DEFAULT LAW: rows are identity + a 200-char excerpt; `--full` adds each provision's
text. Text is the verbatim character content of the provision's blocks, one line per numbered
level (<P2>..<P5>) or paragraph. The XML carries bare numbers, so nested numbers are rendered
in parentheses — "(1) Subject to ..." — a rendering choice of this SDK, not upstream
punctuation; the provision's own number sits in the row, not in the text.

Licence: the site's own statement, verbatim — "All content is available under the Open
Government Licence v3.0 except where otherwise stated" (www.legislation.gov.uk/help/copyright,
fetched 2026-12-15) — free reuse with the source stated, so the row carries
free-with-attribution (OGL v3.0 named in the note).
TTL: 30 days (law texts are near-static; The National Archives versions them).
"""
import re
import xml.etree.ElementTree as ET

from ..errors import SdkError

_BASE = "https://www.legislation.gov.uk"
_Uri_RE = re.compile(r"^[a-z]{3,6}/\d{4}/\d+(?:/[a-z0-9\-]+)*$")

provider = {
    "id": "gb_legislation",
    "baseUrl": _BASE,
    "rate": {"rps": 0.2, "burst": 1},  # robots Crawl-delay: 5 (User-agent: *)
    "ops": {
        # THE ACCEPT LAW: the transport's default Accept: application/json draws 406 Not
        # Acceptable from this host's content negotiation on some documents (uksi/2020/1 answers
        # 406 with it and 200 without; ukpga/2010/25 tolerates it — the upstream is not
        # consistent), so the op declares its own (the Europe PMC precedent, extension 8b)
        "data": {"path": "/{uri}/data.xml", "accept": "text", "notFound": [404],
                 "headers": {"Accept": "*/*"}, "path_safe": "/", "timeout": 120.0},
    },
    "ttl": {"data": 30 * 86400},
}

_LIMIT_CAP = 2000
_EXCERPT = 200
# THE ID-VOCABULARY LAW: the id tokens that name a provision kind -> the row's kind
_KIND_BY_TOKEN = {"section": "Section", "article": "Article", "regulation": "Regulation",
                  "rule": "Rule", "paragraph": "Paragraph", "subparagraph": "Subparagraph"}
# the containers a provision sits in -> context entries (outermost first)
_CONTEXT_KINDS = {"Part": "Part", "Chapter": "Chapter", "SubPart": "SubPart", "Schedule": "Schedule",
                  "Pblock": "CrossHeading", "P1group": "Group"}
_INSERTION_PARENTS = ("BlockAmendment", "Addition", "Substitution")
_SCHEDULE_PARENTS = ("ScheduleBody", "Schedule")
# text rendering: elements carrying no text of the provision's own, and the block boundaries
_SKIP = {"CommentaryRef", "FootnoteRef", "MarginNoteRef", "Commentary", "Footnote", "MarginNote"}
_BLOCKS = {"P2", "P3", "P4", "P5", "Para", "ListItem", "Item", "Title", "BlockText",
           "BlockAmendment", "Tabular", "table", "tbody", "tr", "td", "th"}
# robots (2026-12-15): Disallow: */data.pdf, */data.docx, /defralex — an alternative the
# upstream lists under one of these is flagged, never fetched
_DISALLOW_SUFFIX = ("/data.pdf", "/data.docx")
_DISALLOW_PREFIX = ("/defralex",)
_SHELL_NOTE = ("this document is published as PDF only: data.xml carries its metadata and no "
               "provision text (NumberOfProvisions=0) — card.alternatives names the PDFs, which "
               "this face does not fetch")
_UNNUMBERED_NOTE = ("NumberOfProvisions=0: the upstream holds this document's text without "
                    "numbered provisions (an unnumbered early statute) or not as XML at all — "
                    "rows are empty")
_FRAGMENT_NOTE = ("this fragment carries no numbered provisions (a contents or introduction "
                  "view); card.number_of_provisions counts the whole document")


def _local(tag):
    return tag.rsplit("}", 1)[-1] if isinstance(tag, str) else ""


def _norm(s):
    return " ".join(s.split()) if s else ""


def _attrs(el):
    return {k.split("}")[-1]: v for k, v in el.attrib.items()}


def _int_or_none(v):
    return int(v) if str(v or "").isdigit() else None


def _robots_disallowed(uri):
    """True when the robots rules read 2026-12-15 disallow this URL (a flag on the
    alternatives the upstream lists — this face never fetches any of them)."""
    path = "/" + str(uri or "").split("://", 1)[-1].split("/", 1)[-1].lower()
    return path.endswith(_DISALLOW_SUFFIX) or path.startswith(_DISALLOW_PREFIX)


def _child_text(el, name):
    """The normalized text of el's first direct child called name (None when absent/blank).
    The whole subtree counts: <Number><Strong>Part 1</Strong></Number> and
    <Pnumber><CommentaryRef/>1</Pnumber> keep their text in a child or a tail."""
    return next((_norm("".join(c.itertext())) for c in el
                 if _local(c.tag) == name and _norm("".join(c.itertext()))), None)


def _render(p1):
    """The verbatim text of one provision: one line per numbered level or paragraph
    (nested numbers in parentheses; the provision's own number is the row's, not the text's)."""
    lines, buf = [], []

    def flush():
        if buf:
            line = " ".join("".join(buf).split())
            buf.clear()
            if line:
                lines.append(line)

    def walk(e, top):
        k = _local(e.tag)
        if k in _SKIP:
            return e.tail or ""
        if k in ("Pnumber", "Number"):
            num = _norm("".join(e.itertext()))
            if num:
                flush()
                buf.append("(" + num + ") ")
            return e.tail or ""
        if k in _BLOCKS:
            flush()
        elif k == "Text" and buf and not buf[-1].endswith((" ", "\n", "\t", "\r")):
            buf.append(" ")  # a sibling text block continues the line at a word boundary
        if e.text:
            buf.append(e.text)
        for c in e:
            if top and _local(c.tag) in ("Pnumber", "Number"):
                # the provision's own number is the row's (number), not part of its text
                if c.tail:
                    buf.append(c.tail)
                continue
            tail = walk(c, False)
            if tail:
                buf.append(tail)
        return e.tail or ""

    walk(p1, True)
    flush()
    return "\n".join(lines)


def _kind(el, names):
    """THE ID-VOCABULARY LAW + the fallbacks for inserted text / schedule paragraphs."""
    toks = [t for t in (el.get("id") or "").split("-") if t in _KIND_BY_TOKEN]
    if toks:
        return _KIND_BY_TOKEN[toks[-1]]
    if any(n in _INSERTION_PARENTS for n in names):
        return "InsertedText"
    if any(n in _SCHEDULE_PARENTS for n in names):
        return "Paragraph"
    return "Provision"


def _provisions(root):
    """-> [(element, identity row)] in document order (THE P1-IS-THE-PROVISION LAW)."""
    par = {c: p for p in root.iter() for c in p}
    group_size = {id(g): sum(1 for c in g if _local(c.tag) == "P1")
                  for g in root.iter() if _local(g.tag) == "P1group"}
    out = []
    for el in root.iter():
        if _local(el.tag) != "P1":
            continue
        at = _attrs(el)
        anc = []
        a = par.get(el)
        while a is not None:
            anc.append(a)
            a = par.get(a)
        names = [_local(x.tag) for x in anc]
        context, heading, seen_group = [], None, False
        for x, k in zip(anc, names):
            ck = _CONTEXT_KINDS.get(k)
            if ck is None:
                continue
            num, title = _child_text(x, "Number"), _child_text(x, "Title")
            if k == "P1group" and not seen_group:
                seen_group = True
                if group_size.get(id(x)) == 1:
                    heading = title  # THE HEADING-IS-THE-GROUP LAW
                    continue        # ... and the provision's own heading is not repeated as context
            if num or title or x.get("id"):
                context.append({"kind": ck, "id": x.get("id"), "number": num, "title": title})
        context.reverse()
        out.append((el, {"kind": _kind(el, names), "id": at.get("id") or None,
                         "uri": at.get("DocumentURI") or None,
                         "number": _child_text(el, "Pnumber"), "heading": heading,
                         "context": context}))
    return out


def _card(root):
    ra = _attrs(root)
    md = next((c for c in root if _local(c.tag) == "Metadata"), None)
    card = {"title": None, "long_title": None,
            "number_of_provisions": _int_or_none(ra.get("NumberOfProvisions")),
            "extent": ra.get("RestrictExtent") or None,
            "document_uri": ra.get("DocumentURI") or None, "id_uri": ra.get("IdURI") or None,
            "lang": ra.get("lang") or None, "schema_version": ra.get("SchemaVersion") or None,
            "doc_type": None, "publisher": None, "modified": None, "valid": None, "subject": None,
            "document_type": None, "status": None,
            # any content element beyond <Metadata> — Primary (Acts), Secondary (instruments),
            # EURetained (EU-derived instruments: <EUBody> holds the provisions)
            "text_available": any(_local(c.tag) != "Metadata" for c in root),
            "alternatives": []}
    if md is None:
        return card
    by_uri = {}                         # <ukm:Alternative> and the atom:link agree on the URI

    def _alternative(uri, title, language, date, size):
        if not uri:
            return
        if uri in by_uri:               # the atom:link fallback may name what the list left untitled
            if title and not by_uri[uri]["title"]:
                by_uri[uri]["title"] = title
            return
        by_uri[uri] = {"title": title or None, "language": language or None,
                       "date": date or None, "size_bytes": size, "uri": uri,
                       "robots_disallowed": _robots_disallowed(uri)}

    links = []
    for c in md.iter():                  # <Alternative> sits inside <Alternatives> inside <Metadata>
        ln = _local(c.tag)
        t = _norm(c.text) or None
        if ln == "Alternative":
            a = _attrs(c)
            _alternative(a.get("URI"), a.get("Title"), a.get("Language"), a.get("Date"),
                         _int_or_none(a.get("Size")))
        elif ln == "link" and (c.get("type") or "").lower() == "application/pdf" and c.get("href"):
            links.append((c.get("href"), c.get("title")))
        elif ln == "title" and card["title"] is None:
            card["title"] = t
    for href, title in links:            # the atom:link fallback names a PDF the list missed
        _alternative(href, title, None, None, None)
    card["alternatives"] = list(by_uri.values())
    for c in md:
        ln = _local(c.tag)
        t = _norm(c.text) or None
        if ln == "description" and card["long_title"] is None:
            card["long_title"] = t
        elif ln == "type" and card["doc_type"] is None:
            card["doc_type"] = t
        elif ln == "language" and t:
            card["lang"] = t
        elif ln == "publisher" and card["publisher"] is None:
            card["publisher"] = t
        elif ln == "modified" and card["modified"] is None:
            card["modified"] = t
        elif ln == "valid" and card["valid"] is None:
            card["valid"] = t
        elif ln == "subject" and card["subject"] is None:
            card["subject"] = t
        elif ln in ("PrimaryMetadata", "SecondaryMetadata"):
            for d in c.iter():
                dl = _local(d.tag)
                if dl == "DocumentMainType" and card["document_type"] is None:
                    card["document_type"] = d.get("Value") or None
                elif dl == "DocumentStatus" and card["status"] is None:
                    card["status"] = d.get("Value") or None
    return card


def _parse(text):
    """-> (card, [(element, identity row)])."""
    try:
        root = ET.fromstring(text if isinstance(text, bytes) else text.encode("utf-8"))
    except ET.ParseError as e:
        raise SdkError("upstream_unavailable", provider="gb_legislation",
                       detail=f"the legislation.gov.uk answer is not parseable XML: {e} "
                              f"(head {str(text)[:120]!r})")
    if _local(root.tag) != "Legislation":
        raise SdkError("upstream_unavailable", provider="gb_legislation",
                       detail=f"unexpected root element {_local(root.tag)!r} "
                              f"(expected a legislation.gov.uk Legislation document)")
    return _card(root), _provisions(root)


def _finish(pairs, full):
    """Render the text of the (already sliced) rows: excerpt always, whole text with --full."""
    rows = []
    for el, row in pairs:
        text = _render(el)
        flat = " ".join(text.split())
        row["excerpt"] = (flat[:_EXCERPT] + "…") if len(flat) > _EXCERPT else (flat or None)
        if full:
            row["text"] = text or None
        rows.append(row)
    return rows


def data_raw(uri, *, full=False, limit=200, offset=0, cache=None, no_cache=False):
    """-> {uri, card, total, count, kinds, offset, limit_applied, full, rows, params, _meta[, note]}.
    One legislation.gov.uk instrument (or one fragment of it) through THE DATA-FORMAT DOOR
    (/{uri}/data.xml — the uri is the ELI path without the suffix, e.g. ukpga/2010/25).
    Rows are the provisions — one per <P1>, in document order: {kind, id, uri, number, heading,
    context, excerpt} and, with --full, text. THE LEAN-DEFAULT LAW applies. An id that names
    no document raises not-found (404, or 400 for an id outside the upstream's valid ranges)."""
    from ..transport import call_provider

    u = str(uri or "").strip().strip("/").lower()
    if not u:
        raise SdkError("usage_error", provider="gb_legislation",
                       detail="gb_legislation_data requires --uri (the ELI path without the "
                              "data.xml suffix, e.g. ukpga/2010/25)")
    if not _Uri_RE.fullmatch(u):
        raise SdkError("usage_error", provider="gb_legislation",
                       detail=f"--uri takes the ELI path of one instrument (type/year/number, "
                              f"e.g. ukpga/2010/25, uksi/2020/1; a fragment such as "
                              f"ukpga/2010/25/section/2), got {uri!r}")
    try:
        lim, off = int(limit), int(offset)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="gb_legislation",
                       detail=f"limit must be an integer 1-{_LIMIT_CAP} and offset an integer >= 0, "
                              f"got limit={limit!r} offset={offset!r}")
    if not 1 <= lim <= _LIMIT_CAP:
        raise SdkError("usage_error", provider="gb_legislation",
                       detail=f"limit must be 1-{_LIMIT_CAP} (a local slice over the provisions), "
                              f"got {limit!r}")
    if off < 0:
        raise SdkError("usage_error", provider="gb_legislation", detail="offset must be >= 0")
    try:
        r = call_provider(provider, "data", {"uri": u}, cache=cache, no_cache=no_cache)
    except SdkError as e:
        if e.status == 400:  # THE TWO-NOT-FOUND LAW: Invalid Request = no document has this id
            raise SdkError("upstream_not_found", provider="gb_legislation", status=400,
                           detail="the upstream rejected this uri as an invalid request "
                                  "(HTTP 400 Invalid Request) — no document has this id") from None
        raise
    card, pairs = _parse(r["data"] if isinstance(r["data"], str) else "")
    rows = _finish(pairs[off:off + lim], bool(full))
    kinds = {}
    for _, row in pairs:                 # the whole answer's split, not the slice's
        kinds[row["kind"]] = kinds.get(row["kind"], 0) + 1
    out = {"uri": u, "card": card, "total": len(pairs), "count": len(rows), "kinds": kinds,
           "offset": off, "limit_applied": lim, "full": bool(full), "rows": rows,
           "params": {"uri": u, "full": bool(full), "limit": lim, "offset": off}, "_meta": r}
    if not card["text_available"]:
        out["note"] = _SHELL_NOTE          # THE SHELL LAW: <Metadata> only
    elif not pairs and not card["number_of_provisions"]:
        out["note"] = _UNNUMBERED_NOTE     # text without numbered provisions
    elif not pairs:
        out["note"] = _FRAGMENT_NOTE       # THE FRAGMENT LAW: a contents / introduction view
    return out

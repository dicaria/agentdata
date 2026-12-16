"""de_gesetze — Gesetze im Internet, the German federal law corpus
(www.gesetze-im-internet.de, published by the BMJ/BfJ; keyless).

legal legislation faces (0.3.110 = batch E44; admitted from research booklet 774
legal-sweep, re-probed live 2026-12-15, tmp/probe-legal-03110/ probe1/2/4/9).

Two faces:

  * `de_gesetze_laws --letter A` — the catalogue lane.
    THE LETTER-IS-THE-PATH LAW: the site enumerates its laws across 26 A-Z index pages
    (Teilliste_A.html .. Teilliste_Z.html — all 26 exist; 6,002 laws on 2026-12-15:
    B 925 / S 571 / M 541 / A 400 / W 369 / E 334 ...). One call = one letter page.
    THE TITLE-IS-ON-THE-PAGE LAW: every entry carries three names — the URL slug (abbr, e.g.
    agrarfrostbeih2024v), the official abbreviation (kurz, the anchor text, e.g.
    AgrarFrostBeih2024V) and the full title (titel, the <abbr title>); all 6,002 entries
    measured parse with all three, and kurz differs from the slug on more than half of them.
    Rows keep the page's own order. `--q` is a LOCAL case-insensitive substring over all three
    (scanned_rows = the page's entries, total_matched = the rows left after --q).
    THE HYPHEN LAW: 511 of the 6,002 slugs carry a hyphen (zo-_rzte, ata-ota-g,
    aug_1abs2bek_02-1989) — a [a-z0-9_]+ link regex drops them without a sound (the first
    cut of this face counted 5,491 laws and 388 on page A instead of 400).
    THE LATIN-1 LAW: the pages are iso-8859-1 (declared in a <meta>; the Content-Type header
    says text/html with no charset — 2,072 non-ASCII bytes on page A), so the op rides the
    bytes channel and this module decodes; the utf-8-replace text channel would turn every
    umlaut of a title into U+FFFD.

  * `de_gesetze_law --abbr stgb` — the bulk lane. THE XML-ZIP LAW: one law = one
    {abbr}/xml.zip (143,364 B for StGB) whose single BJNR*.xml carries the whole law in the
    site's own DII shape (<dokumente><norm>...). THE CASE LAW (measured twice): /stgb/xml.zip
    answers 200 while /stgb/XML.zip answers 404 — the path is case-sensitive and the abbr
    must be lowercase (hyphens allowed — the hyphenated slugs answer 200 on this lane too);
    the wall names the form before any call.

    THE NORM-COUNT LAW (StGB, 630 norms): 563 carry an enbez label — 562 with a § (553
    sections + 9 repealed placeholders "(XXXX) §§ 109b und 109c", titel "(weggefallen)") and
    1 Inhaltsübersicht (the table of contents) — 66 are Gliederung headings (a
    gliederungseinheit: "Erster Abschnitt · Das Strafgesetz"), 1 is the law-level norm (the
    langue). The first cut of this face wrote "563 with § labels": the probe had printed
    "total with enbez: 563" and the § count is 562.

    THE TEXT-IS-TEXTDATEN LAW: a norm's text is its <textdaten><text> only. The first cut
    read the whole <norm> element, gluing metadata labels to the text ("StGB§ 44Fahrverbot
    (1) Wird jemand ...") and reading structural headings as digit strings
    ("StGB010030010450Nebenfolgen"); <fussnoten> (editorial footnotes) are not the norm's
    text either.

    THE TITLE-IS-THE-LAW'S LAW: the law title is the law-level norm's own designation
    (langue = the official long title, kurz = the short title) — a §-level <titel> is a
    provision heading and must never be promoted to the law title (StGB would read "Keine
    Strafe ohne Gesetz", which is § 1).

    Rows (document order): {kind, enbez, titelzeile, titel, excerpt[, text]} — kind is one of
    section / repealed / contents / heading / law / preamble (the Eingangsformel) / other; a
    heading norm carries its gliederungsbez as titelzeile and its gliederungstitel as titel.
    `example` names the law's first section so a caller can cite one without scraping the
    slice for it.

THE LEAN-DEFAULT LAW: rows are identity + a 200-char excerpt; `--full` adds each norm's whole
text (one line per paragraph of the <text> block).

Licence: the site (BMJ/BfJ Impressum) publishes no explicit reuse licence — German federal
statutes are official works under §5 UrhG (Gesetze genießen keinen urheberrechtlichen
Schutz), so the statute texts carry no copyright protection; the row records that doctrine
with the public-domain key and the note states that the site itself declares nothing.
Robots (2026-12-15): www.gesetze-im-internet.de/robots.txt is `User-agent: *` / `Disallow:`
(empty = full allow; no Crawl-delay). Rate: no published quota -> 0.5 rps. TTL: 30 days
(statute texts change only on re-promulgation).
"""
import html
import io
import re
import string
import zipfile
import xml.etree.ElementTree as ET

from ..errors import SdkError

_BASE = "https://www.gesetze-im-internet.de"
_LETTERS = tuple(string.ascii_uppercase)
_ABBR_RE = re.compile(r"^[a-z0-9_\-]+$")
# THE HYPHEN LAW: the slug may carry hyphens (511 of 6,002)
_LINK_RE = re.compile(r'href="\./([a-z0-9_\-]+)/index\.html"')
# THE TITLE-IS-ON-THE-PAGE LAW: <a href="./{abbr}/index.html"><abbr title="{titel}">{kurz}</abbr></a>
_ABBR_TITLE_RE = re.compile(r'>\s*<abbr title="([^"]*)"\s*>\s*(.*?)\s*</abbr>', re.S)
_LIMIT_CAP = 5000
_EXCERPT = 200
_EXAMPLE = 80   # the example section's excerpt for the face's reason line
# text rendering inside <textdaten><text>: block boundaries (one line each)
_BLOCKS = {"P", "DT", "LA", "row", "entry", "table", "DL"}
_BREAKS = {"BR"}
_HEADINGS = ("section", "repealed", "contents", "heading", "law", "preamble", "other")

provider = {
    "id": "de_gesetze",
    "baseUrl": _BASE,
    "rate": {"rps": 0.5, "burst": 2},
    "ops": {
        # bytes channel (THE LATIN-1 LAW): the body comes back lossless and is decoded here
        "teilliste": {"path": "/Teilliste_{letter}.html", "accept": "bytes", "notFound": [404],
                      "ttl": 30 * 86400},
        "xmlzip": {"path": "/{abbr}/xml.zip", "accept": "bytes", "notFound": [404],
                   "ttl": 30 * 86400, "timeout": 120.0},
    },
    "ttl": {},
}


def _norm(s):
    return " ".join((s or "").replace("\xa0", " ").split())


def _first(norm, name):
    """The normalized text of a <metadaten> child of the norm (None when absent)."""
    md = next((c for c in norm if c.tag.endswith("metadaten")), None)
    if md is None:
        return None
    return next((_norm(c.text) for c in md if c.tag.endswith(name) and _norm(c.text)), None)


def _slice(limit, offset):
    try:
        lim, off = int(limit), int(offset)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="de_gesetze",
                       detail=f"limit must be an integer 1-{_LIMIT_CAP} and offset an integer >= 0, "
                              f"got limit={limit!r} offset={offset!r}")
    if not 1 <= lim <= _LIMIT_CAP:
        raise SdkError("usage_error", provider="de_gesetze",
                       detail=f"limit must be 1-{_LIMIT_CAP} (a local slice), got {limit!r}")
    if off < 0:
        raise SdkError("usage_error", provider="de_gesetze", detail="offset must be >= 0")
    return lim, off


def _parse_teilliste(text, letter):
    """-> the law entries of one Teilliste page: [{abbr, kurz, titel, letter}] in the page's
    own order (the site lists by official abbreviation — ÄApprO 2002's slug is _appro_2002,
    which a slug sort would send to the top)."""
    rows, seen = [], set()
    for m in _LINK_RE.finditer(text):
        abbr = m.group(1)
        if abbr in seen:
            continue
        seen.add(abbr)
        kurz = titel = None
        a = _ABBR_TITLE_RE.match(text, m.end())
        if a:  # THE TITLE-IS-ON-THE-PAGE LAW
            titel = _norm(html.unescape(a.group(1))) or None
            kurz = _norm(html.unescape(re.sub(r"<[^>]+>", "", a.group(2)))) or None
        rows.append({"abbr": abbr, "kurz": kurz, "titel": titel, "letter": letter})
    if not rows:
        raise SdkError("upstream_unavailable", provider="de_gesetze",
                       detail="the gesetze-im-internet Teilliste answer parsed to zero law links "
                              f"(not the A-Z index page? head {str(text)[:120]!r})")
    return rows


def laws_raw(letter="A", q=None, *, limit=500, offset=0, cache=None, no_cache=False):
    """-> {letter, scanned_rows, total_matched, count, offset, limit_applied, rows, params,
    _meta}. One letter page of the A-Z law index (6,002 laws across the 26 pages on
    2026-12-15). `letter` is the closed set A-Z (all 26 exist); `q` is a LOCAL
    case-insensitive substring over the abbreviation, the official short name and the title;
    --limit/--offset slice locally — THE LOCAL-FILTER CONTRACT: scanned_rows is the page's
    entry count, total_matched the rows left after --q. The law's full text rides
    `de_gesetze_law --abbr <abbr>`."""
    from ..transport import call_provider

    L = str(letter or "A").strip().upper()
    if L not in _LETTERS:
        raise SdkError("usage_error", provider="de_gesetze",
                       detail=f"letter must be one of A-Z (the site's 26 Teilliste pages), "
                              f"got {letter!r}")
    lim, off = _slice(limit, offset)
    qv = str(q or "").strip().lower()
    r = call_provider(provider, "teilliste", {"letter": L}, cache=cache, no_cache=no_cache)
    payload = r["data"]
    if not isinstance(payload, str):
        raise SdkError("upstream_unavailable", provider="de_gesetze",
                       detail=f"the Teilliste answer is not the expected bytes channel: "
                              f"{type(payload).__name__}")
    rows = _parse_teilliste(payload, L)  # latin-1 lossless == iso-8859-1 (THE LATIN-1 LAW)
    scanned = len(rows)
    if qv:
        rows = [x for x in rows if any(qv in (x[k] or "").lower() for k in ("abbr", "kurz", "titel"))]
    sliced = rows[off:off + lim]
    return {"letter": L, "scanned_rows": scanned, "total_matched": len(rows),
            "count": len(sliced), "offset": off, "limit_applied": lim, "rows": sliced,
            "params": {"letter": L, "q": qv or None, "limit": lim, "offset": off}, "_meta": r}


def _kind(enbez, heading, langue):
    if enbez:
        if enbez.startswith("§"):
            return "section"
        if enbez.startswith("("):
            return "repealed"      # "(XXXX) §§ 109b und 109c" with titel "(weggefallen)"
        if enbez == "Inhaltsübersicht":
            return "contents"
        if enbez == "Eingangsformel":
            return "preamble"      # the enacting formula (seen live on zo-_rzte)
    if heading is not None:
        return "heading"
    if langue is not None:
        return "law"
    return "other"


def _render(text_el):
    """The verbatim text of one norm's <text> block: one line per paragraph / definition
    term / table cell (whitespace normalized)."""
    lines, buf = [], []

    def flush():
        if buf:
            line = " ".join("".join(buf).split())
            buf.clear()
            if line:
                lines.append(line)

    def walk(e):
        k = e.tag.rsplit("}", 1)[-1] if isinstance(e.tag, str) else ""
        if k in _BLOCKS or k in _BREAKS:
            flush()
        if e.text:
            buf.append(e.text)
        for c in e:
            tail = walk(c)
            if tail:
                buf.append(tail)
        return e.tail or ""

    walk(text_el)
    flush()
    return "\n".join(lines)


def _norm_text(norm):
    """THE TEXT-IS-TEXTDATEN LAW: only <textdaten><text> — never the metadata, never <fussnoten>."""
    td = next((c for c in norm if c.tag.endswith("textdaten")), None)
    if td is None:
        return ""
    return "\n".join(t for t in (_render(c) for c in td if c.tag.endswith("text")) if t)


def _law_card(norms):
    """The identity of the law from its law-level norm (THE TITLE-IS-THE-LAW'S LAW)."""
    card = {"jurabk": None, "amtabk": None, "titel": None, "kurz": None, "langue": None,
            "ausfertigung": None, "fundstelle": None}
    for n in norms:
        for key, name in (("jurabk", "jurabk"), ("amtabk", "amtabk"), ("kurz", "kurz"),
                          ("langue", "langue"), ("ausfertigung", "ausfertigung-datum")):
            if card[key] is None:
                card[key] = _first(n, name)
        if card["fundstelle"] is None:
            fs = next((c for c in n.iter() if c.tag.endswith("fundstelle")), None)
            if fs is not None:
                per = next((c for c in fs if c.tag.endswith("periodikum")), None)
                zit = next((c for c in fs if c.tag.endswith("zitstelle")), None)
                card["fundstelle"] = " ".join(
                    x for x in (_norm(per.text) if per is not None else "",
                                _norm(zit.text) if zit is not None else "") if x) or None
        if all(v is not None for v in card.values()):
            break
    card["titel"] = card["langue"] or card["kurz"]
    return card


def _parse_law_xml(xml_bytes):
    """-> {law card + norm_count + counts, pairs: [(norm element, identity row)]}."""
    try:
        root = ET.fromstring(xml_bytes)
    except ET.ParseError as e:
        raise SdkError("upstream_unavailable", provider="de_gesetze",
                       detail=f"the gesetze-im-internet XML is not parseable: {e}")
    if not root.tag.endswith("dokumente"):
        raise SdkError("upstream_unavailable", provider="de_gesetze",
                       detail=f"unexpected root element {root.tag!r} (expected the DII "
                              f"<dokumente> document)")
    norms = [c for c in root if c.tag.endswith("norm")]
    law = _law_card(norms)
    pairs, counts = [], dict.fromkeys(_HEADINGS, 0)
    for n in norms:
        enbez = _first(n, "enbez")
        ge = next((c for c in n.iter() if c.tag.endswith("gliederungseinheit")), None)
        gbez = gtitel = None
        if ge is not None:
            gbez = next((_norm(c.text) for c in ge if c.tag.endswith("gliederungsbez")
                         and _norm(c.text)), None)
            gtitel = next((_norm(c.text) for c in ge if c.tag.endswith("gliederungstitel")
                           and _norm(c.text)), None)
        kind = _kind(enbez, ge, _first(n, "langue"))
        counts[kind] += 1
        row = {"kind": kind, "enbez": enbez,
               # a heading norm carries its Gliederung designation as the heading line
               "titelzeile": gbez if ge is not None else _first(n, "titelzeile"),
               "titel": (gtitel or gbez) if ge is not None else _first(n, "titel")}
        pairs.append((n, row))
    law["norm_count"] = len(norms)
    law["counts"] = counts
    return law, pairs


def _finish(pairs, full):
    """Render the text of the (already sliced) rows: excerpt always, whole text with --full."""
    rows = []
    for n, row in pairs:
        text = _norm_text(n)
        flat = " ".join(text.split())
        row["excerpt"] = (flat[:_EXCERPT] + "…") if len(flat) > _EXCERPT else (flat or None)
        if full:
            row["text"] = text or None
        rows.append(row)
    return rows


def law_raw(abbr, *, full=False, limit=200, offset=0, cache=None, no_cache=False):
    """-> {abbr, law, total, count, offset, limit_applied, full, example, rows, params, _meta}.
    One law's bulk XML through THE XML-ZIP LAW ({abbr}/xml.zip — the zip carries one BJNR*.xml
    in the site's DII shape). THE CASE LAW: the abbr is lowercase (XML.zip answers 404).
    Rows are the law's norms in document order — sections, repealed placeholders, the table
    of contents, the Gliederung headings and the law-level norm, each with a kind; THE
    LEAN-DEFAULT LAW: identity rows + a 200-char excerpt, --full adds each norm's whole text.
    An unknown abbr answers a clean 404 -> not-found."""
    from ..transport import call_provider

    a = str(abbr or "").strip().lower()
    if not a:
        raise SdkError("usage_error", provider="de_gesetze",
                       detail="de_gesetze_law requires --abbr (the law abbreviation from "
                              "de_gesetze_laws, e.g. stgb, hgb, sgb_5)")
    if not _ABBR_RE.fullmatch(a):
        raise SdkError("usage_error", provider="de_gesetze",
                       detail=f"--abbr takes the lowercase law abbreviation (letters, digits, "
                              f"_ and -; e.g. stgb, hgb, sgb_5, zo-_rzte), got {abbr!r}")
    lim, off = _slice(limit, offset)
    r = call_provider(provider, "xmlzip", {"abbr": a}, cache=cache, no_cache=no_cache)
    payload = r["data"]
    if not isinstance(payload, str):
        raise SdkError("upstream_unavailable", provider="de_gesetze",
                       detail=f"the xml.zip answer is not the expected bytes channel: "
                              f"{type(payload).__name__}")
    try:
        zf = zipfile.ZipFile(io.BytesIO(payload.encode("latin-1")))
    except zipfile.BadZipFile as e:
        raise SdkError("upstream_unavailable", provider="de_gesetze",
                       detail=f"the xml.zip answer is not a valid zip: {e} "
                              f"(head {payload[:80]!r})")
    names = zf.namelist()
    if not names:
        raise SdkError("upstream_unavailable", provider="de_gesetze",
                       detail="the xml.zip carries no files")
    xml_names = [n for n in names if n.lower().endswith(".xml")]
    if not xml_names:
        raise SdkError("upstream_unavailable", provider="de_gesetze",
                       detail=f"the xml.zip carries no XML member (files: {names[:5]})")
    law, pairs = _parse_law_xml(zf.read(xml_names[0]))
    law["abbr"] = a
    law["zip_files"] = names
    # the example provision for the reason line: the first section of the WHOLE law — the face
    # only sees the sliced rows, and a short slice may hold no section at all
    example = next({"enbez": row["enbez"], "titel": row["titel"], "titelzeile": row["titelzeile"],
                    "excerpt": " ".join(_norm_text(n).split())[:_EXAMPLE]}
                   for n, row in pairs if row["kind"] == "section")
    rows = _finish(pairs[off:off + lim], bool(full))
    return {"abbr": a, "law": law, "total": len(pairs), "count": len(rows), "offset": off,
            "limit_applied": lim, "full": bool(full), "example": example, "rows": rows,
            "params": {"abbr": a, "full": bool(full), "limit": lim, "offset": off},
            "_meta": r}

"""us_govinfo — govinfo.gov, the U.S. Government Publishing Office's public access system: the
Congressional Hearing collection (CHRG), keyless.

legal faces (0.3.113 = batch E47 completion; admitted from research booklet 801, whose queued pair
first merged to main UNUSABLE through the SDK (MR !513, never released) — see THE XML-SURFACE
LAW — and is completed here;
re-probed live 2026-12-16, tmp/probe-govinfo-03113/ probe1-3 + sdk_channel_e47).

Two faces:
  * `us_govinfo_hearings_index --year 2024` — the year's hearing packages (one sitemap call).
  * `us_govinfo_hearing --id CHRG-118hhrg54582` — the hearing card: the publisher's structured
    metadata (MODS) + who spoke how often (the transcript's speaking turns).

THE XML-SURFACE LAW (found by the live door, after the first push): all three endpoints answer
XML / HTML, not JSON. An op that does not declare accept:"text" is judged "2xx non-JSON" by the
transport and raises upstream_unavailable on EVERY call — with a message that blames an AWS WAF
bot challenge, which points the reader at the network instead of the op. The probe channel decoded
the bodies itself and never met it; the first offline pins mocked call_provider with the already
decoded string and could not meet it either. Only the real transport can: the pins in this batch
run through it (the socket is stubbed, nothing above it).

THE SITEMAP-IS-THE-CATALOG LAW: /sitemap/CHRG_<year>_sitemap.xml is the keyless per-year catalogue
(api.govinfo.gov needs a key); every package appears as one <loc> under /app/details/<id>. The
package id is CHRG-<congress><chamber letter>hrg<sequence>, chamber letters h / s / j.
THE SPARSE-YEARS LAW (the booklet started its sweep at 1995 and I repeated that as the floor —
wrong): 1994 answers 80 packages, 1993 108, 1991 5, while 1992 and 1990 answer a real HTTP 404 and
2027 too; the years before 1993 are sparse, so the face hard-codes no floor and no ceiling — a
404 sitemap is a clean not-found and the upstream stays the only authority on which years exist.
Measured: 2010 1,359 / 2024 933 / 2025 per the booklet 843 / 1995 253 / 2026 318 on 2026-12-16.
THE SOFT-404 LAW: /metadata/pkg/<unknown id>/mods.xml answers HTTP 200 with a Drupal HTML page —
the card checks the body for <mods, not the status.
THE TOP-LEVEL-EXTENSION LAW: the hearing's own fields (congress, chamber, heldDate, accessId, the
serial, the committee, the roster, the bills, the witnesses) sit in the <extension> elements that
are DIRECT children of <mods>; a relatedItem carries an <extension> of its own (another package's
congress), so a document-wide search for the first <congress> reads the wrong package whenever the
two differ. The MODS is parsed as XML and only top-level extensions are read.
THE MODS-WITNESS LAW (the booklet's open question, answered from the body): each witness is one
<extension><witness> element holding ONE string — "Dr. Kathryn Huff, Assistant Secretary, Office of
Nuclear Energy, U.S. Department of Energy" — and the same person again as a top-level <name> with
roleTerm "witness". There is NO separate organisation field; the organisation is the tail of that
string, so "corporate witnesses" are found by matching text, not by a field. The face splits at the
first comma (name / title) and reports the source.
THE ROSTER-NOT-ATTENDANCE LAW: <congMember> is the committee ROSTER (45 names on the measured
hearing), not who attended — the transcript shows two speakers that day who are on no roster
("Also present: Representatives LaTurner and Williams of New York"). A speaker's role is therefore
"witness" / "committee_member" by surname match against the two MODS lists, or null when on
neither; null is the truthful result and is never filled by guesswork.
THE TURN-LINE LAW: the transcript is one <pre> block with no markup at all. A speaking turn is
typographic only — a line indented four or more spaces that BEGINS with the label ("Mr. Fallon.")
followed by a space and speech. Counting honorific-plus-surname tokens anywhere (what the first
cut called "speaker tags") also counts addresses ("Thank you, Mr. Chairman.") and third-person
mentions: 168 such tokens on the measured transcript against 154 real turns by 12 speakers —
42 by the chairman, the three witnesses at 24 / 16 / 10. Measured on ONE transcript
(CHRG-118hhrg54582, 2026-12-16); other layouts were not seen.
THE RANGE-IGNORED LAW (booklet 801): the transcript endpoint answers Range requests with the whole
document (200, not 206); the face takes the full body and strips the tags locally.

Licence — NOT established by a first-hand source in this batch: the MODS carries only
<accessCondition type="GPO scope determination">fdlp</accessCondition>; US Government works are
public domain under 17 U.S.C. 105 as general law, but a hearing can embed third-party material
and no publisher statement was read. The registry row therefore sets no licence key (the honest
non-coverage precedent) and these faces claim nothing about reuse.

Robots (read in full, 2026-12-16, before any call): www.govinfo.gov/robots.txt is the Drupal
default — /sitemap/, /content/pkg/ and /metadata/pkg/ are not among its Disallow lines
(/app/search/* is; the face never calls it). No Crawl-delay -> 1 rps, burst 2. The host reset one
connection during probing (the egress-reset family; the transport's retry band covers a reset).
TTL: sitemap 24h (a yearly catalogue), MODS and transcript 30d (a printed hearing is history).
"""
import re
import xml.etree.ElementTree as ET

from ..errors import SdkError

_BASE = "https://www.govinfo.gov"
_MODS_NS = "http://www.loc.gov/mods/v3"
_YEAR_RE = re.compile(r"^(?:19|20)\d{2}$")
_PKG_RE = re.compile(r"^CHRG-\d{1,3}[hsj]hrg\d+$", re.I)
_LOC_RE = re.compile(r"<loc>\s*https://www\.govinfo\.gov/app/details/(CHRG-[^<\s]+)\s*</loc>")
_CHAMBER_BY_LETTER = {"h": "House", "s": "Senate", "j": "Joint"}
_TURN_LINE = re.compile(r"^ {4,}((?:Mr|Ms|Mrs|Dr|Chairman|Chairwoman)\.\s+[A-Z][A-Za-z'\-]+)\.\s+(?=\S)")
_SPEAKERS_CAP = 60
_ROSTER_CAP = 80
_WITNESSES_CAP = 100
_TRANSCRIPT_CAP = 500000

provider = {
    "id": "us_govinfo",
    "baseUrl": _BASE,
    "rate": {"rps": 1, "burst": 2},
    "ops": {
        # THE XML-SURFACE LAW: every op declares accept:"text" — these are XML / HTML surfaces
        "sitemap": {"path": "/sitemap/CHRG_{year}_sitemap.xml", "accept": "text", "notFound": [404],
                    "ttl": 24 * 3600, "timeout": 120.0},
        # notFound on the two package ops covers the hard-404 form of an unknown package; the form
        # observed in this batch is the soft one (THE SOFT-404 LAW), which the card judges itself
        "mods": {"path": "/metadata/pkg/{pkg_id}/mods.xml", "accept": "text", "notFound": [404],
                 "ttl": 30 * 86400, "timeout": 120.0},
        "transcript": {"path": "/content/pkg/{pkg_id}/html/{pkg_id}.htm", "accept": "text",
                       "notFound": [404], "ttl": 30 * 86400, "timeout": 180.0},
    },
    "ttl": {},
}


def _n(v):
    return None if v is None or (isinstance(v, str) and not v.strip()) else v


def _text(el):
    """An element's text with the whitespace folded (itertext() is an iterator — join first)."""
    return None if el is None else _n(" ".join("".join(el.itertext()).split()))


def _year(year):
    s = str(year or "").strip()
    # THE SPARSE-YEARS LAW: shape only — which years exist is the upstream's to say (a 404 is
    # a clean not-found); no floor and no ceiling are hard-coded here
    if not _YEAR_RE.fullmatch(s):
        raise SdkError("usage_error", provider="us_govinfo",
                       detail=f"year takes four digits (YYYY), got {year!r}")
    return s


def _pkg_id(pkg_id):
    """The id in its PUBLISHED form: "CHRG" upper-case, the rest lower-case (CHRG-118hhrg54582,
    CHRG-118shrg54781, CHRG-103hhrg83073). That form is the identity on every package id of every
    sitemap archived for this batch — 2,943 ids over the 1994 / 1995 / 2010 / 2024 / 2026 sitemaps,
    three shapes only (hhrg / shrg / jhrg) — so a caller's "chrg-118hhrg54582" or
    "CHRG-118HHRG54582" is sent as published. (The upstream proved case-insensitive on that one id
    measured live — both spellings answered the same record — but one id is not a rule to lean on.
    A blanket upper-case was tried first and turned the id into CHRG-118HHRG54582: the published id
    is NOT all upper-case.)"""
    s = str(pkg_id or "").strip()
    s = s[:4].upper() + s[4:].lower()
    if not _PKG_RE.fullmatch(s):
        raise SdkError("usage_error", provider="us_govinfo",
                       detail="us_govinfo_hearing requires --id: a CHRG package id as a "
                              f"us_govinfo_hearings_index row gives it (e.g. CHRG-118hhrg54582), got {pkg_id!r}")
    return s


def _chamber_from_id(pkg_id):
    m = re.search(r"CHRG-\d+([hsj])hrg", pkg_id, re.I)
    return _CHAMBER_BY_LETTER.get(m.group(1).lower()) if m else None


def _congress_from_id(pkg_id):
    m = re.search(r"CHRG-(\d+)", pkg_id, re.I)
    return m.group(1) if m else None


def hearings_index_raw(year, *, cache=None, no_cache=False):
    """-> {year, total, chambers, congress, package_ids, params, _meta}. One year's hearing packages
    from the collection-year sitemap (THE SITEMAP-IS-THE-CATALOG LAW). An unknown year answers
    not-found (a real 404 — THE SPARSE-YEARS LAW)."""
    from ..transport import call_provider

    yr = _year(year)
    r = call_provider(provider, "sitemap", {"year": yr}, cache=cache, no_cache=no_cache)
    data = r["data"]
    if not isinstance(data, str) or "<urlset" not in data:
        raise SdkError("upstream_unavailable", provider="us_govinfo",
                       detail=f"the CHRG {yr} sitemap is not the expected <urlset> document")
    ids, off_shape = [], []
    for pid in _LOC_RE.findall(data):
        if _PKG_RE.fullmatch(pid):
            ids.append(pid)
        else:
            off_shape.append(pid)
    chambers, congresses = {}, []
    for pid in ids:
        ch = _chamber_from_id(pid) or "unknown"
        chambers[ch] = chambers.get(ch, 0) + 1
        cg = _congress_from_id(pid)
        if cg and cg not in congresses:
            congresses.append(cg)
    return {"year": int(yr), "total": len(ids), "chambers": chambers, "congress": congresses,
            "package_ids": ids, "ids_off_shape": off_shape, "params": {"year": yr}, "_meta": r}


def _top_extensions(root):
    q = lambda tag: f"{{{_MODS_NS}}}{tag}"
    return [c for c in root if c.tag == q("extension")]


def _ext_field(exts, tag):
    """The first direct child <tag> among the top-level extensions (THE TOP-LEVEL-EXTENSION LAW)."""
    for ext in exts:
        for c in ext:
            if c.tag == f"{{{_MODS_NS}}}{tag}":
                return c
    return None


def _witness(text):
    """One MODS witness string -> {name, title}: the text before the first comma is the name, the
    rest the title (THE MODS-WITNESS LAW — one string, no separate organisation field). Both
    sources of the list, the <witness> elements and the <name> records, go through here: the first
    cut parsed them in two places and the fallback branch kept the space after the comma."""
    name, _, rest = (text or "").partition(",")
    return {"name": name.strip(), "title": _n(rest.strip())}


def _surname(name):
    words = re.sub(r"[^A-Za-z'\- ]", " ", name or "").split()
    return words[-1].lower() if words else None


def _bool(el):
    return None if el is None else (el.text or "").strip().lower() == "true"


def _card_mods(mods_text, pkg_id):
    q = lambda tag: f"{{{_MODS_NS}}}{tag}"
    if "<mods" not in mods_text:
        # THE SOFT-404 LAW: an unknown id answers HTTP 200 with a Drupal HTML page
        raise SdkError("upstream_not_found", provider="us_govinfo", status=200,
                       detail=f"govinfo answers an HTML page, not a MODS record, for {pkg_id} "
                              f"(HTTP 200 — a soft 404)")
    try:
        root = ET.fromstring(mods_text.encode("utf-8"))
    except ET.ParseError as e:
        raise SdkError("upstream_unavailable", provider="us_govinfo",
                       detail=f"the MODS record for {pkg_id} does not parse as XML ({e})")
    if root.tag != q("mods"):
        raise SdkError("upstream_unavailable", provider="us_govinfo",
                       detail=f"the metadata for {pkg_id} is not a <mods> document (root {root.tag!r})")
    exts = _top_extensions(root)
    title = None
    for ti in root.iter(q("titleInfo")):
        if ti.get("type") is None:
            title = _text(ti.find(q("title")))
            break
    serial = _ext_field(exts, "congSerial")
    committee = _ext_field(exts, "congCommittee")
    sub = committee.find(q("subCommittee")) if committee is not None else None
    roster = []
    for cm in (c for ext in exts for c in ext if c.tag == q("congMember")):
        names = {n.get("type"): _text(n) for n in cm if n.tag == q("name")}
        roster.append({"name": names.get("authority-fnf") or names.get("parsed"),
                       "state": _n(cm.get("state")), "party": _n(cm.get("party")),
                       "chamber": _n(cm.get("chamber")), "role": _n(cm.get("role"))})
    witnesses = [_witness(_text(w)) for ext in exts for w in ext if w.tag == q("witness") and _text(w)]
    names_witnesses = [_text(nm.find(q("namePart"))) for nm in root
                       if nm.tag == q("name")
                       and any((rt.text or "").strip().lower() == "witness" for rt in nm.iter(q("roleTerm")))]
    bills = [{"type": _n(b.get("type")), "number": _n(b.get("number")), "congress": _n(b.get("congress"))}
             for ext in exts for b in ext if b.tag == q("bill")]
    urls = {}
    for u in root.iter(q("url")):
        label = u.get("displayLabel") or ""
        if label == "Content Detail":
            urls["details"] = _text(u)
        elif label == "HTML rendition":
            urls["html"] = _text(u)
        elif label == "PDF rendition":
            urls["pdf"] = _text(u)
    chamber = _text(_ext_field(exts, "chamber"))
    access_id = _text(_ext_field(exts, "accessId"))
    return {
        "id": access_id or pkg_id,
        "title": title,
        "congress": _text(_ext_field(exts, "congress")) or _congress_from_id(pkg_id),
        "chamber": chamber.title() if chamber else _chamber_from_id(pkg_id),
        "session": _text(_ext_field(exts, "session")),
        "date_held": _text(_ext_field(exts, "heldDate")),
        "date_issued": _text(root.find(f"{q('originInfo')}/{q('dateIssued')}")),
        "date_ingested": _text(_ext_field(exts, "dateIngested")),
        "serial": (f"{serial.get('congress')}-{serial.get('number')}" if serial is not None
                   and serial.get("number") else None),
        "citation": _text(_ext_field(exts, "preferredCitation")),
        "jacket_id": _text(_ext_field(exts, "jacketId")),
        "doc_class": _text(_ext_field(exts, "docClass")),
        "committee": ({"name": next((_text(n) for n in committee if n.tag == q("name")
                                     and n.get("type") == "authority-standard"), None),
                       "short_name": next((_text(n) for n in committee if n.tag == q("name")
                                           and n.get("type") == "authority-short"), None),
                       "subcommittee": _text(sub.find(q("name"))) if sub is not None else None}
                      if committee is not None else None),
        "bills": bills[:20],
        "is_appropriation": _bool(_ext_field(exts, "isAppropriation")),
        "is_nomination": _bool(_ext_field(exts, "isNomination")),
        "is_errata": _bool(_ext_field(exts, "isErrata")),
        "publisher": _text(root.find(f"{q('originInfo')}/{q('publisher')}")),
        "witnesses": witnesses[:_WITNESSES_CAP],
        "witnesses_source": ("mods:witness" if witnesses else "mods:name" if names_witnesses
                             else None),
        "roster_size": len(roster),
        "urls": urls,
    }, roster, names_witnesses


def _plain_text(html):
    """The transcript file is <html><title>…</title><body><pre>…</pre> — on the measured file there
    is NO <head>: the <title> (which repeats the hearing's first line, prefixed " - ") sits beside
    <body>, so dropping "the head" matches nothing and leaves the title in the text. The <title>
    and any <head> are therefore removed WITH their content; the remaining tags come off; line
    breaks, blank lines and the leading indentation stay — THE TURN-LINE LAW reads them. Nothing
    else is normalised, so transcript_chars counts the document as the publisher laid it out."""
    text = re.sub(r"(?is)<head\b.*?</head>|<title\b.*?</title>", "", html)
    text = re.sub(r"(?is)</?(?:html|body|pre)\b[^>]*>", "", text)
    text = re.sub(r"<[^>]+>", "", text)
    text = (text.replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")
                .replace("&quot;", '"').replace("&#39;", "'"))
    return text.strip()


def _speakers(plain, witness_names, roster):
    """Speaking turns by the line-start rule, each speaker resolved against the MODS lists."""
    turns = {}
    for line in plain.split("\n"):
        m = _TURN_LINE.match(line)
        if m:
            label = " ".join(m.group(1).split())
            turns[label] = turns.get(label, 0) + 1
    witness_surnames = {_surname(n) for n in witness_names} - {None}
    roster_surnames = {_surname(r.get("name")) for r in roster} - {None}
    out = []
    for label, n in sorted(turns.items(), key=lambda kv: (-kv[1], kv[0])):
        sur = _surname(label)
        out.append({"label": label, "turns": n,
                    "role": "witness" if sur in witness_surnames
                    else "committee_member" if sur in roster_surnames else None})
    return out


def hearing_raw(pkg_id, *, full=False, cache=None, no_cache=False):
    """-> {id, card, params, _meta}. The hearing card: the publisher's structured metadata (MODS)
    plus who spoke how often. Lean rows carry everything except the transcript text and the
    committee roster; --full adds those two."""
    from ..transport import call_provider

    nid = _pkg_id(pkg_id)
    r_mods = call_provider(provider, "mods", {"pkg_id": nid}, cache=cache, no_cache=no_cache)
    mods = r_mods["data"]
    if not isinstance(mods, str):
        raise SdkError("upstream_unavailable", provider="us_govinfo",
                       detail=f"the MODS answer for {nid} is not text")
    card, roster, names_witnesses = _card_mods(mods, nid)
    if not card["witnesses"]:
        card["witnesses"] = [_witness(n) for n in names_witnesses if n][:_WITNESSES_CAP]
        card["witnesses_source"] = "mods:name" if card["witnesses"] else None
    r_html = call_provider(provider, "transcript", {"pkg_id": nid}, cache=cache, no_cache=no_cache)
    html = r_html["data"]
    if not isinstance(html, str) or len(html) < 200:
        raise SdkError("upstream_unavailable", provider="us_govinfo",
                       detail=f"the transcript answer for {nid} is not an HTML document")
    plain = _plain_text(html)
    speakers = _speakers(plain, [w["name"] for w in card["witnesses"]], roster)
    card["speaking_turns"] = sum(s["turns"] for s in speakers)
    card["speakers"] = speakers[:_SPEAKERS_CAP]
    card["transcript_chars"] = len(plain)
    if full:
        card["roster"] = roster[:_ROSTER_CAP]
        card["transcript_text"] = plain[:_TRANSCRIPT_CAP]
    return {"id": card["id"], "card": card, "params": {"id": nid, "full": bool(full)}, "_meta": r_mods}

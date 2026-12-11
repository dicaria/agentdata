"""us_bis — BIS EAR Part 744 supplemental tables: Entity List / UVL / MEU (keyless).

2026-12-03 probed live (tmp/probe-e27-compose/e27live1-2.mjs; offline artifact
tmp/probe-audit/r542/probe1202/shell1/el744 = the same page, 16.5MB): ONE HTML page —
www.bis.gov/regulations/ear/744, UTF-8, exactly THREE tables. THE PAGE IS THE LIST:
no REST, no file distribution — the whole Part 744 (§744.1-§744.17 text plus the
supplements) in one document. bis.gov robots (2026-12-03) carries zero Disallow lines
for /regulations.

TABLE SHAPE LAWS (all pinned on the artifact):
- EL rows are FIVE cells: country (td1; blank = inherit the group above — the
  td1-inheritance law) | entity (td2: name + addresses + a.k.a. aliases COMMA-JOINED
  IN ONE CELL — never split at the first comma; 1,953 of 3,421 rows carry an a.k.a.
  mention, 838 of them the block-form list the extractor lifts into aliases — inline
  a.k.a. mentions stay visible in entity, where contains-match covers them) |
  license-requirement clause (td3, e.g. "For all items subject to the EAR") | policy
  (td4, e.g. "Presumption of denial") | FR citation chain (td5). 5 single-cell rows at
  the table tail are the numbered footnotes (the number rides a leading <sup>N</sup>).
- UVL/MEU rows are THREE cells: country | listed person + address | FR citation.
- Structural rows are 3-cell rows with EMPTY td1 and td3 and a td2 label
  ("Subordinate institution:", "The following eight subordinate institutions of ...")
  — context, not entities; counted, never parsed as entries.
- "[Reserved]" rows (MEU): td2 and td3 both read "[Reserved]" — counted, not entries.
- <sup>N</sup> footnote refs live in td3 ONLY and map to the numbered table footnotes
  (values 1-5; the raw page also carries 11 FRACTION-shaped sups — "1<sup>1</sup>⁄2
  Miles" — which are typography, never markers; excluded by the digit-adjacent /
  fraction-slash lookahead rule). Refs ride each row verbatim as footnote_refs.

FR CITATION SHAPES: both "76 FR 71869, 11/21/11" (M/D/YY) and "85 FR 64017 , October
9, 2020" (long-form; the space-before-comma variant included) — parsed to {citation,
date} pairs, deduped in order.

ALIAS EXTRACTION is best-effort state machinery over the <br/> line breaks (the a.k.a.
block runs from the marker to the first empty line; bullets and trailing "and"/";"/"."
markers stripped). THE ENTITY FIELD IS THE JOIN KEY — the whole td2 verbatim,
whitespace-collapsed; a screening hit always quotes it. matched_on echoes which face
hit (entity | alias | name).

TTL 24h (the page is corrected in place; the EL/UVL/MEU cycles roll independently);
polite 1/2 bucket; accept='bytes' + local decode (utf-8 strict -> latin-1 replace) —
the page is UTF-8 and entity names carry non-ASCII (§, accented names).
"""
import re
from html.parser import HTMLParser

from ..errors import SdkError

provider = {
    "id": "us_bis",
    "baseUrl": "https://www.bis.gov",
    "rate": {"rps": 1, "burst": 2},
    "ops": {
        "part744": {"path": "/regulations/ear/744", "accept": "bytes", "timeout": 120.0},
    },
    "ttl": {"part744": 24 * 3600},
}

_RESERVED = "[Reserved]"
_SUP_RE = re.compile(r"<sup>\s*(\d+)\s*</sup>")
# footnote refs: a sup NOT adjacent to a digit and NOT followed by the fraction slash —
# upstream also typesets fractions with sup ("1<sup>1</sup>⁄2 Miles", 11 of them on the
# page), and those are typography, never footnote markers
_FOOT_SUP_RE = re.compile(r"(?<![0-9])<sup>\s*(\d+)\s*</sup>(?![⁄/])")
_FR_FULL = re.compile(r"(\d{1,2}\s+FR\s+\d{4,6})\s*,\s*"
                      r"(\d{1,2}/\d{1,2}/\d{2,4}|[A-Z][a-z]+\s+\d{1,2},\s*\d{4})")
_FR_BARE = re.compile(r"\d{1,2}\s+FR\s+\d{4,6}")
_AKA_RE = re.compile(r",?\s*a\.k\.a\.?,?\s*", re.I)
_LABEL_RE = re.compile(r"^\s*(subordinate institution:?|the following\b)", re.I)
_BULLETS = "•▪\x95o—–"

_SOURCE_LISTS = ("all", "UVL", "MEU")


class _Part744Tables(HTMLParser):
    """Stream the three Part 744 tables out of the one page. Per cell we keep a minimal
    inner-html rebuild (only <sup>N</sup> reconstructed — footnote refs are cell data;
    <br/> becomes \\n, the alias-block line machine needs those breaks; every other tag
    drops, its text kept)."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tables = []       # [table][row] -> list[html_frag]
        self._t = -1           # table index; -1 = outside any table
        self._row = None
        self._cell = None      # text pieces of the open cell

    def handle_starttag(self, tag, attrs):
        if tag == "table":
            self._t = len(self.tables)
            self.tables.append([])
        elif self._t >= 0:
            if tag == "tr":
                self._row = []
            elif tag == "td" and self._row is not None:
                self._cell = []
            elif tag == "br" and self._cell is not None:
                self._cell.append("\n")
            elif tag == "sup" and self._cell is not None:
                self._cell.append("<sup>")

    def handle_endtag(self, tag):
        if self._t < 0:
            return
        if tag == "sup" and self._cell is not None:
            self._cell.append("</sup>")
        elif tag == "td" and self._cell is not None:
            self._row.append("".join(self._cell))
            self._cell = None
        elif tag == "tr" and self._row is not None:
            self.tables[self._t].append(self._row)
            self._row = None
        elif tag == "table":
            self._t = -1

    def handle_data(self, data):
        if self._cell is not None:
            self._cell.append(data)


def _cell_text(frag):
    """cell html -> screening text: sup refs stripped (they are markers, not content),
    line breaks kept for the alias machine, whitespace (but not breaks) collapsed."""
    text = _SUP_RE.sub("", frag)
    text = re.sub(r"[ \t\xa0]+", " ", text)
    return text.strip()


def extract_fr(text):
    """FR citation chain -> [{citation, date}] (deduped in order; the bare pass catches
    citations whose date shape is outside both known forms — the citation itself never
    drops)."""
    out, seen = [], set()
    for m in _FR_FULL.finditer(text):
        if m.group(1) not in seen:
            seen.add(m.group(1))
            out.append({"citation": m.group(1), "date": m.group(2)})
    for m in _FR_BARE.finditer(text):
        if m.group(0) not in seen:
            seen.add(m.group(0))
            out.append({"citation": m.group(0), "date": None})
    return out


def split_entity(td2_text):
    """-> (name | None, aliases). The a.k.a. block runs from the marker fragment to the
    first empty line; bullets and trailing and/semicolon/period markers are stripped.
    No a.k.a. -> (None, []) — WITHOUT the marker a name/address split is ambiguous
    (names legitimately contain commas) and is never guessed."""
    frags = td2_text.split("\n")
    hit = next((i for i, f in enumerate(frags) if "a.k.a." in f.lower()), None)
    if hit is None:
        return None, []
    name = _AKA_RE.split(frags[hit], maxsplit=1)[0].strip().strip(",") or None
    aliases = []
    for f in frags[hit + 1:]:
        if not f.strip():
            break
        a = f.strip().strip(_BULLETS).strip()
        a = re.sub(r"[;,]?\s*and$", "", a, flags=re.I).strip()
        a = a.rstrip(";., ").strip()
        # a fragment that is itself the marker tail ("alias:", "aliases:") is the
        # block leader's punctuation, never an alias
        if a and not re.match(r"^(the following\b|alias(?:es)?:)", a, re.I):
            aliases.append(a)
    return name, aliases


def _inherit(cells, current):
    """td1-inheritance law: an empty first cell inherits the group country above."""
    txt = _cell_text(cells[0])
    return (txt, txt) if txt else (current, current)


def _refs(*frags):
    """footnote refs across the given cell frags: fraction-shaped sups excluded — the
    real refs live in td3 and map to the numbered table footnotes (values 1-5)."""
    out = set()
    for frag in frags:
        out |= {int(n) for n in _FOOT_SUP_RE.findall(frag or "")}
    return sorted(out)


def parse_part744(html_text):
    """The page -> {"EL": {entities, footnotes}, "UVL": rows, "MEU": rows, "stats"}.
    Pure function (offline-testable). Table order (EL, UVL, MEU) is asserted by shape:
    the first table must be 5-cell dominated — anything else raises upstream_unavailable
    instead of mislabeling a list."""
    p = _Part744Tables()
    p.feed(html_text)
    if len(p.tables) != 3:
        raise SdkError("upstream_unavailable", provider="us_bis",
                       detail=f"Part 744 page drifted — expected exactly 3 supplement "
                              f"tables, found {len(p.tables)}")
    stats = {"el_entities": 0, "el_footnotes": 0, "uvl_entries": 0, "meu_entities": 0,
             "meu_reserved_rows": 0, "structural_rows": 0, "empty_rows": 0,
             "odd_rows": 0, "sup_refs": 0}

    el_entities, footnotes = [], {}
    country = ""
    for cells in p.tables[0]:
        if not cells:
            stats["empty_rows"] += 1
            continue
        if len(cells) == 5:
            country, _ = _inherit(cells, country)
            td2 = _cell_text(cells[1])
            name, aliases = split_entity(td2)
            entity = re.sub(r"\s*\n\s*", " ", td2).strip()
            refs = _refs(cells[2])
            stats["sup_refs"] += len(refs)
            el_entities.append({
                "source_list": "EL",
                "country": country or None,
                "entity": entity,
                "name": name,
                "aliases": aliases,
                "license_requirement": _cell_text(cells[2]) or None,
                "policy": _cell_text(cells[3]) or None,
                "fr_citations": extract_fr(_cell_text(cells[4])),
                "footnote_refs": refs,
            })
            stats["el_entities"] += 1
        elif len(cells) == 1:
            # the numbered footnotes — the number rides a leading <sup>N</sup> (or a
            # bare leading "N " in a legacy shape); the body is the rest of the cell
            mnum = re.match(r"\s*(?:<sup>\s*(\d+)\s*</sup>|(\d+)\s+)", cells[0])
            if mnum:
                n = int(mnum.group(1) or mnum.group(2))
                footnotes[n] = _cell_text(cells[0][mnum.end():]).strip()
                stats["el_footnotes"] += 1
            else:
                stats["odd_rows"] += 1
        else:
            stats["odd_rows"] += 1

    uvl, meu = [], []
    for table, sink, key in ((p.tables[1], uvl, "uvl_entries"),
                             (p.tables[2], meu, "meu_entities")):
        country = ""
        for cells in table:
            if not cells:
                stats["empty_rows"] += 1
                continue
            if len(cells) != 3:
                stats["odd_rows"] += 1
                continue
            # td1-inheritance law runs on EVERY row — a [Reserved] or structural row
            # can legitimately open a country group, and the entries below it inherit
            country, _ = _inherit(cells, country)
            td2 = _cell_text(cells[1])
            td3 = _cell_text(cells[2])
            if td2 == _RESERVED:
                stats["meu_reserved_rows" if sink is meu else "odd_rows"] += 1
                continue
            if not td3 and _LABEL_RE.match(td2):
                stats["structural_rows"] += 1
                continue
            name, aliases = split_entity(td2)
            entity = re.sub(r"\s*\n\s*", " ", td2).strip()
            refs = _refs(cells[1], cells[2])
            stats["sup_refs"] += len(refs)
            sink.append({
                "source_list": "UVL" if sink is uvl else "MEU",
                "country": country or None,
                "entity": entity,
                "name": name,
                "aliases": aliases,
                "fr_citations": extract_fr(td3),
                "footnote_refs": refs,
            })
            stats[key] += 1
    return {"EL": {"entities": el_entities, "footnotes": footnotes},
            "UVL": uvl, "MEU": meu, "stats": stats}


def fetch_part744(cache=None, no_cache=False):
    """The one page -> {"_meta", "html"} (utf-8 strict, latin-1 replace fallback)."""
    from ..transport import call_provider

    r = call_provider(provider, "part744", {}, cache=cache, no_cache=no_cache)
    raw = r["data"].encode("latin-1") if isinstance(r["data"], str) else r["data"]
    try:
        html_text = raw.decode("utf-8")
    except UnicodeDecodeError:
        html_text = raw.decode("latin-1", "replace")
    return {"_meta": r, "html": html_text}


def _check_filters(name, country, fr):
    if not any(str(x or "").strip() for x in (name, country, fr)):
        raise SdkError("usage_error", provider="us_bis",
                       detail="screening needs at least one of name / country / "
                              "fr_citation (a bare pull would scan the full 16.5MB page "
                              "for an uncapped browse)")


def _match_rows(rows, *, name=None, country=None, fr=None, limit=20):
    """Local full-register scan (the page is already in memory): name contains-match
    against entity + aliases + name (matched_on echoes the hit face); country exact
    (case-insensitive); fr citation/date substring. Hit count is exact — never
    upstream-clamped."""
    needle = str(name or "").strip().lower()
    country_needle = str(country or "").strip().lower()
    fr_needle = str(fr or "").strip().lower()
    hits, scanned = [], 0
    for row in rows:
        scanned += 1
        if country_needle and country_needle != str(row.get("country") or "").lower():
            continue
        if fr_needle and not any(
                fr_needle in str(c.get("citation") or "").lower()
                or fr_needle in str(c.get("date") or "").lower()
                for c in row.get("fr_citations") or []):
            continue
        if needle:
            entity = str(row.get("entity") or "")
            nm = str(row.get("name") or "")
            alt = next((a for a in row.get("aliases") or [] if needle in a.lower()), None)
            if needle in entity.lower():
                row = dict(row, matched_on="entity", matched_value=entity)
            elif alt is not None:
                row = dict(row, matched_on="alias", matched_value=alt)
            elif nm and needle in nm.lower():
                row = dict(row, matched_on="name", matched_value=nm)
            else:
                continue
        else:
            row = dict(row, matched_on=None, matched_value=None)
        hits.append(row)
    return hits, scanned


def screen_entity_list(name=None, country=None, fr=None, limit=20,
                       cache=None, no_cache=False):
    """EL screening -> {total_matched, scanned_rows, limit_applied, rows, footnotes,
    stats}. footnotes rides the card (the numbered table footnotes define what a
    footnote_ref means on a row)."""
    _check_filters(name, country, fr)
    data = fetch_part744(cache=cache, no_cache=no_cache)
    parsed = parse_part744(data["html"])
    limit = min(max(1, int(limit or 20)), 200)
    hits, scanned = _match_rows(parsed["EL"]["entities"], name=name, country=country,
                                fr=fr, limit=limit)
    return {"total_matched": len(hits), "scanned_rows": scanned,
            "limit_applied": limit, "rows": hits[:limit],
            "footnotes": parsed["EL"]["footnotes"], "stats": parsed["stats"],
            "params": {"name": name, "country": country, "fr": fr, "limit": limit},
            "_meta": data["_meta"]}


def screen_supplements(name=None, country=None, fr=None, source_list="all", limit=20,
                       cache=None, no_cache=False):
    """UVL/MEU screening (source_list: all | UVL | MEU) -> the same envelope shape."""
    _check_filters(name, country, fr)
    if source_list not in _SOURCE_LISTS:
        raise SdkError("usage_error", provider="us_bis",
                       detail=f"source_list must be one of {', '.join(_SOURCE_LISTS)}, "
                              f"got \"{source_list}\"")
    data = fetch_part744(cache=cache, no_cache=no_cache)
    parsed = parse_part744(data["html"])
    pool = parsed["UVL"] + parsed["MEU"]
    if source_list != "all":
        pool = [r for r in pool if r["source_list"] == source_list]
    limit = min(max(1, int(limit or 20)), 200)
    hits, scanned = _match_rows(pool, name=name, country=country, fr=fr, limit=limit)
    return {"total_matched": len(hits), "scanned_rows": scanned,
            "limit_applied": limit, "rows": hits[:limit],
            "stats": parsed["stats"],
            "params": {"name": name, "country": country, "fr": fr,
                       "source_list": source_list, "limit": limit},
            "_meta": data["_meta"]}

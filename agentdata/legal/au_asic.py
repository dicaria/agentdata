# -*- coding: utf-8 -*-
"""au_asic — Australian Securities and Investments Commission, the documents index
(download.asic.gov.au/asic-nga/data/all-resources-news.json; keyless; one static file).

legal face (0.3.117 = batch E51; admitted from research booklet 791's queue, re-probed live
2026-12-18 and 2026-12-21, tmp/probe-ukau-03117/ — robots and the copyright page read first):

  * `au_asic_documents --q "cold call"` — every newsroom and regulatory document with its
    document number, type, function, dates and link; all filters are local.

THE STATIC-INDEX LAW: the site's search is a JS shell — the data behind it is one static JSON
array (6,991,360 bytes, 9,925 items on 2026-12-18; the booklet counted 9,918 on 2026-12-11). One
GET, parsed locally; the face never calls a search endpoint.

THE TEN-TYPE LAW: metaType is a closed set of ten — media release 5,706 · report 848 ·
instrument 785 · speech 647 · news item 559 · consultation paper 469 · form 277 · regulatory
guide 276 · information sheet 200 · article 158 (2026-12-18).

THE LICENCE-CLASS LAW: ASIC's copyright page names the classes anyone may reproduce verbatim
under CC BY 4.0 — "Regulatory guides … Information sheets … Reports, Consultation papers, Media
releases and other Newsroom information, Legislative instruments …, Pro forma documents, ASIC
forms, without our logo, ASIC annual reports, Short selling position reporting data … You must
acknowledge ownership of the content, e.g. '© Australian Securities & Investments Commission:
Reproduced with permission.'" — and says of the rest: "You must obtain permission from ASIC
before you reproduce any other online or offline content". Eight of the ten index types map onto
the named classes (media release, news item, report, consultation paper, regulatory guide,
information sheet, instrument, form); all four news-centre types — media release 5,706, news
item 559, speech 647, article 158 — live under /about-asic/news-centre/ (measured by URL prefix
on every row), so "other Newsroom information" arguably reaches all of them. The page does not
enumerate it, so the face takes the conservative line: the two types it does not name (speech
and article, 805 rows) carry licence permission-required and are left out unless
--include-unlicensed is given.

THE MIN-DATE LAW: the 785 legislative-instrument rows arrive from the Federal Register of
Legislation feed — publishedDate and createDate both 0001-01-01T00:00:00Z (a .NET MinValue
placeholder), all sharing ONE id, absolute legislation.gov.au URLs and no document number
(779 distinct (id, url) pairs on 2026-12-21). The face maps the placeholder to null, keys rows
by (id, url) and sorts them last.

THE FUTURE-DATE LAW: five consultation papers carry a publishedDate in the future — the closing
date stands where a publication date belongs (CS-070 and CS-074 2026-12-23, CS-075 and CS-076
2027-01-22, CS-077 2027-03-16, read 2026-12-18) — kept verbatim and flagged date_flag "future"
against the clock of the call; a published-date window compares the strings as they are.

THE DIRTY-FUNCTION LAW: metaFunction is a list of free-typed tags — 'regulation' 5,004 and
'enforcement' 3,917 clean, plus 'enforcement ' (trailing space), 'regulation~' and 'regulation,
enforcement' — normalised (lower-case, punctuation and edges stripped, comas split).

THE THIN-DESCRIPTION LAW: metaDescription is empty on 7,247 of 9,925 rows; it is never invented.
robotsNofollowNoindex rides per row (true on 3, null on the instrument feed, false on the rest).

Robots (read 2026-12-18, in full): asic.gov.au/robots.txt is `User-agent: *` + a Sitemap line =
allow all; download.asic.gov.au/robots.txt is a 404 HTML page = no rules. No Crawl-delay.
Rate: one static file — 0.2 rps / burst 1. TTL: 24 h (the index re-generates daily).
"""
import re

from ..errors import SdkError

_BASE = "https://download.asic.gov.au"
_SITE = "https://asic.gov.au"
_PATH = "/asic-nga/data/all-resources-news.json"
_TYPES = ("media release", "report", "instrument", "speech", "news item", "consultation paper",
          "form", "regulatory guide", "information sheet", "article")
_CC_TYPES = frozenset({"media release", "news item", "report", "consultation paper",
                       "regulatory guide", "information sheet", "instrument", "form"})
_FUNCTION_RE = re.compile(r"[^a-z,]+")
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_MIN_DATE = "0001-01-01"

provider = {
    "id": "au_asic",
    "baseUrl": _BASE,
    "rate": {"rps": 0.2, "burst": 1},
    "ops": {
        "index": {"path": _PATH, "ttl": 86400, "timeout": 180.0},
    },
    "ttl": {"index": 86400},
}


def _n(v):
    return None if v is None or (isinstance(v, str) and not v.strip()) else v


def _functions(values):
    """THE DIRTY-FUNCTION LAW — 'enforcement ', 'regulation~' and 'regulation, enforcement' all land"""
    out = []
    for v in values or []:
        for part in _FUNCTION_RE.sub("", str(v or "").lower()).split(","):
            part = part.strip()
            if part and part not in out:
                out.append(part)
    return out


def _date(v):
    s = str(v or "").strip()
    return None if (not s or s.startswith(_MIN_DATE)) else s


def _flag(raw):
    """THE MIN-DATE LAW + THE FUTURE-DATE LAW, read off the raw stamp"""
    from datetime import datetime, timezone
    s = str(raw or "")
    if not s or s.startswith(_MIN_DATE):
        return "min_date_placeholder"
    return "future" if s > datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") else None


def _licence(doc_type):
    return "cc-by-4.0" if doc_type in _CC_TYPES else "permission-required"


def parse_index(items):
    """the static index -> rows[] (a pure function). One row per item, keyed by (id, url)."""
    rows, seen = [], set()
    for x in items if isinstance(items, list) else []:
        if not isinstance(x, dict):
            continue
        url = str(x.get("url") or "")
        if url and not url.startswith(("http://", "https://")):
            url = _SITE + (url if url.startswith("/") else "/" + url)
        key = (x.get("id"), url)
        if key in seen:
            continue
        seen.add(key)
        typ = str(x.get("metaType") or "").strip().lower() or None
        pub_raw = str(x.get("publishedDate") or "")
        rows.append({
            "id": x.get("id"), "key": _n(x.get("key")), "name": _n(x.get("name")),
            "document_number": _n(x.get("documentNumber")),
            "type": typ, "licence": _licence(typ) if typ else None,
            "functions": _functions(x.get("metaFunction")),
            "subjects": [str(s) for s in (x.get("metaSubject") or []) if s] or None,
            "audience": [str(s) for s in (x.get("metaAudience") or []) if s] or None,
            "published_date": _date(pub_raw), "date_flag": _flag(pub_raw),
            "date_modified": _date(x.get("metaDateModified")),
            "created": _date(x.get("createDate")), "updated": _date(x.get("updateDate")),
            "url": url or None, "description": _n(x.get("metaDescription")),
            "robots_nofollow_noindex": x.get("robotsNofollowNoindex"),
        })
    # newest first on the published date; a row without one falls back to its update/create
    # stamp; the instrument feed (THE MIN-DATE LAW) lands last
    rows.sort(key=lambda r: (r["published_date"] or r["updated"] or r["created"] or "", r["id"] or 0), reverse=True)
    return rows


def _day(value, what):
    import datetime
    s = str(value or "").strip()
    if not s:
        return None
    try:
        if not _DATE_RE.fullmatch(s):
            raise ValueError(s)
        datetime.date.fromisoformat(s)
    except ValueError:
        raise SdkError("usage_error", provider="au_asic",
                       detail=f"{what} takes a calendar date as YYYY-MM-DD, got {value!r}")
    return s


def documents_raw(q=None, *, doc_type=None, function=None, published_from=None, published_to=None,
                  number=None, include_unlicensed=False, limit=20, offset=0, cache=None, no_cache=False):
    """-> {total, count, offset, limit, rows, index{items, by_type, by_licence}, params, _meta}.
    Every filter is LOCAL over the one static index (THE STATIC-INDEX LAW)."""
    from ..transport import call_provider
    types = [doc_type] if isinstance(doc_type, str) else [str(t).strip().lower() for t in (doc_type or [])]
    for t in types:
        if t not in _TYPES:
            raise SdkError("usage_error", provider="au_asic",
                           detail=f"type takes {'|'.join(_TYPES)}, got {t!r}")
    funcs = [function] if isinstance(function, str) else [str(f).strip().lower() for f in (function or [])]
    for f in funcs:
        if f not in ("regulation", "enforcement"):
            raise SdkError("usage_error", provider="au_asic",
                           detail=f"function takes regulation|enforcement, got {f!r}")
    pf, pt = _day(published_from, "published_from"), _day(published_to, "published_to")
    if pf and pt and pf > pt:
        raise SdkError("usage_error", provider="au_asic",
                       detail=f"published_from ({pf}) is after published_to ({pt})")
    try:
        lim, off = int(limit), int(offset)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="au_asic",
                       detail=f"limit must be an integer 1-500 and offset an integer >= 0, got limit={limit!r} offset={offset!r}")
    if not 1 <= lim <= 500:
        raise SdkError("usage_error", provider="au_asic", detail=f"limit must be 1-500 (a local payload wall), got {limit!r}")
    if off < 0:
        raise SdkError("usage_error", provider="au_asic", detail=f"offset must be >= 0, got {offset!r}")
    needle = str(q or "").strip().casefold() or None
    num = str(number or "").strip().casefold() or None
    r = call_provider(provider, "index", {}, cache=cache, no_cache=no_cache)
    items = r["data"]
    if not isinstance(items, list) or not items or not isinstance(items[0], dict):
        raise SdkError("upstream_unavailable", provider="au_asic",
                       detail="the ASIC documents index is not the expected JSON array of resource objects "
                              "(the file shape may have changed) — re-probe before re-pinning")
    rows = parse_index(items)
    by_type = {}
    for x in rows:
        by_type[x["type"] or "(none)"] = by_type.get(x["type"] or "(none)", 0) + 1
    by_licence = {"cc-by-4.0": sum(1 for x in rows if x["licence"] == "cc-by-4.0"),
                  "permission-required": sum(1 for x in rows if x["licence"] == "permission-required")}
    matched = []
    for x in rows:
        if not include_unlicensed and x["licence"] != "cc-by-4.0":
            continue                                    # THE LICENCE-CLASS LAW
        if types and x["type"] not in types:
            continue
        if funcs and not any(f in x["functions"] for f in funcs):
            continue
        if num and not (x["document_number"] or "").casefold().startswith(num):
            continue
        if needle and needle not in " ".join([x["name"] or "", x["description"] or "",
                                              x["document_number"] or ""]).casefold():
            continue
        d = x["published_date"]
        if (pf or pt) and not d:
            continue                                    # a window excludes undated rows
        if pf and d[:10] < pf:
            continue
        if pt and d[:10] > pt:
            continue
        matched.append(x)
    return {"total": len(matched), "count": len(matched[off:off + lim]), "offset": off, "limit": lim,
            "rows": matched[off:off + lim],
            "index": {"items": len(rows), "by_type": by_type, "by_licence": by_licence},
            "params": {"q": needle, "type": types or None, "function": funcs or None,
                       "published_from": pf, "published_to": pt, "number": num,
                       "include_unlicensed": bool(include_unlicensed), "limit": lim, "offset": off},
            "_meta": r}

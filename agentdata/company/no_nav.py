"""no_nav_arbeidsplassen — NAV Arbeidsplassen, Norway's public job board (arbeidsplassen.nav.no;
keyless; the national centralized vacancy store, terms at /vilkar-api).

company face (0.3.112 = batch E46; admitted from research booklet 787, re-probed live 2026-12-16,
tmp/probe-jobs-03112/ probe1 + probe2 + probe2c + probe2d + probe2e).

`no_nav_arbeidsplassen_jobs --q utvikler`

THE RSC-EMBEDDED LAW (booklet 787's own, re-measured): the site's search runs SERVER-SIDE and the
result rides the React Server Component stream — GET /stillinger?q=... with the `RSC: 1` header
answers 200 `text/x-component`; the op declares the header pair (extension 8b) and accept:"text",
and the face parses the flight payload locally: the line containing `"searchResult"` holds the whole
answer as one JSON object (brace-matched out of the stream), keys ads / totalAds / totalPositions /
aggregations. THIS IS AN EMBEDDED SITE LANE, not a documented JSON API — the terms page points at a
Felles datakatalog dataset description as the formal API form (not probed; the face states what it
rides and never calls it an official API).

THE FROM-PARAM LAW (probe2e, five candidates measured): the stream pages by `from` — &from=25
answers a DISJOINT page (overlap 0 with page 1) while offset= / side= / p= / startingPoint= all
answer page 1 byte-for-byte; `page` is ignored too (probe2d: overlap 25/25). The page size is a
server-fixed 25 (both measured pages answered exactly 25 ads).

THE $UNDEFINED LAW: the flight stream marks absent values as the STRING "$undefined" (keywords on
8 of 25 ads, under18) and absent text as "" — the face normalizes both to null.

THE MOVING-REGISTER LAW: q=utvikler answered totalAds 136 / totalPositions 382 (booklet 787,
2026-12-09) and 176 / 401 (2026-12-16); the RSC payload itself grew 62KB -> 359KB in a week.

THE TERMS LAW (the strongest open terms of the batch, verbatim at /vilkar-api, archived
no_vilkar.html): "Alle kan bruke tenesta. Tenesta er kostnadsfri" — everyone may use the service,
it is free of charge; forwarding/display and use for statistics and analysis are expressly granted;
the conditions: withdraw lapsed ads, update changed ones, deep-link the apply button to the source
system, and comply with personal-data law (an ad can carry contact data — the face projects the
employer's workplace locations only and never a contact-person surface; no data licence as such is
stated -> no licence key, the terms quote rides the note).

Robots (read in full, 2026-12-16, before any call): arbeidsplassen.nav.no/robots.txt is
`User-agent: *` / `Disallow:` (empty = allow all) + a Sitemap line; no Crawl-delay -> 1 rps, burst 2.
TTL: 1 hour (a live board).
"""
import json
import re

from ..errors import SdkError

_BASE = "https://arbeidsplassen.nav.no"
_PAGE_SIZE = 25         # server-fixed (both measured pages answered exactly 25 ads)
_FROM_CAP = 2000        # politeness cap (no upstream bound documented)
_Q_RE = re.compile(r"^.{0,200}$", re.S)

provider = {
    "id": "no_nav",
    "baseUrl": _BASE,
    "rate": {"rps": 1, "burst": 2},
    "ops": {
        "search": {"path": "/stillinger", "ttl": 3600, "timeout": 120.0,
                   "headers": {"RSC": "1", "Accept": "text/x-component"}, "accept": "text"},
    },
    "ttl": {},
}


def _n(v):
    """THE $UNDEFINED LAW: the flight markers "$undefined" and "" are both 'absent'."""
    if v is None or v == "$undefined" or (isinstance(v, str) and not v.strip()):
        return None
    return v


def _slice_from(from_):
    try:
        fr = int(from_)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="no_nav",
                       detail=f"from must be an integer >= 0 (a 0-based ad index, page size 25), got {from_!r}")
    if not 0 <= fr <= _FROM_CAP:
        raise SdkError("usage_error", provider="no_nav",
                       detail=f"from must be 0-{_FROM_CAP} (politeness cap; the wire parameter is `from`), got {from_!r}")
    return fr


def search_object(data):
    """The flight-payload parser: each `"searchResult"` occurrence is tried in order — the PAYLOAD
    occurrence is the one whose next brace opens a JSON object with an `ads` key; the LAST
    occurrence in the stream is a flight REFERENCE (`"ops:searchResult"` inside the chunk map,
    measured live 2026-12-16 — the reference names the segment, it is not the segment), so a
    blind last-occurrence pick parses nothing. THE STREAM LAW: the text/x-component body is not
    JSON; it is lines of `N:payload`, and the search result rides one line as one object with
    keys ads / totalAds / totalPositions / aggregations."""
    if not isinstance(data, str) or '"searchResult"' not in data:
        raise SdkError("upstream_unavailable", provider="no_nav",
                       detail="the Arbeidsplassen answer carries no searchResult flight segment "
                              "(not the expected RSC stream)")
    errors = []
    i = data.find('"searchResult"')
    while i >= 0:
        brace = data.find("{", i)
        if brace < 0:
            break
        depth, in_str, esc = 0, False, False
        for j in range(brace, len(data)):
            c = data[j]
            if in_str:
                if esc:
                    esc = False
                elif c == "\\":
                    esc = True
                elif c == '"':
                    in_str = False
            else:
                if c == '"':
                    in_str = True
                elif c == "{":
                    depth += 1
                elif c == "}":
                    depth -= 1
                    if depth == 0:
                        try:
                            obj = json.loads(data[brace:j + 1])
                        except ValueError as e:
                            errors.append(f"segment at {i}: not valid JSON ({e})")
                            obj = None
                        if isinstance(obj, dict) and isinstance(obj.get("ads"), list):
                            return obj
                        break
        i = data.find('"searchResult"', i + 1)
    raise SdkError("upstream_unavailable", provider="no_nav",
                   detail="no searchResult segment parses into the expected {ads, totalAds} document"
                          + (f" ({'; '.join(errors[:2])})" if errors else " (truncated stream?)"))


def _row(a):
    desc = a.get("description") if isinstance(a.get("description"), dict) else {}
    return {"uuid": a.get("uuid"), "title": _n(a.get("title")), "job_title": _n(a.get("jobTitle")),
            "employer": _n((a.get("employer") or {}).get("name")) if isinstance(a.get("employer"), dict) else None,
            "published": _n(a.get("published")), "application_due": _n(a.get("applicationDue")),
            "expires": _n(a.get("expires")), "status": _n(a.get("status")), "source": _n(a.get("source")),
            "reference": _n(a.get("reference")), "score": a.get("score"),
            "keywords": _n(a.get("keywords")),
            "has_superrask_soknad": bool(a.get("hasSuperraskSoknad")),
            "under_18": bool(a.get("under18")),
            "location_list": [{k: _n(loc.get(k)) for k in ("country", "county", "municipal", "city",
                                                           "postalCode", "address")}
                              for loc in (a.get("locationList") or []) if isinstance(loc, dict)],
            "search_tags": [_n(t.get("label")) for t in (a.get("searchtags") or []) if isinstance(t, dict)],
            "search_tags_ai": [_n(x) for x in (a.get("searchtagsai") or []) if _n(x) is not None],
            "categories": [{"type": _n(c.get("categoryType")), "name": _n(c.get("name"))}
                           for c in (a.get("categoryList") or []) if isinstance(c, dict)],
            "description_text": _n(desc.get("text")),
            "short_summary": _n(desc.get("shortSummary"))}


def search_raw(q=None, *, from_=0, cache=None, no_cache=False):
    """-> {total_ads, total_positions, from, page_size, count, rows, params, _meta}. The RSC lane:
    free-text search over the national board, one server-fixed 25-ad page per call, paged by
    `from` (THE FROM-PARAM LAW)."""
    from ..transport import call_provider

    term = str(q or "").strip()
    if len(term) > 200:
        raise SdkError("usage_error", provider="no_nav", detail=f"q is limited to 200 characters, got {len(term)}")
    fr = _slice_from(from_)
    params = {"q": term, "from": fr}
    r = call_provider(provider, "search", params, cache=cache, no_cache=no_cache)
    obj = search_object(r["data"])
    ads_raw = obj.get("ads")
    if not isinstance(ads_raw, list):
        raise SdkError("upstream_unavailable", provider="no_nav",
                       detail="the searchResult segment carries no ads list")
    rows = [_row(a) for a in ads_raw[:_PAGE_SIZE] if isinstance(a, dict)]
    return {"total_ads": obj.get("totalAds"), "total_positions": obj.get("totalPositions"),
            "from": fr, "page_size": _PAGE_SIZE, "count": len(rows), "rows": rows,
            "params": {"q": term or None, "from": fr}, "_meta": r}

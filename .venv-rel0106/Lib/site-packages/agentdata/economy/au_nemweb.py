"""au_nemweb — AEMO NEMweb rolling report directory (www.nemweb.com.au/Reports/CURRENT/; keyless).

economy electricity-market face (0.3.104 = batch E38; admitted from research booklet 769
energy-de-sweep, re-probed live 2026-12-09/10, tmp/probe-energy-03104/ probe6). One face: the
IIS directory listing of /Reports/CURRENT/ — without a folder the 106 report families
(TradingIS_Reports, ANCILLARY_SERVICES_REPORTS, ...), with one the files of that family
(TradingIS_Reports: 4,032 entries, five-minute PUBLIC_TRADINGIS_YYYYMMDDHHMM_*.zip reports
~700 bytes each plus a DUPLICATE subfolder). The face gives coordinates; the report bodies
(zipped MMS tables) ride the batch pipeline.

THE IIS-LISTING LAW: rows are `<date time>  <size|&lt;dir&gt;> <A HREF="/absolute/path">NAME</A>`
inside a <pre> block — uppercase HREF, absolute paths, the parent-directory link first.
Parsing is on the line shape (date, size-or-<dir>, href, name), never on lowercase `href`.
The booklet's "filenames carry no extension" is corrected: the TradingIS reports are .zip.

THE BOOKLET-CORRECTION NOTE: the listing answers 200 keyless while the site root and
robots.txt answer 403 (a Cloudflare JS challenge) — RFC 9309: a 4xx robots.txt carries no
rules; recorded here as an annotation, not as an allowance to crawl beyond this directory.

Licence: AEMO general permission (the operator runs NEMweb) — the Copyright Permissions
notice (www.aemo.com.au/privacy-and-legal-notices/copyright-permissions, captured via
Wayback 2026-11-24) states verbatim "AEMO confirms its general permission for anyone to
use AEMO Material for any purpose, but only with accurate and appropriate attribution of
the relevant AEMO Material and AEMO as its author. You do not need to obtain specific
permission to use AEMO Material in this way." The per-archive disclaimer.htm on this host
(the MMSDM monthly folders) still reads "personal use only ... express consent" — the older
text the general permission was published to authorise.
No published quota -> 0.5 rps; the CURRENT tree rolls every five minutes -> TTL 300s.
"""
import re

from ..errors import SdkError

ATTRIBUTION = "Australian Energy Market Operator (AEMO) — NEMweb reports"
_LIMIT_CAP = 500  # a local slice cap (TradingIS_Reports alone lists ~4,000 entries)
_FOLDER_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]*$")
_ROW_RE = re.compile(
    r"([A-Za-z]+,\s+[A-Za-z]+\s+\d{1,2},\s+\d{4}\s+\d{2}:\d{2}\s+(?:AM|PM))\s+"  # "Monday, April 27, 2026 05:47 PM"
    r"(&lt;dir&gt;|\d+)\s*<A\s+HREF=\"([^\"]+)\"[^>]*>([^<]*)</A>", re.I)

provider = {
    "id": "au_nemweb",
    "baseUrl": "https://www.nemweb.com.au",
    "rate": {"rps": 0.5, "burst": 2},
    "ops": {
        "current": {"path": "/Reports/CURRENT/", "accept": "text", "ttl": 300, "timeout": 60.0},
        "folder": {"path": "/Reports/CURRENT/{folder}/", "accept": "text", "path_safe": "-_.",
                   "notFound": [404], "ttl": 300, "timeout": 90.0},
    },
    "ttl": {},
}


def _parse_listing(html, base):
    rows = []
    for modified, size, href, name in _ROW_RE.findall(html or ""):
        if "[To Parent Directory]" in name:
            continue
        is_dir = size.lower() == "&lt;dir&gt;"
        rows.append({"name": name.strip(), "href": base + href if href.startswith("/") else href,
                     "is_dir": is_dir, "size_bytes": None if is_dir else int(size),
                     "modified": re.sub(r"\s+", " ", modified).strip()})
    return rows


def current_raw(folder=None, *, limit=50, offset=0, cache=None, no_cache=False):
    """→ {folder, total, count, offset, limit_applied, licence, attribution, rows[], params,
    _meta}. The /Reports/CURRENT/ directory: without `folder` the 106 report families; with
    one (a single path segment, e.g. TradingIS_Reports) that family's entries. rows =
    {name, href, is_dir, size_bytes, modified} in upstream order, sliced locally."""
    from ..transport import call_provider

    f = str(folder or "").strip().strip("/")
    if f and not _FOLDER_RE.match(f):
        raise SdkError("usage_error", provider="au_nemweb",
                       detail=f"folder must be a single path segment under /Reports/CURRENT/ "
                              f"(letters, digits, '_', '.', '-'), e.g. TradingIS_Reports — got {folder!r}; "
                              f"list the families with a call without a folder")
    try:
        lim, off = int(limit), int(offset)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="au_nemweb",
                       detail=f"limit must be an integer 1-{_LIMIT_CAP} and offset an integer >= 0, "
                              f"got limit={limit!r} offset={offset!r}")
    if not 1 <= lim <= _LIMIT_CAP:
        raise SdkError("usage_error", provider="au_nemweb",
                       detail=f"limit must be 1-{_LIMIT_CAP} (a local slice — limit/offset never ride "
                              f"the wire), got {limit!r}")
    if off < 0:
        raise SdkError("usage_error", provider="au_nemweb",
                       detail=f"offset must be >= 0 (a local slice offset), got {offset!r}")

    if f:
        params = {"folder": f}
        r = call_provider(provider, "folder", params, cache=cache, no_cache=no_cache)
    else:
        params = {}
        r = call_provider(provider, "current", params, cache=cache, no_cache=no_cache)
    rows = _parse_listing(r["data"] if isinstance(r["data"], str) else "", provider["baseUrl"])
    if not rows and "[To Parent Directory]" not in (r["data"] if isinstance(r["data"], str) else ""):
        raise SdkError("upstream_unavailable", provider="au_nemweb",
                       detail="NEMweb answered a page that is not an IIS directory listing "
                              "(no rows and no parent-directory link — a challenge or error page)")
    return {"folder": f or None, "total": len(rows), "count": len(rows[off:off + lim]),
            "offset": off, "limit_applied": lim,
            "licence": "AEMO general permission (attribution)", "attribution": ATTRIBUTION,
            "rows": rows[off:off + lim], "params": params, "_meta": r}

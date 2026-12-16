"""se_riksdagen — the Swedish Riksdag open-data API (data.riksdagen.se; keyless).

legal legislation face (0.3.110 = batch E44; admitted from research booklet 774
legal-sweep, re-probed live 2026-12-15, tmp/probe-legal-03110/ probe1/2/3).

THE TWO-LANE LAW: /dokumentlista/ is the LIST lane (SFS entries, 20 per page server-side,
581 pages at the 11,611-entry count measured 2026-12-15) and /dokumentstatus/{dok_id} is the
CARD lane (a flat dokumentstatus document — 6,821 B as JSON, 6,607 B as XML, for sfs-2026-2158:
every child of <dokument> rides the card verbatim, the law's whole text and html included;
absent children stay null).
THE TWO-SHAPE LAW (an ACCEPT LAW; found by the live check through the SDK on 2026-12-15 —
the bare-URL probes had seen XML only): the card lane negotiates on Accept and answers JSON
under application/json (the SDK's transport default, declared on the op so it does not depend
on that default) and XML without it. Both are read into one card: a scalar child verbatim
('' -> null, CRLF folded to LF — the XML parser does it by spec, the JSON branch matches it), a
nested child as the structure the upstream sent ({"avdelning": ["dokument"]}).
The list rows are projected (60 upstream keys -> the nine that matter: dok_id / beteckning /
titel / datum / organ / status / publicerad / url_html / url_text).
THE ABSENT-FIELD LAW: an absent list field arrives as JSON null or as '' (565 of the 1,200
field values on a measured page were '') — both normalize to null in the rows.
THE LOCAL-FILTER CONTRACT: --q is a local filter over the fetched page, so the envelope
carries total (the upstream's hit count), scanned_rows (the page's rows) and total_matched
(the rows left after --q) — never a local count dressed up as the upstream's.

THE SOK-SERVER-SIDE LAW: `sok=` is the upstream's own full-text filter (sok=skatte answered
1,463 hits live) — it rides the wire; `titel=` is a 500 wall (an HTML Serverfel page, never
sent). `--page` is the upstream's own paging (1-based, @nasta_sida names the next page).
Everything else — the local `--q` over the fetched page and the --limit / --offset slice —
is local, and the envelope says so.

THE EGRESS-WINDOW NOTE: data.riksdagen.se intermittently resets connections from some
egresses (RemoteDisconnected windows observed 2026-12-15, opening and closing within
minutes; robots.txt is a 404 HTML shell = no rules). The transport's retry band already
covers the reset; a stubborn window answers upstream_unavailable honestly.

Licence: the Riksdagen open-data page, verbatim — "Öppna data får användas fritt utan
avgifter eller licenser. Ange dock alltid Sveriges riksdag som källa." (may be used freely
without fees or licences; always state Sveriges riksdag as the source) — free reuse WITH the
source stated, so the row carries free-with-attribution.
Rate: no published quota -> 0.5 rps. TTL: list 1h (the corpus rolls), card 7d (enacted law
texts are frozen history).
"""

import re
import xml.etree.ElementTree as ET

from ..errors import SdkError

_BASE = "https://data.riksdagen.se"
_LIMIT_CAP = 500

provider = {
    "id": "se_riksdagen",
    "baseUrl": _BASE,
    "rate": {"rps": 0.5, "burst": 2},
    "ops": {
        "lista": {"path": "/dokumentlista/", "accept": "text", "ttl": 3600, "timeout": 90.0},
        "status": {"path": "/dokumentstatus/{dok_id}", "accept": "text", "notFound": [404],
                   "headers": {"Accept": "application/json"}, "ttl": 7 * 86400, "timeout": 60.0},
    },
    "ttl": {},
}


def _slice(limit, offset):
    try:
        lim, off = int(limit), int(offset)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="se_riksdagen",
                       detail=f"limit must be an integer 1-{_LIMIT_CAP} and offset an integer >= 0, "
                              f"got limit={limit!r} offset={offset!r}")
    if not 1 <= lim <= _LIMIT_CAP:
        raise SdkError("usage_error", provider="se_riksdagen",
                       detail=f"limit must be 1-{_LIMIT_CAP} (a local slice over the fetched page — "
                              f"the upstream serves 20 rows per page), got {limit!r}")
    if off < 0:
        raise SdkError("usage_error", provider="se_riksdagen", detail="offset must be >= 0")
    return lim, off


def _n(v):
    """Absent list fields arrive as JSON null OR as an empty string ('' on 565 of the 1,200
    field values of a measured 20-row page, null on 100) — both normalize to null so the rows
    never mix '' and None (the raw bodies carry real nulls; no stringified "None" here)."""
    if v is None:
        return None
    s = str(v).strip()
    return s or None


def _absolutize(u):
    u = _n(u)
    if not u:
        return None
    if u.startswith("http"):
        return u
    if u.startswith("//"):
        return "https:" + u
    return _BASE + (u if u.startswith("/") else "/" + u)


def _row(r):
    return {"dok_id": _n(r.get("dok_id")), "beteckning": _n(r.get("beteckning")),
            "titel": _n(r.get("titel")), "datum": _n(r.get("datum")), "organ": _n(r.get("organ")),
            "status": _n(r.get("status")), "publicerad": _n(r.get("publicerad")),
            "url_html": _absolutize(r.get("dokument_url_html")),
            "url_text": _absolutize(r.get("dokument_url_text"))}


def _parse_lista(text):
    import json
    try:
        doc = json.loads(text)
    except ValueError as e:
        raise SdkError("upstream_unavailable", provider="se_riksdagen",
                       detail=f"the riksdagen list answer is not JSON: {e} (head {str(text)[:120]!r})")
    lista = doc.get("dokumentlista") if isinstance(doc, dict) else None
    if not isinstance(lista, dict):
        raise SdkError("upstream_unavailable", provider="se_riksdagen",
                       detail=f"the riksdagen answer is not a dokumentlista (head {str(text)[:120]!r})")
    meta = {k: v for k, v in lista.items() if k.startswith("@")}
    rows = lista.get("dokument") or []
    if isinstance(rows, dict):
        rows = [rows]
    return meta, rows


def _xml_card(dok):
    """The flat <dokument> element as a card: a child without children is its text ('' -> null),
    a child with children is {child tag: [texts]} — the same shape the JSON answer gives."""
    out = {}
    for c in dok:
        kids = list(c)
        out[c.tag] = _n(c.text) if not kids else {
            k.tag: [x for x in (_n("".join(g.itertext())) for g in kids if g.tag == k.tag) if x]
            for k in kids}
    return out


def _parse_status(text):
    """THE TWO-SHAPE LAW: the card lane negotiates on Accept — JSON under application/json
    (declared on the op; the SDK's default) and XML without it. Both are read into one card."""
    s = text.lstrip() if isinstance(text, str) else (text.decode("utf-8", "replace").lstrip() if isinstance(text, bytes) else "")
    if s[:1] == "{":
        import json
        try:
            doc = json.loads(s)
        except ValueError as e:
            raise SdkError("upstream_unavailable", provider="se_riksdagen",
                           detail=f"the riksdagen card answer is not JSON: {e} (head {s[:120]!r})")
        ds = doc.get("dokumentstatus") if isinstance(doc, dict) else None
        dok = ds.get("dokument") if isinstance(ds, dict) else None
        if not isinstance(dok, dict):
            raise SdkError("upstream_unavailable", provider="se_riksdagen",
                           detail=f"the riksdagen card answer carries no dokumentstatus.dokument "
                                  f"(head {s[:120]!r})")
        # line endings: the XML parser folds CRLF to LF by spec (XML 1.0 §2.11); the JSON branch
        # does the same so both shapes yield ONE card (the raw JSON carries CRLF in text/html)
        return {k: (_n(v.replace("\r\n", "\n")) if isinstance(v, str) else v) for k, v in dok.items()}
    try:
        root = ET.fromstring(text if isinstance(text, bytes) else text.encode("utf-8"))
    except ET.ParseError as e:
        raise SdkError("upstream_unavailable", provider="se_riksdagen",
                       detail=f"the riksdagen card answer is neither JSON nor parseable XML: {e} "
                              f"(head {s[:120]!r})")
    if root.tag != "dokumentstatus":
        raise SdkError("upstream_unavailable", provider="se_riksdagen",
                       detail=f"unexpected root element {root.tag!r} (expected dokumentstatus)")
    dok = root.find("dokument")
    if dok is None:
        raise SdkError("upstream_unavailable", provider="se_riksdagen",
                       detail="the dokumentstatus answer carries no dokument element")
    return _xml_card(dok)


def sfs_raw(sok=None, page=None, q=None, *, dok_id=None, limit=20, offset=0,
            cache=None, no_cache=False):
    """→ list lane {total, page, pages, scanned_rows, total_matched, count, offset,
    limit_applied, rows, params, upstream, _meta} / card lane {dok_id, card, params, _meta}.
    THE TWO-LANE LAW: --id answers the single SFS card (/dokumentstatus/{dok_id} — the flat
    <dokumentstatus> XML verbatim); without it the face is the list lane (20 rows per page
    server-side). THE SOK-SERVER-SIDE LAW: --sok is the upstream's own full-text filter and
    rides the wire (`titel=` is a 500 wall, never sent); --page is the upstream's own 1-based
    paging; the local `--q` over the fetched page (titles, ids, numbers) and the --limit /
    --offset slice run on this machine — THE LOCAL-FILTER CONTRACT: total is the upstream's
    hit count, scanned_rows the page's rows, total_matched the rows left after --q.
    THE LEAN-DEFAULT LAW: list rows carry the nine fields that matter (dok_id / beteckning /
    titel / datum / organ / status / publicerad / url_html / url_text); the card lane carries
    every flat child of <dokument> verbatim."""
    from ..transport import call_provider

    lim, off = _slice(limit, offset)
    dv = str(dok_id or "").strip().lower()
    if dv and not re.fullmatch(r"[a-z0-9\-]+", dv):
        raise SdkError("usage_error", provider="se_riksdagen",
                       detail=f"--id takes the dok_id from a list row (e.g. sfs-2026-2158), "
                              f"got {dok_id!r}")
    sk = str(sok or "").strip()
    pg = None
    if page is not None:
        try:
            pg = int(page)
        except (TypeError, ValueError):
            raise SdkError("usage_error", provider="se_riksdagen",
                           detail=f"page must be an integer >= 1, got {page!r}")
        if pg < 1:
            raise SdkError("usage_error", provider="se_riksdagen", detail="page must be >= 1")
    qv = str(q or "").strip().lower()

    if dv:  # the card lane
        r = call_provider(provider, "status", {"dok_id": dv}, cache=cache, no_cache=no_cache)
        card = _parse_status(r["data"] if isinstance(r["data"], str) else "")
        card["url_status"] = f"{_BASE}/dokumentstatus/{dv}"
        return {"dok_id": dv, "card": card, "params": {"id": dv}, "_meta": r}

    params = {"doktyp": "sfs", "utformat": "json"}
    if sk:
        params["sok"] = sk
    if pg is not None:
        params["p"] = pg
    r = call_provider(provider, "lista", params, cache=cache, no_cache=no_cache)
    meta, records = _parse_lista(r["data"] if isinstance(r["data"], str) else "")
    rows = [_row(x) for x in records]
    scanned = len(rows)
    if qv:
        rows = [x for x in rows
                if any(qv in (x[k] or "").lower()
                       for k in ("titel", "dok_id", "beteckning"))]
    sliced = rows[off:off + lim]
    pages = int(meta.get("@sidor") or 0) or None
    echo = {"limit": lim, "offset": off}
    if sk:
        echo["sok"] = sk
    if qv:
        echo["q"] = qv
    return {"total": int(meta.get("@traffar") or scanned), "page": int(meta.get("@sida") or pg or 1),
            "pages": pages, "scanned_rows": scanned, "total_matched": len(rows),
            "count": len(sliced), "offset": off, "limit_applied": lim, "rows": sliced,
            "params": echo, "upstream": {"doktyp": "sfs", "utformat": "json", "page": pg},
            "_meta": r}

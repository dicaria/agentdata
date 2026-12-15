"""cccs — the Canadian Centre for Cyber Security alerts & advisories (www.cyber.gc.ca; keyless).

security national-CERT face (0.3.109 = batch E43; admitted from research booklet 779
security-sweep, re-probed live 2026-12-14, tmp/probe-security-03109/ probe1/2/5/6/7/10).

THE API-IN-BAND LAW: the Angular app's own TransferState island
(<script id="serverApp-state" type="application/json"> in the SSR HTML) names the endpoint the
site itself calls — GET /api/cccs/threats/v1/get?lang=en&content_type=cccs_threat — and that
endpoint answers keyless 200 (18,719,728 B live 2026-12-14, 6,623 records). The face rides the
operator's own public API lane, not page scraping; the 22MB SSR page (booklet 779's door) is
never pulled.

THE ONE-PAYLOAD LAW: the whole archive rides one call — 6,623 records back to 2016 (AV 6,411 /
AL 206 / IN 4 serial prefixes live; two records carry a mangled serial) — so every filter is a
LOCAL post-filter and --limit/--offset a local slice; total counts the filtered rows,
catalogue_count the universe.

THE STRINGIFIED-NULL LAW: missing fields arrive as the STRING "None" (the upstream serialises
Python nulls verbatim) — the SDK normalises them to null; never compare a row field to the
text "None".

THE TYPE-TAXONOMY LAW: alert_type is an id into the operator's own taxonomy endpoint
(/api/cccs/taxonomy/v1/get?lang=en&vocabulary=cccs_alert_type — 396 Advisory / 397 Alert /
398 Control system advisory, fetched live 2026-12-14); the id map is baked here with the
distribution recorded (5,042 / 206 / 1,345 / 30 null live) and --type filters on the LABEL
(case-insensitive exact).

THE BILINGUAL-BODY NOTE: the body HTML carries the English advisory followed by the French one
(the upstream's own "<!-- ... END ADVISORY -English- ... -->" comment marks the seam) — the
derived text stops at that seam, so a row's excerpt/text is the English advisory, never the
French echo. THE LEAN-DEFAULT LAW: rows carry the lead (excerpt); full=True adds the English
section text and the verbatim markup.

THE MODERATION NOTE: rows carry moderation_state (5,872 published / 751 archived live);
--state filters on it locally. 30 records carry no alert_type (type null).

Robots (2026-12-14): www.cyber.gc.ca/robots.txt answers 404 with an HTML app-shell body =
no robots file, no rules (judged by the body).
Licence: readable but restrictive — canada.ca/transparency/terms verbatim: "you may
reproduce the materials in whole or in part for non-commercial purposes, and in any format,
without charge or further permission" under the due-diligence / accuracy / source-indication
conditions, while commercial reproduction requires prior written permission. The registry carries the clause as
a licence NOTE without a licence key (the key vocabulary's free-with-attribution would
overstate it — a non-commercial term is not free-with-attribution).
Rate: no published quota -> 0.5 rps; the archive mutates on publish -> TTL 12h.
"""
import json
import re

from ..errors import SdkError
from ._feed import excerpt, html_to_text

_BASE = "https://www.cyber.gc.ca"
_THREATS_URL = (_BASE + "/api/cccs/threats/v1/get?lang=en&content_type=cccs_threat")
# the operator taxonomy (/api/cccs/taxonomy/v1/get?lang=en&vocabulary=cccs_alert_type, live 2026-12-14)
_TYPE_LABELS = {396: "Advisory", 397: "Alert", 398: "Control system advisory"}
_TYPES = tuple(sorted(_TYPE_LABELS.values()))
_STATES = ("published", "archived")
_EN_SEAM = re.compile(r"<!--[-*!\s]*(?:\*\*\*)?END ADVISORY\s*-?\s*English", re.I)
_LIMIT_CAP = 500

provider = {
    "id": "cccs",
    "baseUrl": _BASE,
    "rate": {"rps": 0.5, "burst": 2},
    "ops": {
        "threats": {"path": _THREATS_URL, "accept": "text", "timeout": 300.0},
    },
    "ttl": {"threats": 12 * 3600},
}


def _norm(v):
    """THE STRINGIFIED-NULL LAW: the upstream serialises Python nulls as the string \"None\"."""
    if v is None or (isinstance(v, str) and v.strip() in ("", "None")):
        return None
    return v


def _en_section(html):
    """The English advisory: the body up to the upstream's own END ADVISORY -English- seam."""
    if not html:
        return None
    m = _EN_SEAM.search(html)
    return html[:m.start()] if m else html


def _parse(text):
    try:
        doc = json.loads(text)
    except ValueError as e:
        raise SdkError("upstream_unavailable", provider="cccs",
                       detail=f"the CCCS threats answer is not JSON: {e} (head {str(text)[:120]!r})")
    if isinstance(doc, dict) and doc.get("ERROR"):
        raise SdkError("upstream_unavailable", provider="cccs",
                       detail=f"the CCCS threats answer flags ERROR (head {str(text)[:160]!r})")
    rows = doc.get("response") if isinstance(doc, dict) else None
    if not isinstance(rows, list) or not rows or not isinstance(rows[0], dict) or "nid" not in rows[0]:
        raise SdkError("upstream_unavailable", provider="cccs",
                       detail="the CCCS threats answer is not the records array "
                              f"(head {str(text)[:120]!r})")
    return rows


def _row(r, *, full):
    html = None
    if isinstance(r.get("body"), list) and r["body"]:
        html = str(r["body"][0])
    en = _en_section(html) if html else None
    text = html_to_text(en if full else (en or "")[:2000]) if en else None
    at = r.get("alert_type")
    row = {"serial_number": _norm(r.get("serial_number")), "title": _norm(r.get("title")),
           "type": _TYPE_LABELS.get(at) if isinstance(at, int) else None,
           "lang": _norm(r.get("lang")) or None,
           "date_created": _norm(r.get("date_created")), "date_modified": _norm(r.get("date_modified")),
           "date_modified_ts": _norm(r.get("date_modified_ts")),
           "moderation_state": _norm(r.get("moderation_state")),
           "url": (_BASE + str(r.get("url") or "")) if r.get("url") else None,
           "excerpt": excerpt(text, 320)}
    if full:
        # the whole English section (a 2KB head is not enough for the full read)
        text = html_to_text(en)
        row["text"] = text
        row["html"] = en
        row["excerpt"] = excerpt(text, 320)
    return row


def alerts_raw(serial=None, cccs_type=None, state=None, q=None, *, full=False, limit=50, offset=0,
               cache=None, no_cache=False):
    """→ {total, count, catalogue_count, rows, params, _meta}. The Cyber Centre archive
    (6,623 records live 2026-12-14, one payload). serial = a LOCAL exact match on the record id
    (case-insensitive, e.g. AV23-413 / AL26-031 / TA16-091A); cccs_type = the LOCAL label
    filter (Advisory | Alert | Control system advisory — the taxonomy map above); state =
    published | archived (LOCAL); q = a LOCAL substring over serial + title + excerpt;
    --limit/--offset slice locally. THE LEAN-DEFAULT LAW: rows carry the lead (excerpt) of the
    English advisory; full=True adds its whole text and markup."""
    from ..transport import call_provider

    try:
        lim, off = int(limit), int(offset)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="cccs",
                       detail=f"limit must be an integer 1-{_LIMIT_CAP} and offset an integer >= 0, "
                              f"got limit={limit!r} offset={offset!r}")
    if not 1 <= lim <= _LIMIT_CAP:
        raise SdkError("usage_error", provider="cccs",
                       detail=f"limit must be 1-{_LIMIT_CAP} (a local slice over one fixed payload), "
                              f"got {limit!r}")
    if off < 0:
        raise SdkError("usage_error", provider="cccs", detail="offset must be >= 0")
    sv = str(serial or "").strip()
    if sv and not re.fullmatch(r"[A-Za-z]{1,2}\d{2}-\d{2,4}[A-Z]?", sv):
        raise SdkError("usage_error", provider="cccs",
                       detail=f"serial takes the Cyber Centre record id (e.g. AV23-413, AL26-031, "
                              f"TA16-091A), got {serial!r}")
    tv = str(cccs_type or "").strip().lower()
    if tv and tv not in [t.lower() for t in _TYPES]:
        raise SdkError("usage_error", provider="cccs",
                       detail=f"type must be one of {list(_TYPES)} (the operator's taxonomy labels, "
                              f"walled locally), got {cccs_type!r}")
    st = str(state or "").strip().lower()
    if st and st not in _STATES:
        raise SdkError("usage_error", provider="cccs",
                       detail=f"state must be one of {list(_STATES)}, got {state!r}")
    qv = str(q or "").strip().lower()
    r = call_provider(provider, "threats", {}, cache=cache, no_cache=no_cache)
    records = _parse(r["data"] if isinstance(r["data"], str) else "")
    catalogue_count = len(records)
    kept = []
    for rec in records:
        row = _row(rec, full=full)
        if sv and (row["serial_number"] or "").upper() != sv.upper():
            continue
        if tv and (row["type"] or "").lower() != tv:
            continue
        if st and row["moderation_state"] != st:
            continue
        if qv:
            hay = " ".join(str(row.get(k) or "") for k in ("serial_number", "title", "excerpt")).lower()
            if qv not in hay:
                continue
        kept.append(row)
    rows = kept[off:off + lim]
    return {"total": len(kept), "count": len(rows), "catalogue_count": catalogue_count,
            "rows": rows, "params": {k: v for k, v in (("serial", sv or None), ("type", tv or None),
                                                       ("state", st or None), ("q", qv or None)) if v},
            "_meta": r}

"""us_ra — U.S. Department of Labor Office of Apprenticeship: the Registered Apprenticeship sponsor
register (keyless).

training face (born 0.3.123 = batch E57 under company; moved to the training domain at its 0.3.124 founding,
batch E58; the apprenticeship and qualification-register batch; probes tmp/probe-e57/).

`us_ra_sponsors --state TX --type "Business"` / `us_ra_sponsors --q "electric"`

THE PAGE-IS-THE-INDEX LAW (probed 2026-12-24): the sponsor list is the one CSV the Partner Finder
page (www.apprenticeship.gov/partner-finder) links —
https://www.apprenticeship.gov/sites/default/files/wps/oa_partner_sponsors.csv (7.0 MB, rebuilt
daily: Last-Modified 2026-12-23 on the probe day). There is no paged API and the data page is a
set of dashboards; the flat file is the whole register.

THE WHOLE-FILE LAW: the CSV is fetched whole (55,676 rows x 12 columns on 2026-12-24), cached
24 hours, parsed with the standard library only. The host resets connections mid-download (two of
three probe attempts died with ConnectionReset) — the op carries four retries and a long timeout.

THE PII RED LINE: three columns of the source are a named individual's contact details — CONTACT
PERSON, EMAIL, PHONE. They are NEVER projected: not by default, not by --fields; the result
carries withheld_columns so the omission is stated, not silent (the wa_doh birthyear precedent).

THE VERBATIM LAW: the publisher's column names folded to snake case; values as found — including
the leading tab/space on some organisation names and the occasional row whose columns are shifted
(a source defect, not something the face repairs). state filters on the STATE column exactly
(case-insensitive); type on ORGANIZATION TYPE exactly; q is a lowercase substring over the
projected columns.

Licence: public-domain — the same DOL copyright statement archived for us_oflc ("materials
created by the federal government are generally part of the public domain and may be used,
reproduced and distributed without permission"; not to be used in a manner implying DOL
affiliation or endorsement). apprenticeship.gov is the Office of Apprenticeship's own site.
"""
import csv
import io
import re

from ..errors import SdkError

_COLUMNS = ("organization_name", "organization_type", "organization_url", "address", "city", "state",
            "zip", "county", "registered_date")
_WITHHELD = ("contact_person", "email", "phone")
_LIMIT_CAP = 2000

provider = {
    "id": "us_ra",
    "baseUrl": "https://www.apprenticeship.gov",
    "rate": {"rps": 0.5, "burst": 2},
    "ops": {
        # THE WHOLE-FILE LAW: a 7 MB file on a host that resets mid-download — retries and a long timeout
        "sponsors": {"path": "/sites/default/files/wps/oa_partner_sponsors.csv", "notFound": [404],
                     "ttl": 24 * 3600, "timeout": 900.0, "retries": 4, "accept": "bytes",
                     "headers": {"Accept": "*/*"}},
    },
    "ttl": {},
}


def _snake(name):
    s = re.sub(r"(?<=[a-z])(?=[A-Z])", "_", str(name))
    return re.sub(r"[^A-Za-z0-9]+", "_", s).strip("_").lower() or "col"


def _window(limit, offset):
    try:
        lim, off = int(limit), int(offset)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="us_ra", detail="limit and offset must be integers")
    if not 1 <= lim <= _LIMIT_CAP:
        raise SdkError("usage_error", provider="us_ra", detail=f"limit must be 1-{_LIMIT_CAP}, got {lim}")
    if off < 0:
        raise SdkError("usage_error", provider="us_ra", detail="offset must be >= 0")
    return lim, off


def sponsors_raw(*, state=None, type=None, q=None, limit=20, offset=0, cache=None, no_cache=False) -> dict:
    """-> {count, matched_total, rows_total, columns, withheld_columns, rows[], params, _meta}.
    THE PII RED LINE: contact_person / email / phone are withheld from every row and named in
    withheld_columns. state and type filter exactly (case-insensitive); q is a lowercase substring
    over the projected columns."""
    from ..transport import call_provider

    lim, off = _window(limit, offset)
    r = call_provider(provider, "sponsors", {}, cache=cache, no_cache=no_cache)
    body = r["data"]
    if isinstance(body, str):
        body = body.encode("latin-1")
    text = bytes(body).decode("utf-8-sig", "replace")
    reader = csv.reader(io.StringIO(text, newline=""))
    header = [_snake(h) for h in next(reader)]
    idx = {h: i for i, h in enumerate(header)}
    for need in _COLUMNS:
        if need not in idx:
            raise SdkError("upstream_unavailable", provider="us_ra",
                           detail=f"the sponsors file no longer carries a {need!r} column (shape drift)")
    st = str(state).strip().upper() if state not in (None, "") else None
    ty = str(type).strip().lower() if type not in (None, "") else None
    ql = str(q).strip().lower() if q not in (None, "") else None
    out, matched, total = [], 0, 0
    for row in reader:
        if not row or all(c == "" for c in row):
            continue
        total += 1
        get = lambda h: (row[idx[h]] if idx[h] < len(row) else "") or None   # noqa: E731
        if st and (get("state") or "").strip().upper() != st:
            continue
        if ty and (get("organization_type") or "").strip().lower() != ty:
            continue
        rec = {h: get(h) for h in _COLUMNS}
        if ql and not any(ql in (v or "").lower() for v in rec.values()):
            continue
        matched += 1
        if off < matched <= off + lim:
            out.append(rec)
    return {"count": len(out), "matched_total": matched, "rows_total": total,
            "columns": header, "withheld_columns": list(_WITHHELD), "rows": out,
            "params": {"state": st, "type": ty, "q": ql, "limit": lim, "offset": off}, "_meta": r}

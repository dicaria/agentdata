"""gb_ofqual — Ofqual, the Register of Regulated Qualifications (England and Northern Ireland;
keyless).

training faces (born 0.3.123 = batch E57 under company; moved to the training domain at its 0.3.124 founding,
batch E58; the apprenticeship and qualification-register batch; probes tmp/probe-e57/).

`gb_ofqual_organisations --status Recognised`
`gb_ofqual_qualifications --org RN5133 --level "Level 3"` / `gb_ofqual_qualifications --apprenticeship`
`gb_ofqual_units --level "Level 3" --live --q "health" --text` / `gb_ofqual_qualification_units --qn 100/0001/X`

THE DOWNLOADS-ARE-THE-REGISTER LAW (probed 2026-12-24): GOV.UK's "Find a regulated
qualification" page (www.gov.uk/find-a-regulated-qualification) publishes the whole register as
flat files on Ofqual's download host —
https://downloads.find-a-qualification.services.ofqual.gov.uk/extracts/ : Organisations.csv (101 KB,
352 awarding organisations x 19 columns), Qualifications.csv (24 MB, 53,448 qualifications x 36
columns), QualificationUnits.csv (28 MB), Units.csv (109 MB) and FullRegister.zip (32 MB); every
file was rebuilt at 02:21 on the probe day. This provider wraps four of the five (organisations,
qualifications and — since 0.3.125 batch E59 — the two unit tables; probes tmp/probe-e59/:
Units.csv 116,256,904 bytes / 305,132 rows / Learning Outcomes bounded at 4000 chars, mean 185,
35% empty; QualificationUnits.csv 27,729,505 bytes / 816,544 rows = every unit x every
qualification that references it). FullRegister.zip stays unwrapped (a superset of the four).

THE BLOB-IS-NOT-A-SITE NOTE: the download host is Azure Blob Storage — its robots.txt answers a
storage-layer 400 (OutOfRangeInput), not a robots policy. The files are public links on a GOV.UK
page whose `*` robots group forbids nothing but print and search views.

THE PROJECTION LAW: the publisher's column names folded to snake case (Qualification Number ->
qualification_number, Owner Organisation Recognition Number -> owner_organisation_recognition_number
…). The qualifications default projection is the 20-column identity-and-status core; --fields
takes any subset of the 36; the organisations file projects whole (19 columns). Values verbatim —
dates as the publisher writes them (2020-11-01 00:00:00.0000000), "None" for an absent sub-level.

Licence: free-with-attribution — the GOV.UK page footer carries the Open Government Licence
statement in band ("All content is available under the Open Government Licence v3.0, except where
otherwise stated © Crown copyright").
"""
import csv
import io
import re

from ..errors import SdkError

_BASE = "https://downloads.find-a-qualification.services.ofqual.gov.uk"
_LIMIT_CAP = 1000
_CORE = ("Qualification Number", "Qualification Title", "Owner Organisation Recognition Number",
         "Owner Organisation Name", "Qualification Level", "EQF Level", "Qualification Type", "Total Credits",
         "Qualification SSA", "Qualification Status", "Regulation Start Date", "Operational Start Date",
         "Operational End Date", "Certification End Date", "Total Qualification Time", "Guided Learning Hours",
         "Offered In England", "Offered In Northern Ireland", "Apprenticeship Standard Reference Number",
         "Apprenticeship Standard Title")

provider = {
    "id": "gb_ofqual",
    "baseUrl": _BASE,
    "rate": {"rps": 0.5, "burst": 2},
    "ops": {
        # extension-9 bytes channel; an honest `*/*` (the blobs are application/octet-stream)
        "organisations": {"path": "/extracts/Organisations.csv", "notFound": [404], "ttl": 7 * 24 * 3600,
                          "timeout": 180.0, "accept": "bytes", "headers": {"Accept": "*/*"}},
        "qualifications": {"path": "/extracts/Qualifications.csv", "notFound": [404], "ttl": 7 * 24 * 3600,
                           "timeout": 600.0, "accept": "bytes", "headers": {"Accept": "*/*"}},
        # 0.3.125 E59: the unit tables (same nightly rebuild; the register's teaching granularity
        # and the qualification<->unit join). Streaming single-pass on the face side — the 111 MB
        # Units.csv is never materialised as 305k row objects (the Scorecard streaming law).
        "units": {"path": "/extracts/Units.csv", "notFound": [404], "ttl": 7 * 24 * 3600,
                  "timeout": 600.0, "accept": "bytes", "headers": {"Accept": "*/*"}},
        "qualification_units": {"path": "/extracts/QualificationUnits.csv", "notFound": [404],
                                "ttl": 7 * 24 * 3600, "timeout": 300.0, "accept": "bytes",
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
        raise SdkError("usage_error", provider="gb_ofqual", detail="limit and offset must be integers")
    if not 1 <= lim <= _LIMIT_CAP:
        raise SdkError("usage_error", provider="gb_ofqual", detail=f"limit must be 1-{_LIMIT_CAP}, got {lim}")
    if off < 0:
        raise SdkError("usage_error", provider="gb_ofqual", detail="offset must be >= 0")
    return lim, off


def _rows(body):
    """the CSV bytes -> (header keys, data rows as lists); UTF-8 with BOM."""
    if isinstance(body, str):
        body = body.encode("latin-1")
    reader = csv.reader(io.StringIO(bytes(body).decode("utf-8-sig", "replace"), newline=""))
    header = [_snake(h) for h in next(reader)]
    return header, list(reader)


def _select(header, data, *, exact=None, q=None, limit, offset, fields=None):
    """the shared window: exact column filters, a lowercase substring over the projected row."""
    lim, off = _window(limit, offset)
    keys = [c for c in fields] if fields else header
    pos = {h: i for i, h in enumerate(header)}
    keep = [(pos[k], k) for k in keys]
    recs = [{k: (row[i] if i < len(row) and row[i] != "" else None) for i, k in keep}
            for row in data if any(c != "" for c in row)]
    for col, want in exact.items():
        recs = [x for x in recs if (x.get(col) or "").strip().lower() == want]
    if q is not None and str(q).strip():
        ql = str(q).strip().lower()
        recs = [x for x in recs if any(ql in (v or "").lower() for v in x.values())]
    return recs[off:off + lim], len(recs), lim, off, keys


def organisations_raw(*, status=None, q=None, limit=20, offset=0, cache=None, no_cache=False) -> dict:
    """-> {count, matched_total, rows_total, columns, rows[], params, _meta}. The 352 recognised
    (and surrendered) awarding organisations: recognition number (RN), name, legal name, acronym,
    website, head office, Ofqual status and recognition dates, CCEA status. status filters
    Ofqual Status exactly (case-insensitive: Recognised / Surrendered …)."""
    from ..transport import call_provider

    _window(limit, offset)
    r = call_provider(provider, "organisations", {}, cache=cache, no_cache=no_cache)
    header, data = _rows(r["data"])
    if "ofqual_status" not in header:
        raise SdkError("upstream_unavailable", provider="gb_ofqual",
                       detail="the organisations file no longer carries an Ofqual Status column (shape drift)")
    exact = {}
    if status not in (None, ""):
        exact["ofqual_status"] = str(status).strip().lower()
    out, matched, lim, off, keys = _select(header, data, exact=exact, q=q, limit=limit, offset=offset)
    return {"count": len(out), "matched_total": matched, "rows_total": len(data), "columns": header,
            "rows": out, "params": {"status": status, "q": q, "limit": lim, "offset": off}, "_meta": r}


def qualifications_raw(*, org=None, status=None, level=None, apprenticeship=None, q=None, fields=None,
                       limit=20, offset=0, cache=None, no_cache=False) -> dict:
    """-> {count, matched_total, rows_total, columns, fields, projection, rows[], params, _meta}.
    The 53,448 regulated qualifications. org filters the owner's recognition number exactly (e.g.
    RN5133); status on Qualification Status (e.g. "Recognised", "No longer awarded"); level on
    Qualification Level (e.g. "Level 3"); apprenticeship=True keeps only qualifications carrying an
    Apprenticeship Standard. THE PROJECTION LAW: default = the 20-column core; --fields projects
    any subset of the 36 (names as the publisher's, snake-cased)."""
    from ..transport import call_provider

    _window(limit, offset)
    # the caller may write the publisher's names ("Qualification Number") or their snake form — both fold
    want = [_snake(f.strip()) for f in str(fields).split(",") if f.strip()] if fields else None
    r = call_provider(provider, "qualifications", {}, cache=cache, no_cache=no_cache)
    header, data = _rows(r["data"])
    if "qualification_number" not in header:
        raise SdkError("upstream_unavailable", provider="gb_ofqual",
                       detail="the qualifications file no longer carries a Qualification Number column (shape drift)")
    keys = want or [_snake(c) for c in _CORE]
    unknown = [k for k in keys if k not in header]
    if unknown:
        raise SdkError("usage_error", provider="gb_ofqual",
                       detail=f"unknown fields: {', '.join(unknown)} (the publisher's column names, snake-cased)")
    exact = {}
    if org not in (None, ""):
        exact["owner_organisation_recognition_number"] = str(org).strip().lower()
    if status not in (None, ""):
        exact["qualification_status"] = str(status).strip().lower()
    if level not in (None, ""):
        exact["qualification_level"] = str(level).strip().lower()
    total = len(data)
    if apprenticeship:
        # applied on the SOURCE column before the window, so the page is not thinned after the fact
        i = header.index("apprenticeship_standard_reference_number")
        data = [row for row in data if i < len(row) and row[i] != ""]
    out, matched, lim, off, keys = _select(header, data, exact=exact, q=q, limit=limit, offset=offset, fields=keys)
    return {"count": len(out), "matched_total": matched, "rows_total": total, "columns": header,
            "fields": keys, "projection": "fields" if want else "core", "rows": out,
            "params": {"org": org, "status": status, "level": level, "apprenticeship": bool(apprenticeship),
                       "q": q, "limit": lim, "offset": off}, "_meta": r}


_UNITS_CORE = ("Unit Key", "Owner Organisation Recognition Number", "Unique Reference Number",
               "Owner Organisation Name", "Title", "Unit Owner Reference", "Unit Level",
               "Unit Sub Level", "Guided Learning Hours", "Unit Credit Value",
               "Date of Withdrawal", "Unit SSA")


def _rows_stream(body):
    """the CSV bytes -> (header keys, row iterator); UTF-8 with BOM. The streaming twin of
    _rows: Units.csv is 111 MB and must never be materialised as 305k row objects."""
    if isinstance(body, str):
        body = body.encode("latin-1")
    reader = csv.reader(io.StringIO(bytes(body).decode("utf-8-sig", "replace"), newline=""))
    header = [_snake(h) for h in next(reader)]
    return header, reader


def _stream_select(header, rows, *, project_keys, exact=None, contains=None, require_empty=None,
                   q=None, limit, offset, rows_total=None):
    """the streaming window for the unit tables: exact/contains filters and the q substring are
    applied row by row in a single pass; only the [offset, offset+limit) slice is materialised.
    q filters BEFORE the match count — matched_total is the post-q truth (the first draft here
    counted before applying q, inflating matched_total and misaligning the window; caught by the
    live probe, 2026-12-25)."""
    lim, off = _window(limit, offset)
    pos = {h: i for i, h in enumerate(header)}
    keep = [(pos[k], k) for k in project_keys]
    for col in exact or {}:
        if col not in pos:
            raise SdkError("upstream_unavailable", provider="gb_ofqual",
                           detail=f"the file no longer carries a {col} column (shape drift)")
    ql = str(q).strip().lower() if q is not None and str(q).strip() else None
    want_empty = bool((require_empty or {}).get("date_of_withdrawal"))
    i_wd = pos.get("date_of_withdrawal")
    matched = 0
    out = []
    seen = 0
    for row in rows:
        if not any(c != "" for c in row):
            continue
        seen += 1
        skip = False
        for col, want in (exact or {}).items():
            if (row[pos[col]] if pos[col] < len(row) else "").strip().lower() != want:
                skip = True
                break
        if not skip:
            for col, want in (contains or {}).items():
                if want not in (row[pos[col]] if pos[col] < len(row) else "").lower():
                    skip = True
                    break
        if not skip and want_empty and i_wd is not None:
            if (row[i_wd] if i_wd < len(row) else "").strip():
                skip = True
        if skip:
            continue
        rec = {k: (row[i] if i < len(row) and row[i] != "" else None) for i, k in keep}
        if ql is not None and not any(ql in (v or "").lower() for v in rec.values()):
            continue
        matched += 1
        if off <= matched - 1 < off + lim:
            out.append(rec)
    return out, matched, lim, off, project_keys, (rows_total if rows_total is not None else seen)

def units_raw(*, level=None, owner=None, ssa=None, q=None, text=False, fields=None, live=False,
              limit=20, offset=0, cache=None, no_cache=False) -> dict:
    """-> {count, matched_total, rows_total, columns, fields, projection, rows[], params, _meta}.
    The 305,132 units behind the regulated qualifications (the register's teaching granularity):
    unit key, owner (RN + name), title, owner reference, level and sub level, GLH, credit value,
    withdrawal date, sector (SSA). THE STREAMING LAW: the 111 MB file is scanned in a single
    pass and only the requested slice is materialised. level filters Unit Level exactly (e.g.
    "Level 3"); owner the recognition number (e.g. RN5112); ssa a lowercase substring of the
    sector column; live=True drops units carrying a Date of Withdrawal. Default projection =
    the 12-column core WITHOUT Learning Outcomes; --text adds them (bounded at 4000 chars, 35%
    of units carry none); --fields projects any subset of the 13 (publisher's names, snake-cased)."""
    from ..transport import call_provider

    lim, off = _window(limit, offset)
    want = [_snake(f.strip()) for f in str(fields).split(",") if f.strip()] if fields else None
    keys = want or [_snake(c) for c in _UNITS_CORE] + (["learning_outcomes"] if text else [])
    r = call_provider(provider, "units", {}, cache=cache, no_cache=no_cache)
    header, rows = _rows_stream(r["data"])
    unknown = [k for k in keys if k not in header]
    if unknown:
        raise SdkError("usage_error", provider="gb_ofqual",
                       detail=f"unknown fields: {', '.join(unknown)} (the publisher's column names, snake-cased)")
    if "unit_key" not in header:
        raise SdkError("upstream_unavailable", provider="gb_ofqual",
                       detail="the units file no longer carries a Unit Key column (shape drift)")
    exact, contains = {}, {}
    if level not in (None, ""):
        exact["unit_level"] = str(level).strip().lower()
    if owner not in (None, ""):
        exact["owner_organisation_recognition_number"] = str(owner).strip().lower()
    if ssa not in (None, ""):
        contains["unit_ssa"] = str(ssa).strip().lower()
    out, matched, lim, off, keys, total = _stream_select(
        header, rows, project_keys=keys, exact=exact, contains=contains,
        require_empty={"date_of_withdrawal": bool(live)}, q=q, limit=lim, offset=off)
    return {"count": len(out), "matched_total": matched, "rows_total": total, "columns": header,
            "fields": keys, "projection": "fields" if want else ("text" if text else "core"),
            "rows": out, "params": {"level": level, "owner": owner, "ssa": ssa, "text": bool(text),
                                    "live": bool(live), "q": q, "limit": lim, "offset": off}, "_meta": r}


def qualification_units_raw(*, unit=None, qn=None, q=None, limit=20, offset=0, cache=None,
                            no_cache=False) -> dict:
    """-> {count, matched_total, rows_total, columns, rows[], params, _meta}. The qualification
    <-> unit join of the register: 816,544 rows, every Unit Key x every Qualification Number
    that references it (305,132 units x 46,078 qualifications). unit filters the Unit Key
    exactly (e.g. RN5133/A/100/0010); qn the Qualification Number (e.g. 100/0001/X) — the two
    together answer "is this unit part of this qualification". q is a lowercase substring over
    either column."""
    from ..transport import call_provider

    lim, off = _window(limit, offset)
    r = call_provider(provider, "qualification_units", {}, cache=cache, no_cache=no_cache)
    header, rows = _rows_stream(r["data"])
    if "unit_key" not in header or "qualification_number" not in header:
        raise SdkError("upstream_unavailable", provider="gb_ofqual",
                       detail="the qualification-units file no longer carries the two key columns (shape drift)")
    exact = {}
    if unit not in (None, ""):
        exact["unit_key"] = str(unit).strip().lower()
    if qn not in (None, ""):
        exact["qualification_number"] = str(qn).strip().lower()
    out, matched, lim, off, keys, total = _stream_select(
        header, rows, project_keys=list(header), exact=exact, q=q, limit=lim, offset=off)
    return {"count": len(out), "matched_total": matched, "rows_total": total, "columns": header,
            "rows": out, "params": {"unit": unit, "qn": qn, "q": q, "limit": lim, "offset": off},
            "_meta": r}

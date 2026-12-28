"""us_dapip — U.S. Department of Education Office of Postsecondary Education: DAPIP, the Database of
Accredited Postsecondary Institutions and Programs (keyless).

training faces (born 0.3.127 = batch E61; the accreditation-register batch — the accreditation
side of the training line, beside IPEDS (who the institutions are) and O*NET (what the work is);
probes tmp/probe-e61/).

`us_dapip_institutions --state AL --type Institution` / `us_dapip_institutions --unitid 100663`
`us_dapip_accreditation_records --unitid 100663` / `us_dapip_accreditation_records --agency-id 1`
`us_dapip_accreditation_actions --action "show cause" --since 2025-01-01`
`us_dapip_agencies --type institutional --gatekeeper`

THE ONE-ZIP LAW (probed 2026-12-28): the app's own "Download Data Files" control posts to
/dapip/api/downloadFiles/accreditationDataFiles with {"CSVChecked": true, "ExcelChecked": false}
and the server builds the archive at request time (18-22 seconds; no Last-Modified, the member
timestamps are the request clock) — three UTF-8 CSVs: InstitutionCampus.csv (45,971 rows x 14
columns: every institution, additional location and site), AccreditationRecords.csv (65,889 x 13:
who accredits what, since when, until when) and AccreditationActions.csv (91,542 x 11: the
accreditation history — Renewal of Accreditation 37,006, Additional Location Closed 10,078, Grant
Substantive Change: Program 9,092 … down to 'Probation or Equivalent or a More Severe Status: Show
Cause' 1,319 and Institution Closed 736). The three file faces share that ONE cached download: the
second and the third face cost no network.

THE WHOLE-FILE LAW: the zip is fetched whole, cached 24 hours under its request parameters, and
parsed with the standard library only. The actions file carries line breaks inside quoted cells
(1,380 rows) — the reader is opened with newline="" so they survive as data, not row ends.

THE PII RED LINE: three columns of the institutions file are a named individual's contact details —
ADMINNAME, ADMINPHONE, ADMINEMAIL (the campus administrator) — and the agencies feed carries
INPUTID, a staff login name. They are NEVER projected: not by default, not by --fields; the result
carries withheld_columns so the omission is stated, not silent (the us_ra_sponsors precedent).

THE DERIVED-STATE LAW: the institutions file has no state column — the address is one string
ending ", Montgomery, AL 36112-6613". state is parsed off that tail and returned beside the
verbatim address (59 codes on 2026-12-28 — the 50 states, DC and the eight territories — on all
45,971 rows; 239 addresses end in the bare ', CITY, ST' with no ZIP and still resolve). A source
defect in an address that defeats the pattern would leave state null — the address itself is never
rewritten.

THE JOIN LAW: the records and actions files key on DapipId only. --unitid and --state on those two
faces are resolved through the institutions member of the same zip (IpedsUnitIds is a
comma-separated list on 19 rows), so an IPEDS UNITID — the key of every us_ipeds_* face — reaches
the accreditation files with no network.

THE PHRASE LAW (measured on the 2026-12-28 download): ActionDescription is a composite vocabulary
of 47 labels with colons and irregular spacing ('Accreditation Reaffirmed:  Warning Removed' carries
two spaces) — an exact filter would answer 0 to "Show Cause". --action is therefore a lowercase
phrase match over the whitespace-collapsed label: 'show cause' returns both the adverse actions
('... : Show Cause', 1,319) and their lifting ('Removal of Show Cause Status', 490). The other
filters (status, agency, id) stay exact.

THE DATE LAW: dates stay as published — U.S. "M/D/YYYY h:mm:ss AM" strings (the records file
writes its review and end dates without the clock). --since compares the date part of ActionDate
only; the row keeps the publisher's string.

THE VERBATIM LAW: the publisher's column names folded to snake case; values as found — including
the '-' sentinel on ParentName / ParentDapipId (11,991 rows) and empty cells as null (UpdateDate is
empty on 36,674 rows). Codes are returned as published: AccreditationStatus (Accredited 62,771 /
Preaccredited 3,058 / Denied Accreditation 60), ActionDescription, AgencyType (I / P / H), ActiveCD
(A / C / M / I). ProgramName is 'Institutional Accreditation' on 46,128 record rows and the
programmatic scope otherwise ('Nursing (ADNUR) - Associate degree programs'). The files are pure
ASCII with a publisher-side defect: apostrophes are already written as '?' in the source
('Children?s', 'ACAHM?s' - 1,117 cells in the actions file) - returned as found, not repaired.

THE DEEP-LINK WALL (probed 2026-12-28): the app's own routes (/dapip/agency-list,
/dapip/download-data-files, /dapip/institution-profile/<id>) answer 403 to the SDK while
/dapip/ and /dapip/api/* answer 200 — the faces cite the app root and never depend on a deep link.

Licence: no licence statement found — the app's FAQ says of the download only "This data is
provided as a public service without warranty of any kind. No technical assistance is available for
the use of the file.", and the Department's copyright page answers an Azure WAF 403 from this
egress. No licence key is pinned (the us_ipeds / us_scorecard posture).
"""
import csv
import io
import re
import zipfile
from datetime import date as _date

from ..errors import SdkError

_BASE = "https://ope.ed.gov"
_APP = _BASE + "/dapip/"
_BULK = "/dapip/api/downloadFiles/accreditationDataFiles"
_AGENCIES = "/dapip/api/agencies"
_LIMIT_CAP = 2000

provider = {
    "id": "us_dapip",
    "baseUrl": _BASE,
    "rate": {"rps": 0.2, "burst": 1},
    "ops": {
        # THE ONE-ZIP LAW: the server builds the archive at request time (~22 s) — a long timeout,
        # one retry (a second attempt costs the server another build), the honest Accept for a download
        "bulk": {"path": _BULK, "method": "POST", "idempotent": True, "notFound": [404], "ttl": 24 * 3600,
                 "timeout": 600.0, "retries": 1, "accept": "bytes", "headers": {"Accept": "*/*"}},
        "agencies": {"path": _AGENCIES, "notFound": [404], "ttl": 24 * 3600, "timeout": 60.0},
    },
    "ttl": {},
}

_INST = "InstitutionCampus.csv"
_FILES = {
    "institutions": (_INST, ("admin_name", "admin_phone", "admin_email")),
    "records": ("AccreditationRecords.csv", ()),
    "actions": ("AccreditationActions.csv", ()),
}
_AGENCY_KEYS = (("AgencyId", "agency_id"), ("AgencyName", "agency_name"), ("AgencyType", "agency_type"),
                ("IsTitleIVGateKeeper", "is_title_iv_gatekeeper"), ("ActiveCD", "active_cd"),
                ("InputDate", "input_date"), ("InputId", "input_id"), ("ClosedDate", "closed_date"),
                ("FSAAgencyCD", "fsa_agency_cd"), ("DirectUrl", "direct_url"),
                ("ErecognitionId", "erecognition_id"))
_AGENCY_WITHHELD = ("input_id",)
# the publisher's own value sets (probed 2026-12-28; tmp/probe-e61/ep_agencies_typeMap.body +
# ep_dropdowns_activeStatuses.body): agency types = GET /dapip/api/agencies/typeMap, TypeCode -> TypeFull
# over the 77 agencies (I 30 / P 28 / H 19 — the dropdowns/agencyTypes list adds the retired codes R and N
# under the same two labels); active statuses = dropdowns/activeStatuses (A / C / M / I). No label is invented.
_AGENCY_TYPES = {"I": "Institutional Accreditor", "N": "Institutional Accreditor", "R": "Institutional Accreditor",
                 "P": "Programmatic Accreditor", "H": "Programmatic Accreditor"}
_ACTIVE_CD = {"A": "Active", "C": "Closed", "M": "Merged", "I": "Inactive"}

# THE DERIVED-STATE LAW: ", <CITY>, <ST> <ZIP>" at the tail of the one-string address
_STATE_RE = re.compile(r",\s*([A-Z]{2})(?:\s+\d{5}(?:-\d{1,4})?)?\s*$")
_US_DATE = re.compile(r"^\s*(\d{1,2})/(\d{1,2})/(\d{4})")
_ISO_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _snake(name):
    s = re.sub(r"(?<=[a-z])(?=[A-Z])", "_", str(name))
    return re.sub(r"[^A-Za-z0-9]+", "_", s).strip("_").lower() or "col"


def _window(limit, offset, cap=_LIMIT_CAP):
    try:
        lim, off = int(limit), int(offset)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="us_dapip",
                       detail=f"limit must be an integer 1-{cap} and offset an integer >= 0")
    if not 1 <= lim <= cap:
        raise SdkError("usage_error", provider="us_dapip", detail=f"limit must be 1-{cap}, got {lim}")
    if off < 0:
        raise SdkError("usage_error", provider="us_dapip", detail="offset must be >= 0")
    return lim, off


def _state_of(address):
    m = _STATE_RE.search(address or "")
    return m.group(1) if m else None


def _ymd(value):
    """'1/26/2018 12:00:00 AM' -> (2018, 1, 26); None when the cell is empty or not a U.S. date."""
    m = _US_DATE.match(value or "")
    return (int(m.group(3)), int(m.group(1)), int(m.group(2))) if m else None


def _bulk(cache, no_cache):
    from ..transport import call_provider

    r = call_provider(provider, "bulk", {"CSVChecked": True, "ExcelChecked": False}, cache=cache, no_cache=no_cache)
    body = r["data"]
    if isinstance(body, str):
        body = body.encode("latin-1")
    try:
        z = zipfile.ZipFile(io.BytesIO(bytes(body)))
    except (zipfile.BadZipFile, TypeError, ValueError):
        raise SdkError("upstream_unavailable", provider="us_dapip",
                       detail="the DAPIP data download did not answer a zip archive (shape drift)")
    return z, r


def _table(z, member):
    """-> (header[list of snake-cased publisher names], data rows[list]) of one CSV member."""
    try:
        raw = z.read(member)
    except KeyError:
        raise SdkError("upstream_unavailable", provider="us_dapip", detail=f"the download no longer carries {member} (shape drift)")
    text = raw.decode("utf-8-sig" if raw[:3] == b"\xef\xbb\xbf" else "utf-8", "replace")
    reader = csv.reader(io.StringIO(text, newline=""))
    try:
        header = [_snake(h) for h in next(reader)]
    except StopIteration:
        raise SdkError("upstream_unavailable", provider="us_dapip", detail=f"{member}: empty CSV")
    return header, reader


def _unit_ids(cell):
    return [t.strip() for t in (cell or "").split(",") if t.strip()]


def _dapips_for(z, *, unitid=None, state=None):
    """THE JOIN LAW: the DapipIds of the institutions / locations carrying an IPEDS UNITID and/or sitting
    in a state — read off the institutions member of the same zip."""
    header, data = _table(z, _INST)
    pos = {h: i for i, h in enumerate(header)}
    for need in ("dapip_id", "ipeds_unit_ids", "address"):
        if need not in pos:
            raise SdkError("upstream_unavailable", provider="us_dapip",
                           detail=f"{_INST} no longer carries a {need!r} column (shape drift)")
    st = str(state).strip().upper() if state not in (None, "") else None
    ids = set()
    for row in data:
        if not row:
            continue
        get = lambda h: (row[pos[h]] if pos[h] < len(row) else "") or None   # noqa: E731
        if unitid not in (None, "") and str(unitid).strip() not in _unit_ids(get("ipeds_unit_ids")):
            continue
        if st and _state_of(get("address")) != st:
            continue
        ids.add((get("dapip_id") or "").strip())
    ids.discard("")
    return ids


def _file_face(kind, *, exact=None, unitid=None, state=None, since=None, phrase=None, q=None, fields=None,
               limit=20, offset=0, cache=None, no_cache=False, params=None):
    """the shared body of the three file faces: open the one zip, read the member, filter (the join,
    then the exact column filters, then the phrase, then --since, then q) and slice.
    since = (column, (y, m, d)); phrase = (column, text)."""
    lim, off = _window(limit, offset)
    member, withheld = _FILES[kind]
    z, r = _bulk(cache, no_cache)
    header, data = _table(z, member)
    pos = {h: i for i, h in enumerate(header)}
    if "dapip_id" not in pos:
        raise SdkError("upstream_unavailable", provider="us_dapip",
                       detail=f"{member} no longer carries a DapipId column (shape drift)")
    want = [_snake(f.strip()) for f in str(fields).split(",") if f.strip()] if fields else None
    if want and any(k in withheld for k in want):
        raise SdkError("usage_error", provider="us_dapip",
                       detail="personal-contact columns are never projected (PII red line): "
                              f"{', '.join(k for k in want if k in withheld)}")
    derived = ("state",) if kind == "institutions" else ()
    keys = want or [h for h in header if h not in withheld]
    if kind == "institutions" and not want and "address" in keys:
        keys.insert(keys.index("address") + 1, "state")
    unknown = [k for k in keys if k not in pos and k not in derived]
    if unknown:
        raise SdkError("usage_error", provider="us_dapip",
                       detail=f"unknown fields: {', '.join(unknown)} (the publisher's column names, snake-cased)")
    st = str(state).strip().upper() if state not in (None, "") else None
    uid = str(unitid).strip() if unitid not in (None, "") else None
    ql = str(q).strip().lower() if q not in (None, "") else None
    since_col, since_key = since if since else (None, None)
    phrase_col, phrase = phrase if phrase else (None, None)
    join = _dapips_for(z, unitid=uid, state=st) if kind != "institutions" and (uid or st) else None
    total = 0
    recs = []
    for row in data:
        if not row or all(c == "" for c in row):
            continue
        total += 1
        get = lambda h: (row[pos[h]] if pos[h] < len(row) else "") or None   # noqa: E731
        if kind == "institutions":
            if uid and uid not in _unit_ids(get("ipeds_unit_ids")):
                continue
            if st and _state_of(get("address")) != st:
                continue
        elif join is not None and (get("dapip_id") or "").strip() not in join:
            continue
        if any((get(col) or "").strip().lower() != str(val).strip().lower() for col, val in (exact or {}).items()):
            continue
        if phrase and phrase not in " ".join((get(phrase_col) or "").lower().split()):
            continue
        if since_key:
            d = _ymd(get(since_col))
            if d is None or d < since_key:
                continue
        rec = {k: get(k) for k in keys if k not in derived}
        if "state" in keys:
            rec["state"] = _state_of(get("address"))
        if ql and not any(ql in str(v or "").lower() for v in rec.values()):
            continue
        recs.append(rec)
    return {"count": len(recs[off:off + lim]), "matched_total": len(recs), "rows_total": total,
            "rows": recs[off:off + lim], "columns": header, "fields": keys,
            "projection": "fields" if want else "full", "file": member, "source_url": _APP,
            "withheld_columns": list(withheld), "derived_columns": list(derived),
            "joined_dapip_ids": sorted(join) if join is not None else None,
            "params": {**(params or {}), "limit": lim, "offset": off}, "_meta": r}


def _exact(**kw):
    return {k: v for k, v in kw.items() if v not in (None, "")}


def institutions_raw(*, type=None, state=None, unitid=None, dapip_id=None, ope_id=None, q=None, fields=None,
                     limit=20, offset=0, cache=None, no_cache=False) -> dict:
    """-> {count, matched_total, rows_total, columns, fields, withheld_columns, rows[], params, _meta}.
    InstitutionCampus.csv as rows (45,971 x 14) — every accredited institution (LocationType
    Institution: 10,379), additional location (33,916) and site (1,676), with its DapipId, OPE ID,
    IPEDS UNITID(s), parent institution and address. THE DERIVED-STATE LAW: state is parsed off the
    address tail. THE PII RED LINE: admin_name / admin_phone / admin_email are never projected.
    type / dapip_id / ope_id / unitid / state filter exactly (type and state case-insensitive;
    unitid matches one token of the comma-separated IpedsUnitIds); q is a lowercase substring over
    the projected row."""
    return _file_face("institutions", exact=_exact(location_type=type, dapip_id=dapip_id, ope_id=ope_id),
                      unitid=unitid, state=state, q=q, fields=fields, limit=limit, offset=offset,
                      cache=cache, no_cache=no_cache,
                      params={"type": type, "state": state, "unitid": unitid, "dapip_id": dapip_id,
                              "ope_id": ope_id, "q": q})


def _since(value):
    """'2025-01-01' -> (2025, 1, 1)."""
    if value in (None, ""):
        return None
    text = str(value).strip()
    try:
        if not _ISO_DATE.match(text):
            raise ValueError
        y, m, d = (int(x) for x in text.split("-"))
        _date(y, m, d)                                   # 2025-13-01 is not a day
    except ValueError:
        raise SdkError("usage_error", provider="us_dapip", detail=f"--since must be YYYY-MM-DD, got {value!r}")
    return (y, m, d)


def accreditation_records_raw(*, dapip_id=None, agency_id=None, status=None, unitid=None, state=None, q=None,
                              fields=None, limit=20, offset=0, cache=None, no_cache=False) -> dict:
    """AccreditationRecords.csv as rows (65,889 x 13): one row per institution x accrediting agency x
    program — the accreditation date, status (Accredited / Preaccredited / Denied Accreditation), next
    review date and end date. dapip_id / agency_id / status filter exactly; THE JOIN LAW: --unitid /
    --state resolve through the institutions member of the same zip (joined_dapip_ids names them)."""
    return _file_face("records", exact=_exact(dapip_id=dapip_id, agency_id=agency_id, accreditation_status=status),
                      unitid=unitid, state=state, q=q, fields=fields, limit=limit, offset=offset,
                      cache=cache, no_cache=no_cache,
                      params={"dapip_id": dapip_id, "agency_id": agency_id, "status": status, "unitid": unitid,
                              "state": state, "q": q})


def accreditation_actions_raw(*, dapip_id=None, agency_id=None, action=None, since=None, unitid=None, state=None,
                              q=None, fields=None, limit=20, offset=0, cache=None, no_cache=False) -> dict:
    """AccreditationActions.csv as rows (91,542 x 11): the accreditation history — Renewal of
    Accreditation (37,006), Additional Location Closed (10,078), 'Probation or Equivalent or a More
    Severe Status: Show Cause' (1,319) … with the action date and the agency's justification. dapip_id
    / agency_id filter exactly; THE PHRASE LAW: action is a lowercase phrase over the label; --since
    (YYYY-MM-DD) keeps the actions dated on or after that day; THE JOIN LAW for --unitid / --state."""
    key = _since(since)
    ph = " ".join(str(action).lower().split()) if action not in (None, "") else None
    return _file_face("actions", exact=_exact(dapip_id=dapip_id, agency_id=agency_id),
                      unitid=unitid, state=state, since=("action_date", key) if key else None,
                      phrase=("action_description", ph) if ph else None, q=q,
                      fields=fields, limit=limit, offset=offset, cache=cache, no_cache=no_cache,
                      params={"dapip_id": dapip_id, "agency_id": agency_id, "action": action, "since": since,
                              "unitid": unitid, "state": state, "q": q})


def _code_or_label(code, label, wanted):
    w = str(wanted).strip().lower()
    return bool(w) and ((str(code or "")).strip().lower() == w or (str(label or "")).strip().lower().startswith(w))


def agencies_raw(*, type=None, gatekeeper=False, status=None, q=None, fields=None, limit=20, offset=0,
                 cache=None, no_cache=False) -> dict:
    """-> {count, matched_total, rows_total, columns, fields, withheld_columns, rows[], params, _meta}.
    GET /dapip/api/agencies: the 77 recognized accrediting agencies (30 institutional, 47
    programmatic by the publisher's own typeMap), with the Title IV gate-keeper flag, active code,
    FSA agency code and the Department's recognition page. --type / --status take the publisher's code
    or its label; --gatekeeper keeps the Title IV gate-keepers; --q is a lowercase substring over the
    projected row. THE PII RED LINE: input_id is withheld and named in withheld_columns."""
    from ..transport import call_provider

    lim, off = _window(limit, offset, 500)
    r = call_provider(provider, "agencies", {}, cache=cache, no_cache=no_cache)
    data = r["data"]
    if not isinstance(data, list) or not data or not isinstance(data[0], dict) or "AgencyId" not in data[0]:
        raise SdkError("upstream_unavailable", provider="us_dapip",
                       detail="the agencies feed no longer answers the agency list (shape drift)")
    columns = [k for _, k in _AGENCY_KEYS] + ["agency_type_label", "active_cd_label"]
    want = [_snake(f.strip()) for f in str(fields).split(",") if f.strip()] if fields else None
    if want and any(k in _AGENCY_WITHHELD for k in want):
        raise SdkError("usage_error", provider="us_dapip",
                       detail="personal-contact columns are never projected (PII red line): input_id")
    keys = want or [k for k in columns if k not in _AGENCY_WITHHELD]
    unknown = [k for k in keys if k not in columns]
    if unknown:
        raise SdkError("usage_error", provider="us_dapip",
                       detail=f"unknown fields: {', '.join(unknown)} (the feed's key names, snake-cased)")
    ql = str(q).strip().lower() if q not in (None, "") else None
    recs = []
    for src in data:
        if not isinstance(src, dict):
            continue
        rec = {k: src.get(s) for s, k in _AGENCY_KEYS}
        rec["agency_type_label"] = _AGENCY_TYPES.get(rec["agency_type"])
        rec["active_cd_label"] = _ACTIVE_CD.get(rec["active_cd"])
        if type not in (None, "") and not _code_or_label(rec["agency_type"], rec["agency_type_label"], type):
            continue
        if status not in (None, "") and not _code_or_label(rec["active_cd"], rec["active_cd_label"], status):
            continue
        if gatekeeper and rec["is_title_iv_gatekeeper"] is not True:
            continue
        rec = {k: rec.get(k) for k in keys}
        if ql and not any(ql in str(v or "").lower() for v in rec.values()):
            continue
        recs.append(rec)
    return {"count": len(recs[off:off + lim]), "matched_total": len(recs), "rows_total": len(data),
            "rows": recs[off:off + lim], "columns": columns, "fields": keys,
            "projection": "fields" if want else "full", "source_url": _BASE + _AGENCIES,
            "withheld_columns": list(_AGENCY_WITHHELD),
            "params": {"type": type, "gatekeeper": bool(gatekeeper), "status": status, "q": q,
                       "limit": lim, "offset": off}, "_meta": r}

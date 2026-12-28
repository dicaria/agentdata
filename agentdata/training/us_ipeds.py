"""us_ipeds — U.S. NCES Integrated Postsecondary Education Data System (IPEDS): the higher-education
institution directory, the completions (awards) file, and the Classification of Instructional
Programs (CIP 2020) with its CIP→SOC occupation crosswalk (keyless).

training faces (born 0.3.122 = batch E56 under company; moved to the training domain at its 0.3.124 founding,
batch E58 — the education / skills / qualification cluster; the training-line batch;
book 80 continued — probes tmp/probe-e56/).

`us_ipeds_institutions --year 2025 --state AL`
`us_ipeds_completions --year 2025 --q "01.0999" --limit 5`
`us_ipeds_characteristics --year 2024 --q "open admission"` / `us_ipeds_admissions --year 2023 --unitid 100654`
`us_ipeds_financial_aid --unitid 100654` / `us_ipeds_graduation_rates --unitid 100654 --grtype 2 --section 2`

THE DEPTH FOUR (0.3.126 batch E60; probes tmp/probe-e60/): four more complete-data files of the
same survey, same host, same laws (TWO-PATH, ACCEPT-NEGOTIATION, whole-file cache):
  IC<year>      institutional characteristics (ic2024_rv.csv: 5,963 rows x 111 columns) - program
                offerings, levels, calendar system, open admission, full/part-time counts, distance
                education, disabilities, athletics; the revised (_rv) member is preferred
  ADM<year>     admissions (adm2023_RV.csv: 1,973 rows x 101 columns) - applicants / admits /
                enrolled, SAT and ACT percentiles; the revised (_RV) member is preferred
  SFA<ay>       student financial aid (sfa2324.csv: 5,575 rows x 183 columns) - any aid, grant,
                Pell, loan counts / percentages / averages; the academic-year stem is SFA2324
  GR<year>      graduation rates (gr2024.csv: 51,011 rows x 66 columns) - the LONG form: one row
                per institution x cohort type (GRTYPE) x chart status (CHRTSTAT) x section
                (SECTION/COHORT). THE CODES-VERBATIM LAW: GRTYPE / CHRTSTAT / SECTION codes are
                returned as published - the zip carries no value labels (they live in the IPEDS
                Data Center value-set files), so this provider invents no label and derives no
                rate; join the rows yourself.
The X* columns are the imputation flags - kept in the file, left out of the default cores.
`us_ipeds_cip --q "data science"`

THE TWO-PATH LAW (probed 2026-12-24): the complete data files live on
https://nces.ed.gov/ipeds/complete-data-files/<FILE>.zip (2025 and 2024 files both there, and
newer than the old copies); the legacy path /ipeds/datacenter/data/<FILE>.zip still answers 200
for 2005-2023 only (HD2025 404 there). The face tries the new path first and falls back to the
legacy one (THE OLD-PATH FALLBACK LAW). The data-files listing page is an ASP.NET session page
(a cookie-less GET 302s into a postback loop) — the face never reads it; the file-name grammar
[PREFIX][YEAR].zip is the contract.

THE ACCEPT-NEGOTIATION LAW (measured 2026-12-24): nces.ed.gov answers 406 to the SDK's default
Accept: application/json on the data files and the CIP csv — UA-independent; an Accept admitting any
media type (`*/*`) is the honest request for a zip/csv download.

THE WHOLE-FILE LAW (the OFLC precedent): each file is fetched whole, cached 24 h under its name,
and parsed with the standard library only (zipfile + csv; the CSVs are UTF-8 with a BOM, and the
completions files carry fields longer than csv's 128 KB default — the limit is raised at import).
THE VERBATIM LAW: the publisher's own column names are the row keys (UNITID, INSTNM, EIN, OPEID,
CIPCODE, AWLEVEL, CTOTALT …); values stay verbatim, and missing cells stay null (an omitted cell
is not a zero).

THE COMPLETIONS-PROJECTION LAW: C2025_A is 313,566 rows x 64 columns (44.5 MB uncompressed), most
of them race/ethnicity-by-sex counts — the default projection is the 14-column core (UNITID,
CIPCODE, MAJORNUM, AWLEVEL, CTOTALT, CTOTALM, CTOTALW, and the total/award columns); --fields
takes any subset, --q is a lowercase substring over any cell (a slow whole-file scan).

THE CODE-LABEL LAW: AWLEVEL is a numeric code (12 values measured in the C2025_A dictionary: 3
Associate's, 5 Bachelor's, 7 Master's, 17/18/19 Doctor's, 20/21/2/4 Certificates, 6 Postbac, 8
Post-master's); the face adds awlevel_label beside the code and leaves the code verbatim.

THE CIP-QUOTED-CSV LAW: the CIP 2020 file (Files/CIPCode2020.csv) stores codes as Excel-quoted
strings (`="01.0000"`) — the face strips the wrapper; 2,848 rows (50 two-digit series, 473
four-digit, 2,325 six-digit). The CIP->SOC crosswalk is a 429 KB xlsx (six data sheets; CIP-SOC
6,097 rows) parsed with zipfile + ElementTree.

Licence: no licence statement found — NCES pages and the IPEDS data dictionary carry none, and
the U.S. Department of Education's notices page answers an Azure WAF 403 from this egress (both
default and browser headers). No licence key is pinned; the federal-works question stays open.
"""
import csv
import io
import re
import sys
import zipfile
import xml.etree.ElementTree as ET

from ..errors import SdkError

try:
    csv.field_size_limit(sys.maxsize)
except OverflowError:                      # 32-bit platforms cap at 2**31-1
    csv.field_size_limit(2 ** 31 - 1)

_BASE = "https://nces.ed.gov"
_NEW = _BASE + "/ipeds/complete-data-files/"
_OLD = _BASE + "/ipeds/datacenter/data/"
_CIP = _BASE + "/ipeds/cipcode/Files/"
_YEAR_RE = re.compile(r"^(?:19|20)\d{2}$")
_NAME_RE = re.compile(r"^[A-Za-z0-9_.-]+\.zip$")

provider = {
    "id": "us_ipeds",
    "baseUrl": _BASE,
    "rate": {"rps": 1, "burst": 2},
    "ops": {
        # extension-10 absolute-URL ops: the new and legacy paths are tried in turn by the face.
        # THE ACCEPT-NEGOTIATION LAW (measured 2026-12-24): nces.ed.gov answers 406 to the SDK's
        # default Accept: application/json on the data files and the CIP csv — UA-independent; an
        # Accept admitting any media type (`*/*`) is the honest request for a zip/csv download.
        "file": {"path": "{file_url}", "notFound": [404], "ttl": 24 * 3600, "timeout": 600.0, "accept": "bytes",
                 "headers": {"Accept": "*/*"}},
        "csv": {"path": "{csv_url}", "notFound": [404], "ttl": 30 * 24 * 3600, "timeout": 120.0, "accept": "bytes",
                "headers": {"Accept": "*/*"}},
    },
    "ttl": {},
}

# the 14-column core of the completions file: the award totals (with the imputation flag of the
# grand total) plus the race/ethnicity TOTALS only — the race-by-sex block is left out
_CORE = ("unitid", "cipcode", "majornum", "awlevel", "xctotalt", "ctotalt", "ctotalm", "ctotalw",
         "caiant", "casiat", "cbkaat", "chispt", "cnhpit", "cwhitt")
_AWLEVEL = {3: "Associate's degree", 5: "Bachelor's degree", 7: "Master's degree",
            17: "Doctor's degree - research/scholarship", 18: "Doctor's degree - professional practice",
            19: "Doctor's degree - other", 20: "Certificates of less than 12 weeks",
            21: "Certificates of at least 12 weeks but less than 1 year",
            2: "Certificates of at least 1 but less than 2 years",
            4: "Certificates of at least 2 but less than 4 years",
            6: "Postbaccalaureate certificate", 8: "Post-master's certificate"}
_PREFIXES = {"institutions": ("HD", "HD{year}.zip"), "completions": ("C", "C{year}_A.zip")}
_PREFIXES.update({
    "characteristics": ("IC", "IC{year}.zip"),
    "admissions": ("ADM", "ADM{year}.zip"),
    "financial_aid": ("SFA", "SFA{year}.zip"),
    "graduation_rates": ("GR", "GR{year}.zip"),
})
_VERIFIED = {"characteristics": (2023, 2025, 2024), "admissions": (2023, 2023, 2023),
             "financial_aid": (2223, 2324, 2324), "graduation_rates": (2023, 2024, 2024)}  # (first, last, default)

_IC_CORE = ("unitid", "calsys", "openadmp", "ft_ug", "ft_ftug", "pt_ug", "pt_ftug", "level1b", "level2",
            "level3", "level4", "level5", "level6", "level7", "level8", "level17", "docpp", "yrscoll",
            "distcrs", "distpgs", "distnced", "disabpct", "athassoc", "stusrv2", "stusrv3")
_ADM_CORE = ("unitid", "applcn", "applcnm", "applcnw", "admssn", "admssnm", "admssnw", "enrlt", "enrlm",
             "enrlw", "enrlft", "enrlpt", "satpct", "actpct", "satvr25", "satvr50", "satvr75",
             "satmt25", "satmt50", "satmt75", "actcm25", "actcm50", "actcm75")
_SFA_CORE = ("unitid", "scugrad", "scugffn", "scugffp", "anyaidn", "anyaidp", "aidfsin", "aidfsip",
             "agrnt_n", "agrnt_p", "agrnt_t", "agrnt_a", "fgrnt_n", "fgrnt_p", "fgrnt_a", "pgrnt_n",
             "pgrnt_p", "pgrnt_a", "ofgrt_n", "ofgrt_p", "ofgrt_a", "ufloann", "ufloanp", "ufloant",
             "ufloana", "uagrntn", "uagrntp", "uagrnta")
_GR_CORE = ("unitid", "grtype", "chrtstat", "section", "cohort", "grtotlt", "grtotlm", "grtotlw")


def _zip_csv_revised(body, name):
    """like _zip_csv but THE REVISED-MEMBER LAW: when the zip carries an original and a revised
    member (ic2024.csv + ic2024_rv.csv, adm2023.csv + adm2023_RV.csv) the revised one wins."""
    z = zipfile.ZipFile(io.BytesIO(body))
    csvs = [n for n in z.namelist() if n.lower().endswith(".csv")]
    if not csvs:
        raise SdkError("upstream_unavailable", provider="us_ipeds", detail=f"{name} carries no CSV member")
    member = next((n for n in csvs if n.lower().endswith(("_rv.csv", "_rv_data.csv"))), csvs[0])
    raw = z.read(member)
    text = raw.decode("utf-8-sig" if raw[:3] == b"\xef\xbb\xbf" else "latin-1", "replace")
    rows = list(csv.reader(io.StringIO(text)))
    if not rows:
        raise SdkError("upstream_unavailable", provider="us_ipeds", detail=f"{name}: empty CSV")
    return member, [_snake(h) for h in rows[0]], rows[1:]


def _depth_face(kind, *, prefix_year, default_year, lo, hi, core, unitid=None, q=None, fields=None,
                exact=None, limit=20, offset=0, cache=None, no_cache=False):
    """the shared body of the depth four: fetch the zip, project the core (or --fields), filter
    (exact column filters before the window, then unitid, then q), slice."""
    from ..transport import call_provider

    lim, off = _req_ints(limit, offset, 500)
    year = default_year if prefix_year is None else _year(prefix_year, "year")
    if not lo <= year <= hi:
        raise SdkError("usage_error", provider="us_ipeds",
                       detail=f"year out of range for {kind}: {year} (probed {lo}-{hi} on the complete-data-files path)")
    body, url, r = _fetch_zip(f"{prefixes[kind][0]}{year}.zip", cache, no_cache)
    member, header, data = _zip_csv_revised(body, url)
    want = [_snake(f.strip()) for f in str(fields).split(",") if f.strip()] if fields else None
    keys = want or list(core)
    unknown = [k for k in keys if k not in header]
    if unknown:
        raise SdkError("usage_error", provider="us_ipeds",
                       detail=f"unknown fields: {', '.join(unknown)} (the publisher's column names, snake-cased)")
    if "unitid" not in header:
        raise SdkError("upstream_unavailable", provider="us_ipeds",
                       detail=f"the {kind} file no longer carries a UNITID column (shape drift)")
    pos = {h: i for i, h in enumerate(header)}
    keep = [(pos[k], k) for k in keys]
    total = len(data)
    recs = []
    for row in data:
        if not any(c != "" for c in row):
            continue
        if unitid not in (None, "") and (row[pos["unitid"]] or "").strip() != str(unitid).strip():
            continue
        skip = False
        for col, val in (exact or {}).items():
            if (row[pos[col]] if pos[col] < len(row) else "").strip() != str(val).strip():
                skip = True
                break
        if skip:
            continue
        recs.append({k: (row[i] if i < len(row) and row[i] != "" else None) for i, k in keep})
    if q is not None and str(q).strip():
        ql = str(q).strip().lower()
        recs = [x for x in recs if any(ql in (v or "").lower() for v in x.values())]
    return {"count": len(recs[off:off + lim]), "matched_total": len(recs), "rows_total": total,
            "rows": recs[off:off + lim], "columns": header, "fields": keys,
            "projection": "fields" if want else "core", "year": year, "file": member,
            "params": {"year": year, "unitid": unitid, "q": q, "limit": lim, "offset": off, **(exact or {})},
            "_meta": r}


prefixes = _PREFIXES



def characteristics_raw(*, year=None, unitid=None, q=None, fields=None, limit=20, offset=0,
                         cache=None, no_cache=False) -> dict:
    """IC<year>: institutional characteristics - program offerings, levels, calendar system, open
    admission, full/part-time headcounts, distance education, disability pct, athletics."""
    lo, hi, default = _VERIFIED["characteristics"]
    return _depth_face("characteristics", prefix_year=year, default_year=default, lo=lo, hi=hi,
                       core=_IC_CORE, unitid=unitid, q=q, fields=fields, limit=limit, offset=offset,
                       cache=cache, no_cache=no_cache)


def admissions_raw(*, year=None, unitid=None, q=None, fields=None, limit=20, offset=0,
                   cache=None, no_cache=False) -> dict:
    """ADM<year>: applicants / admitted / enrolled (total, men, women, full/part-time) and the SAT
    / ACT percentile bands of the first-time first-year cohort."""
    lo, hi, default = _VERIFIED["admissions"]
    return _depth_face("admissions", prefix_year=year, default_year=default, lo=lo, hi=hi,
                       core=_ADM_CORE, unitid=unitid, q=q, fields=fields, limit=limit, offset=offset,
                       cache=cache, no_cache=no_cache)


def financial_aid_raw(*, year=None, unitid=None, q=None, fields=None, limit=20, offset=0,
                      cache=None, no_cache=False) -> dict:
    """SFA<ay>: student financial aid - undergraduate headcount, any aid / grant / Pell / loan
    counts, percentages of aided students and average amounts. The stem is the academic year
    (SFA2324 = 2023-24)."""
    lo, hi, default = _VERIFIED["financial_aid"]
    return _depth_face("financial_aid", prefix_year=year, default_year=default, lo=lo, hi=hi,
                       core=_SFA_CORE, unitid=unitid, q=q, fields=fields, limit=limit, offset=offset,
                       cache=cache, no_cache=no_cache)


def graduation_rates_raw(*, year=None, unitid=None, grtype=None, section=None, q=None, fields=None,
                         limit=20, offset=0, cache=None, no_cache=False) -> dict:
    """GR<year>: graduation rates in the LONG form - one row per institution x GRTYPE (cohort type)
    x CHRTSTAT x SECTION/COHORT. THE CODES-VERBATIM LAW: codes as published, no derived rate."""
    lo, hi, default = _VERIFIED["graduation_rates"]
    exact = {}
    if grtype not in (None, ""):
        exact["grtype"] = str(grtype).strip()
    if section not in (None, ""):
        exact["section"] = str(section).strip()
    return _depth_face("graduation_rates", prefix_year=year, default_year=default, lo=lo, hi=hi,
                       core=_GR_CORE, unitid=unitid, q=q, fields=fields, exact=exact, limit=limit,
                       offset=offset, cache=cache, no_cache=no_cache)



def _snake(name):
    s = re.sub(r"[^A-Za-z0-9]+", "_", str(name)).strip("_").lower()
    return s or "col"


def _year(value, what="year"):
    try:
        y = int(value)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="us_ipeds",
                       detail=f"{what} must be a four-digit year (e.g. 2025), got {value!r}")
    if not 1990 <= y <= 2100:
        raise SdkError("usage_error", provider="us_ipeds", detail=f"{what} out of range: {y}")
    return y


def _fetch_zip(name, cache, no_cache):
    """THE TWO-PATH LAW: the new complete-data-files path first, the legacy datacenter path on 404."""
    from ..transport import call_provider

    if not _NAME_RE.match(name):
        raise SdkError("usage_error", provider="us_ipeds", detail=f"not a data-file name: {name!r}")
    tried = []
    for base in (_NEW, _OLD):
        try:
            r = call_provider(provider, "file", {"file_url": base + name}, cache=cache, no_cache=no_cache)
        except SdkError as e:
            if e.code == "upstream_not_found":
                tried.append(base + name)
                continue
            raise
        body = r["data"]
        if isinstance(body, str):
            body = body.encode("latin-1")
        return bytes(body), base + name, r
    raise SdkError("upstream_not_found", provider="us_ipeds",
                   detail=f"{name} not found on the new path or the legacy path ({' | '.join(tried)})")


def _zip_csv(body, name):
    """-> (filename, header[list], data rows[list]) of the first CSV member; UTF-8 with or without BOM."""
    try:
        z = zipfile.ZipFile(io.BytesIO(body))
    except zipfile.BadZipFile:
        raise SdkError("upstream_unavailable", provider="us_ipeds",
                       detail=f"{name} did not answer a zip archive (shape drift)")
    csvs = [n for n in z.namelist() if n.lower().endswith(".csv")]
    if not csvs:
        raise SdkError("upstream_unavailable", provider="us_ipeds", detail=f"{name} carries no CSV member")
    member = csvs[0]
    raw = z.read(member)
    text = raw.decode("utf-8-sig" if raw[:3] == b"\xef\xbb\xbf" else "latin-1", "replace")
    rows = list(csv.reader(io.StringIO(text)))
    if not rows:
        raise SdkError("upstream_unavailable", provider="us_ipeds", detail=f"{name}: empty CSV")
    header = [_snake(h) for h in rows[0]]
    return member, header, rows[1:]


def _window(rows, header, *, q=None, limit=20, offset=0, fields=None):
    """A window over data rows: optional lowercase substring match over ANY cell (slow path)."""
    if q is not None:
        ql = str(q).strip().lower()
        matched = [r for r in rows if any(ql in (c or "").lower() for c in r)]
    else:
        matched = rows
    out = []
    for r in matched[offset:offset + limit]:
        rec = {h: (r[i] if i < len(r) and r[i] != "" else None) for i, h in enumerate(header)}
        if fields:
            rec = {k: rec.get(k) for k in fields}
        out.append(rec)
    return out, len(matched)


def _req_ints(limit, offset, cap):
    try:
        lim, off = int(limit), int(offset)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="us_ipeds",
                       detail=f"limit must be an integer 1-{cap} and offset an integer >= 0")
    if not 1 <= lim <= cap:
        raise SdkError("usage_error", provider="us_ipeds", detail=f"limit must be 1-{cap}, got {lim}")
    if off < 0:
        raise SdkError("usage_error", provider="us_ipeds", detail="offset must be >= 0")
    return lim, off


def institutions_raw(year=2025, *, state=None, q=None, limit=20, offset=0, cache=None, no_cache=False) -> dict:
    """-> {year, file, source_url, count, matched_total, columns, rows[], params, _meta}.
    The HD directory head file: UNITID / EIN / OPEID three official keys, address, Carnegie class,
    control, system. state filters on the STABBR column (exact, case-insensitive); q is a
    lowercase substring over any cell."""
    y = _year(year)
    lim, off = _req_ints(limit, offset, 2000)
    name = _PREFIXES["institutions"][1].format(year=y)
    body, url, r = _fetch_zip(name, cache, no_cache)
    member, header, rows = _zip_csv(body, name)
    if state:
        st = str(state).strip().upper()
        if "stabbr" not in header:
            raise SdkError("upstream_unavailable", provider="us_ipeds", detail=f"{name}: no STABBR column")
        i = header.index("stabbr")
        rows = [x for x in rows if (x[i] or "").strip().upper() == st]
    out, matched = _window(rows, header, q=q, limit=lim, offset=off)
    return {"year": y, "file": name, "member": member, "source_url": url, "count": len(out),
            "matched_total": matched, "rows_total": len(rows), "columns": header, "rows": out,
            "params": {"year": y, "state": state, "q": q, "limit": lim, "offset": off}, "_meta": r}


def default_projection(header):
    """THE COMPLETIONS-PROJECTION LAW. -> (fields, projection): the 14-column core (the race-by-sex
    block is left out); a sheet without the core columns falls back to its own first 14."""
    fields = [c for c in _CORE if c in header]
    if fields:
        return fields, "core"
    return list(header[:14]), "head"


def completions_raw(year=2025, *, q=None, fields=None, limit=20, offset=0, cache=None, no_cache=False) -> dict:
    """-> {year, file, member, source_url, count, matched_total, rows_total, columns, fields,
    projection, rows[], params, _meta}. C<year>_A: awards by institution x CIP program x award
    level. THE COMPLETIONS-PROJECTION LAW: default = the 14-column core; fields projects; each row
    carries awlevel_label beside the verbatim awlevel code (THE CODE-LABEL LAW)."""
    y = _year(year)
    lim, off = _req_ints(limit, offset, 500)
    name = _PREFIXES["completions"][1].format(year=y)
    want = [str(f).strip() for f in str(fields).split(",") if str(f).strip()] if fields else None
    body, url, r = _fetch_zip(name, cache, no_cache)
    member, header, rows = _zip_csv(body, name)
    if want:
        proj, projection = want, "fields"
    else:
        proj, projection = default_projection(header)
    out, matched = _window(rows, header, q=q, limit=lim, offset=off, fields=proj)
    if "awlevel" in proj:
        for rec in out:
            try:
                rec["awlevel_label"] = _AWLEVEL.get(int(rec.get("awlevel") or -1))
            except (TypeError, ValueError):
                rec["awlevel_label"] = None
    return {"year": y, "file": name, "member": member, "source_url": url, "count": len(out),
            "matched_total": matched, "rows_total": len(rows), "columns": header, "fields": proj,
            "projection": projection, "rows": out,
            "params": {"year": y, "q": q, "fields": fields, "limit": lim, "offset": off}, "_meta": r}


def _strip_excel_quotes(v):
    """`="01.0000"` -> 01.0000 (THE CIP-QUOTED-CSV LAW)."""
    s = (v or "").strip()
    m = re.match(r'^="?(.*?)"?$', s)
    return m.group(1) if m else s


def _csv_op(url, cache, no_cache):
    from ..transport import call_provider

    r = call_provider(provider, "csv", {"csv_url": url}, cache=cache, no_cache=no_cache)
    body = r["data"]
    if isinstance(body, str):
        body = body.encode("latin-1")
    return body, r


def cip_raw(q=None, *, level=None, limit=20, offset=0, cache=None, no_cache=False) -> dict:
    """-> {file, source_url, count, matched_total, rows_total, columns, rows[], params, _meta}.
    The CIP 2020 code list (Files/CIPCode2020.csv, 2,848 rows): code, title, definition, cross
    references, at three levels (level=2|4|6 filters the code length). q is a lowercase substring
    over any cell. Codes are unquoted from the Excel `="…"` wrapper."""
    lim, off = _req_ints(limit, offset, 2000)
    if level is not None and str(level) not in ("2", "4", "6"):
        raise SdkError("usage_error", provider="us_ipeds", detail=f"level must be 2, 4 or 6, got {level!r}")
    url = _CIP + "CIPCode2020.csv"
    body, r = _csv_op(url, cache, no_cache)
    rows = list(csv.reader(io.StringIO(body.decode("utf-8-sig", "replace"))))
    header = [_snake(h) for h in rows[0]]
    data = []
    for raw in rows[1:]:
        rec = {h: (raw[i] if i < len(raw) else "") for i, h in enumerate(header)}
        rec["cipcode"] = _strip_excel_quotes(rec.get("cipcode"))
        rec["cipfamily"] = _strip_excel_quotes(rec.get("cipfamily"))
        if level is not None:
            code = rec["cipcode"].replace(".", "")
            if len(code) != int(level):
                continue
        data.append(rec)
    matched = data
    if q is not None:
        ql = str(q).strip().lower()
        matched = [x for x in data if any(ql in str(v or "").lower() for v in x.values())]
    out = matched[off:off + lim]
    return {"file": "CIPCode2020.csv", "source_url": url, "count": len(out), "matched_total": len(matched),
            "rows_total": len(data), "columns": header, "rows": out,
            "params": {"q": q, "level": level, "limit": lim, "offset": off}, "_meta": r}


_NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"


def _xlsx_sheets(raw):
    z = zipfile.ZipFile(io.BytesIO(raw))
    shared = []
    if "xl/sharedStrings.xml" in z.namelist():
        shared = ["".join(t.text or "" for t in si.iter(_NS + "t")) for si in ET.fromstring(z.read("xl/sharedStrings.xml"))]
    rels = {r.get("Id"): r.get("Target") for r in ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))}
    out = []
    for s in ET.fromstring(z.read("xl/workbook.xml")).iter(_NS + "sheet"):
        fn = "xl/" + rels[s.get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id")].lstrip("/").replace("xl/", "")
        rows = []
        for _ev, el in ET.iterparse(io.BytesIO(z.read(fn)), events=("end",)):
            if el.tag == _NS + "row":
                row = []
                for c in el.findall(_NS + "c"):
                    v = c.find(_NS + "v")
                    row.append((shared[int(v.text)] if c.get("t") == "s" else v.text) if v is not None and v.text is not None else None)
                rows.append(row)
                el.clear()
        out.append((s.get("name"), rows))
    return out


def cip_soc_raw(q=None, *, sheet="CIP-SOC", limit=20, offset=0, cache=None, no_cache=False) -> dict:
    """-> {file, sheet, sheets[], count, matched_total, rows_total, columns, rows[], params, _meta}.
    The CIP 2020 -> SOC 2018 crosswalk (Files/CIP2020_SOC2018_Crosswalk.xlsx, six data sheets:
    CIP-SOC, SOC-CIP, New CIP, New SOC, Added Matches, Unmatched CIP Codes, Unmatched SOC Codes).
    Rows are [cip2020code, cip2020title, soc2018code, soc2018title]; `NO MATCH` rows carry the
    sentinel codes 99-9999 / 99.9999. q is a lowercase substring over any cell."""
    lim, off = _req_ints(limit, offset, 2000)
    url = _CIP + "CIP2020_SOC2018_Crosswalk.xlsx"
    body, r = _csv_op(url, cache, no_cache)
    try:
        sheets = _xlsx_sheets(body)
    except (zipfile.BadZipFile, KeyError) as e:
        raise SdkError("upstream_unavailable", provider="us_ipeds", detail=f"crosswalk xlsx unreadable: {e!r}")
    names = [n for n, _ in sheets]
    hit = next(((n, rows) for n, rows in sheets if n == sheet), None)
    if hit is None:
        raise SdkError("usage_error", provider="us_ipeds",
                       detail=f"sheet must be one of {', '.join(n for n in names if n != 'File Guide')}, got {sheet!r}")
    header = [_snake(h) for h in hit[1][0]]
    data = []
    for raw in hit[1][1:]:
        rec = {h: (raw[i] if i < len(raw) else None) for i, h in enumerate(header)}
        if any(v not in (None, "") for v in rec.values()):
            data.append(rec)
    matched = data
    if q is not None:
        ql = str(q).strip().lower()
        matched = [x for x in data if any(ql in str(v or "").lower() for v in x.values())]
    out = matched[off:off + lim]
    return {"file": "CIP2020_SOC2018_Crosswalk.xlsx", "source_url": url, "sheet": sheet,
            "sheets": [n for n in names if n != "File Guide"], "count": len(out),
            "matched_total": len(matched), "rows_total": len(data), "columns": header, "rows": out,
            "params": {"q": q, "sheet": sheet, "limit": lim, "offset": off}, "_meta": r}

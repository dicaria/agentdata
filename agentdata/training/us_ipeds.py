"""us_ipeds — U.S. NCES Integrated Postsecondary Education Data System (IPEDS): the higher-education
institution directory, the completions (awards) file, and the Classification of Instructional
Programs (CIP 2020) with its CIP→SOC occupation crosswalk (keyless).

training faces (born 0.3.122 = batch E56 under company; moved to the training domain at its 0.3.124 founding,
batch E58 — the education / skills / qualification cluster; the training-line batch;
book 80 continued — probes tmp/probe-e56/).

`us_ipeds_institutions --year 2025 --state AL`
`us_ipeds_completions --year 2025 --q "01.0999" --limit 5`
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

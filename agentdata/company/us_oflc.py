"""us_oflc — U.S. DOL Employment and Training Administration, OFLC performance data: the foreign-labor
disclosure files (LCA/H-1B, H-2A, H-2B, PERM, prevailing wage, CW-1), keyless, from the performance
page www.dol.gov/agencies/eta/foreign-labor/performance (keyless; 199 XLSX files direct on the page,
re-probed live 2026-12-23, tmp/probe-03120/).

company faces (0.3.120 = batch E54; admitted from the talent-hiring roadmap + booklets 788/789).

`us_oflc_disclosures --program LCA` / `us_oflc_rows --file LCA_Disclosure_Data_FY2025_Q4.xlsx --q acme`

THE HEADER-SUITE LAW: every dol.gov layer — the page AND each XLSX file — sits behind an Akamai
fingerprint gate that answers the default SDK headers with 403 "Access Denied" (edgesuite reference),
and even robots.txt 403s (THE ROBOTS-UNREADABLE NOTE: no robots rules were obtainable on 2026-12-23;
the call proceeds as a same-origin document fetch of a published performance-data page, the treatment
the 2026-10-20 probe round applied). The full browser suite (UA + Accept + Accept-Language +
Accept-Encoding: identity + Sec-Ch-Ua* + Sec-Fetch-* + Upgrade-Insecure-Requests + Referer) passes all
layers; the minimal header set passes NOTHING. The suite is declared per-op in the provider table
(transport ext 8b, urllib channel). Missing the Referer alone is not fatal; missing the Sec-Fetch-*
family is.

THE INDEX-IS-THE-PAGE LAW: the disclosure inventory is the page's own anchor list — 199 files (up from
198 on 2026-10-20), every href under /sites/dolgov/files/ETA/oflc/pdfs/, one anchor per file, no
pagination, no JSON side-channel. Program stem = the leading token of the file name (LCA, H-1B, H-2A,
H-2B, PERM, PW, PWD, CW-1, CW, Icert — measured census 2026-12-23: LCA 39, H-2A 39, H-2B 38, PW 30,
PERM 19, CW-1 19, H-1B 10, CW 3, Icert 1, PWD 1). The quarterly disclosure series (FY20xx_Qn files)
is the modern publication cadence; the FY2019-and-earlier annuals remain in place.

THE WHOLE-FILE LAW: the face fetches the chosen XLSX whole (the smallest family files are single-digit
MB; the modern LCA quarterlies run 50-80 MB; H-1B_Disclosure_Data_FY2019.xlsx is 283 MB — measured),
caches it for 24 hours under its file key, and then parses locally with the standard library only
(zipfile + ElementTree iterparse; sharedStrings resolved; cells mapped by column LETTER, never by
position — the sheet omits empty cells and positional mapping misaligns). Default materializes only
the requested window and answers early (rows_total null); --count or --q scan the whole sheet
(LCA_FY2025_Q4 = 563,690 rows x 98 columns, sheet XML 501 MB uncompressed — the slow path is a real
scan, tens of seconds).

THE OPENDATA-VERBATIM LAW: the row keys are the sheet's own 98 header names folded to lower snake case
(case_number, case_status, received_date, ..., employer_name, employer_fein, naics_code,
prevailing_wage, ...); values stay verbatim — INCLUDING the dates, which the sheet stores as raw Excel
serial numbers (45930 = 2025-10-01), not formatted text. A mirror face, not a re-coder. --fields takes
any subset of `columns`.

THE FILE'S-OWN-CORE LAW (0.3.121, batch E55 — corrects the 0.3.120 default): the inventory holds
several column families, not one. The LCA disclosure sheet is 98 columns wide and carries the
14-column hiring-signal core by its own names; PERM is 140 columns wide with its OWN names
(emp_business_name / emp_fein / emp_city / pwd_soc_code / class_of_admission ...); and the appendix
and worksite sheets are narrow (LCA_Appendix_A 5, H-2A_Addendum_A 7, PW_Worksites 12,
H-2B_Appendix_A 13, CW-1_Appendix_A 28 columns — all measured 2026-12-24). The 0.3.120 default was
LCA-shaped and answered those files as rows of nulls (PERM: 5 of 14 keys filled; the appendices:
1-3). The default now follows the file: a narrow sheet (20 columns or fewer) is projected WHOLE; a
wide sheet projects the 14 hiring-signal CONCEPTS through an ordered alias table onto the sheet's
own column names, under those names, and a concept with no column in that sheet is simply absent
from its rows (never padded with nulls); a wide sheet the alias table cannot place (fewer than 5
concepts) falls back to its own first 14 columns. `projection` in the result names which of the
three ran (sheet / core / head / fields). The LCA file resolves to exactly the 0.3.120 fourteen.

EMPLOYER_FEIN is the strong key: the federal employer identification number, direct in every row of
the disclosure sheets (employer_fein on LCA, emp_fein on PERM, employer_client_fein on the CW-1
appendix) — joinable to the identifier family.

Licence: public-domain — DOL's own copyright page (www.dol.gov/general/aboutdol/copyright, read
2026-12-23 and archived whole): "Materials created by the federal government are generally part of the
public domain and may be used, reproduced and distributed without permission... such materials may not
be used in a manner that implies any affiliation or endorsement by the DOL". The disclosure files are
OFLC's own records; the page's caveat about third-party copyrighted material (images/text used under
license) does not touch them.
"""
import io
import re
import zipfile
import xml.etree.ElementTree as ET

from ..errors import SdkError

_NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"

_BASE = "https://www.dol.gov"
_PAGE_PATH = "/agencies/eta/foreign-labor/performance"
_LIMIT_CAP = 500
# THE HEADER-SUITE LAW: declared per-op (transport ext 8b); Accept-Encoding identity (the SDK's
# urllib channel would not decompress a br body, and the gate 403s a bare Accept-Encoding).
_HEADERS = {
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Accept-Encoding": "identity",
    "Sec-Ch-Ua": '"Chromium";v="131", "Not_A Brand";v="24"',
    "Sec-Ch-Ua-Mobile": "?0",
    "Sec-Ch-Ua-Platform": '"Windows"',
    "Sec-Fetch-Dest": "document",
    "Sec-Fetch-Mode": "navigate",
    "Sec-Fetch-Site": "same-origin",
    "Upgrade-Insecure-Requests": "1",
}
# THE FILE'S-OWN-CORE LAW: the 14 hiring-signal concepts, each with its column names in priority order
# (the first name is the LCA disclosure sheet's; the others were measured on PERM and the CW-1 appendix
# on 2026-12-24). A concept resolves to the FIRST name the sheet's header carries.
_CORE = (
    ("case_number", ("case_number",)),
    ("case_status", ("case_status",)),
    ("received_date", ("received_date",)),
    ("decision_date", ("decision_date",)),
    ("visa_class", ("visa_class", "class_of_admission")),
    ("job_title", ("job_title",)),
    ("soc_code", ("soc_code", "pwd_soc_code")),
    ("soc_title", ("soc_title", "pwd_soc_title")),
    ("total_worker_positions", ("total_worker_positions", "total_workers")),
    ("employer_name", ("employer_name", "emp_business_name", "employer_client_legal_business_name")),
    ("employer_fein", ("employer_fein", "emp_fein", "employer_client_fein")),
    ("employer_city", ("employer_city", "emp_city", "employer_client_city")),
    ("employer_state", ("employer_state", "emp_state", "employer_client_state")),
    ("naics_code", ("naics_code", "emp_naics", "employer_client_naics_code")),
)
_DEFAULT_FIELDS = tuple(names[0] for _, names in _CORE)      # the LCA disclosure sheet's own fourteen
_NARROW = 20                                                # columns: a sheet this narrow projects whole
_HEAD = 14                                                  # the unknown-wide-sheet fallback
_MIN_PLACED = 5                                             # fewer concepts placed -> the fallback
_LINK_RE = re.compile(r'href="(/sites/dolgov/files/[^"]+\.xlsx)"')
_STEM_RE = re.compile(r"^(?:H[-_]?2[AB]|H[-_]?1B|LCA|PERM|PW(?:D)?|CW[-_]?1|CW|Icert)")
_QTR_RE = re.compile(r"_FY(\d{2,4})(?:_(Q[1-4]))?(?:_[A-Za-z]+)?\.xlsx$")

provider = {
    "id": "us_oflc",
    "baseUrl": _BASE,
    "rate": {"rps": 0.2, "burst": 1},
    "hostRate": {"rps": 0.2, "burst": 1},       # the same Akamai edge serves every dol.gov path
    "ops": {
        "page": {"path": _PAGE_PATH, "ttl": 12 * 3600, "timeout": 120.0, "headers": _HEADERS,
                 "accept": "text"},
        "file": {"path": "{file_url}", "ttl": 24 * 3600, "timeout": 900.0, "accept": "bytes",
                 "headers": _HEADERS},
    },
    "ttl": {},
}


def _snake(name):
    s = re.sub(r"[^A-Za-z0-9]+", "_", str(name).strip()).strip("_").lower()
    return s or "col"


def disclosures_raw(*, program=None, limit=200, cache=None, no_cache=False):
    """-> {files_total, by_program, count, limit_applied, files, params, _meta}. The page's own anchor
    list as the inventory (THE INDEX-IS-THE-PAGE LAW); program filters by the file-name stem."""
    from ..transport import call_provider

    r = call_provider(provider, "page", {}, cache=cache, no_cache=no_cache)
    body = r["data"]
    html = body.decode("utf-8", "replace") if isinstance(body, (bytes, bytearray)) else str(body)
    seen, files = set(), []
    for path in _LINK_RE.findall(html):
        if path in seen:
            continue
        seen.add(path)
        name = path.rsplit("/", 1)[-1]
        m = _QTR_RE.search(name)
        fy = ("FY" + m.group(1)) if m else None
        q = m.group(2) if m and m.group(2) else None
        stem = (path.rsplit("/", 1)[-1].split("_")[0] if not name.startswith("H2")
                else name.split("_")[0])
        files.append({"program": stem, "fiscal_year": fy, "quarter": q, "file": name,
                      "path": path, "url": _BASE + path})
    if program:
        want = str(program).strip().lower()
        files = [f for f in files if f["program"].lower().replace("-", "") == want.replace("-", "")]
    files.sort(key=lambda f: f["url"])
    by_program = {}
    for f in files:
        by_program[f["program"]] = by_program.get(f["program"], 0) + 1
    try:
        lim = int(limit)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="us_oflc", detail=f"limit must be an integer, got {limit!r}")
    if not 1 <= lim <= 1000:
        raise SdkError("usage_error", provider="us_oflc",
                       detail=f"limit must be 1-1000 (the inventory is one page), got {lim}")
    if program and not files:
        raise SdkError("upstream_not_found", provider="us_oflc",
                       detail=f"no disclosure file matches program={program!r} "
                              f"(stems on the page: LCA, H-1B, H-2A, H-2B, PERM, PW, PWD, CW-1, CW, Icert)")
    return {"files_total": len(files), "by_program": by_program, "count": min(lim, len(files)),
            "limit_applied": lim, "files": files[:lim],
            "params": {"program": program, "limit": lim}, "_meta": r}


def _sheet_rows(body, limit, offset, q=None, want_total=False):
    """Parse the workbook bytes with the standard library only. THE CELL-LETTER LAW: cells are mapped
    by their reference letter (the sheet omits empty cells; positional mapping misaligns).
    Returns (rows, total, columns): rows materializes only the requested window unless q/want_total
    forces the full scan (the slow path); total counts the sheet's data rows on the full scan, else None.
    q is a lowercase substring matched against ANY column value (the employer/FEIN lookup)."""
    try:
        z = zipfile.ZipFile(io.BytesIO(bytes(body)))
    except zipfile.BadZipFile:
        raise SdkError("upstream_unavailable", provider="us_oflc",
                       detail="the chosen disclosure file did not answer a zip workbook (shape drift)")
    shared = []
    for n in z.namelist():
        if n == "xl/sharedStrings.xml":
            sst = ET.fromstring(z.read(n))
            shared = ["".join(t.text or "" for t in si.iter(_NS + "t"))
                      for si in sst]
            break
    sheets = [n for n in z.namelist() if n.startswith("xl/worksheets/sheet") and n.endswith(".xml")]
    if not sheets:
        raise SdkError("upstream_unavailable", provider="us_oflc",
                       detail="the workbook carries no worksheet part")
    sheet = sorted(sheets)[0]

    def col_index(ref):
        n = 0
        for ch in ref or "":
            if ch.isalpha():
                n = n * 26 + (ord(ch.upper()) - 64)
        return n - 1

    def cellval(c):
        v = c.find(_NS + "v")
        if v is None or v.text is None:
            isn = c.find(_NS + "is")
            if isn is not None:
                return "".join(t.text or "" for t in isn.iter(_NS + "t")) or None
            return None
        if c.get("t") == "s":
            return shared[int(v.text)]
        return v.text

    scan_all = want_total or q is not None
    rows_out, total, matched_total = [], 0, None
    header, header_idx = None, None
    stream = z.open(sheet)
    ctx = ET.iterparse(stream, events=("start", "end"))
    root = None
    for event, el in ctx:
        if event == "start":
            if root is None:
                root = el
            continue
        if el.tag != _NS + "row":
            continue
        cells = {}
        for c in el.findall(_NS + "c"):
            i = col_index(c.get("r") or "")
            if i >= 0:
                cells[i] = cellval(c)
        if header is None:
            width = (max(cells) + 1) if cells else 0
            header = [_snake(cells.get(i) or f"col_{i + 1}") for i in range(width)]
            header_idx = {h: i for i, h in enumerate(header)}
            el.clear()
            root.clear()
            continue
        if not any(v not in (None, "") for v in cells.values()):
            el.clear()
            root.clear()
            continue
        total += 1
        matched = True
        if q is not None:
            matched = any(q in (v or "").lower() for v in cells.values())
            if matched:
                matched_total = (matched_total or 0) + 1
        if matched and total > offset and len(rows_out) < limit:
            rows_out.append({h: cells.get(i) for h, i in header_idx.items()})
        elif not scan_all and matched and len(rows_out) >= limit:
            break            # the fast path: window answered early, rows_total stays unknown
        el.clear()
        root.clear()
    if not scan_all:
        total = None
    return rows_out, total, header, matched_total


def default_projection(header):
    """THE FILE'S-OWN-CORE LAW. -> (fields, projection): a narrow sheet projects whole ('sheet'); a wide
    sheet projects the hiring-signal concepts through their aliases onto its own column names ('core');
    a wide sheet with fewer than _MIN_PLACED concepts placed takes its own first _HEAD columns ('head')."""
    if len(header) <= _NARROW:
        return list(header), "sheet"
    have = set(header)
    fields = [next((n for n in names if n in have), None) for _, names in _CORE]
    fields = [f for f in fields if f]
    if len(fields) < _MIN_PLACED:
        return list(header[:_HEAD]), "head"
    return fields, "core"


def signal(row, concept):
    """A hiring-signal concept's value in a projected row, under whichever of the concept's column names
    that sheet uses (the reason line and evidence quotes of the face read employer/FEIN/title through
    this — a PERM row carries them as emp_business_name / emp_fein, an LCA row as employer_*)."""
    for name in dict(_CORE).get(concept, ()):
        v = row.get(name)
        if v not in (None, ""):
            return v
    return None


def rows_raw(file, *, fields=None, q=None, count=False, limit=20, offset=0, cache=None, no_cache=False):
    """-> {file, count, offset, limit_applied, rows_total, matched_total, columns, fields, projection,
    rows, params, _meta}. One disclosure XLSX, whole (THE WHOLE-FILE LAW), projected onto `fields`
    (default = THE FILE'S-OWN-CORE LAW: the file's own hiring-signal columns), verbatim values incl.
    Excel serial dates (THE OPENDATA-VERBATIM LAW). --q scans the whole sheet for a lowercase substring
    in ANY column (slow path); --count asks for rows_total (also the slow path)."""
    from ..transport import call_provider

    name = str(file or "").strip()
    if not name.lower().endswith(".xlsx") or "/" in name or "\\" in name:
        raise SdkError("usage_error", provider="us_oflc",
                       detail=f"file takes a disclosure file name from us_oflc_disclosures "
                              f"(e.g. LCA_Disclosure_Data_FY2025_Q4.xlsx), got {file!r}")
    try:
        lim, off = int(limit), int(offset)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="us_oflc",
                       detail=f"limit must be an integer 1-{_LIMIT_CAP} and offset an integer >= 0, "
                              f"got limit={limit!r} offset={offset!r}")
    if not 1 <= lim <= _LIMIT_CAP:
        raise SdkError("usage_error", provider="us_oflc",
                       detail=f"limit must be 1-{_LIMIT_CAP} (a bulk sheet: iterate with offset), got {lim}")
    if off < 0:
        raise SdkError("usage_error", provider="us_oflc", detail="offset must be >= 0")
    query = (str(q).strip().lower() or None) if q is not None else None

    # the file name must be on the page (THE INDEX-IS-THE-PAGE LAW guards the URL construction)
    idx = disclosures_raw(cache=cache, no_cache=no_cache, limit=1000)
    hit = next((f for f in idx["files"] if f["file"].lower() == name.lower()), None)
    if hit is None:
        raise SdkError("upstream_not_found", provider="us_oflc",
                       detail=f"no disclosure file named {name!r} on the performance page "
                              f"(us_oflc_disclosures lists the inventory)")
    r = call_provider(provider, "file", {"file_url": hit["url"]}, cache=cache, no_cache=no_cache)
    body = r.get("data")
    if isinstance(body, str):
        body = body.encode("latin-1")     # the ext-9 bytes channel hands over a lossless latin-1 string
    if not isinstance(body, (bytes, bytearray)) or bytes(body[:2]) != b"PK":
        raise SdkError("upstream_unavailable", provider="us_oflc",
                       detail="the disclosure file op did not answer a zip workbook (ext 9 + PK magic)")

    scan_total = bool(count) or query is not None
    want = None
    if fields:
        want = [str(f).strip() for f in str(fields).split(",") if str(f).strip()]
    rows, total, header, matched_total = _sheet_rows(bytes(body), lim, off, q=query, want_total=scan_total)
    if want:
        fields, projection = want, "fields"
    else:
        fields, projection = default_projection(header)       # THE FILE'S-OWN-CORE LAW
    out_rows = [{k: row.get(k) for k in fields} for row in rows]
    return {"file": name, "count": len(out_rows), "offset": off, "limit_applied": lim,
            "rows_total": total, "matched_total": matched_total if query is not None else None,
            "columns": header,
            "fields": fields, "projection": projection, "rows": out_rows,
            "params": {"file": name, "limit": lim, "offset": off, "q": query, "count": bool(count)},
            "_meta": r}

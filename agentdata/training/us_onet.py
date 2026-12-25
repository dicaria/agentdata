"""us_onet — O*NET Resource Center occupational database: the whole O*NET 31.1 database as one CSV
bundle (www.onetcenter.org, keyless; db_31_1_csv.zip = 16,239,249 bytes, 48 tables, re-probed live
2026-12-23, tmp/probe-03120/).

training face (born 0.3.120 = batch E54 under economy, moved to the training domain at its 0.3.124 founding,
batch E58; admitted from research booklet 761's course-building mapping —
the occupations/skills taxonomy behind hiring signals and training curricula).

`us_onet_database` / `us_onet_database --table occupation_data` /
`us_onet_database --table occupation_data --q "robot"`

THE CSV-VARIANT LAW: the database page lists ten bundle variants (csv, excel, json, jsonld, nt,
rdfxml, turtle, mssql, mysql, oracle — measured 2026-12-23). The face rides the CSV bundle only:
stdlib csv reads it natively, and the variant is pinned by version so a bundle fetch is reproducible.
The tables are the publisher's own snake_case names (occupation_data, task_statements, task_ratings,
skills, knowledge, work_activities, work_context, work_styles, education, software_skills, ...48).

THE WHOLE-BUNDLE LAW: the zip is fetched whole (16.2 MB measured), cached 7 days under its version
key, and each call reads only the chosen member from the archive. Without --table the face answers
the table inventory (name, file, bytes, header row) by reading each member's first line. With --table
the answer is the table verbatim: the publisher's own header names as keys (O*NET-SOC Code, Title,
Description on occupation_data — mixed-case, verbatim, NOT re-cased), values verbatim; the full scan
counts rows_total while the --limit window materializes; --q is a lowercase substring over any
column; --fields projects onto a subset of the table's columns.

THE VERSION-IS-ON-THE-PAGE LAW: the current database version is parsed from the page's own links
(db_31_1_csv.zip -> 31.1); a page without a csv bundle link is an upstream_unavailable, never a guess
or a hardcoded version. Version bumps are quarterly; the cache key carries the version, so a bump is
a fresh fetch, not a stale answer.

Licence: cc-by-4.0 — declared twice in band: the licence page (www.onetcenter.org/license.html,
archived 2026-12-23: "the content of the O*NET Resource Center website is licensed under a Creative
Commons Attribution 4.0 International License... credit this website and the U.S. Department of
Labor, Employment and Training Administration as the original source") and the database page's own
machine-readable JSON-LD ("license": "https://creativecommons.org/licenses/by/4.0/"). Robots
(www.onetcenter.org/robots.txt, read in full 2026-12-23): rate paths, /exit, /share/, jobinfo,
localjobs and /demo are disallowed — /database.html, /license.html and /dl_files/database/ are not.
Correction on the record: the license-tier draft graded O*NET T1 public-domain "known-declared";
the actual licence text says CC BY 4.0 — T2, attribution required.
"""
import csv
import io
import re
import zipfile

from ..errors import SdkError

_BASE = "https://www.onetcenter.org"
_PAGE_PATH = "/database.html"
_LIMIT_CAP = 1000
_VERSION_RE = re.compile(r"/dl_files/database/db_(\d+)_(\d+)_csv\.zip")

provider = {
    "id": "us_onet",
    "baseUrl": _BASE,
    "rate": {"rps": 1, "burst": 1},
    "hostRate": {"rps": 1, "burst": 1},
    "ops": {
        "page": {"path": _PAGE_PATH, "ttl": 12 * 3600, "timeout": 120.0, "accept": "text"},
        "zip": {"path": "{zip_path}", "ttl": 7 * 24 * 3600, "timeout": 600.0, "accept": "bytes"},
    },
    "ttl": {},
}


def _version_and_path(html):
    m = _VERSION_RE.search(html or "")
    if not m:
        raise SdkError("upstream_unavailable", provider="us_onet",
                       detail="the database page no longer links a csv bundle (upstream shape drift)")
    # the absolute-URL channel (ext 10): the substituted value is itself the full URL, so the
    # root-relative link is not path-template-escaped
    return f"{m.group(1)}.{m.group(2)}", _BASE + m.group(0)


def _read_zip(body):
    try:
        return zipfile.ZipFile(io.BytesIO(bytes(body)))
    except zipfile.BadZipFile:
        raise SdkError("upstream_unavailable", provider="us_onet",
                       detail="the bundle op did not answer a zip archive (shape drift)")


def database_raw(*, table=None, q=None, fields=None, limit=20, offset=0, count=False,
                 cache=None, no_cache=False):
    """-> without table: {version, tables, count, params, _meta}; with table: {version, table,
    count, offset, limit_applied, rows_total, columns, fields, rows, params, _meta}.
    THE WHOLE-BUNDLE LAW: one fetch, one member read per call; verbatim keys and values."""
    from ..transport import call_provider

    try:
        lim, off = int(limit), int(offset)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="us_onet",
                       detail=f"limit must be an integer 1-{_LIMIT_CAP} and offset an integer >= 0, "
                              f"got limit={limit!r} offset={offset!r}")
    if not 1 <= lim <= _LIMIT_CAP:
        raise SdkError("usage_error", provider="us_onet",
                       detail=f"limit must be 1-{_LIMIT_CAP} (a bulk table: iterate with offset), got {lim}")
    if off < 0:
        raise SdkError("usage_error", provider="us_onet", detail="offset must be >= 0")

    r = call_provider(provider, "page", {}, cache=cache, no_cache=no_cache)
    body = r["data"]
    html = body.decode("utf-8", "replace") if isinstance(body, (bytes, bytearray)) else str(body)
    version, zip_path = _version_and_path(html)
    zr = call_provider(provider, "zip", {"zip_path": zip_path}, cache=cache, no_cache=no_cache)
    zbody = zr.get("data")
    if isinstance(zbody, str):
        zbody = zbody.encode("latin-1")
    z = _read_zip(zbody)
    members = sorted(n for n in z.namelist() if n.lower().endswith(".csv"))

    if table is None:
        tables = []
        for n in members:
            with z.open(n) as f:
                first = f.readline().decode("utf-8-sig", "replace").rstrip("\r\n")
            tables.append({"table": n.split("/", 1)[-1][:-4], "file": n,
                           "bytes": z.getinfo(n).file_size,
                           "header": next(csv.reader(io.StringIO(first)))})
        return {"version": version, "tables": tables, "count": len(tables),
                "params": {"table": None, "limit": lim}, "_meta": r}

    want = str(table).strip().lower()
    member = next((n for n in members if n.split("/", 1)[-1][:-4].lower() == want), None)
    if member is None:
        raise SdkError("upstream_not_found", provider="us_onet",
                       detail=f"no table named {table!r} in the O*NET {version} csv bundle "
                              f"(us_onet_database without --table lists the inventory)")
    needle = (str(q).strip().lower() or None) if q is not None else None
    projection = None
    if fields:
        projection = [str(f).strip() for f in str(fields).split(",") if str(f).strip()]

    scan_all = bool(count) or needle is not None
    rows, total, header, matched_total = [], 0, None, None
    with z.open(member) as f:
        reader = csv.reader(io.TextIOWrapper(f, encoding="utf-8-sig", errors="replace"))
        try:
            header = next(reader)
        except StopIteration:
            raise SdkError("upstream_unavailable", provider="us_onet",
                           detail=f"the {table!r} member carries no header row")
        for cells in reader:
            if not any(c.strip() for c in cells):
                continue
            total += 1
            full = dict(zip(header, cells))
            matched = True
            if needle is not None:
                matched = any(needle in (v or "").lower() for v in full.values())
                if matched:
                    matched_total = (matched_total or 0) + 1
            if matched:
                if total > off and len(rows) < lim:
                    rows.append({k: full.get(k) for k in (projection or header)} if projection else full)
                elif not scan_all and len(rows) >= lim:
                    break            # the fast path: window answered early, rows_total stays unknown
    if not scan_all:
        total = None
    return {"version": version, "table": member.split("/", 1)[-1][:-4], "count": len(rows),
            "offset": off, "limit_applied": lim, "rows_total": total,
            "matched_total": matched_total if needle is not None else None, "columns": header,
            "fields": projection or header, "rows": rows,
            "params": {"table": want, "q": needle, "limit": lim, "offset": off, "count": bool(count)},
            "_meta": zr}

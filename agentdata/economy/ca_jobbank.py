"""ca_jobbank — Job Bank, Canada's national job board (ESDC), through its open-data monthly bulk
archive (open.canada.ca CKAN dataset ea639e28-c0fc-48bf-b5dd-b8899bd43072, "Job Postings Advertised
on Canada's National Job Bank Website"; keyless; 94 monthly bilingual CSV resources, refreshed
monthly).

economy face (0.3.112 = batch E46; admitted from research booklet 788, re-probed live 2026-12-16,
tmp/probe-jobs-03112/ probe1 + probe4 + probe5).

`ca_jobbank_postings_bulk --month 2026-11`

THE NO-EMPLOYER-COLUMN LAW (booklet 788's own, verified in the archived head): the file anonymizes
the employer — column 0 is "WIC Job Location Snapshot ID" and no column names a company, so this
face CANNOT answer "which jobs does company X post" (the company faces do that); it is a
LABOUR-MARKET face: occupation x region x wage for everything advertised nationally in a month.
That is why it sits in the economy domain.

THE WHOLE-FILE LAW: the resource download URL lives on open.canada.ca (the Crawl-delay-20 host, the
provider's own bucket shared with ca_opencanada/ca_osb) and 302s to an Azure Blob (SAS-signed); the
November 2026 file is 62,184,232 bytes (Content-Range live, probe5), UTF-16LE with a BOM, tab
separated. The face fetches the whole file (transport extension 10 absolute-URL op + extension 9
bytes, the ca_osb shape), caches it for 24 hours under its month/language key, and then parses
locally: csv.reader over the decoded text, the first row is the 65-column header, "NA" and
"*No data" normalize to null, only the requested window (offset + limit) is materialized.

THE OPENDATA-VERBATIM LAW: the row keys are the publisher's own 65 header names folded to snake case
(snapshot_id, job_title, noc2016_code, noc2016_name, noc21_code, noc21_name, first_posting_date,
vacancies, official_language, education, experience, naics, province, city, postal_code,
economic_region, employment_type, employment_term, salary_minimum, salary_maximum, salary_per,
hours_min, hours_max, ...); values stay verbatim ("$40,000.00 annually", "2026/11/02", Yes/No) —
a mirror face, not a re-coder.

Licence: in band — the dataset declares license_id ca-ogl-lgo, license_title "Open Government
Licence - Canada" (the strongest evidence class, the same as the E45 catalogue face).
Robots (read in full, 2026-12-16, before any call): open.canada.ca declares Crawl-delay: 20 ->
0.05 rps / burst 1, one provider bucket over the hosts the two ops touch. TTL: dataset 24h
(the resource roll happens monthly), file 24h.
"""
import csv
import io
import re

from ..errors import SdkError

_BASE = "https://open.canada.ca"
_DATASET_ID = "ea639e28-c0fc-48bf-b5dd-b8899bd43072"
_MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August",
           "September", "October", "November", "December")
_MONTH_RE = re.compile(r"^(\d{4})-(0[1-9]|1[0-2])$")
_LANGS = ("en", "fr")
_LIMIT_CAP = 1000
# THE OPENDATA-VERBATIM LAW: the publisher's 65 header names -> the row's snake-case keys, in order
_COLUMNS = (("WIC Job Location Snapshot ID", "snapshot_id"), ("Job Title", "job_title"),
            ("Original Job Title", "original_job_title"), ("NOC 2016 Code", "noc2016_code"),
            ("NOC 2016 Code Name", "noc2016_name"), ("NOC21 Code", "noc21_code"),
            ("NOC21 Code Name", "noc21_name"), ("External Indicator", "external_indicator"),
            ("First Posting Date", "first_posting_date"), ("Vacancy Count", "vacancies"),
            ("Official Language", "official_language"), ("Education LOS", "education"),
            ("Experience Level", "experience"), ("Government Type", "government_type"),
            ("Placement Agency", "placement_agency"), ("NAICS", "naics"),
            ("Province/Territory", "province"), ("City", "city"),
            ("Work Location Postal Code", "postal_code"), ("Economic  Region", "economic_region"),
            ("Various Location", "various_location"), ("Employment Type", "employment_type"),
            ("Employment Term", "employment_term"), ("Salary Condition Detail", "salary_detail"),
            ("Salary Per", "salary_per"), ("Salary Minimum", "salary_minimum"),
            ("Salary Maximum", "salary_maximum"), ("Commission PER", "commission_per"),
            ("Commission Type", "commission_type"), ("Hours Per", "hours_per"),
            ("Hours Minimum", "hours_min"), ("Hours Maximum", "hours_max"), ("Work Hours", "work_hours"))

provider = {
    "id": "ca_jobbank",
    "baseUrl": _BASE,
    "rate": {"rps": 0.05, "burst": 1},          # robots Crawl-delay: 20
    "hostRate": {"rps": 0.05, "burst": 1},      # shared with ca_opencanada / ca_osb on this host
    "ops": {
        "dataset": {"path": "/data/api/3/action/package_show", "ttl": 24 * 3600, "timeout": 120.0},
        "file": {"path": "{file_url}", "ttl": 24 * 3600, "timeout": 300.0, "accept": "bytes"},
    },
    "ttl": {},
}


def _n(v):
    """THE NA-MARKER LAW: the file's absent markers are "NA" and "*No data" — both normalize to null."""
    if v is None:
        return None
    s = v.strip()
    if s in ("NA", "*No data", ""):
        return None
    return s


def _slice(limit, offset):
    try:
        lim, off = int(limit), int(offset)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="ca_jobbank",
                       detail=f"limit must be an integer 1-{_LIMIT_CAP} and offset an integer >= 0, "
                              f"got limit={limit!r} offset={offset!r}")
    if not 1 <= lim <= _LIMIT_CAP:
        raise SdkError("usage_error", provider="ca_jobbank",
                       detail=f"limit must be 1-{_LIMIT_CAP} (a bulk file: iterate with offset), got {limit!r}")
    if off < 0:
        raise SdkError("usage_error", provider="ca_jobbank", detail="offset must be >= 0")
    return lim, off


def _resource(resources, month, language):
    """The monthly CSV resource: format CSV, the language, the month in the name; the newest wins."""
    name_needle = None
    if month is not None:
        m = _MONTH_RE.match(month)
        if not m:
            raise SdkError("usage_error", provider="ca_jobbank",
                           detail=f"month takes YYYY-MM (e.g. 2026-11), got {month!r}")
        name_needle = f"{_MONTHS[int(m.group(2)) - 1]} {m.group(1)}"
    candidates = []
    for r in resources:
        if not isinstance(r, dict) or (r.get("format") or "").upper() != "CSV":
            continue
        if language in _LANGS and (r.get("language") or []) != [language]:
            continue
        name = ((r.get("name_translated") or {}).get("en" if language == "en" else "fr")
                if isinstance(r.get("name_translated"), dict) else None) or r.get("name") or ""
        if name_needle and name_needle.lower() not in name.lower():
            continue
        candidates.append((str(r.get("last_modified") or ""), name, r))
    if not candidates:
        raise SdkError("upstream_not_found", provider="ca_jobbank",
                       detail=f"no CSV resource matches month={month!r} language={language!r} "
                              f"(the archive rolls monthly; the newest month is in the dataset record)")
    candidates.sort(reverse=True)
    _, name, r = candidates[0]
    url = r.get("url") or ""
    if not url.startswith("http"):
        raise SdkError("upstream_unavailable", provider="ca_jobbank",
                       detail=f"the chosen resource carries no download URL ({name!r})")
    return name, url


def _rows(text, limit, offset):
    """Iterate the decoded file: count the data rows, materialize only the requested window."""
    reader = csv.reader(io.StringIO(text), delimiter="\t")
    try:
        header = next(reader)
    except StopIteration:
        raise SdkError("upstream_unavailable", provider="ca_jobbank",
                       detail="the Job Bank file carries no header row")
    header = [h.strip() for h in header]
    if len(header) != 65 or header[0] != "WIC Job Location Snapshot ID":
        raise SdkError("upstream_unavailable", provider="ca_jobbank",
                       detail=f"the Job Bank header is not the expected 65-column shape ({len(header)} columns)")
    index = [header.index(pub) for pub, _ in _COLUMNS]
    rows, total = [], 0
    for cells in reader:
        if not any(c.strip() for c in cells):
            continue
        total += 1
        if total <= offset:
            continue
        if len(rows) < limit:
            rows.append({key: (_n(cells[i]) if i < len(cells) else None) for (_, key), i in zip(_COLUMNS, index)})
    return rows, total


def postings_raw(month=None, *, language="en", limit=20, offset=0, cache=None, no_cache=False):
    """-> {month, language, resource, rows_total, count, offset, limit_applied, columns, rows, params,
    _meta}. One monthly archive file: the whole national board of that month (THE WHOLE-FILE LAW),
    windowed to offset + limit rows, every value verbatim (THE OPENDATA-VERBATIM LAW)."""
    from ..transport import call_provider

    if language not in _LANGS:
        raise SdkError("usage_error", provider="ca_jobbank",
                       detail=f"language takes {'|'.join(_LANGS)}, got {language!r}")
    lim, off = _slice(limit, offset)
    if month is not None and not _MONTH_RE.match(str(month)):
        raise SdkError("usage_error", provider="ca_jobbank",
                       detail=f"month takes YYYY-MM (e.g. 2026-11), got {month!r}")
    r = call_provider(provider, "dataset", {"id": _DATASET_ID}, cache=cache, no_cache=no_cache)
    data = r["data"]
    pkg = data.get("result") if isinstance(data, dict) else None
    if not isinstance(pkg, dict) or not isinstance(pkg.get("resources"), list):
        raise SdkError("upstream_unavailable", provider="ca_jobbank",
                       detail="the CKAN dataset answer is not a successful package_show result")
    name, url = _resource(pkg["resources"], month, language)
    f = call_provider(provider, "file", {"file_url": url}, cache=cache, no_cache=no_cache)
    body = f.get("data")
    # the bytes channel (extension 9) hands the body over as a LOSSLESS LATIN-1 string — the BOM
    # survives it; encode back before the binary checks (the ca_osb consumption shape)
    if isinstance(body, str):
        body = body.encode("latin-1")
    if not isinstance(body, (bytes, bytearray)):
        raise SdkError("upstream_unavailable", provider="ca_jobbank",
                       detail="the Job Bank file op did not answer bytes (ext 9)")
    if body[:2] != b"\xff\xfe":
        raise SdkError("upstream_unavailable", provider="ca_jobbank",
                       detail="the Job Bank file lost its UTF-16LE BOM (upstream shape drift)")
    text = body.decode("utf-16")
    rows, total = _rows(text, lim, off)
    return {"month": month, "language": language, "resource": name, "rows_total": total,
            "count": len(rows), "offset": off, "limit_applied": lim,
            "columns": [key for _, key in _COLUMNS], "rows": rows,
            "params": {"month": month, "language": language, "limit": lim, "offset": off},
            "_meta": r}

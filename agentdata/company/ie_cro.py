"""ie_cro — Ireland's Companies Registration Office (CRO) open-data company register: the whole
register as one daily CSV (opendata.cro.ie CKAN dataset "companies", keyless; 832,348 rows x 21
columns, re-probed live 2026-12-23, tmp/probe-03120/; 830,140 rows on 2026-12-08 — the register
grows daily, refreshed 04:00).

company face (0.3.120 = batch E54; admitted from research booklet 771).

`ie_cro_companies --q "hot fusion"` / `--status Live --limit 20`

THE HOST-DUAL-FORM LAW: www.cro.ie answers 403 to scripts (and its robots.txt 403s too) while the
opendata subdomain is open — the register's open-data face lives only on opendata.cro.ie. Stay on the
subdomain; never fall back to the main site.

THE STAY-OFF-THE-API LAW: opendata.cro.ie/robots.txt (read in full 2026-12-23, before any call)
disallows /api/ (the CKAN action API paths) plus /dataset/rate/, /revision/ and /dataset/*/history,
with Crawl-delay: 10. The face therefore touches only the dataset PAGE (/dataset/companies, allowed)
and the resource download link that page itself publishes (allowed) — no CKAN API call, ever. The
resource URL is parsed from the page's own anchors each refresh (dataset id bf6f837d-0946-4c14-9a99-
82cd6980c121, resource 3fef41bc-b8f4-4b10-8434-ce51c29b1bba -> .../download/companies.csv.zip,
measured); a page whose anchors no longer carry a download link is an upstream_unavailable, never a
guess. The 10-second crawl delay prices the provider (0.1 rps).

THE WHOLE-REGISTER LAW: companies.csv.zip is fetched whole (47,825,248 bytes measured 2026-12-23),
cached 24 hours under the dataset key, and scanned locally with csv.reader over the inflated stream —
832,348 data rows, one full scan per call counts rows_total while the --limit window materializes.

THE OPENDATA-VERBATIM LAW: the publisher's 21 header names are already snake case and pass through
verbatim (company_num, company_name, company_status_code, company_status, company_type_code,
company_type, company_reg_date, last_ar_date, company_address_1..4, comp_dissolved_date, nard,
last_accounts_date, company_status_date, nace_v2_code, eircode, company_name_eff_date,
company_type_eff_date, princ_object_code); values stay verbatim (ISO dates as published, empty strings
normalize to null). company_num is the CRO registration number — the register's strong key.

Licence: cc-by-4.0 — declared in band on the dataset page (Creative Commons Attribution 4.0 /
CC-BY-4.0 marks measured on /dataset/companies, 2026-12-23, archived).
"""
import csv
import io
import re
import zipfile

from ..errors import SdkError

_BASE = "https://opendata.cro.ie"
_PAGE_PATH = "/dataset/companies"
_LIMIT_CAP = 1000
_RESOURCE_RE = re.compile(r'href="(https://opendata\.cro\.ie/dataset/[a-f0-9-]{36}/resource/[a-f0-9-]{36}'
                          r'/download/[A-Za-z0-9._-]+)"')

provider = {
    "id": "ie_cro",
    "baseUrl": _BASE,
    "rate": {"rps": 0.1, "burst": 1},           # robots Crawl-delay: 10
    "hostRate": {"rps": 0.1, "burst": 1},
    "ops": {
        "dataset": {"path": _PAGE_PATH, "ttl": 24 * 3600, "timeout": 120.0, "accept": "text"},
        "file": {"path": "{file_url}", "ttl": 24 * 3600, "timeout": 600.0, "accept": "bytes"},
    },
    "ttl": {},
}


def _resource_url(html):
    hits = _RESOURCE_RE.findall(html)
    if not hits:
        raise SdkError("upstream_unavailable", provider="ie_cro",
                       detail="the companies dataset page no longer carries a resource download link "
                              "(upstream shape drift; /api/ is robots-disallowed so there is no API lane)")
    return sorted(set(hits))[0]


def companies_raw(*, q=None, status=None, limit=20, offset=0, count=False, cache=None, no_cache=False):
    """-> {count, offset, limit_applied, rows_total, columns, rows, params, _meta}. The whole register
    (THE WHOLE-REGISTER LAW), scanned with an optional name substring (q, case-insensitive over
    company_name) and an exact company_status filter; values verbatim (THE OPENDATA-VERBATIM LAW)."""
    from ..transport import call_provider

    try:
        lim, off = int(limit), int(offset)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="ie_cro",
                       detail=f"limit must be an integer 1-{_LIMIT_CAP} and offset an integer >= 0, "
                              f"got limit={limit!r} offset={offset!r}")
    if not 1 <= lim <= _LIMIT_CAP:
        raise SdkError("usage_error", provider="ie_cro",
                       detail=f"limit must be 1-{_LIMIT_CAP} (a bulk register: iterate with offset), got {lim}")
    if off < 0:
        raise SdkError("usage_error", provider="ie_cro", detail="offset must be >= 0")
    needle = (str(q).strip().lower() or None) if q is not None else None
    want_status = (str(status).strip() or None) if status is not None else None

    r = call_provider(provider, "dataset", {}, cache=cache, no_cache=no_cache)
    body = r["data"]
    html = body.decode("utf-8", "replace") if isinstance(body, (bytes, bytearray)) else str(body)
    url = _resource_url(html)
    f = call_provider(provider, "file", {"file_url": url}, cache=cache, no_cache=no_cache)
    fbody = f.get("data")
    if isinstance(fbody, str):
        fbody = fbody.encode("latin-1")
    if not isinstance(fbody, (bytes, bytearray)) or bytes(fbody[:2]) != b"PK":
        raise SdkError("upstream_unavailable", provider="ie_cro",
                       detail="the register file op did not answer a zip archive (ext 9 + PK magic)")
    z = zipfile.ZipFile(io.BytesIO(bytes(fbody)))
    inner = [n for n in z.namelist() if n.lower().endswith(".csv")]
    if not inner:
        raise SdkError("upstream_unavailable", provider="ie_cro",
                       detail="the register zip carries no csv member (shape drift)")

    scan_all = bool(count) or needle is not None or want_status is not None
    rows, total = [], 0
    header = None
    with z.open(inner[0]) as raw:
        reader = csv.reader(io.TextIOWrapper(raw, encoding="utf-8-sig", errors="replace"))
        try:
            header = next(reader)
        except StopIteration:
            raise SdkError("upstream_unavailable", provider="ie_cro",
                           detail="the register csv carries no header row")
        idx = {name.strip(): i for i, name in enumerate(header)}
        for cells in reader:
            if not any(c.strip() for c in cells):
                continue
            total += 1
            name_val = cells[idx["company_name"]] if "company_name" in idx else ""
            if needle is not None and needle not in name_val.lower():
                continue
            if want_status is not None:
                st = cells[idx["company_status"]] if "company_status" in idx else ""
                if (st or "").strip().lower() != want_status.lower():
                    continue
            if total > off and len(rows) < lim:
                rows.append({h.strip(): (cells[i] if i < len(cells) else "") or None
                             for i, h in enumerate(header)})
            elif not scan_all and len(rows) >= lim:
                break                # the fast path: window answered early, rows_total stays unknown
    if not scan_all:
        total = None
    return {"count": len(rows), "offset": off, "limit_applied": lim, "rows_total": total,
            "columns": [h.strip() for h in header], "rows": rows,
            "params": {"q": needle, "status": want_status, "limit": lim, "offset": off,
                       "count": bool(count)},
            "_meta": f}

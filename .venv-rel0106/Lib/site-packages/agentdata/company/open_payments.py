"""open_payments — CMS Open Payments (the Sunshine Act: drug/device/GPO manufacturer →
physician & teaching-hospital value transfers; keyless).

Three hosts-shapes measured live (2026-12-07, tmp/probe-wrap-e30/):
- the catalog: openpaymentsdata.cms.gov/data.json — a DCAT-US 3.0 catalog, 74 datasets.
  robots = Allow:/ with Crawl-delay: 5 ( honoured as 0.2 rps ). The portal has NO query
  API (the /api/catalog Socrata surface 404s — DKAN-only), so the catalog + direct CSVs
  are the whole keyless surface.
- the files: download.cms.gov/openpayments/<version-dir>/<file>.csv — robots 404 (no
  rules). THE ROLLING-DIRECTORY LAW: the version dir (PGYR2025_P06302026_06032026 =
  data through 2026-06-03, published 2026-06-30) rolls MONTHLY as CMS re-publishes —
  URLs are never hardcoded, every fetch resolves the current URL through the catalog
  (same shape as ca_osb's quarterly CCAA roll).
- THE BULK-SCALE HONESTY: the General detail file 2025 is 9.2 GB, Research 897 MB,
  General 2019 5.9 GB (Range 206 verified but useless at face scale) — the detail lanes
  are harvest-batch material, NOT face material. The face wraps the two SMALL files
  that carry the company view: the BY_AMGPO payment panel (AMGPO × nature of payment ×
  transactions × total, all-years 0.8 MB) and the Ownership detail (physicians holding
  equity in the company — 2025 = 1.0 MB; the small files answer 200 full-body, the
  Range header is politely ignored).
THE COMPANY-VIEW RULING (healthcare-payments booklet, open question ①): this is a
company-keyed face — the ownership lane REQUIRES a payer filter (no bare physician
listing); covered-recipient identity (NPI / profile id / names) rides the payload only.
Identity spine: Applicable_Manufacturer_or_Applicable_GPO_Making_Payment_ID = the CMS
payer entity id (the booklet's cms_openpayments_entity_id identifier family).
"""
import csv
import io
import re

from ..errors import SdkError

provider = {
    "id": "open_payments",
    "baseUrl": "https://openpaymentsdata.cms.gov",
    "rate": {"rps": 0.2, "burst": 1},  # robots Crawl-delay: 5 (User-agent: * Allow: /)
    "ops": {
        "catalog": {"path": "/data.json", "timeout": 60.0},
        # transport extension 10: the catalog hands back absolute download.cms.gov URLs —
        # carried raw, no base prefix (the ca_osb pattern)
        "file": {"path": "{file_url}", "accept": "bytes", "timeout": 300.0},
    },
    "ttl": {"catalog": 24 * 3600, "file": 24 * 3600},
}

_KIND_RES = (
    (re.compile(r"OP_DTL_GNRL"), "general"),
    (re.compile(r"OP_DTL_RSRCH"), "research"),
    (re.compile(r"OP_DTL_OWNRSHP"), "ownership"),
    (re.compile(r"PBLCTN_SMRY_BY_AMGPO_BY_NTR"), "summary_amgpo"),
    (re.compile(r"PRFL|profile", re.I), "profile"),  # before the broad PBLCTN_ bucket
    (re.compile(r"PBLCTN_"), "summary_other"),
)
_YEAR_RE = re.compile(r"PGYR(\d{4}|all)", re.I)
_VERSION_RE = re.compile(r"/openpayments/([^/]+)/")


def _kind_for(url):
    for rx, kind in _KIND_RES:
        if rx.search(url):
            return kind
    return "other"


def catalog_rows(r):
    """the catalog response → projected rows [{title, url, kind, year}] (year from the
    PGYR{Y|all} filename token; sorted kind-then-year for a stable family read)."""
    ds = (r["data"] or {}).get("dataset") or []
    out = []
    for d in ds:
        dists = d.get("distribution") or []
        csv_dist = next((x for x in dists if str(x.get("format", "")).upper() == "CSV"), None)
        url = None
        if csv_dist:
            url = csv_dist.get("accessURL") or csv_dist.get("downloadURL") or csv_dist.get("url")
        if not url:
            continue
        ym = _YEAR_RE.search(url)
        out.append({"title": d.get("title"), "url": url,
                    "kind": _kind_for(url), "year": (ym.group(1).lower() if ym else None)})
    out.sort(key=lambda x: (x["kind"], x["year"] or ""))
    return out


def catalog_raw(*, cache=None, no_cache=False):
    """→ {count, rows, version_dir, note, params, _meta} — the 74-dataset family read:
    7 program years (2019-2025) × {general, research, ownership} detail + per-year and
    all-years summaries + the profile masters, each with its current download URL. The
    detail rows are honest about scale (general 2025 = 9.2 GB) — they are pointers for
    the harvest lane, not face payloads."""
    from ..transport import call_provider

    r = call_provider(provider, "catalog", {}, cache=cache, no_cache=no_cache)
    rows = catalog_rows(r)
    version_dir = None
    for x in rows:
        vm = _VERSION_RE.search(x["url"])
        if vm:
            version_dir = vm.group(1)
            break
    return {"count": len(rows), "rows": rows, "version_dir": version_dir,
            "note": "detail files (general/research) are GB-scale bulk — harvest lane; "
                    "the face serves the summary panel and ownership detail",
            "params": {}, "_meta": r}


def _resolve_file(kind_want, year_want, r_catalog, *, required=True):
    """catalog rows → the one file URL for (kind, year); year_want None = the PGYRall
    variant (summaries) or the newest year (ownership)."""
    rows = catalog_rows(r_catalog)
    cands = [x for x in rows if x["kind"] == kind_want]
    if not cands:
        if required:
            raise SdkError("upstream_unavailable", provider="open_payments",
                           detail=f"the catalog carries no {kind_want} dataset (shape drift)")
        return None
    years = sorted({x["year"] for x in cands if x["year"]})
    pick = None
    if year_want is not None:
        y = str(year_want).lower()
        pick = next((x for x in cands if x["year"] == y), None)
        if pick is None:
            raise SdkError("usage_error", provider="open_payments",
                           detail=f"program year {year_want} has no {kind_want} file in the "
                                  f"catalog (years present: {', '.join(years)})")
    else:
        pick = next((x for x in cands if x["year"] == "all"), None) or \
            next((x for x in cands if x["year"] == years[-1]), None)
    if pick is None and required:
        raise SdkError("upstream_unavailable", provider="open_payments",
                       detail=f"no {kind_want} file resolved (catalog shape drift)")
    return pick


def _fetch_csv(url, *, cache=None, no_cache=False):
    from ..transport import call_provider

    r = call_provider(provider, "file", {"file_url": url}, cache=cache, no_cache=no_cache)
    blob = r["data"]
    if isinstance(blob, bytes):
        text = blob.decode("utf-8-sig", errors="replace")
    else:
        text = str(blob)
    if not text.strip() or "," not in text.splitlines()[0]:
        raise SdkError("upstream_unavailable", provider="open_payments",
                       detail="the payment file did not answer a CSV body (shape drift)")
    return csv.DictReader(io.StringIO(text, newline="")), r


def summary_raw(*, payer_id=None, payer=None, year=None, limit=500,
                cache=None, no_cache=False):
    """→ {kind:'summary_amgpo', year, rows, total_matched, rows_scanned, aggregate, limit_applied,
    params, _meta, _metas} — the company payment panel off PBLCTN_SMRY_BY_AMGPO (year None =
    the all-years rollup, 0.8 MB; year='2023' = that program year's panel). Each row:
    {amgpo_id, nature_code, transactions, total_amount, name}. payer_id filters the CMS
    payer entity id exactly; payer is a case-insensitive name substring. When a payer is
    given, aggregate = {natures, transactions, total_amount} summed over the match."""
    from ..transport import call_provider

    pid = str(payer_id or "").strip() or None
    pname = str(payer or "").strip() or None
    # a bare call (no payer filter) = the whole company panel, limit-capped — companies
    # only, no covered-recipient PII in this file
    r_cat = call_provider(provider, "catalog", {}, cache=cache, no_cache=no_cache)
    y = str(year).lower() if year is not None else None
    pick = _resolve_file("summary_amgpo", y, r_cat)
    reader, r_file = _fetch_csv(pick["url"], cache=cache, no_cache=no_cache)
    out, scanned, matched = [], 0, 0
    agg_t, agg_n = 0.0, 0
    for row in reader:
        scanned += 1
        name = (row.get("AMGPO_Name") or "").strip()
        if pid and (row.get("AMGPO_ID") or "").strip() != pid:
            continue
        if pname and pname.lower() not in name.lower():
            continue
        matched += 1
        try:
            amt = float(row.get("Total_Amount") or 0)
        except ValueError:
            amt = None
        try:
            txn = int(row.get("Number_of_Transaction") or 0)
        except ValueError:
            txn = None
        if amt is not None:
            agg_t += amt
        if txn is not None:
            agg_n += txn
        if len(out) < int(limit):
            out.append({"amgpo_id": (row.get("AMGPO_ID") or "").strip(),
                        "nature_code": (row.get("Nature_Of_Payment_Type_Code") or "").strip(),
                        "transactions": txn, "total_amount": amt, "name": name})
    aggregate = ({"natures": matched, "transactions": agg_n, "total_amount": round(agg_t, 2)}
                 if (pid or pname) else None)
    return {"kind": "summary_amgpo", "year": pick["year"], "rows": out,
            "total_matched": matched, "rows_scanned": scanned, "aggregate": aggregate,
            "limit_applied": int(limit),
            "params": {"payer_id": pid, "payer": pname, "year": pick["year"],
                       "limit": int(limit)},
            "_meta": r_cat, "_metas": [r_cat, r_file]}


_OWNERSHIP_FIELDS = ("Record_ID", "Program_Year", "Physician_NPI", "Physician_Profile_ID",
                     "Physician_First_Name", "Physician_Middle_Name", "Physician_Last_Name",
                     "Physician_Primary_Type", "Physician_Specialty",
                     "Applicable_Manufacturer_or_Applicable_GPO_Making_Payment_ID",
                     "Applicable_Manufacturer_or_Applicable_GPO_Making_Payment_Name",
                     "Applicable_Manufacturer_or_Applicable_GPO_Making_Payment_State",
                     "Applicable_Manufacturer_or_Applicable_GPO_Making_Payment_Country",
                     "Submitting_Applicable_Manufacturer_or_Applicable_GPO_Name",
                     "Total_Amount_Invested_USDollars", "Value_of_Interest", "Terms_of_Interest",
                     "Interest_Held_by_Physician_or_an_Immediate_Family_Member",
                     "Dispute_Status_for_Publication", "Payment_Publication_Date")


def ownership_raw(*, payer_id=None, payer=None, year=None, limit=200,
                  cache=None, no_cache=False):
    """→ {kind:'ownership', year, rows, total_matched, rows_scanned, limit_applied, params,
    _meta, _metas} — the REVERSE-EQUITY lane: physicians (and immediate family) holding an
    interest in the paying company, from the OP_DTL_OWNRSHP detail (2025 = 1.0 MB full-body).
    year None = the newest program year in the catalog. THE COMPANY-VIEW RULING: a payer
    filter (payer_id exact | payer name substring) is REQUIRED — no bare physician listing;
    recipient identity rides the payload (NPI/profile/names), never as a query key."""
    from ..transport import call_provider

    pid = str(payer_id or "").strip() or None
    pname = str(payer or "").strip() or None
    if not pid and not pname:
        raise SdkError("usage_error", provider="open_payments",
                       detail="the ownership lane is company-keyed (the company-view ruling): "
                              "pass payer_id (CMS payer entity id) or payer (name substring) — "
                              "a bare physician listing is not a face")
    r_cat = call_provider(provider, "catalog", {}, cache=cache, no_cache=no_cache)
    y = str(year).lower() if year is not None else None
    pick = _resolve_file("ownership", y, r_cat)
    reader, r_file = _fetch_csv(pick["url"], cache=cache, no_cache=no_cache)
    out, scanned, matched = [], 0, 0
    for row in reader:
        scanned += 1
        payer_name = (row.get("Applicable_Manufacturer_or_Applicable_GPO_Making_Payment_Name") or "").strip()
        if pid and (row.get("Applicable_Manufacturer_or_Applicable_GPO_Making_Payment_ID") or "").strip() != pid:
            continue
        if pname and pname.lower() not in payer_name.lower():
            continue
        matched += 1
        if len(out) < int(limit):
            out.append({k: (row.get(k) or None) for k in _OWNERSHIP_FIELDS})
    return {"kind": "ownership", "year": pick["year"], "rows": out,
            "total_matched": matched, "rows_scanned": scanned, "limit_applied": int(limit),
            "params": {"payer_id": pid, "payer": pname, "year": pick["year"],
                       "limit": int(limit)},
            "_meta": r_cat, "_metas": [r_cat, r_file]}

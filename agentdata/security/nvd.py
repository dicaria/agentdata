"""nvd — NVD CVE API 2.0 (services.nvd.nist.gov; keyless anonymous lane).

The search/list face over the NVD side of the CVE universe (complements cve_records, the
CVE.org authoritative-record face). Probed 2026-12-08 tmp/probe-sec-0396/ (fixtures
nvd_CVE-2024-3094.json / nvd_list3.json / nvd_kw.json).

Laws pinned by the probe round (2026-12-08):
  * ANONYMOUS 5 REQUESTS / 30s ROLLING — the no-key lane (no published daily cap for light
    use; an apikey lifts to 50/30s but credentials never ride this SDK -> pinned
    rps 0.1667 / burst 5 and the params deliberately exclude any key-shaped field).
  * cvssMetricV31[] entries carry type Primary|Secondary — the Primary entry is the score
    of record; picked first, else the first entry, else V2 fallback.
  * keywordSearch totalResults probed: ransomware=22 (2026-12-08) — the count is the live
    corpus gauge, echoed as total_results.
  * pubStartDate/pubEndDate require full ISO-8601 with offset and a <=120-day window —
    plain YYYY-MM-DD is expanded locally (start=midnight, end=23:59:59.999 same-day
    inclusive UTC); full ISO strings pass verbatim.

Rate: 0.1667 rps / burst 5. TTL: 24h (records mutate on analysis/depublished transitions).
"""
from ..errors import SdkError

provider = {
    "id": "nvd",
    "baseUrl": "https://services.nvd.nist.gov",
    "rate": {"rps": 0.1667, "burst": 5},
    "ops": {
        "cves": {"path": "/rest/json/cves/2.0"},
    },
    "ttl": {"cves": 24 * 3600},
}

import re
from datetime import datetime, timedelta, timezone

_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_ISO_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}")


def _date_param(name, value, *, end):
    """YYYY-MM-DD -> full ISO with UTC offset (start=midnight / end=23:59:59.999 — the
    same-day-inclusive reading); a full ISO string passes verbatim; anything else is a
    usage error BEFORE the request (upstream 400s are opaque about the format)."""
    t = str(value or "").strip()
    if _DATE_RE.match(t):
        return f"{t}T23:59:59.999+00:00" if end else f"{t}T00:00:00.000+00:00"
    if _ISO_RE.match(t):
        return t
    raise SdkError("usage_error", provider="nvd",
                   detail=f"{name} must be YYYY-MM-DD (expanded to UTC day bounds locally) "
                          "or a full ISO-8601 timestamp")


def _cvss(cve):
    """Primary V3.1 first, else first V3.1, else V3.0, else V2 — one dict of record."""
    for prefer_primary in (True, False):
        for m in cve.get("metrics", {}).get("cvssMetricV31") or []:
            if prefer_primary and m.get("type") != "Primary":
                continue
            d = m.get("cvssData") or {}
            return {"scheme": "CVSS v3.1", "vector": d.get("vectorString"),
                    "base_score": d.get("baseScore"), "base_severity": d.get("baseSeverity"),
                    "exploitability": m.get("exploitabilityScore")}
    for m in cve.get("metrics", {}).get("cvssMetricV30") or []:
        d = m.get("cvssData") or {}
        return {"scheme": "CVSS v3.0", "vector": d.get("vectorString"),
                "base_score": d.get("baseScore"), "base_severity": d.get("baseSeverity")}
    for m in cve.get("metrics", {}).get("cvssMetricV2") or []:
        d = m.get("cvssData") or {}
        return {"scheme": "CVSS v2.0", "vector": d.get("vectorString"),
                "base_score": d.get("baseScore"), "base_severity": d.get("baseSeverity"),
                "exploitability": m.get("exploitabilityScore")}
    return None


def _row(entry):
    cve = entry.get("cve") or {}
    cwe = []
    for w in cve.get("weaknesses") or []:
        for d in w.get("description") or []:
            if d.get("value") and d["value"] not in cwe:
                cwe.append(d["value"])
    cpe = []
    for cfg in cve.get("configurations") or []:
        for node in cfg.get("nodes") or []:
            for m in node.get("cpeMatch") or []:
                c = m.get("criteria")
                if c and c not in cpe:
                    cpe.append(c)
    refs = []
    for r in cve.get("references") or []:
        if r.get("url") and r["url"] not in refs:
            refs.append(r["url"])
    descs = cve.get("descriptions") or []
    desc = next((d.get("value") for d in descs if d.get("lang") == "en"),
                (descs[0].get("value") if descs else None))
    return {"cve_id": cve.get("id"),
            "source_identifier": cve.get("sourceIdentifier"),
            "published": cve.get("published"), "last_modified": cve.get("lastModified"),
            "vuln_status": cve.get("vulnStatus"),
            "description": desc, "cvss": _cvss(cve), "cwe": cwe, "cpe": cpe,
            "references": refs}


def cves_raw(*, cve_id=None, keyword_search=None, pub_start_date=None, pub_end_date=None,
             results_per_page=50, start_index=0, cache=None, no_cache=False):
    """-> {count, total_results, start_index, results_per_page, rows, params, _meta};
    GET /rest/json/cves/2.0 — the NVD search face (cve_id point lane / keyword lane /
    publication window lane). resultsPerPage <= 2000 (upstream cap); the envelope fields
    ride as-is (total_results = the live corpus gauge for the filter)."""
    from ..transport import call_provider

    params = {}
    cid = str(cve_id or "").strip().upper() or None
    if cid:
        params["cveId"] = cid
    kw = str(keyword_search or "").strip() or None
    if kw:
        params["keywordSearch"] = kw
    if pub_start_date:
        params["pubStartDate"] = _date_param("pub_start_date", pub_start_date, end=False)
    if pub_end_date:
        params["pubEndDate"] = _date_param("pub_end_date", pub_end_date, end=True)
    if pub_start_date and pub_end_date:
        try:
            a = datetime.fromisoformat(params["pubStartDate"].split("+")[0].replace("Z", ""))
            b = datetime.fromisoformat(params["pubEndDate"].split("+")[0].replace("Z", ""))
            if b < a:
                raise SdkError("usage_error", provider="nvd",
                               detail="pub_end_date is before pub_start_date")
            if b - a > timedelta(days=120):
                raise SdkError("usage_error", provider="nvd",
                               detail="pub_start_date..pub_end_date spans more than 120 days "
                                      "(upstream rejects the window)")
        except ValueError:
            pass
    rpp = int(results_per_page)
    if not 1 <= rpp <= 2000:
        raise SdkError("usage_error", provider="nvd",
                       detail=f"results_per_page={rpp} out of range 1..2000 (upstream cap 2000)")
    params["resultsPerPage"] = rpp
    si = max(0, int(start_index))
    params["startIndex"] = si
    r = call_provider(provider, "cves", params, cache=cache, no_cache=no_cache)
    d = r["data"] or {}
    if d.get("format") != "NVD_CVE":
        raise SdkError("upstream_unavailable", provider="nvd",
                       detail="The NVD answer is not an NVD_CVE 2.0 envelope")
    rows = [_row(e) for e in d.get("vulnerabilities") or []]
    return {"count": len(rows), "total_results": d.get("totalResults"),
            "start_index": d.get("startIndex"), "results_per_page": d.get("resultsPerPage"),
            "rows": rows, "params": params, "_meta": r}

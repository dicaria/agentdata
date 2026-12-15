"""github — the GitHub REST API host (api.github.com; keyless, anonymous).

Two security faces ride THIS HOST (0.3.109 = batch E43; admitted from research booklet 776
security-sweep + booklet 768's Vulnrichment door; re-probed live 2026-12-14,
tmp/probe-security-03109/ probe1/2/8/9/10/11). One operator, one politeness bucket: the GitHub
Advisory Database API and the CISA Vulnrichment repo contents API both answer here, and the
anonymous budget is SHARED.

THE RATE LAW: the anonymous budget is 60 requests per hour (X-RateLimit-Remaining counted down
58→42 across probe 11's ten calls, live 2026-12-14). The SDK limiter is per-second, so the
polite tier here is 0.25 rps AND the faces are designed lookup-shaped (one call per query);
polling-shaped use burns the hourly budget. No token — keyless only.

THE SERVER-FILTER LAW (advisories): severity / type / ecosystem / cve_id are SERVER parameters
(each verified 200 live; ?severity=bogus answers 422) — the closed sets (severity
low|medium|high|critical, type reviewed|malware) are walled LOCALLY so the 422 never forms;
ecosystem / affects / cve_id are free strings that ride the wire; per_page (1-100) + page are
the server's own paging.

THE CVE-404 LAW: /advisories/{ghsa_id} is the single-card lane; /advisories/{cve_id} answers
404 (verified CVE-2026-1234, booklet 776) — the card lane takes GHSA ids only, and the wall
names the form before any call.

THE BUCKET LAW (vulnrichment): the cisagov/vulnrichment repo organises records by the CVE
serial's first digit + "xxx" — CVE-2024-3400 -> 2024/3xxx answers 200 through the contents API
while CVE-2025-31324 -> 2025/3xxx answers 404 (that CVE simply carries no CISA ADP enrichment
record; absence is upstream_not_found, never invented). The contents answer carries the file
base64-encoded (one call); the projection reads the record's "CISA ADP Vulnrichment" adp
container (SSVC decision options, CVSS metrics, the timestamps list when present) plus the
cveMetadata stamps.

Licences: the Advisory Database is CC-BY-4.0 (github.com/github/advisory-database LICENSE.md
verbatim "Attribution 4.0 International", 18,652 B, 2026-12-14; the README adds "The database
is free and open source"). CISA Vulnrichment is CC0 1.0 (github.com/cisagov/vulnrichment
LICENSE verbatim "Creative Commons Legal Code | CC0 1.0 Universal", 7,048 B, 2026-12-14 —
a US-government work released into the public domain equivalent).
Robots (2026-12-14): api.github.com/robots.txt answers 404 (JSON) = no rules (RFC 9309).
"""
import base64
import json
import re

from ..errors import SdkError

_BASE = "https://api.github.com"
_SEVERITIES = ("low", "medium", "high", "critical")
_TYPES = ("reviewed", "malware")
_VULNRICH_REPO = "cisagov/vulnrichment"

provider = {
    "id": "github",
    "baseUrl": _BASE,
    "rate": {"rps": 0.25, "burst": 2},
    "ops": {
        "advisories": {"path": "/advisories", "accept": "text", "notFound": [404], "timeout": 60.0},
        "advisories_one": {"path": "/advisories/{ghsa}", "accept": "text", "notFound": [404],
                           "timeout": 60.0},
        "vulnrichment": {"path": "/repos/" + _VULNRICH_REPO + "/contents/{vpath}", "accept": "text",
                         "notFound": [404], "path_safe": "/", "timeout": 60.0},
    },
    "ttl": {"advisories": 6 * 3600, "advisories_one": 12 * 3600, "vulnrichment": 7 * 86400},
}

_CVE_RE = re.compile(r"^CVE-\d{4}-\d{4,}$", re.I)
_GHSA_RE = re.compile(r"^GHSA(?:-[23456789cfghjmpqrvwx]{4}){3}$", re.I)


def _closed(value, values, name, provider_id):
    v = str(value or "").strip().lower()
    if v and v not in values:
        raise SdkError("usage_error", provider=provider_id,
                       detail=f"{name} must be one of {list(values)} (walled locally — the upstream "
                              f"answers 422 on an unknown value), got {value!r}")
    return v or None


def advisories_raw(severity=None, adv_type=None, ecosystem=None, cve=None, affects=None, ghsa=None,
                   *, per_page=30, page=1, cache=None, no_cache=False):
    """→ {count, rows, params, paging, _meta}. The GitHub Advisory Database, server-filtered.
    severity / type are closed sets walled locally; ecosystem / affects / cve ride the wire as
    server parameters (verified live); per_page (1-100) + page are the server's own paging.
    ghsa switches to the single-card lane — THE CVE-404 LAW: the card takes GHSA ids only
    (GHSA-xxxx-xxxx-xxxx), never a CVE id. Rows are the lean projection
    (ghsa_id / cve_id / severity / type / summary / cvss_score / cwe_ids / vulns / published /
    updated / url)."""
    from ..transport import call_provider

    sev = _closed(severity, _SEVERITIES, "severity", "github")
    tp = _closed(adv_type, _TYPES, "type", "github")
    eco = str(ecosystem or "").strip()
    aff = str(affects or "").strip()
    cv = str(cve or "").strip().upper()
    if cv and not _CVE_RE.fullmatch(cv):
        raise SdkError("usage_error", provider="github",
                       detail=f"cve takes a CVE id (form CVE-2026-145717), got {cve!r}")
    try:
        pp, pg = int(per_page), int(page)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="github",
                       detail=f"per_page and page must be integers (per_page 1-100, page >= 1), "
                              f"got per_page={per_page!r} page={page!r}")
    if not 1 <= pp <= 100:
        raise SdkError("usage_error", provider="github",
                       detail=f"per_page must be 1-100 (the server's own paging), got {per_page!r}")
    if pg < 1:
        raise SdkError("usage_error", provider="github",
                       detail=f"page must be >= 1 (the server's own paging), got {page!r}")
    gh = str(ghsa or "").strip().upper()
    params = {"per_page": pp, "page": pg}
    for k, v in (("severity", sev), ("type", tp), ("ecosystem", eco), ("cve_id", cv),
                 ("affects", aff)):
        if v:
            params[k] = v
    if gh:
        # the single-card lane
        if not _GHSA_RE.fullmatch(gh):
            raise SdkError("usage_error", provider="github",
                           detail=f"ghsa takes a GHSA id (form GHSA-xxxx-xxxx-xxxx; the card lane "
                                  f"answers 404 on a CVE id — filter the list with cve= instead), "
                                  f"got {ghsa!r}")
        params["ghsa"] = gh
        r = call_provider(provider, "advisories_one", {"ghsa": gh}, cache=cache, no_cache=no_cache)
        doc = r["data"] if isinstance(r["data"], str) else ""
        try:
            card = json.loads(doc)
        except ValueError as e:
            raise SdkError("upstream_unavailable", provider="github",
                           detail=f"api.github.com did not answer JSON: {e}")
        return {"count": 1, "rows": [_card_row(card)], "params": params, "paging": None, "_meta": r}
    r = call_provider(provider, "advisories", params, cache=cache, no_cache=no_cache)
    doc = r["data"] if isinstance(r["data"], str) else ""
    try:
        rows = json.loads(doc)
    except ValueError as e:
        raise SdkError("upstream_unavailable", provider="github",
                       detail=f"api.github.com did not answer JSON: {e}")
    if not isinstance(rows, list):
        raise SdkError("upstream_unavailable", provider="github",
                       detail=f"unexpected advisories payload: {str(rows)[:160]!r}")
    out = {"count": len(rows), "rows": [_card_row(x) for x in rows], "params": params,
           "paging": {"per_page": pp, "page": pg,
                      "note": "server paging (the Link header carries the next page; "
                              "X-RateLimit-Remaining rides _meta)"},
           "_meta": r}
    return out


def _card_row(x):
    sev = (x.get("cvss_severities") or {})
    return {"ghsa_id": x.get("ghsa_id"), "cve_id": x.get("cve_id"), "severity": x.get("severity"),
            "type": x.get("type"), "summary": x.get("summary"),
            "cvss_score": (x.get("cvss") or {}).get("score"),
            "cvss_vector": (x.get("cvss") or {}).get("vector_string"),
            "cwe_ids": sorted({w.get("cwe_id") for w in x.get("cwes") or [] if w.get("cwe_id")}),
            "vulns": len(x.get("vulnerabilities") or []),
            "published": x.get("published_at"), "updated": x.get("updated_at"),
            "withdrawn": x.get("withdrawn_at"), "url": x.get("html_url")}


def vulnrichment_raw(cve, *, cache=None, no_cache=False):
    """→ {cve, record, params, _meta}. One CISA ADP Vulnrichment record through the repo
    contents API (THE BUCKET LAW: vpath = {year}/{serial[0]}xxx/{CVE}.json, assembled locally;
    one call; the file rides back base64-encoded). A 404 (the CVE id exists upstream but CISA
    published no ADP enrichment record for it in the repo) raises upstream_not_found — absence
    is reported, never invented. The record card reads the "CISA ADP Vulnrichment" adp
    container: ssvc (the decision options + role + version + timestamp), metrics (the CVSS
    entries), timestamps (the exploited / known-ransomware stamps when present),
    descriptions, plus the cveMetadata stamps."""
    from ..transport import call_provider

    v = str(cve or "").strip().upper()
    if not _CVE_RE.fullmatch(v):
        raise SdkError("usage_error", provider="github",
                       detail=f"cve takes a CVE id (form CVE-2026-145717), got {cve!r}")
    year, serial = v[4:8], v[9:]
    vpath = f"{year}/{serial[0]}xxx/{v}.json"
    r = call_provider(provider, "vulnrichment", {"vpath": vpath}, cache=cache, no_cache=no_cache)
    doc = r["data"] if isinstance(r["data"], str) else ""
    try:
        envelope = json.loads(doc)
        content = base64.b64decode(envelope["content"]).decode("utf-8", "replace")
        record = json.loads(content)
    except (ValueError, KeyError, TypeError, UnicodeDecodeError) as e:
        raise SdkError("upstream_unavailable", provider="github",
                       detail=f"the vulnrichment contents answer is not the expected envelope: {e} "
                              f"(head {str(doc)[:120]!r})")
    adp = (record.get("containers") or {}).get("adp") or []
    vr = next((c for c in adp if "Vulnrichment" in str(c.get("title"))), None)
    md = record.get("cveMetadata") or {}
    card = {"cve_id": md.get("cveId"), "state": md.get("state"),
            "date_published": md.get("datePublished"), "date_updated": md.get("dateUpdated"),
            "ssvc": None, "metrics": [], "timestamps": None, "descriptions": [],
            "provider": (vr or {}).get("providerMetadata")}
    if vr:
        ssvc = None
        for m in vr.get("metrics") or []:
            other = m.get("other")
            if isinstance(other, dict) and other.get("type") == "ssvc":
                ssvc = other.get("content")
            elif any(k.startswith("cvss") for k in m):
                card["metrics"].append({k: val for k, val in m.items() if k != "other"})
        card["ssvc"] = ssvc
        card["timestamps"] = vr.get("timestamps")
        card["descriptions"] = [d.get("value") for d in vr.get("descriptions") or [] if d.get("value")]
    return {"cve": v, "record": card, "params": {"cve": v, "vpath": vpath}, "_meta": r}

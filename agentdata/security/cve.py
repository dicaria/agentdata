"""cve — CVE.org AWG program record API (cveawg.mitre.org; keyless).

The authoritative CVE Record 5.x store (the cvelistV5 GitHub repo behind it is the raw mirror;
this face rides the API host). Point lookup GET /api/cve/{cve_id} — THE record face:
assigner-side CNA container + NVD-published ADP containers (probed 2026-12-08,
tmp/probe-sec-0396/: CVE-2024-3094 redhat CNA + CISA-ADP).

Laws pinned by the probe round (2026-12-08):
  * CVE-LIST-IS-KEY-GATE — the list/search endpoints (/api/cve, /api/cve/{year}) are gated:
    anonymous callers get 403 with the docs' CVE-API-ORG→USER→KEY escalation (逐头揭门律);
    the POINT LOOKUP is the keyless lane. List/search therefore is NOT a face here — search
    rides nvd_cves (keyword/cve-id lanes), and the full cvelistV5 bulk is a raw-side harvest.
  * unknown id = HTTP 404 {"error":"CVE_RECORD_DNE"} — declared notFound, carried clean
    as upstream_not_found.
  * CVSS arrives heterogeneous: cna/adp metrics[] entries keyed cvssV4_0 / cvssV3_1 /
    cvssV3_0 / cvssV2_0 (each with cvssData{vectorString,baseScore,baseSeverity}), plus
    free-form "other" shapes — scanned in cna→adp order, preference V4→V3.1→V3.0→V2;
    a bare "other" text (e.g. "Critical") surfaces as severity_text, never as CVSS.

Rate: no published limit -> polite 1 rps / burst 5. TTL: 24h (records mutate as ADP
containers attach; REJECTED records mutate fastest).
"""
import re

from ..errors import SdkError

provider = {
    "id": "cve",
    "baseUrl": "https://cveawg.mitre.org",
    "rate": {"rps": 1, "burst": 5},
    "ops": {
        "record": {"path": "/api/cve/{cve_id}", "notFound": [404]},
    },
    "ttl": {"record": 24 * 3600},
}

_ID_RE = re.compile(r"^CVE-\d{4}-\d{4,}$")
_CVSS_KEYS = ("cvssV4_0", "cvssV3_1", "cvssV3_0", "cvssV2_0")


def _norm_id(cve_id):
    t = str(cve_id or "").strip().upper()
    if not _ID_RE.match(t):
        raise SdkError("usage_error", provider="cve",
                       detail=f"cve_id \"{cve_id}\" is not a CVE id (form: CVE-2024-3094)")
    return t


def _scan_cvss(containers):
    """cna first, then adp[] in order; within a container the metrics[] entries are keyed by
    scheme (one scheme per entry in practice). Preference V4 > V3.1 > V3.0 > V2; a bare
    "other" text (severity word, probed on CVE-2024-3094: "Critical") -> severity_text."""
    best, best_rank, severity_text = None, len(_CVSS_KEYS) + 1, None
    for c in containers:
        for m in (c or {}).get("metrics") or []:
            for rank, key in enumerate(_CVSS_KEYS):
                d = m.get(key)
                if isinstance(d, dict) and d.get("vectorString") and rank < best_rank:
                    best, best_rank = {"scheme": key.replace("cvssV", "CVSS v").replace("_", "."),
                                       "vector": d.get("vectorString"),
                                       "base_score": d.get("baseScore"),
                                       "base_severity": d.get("baseSeverity")}, rank
            o = m.get("other")
            if severity_text is None and isinstance(o, dict):
                v = (o.get("content") or {}).get("value")
                if isinstance(v, str) and v:
                    severity_text = v
    return best, severity_text


def _scan_cwe(containers):
    out = []
    for c in containers:
        for pt in (c or {}).get("problemTypes") or []:
            for d in pt.get("descriptions") or []:
                v = d.get("cweId") or d.get("description")
                if v and v not in out:
                    out.append(v)
    return out


def _row(data):
    """One CVE Record 5.x -> flat row (cna container is the spine; adp containers join for
    cvss/cwe/affected — NVD-published enrichment rides adp)."""
    meta = data.get("cveMetadata") or {}
    cna = (data.get("containers") or {}).get("cna") or {}
    adps = (data.get("containers") or {}).get("adp") or []
    containers = [cna] + list(adps)
    cvss, severity_text = _scan_cvss(containers)
    descs = cna.get("descriptions") or []
    desc = next((d.get("value") for d in descs if d.get("lang") == "en"),
                (descs[0].get("value") if descs else None))
    affected = []
    for c in containers:
        for a in c.get("affected") or []:
            affected.append({
                "package": a.get("packageName"),
                "collection_url": a.get("collectionURL"),
                "default_status": a.get("defaultStatus"),
                "versions": [f"{v.get('version')} ({v.get('status')})"
                             for v in a.get("versions") or []],
                "cpes": a.get("cpes") or [],
            })
    refs = []
    for c in containers:
        for r in c.get("references") or []:
            u = r.get("url")
            if u and u not in refs:
                refs.append(u)
    return {"cve_id": meta.get("cveId"), "state": meta.get("state"),
            "title": cna.get("title"), "description": desc,
            "severity_text": severity_text, "cvss": cvss, "cwe": _scan_cwe(containers),
            "published": meta.get("datePublished"), "updated": meta.get("dateUpdated"),
            "date_public": cna.get("datePublic"),
            "assigner": meta.get("assignerShortName"),
            "affected": affected, "references": refs}


def record_raw(cve_id, *, cache=None, no_cache=False):
    """-> {row, params, _meta}; GET /api/cve/{cve_id} — the authoritative CVE Record 5.x
    (CNA + ADP containers merged). Unknown id: 404 {"error":"CVE_RECORD_DNE"} ->
    upstream_not_found (carried clean)."""
    from ..transport import call_provider

    code = _norm_id(cve_id)
    r = call_provider(provider, "record", {"cve_id": code}, cache=cache, no_cache=no_cache)
    data = r["data"]
    if not isinstance(data, dict) or "cveMetadata" not in data:
        raise SdkError("upstream_unavailable", provider="cve",
                       detail="The CVE AWG answer is not a CVE record")
    return {"row": _row(data), "params": {"cve_id": code}, "_meta": r}

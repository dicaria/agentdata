"""mitre-attack — ATT&CK STIX 2.1 knowledge base (raw.githubusercontent.com host of the
mitre-attack/attack-stix-data repo; keyless, public domain).

The adversary-technique corpus for actor/company profiling: techniques (incl. subtechniques),
groups, software, mitigations, campaigns — every object carries its ATT&CK id (T1055.011,
G0096, S0363…), platforms, kill-chain phases and canonical attack.mitre.org URL.

Laws pinned by the probe round (2026-12-08, tmp/probe-sec-0396/):
  * REPO-DRIFT — the booklet's repo `mitre-attack/cti` 404s today: the org moved the corpus
    to **mitre-attack/attack-stix-data** (default branch master; discovered via the org
    repos listing). The old mitre/cti redirects for git but not raw. TAXII
    (cti-taxii.mitre.org) is egress-blocked from this network (WinError 10054) — recorded,
    not adopted; raw is the adopted lane.
  * INDEX-VERSIONS-DESCENDING — index.json collections[].versions is sorted NEWEST FIRST:
    versions[0] is the latest release (20.1 at probe time), versions[-1] is the 2018 origin.
    Default = versions[0]; a caller-pinned version is validated against the index before
    the bundle fetch.
  * ONE-SHOT-NO-PAGING — each {matrix,version} bundle is a single immutable snapshot file
    (enterprise-attack-20.1.json = 55,277,605 bytes, 26,699 objects: 21,822 relationships +
    2,230 core content objects at v20.1). The no-suffix "current" files
    (enterprise-attack.json) are a rolling alias — recorded, not adopted (the versioned path
    is deterministic and cache-keyed by version).
  * external_id is DOT-form in current versions (T1055.011), and external_references[0]
    with source_name starting "mitre" carries attack_id + canonical url.

Rate: raw host has no per-path limit -> polite 0.25 rps / burst 2 (the bundle is one fat
GET). TTL: 24h (bundles are immutable per version; the index mutates on each release).
"""
from ..errors import SdkError

provider = {
    "id": "mitre-attack",
    "baseUrl": "https://raw.githubusercontent.com",
    "rate": {"rps": 0.25, "burst": 2},
    "ops": {
        "index": {"path": "/mitre-attack/attack-stix-data/master/index.json"},
        "bundle": {"path": "/mitre-attack/attack-stix-data/master/{matrix}-attack/{matrix}-attack-{version}.json"},
    },
    "ttl": {"index": 24 * 3600, "bundle": 24 * 3600},
}

# friendly name -> STIX types (matrix/tactic are navigational; relationship = the uses/mitigates graph)
MATRICES = {"enterprise": "Enterprise ATT&CK", "mobile": "Mobile ATT&CK", "ics": "ICS ATT&CK"}
TYPE_MAP = {
    "technique": ("attack-pattern",),
    "group": ("intrusion-set",),
    "software": ("malware", "tool"),
    "mitigation": ("course-of-action",),
    "campaign": ("campaign",),
    "tactic": ("x-mitre-tactic",),
    "matrix": ("x-mitre-matrix",),
    "relationship": ("relationship",),
}
CORE_TYPES = ("attack-pattern", "intrusion-set", "malware", "tool", "course-of-action", "campaign")


def _row(o):
    """One STIX object -> flat row (attack_id/url from the first mitre-* external_reference;
    phases deduped by phase_name — kill_chain_name varies mitre-attack/mitre-attack-ics)."""
    ext = o.get("external_references") or []
    mref = next((e for e in ext
                 if str(e.get("source_name") or "").startswith("mitre") and e.get("external_id")), None)
    phases = []
    for p in o.get("kill_chain_phases") or []:
        if p.get("phase_name") and p["phase_name"] not in phases:
            phases.append(p["phase_name"])
    row = {"stix_id": o.get("id"),
           "attack_id": (mref or {}).get("external_id"),
           "type": o.get("type"),
           "name": o.get("name"), "description": o.get("description"),
           "url": (mref or {}).get("url"),
           "platforms": o.get("x_mitre_platforms") or [],
           "phases": phases,
           "created": o.get("created"), "modified": o.get("modified"),
           "mitre_version": o.get("x_mitre_version"),
           "revoked": bool(o.get("revoked")), "deprecated": bool(o.get("x_mitre_deprecated"))}
    if o.get("type") == "relationship":
        # the edge graph (uses / mitigates / subtechnique-of): endpoints are STIX ids —
        # join them back to attack_id via the same-snapshot rows
        row["relationship_type"] = o.get("relationship_type")
        row["source_ref"] = o.get("source_ref")
        row["target_ref"] = o.get("target_ref")
    return row


def _collection(index, matrix):
    name = MATRICES[matrix]
    for c in index.get("collections") or []:
        if c.get("name") == name:
            return c
    raise SdkError("upstream_unavailable", provider="mitre-attack",
                   detail=f"The attack-stix-data index no longer carries the {name} collection")


def _resolve_version(coll, version):
    versions = coll.get("versions") or []
    if not versions:
        raise SdkError("upstream_unavailable", provider="mitre-attack",
                       detail="The attack-stix-data index carries no versions")
    want = str(version or "").strip().lstrip("vV") or None
    if not want:
        return versions[0]["version"]  # INDEX-VERSIONS-DESCENDING: [0] is the latest release
    for v in versions:
        if v.get("version") == want:
            return want
    raise SdkError("usage_error", provider="mitre-attack",
                   detail=f"version \"{version}\" is not in the index for this matrix "
                          f"(available: {', '.join(v['version'] for v in versions[:8])}… newest first)")


def index_raw(*, cache=None, no_cache=False):
    """-> {count, collections, params, _meta}; the repo index — one row per collection
    (name, latest version + its modified date, version count). Not a face; the
    version-discovery layer behind the bundle face (kept public for callers that
    want the release calendar)."""
    from ..transport import call_provider

    r = call_provider(provider, "index", {}, cache=cache, no_cache=no_cache)
    d = r["data"] or {}
    colls = [{"name": c.get("name"),
              "latest_version": (c.get("versions") or [{}])[0].get("version"),
              "latest_modified": (c.get("versions") or [{}])[0].get("modified"),
              "version_count": len(c.get("versions") or [])}
             for c in d.get("collections") or []]
    return {"count": len(colls), "collections": colls, "params": {}, "_meta": r}


def bundle_raw(matrix="enterprise", *, version=None, type=None, limit=50,
               cache=None, no_cache=False):
    """-> {count, count_total, matrix, version, type_counts, rows, params, _meta}; ONE full
    {matrix,version} STIX snapshot, filtered then locally sorted (attack_id/name) and sliced.
    type: closed set technique|group|software|mitigation|campaign|tactic|matrix|relationship
    (validated locally — upstream has no filter); omitted = the six core content types
    (probed v20.1 enterprise: 2,230 objects). limit is a LOCAL slice (count_total + per-type
    counts ride the envelope; ONE-SHOT-NO-PAGING — raise limit to walk the corpus, the
    snapshot is immutable)."""
    from ..transport import call_provider

    m = str(matrix or "enterprise").strip().lower()
    if m not in MATRICES:
        raise SdkError("usage_error", provider="mitre-attack",
                       detail=f"matrix \"{matrix}\" is not one of enterprise|mobile|ics")
    t = str(type or "").strip().lower() or None
    if t and t not in TYPE_MAP:
        raise SdkError("usage_error", provider="mitre-attack",
                       detail=f"type \"{type}\" is not one of " + "|".join(TYPE_MAP))
    ix = call_provider(provider, "index", {}, cache=cache, no_cache=no_cache)
    ver = _resolve_version(_collection(ix["data"] or {}, m), version)
    r = call_provider(provider, "bundle", {"matrix": m, "version": ver},
                      cache=cache, no_cache=no_cache)
    d = r["data"] or {}
    objs = d.get("objects")
    if not isinstance(objs, list):
        raise SdkError("upstream_unavailable", provider="mitre-attack",
                       detail="The attack-stix-data bundle answer is not a STIX bundle")
    want = TYPE_MAP[t] if t else CORE_TYPES
    rows = [_row(o) for o in objs if o.get("type") in want]
    counts = {}
    for o in objs:
        counts[o.get("type")] = counts.get(o.get("type"), 0) + 1
    rows.sort(key=lambda x: (x["attack_id"] is None, x["attack_id"] or x["name"] or x["stix_id"] or ""))
    n = max(1, int(limit))
    return {"count": min(len(rows), n), "count_total": len(rows), "matrix": m, "version": ver,
            "type_counts": counts, "rows": rows[:n],
            "params": {"matrix": m, "version": ver, "type": t, "limit": n},
            "_meta": r, "_index_meta": ix}

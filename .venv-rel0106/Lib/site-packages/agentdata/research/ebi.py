"""ebi — EBI Proteins API (UniProtKB entries; keyless, CC BY 4.0 data).

THE TWO-LANE LAW (probed 2026-12-08, tmp/probe-research-0397/): /proteins/{accession}
answers ONE full UniProtKB entry (Swiss-Prot quality — BRCA1 P38398: 313 features,
342 dbReferences); /proteins?gene=… is a SEARCH that ranks by accession, so a human
gene lands its TrEMBL fragments first (BRCA1 page one = A0A087WTT3_HUMAN …, P38398
nowhere in the top 5). The projection therefore exposes info.type ("Swiss-Prot" /
"TrEMBL") on every row so the caller can see the quality tier — the accession lane is
the precise-lookup lane, the gene lane is discovery (taxid narrows it to one organism).

THE 400-INVALID-ACCESSION LAW: a malformed accession answers HTTP 400
{"errorMessage": ["Invalid accession parameter…"]}; a well-formed-but-absent one
answers 200 with a real entry object (P99999 = CYC_HUMAN upstream) — absence is NOT
an error upstream, the row is the answer. The local wall refuses non-accession
shaped tokens (gene names belong to the gene lane) before spending the bucket.

THE OFFICIAL RATE (upstream doc, fetched 2026-12-08): "We limit your requests to
200 requests/second/user" — pinned far below at the polite tier (0.5/2); the host
robots carries Crawl-delay: 10 for the * group (a crawl-side signal — this face
rides the documented JSON API, not the crawl surface, but the conservative pin
keeps both postures honest).

THE CC BY 4.0 LAW: the rows are UniProt data — the UniProt Consortium releases it
under CC BY 4.0 (known-declared; uniprot.org/help/license is an SPA shell to server
fetches, 2026-12-08), and the EBI terms-of-use layer "expects attribution" while
imposing "no additional restriction on the use of the contributed data than those
provided by the data owner" (fetched verbatim 2026-12-08). Attribution rides the
row: accession + entry name + source URL. jurisdiction GLOBAL.
"""

import re

from ..errors import SdkError

provider = {
    "id": "ebi",
    "baseUrl": "https://www.ebi.ac.uk/proteins/api",
    # official: 200 requests/second/user (proteins/api/doc, fetched 2026-12-08) —
    # polite tier well below; robots Crawl-delay: 10 noted as the crawl-side signal
    "rate": {"rps": 0.5, "burst": 2},
    "ops": {
        "search": {"path": "/proteins", "ttl": 7 * 24 * 3600, "idempotent": True},
        "entry": {"path": "/proteins/{accession}", "ttl": 7 * 24 * 3600,
                  "idempotent": True},
    },
}

# UniProtKB accession shape: 6-char classic (P38398, Q9Y6K9) or the 10-char
# cross-reference form (A0A087WTT3); entry NAMES (BRCA1_HUMAN) belong to the gene lane
_ACCESSION_RE = re.compile(r"^[A-Z0-9]{6}$|^[A-Z0-9]{10}$")

_MAX_LIMIT = 100  # upstream size param — pinned local ceiling


def _norm_accession(accession):
    a = str(accession or "").strip().upper()
    if not _ACCESSION_RE.match(a):
        raise SdkError("usage_error", provider="ebi",
                       detail=f"ebi_proteins --accession takes a UniProtKB accession "
                              f"(6 or 10 chars: P38398, A0A087WTT3 — gene names go to "
                              f"--gene), got {accession!r}")
    return a


def _norm_taxid(taxid):
    try:
        t = int(str(taxid).strip())
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="ebi",
                       detail=f"--taxid must be an NCBI taxonomy id (9606 = human), got {taxid!r}")
    if t < 1:
        raise SdkError("usage_error", provider="ebi",
                       detail=f"--taxid must be positive, got {taxid!r}")
    return t


def _norm_limit(limit):
    try:
        n = int(limit)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="ebi",
                       detail=f"--limit must be an integer, got {limit!r}")
    if n < 1 or n > _MAX_LIMIT:
        raise SdkError("usage_error", provider="ebi",
                       detail=f"--limit must be 1..{_MAX_LIMIT}, got {limit!r}")
    return n


def _names(organism):
    names = (organism or {}).get("names") or []
    sci = next((n.get("value") for n in names if n.get("type") == "scientific"), None)
    common = next((n.get("value") for n in names if n.get("type") == "common"), None)
    return sci, common


def _entry_row(e: dict) -> dict:
    """One UniProtKB entry → the protein row. THE TWO-LANE LAW projection: info.type
    rides every row (Swiss-Prot vs TrEMBL quality tier); the sequence body never does
    (length/mass/checksum-class facts only — the payload is the annotation)."""
    seq = e.get("sequence") or {}
    sci, common = _names(e.get("organism"))
    protein = e.get("protein") or {}
    rec_name = (protein.get("recommendedName") or {}).get("fullName", {})
    submitted = (protein.get("submittedName") or [{}])[0].get("fullName", {})
    alt = [a.get("fullName", {}).get("value")
           for a in protein.get("alternativeName") or [] if a.get("fullName")]
    genes = e.get("gene") or []
    gene_names = [g.get("name", {}).get("value") for g in genes if g.get("name")]
    synonyms = [s.get("value") for g in genes for s in (g.get("synonyms") or [])]
    feat_types = {}
    for f in e.get("features") or []:
        feat_types[f.get("type")] = feat_types.get(f.get("type"), 0) + 1
    db_types = {}
    for d in e.get("dbReferences") or []:
        db_types[d.get("type")] = db_types.get(d.get("type"), 0) + 1
    info = e.get("info") or {}
    return {
        "accession": e.get("accession"),
        "entry_id": e.get("id"),
        "protein_existence": e.get("proteinExistence"),
        "entry_type": info.get("type"),
        "entry_version": info.get("version"),
        "entry_created": info.get("created"),
        "entry_modified": info.get("modified"),
        "organism": sci,
        "organism_common": common,
        "taxid": (e.get("organism") or {}).get("taxonomy"),
        "gene_names": gene_names,
        "gene_synonyms": synonyms[:5],
        "protein_name": rec_name.get("value") or submitted.get("value"),
        "protein_names_alt": [x for x in alt if x][:3],
        "sequence_length": seq.get("length"),
        "sequence_mass": seq.get("mass"),
        "sequence_version": seq.get("version"),
        "keywords": [k.get("value") for k in (e.get("keywords") or [])][:8],
        "features_total": len(e.get("features") or []),
        "feature_types": feat_types,
        "db_references_total": len(e.get("dbReferences") or []),
        "db_reference_types": db_types,
        "url": f"https://www.uniprot.org/uniprotkb/{e.get('accession')}/entry",
    }


def proteins_raw(*, accession=None, gene=None, taxid=None, limit=10, offset=0,
                 cache=None, no_cache=False) -> dict:
    """→ accession lane: {lane: "accession", count: 1, rows: [<entry_row>], params,
    _meta} — one full entry, Swiss-Prot grade, exact identifier.

    → gene lane: {lane: "gene", count, rows[<entry_row>], has_more, offset, limit,
    params, _meta} — an ACCESSION-ORDERED search (THE TWO-LANE LAW: the canonical
    Swiss-Prot entry is NOT guaranteed on page one — TrEMBL fragments sort first;
    info.type on every row is the quality signal, --taxid narrows to one organism,
    and the precise route for a known entry is --accession).

    XOR: exactly one of accession/gene — accession is a point lookup, gene a search;
    both at once is a caller bug, not a conjunction."""
    from ..transport import call_provider

    if bool(accession) == bool(gene):
        raise SdkError("usage_error", provider="ebi",
                       detail="ebi_proteins takes exactly one lane: --accession (point lookup) "
                              "XOR --gene (search)")
    if accession is not None:
        a = _norm_accession(accession)
        params = {"accession": a}
        r = call_provider(provider, "entry", params, cache=cache, no_cache=no_cache)
        data = r["data"]
        entries = data if isinstance(data, list) else [data]
        rows = [_entry_row(e) for e in entries if isinstance(e, dict) and e.get("accession")]
        return {"lane": "accession", "count": len(rows), "rows": rows,
                "params": params, "_meta": r}
    params = {"gene": str(gene).strip()}
    if taxid is not None:
        params["taxid"] = _norm_taxid(taxid)
    n = _norm_limit(limit)
    params["size"] = n
    off = 0
    if offset not in (None, "", 0):
        try:
            off = int(offset)
        except (TypeError, ValueError):
            raise SdkError("usage_error", provider="ebi",
                           detail=f"--offset must be an integer, got {offset!r}")
        if off < 0:
            raise SdkError("usage_error", provider="ebi",
                           detail=f"--offset must be >= 0, got {offset!r}")
        params["offset"] = off
    r = call_provider(provider, "search", params, cache=cache, no_cache=no_cache)
    data = r["data"] or []
    rows = [_entry_row(e) for e in data if isinstance(e, dict) and e.get("accession")]
    return {
        "lane": "gene",
        "count": len(rows),
        "rows": rows,
        "has_more": len(rows) == n,  # a full page signals more (no total upstream)
        "offset": off,
        "limit": n,
        "params": params,
        "_meta": r,
    }

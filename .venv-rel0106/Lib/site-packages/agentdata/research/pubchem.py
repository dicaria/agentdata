"""pubchem — PubChem PUG-View compound records (keyless, CID-addressed only).

THE ROBOTS DOOR LAW (probed 2026-12-08, tmp/probe-research-0397/): pubchem.ncbi.nlm.nih.gov
robots Disallows /rest/pug/ — the name/CID-property lane of PUG-REST — while the comment
inside the file spells the carve: "Keep /rest/pug/ scoped so /rest/pug_view remains
crawlable". So THIS face rides /rest/pug_view/ and the PUG-REST family stays OUT (the
name→CID resolution endpoint is among the disallowed paths — same verdict class as the
arXiv /api path law: a path-level disallow on the API door excludes the face, not just
blanket host bans).

THE CID-ONLY LAW (upstream's own docs): "PUG-View takes only CID (rather than chemical
names, InChIKeys or other identifiers)" — the name→CID bridge is PUG-REST's job and is
robots-blocked, so the face is CID-addressed by design. The bridge that remains open:
Wikidata claim P661 (PubChem CID) — wikidata_entity --prop P661 resolves it.

THE 503-HTML LAW (upstream docs): PUG-View may answer 503 with an HTML document during
maintenance — a transient upstream error, not a shape drift; the transport retry treats
it as such.

THE HEADING SLICE LAW (probed live): ?heading=<TOC heading> slices one section subtree
off a record that can be 1.8 MB whole (aspirin CID 2244) — "Computed Properties" answers
16 KB / 18 leaf properties. Unknown heading on a known CID = 404 PUGVIEW.NotFound (the
docs: "not all records will have all possible headings present") — the same honest-miss
channel as an unknown CID. Default heading "Computed Properties" (the PubChem-computed
identity block: MW, XLogP3, H-bond counts, TPSA…); formula/SMILES/InChIKey live under
the "Names and Identifiers" heading — pass --heading "Molecular Formula" for that slice.

THE ANNOTATION LAW (upstream docs): "PUG-View retrieves annotations collected from other
data sources" — every value row carries its source attribution (Record.Reference[
ReferenceNumber].SourceName) and the computed blocks are stamped "Computed by PubChem
<release>" verbatim in the row's reference text. License: PubChem is a US
federal-government work (no copyright, 17 U.S.C. §105); third-party deposited annotations
ride their own open deposit terms — mixed-upstream beyond the computed slice. jurisdiction US.
"""

from ..errors import SdkError

provider = {
    "id": "pubchem",
    "baseUrl": "https://pubchem.ncbi.nlm.nih.gov",
    # official USAGE POLICY: "not make more than 5 requests per second … We cannot
    # offer API keys or whitelists" (pubchem docs /pug-view, fetched 2026-12-08) —
    # pinned well under the official figure, keyless-only (no key slot exists anyway)
    "rate": {"rps": 1, "burst": 3},
    "ops": {
        "compound": {"path": "/rest/pug_view/data/compound/{cid}/JSON",
                     "ttl": 7 * 24 * 3600, "idempotent": True, "notFound": [404],
                     "timeout": 60.0},
    },
}

DEFAULT_HEADING = "Computed Properties"
_MAX_VALUES = 500  # local ceiling before the slice — the flat leaf walk of a full record


def _norm_cid(cid):
    try:
        c = int(str(cid).strip())
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="pubchem",
                       detail=f"pubchem_compound requires --cid as an integer (2244 = aspirin), got {cid!r}")
    if c < 1 or c > 999999999:
        raise SdkError("usage_error", provider="pubchem",
                       detail=f"--cid must be a positive PubChem CID (1..999999999), got {cid!r}")
    return c


def _norm_heading(heading):
    h = str(heading or DEFAULT_HEADING).strip()
    if not h:
        h = DEFAULT_HEADING
    return h


def _norm_limit(limit):
    try:
        n = int(limit)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="pubchem",
                       detail=f"--limit must be an integer, got {limit!r}")
    if n < 1 or n > _MAX_VALUES:
        raise SdkError("usage_error", provider="pubchem",
                       detail=f"--limit must be 1..{_MAX_VALUES}, got {limit!r}")
    return n


def _walk(sections, path=()):
    """depth-first (section, ancestry-tuple) walk — mirrors PUG-View's TOC tree."""
    for s in sections or []:
        yield s, path
        yield from _walk(s.get("Section"), path + (s.get("TOCHeading"),))


def _dedupe(seq):
    seen, out = set(), []
    for x in seq:
        if x not in seen:
            seen.add(x)
            out.append(x)
    return out


def compound_raw(cid, *, heading=DEFAULT_HEADING, limit=50, cache=None, no_cache=False) -> dict:
    """→ {cid, record_type, record_title, heading, count, values_total, values_truncated,
    values[{toc_heading, path, strings, numbers, unit, source, reference}], url, params,
    _meta}.

    One heading-slice of one CID record. values are the flattened leaf Information rows
    of the sliced subtree: strings = StringWithMarkup[].String (markup stripped, order
    kept, exact dupes dropped), numbers = Value.Number[], unit = Value.Unit, source =
    the ReferenceNumber→SourceName join, reference = the inline "Computed by …" /
    deposited note when the node carries one. --limit slices the flattened list
    locally; values_total records the uncut size. THE CID-ONLY LAW: names do not
    address this endpoint — resolve via wikidata_entity --prop P661 first."""
    from ..transport import call_provider

    c = _norm_cid(cid)
    h = _norm_heading(heading)
    n = _norm_limit(limit)
    params = {"cid": c, "heading": h}
    r = call_provider(provider, "compound", params, cache=cache, no_cache=no_cache)
    rec = (r["data"] or {}).get("Record") or {}
    if not rec:
        raise SdkError("upstream_error", provider="pubchem",
                       detail=f"no Record in the PUG-View answer for CID {c} (heading {h!r})")
    refs = {x.get("ReferenceNumber"): x for x in (rec.get("Reference") or [])}

    values = []
    for s, path in _walk(rec.get("Section")):
        for inf in s.get("Information") or []:
            val = inf.get("Value") or {}
            strings = _dedupe([x.get("String") for x in (val.get("StringWithMarkup") or [])
                               if x.get("String") is not None])
            numbers = list(val.get("Number") or [])
            if not strings and not numbers:
                continue
            rn = inf.get("ReferenceNumber")
            ref_entry = refs.get(rn) or {}
            values.append({
                "toc_heading": s.get("TOCHeading"),
                "path": list(path),
                "strings": strings,
                "numbers": numbers,
                "unit": val.get("Unit"),
                "source": ref_entry.get("SourceName"),
                "reference": "; ".join(inf.get("Reference") or []) or None,
            })
            if len(values) >= _MAX_VALUES:
                break
        if len(values) >= _MAX_VALUES:
            break
    total = len(values)
    return {
        "cid": rec.get("RecordNumber") or c,
        "record_type": rec.get("RecordType"),
        "record_title": rec.get("RecordTitle"),
        "heading": h,
        "count": min(total, n),
        "values_total": total,
        "values_truncated": total > n,
        "values": values[:n],
        "url": f"https://pubchem.ncbi.nlm.nih.gov/compound/{c}",
        "params": params,
        "_meta": r,
    }

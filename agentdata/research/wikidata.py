"""wikidata — Wikidata entity cards via Special:EntityData (keyless, CC0).

THE ENTITYDATA LAW (probed 2026-12-08, tmp/probe-research-0397/): the JSON entity dump
lives at /wiki/Special:EntityData/{QID}.json — the ONLY robots-clean door on the host.
The REST route (/w/rest.php/wikibase/v1/...) is blanket-disallowed in the * group, and
the robots file EXPLICITLY carves the EntityData lane back in: "Allow:
/wiki/Special:EntityData/*." (len 27) outmatches "Disallow: /wiki/Special:EntityData/"
(len 25). Unknown QID → 404 "No entity with ID … was found" (HTML body, mapped clean
via notFound). Q0 → 400 "Invalid ID" (refused locally by the QID wall). Lowercase
q42.json 200-redirects to canonical Q42 — the local wall uppercases before the wire.

THE MISSING-ENGLISH-LABEL LAW (Q42, live 2026-12-08): an entity can carry 75 labels
and NOT ONE of them "en" (Q42's labels are all non-Latin scripts; the English name
lives in the sitelinks). The label projection therefore falls back
labels[lang] → labels[lang-*] (regional variants) → sitelinks[{lang}wiki].title →
None, and label_source records which lane answered — never invent a label.

THE CC0 LAW: entity JSON is structured data (main/Property/Lexeme namespaces) —
"All structured data … is released into the public domain under Creative Commons
Zero" (Wikidata:Licensing, fetched verbatim 2026-12-08). Namespace TEXT (wiki prose)
is CC BY-SA and is NOT served by this endpoint — the projection carries only the
structured payload. jurisdiction GLOBAL.

THE CID-SIDEBAR LAW (the PubChem pairing): entity claims are the name→identifier
bridge robots-blocked upstreams leave open — P661 (PubChem CID) on a chemical entity
resolves the name→CID step the PubChem PUG-REST lane bans, feeding
pubchem_compound --cid directly (claim P661 → datavalue id/string → cid).
"""

import re

from ..errors import SdkError

provider = {
    "id": "wikidata",
    "baseUrl": "https://www.wikidata.org",
    # no published numeric limit for the entity dump (a Wikimedia infrastructure
    # endpoint; the API etiquette asks for caching and a descriptive UA) — polite tier
    "rate": {"rps": 0.5, "burst": 2},
    "ops": {
        "entity": {"path": "/wiki/Special:EntityData/{qid}.json", "ttl": 24 * 3600,
                   "idempotent": True, "notFound": [404]},
    },
}

_QID_RE = re.compile(r"^Q[1-9][0-9]*$")
_PROP_RE = re.compile(r"^P[1-9][0-9]*$")

_MAX_ALIAS = 5          # aliases projected per language
_MAX_CLAIM_VALUES = 5   # values shown per property in the compact projection


def _norm_qid(qid):
    q = str(qid or "").strip().upper()
    if not _QID_RE.match(q):
        raise SdkError("usage_error", provider="wikidata",
                       detail=f"wikidata_entity requires --qid shaped Q<digits> (Q42, Q2244…), got {qid!r}")
    return q


def _norm_prop(prop):
    p = str(prop or "").strip().upper()
    if not _PROP_RE.match(p):
        raise SdkError("usage_error", provider="wikidata",
                       detail=f"--prop takes a Wikidata property id shaped P<digits> (P31, P661…), got {prop!r}")
    return p


def _dv_scalar(snak):
    """mainsnak → the compact scalar the projection carries (per-datatype; a
    wikibase-entityid yields the Q/P id, a time its ISO string, a quantity the
    amount+unit pair — the datatypes an identifier/bridge question needs)."""
    if snak.get("snaktype") != "value":
        return None  # somevalue/novalue — counted, never invented
    dv = snak.get("datavalue") or {}
    val, typ = dv.get("value"), dv.get("type")
    if typ == "wikibase-entityid" and isinstance(val, dict):
        return val.get("id")
    if typ == "string":
        return val
    if typ == "monolingualtext" and isinstance(val, dict):
        return val.get("text")
    if typ == "time" and isinstance(val, dict):
        return val.get("time")
    if typ == "quantity" and isinstance(val, dict):
        unit = val.get("unit") or ""
        unit_id = unit.rsplit("/", 1)[-1] if unit.startswith("http") else unit
        return {"amount": val.get("amount"), "unit": unit_id or None}
    if typ == "globe-coordinate" and isinstance(val, dict):
        return {"latitude": val.get("latitude"), "longitude": val.get("longitude")}
    # url / commonsMedia / external-id / math … arrive as plain strings too
    return val if isinstance(val, (str, int, float)) else None


def _label(ent, lang):
    """THE MISSING-ENGLISH-LABEL LAW fallback chain: exact lang → lang-* variants →
    the {lang}wiki sitelink title → (None, None)."""
    labels = ent.get("labels") or {}
    if lang in labels:
        return (labels[lang] or {}).get("value"), "label"
    variants = sorted(k for k in labels if k.startswith(lang + "-"))
    if variants:
        return (labels[variants[0]] or {}).get("value"), f"label[{variants[0]}]"
    site = (ent.get("sitelinks") or {}).get(f"{lang}wiki") or {}
    if site.get("title"):
        return site["title"], "sitelink"
    return None, None


def _compact_claims(claims):
    """{prop: [up to _MAX_CLAIM_VALUES scalars]} over value-bearing mainsnaks; the
    per-property lists are capped and claims_shown records the cut."""
    out, shown = {}, 0
    for prop in sorted(claims.keys()):
        vals = []
        for c in claims[prop]:
            s = _dv_scalar(c.get("mainsnak") or {})
            if s is not None:
                vals.append(s)
        if vals:
            out[prop] = vals[:_MAX_CLAIM_VALUES]
            shown += len(vals[:_MAX_CLAIM_VALUES])
    return out, shown


def _prop_rows(claims, prop):
    """--prop drill: full claim rows for ONE property — value scalar, rank, qualifier
    scalars (same datatype walk), reference count."""
    rows = []
    for c in claims.get(prop) or []:
        q = {}
        for qp, qcs in ((c.get("qualifiers") or {}).items()):
            qvals = [v for v in (_dv_scalar(x.get("mainsnak") or x) for x in qcs) if v is not None]
            if qvals:
                q[qp] = qvals[:_MAX_CLAIM_VALUES]
        rows.append({
            "value": _dv_scalar(c.get("mainsnak") or {}),
            "rank": c.get("rank"),
            "qualifiers": q,
            "references": len(c.get("references") or []),
        })
    return rows


def entity_raw(qid, *, lang="en", prop=None, cache=None, no_cache=False) -> dict:
    """→ {qid, entity_type, modified, lastrevid, label, label_lang, label_source,
    description, aliases, sitelinks_count, sitelink_wiki, claims_total, properties_total,
    claims (compact) | prop_rows (the --prop drill), claims_shown, params, _meta}.

    lang: the projection language (labels/descriptions/aliases sitelink lane); prop:
    ONE property drilled to full rows (rank/qualifiers/reference counts) instead of the
    compact {prop: [values]} map. The entity payload is CC0 structured data; namespace
    prose (CC BY-SA) never rides this endpoint."""
    from ..transport import call_provider

    q = _norm_qid(qid)
    params = {"qid": q}
    if prop is not None:
        params["prop"] = _norm_prop(prop)
    r = call_provider(provider, "entity", params, cache=cache, no_cache=no_cache)
    entities = (r["data"] or {}).get("entities") or {}
    ent = entities.get(q) or entities.get(q.lower()) or (next(iter(entities.values()), None) if entities else None)
    if not ent or ent.get("missing"):
        raise SdkError("upstream_not_found", provider="wikidata",
                       detail=f"no entity {q} upstream (HTTP 404 is the honest miss)")
    claims = ent.get("claims") or {}
    label, label_source = _label(ent, str(lang or "en"))
    aliases = []
    lang_keys = [k for k in sorted((ent.get("aliases") or {}).keys()) if k == lang or k.startswith(lang + "-")]
    if lang_keys:
        aliases = [a.get("value") for a in (ent["aliases"][lang_keys[0]] or [])[:_MAX_ALIAS]]
    desc = ((ent.get("descriptions") or {}).get(lang) or {}).get("value")
    if desc is None:
        site = (ent.get("sitelinks") or {}).get(f"{lang}wiki") or {}
        desc = site.get("description")
    out = {
        "qid": ent.get("id") or q,
        "entity_type": ent.get("type"),
        "modified": ent.get("modified"),
        "lastrevid": ent.get("lastrevid"),
        "lang": lang,
        "label": label,
        "label_source": label_source,
        "description": desc,
        "aliases": aliases,
        "sitelinks_count": len(ent.get("sitelinks") or {}),
        "sitelink_wiki": ((ent.get("sitelinks") or {}).get(f"{lang}wiki") or {}).get("title"),
        "claims_total": sum(len(v) for v in claims.values()),
        "properties_total": len(claims),
        "params": params,
        "_meta": r,
    }
    if prop is not None:
        rows = _prop_rows(claims, params["prop"])
        out["prop"] = params["prop"]
        out["prop_rows"] = rows
        out["claims_shown"] = len(rows)
    else:
        compact, shown = _compact_claims(claims)
        out["claims"] = compact
        out["claims_shown"] = shown
    return out

"""fr_rncp — France compétences: the Répertoire national des certifications professionnelles (RNCP)
and the Répertoire spécifique (RS), France's national registers of professional certifications
(keyless).

training faces (born 0.3.123 = batch E57 under economy; moved to the training domain at its 0.3.124 founding,
batch E58; the apprenticeship and qualification-register batch; probes tmp/probe-e57/).

`fr_rncp_certifications --level NIV6 --q "qualité"`
`fr_rs_records --q CACES`

THE DATASET-IS-THE-INDEX LAW (probed 2026-12-24): both registers are published as one open
dataset on data.gouv.fr (id 5eebbc067a14b6fecc9c9976, "Répertoire national des certifications
professionnelles et répertoire spécifique", maintained by France compétences, rebuilt daily). The
dataset API (GET /api/1/datasets/<id>) lists 8,934 resources — the daily export history — and the
face picks the newest `export-fiches-rncp-*.zip` / `export-fiches-rs-*.zip` by last_modified
(THE LATEST-EXPORT LAW). The zip name carries the export date and the flux version (v4.1) and
rides the cache key, so each day's export is a fresh fetch, never a stale answer.

THE STREAMING LAW: the RNCP export is 76.6 MB zipped and 487 MB of XML (the RS export 12.7 MB /
136 MB) — the zip is fetched whole and cached 7 days, and the XML is parsed with the standard
library's iterparse straight from the zip stream, element by element; nothing but the requested
window is materialized (3,000 records stream in about half a second; a whole-register scan takes
on the order of a minute).

THE VERBATIM LAW: record fields are the publisher's own (NUMERO_FICHE, INTITULE, ETAT_FICHE …)
folded to snake case; values stay in French as published. Codes and labels travel in pairs
(CODES_NSF, CODES_ROME, FORMACODES; the ROME codes are France's occupation classification — the
bridge from a certification to the jobs it leads to). PARTENAIRES (RS only) are organisations —
name, SIRET and habilitation — never persons; a record may carry thousands of them, so the face
returns the count and the first five.

THE TEXT-HEAVY NOTE: the long narrative fields (activites_visees, capacites_attestees,
objectifs_contexte, secteurs_activite, prerequis_entree_formation) ride only with --text.

Licence: free-with-attribution — the dataset is published under the Licence Ouverte 2.0 (lov2,
Etalab): reuse is free, the source (France compétences) and the update date must be cited.
"""
import io
import re
import zipfile
import xml.etree.ElementTree as ET

from ..errors import SdkError

_BASE = "https://www.data.gouv.fr"
_DATASET = "5eebbc067a14b6fecc9c9976"
_LIMIT_CAP = 500
_TEXT_FIELDS = ("activites_visees", "capacites_attestees", "objectifs_contexte", "secteurs_activite",
                "prerequis_entree_formation")

provider = {
    "id": "fr_rncp",
    "baseUrl": _BASE,
    "rate": {"rps": 0.5, "burst": 2},
    "ops": {
        "dataset": {"path": "/api/1/datasets/" + _DATASET, "notFound": [404], "ttl": 12 * 3600, "timeout": 180.0},
        # extension-10 absolute-URL op (the daily export URL carries a resource id and a timestamp)
        "export": {"path": "{zip_url}", "notFound": [404], "ttl": 7 * 24 * 3600, "timeout": 1800.0,
                   "accept": "bytes", "headers": {"Accept": "*/*"}},
    },
    "ttl": {},
}


def _snake(name):
    s = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "_", str(name))
    return re.sub(r"[^A-Za-z0-9]+", "_", s).strip("_").lower()


def _window(limit, offset):
    try:
        lim, off = int(limit), int(offset)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="fr_rncp", detail="limit and offset must be integers")
    if not 1 <= lim <= _LIMIT_CAP:
        raise SdkError("usage_error", provider="fr_rncp", detail=f"limit must be 1-{_LIMIT_CAP}, got {lim}")
    if off < 0:
        raise SdkError("usage_error", provider="fr_rncp", detail="offset must be >= 0")
    return lim, off


def _pairs(el, tag):
    return [{"code": x.findtext("CODE") or None, "libelle": (x.findtext("LIBELLE") or "").strip() or None}
            for x in el.findall(tag)] if el is not None else []


def _load(kind, cache, no_cache):
    """THE LATEST-EXPORT LAW: the dataset record (cached 12 h) names the newest export of the kind.
    -> (date, url, transport envelope of the zip, opened ZipFile)."""
    from ..transport import call_provider

    # the export names: export-fiches-rncp-v4-1-2026-12-24.zip / export-fiches-rs-v4-1-2026-12-24.zip
    pat = re.compile(r"^export-fiches-" + kind + r"-v[\d.-]+-(\d{4}-\d{2}-\d{2})\.zip$", re.I)
    d = call_provider(provider, "dataset", {}, cache=cache, no_cache=no_cache)
    hits = []
    for res in ((d["data"] or {}).get("resources") or []):
        m = pat.match(str(res.get("title") or ""))
        if m and res.get("url"):
            hits.append((str(res.get("last_modified") or ""), m.group(1), res["url"]))
    if not hits:
        raise SdkError("upstream_unavailable", provider="fr_rncp",
                       detail=f"the data.gouv.fr dataset no longer lists an export-fiches-{kind}-*.zip "
                              f"resource (shape drift — the export naming may have changed)")
    _mod, date, url = max(hits)
    r = call_provider(provider, "export", {"zip_url": url}, cache=cache, no_cache=no_cache)
    body = r["data"]
    if isinstance(body, str):
        body = body.encode("latin-1")
    try:
        z = zipfile.ZipFile(io.BytesIO(bytes(body)))
    except zipfile.BadZipFile:
        raise SdkError("upstream_unavailable", provider="fr_rncp", detail=f"the {kind} export did not answer a zip archive")
    return date, url, r, z


def _records(z):
    """THE STREAMING LAW: yield each <FICHE> as an element, clearing as it goes."""
    member = z.namelist()[0]
    ctx = ET.iterparse(z.open(member), events=("start", "end"))
    root = None
    for ev, el in ctx:
        if ev == "start":
            if root is None:
                root = el
            continue
        if el.tag != "FICHE":
            continue
        yield el
        el.clear()
        root.clear()


def _rncp_record(el, text):
    type_el = el.find("ABREGE")
    niv = el.find("NOMENCLATURE_EUROPE")
    rec = {
        "id_fiche": el.findtext("ID_FICHE"),
        "numero_fiche": el.findtext("NUMERO_FICHE"),
        "intitule": el.findtext("INTITULE"),
        "type_code": type_el.findtext("CODE") if type_el is not None else None,
        "type_libelle": type_el.findtext("LIBELLE") if type_el is not None else None,
        "etat_fiche": el.findtext("ETAT_FICHE"),
        "niveau": niv.findtext("NIVEAU") if niv is not None else None,
        "niveau_libelle": niv.findtext("LIBELLE") if niv is not None else None,
        "nsf": _pairs(el.find("CODES_NSF"), "NSF"),
        "rome": _pairs(el.find("CODES_ROME"), "ROME"),
        "certificateurs": [{"nom": c.findtext("NOM_CERTIFICATEUR"),
                             "etat": c.findtext("ETAT_CERTIFICATEUR"),
                             "site_internet": c.findtext("SITE_INTERNET")}
                            for c in el.findall("CERTIFICATEURS/CERTIFICATEUR")],
        "type_emplois_accessibles": (el.findtext("TYPE_EMPLOI_ACCESSIBLES") or "").strip() or None,
        "type_enregistrement": el.findtext("TYPE_ENREGISTREMENT"),
        "date_fin_enregistrement": el.findtext("DATE_FIN_ENREGISTREMENT"),
        "actif": el.findtext("ACTIF"),
    }
    if text:
        for f in _TEXT_FIELDS:
            rec[f] = (el.findtext(f.upper()) or "").strip() or None
    return rec


def _rs_record(el, text):
    rec = {
        "id_fiche": el.findtext("ID_FICHE"),
        "numero_fiche": el.findtext("NUMERO_FICHE"),
        "intitule": el.findtext("INTITULE"),
        "etat_fiche": el.findtext("ETAT_FICHE"),
        "nouvelles_certifications": [x.findtext("ID_FICHE_NOUVELLE_CERTIFICATION")
                                     for x in el.findall("NOUVELLES_CERTIFICATIONS/NOUVELLE_CERTIFICATION")],
        "formacodes": [{"code": x.findtext("CODE"), "libelle": x.findtext("LIBELLE")}
                       for x in el.findall("FORMACODES/FORMACODE")],
        "nsf": _pairs(el.find("CODES_NSF"), "NSF"),
        "certificateurs": [{"nom": c.findtext("NOM_CERTIFICATEUR"), "siret": c.findtext("SIRET_CERTIFICATEUR"),
                            "etat": c.findtext("ETAT_CERTIFICATEUR")} for c in el.findall("CERTIFICATEURS/CERTIFICATEUR")],
        "rome": _pairs(el.find("CODES_ROME"), "ROME"),
        "type_enregistrement": el.findtext("TYPE_ENREGISTREMENT"),
        "date_fin_enregistrement": el.findtext("DATE_FIN_ENREGISTREMENT"),
        "lien_url_description": el.findtext("LIEN_URL_DESCRIPTION"),
        "actif": el.findtext("ACTIF"),
    }
    partners = el.findall("PARTENAIRES/PARTENAIRE")
    rec["partenaires_total"] = len(partners)
    rec["partenaires"] = [{"nom": p.findtext("NOM_PARTENAIRE"), "siret": p.findtext("SIRET_PARTENAIRE"),
                           "habilitation": p.findtext("HABILITATION_PARTENAIRE"),
                           "etat_habilitation": p.findtext("ETAT_HABILITATION")} for p in partners[:5]]
    if text:
        for f in ("capacites_attestees", "objectifs_contexte", "prerequis_entree_formation"):
            rec[f] = (el.findtext(f.upper()) or "").strip() or None
    return rec


def _scan(kind, cache, no_cache, *, q=None, level=None, state=None, text=False, limit=20, offset=0):
    lim, off = _window(limit, offset)
    date, url, r, z = _load(kind, cache, no_cache)
    ql = str(q).strip().lower() if q not in (None, "") else None
    lv = str(level).strip().upper() if level not in (None, "") else None
    st = str(state).strip().lower() if state not in (None, "") else None
    out, matched, total = [], 0, 0
    for el in _records(z):
        total += 1
        if lv and (el.findtext("NOMENCLATURE_EUROPE/NIVEAU") or "").strip().upper() != lv:
            continue
        if st and (el.findtext("ETAT_FICHE") or "").strip().lower() != st:
            continue
        rec = _rncp_record(el, text) if kind == "rncp" else _rs_record(el, text)
        if ql:
            hay = " ".join(str(v) for v in rec.values() if isinstance(v, str)).lower()
            if ql not in hay and not any(ql in str(v).lower() for v in rec.values() if not isinstance(v, str)):
                continue
        matched += 1
        if off < matched <= off + lim:
            out.append(rec)
    return {"export_date": date, "source_url": url, "count": len(out), "matched_total": matched,
            "rows_total": total, "rows": out,
            "params": {"q": q, "level": level, "state": state, "text": bool(text), "limit": lim, "offset": off},
            "_meta": r}


def certifications_raw(*, q=None, level=None, state=None, text=False, limit=20, offset=0,
                       cache=None, no_cache=False) -> dict:
    """-> {export_date, source_url, count, matched_total, rows_total, rows[], params, _meta}.
    The RNCP register (degrees, professional titles, certificates of professional qualification):
    numero_fiche (RNCP11106), intitule, type (Licence professionnelle, Titre … — the publisher's own ABREGE wording), the European
    qualification level (NIV6), NSF field codes, ROME occupation codes, the awarding bodies.
    level filters the niveau exactly (NIV3 … NIV8); state on ETAT_FICHE (Publiée / Archivée …)."""
    return _scan("rncp", cache, no_cache, q=q, level=level, state=state, text=text, limit=limit, offset=offset)


def records_raw(*, q=None, state=None, text=False, limit=20, offset=0, cache=None, no_cache=False) -> dict:
    """-> {export_date, source_url, count, matched_total, rows_total, rows[], params, _meta}.
    The Répertoire spécifique (short training certificates): numero_fiche (RS5101), intitule,
    FORMACODE training-subject codes, NSF codes, the certificateurs with their SIRET, the partner
    training organisations (count and the first five: name + SIRET + habilitation)."""
    return _scan("rs", cache, no_cache, q=q, state=state, text=text, limit=limit, offset=offset)

"""gbif — Global Biodiversity Information Facility API (api.gbif.org/v1; keyless).

esg biodiversity face (0.3.105 = batch E39; admitted from research booklet 783 esg-sweep,
re-probed live 2026-12-10, tmp/probe-esg-03105/ probe1/3/4). Three faces: the name search
(species), the occurrence record search and the dataset search.

THE IN-BAND LICENCE LAW: every occurrence row and every dataset row carries its own `license`
URL (http://creativecommons.org/licenses/by/4.0/legalcode, …/publicdomain/zero/1.0/legalcode,
…/by-nc/4.0/legalcode). The corpus is MIXED — measured 2026-12-10 on Quercus robur
(taxonKey 2878688): 1,743,637 records = CC BY 4.0 864,762 + CC0 452,629 + CC BY-NC 4.0 426,246
(24% NON-COMMERCIAL); datasets 125,951 = CC0 66,549 + CC BY 49,873 + CC BY-NC 9,475 +
UNSPECIFIED 51 + UNSUPPORTED 3. So the occurrence face DEFAULTS TO OPEN LICENCES ONLY
(license=CC0_1_0 + license=CC_BY_4_0) and reports, on every defaulted call, the licence split
of the unrestricted query (one limit=0 facet=license call, 223 B) — the caller sees exactly
how many records were excluded and why. `include_non_commercial=True` opts in; an explicit
`license` list is passed verbatim. The licence filter takes REPEATED KEYS ONLY — the
comma-joined form answers 400 "Cannot parse CC0_1_0,CC_BY_4_0 into a known License".

THE PAGE-CAP LAW (measured): occurrence search clamps `limit` at 300 SILENTLY (301, 1000 and
1001 all answered 300 rows, byte-identical) — so the local wall is 300, never above; the
species and dataset searches answered limit=1000 (1.18 MB) — capped locally at 300 as an
envelope-size cap. THE DEEP-PAGING LAW: offset + limit must be <= 100001 (400 plain text
"Max offset of 100001 exceeded: 99990 + 20") — deeper walks are the batch pipeline's duty.

THE SELF-VALIDATING-ENUM LAW: a wrong license / basisOfRecord / rank value answers 400 plain
text naming the type ("Cannot parse NOT_A_LICENSE into a known License", "… FOO into a known
BasisOfRecord", "… NOTARANK into a known Rank") — passed through verbatim, no local closed
sets. An UNKNOWN query parameter is silently ignored (count unchanged) — harmless, and the
opposite of the Elexon dead-param trap because it does not change the answer.

THE VACUOUS-TAXON NOTE: taxonKey 2878687 is a childless hybrid name — every probe on it
answered count=0 and looked like a dead filter; the backbone usage key comes from
/v1/species/match (Quercus robur -> 2878688). Take taxon keys from gbif_species_search rows.

THE BACKBONE-DEFAULT LAW: the name search defaults to the GBIF Backbone Taxonomy
(d7dddbf4-2cf0-4f39-9b2a-bb099caae36c, CC BY 4.0, doi 10.15468/39omei — the de-duplicated
reference taxonomy; quercus -> 10,230 backbone names against 53,200 across every checklist);
dataset_key="all" searches every checklist.

`country=ZZ` is NOT an error — it is the upstream's unknown-country bucket (651 records),
so country values are format-checked only (ISO 3166-1 alpha-2). The marketing site
(www.gbif.org) sits behind a WAF shell; the API host is clean (robots: only /v1/image/unsafe
is disallowed for `*`). No published quota -> 0.5 rps; cache-control max-age=600 -> TTL 600 s
(1 h on the dataset catalogue).
"""
import re

from ..errors import SdkError

BACKBONE = "d7dddbf4-2cf0-4f39-9b2a-bb099caae36c"
OPEN_LICENSES = ("CC0_1_0", "CC_BY_4_0")
_PAGE_CAP = 300          # the upstream clamps occurrence pages at 300; species/dataset pages ride the same envelope cap
_OFFSET_SUM_MAX = 100001  # offset + limit must not exceed this
_COUNTRY_RE = re.compile(r"^[A-Za-z]{2}$")
_YEAR_RE = re.compile(r"^\d{4}(,\d{4})?$|^,\d{4}$|^\d{4},$")

provider = {
    "id": "gbif",
    "baseUrl": "https://api.gbif.org",
    "rate": {"rps": 0.5, "burst": 2},
    "ops": {
        "species": {"path": "/v1/species/search", "ttl": 600, "timeout": 60.0},
        "occurrence": {"path": "/v1/occurrence/search", "ttl": 600, "timeout": 120.0},
        "occurrence_licence_split": {"path": "/v1/occurrence/search", "ttl": 600},
        "datasets": {"path": "/v1/dataset/search", "ttl": 3600, "timeout": 60.0},
    },
    "ttl": {},
}


def _page(limit, offset):
    try:
        lim, off = int(limit), int(offset)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="gbif",
                       detail=f"limit must be an integer 1-{_PAGE_CAP} and offset an integer >= 0, "
                              f"got limit={limit!r} offset={offset!r}")
    if not 1 <= lim <= _PAGE_CAP:
        raise SdkError("usage_error", provider="gbif",
                       detail=f"limit must be 1-{_PAGE_CAP} (the occurrence search clamps at 300 silently "
                              f"above it — the page-cap law), got {limit!r}")
    if off < 0:
        raise SdkError("usage_error", provider="gbif", detail=f"offset must be >= 0, got {offset!r}")
    if off + lim > _OFFSET_SUM_MAX:
        raise SdkError("usage_error", provider="gbif",
                       detail=f"offset + limit must be <= {_OFFSET_SUM_MAX} (the deep-paging law — the upstream "
                              f"answers 400 'Max offset of 100001 exceeded'); deeper walks are the batch "
                              f"pipeline's duty, got offset={offset} limit={limit}")
    return lim, off


def _list(v, name):
    if v is None:
        return None
    items = [str(x).strip() for x in (v if isinstance(v, (list, tuple)) else [v])]
    items = [x for x in items if x]
    return items or None


def _country(v):
    items = _list(v, "country")
    if items is None:
        return None
    bad = [x for x in items if not _COUNTRY_RE.match(x)]
    if bad:
        raise SdkError("usage_error", provider="gbif",
                       detail=f"country takes ISO 3166-1 alpha-2 codes (repeatable), got {bad} "
                              f"(note: ZZ is the upstream's unknown-country bucket, not an error)")
    return [x.upper() for x in items]


def _year(v):
    s = str(v or "").strip()
    if not s:
        return None
    if not _YEAR_RE.match(s):
        raise SdkError("usage_error", provider="gbif",
                       detail=f"year is a single year or an open/closed range in the upstream syntax "
                              f"(2020, 2000,2024, 2020, or ,2000), got {v!r}")
    return s


def species_raw(q=None, rank=None, status=None, higher_taxon_key=None, dataset_key=BACKBONE,
                *, limit=50, offset=0, cache=None, no_cache=False):
    """→ {total, count, offset, limit_applied, licence, dataset_scope, rows[], params, _meta}.
    Name search over taxonomic checklists: rows are the name-usages verbatim (key = the
    taxonKey for the occurrence face, scientificName, canonicalName, rank, kingdom …
    phylum … family, status, nubKey, numDescendants, numOccurrences). `q` is a contains match
    (case-insensitive); without q the whole checklist pages through (48.9 M names across
    every dataset — scope it with dataset_key). THE BACKBONE-DEFAULT LAW: the GBIF Backbone
    Taxonomy is searched unless dataset_key names another checklist or "all"."""
    from ..transport import call_provider

    lim, off = _page(limit, offset)
    wire = {"limit": lim, "offset": off}
    qs = str(q or "").strip()
    if qs:
        wire["q"] = qs
    for name, value in (("rank", rank), ("status", status), ("higherTaxonKey", higher_taxon_key)):
        v = str(value or "").strip()
        if v:
            wire[name] = v
    dk = str(dataset_key or "").strip()
    scope = "all datasets (every checklist; licences vary per source dataset)" if dk.lower() == "all" \
        else ("GBIF Backbone Taxonomy (CC BY 4.0)" if dk == BACKBONE else f"checklist {dk}")
    if dk and dk.lower() != "all":
        wire["datasetKey"] = dk
    r = call_provider(provider, "species", wire, cache=cache, no_cache=no_cache)
    doc = r["data"] or {}
    rows = doc.get("results") if isinstance(doc.get("results"), list) else []
    return {"total": doc.get("count"), "count": len(rows), "offset": doc.get("offset", off),
            "limit_applied": doc.get("limit", lim), "end_of_records": doc.get("endOfRecords"),
            "licence": "CC BY 4.0" if dk == BACKBONE or not dk else "per source dataset (datasetKey rides every row)",
            "dataset_scope": scope, "rows": rows, "params": wire, "_meta": r}


def occurrence_raw(taxon_key=None, scientific_name=None, country=None, year=None, month=None,
                   basis_of_record=None, dataset_key=None, geometry=None, license=None,
                   include_non_commercial=False, *, limit=50, offset=0, cache=None, no_cache=False):
    """→ {total, count, offset, limit_applied, licence, licence_filter, licence_split, rows[],
    params, _meta}. Occurrence records: rows verbatim (60+ keys incl. gbifID, scientificName,
    basisOfRecord, country, eventDate, decimalLatitude/Longitude, datasetKey, datasetName,
    license — the in-band licence URL). At least one selector is required (taxon_key,
    scientific_name, dataset_key or geometry). THE IN-BAND LICENCE LAW: by default only open
    licences (CC0 + CC BY 4.0) are returned and `licence_split` reports the unrestricted
    query's distribution; include_non_commercial=True drops the licence filter."""
    from ..transport import call_provider

    lim, off = _page(limit, offset)
    wire = {"limit": lim, "offset": off}
    tk = str(taxon_key or "").strip()
    if tk:
        wire["taxonKey"] = tk
    sn = str(scientific_name or "").strip()
    if sn:
        wire["scientificName"] = sn
    countries = _country(country)
    if countries:
        wire["country"] = countries
    y = _year(year)
    if y:
        wire["year"] = y
    if month is not None and str(month).strip():
        try:
            mo = int(month)
        except (TypeError, ValueError):
            raise SdkError("usage_error", provider="gbif", detail=f"month must be 1-12, got {month!r}")
        if not 1 <= mo <= 12:
            raise SdkError("usage_error", provider="gbif", detail=f"month must be 1-12, got {month!r}")
        wire["month"] = mo
    basis = _list(basis_of_record, "basis_of_record")
    if basis:
        wire["basisOfRecord"] = basis
    dk = str(dataset_key or "").strip()
    if dk:
        wire["datasetKey"] = dk
    geo = str(geometry or "").strip()
    if geo:
        wire["geometry"] = geo
    if not (tk or sn or dk or geo):
        raise SdkError("usage_error", provider="gbif",
                       detail="at least one selector is required (taxon_key, scientific_name, dataset_key "
                              "or geometry) — the occurrence index holds ~2.9 billion records; a bare scan "
                              "is the batch pipeline's duty")
    lic = _list(license, "license")
    defaulted = False
    split = None
    if lic:
        wire["license"] = lic
        lic_filter = {"mode": "explicit", "licenses": lic}
    elif include_non_commercial:
        lic_filter = {"mode": "all licences (include_non_commercial)", "licenses": None}
    else:
        defaulted = True
        wire["license"] = list(OPEN_LICENSES)
        lic_filter = {"mode": "open licences only (default)", "licenses": list(OPEN_LICENSES)}
        # the licence split of the UNRESTRICTED query (limit=0 + facet=license; ~200 B)
        r2 = call_provider(provider, "occurrence_licence_split",
                           {**{k: v for k, v in wire.items() if k not in ("limit", "offset", "license")},
                            "limit": 0, "facet": "license", "facetLimit": 10},
                           cache=cache, no_cache=no_cache)
        d2 = r2["data"] or {}
        split = {"total_unrestricted": d2.get("count"),
                 "by_license": {c.get("name"): c.get("count")
                                for f in (d2.get("facets") or []) if f.get("field") == "LICENSE"
                                for c in (f.get("counts") or []) if c.get("name") is not None}}
    r = call_provider(provider, "occurrence", wire, cache=cache, no_cache=no_cache)
    doc = r["data"] or {}
    rows = doc.get("results") if isinstance(doc.get("results"), list) else []
    return {"total": doc.get("count"), "count": len(rows), "offset": doc.get("offset", off),
            "limit_applied": doc.get("limit", lim), "end_of_records": doc.get("endOfRecords"),
            "licence": "in-band: every row carries its own license URL (CC0 1.0 / CC BY 4.0 by default)",
            "licence_filter": lic_filter, "licence_split": split,
            "excluded_non_commercial": (split["total_unrestricted"] - doc["count"]
                                        if defaulted and split and isinstance(split.get("total_unrestricted"), int)
                                        and isinstance(doc.get("count"), int) else None),
            "rows": rows, "params": wire, "_meta": r}


def datasets_raw(q=None, license=None, dataset_type=None, publishing_country=None, *,
                 limit=50, offset=0, cache=None, no_cache=False):
    """→ {total, count, offset, limit_applied, licence, rows[], params, _meta}. Dataset search:
    rows are the dataset records verbatim (key, title, license — in-band, recordCount,
    publishingOrganizationTitle, publishingCountry, doi, type OCCURRENCE/CHECKLIST/…)."""
    from ..transport import call_provider

    lim, off = _page(limit, offset)
    wire = {"limit": lim, "offset": off}
    qs = str(q or "").strip()
    if qs:
        wire["q"] = qs
    lic = _list(license, "license")
    if lic:
        wire["license"] = lic
    dt = str(dataset_type or "").strip()
    if dt:
        wire["type"] = dt
    pc = _country(publishing_country)
    if pc:
        wire["publishingCountry"] = pc
    r = call_provider(provider, "datasets", wire, cache=cache, no_cache=no_cache)
    doc = r["data"] or {}
    rows = doc.get("results") if isinstance(doc.get("results"), list) else []
    return {"total": doc.get("count"), "count": len(rows), "offset": doc.get("offset", off),
            "limit_applied": doc.get("limit", lim), "end_of_records": doc.get("endOfRecords"),
            "licence": "in-band: every dataset row carries its own license (mixed: CC0 1.0 / CC BY 4.0 / "
                       "CC BY-NC 4.0)",
            "rows": rows, "params": wire, "_meta": r}

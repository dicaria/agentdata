"""nl_ndw — NDW (Nationale Databank Wegverkeersgegevens) open-data file index
(opendata.ndw.nu; keyless) + the emission-zones and bicycle-GIS API doors
(data.ndw.nu / dexter.ndw.nu; keyless).

transportation faces: 0.3.103 = batch E37 (the open-data file index, admitted from research
booklet 782, re-probed live 2026-12-09, tmp/probe-transport-03101/); 0.3.107 = batch E41 (the
two API doors below, admitted from research booklet 785, re-probed live 2026-12-11,
tmp/probe-transport-03107/ probe1-4). THREE hosts, ONE provider (the gb-lse precedent): the
NDW family is one operator with one politeness bucket, and the two newer doors ride
absolute-path ops.

THE OPEN-DATA FILE INDEX (opendata.ndw.nu): an Apache autoindex HTML (~31 dataset files:
actueel_beeld.xml.gz, charging_point_locations.geojson.gz, …) parsed into rows (file + href).
The bodies themselves (DATEX II / geojson.gz) are batch-pipeline territory — the face is the
coordinates, same posture as euasl_datasets. THE AUTOINDEX LAW: the index sorts by name
(?C=N;O=D links are the Apache sort headers — filtered out of rows); file rows are the hrefs
without a query part.

THE EMISSION-ZONES DOOR (data.ndw.nu) rides THE HUMAN-USE-API EXCEPTION LAW — the second
in-code application of the user's booklet-770 ruling (the first was us_nws, E39); the
three-piece trail is carried here and in the registry row:
  1. robots verbatim — data.ndw.nu/robots.txt answers `User-agent: *` / `Disallow: /` (26 B,
     tmp/probe-transport-03107/robots_data_ndw_nu.body, read BEFORE any API call; the host
     redirects to an Azure static app whose robots says the same).
  2. documented API — the NDW documentation itself hands out the endpoint verbatim:
     docs.ndw.nu/data-uitwisseling/interface-beschrijvingen/emissiezones-api/ (122,452 B
     archived) carries data.ndw.nu/api/rest/static-road-data/emission-zones/v1/map. The SDK
     calls that documented endpoint only — no web traversal.
  3. licence — NDW open data is CC0 1.0 (docs.ndw.nu/algemeen/data-gebruiksvoorwaarden/
     verbatim: "wordt de door NDW als open data beschikbaar gestelde informatie aangeboden
     onder de Creative Commons Zero (CC0 1.0) licentie" — the domain default unless a specific
     dataset or API states otherwise).
Answer (live 2026-12-11): one GeoJSON FeatureCollection, 42 zones / 361,688 B — the Dutch
zero-emission and environmental zones with their regulation ids (gmb-… / stcrt-… gazette
numbers, plus the honest 'geen' / 'onbekend' spellings), the county card {code, gmCode, name,
localName}, exemptions [{vehicleType, classification EURO class}], trafficOrderStatus
(DEFINITIVE 38 / PLANNED 4 — PLANNED zones carry validFrom up to 2030), zoneType
(ZERO_EMISSION_ZONE 29 / ENVIRONMENTAL_ZONE 13), urlForInformation (the municipality's own
info page) and the Polygon / MultiPolygon geometry (up to 43K chars a zone). THE NO-STORE LAW
(cache-control: no-cache, no-store, must-revalidate): the face always passes no_cache=True —
every call refetches, politeness rides the rate limiter alone. THE SILENT-PARAM LAW: a query
parameter is silently ignored (361,688 B byte-identical with ?bogus=1) — there are no upstream
filters, every filter is local.

THE FIETS-GIS DOOR (dexter.ndw.nu) is the Dexter bicycle-count GIS: one documented path
/api/gis/bicycle-data/complete/v1 (the OpenAPI spec bicycle-gis-spec.yml 6,221 B is public on
docs.ndw.nu — THE SPEC-IS-DOCUMENT LAW: the mkdocs Swagger iframe page embeds `var url =
"../bicycle-gis-spec.yml"`). THE SPEC-DECLARES-BEARER NOTE: the spec's top-level security is
BearerAuth — but the deployed complete endpoint answers keyless 200 (measured 2026-12-11) while
the sibling explore/prefix/geo endpoints honour the Bearer gate with 401 (booklet 785): the GIS
complete snapshot is open, the query family is not — keyless-only takes the snapshot and leaves
the gated family alone. dexter.ndw.nu/robots.txt answers the Angular app shell (29,511 B HTML,
title "NDW Dexter") = no robots file, no disallow — robots are judged by the BODY, not the
status code. Answer (live 2026-12-11): 12,307 Point features / 5,392,832 B — one row per
bicycle count location: id (PGL08_EDE_182 form, unique), name (the street segment), contractor,
authority + authorityId (32 / 55 distinct), equipmentType (Dutch: lus, Drukknop, Koplus,
telslang, radar, lidar…), locationType (PERMANENT 7,291 / PERIODIC 5,016), bearing (0-359),
validFrom/validUntil, aliases. THE IN-BAND LICENCE LAW: every record carries its own
licenseCategory — 'pddl' / 'PDDL' (case varies upstream; 12,306 of 12,307 rows) and one free-text
'Open teldata fiets' — so the category is NOT a closed set and the filter is a case-insensitive
exact match; the NDW domain licence (CC0 1.0) and the per-record category are two layers and
both are stated (read a row's licenseCategory before reuse). cache-control: no-cache +
must-revalidate with an etag — the SDK has no revalidation channel, so this face never reads or
writes the response cache either.

Licence summary: NDW open data CC0 1.0 domain-wide (the terms page qualifies it: "Tenzij bij
een specifieke dataset, API of ander dataproduct uitdrukkelijk anders is vermeld" — unless a
specific dataset states otherwise); the fiets rows carry the per-record layer in-band.
Robots: opendata.ndw.nu 404 = no rules (E37); data.ndw.nu full-block (see the exception trail);
dexter.ndw.nu app shell = none; docs.ndw.nu path-level disallows only (not touched).
Politeness: 0.5 rps / burst 2 across the whole NDW family (one operator bucket).
"""
import re

from ..errors import SdkError

_FILE_RE = re.compile(r'<a\s+href="([^"?]+)"[^>]*>[^<]*</a>')

_LIMIT_CAP = 500  # a local slice cap (envelope size, not upstream politeness)
_STATUSES = ("DEFINITIVE", "PLANNED")
_ZONE_TYPES = ("ZERO_EMISSION_ZONE", "ENVIRONMENTAL_ZONE")
_LOCATION_TYPES = ("PERMANENT", "PERIODIC")

provider = {
    "id": "nl_ndw",
    "baseUrl": "https://opendata.ndw.nu",
    "rate": {"rps": 0.5, "burst": 2},
    "ops": {
        "index": {"path": "/", "accept": "text", "ttl": 7 * 86400},
        # batch E41: two more NDW API doors, absolute paths (the gb-lse multi-host precedent) —
        # THE NO-STORE / NO-CACHE LAW: no ttl, and both faces always pass no_cache=True
        "emission_zones": {"path": "https://data.ndw.nu/api/rest/static-road-data/emission-zones/v1/map",
                           "accept": "text", "timeout": 120.0},
        "fiets_gis": {"path": "https://dexter.ndw.nu/api/gis/bicycle-data/complete/v1",
                      "accept": "text", "timeout": 120.0},
    },
    "ttl": {},
}

_EM_ZONES_URL = provider["ops"]["emission_zones"]["path"]
_FIETS_GIS_URL = provider["ops"]["fiets_gis"]["path"]
_FIETS_DOCS_URL = "https://dexter.ndw.nu/documentation/traffic-data/bicycle/"


def _slice(limit, offset):
    try:
        lim, off = int(limit), int(offset)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="nl_ndw",
                       detail=f"limit must be an integer 1-{_LIMIT_CAP} and offset an integer >= 0, "
                              f"got limit={limit!r} offset={offset!r}")
    if not 1 <= lim <= _LIMIT_CAP:
        raise SdkError("usage_error", provider="nl_ndw",
                       detail=f"limit must be 1-{_LIMIT_CAP} (a local slice — the answers ship in one "
                              f"document, there is no upstream limit parameter), got {limit!r}")
    if off < 0:
        raise SdkError("usage_error", provider="nl_ndw",
                       detail=f"offset must be >= 0 (a local slice offset), got {offset!r}")
    return lim, off


def _closed(value, vocab, name):
    v = str(value or "").strip().upper()
    if v and v not in vocab:
        raise SdkError("usage_error", provider="nl_ndw",
                       detail=f"{name} must be one of {list(vocab)} (the measured upstream vocabulary), "
                              f"got {value!r}")
    return v or None


def _features(r, what):
    """accept:'text' hands the raw GeoJSON string; anything but a FeatureCollection is shape drift."""
    import json

    try:
        doc = json.loads(r["data"] if isinstance(r["data"], str) else "")
    except ValueError as e:
        raise SdkError("upstream_unavailable", provider="nl_ndw",
                       detail=f"the {what} answer is not JSON ({e}) — the door may have moved; re-probe")
    if not isinstance(doc, dict) or doc.get("type") != "FeatureCollection" \
            or not isinstance(doc.get("features"), list):
        raise SdkError("upstream_unavailable", provider="nl_ndw",
                       detail=f"the {what} answer is not a GeoJSON FeatureCollection — the door may "
                              f"have moved; re-probe (tmp/probe-transport-03107/)")
    return doc["features"]


def index_raw(*, limit=50, offset=0, cache=None, no_cache=False):
    """→ {total, count, offset, limit_applied, licence, rows[], params, _meta}. The open-data
    file index — rows = {file, href} sorted by name (the Apache sort-header links are
    filtered; hrefs are absolute). Filenames are stable; the bodies (DATEX II / geojson.gz)
    go through the batch pipeline, this face gives coordinates. limit/offset are LOCAL
    slices over the one cached fetch."""
    from ..transport import call_provider

    lim, off = _slice(limit, offset)
    r = call_provider(provider, "index", {}, cache=cache, no_cache=no_cache)
    html = r["data"] if isinstance(r["data"], str) else ""
    base = provider["baseUrl"].rstrip("/")
    rows = []
    for href in _FILE_RE.findall(html):
        if href.startswith(("http://", "https://")):
            continue  # the page nav (www.ndw.nu / mijn.ndw.nu) rides absolute links — file rows are relative
        name = href.rsplit("/", 1)[-1]
        if name:
            rows.append({"file": name, "href": base + "/" + href.lstrip("/")})
    return {"total": len(rows), "count": len(rows[off:off + lim]), "offset": off,
            "limit_applied": lim, "licence": "CC0 1.0",
            "rows": rows[off:off + lim], "params": {}, "_meta": r}


def _zone_row(f):
    p = f.get("properties") or {}
    county = p.get("county") or {}
    geom = f.get("geometry") or {}
    return {"id": f.get("id") or p.get("environmentalZoneId"),
            "identification": p.get("identification"),
            "regulation_id": p.get("regulationId"),
            "county": {"code": county.get("code"), "gm_code": county.get("gmCode"),
                       "name": county.get("name"), "local_name": county.get("localName")},
            "zone_type": p.get("zoneType"),
            "status": p.get("trafficOrderStatus"),
            "valid_from": p.get("validFrom"),
            "valid_to": p.get("validTo"),
            "exemptions": p.get("exemptions") or [],
            "taxi_max_registration_year": p.get("taxiMaxRegistrationYear"),
            "url_for_information": p.get("urlForInformation"),
            "geometry_type": geom.get("type"),
            "geometry": geom}


def emission_zones_raw(q=None, county=None, status=None, zone_type=None, *,
                       limit=50, offset=0, cache=None, no_cache=False):
    """→ {total, count, offset, limit_applied, status_counts, zone_type_counts, county_counts,
    licence, rows[], params, _meta}. The Dutch emission-zone map — one GeoJSON FeatureCollection
    (42 zones live 2026-12-11: zero-emission and environmental zones with their gazette
    regulation ids, the county card, the EURO-class exemptions and the zone polygons). THE
    HUMAN-USE-API EXCEPTION LAW (the second application): data.ndw.nu's robots.txt disallows all
    crawling; this face calls the one endpoint the NDW documentation itself hands out (the
    three-piece trail rides this docstring and the registry row). THE SILENT-PARAM LAW: the
    endpoint ignores query parameters, so q (identification + regulation id substring), county
    (gmCode / name / localName substring), status and zone_type (the measured two-value
    vocabularies, walled locally) are all LOCAL filters and --limit/--offset a local slice.
    THE NO-STORE LAW: every call refetches (cache-control no-store — never cached)."""
    from ..transport import call_provider

    lim, off = _slice(limit, offset)
    st = _closed(status, _STATUSES, "status")
    zt = _closed(zone_type, _ZONE_TYPES, "zone_type")
    qv = str(q or "").strip().lower()
    cv = str(county or "").strip().lower()
    r = call_provider(provider, "emission_zones", {}, cache=cache, no_cache=True)  # THE NO-STORE LAW
    feats = _features(r, "emission-zones map")
    counts_status, counts_type, counts_county = {}, {}, {}
    rows = []
    for f in feats:
        row = _zone_row(f)
        counts_status[str(row["status"])] = counts_status.get(str(row["status"]), 0) + 1
        counts_type[str(row["zone_type"])] = counts_type.get(str(row["zone_type"]), 0) + 1
        cname = str(row["county"]["name"])
        counts_county[cname] = counts_county.get(cname, 0) + 1
        if st and row["status"] != st:
            continue
        if zt and row["zone_type"] != zt:
            continue
        if cv:
            hay = " ".join(str(row["county"][k] or "") for k in ("gm_code", "name", "local_name")).lower()
            if cv not in hay:
                continue
        if qv:
            hay = " ".join(str(row[k] or "") for k in ("identification", "regulation_id")).lower()
            if qv not in hay:
                continue
        rows.append(row)
    params = {k: v for k, v in (("q", qv or None), ("county", cv or None),
                                ("status", st), ("zone_type", zt)) if v}
    return {"total": len(rows), "count": len(rows[off:off + lim]), "offset": off,
            "limit_applied": lim, "status_counts": counts_status, "zone_type_counts": counts_type,
            "county_counts": dict(sorted(counts_county.items())),
            "licence": "CC0 1.0",
            "rows": rows[off:off + lim], "params": params, "_meta": r}


def _bike_row(f):
    p = f.get("properties") or {}
    geom = f.get("geometry") or {}
    return {"id": p.get("id"), "name": p.get("name"), "contractor": p.get("contractor"),
            "authority": p.get("authority"), "authority_id": p.get("authorityId"),
            "equipment_type": p.get("equipmentType"), "location_type": p.get("locationType"),
            "bearing": p.get("bearing"), "valid_from": p.get("validFrom"),
            "valid_until": p.get("validUntil"), "aliases": p.get("aliases") or [],
            "license_category": p.get("licenseCategory"),
            "geometry_type": geom.get("type"), "geometry": geom}


def fiets_gis_raw(q=None, authority=None, location_type=None, license_category=None, *,
                  limit=50, offset=0, cache=None, no_cache=False):
    """→ {total, count, offset, limit_applied, location_type_counts, license_category_counts,
    authority_count, licence, rows[], params, _meta}. The Dexter bicycle-count GIS snapshot —
    one GeoJSON FeatureCollection (12,307 Point features live 2026-12-11 / 5.4 MB: every
    bicycle count location with its street segment, contractor, authority, equipment type,
    bearing, validity window and the per-record licence category). THE IN-BAND LICENCE LAW:
    licenseCategory rides every record ('pddl'/'PDDL' on 12,306 of 12,307 rows, one free-text
    'Open teldata fiets' — not a closed set, so --license-category is a case-insensitive exact
    match) and the NDW domain licence is CC0 1.0 — two layers, both stated. THE
    SPEC-DECLARES-BEARER NOTE: the OpenAPI spec declares BearerAuth, but this one documented
    path answers keyless while the sibling explore/prefix/geo endpoints answer 401 — the
    snapshot is taken as published, the gated query family is not touched. THE NO-CACHE LAW:
    cache-control no-cache + must-revalidate with an etag and no revalidation channel — every
    call refetches (5.4 MB; filter before you page). location_type is the measured two-value
    closed set (walled locally); q / authority are local substrings (authority matches
    authorityId and the authority name); --limit/--offset a local slice."""
    from ..transport import call_provider

    lim, off = _slice(limit, offset)
    lt = _closed(location_type, _LOCATION_TYPES, "location_type")
    qv = str(q or "").strip().lower()
    av = str(authority or "").strip().lower()
    lcv = str(license_category or "").strip().lower()
    r = call_provider(provider, "fiets_gis", {}, cache=cache, no_cache=True)  # THE NO-CACHE LAW
    feats = _features(r, "bicycle GIS snapshot")
    counts_lt, counts_lic = {}, {}
    authorities = set()
    rows = []
    for f in feats:
        row = _bike_row(f)
        counts_lt[str(row["location_type"])] = counts_lt.get(str(row["location_type"]), 0) + 1
        counts_lic[str(row["license_category"])] = counts_lic.get(str(row["license_category"]), 0) + 1
        authorities.add(str(row["authority"]))
        if lt and row["location_type"] != lt:
            continue
        if lcv and str(row["license_category"] or "").strip().lower() != lcv:
            continue
        if av:
            hay = f"{row['authority'] or ''} {row['authority_id'] or ''}".lower()
            if av not in hay:
                continue
        if qv:
            hay = " ".join(str(row[k] or "") for k in ("name", "id", "contractor", "equipment_type")).lower()
            if qv not in hay:
                continue
        rows.append(row)
    params = {k: v for k, v in (("q", qv or None), ("authority", av or None),
                                ("location_type", lt), ("license_category", license_category)) if v}
    return {"total": len(rows), "count": len(rows[off:off + lim]), "offset": off,
            "limit_applied": lim, "location_type_counts": counts_lt,
            "license_category_counts": counts_lic, "authority_count": len(authorities),
            "licence": ("in-band: every record carries its own licenseCategory "
                        "(pddl / PDDL on nearly all rows, one free-text value observed; "
                        "case varies upstream) over the NDW domain CC0 1.0 — read the row's "
                        "license_category before reuse"),
            "rows": rows[off:off + lim], "params": params, "_meta": r}

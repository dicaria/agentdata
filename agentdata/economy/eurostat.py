"""eurostat — Eurostat dissemination API provider (ec.europa.eu; keyless, no registration).

Three faces: table (one Eurostat table x the filters you give), dataflows (the dataflow
catalogue) and dataflow (one dataflow's metadata card).

The table face. The upstream speaks JSON-stat 2.0:
values live in a flat index map and the dimensions carry the code -> position map that rebuilds
the grid.

Shapes verified by first-hand live probing 2026-11-02 (tmp/probe-economy/):
GET /data/{table}?format=JSON&lang=EN&geo=DE&sinceTimePeriod=2022&untilTimePeriod=2023
  -> {version, class, label, source, updated, value:{flatIdx:num}, status:{flatIdx:code},
      id:[dim...], size:[...], dimension:{dim:{label, category:{index:{code:pos}, label:{...}}}}}
  * several values for one dimension = REPEATED parameters (geo=DE&geo=FR -> 2 cells; the "+"
    form is a 400 and the comma form silently yields 0 cells — the upstream "empty, no error"
    trap);
  * sinceTimePeriod / untilTimePeriod bound the time axis (verified: DE 2022-2023 -> 2 cells);
  * a geo that is not in the table yields size 0 / zero cells and NO error (the upstream
    "silent empty" family — a zero-cell answer is reported as zero cells, never as data);
  * the grid is row-major with the LAST dimension fastest (verified: flat 157 -> time 1985, sex F);
  * `status` carries the cell flags (b = break in time series, e = estimated, p = provisional).
Rate: no official limit published -> polite tier 1 rps / burst 2. TTL: 12h (Eurostat refreshes
daily and stamps `updated`).

The two catalogue faces (0.3.108 E42) — verified first-hand 2026-12-11/14
(tmp/probe-economy-03108/):
  * THE LANE LAW: the structure metadata rides the SDMX 2.1 lane under ANOTHER base on the
    same host — https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/dataflow/… — beside
    the JSON-stat lane the table face rides (so both ops are absolute-URL ops, extension 10).
  * THE ACCEPT LAW (found by the live check 2026-12-14, the probe lane had hidden it): the
    lane switches formatters on Accept — under the transport's default application/json it
    answers 400 ERR_NO_LANGUAGE "ALL_DATAFLOWS (ALL,ALL) in format JSONSTAT must have a
    language specified"; both ops declare the SDMX-ML Accept
    (application/vnd.sdmx.structure+xml; version=2.1), under which a JSON accept answers 406
    and format=sdmx-json answers 406 UNSUPPORTED_FORMAT — the lane is SDMX-ML only.
  * THE NO-LANG LAW: lang=EN on the catalogue lane answers 400 ERR_LANGUAGE "Language EN is
    not supported for ALL_DATAFLOWS" — the JSON-stat lane's language parameter is a wall
    here; the no-lang form answers 200.
  * THE STUB LAW: ?detail=allstubs answers every dataflow as a stub (id / agencyID / version /
    isFinal / structureURL + the names) in ONE payload — 7,116,156 B SDMX-ML for 8,200
    dataflows on probe day; the full-detail form is 39,164,612 B (never formed).
  * THE CARD LAW: /dataflow/ESTAT/{code}/latest?references=none answers one dataflow with its
    annotations (DOI, observation count, overall period span, update stamps, the ESMS metadata
    links), the names in en / fr / de and the descriptions — 4,551 B for demo_pjan; an unknown
    code answers 404 with a SOAP fault (ERR_NOT_FOUND_4 … is not available for dissemination).
  * THE DEAD-CATALOGUE LAW: /api/dissemination/catalogue/datasets answers 404 "Not Found" on
    every variant — it is not a door.
  * Search is LOCAL (no server-side filter on the catalogue route): --search substring-matches
    id + name case-insensitively over the fetched index; --limit / --offset slice locally.
TTL: dataflows 7 days (the index is near-static; families live for years), dataflow 12h (the
update stamps move daily).
License: Eurostat's own copyright notice — free re-use for non-commercial AND commercial
purposes provided the source is indicated as Eurostat and modifications are stated; listed
exceptions (third-party material, logos, and for COMMERCIAL re-use: data on countries outside
the EU / EFTA / acceding and candidate countries, plus named trade-data carve-outs) —
ec.europa.eu/eurostat/web/main/about/policies/copyright (verbatim 2026-12-14).
"""
import html
import re
import xml.etree.ElementTree as ET

from ..errors import SdkError

_SDMX_BASE = "https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1"
_SDMX_DATAFLOWS_URL = _SDMX_BASE + "/dataflow/ESTAT/all/latest?detail=allstubs"
_SDMX_ACCEPT = {"Accept": "application/vnd.sdmx.structure+xml; version=2.1"}

provider = {
    "id": "eurostat",
    "baseUrl": "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0",
    "rate": {"rps": 1, "burst": 2},
    "ops": {
        "table": {"path": "/data/{table}", "notFound": [404]},
        # 0.3.108 E42: the SDMX 2.1 structure lane (another base under the same host) -> absolute-
        # URL ops (extension 10); detail=allstubs is the stub catalogue, references=none keeps the
        # card to the one dataflow (the default pulls its concepts and codelists along). THE ACCEPT
        # LAW: both ops carry the SDMX-ML Accept — under the transport's default application/json
        # the lane switches to the JSON-stat formatter and answers 400 ERR_NO_LANGUAGE.
        "dataflows": {"path": _SDMX_DATAFLOWS_URL, "accept": "text", "timeout": 180.0,
                      "headers": _SDMX_ACCEPT},
        "dataflow": {"path": _SDMX_BASE + "/dataflow/ESTAT/{dataflow}/latest?references=none",
                     "accept": "text", "notFound": [404], "timeout": 60.0,
                     "headers": _SDMX_ACCEPT},
    },
    "ttl": {"table": 12 * 3600, "dataflows": 7 * 86400, "dataflow": 12 * 3600},
}

_CELL_CAP = 500_000        # a bare table (no filter) can be tens of millions of cells
_LABEL_CAP = 500          # per-dimension code->label map: skipped above this size


def _split_values(v):
    """A CLI value may be a list (repeated flags) or one string; Eurostat takes repeated params."""
    if v is None:
        return []
    if isinstance(v, (list, tuple)):
        items = [str(x).strip() for x in v]
    else:
        items = [x.strip() for x in str(v).split(",")]
    return [x for x in items if x]


def _ordered_codes(dim_payload):
    """category.index is code -> position; the position defines the order."""
    idx = (dim_payload.get("category") or {}).get("index") or {}
    if not idx:
        return []
    ordered = [None] * (max(int(p) for p in idx.values()) + 1)
    for code, pos in idx.items():
        ordered[int(pos)] = code
    return ordered


def _decode(payload):
    """JSON-stat 2.0 -> (rows, dimension summary). The flat index is row-major, last dim fastest."""
    dims = payload.get("id") or []
    sizes = [int(x) for x in (payload.get("size") or [])]
    dim_payloads = payload.get("dimension") or {}
    codes = [_ordered_codes(dim_payloads.get(d) or {}) for d in dims]
    values = payload.get("value") or {}
    statuses = payload.get("status") or {}
    rows = []
    for flat_s, val in sorted(values.items(), key=lambda kv: int(kv[0])):
        flat = int(flat_s)
        coords = []
        rem = flat
        for i in range(len(dims) - 1, -1, -1):
            sz = sizes[i] if i < len(sizes) else 1
            sz = sz or 1
            coords.insert(0, rem % sz)
            rem //= sz
        row = {}
        for i, d in enumerate(dims):
            pos = coords[i]
            row[d] = codes[i][pos] if pos < len(codes[i]) else None
        row["value"] = val
        st = statuses.get(flat_s)
        if st:
            row["status"] = st
        rows.append(row)
    summary = {}
    for i, d in enumerate(dims):
        dp = dim_payloads.get(d) or {}
        entry = {"label": dp.get("label"), "codes": codes[i]}
        labels = (dp.get("category") or {}).get("label") or {}
        if labels and len(labels) <= _LABEL_CAP:
            entry["labels"] = labels
        summary[d] = entry
    return rows, summary


def table_raw(table, *, geo=None, time=None, dims=None, since=None, until=None, lang="EN",
              cache=None, no_cache=False):
    """-> {total, count, rows, params, updated, label, dimensions, _meta}; /data/{table}.
    table = the Eurostat table code (e.g. tec00001, demo_pjan, nama_10_a64); geo / time /
    dims are the upstream dimension filters (several values = repeated parameters); dims is the
    generic carrier for the table-specific dimension ids (age, sex, unit, nace_r2 …) as
    k=v pairs; since / until bound the time axis (upstream sinceTimePeriod / untilTimePeriod);
    lang = the upstream language (EN default).
    Local wall: at least one filter (a bare table is a bulk download), and the cell count must
    stay under the local cap."""
    from ..transport import call_provider

    tbl = str(table or "").strip()
    if not tbl:
        raise SdkError("usage_error", provider="eurostat",
                       detail="eurostat_table requires --table (the Eurostat table code, e.g. tec00001)")
    params = {"format": "JSON", "lang": str(lang or "EN").strip() or "EN", "table": tbl}
    geo_v = _split_values(geo)
    time_v = _split_values(time)
    if geo_v:
        params["geo"] = geo_v
    if time_v:
        params["time"] = time_v
    if since:
        params["sinceTimePeriod"] = str(since).strip()
    if until:
        params["untilTimePeriod"] = str(until).strip()
    dim_items = []
    for raw in (dims or []):
        if isinstance(raw, dict):
            items = list(raw.items())
        else:
            items = [tuple(str(raw).split("=", 1))]
        for k, v in items:
            k = str(k).strip()
            if not k:
                continue
            dim_items.append((k, _split_values(v)))
    if not (geo_v or time_v or dim_items or since or until):
        raise SdkError("usage_error", provider="eurostat",
                       detail="eurostat_table requires at least one filter (--geo / --time / --dim / "
                              "--since / --until) — a bare table is a bulk download, not a query")
    for k, vals in dim_items:
        if len(vals) == 1:
            params[k] = vals[0]
        else:
            params[k] = vals
    r = call_provider(provider, "table", params, cache=cache, no_cache=no_cache)
    payload = r["data"]
    if not isinstance(payload, dict):
        raise SdkError("upstream_unavailable", provider="eurostat",
                       detail=f"Unexpected Eurostat payload shape: {str(payload)[:160]!r}")
    sizes = [int(x) for x in (payload.get("size") or [])]
    cells = 1
    for s in sizes:
        cells *= (s or 0)
    if cells > _CELL_CAP:
        raise SdkError("usage_error", provider="eurostat",
                       detail=f"The filtered table still holds {cells:,} cells (local cap "
                              f"{_CELL_CAP:,}) — narrow the filters (geo / time / dim)")
    rows, summary = _decode(payload)
    return {"total": cells, "count": len(rows), "rows": rows,
            "label": payload.get("label"), "updated": payload.get("updated"),
            "source": payload.get("source"), "dimensions": summary,
            "params": {k: v for k, v in params.items() if k != "table"},
            "_meta": r}


# ----------------------------------------------------------------------------------------------
# The two catalogue faces (0.3.108 E42): SDMX-ML 2.1, parsed by LOCAL element name — the
# prefix is arbitrary (Eurostat currently ships s: for structure and c: for common) and must
# never be part of the match.
# ----------------------------------------------------------------------------------------------
_LANG = "{http://www.w3.org/XML/1998/namespace}lang"
_TAG_RE = re.compile(r"<[^>]+>")
# an XML prefix is an NCName: letters, digits, '_', '-', '.'
_DOI_RE = re.compile(r"<(?:[\w.-]+:)?notation\b[^>]*>\s*([^<]+?)\s*</(?:[\w.-]+:)?notation>")
_CODE_RE = re.compile(r"[A-Za-z0-9_.\-]+")
# annotation type -> card field (the title carries the value; first occurrence wins)
_ANNOTATION_VALUES = (
    ("CREATED", "created"),
    ("DISSEMINATION_OBJECT_TYPE", "object_type"),
    ("OBS_COUNT", "obs_count"),
    ("OBS_PERIOD_OVERALL_LATEST", "period_latest"),
    ("OBS_PERIOD_OVERALL_OLDEST", "period_oldest"),
    ("UPDATE_DATA", "data_updated"),
    ("UPDATE_STRUCTURE", "structure_updated"),
    ("DISSEMINATION_TIMESTAMP_PLANNED", "dissemination_planned"),
)
# annotation type -> card field (the URL carries the value)
_ANNOTATION_URLS = (("ESMS_HTML", "esms_html"), ("ESMS_SDMX", "esms_sdmx"))


def _localname(tag):
    return tag.rsplit("}", 1)[-1]


def _squash(el):
    """The whole text of an element (nested children included) on one line."""
    return " ".join("".join(el.itertext()).split())


def _xml_root(text, what):
    try:
        # bytes in: a str carrying an XML declaration is refused by expat
        return ET.fromstring(text if isinstance(text, bytes) else text.encode("utf-8"))
    except (ET.ParseError, ValueError) as e:
        raise SdkError("upstream_unavailable", provider="eurostat",
                       detail=f"The Eurostat {what} answer is not parseable SDMX-ML: {e} "
                              f"(head {str(text)[:120]!r})")


def _plain(text):
    """The descriptions travel as escaped HTML fragments ('&lt;p>…&amp;#39;…&lt;/p>') — strip the
    tags and resolve the (doubly escaped) entities."""
    if not text:
        return None
    out = " ".join(html.unescape(_TAG_RE.sub(" ", text)).split())
    return out or None


def _parse_dataflows(text):
    """SDMX-ML 2.1 stub catalogue -> [{id, agency, version, name, is_final, url}] sorted by id.
    The row shape is the abs_sdmx one, so the two catalogue faces read alike. A stub without an
    English name falls back to its first name; one without any name keeps name null (its id
    still finds it through search)."""
    root = _xml_root(text, "dataflow catalogue")
    flows = []
    for el in root.iter():
        if _localname(el.tag) != "Dataflow":
            continue
        name = first = None
        for child in el:
            if _localname(child.tag) != "Name":
                continue
            t = _squash(child)
            if first is None:
                first = t
            if child.get(_LANG) == "en":
                name = t
                break
        fid, agency, version = el.get("id"), el.get("agencyID"), el.get("version")
        flows.append({"id": fid, "agency": agency, "version": version,
                      "name": name if name is not None else first,
                      "is_final": el.get("isFinal"),
                      "url": el.get("structureURL")
                      or f"{_SDMX_BASE}/dataflow/{agency}/{fid}/{version}"})
    if not flows:
        raise SdkError("upstream_unavailable", provider="eurostat",
                       detail="The Eurostat dataflow catalogue parsed to zero rows "
                              "(not the SDMX-ML stub answer?)")
    flows.sort(key=lambda x: x["id"] or "")
    return flows


def dataflows_raw(search=None, *, limit=50, offset=0, cache=None, no_cache=False):
    """-> {total, count, catalogue_count, rows, params, _meta}; the ESTAT stub catalogue
    (/dataflow/ESTAT/all/latest?detail=allstubs, one payload). search = a LOCAL
    case-insensitive substring over id + name (the upstream has no server-side filter on
    this route); limit/offset slice the fetched index locally. total counts the rows that
    pass the search, catalogue_count the whole index."""
    from ..transport import call_provider

    tp = int(limit)
    sk = int(offset)
    if tp < 1:
        raise SdkError("usage_error", provider="eurostat", detail="--limit must be >= 1")
    if sk < 0:
        raise SdkError("usage_error", provider="eurostat", detail="--offset must be >= 0")
    q = str(search or "").strip()
    r = call_provider(provider, "dataflows", {}, cache=cache, no_cache=no_cache)
    flows = _parse_dataflows(r["data"])
    catalogue_count = len(flows)
    if q:
        needle = q.lower()
        flows = [x for x in flows
                 if needle in (x["id"] or "").lower() or needle in (x["name"] or "").lower()]
    rows = flows[sk:sk + tp]
    return {"total": len(flows), "count": len(rows), "catalogue_count": catalogue_count,
            "rows": rows, "params": {"search": q or None, "limit": tp, "offset": sk},
            "_meta": r}


def _annotations(el):
    """-> [(type, title, url, {lang: text})] in upstream order."""
    out = []
    for holder in el:
        if _localname(holder.tag) != "Annotations":
            continue
        for ann in holder:
            if _localname(ann.tag) != "Annotation":
                continue
            texts = {}
            kind = title = url = None
            for c in ann:
                ln = _localname(c.tag)
                if ln == "AnnotationType" and kind is None:
                    kind = _squash(c)
                elif ln == "AnnotationTitle" and title is None:
                    title = _squash(c)
                elif ln == "AnnotationURL" and url is None:
                    url = _squash(c)
                elif ln == "AnnotationText":
                    texts[c.get(_LANG) or ""] = _squash(c)
            out.append((kind, title, url, texts))
    return out


def _parse_dataflow(text):
    """SDMX-ML 2.1 one-dataflow answer -> the metadata card."""
    root = _xml_root(text, "dataflow card")
    el = next((x for x in root.iter() if _localname(x.tag) == "Dataflow"), None)
    if el is None:
        raise SdkError("upstream_unavailable", provider="eurostat",
                       detail="The Eurostat dataflow answer carries no Dataflow element "
                              f"(head {str(text)[:120]!r})")
    names, descriptions = {}, {}
    for child in el:
        ln = _localname(child.tag)
        if ln in ("Name", "Description"):
            t = _squash(child)
            if t:
                (names if ln == "Name" else descriptions).setdefault(child.get(_LANG) or "", t)
    descs = {lang: _plain(t) for lang, t in descriptions.items()}
    card = {"id": el.get("id"), "agency": el.get("agencyID"), "version": el.get("version"),
            "is_final": el.get("isFinal"),
            "name": names.get("en") or next(iter(names.values()), None),
            "names": names,
            "description": descs.get("en") or next(iter(descs.values()), None),
            "descriptions": {k: v for k, v in descs.items() if v}}
    dsd = {}
    for x in el.iter():
        if _localname(x.tag) == "Ref" and x.get("class") == "DataStructure":
            dsd = {"id": x.get("id"), "version": x.get("version"), "agency": x.get("agencyID")}
            break
    card["dsd"] = dsd
    # the annotation-derived fields are always present (null when the annotation is absent), so
    # the card's key set does not move from flow to flow
    for _, field in _ANNOTATION_VALUES:
        card[field] = None
    for _, field in _ANNOTATION_URLS:
        card[field] = None
    card["source_institutions"] = None
    by_type = dict(_ANNOTATION_VALUES)
    url_by_type = dict(_ANNOTATION_URLS)
    types = []
    for kind, title, url, texts in _annotations(el):
        if kind:
            types.append(kind)
        field = by_type.get(kind)
        if field and title and card.get(field) is None:
            if field == "obs_count":
                card[field] = int(title) if title.isdigit() else None
            else:
                card[field] = title
        field = url_by_type.get(kind)
        if field and url and card.get(field) is None:
            card[field] = url
        if kind == "SOURCE_INSTITUTIONS" and card["source_institutions"] is None and texts:
            picked = [v for lang, v in texts.items() if lang == "en"] or list(texts.values())
            card["source_institutions"] = picked
        if kind == "DISSEMINATION_DOI_XML" and title and "doi" not in card:
            m = _DOI_RE.search(html.unescape(title))
            card["doi"] = m.group(1) if m else None
    card.setdefault("doi", None)
    card["doi_url"] = f"https://doi.org/{card['doi']}" if card.get("doi") else None
    card["annotation_types"] = types
    return card


def dataflow_raw(dataflow, *, cache=None, no_cache=False):
    """-> {dataflow: {…card…}, params, _meta}; /dataflow/ESTAT/{dataflow}/latest?references=none.
    dataflow = the Eurostat dataflow code (the table code of the table face, e.g. demo_pjan,
    tec00001, nama_10_a64 — upstream matches it case-insensitively). The card carries the names
    (en / fr / de), the descriptions, the data structure reference, the DOI, the observation
    count, the overall period span, the update stamps and the ESMS metadata links."""
    from ..transport import call_provider

    code = str(dataflow or "").strip()
    if not code:
        raise SdkError("usage_error", provider="eurostat",
                       detail="eurostat_dataflow requires --dataflow (the Eurostat dataflow code, "
                              "e.g. demo_pjan)")
    if not _CODE_RE.fullmatch(code):
        raise SdkError("usage_error", provider="eurostat",
                       detail=f"--dataflow takes letters, digits, '_', '-' and '.' only, got {dataflow!r}")
    r = call_provider(provider, "dataflow", {"dataflow": code}, cache=cache, no_cache=no_cache)
    return {"dataflow": _parse_dataflow(r["data"]), "params": {"dataflow": code}, "_meta": r}

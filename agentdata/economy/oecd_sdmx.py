"""oecd_sdmx — OECD SDMX 3.0-style REST data service (sdmx.oecd.org/public/rest; keyless).

Two faces: sdmx_series — one dataflow × one dot-separated key over an optional period
window — and dataflows, the dataflow catalogue (0.3.108 E42; see the bottom of this
docstring).

The series face. The 2026-11-02 ruling "OECD needs a key" was a misdiagnosis and is
overturned by first-hand probing (2026-11-03, tmp/probe-economy-0326/): the whole service is
keyless, the wall was the request FORM —

  * the dataflow reference must use the DSD@DF spelling the catalog itself carries:
    OECD.ECO.MAD,DSD_EO@DF_EO,1.5 (the bare DF_EO spelling answers
    404 "Could not find Dataflow and/or DSD related with this data request");
  * the KEY must carry EXACTLY as many dot-separated segments as the DSD has dimensions
    (DSD_EO: REF_AREA.MEASURE.FREQ = 3; a short key is a 403 "Not enough key values in
    query, expecting 12 got 6" on the bigger DSDs) — an EMPTY segment is the wildcard.

So the face always walks the structure first (/datastructure/{agency}/{DSD}/{version}?
references=none, SDMX-JSON) to read the dimension order, validates the key segment count
locally with the dimension list in the error message, then pulls the data through the SDMX
generic-CSV channel (Accept: application/vnd.sdmx.data+csv;version=1.0.0 — the same channel
as imf_sdmx / bis; the columns between DATAFLOW and TIME_PERIOD are the key dimensions,
attributes ride along as extra columns).

Verified anchors (2026-11-03): DSD_EO@DF_EO 1.5 DEU.. 2024-2027 -> 238,358 B CSV (EO 119,
quarterly projections, MEASURE FBGSQ in PT_B1GQ); DSD_NAAG@DF_NAAG_I 1.0 A.DEU... 2023+ ->
28 rows (GDP chapter, MEASURE B1GQ_R_POP in USD_PPP_PS, DEU 2025 = 61,900.5).

Rate: no published limit -> polite 0.5 rps / burst 2. TTL: structure 7 days (DSDs are
near-static), data 24h (the EO family moves quarterly, NAAG annually).

The catalogue face (0.3.108 E42) — verified first-hand 2026-12-11/14
(tmp/probe-economy-03108/):
  * THE JSON-CATALOGUE LAW: /dataflow/all/all/latest?detail=allstubs with
    Accept: application/vnd.sdmx.structure+json;version=1.0 answers every dataflow as a JSON
    stub (id / agencyID / version / name / names / links [+ isFinal or annotations]) — 1,557
    dataflows on probe day over 52 agencies, spread across the OECD directorates
    (OECD.CTP.TPS 213, OECD.SDD.NAD 187, OECD.CFE.EDS 130, OECD.EDU.IMEP 127,
    OECD.SDD.TPS 117 …) plus references to Eurostat (ESTAT) and IAEG-SDGs flows. The payload
    was 575,911 B on 2026-12-11 and 1,738,434 B on 2026-12-14 — the upstream is mid-migration
    (next law).
  * THE TWO-BACKEND LAW (measured 2026-12-14): the same route answers from two generators.
    An agency-scoped request (/dataflow/OECD.SDD.TPS/all/latest) returns SDMX-JSON structure
    schema 1.0.0 with isFinal on every stub and links[0].rel = external; the all request
    returns schema 2.0.0 without isFinal, finality marked as a NonFinalArtefact annotation
    (text "false" = final) and links[0].rel = self. The parser reads both.
  * THE ACCEPT LAW: under the transport's default application/json this host answers
    SDMX-XML (741,978 B on 2026-12-14), so the SDMX-JSON structure Accept is declared on
    the op itself.
  * THE FIXED-WINDOW LAW: the face always pulls that one fixed URL (one cache entry, no query
    parameter to get wrong) and --agency / --search / --limit / --offset are ALL local.
  * THE COMPOUND-ID LAW: every OECD agency id is the DSD@DF spelling (DSD_ALFS@DF_ALFS_EMP) —
    the form the data endpoint resolves — and each row's flow_ref is that id with its agency and
    version in the catalog form agency,DSD@DF,version that oecd_sdmx_series --flow takes. The
    exceptions are the external references the catalogue lists beside them (ESTAT and
    IAEG-SDGs — 3 of the 1,557 rows on probe day): they carry plain ids, which the series face
    refuses locally (its --flow wall asks for the DSD@DF spelling) — catalogue entries, not
    series doors.
  * THE STUB-MARKER NOTE: every stub carries isExternalReference=true on both generators, so
    it is the stub marker here and not a foreign-agency flag (it is not surfaced).
  * robots: sdmx.oecd.org answers 404 for robots.txt (no rules); www.oecd.org, where the
    terms live, answers a Cloudflare challenge to this egress — no licence statement is
    readable, so the face carries no licence key.
"""
import csv
import io
import json

from ..errors import SdkError

_STRUCT_ACCEPT = {"Accept": "application/vnd.sdmx.structure+json;version=1.0"}
_CSV_ACCEPT = {"Accept": "application/vnd.sdmx.data+csv;version=1.0.0"}
_BASE = "https://sdmx.oecd.org/public/rest"

provider = {
    "id": "oecd_sdmx",
    "baseUrl": "https://sdmx.oecd.org/public/rest",
    "rate": {"rps": 0.5, "burst": 2},
    "ops": {
        # path_safe: the structure ref carries slashes (agency/DSD/version); the flow ref
        # carries commas and the @ of the DSD@DF spelling — both must stay literal in the path
        "structure": {"path": "/datastructure/{structure}", "accept": "text", "path_safe": "/"},
        "sdmx_series": {"path": "/data/{flow}/{key}/all", "accept": "text", "notFound": [404],
                        "path_safe": ",@"},
        # 0.3.108 E42: the whole dataflow catalogue as JSON stubs (one fixed URL). THE ACCEPT LAW:
        # under the transport's default application/json this host answers SDMX-XML, so the
        # SDMX-JSON structure Accept is declared on the op itself (not left to the caller)
        "dataflows": {"path": "/dataflow/all/all/latest?detail=allstubs", "accept": "text",
                      "timeout": 60.0, "headers": _STRUCT_ACCEPT},
    },
    "ttl": {"structure": 7 * 24 * 3600, "sdmx_series": 24 * 3600, "dataflows": 7 * 24 * 3600},
}


def _parse_flow(flow):
    """'OECD.ECO.MAD,DSD_EO@DF_EO,1.5' -> (agency, dsd, df, version|None); the DSD@DF spelling
    is REQUIRED — it is the form the catalog carries and the only one the data endpoint
    resolves for agency-prefixed flows."""
    t = str(flow or "").strip()
    parts = [p.strip() for p in t.split(",")]
    if len(parts) not in (2, 3) or not all(parts):
        raise SdkError("usage_error", provider="oecd_sdmx",
                       detail=f"--flow must be the catalog form \"agency,DSD@DF[,version]\" "
                              f"(e.g. OECD.ECO.MAD,DSD_EO@DF_EO,1.5), got {flow!r}")
    agency, dsd_df = parts[0], parts[1]
    if "@" not in dsd_df:
        raise SdkError("usage_error", provider="oecd_sdmx",
                       detail=f"--flow must carry the DSD@DF spelling (e.g. OECD.SDD.NAD,"
                              f"DSD_NAAG@DF_NAAG_I,1.0), got {flow!r} — the bare DF id answers "
                              f"404 \"Could not find Dataflow and/or DSD\" upstream")
    dsd, df = dsd_df.split("@", 1)
    if not dsd or not df:
        raise SdkError("usage_error", provider="oecd_sdmx",
                       detail=f"--flow malformed: {flow!r} (expected agency,DSD@DF[,version]; "
                              f"the agency may carry dots — OECD.ECO.MAD is the normal form)")
    version = parts[2] if len(parts) == 3 else None
    return agency, dsd, df, version


def _dim_names(head):
    """The key-dimension columns of the SDMX generic CSV: between DATAFLOW and TIME_PERIOD
    (the boundary rule, not a fixed list — the DSDs vary from 3 to 12 dimensions)."""
    names = []
    for col in head:
        if col == "DATAFLOW":
            continue
        if col == "TIME_PERIOD":
            break
        names.append(col)
    return names


def _structure_dims(text, flow):
    """SDMX-JSON structure answer -> the ordered dimension ids."""
    try:
        payload = json.loads(text)
        dsd = payload["data"]["dataStructures"][0]
        dims = dsd["dataStructureComponents"]["dimensionList"]["dimensions"]
        return [d["id"] for d in sorted(dims, key=lambda x: int(x.get("position", 0)))]
    except (ValueError, KeyError, IndexError, TypeError):
        raise SdkError("upstream_unavailable", provider="oecd_sdmx",
                       detail=f"The OECD structure answer for {flow} is not the SDMX-JSON "
                              f"dimension list: {str(text)[:120]!r}")


def _parse_rows(text):
    """SDMX generic CSV -> rows ({flow, dims, period, value, attributes})."""
    lines = [ln for ln in (text or "").splitlines() if ln.strip()]
    if not lines:
        raise SdkError("upstream_unavailable", provider="oecd_sdmx",
                       detail="The OECD SDMX CSV answer was empty")
    head = lines[0].split(",")
    if "TIME_PERIOD" not in head or "OBS_VALUE" not in head:
        raise SdkError("upstream_unavailable", provider="oecd_sdmx",
                       detail=f"The OECD SDMX answer is not the generic CSV table "
                              f"(head {lines[0][:120]!r})")
    dims = _dim_names(head)
    rows = []
    for rec in csv.DictReader(io.StringIO("\n".join(lines))):
        try:
            value = float(rec.get("OBS_VALUE"))
        except (TypeError, ValueError):
            value = None
        out = {"flow": (rec.get("DATAFLOW") or "").split(":")[-1].split("(")[0] or None,
               "dims": {d: rec.get(d) for d in dims if rec.get(d) not in (None, "")},
               "period": rec.get("TIME_PERIOD"),
               "value": value,
               "unit_measure": rec.get("UNIT_MEASURE") or None,
               "obs_status": rec.get("OBS_STATUS") or None,
               "unit_mult": rec.get("UNIT_MULT") or None,
               "currency": rec.get("CURRENCY") or None,
               "price_base": rec.get("PRICE_BASE") or None,
               "adjustment": rec.get("ADJUSTMENT") or None}
        rows.append(out)
    return rows


def sdmx_series_raw(flow, key, *, start=None, end=None, cache=None, no_cache=False):
    """-> {total, count, rows, dimensions, params, _meta}; /data/{flow}/{key}/all.
    flow = the catalog form agency,DSD@DF[,version]; key = dot-separated with EXACTLY one
    segment per DSD dimension, an empty segment = wildcard (DSD_EO: DEU.. = Germany, all
    measures, all frequencies); start / end = the upstream startPeriod / endPeriod bounds.
    The structure is walked first to validate the segment count (the short-key 403 wall)."""
    from ..transport import call_provider

    agency, dsd, df, version = _parse_flow(flow)
    segs = [s.strip().upper() for s in str(key or "").split(".")]
    structure_ref = f"{agency}/{dsd}" + (f"/{version}" if version else "")
    rs = call_provider(provider, "structure", {"structure": structure_ref},
                       cache=cache, no_cache=no_cache, extra_headers=_STRUCT_ACCEPT)
    dims = _structure_dims(rs["data"], flow)
    if len(segs) != len(dims):
        raise SdkError("usage_error", provider="oecd_sdmx",
                       detail=f"the key needs EXACTLY {len(dims)} dot-separated segments for "
                              f"{dsd}@{df} ({'.'.join(dims)}), got {len(segs)} "
                              f"({key!r}) — an empty segment is the wildcard")
    flow_ref = f"{agency},{dsd}@{df}" + (f",{version}" if version else "")
    s = str(start).strip() if start else None
    e = str(end).strip() if end else None
    params = {"flow": flow_ref, "key": ".".join(segs)}
    if s:
        params["startPeriod"] = s
    if e:
        params["endPeriod"] = e
    r = call_provider(provider, "sdmx_series", params, cache=cache, no_cache=no_cache,
                      extra_headers=_CSV_ACCEPT)
    rows = _parse_rows(r["data"])
    rows.sort(key=lambda x: (x.get("period") or ""))
    return {"total": len(rows), "count": len(rows), "rows": rows, "dimensions": dims,
            "params": {"flow": flow_ref, "key": ".".join(segs), "start": s, "end": e},
            "_meta": r}


def _is_final(f):
    """Finality rides in one of two places (THE TWO-BACKEND LAW): the schema-1.0.0 answers carry
    isFinal; the schema-2.0.0 answers drop it and mark the stub with a NonFinalArtefact
    annotation whose text is 'false' for a final artefact. None when neither is present."""
    if "isFinal" in f:
        return f.get("isFinal")
    for ann in f.get("annotations") or []:
        if isinstance(ann, dict) and ann.get("type") == "NonFinalArtefact":
            t = str(ann.get("text") or "").strip().lower()
            if t in ("true", "false"):
                return t != "true"
    return None


def _parse_dataflows(text):
    """SDMX-JSON stub catalogue -> [{id, agency, version, name, is_final, flow_ref, url}] sorted
    by id. flow_ref is the catalog form oecd_sdmx_series --flow takes (agency,DSD@DF,version) —
    the join key between the two faces."""
    try:
        payload = json.loads(text)
        flows = payload["data"]["dataflows"]
        if not isinstance(flows, list):
            raise TypeError("dataflows is not a list")
    except (ValueError, KeyError, TypeError) as e:
        raise SdkError("upstream_unavailable", provider="oecd_sdmx",
                       detail=f"The OECD dataflow answer is not the SDMX-JSON dataflow list: {e} "
                              f"(head {str(text)[:120]!r})")
    rows = []
    for f in flows:
        if not isinstance(f, dict):
            continue
        fid, agency, version = f.get("id"), f.get("agencyID"), f.get("version")
        names = f.get("names") if isinstance(f.get("names"), dict) else {}
        href = None
        for link in f.get("links") or []:
            if isinstance(link, dict) and link.get("href"):
                href = link["href"]
                break
        rows.append({"id": fid, "agency": agency, "version": version,
                     "name": f.get("name") or names.get("en") or next(iter(names.values()), None),
                     "is_final": _is_final(f),
                     "flow_ref": f"{agency},{fid},{version}",
                     "url": href or f"{_BASE}/dataflow/{agency}/{fid}/{version}"})
    if not rows:
        raise SdkError("upstream_unavailable", provider="oecd_sdmx",
                       detail="The OECD dataflow catalogue parsed to zero rows "
                              "(not the SDMX-JSON stub answer?)")
    rows.sort(key=lambda x: x["id"] or "")
    return rows


def dataflows_raw(agency=None, search=None, *, limit=50, offset=0, cache=None, no_cache=False):
    """-> {total, count, catalogue_count, agencies, rows, params, _meta}; the OECD dataflow
    catalogue (/dataflow/all/all/latest?detail=allstubs, one fixed payload). agency = a LOCAL
    exact filter on the issuing agency id (e.g. OECD.SDD.NAD — the `agencies` map of the answer
    lists them with their counts); search = a LOCAL case-insensitive substring over id + name;
    limit/offset slice locally. total counts the rows that pass both filters, catalogue_count
    the whole index."""
    from ..transport import call_provider

    tp = int(limit)
    sk = int(offset)
    if tp < 1:
        raise SdkError("usage_error", provider="oecd_sdmx", detail="--limit must be >= 1")
    if sk < 0:
        raise SdkError("usage_error", provider="oecd_sdmx", detail="--offset must be >= 0")
    q = str(search or "").strip()
    ag = str(agency or "").strip()
    r = call_provider(provider, "dataflows", {}, cache=cache, no_cache=no_cache)
    flows = _parse_dataflows(r["data"])
    catalogue_count = len(flows)
    agencies = {}
    for x in flows:
        agencies[x["agency"]] = agencies.get(x["agency"], 0) + 1
    if ag:
        flows = [x for x in flows if (x["agency"] or "").lower() == ag.lower()]
    if q:
        needle = q.lower()
        flows = [x for x in flows
                 if needle in (x["id"] or "").lower() or needle in (x["name"] or "").lower()]
    rows = flows[sk:sk + tp]
    return {"total": len(flows), "count": len(rows), "catalogue_count": catalogue_count,
            "agencies": dict(sorted(agencies.items())), "rows": rows,
            "params": {"agency": ag or None, "search": q or None, "limit": tp, "offset": sk},
            "_meta": r}

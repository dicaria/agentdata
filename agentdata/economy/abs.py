"""abs — Australian Bureau of Statistics Data API (data.api.abs.gov.au; SDMX 2.1; keyless).

One face: sdmx_dataflows — the ABS dataflow catalogue (/rest/dataflow/ABS/all/latest?detail=allstubs),
the index that names every series family the ABS publishes (1,229 dataflows on probe day;
the count drifts and rides the answer). The data itself (/rest/data/{flow}/...) stays on the
harvest line — a series pull is bulk-shaped, this face is the catalogue.

Channel decisions (verified first-hand 2026-12-08, tmp/probe-economy-0398/):
  * THE HOST LAW: the API answers at data.api.abs.gov.au — api.data.abs.gov.au (the form
    still indexed in older ABS pages) is a dead vhost (TCP RST / WinError 10054). The
    catalogue call is /rest/dataflow/ABS/all/latest with detail=allstubs (449,740 B
    SDMX-ML 2.1; the answer names NSI Web Service v10.11.8.0 in a comment).
  * THE ROBOTS-4XX LAW: https://data.api.abs.gov.au/robots.txt answers 403 — RFC 9309
    treats an unreachable robots (4xx) as NO restrictions, so the host is in the
    compliance band clean (the sdmx.oecd.org and api.beta.ons.gov.uk doors ride the same
    rule). No path-level disallow ever formed.
  * THE STUB LAW: detail=allstubs means each Dataflow element carries id/agencyID/version/
    isFinal/structureURL + the common:Name — the full dimension list would need
    datastructure walks per flow (never formed here; the face is the index).
  * Search is LOCAL: the upstream catalog answers are either the whole index or one
    referenced flow — there is no server-side filter on /dataflow/ABS/all. --search
    substring-matches id + name case-insensitively over the fetched index; --limit /
    --offset slice locally (the whole index rides one payload, 1229 rows on probe day).
Rate: no published per-second limit -> polite tier 0.5 rps / burst 2.
TTL: 7 days (the dataflow index is near-static; families live for years, versions step rarely).
License: ABS content is Creative Commons Attribution 4.0 International per
abs.gov.au/website-privacy-copyright-and-disclaimer (verbatim fetched 2026-12-08).
"""
import re
import xml.etree.ElementTree as ET

from ..errors import SdkError

provider = {
    "id": "abs",
    "baseUrl": "https://data.api.abs.gov.au",
    "rate": {"rps": 0.5, "burst": 2},
    "ops": {
        "dataflow": {"path": "/rest/dataflow/ABS/all/latest", "accept": "text",
                     "headers": {"Accept": "application/vnd.sdmx.structure+xml; version=2.1"},
                     "timeout": 60.0, "notFound": [404]},
    },
    "ttl": {"dataflow": 7 * 86400},
}

# detail=allstubs is the query that answers the stub catalogue (the bare call is the same set at full detail)
_QUERY = {"detail": "allstubs"}


def _call(op, params=None, cache=None, no_cache=False):
    from ..transport import call_provider
    return call_provider(provider, op, {**_QUERY, **(params or {})}, cache=cache,
                         no_cache=no_cache)


def _localname(tag):
    return tag.rsplit("}", 1)[-1]


def _parse_dataflows(text):
    """SDMX-ML 2.1 stub catalogue -> [{id, agency, version, name, is_final, url}]."""
    try:
        root = ET.fromstring(text)
    except ET.ParseError as e:
        raise SdkError("upstream_unavailable", provider="abs",
                       detail=f"The ABS dataflow answer is not parseable SDMX-ML: {e} "
                              f"(head {str(text)[:120]!r})")
    flows = []
    for el in root.iter():
        if _localname(el.tag) != "Dataflow":
            continue
        names = []
        for child in el:
            if _localname(child.tag) == "Name":
                names.append((child.get("{http://www.w3.org/XML/1998/namespace}lang") or "",
                              (child.text or "").strip()))
        en = [t for lang, t in names if lang == "en"]
        name = en[0] if en else (names[0][1] if names else None)
        if not name:
            continue  # a stub without any Name is unfindable by search — skip (never fabricated)
        flows.append({"id": el.get("id"),
                      "agency": el.get("agencyID"),
                      "version": el.get("version"),
                      "name": name,
                      "is_final": el.get("isFinal"),
                      "url": el.get("structureURL")
                      or f"https://data.api.abs.gov.au/rest/dataflow/{el.get('agencyID')}/"
                         f"{el.get('id')}/{el.get('version')}"})
    if not flows:
        raise SdkError("upstream_unavailable", provider="abs",
                       detail="The ABS dataflow catalogue parsed to zero rows "
                              "(not the SDMX-ML stub answer?)")
    flows.sort(key=lambda x: x["id"] or "")
    return flows


def sdmx_dataflows_raw(search=None, *, limit=50, offset=0, cache=None, no_cache=False):
    """-> {total, count, rows, params, _meta}; the /dataflow/ABS/all/latest stub catalogue.
    search = a LOCAL case-insensitive substring over id + name (the upstream has no
    server-side filter on this route); limit/offset slice the fetched index locally."""
    from ..transport import call_provider  # noqa: F401  (import parity with siblings)

    tp = int(limit)
    sk = int(offset)
    if tp < 1:
        raise SdkError("usage_error", provider="abs", detail="--limit must be >= 1")
    if sk < 0:
        raise SdkError("usage_error", provider="abs", detail="--offset must be >= 0")
    q = str(search or "").strip()
    r = _call("dataflow", cache=cache, no_cache=no_cache)
    flows = _parse_dataflows(r["data"])
    if q:
        needle = q.lower()
        flows = [x for x in flows
                 if needle in (x["id"] or "").lower() or needle in (x["name"] or "").lower()]
    rows = flows[sk:sk + tp]
    return {"total": len(flows), "count": len(rows), "rows": rows,
            "params": {"search": q or None, "limit": tp, "offset": sk}, "_meta": r}

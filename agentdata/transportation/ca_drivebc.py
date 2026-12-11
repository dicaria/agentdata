"""ca_drivebc — DriveBC road-events API (api.open511.gov.bc.ca; keyless, Open511 v1).

transportation face (0.3.103 = batch E37; admitted from research booklet 782, re-probed
live 2026-12-09, tmp/probe-transport-03101/ probe2/probe3/probe4). Two faces: the road-event
stream (/events — headline/event_type/event_subtypes/severity/status/description/roads/
areas/geography/schedule/jurisdiction_url/created/updated) and the event-area reference
list (/areas — 11 areas live 2026-12-09: id/name/url).

THE UPSTREAM-PAGING LAW (probe4): limit/offset are UPSTREAM params here (the opposite of
the digitraffic local-slice faces) — the /help document states verbatim "This API has a
maximum request limit of 500"; paging proven live (offset=50&limit=50 -> 50 events +
pagination.previous_url). The no-.json-suffix law: /events.json -> 404; bare /events is
the contract. Events carry +linear_reference_km / +ivr_message keys verbatim (+-prefixed
upstream extension fields, kept as-is).

Licence: OGL-BC — the API's own /help document states verbatim "Open Government Licence –
British Columbia ("OGL-BC")" and carries licence_url
http://www.data.gov.bc.ca/local/dbc/docs/license/OGL-vbc2.0.pdf (the strongest license-
evidence class: the service declares it in its help document). Politeness 1 rps.
"""
from ..errors import SdkError

provider = {
    "id": "ca_drivebc",
    "baseUrl": "https://api.open511.gov.bc.ca",
    "rate": {"rps": 1, "burst": 2},
    "ops": {
        "events": {"path": "/events", "ttl": 1800},
        "areas": {"path": "/areas", "ttl": 7 * 86400},
    },
    "ttl": {},
}


def events_raw(area=None, status=None, *, limit=50, offset=0, cache=None, no_cache=False):
    """→ {total, count, limit_applied, offset, licence, rows[], params, pagination, _meta}.
    Road-event stream (Open511 v1) — rows are the events verbatim. area filters by the
    /areas id (upstream param area), status by the Open511 lifecycle (upstream param status,
    e.g. ACTIVE/ARCHIVED — upstream vocabulary). limit/offset are UPSTREAM paging params
    (1-500; the /help-documented maximum) — pagination (previous_url/offset...) rides in
    the envelope verbatim."""
    from ..transport import call_provider

    try:
        lim, off = int(limit), int(offset)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="ca_drivebc",
                       detail=f"limit must be an integer 1-500 and offset an integer >= 0, "
                              f"got limit={limit!r} offset={offset!r}")
    if not 1 <= lim <= 500:
        raise SdkError("usage_error", provider="ca_drivebc",
                       detail=f"limit must be 1-500 (the /help-documented upstream maximum), got {limit!r}")
    if off < 0:
        raise SdkError("usage_error", provider="ca_drivebc",
                       detail=f"offset must be >= 0 (upstream paging offset), got {offset!r}")
    params = {"limit": lim, "offset": off}
    for key, val in (("area", area), ("status", status)):
        v = str(val or "").strip()
        if v:
            params[key] = v
    r = call_provider(provider, "events", params, cache=cache, no_cache=no_cache)
    doc = r["data"] or {}
    rows = doc.get("events") or []
    return {"total": len(rows), "count": len(rows), "limit_applied": lim, "offset": off,
            "licence": "OGL-BC (v2.0)",
            "rows": rows, "params": params, "pagination": doc.get("pagination"), "_meta": r}


def areas_raw(*, cache=None, no_cache=False):
    """→ {total, count, rows[], params, _meta}. The event-area reference list (11 areas:
    id/name/url) — the filter vocabulary for events_raw's area param; zero upstream params."""
    from ..transport import call_provider

    r = call_provider(provider, "areas", {}, cache=cache, no_cache=no_cache)
    doc = r["data"] or {}
    rows = doc.get("areas") or []
    return {"total": len(rows), "count": len(rows), "rows": rows,
            "licence": "OGL-BC (v2.0)", "params": {}, "_meta": r}

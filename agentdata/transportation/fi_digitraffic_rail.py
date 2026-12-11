"""fi_digitraffic_rail — Fintraffic Digitraffic rail track (rata.digitraffic.fi; keyless).

transportation face (0.3.103 = batch E37; admitted from research booklet 782, re-probed
live 2026-12-09, tmp/probe-transport-03101/ probe2/probe3). One face: the live train
location snapshot (/api/v1/train-locations/latest — 153 trains live 2026-12-09: trainNumber
key + departureDate (the rata day-key; a train number repeats across days), location
[lon, lat], speed, accuracy, isGpsLocation, timestamp).

THE DATE-PATH LAW (probe3): the rata vhost dates live in the PATH, not the query —
/api/v1/trains/{departure_date} carried 1,781 trains / 17.7 MB (2026-12-09); `?format=json`
on a rata door answers 400 UNKNOWN_PARAMETER (the upstream self-describes; bare calls are
the contract). This face rides /train-locations/latest — the always-current snapshot, no
date path; the per-date train-composition dump (trains/{date}) stays out (17.7 MB per day,
batch-pipeline territory).

THE GZIP-MANDATORY LAW and THE SELF-IDENTIFICATION QUOTA LAW apply verbatim from the road
track (see fi_digitraffic_road) — same platform contract on the rata vhost.
Licence: CC BY 4.0 (same digitraffic.fi terms verbatim). Politeness 1 rps.
"""
from ..errors import SdkError

_DIGI_HEADERS = {"Accept-Encoding": "gzip", "Digitraffic-User": "agentdata"}
_LIMIT_CAP = 500  # a local slice cap (envelope size, not upstream politeness)

provider = {
    "id": "fi_digitraffic_rail",
    "baseUrl": "https://rata.digitraffic.fi",
    "rate": {"rps": 1, "burst": 2},
    "ops": {
        "train_locations": {"path": "/api/v1/train-locations/latest", "headers": _DIGI_HEADERS,
                            "ttl": 300},
    },
    "ttl": {},
}


def train_locations_raw(*, limit=50, offset=0, cache=None, no_cache=False):
    """→ {total, count, offset, limit_applied, licence, rows[], params, _meta}. Live train
    location snapshot — rows verbatim (trainNumber + departureDate composite key, location
    [lon, lat], speed, accuracy, isGpsLocation, timestamp). A live state rolling continuously
    (TTL 300 s); limit/offset are LOCAL slices over the one cached fetch."""
    from ..transport import call_provider

    try:
        lim, off = int(limit), int(offset)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="fi_digitraffic_rail",
                       detail=f"limit must be an integer 1-{_LIMIT_CAP} and offset an integer >= 0, "
                              f"got limit={limit!r} offset={offset!r}")
    if not 1 <= lim <= _LIMIT_CAP:
        raise SdkError("usage_error", provider="fi_digitraffic_rail",
                       detail=f"limit must be 1-{_LIMIT_CAP} (a local slice — limit/offset never ride "
                              f"the wire, one cached fetch serves every slice), got {limit!r}")
    if off < 0:
        raise SdkError("usage_error", provider="fi_digitraffic_rail",
                       detail=f"offset must be >= 0 (a local slice offset), got {offset!r}")
    r = call_provider(provider, "train_locations", {}, cache=cache, no_cache=no_cache)
    rows = r["data"] or []
    return {"total": len(rows), "count": len(rows[off:off + lim]), "offset": off,
            "limit_applied": lim, "licence": "CC BY 4.0",
            "rows": rows[off:off + lim], "params": {}, "_meta": r}

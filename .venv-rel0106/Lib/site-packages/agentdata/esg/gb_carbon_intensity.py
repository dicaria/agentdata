"""gb_carbon_intensity — National Energy System Operator (NESO) Carbon Intensity API
(api.carbonintensity.org.uk; keyless).

esg environmental-monitoring face (0.3.104 = batch E38; admitted from research booklet 769
energy-de-sweep, re-probed live 2026-12-09/10, tmp/probe-energy-03104/ probe1-2). Three faces
ride the API: the national half-hourly carbon intensity (current half-hour, or a from/to
window), the national generation mix by half-hour (current or window), and the regional
half-hourly intensity (18 regions: 14 DNO regions + England/Scotland/Wales aggregates + GB).

THE PER-CHANNEL-WINDOW-CEILING LAW (measured 2026-12-10 — it corrects the docs/booklet "48 hours",
and the ceiling is NOT one number): /intensity takes 30-day spans (a 31-day span -> 400 "The date
range you have specified is greater than 31 days"), /regional/intensity takes 13-day spans (a
14-day span -> 400 "... greater than 14 days"), /generation answered 32-day spans (ceiling not
reached). The answer starts with the half-hour CONTAINING `from` (a window from 00:00Z opens at
23:30Z the day before) and `to` is exclusive. The forecast horizon is ~48h rolling: a window
reaching further simply has no rows beyond the horizon (no error). The route shape is
/intensity/{from}/{to} — two VALUE segments and no literal 'to' segment (a literal /to/ answers
the gateway's no-such-route 400).

THE UNDEPLOYED-ROUTE LAW: /generation/date/{date}, /intensity/factor, /intensity/statistics
and the regional /ww and /{postcode} variants answer 400 "Missing Authentication Token" — the
API gateway's no-such-route body, NOT an auth wall. The deployed doors are /intensity
(+date/{date} and {from}/to/{to}), /generation (+{from}/to/{to}) and
/regional/intensity/{from}/to/{to} only.

THE REGIONAL-SHAPE LAW: the regional channel carries intensity {forecast, index} with NO
`actual` (the national channel carries forecast+actual+index); the 18th region "GB" mirrors
the national figure. A zero forecast is REAL data, not a sentinel (Scotland runs on wind-only
generation overnight: generationmix sums to 100 with wind carrying all of it -> 0 gCO2/kWh).

SELF-REPORTING ERRORS: a malformed date -> 400 "Please enter a valid date in ISO8601 format";
a reversed window -> 400 "The start datetime should be less than the end datetime" — both
pass through verbatim (no local date wall).

Licence: CC BY 4.0 — carbonintensity.org.uk states verbatim "Our API is licensed under the
CC BY 4.0 license" and the linked terms page (terms.carbonintensity.org.uk, the
carbon-intensity/terms repository) states "License: CC BY 4.0". The terms add use conditions
the SDK honours by construction: no selling/sublicensing API access, no substantially
replacing NESO's core user experience, no endorsement suggestion; attribution
"National Energy System Operator".
Robots (2026-12-09): api.carbonintensity.org.uk/robots.txt answers 200 with zero rule
lines. No published quota -> 0.5 rps; half-hourly roll -> TTL 300s.
"""
provider = {
    "id": "gb_carbon_intensity",
    "baseUrl": "https://api.carbonintensity.org.uk",
    "rate": {"rps": 0.5, "burst": 2},
    "ops": {
        "intensity": {"path": "/intensity", "ttl": 300},
        "intensity_window": {"path": "/intensity/{from}/{to}", "path_safe": ":-", "ttl": 300, "timeout": 60.0},
        "generation": {"path": "/generation", "ttl": 300},
        "generation_window": {"path": "/generation/{from}/{to}", "path_safe": ":-", "ttl": 300, "timeout": 60.0},
        "regional_window": {"path": "/regional/intensity/{from}/{to}", "path_safe": ":-", "ttl": 300,
                            "timeout": 120.0},
    },
    "ttl": {},
}

_LIMIT_CAP = 500  # a local slice cap (envelope size, not upstream politeness — a 31-day national window is ~1,489 rows)
# per-channel window ceilings measured 2026-12-10 (THE PER-CHANNEL-WINDOW-CEILING LAW):
# /intensity 30-day spans ok, /regional/intensity 13-day spans ok, /generation 32-day spans ok
_FUELS = ("biomass", "coal", "gas", "imports", "nuclear", "other", "hydro", "solar", "wind")


def _check_window(from_, to):
    """A from/to pair is both-or-neither (the path template needs both)."""
    from ..errors import SdkError

    if (from_ is None) != (to is None):
        raise SdkError("usage_error", provider="gb_carbon_intensity",
                       detail="from and to come as a pair — give both (ISO8601 UTC, e.g. "
                              "2026-12-08T00:00Z) or neither (the current half-hour); "
                              "per-channel ceilings: 30-day spans on /intensity, 13-day on the regional channel")


def _slice(limit, offset):
    from ..errors import SdkError

    try:
        lim, off = int(limit), int(offset)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="gb_carbon_intensity",
                       detail=f"limit must be an integer 1-{_LIMIT_CAP} and offset an integer >= 0, "
                              f"got limit={limit!r} offset={offset!r}")
    if not 1 <= lim <= _LIMIT_CAP:
        raise SdkError("usage_error", provider="gb_carbon_intensity",
                       detail=f"limit must be 1-{_LIMIT_CAP} (a local slice — limit/offset never ride "
                              f"the wire), got {limit!r}")
    if off < 0:
        raise SdkError("usage_error", provider="gb_carbon_intensity",
                       detail=f"offset must be >= 0 (a local slice offset), got {offset!r}")
    return lim, off


def _rows_of(doc):
    """`data` is a LIST on every window door and on /intensity; the current /generation door
    answers ONE object — normalize to a list so every face ships rows[]."""
    data = (doc or {}).get("data") if isinstance(doc, dict) else None
    if isinstance(data, dict):
        return [data]
    return data if isinstance(data, list) else []


def intensity_raw(from_=None, to=None, *, limit=50, offset=0, cache=None, no_cache=False):
    """→ {total, count, offset, limit_applied, licence, rows[], params, _meta}. National
    half-hourly carbon intensity: without a window the CURRENT half-hour (one row); with a
    from/to pair the window (30-day spans answer, a 31-day span 400s; forecast horizon ~48h — rows
    beyond it are simply absent). rows are verbatim {from, to, intensity: {forecast, actual,
    index}} — `actual` is null until the half-hour settles; index is the upstream band
    (very low / low / moderate / high / very high)."""
    from ..transport import call_provider

    _check_window(from_, to)
    lim, off = _slice(limit, offset)
    if from_ is None:
        r = call_provider(provider, "intensity", {}, cache=cache, no_cache=no_cache)
        params = {}
    else:
        params = {"from": str(from_), "to": str(to)}
        r = call_provider(provider, "intensity_window", params, cache=cache, no_cache=no_cache)
    rows = _rows_of(r["data"])
    return {"total": len(rows), "count": len(rows[off:off + lim]), "offset": off,
            "limit_applied": lim, "licence": "CC BY 4.0",
            "rows": rows[off:off + lim], "params": params, "_meta": r}


def generation_raw(from_=None, to=None, *, limit=50, offset=0, cache=None, no_cache=False):
    """→ {total, count, offset, limit_applied, licence, fuels, rows[], params, _meta}.
    National generation mix by half-hour: without a window the CURRENT half-hour (one row —
    the upstream answers one object there, normalized to a one-row list), with a pair the
    window (32-day spans measured OK). rows are verbatim {from, to, generationmix: [{fuel, perc} x 9]} —
    the nine fuels: biomass, coal, gas, imports, nuclear, other, hydro, solar, wind."""
    from ..transport import call_provider

    _check_window(from_, to)
    lim, off = _slice(limit, offset)
    if from_ is None:
        r = call_provider(provider, "generation", {}, cache=cache, no_cache=no_cache)
        params = {}
    else:
        params = {"from": str(from_), "to": str(to)}
        r = call_provider(provider, "generation_window", params, cache=cache, no_cache=no_cache)
    rows = _rows_of(r["data"])
    return {"total": len(rows), "count": len(rows[off:off + lim]), "offset": off,
            "limit_applied": lim, "licence": "CC BY 4.0", "fuels": list(_FUELS),
            "rows": rows[off:off + lim], "params": params, "_meta": r}


def regional_intensity_raw(from_=None, to=None, *, limit=50, offset=0, cache=None, no_cache=False):
    """→ {total, count, offset, limit_applied, licence, regions, rows[], params, _meta}.
    Regional half-hourly intensity over a from/to window (BOTH required — the regional
    channel deploys no "current" door: /regional/intensity/{from}/{to} is its only route).
    rows are verbatim {from, to, regions: [18]} — each region {regionid, dnoregion,
    shortname, intensity: {forecast, index}, generationmix[]}; THE REGIONAL-SHAPE LAW: no
    `actual` on this channel. `regions` carries the 18-row reference list (regionid +
    shortname + dnoregion) off the first row. A regional row is ~7 KB: a day is 48 rows."""
    from ..errors import SdkError
    from ..transport import call_provider

    if from_ is None or to is None:
        raise SdkError("usage_error", provider="gb_carbon_intensity",
                       detail="the regional channel has no 'current' door — give BOTH from and to "
                              "(ISO8601 UTC half-hour marks, e.g. 2026-12-08T00:00Z / "
                              "2026-12-08T23:30Z; 13-day spans answer, a 14-day span 400s)")
    lim, off = _slice(limit, offset)
    params = {"from": str(from_), "to": str(to)}
    r = call_provider(provider, "regional_window", params, cache=cache, no_cache=no_cache)
    rows = _rows_of(r["data"])
    first = rows[0].get("regions") if rows else None
    regions = [{k: x[k] for k in ("regionid", "shortname", "dnoregion")} for x in first] if first else []
    return {"total": len(rows), "count": len(rows[off:off + lim]), "offset": off,
            "limit_applied": lim, "licence": "CC BY 4.0", "regions": regions,
            "rows": rows[off:off + lim], "params": params, "_meta": r}

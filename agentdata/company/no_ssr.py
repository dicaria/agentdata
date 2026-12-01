"""no_ssr — Finanstilsynet (Norway) Short Sale Register, OpenAPI v2
(0.3.80 batch E23; the short-selling/holdings vertical, source #4).

2026-11-27 probed laws (tmp/probe-e23/probe_ie_no.py + follow-up parse):

  - THE SPEC-PATH LAW: the OpenAPI 2.0.0 document self-reports the paths
    /api/v2/instruments, /api/v2/instruments/export-csv,
    /api/v2/instruments/export-json — an older /api/v2/export-csv shape
    404s; the spec is the only path truth.
  - THE SCHEMA-DRIFT LAW: v2 nests THREE levels — instrument{isin,
    issuerName, events[]} -> event{date, shortPercent, shares,
    activePositions[]} -> position{positionHolder}. The remembered v1
    shape (activePositions directly on the instrument) is GONE; the
    holder flatten must walk events. Re-verify on every wrap bump.
  - THE 24-MONTH WINDOW LAW: the register is a rolling ~24-month window
    (2024-11-27 -> 2026-11-25 on probe day) — old events fall off the
    tail; this is not an archive.
  - THE CASE-DUPLICATE LAW: holder names appear in BOTH cases
    ('AQR CAPITAL MANAGEMENT' vs 'AQR Capital Management, LLC') — carried
    verbatim, never case-folded or deduped.
  - THE US-DATE LAW: export-csv with locale=en-US ships MM/DD/YYYY
    dates — the aggregate form carries them verbatim.
  - robots bans only /Home/Details/ — the api/v2 face is open.
  - Scale: 106 instruments / 1.5 MB json; 10,521 flattened holder
    positions x 127 distinct holders; export-csv aggregate 3,463 rows on
    probe day (drift; ride as totals).

Politeness 1 rps; TTL 1h both forms.
"""
from ..errors import SdkError

provider = {
    "id": "no-ssr",
    "baseUrl": "https://ssr.finanstilsynet.no",
    "rate": {"rps": 1.0, "burst": 1},
    "ops": {
        "instruments": {"path": "/api/v2/instruments", "timeout": 120.0},
        # THE SPEC-PATH LAW (not /api/v2/export-csv)
        "export_csv":  {"path": "/api/v2/instruments/export-csv",
                        "accept": "bytes", "timeout": 120.0},
    },
    "ttl": {"instruments": 3600, "export_csv": 3600},
}


def _call(op, params=None, cache=None, no_cache=False):
    from ..transport import call_provider
    return call_provider(provider, op, params or {}, cache=cache, no_cache=no_cache)


def _meta(r):
    return {"from_cache": r["from_cache"], "fetched_at": r["fetched_at"]}


def _int_arg(v, name, lo, hi):
    try:
        n = int(v)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="no-ssr",
                       detail=f"{name} must be an integer, got {v!r}")
    if not lo <= n <= hi:
        raise SdkError("usage_error", provider="no-ssr",
                       detail=f"{name} must be {lo}..{hi}, got {n}")
    return n


def short_positions(*, form="holders", offset=0, limit=100, holder=None, isin=None,
                    cache=None, no_cache=False):
    """→ {form, rows, total, offset, limit, filters, _meta}; the Norwegian
    short sale register.

    form=holders (default) — the v2 instruments json flattened through
    THE SCHEMA-DRIFT LAW nest: rows {isin, issuer, date, short_pct,
    shares, holder} (10,521 positions x 127 holders on probe day; THE
    CASE-DUPLICATE LAW: names verbatim). --holder substring / --isin
    exact filter client-side; offset/limit slice after filtering.

    form=aggregate — export-csv?separator=,&locale=en-US, per-instrument
    daily aggregates (3,463 rows on probe day), upstream columns verbatim
    (THE US-DATE LAW: MM/DD/YYYY as shipped).

    THE 24-MONTH WINDOW LAW: this register is a rolling window, not an
    archive — for full-history holder series use the FCA/NL faces."""
    if form not in ("holders", "aggregate"):
        raise SdkError("usage_error", provider="no-ssr",
                       detail="form must be holders|aggregate, got {!r}".format(form))
    off = _int_arg(offset, "offset", 0, 1_000_000)
    lim = _int_arg(limit, "limit", 1, 10_000)
    if form == "aggregate":
        r = _call("export_csv", {"separator": ",", "locale": "en-US"},
                  cache=cache, no_cache=no_cache)
        text = r["data"].encode("latin-1").decode("utf-8-sig", "replace")
        lines = [l for l in text.splitlines() if l.strip()]
        if len(lines) < 2:
            raise SdkError("upstream_unavailable", provider="no-ssr",
                           detail="export-csv carries no rows — re-probe (tmp/probe-e23/)")
        header = [h.strip() for h in lines[0].split(",")]
        rows = [dict(zip(header, [v.strip() for v in l.split(",")])) for l in lines[1:]]
        if isin:
            ix = str(isin).strip().upper()
            rows = [y for y in rows if ix in (y.get("isin") or y.get("ISIN") or "")]
        return {"form": form, "rows": rows[off:off + lim], "total": len(rows),
                "offset": off, "limit": lim,
                "filters": {"holder": None, "isin": isin or None},
                "_meta": _meta(r)}
    r = _call("instruments", cache=cache, no_cache=no_cache)
    data = r["data"]
    if not isinstance(data, list):
        raise SdkError("upstream_unavailable", provider="no-ssr",
                       detail=f"instruments returned {type(data).__name__}, expected list — the v2 shape moved; re-probe (tmp/probe-e23/)")
    # one row per holder-position: activePositions is a list per event
    flat = []
    for it in data:
        isin_ = (it.get("isin") or "").strip()
        issuer = (it.get("issuerName") or "").strip()
        for ev in it.get("events") or []:
            for p in ev.get("activePositions") or []:
                flat.append({"isin": isin_, "issuer": issuer,
                             "date": ev.get("date"),
                             "short_pct": ev.get("shortPercent"),
                             "shares": ev.get("shares"),
                             "holder": (p.get("positionHolder") or "").strip()})
    rows = flat
    if holder:
        hl = str(holder).lower()
        rows = [y for y in rows if hl in (y["holder"] or "").lower()]
    if isin:
        ix = str(isin).strip().upper()
        rows = [y for y in rows if y["isin"] == ix]
    return {"form": form, "rows": rows[off:off + lim], "total": len(rows),
            "offset": off, "limit": lim,
            "filters": {"holder": holder or None, "isin": isin or None},
            "_meta": _meta(r)}

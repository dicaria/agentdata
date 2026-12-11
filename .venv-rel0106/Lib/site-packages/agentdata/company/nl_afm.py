"""nl_afm — AFM disclosure registers via www.afm.nl /export.aspx
(0.3.80 batch E23; the short-selling/holdings vertical, source #2).

2026-11-27 probed laws (tmp/probe-e23/probe_nl_afm.py, 4 registers live):

  - THE GUID-IDENTITY LAW: every register is the SAME endpoint
    /export.aspx?type={GUID}&format=csv — the GUID is the register's whole
    identity (short historie 3ca31b3d-…-e5ff, short actueel 8a46a4ef-…-f0e7,
    holdings 1331d46f-…-675af, directors 0ee836dc-…-6614). One op, the GUID
    rides params; the transport cache key folds sorted params, so each
    register caches independently.
  - robots.txt bans ONLY /sitecore — query strings are legal on this host
    (contrast the FCA no-querystring law).
  - THE CP1252-SEMICOLON LAW: bodies are cp1252, semicolon-delimited,
    every field quoted — and holder names contain commas
    ('AQR Capital Management, LLC'), so naive comma-splitting corrupts
    rows. Parsed with the stdlib csv reader (delimiter=';').
  - THE FOOTER-STAMP LAW: each file ENDS with a one-field stamp row
    '"Datum laatste update 27 Nov 2026"' — field-count mismatch vs the
    header strips it, and the stamp rides as updated_at.
  - THE DUAL-FORM LAW: format=xml serves the same registers with US-style
    dates (11/24/2026 12:00:00 AM) while format=csv is ISO
    (2026-11-24 00:00:00) — this face family standardises on the CSV form;
    never mix the two.
  - THE COMMA-PERCENT LAW: the holdings register's percentage columns are
    Dutch-formatted ('4,73 %') — carried verbatim; do not float() them.
  - Scale: short historie 21,949 rows / actueel 737 on probe day; holdings
    311,091 rows x 23 cols (114 MB — TTL 7d, sliced client-side);
    directors 9,645 rows. Counts drift; ride as totals.

Politeness 1 rps; TTLs: short 1h, holdings 7d, directors 1d.
"""
import csv
import io

from ..errors import SdkError

provider = {
    "id": "nl-afm",
    "baseUrl": "https://www.afm.nl",
    "rate": {"rps": 1.0, "burst": 1},
    "ops": {
        # THE GUID-IDENTITY LAW: one endpoint; the register rides ?type=
        "export": {"path": "/export.aspx", "accept": "bytes", "timeout": 600.0},
    },
    "ttl": {"export": 3600},
}

_GUID_SHORT_HISTORIE = "3ca31b3d-23d9-4fa2-b846-29c7e3f0e5ff"
_GUID_SHORT_ACTUEEL = "8a46a4ef-f196-4467-a7ab-1ae1cb58f0e7"
_GUID_HOLDINGS = "1331d46f-3fb6-4a36-b903-9584972675af"
_GUID_DIRECTORS = "0ee836dc-5520-459d-bcf4-a4a689de6614"


def _call(guid, ttl, cache=None, no_cache=False):
    from ..transport import call_provider
    p = dict(provider)
    p["ttl"] = {"export": ttl}
    return call_provider(p, "export", {"type": guid, "format": "csv"},
                         cache=cache, no_cache=no_cache)


def _meta(r):
    return {"from_cache": r["from_cache"], "fetched_at": r["fetched_at"]}


def _rows(payload, what):
    """cp1252 + semicolon + quoted fields -> (header, rows, footer stamp);
    THE FOOTER-STAMP LAW strips the trailing stamp row."""
    text = payload.encode("latin-1").decode("cp1252", "replace")
    rdr = csv.reader(io.StringIO(text), delimiter=";", quotechar='"')
    recs = [r for r in rdr if r]
    if len(recs) < 2:
        raise SdkError("upstream_unavailable", provider="nl-afm",
                       detail=f"the {what} register carries no rows — re-probe (tmp/probe-e23/)")
    header = [h.strip() for h in recs[0]]
    stamp = None
    rows = []
    for r in recs[1:]:
        if len(r) != len(header):          # the stamp row has 1 field
            if "Datum laatste update" in ";".join(r):
                stamp = ";".join(r).strip('"')
            continue
        rows.append(r)
    return header, rows, stamp


def _int_arg(v, name, lo, hi):
    try:
        n = int(v)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="nl-afm",
                       detail=f"{name} must be an integer, got {v!r}")
    if not lo <= n <= hi:
        raise SdkError("usage_error", provider="nl-afm",
                       detail=f"{name} must be {lo}..{hi}, got {n}")
    return n


def short_positions(*, scope="actueel", offset=0, limit=100, holder=None, isin=None,
                    cache=None, no_cache=False):
    """→ {scope, rows, total, updated_at, _meta}; AFM net short positions —
    scope=actueel (the live register: 737 rows on probe day) or
    scope=historie (the full disclosure history: 21,949 rows, 2012-era
    onward). Rows: {holder, issuer, isin, net_short_position,
    position_date} — dot-decimal percent, ISO dates (THE DUAL-FORM LAW:
    CSV form only). --holder substring / --isin exact filter client-side;
    offset/limit slice after filtering."""
    if scope not in ("actueel", "historie"):
        raise SdkError("usage_error", provider="nl-afm",
                       detail="scope must be actueel|historie, got {!r}".format(scope))
    guid = _GUID_SHORT_ACTUEEL if scope == "actueel" else _GUID_SHORT_HISTORIE
    r = _call(guid, 3600, cache=cache, no_cache=no_cache)
    header, raw, stamp = _rows(r["data"], f"short {scope}")
    off = _int_arg(offset, "offset", 0, 10_000_000)
    lim = _int_arg(limit, "limit", 1, 10_000)
    recs = [{"holder": x[0].strip(), "issuer": x[1].strip(), "isin": x[2].strip(),
             "net_short_position": x[3].strip(), "position_date": x[4].strip()}
            for x in raw]
    if holder:
        hl = str(holder).lower()
        recs = [y for y in recs if hl in y["holder"].lower()]
    if isin:
        ix = str(isin).strip().upper()
        recs = [y for y in recs if y["isin"] == ix]
    return {"scope": scope, "rows": recs[off:off + lim], "total": len(recs),
            "offset": off, "limit": lim, "updated_at": stamp,
            "filters": {"holder": holder or None, "isin": isin or None},
            "_meta": _meta(r)}


def substantial_holdings(*, offset=0, limit=50, kvk=None, issuer=None,
                         cache=None, no_cache=False):
    """→ {rows, total, offset, limit, updated_at, _meta}; the AFM
    substantial-holdings register (kapitaalbelang in issuers) — 311,091
    rows x 23 upstream columns on probe day (114 MB, TTL 7d). Rows carry
    the DUTCH column names verbatim (Kvk-nr is the register key; percentage
    columns are Dutch-formatted '4,73 %' — THE COMMA-PERCENT LAW, carried
    verbatim). --kvk exact / --issuer substring filter client-side;
    offset/limit slice after filtering (default page 50 — the register is
    heavy)."""
    r = _call(_GUID_HOLDINGS, 604800, cache=cache, no_cache=no_cache)
    header, raw, stamp = _rows(r["data"], "substantial holdings")
    off = _int_arg(offset, "offset", 0, 10_000_000)
    lim = _int_arg(limit, "limit", 1, 1000)
    dicts = [dict(zip(header, [v.strip() for v in x])) for x in raw]
    if kvk:
        dicts = [y for y in dicts if y.get("Kvk-nr") == str(kvk).strip()]
    if issuer:
        il = str(issuer).lower()
        dicts = [y for y in dicts if il in y.get("Uitgevende instelling", "").lower()]
    return {"rows": dicts[off:off + lim], "total": len(dicts),
            "offset": off, "limit": lim, "updated_at": stamp,
            "columns": header,
            "filters": {"kvk": kvk or None, "issuer": issuer or None},
            "_meta": _meta(r)}


def directors_dealings(*, offset=0, limit=100, issuer=None,
                       cache=None, no_cache=False):
    """→ {rows, total, offset, limit, updated_at, _meta}; the AFM
    directors' dealings register (meldingen transacties koppositie) —
    9,645 rows on probe day; upstream Dutch columns verbatim
    (Transactie / Uitgevende instelling / Meldingsplichtige /
    MeldingsPlichtigeAchternaam family). --issuer substring filter;
    offset/limit slice after filtering."""
    r = _call(_GUID_DIRECTORS, 86400, cache=cache, no_cache=no_cache)
    header, raw, stamp = _rows(r["data"], "directors dealings")
    off = _int_arg(offset, "offset", 0, 10_000_000)
    lim = _int_arg(limit, "limit", 1, 10_000)
    dicts = [dict(zip(header, [v.strip() for v in x])) for x in raw]
    if issuer:
        il = str(issuer).lower()
        dicts = [y for y in dicts if il in y.get("Uitgevende instelling", "").lower()]
    return {"rows": dicts[off:off + lim], "total": len(dicts),
            "offset": off, "limit": lim, "updated_at": stamp,
            "columns": header,
            "filters": {"issuer": issuer or None},
            "_meta": _meta(r)}

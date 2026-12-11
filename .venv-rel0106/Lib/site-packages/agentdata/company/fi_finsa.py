"""fi_finsa — FIN-FSA (Finanssivalvonta) net short positions, DataTables
(0.3.80 batch E23; the short-selling/holdings vertical, source #6).

Host is www.finanssivalvonta.fi (Finland's supervisor) — provider id
fi-finsa, NOT 'fi' (that would collide with the SE registrar fi.se in
the other direction; see se_fi).

2026-11-27 probed laws (tmp/probe-e23/probe_fi2.py, live matrix):

  - THE PAYLOAD-SHAPE GATE: the datatable endpoint answers ONLY to the
    faithful DataTables server-side state — NAMED column data keys
    (positionHolder/issuerName/isinCode/netShortPositionInPercent/
    positionDate), each column's name/searchable/orderable/search sub-
    fields, the global search[value]/search[regex], order[0][column]/
    [dir], draw/start/length, lang=en — plus X-Requested-With:
    XMLHttpRequest. Numeric column keys or a bare payload get HTTP 500.
    NO cookie/Referer/Origin is needed (isolated live); the honest
    agentdata UA passes.
  - THE NATIVE-PAGING LAW: start/length ARE the interface — the face
    maps offset->start, limit->length and lets the server page; totals
    ride recordsTotal (11,059 on probe day, history back to 2013).
  - Rows arrive as OBJECTS with English keys; netShortPositionInPercent
    is an honest PERCENT float (0.51 = 0.51% — contrast the IE
    fraction-unit trap); positionDate is ISO. Carried verbatim.
  - Two endpoints: /current (the live register, 32 rows on probe day)
    and /all (the full history).

Politeness 1 rps; TTL 1h.
"""
from ..errors import SdkError

provider = {
    "id": "fi-finsa",
    "baseUrl": "https://www.finanssivalvonta.fi",
    "rate": {"rps": 1.0, "burst": 1},
    "ops": {
        # THE PAYLOAD-SHAPE GATE: urlencoded POST + X-Requested-With
        "current": {"path": "/api/shortselling/datatable/current",
                    "method": "POST", "urlencoded": True, "timeout": 90.0},
        "all":     {"path": "/api/shortselling/datatable/all",
                    "method": "POST", "urlencoded": True, "timeout": 180.0},
    },
    "ttl": {"current": 3600, "all": 3600},
}

_COLS = ["positionHolder", "issuerName", "isinCode",
         "netShortPositionInPercent", "positionDate"]


def _payload(start, length):
    p = {"draw": 1, "start": start, "length": length, "lang": "en",
         "search[value]": "", "search[regex]": "false",
         "order[0][column]": "0", "order[0][dir]": "asc"}
    for i, c in enumerate(_COLS):
        p["columns[%d][data]" % i] = c
        p["columns[%d][name]" % i] = ""
        p["columns[%d][searchable]" % i] = "true"
        p["columns[%d][orderable]" % i] = "true"
        p["columns[%d][search][value]" % i] = ""
        p["columns[%d][search][regex]" % i] = "false"
    return p


def _int_arg(v, name, lo, hi):
    try:
        n = int(v)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="fi-finsa",
                       detail=f"{name} must be an integer, got {v!r}")
    if not lo <= n <= hi:
        raise SdkError("usage_error", provider="fi-finsa",
                       detail=f"{name} must be {lo}..{hi}, got {n}")
    return n


def short_positions(*, scope="current", offset=0, limit=100,
                    cache=None, no_cache=False):
    """→ {scope, rows, total, offset, limit, _meta}; the Finnish net short
    positions register — scope=current (the live register, 32 rows on
    probe day) or scope=all (full holder-level history, 11,059 rows back
    to 2013). THE NATIVE-PAGING LAW: offset/limit map straight onto the
    DataTables start/length — the SERVER pages; total rides recordsTotal.
    Rows verbatim: {positionHolder, issuerName, isinCode,
    netShortPositionInPercent (honest percent float), positionDate ISO}."""
    if scope not in ("current", "all"):
        raise SdkError("usage_error", provider="fi-finsa",
                       detail="scope must be current|all, got {!r}".format(scope))
    off = _int_arg(offset, "offset", 0, 10_000_000)
    lim = _int_arg(limit, "limit", 1, 10_000)
    from ..transport import call_provider
    r = call_provider(provider, scope, _payload(off, lim),
                      cache=cache, no_cache=no_cache,
                      extra_headers={"X-Requested-With": "XMLHttpRequest"})
    j = r["data"]
    if not isinstance(j, dict) or "data" not in j:
        raise SdkError("upstream_unavailable", provider="fi-finsa",
                       detail=("the datatable answered without a data array — the "
                               "payload-shape gate moved; re-probe (tmp/probe-e23/)"))
    return {"scope": scope, "rows": j.get("data") or [],
            "total": j.get("recordsTotal"),
            "records_filtered": j.get("recordsFiltered"),
            "offset": off, "limit": lim,
            "_meta": {"from_cache": r["from_cache"], "fetched_at": r["fetched_at"]}}

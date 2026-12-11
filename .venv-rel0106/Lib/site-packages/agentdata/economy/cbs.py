"""cbs — CBS (Statistics Netherlands) Open Data StatLine OData service (opendata.cbs.nl; keyless).

Two lanes behind one face: odata_table —
  * --rows 0 (the default): the table card — the OData service root document (the
    navigation list: TableInfos / UntypedDataSet / TypedDataSet / DataProperties /
    CategoryGroups + the per-dimension code tables) joined with TableInfos row 0
    (title / short title / language / modified / period / frequency / source).
  * --rows > 0: a head slice of TypedDataSet ($top only).

Channel decisions (verified first-hand 2026-12-08, tmp/probe-economy-0398/):
  * THE CASE LAW: robots.txt on opendata.cbs.nl disallows ONLY the capital-variant
    paths /ODataAPI/OData/*, /ODataFeed/OData/*, /ODataCatalog/OData/* — the live lane
    /ODataApi/odata/ differs by case, and RFC 9309 robots matching is case-sensitive,
    so the service is in the compliance band clean (no root disallow, no wildcard group
    at all on this host).
  * THE SKIP LAW (upstream 500 verbatim): "$skip is not supported on the ODataApi. This
    functionality is available only on the ODataFeed endpoint" — measured literal and
    percent-encoded alike (the transport's urlencode %24 form included). The rows lane
    is therefore a $top HEAD SLICE ONLY; there is no --skip. Bulk rides the harvest line.
  * THE $ LAW: $format=json rides as a query param and the transport's %24-encoding is
    accepted upstream ($top answers identical literal vs percent-encoded — measured).
  * THE CODED-KEYS LAW: TypedDataSet rows carry coded dimension keys verbatim
    (Geslacht "T001038", Perioden "2007SJ00") and Dutch-named measure columns with
    _N suffixes; the face joins NOTHING — the dimension code tables ride the
    navigation list for the caller (facts, not projections).
  * Table id charset: digits + letters (85948NED, 37296ned — newer and legacy forms);
    validated locally before the call.
Rate: no published per-second limit -> polite tier 0.5 rps / burst 2.
TTL: 24h (StatLine tables refresh on release; the navigation is per-table static shape).
License: "Licentie (CC BY 4.0)" verbatim on opendata.cbs.nl/portal.html (fetched 2026-12-08).
"""
import re

from ..errors import SdkError

provider = {
    "id": "cbs",
    "baseUrl": "https://opendata.cbs.nl",
    "rate": {"rps": 0.5, "burst": 2},
    "ops": {
        "root": {"path": "/ODataApi/odata/{table}", "notFound": [404], "timeout": 60.0},
        "tableinfo": {"path": "/ODataApi/odata/{table}/TableInfos", "notFound": [404], "timeout": 60.0},
        "typed": {"path": "/ODataApi/odata/{table}/TypedDataSet", "notFound": [404], "timeout": 60.0},
    },
    "ttl": {"root": 24 * 3600, "tableinfo": 24 * 3600, "typed": 24 * 3600},
}

_TABLE_RE = re.compile(r"[A-Za-z0-9]{3,12}")
_MAX_ROWS = 1000   # local cap on the $top head slice (the full table rides the harvest line)


def _call(op, params=None, cache=None, no_cache=False):
    from ..transport import call_provider
    return call_provider(provider, op, {**({"$format": "json"}), **(params or {})},
                         cache=cache, no_cache=no_cache)


def _norm_table(table):
    t = str(table or "").strip()
    if not _TABLE_RE.fullmatch(t):
        raise SdkError("usage_error", provider="cbs",
                       detail=f"cbs_odata requires --table (a StatLine table id, digits+letters, "
                              f"e.g. 85948NED, 83765NED, 37296ned), got {table!r}")
    return t


def _check_rows(rows):
    n = int(rows)
    if n < 0:
        raise SdkError("usage_error", provider="cbs", detail="--rows must be >= 0 (0 = table card only)")
    return min(n, _MAX_ROWS)


def _value(payload, opname):
    """The OData envelope: {"odata.metadata":..., "value":[...]}."""
    if not isinstance(payload, dict) or "value" not in payload:
        raise SdkError("upstream_unavailable", provider="cbs",
                       detail=f"The CBS {opname} answer is not the OData envelope: "
                              f"{str(payload)[:160]!r}")
    return payload["value"]


def odata_table_raw(table, *, rows=0, cache=None, no_cache=False):
    """-> rows=0: {table, info, navigation, params, _meta}; rows>0: {table, info, columns,
    rows, count, params, _meta}. The card lane calls root + TableInfos (two metas)."""
    from ..transport import call_provider  # noqa: F401

    t = _norm_table(table)
    n = _check_rows(rows)
    info_r = _call("tableinfo", {"table": t}, cache=cache, no_cache=no_cache)
    infos = _value(info_r["data"], "TableInfos")
    info = infos[0] if infos else {}
    if n == 0:
        root_r = _call("root", {"table": t}, cache=cache, no_cache=no_cache)
        navigation = [{"name": v.get("name"), "url": v.get("url")}
                      for v in _value(root_r["data"], "service root")]
        return {"table": t, "info": info, "navigation": navigation, "params": {"table": t, "rows": 0},
                "_meta": root_r, "_meta_info": info_r}
    typed_r = _call("typed", {"table": t, "$top": n}, cache=cache, no_cache=no_cache)
    data_rows = _value(typed_r["data"], "TypedDataSet")
    return {"table": t, "info": info,
            "columns": list(data_rows[0].keys()) if data_rows else [],
            "rows": data_rows, "count": len(data_rows),
            "params": {"table": t, "rows": n}, "_meta": typed_r, "_meta_info": info_r}

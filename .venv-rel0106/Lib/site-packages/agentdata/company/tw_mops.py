"""tw_mops — MOPS 公開資訊觀測站 disclosure gateway via
mops.twse.com.tw/mops/api (0.3.81 batch E24; the TW dual-exchange
vertical, source #4 — TW's TDnet).

2026-11-30 probed laws (tmp/probe-e24/probe_twse_mops.py):

  - THE SKI-LESS CERT LAW: mops.twse.com.tw carries the same
    SKI-less certificate family; provider declares ssl='relaxed'
    (transport extension 12). The curl subprocess additionally FAILS the
    POST handshake here outright (schannel exit 35) — urllib with the
    relaxed context is the only working stack, do not pin curl.
  - THE SAME-DAY LAW: t05sr01_1 answers ONLY the current trading day
    (count=200 asked, 1-3 rows mid-morning on probe day) — no date
    parameter exists, a missed day is gone forever: harvest-side daily
    archiving obligation after close.
  - THE SECURITY-STUB PERIMETER: /robots.txt itself answers the 833B
    'FOR SECURITY REASONS' stub (a WAF gate, not a robots declaration);
    the legacy Struts tree moved to mopsov.twse.com.tw which IS
    robots-disallowed (never touched); the residual ajax_* endpoints on
    the main host answer the same stub. Only the Vue-SPA /mops/api/*
    JSON gateway is live and keyless.
  - THE DETAIL-404 BOUNDARY: each stream row carries url.parameters
    (serialNumber/companyId/date) for t05sr01_1_detail — that endpoint
    302s to /mops/error/404 (probed negative, twice); parameters are
    carried verbatim as join keys, the detail body is out of reach
    keyless.
  - Envelope: {code, message, result:{data:[...]}, datetime} with 民國
    date '115/11/30'; subjects embed CRLF; server datetime rides as the
    as-of stamp.

Politeness 1 rps; TTLs: stream 10 min (intraday), search 1d.
"""
from ..errors import SdkError

provider = {
    "id": "tw-mops",
    "baseUrl": "https://mops.twse.com.tw",
    "ssl": "relaxed",  # THE SKI-LESS CERT LAW (transport extension 12)
    "rate": {"rps": 1.0, "burst": 1},
    "ops": {
        "stream": {"path": "/mops/api/home_page/t05sr01_1", "method": "POST",
                   "idempotent": True, "timeout": 60.0},
        "search": {"path": "/mops/api/KeywordsQuery", "method": "POST",
                   "idempotent": True, "timeout": 60.0},
    },
    "ttl": {"stream": 600, "search": 86400},
}


def _meta(r):
    return {"from_cache": r["from_cache"], "fetched_at": r["fetched_at"]}


def _call(op, params, ttl, cache=None, no_cache=False):
    from ..transport import call_provider
    p = dict(provider)
    p["ttl"] = {op: ttl}
    return call_provider(p, op, params, cache=cache, no_cache=no_cache)


def material_info_stream(*, market="sii", cache=None, no_cache=False):
    """→ {market, rows, count, server_datetime, _meta}; the MOPS material
    information stream — today's 重大訊息 disclosures (TW's TDnet),
    market sii=上市 otc=上櫃. Rows: {date, companyId, subject, time,
    companyAbbreviation, url:{parameters}} — THE SAME-DAY LAW: only the
    current trading day, no history parameter exists (a missed day is
    lost; archive daily after close). The detail endpoint is a probed
    404 boundary — url.parameters carried verbatim as join keys only."""
    if market not in ("sii", "otc"):
        raise SdkError("usage_error", provider="tw-mops",
                       detail=f"market must be sii|otc, got {market!r}")
    r = _call("stream", {"count": 200, "marketKind": market}, 600,
              cache=cache, no_cache=no_cache)
    doc = r["data"]
    rows = ((doc.get("result") or {}).get("data")) or []
    return {"market": market, "rows": rows, "count": len(rows),
            "server_datetime": doc.get("datetime"), "_meta": _meta(r)}


def company_search(*, keyword, cache=None, no_cache=False):
    """→ {keyword, groups, server_datetime, _meta}; the MOPS company
    keyword search — resolves a code or name fragment to full company
    names with board/industry grouping and the SPA route
    (result.companyList[].data[].{result,url}). --keyword required."""
    kw = str(keyword or "").strip()
    if not kw:
        raise SdkError("usage_error", provider="tw-mops",
                       detail="keyword is required")
    r = _call("search", {"queryFunction": False, "keyword": kw}, 86400,
              cache=cache, no_cache=no_cache)
    doc = r["data"]
    groups = ((doc.get("result") or {}).get("companyList")) or []
    return {"keyword": kw, "groups": groups,
            "server_datetime": doc.get("datetime"), "_meta": _meta(r)}

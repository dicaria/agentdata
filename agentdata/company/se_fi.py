"""se_fi — Finansinspektionen (Sweden) net short positions aggregate
(0.3.80 batch E23; the short-selling/holdings vertical, source #7).

Host is www.fi.se (Sweden's registrar) — provider id se-fi; do NOT read
that as Finland (the Finnish supervisor is fi-finsa,
www.finanssivalvonta.fi).

2026-11-27 probed laws (tmp/probe-e23/probe_dk_se.py, live):

  - THE DEAD-ROUTE LAW: the aggregate page still renders ~333
    Emittent?id={LEI} hrefs, but the holder-level detail route behind
    them 404s SERVER-SIDE on every variant (our-registers/vara-register/
    sv/trailing slash/.aspx) with cookie warm and accept headers — a
    re-platform left the hrefs stale. This face ships the AGGREGATE table
    only; holder-level is excluded until FI.SE rebuilds the route
    (re-probe on wrap bumps).
  - THE SERVER-RENDERED AGGREGATE: the listing page IS the dataset —
    Issuer x LEI x Latest position date x Sum short %, 333 distinct LEIs
    on probe day; no json/csv face exists.
  - THE COMMA-DECIMAL LAW: percentages ship Swedish '0,56 %' — carried
    verbatim as sum_short_pct_raw, plus the honest float sum_short_pct.
  - THE LEI-CELL LAW: table rows are gated on cell[1] matching
    [A-Z0-9]{20} — the page's chrome rows never carry a LEI in that
    position; no header-text dependence (headers drift with locale).

Politeness 1 rps; TTL 1h.
"""
import html
import re

from ..errors import SdkError

provider = {
    "id": "se-fi",
    "baseUrl": "https://www.fi.se",
    "rate": {"rps": 1.0, "burst": 1},
    "ops": {
        "register": {"path": "/en/vara-register/fis-marknadsregister/blankning/"
                             "net-short-positions/",
                     "accept": "text", "timeout": 90.0},
    },
    "ttl": {"register": 3600},
}

_TR_RE = re.compile(r"<tr[^>]*>(.*?)</tr>", re.S | re.I)
_TD_RE = re.compile(r"<t[dh][^>]*>(.*?)</t[dh]>", re.S | re.I)
_LEI_RE = re.compile(r"^[A-Z0-9]{20}$")
_TAG_RE = re.compile(r"<[^>]+>")


def _text(cell):
    return html.unescape(_TAG_RE.sub("", cell)).replace("\xa0", " ").strip()


def _pct(v):
    """THE COMMA-DECIMAL LAW: '0,56 %' -> 0.56."""
    if not v:
        return None
    m = re.search(r"([\d,\.]+)", v)
    if not m:
        return None
    try:
        return float(m.group(1).replace(",", "."))
    except ValueError:
        return None


def _int_arg(v, name, lo, hi):
    try:
        n = int(v)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="se-fi",
                       detail=f"{name} must be an integer, got {v!r}")
    if not lo <= n <= hi:
        raise SdkError("usage_error", provider="se-fi",
                       detail=f"{name} must be {lo}..{hi}, got {n}")
    return n


def short_positions(*, offset=0, limit=100, issuer=None, lei=None,
                    cache=None, no_cache=False):
    """→ {rows, total, offset, limit, _meta}; the Swedish net-short
    AGGREGATE — one row per issuer: {issuer, lei, latest_position_date,
    sum_short_pct, sum_short_pct_raw} (333 LEIs on probe day; THE
    DEAD-ROUTE LAW: holder-level detail is gone server-side — aggregate
    only). --issuer substring / --lei exact (20-char) filter client-side;
    offset/limit slice after filtering."""
    from ..transport import call_provider
    r = call_provider(provider, "register", {}, cache=cache, no_cache=no_cache)
    body = r["data"]
    off = _int_arg(offset, "offset", 0, 1_000_000)
    lim = _int_arg(limit, "limit", 1, 5_000)
    recs = []
    for tr in _TR_RE.findall(body):
        cells = [_text(c) for c in _TD_RE.findall(tr)]
        if len(cells) < 4 or not _LEI_RE.match(cells[1]):   # THE LEI-CELL LAW
            continue
        recs.append({"issuer": cells[0], "lei": cells[1],
                     "latest_position_date": cells[2],
                     "sum_short_pct": _pct(cells[3]),
                     "sum_short_pct_raw": cells[3]})
    if not recs:
        raise SdkError("upstream_unavailable", provider="se-fi",
                       detail=("the register page rendered no LEI rows — the table "
                               "shape moved; re-probe (tmp/probe-e23/)"))
    if issuer:
        il = str(issuer).lower()
        recs = [x for x in recs if il in x["issuer"].lower()]
    if lei:
        lx = str(lei).strip().upper()
        recs = [x for x in recs if x["lei"] == lx]
    return {"rows": recs[off:off + lim], "total": len(recs),
            "offset": off, "limit": lim,
            "filters": {"issuer": issuer or None, "lei": lei or None},
            "_meta": {"from_cache": r["from_cache"], "fetched_at": r["fetched_at"]}}

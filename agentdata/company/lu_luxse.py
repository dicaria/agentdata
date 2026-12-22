"""lu_luxse — Luxembourg Stock Exchange (LuxSE) listing registers + structured-data
detail cards (www.luxse.com keyless; 0.3.83 batch E26).

2026-11-30 probed (tmp/probe-e26/ in the harvest repo). LuxSE is the world's
lead listing venue for international debt securities; the public site is a
Next.js SSR app whose machine surface is THE SITEMAP FAMILY plus ONE embedded
ld+json card per detail page — no REST, no auth, nothing to force.

  * THE SITEMAP-IS-THE-UNIVERSE LAW: /sitemapIndex.xml enumerates
    /sitemap/{FAM}/{N}.xml over four business families (probe day: INDICE 1
    page / ISSUER 1 / PROGRAMME 1 / SECURITY 16 — the 20th index entry is the
    siteplan, not a business family). Page paths are deterministic, so the
    faces address family pages directly; the index itself is never fetched.
    SECURITY pages hold up to 20,000 <url> entries (page 15 carries the
    6,439-row tail: 15 x 20,000 + 6,439 = 306,439 securities on probe day).
  * THE PAGE-N-IS-ZERO-BASED LAW: the sitemap URL segment /sitemap/FAM/{N}.xml
    starts at 0 — the SDK --page is 1-based (sg_datagovsg precedent) and maps
    page-1 onto the segment. A page past the last answers 404 -> honest
    found/empty, never fabricated.
  * THE LD+JSON LAW: each detail page embeds ONE
    <script id="luxse-structured-data" type="application/ld+json"> block whose
    @graph carries the whole card (site Organization + WebPage + BreadcrumbList
    + the security's FinancialProduct + issuer Organizations + the programme's
    FinancialProduct). The plain tag IS the payload (the booklet's RSC-flight
    extraction was the fallback path, not the door).
  * THE LEI BRIDGE: issuer Organizations carry leiCode +
    address.addressCountry — the ISIN <-> LuxSE issuer ID <-> LEI <-> country
    chain joins GLEIF for free, no extra lookup.
  * THE SLUG LAW: loc slugs are upstream camelCase squeezes
    (GoldmaSachIntBk, BNPParibasIssu, Programme-Romania) — carried verbatim,
    NEVER re-derived from names (the gb_lse RNS slug law).
  * lastmod + changefreq ride every <url> block (probe day lastmod
    2026-11-30, changefreq monthly) and are carried verbatim.

robots.txt (probed 2026-11-30) disallows only /pdf-viewer/ and /api/editing/
— neither is touched. The Edge GraphQL tenant gate seen on the web app is a
gated surface and stays out. RED LINE: the sitemaps and ld+json cards carry
identity/disclosure pointers only — no prices, no quotes.

Politeness 1 rps / burst 2. TTLs: sitemap registers 1d (the census drifts
daily on securities), detail cards 7d (immutable-ish).
"""
import json
import re

from ..errors import SdkError

provider = {
    "id": "lu-luxse",
    "baseUrl": "https://www.luxse.com",
    "rate": {"rps": 1.0, "burst": 2},
    "ops": {
        "sm_indices":    {"path": "/sitemap/INDICE/0.xml", "idempotent": True,
                          "accept": "text", "timeout": 60.0},
        "sm_issuers":    {"path": "/sitemap/ISSUER/0.xml", "idempotent": True,
                          "accept": "text", "timeout": 120.0},
        "sm_programmes": {"path": "/sitemap/PROGRAMME/0.xml", "idempotent": True,
                          "accept": "text", "timeout": 120.0},
        "sm_securities": {"path": "/sitemap/SECURITY/{page}.xml", "idempotent": True,
                          "accept": "text", "timeout": 120.0},
        "sec_page":      {"path": "/security/{isin}/{sid}", "idempotent": True,
                          "accept": "text", "timeout": 60.0, "notFound": [404]},
        "iss_page":      {"path": "/issuer/{slug}/{iid}", "idempotent": True,
                          "accept": "text", "timeout": 60.0, "notFound": [404]},
    },
    "ttl": {"sm_indices": 86400, "sm_issuers": 86400, "sm_programmes": 86400,
            "sm_securities": 86400, "sec_page": 604800, "iss_page": 604800},
}

_URL_BLOCK = re.compile(r"<url>(.*?)</url>", re.S)
_LOC = re.compile(r"<loc>\s*([^<]+?)\s*</loc>")
_LASTMOD = re.compile(r"<lastmod>\s*([^<]+?)\s*</lastmod>")
_CHANGEFREQ = re.compile(r"<changefreq>\s*([^<]+?)\s*</changefreq>")

# per-family loc shapes (the sitemap-is-the-universe law); named groups become row keys
_PAT_INDICE = re.compile(r"/market-overview/luxse-index/(?P<index_id>\d+)$")
_PAT_ISSUER = re.compile(r"/issuer/(?P<slug>[^/]+)/(?P<issuer_id>\d+)$")
_PAT_PROGRAMME = re.compile(r"/programme/(?P<slug>[^/]+)/(?P<programme_id>\d+)$")
_PAT_SECURITY = re.compile(r"/security/(?P<isin>[A-Z]{2}[A-Z0-9]{9}[0-9])/(?P<security_id>\d+)$")

_LDJSON = re.compile(r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>', re.S)
_NODE_ID = re.compile(r"#(security|issuer|programme)-(\d+)")

_SEC_PAGES_CAP = 1000  # --page safety bound; past-the-last sitemap answers honest 404 upstream


def _int_arg(v, name, lo, hi):
    try:
        n = int(v)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="lu-luxse",
                       detail=f"{name} must be an integer, got {v!r}")
    if not lo <= n <= hi:
        raise SdkError("usage_error", provider="lu-luxse",
                       detail=f"{name} must be {lo}..{hi}, got {n}")
    return n


def _isin_arg(isin):
    v = str(isin or "").strip().upper()
    if not re.fullmatch(r"[A-Z]{2}[A-Z0-9]{9}[0-9]", v):
        raise SdkError("usage_error", provider="lu-luxse",
                       detail=(f"isin must be an ISO 6166 12-char ISIN "
                               f"(e.g. XS3309321639 from lu_luxse_securities), got \"{isin}\""))
    return v


def _digits_arg(v, name):
    s = str(v or "").strip()
    if not s.isdigit():
        raise SdkError("usage_error", provider="lu-luxse",
                       detail=f"{name} must be the numeric LuxSE id from the sitemap rows, got \"{v}\"")
    return s


def _slug_arg(slug):
    s = str(slug or "").strip()
    if not re.fullmatch(r"[A-Za-z0-9\-]+", s):
        raise SdkError("usage_error", provider="lu-luxse",
                       detail=(f"slug must be the upstream camelCase squeeze from "
                               f"lu_luxse_issuers rows (e.g. GoldmaSachIntBk), got \"{slug}\""))
    return s


def _check_window(offset, limit):
    """the slice walls, judged BEFORE any wire call — the isin filter's own fail-fast rule applied to
    offset/limit. Before 0.3.113 an invalid limit fetched the whole sitemap first and was refused
    only at the slice (the ISSUER page is ~1 MB per call)."""
    _int_arg(offset, "offset", 0, 10_000_000)
    _int_arg(limit, "limit", 1, 10_000)


def _slice(rows, offset, limit):
    off = _int_arg(offset, "offset", 0, 10_000_000)
    lim = _int_arg(limit, "limit", 1, 10_000)
    return rows[off:off + lim], off, lim


def _meta(r):
    return {"from_cache": r["from_cache"], "fetched_at": r["fetched_at"]}


def _observed_meta(note):
    """honest-404 meta: no response body, so the meta IS the observation
    (the nz_nzx law — observed_at the moment the miss was seen, never fabricated)."""
    from datetime import datetime, timezone
    return {"from_cache": False, "fetched_at": datetime.now(timezone.utc).isoformat(),
            "note": note}


# ---------------------------------------------------------------- sitemaps

def _parse_blocks(text, pattern):
    """one <url> block = one row: named loc-shape groups + verbatim url/lastmod/changefreq.
    A loc outside the family shape is skipped (the walk stays honest — the gb_lse law)."""
    rows = []
    for blk in _URL_BLOCK.findall(text or ""):
        loc_m = _LOC.search(blk)
        if not loc_m:
            continue
        m = pattern.search(loc_m.group(1))
        if not m:
            continue
        row = m.groupdict()
        row["url"] = loc_m.group(1)
        lm = _LASTMOD.search(blk)
        cf = _CHANGEFREQ.search(blk)
        if lm:
            row["lastmod"] = lm.group(1)
        if cf:
            row["changefreq"] = cf.group(1)
        rows.append(row)
    return rows


def _sitemap_rows(op_key, params, pattern, *, cache, no_cache, what):
    from ..transport import call_provider

    r = call_provider(provider, op_key, params, cache=cache, no_cache=no_cache)
    text = r["data"] if isinstance(r.get("data"), str) else ""
    rows = _parse_blocks(text, pattern)
    if not rows:
        # the www degrade-transient guard (the gb_lse law): re-ask once no-cache
        # before judging — an empty sitemap is a transient, never a coverage boundary
        r = call_provider(provider, op_key, params, cache=cache, no_cache=True)
        text = r["data"] if isinstance(r.get("data"), str) else ""
        rows = _parse_blocks(text, pattern)
    if not rows:
        raise SdkError("upstream_unavailable", provider="lu-luxse",
                       detail=(f"the {what} sitemap carries no matching <url> entries twice — "
                               "a transient degrade or a shape move; retry, then re-probe"))
    return rows, _meta(r)


def indices_raw(*, offset=0, limit=20, cache=None, no_cache=False):
    """→ {rows, total, offset, limit, params, _meta}; the LuxSE index
    enumeration — /sitemap/INDICE/0.xml, 43 index pages on probe day
    (loc shape /market-overview/luxse-index/{id}; no slug on this family).
    Rows carry url/lastmod/changefreq verbatim; the index *values* live on
    the pages themselves (quote data — out, the red line)."""
    _check_window(offset, limit)
    rows, meta = _sitemap_rows("sm_indices", {}, _PAT_INDICE,
                               cache=cache, no_cache=no_cache, what="INDICE")
    page, off, lim = _slice(rows, offset, limit)
    return {"rows": page, "total": len(rows), "offset": off, "limit": lim,
            "params": {}, "_meta": meta}


def issuers_raw(*, offset=0, limit=20, cache=None, no_cache=False):
    """→ {rows, total, offset, limit, params, _meta}; the issuer enumeration —
    /sitemap/ISSUER/0.xml answers the WHOLE book in one page (6,342 issuer
    pages, ~957 KB, on probe day; loc shape /issuer/{slug}/{id}). The slug is
    the upstream camelCase squeeze (GoldmaSachIntBk / BNPParibasIssu) — the
    pair (slug, issuer_id) is the key into lu_luxse_issuer_detail."""
    _check_window(offset, limit)
    rows, meta = _sitemap_rows("sm_issuers", {}, _PAT_ISSUER,
                               cache=cache, no_cache=no_cache, what="ISSUER")
    page, off, lim = _slice(rows, offset, limit)
    return {"rows": page, "total": len(rows), "offset": off, "limit": lim,
            "params": {}, "_meta": meta}


def programmes_raw(*, offset=0, limit=20, cache=None, no_cache=False):
    """→ {rows, total, offset, limit, params, _meta}; the debt-programme
    enumeration — /sitemap/PROGRAMME/0.xml, 2,020 programme pages on probe
    day (loc shape /programme/{slug}/{id}; slugs like Programme-Romania).
    Programmes group the bond securities (isRelatedTo on the security's
    ld+json card)."""
    _check_window(offset, limit)
    rows, meta = _sitemap_rows("sm_programmes", {}, _PAT_PROGRAMME,
                               cache=cache, no_cache=no_cache, what="PROGRAMME")
    page, off, lim = _slice(rows, offset, limit)
    return {"rows": page, "total": len(rows), "offset": off, "limit": lim,
            "params": {}, "_meta": meta}


def securities_raw(*, page=1, isin=None, offset=0, limit=20, cache=None,
                   no_cache=False):
    """→ {rows, total, page, offset, limit, params, _meta}; the security
    enumeration — /sitemap/SECURITY/{page-1}.xml, 16 pages x 20,000 locs +
    a 6,439-row tail = 306,439 securities on probe day (loc shape
    /security/{ISIN}/{id}, ISIN order). THE PAGE-N-IS-ZERO-BASED LAW:
    --page is 1-based and maps onto the 0-based sitemap segment; total is
    PER PAGE (the whole register needs 16 calls — the 20,000/page cap is
    upstream's; walking them all client-side would be ~38 MB per sweep).
    --isin exact-filters the fetched page locally (one page holds any
    single ISIN at most once)."""
    pg = _int_arg(page, "page", 1, _SEC_PAGES_CAP)
    want = _isin_arg(isin) if isin else None     # fail fast, before any wire call
    _check_window(offset, limit)
    rows, meta = _sitemap_rows("sm_securities", {"page": str(pg - 1)}, _PAT_SECURITY,
                               cache=cache, no_cache=no_cache,
                               what=f"SECURITY page {pg}")
    if want:
        rows = [x for x in rows if str(x.get("isin") or "").upper() == want]
    page_rows, off, lim = _slice(rows, offset, limit)
    return {"rows": page_rows, "total": len(rows), "page": pg,
            "offset": off, "limit": lim,
            "params": {"page": pg, "isin": isin}, "_meta": meta}


# ---------------------------------------------------------------- detail cards

def _graph_nodes(text):
    """the ld+json law: every embedded ld+json block's @graph, merged (probe
    day ONE luxse-structured-data block carries the whole card)."""
    nodes = []
    for blk in _LDJSON.findall(text or ""):
        try:
            doc = json.loads(blk)
        except ValueError:
            continue
        g = doc.get("@graph") if isinstance(doc, dict) else None
        if isinstance(g, list):
            nodes.extend(x for x in g if isinstance(x, dict))
    return nodes


def _node_ref(node):
    m = _NODE_ID.search(str(node.get("@id") or ""))
    return (m.group(1), m.group(2)) if m else (None, None)


def _identifier_value(node, property_id):
    for ident in (node.get("identifier") if isinstance(node.get("identifier"), list) else []):
        if str(ident.get("propertyID") or "") == property_id:
            return str(ident.get("value") or "")
    return None


def _issuer_card(node):
    addr = node.get("address") if isinstance(node.get("address"), dict) else None
    return {"issuer_id": _node_ref(node)[1],
            "name": node.get("name"),
            "lei_code": node.get("leiCode"),
            "country": (addr or {}).get("addressCountry"),
            "url": node.get("url"),
            "address": addr}


def security_detail_raw(*, isin, security_id, cache=None, no_cache=False):
    """→ {found, isin, security_id, security, issuers, programme, params,
    _meta}; the security's structured-data card. security = {name,
    luxse_security_id, isin, url, issuer_ids, programme_id} from the
    FinancialProduct node (identifier carries 'LuxSE security ID' + 'ISIN';
    provider[] refs the issuer nodes, isRelatedTo refs the programme).
    issuers = the resolved Organization cards (name/lei_code/country/url +
    verbatim PostalAddress — the LEI bridge). programme = the debt
    programme's name/id when the security rides one. An unknown pair
    answers honest 404 -> found=false; a 200 without the structured card
    is the same miss (never fabricated)."""
    from ..transport import call_provider

    i = _isin_arg(isin)
    s = _digits_arg(security_id, "security_id")
    try:
        r = call_provider(provider, "sec_page", {"isin": i, "sid": s},
                          cache=cache, no_cache=no_cache)
    except SdkError as e:
        if e.code != "upstream_not_found":
            raise
        return {"found": False, "isin": i, "security_id": s, "security": None,
                "issuers": [], "programme": None,
                "params": {"isin": i, "security_id": s},
                "_meta": _observed_meta("honest 404 — no security page for this ISIN/id pair")}
    text = r["data"] if isinstance(r.get("data"), str) else ""
    nodes = _graph_nodes(text)
    if not nodes:
        # the degrade-transient guard (the gb_lse law): re-ask once no-cache
        r = call_provider(provider, "sec_page", {"isin": i, "sid": s},
                          cache=cache, no_cache=True)
        text = r["data"] if isinstance(r.get("data"), str) else ""
        nodes = _graph_nodes(text)
    meta = _meta(r)
    prod = None
    for n in nodes:
        if n.get("@type") != "FinancialProduct":
            continue
        if _identifier_value(n, "ISIN") == i and \
                _identifier_value(n, "LuxSE security ID") == s:
            prod = n
            break
    if prod is None:
        return {"found": False, "isin": i, "security_id": s, "security": None,
                "issuers": [], "programme": None,
                "params": {"isin": i, "security_id": s},
                "_meta": {**meta, "note": "200 without the structured-data card — honest miss"}}
    by_id = {}
    for n in nodes:
        kind, nid = _node_ref(n)
        if kind and nid:
            by_id[f"{kind}-{nid}"] = n
    issuer_ids, issuers = [], []
    for ref in (prod.get("provider") if isinstance(prod.get("provider"), list) else []):
        key = str(ref.get("@id") or "").split("#", 1)[-1] \
            if isinstance(ref, dict) else ""
        node = by_id.get(key)
        if node is not None and node.get("@type") == "Organization":
            card = _issuer_card(node)
            issuer_ids.append(card["issuer_id"])
            issuers.append(card)
    prog_ref = prod.get("isRelatedTo")
    programme = None
    if isinstance(prog_ref, dict):
        node = by_id.get(str(prog_ref.get("@id") or "").split("#", 1)[-1])
        if node is not None:
            programme = {"programme_id": _node_ref(node)[1],
                         "name": node.get("name")}
    sec_url = prod.get("url")
    return {"found": True, "isin": i, "security_id": s,
            "security": {"luxse_security_id": s, "isin": i,
                         "name": prod.get("name"), "url": sec_url,
                         "issuer_ids": issuer_ids,
                         "programme_id": programme["programme_id"] if programme else None},
            "issuers": issuers, "programme": programme,
            "params": {"isin": i, "security_id": s}, "_meta": meta}


def issuer_detail_raw(*, slug, issuer_id, cache=None, no_cache=False):
    """→ {found, issuer_id, slug, issuer, params, _meta}; the issuer's
    structured-data card — Organization node with name / identifier
    ('LuxSE issuer ID') / leiCode / PostalAddress (addressCountry hoisted)
    / url. Both args come from the lu_luxse_issuers rows (the slug is the
    upstream camelCase squeeze — never re-derived). An unknown pair answers
    honest 404 -> found=false, never fabricated."""
    from ..transport import call_provider

    sl = _slug_arg(slug)
    s = _digits_arg(issuer_id, "issuer_id")
    try:
        r = call_provider(provider, "iss_page", {"slug": sl, "iid": s},
                          cache=cache, no_cache=no_cache)
    except SdkError as e:
        if e.code != "upstream_not_found":
            raise
        return {"found": False, "issuer_id": s, "slug": sl, "issuer": None,
                "params": {"slug": sl, "issuer_id": s},
                "_meta": _observed_meta("honest 404 — no issuer page for this slug/id pair")}
    text = r["data"] if isinstance(r.get("data"), str) else ""
    nodes = _graph_nodes(text)
    if not nodes:
        # the degrade-transient guard (the gb_lse law)
        r = call_provider(provider, "iss_page", {"slug": sl, "iid": s},
                          cache=cache, no_cache=True)
        text = r["data"] if isinstance(r.get("data"), str) else ""
        nodes = _graph_nodes(text)
    meta = _meta(r)
    node = None
    for n in nodes:
        kind, nid = _node_ref(n)
        if kind == "issuer" and nid == s and n.get("@type") == "Organization":
            node = n
            break
    if node is None:
        return {"found": False, "issuer_id": s, "slug": sl, "issuer": None,
                "params": {"slug": sl, "issuer_id": s},
                "_meta": {**meta, "note": "200 without the structured-data card — honest miss"}}
    return {"found": True, "issuer_id": s, "slug": sl,
            "issuer": _issuer_card(node),
            "params": {"slug": sl, "issuer_id": s}, "_meta": meta}

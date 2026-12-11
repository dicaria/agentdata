"""de_eqs — EQS Group disclosure wire (www.eqs-news.com; 0.3.79 batch E22).

2026-11-27 probed laws (tmp/probe-e22/, 8 live calls all green with the
SDK's own UA; research volume company/de-eqs-disclosure-wire.md; harvest
census r542 watch1123 2026-11-23, SDK re-probe 2026-11-27):

  - THE ROBOTS STANCE: ~128 named AI-bot User-agent groups are Disallow:/
    (ClaudeBot/GPTBot/…); the wildcard group is `User-agent: *` with
    `Allow: /` and 11 banned paths (/wp/, /wp-admin/, /wp-json/, /?s=,
    /search/, …). The SDK's polite UA (agentdata/<ver>) is NOT a named bot
    -> the wildcard Allow governs (verified live with exactly the UA the
    SDK ships). NEVER masquerade as one of the named bot UAs, NEVER touch
    the banned paths, NEVER the admin-ajax POST family (40 registered
    actions — policy-banned), NEVER the charts gateway (Bearer-tokened) or
    the tenant static keys (keyless-only law).
  - THE SEARCH-SURFACE LAW: /search-results/?searchword={q}&searchtype=
    {all|news|company|events} is the allowed query door (NOT /?s= or
    /search/ — both robots-banned). searchtype is a closed 4-value set and
    a wrong value silently degrades to "all" upstream, so it is validated
    locally before the request. Pagination is a plain GET
    /search-results/page/{N}/ (allowed; NOT the company feed's deeper
    pages — see the feed window law).
  - THE ITEM-ANCHOR LAW: every result row is an <a data-api-type="news">
    anchor carrying data-news-url (absolute article URL), data-news-item
    (news UUID), data-news-uuid (company UUID), data-news-isin and
    data-news-languages, with inner columns search-news-grid__date /
    label--news-type / search-news-grid__company / search-news-grid__
    headline. THE NOISIN SENTINEL LAW: rows without an ISIN carry
    data-news-isin="noisin{n}" — normalized to null, never surfaced as an
    ISIN.
  - THE JOIN LAW: a searchword that IS an ISIN or WKN resolves directly
    (DE0007164600 -> sap-se / 5b70fd47-… on probe day); the company-links
    section of an all/company search carries absolute
    /company/{slug}/news/{company-uuid} hrefs — slug + company UUID, both
    needed by company_feed. A searchtype=news page carries NO company
    links (by design). THE MISS LAW: a no-hit search answers 200 with zero
    rows — honest empty, never an error.
  - THE ARTICLE SLICE LAW: the server-rendered article is ~320KB; the body
    is the [news-details__content div -> first data-news-sidebar) slice
    (~180KB HTML; the nwr.eqs-cockpit.com tracking pixel closes it; the
    sidebar marker sits INSIDE an opening tag, so the slice is truncated at
    its last unterminated "<"). The body is TABLE-HEAVY: a transaction-in-
    own-shares note parses to ONE clean paragraph plus SIX tables (a
    47-row EUR and an 18-row GBP transaction ledger, an issuer card with
    LEI, an ISIN card; the raw slice's 9 <table>/89 <tr> include layout
    shells) — so the projection splits the slice into paragraphs (text
    outside tables) + tables (cell-cleaned row lists; the ledger rides as
    data, not as flattened text). The meta line (news-details__meta--
    details) is "Category | 23 November 2026 08:00"; the h1 carries the
    company link (href with slug + company UUID, span with the display
    name) for the feed join. Path form /news/{category}/{slug}/
    {news_uuid}_en; the archive runs 26 years deep (2000-12-18 floor).
  - THE FEED WINDOW LAW: company_feed and latest answer a server-rendered
    30-item window (data-page-limit=30); deeper pages load via the
    admin-ajax POST family (policy-banned) — the window is the whole SDK
    surface; deep sweeps are harvest-side jobs at the polite tier.

Politeness 1 rps. TTLs: search 1h, article 1d (published disclosures are
stable), company feed 1h, latest 10min.
"""
import html
import json
import re

from ..errors import SdkError

provider = {
    "id": "de-eqs",
    "baseUrl": "https://www.eqs-news.com",
    "rate": {"rps": 1.0, "burst": 1},
    "ops": {
        "search":       {"path": "/search-results/", "accept": "text",
                         "idempotent": True, "timeout": 90.0},
        "search_page":  {"path": "/search-results/page/{page}/", "accept": "text",
                         "idempotent": True, "timeout": 90.0},
        "article":      {"path": "/news/{cat}/{slug}/{uuid}", "accept": "text",
                         "idempotent": True, "timeout": 90.0},
        "company_feed": {"path": "/company/{slug}/news/{uuid}", "accept": "text",
                         "idempotent": True, "timeout": 90.0},
        "latest":       {"path": "/", "accept": "text",
                         "idempotent": True, "timeout": 90.0},
    },
    "ttl": {"search": 3600, "search_page": 3600, "article": 86400,
            "company_feed": 3600, "latest": 600},
}

SEARCHTYPES = ("all", "news", "company", "events")

_ANCHOR_RE = re.compile(r'<a\b[^>]*\bdata-api-type="news"[^>]*>(.*?)</a>', re.S)
_LABEL_RE = re.compile(r'<label\b[^>]*label--news-type[^>]*>(.*?)</label>', re.S)
_LANGS_RE = re.compile(r"data-news-languages='([^']*)'")
_TABLE_RE = re.compile(r"<table\b.*?</table>", re.S)
_ROW_RE = re.compile(r"<tr\b[^>]*>(.*?)</tr>", re.S)
_CELL_RE = re.compile(r"<t[hd]\b[^>]*>(.*?)</t[hd]>", re.S)
_COMPANY_LINK_RE = re.compile(
    r'href="(?:https?://www\.eqs-news\.com)?/company/([^/"]+)/news/([0-9a-fA-F-]{36})"'
    r'[^>]*>(.*?)</a>', re.S)
_PAGE_RE = re.compile(r'/search-results/page/(\d+)/')
_PAGE_LIMIT_RE = re.compile(r'data-page-limit="(\d+)"')
_TITLE_RE = re.compile(r'<h1\b[^>]*news-details__title[^>]*>(.*?)</h1>', re.S)
_COMPANY_ANCHOR_RE = re.compile(r'<a\b[^>]*news-details__company-link[^>]*>', re.S)
_COMPANY_NAME_RE = re.compile(
    r'<span\b[^>]*news-details__company-name[^>]*>(.*?)</span>', re.S)
_META_LINE_RE = re.compile(
    r'<p\b[^>]*news-details__meta--details[^>]*>(.*?)</p>', re.S)
_CONTENT_RE = re.compile(r'<div\b[^>]*news-details__content[^>]*>', re.S)
_ARTICLE_URL_RE = re.compile(
    r'https?://www\.eqs-news\.com/news/([^/\s]+)/([^/\s]+)/([0-9a-fA-F-]{36})'
    r'(?:_[a-z]{2})?/?$')
_TAG_RE = re.compile(r"<[^>]+>")


def _call(op, params, cache=None, no_cache=False):
    from ..transport import call_provider
    return call_provider(provider, op, params, cache=cache, no_cache=no_cache)


def _meta(r):
    return {"from_cache": r["from_cache"], "fetched_at": r["fetched_at"]}


def _clean(s):
    """inner HTML -> text: strip tags, unescape entities, collapse."""
    return " ".join(html.unescape(_TAG_RE.sub(" ", str(s or ""))).split()) or None


def _attr(tag, name):
    """one double-quoted attribute value off an open tag, entity-unescaped."""
    m = re.search(r'\b%s="([^"]*)"' % re.escape(name), tag)
    return html.unescape(m.group(1)) if m else None


def _isin_attr(v):
    """THE NOISIN SENTINEL LAW: data-news-isin="noisin{n}" means NO isin."""
    if v and not str(v).lower().startswith("noisin"):
        return str(v)
    return None


def _div_text(block, marker):
    """the text of the first div whose class carries `marker` (the item's
    inner columns are flat text cells; the date cell nests one div — the
    non-greedy stop lands on the inner </div> either way)."""
    m = re.search(r'<div\b[^>]*%s[^>]*>(.*?)</div>' % re.escape(marker),
                  block, re.S)
    return _clean(m.group(1)) if m else None


def _label_text(block):
    """the type cell is a <label class="label label--news-type"> element —
    the one inner column that is not a div."""
    m = _LABEL_RE.search(block)
    return _clean(m.group(1)) if m else None


def _parse_items(body):
    """THE ITEM-ANCHOR LAW, realized: every <a data-api-type="news"> anchor
    -> one row {url, news_uuid, company_uuid, isin, languages, date,
    category, company_name, headline}. Pure function (fixture-tested)."""
    rows = []
    for m in _ANCHOR_RE.finditer(body):
        tag = m.group(0)
        open_tag = tag[:tag.index(">") + 1]
        inner = m.group(1)
        url = _attr(open_tag, "data-news-url") or _attr(open_tag, "href")
        langs = None
        lm = _LANGS_RE.search(open_tag)
        if lm:
            try:
                langs = sorted(json.loads(lm.group(1)).values())
            except (ValueError, AttributeError):
                langs = None
        rows.append({
            "url": url,
            "news_uuid": _attr(open_tag, "data-news-item"),
            "company_uuid": _attr(open_tag, "data-news-uuid"),
            "isin": _isin_attr(_attr(open_tag, "data-news-isin")),
            "languages": langs,
            "date": _div_text(inner, "search-news-grid__date"),
            "category": _label_text(inner),
            "company_name": _div_text(inner, "search-news-grid__company"),
            "headline": _div_text(inner, "search-news-grid__headline"),
        })
    return rows


def _parse_companies(body):
    """the company-links section -> [{slug, company_uuid, name}] deduped by
    uuid (THE JOIN LAW: slug + UUID are the company_feed coordinates; a
    searchtype=news page carries none by design)."""
    out, seen = [], set()
    for m in _COMPANY_LINK_RE.finditer(body):
        slug, uuid, inner = m.group(1), m.group(2), m.group(3)
        if uuid in seen:
            continue
        seen.add(uuid)
        out.append({"slug": slug, "company_uuid": uuid, "name": _clean(inner)})
    return out


def _has_next_page(body, page):
    """the pagination anchors are plain GETs to /search-results/page/{N}/
    (both prev and next ride the same section) — a next page exists iff
    some anchored N is greater than the current page."""
    return any(int(n) > page for n in _PAGE_RE.findall(body))


def _page_limit(body):
    m = _PAGE_LIMIT_RE.search(body)
    return int(m.group(1)) if m else None


def _get(op, params, cache, no_cache, what):
    """accept=text round trip -> (html-body-str, meta); a drifted page
    (empty body) is judged here, not blamed on a WAF."""
    r = _call(op, params, cache=cache, no_cache=no_cache)
    body = r.get("data")
    if not isinstance(body, str) or not body.strip():
        raise SdkError("upstream_unavailable", provider="de-eqs",
                       detail=(f"the {what} page came back empty — the server-rendered "
                               "shape may have moved; re-probe (tmp/probe-e22/)"))
    return body, _meta(r)


def search(*, q, searchtype="all", page=1, cache=None, no_cache=False):
    """→ {q, searchtype, page, rows, companies, has_next_page, params,
    _meta}; the disclosure search over /search-results/ (THE SEARCH-SURFACE
    LAW: searchtype is a closed 4-value set, validated locally — upstream
    silently degrades wrong values to "all"). rows follow THE ITEM-ANCHOR
    LAW; companies is the join section (empty on searchtype=news). THE
    MISS LAW: zero hits is an honest empty result. Page 1 rides
    /search-results/, pages 2..N the plain GET /search-results/page/{N}/
    form."""
    query = str(q or "").strip()
    if not query or len(query) > 80:
        raise SdkError("usage_error", provider="de-eqs",
                       detail=f"q must be 1..80 chars (ISIN/WKN/name/word), got {q!r}")
    st = str(searchtype or "").strip().lower()
    if st not in SEARCHTYPES:
        raise SdkError("usage_error", provider="de-eqs",
                       detail=(f"searchtype must be one of {SEARCHTYPES} (a wrong value "
                               f"degrades to 'all' upstream), got {searchtype!r}"))
    try:
        pg = int(page)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="de-eqs",
                       detail=f"page must be an integer, got {page!r}")
    if not 1 <= pg <= 500:
        raise SdkError("usage_error", provider="de-eqs",
                       detail=f"page must be 1..500, got {pg}")
    params = {"searchword": query, "searchtype": st}
    if pg == 1:
        body, meta = _get("search", params, cache, no_cache, "search page 1")
    else:
        body, meta = _get("search_page", dict(params, page=pg), cache, no_cache,
                          f"search page {pg}")
    return {"q": query, "searchtype": st, "page": pg,
            "rows": _parse_items(body), "companies": _parse_companies(body),
            "has_next_page": _has_next_page(body, pg),
            "params": dict(params, page=pg), "_meta": meta}


def article(*, url=None, category=None, slug=None, news_uuid=None,
            cache=None, no_cache=False):
    """→ {url, category, published, title, company:{slug,uuid,name}, isins,
    paragraphs, tables, text, params, _meta}; one server-rendered
    disclosure article. Pass --url (verbatim from a search row) OR
    --category/--slug/--uuid (the three path segments — the face appends
    the _en language suffix). THE ARTICLE SLICE LAW: body = [news-details_
    _content -> data-news-sidebar), split into paragraphs + ledger tables
    (the body is table-heavy — a transaction note parses to one clean
    paragraph plus six tables incl. a 47-row EUR and an 18-row GBP ledger);
    the h1 company link carries the company_feed coordinates; the meta
    line is "Category | 23 November 2026 08:00" (kept verbatim-ish:
    category + published strings)."""
    if url:
        m = _ARTICLE_URL_RE.fullmatch(str(url).strip())
        if not m:
            raise SdkError("usage_error", provider="de-eqs",
                           detail=("url must be an eqs-news.com article URL "
                                   "(/news/{category}/{slug}/{uuid}_en form — verbatim "
                                   f"from a search row's url field), got {url!r}"))
        cat, slg, uid = m.group(1), m.group(2), m.group(3)
    else:
        cat = str(category or "").strip()
        slg = str(slug or "").strip()
        uid = str(news_uuid or "").strip()
        if not (cat and slg and uid) or "/" in cat + slg or "{" in cat + slg:
            raise SdkError("usage_error", provider="de-eqs",
                           detail=("either url or all of category/slug/news_uuid are "
                                   "required (path segments without slashes), got "
                                   f"{category!r}/{slug!r}/{news_uuid!r}"))
        if not re.fullmatch(r"[0-9a-fA-F-]{36}", uid):
            raise SdkError("usage_error", provider="de-eqs",
                           detail=f"news_uuid must be the 36-char news UUID, got {uid!r}")
    params = {"cat": cat, "slug": slg, "uuid": f"{uid}_en"}
    body, meta = _get("article", params, cache, no_cache, "article")
    title, comp_link, comp_name = None, None, None
    tm = _TITLE_RE.search(body)
    if tm:
        h1 = tm.group(1)
        am = _COMPANY_ANCHOR_RE.search(h1)
        if am:
            href = _attr(am.group(0), "href")
            cm = re.search(r"/company/([^/\"]+)/news/([0-9a-fA-F-]{36})", href or "")
            if cm:
                comp_link = {"slug": cm.group(1), "uuid": cm.group(2)}
            nm = _COMPANY_NAME_RE.search(h1)
            comp_name = _clean(nm.group(1)) if nm else None
        title = _clean(re.sub(r"<a\b.*?</a>", " ", h1, flags=re.S).replace("<br/>", " ")
                       .replace("<br>", " "))
    category_label = published = None
    mm = _META_LINE_RE.search(body)
    if mm:
        parts = _clean(mm.group(1)).split(" | ", 1)
        if parts:
            category_label = parts[0]
            if len(parts) > 1:
                published = parts[1]
    cm = _CONTENT_RE.search(body)
    if not cm:
        raise SdkError("upstream_unavailable", provider="de-eqs",
                       detail=("the article page carries no news-details__content div — "
                               "the slice anchors may have moved; re-probe "
                               "(tmp/probe-e22/)"))
    start = cm.end()
    term = len(body)
    for marker in ("data-news-sidebar", "<footer"):
        pos = body.find(marker, start)
        if pos >= 0:
            term = min(term, pos)
    raw_html = body[start:term]
    # the sidebar marker sits INSIDE an opening tag — cut the trailing
    # unterminated "<" so no half-tag leaks into the text
    cut = raw_html.rfind("<")
    if cut > raw_html.rfind(">"):
        raw_html = raw_html[:cut]
    # TABLE-HEAVY LAW: the disclosure body is paragraphs + ledger tables;
    # tables ride as cell-cleaned row lists, the text flow excludes them
    tables = []
    for tm in _TABLE_RE.finditer(raw_html):
        rows = []
        for rm in _ROW_RE.finditer(tm.group(0)):
            cells = [c for c in (_clean(x.group(1))
                                 for x in _CELL_RE.finditer(rm.group(1))) if c]
            if cells:
                rows.append(cells)
        if rows:
            tables.append(rows)
    paragraphs = [t for t in (_clean(p) for p in
                              _TABLE_RE.sub("", raw_html).split("</p>")) if t]
    isins, seen = [], set()
    for im in re.finditer(r'data-news-isin="([^"]*)"', body):
        v = _isin_attr(html.unescape(im.group(1)))
        if v and v not in seen:
            seen.add(v)
            isins.append(v)
    canonical = None
    lm = re.search(r'<link rel="canonical"[^>]*>', body)
    if lm:
        canonical = _attr(lm.group(0), "href")
    out = {"url": canonical or f"https://www.eqs-news.com/news/{cat}/{slg}/{uid}_en",
           "category": category_label, "published": published, "title": title,
           "company": (dict(comp_link, name=comp_name)
                       if comp_link else {"slug": slg, "uuid": None, "name": comp_name}),
           "isins": isins, "paragraphs": paragraphs, "tables": tables,
           "text": "\n".join(paragraphs), "params": params, "_meta": meta}
    return out


def company_feed(*, slug, company_uuid, cache=None, no_cache=False):
    """→ {slug, company_uuid, rows, count, page_limit, window_note, params,
    _meta}; one issuer's disclosure feed, page 1 window. THE FEED WINDOW
    LAW: a server-rendered 30-item window (data-page-limit=30) and NOTHING
    deeper — deeper pages load via the policy-banned admin-ajax family;
    sweep over time instead. Coordinates come from THE JOIN LAW (search
    companies section or an article page's h1 company link)."""
    slg = str(slug or "").strip()
    uid = str(company_uuid or "").strip()
    if not slg or "/" in slg or "{" in slg:
        raise SdkError("usage_error", provider="de-eqs",
                       detail=f"slug must be the company path segment, got {slug!r}")
    if not re.fullmatch(r"[0-9a-fA-F-]{36}", uid):
        raise SdkError("usage_error", provider="de-eqs",
                       detail=(f"company_uuid must be the 36-char company UUID (from the "
                               f"search join or an article's company link), got {company_uuid!r}"))
    params = {"slug": slg, "uuid": uid}
    body, meta = _get("company_feed", params, cache, no_cache, "company feed")
    rows = _parse_items(body)
    return {"slug": slg, "company_uuid": uid, "rows": rows, "count": len(rows),
            "page_limit": _page_limit(body),
            "window_note": ("server-rendered 30-item window, page 1 only — deeper "
                            "pages ride the policy-banned admin-ajax family; sweep "
                            "over time instead"),
            "params": params, "_meta": meta}


def latest(cache=None, no_cache=False):
    """→ {rows, count, page_limit, params, _meta}; the home-page disclosure
    flow — the newest 30 items across the six categories (corporate /
    ad-hoc §15 WpHG / voting-rights §40 / directors-dealings §138 /
    uk-regulatory / other-CMI). Same 30-item window law as company_feed;
    the daily sweep is the archival duty."""
    body, meta = _get("latest", {}, cache, no_cache, "home feed")
    rows = _parse_items(body)
    return {"rows": rows, "count": len(rows), "page_limit": _page_limit(body),
            "params": {}, "_meta": meta}

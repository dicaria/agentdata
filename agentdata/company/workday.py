"""workday — Workday tenant career sites: which sites a tenant's robots.txt opens to crawlers, and the
job postings of exactly those sites (keyless).

company faces (0.3.121 = batch E55; the ATS hiring-footprint family beside greenhouse / lever / ashby —
jurisdiction GLOBAL, naming §三.3: offices span the world, the country is a data dimension).

`workday_sites --tenant toyota.wd503`
`workday_jobs --tenant capitalone.wd12 --q engineer --limit 20 --offset 0`
`workday_job --tenant capitalone.wd12 --path /job/Plano-TX/Associate--Tech-Operations---Knowledge-Management_R1008137-1`

A Workday tenant is <name>.wd<N>.myworkdayjobs.com and hosts several career SITES (Workday's own
tenant: Workday / Workday_Early_Career / Workday_Executive_Site / Workday_Jobs). The tenant publishes
one crawler rule per site in its robots.txt. There is no central directory of tenants — the caller
reads the triple off the employer's own careers page (the greenhouse board-token convention).

THE SITE-ALLOW LAW (the compliance core; four tenants read 2026-12-23/24): every call reads the
tenant's robots.txt FIRST and the face serves only a site carrying an explicit `Allow: /<Site>/`
under `User-agent: *`. Refused LOCALLY — no job request leaves the machine — are: a site the tenant
Disallows (Toyota: TMNA_Professional / TMNA_College / NAMC), a site named nowhere in the file, and
every tenant whose robots.txt cannot be read (some tenants answer a Cloudflare challenge, 429 with
cf-mitigated: challenge — thermofisher.wd5 measured — and a challenge is never solved or bypassed;
an unknown tenant name answers the same 429, so "not a tenant" and "challenged" are indistinguishable
here and both go unserved).
The rule template is uniform across the four tenants read: Sitemap lines for the open sites,
`User-agent: *`, one Allow per open site, one Disallow per closed site, and always
`Disallow: /refreshFacet/`. The letter of robots disallows only /refreshFacet/ — the CXS path
/wday/cxs/... is named nowhere; the face applies the site-level Allow/Disallow to that channel too,
on purpose: the tenant's per-site indexing switch is the operator's evident intent, and refusing is
the side that cannot err.

THE ACCEPT-NEGOTIATION LAW: robots.txt is text/plain and Workday answers 406 HTTP_406 to any client
whose Accept does not admit text/plain — UA-independent (a browser UA with Accept: application/json
406s; the default SDK UA with Accept: text/plain is admitted). It is content negotiation, not a
fingerprint gate: nothing is declared beyond the honest Accept. The same default SDK UA is admitted
on the CXS door (the 2026-12-10 note that called the front door's 406 a fingerprint wall is
corrected here).

THE TENANT-SPLIT LAW: the data-centre suffix rides the HOST only —
POST https://<name>.wd<N>.myworkdayjobs.com/wday/cxs/<name>/<Site>/jobs. The suffix in the path is
422 HTTP_422 ('no such tenant on this data centre', measured 2026-12-24).

THE LIMIT-20 LAW: CXS takes limit 1-20 and answers 400 HTTP_400 to anything larger (21 / 50 / 100
measured — and three 400s in a row open the circuit breaker), so the face validates locally and
pages with offset; the same response carries `total`, so paging stops honestly.

THE TWO-DATE LAW: the list row's posted_on is human-relative text ('Posted Today'), while the detail
carries start_date as an ISO date (2026-12-23) — the detail is where the real posting date lives.

CXS is the JSON door behind the career-site page itself (not a documented public API); the postings
are the employer's own published content. Licence: no licence statement found (the ATS precedent —
greenhouse and lever carry none either).
"""
import gzip
import re
from urllib.parse import quote, unquote

from ..errors import SdkError

_ROBOTS_HEADERS = {"Accept": "text/plain"}        # THE ACCEPT-NEGOTIATION LAW
_TENANT_RE = re.compile(r"^([a-z0-9][a-z0-9_-]{0,80})\.(wd\d{1,3})$")
_HOST_SUFFIX = ".myworkdayjobs.com"
_LIMIT_CAP = 20
_FIELD = re.compile(r"^([A-Za-z-]+)\s*:\s*(.*)$")
_SITEMAP_RE = re.compile(r"^https?://([^/]+)/([^/]+)/", re.I)
# the platform's own facet-refresh endpoint: `Disallow: /refreshFacet/` stands in every tenant read — it is
# a Workday rule, never a career site
_PLATFORM_PATHS = {"/refreshFacet/"}

provider = {
    "id": "workday",
    # extension-10 absolute-URL ops: the host is the caller's tenant (name.wdN.myworkdayjobs.com). The
    # baseUrl is never called — it is the cache-key scope and names the host-layer bucket, so every
    # tenant host shares ONE polite budget.
    "baseUrl": "https://myworkdayjobs.com",
    "rate": {"rps": 0.5, "burst": 2},
    "ops": {
        # accept:'bytes' (ext 9) — the lossless channel: the edge gzips robots.txt WITHOUT declaring
        # Content-Encoding when a client asks for gzip (the transport's ext-13 decode keys on that
        # header), so the magic bytes are judged here. urllib itself asks identity and gets plain text.
        "robots": {"path": "{robots_url}", "accept": "bytes", "notFound": [404], "ttl": 6 * 3600,
                   "timeout": 30.0, "retries": 1, "headers": _ROBOTS_HEADERS},
        "jobs": {"path": "{jobs_url}", "method": "POST", "idempotent": True, "ttl": 3600, "timeout": 40.0},
        "job": {"path": "{job_url}", "notFound": [404], "ttl": 6 * 3600, "timeout": 40.0},
    },
    "ttl": {},
}


def _tenant_parts(tenant):
    """-> (tenant id, name, host). Accepts the tenant id (capitalone.wd12) or the pasted host."""
    t = str(tenant or "").strip().lower().rstrip("/")
    if t.endswith(_HOST_SUFFIX):
        t = t[: -len(_HOST_SUFFIX)]
    m = _TENANT_RE.match(t)
    if not m:
        raise SdkError("usage_error", provider="workday",
                       detail=f"tenant takes a Workday tenant id <name>.wd<N> — the host of the employer's "
                              f"career site (capitalone.wd12 for capitalone.wd12.myworkdayjobs.com), got {tenant!r}")
    return t, m.group(1), t + _HOST_SUFFIX


def _site_name(site):
    s = unquote(str(site or "").strip())
    if not s or len(s) > 120 or ".." in s or any(c in "/\\?#" or ord(c) < 32 for c in s):
        raise SdkError("usage_error", provider="workday",
                       detail=f"site takes one career-site name of the tenant (e.g. Capital_One), got {site!r}")
    return s


def _matcher(value):
    """One robots path value -> (regex over the site path, decoded rule path). `*` is the wildcard and a
    trailing `$` the end anchor (RFC 9309); a %2A stays a literal asterisk."""
    anchor = value.endswith("$")
    body = value[:-1] if anchor else value
    pat = ".*".join(re.escape(unquote(part)) for part in body.split("*"))
    return re.compile("^" + pat + ("$" if anchor else "")), unquote(body)


def _parse_robots(text):
    """RFC 9309 line parse. -> ([(kind, value)] of the `User-agent: *` groups only, [sitemap URLs])."""
    groups, agents, rules, last, sitemaps = [], [], [], None, []
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        m = _FIELD.match(line) if line else None
        if not m:
            continue
        field, value = m.group(1).lower(), m.group(2).strip()
        if field == "user-agent":
            if last == "rule":                       # a new group begins after a rule line
                groups.append((agents, rules))
                agents, rules = [], []
            agents.append(value.lower())
            last = "agent"
        elif field in ("allow", "disallow") and value:
            rules.append((field, value))             # an empty Disallow allows everything: no rule
            last = "rule"
        elif field == "sitemap":
            sitemaps.append(value)
    groups.append((agents, rules))
    star = [(k, v) for a, rs in groups if any(x == "*" for x in a) for k, v in rs]
    return star, sitemaps


def _decide(compiled, site):
    """The most specific rule matching a page INSIDE the site decides, and a Disallow as long as the best
    Allow wins (an explicit site-level Disallow is never overridden). -> (allowed, deciding rule or None).
    The target is a page under /<site>/, not the site root: `Allow: /A/$` opens the root URL alone and
    does not open the site's job pages, so it opens nothing here."""
    target = f"/{site}/probe"
    hits = [(len(path), k, v) for k, v, rx, path in compiled if path and rx.match(target)]
    if not hits:
        return False, None
    best = max(n for n, _, _ in hits)
    kind, value = next((k, v) for n, k, v in hits if n == best)
    allowed = all(k == "allow" for n, k, _ in hits if n == best)
    return allowed, f"{'Allow' if kind == 'allow' else 'Disallow'}: {value}"


def _robots(host, cache, no_cache):
    """THE SITE-ALLOW LAW, step one: read the tenant's robots.txt. -> (transport envelope, text). An
    unreadable file is never treated as an open one — the error says so and no job request follows."""
    from ..transport import call_provider

    url = f"https://{host}/robots.txt"
    try:
        r = call_provider(provider, "robots", {"robots_url": url}, cache=cache, no_cache=no_cache)
    except SdkError as e:
        if e.code == "upstream_not_found":
            raise SdkError("upstream_not_found", provider="workday", status=e.status,
                           detail=f"no robots.txt at {url} — not a Workday tenant host, or it publishes "
                                  f"none; nothing is served") from None
        if e.code in ("upstream_rate_limited", "upstream_unavailable"):
            # the transport carries no status once the 429 retries are spent — read it back off the detail
            m = re.search(r"Upstream (\d{3})", str(e.detail or ""))
            status = e.status or (m.group(1) if m else None)
            raise SdkError(e.code, provider="workday", status=e.status,
                           detail=(f"robots.txt of {host} is unreadable (HTTP {status or 'no answer'}) — the "
                                   f"tenant may not exist, or it answers automated clients a challenge; the "
                                   f"site-allow gate cannot run either way, so no job request was sent "
                                   f"(a challenge is never solved or bypassed)")) from None
        raise
    body = r["data"]
    if isinstance(body, str):
        body = body.encode("latin-1")                # the ext-9 bytes channel hands over a lossless latin-1 string
    if body[:2] == b"\x1f\x8b":
        body = gzip.decompress(body)
    return r, body.decode("utf-8", "replace")


def _read_sites(host, cache, no_cache):
    """-> (transport envelope, compiled rules, verdicts {site: (allowed, rule)}, sitemaps {site: url})."""
    r, text = _robots(host, cache, no_cache)
    rules, sitemap_urls = _parse_robots(text)
    compiled = [(k, v) + _matcher(v) for k, v in rules]
    verdict = {}
    for kind, value, _, path in compiled:
        seg = path.strip("/")
        if seg and "/" not in seg and "*" not in value and not value.endswith("$") \
                and path not in _PLATFORM_PATHS:    # a clean single path segment = a site-level rule
            verdict.setdefault(seg, _decide(compiled, seg))
    sitemaps = {}
    for u in sitemap_urls:                          # a sitemap names a site too (it may carry no Allow rule)
        m = _SITEMAP_RE.match(u.strip())
        if m and m.group(1).lower() == host and m.group(2):
            seg = unquote(m.group(2))
            verdict.setdefault(seg, _decide(compiled, seg))
            sitemaps[seg] = u.strip()
    return r, compiled, verdict, sitemaps


def _gate(tenant, site, cache, no_cache):
    """THE SITE-ALLOW LAW, step two: resolve the site and refuse locally whatever robots does not Allow.
    -> (transport envelope of the robots read, tenant id, name, host, chosen site, its Allow rule)."""
    tid, name, host = _tenant_parts(tenant)
    r, _, verdict, _ = _read_sites(host, cache, no_cache)
    allowed = sorted(s for s, (ok, _) in verdict.items() if ok)
    if site is None or (isinstance(site, str) and not site.strip()):
        if len(allowed) == 1:
            chosen = allowed[0]
        elif not allowed:
            raise SdkError("usage_error", provider="workday",
                           detail=f"{tid}'s robots.txt Allows no career site — nothing is served")
        else:
            raise SdkError("usage_error", provider="workday",
                           detail=f"site is required: {tid}'s robots.txt Allows {len(allowed)} sites "
                                  f"({', '.join(allowed)}) — name one (workday_sites lists them with their rules)")
    else:
        chosen = _site_name(site)
        if chosen not in allowed:
            rule = (verdict.get(chosen) or (False, None))[1]
            if rule and rule.startswith("Disallow"):
                raise SdkError("usage_error", provider="workday",
                               detail=f"site {chosen!r} is Disallowed in {tid}'s robots.txt ({rule}) — the "
                                      f"tenant's crawler policy; no request is sent for it. Sites the tenant "
                                      f"Allows: {', '.join(allowed) or 'none'}")
            raise SdkError("usage_error", provider="workday",
                           detail=f"site {chosen!r} carries no Allow rule in {tid}'s robots.txt — refused "
                                  f"locally (the site-allow law). Sites the tenant Allows: "
                                  f"{', '.join(allowed) or 'none'}")
    return r, tid, name, host, chosen, verdict[chosen][1]


def sites_raw(tenant, *, cache=None, no_cache=False) -> dict:
    """-> {tenant, host, robots_url, sites[], allowed[], other_rules[], params, _meta}. THE SITE-ALLOW LAW
    as a face: reads the tenant's robots.txt only — never a job request — and lists every site named
    in it with its deciding rule (Allow / Disallow / no rule) and the sitemap the tenant publishes
    for it. The step before workday_jobs."""
    tid, _, host = _tenant_parts(tenant)
    r, compiled, verdict, sitemaps = _read_sites(host, cache, no_cache)
    sites = [{"site": s, "allowed": verdict[s][0], "rule": verdict[s][1], "sitemap": sitemaps.get(s)}
             for s in sorted(verdict)]
    other = [f"{'Allow' if k == 'allow' else 'Disallow'}: {v}" for k, v, _, path in compiled
             if not path.strip("/") or "/" in path.strip("/") or "*" in v or v.endswith("$")
             or path in _PLATFORM_PATHS]
    return {"tenant": tid, "host": host, "robots_url": f"https://{host}/robots.txt",
            "sites": sites, "allowed": [s["site"] for s in sites if s["allowed"]], "other_rules": other,
            "params": {"tenant": tid}, "_meta": r}


_CAMEL = re.compile(r"(?<=[a-z0-9])(?=[A-Z])")      # facetParameter -> facet_parameter


def _snake(name):
    """camelCase AND punctuation fold to lower snake case (timeType -> time_type, "1 YEAR" -> 1_year)."""
    s = _CAMEL.sub("_", str(name))
    return re.sub(r"[^A-Za-z0-9]+", "_", s).strip("_").lower() or "col"


def _snake_tree(x):
    """Upstream-shaped JSON (facets) with the keys folded to lower snake case; values verbatim."""
    if isinstance(x, dict):
        return {_snake(k): _snake_tree(v) for k, v in x.items()}
    if isinstance(x, list):
        return [_snake_tree(v) for v in x]
    return x


def jobs_raw(tenant, *, site=None, q=None, facet=None, limit=20, offset=0, cache=None, no_cache=False) -> dict:
    """-> {tenant, site, total, count, offset, limit_applied, rows[], facets[], q, applied_facets, site_rule,
    params, _meta}. One page (THE LIMIT-20 LAW: limit 1-20, offset pages; `total` is the site's count for
    the query). q is upstream's free-text search (it matches the description too, so a hit need not carry
    the word in its title). facet = ['<name>=<id>', ...]: the ids come from this face's own facets[] (the
    employer-maintained categories with their counts)."""
    from ..transport import call_provider

    # everything a caller can get wrong is judged locally BEFORE the robots read — no request for a
    # malformed call (limit above 20 would also cost a 400 on the circuit breaker)
    try:
        lim, off = int(limit), int(offset)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="workday",
                       detail=f"limit must be an integer 1-{_LIMIT_CAP} and offset an integer >= 0, "
                              f"got limit={limit!r} offset={offset!r}")
    if not 1 <= lim <= _LIMIT_CAP:
        raise SdkError("usage_error", provider="workday",
                       detail=f"limit must be 1-{_LIMIT_CAP} (upstream answers 400 above 20 — the limit-20 law); "
                              f"page with offset, got {lim}")
    if off < 0:
        raise SdkError("usage_error", provider="workday", detail="offset must be >= 0")
    search = str(q or "").strip()
    wanted = {}
    for item in facet or []:
        k, sep, v = str(item).partition("=")
        if not sep or not k.strip() or not v.strip():
            raise SdkError("usage_error", provider="workday",
                           detail=f"facet takes <name>=<id> (the ids come from this face's facets[]), got {item!r}")
        wanted.setdefault(k.strip(), []).append(v.strip())
    _, tid, name, host, chosen, rule = _gate(tenant, site, cache, no_cache)
    applied = {k: wanted[k] for k in sorted(wanted)}     # sorted keys: a deterministic cache key
    site_path = quote(chosen, safe="")
    params = {"jobs_url": f"https://{host}/wday/cxs/{name}/{site_path}/jobs", "appliedFacets": applied,
              "limit": lim, "offset": off, "searchText": search}
    r = call_provider(provider, "jobs", params, cache=cache, no_cache=no_cache)
    data = r["data"] or {}
    base = f"https://{host}/{site_path}"
    rows = [{"title": x.get("title"), "external_path": x.get("externalPath"),
             "url": base + (x.get("externalPath") or ""),
             "locations_text": x.get("locationsText"), "time_type": x.get("timeType"),
             "posted_on": x.get("postedOn"), "bullet_fields": x.get("bulletFields")}
            for x in data.get("jobPostings") or []]
    return {"tenant": tid, "site": chosen, "total": data.get("total"),
            "count": len(rows), "offset": off, "limit_applied": lim, "rows": rows,
            "facets": _snake_tree(data.get("facets") or []),
            "q": search or None, "applied_facets": applied, "site_rule": rule,
            "params": {"tenant": tid, "site": chosen, "q": search or None,
                       "facet": [f"{k}={v}" for k in sorted(wanted) for v in wanted[k]] or None,
                       "limit": lim, "offset": off},
            "_meta": r}


def job_raw(tenant, path, *, site=None, cache=None, no_cache=False) -> dict:
    """-> {tenant, site, title, req_id, posting_id, location, country, country_code, start_date, posted_on,
    time_type, can_apply, posted, url, site_rule, description_html, params, _meta}. One posting's detail
    (THE TWO-DATE LAW: start_date is the ISO posting date). path = a row's external_path from
    workday_jobs. The application-form plumbing keys upstream carries (questionnaireId /
    secondaryQuestionnaireId / includeResumeParsing) are not projected."""
    from ..transport import call_provider

    p = str(path or "").strip()
    if (not p.startswith("/") or len(p) > 600 or ".." in p or "?" in p or "#" in p or "\\" in p
            or p.startswith("//")):
        raise SdkError("usage_error", provider="workday",
                       detail=f"path takes a row's external_path from workday_jobs (e.g. "
                              f"/job/Plano-TX/Associate--Tech-Operations---Knowledge-Management_R1008137-1), "
                              f"got {path!r}")
    _, tid, name, host, chosen, rule = _gate(tenant, site, cache, no_cache)
    url = f"https://{host}/wday/cxs/{name}/{quote(chosen, safe='')}{quote(unquote(p), safe='/')}"
    try:
        r = call_provider(provider, "job", {"job_url": url}, cache=cache, no_cache=no_cache)
    except SdkError as e:
        if e.code == "upstream_not_found":
            raise SdkError("upstream_not_found", provider="workday", status=e.status,
                           detail=f"no posting at {p!r} on {tid}'s site {chosen} (upstream 404) — take "
                                  f"external_path from a workday_jobs row of the same site") from None
        raise
    info = (r["data"] or {}).get("jobPostingInfo") or {}
    loc = info.get("jobRequisitionLocation") or {}
    return {"tenant": tid, "site": chosen,
            "title": info.get("title"), "req_id": info.get("jobReqId"), "posting_id": info.get("jobPostingId"),
            "location": info.get("location"), "country": (info.get("country") or {}).get("descriptor"),
            "country_code": (loc.get("country") or {}).get("alpha2Code"),
            "start_date": info.get("startDate"), "posted_on": info.get("postedOn"),
            "time_type": info.get("timeType"), "can_apply": info.get("canApply"), "posted": info.get("posted"),
            "url": info.get("externalUrl"), "site_rule": rule, "description_html": info.get("jobDescription"),
            "params": {"tenant": tid, "site": chosen, "path": p}, "_meta": r}

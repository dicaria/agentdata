"""ca_opencanada — the Government of Canada open data portal's CKAN catalogue (open.canada.ca;
keyless): the public procurement dataset families of Public Services and Procurement Canada and
the resource files they publish.

procurement face (0.3.111 = batch E45; admitted from research booklet 781, re-probed live
2026-12-16, tmp/probe-procurement-03111/ probe1 + probe9 + probe10 + probe13 + probe14).

`ca_opencanada_ckan --q "tender notices"`

THE CATALOGUE-IS-THE-FACE LAW: this face is the dataset catalogue — which procurement dataset
families exist, who publishes them, under which licence, and which files (CSV / XML / HTML) they
hold. It does NOT read the files. The live CanadaBuys CSVs (9 of the 12 resources of "CanadaBuys
tender notices": new / open / fiscal-year slices back to 2022-2023 / all since 2022-08-08 / the
2009-2022 legacy file) live on canadabuys.canada.ca, whose robots.txt is `User-agent: *` /
`Disallow: /` for every client that is not Googlebot or bingbot — the research booklet had it as
"robots 404, nothing disallowed". A bulk file behind a wildcard disallow is the user's ruling to
extend the human-use API exception law or not (the same decision class as the Australian weekly
tender workbook), so the face stops at the URLs. The catalogue API itself
(/data/api/3/action/package_search) is not touched by any of the 73 Disallow rules.

THE CRAWL-DELAY LAW: the same robots.txt carries `Crawl-delay: 20` in the `*` group — the booklet
counted the 73 Drupal-internal rules and missed the line. The provider is pinned 0.05 rps / burst 1
(one request every 20 seconds), the SDK's slowest tier; the transport's own bucket enforces it
inside a process as well.

THE STACK-x-HEADER GATE LAW (an INTERMITTENT gate, not a rule — probe 10 and probe 14): during
the probe windows of 2026-12-16 the urllib (OpenSSL) stack with the SDK's two standard headers
was connection-RESET by this host, while in the same window the same stack with a full browser
header set answered 200 and the curl (schannel) stack answered 200 with either header set; a GET
with a Content-Type header was reset too. The clean control (probe 14, 20 s pacing) then had the
SDK headers passing on every path — the old package_show form and the /3/ one, package_show and
package_search alike — so the gate opens and closes by time, and nothing here says which header
set it will refuse next. The op keeps the browser header set because that is the one form
measured passing in a closed window (the house rule: change the headers first, pin a stack only
when the gate is purely by stack); extension 8b declares them. When a reset does get through, the
transport retries it (two attempts by default, each waiting its 20-second token) and then raises
upstream_unavailable — never a silent empty answer.

THE ONE-CALL LAW: package_search returns whole packages with their resource lists, so one request
answers a search; a package_show round trip is never chained (each request costs 20 seconds).

THE PAYLOAD LAW: every resource carries 28 keys (29 on some) and a package is mostly its
resource list — the six federal procurement packages weigh 10-40 KB each, 170 KB together
(archived ckan2_package_search_67245318.json), and the unfiltered eight-result answer is 572 KB
because the Quebec SEAO package alone lists 448 resources. The face projects each package to its
identity + licence + a capped resource list, and never echoes CKAN's facets.

THE IN-BAND LICENCE LAW: every package declares its licence — license_id `ca-ogl-lgo`, license_title
"Open Government Licence - Canada", license_url https://open.canada.ca/en/open-government-licence-canada
(the Quebec SEAO dataset declares CC BY 4.0).

THE PUBLISHER LAW: the federal procurement families are published by the organization
`pwgsc-tpsgc` (Public Services and Procurement Canada) — six datasets: CanadaBuys tender notices
(12 resources, daily), CanadaBuys award notices (10, daily), CanadaBuys contract history (24,
monthly), Archived tender notices (11), Archived contract history (18), the Goods and Services
Identification Number table (2). `fq=organization:pwgsc-tpsgc` with q "tender notices" answers
exactly these six; without it the search answers eight (the Quebec SEAO tender system among them).

Error shapes: an unknown id answers HTTP 404 {"success": false, "error": {"__type": "Not Found
Error"}}, a non-integer rows answers HTTP 409 Validation Error, an unknown action HTTP 400 "Bad
request - Action name not known".
TTL: 1 day (the catalogue metadata changes about daily).
"""
import re

from ..errors import SdkError

_BASE = "https://open.canada.ca"
_DEFAULT_Q = "tender notices"
_LIMIT_CAP = 100
_RESOURCES_CAP = 40
_SORTS = {
    "relevance": None,
    "modified_desc": "metadata_modified desc",
    "modified_asc": "metadata_modified asc",
    "published_desc": "date_published desc",
}
# THE STACK-x-HEADER GATE LAW: the one header set measured passing on the urllib stack inside a
# closed window (the gate is intermittent — see the law above)
_BROWSER = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
                  "Chrome/143.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "en-CA,en;q=0.9",
    "Accept-Encoding": "identity",
    "Referer": "https://open.canada.ca/en",
}
_ORG_RE = re.compile(r"^[a-z0-9\-]{2,80}$")

provider = {
    "id": "ca_opencanada",
    "baseUrl": _BASE,
    "rate": {"rps": 0.05, "burst": 1},          # robots Crawl-delay: 20
    "hostRate": {"rps": 0.05, "burst": 1},      # shared with ca_osb (company) on this host
    "ops": {
        "search": {"path": "/data/api/3/action/package_search", "ttl": 24 * 3600, "timeout": 120.0,
                   "headers": _BROWSER},
    },
    "ttl": {},
}


def _n(v):
    return None if v is None or (isinstance(v, str) and not v.strip()) else v


def _bi(v):
    """A bilingual CKAN value: {"en": ..., "fr": ...} -> (english, french)."""
    if isinstance(v, dict):
        return _n(v.get("en")), _n(v.get("fr"))
    return _n(v), None


def _slice(limit, offset):
    try:
        lim, off = int(limit), int(offset)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="ca_opencanada",
                       detail=f"limit must be an integer 1-{_LIMIT_CAP} and offset an integer >= 0, "
                              f"got limit={limit!r} offset={offset!r}")
    if not 1 <= lim <= _LIMIT_CAP:
        raise SdkError("usage_error", provider="ca_opencanada",
                       detail=f"limit must be 1-{_LIMIT_CAP} datasets per call, got {limit!r}")
    if off < 0:
        raise SdkError("usage_error", provider="ca_opencanada", detail="offset must be >= 0")
    return lim, off


def _resource(r):
    # a resource's `name` is the English string; `name_translated` holds both languages
    translated = r.get("name_translated")
    if isinstance(translated, dict):
        name, name_fr = _n(translated.get("en")) or _n(r.get("name")), _n(translated.get("fr"))
    else:
        name, name_fr = _n(r.get("name")), None
    lang = r.get("language")
    lang = lang if isinstance(lang, list) else ([lang] if lang else [])
    return {"id": r.get("id"), "name": name, "name_fr": name_fr, "format": _n(r.get("format")),
            "language": lang, "url": _n(r.get("url")), "date_published": _n(r.get("date_published")),
            "last_modified": _n(r.get("last_modified")), "size": r.get("size"),
            "resource_type": _n(r.get("resource_type")), "state": _n(r.get("state"))}


def _package(p):
    title, title_fr = _bi(p.get("title_translated") or p.get("title"))
    org = p.get("organization") if isinstance(p.get("organization"), dict) else {}
    resources = [x for x in (p.get("resources") or []) if isinstance(x, dict)]
    notes = " ".join(str(p.get("notes") or "").split())
    return {"id": p.get("id"), "name": _n(p.get("name")), "title": title, "title_fr": title_fr,
            "organization": _n(org.get("title")), "organization_name": _n(org.get("name")),
            "license_id": _n(p.get("license_id")), "license_title": _n(p.get("license_title")),
            "license_url": _n(p.get("license_url")),
            "published": _n(p.get("date_published")), "modified": _n(p.get("metadata_modified")),
            "frequency": _n(p.get("frequency")), "jurisdiction": _n(p.get("jurisdiction")),
            "num_resources": p.get("num_resources"), "ready_to_publish": _n(p.get("ready_to_publish")),
            "notes_excerpt": (notes[:300] + "…") if len(notes) > 300 else (notes or None),
            "resources_listed": len(resources),
            "resources": [_resource(x) for x in resources[:_RESOURCES_CAP]]}


def search_raw(q=None, *, organization=None, sort="relevance", limit=20, offset=0, cache=None,
               no_cache=False):
    """-> {total, count, offset, limit_applied, rows, params, _meta}. One package_search call
    (THE ONE-CALL LAW). q defaults to "tender notices"; organization is a CKAN organization name
    (pwgsc-tpsgc = Public Services and Procurement Canada). `limit` is a ceiling the face keeps
    even if the upstream over-delivers."""
    from ..transport import call_provider

    lim, off = _slice(limit, offset)
    query = "".join(ch for ch in str(q or "").strip() if ch >= " ")[:300] or _DEFAULT_Q
    org = str(organization or "").strip().lower()
    if org and not _ORG_RE.fullmatch(org):
        raise SdkError("usage_error", provider="ca_opencanada",
                       detail=f"organization takes a CKAN organization name (e.g. pwgsc-tpsgc), got {organization!r}")
    srt = str(sort or "relevance").strip().lower()
    if srt not in _SORTS:
        raise SdkError("usage_error", provider="ca_opencanada", detail=f"sort takes {'|'.join(_SORTS)}, got {sort!r}")
    params = {"q": query, "rows": lim, "start": off, "facet": "false"}
    if org:
        params["fq"] = "organization:" + org
    if _SORTS[srt]:
        params["sort"] = _SORTS[srt]
    r = call_provider(provider, "search", params, cache=cache, no_cache=no_cache)
    data = r["data"]
    # a non-JSON body (an HTML error page behind a 200) is not a CKAN answer either
    result = data.get("result") if isinstance(data, dict) else None
    if not isinstance(data, dict) or data.get("success") is not True or not isinstance(result, dict) \
            or not isinstance(result.get("results"), list):
        raise SdkError("upstream_unavailable", provider="ca_opencanada",
                       detail="the open.canada.ca answer is not a successful CKAN package_search result "
                              f"({str(data.get('error'))[:160] if isinstance(data, dict) else repr(data)[:160]})")
    rows = [_package(x) for x in result["results"][:lim] if isinstance(x, dict)]
    return {"total": result.get("count"), "count": len(rows), "offset": off, "limit_applied": lim,
            "rows": rows,
            "params": {"q": query, "organization": org or None, "sort": srt, "limit": lim, "offset": off},
            "_meta": r}

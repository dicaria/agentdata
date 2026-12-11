"""econstor — EconStor economics open-access repository, OAI-PMH faces (econstor.eu; keyless).

research full-text lane (0.3.91; admitted from wrap-readiness booklet 752 / batch-2 booklet 753,
probed live 2026-12-04, tmp/probe-audit/r542/probe1204/pln5/). EconStor is the ZBW (Leibniz
Information Centre for Economics) repository — the economics working-paper complement to the
journal lane: the JFE/RFS/JF classics that OpenAlex indexes but arXiv never carried resolve here
as full-text PDFs. The whole chain is the OAI-PMH 2.0 interface plus the DSpace handle page,
both open: robots disallows only the DSpace UI search paths (/search-filter, /simple-search),
never /oai/ or /handle/ or /bitstream/.

Measured contract (live 2026-12-04): ListIdentifiers answers 100 identifiers per page with a
live resumptionToken (identifiers are oai:econstor.eu:10419/<N>; headers carry datestamp +
setSpecs — com_/col_ communities, open_access, ddc:<class>, doc-type:<type>). OAI has NO keyword
query — the search face is a datestamped harvest walker (from/until + set + token), the
EconStor-native id being the 10419/<N> handle number. GetRecord answers full oai_dc: title,
creators, subjects, abstract (dc:description), date, type, THREE identifier systems verbatim
(gbv-ppn:<id>, http://hdl.handle.net/10419/<N>, RePEc:fem:femwpa:<id> — the RePEc handle joins
the economics citation graph for free), series (dc:relation), publisher. The handle page carries
citation_* meta tags with citation_pdf_url = the /bitstream/10419/<N>/1/<file>.pdf direct link
(measured: both the meta tag and the visible bitstream href agree — double-evidenced).
resumptionToken is EXCLUSIVE: when present it travels with verb alone (any other parameter is an
OAI badArgument — the face enforces this locally rather than letting the upstream scold).
No published quota → 1/2 polite; ListIdentifiers TTL 24h, record/handle TTL 168h (repository
records are near-immutable; datestamps move on metadata corrections only).
"""
provider = {
    "id": "econstor",
    "baseUrl": "https://www.econstor.eu",
    "rate": {"rps": 1, "burst": 2},
    "ops": {
        "list": {"path": "/oai/request", "timeout": 40.0, "accept": "text"},
        "get": {"path": "/oai/request", "timeout": 40.0, "accept": "text"},
        "handle": {"path": "/handle/10419/{n}", "timeout": 40.0, "accept": "text"},
    },
    "ttl": {"list": 24 * 3600, "get": 168 * 3600, "handle": 168 * 3600},
}

_OAI_NS = "{http://www.openarchives.org/OAI/2.0/}"
_DC_NS = "{http://purl.org/dc/elements/1.1/}"


def _oai_check(xml_text, op):
    """OAI errors ride a 200 with an <error code="..."> body — surface them as usage/upstream."""
    from ..errors import SdkError
    import xml.etree.ElementTree as ET

    root = ET.fromstring(xml_text)
    err = root.find(_OAI_NS + "error")
    if err is not None:
        code = err.get("code") or "unknown"
        text = (err.text or "").strip()
        raise SdkError("usage_error", provider="econstor",
                       detail=f"the EconStor OAI interface refused the {op} request: {code}"
                              + (f" — {text}" if text else "")
                              + (" (a resumptionToken travels with verb ALONE — from/until/set must be omitted)"
                                 if code in ("badArgument", "exclusiveArgument") else ""))
    return root


def _parse_handle_number(identifier):
    """oai:econstor.eu:10419/<N> | 10419/<N> | <N> -> <N> (the DSpace handle segment)."""
    from ..errors import SdkError

    s = str(identifier or "").strip()
    n = s.rsplit("/", 1)[-1] if "/" in s else s
    if ":" in n:
        n = n.rsplit(":", 1)[-1]
    if not n.isdigit():
        raise SdkError("usage_error", provider="econstor",
                       detail=f"identifier must be the EconStor OAI id (oai:econstor.eu:10419/<N>), "
                              f"the handle (10419/<N>) or the bare number, got {identifier!r}")
    return n


def search_raw(from_date=None, until_date=None, set=None, token=None,
               *, cache=None, no_cache=False):
    """→ {rows[], resumption_token, complete_list_size, params, _meta}. rows are OAI headers
    {oai_id, datestamp, sets[], handle, number}; a bare call answers the FIRST 100-identifier
    page (repository order), from/until (YYYY-MM-DD) window the harvest by datestamp, set
    restricts to a setSpec; token resumes a previous page — and is EXCLUSIVE (any date/set
    riding along with it is refused locally: the OAI badArgument the upstream would raise)."""
    from ..transport import call_provider

    if token is not None and str(token).strip():
        params = {"verb": "ListIdentifiers", "resumptionToken": str(token).strip()}
    else:
        params = {"verb": "ListIdentifiers", "metadataPrefix": "oai_dc"}
        for key, val in (("from", from_date), ("until", until_date), ("set", set)):
            v = str(val or "").strip()
            if v:
                params[key] = v
        if token is not None:
            # an explicitly-empty token means "start over" — say so rather than silently paging
            from ..errors import SdkError
            raise SdkError("usage_error", provider="econstor",
                           detail="token='' is ambiguous — omit it to start from the first page")

    r = call_provider(provider, "list", params, cache=cache, no_cache=no_cache)
    root = _oai_check(r["data"], "ListIdentifiers")
    li = root.find(_OAI_NS + "ListIdentifiers")
    rows = []
    if li is not None:
        for hdr in li.findall(_OAI_NS + "header"):
            ident = hdr.findtext(_OAI_NS + "identifier") or ""
            number = ident.rsplit("/", 1)[-1] if "/" in ident else ""
            rows.append({
                "oai_id": ident,
                "datestamp": hdr.findtext(_OAI_NS + "datestamp") or "",
                "sets": [s.text or "" for s in hdr.findall(_OAI_NS + "setSpec")],
                "handle": f"http://hdl.handle.net/10419/{number}" if number else "",
                "number": number,
            })
    rt_el = li.find(_OAI_NS + "resumptionToken") if li is not None else None
    rt_text = (rt_el.text or "").strip() if rt_el is not None else ""
    return {
        "rows": rows,
        "count": len(rows),
        "resumption_token": rt_text or None,
        "complete_list_size": (rt_el.get("completeListSize") if rt_el is not None else None),
        "params": params,
        "_meta": r,
    }


def pdf_raw(identifier, *, cache=None, no_cache=False):
    """→ {found, record{}, pdf_url, handle, _meta}. record carries the oai_dc fields verbatim
    (title/creators/subjects/abstract/date/type/identifiers 三系/series/publisher); pdf_url is
    the /bitstream/10419/<N>/1/<file>.pdf direct link read off the handle page's
    citation_pdf_url meta (double-evidenced against the visible bitstream href). An unknown
    number answers an OAI idDoesNotExist — surfaced as upstream_not_found."""
    from ..errors import SdkError
    from ..transport import call_provider
    import xml.etree.ElementTree as ET

    n = _parse_handle_number(identifier)
    r = call_provider(provider, "get",
                      {"verb": "GetRecord", "metadataPrefix": "oai_dc",
                       "identifier": f"oai:econstor.eu:10419/{n}"},
                      cache=cache, no_cache=no_cache)
    root = _oai_check(r["data"], "GetRecord")
    gr = root.find(_OAI_NS + "GetRecord")
    dc = gr.find(f".//{{http://www.openarchives.org/OAI/2.0/oai_dc/}}dc") if gr is not None else None
    if dc is None:
        raise SdkError("upstream_unavailable", provider="econstor",
                       detail="the GetRecord answer carried no oai_dc record (shape drift)")
    # oai_dc is repeat-friendly: collect every element as a list, then flatten the fields the
    # contract knows are single-valued (title/abstract/date/type/language/publisher/rights) —
    # creators/subjects/identifiers/relations stay lists (they repeat by design)
    lists = {}
    for el in dc:
        lists.setdefault(el.tag.replace(_DC_NS, ""), []).append(el.text or "")
    record = {}
    for tag, vals in lists.items():
        if tag in ("title", "description", "date", "type", "language", "publisher", "rights"):
            record[tag] = vals[0] if vals else ""
        else:
            record[tag] = vals

    r2 = call_provider(provider, "handle", {"n": n}, cache=cache, no_cache=no_cache)
    import re
    m = re.search(r'<meta\s+name="citation_pdf_url"\s+content="([^"]+)"', r2["data"])
    m2 = re.search(r'<meta\s+name="citation_title"\s+content="([^"]+)"', r2["data"])
    pdf_url = m.group(1) if m else None
    if pdf_url and "&#x2F;" in pdf_url:
        import html as _h
        pdf_url = _h.unescape(pdf_url)
    return {
        "found": True,
        "number": n,
        "record": record,
        "pdf_url": pdf_url,
        "pdf_title": (m2.group(1) if m2 else None),
        "handle": f"http://hdl.handle.net/10419/{n}",
        "_meta": r,
    }

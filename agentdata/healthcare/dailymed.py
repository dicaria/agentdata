"""dailymed — NLM DailyMed v2 (SPL labeling metadata layer; keyless; NLM family 20/s — 0.2.8 sped up to 10 rps into the nlm group bucket).

TTL: the spls list 7 days (setid is immutable, the list changes slowly with each release). First-version scope: setid + title + labeling URL as the verbatim-text entry point;
the SPL XML full text is not parsed (let the agent fetch it along the URL).
Probed and confirmed (2026-10-22): metadata.total_elements = the full count (atorvastatin 406) — the old face lost it entirely;
the real pagesize limit is 100; published_date 'MMM dd, yyyy' is not ISO → normalized; empty pagination values in metadata are the string 'null', not JSON null.
"""

import re

provider = {
    "id": "dailymed",
    "baseUrl": "https://dailymed.nlm.nih.gov/dailymed/services/v2",
    # NLM family 20/s (tier B, DailyMed is not listed separately so it follows NLM policy); 0.2.8 sped up to 10/4 into the nlm group bucket (same note as rxnav)
    "rate": {"rps": 10, "burst": 4, "group": "nlm"},
    "ops": {
        "spls": {"path": "/spls.json", "ttl": 7 * 86400},
        # 0.3.92 E30: the SPL full-text XML (one label, one request) — the section
        # projection lane (booklet 750 ticket, closed after RxNav's interaction retirement)
        "spl_xml": {"path": "/spls/{setid}.xml", "accept": "text", "ttl": 7 * 86400},
    },
}

_MONTHS = {"Jan": "01", "Feb": "02", "Mar": "03", "Apr": "04", "May": "05", "Jun": "06",
           "Jul": "07", "Aug": "08", "Sep": "09", "Oct": "10", "Nov": "11", "Dec": "12"}
_US_DATE = re.compile(r"^([A-Z][a-z]{2}) (\d{1,2}), (\d{4})$")


def us_date_to_iso(v):
    """'Oct 19, 2026' → '2026-10-19' (the same MDY-normalization family as the FDIC batch). Values in any other shape are returned unchanged."""
    if not isinstance(v, str):
        return None if v is None else v
    m = _US_DATE.match(v.strip())
    if m and m.group(1) in _MONTHS:
        return f"{m.group(3)}-{_MONTHS[m.group(1)]}-{int(m.group(2)):02d}"
    return v


def row_from_upstream(x: dict) -> dict:
    return {
        "setid": x.get("setid"),
        "title": x.get("title"),  # the title carries its own [labeler] bracket section — that is the upstream shape, passed through verbatim
        "spl_version": x.get("spl_version"),
        "published_date": us_date_to_iso(x.get("published_date")),
        "url": f"https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid={x['setid']}" if x.get("setid") else None,
    }


def search_label(drug: str, limit: int = 5, cache=None, no_cache: bool = False) -> dict:
    from ..transport import call_provider

    r = call_provider(provider, "spls",
                      {"drug_name": drug, "pagesize": min(50, max(1, int(limit)))},
                      cache=cache, no_cache=no_cache)
    data = r["data"] or {}
    rows = data.get("data") or []
    total = ((data.get("metadata") or {}).get("total_elements")) or len(rows)
    return {
        "total": total,
        "rows": [row_from_upstream(x) for x in rows],
        "_meta": r,
    }


def spls_raw(*, drug_name=None, manufacturer=None, setid=None, page=None, pagesize=None,
             sort=None, cache=None, no_cache: bool = False) -> dict:
    """0.2.0 mirror face: all six spls.json params passed through under their upstream names (all verified by probing on 2026-10-23: manufacturer=Pfizer → Hospira rows,
    setid filters exactly, page/pagesize/sort paginate and sort).

    No hard cap: upstream silently clamps pagesize to 100 (101 → elements_per_page=100, no error) — the default None = omit (the upstream default is 100),
    and the clamp is visible through the elements_per_page echo; a bare call is legal (full SPL enumeration, which upstream can express).
    → {total, rows[], page, elements_per_page, params, _meta}; empty pagination values in metadata are the string 'null' and are normalized.
    """
    from ..transport import call_provider
    from ..errors import SdkError

    params = {}
    if drug_name:
        params["drug_name"] = str(drug_name)
    if manufacturer:
        params["manufacturer"] = str(manufacturer)
    if setid:
        params["setid"] = str(setid)
    if page is not None:
        params["page"] = int(page)
    if pagesize is not None:
        ps = int(pagesize)
        if ps < 1:
            raise SdkError("usage_error", provider="dailymed", detail=f"pagesize must be >= 1, got {ps}")
        params["pagesize"] = ps
    if sort:
        params["sort"] = str(sort)
    r = call_provider(provider, "spls", params, cache=cache, no_cache=no_cache)
    data = r["data"] or {}
    meta = data.get("metadata") or {}
    rows = data.get("data") or []
    total = meta.get("total_elements") or len(rows)
    return {
        "total": total,
        "rows": [row_from_upstream(x) for x in rows],
        "page": meta.get("current_page"),
        "elements_per_page": meta.get("elements_per_page"),
        "params": params,
        "_meta": r,
    }


# —— 0.3.92 E30: the SPL section projection (booklet 750 ticket — the interactions
#    lane after the RxNav interaction API's retirement; probed live 2026-12-07,
#    tmp/probe-wrap-e30/dailymed_spl_sample.xml) ——

import xml.etree.ElementTree as _ET

_NS = "{urn:hl7-org:v3}"
_SETID_RE = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", re.I)
# SPL sections carry a LOINC section code (34073-7 = DRUG INTERACTIONS SECTION) whose
# displayName is the STABLE identifier — labelers number/format titles freely
# ("7 DRUG INTERACTIONS", "2 DOSAGE AND ADMINISTRATION", "8.5 Geriatric Use").
_NUM_PREFIX_RE = re.compile(r"^\d+(\.\d+)*\.?\s+")
_SECTION_TEXT_CAP = 24000  # measured spans: geriatric 1.8 KB .. dosage 27.7 KB (warfarin)

DEFAULT_SECTIONS = ("DRUG INTERACTIONS", "DOSAGE AND ADMINISTRATION", "GERIATRIC USE")


def _norm_title(t):
    return _NUM_PREFIX_RE.sub("", (t or "").strip()).upper()


def sections_raw(setid, sections=None, *, text_cap=_SECTION_TEXT_CAP,
                 cache=None, no_cache=False):
    """→ {setid, title, sections[], matched_count, requested, _meta} — the SPL full-text
    SECTION PROJECTION: one /spls/{setid}.xml, sections matched by title (numbering
    stripped, case-insensitive; a match is either side starting the other, so DOSAGE also
    finds subsection 2.1-style variants). Each hit: {title, code, display_name, chars,
    truncated, text} — text is the flattened narrative INCLUDING nested subsections
    (7 DRUG INTERACTIONS rides 7.1-7.5 with it), capped at text_cap chars with the
    truncated flag. sections=None → the DEFAULT trio (DRUG INTERACTIONS / DOSAGE AND
    ADMINISTRATION / GERIATRIC USE — the doctor's interactions question); a list of
    titles overrides. Zero matches is an honest zero (not every label carries every
    section), never an error."""
    from ..transport import call_provider
    from ..errors import SdkError

    s = str(setid or "").strip().lower()
    if not _SETID_RE.match(s):
        raise SdkError("usage_error", provider="dailymed",
                       detail=f"setid must be the DailyMed UUID (e.g. "
                              f"73b8e5ab-86f8-44f8-b290-346acb81c9ae), got {setid!r}")
    if sections is None:
        wanted = list(DEFAULT_SECTIONS)
    else:
        wanted = [str(x).strip() for x in sections if str(x).strip()]
        if not wanted:
            raise SdkError("usage_error", provider="dailymed",
                           detail="sections list is empty after trimming — pass titles like "
                                  "'DRUG INTERACTIONS' or None for the default trio")
    r = call_provider(provider, "spl_xml", {"setid": s}, cache=cache, no_cache=no_cache)
    body = r["data"]
    if isinstance(body, bytes):
        body = body.decode("utf-8", errors="replace")
    try:
        root = _ET.fromstring(body)
    except _ET.ParseError as e:
        raise SdkError("upstream_unavailable", provider="dailymed",
                       detail=f"the SPL XML did not parse (shape drift): {e}")
    if not root.tag.startswith(_NS):
        raise SdkError("upstream_unavailable", provider="dailymed",
                       detail=f"the SPL XML root is not HL7 v3 (got {root.tag[:60]}) — shape drift")

    title_el = root.find(f".//{_NS}title")
    doc_title = " ".join("".join(title_el.itertext()).split()) if title_el is not None else None

    norms = [(w, _norm_title(w)) for w in wanted]
    out = []
    for sec in root.iter(f"{_NS}section"):
        t_el = sec.find(f"{_NS}title")
        if t_el is None:
            continue
        raw_title = " ".join("".join(t_el.itertext()).split())
        nt = _norm_title(raw_title)
        if not any(nt == n or nt.startswith(n + " ") or n.startswith(nt + " ")
                   for _, n in norms):
            continue
        code_el = sec.find(f"{_NS}code")
        parts = []
        for child in sec:
            if child is t_el:
                continue
            if child.tag in (f"{_NS}code", f"{_NS}effectiveTime", f"{_NS}id"):
                continue  # attribute carriers, no narrative
            parts.append("".join(child.itertext()))
        text = " ".join(" ".join(parts).split())
        out.append({"title": raw_title,
                    "code": code_el.get("code") if code_el is not None else None,
                    "display_name": code_el.get("displayName") if code_el is not None else None,
                    "chars": len(text),
                    "truncated": len(text) > int(text_cap),
                    "text": text[:int(text_cap)]})
    out.sort(key=lambda x: x["title"])
    return {"setid": s, "title": doc_title, "sections": out, "matched_count": len(out),
            "requested": [w for w, _ in norms], "_meta": r}

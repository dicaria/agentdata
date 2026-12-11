"""nl_ncscnl — NCSC-NL security advisories (advisories.ncsc.nl; keyless).

security national-CERT face (0.3.106 = batch E40; admitted from research booklet 786
security-cert-sweep, re-probed live 2026-12-11, tmp/probe-security-03106/ probe1-6). Two faces:
the full advisory index and one advisory's body (CSAF JSON, falling back to the PGP-signed
text).

THE SPA-DATA-FILE LAW: the single-page app at advisories.ncsc.nl fetches ONE data file,
/advisories.json — 1.87 MB, 11,356 rows live 2026-12-11, one per advisory, ids unique, sorted
newest first — while its search lane is an Azure Search endpoint the SDK cannot reach (the
booklet's relative-path probes 404). The data file is the stable front door; search is local.

THE TUPLE LAW (it corrects the booklet's "five-tuple"): every row is a SIX-tuple and the
SPA's own template names the slots — `x-for="[id, revision, title, date, kans, schade] in
advisories"` — with `LEVELS = ["low", "medium", "high"]` indexed by the slot: slot 4 = kans
(likelihood), slot 5 = schade (impact), 0/1/2 = low/medium/high (the RSS title "[H/H]" of the
same advisory agrees). The revision string ("1.00", "1.0.3") carries the current revision in
its last dot component — the SPA does the same split.

THE CSAF-ERA LAW: CSAF v2.0 JSON exists for advisories from 2024 on
(/csaf/v2/{year}/{id}-{revision}.json — 2024, 2025, 2026 all 200; every year 2014-2023 is a
clean 404), while the PGP-signed text exists for the WHOLE history
(/{year}/{id}-{revision}.txt — all thirteen years probed 200). So the advisory face answers
CSAF when the era allows it and falls back to the signed text before 2024; the `-N` suffix is
the revision number, and `-0` always answers the initial release.

THE STATIC-DETAIL LAW: each advisory also has a static HTML page at
/{year}/{id}.html (9 KB: Publicatie, Prioriteit, Betreft, Kenmerken, Omschrijving + CSAF /
PGP-signature / TXT / PDF links) — the index rows carry the html / txt / pdf / csaf URLs
derived from that documented pattern.

THE FEED-FAMILY NOTE: /rss/advisories (RSS 2.0, 25 items, "[H/H]" ratings) is the index's
little brother; the index already carries everything it does. vulnerabilities.ncsc.nl (a
per-CVE CSAF door seen in the advisory's references) is a separate source, not this face.

Licence: CC0 — www.ncsc.nl/copyright verbatim (live 2026-12-11): "Tenzij anders vermeld is op
de inhoud van deze website de Creative Commons zero-verklaring (CC0) van toepassing. Dit
houdt in dat hergebruik van de inhoud van deze site is toegestaan, tenzij bij een bepaald
onderdeel (bijvoorbeeld een document) staat aangegeven dat op dat onderdeel een
auteursrechtelijke uitzondering van toepassing is. … Bij hergebruik van de inhoud van deze
website is naamsvermelding niet verplicht." The advisory's own Vrijwaringsverklaring (a
disclaimer, not a licence restriction) rides the text body verbatim.
Robots (2026-12-11): www.ncsc.nl `User-agent: *` / `Allow: /`; advisories.ncsc.nl 404 = no
rules. No published quota -> 0.5 rps; the index rolls several times a day -> TTL 1 h, the
immutable CSAF / text documents -> TTL 1 day.
"""
import re

from ..errors import SdkError

LEVELS = ("low", "medium", "high")
CSAF_FROM_YEAR = 2024
_LIMIT_CAP = 500  # a local slice cap (envelope size, not upstream politeness)
_ID_RE = re.compile(r"^NCSC-\d{4}-\d{4}$")
_CVE_RE = re.compile(r"CVE-\d{4}-\d{4,}")
_BASE = "https://advisories.ncsc.nl"

provider = {
    "id": "nl_ncscnl",
    "baseUrl": _BASE,
    "rate": {"rps": 0.5, "burst": 2},
    "ops": {
        "index": {"path": "/advisories.json", "ttl": 3600, "timeout": 120.0},
        "csaf": {"path": "/csaf/v2/{year}/{stem}.json", "path_safe": "-.", "ttl": 86400,
                 "timeout": 60.0, "notFound": [404]},
        "text": {"path": "/{year}/{stem}.txt", "accept": "text", "path_safe": "-.",
                 "ttl": 86400, "timeout": 60.0, "notFound": [404]},
    },
    "ttl": {},
}


def _slice(limit, offset):
    try:
        lim, off = int(limit), int(offset)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="nl_ncscnl",
                       detail=f"limit must be an integer 1-{_LIMIT_CAP} and offset an integer >= 0, "
                              f"got limit={limit!r} offset={offset!r}")
    if not 1 <= lim <= _LIMIT_CAP:
        raise SdkError("usage_error", provider="nl_ncscnl",
                       detail=f"limit must be 1-{_LIMIT_CAP} (a local slice — the index ships in one "
                              f"file), got {limit!r}")
    if off < 0:
        raise SdkError("usage_error", provider="nl_ncscnl",
                       detail=f"offset must be >= 0 (a local slice offset), got {offset!r}")
    return lim, off


def _level(value, name):
    v = str(value or "").strip().lower()
    if v and v not in LEVELS:
        raise SdkError("usage_error", provider="nl_ncscnl",
                       detail=f"{name} must be one of {list(LEVELS)} (the SPA's own LEVELS "
                              f"vocabulary), got {value!r}")
    return v or None


def _rev_int(revision):
    """'1.00' -> 0, '1.0.3' -> 3 (the SPA splits the same way: last dot component)."""
    try:
        return int(str(revision).strip().split(".")[-1])
    except (TypeError, ValueError):
        return 0


def _urls(rid, rev_int):
    year = rid.split("-")[1]
    stem = f"{rid.lower()}-{rev_int}"
    return {
        "html": f"{_BASE}/{year}/{rid.lower()}.html",
        "text": f"{_BASE}/{year}/{stem}.txt",
        "pdf": f"{_BASE}/{year}/{stem}.pdf",
        "csaf": f"{_BASE}/csaf/v2/{year}/{stem}.json" if int(year) >= CSAF_FROM_YEAR else None,
    }


def _row(t):
    rid = str(t[0]).upper()
    rev_int = _rev_int(t[1] if len(t) > 1 else None)
    # slots 4 / 5 are optional in the decode: an index row that carries no level answers None
    kans = LEVELS[t[4]] if len(t) > 4 and isinstance(t[4], int) and 0 <= t[4] <= 2 else None
    schade = LEVELS[t[5]] if len(t) > 5 and isinstance(t[5], int) and 0 <= t[5] <= 2 else None
    return {"id": rid, "revision": t[1] if len(t) > 1 else None, "title": t[2] if len(t) > 2 else None,
            "published_at": t[3] if len(t) > 3 else None, "kans": kans, "schade": schade,
            "urls": _urls(rid, rev_int)}


def index_raw(q=None, since=None, until=None, kans=None, schade=None, *, limit=50, offset=0,
              cache=None, no_cache=False):
    """→ {index_total, total, count, offset, limit_applied, licence, latest, level_counts, rows[],
    params, _meta}. The whole advisory index (11,356 rows live 2026-12-11; THE TUPLE LAW:
    kans / schade are the SPA's own low-medium-high levels). Every filter is LOCAL — `q` a
    case-insensitive substring over the title, since/until bounds on the publish date
    (YYYY-MM-DD prefix or full), kans/schade the level vocabulary; rows carry the id, the
    current revision, the levels and the derived html / txt / pdf / csaf URLs."""
    from ..transport import call_provider

    lim, off = _slice(limit, offset)
    qv = str(q or "").strip().lower()
    sv, uv = str(since or "").strip(), str(until or "").strip()
    for lab, v in (("since", sv), ("until", uv)):
        if v and not re.match(r"^\d{4}-\d{2}-\d{2}", v):
            raise SdkError("usage_error", provider="nl_ncscnl",
                           detail=f"{lab} takes a date (YYYY-MM-DD, or a full timestamp), got {v!r}")
    kv, scv = _level(kans, "kans"), _level(schade, "schade")
    r = call_provider(provider, "index", {}, cache=cache, no_cache=no_cache)
    data = r["data"]
    if not isinstance(data, list) or not data or not isinstance(data[0], list) or len(data[0]) < 4:
        raise SdkError("upstream_unavailable", provider="nl_ncscnl",
                       detail="advisories.ncsc.nl/advisories.json answered an unexpected shape "
                              "(the SPA's index is a list of [id, revision, title, date, kans, schade] tuples)")
    rows = [_row(t) for t in data]
    index_total = len(rows)
    if qv:
        rows = [x for x in rows if qv in str(x["title"] or "").lower()]
    if sv:
        rows = [x for x in rows if str(x["published_at"] or "")[:len(sv)] >= sv]
    if uv:
        rows = [x for x in rows if str(x["published_at"] or "")[:len(uv)] <= uv]
    if kv:
        rows = [x for x in rows if x["kans"] == kv]
    if scv:
        rows = [x for x in rows if x["schade"] == scv]
    params = {k: v for k, v in (("q", qv or None), ("since", sv or None), ("until", uv or None),
                                ("kans", kv), ("schade", scv)) if v}
    # the kans x schade grid over the WHOLE index (before the filters) — the two axes the SPA facets on
    grid = {}
    for t in data:
        if isinstance(t, list) and len(t) >= 6 and isinstance(t[4], int) and isinstance(t[5], int) \
                and 0 <= t[4] <= 2 and 0 <= t[5] <= 2:
            k = f"{LEVELS[t[4]]}/{LEVELS[t[5]]}"
            grid[k] = grid.get(k, 0) + 1
    level_counts = dict(sorted(grid.items(), key=lambda kv: -kv[1]))
    return {"index_total": index_total, "total": len(rows), "count": len(rows[off:off + lim]),
            "offset": off, "limit_applied": lim, "licence": "CC0",
            "newest": {"id": data[0][0], "published_at": data[0][3]} if data else None,
            "level_counts": level_counts, "rows": rows[off:off + lim], "params": params, "_meta": r}


def _parse_signed_text(text):
    """The PGP-signed advisory: header fields (Titel / Advisory ID / Versie / Kans / CVE ID / Schade /
    Uitgiftedatum / Toepassing / …), then the titled sections (Beschrijving, Mogelijke oplossingen,
    Vrijwaringsverklaring), then the signature block (dropped — this face reads, it does not verify)."""
    lines = text.splitlines()
    body = text
    # lazy: the armor's own header lines end at the FIRST blank line (greedy would run on to the
    # last blank line of the document and lose every header field)
    m = re.search(r"-----BEGIN PGP SIGNED MESSAGE-----(?:\r?\n[^\n]*)*?\r?\n\r?\n", text)
    if m:
        body = text[m.end():]
    j = body.find("-----BEGIN PGP SIGNATURE-----")
    if j != -1:
        body = body[:j]
    lines = body.splitlines()
    banner = [i for i, ln in enumerate(lines) if "N C S C" in ln or "UPDATE" in ln and ln.strip().startswith("#")]
    fields, sections, cur_field, cur_section, in_header = {}, {}, None, None, True
    key_re = re.compile(r"^([A-Za-zÀ-ÿ][A-Za-zÀ-ÿ ()/-]*?[A-Za-zÀ-ÿ)])\s{2,}:\s?(.*)$")
    for raw in (lines[banner[-1] + 1:] if banner else lines):
        line = raw.rstrip()
        if not line.strip() or set(line.strip()) <= {"#"}:
            continue
        mk = key_re.match(line.strip()) if line.startswith(line.lstrip()) else None
        if mk:
            cur_field, cur_section, in_header = mk.group(1).strip(), None, True
            fields.setdefault(cur_field, []).append(mk.group(2).strip())
            continue
        if line.startswith(" ") and in_header and cur_field:
            fields[cur_field].append(line.strip())
            continue
        if not line.startswith(" "):
            cur_section, in_header = line.strip(), False
            sections.setdefault(cur_section, [])
            continue
        if cur_section:
            sections[cur_section].append(line.strip())
        elif cur_field:
            fields[cur_field].append(line.strip())
    for k in list(fields):
        vals = [v for v in fields[k] if v]
        if not vals:
            fields[k] = ""
        # a wrapped title is ONE value (older advisories break "Titel" across two lines); the other
        # multi-line fields are lists (versions, platforms) or level + weakness types — kept line by line
        fields[k] = " ".join(vals) if k == "Titel" else "\n".join(vals)
    for k in list(sections):
        sections[k] = re.sub(r"\s+", " ", " ".join(sections[k])).strip()
    return {"format": "text", "fields": fields, "sections": sections,
            "text": body.strip(), "cve_ids": sorted(set(_CVE_RE.findall(text.upper())))}


def _csaf(doc):
    d = doc.get("document") or {}
    notes = d.get("notes") or []
    levels = {str(n.get("title")).strip().lower(): str(n.get("text") or "").strip().lower()
              for n in notes if n.get("category") == "general" and n.get("title")}
    vulns = doc.get("vulnerabilities") or []
    cvss = []
    for v in vulns:
        for s in v.get("scores") or []:
            for scheme, val in (s or {}).items():
                if isinstance(val, dict) and val.get("vectorString"):
                    cvss.append({"cve": v.get("cve"), "scheme": scheme, "vector": val.get("vectorString"),
                                 "base_score": val.get("baseScore"), "base_severity": val.get("baseSeverity")})
    products = []

    def walk(branch, path):
        name = branch.get("name") or ""
        here = path + [name] if name else path
        prod = branch.get("product")
        if prod:
            # the leaf product's own name is a placeholder ("vers:unknown/*") — the enclosing
            # branch names the product (e.g. "Windows 10 Version 1607")
            products.append({"product_id": prod.get("product_id"),
                             "name": here[-2] if len(here) >= 2 else name,
                             "product_name": prod.get("name"), "branch": " / ".join(here)})
        for b in branch.get("branches") or []:
            walk(b, here)

    for b in (doc.get("product_tree") or {}).get("branches") or []:
        walk(b, [])
    tracking = d.get("tracking") or {}
    return {"format": "csaf", "csaf_version": d.get("csaf_version"), "lang": d.get("lang"),
            "title": d.get("title"), "status": tracking.get("status"),
            "current_release_date": tracking.get("current_release_date"),
            "initial_release_date": tracking.get("initial_release_date"),
            "revision_history": tracking.get("revision_history") or [],
            "publisher": d.get("publisher"), "distribution": d.get("distribution"),
            "references": d.get("references") or [],
            "notes": [{"category": n.get("category"), "title": n.get("title"), "text": n.get("text")}
                      for n in notes],
            "kans": levels.get("kans"), "schade": levels.get("schade"),
            "cve_ids": sorted({v.get("cve") for v in vulns if v.get("cve")}),
            "cwes": sorted({(v.get("cwe") or {}).get("id") for v in vulns if (v.get("cwe") or {}).get("id")}),
            "cvss": cvss, "vulnerabilities": vulns, "products": products,
            "product_tree": doc.get("product_tree") or {}}


def advisory_raw(advisory_id, revision=None, format="auto", *, cache=None, no_cache=False):
    """→ {id, revision, year, format, urls, kans, schade, cve_ids, …csaf or text fields, licence,
    params, _meta}. One advisory. format 'auto' (default) answers the CSAF v2 document when the
    advisory is from the CSAF era (2024 on) and falls back to the PGP-signed text otherwise;
    '''csaf' / 'text' force one representation (csaf on a pre-2024 advisory is a clean
    upstream_not_found that names the era). `revision` omitted = the current revision off the index
    (one cached index read); given as the advisory's own string ("1.0.3")."""
    from ..transport import call_provider

    rid = str(advisory_id or "").strip().upper()
    if not _ID_RE.match(rid):
        raise SdkError("usage_error", provider="nl_ncscnl",
                       detail=f"advisory_id must be an NCSC advisory id (form NCSC-2026-0561), got {advisory_id!r}")
    fmt = str(format or "auto").strip().lower()
    if fmt not in ("auto", "csaf", "text"):
        raise SdkError("usage_error", provider="nl_ncscnl",
                       detail=f"format must be auto, csaf or text, got {format!r}")
    year = int(rid.split("-")[1])
    if revision is None:
        idx = call_provider(provider, "index", {}, cache=cache, no_cache=no_cache)
        row = next((t for t in (idx["data"] or []) if isinstance(t, list) and t and str(t[0]).upper() == rid), None)
        if row is None:
            raise SdkError("upstream_not_found", provider="nl_ncscnl",
                           detail=f"{rid} is not in the advisory index (11,356 ids live 2026-12-11) — "
                                  f"take ids from nl_ncscnl_advisories_index rows")
        revision = row[1]
    rev_int = _rev_int(revision)
    urls = _urls(rid, rev_int)
    stem = f"{rid.lower()}-{rev_int}"
    out = {"id": rid, "revision": revision, "year": year, "urls": urls, "licence": "CC0",
           "params": {"advisory_id": rid, "revision": str(revision)}}
    want_csaf = fmt == "csaf" or (fmt == "auto" and year >= CSAF_FROM_YEAR)
    if want_csaf:
        try:
            r = call_provider(provider, "csaf", {"year": year, "stem": stem}, cache=cache, no_cache=no_cache)
            doc = r["data"] if isinstance(r["data"], dict) else {}
            if not doc.get("document"):
                raise SdkError("upstream_unavailable", provider="nl_ncscnl",
                               detail=f"the CSAF document of {rid} answered an unexpected shape (no document key)")
            out.update(_csaf(doc))
            return {**out, "_meta": r}
        except SdkError as ex:
            if getattr(ex, "code", None) != "upstream_not_found":
                raise
            if fmt == "csaf":
                # forced csaf: the clean 404 IS the answer (THE CSAF-ERA LAW) — say which era applies
                raise SdkError("upstream_not_found", provider="nl_ncscnl",
                               detail=f"no CSAF document exists for {rid} at revision {revision} — NCSC-NL "
                                      f"publishes CSAF v2.0 from {CSAF_FROM_YEAR} on ({rid} is from {year}); "
                                      f"the PGP-signed text covers the whole history (format auto or text)")
            # THE CSAF-ERA LAW: before 2024 (or when the document is absent) the signed text answers
    r = call_provider(provider, "text", {"year": year, "stem": stem}, cache=cache, no_cache=no_cache)
    text = r["data"] if isinstance(r["data"], str) else ""
    if not re.search(r"BEGIN PGP SIGNED MESSAGE|N C S C|NCSC-\d{4}", text[:800]):
        raise SdkError("upstream_unavailable", provider="nl_ncscnl",
                       detail=f"the signed text of {rid} did not answer the advisory document")
    out.update(_parse_signed_text(text))
    fields = out["fields"]
    # Schade's first line is the level (the lines under it name the weakness types)
    out["kans"] = str(fields.get("Kans") or "").split("\n")[0].lower() or None
    out["schade"] = str(fields.get("Schade") or "").split("\n")[0].lower() or None
    return {**out, "_meta": r}

"""eu_esco — the ESCO classification as a bulk dataset: occupations, skills, the occupation→skill
relation table, skill groups, the skill hierarchy, ISCO groups and the skill collections, from the
official English CSV bundle (ec.europa.eu; keyless).

training faces (born 0.3.122 = batch E56 under economy; moved to the training domain at its 0.3.124 founding,
batch E58; the training-line batch; the depth lane beside esco_search — probes tmp/probe-e56/).

`eu_esco_bundle`                                  → the 19-table inventory (name, rows, columns)
`eu_esco_occupations --q "data analyst"`
`eu_esco_skills --skill-type knowledge --q "statistics"`
`eu_esco_occupation_skills --occupation "data analyst"`   (126,051 rows: which skill, essential or optional)

THE BUNDLE-NAME LAW (probed 2026-12-24): the dataset is published as
https://ec.europa.eu/esco/download/ESCO dataset - v<VER> - classification - <lang> - csv.zip — the
bundle is ONE zip of 19 CSV tables, plain UTF-8, no BOM. The version is read from the portal's
download page ("Current version: ESCO v1.2.1 (Last update 10/12/2025)") and rides the cache key,
so a new release is a fresh fetch, never a stale answer. The portal's download link is an opaque
token (not reproducible) — the predictable direct name on ec.europa.eu is what the face uses.

THE WHOLE-BUNDLE LAW (the us_onet_database / OFLC precedent): the English bundle is 10.0 MB
compressed (v1.2.1: 181,562 rows over 19 tables — occupations 3,043, skills 13,960,
occupationSkillRelations 126,051, skillSkillRelations 5,818, skillGroups 640, skillsHierarchy 640,
ISCOGroups 619, broaderRelations* 3,648 + 20,819, collections …), fetched whole, cached 7 days
under its version key, parsed with the standard library only (zipfile + csv; the csv field limit
is raised — occupationSkillRelations carries very long fields).

THE LANGUAGE LAW: the bundle is per language (en = 10.0 MB, de = 9.1 MB); the face ships the
English bundle only (the language parameter is not offered — the ESCO API's multilingual
search is esco_search's lane).

THE HOST LAW (measured 2026-12-24): ec.europa.eu is shared with the API and answers 429 after a
burst of portal requests — the host bucket is 0.5 rps / burst 1; the bundle is fetched once.

Licence: the ESCO FAQ states, under Commission Decision 2011/833/EU, that the classification "can
be downloaded, used, reproduced and reused for any purpose and by any interested party free of
charge", subject to the acknowledgement statement being published — free-with-attribution.
"""
import csv
import io
import re
import sys
import zipfile

from ..errors import SdkError

try:
    csv.field_size_limit(sys.maxsize)
except OverflowError:
    csv.field_size_limit(2 ** 31 - 1)

_BASE = "https://ec.europa.eu"
_PORTAL = "https://esco.ec.europa.eu"
_VER_RE = re.compile(r"Current version:\s*ESCO v(\d+(?:\.\d+)+)")
_NAME = "ESCO dataset - v{ver} - classification - en - csv.zip"
_LIMIT_CAP = 1000
_FALLBACK_VER = "1.2.1"      # used only when the portal page cannot be read; noted in the result

provider = {
    "id": "eu_esco",
    "baseUrl": _BASE,
    "rate": {"rps": 0.5, "burst": 1},
    "hostRate": {"rps": 0.5, "burst": 1},
    "ops": {
        "portal": {"path": "{portal_url}", "ttl": 7 * 24 * 3600, "timeout": 60.0, "accept": "text",
                   "headers": {"Accept": "text/html"}},
        "bundle": {"path": "{bundle_url}", "notFound": [404], "ttl": 7 * 24 * 3600, "timeout": 900.0,
                   "accept": "bytes"},
    },
    "ttl": {},
}


def _ver():
    """THE BUNDLE-NAME LAW: the version from the portal's own download page (cached 7 d)."""
    from ..transport import call_provider

    try:
        r = call_provider(provider, "portal", {"portal_url": _PORTAL + "/en/use-esco/download"})
        m = _VER_RE.search(r["data"] or "")
        if m:
            return m.group(1), r
    except SdkError:
        pass
    return _FALLBACK_VER, None


def _bundle_url(ver):
    """the predictable direct name on ec.europa.eu; the spaces are percent-encoded for urllib."""
    from urllib.parse import quote

    return _BASE + "/esco/download/" + quote(_NAME.format(ver=ver), safe="")


def _load(cache, no_cache):
    """-> (version, bundle bytes, transport envelope, tables {name: (header, rows)})."""
    from ..transport import call_provider

    ver, pr = _ver()
    url = _bundle_url(ver)
    try:
        r = call_provider(provider, "bundle", {"bundle_url": url}, cache=cache, no_cache=no_cache)
    except SdkError as e:
        if e.code == "upstream_not_found":
            raise SdkError("upstream_not_found", provider="eu_esco",
                           detail=f"ESCO bundle {ver} not found at the predicted name on ec.europa.eu — "
                                  f"the release may have moved; the portal page names the current version")
        raise
    body = r["data"]
    if isinstance(body, str):
        body = body.encode("latin-1")
    try:
        z = zipfile.ZipFile(io.BytesIO(bytes(body)))
    except zipfile.BadZipFile:
        raise SdkError("upstream_unavailable", provider="eu_esco", detail="the bundle did not answer a zip archive")
    tables = {}
    for n in sorted(z.namelist()):
        if n.lower().endswith(".csv"):
            raw = z.read(n)
            rows = list(csv.reader(io.StringIO(raw.decode("utf-8-sig" if raw[:3] == b"\xef\xbb\xbf" else "utf-8", "replace"))))
            if rows:
                tables[n[:-4]] = (rows[0], rows[1:])
    return ver, r, tables, pr


def _table(tables, name, alias):
    if name not in tables:
        raise SdkError("usage_error", provider="eu_esco",
                       detail=f"table {name!r} is not in the bundle (tables: {', '.join(sorted(tables))})")
    return tables[name]


def bundle_raw(cache=None, no_cache=False) -> dict:
    """-> {version, source_url, tables[{table, rows, columns}], tables_total, params, _meta}."""
    ver, r, tables, _pr = _load(cache, no_cache)
    inv = [{"table": n, "rows": len(rows), "columns": len(hdr)} for n, (hdr, rows) in tables.items()]
    return {"version": ver, "source_url": r.get("url") or _bundle_url(ver),
            "tables": inv, "tables_total": len(inv), "rows_total": sum(t["rows"] for t in inv),
            "params": {"language": "en", "format": "csv"}, "_meta": r}


_CAMEL = re.compile(r"(?<=[a-z0-9])(?=[A-Z])")


def _snake(name):
    """camelCase AND punctuation fold to lower snake case (preferredLabel -> preferred_label)."""
    s = _CAMEL.sub("_", str(name))
    return re.sub(r"[^A-Za-z0-9]+", "_", s).strip("_").lower()


def _window(limit, offset, cap=_LIMIT_CAP):
    """validate limit/offset locally (usage errors never touch the wire)"""
    try:
        lim, off = int(limit), int(offset)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="eu_esco", detail="limit and offset must be integers")
    if not 1 <= lim <= cap:
        raise SdkError("usage_error", provider="eu_esco", detail=f"limit must be 1-{cap}, got {lim}")
    if off < 0:
        raise SdkError("usage_error", provider="eu_esco", detail="offset must be >= 0")
    return lim, off


def _project(hdr, rows, *, q, fields, limit, offset, cap=_LIMIT_CAP):
    lim, off = _window(limit, offset, cap)
    keys = [_snake(h) or f"col_{i}" for i, h in enumerate(hdr)]
    data = [{k: (raw[i] if i < len(raw) and raw[i] != "" else None) for i, k in enumerate(keys)} for raw in rows]
    want = [str(f).strip() for f in str(fields).split(",") if str(f).strip()] if fields else None
    if want:
        data = [{k: x.get(k) for k in want} for x in data]
    matched = data
    if q is not None:
        ql = str(q).strip().lower()
        matched = [x for x in data if any(ql in str(v or "").lower() for v in x.values())]
    return keys, want or keys, matched[off:off + lim], len(matched)


def table_raw(name, *, q=None, fields=None, limit=20, offset=0, cache=None, no_cache=False) -> dict:
    """One bundle table as rows -> {version, table, count, matched_total, rows_total, columns, fields,
    rows[], params, _meta}. The columns are the publisher's own header names folded to snake case."""
    _window(limit, offset)
    ver, r, tables, _pr = _load(cache, no_cache)
    hdr, rows = _table(tables, name, None)
    cols, fields_, out, matched = _project(hdr, rows, q=q, fields=fields, limit=limit, offset=offset)
    return {"version": ver, "table": name, "source_url": _bundle_url(ver), "count": len(out), "matched_total": matched,
            "rows_total": len(rows), "columns": cols, "fields": fields_, "rows": out,
            "params": {"table": name, "q": q, "fields": fields, "limit": int(limit), "offset": int(offset)},
            "_meta": r}


def occupations_raw(*, q=None, fields=None, limit=20, offset=0, cache=None, no_cache=False) -> dict:
    """The occupations table (3,043 rows): conceptUri, iscoGroup, preferredLabel, altLabels, status,
    description, definition, code, naceCode …"""
    return table_raw("occupations_en", q=q, fields=fields, limit=limit, offset=offset, cache=cache, no_cache=no_cache)


def skills_raw(*, skill_type=None, q=None, fields=None, limit=20, offset=0, cache=None, no_cache=False) -> dict:
    """The skills table (13,960 rows): skillType (knowledge / skill / attitude …), reuseLevel,
    preferredLabel, altLabels, description, definition … skill_type filters exactly (case-insensitive)."""
    _window(limit, offset)
    ver, r, tables, _pr = _load(cache, no_cache)
    hdr, rows = _table(tables, "skills_en", None)
    keys = [_snake(h) for h in hdr]
    if skill_type:
        i = keys.index("skill_type")
        want = str(skill_type).strip().lower()
        rows = [x for x in rows if i < len(x) and (x[i] or "").strip().lower() == want]
    cols, fields_, out, matched = _project(hdr, rows, q=q, fields=fields, limit=limit, offset=offset)
    return {"version": ver, "table": "skills_en", "source_url": _bundle_url(ver), "skill_type": skill_type, "count": len(out),
            "matched_total": matched, "rows_total": len(rows), "columns": cols, "fields": fields_, "rows": out,
            "params": {"skill_type": skill_type, "q": q, "fields": fields, "limit": int(limit), "offset": int(offset)},
            "_meta": r}


def occupation_skills_raw(*, occupation=None, relation_type=None, q=None, limit=20, offset=0,
                           cache=None, no_cache=False) -> dict:
    """The occupation→skill relation table (126,051 rows): occupationUri, occupationLabel,
    relationType (hasEssentialSkill / hasOptionalSkill), skillType, skillUri, skillLabel.
    occupation matches the occupationLabel exactly (case-insensitive); relation_type filters
    hasEssentialSkill | hasOptionalSkill; q is a substring over any cell."""
    _window(limit, offset)
    ver, r, tables, _pr = _load(cache, no_cache)
    hdr, rows = _table(tables, "occupationSkillRelations_en", None)
    keys = [_snake(h) for h in hdr]
    if occupation:
        i = keys.index("occupation_label")
        want = str(occupation).strip().lower()
        rows = [x for x in rows if i < len(x) and (x[i] or "").strip().lower() == want]
    if relation_type:
        i = keys.index("relation_type")
        want = str(relation_type).strip().lower()
        rows = [x for x in rows if i < len(x) and (x[i] or "").strip().lower() == want]
    cols, fields_, out, matched = _project(hdr, rows, q=q, fields=None, limit=limit, offset=offset)
    return {"version": ver, "table": "occupationSkillRelations_en", "source_url": _bundle_url(ver), "occupation": occupation,
            "relation_type": relation_type, "count": len(out), "matched_total": matched, "rows_total": len(rows),
            "columns": cols, "fields": fields_, "rows": out,
            "params": {"occupation": occupation, "relation_type": relation_type, "q": q,
                       "limit": int(limit), "offset": int(offset)}, "_meta": r}

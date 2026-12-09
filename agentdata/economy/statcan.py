"""statcan — Statistics Canada table bundle download (www150.statcan.gc.ca; keyless).

One face: table — the /n1/tbl/csv/{tableId}-eng.zip bundle parsed IN MEMORY: the full
_MetaData.csv (cube card + dimensions + members + symbol legend + survey/subjects/notes)
plus a HEAD SLICE of the (potentially enormous) data CSV.

Channel decisions (verified first-hand 2026-12-08, tmp/probe-economy-0398/; the robots
full text rides the same directory as statcan-robots.txt):
  * THE ZIP-ONLY LAW: www150.statcan.gc.ca/robots.txt has NO root disallow — the `Disallow: /`
    lines belong to NAMED bot groups (GPTBot et al.), which per the compliance band do not
    bind honest UAs; the `*` group bans EXTENSION paths only: /*.csv$ /*.txt$ /*.xml$ ...
    — and NOT .zip. The face therefore constructs ONLY the -eng.zip URL and never a naked
    .csv/.txt one (those paths are disallowed for the wildcard group and are exactly the
    members inside the bundle).
  * THE CRAWL-DELAY LAW: the `*` group declares Crawl-delay: 2 -> the provider is pinned
    0.5 rps / burst 2 and concurrency 1.
  * THE 522 LAW: Cloudflare on the data host answers 522 transiently (twice on probe day;
    both a browser UA and the honest UA succeeded afterwards) — the transport retry band
    (503-family) covers it; no special casing.
  * THE STREAM LAW: the bundle holds {pid}.csv + {pid}_MetaData.csv; the data member is
    read as a STREAM (zipfile.open + csv over TextIOWrapper) — the uncompressed member can
    reach 1.18 GB / 5.5M rows (pinned: 14100287), so it is never expanded fully and the
    row total is never claimed (only the head slice count is honest). The whole ZIP itself
    rides memory (60.7 MB pinned) through the bytes channel (latin-1 round-trip).
  * THE ID-FORM LAW: table ids are either the 8-digit product form (14100287) or the
    newer dd-dd-dddd-dd form (33-10-0377-01); both validated locally; the member names are
    discovered from the zip namelist (data = the .csv without _MetaData).
  * utf-8-sig both members (BOM observed); data values travel verbatim strings except the
    VALUE column (empty -> None, never fabricated).
Rate: Crawl-delay 2 -> 0.5 rps / burst 2, concurrency 1.
TTL: 24h (table bundles regenerate on release; metadata is near-static).
License: Statistics Canada Open Licence (free-with-attribution). NOTE: the licence page
itself is on the gated www.statcan.gc.ca host (503 challenge for this egress, urllib and
curl alike, 2026-12-08) — known-declared with gap, per booklet-762 §4.2.
"""
import csv
import io
import re
import zipfile

from ..errors import SdkError

provider = {
    "id": "statcan",
    "baseUrl": "https://www150.statcan.gc.ca",
    "rate": {"rps": 0.5, "burst": 2},
    "concurrency": 1,
    "ops": {
        "zip": {"path": "/n1/tbl/csv/{file}", "accept": "bytes", "timeout": 300.0,
                "notFound": [404], "path_safe": "-."},
    },
    "ttl": {"zip": 24 * 3600},
}

_TABLE_RE = re.compile(r"(\d{8}|\d{2}-\d{2}-\d{4}-\d{2})")
_MAX_ROWS = 200   # local cap on the data head slice (the full table rides the harvest line)


def _call(file, cache=None, no_cache=False):
    from ..transport import call_provider
    return call_provider(provider, "zip", {"file": file}, cache=cache, no_cache=no_cache)


def _norm_table(table):
    t = str(table or "").strip()
    if not _TABLE_RE.fullmatch(t):
        raise SdkError("usage_error", provider="statcan",
                       detail=f"statcan_tables requires --table (a Statistics Canada product id: "
                              f"8 digits, e.g. 14100287, or the dd-dd-dddd-dd form, e.g. "
                              f"33-10-0377-01), got {table!r}")
    return t


def _data_member(names, table):
    """The bundle holds {pid}.csv + {pid}_MetaData.csv (pinned 14100287); the members are
    discovered from the namelist so a pid-form drift cannot break the join."""
    meta = [n for n in names if n.endswith(".csv") and "_MetaData" in n]
    data = [n for n in names if n.endswith(".csv") and "_MetaData" not in n]
    if not data:
        raise SdkError("upstream_unavailable", provider="statcan",
                       detail=f"The {table}-eng.zip bundle holds no data CSV member "
                              f"(members {names[:6]!r})")
    return (data[0], meta[0] if meta else None)


def _first(row, n):
    return (list(row) + [None] * n)[:n]


def _parse_metadata(z, name):
    """_MetaData.csv -> {cube, dimensions, members_total, members_by_dimension,
    members_sample, symbol_legend, survey, subjects, notes_count, notes_head} — the full
    metadata card, walked section by section (blank line separates sections)."""
    out = {"cube": {}, "dimensions": [], "members_total": 0, "members_by_dimension": {},
           "members_sample": [], "symbol_legend": [], "survey": None, "subjects": [],
           "notes_count": 0, "notes_head": []}
    with z.open(name) as f:
        reader = csv.reader(io.TextIOWrapper(f, encoding="utf-8-sig"))
        rows = list(reader)
    i, n = 0, len(rows)
    while i < n:
        row = [c.strip() for c in rows[i]]
        head = row[0] if row else ""
        if head == "Cube Title":
            vals = _first(rows[i + 1], len(row)) if i + 1 < n else []
            out["cube"] = {k: (v or "").strip() for k, v in zip(row, vals)}
            i += 2
            continue
        if head == "Dimension ID" and len(row) > 1 and row[1] == "Dimension name":
            i += 1
            while i < n and any(c.strip() for c in rows[i]):
                r = _first(rows[i], 4)
                out["dimensions"].append({"id": r[0], "name": r[1], "notes": r[2],
                                          "definitions": r[3]})
                i += 1
            continue
        if head == "Dimension ID" and len(row) > 1 and row[1] == "Member Name":
            i += 1
            while i < n and any(c.strip() for c in rows[i]):
                r = _first(rows[i], 8)
                dim = r[0]
                out["members_total"] += 1
                out["members_by_dimension"][dim] = out["members_by_dimension"].get(dim, 0) + 1
                if len(out["members_sample"]) < 15:
                    out["members_sample"].append({"dimension": dim, "name": r[1],
                                                  "classification_code": r[2], "member_id": r[3],
                                                  "parent_member_id": r[4], "terminated": r[5]})
                i += 1
            continue
        if head == "Symbol Legend":
            i += 1
            while i < n and any(c.strip() for c in rows[i]):
                r = _first(rows[i], 2)
                if r[0] and r[0] != "Description":
                    out["symbol_legend"].append({"description": r[0], "symbol": r[1]})
                i += 1
            continue
        if head == "Survey Code":
            if i + 1 < n:
                out["survey"] = (_first(rows[i + 1], 2)[1] or "").strip()
            i += 2
            continue
        if head == "Subject Code":
            i += 1
            while i < n and any(c.strip() for c in rows[i]):
                r = _first(rows[i], 2)
                out["subjects"].append({"code": r[0], "name": r[1]})
                i += 1
            continue
        if head == "Note ID":
            i += 1
            while i < n and any(c.strip() for c in rows[i]):
                r = _first(rows[i], 2)
                out["notes_count"] += 1
                if len(out["notes_head"]) < 2:
                    out["notes_head"].append({"id": r[0], "note": (r[1] or "")[:240]})
                i += 1
            continue
        i += 1
    return out


def table_raw(table, *, rows=20, cache=None, no_cache=False):
    """-> {table, zip_bytes, data, meta, params, _meta}; data = {member, uncompressed_bytes,
    columns, rows, rows_returned} (the head slice; THE STREAM LAW: the full member is never
    expanded and its row total is never claimed)."""
    from ..transport import call_provider  # noqa: F401

    t = _norm_table(table)
    n = int(rows)
    if n < 0:
        raise SdkError("usage_error", provider="statcan", detail="--rows must be >= 0 (0 = metadata card only)")
    n = min(n, _MAX_ROWS)
    file = f"{t}-eng.zip"   # THE ZIP-ONLY LAW: the -eng.zip URL is the only path ever formed
    r = _call(file, cache=cache, no_cache=no_cache)
    payload = r["data"].encode("latin-1")  # bytes channel round-trip (ext 9)
    with zipfile.ZipFile(io.BytesIO(payload)) as z:
        names = z.namelist()
        data_name, meta_name = _data_member(names, t)
        meta = _parse_metadata(z, meta_name) if meta_name else {}
        data = {"member": data_name,
                "uncompressed_bytes": z.getinfo(data_name).file_size,
                "columns": [], "rows": [], "rows_returned": 0}
        def _val(v):
            # "" -> None; ".." stays verbatim (the symbol legend: not available for this
            # reference period); numbers -> float; anything else carried verbatim — never fabricated
            if v in (None, ""):
                return None
            if v == "..":
                return ".."
            try:
                return float(v)
            except ValueError:
                return v

        with z.open(data_name) as f:
            reader = csv.reader(io.TextIOWrapper(f, encoding="utf-8-sig"))
            data["columns"] = next(reader, [])
            for rec in reader:
                if data["rows_returned"] >= n:
                    break
                row = {c: rec[j] if j < len(rec) else None for j, c in enumerate(data["columns"])}
                if "VALUE" in row:
                    row["VALUE"] = _val(row["VALUE"])
                data["rows"].append(row)
                data["rows_returned"] += 1
    return {"table": t, "zip_bytes": len(payload), "data": data, "meta": meta,
            "params": {"table": t, "rows": n, "file": file}, "_meta": r}

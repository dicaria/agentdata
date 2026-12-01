"""uk_fca — FCA net-short-position publication family on www.fca.org.uk
(0.3.80 batch E23; the short-selling/holdings vertical, source #1).

Distinct from the E16 gb_fca provider (api.data.fca.org.uk — the FIRMS/NSM
data portal): this is the PUBLICATION host, /publication/{data,documents}/
artifacts. ONE provider per host.

2026-11-27 probed laws (tmp/probe-e23/probe_uk_fca.py, 5 artifacts live):

  - THE NO-QUERYSTRING LAW: robots.txt carries `Disallow: /*?` — every face
    URL here is a bare path, never a query string. The three CSVs and the
    daily xlsx are all static artifacts.
  - THE PATH TWO-SURNAME LAW: the daily xlsx lives under /publication/data/
    while the CSVs live under /publication/documents/ — same host, two
    surname directories; cross-joining them 404s. Paths are pinned per op.
  - THE SHEET-STAMP LAW: the daily xlsx is a single sheet whose NAME carries
    the as-of date ('Historic Disclosures 10.07.2026' on probe day) — the
    file is a full re-publish, not an append; the stamp rides as as_of.
  - THE DUAL-SOURCE LAG LAW: the xlsx as-of (July on probe day) trails the
    aggregated CSVs (October) — recent months are authoritative in the CSVs;
    the xlsx is the holder-level full history, the CSVs the aggregate
    present. Both ride their own ops/TTLs.
  - THE BOM LAW: the CSVs ship utf-8-sig (BOM) with DD/MM/YYYY dates —
    decoded utf-8-sig, dates carried verbatim.
  - THE PS26/5 ERA BREAK: the historic aggregated CSV starts at the
    2026-05-01 UK Short Selling Review regime change — earlier eras live
    only in the daily xlsx full history.
  - THE DRIFT LAW: row counts move (aggregated historic 11,190 on
    2026-11-23 -> 11,700 on 2026-11-27; current 427 -> 431) — counts ride
    as totals, never pinned. Daily xlsx ran 108,851 rows / 602 holders /
    921 ISINs on probe day (census, drifting).

Politeness 1 rps; TTLs: daily history 1d, aggregated 1h, reportable list 7d.
"""
import io
import re
import zipfile
import xml.etree.ElementTree as ET

from ..errors import SdkError

provider = {
    "id": "uk-fca",
    "baseUrl": "https://www.fca.org.uk",
    "rate": {"rps": 1.0, "burst": 1},
    "ops": {
        # THE PATH TWO-SURNAME LAW: xlsx under /publication/data/
        "daily":     {"path": "/publication/data/short-positions-daily-update.xlsx",
                      "accept": "bytes", "timeout": 180.0},
        # CSVs under /publication/documents/
        "agg_current":  {"path": "/publication/documents/aggregated-current-net-short-positions.csv",
                         "accept": "bytes", "timeout": 60.0},
        "agg_historic": {"path": "/publication/documents/aggregated-historic-net-short-positions.csv",
                         "accept": "bytes", "timeout": 120.0},
        "reportable":   {"path": "/publication/documents/uk-reportable-shares-list.csv",
                         "accept": "bytes", "timeout": 60.0},
    },
    "ttl": {"daily": 86400, "agg_current": 3600, "agg_historic": 3600,
            "reportable": 604800},
}

_NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
_RNS = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"


def _call(op, cache=None, no_cache=False):
    from ..transport import call_provider
    return call_provider(provider, op, {}, cache=cache, no_cache=no_cache)


def _meta(r):
    return {"from_cache": r["from_cache"], "fetched_at": r["fetched_at"]}


def _col_index(letters):
    n = 0
    for ch in letters:
        n = n * 26 + (ord(ch) - 64)
    return n - 1


def _xlsx_sheets(payload):
    """accept='bytes' payload (lossless latin-1 string) -> {sheet_name: rows};
    shared AND inline strings resolved (house stdlib pattern)."""
    z = zipfile.ZipFile(io.BytesIO(payload.encode("latin-1")))
    names = z.namelist()
    shared = []
    if "xl/sharedStrings.xml" in names:
        root = ET.fromstring(z.read("xl/sharedStrings.xml"))
        for si in root.findall(f"{_NS}si"):
            shared.append("".join(t.text or "" for t in si.iter(f"{_NS}t")))
    wb = ET.fromstring(z.read("xl/workbook.xml"))
    rels = ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
    rel_map = {r.get("Id"): r.get("Target") for r in rels}
    out = {}
    for sh in wb.find(f"{_NS}sheets"):
        tgt = rel_map.get(sh.get(f"{_RNS}id"), "")
        path = tgt.lstrip("/") if tgt.startswith("/") else (tgt if tgt.startswith("xl/") else "xl/" + tgt)
        try:
            root = ET.fromstring(z.read(path))
        except KeyError:
            out[sh.get("name")] = []
            continue
        rows = []
        for row in root.iter(f"{_NS}row"):
            cells = []
            for c in row.findall(f"{_NS}c"):
                idx = _col_index(re.match(r"([A-Z]+)", c.get("r", "A1")).group(1))
                while len(cells) < idx:
                    cells.append(None)
                t = c.get("t")
                if t == "s":
                    v = c.find(f"{_NS}v")
                    cells.append(shared[int(v.text)] if v is not None else None)
                elif t == "inlineStr":
                    is_ = c.find(f"{_NS}is")
                    cells.append("".join(x.text or "" for x in is_.iter(f"{_NS}t")) if is_ is not None else None)
                else:
                    v = c.find(f"{_NS}v")
                    cells.append(v.text if v is not None else None)
            rows.append(cells)
        out[sh.get("name")] = rows
    return out


def _num(v):
    if v is None or v == "":
        return None
    try:
        f = float(str(v).replace(",", "."))
        return int(f) if f == int(f) else f
    except ValueError:
        return v


def _xldate(v):
    """Excel-serial defense: pure 5-digit date cells convert from the
    1899-12-30 epoch; anything else passes through verbatim."""
    if v is None:
        return ""
    s = str(v).strip()
    if re.fullmatch(r"\d{5}(\.\d+)?", s):
        import datetime
        return (datetime.datetime(1899, 12, 30) + datetime.timedelta(days=float(s))).strftime("%Y-%m-%d")
    return s


def _int_arg(v, name, lo, hi):
    try:
        n = int(v)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="uk-fca",
                       detail=f"{name} must be an integer, got {v!r}")
    if not lo <= n <= hi:
        raise SdkError("usage_error", provider="uk-fca",
                       detail=f"{name} must be {lo}..{hi}, got {n}")
    return n


def short_history(*, offset=0, limit=100, holder=None, isin=None,
                  cache=None, no_cache=False):
    """→ {rows, total, offset, limit, as_of, filters, _meta}; the FCA daily
    net-short-positions FULL HISTORY — holder-level xlsx (Position Holder ×
    Issuer × ISIN × Net Short (%) × Position Date; 108,851 rows / 602
    holders / 921 ISINs / 2012-10-31 onward on probe day — census drifts,
    THE DRIFT LAW). THE SHEET-STAMP LAW: as_of is the sheet name's date
    ('Historic Disclosures 10.07.2026') — the file is a full re-publish.
    --holder/--isin are client-side filters (substring, case-insensitive on
    holder; exact on ISIN); offset/limit slice AFTER filtering."""
    r = _call("daily", cache=cache, no_cache=no_cache)
    sheets = _xlsx_sheets(r["data"])
    if not sheets:
        raise SdkError("upstream_unavailable", provider="uk-fca",
                       detail=("the daily xlsx carries no sheets — the artifact "
                               "shape may have moved; re-probe (tmp/probe-e23/)"))
    name = next(iter(sheets))
    rows_all = sheets[name]
    if len(rows_all) < 2:
        raise SdkError("upstream_unavailable", provider="uk-fca",
                       detail="the daily xlsx sheet is empty — re-probe (tmp/probe-e23/)")
    off = _int_arg(offset, "offset", 0, 10_000_000)
    lim = _int_arg(limit, "limit", 1, 10_000)
    hdr = rows_all[0]
    recs = []
    for cells in rows_all[1:]:
        if not cells or not any(cells):
            continue
        h = (cells[0] or "").strip() if len(cells) > 0 else ""
        recs.append({"holder": h, "issuer": (cells[1] or "").strip() if len(cells) > 1 else "",
                     "isin": (cells[2] or "").strip() if len(cells) > 2 else "",
                     "net_short_pct": _num(cells[3]) if len(cells) > 3 else None,
                     "position_date": _xldate(cells[4]) if len(cells) > 4 else ""})
    total_all = len(recs)
    if holder:
        hl = str(holder).lower()
        recs = [x for x in recs if hl in x["holder"].lower()]
    if isin:
        ix = str(isin).strip().upper()
        recs = [x for x in recs if x["isin"] == ix]
    m = re.search(r"(\d{2}\.\d{2}\.\d{4})", name)
    return {"rows": recs[off:off + lim], "total": len(recs),
            "total_unfiltered": total_all, "offset": off, "limit": lim,
            "as_of": m.group(1) if m else name,
            "filters": {"holder": holder or None, "isin": isin or None},
            "_meta": _meta(r)}


def short_aggregated(*, scope="current", cache=None, no_cache=False):
    """→ {scope, rows, total, _meta}; the FCA aggregated net-short CSVs —
    scope=current (431 rows on probe day: per-ISIN aggregated live net
    short) or scope=historic (11,700 rows: positions that became
    historical, with the lifecycle column; starts at the 2026-05-01 PS26/5
    regime change — THE PS26/5 ERA BREAK). Rows carry the upstream columns
    verbatim (BOM stripped, DD/MM/YYYY dates as published). THE DUAL-SOURCE
    LAG LAW: these CSVs run AHEAD of the daily xlsx — recent months are
    authoritative here."""
    if scope not in ("current", "historic"):
        raise SdkError("usage_error", provider="uk-fca",
                       detail="scope must be current|historic, got {!r}".format(scope))
    r = _call("agg_current" if scope == "current" else "agg_historic",
              cache=cache, no_cache=no_cache)
    text = r["data"].encode("latin-1").decode("utf-8-sig", "replace")   # THE BOM LAW
    lines = [l for l in text.splitlines() if l.strip()]
    if len(lines) < 2:
        raise SdkError("upstream_unavailable", provider="uk-fca",
                       detail=("the aggregated CSV carries no rows — the artifact "
                               "may have moved; re-probe (tmp/probe-e23/)"))
    header = [h.strip() for h in lines[0].split(",")]
    rows = []
    for line in lines[1:]:
        vals = [v.strip() for v in line.split(",")]
        rows.append(dict(zip(header, vals)))
    return {"scope": scope, "rows": rows, "total": len(rows), "_meta": _meta(r)}


def short_reportable(*, cache=None, no_cache=False):
    """→ {rows, total, _meta}; the UK reportable shares list — the universe
    of shares exempt from the short-selling ban (Share ISIN × Company ×
    Date added × Main/Other class; 1,365 rows on probe day). This is the
    short-selling universe anchor for the whole UK short column."""
    r = _call("reportable", cache=cache, no_cache=no_cache)
    text = r["data"].encode("latin-1").decode("utf-8-sig", "replace")
    lines = [l for l in text.splitlines() if l.strip()]
    if len(lines) < 2:
        raise SdkError("upstream_unavailable", provider="uk-fca",
                       detail="the reportable list carries no rows — re-probe (tmp/probe-e23/)")
    header = [h.strip() for h in lines[0].split(",")]
    rows = [dict(zip(header, [v.strip() for v in line.split(",")])) for line in lines[1:]]
    return {"rows": rows, "total": len(rows), "_meta": _meta(r)}

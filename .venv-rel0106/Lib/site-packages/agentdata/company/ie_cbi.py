"""ie_cbi — Central Bank of Ireland public net-short-positions xlsx
(0.3.80 batch E23; the short-selling/holdings vertical, source #3).

2026-11-27 probed laws (tmp/probe-e23/probe_ie_no.py, page+xlsx live):

  - THE SFVRSN ROLL LAW: the xlsx href carries a Sitecore version token
    (?sfvrsn=49c7d61d_977) that ROLLS on every republish (973 -> 977
    within the probe week) — the page is re-scraped before every file
    fetch and the full href rides the file op; pinning the token serves
    stale data forever.
  - THE STALE-TITLE LAW: the Historical tab's in-sheet title still reads
    'Table of CURRENT Significant Net Short Positions' — never gate on
    title text; the TAB NAME is the only truth (Current / Historical).
  - THE CORNER-HEADER SHAPE: one header row, title in cell A1, labels in
    B1:G1 (Position Holder / Name of the Issuer / ISIN / Net short
    position % / Position Date / Comments); data runs from row 2 in
    columns B..G; the sheet carries ~17 physical columns of which only 7
    exist — trailing empties are dropped.
  - THE FRACTION-UNIT TRAP: the 'Net short position %' column stores a
    FRACTION — 0.006 means 0.6%. Rows carry the raw value as
    net_short_position AND the honest percent as net_short_pct (=raw x
    100); never read the raw column as percent.
  - THE SERIAL-DATE LAW: date cells are Excel serials under a stdlib
    reader (openpyxl hides this) — converted from the 1899-12-30 epoch.
  - THE PYTHON-STACK LAW: the file host serves 0-byte bodies to curl —
    the urllib-based transport is the only working client.
  - Scale: Current 51 data rows / Historical 563 on probe day (counts
    drift; ride as totals).

Politeness 1 rps; TTL: page+file 1h (the token rolls with publishes).
"""
import datetime as _dt
import io
import re
import zipfile
import xml.etree.ElementTree as ET

from ..errors import SdkError

provider = {
    "id": "ie-cbi",
    "baseUrl": "https://www.centralbank.ie",
    "rate": {"rps": 1.0, "burst": 1},
    "ops": {
        "page": {"path": "/regulation/industry-market-sectors/securities-markets/"
                         "short-selling-regulation/public-net-short-positions",
                 "accept": "text", "timeout": 60.0},
        # THE SFVRSN ROLL LAW: absolute href scraped from the page rides the param
        "file": {"path": "{file_url}", "accept": "bytes", "timeout": 120.0},
    },
    "ttl": {"page": 3600, "file": 3600},
}

_NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
_RNS = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
_HREF_RE = re.compile(r'href="([^"]*table-of-significant-net-short-positions-in-shares\.xlsx\?sfvrsn=[^"]+)"')


def _call(op, params=None, cache=None, no_cache=False):
    from ..transport import call_provider
    return call_provider(provider, op, params or {}, cache=cache, no_cache=no_cache)


def _meta(r):
    return {"from_cache": r["from_cache"], "fetched_at": r["fetched_at"]}


def _col_index(letters):
    n = 0
    for ch in letters:
        n = n * 26 + (ord(ch) - 64)
    return n - 1


def _xlsx_sheets(payload):
    """accept='bytes' payload -> {sheet_name: rows}; shared AND inline
    strings resolved (house stdlib pattern)."""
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


def _xldate(v):
    """THE SERIAL-DATE LAW: pure-number date cells are Excel serials."""
    s = str(v).strip()
    if re.fullmatch(r"\d{5}(\.\d+)?", s):
        d = _dt.datetime(1899, 12, 30) + _dt.timedelta(days=float(s))
        return d.strftime("%Y-%m-%d")
    return s


def _num(v):
    if v is None or v == "":
        return None
    try:
        f = float(str(v).replace(",", "."))
        return int(f) if f == int(f) else f
    except ValueError:
        return v


def _int_arg(v, name, lo, hi):
    try:
        n = int(v)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="ie-cbi",
                       detail=f"{name} must be an integer, got {v!r}")
    if not lo <= n <= hi:
        raise SdkError("usage_error", provider="ie-cbi",
                       detail=f"{name} must be {lo}..{hi}, got {n}")
    return n


def short_positions(*, scope="current", offset=0, limit=100, holder=None, isin=None,
                    cache=None, no_cache=False):
    """→ {scope, rows, total, offset, limit, sfvrsn, _meta}; the CBI table
    of significant net short positions in shares — scope=current (51 rows
    on probe day) or scope=historical (563 rows). Rows: {holder, issuer,
    isin, net_short_position, net_short_pct, position_date, comments} —
    THE FRACTION-UNIT TRAP: net_short_position is the raw FRACTION
    (0.006), net_short_pct is the honest percent (0.6). THE STALE-TITLE
    LAW: the tab name is the scope truth, never the in-sheet title.
    --holder substring / --isin exact filter client-side; offset/limit
    slice after filtering."""
    if scope not in ("current", "historical"):
        raise SdkError("usage_error", provider="ie-cbi",
                       detail="scope must be current|historical, got {!r}".format(scope))
    pg = _call("page", cache=cache, no_cache=no_cache)
    hrefs = _HREF_RE.findall(pg["data"])
    if not hrefs:
        raise SdkError("upstream_unavailable", provider="ie-cbi",
                       detail=("the regulation page no longer links the sfvrsn-versioned "
                               "xlsx — the shape moved; re-probe (tmp/probe-e23/)"))
    href = hrefs[0]
    url = href if href.startswith("http") else provider["baseUrl"] + href
    r = _call("file", {"file_url": url}, cache=cache, no_cache=no_cache)
    sheets = _xlsx_sheets(r["data"])
    tab = "Current" if scope == "current" else "Historical"
    if tab not in sheets:
        raise SdkError("upstream_unavailable", provider="ie-cbi",
                       detail=f"the xlsx carries no {tab!r} tab — sheets={list(sheets)}; re-probe (tmp/probe-e23/)")
    off = _int_arg(offset, "offset", 0, 1_000_000)
    lim = _int_arg(limit, "limit", 1, 5_000)
    recs = []
    for cells in sheets[tab][1:]:                    # THE CORNER-HEADER SHAPE: data from row 2, cols B..G
        holder_v = (cells[1] or "").strip() if len(cells) > 1 else ""
        if not holder_v:
            continue
        raw = _num(cells[4]) if len(cells) > 4 else None
        recs.append({"holder": holder_v,
                     "issuer": (cells[2] or "").strip() if len(cells) > 2 else "",
                     "isin": (cells[3] or "").strip() if len(cells) > 3 else "",
                     "net_short_position": raw,
                     "net_short_pct": round(raw * 100, 4) if isinstance(raw, (int, float)) else raw,
                     "position_date": _xldate(cells[5]) if len(cells) > 5 else "",
                     "comments": (cells[6] or "").strip() if len(cells) > 6 else ""})
    if holder:
        hl = str(holder).lower()
        recs = [x for x in recs if hl in x["holder"].lower()]
    if isin:
        ix = str(isin).strip().upper()
        recs = [x for x in recs if x["isin"] == ix]
    m = re.search(r"sfvrsn=([^\"&]+)", url)
    return {"scope": scope, "rows": recs[off:off + lim], "total": len(recs),
            "offset": off, "limit": lim, "sfvrsn": m.group(1) if m else None,
            "filters": {"holder": holder or None, "isin": isin or None},
            "_meta": _meta(r)}

"""dk_ft — Finanstilsynet (Denmark) published net short positions
(0.3.80 batch E23; the short-selling/holdings vertical, source #5).

Provider id REUSES the legal-domain dk-ft (one host -> one politeness
bucket beats domain purity); this module declares its company-face ops
at the same 0.25 rps / burst 2 the legal module runs.

2026-11-27 probed laws (tmp/probe-e23/probe_dk_se.py + out_dk_parse.json):

  - THE MONTHLY-FILE LAW: the theme page lists month-stamped xlsx hrefs
    /Media/{id}/{yyyy-mm}-ss-over-05-pct.xlsx — exactly the two most
    recent months ride the page at any time; the latest yyyy-mm token in
    the filename is the pick, the older month ages out. The page is
    re-scraped every call; the href rides the file op (new month = new
    cache entry).
  - THE TWO-THRESHOLD FAMILY: the same page also lists
    {yyyy-mm}-ss-over-01-pct.xlsx — the 0.1% AGGREGATE matrix (4.9 MB).
    This face ships the HOLDER-LEVEL -05 file only; the -01 aggregate is
    upstream's own rollup, not re-wrapped.
  - THE FOUR-SHEET LAW: the workbook carries Dansk / English / Læs mig /
    Read me — the English sheet is parsed, Dansk is the index-identical
    fallback (never Læs mig/Read me).
  - THE INDEX-MAP LAW: the 9 columns map by POSITION (holder, holder
    CVR, issuer, issuer CVR, ISIN, short %, date, status, ID) — header
    strings differ per language sheet, indices do not.
  - THE DUAL-CVR LAW: the holder-CVR column carries FOREIGN registry ids
    verbatim ('OC444645' UK, 'GB-3598371') — no DK-format enforcement.
  - THE COMMA-DECIMAL LAW: 'Kort nettoposition (%)' ships '1,47' Danish
    decimals — converted to float 1.47 (this column IS percent, contrast
    the IE fraction-unit trap); the raw rides as short_pct_raw.
  - dd-mm-yyyy STRING dates (not serials) — carried verbatim; the
    Aktiv/Historisk column rides as status.
  - Scale: 9,328 data rows in the 2026-10 file (891,692 B) on probe day;
    full history back to 2012-11-01 lives in the same file (last row
    '01-11-2012'). Counts drift; ride as totals.

Politeness 0.25 rps burst 2 (the shared dk-ft bucket, verbatim legal); TTL page 1d, file 1d.
"""
import io
import re
import zipfile
import xml.etree.ElementTree as ET

from ..errors import SdkError

provider = {
    "id": "dk-ft",
    "baseUrl": "https://www.finanstilsynet.dk",
    "rate": {"rps": 0.25, "burst": 2},
    "ops": {
        "page": {"path": "/finansielle-temaer/kapitalmarked/short-selling/"
                         "offentliggjorte-korte-nettopositioner",
                 "accept": "text", "timeout": 60.0},
        # THE MONTHLY-FILE LAW: the scraped href rides the param
        "file": {"path": "{file_url}", "accept": "bytes", "timeout": 180.0},
    },
    "ttl": {"page": 86400, "file": 86400},
}

_NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
_RNS = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
_HREF_RE = re.compile(r'href="([^"]*-ss-over-05-pct\.xlsx)"')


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


def _pct(v):
    """THE COMMA-DECIMAL LAW: '1,47' -> 1.47."""
    if v is None or v == "":
        return None
    try:
        return float(str(v).replace(",", "."))
    except ValueError:
        return None


def _int_arg(v, name, lo, hi):
    try:
        n = int(v)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="dk-ft",
                       detail=f"{name} must be an integer, got {v!r}")
    if not lo <= n <= hi:
        raise SdkError("usage_error", provider="dk-ft",
                       detail=f"{name} must be {lo}..{hi}, got {n}")
    return n


def short_positions(*, offset=0, limit=100, holder=None, isin=None, status=None,
                    cache=None, no_cache=False):
    """→ {rows, total, offset, limit, file_month, _meta}; the Danish
    published net short positions — HOLDER-LEVEL full history (9,328 rows
    in the 2026-10 file; history back to 2012-11-01 rides the same file).
    Rows map THE INDEX-MAP LAW columns: {holder, holder_cvr, issuer,
    issuer_cvr, isin, short_pct, short_pct_raw, date, status, id} —
    short_pct is the comma-decimal converted to float (this column IS
    percent); dates dd-mm-yyyy verbatim; status Aktiv|Historisk verbatim.
    --holder substring / --isin exact / --status exact (Aktiv|Historisk)
    filter client-side; offset/limit slice after filtering."""
    pg = _call("page", cache=cache, no_cache=no_cache)
    hrefs = sorted(set(_HREF_RE.findall(pg["data"])))          # THE MONTHLY-FILE LAW pick
    if not hrefs:
        raise SdkError("upstream_unavailable", provider="dk-ft",
                       detail=("the theme page no longer lists a -ss-over-05-pct.xlsx href — "
                               "the shape moved; re-probe (tmp/probe-e23/)"))
    href = hrefs[-1]
    url = href if href.startswith("http") else provider["baseUrl"] + href
    r = _call("file", {"file_url": url}, cache=cache, no_cache=no_cache)
    sheets = _xlsx_sheets(r["data"])
    sheet = None
    for cand in ("English", "Dansk"):                          # THE FOUR-SHEET LAW
        if cand in sheets:
            sheet = sheets[cand]
            break
    if not sheet or len(sheet) < 2:
        raise SdkError("upstream_unavailable", provider="dk-ft",
                       detail=f"no English/Dansk data sheet in the workbook — sheets={list(sheets)}; re-probe (tmp/probe-e23/)")
    off = _int_arg(offset, "offset", 0, 1_000_000)
    lim = _int_arg(limit, "limit", 1, 10_000)
    recs = []
    for cells in sheet[1:]:
        holder_v = (cells[0] or "").strip() if len(cells) > 0 else ""
        if not holder_v:
            continue
        try:
            rid = int(cells[8]) if len(cells) > 8 and cells[8] not in (None, "") else None
        except (TypeError, ValueError):
            rid = cells[8] if len(cells) > 8 else None
        recs.append({"holder": holder_v,
                     "holder_cvr": (cells[1] or "").strip() if len(cells) > 1 else "",
                     "issuer": (cells[2] or "").strip() if len(cells) > 2 else "",
                     "issuer_cvr": (cells[3] or "").strip() if len(cells) > 3 else "",
                     "isin": (cells[4] or "").strip() if len(cells) > 4 else "",
                     "short_pct": _pct(cells[5]) if len(cells) > 5 else None,
                     "short_pct_raw": (cells[5] or "").strip() if len(cells) > 5 else "",
                     "date": (cells[6] or "").strip() if len(cells) > 6 else "",
                     "status": (cells[7] or "").strip() if len(cells) > 7 else "",
                     "id": rid})
    if holder:
        hl = str(holder).lower()
        recs = [x for x in recs if hl in x["holder"].lower()]
    if isin:
        ix = str(isin).strip().upper()
        recs = [x for x in recs if x["isin"] == ix]
    if status:
        recs = [x for x in recs if x["status"] == str(status).strip()]
    m = re.search(r"(\d{4}-\d{2})-ss-over-05-pct\.xlsx$", url)
    return {"rows": recs[off:off + lim], "total": len(recs),
            "offset": off, "limit": lim,
            "file_month": m.group(1) if m else url,
            "filters": {"holder": holder or None, "isin": isin or None,
                        "status": status or None},
            "_meta": _meta(r)}

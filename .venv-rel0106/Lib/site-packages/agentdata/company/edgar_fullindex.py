"""edgar_fullindex — SEC EDGAR full-index quarterly form.gz roster (keyless).

2026-12-03 probed live (tmp/probe-e27-compose/ — e27live1.mjs magic, e27live2.mjs
decompressed head, dbg_fullindex.py full parse): www.sec.gov/Archives/edgar/full-index/
{Y}/QTR{n}/form.gz — ONE ~4.8MB gz per quarter, the DISSEMINATION master for the
quarter: every filing accession of every form type (302,570 rows on 2026q3, 11,812 of
them 13F family: 9,442 13F-HR / 406 13F-HR/A / 1,949 13F-NT / 15 13F-NT/A). The roster
face answers WHO FILED (form|company|cik|date|path per row); what a 13F filer actually
holds lives in us_sec_13f_holdings (per-CIK information table), what a 10-K/10-Q
contains lives in edgar_fsds — this face is the quarter's filing CENSUS, not a body.

PREAMBLE LAW (pinned from the decompressed head): the file opens with a fixed preamble
(Description / Last Data Received / Comments / Anonymous FTP / blank lines) ending at
the formatted column header line 'Form Type   Company Name  ...  File Name'. The parser
anchors on the 'Form Type' header line, never on a line count — a preamble-length change
cannot shift the data.

DUAL-DELIMITER LAW (2026-12-03 live pin, the fixture-first near-miss of this batch): the
CURRENT quarter's form.gz is SPACE-ALIGNED — fields padded with multi-space runs, no
pipes anywhere (302,580 lines, zero '|' on 2026q3) — while archived quarters answer pipe
quintuples FORM|COMPANY|CIK|DATE|PATH. One delimiter assumption fails half the span.
The space branch peels from the RIGID RIGHT TAIL (LABELS-DON'T-BOUND law: the header
labels sit inside wider columns and a long company name shifts the tail — label
positions and a 2+-space split both corrupt names, only the peel is safe): path (no
spaces, ends .txt) <- ISO date <- digit CIK; everything left is form (first token) +
company VERBATIM (internal double spaces and digits survive). Rows failing the shape
(dashes rule, ragged) are decode artifacts, never data.

FAMILY LAW: form='13F' is the family prefix — 13F-HR + 13F-HR/A + 13F-NT + 13F-NT/A
in one ask (exact member names filter to the single form). 13F-NT(/A) = the
zero-holdings activity signal (an institutional position report with no holdings —
a quarter-over-quarter diff reads it as 'account restructure, positions closed').

NO FLOOR LAW: the quarterly zips reach back to the mid-1990s but the true first
quarter is NOT pinned locally — a quarter before the index exists answers upstream
404 (notFound) honestly. TTL 24h: closed quarters are frozen, but the CURRENT
quarter's form.gz grows all quarter — one day is the freshest safe reuse.

SEC fair access: declared UA, 5/5 bucket — the www.sec.gov family's SIXTH member; the
host bucket is shared per-hostname inside the official 10 req/s.
"""
import gzip
import re

from ..errors import SdkError

provider = {
    "id": "edgar_fullindex",
    "baseUrl": "https://www.sec.gov",
    "rate": {"rps": 5, "burst": 5},
    "ops": {
        "form_index": {"path": "/Archives/edgar/full-index/{y}/QTR{n}/form.gz",
                       "accept": "bytes", "notFound": [404], "timeout": 120.0},
    },
    "ttl": {"form_index": 24 * 3600},
}

_HEADER_ANCHOR = "Form Type"
_FORM_CHOICES = ("13F", "13F-HR", "13F-HR/A", "13F-NT", "13F-NT/A")
_13F_FAMILY = ("13F-HR", "13F-HR/A", "13F-NT", "13F-NT/A")

# RIGHT-ANCHORED PEEL: the line's tail is rigid — path (never contains spaces, ends
# .txt) then ISO date then the digit CIK, each separated by 2+ spaces. Everything left
# of the CIK is form (first token, never contains spaces) + company VERBATIM (internal
# double spaces and digits survive — they killed both the label-cut and the
# split-on-2+-spaces designs; only the peel keeps the name whole).
_ROW_RE = re.compile(r"^\s*(\S.*?)\s{2,}(\d+)\s+(\d{4}-\d{2}-\d{2})\s+(\S+)$")


def _space_row(ln):
    """One space-aligned line -> 5-tuple, or None when it fails validation (dashes rule,
    blank, short, ragged — decode artifacts, never data)."""
    m = _ROW_RE.match(ln.rstrip())
    if m is None:
        return None
    head, cik, filed, path = m.groups()
    if "/" not in path or not path.endswith(".txt"):
        return None
    bits = head.split(None, 1)
    if len(bits) != 2:
        return None
    return (bits[0], bits[1], cik, filed, path)


def parse_form_index(raw_bytes):
    """form.gz bytes -> row dicts {form, company, cik, filed, path}. Dual delimiter:
    pipe quintuples (archived quarters) XOR right-anchored space peel (current
    quarters). Magic-checked BEFORE decompress — a drifted upstream answering HTML
    200 must never reach the row parser."""
    blob = raw_bytes if isinstance(raw_bytes, bytes) else str(raw_bytes).encode("latin-1")
    if blob[:2] != b"\x1f\x8b":
        raise SdkError("upstream_unavailable", provider="edgar_fullindex",
                       detail=f"form.gz answered a non-gzip body (magic {blob[:2].hex()}) — "
                              "upstream shape drifted")
    text = gzip.decompress(blob).decode("latin-1")
    lines = text.split("\n")
    start = None
    for i, ln in enumerate(lines):
        if ln.startswith(_HEADER_ANCHOR):
            start = i + 1
            break
    if start is None:
        raise SdkError("upstream_unavailable", provider="edgar_fullindex",
                       detail="form.gz preamble drifted — the 'Form Type ... File Name' "
                              "header line is gone; refusing to guess where data starts")
    rows = []
    saw_pipe = False
    for ln in lines[start:]:
        ln = ln.rstrip("\r")
        if not ln:
            continue
        if "|" in ln:
            saw_pipe = True
            parts = ln.split("|")
            if len(parts) != 5:
                continue
        else:
            parts = _space_row(ln)
            if parts is None:
                continue
        rows.append({"form": parts[0], "company": parts[1], "cik": parts[2],
                     "filed": parts[3], "path": parts[4]})
    if not rows and not saw_pipe:
        raise SdkError("upstream_unavailable", provider="edgar_fullindex",
                       detail="form.gz header found but no row survived either delimiter "
                              "branch — refusing to answer an empty quarter")
    return rows


def _row_public(row):
    """path -> accession + absolute URL (the .txt stem IS the accession)."""
    fname = row["path"].rsplit("/", 1)[-1]
    accession = fname[:-4] if fname.endswith(".txt") else fname
    return {"form": row["form"], "company": row["company"], "cik": row["cik"],
            "filed": row["filed"], "path": row["path"],
            "accession": accession, "url": "https://www.sec.gov/" + row["path"]}


def fetch_quarter_filings(year, quarter, *, form="13F", cik=None, limit=200,
                          cache=None, no_cache=False):
    """One quarter's form.gz -> the filtered roster. form='13F' = the four-member family;
    an exact member name filters to it. cik (optional) narrows to one filer. The FULL
    form census rides back as form_counts — one pass, every quarter's composition free."""
    from ..transport import call_provider

    if form not in _FORM_CHOICES:
        raise SdkError("usage_error", provider="edgar_fullindex",
                       detail=f"form must be one of {', '.join(_FORM_CHOICES)} "
                              f"('13F' = the whole family), got \"{form}\"")
    r = call_provider(provider, "form_index", {"y": year, "n": quarter},
                      cache=cache, no_cache=no_cache)
    rows = parse_form_index(r["data"])
    family = form == "13F"
    needle = str(int(str(cik).strip())) if cik not in (None, "") else None
    counts = {}
    hits = []
    scanned = 0
    for row in rows:
        scanned += 1
        f = row["form"]
        counts[f] = counts.get(f, 0) + 1
        if family:
            if f not in _13F_FAMILY:
                continue
        elif f != form:
            continue
        if needle and row["cik"].lstrip("0") != needle:
            continue
        hits.append(_row_public(row))
    return {
        "quarter": f"{year}q{quarter}",
        "form": form,
        "total_matched": len(hits),
        "scanned_rows": scanned,
        "form_counts": counts,
        "limit_applied": int(limit),
        "rows": hits[:int(limit)],
        "params": {"y": year, "n": quarter, "form": form, "cik": cik,
                   "limit": int(limit)},
        "_meta": r,
    }

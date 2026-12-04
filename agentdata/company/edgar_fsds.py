"""edgar_fsds — SEC DERA Financial Statement Data Sets (keyless quarterly bulk zip).

2026-12-03 probed live (tmp/probe-e27-compose/e27live1.mjs): the quantitative bulk line
under the structured XBRL faces — quarterly zips at www.sec.gov/files/dera/data/
financial-statement-data-sets/{Y}q{N}.zip (200 full ~65MB, 206 Range verified; NOT under
/Archives/edgar/data/ — that host path does not serve this bulk). Contents, tab-separated
latin-1, header-driven: sub.txt (filer roster ~6,516 rows x 36 cols — the filing-level
metadata: adsh/cik/name/sic/countryba/st/cityba/period/form/fp/fy/filed...), num.txt
(~3.9M fact rows x 8 cols adsh/tag/version/ddate/qtrs/uom/value/footnote — STREAMED
line-by-line through zipfile.open, never loaded whole), pre.txt (presentation), tag.txt
(taxonomy metadata). QUARTER WINDOW LAW: the zip covers the FILING quarter; fp/fy on a
sub row are the filing's own fiscal labels — read fact periods off num ddate (and the
sub period), never off fy/fp. 2009q1 = the first published quarter (earlier is a
local usage_error; the upstream answers a wrong quarter 404 honestly).

CIK JOIN LAW: num.txt carries NO cik column — the join is adsh -> sub. A --cik query
first resolves that CIK's filing adsh set from sub.txt, then scans num.txt for rows
whose adsh is in the set (cik compare zero-stripped: EDGAR pads to 10, callers don't).

SEC fair access: declared UA, 5/5 bucket — the www.sec.gov family's FIFTH member
(edgar_cik + edgar_fts + edgar_xbrl + edgar_arch + edgar_fsds), the host bucket is
shared per-hostname inside the official 10 req/s. TTL 7d (a published quarter zip is
frozen history; the SEC reissues only on correction).
"""
import csv
import io
import re
import zipfile

from ..errors import SdkError

provider = {
    "id": "edgar_fsds",
    "baseUrl": "https://www.sec.gov",
    "rate": {"rps": 5, "burst": 5},
    "ops": {
        "quarter_zip": {"path": "/files/dera/data/financial-statement-data-sets/{y}q{n}.zip",
                        "accept": "bytes", "notFound": [404], "timeout": 300.0},
    },
    "ttl": {"quarter_zip": 7 * 86400},
}

_QUARTER_RE = re.compile(r"^(\d{4})[qQ]([1-4])$")
_MIN_YEAR = 2009

_SUB_FIELDS = ("adsh", "cik", "name", "sic", "countryba", "st", "cityba",
               "period", "form", "fp", "fy", "filed")
_NUM_FIELDS = ("adsh", "tag", "version", "ddate", "qtrs", "uom", "value", "footnote")


def parse_quarter(value):
    """--quarter 2026q3 -> (2026, 3); accepts q/Q, rejects anything else locally."""
    m = _QUARTER_RE.match(str(value or "").strip())
    if not m:
        raise SdkError("usage_error", provider="edgar_fsds",
                       detail=f"quarter must look like 2026q3 (year + quarter 1-4), got \"{value}\"")
    y, q = int(m.group(1)), int(m.group(2))
    if y < _MIN_YEAR:
        raise SdkError("usage_error", provider="edgar_fsds",
                       detail=f"financial-statement-data-sets starts {_MIN_YEAR}q1 (got {y}q{q})")
    return y, q


def _zip_from_response(r):
    """ext-9 latin-1 round-trip -> zipfile. Magic check BEFORE open: a drifted upstream
    could answer HTML with a 200 — never let a non-zip body reach the parser."""
    blob = r["data"]
    if isinstance(blob, str):
        blob = blob.encode("latin-1")
    if blob[:4] != b"PK\x03\x04":
        raise SdkError("upstream_unavailable", provider="edgar_fsds",
                       detail=f"financial-statement-data-sets answered a non-zip body "
                              f"(magic {blob[:4].hex()}) — upstream shape drifted")
    return zipfile.ZipFile(io.BytesIO(blob))


def _tab_stream(zf, member):
    fh = zf.open(member)
    return csv.reader(io.TextIOWrapper(fh, encoding="latin-1", newline=""), delimiter="\t")


def _rows(reader):
    """header-driven dict rows; ragged (short) lines skipped — the files are clean tab
    grids, a short line is a decode artifact, never data."""
    head = [h.strip() for h in next(reader)]
    for rec in reader:
        if len(rec) < len(head):
            continue
        yield dict(zip(head, rec))


def sub_roster(zf):
    """sub.txt -> the filer roster, projected to the twelve metadata fields (values
    verbatim upstream strings; empty string -> None)."""
    out = []
    for row in _rows(_tab_stream(zf, "sub.txt")):
        out.append({k: (row.get(k) or None) for k in _SUB_FIELDS})
    return out


def fetch_quarter(year, quarter, *, cik=None, tag=None, form=None, limit=50,
                  cache=None, no_cache=False):
    """One quarter zip -> roster mode (no cik: the sub roster, limit-capped) or facts
    mode (cik given: that CIK's filing(s) + the num.txt facts joined via adsh, STREAMED
    — the 3.9M-row fact file is never loaded whole; matched count is exact because the
    stream always runs to the end)."""
    from ..transport import call_provider

    r = call_provider(provider, "quarter_zip", {"y": year, "n": quarter},
                      cache=cache, no_cache=no_cache)
    zf = _zip_from_response(r)
    sub = sub_roster(zf)
    form_counts = {}
    for s in sub:
        f = s["form"] or ""
        form_counts[f] = form_counts.get(f, 0) + 1

    out = {
        "quarter": f"{year}q{quarter}",
        "sub_rows": len(sub),
        "form_counts": form_counts,
        "mode": "roster",
        "rows": [], "limit_applied": int(limit), "total_matched": 0,
        "num_rows_scanned": None, "facts_truncated": False,
        "params": {"y": year, "n": quarter, "cik": cik, "tag": tag, "form": form,
                   "limit": int(limit)},
        "_meta": r,
    }

    roster = sub
    if form:
        roster = [s for s in sub if (s["form"] or "") == form]
    if cik:
        cik_needle = str(int(cik))
        filings = [s for s in sub if (s["cik"] or "").lstrip("0") == cik_needle]
        out["mode"] = "facts"
        out["filings"] = filings
        adshs = {s["adsh"] for s in filings if s["adsh"]}
        # the stream ALWAYS runs to the end — num_rows_scanned and total_matched stay
        # exact even when the payload wall truncates the rows (a partial scan would
        # present a mid-file cut as the register's truth)
        facts_all, scanned = [], 0
        for row in _rows(_tab_stream(zf, "num.txt")):
            scanned += 1
            if row.get("adsh") not in adshs:
                continue
            if tag and row.get("tag") != tag:
                continue
            facts_all.append({k: (row.get(k) or None) for k in _NUM_FIELDS})
        out["rows"] = facts_all[:int(limit)]
        out["total_matched"] = len(facts_all)
        out["facts_truncated"] = len(facts_all) > int(limit)
        out["num_rows_scanned"] = scanned
    else:
        out["rows"] = roster[:int(limit)]
        out["total_matched"] = len(roster)
    return out

"""us_scorecard — U.S. Department of Education College Scorecard: the most-recent-cohorts
field-of-study file — institution x CIP program x credential level with the debt and earnings
outcomes (keyless).

training face (born 0.3.122 = batch E56 under company; moved to the training domain at its 0.3.124 founding,
batch E58; the training-line batch; probes tmp/probe-e56/).

`us_scorecard_field_of_study --q "data science"` / `--unitid 100654` / `--cipcode 1107`

THE VERSION-IS-IN-THE-NAME LAW (probed 2026-12-24): the download host is
https://ed-public-download.scorecard.network/downloads/ (the old app.cloud.gov host no longer
exists); the file names carry the release date — Most-Recent-Cohorts-Field-of-Study_10152026.zip
(33.9 MB) — and the scorecard data page (collegescorecard.ed.gov/data) links the current names,
so the face reads the page first (cached 24 h), takes the current link, and never hardcodes a
date. The download host answers robots.txt 404 (open).

THE WHOLE-FILE LAW: the zip is fetched whole (34 MB), cached 7 days under its URL, and parsed
with the standard library only — streamed row by row (the CSV is 223,587 rows x 230 columns,
197.7 MB uncompressed, so nothing is materialized whole: the header plus the projected window).

THE FIELD-OF-STUDY PROJECTION LAW: the default projection is the identity and outcome core —
UNITID, OPEID6, INSTNM, CONTROL, CIPCODE, CIPDESC, CREDLEV, CREDDESC, IPEDSCOUNT1/2, the debt
triple (DEBT_ALL_STGP_ANY_N / _MEAN / _MDN), the earnings medians (the high-credential pair
EARN_MDN_HI_1YR / HI_2YR, then the 4-year and 5-year medians EARN_MDN_4YR / 5YR) with the counts
EARN_COUNT_WNE_1YR/4YR/5YR and the national medians EARN_MDN_1YR_NAT/4YR_NAT/5YR_NAT — 22 columns
measured in the 2026 release; --fields takes any subset of the 230 columns (e.g. EARN_MDN_7YR,
EARN_MDN_1YR, DEBT_ALL_PP_ANY_MDN). Values
are verbatim, INCLUDING the privacy-suppression code `PS` (a suppressed cell stays `PS`, never 0).

Licence: no licence statement found — the U.S. Department of Education notices page answers an
Azure WAF 403 from this egress; no licence key is pinned.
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

_BASE = "https://collegescorecard.ed.gov"
_DL_RE = re.compile(r'https://ed-public-download\.scorecard\.network/downloads/Most-Recent-Cohorts-Field-of-Study_\d+\.zip')
_LIMIT_CAP = 500
_CORE = ("UNITID", "OPEID6", "INSTNM", "CONTROL", "CIPCODE", "CIPDESC", "CREDLEV", "CREDDESC",
         "IPEDSCOUNT1", "IPEDSCOUNT2", "DEBT_ALL_STGP_ANY_N", "DEBT_ALL_STGP_ANY_MEAN", "DEBT_ALL_STGP_ANY_MDN",
         "EARN_MDN_HI_1YR", "EARN_MDN_HI_2YR", "EARN_MDN_4YR", "EARN_MDN_5YR", "EARN_COUNT_WNE_1YR",
         "EARN_COUNT_WNE_4YR", "EARN_COUNT_WNE_5YR", "EARN_MDN_1YR_NAT", "EARN_MDN_4YR_NAT", "EARN_MDN_5YR_NAT")

provider = {
    "id": "us_scorecard",
    "baseUrl": _BASE,
    "rate": {"rps": 0.5, "burst": 2},
    "ops": {
        "data_page": {"path": "/data", "ttl": 24 * 3600, "timeout": 60.0, "accept": "text",
                      "headers": {"Accept": "text/html"}},
        "file": {"path": "{file_url}", "notFound": [404], "ttl": 7 * 24 * 3600, "timeout": 900.0,
                 "accept": "bytes"},
    },
    "ttl": {},
}


def _snake(name):
    s = re.sub(r"(?<=[a-z])(?=[A-Z])", "_", str(name))      # camelCase only; EARN_MDN_HI_1YR keeps 1YR
    return re.sub(r"[^A-Za-z0-9]+", "_", s).strip("_").lower() or "col"


def _latest(cache, no_cache):
    """THE VERSION-IS-IN-THE-NAME LAW: the current field-of-study file URL from the data page."""
    from ..transport import call_provider

    r = call_provider(provider, "data_page", {}, cache=cache, no_cache=no_cache)
    m = _DL_RE.search(r["data"] or "")
    if not m:
        raise SdkError("upstream_unavailable", provider="us_scorecard",
                       detail="the scorecard data page no longer links a Most-Recent-Cohorts-Field-of-Study zip "
                              "(shape drift — the download may have moved)")
    return m.group(0), r


def field_of_study_raw(*, q=None, unitid=None, cipcode=None, credlev=None, fields=None, limit=20, offset=0,
                       cache=None, no_cache=False) -> dict:
    """-> {file, source_url, count, matched_total, rows_total, columns, fields, projection, rows[],
    params, _meta}. Filters: unitid (exact), cipcode (exact, as written upstream: 4 digits without
    the dot, e.g. 1107), credlev (exact: 3 Bachelor's …), q (lowercase substring over the projected
    row — the slow path reads the whole file)."""
    from ..transport import call_provider

    try:
        lim, off = int(limit), int(offset)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="us_scorecard", detail="limit and offset must be integers")
    if not 1 <= lim <= _LIMIT_CAP:
        raise SdkError("usage_error", provider="us_scorecard", detail=f"limit must be 1-{_LIMIT_CAP}, got {lim}")
    if off < 0:
        raise SdkError("usage_error", provider="us_scorecard", detail="offset must be >= 0")
    url, pr = _latest(cache, no_cache)
    r = call_provider(provider, "file", {"file_url": url}, cache=cache, no_cache=no_cache)
    body = r["data"]
    if isinstance(body, str):
        body = body.encode("latin-1")
    try:
        z = zipfile.ZipFile(io.BytesIO(bytes(body)))
    except zipfile.BadZipFile:
        raise SdkError("upstream_unavailable", provider="us_scorecard", detail="the scorecard file did not answer a zip archive")
    csvs = [n for n in z.namelist() if n.lower().endswith(".csv")]
    if not csvs:
        raise SdkError("upstream_unavailable", provider="us_scorecard", detail="the scorecard zip carries no CSV member")
    member = csvs[0]
    want = [_snake(str(f).strip()) for f in str(fields).split(",") if str(f).strip()] if fields else None
    filters = {k: (None if v in (None, "") else str(v).strip()) for k, v in
               (("UNITID", unitid), ("CIPCODE", cipcode), ("CREDLEV", credlev))}
    matched = 0
    out = []
    with z.open(member) as fh:
        head = fh.read(3)                                    # the BOM probe: 3 bytes, not the member
        fh.seek(0)
        enc = "utf-8-sig" if head == b"\xef\xbb\xbf" else "utf-8"
        reader = csv.reader(io.TextIOWrapper(fh, encoding=enc, newline=""))
        header = next(reader)
        idx = [(i, _snake(c), c) for i, c in enumerate(header)]
        if want:
            proj, projection = want, "fields"
            keep = [(i, snake) for i, snake, _orig in idx if snake in set(want)]
        else:
            proj = [_snake(c) for c in _CORE if c in header]
            projection = "core" if proj else "head"
            if not proj:
                proj = [_snake(c) for c in header[:19]]
            keep = [(i, snake) for i, snake, orig in idx if orig in set(_CORE)]
            if not keep:
                keep = [(i, snake) for i, snake, _orig in idx][:19]
        ql = str(q).strip().lower() if q is not None else None
        f_keep = [(i, filters[orig]) for i, _, orig in idx if orig in filters and filters[orig] is not None]
        for row in reader:
            if any((row[i] if i < len(row) else "") != v for i, v in f_keep):
                continue
            if ql is not None and not any(ql in (row[i] if i < len(row) else "").lower() for i, _ in keep):
                continue
            matched += 1
            if off < matched <= off + lim:
                out.append({snake: (row[i] if i < len(row) and row[i] != "" else None) for i, snake in keep})
    return {"file": url.rsplit("/", 1)[-1], "source_url": url, "member": member, "count": len(out),
            "matched_total": matched, "rows_total": None, "columns": [_snake(c) for c in header],
            "fields": [_snake(c) for c in proj], "projection": projection, "rows": out,
            "params": {"q": q, "unitid": unitid, "cipcode": cipcode, "credlev": credlev, "fields": fields,
                       "limit": lim, "offset": off}, "_meta": r}

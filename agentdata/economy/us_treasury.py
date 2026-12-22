# -*- coding: utf-8 -*-
"""us_treasury — U.S. Treasury Fiscal Data (api.fiscaldata.treasury.gov; keyless, no registration).

Two faces:
  * us_treasury_tables — the frozen endpoint catalogue (184 endpoints in 53 datasets, enumerated
                         from the publisher's own List of Endpoints — see _us_treasury_catalogue.py)
  * us_treasury_data   — one table query: filters, column projection, sort, paging

Channel decisions, each read or measured first-hand 2026-12-17 (tmp/probe-centralbanks-03116/):
  * robots: api.fiscaldata.treasury.gov/robots.txt answers 404 with the 9-byte body "Not Found"
    — no robots file. No Crawl-delay anywhere.
  * THE ROOT LAW: the docs print "every API URL begins with the base URL
    https://api.fiscaldata.treasury.gov/services/api/fiscal_service" — the endpoint column alone
    (the docs' own example URL style "/v2/accounting/od/avg_interest_rates") answers 404 on the
    host root. Every endpoint is versioned in its path, and a table lives in exactly one
    version: /v1/accounting/od/debt_to_penny and /v2/accounting/dts/operating_cash_balance both
    answer 404 (the first probe round read 404s as "page size refused" — it was a v2 table asked
    on the v1 path).
  * THE ONE-WALL LAW: EVERY invalid request answers HTTP 404 with the same 9-byte text/plain
    body "Not Found" — an unknown table, a filter on a field the table lacks, an unknown
    operator, an unknown sort or fields column, page[size] over 10,000, page[number] 0 or past
    the last page. The docs promise 400 "Request was malformed" for malformed requests; none was
    ever seen. So the table, the page bounds and the filter grammar are walled BEFORE the wire,
    and a 404 that still comes back is reported with what it can mean.
  * THE PAGE-CAP LAW: page[size] 100 / 500 / 1,000 / 2,000 / 5,000 / 10,000 answer 200,
    10,001 answers 404; page[number] 0 answers 404, a page past the last answers 404.
  * THE FILTER LAW: "field:operator:value"; several filter= parameters AND together, and so do
    comma-joined clauses; operators measured working: eq, gt, gte, lt, lte, in:(a,b). like,
    ilike and not:in:(…) answer 404 (2026-12-17, avg_interest_rates) — refused here.
  * THE SILENT-BAD-DATE LAW: an impossible date (record_date:gte:2026-13-40) answers 200 with
    zero rows and total-count 0 — not an error. A filter that legitimately matches nothing
    answers the same. The face validates calendar dates locally so a typo is never read as
    "no data".
  * THE STRING-VALUE LAW: every value arrives as a string — "4.101", "40888775757971.03",
    record_date "2026-11-30"; meta carries labels / dataTypes / dataFormats per column. Nothing
    is coerced: the strings and the meta travel together.
  * meta = {count (this page), total-count, total-pages, labels, dataTypes, dataFormats};
    links = {self, first, prev, next, last} — the next value is a QUERY SUFFIX
    ("&page%5Bnumber%5D=2&page%5Bsize%5D=3"), not a URL. format=xml also answers (application/xml);
    format=csv answers text/csv; "columns" is accepted and ignored.
  * avg_interest_rates (v2) is monthly: the newest record measured 2026-11-30.
Rate: none published — a plain 1 rps / burst 2 here. TTL: data 1h (the tables face is offline).
Licence: the API documentation's "License and Authorization" section
(fiscaldata.treasury.gov/api-documentation/, read through a real browser 2026-12-17 — the page
is client-rendered), verbatim: "The U.S. Department of the Treasury, Bureau of the Fiscal Service
is committed to providing open data as part of its mission to promote the financial integrity and
operational efficiency of the federal government. The data is offered free, without restriction,
and available to copy, adapt, redistribute, or otherwise use for non-commercial or commercial
purposes." The same page: "Our API is open, meaning that it does not require a user account or
registration for a token." The statement names no attribution condition and does not use the
words "public domain"; the licence key is the tier, the note carries the words.
"""
import re
from datetime import date as _date

from ..errors import SdkError
from . import _us_treasury_catalogue as _cat

_BASE = "https://api.fiscaldata.treasury.gov/services/api/fiscal_service"

provider = {
    "id": "us_treasury",
    "baseUrl": _BASE,
    "rate": {"rps": 1, "burst": 2},
    "ops": {
        # the endpoint path carries slashes — path_safe keeps them (the E12/E18 path law)
        "data": {"path": "{endpoint}", "path_safe": "/", "notFound": [404], "timeout": 60.0},
    },
    "ttl": {"data": 3600},
}

MAX_PAGE_SIZE = 10000            # THE PAGE-CAP LAW
OPERATORS = ("eq", "gt", "gte", "lt", "lte", "in")
_REFUSED_OPERATORS = ("like", "ilike", "not", "ne")   # measured 404 on 2026-12-17
_FIELD_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]{0,63}")
_DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}")
_BY_PATH = {e: (d, t, e, x) for d, t, e, x in _cat.ENDPOINTS}
_BY_TAIL = {e.rsplit("/", 1)[-1]: (d, t, e, x) for d, t, e, x in _cat.ENDPOINTS}


def _usage(detail):
    return SdkError("usage_error", provider="us_treasury", detail=detail)


def resolve_endpoint(table):
    """'v2/accounting/od/debt_to_penny', '/v2/…' or the unique tail 'debt_to_penny' -> the path."""
    t = "/" + str(table or "").strip().strip("/")
    if not t.strip("/"):
        raise _usage("--table is required (list the tables with us_treasury_tables)")
    if _FIELD_RE.fullmatch(t[1:]):                    # a bare tail — every tail is unique
        hit = _BY_TAIL.get(t[1:])
    else:
        hit = _BY_PATH.get(t)
    if hit is None:
        needle = t.rsplit("/", 1)[-1].lower()
        close = [e for e in _BY_PATH if needle in e.rsplit("/", 1)[-1].lower()][:5]
        raise _usage(f"Fiscal Data has no endpoint {table!r} — the 184 endpoints are frozen from the "
                     f"publisher's own table (us_treasury_tables); every endpoint is versioned in its "
                     f"path, e.g. /v2/accounting/od/debt_to_penny"
                     + (f"; closest: {', '.join(close)}" if close else ""))
    return hit[2]


def _valid_date(s):
    try:
        return _date.fromisoformat(s) is not None
    except ValueError:
        return False


def _filters(filters):
    """['field:op:value', ...] -> the validated list; THE FILTER LAW + THE SILENT-BAD-DATE LAW."""
    out = []
    for raw in filters or []:
        parts = str(raw).split(":", 2)
        if len(parts) != 3:
            raise _usage(f"--filter takes field:operator:value (e.g. record_date:gte:2026-10-01 or "
                         f"security_type_desc:in:(Marketable,Bond)); got {raw!r}")
        field, op, value = (p.strip() for p in parts)
        if not _FIELD_RE.fullmatch(field):
            raise _usage(f"--filter field must be a column id (letters, digits, underscore); got {field!r}")
        if op in _REFUSED_OPERATORS or op.replace(":", "") in _REFUSED_OPERATORS:
            raise _usage(f"--filter operator {op!r} is not served by Fiscal Data — measured 2026-12-17: "
                         f"like / ilike / not:in answer the same 404 as an unknown table; the operators "
                         f"that work are {', '.join(OPERATORS)}")
        if op not in OPERATORS:
            raise _usage(f"--filter operator must be one of {', '.join(OPERATORS)}; got {op!r}")
        if not value:
            raise _usage(f"--filter {field}:{op}: carries no value")
        if op == "in":
            if not (value.startswith("(") and value.endswith(")")) or not value[1:-1].strip():
                raise _usage(f"--filter …:in: takes a parenthesised list — in:(a,b); got {value!r}")
            dates = [v.strip() for v in value[1:-1].split(",") if _DATE_RE.fullmatch(v.strip())]
        else:
            dates = [value] if _DATE_RE.fullmatch(value) else []
        for d in dates:
            if not _valid_date(d):
                raise _usage(f"--filter date {d!r} is not a calendar date — Fiscal Data answers an "
                             f"impossible date with 200 and zero rows (THE SILENT-BAD-DATE LAW), so it is "
                             f"refused here")
        out.append(f"{field}:{op}:{value}")
    return out


def _csv_list(value, flag):
    if value is None:
        return None
    items = value if isinstance(value, (list, tuple)) else str(value).split(",")
    items = [str(x).strip() for x in items if str(x).strip()]
    for x in items or []:
        name = x[1:] if x[:1] in "+-" and flag == "--sort" else x
        if not _FIELD_RE.fullmatch(name):
            raise _usage(f"{flag} takes column ids{', each optionally -prefixed for descending' if flag == '--sort' else ''}; got {x!r}")
    return items or None


def tables_raw(search=None, dataset=None, limit=50, offset=0):
    """the frozen catalogue, filtered locally (no wire call)"""
    needle = str(search).strip().lower() if search else None
    dsn = str(dataset).strip().lower() if dataset else None
    rows = []
    for ds, table, ep, desc in _cat.ENDPOINTS:
        if dsn and dsn not in ds.lower():
            continue
        if needle and needle not in " ".join((ds, table, ep, desc)).lower():
            continue
        rows.append({"endpoint": ep, "version": ep.split("/")[1], "table": ep.rsplit("/", 1)[-1],
                     "table_name": table, "dataset": ds, "description": desc})
    try:
        off, lim = int(offset), int(limit)
    except (TypeError, ValueError):
        raise _usage("--limit / --offset must be integers")
    if off < 0 or not 1 <= lim <= 20000:
        raise _usage("--limit must be 1-20000 and --offset at least 0")
    return {"rows": rows[off:off + lim], "count": len(rows), "offset": off, "limit": lim,
            "catalogue": {"endpoints": len(_cat.ENDPOINTS), "datasets": len({x[0] for x in _cat.ENDPOINTS}),
                          "frozen": _cat.FROZEN, "source": _cat.SOURCE},
            "params": {"search": needle, "dataset": dsn, "limit": lim, "offset": off},
            "_meta": None}


def data_raw(table, filters=None, fields=None, sort=None, page_size=100, page_number=1,
             cache=None, no_cache=False):
    from ..transport import call_provider

    endpoint = resolve_endpoint(table)
    flt = _filters(filters)
    cols = _csv_list(fields, "--fields")
    srt = _csv_list(sort, "--sort")
    try:
        size, number = int(page_size), int(page_number)
    except (TypeError, ValueError):
        raise _usage("--page-size / --page-number must be integers")
    if not 1 <= size <= MAX_PAGE_SIZE:
        raise _usage(f"--page-size must be 1-{MAX_PAGE_SIZE:,} (page[size] over {MAX_PAGE_SIZE:,} answers "
                     f"the same 404 as an unknown table — measured); got {page_size!r}")
    if number < 1:
        raise _usage(f"--page-number starts at 1 (page[number]=0 answers 404 — measured); got {page_number!r}")
    params = {"endpoint": endpoint, "format": "json", "page[size]": size, "page[number]": number}
    if flt:
        params["filter"] = flt                 # repeated parameters AND together
    if cols:
        params["fields"] = ",".join(cols)
    if srt:
        params["sort"] = ",".join(srt)
    try:
        r = call_provider(provider, "data", params, cache=cache, no_cache=no_cache)
    except SdkError as e:
        if e.code == "upstream_not_found":
            raise SdkError("upstream_not_found", provider="us_treasury", status=404,
                           detail=f"Fiscal Data answered its one wall (404 + 9-byte 'Not Found') for "
                                  f"{endpoint}: the table is in the frozen catalogue, so this means a "
                                  f"parameter it rejects — a --filter / --fields / --sort column this "
                                  f"table lacks (the column ids are the keys of meta.labels of any "
                                  f"successful call), or a --page-number past the last page "
                                  f"(page {number}, size {size} asked)")
        raise
    d = r["data"]
    if not isinstance(d, dict) or not isinstance(d.get("data"), list):
        raise SdkError("upstream_unavailable", provider="us_treasury",
                       detail=f"The Fiscal Data answer is not the {{data, meta, links}} envelope: "
                              f"{str(d)[:140]!r}")
    meta = d.get("meta") or {}
    rows = [dict(x) for x in d["data"] if isinstance(x, dict)]
    total = meta.get("total-count")
    pages = meta.get("total-pages")
    next_page = number + 1 if isinstance(pages, int) and number < pages else None
    return {"endpoint": endpoint, "rows": rows, "count": len(rows), "total_count": total,
            "total_pages": pages, "page_number": number, "page_size": size, "next_page": next_page,
            "columns": list(rows[0].keys()) if rows else list((meta.get("labels") or {}).keys()),
            "labels": meta.get("labels") or {}, "data_types": meta.get("dataTypes") or {},
            "data_formats": meta.get("dataFormats") or {},
            "params": {k: v for k, v in params.items()},
            "_meta": r}

# -*- coding: utf-8 -*-
"""no_ssb — Statistics Norway (Statistisk sentralbyrå, SSB), Statbank Norway through PxWebApi v2
(data.ssb.no/api/pxwebapi/v2; keyless).

Four faces, one per endpoint (names = the upstream path segments):
  * no_ssb_tables             — GET /tables: the catalogue (the upstream's own search, recency, paging)
  * no_ssb_tables_metadata    — GET /tables/{id}/metadata: one table's variables and value codes
  * no_ssb_tables_data        — GET | POST /tables/{id}/data: one extract, as labelled rows
  * no_ssb_code_lists         — GET /codeLists/{id}: one aggregation codelist (counties over
                                municipalities, five-year age groups, …)
The mechanics and the laws live in economy/_pxwebapi.py (the same software serves se_scb).

Channel decisions, each read or measured first-hand 2026-12-17 (tmp/probe-statoffices-03114/):
  * THE V2 LAW: SSB's API page (ssb.no/en/api, verbatim): "New Statbank Norway was launched 29
    January. Here you will find GET and POST queries for all tables." … "PxWebApi 2 offers
    GET requests with access to all 7 500 tables in Statbank Norway" … "The APIs are open and do
    not require registration." The user guide, in Norwegian: "PxWebApi v1 vil fortsatt være
    tilgjengelig i en overgangsperiode, men vi anbefaler at du definerer spørringene dine på nytt
    i PxWebApi v2." The research booklet's /api/v0/en/table/ lane is that v1 — not wrapped.
  * robots: data.ssb.no/robots.txt does not exist — the host redirects the request to
    https://www.ssb.no/api, an HTML page (177 KB), which is no robots file; www.ssb.no states
    "User-agent: *" / "Disallow: /a/kostra/stt" (one path of the main site, not touched here).
    No Crawl-delay anywhere.
  * What SSB states (the API user guide, ssb.no/en/api/pxwebapiv2, verbatim): "You can retrieve
    entire tables or parts of tables. The limits per extract are 800,000 data cells, and the number
    of queries is currently 30 per minute. The limit is per IP address, and can therefore apply to
    many colleagues at the same workplace." … "On some days there will be a high load in the first
    few minutes after new figures are published at 08:00. Unless you need it, avoid the time period
    07:55 – 08:15. Existing figures that are to be revised at 08:00 will be shown as 0 or dot in
    the time period 05:00 – 08.00. Metadata is updated at 05:00 and 11:30, and during these updates
    the tables are unavailable." (Norwegian time.) … "It happens that more values are added to
    existing code lists. Therefore, you will get a more robust query by using * (asterisk) after
    valueCode instead of listing all the values."
  * Special figures, from the same guide: ":" = category not applicable, ".." = data not
    available, "···" = confidential — "In json-stat2, the special characters are displayed under
    status, while the data is shown as null." (Measured on table 10465: 755 nulls of 2,422.)
  * /config as answered (apiVersion 2.3.2): languages no + en, defaultLanguage no, maxDataCells
    800000, maxCallsPerTimeWindow 0 (not enforced by the software — the published 30 per minute
    is what is honoured), defaultDataFormat json-stat2.
  * Catalogue size measured: 3,792 live tables; 7,842 with the discontinued ones. The guide's
    "7 500" is the order of the whole holding. A drift figure — carried, never pinned.
Rate: 30 queries per minute per IP is the stated ceiling -> 0.5 rps / burst 1, one call at a time.
TTL: catalogue 6h, metadata 12h, data 1h, codelists 24h.
Licence: CC BY 4.0. First-hand statements (fetched 2026-12-17), each verbatim: the API page —
"Like the rest of ssb.no, the APIs use the license CC BY 4.0."; the English user guide — "The API
use the license Creative Commons Attribution 4.0 International (CC BY 4.0)"; the licence page
(ssb.no/diverse/lisens, Norwegian), sentence by sentence — "Vi benytter lisensen Creative Commons
Navngivelse 4.0 Internasjonal (CC BY 4.0)." … "Dele — kopiere, distribuere og spre materialet i
hvilket som helst medium eller format." … "Bearbeide — remixe, endre, og bygge videre på materialet
til et hvilket som helst formål, inkludert kommersielle." … the attribution condition: "at du
navngir oss som Statistisk sentralbyrå eller SSB, og helst med lenke til ssb.no" … "oppgi en
lenke til lisensen, og indikere om endringer er blitt gjort." (Between those fragments the page
carries the heading word "Navngivelse" and two interface toggle words of its own.) /config states
the source line itself: "Source: Statistics Norway".
"""
from . import _pxwebapi

provider = _pxwebapi.provider_dict("no_ssb", "https://data.ssb.no/api/pxwebapi/v2",
                                   {"rps": 0.5, "burst": 1}, max_cells=800000)
provider["concurrency"] = 1      # one call at a time — 30 per minute is shared per IP
LANGS = ("no", "en")             # /config: defaultLanguage is no — the SDK always names one


def tables_raw(**kw):
    return _pxwebapi.tables_raw(provider, LANGS, **kw)


def tables_metadata_raw(tid, **kw):
    return _pxwebapi.tables_metadata_raw(provider, LANGS, tid, **kw)


def tables_data_raw(tid, **kw):
    return _pxwebapi.tables_data_raw(provider, LANGS, tid, **kw)


def code_lists_raw(lid, **kw):
    return _pxwebapi.code_lists_raw(provider, LANGS, lid, **kw)

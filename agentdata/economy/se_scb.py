# -*- coding: utf-8 -*-
"""se_scb — Statistics Sweden (SCB), the Statistical Database through PxWebApi v2
(statistikdatabasen.scb.se/api/v2; keyless).

Four faces, one per endpoint (names = the upstream path segments):
  * se_scb_tables             — GET /tables: the catalogue (the upstream's own search, recency, paging)
  * se_scb_tables_metadata    — GET /tables/{id}/metadata: one table's variables and value codes
  * se_scb_tables_data        — GET | POST /tables/{id}/data: one extract, as labelled rows
  * se_scb_code_lists         — GET /codeLists/{id}: one aggregation or value-set codelist
The mechanics and the laws live in economy/_pxwebapi.py (the same software serves no_ssb).

Channel decisions, each read or measured first-hand 2026-12-17 (tmp/probe-statoffices-03114/):
  * THE HOST LAW: the v2 API is NOT on api.scb.se (that host serves v1,
    /OV0104/v1/doris/{lang}/ssd/…). The base https://statistikdatabasen.scb.se/api/v2 is the
    `apiUrl` of the Statistical Database's own web client (config.js of statistikdatabasen2.scb.se,
    version string 2.14.0).
  * robots: statistikdatabasen.scb.se/robots.txt answers 404 with an EMPTY body — no robots file;
    api.scb.se/robots.txt answers 404 with an IIS error page — no robots file; and the main site
    www.scb.se states "User-agent: *" / "Disallow:" (empty — nothing disallowed). No Crawl-delay
    anywhere.
  * What SCB states about v2 (scb.se/en/api, verbatim): "PxWebApi v2 was released in the
    Statistical database October 2025. With PxWebApi v2 data can be collected from all tables in
    the Statistical database with GET. You can extract entire or parts of tables with a limit of
    150 000 data cells and make a maximum number of calls of 30 per 10 seconds. The limit is per IP
    address and can therefore apply to multiple colleagues at the same workplace." — and
    "It will replace PxWebApi v1."
  * /config as answered (apiVersion 2.3.2): languages en + sv, defaultLanguage sv, maxDataCells
    150000, maxCallsPerTimeWindow 30, timeWindow 10, defaultDataFormat json-stat2.
  * Catalogue size measured: 2,846 tables in English, 4,320 in Swedish; with the discontinued
    ones 3,417 and 5,334. A drift figure — carried, never pinned.
Rate: 30 calls per 10 seconds per IP is the stated ceiling -> 1 rps / burst 2 here.
TTL: catalogue 6h, metadata 12h, data 1h, codelists 24h.
Licence: CC BY 4.0. scb.se/en/About-us/about-the-website-and-terms-of-use/ (fetched 2026-12-17),
verbatim: "Statistics Sweden uses the standardised license Creative Commons Attribution 4.0
International (CC-BY 4.0). This means that you are free to copy, reproduce, and redistribute all
statistics (including tables, figures and infographics) on Statistics Sweden’s website. However,
when you use or disseminate statistics from scb.se, you must always state Statistics Sweden as the
source (“Source: Statistics Sweden”). Special rules may apply to statistics on Statistics Sweden’s
website that another government agency is responsible for. This is specified, where relevant. If
you process the statistics from Statistics Sweden’s website, Statistics Sweden may no longer be
stated as the source."
Evidence gap stated: the API's own /config carries license =
https://creativecommons.org/share-your-work/public-domain/cc0/ — a laxer link than the terms page.
The publisher's terms page is the statement applied (the stricter of the two): CC BY 4.0 with the
attribution above.
"""
from . import _pxwebapi

provider = _pxwebapi.provider_dict("se_scb", "https://statistikdatabasen.scb.se/api/v2",
                                   {"rps": 1, "burst": 2}, max_cells=150000)
LANGS = ("en", "sv")            # /config: defaultLanguage is sv — the SDK always names one


def tables_raw(**kw):
    return _pxwebapi.tables_raw(provider, LANGS, **kw)


def tables_metadata_raw(tid, **kw):
    return _pxwebapi.tables_metadata_raw(provider, LANGS, tid, **kw)


def tables_data_raw(tid, **kw):
    return _pxwebapi.tables_data_raw(provider, LANGS, tid, **kw)


def code_lists_raw(lid, **kw):
    return _pxwebapi.code_lists_raw(provider, LANGS, lid, **kw)

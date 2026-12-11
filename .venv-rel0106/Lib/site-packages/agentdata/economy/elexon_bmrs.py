"""elexon_bmrs — Elexon Insights Balancing Mechanism Reports API (data.elexon.co.uk/bmrs/api/v1; keyless).

economy electricity-market face (0.3.104 = batch E38; admitted from research booklet 769
energy-de-sweep, re-probed live 2026-12-09/10, tmp/probe-energy-03104/ probe2-5). Two faces:
the frozen dataset catalogue (84 keys with the upstream's own summaries and declared
parameters — zero network) and the generic dataset query (any of the 84 keys with its
declared window/filter parameters).

THE SPEC-IS-THE-CONTRACT LAW: the upstream publishes an OpenAPI 3.0.4 spec at
/swagger/v1/swagger.json (1.5 MB, "Insights.Api", 326 paths = 84 datasets x {plain, stream}
+ 164 topic endpoints). The dataset root /datasets is a 404 — the keys are enumerated from
the spec, and the catalogue below IS that enumeration, frozen 2026-12-10 (tmp/probe-
energy-03104/gen_elexon_catalogue.py regenerates it from the saved spec).

THE DEAD-PARAM TRAP (measured 2026-12-10): unknown query parameter names are silently
IGNORED — `?from=..&to=..` on FUELHH answers 200 with the DEFAULT window (the current
settlement day so far), byte-identical to the no-parameter call (sha 4931c9a02f34 both);
thirteen guessed spellings all fell into the trap. So this face validates every supplied
parameter NAME against the spec's declared set for a KNOWN key (a wrong name is refused
locally with the declared names listed) and passes an UNKNOWN key straight through (the
upstream answers a clean 404 {statusCode: 404, message: "Resource not found"}).

THE PUBLISH-TIME-WINDOW LAW: the window parameters are publishDateTimeFrom/To and
settlementDateFrom/To — NEVER from/to for the window datasets (twenty BM-unit datasets
declare from/to, FUELHH does not). A publish-time window is denominated in PUBLISH time:
FUELHH publishes settlement period N about 30 minutes after it ends, so
publishDateTimeFrom=00:00:00Z answers startTime 23:30 (SP48 of the previous day) first.
Both bounds of a pair are mandatory (the upstream 400 names the missing half).

THE DATASET-SPECIFIC-CEILING LAW: window ceilings differ per dataset and are self-reported
on 400 — FUELHH settlement-date range "must not exceed 7 days", publish-time range 7 days,
REMIT 1 day, LOLPDRM 12 hours. The 400 body is RFC 9457 ProblemDetails with the reason in
`errors` (transport's upstream-error head flattens it).

THE SILENT-ENUM TRAP: an invalid fuelType (GAS) or boundary (ZZ) answers 200 with data: []
— indistinguishable from a legal empty — so both are walled locally against the observed
vocabularies (20 fuel types; boundaries B1..B17 + N).

THE SETTLEMENT-DAY-TIMEZONE LAW: settlementDate is the Europe/London local day while
startTime is UTC — on 2025-06-01 the day's 48 periods run 2025-05-31T23:00Z .. 22:30Z (BST).

THE NO-STORE LAW (first met here): every answer carries `cache-control: no-store,
must-revalidate, no-cache` — the SDK honours it: dataset calls never touch the response
cache (politeness rides the rate limiter alone) and the catalogue is frozen in-package
instead of fetched at runtime. Per-unit datasets are heavy (BOD 8,546 rows / 2.2 MB for
one period, MELS 7,940 rows / 2.3 MB for an hour; INDGEN without a boundary 8.9 MB for a
publish day) — rows are sliced locally, the payload itself is the caller's choice.

Licence: BSC Open Data Licence — Elexon's own attribution-only licence
(www.elexon.co.uk/bsc/data/open-data-requests/bsc-open-data-licence/, captured via Wayback
2026-10-19: the live corporate site answers 403 to every path from this egress):
"Elexon grants you a worldwide, royalty-free, perpetual, non-exclusive licence to use the
Information ... exploit the Information commercially and non-commercially", attribution
"Contains BSC information licensed under the BSC Open Data Licence."
Robots (2026-12-09): data.elexon.co.uk/robots.txt 404 = no rules. The spec declares a 429
response; no numeric quota is published -> 0.5 rps.
"""
from ..errors import SdkError

SPEC_URL = "https://data.elexon.co.uk/swagger/v1/swagger.json"
CATALOGUE_CAPTURED = "2026-12-10"
ATTRIBUTION = "Contains BSC information licensed under the BSC Open Data Licence."

# generated from the live OpenAPI spec data.elexon.co.uk/swagger/v1/swagger.json (captured 2026-12-10, tmp/probe-energy-03104/el_swagger_b.body)
CATALOGUE = (
    ("ABUC", "Amount Of Balancing Reserves Under Contract (ABUC / B1720)", ('publishDateTimeFrom', 'publishDateTimeTo')),
    ("AGPT", "Actual Aggregated Generation Per Type (AGPT / B1620)", ('publishDateTimeFrom', 'publishDateTimeTo')),
    ("AGWS", "Actual Or Estimated Wind And Solar Power Generation (AGWS / B1630)", ('publishDateTimeFrom', 'publishDateTimeTo')),
    ("AOBE", "Accepted Offered Balancing Energy (AOBE)", ('publishDateTimeFrom', 'publishDateTimeTo')),
    ("ATL", "Actual Total Load Per Bidding Zone (ATL / B0610)", ('publishDateTimeFrom', 'publishDateTimeTo')),
    ("B1610", "Actual Generation Output Per Generation Unit (B1610)", ('bmUnit', 'publishDate', 'settlementDate', 'settlementPeriod', 'settlementRunType')),
    ("BEB", "Balancing Energy Bids (BEB)", ('publishDateTimeFrom', 'publishDateTimeTo')),
    ("BOALF", "Bid Offer Acceptance Level Flagged (BOALF)", ('bmUnit', 'from', 'settlementPeriodFrom', 'settlementPeriodTo', 'to')),
    ("BOD", "Bid Offer Data (BOD)", ('bmUnit', 'from', 'settlementPeriodFrom', 'settlementPeriodTo', 'to')),
    ("CBS", "Current Balancing State (CBS)", ('publishDateTimeFrom', 'publishDateTimeTo')),
    ("CCM", "Cost of Congestion Management (CCM / B1330)", ('publishDateTimeFrom', 'publishDateTimeTo')),
    ("CDN", "Credit default notices (CDN)", ('bscPartyId', 'publishDateTimeFrom', 'publishDateTimeTo')),
    ("DAG", "Day-Ahead Aggregated Generation (DAG / B1430)", ('publishDateTimeFrom', 'publishDateTimeTo')),
    ("DATL", "Day-Ahead Total Load Forecast Per Bidding Zone (DATL / B0620)", ('publishDateTimeFrom', 'publishDateTimeTo')),
    ("DCI", "Demand control instructions (DCI)", ('publishDateTimeFrom', 'publishDateTimeTo')),
    ("DGWS", "Day-Ahead Generation For Wind And Solar (DGWS / B1440)", ('publishDateTimeFrom', 'publishDateTimeTo')),
    ("DISBSAD", "Disaggregated Balancing Services Adjustment Data (DISBSAD)", ('from', 'settlementPeriodFrom', 'settlementPeriodTo', 'to')),
    ("FEIB", "Financial Expenses and Income for Balancing (FEIB / B1790)", ('publishDateTimeFrom', 'publishDateTimeTo')),
    ("FOU2T14D", "2 to 14 days ahead generation availability aggregated by fuel type (FOU2T14D)", ('biddingZone', 'fuelType', 'interconnector', 'publishDate', 'publishDateTimeFrom', 'publishDateTimeTo')),
    ("FOU2T3YW", "2 to 156 weeks ahead generation availability aggregated by fuel type (FOU2T3YW)", ('biddingZone', 'fuelType', 'interconnector', 'publishDate', 'publishDateTimeFrom', 'publishDateTimeTo', 'week', 'year')),
    ("FREQ", "System frequency (FREQ)", ('measurementDateTimeFrom', 'measurementDateTimeTo')),
    ("FUELHH", "Half-hourly generation outturn by fuel type (FUELHH)", ('fuelType', 'publishDateTimeFrom', 'publishDateTimeTo', 'settlementDateFrom', 'settlementDateTo', 'settlementPeriod')),
    ("FUELINST", "Instantaneous generation outturn by fuel type (FUELINST)", ('fuelType', 'publishDateTimeFrom', 'publishDateTimeTo', 'settlementDateFrom', 'settlementDateTo', 'settlementPeriod')),
    ("IGCA", "Installed Generation Capacity Aggregated (IGCA / B1410)", ('publishDateTimeFrom', 'publishDateTimeTo')),
    ("IGCPU", "Installed Generation Capacity per Unit (IGCPU / B1420)", ('publishDateTimeFrom', 'publishDateTimeTo')),
    ("IMBALNGC", "Day and day-ahead indicated imbalance (IMBALNGC)", ('boundary', 'publishDateTimeFrom', 'publishDateTimeTo')),
    ("INDDEM", "Day and day-ahead indicated demand (INDDEM)", ('boundary', 'publishDateTimeFrom', 'publishDateTimeTo')),
    ("INDGEN", "Day and day-ahead indicated generation (INDGEN)", ('boundary', 'publishDateTimeFrom', 'publishDateTimeTo')),
    ("INDO", "Initial National Demand outturn (INDO)", ('publishDateTimeFrom', 'publishDateTimeTo')),
    ("INDOD", "Initial National Demand outturn daily (INDOD)", ('publishDateTimeFrom', 'publishDateTimeTo')),
    ("ITSDO", "Initial Transmission System Demand outturn (ITSDO)", ('publishDateTimeFrom', 'publishDateTimeTo')),
    ("LOLPDRM", "Loss of load probability and de-rated margin (LOLPDRM)", ('publishDateTimeFrom', 'publishDateTimeTo')),
    ("MATL", "Month-Ahead Total Load Forecast Per Bidding Zone (MATL / B0640)", ('publishDateTimeFrom', 'publishDateTimeTo')),
    ("MDB", "Maximum Delivery Bid (MDB)", ('bmUnit', 'settlementDate', 'settlementPeriod')),
    ("MDO", "Maximum Delivery Offer (MDO)", ('bmUnit', 'settlementDate', 'settlementPeriod')),
    ("MDP", "Maximum Delivery Period (MDP)", ('bmUnit', 'from', 'settlementPeriodFrom', 'settlementPeriodTo', 'to')),
    ("MDV", "Maximum Delivery Volume (MDV)", ('bmUnit', 'from', 'settlementPeriodFrom', 'settlementPeriodTo', 'to')),
    ("MELNGC", "Day and day-ahead indicated margin (MELNGC)", ('boundary', 'publishDateTimeFrom', 'publishDateTimeTo')),
    ("MELS", "Maximum Export Limit (MELS)", ('bmUnit', 'from', 'settlementPeriodFrom', 'settlementPeriodTo', 'to')),
    ("MID", "Market Index Data (MID)", ('dataProviders', 'from', 'settlementPeriodFrom', 'settlementPeriodTo', 'to')),
    ("MILS", "Maximum Import Limit (MILS)", ('bmUnit', 'from', 'settlementPeriodFrom', 'settlementPeriodTo', 'to')),
    ("MNZT", "Minimum Non-Zero Time (MNZT)", ('bmUnit', 'from', 'settlementPeriodFrom', 'settlementPeriodTo', 'to')),
    ("MZT", "Minimum Zero Time (MZT)", ('bmUnit', 'from', 'settlementPeriodFrom', 'settlementPeriodTo', 'to')),
    ("NDF", "Day and day-ahead National Demand forecast (NDF)", ('publishDateTimeFrom', 'publishDateTimeTo')),
    ("NDFD", "2-14 days ahead National Demand and surplus forecast (NDFD)", ('publishDateTimeFrom', 'publishDateTimeTo')),
    ("NDFW", "2-52 weeks ahead National Demand and surplus forecast (NDFW)", ('publishDateTimeFrom', 'publishDateTimeTo')),
    ("NDZ", "Notice to Deviate from Zero (NDZ)", ('bmUnit', 'from', 'settlementPeriodFrom', 'settlementPeriodTo', 'to')),
    ("NETBSAD", "Net Balancing Services Adjustment Data (NETBSAD)", ('from', 'settlementPeriodFrom', 'settlementPeriodTo', 'to')),
    ("NONBM", "Non-BM STOR (NONBM)", ('from', 'to')),
    ("NOU2T14D", "2 to 14 days ahead generation availability aggregated data (NOU2T14D)", ('publishDate', 'publishDateTimeFrom', 'publishDateTimeTo')),
    ("NOU2T3YW", "2 to 156 weeks ahead generation availability aggregated data (NOU2T3YW)", ('publishDate', 'publishDateTimeFrom', 'publishDateTimeTo', 'week', 'year')),
    ("NTB", "Notice to Deliver Bids (NTB)", ('bmUnit', 'from', 'settlementPeriodFrom', 'settlementPeriodTo', 'to')),
    ("NTO", "Notice to Deliver Offers (NTO)", ('bmUnit', 'from', 'settlementPeriodFrom', 'settlementPeriodTo', 'to')),
    ("OCNMF3Y", "2-156 weeks ahead demand surplus forecast (OCNMF3Y)", ('publishDateTimeFrom', 'publishDateTimeTo')),
    ("OCNMF3Y2", "2-156 weeks ahead demand margin forecast (OCNMF3Y2)", ('publishDateTimeFrom', 'publishDateTimeTo')),
    ("OCNMFD", "2-14 days ahead demand surplus forecast (OCNMFD)", ('publishDateTimeFrom', 'publishDateTimeTo')),
    ("OCNMFD2", "2-14 days ahead demand margin forecast (OCNMFD2)", ('publishDateTimeFrom', 'publishDateTimeTo')),
    ("PBC", "Procured Balancing Capacity (PBC)", ('publishDateTimeFrom', 'publishDateTimeTo')),
    ("PN", "Physical Notifications (PN)", ('bmUnit', 'settlementDate', 'settlementPeriod')),
    ("PPBR", "Prices Of Procured Balancing Reserves (PPBR / B1730)", ('publishDateTimeFrom', 'publishDateTimeTo')),
    ("QAS", "Balancing Services Volume (QAS)", ('bmUnit', 'from', 'settlementPeriodFrom', 'settlementPeriodTo', 'to')),
    ("QPN", "Quiescent Physical Notifications (QPN)", ('bmUnit', 'settlementDate', 'settlementPeriod')),
    ("RDRE", "Run Down Rate Export (RDRE)", ('bmUnit', 'from', 'settlementPeriodFrom', 'settlementPeriodTo', 'to')),
    ("RDRI", "Run Down Rate Import (RDRI)", ('bmUnit', 'from', 'settlementPeriodFrom', 'settlementPeriodTo', 'to')),
    ("REMIT", "The Regulation on Wholesale Energy Markets Integrity and Transparency (REMIT)", ('publishDateTimeFrom', 'publishDateTimeTo')),
    ("RURE", "Run Up Rate Export (RURE)", ('bmUnit', 'from', 'settlementPeriodFrom', 'settlementPeriodTo', 'to')),
    ("RURI", "Run Up Rate Import (RURI)", ('bmUnit', 'from', 'settlementPeriodFrom', 'settlementPeriodTo', 'to')),
    ("RZDF", "Restoration Region Demand Forecast (RZDF)", ('gspGroupId', 'region', 'submissionDateTimeFrom', 'submissionDateTimeTo')),
    ("RZDR", "Restoration Region Demand Restored (RZDR)", ('gspGroupId', 'region', 'submissionDateTimeFrom', 'submissionDateTimeTo')),
    ("SEL", "Stable Export Limit (SEL)", ('bmUnit', 'from', 'to')),
    ("SIL", "Stable Import Limit (SIL)", ('bmUnit', 'from', 'to')),
    ("SOSO", "SO-SO prices (SOSO)", ('publishDateTimeFrom', 'publishDateTimeTo')),
    ("SYSWARN", "System warnings (SYSWARN)", ('publishDateTimeFrom', 'publishDateTimeTo')),
    ("TEMP", "Temperature data (TEMP)", ('publishDateTimeFrom', 'publishDateTimeTo')),
    ("TSDF", "Day and day-ahead Transmission System Demand forecast (TSDF)", ('boundary', 'publishDateTimeFrom', 'publishDateTimeTo')),
    ("TSDFD", "2-14 days ahead Transmission System Demand and surplus forecast (TSDFD)", ('publishDateTimeFrom', 'publishDateTimeTo')),
    ("TSDFW", "2-52 weeks ahead Transmission System Demand and surplus forecast (TSDFW)", ('publishDateTimeFrom', 'publishDateTimeTo')),
    ("TUDM", "Trading unit data (S0491_TUDM)", ('settlementDate', 'settlementPeriod', 'tradingUnitName', 'tradingUnitType')),
    ("UOU2T14D", "2 to 14 days ahead generation availability aggregated by Balancing Mechanism Units (UOU2T14D)", ('bmUnit', 'fuelType', 'publishDateTimeFrom', 'publishDateTimeTo')),
    ("UOU2T3YW", "2 to 156 weeks ahead generation availability aggregated by Balancing Mechanism Units (UOU2T3YW)", ('bmUnit', 'fuelType', 'publishDateTimeFrom', 'publishDateTimeTo')),
    ("WATL", "Week-Ahead Total Load Forecast Per Bidding Zone (WATL / B0630)", ('publishDateTimeFrom', 'publishDateTimeTo')),
    ("WINDFOR", "Wind generation forecast (WINDFOR)", ('publishDateTimeFrom', 'publishDateTimeTo')),
    ("YAFM", "Year Ahead Forecast Margin (YAFM / B0810)", ('publishDateTimeFrom', 'publishDateTimeTo')),
    ("YATL", "Year-Ahead Total Load Forecast Per Bidding Zone (YATL / B0650)", ('publishDateTimeFrom', 'publishDateTimeTo')),
)

_BY_KEY = {k: (summary, params) for k, summary, params in CATALOGUE}

# observed live 2026-12-10 (FUELHH/FUELINST rows) — the upstream accepts ANY fuelType string
# and answers a silent empty for a wrong one
FUELS = frozenset({
    "BIOMASS", "CCGT", "COAL", "INTELEC", "INTEW", "INTFR", "INTGRNL", "INTIFA2", "INTIRL",
    "INTNED", "INTNEM", "INTNSL", "INTVKL", "NPSHYD", "NUCLEAR", "OCGT", "OIL", "OTHER", "PS", "WIND",
})
# observed live 2026-12-10 (INDGEN rows) — a wrong boundary answers a silent empty
BOUNDARIES = frozenset({f"B{i}" for i in range(1, 18)} | {"N"})
_FUEL_WALLED = frozenset({"FUELHH", "FUELINST"})
_BOUNDARY_WALLED = frozenset({"IMBALNGC", "INDDEM", "INDGEN", "MELNGC", "TSDF"})

provider = {
    "id": "elexon_bmrs",
    "baseUrl": "https://data.elexon.co.uk",
    "rate": {"rps": 0.5, "burst": 2},
    "ops": {
        # THE NO-STORE LAW: no `ttl` — and the face always passes no_cache=True
        "dataset": {"path": "/bmrs/api/v1/datasets/{dataset}", "notFound": [404], "timeout": 120.0},
    },
    "ttl": {},
}

_LIMIT_CAP = 500  # a local slice cap (envelope size, not upstream politeness)
_FLAG_PARAMS = (
    ("publish_from", "publishDateTimeFrom"), ("publish_to", "publishDateTimeTo"),
    ("settlement_date_from", "settlementDateFrom"), ("settlement_date_to", "settlementDateTo"),
    ("time_from", "from"), ("time_to", "to"),
    ("settlement_period_from", "settlementPeriodFrom"), ("settlement_period_to", "settlementPeriodTo"),
    ("settlement_period", "settlementPeriod"), ("fuel_type", "fuelType"),
    ("bm_unit", "bmUnit"), ("boundary", "boundary"),
)


def _as_list(v):
    if v is None:
        return None
    if isinstance(v, (list, tuple)):
        return list(v)
    return [v]


def _parse_extra(params):
    """--param k=v (repeatable): comma values explode into an array (the upstream binds both
    repeated keys and comma-joined values — measured 2026-12-10)."""
    out = {}
    for item in params or []:
        text = str(item).strip()
        if not text:
            continue
        if "=" not in text:
            raise SdkError("usage_error", provider="elexon_bmrs",
                           detail=f"--param takes name=value pairs, got {item!r}")
        name, _, value = text.partition("=")
        name, value = name.strip(), value.strip()
        if not name or not value:
            raise SdkError("usage_error", provider="elexon_bmrs",
                           detail=f"--param takes name=value pairs with both sides non-empty, got {item!r}")
        out.setdefault(name, []).extend(value.split(","))
    return out


def dataset_raw(dataset, publish_from=None, publish_to=None,
                settlement_date_from=None, settlement_date_to=None,
                time_from=None, time_to=None,
                settlement_period_from=None, settlement_period_to=None,
                settlement_period=None, fuel_type=None, bm_unit=None, boundary=None,
                params=None, *, limit=50, offset=0):
    """→ {dataset, summary, declared_params, params, total, count, offset, limit_applied,
    licence, attribution, rows[], _meta}. Any of the 84 BMRs datasets. Parameters are
    validated against the spec's declared set when the key is known (THE DEAD-PARAM TRAP)
    and passed through for an unknown key (the upstream answers a clean 404)."""
    from ..transport import call_provider

    key_in = str(dataset or "").strip()
    if not key_in:
        raise SdkError("usage_error", provider="elexon_bmrs",
                       detail="dataset is required — take keys from elexon_bmrs_datasets "
                              "(e.g. FUELHH, FUELINST, INDGEN, INDDEM)")
    known = _BY_KEY.get(key_in) or _BY_KEY.get(key_in.upper())
    key = key_in.upper() if (known and key_in not in _BY_KEY) else key_in

    supplied = {}
    slots = {
        "publishDateTimeFrom": publish_from, "publishDateTimeTo": publish_to,
        "settlementDateFrom": settlement_date_from, "settlementDateTo": settlement_date_to,
        "from": time_from, "to": time_to,
        "settlementPeriodFrom": settlement_period_from, "settlementPeriodTo": settlement_period_to,
        "settlementPeriod": settlement_period, "fuelType": fuel_type,
        "bmUnit": bm_unit, "boundary": boundary,
    }
    for name, value in slots.items():
        if value is not None and not (isinstance(value, (list, tuple)) and not value):
            supplied[name] = value
    for name, values in _parse_extra(params).items():
        supplied[name] = (supplied.get(name) or []) + values if isinstance(supplied.get(name), list) else values

    if known:
        declared = known[1]
        for name in supplied:
            if name == "format":
                raise SdkError("usage_error", provider="elexon_bmrs",
                               detail="format is pinned to json by this face (the SDK's transport is JSON)")
            if name not in declared:
                hint = ""
                if name in ("from", "to") and "publishDateTimeFrom" in declared:
                    hint = (" — this dataset windows on publishDateTimeFrom/To"
                            + (" / settlementDateFrom/To" if "settlementDateFrom" in declared else "")
                            + ", not from/to (from/to is silently ignored upstream and answers the default window)")
                raise SdkError("usage_error", provider="elexon_bmrs",
                               detail=f"parameter {name!r} is not declared for {key} — declared: "
                                      f"{', '.join(declared) or '(none)'}"
                                      f"{hint}; unknown parameter names are SILENTLY IGNORED upstream "
                                      f"(a wrong name answers 200 with the default window), so they are refused here")
    for a, b in (("publishDateTimeFrom", "publishDateTimeTo"), ("settlementDateFrom", "settlementDateTo")):
        if (a in supplied) != (b in supplied) and (not known or a in known[1]):
            raise SdkError("usage_error", provider="elexon_bmrs",
                           detail=f"{a} and {b} come as a pair — give both or neither "
                                  f"(the upstream 400 names the missing half too)")
    if "fuelType" in supplied and key in _FUEL_WALLED:
        bad = [x for x in _as_list(supplied["fuelType"]) if str(x).upper() not in FUELS]
        if bad:
            raise SdkError("usage_error", provider="elexon_bmrs",
                           detail=f"unknown fuelType {bad} — a wrong value answers a SILENT EMPTY upstream; "
                                  f"the vocabulary (observed 2026-12-10): {sorted(FUELS)}")
        supplied["fuelType"] = [str(x).upper() for x in _as_list(supplied["fuelType"])]
    if "boundary" in supplied and key in _BOUNDARY_WALLED:
        bad = [x for x in _as_list(supplied["boundary"]) if str(x).upper() not in BOUNDARIES]
        if bad:
            raise SdkError("usage_error", provider="elexon_bmrs",
                           detail=f"unknown boundary {bad} — a wrong value answers a SILENT EMPTY upstream; "
                                  f"the vocabulary (observed 2026-12-10): B1..B17, N")
        supplied["boundary"] = [str(x).upper() for x in _as_list(supplied["boundary"])]

    try:
        lim, off = int(limit), int(offset)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="elexon_bmrs",
                       detail=f"limit must be an integer 1-{_LIMIT_CAP} and offset an integer >= 0, "
                              f"got limit={limit!r} offset={offset!r}")
    if not 1 <= lim <= _LIMIT_CAP:
        raise SdkError("usage_error", provider="elexon_bmrs",
                       detail=f"limit must be 1-{_LIMIT_CAP} (a local slice — limit/offset never ride "
                              f"the wire), got {limit!r}")
    if off < 0:
        raise SdkError("usage_error", provider="elexon_bmrs",
                       detail=f"offset must be >= 0 (a local slice offset), got {offset!r}")

    wire = dict(supplied)
    wire["format"] = "json"
    # THE NO-STORE LAW: cache-control: no-store — never read or write the response cache
    r = call_provider(provider, "dataset", {"dataset": key, **wire}, no_cache=True)
    doc = r["data"]
    rows = doc.get("data") if isinstance(doc, dict) else doc
    rows = rows if isinstance(rows, list) else []
    return {"dataset": key, "summary": known[0] if known else None,
            "declared_params": list(known[1]) if known else None,
            "params": {k: v for k, v in wire.items() if k != "format"},
            "total": len(rows), "count": len(rows[off:off + lim]), "offset": off,
            "limit_applied": lim, "licence": "BSC Open Data Licence", "attribution": ATTRIBUTION,
            "rows": rows[off:off + lim], "_meta": r}


def catalogue_raw(search=None, *, limit=50, offset=0):
    """→ {total, count, offset, limit_applied, licence, attribution, captured, spec_url,
    rows[], params, _meta}. The frozen catalogue (zero network): rows = {dataset, summary,
    params[]} — `search` is a local case-insensitive substring over key + summary."""
    try:
        lim, off = int(limit), int(offset)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="elexon_bmrs",
                       detail=f"limit must be an integer 1-{_LIMIT_CAP} and offset an integer >= 0, "
                              f"got limit={limit!r} offset={offset!r}")
    if not 1 <= lim <= _LIMIT_CAP:
        raise SdkError("usage_error", provider="elexon_bmrs",
                       detail=f"limit must be 1-{_LIMIT_CAP} (a local slice), got {limit!r}")
    if off < 0:
        raise SdkError("usage_error", provider="elexon_bmrs",
                       detail=f"offset must be >= 0 (a local slice offset), got {offset!r}")
    q = str(search or "").strip().lower()
    rows = [{"dataset": k, "summary": summary, "params": list(params)}
            for k, summary, params in CATALOGUE
            if not q or q in k.lower() or q in summary.lower()]
    # the offline-snapshot lane: no fetch rode the call — the capture date rides the envelope
    return {"total": len(rows), "count": len(rows[off:off + lim]), "offset": off,
            "limit_applied": lim, "licence": "BSC Open Data Licence", "attribution": ATTRIBUTION,
            "captured": CATALOGUE_CAPTURED, "spec_url": SPEC_URL,
            "rows": rows[off:off + lim], "params": {"search": q} if q else {},
            "_meta": {"provider": "elexon_bmrs", "offline": True, "from_cache": False}}

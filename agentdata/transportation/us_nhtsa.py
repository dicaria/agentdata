"""us_nhtsa — NHTSA vPIC, the U.S. vehicle decoder and registry API
(vpic.nhtsa.dot.gov/api/vehicles; keyless; U.S. Department of Transportation).

transportation faces (0.3.118 = batch E52; admitted from the E51 shortlist survivors,
probed live 2026-12-18 and re-measured 2026-12-21, tmp/probe-us-03118/ — robots read first,
every body archived).

Four faces:
  * `us_nhtsa_vin_decode --vin …` — one VIN's 154-variable card (--extended fills three NCSA
    classification names).
  * `us_nhtsa_makes --vehicle-type car` — the makes register, whole (12,491) or by vehicle type.
  * `us_nhtsa_models --make Toyota` — the models of one make (58 for Toyota; Honda answers 362
    rows across two registered makes).
  * `us_nhtsa_manufacturer_details --name Toyota` — the manufacturer search (contains-match, 15
    rows for TOYOTA — the joint venture MAZDA TOYOTA MANUFACTURING is among them).

THE DOCS-PAGE-GONE LAW: the API's own /docs page 302-loops (a real Chrome hits
ERR_TOO_MANY_REDIRECTS) and the nhtsa.gov product page that used to document vPIC answers 404 —
the endpoint spellings here are the ones that answer the wire. ENUMERATE-FIRST, measured live
2026-12-21 over 18 explicit candidates (arch/p3_enum_*.bin): 13 answered, 5 answered 404 with a
body naming the backend the vpic host proxies (backend-vpic-api.nhtsa.dot.gov — architecture,
never touched). The seven lanes that answer and are NOT shipped here are recorded in the design
doc for a depth batch (DecodeVin long form, DecodeWMI, GetWMIsForManufacturer,
GetMakeForManufacturer, GetModelsForMakeId, the variable dictionary and its value lists).

THE DECODE-NEVER-FAILS LAW: the decode lanes answer HTTP 200 with a card for every input —
"abc" answers a card with ErrorCode "6,7,11" ("6 - Incomplete VIN; 7 - Manufacturer is not
registered with NHTSA for sale or importation in the U.S. …"), a VIN-shaped string whose check
digit does not calculate answers a full card with ErrorCode "1" ("1 - Check Digit (9th position)
does not calculate properly"). The decoder's verdict rides ErrorCode / ErrorText /
AdditionalErrorText ("0 - VIN decoded clean. Check Digit (9th position) is correct" is the
SUCCESS message; ErrorCodes — plural — is a key the cards measured do not carry). The face never
treats a 200 as a clean decode: it surfaces the error fields verbatim and reports clean =
ErrorText starts with "0 -". A true HTTP 404 (no HTTP resource — wrong lane spelling) still
raises.

THE MISSING-IS-UNKNOWN LAW: the decode lanes' own Message says so — "Results returned
successfully. NOTE: Any missing decoded values should be interpreted as NHTSA does not have data
on the specific variable. Missing value should NOT be interpreted as an indication that a
feature or technology is unavailable for a vehicle." A null in the card therefore means NO DATA,
never NOT EQUIPPED; the message rides the envelope as `note`.

THE 154-VARIABLE LAW: the decode card carries 154 variables as strings (69 non-empty on a 2021
Tesla Model 3 whose check digit fails, 41 on a 2013 Ford F-150 that decodes clean; the rest are
empty strings, never null). The face returns the whole card with empty strings normalized to
null — selection is the caller's job.

THE THREE-FIELD LAW: DecodeVinValuesExtended answers the SAME 154 variables as DecodeVinValues —
the key sets are identical — and differs only by filling three of them: NCSABodyType, NCSAMake
and NCSAModel, the NCSA classification names. Measured on two VINs 2026-12-21: the F-150 gains
"Light Pickup" / "Ford" / "F-Series pickup" (41 -> 44 non-empty), the Model 3 gains "4-door
sedan, hardtop" / "Other Domestic Manufacturers" / "Tesla" (69 -> 72).

THE TWO-SHAPE LAW: the make rows change key spelling per lane — GetAllMakes answers
Make_ID/Make_Name while GetMakesForVehicleType answers MakeId/MakeName/VehicleTypeId/
VehicleTypeName. The face normalizes both onto make_id/make_name and keeps the rest verbatim.

THE CONTAINS-MATCH LAW: GetManufacturerDetails/{name} AND GetModelsForMake/{make} are name
SEARCHES, not exact lookups — TOYOTA answers 15 manufacturers including "MAZDA TOYOTA
MANUFACTURING, USA, INC."; honda answers 362 model rows across Honda (361) and "Sundiro  Honda
Motorcycle Co. Ltd" (1). Both are case-insensitive (HONDA answers the same 362). The models face
reports the makes it matched.

THE ZERO-IS-200 LAW: an unknown manufacturer fragment, vehicle type or make answers HTTP 200
with Count 0 and an empty Results list — a legitimate empty answer, never an error.

THE FORMAT-REQUIRED LAW: without format=json the lanes answer XML, not JSON (application/xml —
4.4 KB on a decode, 1.23 MB on GetAllMakes; measured 2026-12-21). Every op pins format=json in
its query.

Robots (read 2026-12-18 and 2026-12-21): vpic.nhtsa.dot.gov/robots.txt answers HTTP 404 with a
zero-byte body = no rules (RFC 9309: a 4xx robots file carries no restrictions);
api.nhtsa.gov/robots.txt answers a 403 stub ("Missing Authentication Token", 42 B) — that host
is a different NHTSA API family (recall/defect data) and is never touched by this provider. No
Crawl-delay.
Rate: none published — 1 rps / burst 2 politeness tier (calls answer in about 1 s; GetAllMakes
2.3 s). TTL: decode 7 d (the decoder's corrections land over time), registers 30 d.
Licence: public-domain — NHTSA's own Terms of Use (www.nhtsa.gov/node/32151, HTTP 200, read
2026-12-21 and archived whole as arch/p3_nhtsa_terms_of_use.bin; www.nhtsa.gov/terms itself is a
404 page) state under OWNERSHIP: "Information presented on this web site is considered public
information and may be distributed or copied." — a publisher grant with no attribution
condition. The same page disclaims accuracy ("NHTSA/DOT makes no claims, promises or guarantees
about the accuracy, completeness, or adequacy of the contents of this web site").
"""
import re

from ..errors import SdkError

_BASE = "https://vpic.nhtsa.dot.gov/api/vehicles"
_VIN_RE = re.compile(r"^[A-HJ-NPR-Z0-9]{11,17}$", re.I)   # VINs never carry I, O or Q


provider = {
    "id": "us_nhtsa",
    "baseUrl": "https://vpic.nhtsa.dot.gov/api/vehicles",
    "rate": {"rps": 1, "burst": 2},
    "concurrency": 1,
    "ops": {
        # format=json rides the query of EVERY call (without it the lanes answer
        # XML - THE FORMAT-REQUIRED LAW)
        "decode": {"path": "/DecodeVinValues/{vin}", "ttl": 7 * 86400, "timeout": 60.0},
        "decode_extended": {"path": "/DecodeVinValuesExtended/{vin}", "ttl": 7 * 86400, "timeout": 60.0},
        "all_makes": {"path": "/GetAllMakes", "ttl": 30 * 86400, "timeout": 120.0},
        "makes_for_type": {"path": "/GetMakesForVehicleType/{vehicle_type}", "ttl": 30 * 86400, "timeout": 60.0},
        "models_for_make": {"path": "/GetModelsForMake/{make}", "ttl": 30 * 86400, "timeout": 60.0},
        "manufacturer": {"path": "/GetManufacturerDetails/{name}", "ttl": 30 * 86400, "timeout": 60.0},
    },
    "ttl": {},
}


def _n(v):
    """vPIC answers empty strings for 'no data' — both normalize to null (THE 154-VARIABLE LAW)"""
    if v is None:
        return None
    if isinstance(v, str):
        s = v.strip()
        return s or None
    return v


def _vin(vin):
    s = str(vin or "").strip().upper()
    if not _VIN_RE.fullmatch(s):
        raise SdkError("usage_error", provider="us_nhtsa",
                       detail=f"--vin takes a VIN of 11-17 characters without I, O or Q (ISO 3779; the "
                              f"decoder itself answers 200 for garbage, so the shape is walled here), got {vin!r}")
    return s


def _one(value, what):
    s = str(value or "").strip()
    if not s:
        raise SdkError("usage_error", provider="us_nhtsa", detail=f"--{what} is required")
    return s


def _document(r, lane):
    """the {Count, Message, Results} envelope every lane answers — anything else is a shape change"""
    data = r["data"]
    if not isinstance(data, dict) or not isinstance(data.get("Results"), list):
        raise SdkError("upstream_unavailable", provider="us_nhtsa",
                       detail=f"the vPIC {lane} answer is not the expected {{Count, Results}} document — "
                              f"re-probe before re-pinning")
    return data


def _decode_row(r):
    """one decode card -> the face's row: everything kept, empties -> null, the decoder's verdict
    hoisted to the top (THE DECODE-NEVER-FAILS LAW)"""
    card = {k: _n(v) for k, v in r.items()}
    et = card.get("ErrorText") or ""
    return {"vin": card.get("VIN"), "decoded_clean": et.startswith("0 -"), "error_text": et or None,
            "additional_error_text": card.get("AdditionalErrorText"), "error_codes": card.get("ErrorCode"),
            "make": card.get("Make"), "model": card.get("Model"), "model_year": card.get("ModelYear"),
            "card": card}


def decode_raw(vin, *, extended=False, cache=None, no_cache=False):
    """-> {vin, decoded_clean, error_text, note, row, params, _meta}. THE DECODE-NEVER-FAILS LAW: the
    upstream answers 200 for every VIN-shaped or garbage input; the card's ErrorText is the verdict
    and is surfaced verbatim (a clean decode reads "0 - VIN decoded clean …"). `note` is the
    upstream's own Message (THE MISSING-IS-UNKNOWN LAW: a missing value is no data, not a missing
    feature)."""
    from ..transport import call_provider
    v = _vin(vin)
    r = call_provider(provider, "decode_extended" if extended else "decode", {"vin": v, "format": "json"},
                      cache=cache, no_cache=no_cache)
    data = _document(r, "decode")
    if not data["Results"] or not isinstance(data["Results"][0], dict):
        raise SdkError("upstream_unavailable", provider="us_nhtsa",
                       detail="the vPIC decode answer carries no card — re-probe before re-pinning")
    row = _decode_row(data["Results"][0])
    row["vin"] = row["vin"] or v
    return {"id": v, "vin": v, "decoded_clean": row["decoded_clean"], "note": _n(data.get("Message")),
            "row": row, "params": {"vin": v, "extended": bool(extended)}, "_meta": r}


def _make_rows(results):
    """THE TWO-SHAPE LAW: Make_ID/Make_Name (all makes) and MakeId/MakeName (by type) both land on
    make_id/make_name, the rest kept verbatim (VehicleTypeId -> vehicle_type_id etc.)"""
    out = []
    for x in results or []:
        if not isinstance(x, dict):
            continue
        row = {"make_id": x.get("Make_ID", x.get("MakeId")), "make_name": _n(x.get("Make_Name", x.get("MakeName")))}
        for k, v in x.items():
            if k in ("Make_ID", "MakeId", "Make_Name", "MakeName"):
                continue
            row[re.sub(r"(?<!^)(?=[A-Z])", "_", k).lower()] = v
        out.append(row)
    return out


def makes_raw(vehicle_type=None, *, cache=None, no_cache=False):
    """-> {total, count, vehicle_type, rows, params, _meta}. Without --vehicle-type: the whole makes
    register (12,491); with it: the makes of that vehicle type (195 for car), keyed to the type.
    The vocabulary is the upstream's and is not enumerated by any lane that answers — an unknown
    type is an honest empty answer (THE ZERO-IS-200 LAW)."""
    from ..transport import call_provider
    vt = str(vehicle_type or "").strip()
    if vt:
        r = call_provider(provider, "makes_for_type", {"vehicle_type": vt, "format": "json"}, cache=cache, no_cache=no_cache)
    else:
        r = call_provider(provider, "all_makes", {"format": "json"}, cache=cache, no_cache=no_cache)
    data = _document(r, "makes")
    rows = _make_rows(data["Results"])
    return {"total": int(data.get("Count") or len(rows)), "count": len(rows),
            "vehicle_type": vt or None, "rows": rows, "params": {"vehicle_type": vt or None}, "_meta": r}


def models_raw(make, *, cache=None, no_cache=False):
    """-> {total, count, make_names, rows, params, _meta}. THE CONTAINS-MATCH LAW: the make is a
    name SEARCH, case-insensitive — honda answers 362 model rows across two registered makes
    (Honda 361 + Sundiro Honda Motorcycle 1); `make_names` lists the makes actually matched."""
    from ..transport import call_provider
    mk = _one(make, "make")
    r = call_provider(provider, "models_for_make", {"make": mk, "format": "json"}, cache=cache, no_cache=no_cache)
    data = _document(r, "models")
    rows = [{"make_id": x.get("Make_ID"), "make_name": _n(x.get("Make_Name")),
             "model_id": x.get("Model_ID"), "model_name": _n(x.get("Model_Name"))}
            for x in data["Results"] if isinstance(x, dict)]
    return {"total": int(data.get("Count") or len(rows)), "count": len(rows),
            "make_names": sorted({x["make_name"] for x in rows if x["make_name"]}), "rows": rows,
            "params": {"make": mk}, "_meta": r}


def _joined(parts):
    """non-empty parts joined by ONE space (an absent Address2 must not open a gap)"""
    return " ".join(p for p in (str(x or "").strip() for x in parts) if p) or None


def manufacturer_raw(name, *, cache=None, no_cache=False):
    """-> {total, count, rows, params, _meta}. THE CONTAINS-MATCH LAW: a name search, not an exact
    lookup — TOYOTA answers the joint ventures too. Rows are the official registration data
    verbatim: address, the registered contact channels, the principal officer of record, DBAs,
    manufacturer types and vehicle families (the public-register precedent of us_fmcsa's
    company officers and email address). NOT projected: SubmittedName / SubmittedOn /
    SubmittedPosition — the person who filed the record, not the manufacturer's registered data."""
    from ..transport import call_provider
    nm = _one(name, "name")
    r = call_provider(provider, "manufacturer", {"name": nm, "format": "json"}, cache=cache, no_cache=no_cache)
    data = _document(r, "manufacturer")
    rows = []
    for x in data["Results"]:
        if not isinstance(x, dict):
            continue
        rows.append({
            "mfr_id": x.get("Mfr_ID"), "mfr_common_name": _n(x.get("Mfr_CommonName")),
            "mfr_name": _n(x.get("Mfr_Name")), "dbas": _n(x.get("DBAs")),
            "address": _joined([x.get("Address"), x.get("Address2"), x.get("City"),
                                x.get("StateProvince"), x.get("PostalCode"), x.get("Country")]),
            "country": _n(x.get("Country")),
            "contact_email": _n(x.get("ContactEmail")), "contact_phone": _n(x.get("ContactPhone")),
            "contact_fax": _n(x.get("ContactFax")),
            "principal": _joined([x.get("PrincipalFirstName"), x.get("PrincipalLastName")]),
            "principal_position": _n(x.get("PrincipalPosition")),
            "manufacturer_types": [t.get("Name") for t in (x.get("ManufacturerTypes") or []) if isinstance(t, dict)],
            "vehicle_types": [v.get("Name") for v in (x.get("VehicleTypes") or []) if isinstance(v, dict)],
            "equipment_items": x.get("EquipmentItems") or [], "other_details": _n(x.get("OtherManufacturerDetails")),
            "primary_product": _n(x.get("PrimaryProduct")), "last_updated": _n(x.get("LastUpdated")),
        })
    return {"total": int(data.get("Count") or len(rows)), "count": len(rows), "rows": rows,
            "params": {"name": nm}, "_meta": r}

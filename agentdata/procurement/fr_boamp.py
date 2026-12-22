"""fr_boamp — BOAMP, the Bulletin officiel des annonces des marchés publics (France), through its
OpenDataSoft API (boamp-datadila.opendatasoft.com; keyless; published for the Premier ministre /
DILA).

procurement faces (0.3.111 = batch E45; admitted from research booklet 781, re-probed live
2026-12-16, tmp/probe-procurement-03111/ probe4 + probe5 + probe12 + probe16 + probe19).

Two faces on one provider:
  * `fr_boamp_ods --q pavage` — the notice records lane (search + filters + paging).
  * `fr_boamp_counts --by departement` — the aggregation lane (notice counts per value).

THE HUMAN-USE API EXCEPTION LAW (booklet 770 ruling; the third application after NWS and NDW):
robots.txt of this host disallows `/api/` for `*` — the research booklet had read the Disallow
list incompletely and wrote "API wide open". The face rides the documented API only (no web
traversal), so it is admissible under the ruling's three pieces, archived in the probe directory:
  1. an officially documented REST API — the publisher's own record on the national open-data
     portal, data.gouv.fr dataset "API BOAMP" (id 587ccbcd88ee382c669b81a4, organization
     "Premier ministre"), whose resource points at this very host's /api/ (json, csv, excel) and
     whose sibling resource is the DILA "Presentation API BOAMP" PDF;
  2. no web traversal — two JSON endpoints under /api/explore/v2.1/catalog/datasets/boamp/;
  3. a licence — the same data.gouv.fr record declares `fr-lo` (Licence Ouverte) for both its
     resources (evidence gap stated: the API's own catalogue metadata carries license = null).
The robots text is archived verbatim (robots_boamp-datadila.opendatasoft.com.body).

THE V2.1-ONLY LAW: v1 (/api/records/1.0/search/) silently DROPS an invalid `where` — it answers
200 with the whole corpus (nhits unchanged, the parameter not echoed) — while v2.1 answers an
explicit 400 {error_code, message}. The face rides v2.1, where every bad parameter is a visible
error: limit 101 -> "-1 <= limit <= 100", offset + limit > 10,000 -> "sum of offset + limit" 400,
an unknown field in where / select / order_by -> ODSQLError, a syntax fault -> ODSQLSyntaxError.

THE QUOTE LAW: ODSQL string and date literals take single quotes, and a quote inside a literal is
escaped with a BACKSLASH — `nomacheteur LIKE '%Ville d\\'Argenton%'` answers 9 rows, the SQL-style
doubling `''` is a 400, a bare quote is a 400. The face escapes every caller-supplied literal
(backslash first, then the quote).

THE SELECT-IS-THE-SHAPE LAW: a full record is ~26 KB because of `donnees`, a doubly encoded JSON
string holding the notice's structured form — with the buyer's named contact points inside. A full
100-record page is 2.6 MB; with the face's 23-field select it is ~1.1 KB per row (113 KB). The
face always sends the select and never asks for `donnees` / `gestion` (the World Bank face
precedent: embedded contact details stay out of the face; `notice_url` points at the notice).

THE NO-AMOUNT LAW: the dataset carries no contract-value field (`sum(estimatedValue)` answers
"Unknown field") — a BOAMP notice says who bought what from whom, never for how much.

THE FLATTENED-LOT LAW: a multi-valued field repeats a value when several lots flatten into one
notice — archived row 26-120923 lists 'EUROPE SERVICE SAS' twice in `titulaire`; the face keeps
each value once, in the upstream's order.

THE EMPTY-WINNER LAW (probe19, found by the CLI door live): the same array may hold EMPTY strings
beside real names — 305 notices all-time, every one of them naming a real winner too, with up to 49
empty elements in one notice ("Total energies electricité et gaz", ""). Unfiltered, the largest
'winner' group of 2026 is the 91,660 notices that name nobody, so the award lanes add
`titulaire IS NOT NULL`; under that clause group_by still explodes the empty strings into a group of
their own (305 all-time, shown as a winner that is not one). by=winner drops that group on the SDK's
side and asks for one group more so a page stays full — the server-side `titulaire != ''` would drop
the 305 notices themselves (API RESTAURATION 397 -> 396). In the records lane the empty elements
simply fall away and every real name stays.

THE LEADING-ZERO LAW (probe16, read off the archived 2026 groups): `code_departement` does not
spell departments the INSEE way. Departments 01-09 are stored WITHOUT the leading zero — '1' 1,367 /
'2' 1,495 / '6' 3,218 notices in 2026, and '08' appears once against 877 for '8' — and Corsica is
'20A' / '20B', not '2A' / '2B' (the overseas collectivities are 971-978 and 986-988). A filter
built on the official spelling would therefore miss most of nine departments. For any department
below 10 and for Corsica the face sends BOTH spellings (`departement="01"` and `departement="1"`
both become code_departement IN ('1', '01')); the publisher documents no field description
(catalogue: description null), so the reading rests on the notices themselves — '1' sits on
"Département de l'Ain", '6' on the city of Nice.

Vocabulary measured 2026-12-16 (1,736,791 notices): famille JOUE 852,801 (Marchés européens) /
FNS 663,919 (entre 90 k€ et seuils européens) / MAPA 206,274 (< 90 k€) / DSP 12,063 / DIVERS 1,729;
nature APPEL_OFFRE 1,180,601 (Avis de marché) / ATTRIBUTION 473,657 (Résultat de marché) /
RECTIFICATIF 72,732 / INTENTION_CONCLURE 4,125 / PRE-INFORMATION 2,877 / MODIFICATION 1,743 /
ANNULATION 515 / EX_ANTE_VOLONTAIRE 349 / PERIODIQUE 107 / AUTRE 47 / QUALIFICATION 13.
Search measured: `search(objet, 'pavage')` 148, `titulaire LIKE '%Bouygues%'` 1,917,
`nomacheteur='Ville de Paris'` 6,928, `code_departement='75'` 162,826. No month buckets: the
upstream answers 400 for date_trunc inside group_by.

Robots: no Crawl-delay -> 1 rps, burst 2. TTL: records 1 hour, counts 6 hours (a daily feed).
"""
import datetime
import re

from ..errors import SdkError

_BASE = "https://boamp-datadila.opendatasoft.com"
_PATH = "/api/explore/v2.1/catalog/datasets/boamp/records"
_FAMILLES = ("JOUE", "FNS", "MAPA", "DSP", "DIVERS")
_NATURES = ("APPEL_OFFRE", "ATTRIBUTION", "RECTIFICATIF", "INTENTION_CONCLURE", "PRE-INFORMATION",
            "MODIFICATION", "ANNULATION", "EX_ANTE_VOLONTAIRE", "PERIODIQUE", "AUTRE", "QUALIFICATION")
_SORTS = {
    "published_desc": "-dateparution",
    "published_asc": "dateparution",
    "deadline_asc": "datelimitereponse",
    "deadline_desc": "-datelimitereponse",
}
_LEAN = ("idweb,id,objet,famille,famille_libelle,nature,nature_libelle,type_avis,type_procedure,"
         "procedure_libelle,nomacheteur,titulaire,code_departement,dateparution,datefindiffusion,"
         "datelimitereponse,etat,perimetre,type_marche_facette,descripteur_libelle,annonce_lie,"
         "contractfolderid,url_avis")
_GROUP_FIELDS = {
    "famille": "famille",
    "nature": "nature",
    "departement": "code_departement",
    "etat": "etat",
    "perimetre": "perimetre",
    "contract_type": "type_marche_facette",
    "procedure": "procedure_libelle",
    "buyer": "nomacheteur",
    "winner": "titulaire",
}
_LIMIT_CAP = 100        # the upstream's own page ceiling
_WINDOW_CAP = 10000     # offset + limit
# THE LEADING-ZERO LAW: 1-9 with or without the leading zero, 10-99, Corsica as 2A / 2B or 20A / 20B,
# and the three-digit overseas collectivities (971-978, 986-988 in the archived groups)
_DEP_RE = re.compile(r"^(?:0?[1-9]|[1-9]\d|2[AB]|20[AB]|9[78]\d)$")
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

provider = {
    "id": "fr_boamp",
    "baseUrl": _BASE,
    "rate": {"rps": 1, "burst": 2},
    "ops": {
        # the same upstream path for both lanes; the op name keeps their caches apart
        "records": {"path": _PATH, "ttl": 3600, "timeout": 90.0},
        "counts": {"path": _PATH, "ttl": 6 * 3600, "timeout": 90.0},
    },
    "ttl": {},
}


def _lit(value):
    """A caller-supplied string inside a single-quoted ODSQL literal (THE QUOTE LAW)."""
    s = "".join(ch for ch in str(value) if ch >= " ")
    return "'" + s.replace("\\", "\\\\").replace("'", "\\'") + "'"


def _text(value, what, max_len=200):
    s = str(value or "").strip()
    if len(s) > max_len:
        raise SdkError("usage_error", provider="fr_boamp", detail=f"{what} is limited to {max_len} characters, got {len(s)}")
    return s or None


def _date(value, what):
    s = str(value or "").strip()
    if s:
        try:
            if not _DATE_RE.fullmatch(s):
                raise ValueError(s)
            datetime.date.fromisoformat(s)           # 2026-13-01 is not a date either
        except ValueError:
            raise SdkError("usage_error", provider="fr_boamp",
                           detail=f"{what} takes a calendar date as YYYY-MM-DD, got {value!r}")
    return s or None


def _codes(values, pattern, allowed, what):
    """A closed-set multi-value argument -> verbatim codes (unique, order kept); `pattern` shapes each."""
    if values is None:
        return []
    values = [values] if isinstance(values, str) else list(values)
    out = []
    for v in values:
        s = str(v or "").strip().upper()
        if not pattern.fullmatch(s) or s not in allowed:
            raise SdkError("usage_error", provider="fr_boamp",
                           detail=f"{what} takes {'|'.join(allowed)}, got {v!r}")
        if s not in out:
            out.append(s)
    return out


def _spellings(code):
    """THE LEADING-ZERO LAW: every spelling the register is known to use for this department."""
    if code in ("2A", "2B"):
        return ["20" + code[1], code]
    if code in ("20A", "20B"):
        return [code, "2" + code[2]]
    if len(code) == 1:
        return [code, "0" + code]
    if code[0] == "0" and len(code) == 2:
        return [code[1], code]
    return [code]


def _departements(values):
    """-> (the spellings sent upstream, the caller's codes). The publisher's spelling comes first."""
    if values is None:
        return [], []
    values = [values] if isinstance(values, (str, int)) else list(values)   # 1 and "01" are both one code
    sent, echo = [], []
    for v in values:
        s = str(v or "").strip().upper()
        if not _DEP_RE.fullmatch(s):
            raise SdkError("usage_error", provider="fr_boamp",
                           detail="departement takes INSEE department codes (01-95, written 1-9 or 01-09 for the "
                                  "single-digit ones; 2A / 2B; 971-988), got {v!r}")
        if s not in echo:
            echo.append(s)
        for sp in _spellings(s):
            if sp not in sent:
                sent.append(sp)
    return sent, echo


def _slice(limit, offset):
    try:
        lim, off = int(limit), int(offset)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="fr_boamp",
                       detail=f"limit must be an integer 1-{_LIMIT_CAP} and offset an integer >= 0, "
                              f"got limit={limit!r} offset={offset!r}")
    if not 1 <= lim <= _LIMIT_CAP:
        raise SdkError("usage_error", provider="fr_boamp",
                       detail=f"limit must be 1-{_LIMIT_CAP} (the upstream's page ceiling), got {limit!r}")
    if off < 0:
        raise SdkError("usage_error", provider="fr_boamp", detail="offset must be >= 0")
    if off + lim > _WINDOW_CAP:
        raise SdkError("usage_error", provider="fr_boamp",
                       detail=f"offset {off} + limit {lim} exceeds the upstream's 10,000-row window — "
                              f"narrow the filters (date window, departement, buyer) instead of paging deeper "
                              f"(the upstream answers HTTP 400 beyond it)")
    return lim, off


def _filters(q=None, buyer=None, winner=None, departement=None, famille=None, nature=None,
             published_from=None, published_to=None, deadline_from=None, awards_only=False):
    """-> (ODSQL where clause or None, the echo dict). Every caller-supplied piece rides _lit()."""
    parts = []
    q, buyer, winner = _text(q, "q"), _text(buyer, "buyer"), _text(winner, "winner")
    deps, dep_echo = _departements(departement)
    fam = _codes(famille, re.compile(r"^[A-Z]+$"), _FAMILLES, "famille")
    nat = _codes(nature, re.compile(r"^[A-Z_\-]+$"), _NATURES, "nature")
    pf, pt = _date(published_from, "published_from"), _date(published_to, "published_to")
    df = _date(deadline_from, "deadline_from")
    if pf and pt and pf > pt:
        raise SdkError("usage_error", provider="fr_boamp",
                       detail=f"published_from ({pf}) is after published_to ({pt})")
    if q:
        parts.append(f"search(objet, {_lit(q)})")
    if buyer:
        parts.append(f"nomacheteur LIKE {_lit('%' + buyer + '%')}")
    if winner:
        parts.append(f"titulaire LIKE {_lit('%' + winner + '%')}")
    if deps:
        parts.append("code_departement IN (" + ", ".join(_lit(d) for d in deps) + ")")
    if fam:
        parts.append("famille IN (" + ", ".join(_lit(x) for x in fam) + ")")
    if nat:
        parts.append("nature IN (" + ", ".join(_lit(x) for x in nat) + ")")
    if pf:
        parts.append(f"dateparution>=date{_lit(pf)}")
    if pt:
        parts.append(f"dateparution<=date{_lit(pt)}")
    if df:
        parts.append(f"datelimitereponse>=date{_lit(df)}")
    if awards_only:
        parts.append("titulaire IS NOT NULL")
    echo = {"q": q, "buyer": buyer, "winner": winner, "departement": dep_echo, "famille": fam,
            "nature": nat, "published_from": pf, "published_to": pt, "deadline_from": df,
            "awards_only": bool(awards_only)}
    return (" AND ".join(parts) or None), echo


def _n(v):
    return None if v is None or (isinstance(v, str) and not v.strip()) else v


def _list(v):
    """A multi-valued field -> its unique values in the upstream's order. THE FLATTENED-LOT LAW: the
    register repeats a value when several lots flatten into one notice — archived row 26-120923 lists
    'EUROPE SERVICE SAS' twice in `titulaire`; a name once is the fact."""
    if v is None or v == "":
        return []
    out = []
    for x in (v if isinstance(v, list) else [v]):
        x = _n(x)
        if x is not None and x not in out:
            out.append(x)
    return out


def _row(r):
    return {"idweb": r.get("idweb"), "objet": _n(r.get("objet")), "famille": _n(r.get("famille")),
            "famille_label": _n(r.get("famille_libelle")), "nature": _n(r.get("nature")),
            "nature_label": _n(r.get("nature_libelle")), "notice_types": _list(r.get("type_avis")),
            "procedure": _n(r.get("procedure_libelle")), "buyer": _n(r.get("nomacheteur")),
            "winners": _list(r.get("titulaire")), "departements": _list(r.get("code_departement")),
            "published": _n(r.get("dateparution")), "diffusion_end": _n(r.get("datefindiffusion")),
            "deadline": _n(r.get("datelimitereponse")), "state": _n(r.get("etat")),
            "scope": _n(r.get("perimetre")), "contract_types": _list(r.get("type_marche_facette")),
            "descriptors": _list(r.get("descripteur_libelle")), "related_notices": _list(r.get("annonce_lie")),
            "contract_folder_id": _n(r.get("contractfolderid")), "notice_url": _n(r.get("url_avis"))}


def _answer(data, what):
    if not isinstance(data, dict) or not isinstance(data.get("results"), list):
        raise SdkError("upstream_unavailable", provider="fr_boamp",
                       detail=f"the BOAMP {what} answer is not the expected total_count/results document")
    return [x for x in data["results"] if isinstance(x, dict)], data.get("total_count")


def records_raw(q=None, *, buyer=None, winner=None, departement=None, famille=None, nature=None,
                published_from=None, published_to=None, deadline_from=None, awards_only=False,
                sort="published_desc", limit=20, offset=0, cache=None, no_cache=False):
    """-> {total, count, offset, limit_applied, rows, params, _meta}. THE SELECT-IS-THE-SHAPE LAW:
    the 23-field projection is always sent (there is no --full lane — the notice form with its
    contact points is never requested; `notice_url` on every row leads to it). `limit` is a ceiling
    the face keeps even if the upstream over-delivers."""
    from ..transport import call_provider

    lim, off = _slice(limit, offset)
    srt = str(sort or "published_desc").strip().lower()
    if srt not in _SORTS:
        raise SdkError("usage_error", provider="fr_boamp", detail=f"sort takes {'|'.join(_SORTS)}, got {sort!r}")
    where, echo = _filters(q, buyer, winner, departement, famille, nature, published_from,
                           published_to, deadline_from, awards_only)
    r = call_provider(provider, "records", {"limit": lim, "offset": off, "select": _LEAN,
                                            "order_by": _SORTS[srt], "where": where},
                      cache=cache, no_cache=no_cache)
    results, total = _answer(r["data"], "records")
    rows = [_row(x) for x in results[:lim]]
    return {"total": total, "count": len(rows), "offset": off, "limit_applied": lim, "rows": rows,
            "params": dict(echo, sort=srt, limit=lim, offset=off), "_meta": r}


def counts_raw(by="departement", *, departement=None, published_from=None, published_to=None,
               buyer=None, awards_only=False, limit=100, offset=0, cache=None, no_cache=False):
    """-> {by, field, total, count, offset, limit_applied, groups[{value, count}], params, _meta}.
    Notice counts per value of one field (THE AGGREGATION LANE): group_by + count(*), ordered by
    count descending. `by` is a closed set of nine fields; by=winner counts award notices only
    (rows that name a winner) and never shows the empty-winner group (THE EMPTY-WINNER LAW) —
    awards_only does the same for any other field."""
    from ..transport import call_provider

    key = str(by or "departement").strip().lower()
    if key not in _GROUP_FIELDS:
        raise SdkError("usage_error", provider="fr_boamp",
                       detail=f"by takes {'|'.join(_GROUP_FIELDS)}, got {by!r}")
    lim, off = _slice(limit, offset)
    where, echo = _filters(None, buyer, None, departement, None, None, published_from,
                           published_to, None, awards_only=(awards_only or key == "winner"))
    field = _GROUP_FIELDS[key]
    # THE EMPTY-WINNER LAW: `titulaire` is an array that may hold empty strings beside real names (305
    # notices all-time, every one of them naming a real winner too; up to 49 empty elements in one
    # notice), and group_by explodes each empty string into a group of its own. The face drops that
    # group and asks for ONE group more, so a page stays full. The server-side clause
    # `titulaire != ''` is deliberately not used: it drops the 305 notices themselves (probe19).
    drops_empty = key == "winner"
    fetch = min(lim + 1, _LIMIT_CAP, _WINDOW_CAP - off) if drops_empty else lim
    r = call_provider(provider, "counts", {"limit": fetch, "offset": off, "group_by": field,
                                           "select": f"count(*) as n, {field} as v",
                                           "order_by": "count(*) desc", "where": where},
                      cache=cache, no_cache=no_cache)
    results, total = _answer(r["data"], "counts")
    if drops_empty:
        # the upstream's total_count of a grouped answer is the number of groups on THIS page
        # (probe5: limit 5 answers total_count 5 against 109 groups), so the page is recounted here
        results = [x for x in results if str(x.get("v") or "").strip()]
    groups = [{"value": x.get("v"), "count": x.get("n")} for x in results[:lim]]
    if drops_empty:
        total = len(groups)
    return {"by": key, "field": field, "total": total, "count": len(groups), "offset": off,
            "limit_applied": lim, "groups": groups,
            "params": {"by": key, "departement": echo["departement"], "buyer": echo["buyer"],
                       "published_from": echo["published_from"], "published_to": echo["published_to"],
                       "awards_only": bool(awards_only or key == "winner"), "limit": lim, "offset": off},
            "_meta": r}

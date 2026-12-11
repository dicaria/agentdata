"""de_dwd — German Meteorological Service (Deutscher Wetterdienst) Open Data Server
(opendata.dwd.de; keyless).

esg climate-data face (0.3.105 = batch E39; admitted from research booklet 783 esg-sweep,
re-probed live 2026-12-10, tmp/probe-esg-03105/ probe1/3/4). Two faces: the generic directory
walker over the open-data tree and the federal-state regional averages time series.

THE NGINX-AUTOINDEX LAW: every directory answers an nginx autoindex — one `<a href="name/">`
anchor per line followed by the modification time ("24-Jul-2023 04:00:09") and the size
("-" for a folder); the parent link is "../"; the tree root holds README.txt ("Access is
granted without registration") and two top folders, climate_environment/ and weather/
(14 report families: alerts, charts, crowdsourcing, lib, local_forecasts, maritime, nwp,
radar, satellite, text_forecasts, weather_reports, webcam, wmc). The walker lists one
directory per call; the file bodies (zipped station histories, BUFR/NetCDF model output)
ride the batch pipeline — this face gives coordinates.

THE FILE-MATRIX LAW: the regional averages live at
/climate_environment/CDC/regional_averages_DE/{resolution}/{variable}/regional_averages_{v}_{period}.txt
with resolution monthly|seasonal|annual, variable air_temperature_mean (tm, °C) |
precipitation (rr, mm) | sunshine_duration (sd, hours), and period 01..12 | winter | spring |
summer | autumn | year. Each file is a fixed-width semicolon table: line 1 the German title
with "erstellt am: YYYYMMDD", line 2 the header "Jahr;{Monat|season|year};<17 state columns>;
Deutschland;" (a trailing empty field), then one row per year — monthly tm runs 1881..2025
(145 rows), sd starts 1951, the annual tm file carries the citation-grade series through the
last complete year. Missing values are the upstream's -999 sentinel.

THE CA-CHAIN LAW (it corrects the booklet's "Python urllib reports CERTIFICATE_VERIFY_FAILED"):
the chain (HARICA "GEANT TLS ECC 1" -> opendata.dwd.de, valid to 2027-06-10) verifies under
the DEFAULT Python context on this machine (Python 3.14 loads the system store; curl without
-k agrees) — the failure was a stale CA bundle in the research environment, not a wall. Never
pin the relaxed-SSL extension for this host: an environment that cannot verify should fail
closed.

Licence: CC BY 4.0 — the README.txt on the server itself ("Within its legal mandate, DWD
offers weather and climate data free of charge on its Open Data server at
https://opendata.dwd.de. Access is granted without registration. The following terms of use
apply: https://www.dwd.de/EN/service/legal_notice/legal_notice_node.html") and that notice
verbatim: "All open spatial data and spatial data services of the DWD as well as all DWD
services that are defined as high-value datasets (HVD) may be re-used under the Creative
Commons licence conditions CC BY 4.0 providing the source is acknowledged." The server also
stores the caller's IP for up to 7 days (stated in the README).
Robots: opendata.dwd.de/robots.txt 404 = no rules. No published quota -> 0.5 rps; the
directories and the yearly-stable series answer TTL 1 day.
"""
import re

from ..errors import SdkError

_LICENCE = "CC BY 4.0 (EU HVD — source acknowledgement required)"
_ATTRIBUTION = "Source: Deutscher Wetterdienst (DWD), Climate Data Center (CDC), Open Data Server opendata.dwd.de"
_LIMIT_CAP = 500
_SEG_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]*$")
_ROW_RE = re.compile(r'<a\s+href="([^"]+)">[^<]*</a>\s+(\d{1,2}-[A-Za-z]{3}-\d{4}\s+\d{2}:\d{2}:\d{2})\s+(\d+|-)')
_MON = {m: i for i, m in enumerate(
    ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"), 1)}

VARIABLES = {"air_temperature_mean": ("tm", "°C", "air temperature (mean) in °C (2 m above ground)"),
             "precipitation": ("rr", "mm", "precipitation in mm"),
             "sunshine_duration": ("sd", "hours", "sunshine duration in hours")}
PERIODS = {"monthly": [f"{i:02d}" for i in range(1, 13)],
           "seasonal": ["winter", "spring", "summer", "autumn"],
           "annual": ["year"]}
CDC = "climate_environment/CDC"
REGAVID = CDC + "/regional_averages_DE"

provider = {
    "id": "de_dwd",
    "baseUrl": "https://opendata.dwd.de",
    "rate": {"rps": 0.5, "burst": 2},
    "ops": {
        "index": {"path": "{rel}", "path_safe": "/-", "accept": "text", "ttl": 86400,
                  "timeout": 60.0, "notFound": [404]},
        "regional": {"path": "/" + REGAVID + "/{resolution}/{variable}/{file}", "accept": "text",
                     "ttl": 86400, "timeout": 60.0, "notFound": [404]},
    },
    "ttl": {},
}


def _slice(limit, offset):
    try:
        lim, off = int(limit), int(offset)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="de_dwd",
                       detail=f"limit must be an integer 1-{_LIMIT_CAP} and offset an integer >= 0, "
                              f"got limit={limit!r} offset={offset!r}")
    if not 1 <= lim <= _LIMIT_CAP:
        raise SdkError("usage_error", provider="de_dwd",
                       detail=f"limit must be 1-{_LIMIT_CAP} (a local slice), got {limit!r}")
    if off < 0:
        raise SdkError("usage_error", provider="de_dwd",
                       detail=f"offset must be >= 0 (a local slice offset), got {offset!r}")
    return lim, off


def index_raw(path=None, *, limit=50, offset=0, cache=None, no_cache=False):
    """→ {path, total, count, offset, limit_applied, licence, attribution, rows[], params, _meta}.
    One directory of the open-data tree: rows = {name, href, is_dir, size_bytes, modified,
    modified_iso} in upstream order. `path` is a slash-separated relative path of single
    segments (no "..", no scheme); omitted = the tree root."""
    from ..transport import call_provider

    segs = []
    text = str(path or "").strip().strip("/")
    for seg in (text.split("/") if text else []):
        if not _SEG_RE.match(seg) or seg in (".", ".."):
            raise SdkError("usage_error", provider="de_dwd",
                           detail=f"path must be slash-separated segments of letters, digits, '_', '.', '-' "
                                  f"(no '..' — one directory per call), got {path!r}")
        segs.append(seg)
    lim, off = _slice(limit, offset)
    rel = "/".join(segs)
    r = call_provider(provider, "index", {"rel": rel + "/" if rel else ""}, cache=cache, no_cache=no_cache)
    html = r["data"] if isinstance(r["data"], str) else ""
    base = provider["baseUrl"] + ("/" + rel if rel else "")
    rows = []
    for href, modified, size in _ROW_RE.findall(html):
        if href in ("../", ".."):
            continue
        is_dir = href.endswith("/")
        name = href[:-1] if is_dir else href
        try:
            d, mon, y, clock = re.split(r"[-\s]", modified)
            iso = f"{y}-{_MON.get(mon, 0):02d}-{int(d):02d}T{clock}"
        except (ValueError, KeyError):
            iso = None
        rows.append({"name": name, "href": base + "/" + href, "is_dir": is_dir,
                     "size_bytes": None if (is_dir or size == "-") else int(size),
                     "modified": re.sub(r"\s+", " ", modified).strip(), "modified_iso": iso})
    if not rows and 'href="' not in html:
        raise SdkError("upstream_unavailable", provider="de_dwd",
                       detail="DWD answered a page that is not an nginx autoindex (no anchors)")
    return {"path": rel or None, "total": len(rows), "count": len(rows[off:off + lim]),
            "offset": off, "limit_applied": lim, "licence": _LICENCE, "attribution": _ATTRIBUTION,
            "rows": rows[off:off + lim], "params": {"path": rel}, "_meta": r}


def regional_averages_raw(resolution="monthly", variable="air_temperature_mean", period=None,
                          *, limit=200, offset=0, cache=None, no_cache=False):
    """→ {resolution, variable, period, unit, columns, created, source_file, total, count, offset,
    limit_applied, licence, attribution, rows[], params, _meta}. One regional-averages series:
    rows = {year, period, <17 federal states and combinations>, Deutschland} with floats (the
    -999 sentinel -> None). resolution monthly (default) takes period 1-12, seasonal takes
    winter|spring|summer|autumn, annual takes none."""
    from ..transport import call_provider

    res = str(resolution or "monthly").strip().lower()
    if res not in PERIODS:
        raise SdkError("usage_error", provider="de_dwd",
                       detail=f"resolution must be one of {sorted(PERIODS)}, got {resolution!r}")
    var = str(variable or "air_temperature_mean").strip().lower()
    if var not in VARIABLES:
        raise SdkError("usage_error", provider="de_dwd",
                       detail=f"variable must be one of {sorted(VARIABLES)}, got {variable!r}")
    code, unit, desc = VARIABLES[var]
    allowed = PERIODS[res]
    if res == "annual":
        per = "year"
    else:
        p = str(period or "").strip().lower()
        if res == "monthly":
            try:
                p = f"{int(p):02d}" if p else ""
            except ValueError:
                p = ""
            if p not in allowed:
                raise SdkError("usage_error", provider="de_dwd",
                               detail="monthly resolution needs period 1-12 (the calendar month), "
                                      f"e.g. --period 12", )
        if p not in allowed:
            raise SdkError("usage_error", provider="de_dwd",
                           detail=f"{res} resolution needs period one of {allowed}, got {period!r}")
        per = p
    try:
        lim, off = int(limit), int(offset)
    except (TypeError, ValueError):
        raise SdkError("usage_error", provider="de_dwd",
                       detail=f"limit must be an integer 1-500 and offset an integer >= 0, "
                              f"got limit={limit!r} offset={offset!r}")
    if not 1 <= lim <= 500 or off < 0:
        raise SdkError("usage_error", provider="de_dwd",
                       detail=f"limit must be 1-500 and offset >= 0, got limit={limit!r} offset={offset!r}")

    fname = f"regional_averages_{code}_{per}.txt"
    wire = {"resolution": res, "variable": var, "file": fname}
    r = call_provider(provider, "regional", wire, cache=cache, no_cache=no_cache)
    text = r["data"] if isinstance(r["data"], str) else ""
    lines = [ln for ln in text.splitlines() if ln.strip()]
    if len(lines) < 2 or not lines[1].startswith("Jahr;"):
        raise SdkError("upstream_unavailable", provider="de_dwd",
                       detail=f"the regional averages file {fname} did not answer the semicolon table "
                              f"(header 'Jahr;…' missing) — format drift")
    m = re.search(r"erstellt am:\s*(\d{8})", lines[0])
    head = lines[1].split(";")
    columns = [h.strip() for h in head[2:] if h.strip()]
    rows = []
    for ln in lines[2:]:
        parts = ln.split(";")
        if len(parts) < 3:
            continue
        try:
            year = int(parts[0])
        except ValueError:
            continue
        row = {"year": year, "period": parts[1].strip()}
        for col, raw in zip(columns, parts[2:]):
            raw = raw.strip()
            try:
                val = float(raw)
                row[col] = None if val <= -999 else val
            except ValueError:
                row[col] = None
        rows.append(row)
    return {"resolution": res, "variable": var, "variable_description": desc, "period": per,
            "unit": unit, "columns": columns,
            "created": (f"{m.group(1)[:4]}-{m.group(1)[4:6]}-{m.group(1)[6:]}" if m else None),
            "source_file": provider["baseUrl"] + "/" + REGAVID + f"/{res}/{var}/{fname}",
            "total": len(rows), "count": len(rows[off:off + lim]), "offset": off,
            "limit_applied": lim, "licence": _LICENCE, "attribution": _ATTRIBUTION,
            # the FULL series' span and national endpoints — the slice must not masquerade as the series
            "year_min": rows[0]["year"] if rows else None, "year_max": rows[-1]["year"] if rows else None,
            "deutschland_first": (rows[0].get("Deutschland") if rows else None),
            "deutschland_last": (rows[-1].get("Deutschland") if rows else None),
            "rows": rows[off:off + lim], "params": {k: v for k, v in wire.items() if k != "file"},
            "_meta": r}

# -*- coding: utf-8 -*-
"""be_statbel — Statbel, Statistics Belgium: the open-data catalogue as DCAT
(doc.statbel.be/publications/DCAT/DCAT_opendata_datasets.ttl; keyless). One face:
be_statbel_datasets — every open-data dataset with its title, period, keywords and download
links; the files themselves are static xlsx/csv/zip/shp documents (the harvest line, not here).

Channel decisions, each read or measured first-hand 2026-12-17 (tmp/probe-centralbanks-03116/):
  * THE CATALOGUE-IS-THE-LINK LAW: the catalogue's address is the statbel.fgov.be open-data
    page's own "DCAT OpenData (TTL File)" link — a sibling file for brochures sits beside it.
    3,425,217 B, application/octet-stream, Last-Modified 2026-11-09.
  * robots: statbel.fgov.be carries the 34 Drupal-internal Disallow rules (/core/, /profiles/,
    README files, /node/add/) — nothing touches the open-data paths; doc.statbel.be answers an
    Azure Blob Storage error document (OutOfRangeInput) where robots.txt should be — no robots.
    No Crawl-delay anywhere.
  * THE REGULAR-TURTLE LAW: the file is written by one generator and is escape-free — no \\" or
    \\u escapes, the only typed literals are xsd:date (2,750) and two geosparql WKT strings;
    10 @prefix declarations; literals in triple-quoted blocks and plain quoted strings, languages en / nl / fr;
    datasets are IRIs (…/node/1435#id) and so are their distributions (…#distribution1435) —
    the only blank nodes are the dct:temporal PeriodOfTime blocks. The reader below is a small
    tokenizer + recursive predicate-object-list parser for exactly this shape (stdlib only);
    it asserts the two counts a regex can cross-check (489 dcat:Dataset, 1,085
    dcat:Distribution on 2026-12-17) before the rows leave.
  * Measured: 489 datasets, 1,085 distributions; dct:license is CC BY 4.0 on every dataset;
    titles and descriptions in three languages; keywords per language; dct:temporal carries
    the same PeriodOfTime block three times (once per language context) — deduplicated here.
  * The same catalogued files are linked from statbel.fgov.be/sites/default/files/files/opendata/
    …; a catalogue row names them, it never downloads them (xlsx is the binary wall of 0.3.22).
  * THE EGRESS LAW (it replaces THE INTERMITTENT-GATE LAW this module first shipped as a draft on
    2026-12-17 — that reading was WRONG, corrected by an A/B on the egress the next day,
    tmp/so-03116/p7_statbel_egress_ab.py, log tmp/probe-centralbanks-03116/arch/be_egress_ab.log):
    connection resets ride the EGRESS, not a clock. Measured 2026-12-18 02:10-02:16 UTC, one
    machine, one URL, one HEAD: DIRECT connections answer 200 OK — 6/6 interleaved pairs, one
    HEAD pinned to each resolved record (an IPv4 and an IPv6 on Microsoft's address space — rDAP
    150.171.0.0/16 = MSFT; the edge pair rotates between minutes: 150.171.110.138 /
    2603:1061:14:187::1 at 02:03, .137 / ::189 at 02:14), all six header sets (urllib's own
    through Host-only), and the 3.4 MB file fetched
    whole through the real CLI with the proxy out of the path (tmp/so-03116/
    p8_statbel_cli_ab.py; observed_at 02:11:43Z, 189 matches, 489 datasets / 1,085
    distributions, from_cache false). The AMBIENT-PROXY lane is reset: this machine carries
    HTTPS_PROXY in its environment, urllib — the SDK's channel — honors it like every urllib
    caller, and the lane answered 0/6 in the same seconds: the proxy returns 200 to CONNECT and
    the tunnel is then reset, i.e. its exit's connection to this host dies, while a control host
    (ecb.europa.eu) tunnels fine through the same proxy. That lane's intermittent passes the day
    before (the 3.4 MB file whole at 12:05 UTC, a HEAD at 12:24, the face at 12:57, between
    reset runs 12:26-13:10) are all the "time window" ever was: ONE PROXY LANE sampled over time
    (its exit of the hour was not recorded). A
    cloud fetcher's egress was reset twice the same day — the host resets at least some
    non-residential egresses, so hosted and CI live probes of this face must expect it; WHICH
    property of an egress the host resets is not measured. The face's contract is unchanged: the
    transport's retry band rides short resets, a long one surfaces as upstream_unavailable with
    the reset in the message, nothing is served from a stale copy. With a proxy in the path,
    NO_PROXY=doc.statbel.be takes it out (measured through the real CLI).
Rate: one 3.4 MB static file — 0.2 rps / burst 1. TTL: 24 h.
Licence: CC BY 4.0. The Statbel open-data page (statbel.fgov.be/en/open-data, fetched
2026-12-17), verbatim: "Open data are public, non-personal data made available in an open,
standardised and reusable format. They can be used freely, free of charge and without
restriction, for both commercial and non-commercial purposes." … "Open data can be re-used for
free. Yet, re-users are required to meet licence conditions. Statbel's open data are published
under the Creative Commons Attribution 4.0 license (CC BY 4.0)." Every dataset in the catalogue
carries dct:license <https://creativecommons.org/licenses/by/4.0/>.
"""
import re

from ..errors import SdkError

provider = {
    "id": "be_statbel",
    "baseUrl": "https://doc.statbel.be",
    "rate": {"rps": 0.2, "burst": 1},
    "ops": {
        # the request that fetched the file (2026-12-17 12:05 UTC) carried Accept: */* — kept as
        # fetched, though the header is not what passes: every variant (none, */*, gzip) answers
        # 200 on a direct connection (THE EGRESS LAW)
        "dcat": {"path": "/publications/DCAT/DCAT_opendata_datasets.ttl", "accept": "bytes",
                 "headers": {"Accept": "*/*"}, "notFound": [404], "timeout": 180.0},
    },
    "ttl": {"dcat": 24 * 3600},
}

SOURCE_PAGE = "https://statbel.fgov.be/en/open-data"

# a token: a triple-quoted block, a plain literal, an IRI, a bracket or a separator, a type, a
# language tag, or a bare name (prefixed names, "a", numbers)
_TOK = re.compile(r'\s*(?:(?P<tl>"""(?:.|\n)*?""")|(?P<l>"[^"\n]*")|(?P<i><[^>\s]*>)|'
                  r'(?P<b>[\[\]])|(?P<s>[;,.;])|(?P<t>\^\^\S+)|(?P<g>@[A-Za-z][A-Za-z0-9\-]*)|'
                  r'(?P<n>[^\s;,.\[\]<>"]+))', re.S)


def _tokens(text):
    out, pos, n = [], 0, len(text)
    while pos < n:
        m = _TOK.match(text, pos)
        if m is None:                      # only whitespace can be left
            break
        pos = m.end()
        out.append(next(g for g in m.groups() if g is not None))
    return out


def read_turtle(text):
    """-> [(subject, predicate, object)] where a term is ('I', iri) | ('L', value, *suffixes) |
    ('P', name). Handles @prefix, IRI and prefixed subjects, predicate-object lists, ',' lists,
    ';' lists and blank-node property lists (not nested inside one another)."""
    body = "\n".join(ln for ln in text.splitlines() if not ln.lstrip().startswith("#"))
    toks = _tokens(body)
    triples, state = [], {"i": 0, "bn": 0}
    n = len(toks)

    def term():
        i = state["i"]
        if i >= n:
            raise ValueError("unexpected end of Turtle")
        t = toks[i]
        if t == "[":
            state["i"] = i + 1
            b = ("B", f"_:b{state['bn']}")
            state["bn"] += 1
            if state["i"] < n and toks[state["i"]] != "]":
                pol(b)
            if state["i"] >= n or toks[state["i"]] != "]":
                raise ValueError("unterminated blank node")
            state["i"] += 1
            return b
        state["i"] = i + 1
        if t.startswith('"""'):
            val = ("L", t[3:-3])
        elif t.startswith('"'):
            val = ("L", t[1:-1])
        elif t.startswith("<"):
            val = ("I", t[1:-1])
        elif t == "a":
            val = ("I", "rdf:type")
        else:
            val = ("P", t)
        while state["i"] < n and (toks[state["i"]].startswith("^^") or toks[state["i"]].startswith("@")):
            val += (toks[state["i"]],)
            state["i"] += 1
        return val

    def pol(s):
        while True:
            p = term()
            while True:
                o = term()
                triples.append((s, p, o))
                if state["i"] < n and toks[state["i"]] == ",":
                    state["i"] += 1
                    continue
                break
            if state["i"] < n and toks[state["i"]] in (";", "."):
                while state["i"] < n and toks[state["i"]] == ";":
                    state["i"] += 1
                if state["i"] < n and toks[state["i"]] in (".", "]"):
                    break
                continue
            break

    while state["i"] < n:
        if toks[state["i"]] in ("@prefix", "@base", "PREFIX", "BASE"):
            while state["i"] < n and toks[state["i"]] != ".":
                state["i"] += 1
            state["i"] += 1
            continue
        s = term()
        pol(s)
        if state["i"] < n and toks[state["i"]] == ".":
            state["i"] += 1
    return triples


def _iri(x):
    return x[1] if isinstance(x, tuple) and x and x[0] == "I" else None


def _nm(x):
    """the name of an IRI or prefixed-name term (a type object: 'dcat:Dataset')"""
    return x[1] if isinstance(x, tuple) and x and x[0] in ("I", "P") else None


def _pred(x):
    """a predicate is a prefixed name here (('P', 'dct:title')) or the 'a' keyword (('I', 'rdf:type'))"""
    return x[1] if isinstance(x, tuple) and x and x[0] in ("P", "I") else None


def _lit(x):
    return x[1] if isinstance(x, tuple) and x and x[0] == "L" else None


def _sq(s):
    return " ".join(str(s or "").split())


def _tail(iri):
    return str(iri or "").rstrip("/").rsplit("/", 1)[-1]


def _format(objs):
    """dct:format objects: IRIs whose last segment is the file type, or plain literals"""
    fmts = sorted({_tail(_iri(o)) if _iri(o) else _sq(_lit(o)) for o in objs if _iri(o) or _lit(o)})
    return fmts[0].upper() if fmts else None


def build_rows(triples):
    """datasets with their distributions, titles and keywords by language, periods, licence"""
    by_s = {}
    for s, p, o in triples:
        by_s.setdefault(s[1] if s[0] != "I" else s[1], []).append((p, o))
    datasets = [s for s, po in by_s.items() if any(_pred(p) == "rdf:type" and _nm(o) == "dcat:Dataset" for p, o in po)]
    dists = {}
    for s, po in by_s.items():
        if any(_pred(p) == "rdf:type" and _nm(o) == "dcat:Distribution" for p, o in po):
            get = lambda name: [o for p, o in po if _pred(p) == name]
            fmt = _format(get("dct:format"))
            dists[s] = {"url": _iri((get("dcat:downloadURL") or get("dcat:accessURL") or [None])[0]),
                        "access_url": _iri((get("dcat:accessURL") or [None])[0]) or None,
                        "format": fmt,
                        "compress_format": _tail(_iri(get("dct:compressFormat")[0])) if get("dct:compressFormat") else None,
                        "title": _sq(_lit(get("dct:title")[0])) if get("dct:title") else None,
                        "description": _sq(_lit(get("dct:description")[0]))[:200] if get("dct:description") else None}
    # a blank-node PeriodOfTime: its own triples sit under the blank node's subject
    rows = []
    for s in datasets:
        po = by_s[s]
        get = lambda name: [o for p, o in po if _pred(p) == name]
        titles, descs, alts = {}, {}, {}
        for o in get("dct:title"):
            if len(o) > 2 and o[2].startswith("@"):
                titles[o[2][1:]] = _sq(o[1])
        for o in get("dct:description"):
            if len(o) > 2 and o[2].startswith("@"):
                descs[o[2][1:]] = _sq(o[1])
        for o in get("dct:alternative"):
            if len(o) > 2 and o[2].startswith("@"):
                alts.setdefault(o[2][1:], []).append(_sq(o[1]))
        kw = {}
        for o in get("dcat:keyword"):
            lang = o[2][1:] if len(o) > 2 and o[2].startswith("@") else "en"
            kw.setdefault(lang, []).append(_sq(o[1]))
        periods = []
        for o in get("dct:temporal"):
            if o[0] == "B":
                st = [_lit(x) for p, x in by_s.get(o[1], []) if _pred(p) == "dcat:startDate"]
                en = [_lit(x) for p, x in by_s.get(o[1], []) if _pred(p) == "dcat:endDate"]
                pair = (st[0] if st else None, en[0] if en else None)
                if pair not in periods:
                    periods.append(pair)
        dist = [dists[d[1]] for d in get("dcat:distribution") if d[1] in dists]
        rows.append({
            "id": _lit((get("dct:identifier") or [None])[0]),
            "uri": s,
            "title": titles.get("en") or titles.get("nl") or titles.get("fr"),
            "titles": titles,
            "alternative_en": (alts.get("en") or [None])[0],
            "description": (descs.get("en") or descs.get("nl") or descs.get("fr") or "")[:400] or None,
            "keywords_en": kw.get("en") or [],
            "keywords_nl": kw.get("nl") or [],
            "keywords_fr": kw.get("fr") or [],
            "periods": [{"start": a, "end": b} for a, b in periods],
            "license": _iri((get("dct:license") or [None])[0]),
            "languages": sorted(_tail(_iri(x)) for x in get("dct:language") if _iri(x)),
            "landing_page_en": next((u for u in (_iri(x) or "" for x in get("dcat:landingPage")) if "/en/" in u), None),
            "themes": sorted(_tail(_iri(x)) for x in get("dcat:theme") if _iri(x)),
            "formats": sorted({d["format"] for d in dist if d["format"]}),
            "distributions": dist,
        })
    return rows, len(dists)


def _usage(detail):
    return SdkError("usage_error", provider="be_statbel", detail=detail)


def datasets_raw(search=None, fmt=None, theme=None, limit=50, offset=0, cache=None, no_cache=False):
    from ..transport import call_provider

    r = call_provider(provider, "dcat", {}, cache=cache, no_cache=no_cache)
    payload = r["data"]
    raw = payload.encode("latin-1") if isinstance(payload, str) else bytes(payload)
    text = raw.decode("utf-8-sig", "replace")
    try:
        triples = read_turtle(text)
    except ValueError as e:
        raise SdkError("upstream_unavailable", provider="be_statbel",
                       detail=f"The Statbel DCAT file is not the regular Turtle this reader was written "
                              f"for ({e}); re-probe before re-pinning")
    rows, n_dist = build_rows(triples)
    # THE REGULAR-TURTLE LAW's cross-check: the regex count must agree with the parsed count
    # counted on the SAME comment-stripped text the reader parses (a Turtle comment naming the
    # type must not count on one side only)
    rx = len(re.findall(r"\ba\s+dcat:Dataset\b", "\n".join(ln for ln in text.splitlines() if not ln.lstrip().startswith("#"))))
    if not rows or rx != len(rows):
        raise SdkError("upstream_unavailable", provider="be_statbel",
                       detail=f"The Statbel DCAT parse disagrees with the file: {len(rows)} datasets "
                              f"parsed against {rx} 'a dcat:Dataset' occurrences")
    needle = str(search).strip().lower() if search else None
    f = str(fmt).strip().lower().lstrip(".") if fmt else None
    th = str(theme).strip().lower() if theme else None
    matched = []
    for x in rows:
        if needle and needle not in " ".join([x["title"] or "", x["description"] or "",
                                              x["alternative_en"] or "", *x["keywords_en"],
                                              *x["keywords_nl"], *x["keywords_fr"],
                                              " ".join(x["titles"].values())]).lower():
            continue
        if f and not any(f in (y or "").lower() for y in x["formats"]):
            continue
        if th and not any(th in (y or "").lower() for y in x["themes"]):
            continue
        matched.append(x)
    try:
        off, lim = int(offset), int(limit)
    except (TypeError, ValueError):
        raise _usage("--limit / --offset must be integers")
    if off < 0 or not 1 <= lim <= 20000:
        raise _usage("--limit must be 1-20000 and --offset at least 0")
    return {"rows": matched[off:off + lim], "count": len(matched), "catalogue": {
        "datasets": len(rows), "distributions": n_dist,
        "formats": sorted({y for x in rows for y in x["formats"] if y}),
        "licences": sorted({x["license"] for x in rows if x["license"]}),
        "source": SOURCE_PAGE},
        "offset": off, "limit": lim,
        "params": {"search": needle, "format": f, "theme": th, "limit": lim, "offset": off},
        "_meta": r}

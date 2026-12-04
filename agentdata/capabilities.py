"""agentdata.capabilities — the reflection-based discovery surface.

Every face parser in the argparse tree already carries the two things a caller needs in order to
use it without reading the manual: a one-line summary (`help=`) and a long form (`description=`
— upstream endpoint, the traps that face carries, the walls), plus, per parameter, the help text,
the closed set where one exists, whether it is required and its type.

So the face table is RENDERED from that tree instead of being maintained as a second hand-written
list. A hand-written list would have to be re-typed for every new face and would drift from the
command surface the first time it was not — the same failure the 172-face assertion in cli.py
exists to catch. Here nothing is authored per face: `agentdata capabilities` therefore ships with
every release without asking for a release of its own.

The surface is local-only by construction: it describes what THIS INSTALLED PACKAGE can run. The
hosted service keeps its own, server-rendered list (a deployment-bound surface that also carries
the per-face minimum client version — the two are reconciled by that field, never by hand).
"""
from __future__ import annotations

import argparse
import json

from . import __version__

# The global flags ride on every leaf parser through the parents=[_leaf_globals()] mechanism; they
# are not face parameters and must not show up in the capability view.
_GLOBAL_OPTION_STRINGS = {"--base-url", "--api-key", "--cache-dir", "--no-cache", "--execution"}
_GLOBAL_DESTS = {"sub_base_url", "sub_api_key", "sub_cache_dir", "sub_no_cache", "sub_execution"}

# The two corpus verbs are registered on every domain parser by the root CLI. They belong to the
# hosted corpus family (a PAT is required), not to the realtime face family.
_CORPUS_VERBS = ("search", "read")


def _subparsers_action(parser):
    """The _SubParsersAction of a parser (argparse keeps it in a private slot)."""
    for action in parser._actions:
        if isinstance(action, argparse._SubParsersAction):
            return action
    return None


def _choice_help(action):
    """{name: help text} for the subcommands that were registered WITH a help= line.

    argparse only lists a subcommand individually when it was given a help= string; a face
    registered with description= alone stays invisible in the parent's help listing (that is why
    the economy domain used to have no catalog at all)."""
    out = {}
    for pseudo in getattr(action, "_choices_actions", []):
        out[pseudo.dest] = pseudo.help
    return out


def _is_global(action):
    return bool(set(action.option_strings) & _GLOBAL_OPTION_STRINGS) or action.dest in _GLOBAL_DESTS


def _param(action):
    default = action.default
    if default is argparse.SUPPRESS:
        default = None
    elif isinstance(default, tuple):
        default = list(default)
    # argparse carries the action kind in the class name (_AppendAction, _StoreTrueAction, …);
    # there is no `.action` attribute on the instance.
    kind = type(action).__name__
    return {
        "flag": action.option_strings[0] if action.option_strings else None,
        "dest": action.dest,
        "required": bool(action.required),
        "type": getattr(action.type, "__name__", None) or "str",
        "choices": list(action.choices) if action.choices else None,
        "default": default,
        "repeatable": kind in ("_AppendAction", "_AppendConstAction", "_ExtendAction"),
        "boolean": action.nargs == 0,
        "help": action.help,
    }


def _params(parser):
    """The face's own parameters (the inherited globals and the help action are not parameters)."""
    out = []
    for action in parser._actions:
        if not action.option_strings:
            continue
        if action.dest == "help" or _is_global(action):
            continue
        out.append(_param(action))
    return out


def _summary(help_text, description):
    """The one-line summary and where it came from.

    `help=` is the authored one-liner; when a face was registered without one the long
    description is the only text there is, and the source is recorded so a reader knows the
    summary is a prefix of the detail rather than a separate claim."""
    if help_text:
        return help_text, "help"
    if description:
        return description, "description"
    return "", "none"


def _face(domain, name, parser, help_text, jurisdiction):
    summary, source = _summary(help_text, parser.description)
    return {
        "face": name,
        "command": f"agentdata {domain} {name}",
        "jurisdiction": jurisdiction,
        "execution": "local",
        "key_required": False,
        "summary": summary,
        "summary_source": source,
        "description": parser.description or "",
        "params": _params(parser),
    }


def _noop_globals():
    """Parent parser with no flags — the lazy assembly's stand-in for cli._leaf_globals.

    The renderer filters global flags out by dest/option-string anyway
    (_GLOBAL_DESTS/_GLOBAL_OPTION_STRINGS), so face params render identically with or
    without the real globals; using the real ones would mean importing the aggregate
    cli module — exactly the cascade collect_lazy exists to avoid."""
    return argparse.ArgumentParser(add_help=False)


def register_corpus_verbs(v, g):
    """Register the hosted corpus verbs (search/read) on one domain's verb parser.

    Lived inline in cli.build_parser until 0.3.84; extracted so collect_lazy can render
    the identical corpus family per domain without importing the aggregate cli module —
    one registration source, two assemblers, zero drift."""
    s = v.add_parser("search", parents=[g()], help="Corpus search (hosted)",
                     description="Corpus search (hosted, PAT required): filters/record_kind/level/pagination")
    s.add_argument("--filter", action="append", default=[], metavar="K=V", help="Filter K=V (repeatable)")
    s.add_argument("--record-kind", default=None, help="Record kind (closed set from the domain spec)")
    s.add_argument("--facets", default=None, help="Comma-separated fields (facet counts)")
    s.add_argument("--level", default="tier1", choices=["tier1", "tier2", "tier3"], help="T-layer depth (default tier1)")
    s.add_argument("--limit", type=int, default=50, help="Page size (default 50, ≤1000)")
    s.add_argument("--cursor", default=None, help="Pagination cursor (feed next_cursor from the response)")
    s.add_argument("--mode", default=None, choices=["screen"], help="Special mode (screen: batch screening; requires --input)")
    s.add_argument("--input", default=None, help="Input JSONL file for batch-screening mode (--mode screen)")

    rd = v.add_parser("read", parents=[g()], help="Corpus record (hosted)",
                      description="Corpus single-record read (hosted): id + T-layer depth")
    rd.add_argument("--id", required=True, help="Subject id")
    rd.add_argument("--level", default="tier1", choices=["tier1", "tier2", "tier3"], help="T-layer depth (default tier1)")


def collect(parser, flat_faces, jurisdiction=None):
    """Render the capability surface.

    flat_faces: the set of realtime face names (the flat dispatch table is the source of truth for
    "is a realtime face"); jurisdiction: {face: country code} (optional, per face)."""
    jurisdiction = jurisdiction or {}
    root_action = _subparsers_action(parser)
    domains = []
    corpus = []
    for domain, domain_parser in sorted((root_action.choices if root_action else {}).items()):
        verb_action = _subparsers_action(domain_parser)
        if verb_action is None:
            continue
        helps = _choice_help(verb_action)
        faces = []
        corpus_verbs = {}
        for name, face_parser in sorted(verb_action.choices.items()):
            if name in _CORPUS_VERBS:
                corpus_verbs[name] = (face_parser, helps.get(name))
                continue
            if name not in flat_faces:
                continue
            faces.append(_face(domain, name, face_parser, helps.get(name), jurisdiction.get(name)))
        if faces:
            domains.append({"domain": domain, "faces": faces})
        if corpus_verbs:
            corpus.append(_corpus_face(domain, corpus_verbs))
    return {
        "sdk_version": __version__,
        "generated_by": "agentdata capabilities (reflection over the argparse tree)",
        "counts": {
            "realtime_faces": sum(len(d["faces"]) for d in domains),
            "domains": len(domains),
            "corpus_domains": len(corpus),
        },
        # The catalog watermark (2026-12-03 discovery batch): one self-describing block that
        # answers "which wheel am I talking to" without reading anything else, and — unlike
        # counts, which filter_caps recomputes for filtered views — describes the GLOBAL
        # catalog of this run, so a filtered answer still carries the whole-plane stamp.
        # scope stays "complete" unless a domain package failed to import (collect_lazy).
        "catalog": {
            "sdk_version": __version__,
            "face_count": sum(len(d["faces"]) for d in domains),
            "domains": [d["domain"] for d in domains],
            "scope": "complete",
            "missing_domains": [],
        },
        "realtime": domains,
        "corpus": corpus,
    }


def collect_lazy():
    """The same surface as collect(), assembled from per-domain lazy imports.

    Importing the aggregate agentdata.cli pulls all nine domain packages at once, so one
    broken domain takes the whole discovery surface down with it — while _domain_tables
    (per-domain try/except) keeps the run tools alive. A degraded discovery answer is
    worse than a dead one: it reads as "the SDK cannot do X" (the 2026-12-02 HKEX
    false-negative). This assembly imports each domain's cli separately; failures are
    recorded in catalog.missing_domains/domain_errors and the healthy domains answer.

    Returns (caps, errors): errors is {} when every domain imported.
    """
    import importlib
    import pathlib

    p = argparse.ArgumentParser(prog="agentdata")
    sub = p.add_subparsers(dest="domain", required=True)
    flat, juris, errors = {}, {}, {}
    import agentdata
    pkg = pathlib.Path(agentdata.__file__).parent
    names = sorted(sp.name for sp in pkg.iterdir()
                   if sp.is_dir() and (sp / "__init__.py").exists())
    for name in names:
        try:
            mod = importlib.import_module(f".{name}.cli", package="agentdata")
        except Exception as e:
            errors[name] = f"{type(e).__name__}: {e}"
            continue
        d = sub.add_parser(name)
        v = d.add_subparsers(dest="verb", required=True)
        mod.register(v, _noop_globals)
        register_corpus_verbs(v, _noop_globals)
        flat.update(getattr(mod, "FLAT", {}))
        juris.update(getattr(mod, "COUNTRY", {}))
    caps = collect(p, flat_faces=set(flat), jurisdiction=juris)
    if errors:
        caps["catalog"]["scope"] = "partial"
        caps["catalog"]["missing_domains"] = sorted(errors)
        caps["catalog"]["domain_errors"] = errors
    return caps, errors


def filter_caps(caps, domain=None, face=None, query=None):
    """Narrow the listing. The counts are recomputed — a filtered view that kept the global
    counts would be a small lie.

    query (0.3.84): free text, whitespace-separated terms AND-ed. Each term matches the
    face's searchable text (name/domain/jurisdiction/summary/description) by substring or
    4+-char latin token prefix in either direction ("disclosures" ~ "disclosure-grade"),
    or a curated alias by containment in either direction ("港交所披露" contains the alias
    港交所 — CJK does not split on whitespace). Within a domain block the faces stay
    alphabetical (0.3.10 ordering law) EXCEPT the curated entry point of a matched alias
    family floats first (0.3.86 DX2 — the 论文 → openalex_works law). The catalog
    watermark is NEVER narrowed: scope describes domain-load health only, a filtered view
    is not a partial catalog."""
    realtime, corpus = caps["realtime"], caps["corpus"]
    if domain:
        realtime = [d for d in realtime if d["domain"] == domain]
        corpus = [c for c in corpus if c["domain"] == domain]
    if face:
        realtime = [{"domain": d["domain"], "faces": [f for f in d["faces"] if f["face"] == face]}
                    for d in realtime]
        realtime = [d for d in realtime if d["faces"]]
    if query:
        terms = _query_predicate(query)
        primary = _alias_primary_faces(query)

        def _narrow(d):
            faces = [f for f in d["faces"] if _query_face_matches(terms, f, d["domain"])]
            if primary and len(faces) > 1:
                # 0.3.86 DX2: the curated entry point of a matched alias family floats to
                # the top of its domain block (stable sort — domain order and the
                # alphabetical face order ride underneath).
                faces.sort(key=lambda f: 0 if f["face"] in primary else 1)
            return {"domain": d["domain"], "faces": faces}

        realtime = [_narrow(d) for d in realtime]
        realtime = [d for d in realtime if d["faces"]]
        corpus = [c for c in corpus if _query_corpus_matches(terms, c)]
    out = dict(caps)
    out["realtime"] = realtime
    out["corpus"] = corpus
    out["counts"] = {
        "realtime_faces": sum(len(d["faces"]) for d in realtime),
        "domains": len(realtime),
        "corpus_domains": len(corpus),
    }
    # Zero-hit honesty (0.3.84): an empty filtered view names the wheel that answered and
    # the exact filter scope, so "no such face" verdicts carry their evidence with them.
    # Sits OUTSIDE the catalog block — an empty filter result is not a degraded catalog.
    # (face/query filters narrow realtime only-or-first, so the corpus may still ride along;
    # the block fires on the FACE side being empty, which is what the caller asked about.)
    if (domain or face or query) and out["counts"]["realtime_faces"] == 0:
        out["zero_hits"] = {
            "sdk_version": caps.get("sdk_version"),
            "scope": {"domain": domain, "face": face, "query": query},
            "note": "no faces match this filter in this wheel's catalog; the catalog block names "
                    "the full coverage. Terms are AND-ed — widen the query, drop --domain/--face, "
                    "or (if the docs claim more faces than this catalog version holds) upgrade: "
                    "pip install -U agentdata",
        }
    return out


def ensure_query_local(query, remote):
    """query x remote is rejected explicitly (0.3.84), never silently ignored: --remote is the
    hosted-meta view (index + drift or one full hosted record) and has no server-side query;
    free-text search runs against THIS wheel's local table."""
    if query and remote:
        from .errors import SdkError
        raise SdkError("usage_error", detail=(
            "--query searches the LOCAL catalog; the --remote view (hosted index + drift, or one "
            "hosted record via --face) has no query param. Re-run without --remote to search "
            "locally, or without --query for the hosted view."))


_ALIAS_CACHE = None
_ALIAS_RAW_CACHE = None


def _aliases_raw():
    """alias -> [face, …] verbatim from the hand-curated _aliases.json next to this module.

    The face-list order is a RANK (0.3.86 DX2): the first face is the curated entry point
    for that query family (论文 → openalex_works), the rest ride along. The reflected
    summaries are English; common translated and market-shorthand names (港交所, 台证所,
    空头持仓, 论文, …) live here instead. Ships as wheel package-data; a missing or
    unreadable file degrades to no aliases — never an error (an older wheel simply
    answers without them)."""
    global _ALIAS_RAW_CACHE
    if _ALIAS_RAW_CACHE is None:
        try:
            import pathlib
            raw = json.loads(pathlib.Path(__file__).with_name("_aliases.json")
                             .read_text(encoding="utf-8"))
            _ALIAS_RAW_CACHE = {str(k): [str(f) for f in (v or [])]
                                for k, v in (raw.get("aliases") or {}).items()}
        except Exception:
            _ALIAS_RAW_CACHE = {}
    return _ALIAS_RAW_CACHE


def _aliases():
    """face -> [alias, …] — the inversion of _aliases_raw (the summary matcher's view)."""
    global _ALIAS_CACHE
    if _ALIAS_CACHE is None:
        inverted = {}
        for alias, faces in _aliases_raw().items():
            for face in faces:
                inverted.setdefault(face, []).append(alias)
        _ALIAS_CACHE = inverted
    return _ALIAS_CACHE


def _alias_primary_faces(query):
    """Faces that are the curated FIRST target of any alias a query term matches
    (0.3.86 DX2). Same per-term containment rule as _query_predicate (alias in term or
    term in alias) — those faces float to the top of the query-filtered view, so the entry
    point is the first row, not just somewhere inside the matched set (the acceptance:
    query 论文 → openalex_works 首位)."""
    terms = str(query or "").lower().split()
    if not terms:
        return set()
    primary = set()
    for alias, faces in _aliases_raw().items():
        a = alias.lower()
        if any(a in t or t in a for t in terms) and faces:
            primary.add(faces[0])
    return primary


def _query_predicate(query):
    """Compile a query into per-term matchers: each term matches by raw substring, by
    4+-char latin token prefix (either direction, for plural/compound drift), or by
    alias containment (either direction, for unspaced CJK)."""
    import re

    def compile_term(term):
        term = term.lower()

        def matches(text, face_aliases):
            if term in text:
                return True
            for token in re.findall(r"[a-z0-9]{4,}", text):
                if token.startswith(term) or term.startswith(token):
                    return True
            for alias in face_aliases:
                alias = alias.lower()
                if alias in term or term in alias:
                    return True
            return False

        return matches

    return [(t, compile_term(t)) for t in query.split()]


def _query_face_matches(terms, face, domain):
    text = " ".join([face["face"], domain, face.get("jurisdiction") or "",
                     face.get("summary") or "", face.get("description") or ""]).lower()
    face_aliases = _aliases().get(face["face"], [])
    return all(match(text, face_aliases) for _term, match in terms)


def _query_corpus_matches(terms, entry):
    text = " ".join([entry["domain"]] + entry.get("commands", []) +
                    [entry.get("summary") or ""] +
                    [v.get("description") or "" for v in (entry.get("verbs") or {}).values()]).lower()
    return all(match(text, []) for _term, match in terms)


def _corpus_face(domain, corpus_verbs):
    """The hosted corpus family of one domain (search + read) as a single entry.

    The corpus lives on the server, so this entry is the one place where the local surface
    describes something this package does NOT execute: it is a hosted service and needs a PAT."""
    verbs = {}
    for verb, (parser, help_text) in corpus_verbs.items():
        summary, _ = _summary(help_text, parser.description)
        verbs[verb] = {"summary": summary, "description": parser.description or "", "params": _params(parser)}
    union = []
    seen = set()
    for verb in sorted(verbs):
        for p in verbs[verb]["params"]:
            if p["flag"] not in seen:
                seen.add(p["flag"])
                union.append(p)
    return {
        "domain": domain,
        "commands": [f"agentdata {domain} {v}" for v in sorted(verbs)],
        "execution": "hosted",
        "key_required": True,
        "summary": " + ".join(f"{v}: {verbs[v]['summary']}" for v in sorted(verbs)),
        "verbs": verbs,
        "params": union,
    }


def _md_param_rows(params):
    rows = ["| flag | req | type | default | closed set | meaning |",
            "|---|---|---|---|---|---|"]
    for p in params:
        default = "–" if p["default"] in (None, [], "") else str(p["default"])
        choices = "–" if not p["choices"] else ", ".join(str(c) for c in p["choices"])
        flag = p["flag"] or p["dest"]
        if p["repeatable"]:
            flag += " (repeatable)"
        meaning = (p["help"] or "").replace("|", "\\|").replace("\n", " ")
        rows.append(f"| `{flag}` | {'yes' if p['required'] else 'no'} | {p['type']} | {default} | {choices} | {meaning} |")
    return rows


def _md(caps):
    out = []
    out.append(f"# AgentData SDK capabilities (v{caps['sdk_version']})")
    out.append("")
    out.append(f"{caps['counts']['realtime_faces']} realtime faces across {caps['counts']['domains']} "
               f"domains — local execution, keyless — plus {caps['counts']['corpus_domains']} hosted "
               f"corpus domains (a PAT is required).")
    out.append("")
    out.append("Generated from the command tree: nothing on this page is maintained by hand, so it "
               "cannot drift from the commands it describes.")
    out.append("")
    if caps.get("zero_hits"):
        zh = caps["zero_hits"]
        out.append(f"> **zero hits** at sdk_version {zh['sdk_version']} — scope "
                   f"domain={zh['scope'].get('domain')} face={zh['scope'].get('face')} "
                   f"query={zh['scope'].get('query')!r}. {zh['note']}")
        out.append("")
    for domain in caps["realtime"]:
        out.append(f"## {domain['domain']}")
        out.append("")
        for face in domain["faces"]:
            out.append(f"### `{face['command']}`")
            meta = [face["jurisdiction"] or "–", face["execution"]]
            out.append("· " + " · ".join(meta))
            out.append("")
            out.append(face["summary"])
            if face["summary_source"] == "description" and face["description"] != face["summary"]:
                detail = face["description"]
                out.append("")
                out.append(detail[:220] + ("…" if len(detail) > 220 else ""))
            if face["params"]:
                out.append("")
                out.extend(_md_param_rows(face["params"]))
            out.append("")
    if caps["corpus"]:
        out.append("## corpus (hosted)")
        out.append("")
        first = caps["corpus"][0]
        out.append(f"`agentdata <domain> search` / `agentdata <domain> read` — hosted, PAT required. "
                   f"{len(caps['corpus'])} domains: "
                   + ", ".join(c["domain"] for c in caps["corpus"]) + ".")
        out.append("")
        out.extend(_md_param_rows(first["params"]))
        out.append("")
    return "\n".join(out)


def render(caps, fmt="json"):
    """The capability surface as text. `json` is the machine contract; `md` is the human page."""
    if fmt == "md":
        return _md(caps)
    return json.dumps(caps, ensure_ascii=False, indent=2)


# ---------- hosted meta (premium family; 2026-11-16 MVP) ----------
# The gateway serves a hosted artifact (/v1/meta/faces — keyless index; /v1/meta/faces/{face} —
# full record, PAT) that is this same reflection surface joined with the operational registry
# (provider/rate/ttl per face). `capabilities --remote` pulls it and reports drift against the
# local tree: hosted-only faces mean the installed SDK is behind (`pip install -U agentdata`);
# local-only faces mean the hosted artifact was not regenerated with the release. Premium is
# part of the SDK surface by construction — the hosted layer is a deployment of it, not a
# separate product.

_META_ENV = "AGENTDATA_META_BASE_URL"


def hosted_meta_fetch(path, api_key=None, timeout=15.0):
    """GET one /v1/meta endpoint from the gateway (AGENTDATA_META_BASE_URL).

    https required; http is tolerated only on loopback (local testing). Index reads are
    keyless; a single face's full record takes a Bearer PAT (AGENTDATA_API_KEY)."""
    import os
    import urllib.error
    import urllib.parse
    import urllib.request

    from .errors import SdkError

    base = os.environ.get(_META_ENV, "").strip()
    if not base:
        raise SdkError("usage_error", detail=(
            "--remote needs the env " + _META_ENV + " (the Dicaria gateway, e.g. "
            "https://api.dicaria.com; local tests may point it at http://127.0.0.1:5200)"))
    parts = urllib.parse.urlsplit(base)
    loopback = (parts.hostname or "") in ("127.0.0.1", "localhost", "::1")
    if parts.scheme != "https" and not (loopback and parts.scheme == "http"):
        raise SdkError("usage_error", detail=(
            _META_ENV + " must be https (http is only accepted on loopback for testing): " + base))
    url = base.rstrip("/") + path
    headers = {"Accept": "application/json"}
    if api_key:
        headers["Authorization"] = "Bearer " + api_key
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        try:
            doc = json.loads(e.read().decode("utf-8"))
        except Exception:
            doc = {}
        message = (doc.get("error") or {}).get("message") or e.reason
        # status rides along (0.3.84): the remote verdict must stay machine-readable through
        # the MCP/CLI pass-through — a single-face 404 is "not in the HOSTED catalog at its
        # version" (the gateway message carries that version), never "the SDK lacks this face".
        raise SdkError("usage_error" if e.code < 500 else "upstream_error",
                       detail=f"meta endpoint {path} -> HTTP {e.code}: {message}", status=e.code)
    except urllib.error.URLError as e:
        raise SdkError("upstream_error", detail=f"meta endpoint unreachable: {getattr(e, 'reason', e)}")


def hosted_drift(local_caps, hosted_index):
    """Local reflection vs hosted artifact. Both directions are actionable, so both are named."""
    local = {f["face"]: d["domain"] for d in local_caps["realtime"] for f in d["faces"]}
    hosted = {f["face"]: f.get("domain") for f in hosted_index.get("faces", [])}
    return {
        "in_sync": set(local) == set(hosted),
        "local_sdk_version": local_caps.get("sdk_version"),
        "hosted_sdk_version": hosted_index.get("sdk_version"),
        "counts": {"local": len(local), "hosted": len(hosted)},
        "hosted_only": sorted(set(hosted) - set(local)),  # installed SDK behind → pip install -U agentdata
        "local_only": sorted(set(local) - set(hosted)),   # hosted artifact stale → regenerate on release
    }

"""agentdata.mcp — MCP (Model Context Protocol) stdio server: one entry, two execution planes.

Free plane  (local execution): nine domain tools, one per domain, each taking `op` + `params`
            and dispatching to the SAME engine families the CLI drives (`getattr(client, domain).op(**params)`).
            Traffic goes user-machine → official upstream — our cloud is never in this path.
Premium plane (dynamic catalog, server-authoritative): at startup (and only if AGENTDATA_API_KEY is
            set) the process pulls `tools/list` from the hosted remote MCP (default
            https://mcp.dicaria.com/agentdata/mcp) and merges those tools into its own catalog;
            calls to them are blind-forwarded (name + arguments verbatim). Because the schemas are
            pulled live, server-side additions/changes reach stale local packages without any upgrade.

Protocol: MCP over stdio = newline-delimited JSON-RPC 2.0 (UTF-8, no BOM; stdout is the protocol
channel — every log line goes to stderr). Implemented with the standard library only, to keep the
package's `dependencies = []` ruling intact (the official `mcp` SDK would drag pydantic/anyio in).

Rate limiting: the free plane inherits the full transport defensive stack (token buckets per
provider/host/group, sliding-window circuit breaker, host concurrency cap, polite UA) because this
server dispatches through the same engine families as the CLI — and as a long-lived process it
holds bucket/breaker state ACROSS tool calls, which the process-per-command CLI never could.
Sequential message handling means no parallel burst reaches any host.

Run: `python -m agentdata.mcp`  (console script `agentdata-mcp` is registered in pyproject).
Since 0.3.79 the plain console script IS the server: bare `agentdata` (no subcommand) serves
MCP over stdio, so `uvx agentdata` works as the client command. Register with any MCP client:
command `uvx`, args ["agentdata"]  (or `pip install agentdata` then `agentdata-mcp`).
"""
from __future__ import annotations

import importlib
import json
import os
import sys
import uuid
from typing import Any, Callable

from . import __version__
from .errors import SdkError

__all__ = ["serve", "main"]

SERVER_NAME = "agentdata"
PROTOCOL_VERSION = "2025-06-18"
REMOTE_URL = os.environ.get("AGENTDATA_MCP_REMOTE", "https://mcp.dicaria.com/agentdata/mcp")
# Present-but-empty or non-numeric must degrade to the default instead of killing the process at
# import (0.3.128: a production server env carried AGENTDATA_MCP_REMOTE_TIMEOUT="" and the bare
# float() exited the subprocess with code 1 before its first log line — the free plane never reads it)
try:
    REMOTE_TIMEOUT = float(os.environ.get("AGENTDATA_MCP_REMOTE_TIMEOUT", "").strip() or "15")
except ValueError:
    REMOTE_TIMEOUT = 15.0
DOMAINS = ("company", "economy", "esg", "healthcare", "legal",
           "procurement", "research", "security", "training", "transportation")


def _log(msg: str) -> None:
    print(f"[agentdata-mcp] {msg}", file=sys.stderr, flush=True)


def _domain_tables() -> tuple[dict[str, dict[str, object]], dict[str, str]]:
    """op → engine-callable table per domain, read from each domain's cli.FLAT.

    0.3.x note: these per-domain tables survive the slated 0.4.x CLI-parser removal (the root
    merge table does not) — this module deliberately reads the per-domain tables, never the merge.
    Returns (tables, errors): a domain whose import fails keeps its run tool alive as an honest
    empty catalog, and the failure is recorded (since 0.3.84) instead of living only in a stderr
    line — silent degradation reads downstream as "the SDK lacks these faces"."""
    tables: dict[str, dict[str, object]] = {}
    errors: dict[str, str] = {}
    for domain in DOMAINS:
        try:
            mod = importlib.import_module(f".{domain}.cli", package="agentdata")
            tables[domain] = dict(getattr(mod, "FLAT", {}))
        except Exception as e:  # one domain failing must not sink the server
            _log(f"domain {domain} catalog unavailable: {e}")
            tables[domain] = {}
            errors[domain] = f"{type(e).__name__}: {e}"
    return tables, errors


class _State:
    """Mutable server state: domain tables, lazily-built engine client, remote premium tools.

    `transport` is injectable for tests (default: urllib.request.urlopen) — the tests replay the
    hosted endpoint's Streamable-HTTP behaviour (202 + empty body for notifications) without a
    network.
    """

    def __init__(self, transport: Callable[..., Any] | None = None) -> None:
        self.tables, self.domain_errors = _domain_tables()
        self._client = None
        self._transport = transport
        self.remote_tools: list[dict] = []   # premium tools (server-authoritative schemas)
        self.remote_ready = False

    # —— engine access (free plane) ——
    @property
    def client(self):
        if self._client is None:
            from .client import Client  # local import: keeps module import cheap
            self._client = Client(
                cache_dir=os.environ.get("AGENTDATA_CACHE_DIR") or None,
                no_cache=os.environ.get("AGENTDATA_NO_CACHE", "") in ("1", "true"),
            )
        return self._client

    def free_tools(self) -> list[dict]:
        tools = [{
            "name": "agentdata_capabilities",
            "description": (
                "List agentdata operations and their parameter names. "
                "Call this before agentdata_<domain> when unsure of an op's parameters. "
                "The output's catalog block stamps the running wheel's sdk_version — cite it "
                "with any coverage claim; scope=partial names domains that failed to load. "
                "Free-text search: query (terms AND-ed; curated aliases cover translated and "
                "market-shorthand names the English summaries lack); zero_hits names the wheel "
                "+ scope when nothing matches. "
                f"Args: domain (one of {', '.join(DOMAINS)}), optional op for a single spec."
            ),
            "inputSchema": {
                "type": "object",
                "properties": {
                    "domain": {"type": "string", "enum": list(DOMAINS)},
                    "op": {"type": "string"},
                    "query": {"type": "string",
                              "description": "free-text face search (local catalog; terms AND-ed; "
                                             "not combinable with remote)"},
                    "remote": {"type": "boolean",
                               "description": "true = hosted meta + drift (needs the corpus gateway deployed)"},
                },
            },
        }]
        for domain, table in self.tables.items():
            if not table:
                continue
            ops = sorted(table)
            tools.append({
                "name": f"agentdata_{domain}",
                "description": (
                    f"Run an agentdata {domain} operation (realtime, keyless, executed on the "
                    f"caller's machine). {len(ops)} ops. Params per op — call "
                    f"agentdata_capabilities(domain='{domain}', op='<op>') for the exact names."
                ),
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "op": {"type": "string", "enum": ops,
                               "description": "Operation name (source-qualified, e.g. us_sec_tickers)"},
                        "params": {"type": "object",
                                   "description": "Keyword parameters exactly as the op declares"},
                    },
                    "required": ["op"],
                },
            })
        return tools

    def all_tools(self) -> list[dict]:
        return self.free_tools() + self.remote_tools

    # —— remote premium plane ——
    def _remote_post(self, payload: dict) -> object:
        """POST one JSON-RPC message. Returns the parsed reply, or None when the server accepted
        a notification with 202 and no body (MCP Streamable HTTP) — that empty body is the
        success path for notifications, not something to JSON-parse."""
        import urllib.request
        api_key = (os.environ.get("AGENTDATA_API_KEY") or "").strip()
        req = urllib.request.Request(
            REMOTE_URL,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json, text/event-stream",
                "MCP-Protocol-Version": PROTOCOL_VERSION,
                "Authorization": f"Bearer {api_key}",
            },
            method="POST",
        )
        transport = self._transport or urllib.request.urlopen
        with transport(req, timeout=REMOTE_TIMEOUT) as r:
            body = r.read().decode("utf-8", "replace")
            ctype = r.headers.get("Content-Type", "")
        if not body.strip():
            return None
        if "text/event-stream" in ctype:
            for line in body.splitlines():
                if line.startswith("data: "):
                    return json.loads(line[6:])
            raise RuntimeError("SSE response carried no data line")
        return json.loads(body)

    def _remote_request(self, payload: dict) -> dict:
        """POST a JSON-RPC request (one that carries an `id`) and return its `result`-bearing
        reply. No reply, a non-object reply, or a JSON-RPC `error` all raise — a request never
        succeeds on an empty body, and an error object is never mistaken for a result."""
        resp = self._remote_post(payload)
        if not isinstance(resp, dict):
            raise RuntimeError("remote returned no JSON-RPC response")
        if "error" in resp:
            raise RuntimeError(f"remote error: {json.dumps(resp['error'], ensure_ascii=False)[:300]}")
        return resp

    def connect_remote(self) -> None:
        api_key = (os.environ.get("AGENTDATA_API_KEY") or "").strip()
        if not api_key:
            _log("premium plane disabled: AGENTDATA_API_KEY not set (free plane only)")
            return
        try:
            # initialize is a request (needs an `id` to be answered); initialized is a
            # notification (the server answers 202 with no body)
            self._remote_request({"jsonrpc": "2.0", "id": 0, "method": "initialize", "params": {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {},
                "clientInfo": {"name": SERVER_NAME, "version": "stdio-bridge"},
            }})
            self._remote_post({"jsonrpc": "2.0", "method": "notifications/initialized"})
            resp = self._remote_request({"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}})
            result = resp.get("result")
            if not isinstance(result, dict):
                raise RuntimeError("tools/list response carries no result")
            self.remote_tools = list(result.get("tools", []))
            self.remote_ready = True
            _log(f"premium plane live: {len(self.remote_tools)} hosted tools from {REMOTE_URL}")
        except Exception as e:
            self.remote_tools = []
            self.remote_ready = False
            _log(f"premium plane disabled: remote unreachable ({e})")

    def call_remote(self, name: str, arguments: dict) -> dict:
        resp = self._remote_request({"jsonrpc": "2.0", "id": 2, "method": "tools/call",
                                     "params": {"name": name, "arguments": arguments}})
        result = resp.get("result")
        if not isinstance(result, dict):
            raise RuntimeError("remote returned no result")
        return result


STATE = _State()


def _text(text: str, is_error: bool = False) -> dict:
    out = {"content": [{"type": "text", "text": text}]}
    if is_error:
        out["isError"] = True
    return out


def _tool_error(op: str, e: Exception) -> dict:
    rid = str(uuid.uuid4())
    detail = {"request_id": rid, "op": op, "error": type(e).__name__, "message": str(e)[:500]}
    return _text(json.dumps(detail, ensure_ascii=False, indent=2), is_error=True)


def _call_free(domain: str, op: str, params: dict) -> dict:
    table = STATE.tables.get(domain, {})
    if op not in table:
        known = ", ".join(sorted(table)) or "(none)"
        raise ValueError(f"unknown op '{op}' for domain {domain}. Known ops: {known}")
    family = getattr(STATE.client, domain, None)
    if family is None:
        raise ValueError(f"domain family '{domain}' not available on this client build")
    out = getattr(family, op)(**params)
    if isinstance(out, dict):
        out["op"] = op
        try:
            from .cli import _JURISDICTION  # 0.3.x lives in cli; 0.4.x should move to entries
            if op in _JURISDICTION:
                out["jurisdiction"] = _JURISDICTION[op]
        except Exception:
            pass
    return _text(json.dumps(out, ensure_ascii=False, indent=2, default=str))


def _capabilities_tool(args: dict) -> dict:
    from . import capabilities as capabilities_mod
    # Lazy per-domain assembly (0.3.84): the aggregate agentdata.cli import pulls all nine
    # domain packages at once, so one broken domain used to kill this tool for the healthy
    # ones too. collect_lazy records failures in catalog.missing_domains/domain_errors and
    # answers from what loaded — a degraded discovery surface must describe its own coverage.
    caps, _errors = capabilities_mod.collect_lazy()
    # --remote parity (CLI capabilities --remote): hosted meta + drift needs no PAT for the index;
    # availability rides the corpus gateway deployment.
    if args.get("remote"):
        capabilities_mod.ensure_query_local(args.get("query"), True)
        import os as _os
        api_key = (_os.environ.get("AGENTDATA_API_KEY") or "").strip() or None
        try:
            if args.get("op"):
                doc = capabilities_mod.hosted_meta_fetch(
                    f"/v1/meta/faces/{args['op']}", api_key=api_key)
            else:
                hosted = capabilities_mod.hosted_meta_fetch("/v1/meta/faces")
                doc = {"hosted": hosted, "drift": capabilities_mod.hosted_drift(caps, hosted)}
            return _text(json.dumps(doc, ensure_ascii=False, indent=2, default=str))
        except SdkError as e:
            # Pass the remote verdict through machine-readable (code + HTTP status + the
            # gateway message, which carries the hosted sdk_version and near-suggestions).
            # A single-face 404 means "not in the HOSTED catalog at that version" — never
            # "the SDK lacks this face"; the local stamp below says what THIS wheel runs.
            return _text(json.dumps(
                {"request_id": str(uuid.uuid4()), **e.to_dict(),
                 "local": {"sdk_version": caps["sdk_version"],
                           "face_count": caps["catalog"]["face_count"],
                           "note": "the local table (this wheel) is authoritative for local execution; "
                                   "see the unfiltered local answer for what it can run"}},
                ensure_ascii=False, indent=2), is_error=True)
        except Exception as e:
            return _text(json.dumps(
                {"error": "hosted_meta_unavailable",
                 "hint": "the /v1/meta plane rides the corpus gateway deployment; local catalog only",
                 "detail": str(e)[:300]}, ensure_ascii=False, indent=2), is_error=True)
    caps = capabilities_mod.filter_caps(caps, domain=args.get("domain"), face=args.get("op"),
                                        query=args.get("query"))
    return _text(json.dumps(caps, ensure_ascii=False, indent=2, default=str))


def handle_tools_call(arguments: dict) -> dict:
    name = arguments.get("name", "")
    args = arguments.get("arguments") or {}
    if name.startswith("agentdata_") and name != "agentdata_capabilities":
        domain = name[len("agentdata_"):]
        if domain not in DOMAINS:
            return _text(f"unknown domain tool: {name}", is_error=True)
        op = args.get("op") or ""
        params = args.get("params") or {}
        if not isinstance(params, dict):
            return _text("params must be an object", is_error=True)
        try:
            return _call_free(domain, op, params)
        except SdkError as e:
            return _text(json.dumps({"request_id": str(uuid.uuid4()), **e.to_dict()},
                                    ensure_ascii=False, indent=2), is_error=True)
        except TypeError as e:
            hint = "wrong parameter names — call agentdata_capabilities(domain, op) for the exact set"
            return _text(json.dumps({"error": "bad_params", "detail": str(e)[:300], "hint": hint},
                                    ensure_ascii=False, indent=2), is_error=True)
        except Exception as e:
            return _tool_error(op, e)
    if name == "agentdata_capabilities":
        try:
            return _capabilities_tool(args)
        except Exception as e:
            return _tool_error("capabilities", e)
    # premium blind passthrough
    if any(t["name"] == name for t in STATE.remote_tools):
        try:
            return STATE.call_remote(name, args)
        except Exception as e:
            return _text(f"premium call failed: {e}", is_error=True)
    known = [t["name"] for t in STATE.all_tools()]
    return _text(f"unknown tool: {name}. Known: {known[:20]}{'…' if len(known) > 20 else ''}",
                 is_error=True)


class SdkErrorshape(Exception):
    """Local alias so mcp.py needs no import of the SDK error class for its catch-all."""


def _reply(msg_id: object, result: dict) -> dict:
    return {"jsonrpc": "2.0", "id": msg_id, "result": result}


def _reply_error(msg_id: object, code: int, message: str) -> dict:
    return {"jsonrpc": "2.0", "id": msg_id, "error": {"code": code, "message": message}}


def _handle(msg: dict) -> dict | None:
    method = msg.get("method", "")
    msg_id = msg.get("id")
    if method == "initialize":
        client = (msg.get("params", {}).get("clientInfo") or {})
        _log(f"client connected: {client.get('name', '?')} {client.get('version', '')}".strip())
        return _reply(msg_id, {
            "protocolVersion": msg.get("params", {}).get("protocolVersion", PROTOCOL_VERSION),
            "capabilities": {"tools": {"listChanged": False}},
            "serverInfo": {"name": SERVER_NAME, "version": __version__},
        })
    if method.startswith("notifications/"):
        return None  # notifications carry no id and expect no reply
    if method == "ping":
        return _reply(msg_id, {})
    if method == "tools/list":
        tools = STATE.all_tools()
        return _reply(msg_id, {"tools": tools})
    if method == "tools/call":
        try:
            return _reply(msg_id, handle_tools_call(msg.get("params", {})))
        except Exception as e:  # belt and braces: a handler bug must not kill the server
            return _reply(msg_id, _text(f"internal error: {e}", is_error=True))
    if msg_id is not None:
        return _reply_error(msg_id, -32601, f"method not found: {method}")
    return None


def serve() -> int:
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8")  # Windows CP936 guard — stdout is the protocol channel
    _log(f"starting: agentdata {__version__}: {sum(len(t) for t in STATE.tables.values())} free faces "
         f"across {sum(1 for t in STATE.tables.values() if t)} domains"
         + (f" — degraded: {', '.join(sorted(STATE.domain_errors))} "
            f"(see agentdata_capabilities catalog.domain_errors)" if STATE.domain_errors else ""))
    STATE.connect_remote()
    out = sys.stdout
    for raw in sys.stdin:
        raw = raw.strip()
        if not raw:
            continue
        try:
            msg = json.loads(raw)
        except json.JSONDecodeError as e:
            print(json.dumps(_reply_error(None, -32700, f"parse error: {e}")), file=out, flush=True)
            continue
        batch = msg if isinstance(msg, list) else [msg]
        for m in batch:
            try:
                reply = _handle(m)
            except Exception as e:  # never let one bad message kill the server
                _log(f"handler crashed on {m.get('method', '?')}: {e}")
                reply = None
            if reply is not None and m.get("id") is not None:
                print(json.dumps(reply, ensure_ascii=False), file=out, flush=True)
    return 0


def main() -> int:
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8")
    if "--help" in sys.argv[1:] or "-h" in sys.argv[1:]:
        print(
            "agentdata-mcp — agentdata MCP server (stdio; JSON-RPC 2.0)\n"
            "\n"
            "Register with any MCP client: command `uvx`, args [\"agentdata\"]\n"
            "  (bare `agentdata` serves MCP by default; equivalently\n"
            "   pip install agentdata, then agentdata-mcp)\n"
            "\n"
            "Env: AGENTDATA_API_KEY (premium hosted tools; unset = free plane only),\n"
            "     AGENTDATA_MCP_REMOTE (default https://mcp.dicaria.com/agentdata/mcp)."
        )
        return 0
    return serve()


if __name__ == "__main__":
    sys.exit(main())

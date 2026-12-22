"""agentdata.transport — the upstream-call core: token bucket + dual channel (urllib / curl subprocess) + retries + cache weaving.

Python counterpart of the Node-side baseline transport (api.md section 9.5 is the single authority:
the Phase 2 Python implementation is the complete, authoritative local implementation; the bar to clear
is capability/error/cache vectors + real transport verification).

- Transport channel: urllib by default; a provider/op declaring transport='curl' goes through a system
  curl subprocess — the countermeasure against WAF bot gates (the GUDID lesson: gating holds on both
  the client stack and the egress IP, and curl only passes from this machine's egress; a 2xx non-JSON
  response is normalized into an error carrying an egress-troubleshooting hint — verify the egress
  first, only then consider pinning transport='curl').
- Three normalized error codes: upstream_unavailable / upstream_rate_limited (empty bucket or upstream
  429/503) / upstream_not_found (notFound declaration).
- Retries: 2 by default, exponential backoff + honouring Retry-After; only for retryable statuses
  (408/429/500/502/503/504).
- POST read semantics (filled in by the company wave, aligned with the Node core's three small
  extensions): when an op declares method='POST', non-path-template parameters go into the JSON body,
  not the query string; it must also declare idempotent=True to take part in retries; the curl
  subprocess channel has no JSON-body parameter surface, so POST+curl is intercepted ahead of
  call_provider as a usage_error.
- form channel (filled in by the esg/legal wave, aligned with the Node core's fourth extension): when an
  op declares form='<field name>', the POST body is a single-field multipart whose value is the JSON blob
  of params[form] (same as the browser FormData.append(field, Blob): filename="blob" +
  Content-Type: application/json); control parameters (apiKey/pageNumber and the like) go into the query
  string. First used by dgcomp (webgate ES). The curl channel has no multipart surface, so the
  POST+curl interception stands.
- bytes channel (extension 9, the RU CBR wave): when an op declares accept='bytes', http_json returns
  the body as a lossless latin-1 string (1 byte = 1 char; the provider layer re-encodes
  .encode('latin-1') to recover the original bytes and parses the document itself — zipfile/xlsx).
  urllib channel only: the curl subprocess text-decodes its body, so binary payloads would be
  corrupted (intercepted as usage_error, same as POST+curl). First used by ru_cbr_warning
  (UniDbQuery DownloadExcel xlsx, 0.3.37).
- resp_headers (extension 11, 0.3.55): an op declaring resp_headers=True gets the full response
  header dict surfaced on the cache-miss return of call_provider — the header-pagination family
  (an upstream that answers a bare row list in the body with x-total-* totals in the headers;
  first case MX CNBV sanctions). Inert to every op that does not declare it; a cache replay
  carries no headers (the provider reads absence as "totals unknown on this replay").
"""
import http.client
import json
import math
import os
import random
import subprocess
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from datetime import datetime, timezone
from urllib.parse import urlsplit

UA = "agentdata/0.2.0"  # compatibility constant; at runtime _ua() computes it fresh (an AGENTDATA_CONTACT env var set later still takes effect)
# 0.3.98 E35: + 522 — Cloudflare's "origin connection timed out" (the 504 family in Cloudflare
# spelling; observed twice on www150.statcan.gc.ca on probe day, both succeeded on re-ask). GET/HEAD
# reads are idempotent, so the retry is safe; 520/521/523/524 stay out (not yet observed in the wild).
RETRYABLE = {408, 429, 500, 502, 503, 504, 522}
MAX_BACKOFF = 30.0


def resolve_execution(requested=None) -> str:
    from .errors import SdkError  # function-level import (this module's cycle-avoidance style)

    x = requested or "auto"
    if x not in ("local", "hosted", "auto"):
        raise SdkError("usage_error", detail=f"execution must be local|hosted|auto, got '{x}'")
    if x == "hosted":
        raise SdkError("capability_unavailable",
                       detail="Realtime queries support local execution only (direct connection to the upstream official public API, no credentials needed)")
    return "local"


def enrich_source(provider_id: str, execution: str, *metas) -> dict:
    metas = [m for m in metas if m]
    if not metas:
        # the offline-snapshot lane (0.3.92 ema_epar universe): no fetch rode the call —
        # the snapshot date rides the face's query.source, observed_at stays honestly None
        return {"provider": provider_id, "execution": execution,
                "from_cache": False, "observed_at": None}
    from_cache = bool(metas) and all(m.get("from_cache") for m in metas)
    last = metas[-1]
    if from_cache:
        return {"provider": provider_id, "execution": execution, "from_cache": True, "fetched_at": last["fetched_at"]}
    return {"provider": provider_id, "execution": execution, "from_cache": False, "observed_at": last["fetched_at"]}


# RxNav tty (concept level) -> reason label: BN=brand name / IN=ingredient (the level decides whether ATC has a value)
_TTY_LABELS = {"BN": "brand-name level", "IN": "ingredient level"}


def _tty_tag(tty) -> str:
    if not tty:
        return ""
    return f" ({_TTY_LABELS.get(tty, tty)})"

def _ua() -> str:
    """Polite UA: agentdata/<version> (+<contact>) — the contact comes from env AGENTDATA_CONTACT (e.g. mailto:)."""
    try:
        from . import __version__ as _v
    except ImportError:  # mid package init (transport imported early by providers) — fall back to a hardcoded version
        _v = "0.2.0"
    contact = os.environ.get("AGENTDATA_CONTACT")
    return f"agentdata/{_v} (+{contact})" if contact else f"agentdata/{_v}"


# 0.2.0 anti-ban rate-limiting six-pack (independent of the command surface):
# (1) 429/Retry-After aware exponential backoff + jitter (capped at 30s); (2) no blind retry on 401/403
# (a WAF/permission gate is not rate limiting; retrying hurts yourself);
# (3) sliding-window circuit breaker (3 consecutive fails or 5 fails in a 60s window -> 60s cooldown ->
# half-open with 1 probe -> a repeat fail extends to 5min; not_found = a clean round trip, not a fail);
# (4) provider+host two-layer token bucket (host default 5rps/burst10, provider["hostRate"] overrides)
#   + (4b) family group bucket (a provider["rate"]["group"] name -> a GROUP_LIMITS group quota shared by
#   multiple sources of the same official family — NLM was the first case in 0.2.8);
# (5) host concurrency cap (default 2, provider["concurrency"] overrides — fragile government sources pin 1);
# (6) polite UA agentdata/<ver> (+contact).
# State is in-process (not shared across processes; persisting severe cooldowns is a separate project).


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


class TokenBucket:
    """Per-provider token bucket: capacity=burst, refill rate=rps; waits when empty (30s cap -> upstream_rate_limited)."""

    def __init__(self, rps: float, burst: int):
        self.rps, self.burst = rps, burst
        self.tokens, self.last = float(burst), time.monotonic()

    def take(self):
        deadline = time.monotonic() + 30
        while True:
            now = time.monotonic()
            self.tokens = min(self.burst, self.tokens + (now - self.last) * self.rps)
            self.last = now
            if self.tokens >= 1:
                self.tokens -= 1
                return
            if now > deadline:
                raise TimeoutError("local token bucket wait exceeded")
            time.sleep(max(0.05, (1 - self.tokens) / self.rps / 2))


_buckets = {}
_host_buckets = {}   # (4) host-layer token bucket: hostname -> TokenBucket (multiple providers on one host share the polite quota)
_group_buckets = {}  # (4b) family group bucket: rate.group name -> TokenBucket (multiple providers of one official family share the official quota)
_host_slots = {}     # (5) host concurrency cap: hostname -> Semaphore
_state_lock = threading.Lock()

# Family group quota registry (0.2.8): key = the rate.group a provider declares; quota = a conservative
# window for the official family policy (quota semantics b + r x 1s <= the official limit). First case nlm:
# RxNav ToS 20/s per IP (top tier), group bucket 10+10=20 right at the line.
GROUP_LIMITS = {
    "nlm": {"rps": 10.0, "burst": 10},  # NLM family (shared by rxnav/dailymed/mesh; gudid has no official number, not in the group)
    "fda": {"rps": 3.9, "burst": 6},  # openFDA keyless family line 240/min per IP — one shared bucket across all
    # api.fda.gov endpoints (recalls/crl/drugs/devices/shortages — rate-limits.md section 5-6 debt, 2026-10-30 ledger add,
    # closed in the 0.3.20 audit round). Minute-window quota form b + r x 60s <= 240 exactly (6 + 3.9x60 = 240.0);
    # the keyless 1,000/day cap is bucket-blind and stays a documented stance, not a local wall.
}


def _take_token(provider):
    rps = provider["rate"]["rps"]
    burst = provider["rate"].get("burst", max(2, int(rps * 2)))
    b = _buckets.get(provider["id"])
    if b is None:
        b = _buckets[provider["id"]] = TokenBucket(rps, burst)
    try:
        b.take()
    except TimeoutError as e:  # an empty-bucket wait timing out is the local polite tier protecting itself, not an upstream error
        from .errors import SdkError
        raise SdkError("rate_limited", provider=provider["id"],
                       detail=f"Local token bucket wait exceeded (polite tier {rps} rps): {e}")


def _take_group_token(provider):
    """(4b) family group bucket: when a provider declares rate.group, all providers in the group share the
    GROUP_LIMITS group quota — after a speed-up this prevents "each source compliant, the family stacked
    over the limit" (the NLM 20/s official family-policy scenario). An unknown/unregistered group is a
    declaration error, intercepted on the spot."""
    group = provider["rate"].get("group")
    if not group:
        return
    gl = GROUP_LIMITS.get(group)
    if gl is None:
        from .errors import SdkError
        raise SdkError("usage_error", provider=provider["id"],
                       detail=f"rate.group '{group}' is not registered in transport.GROUP_LIMITS — register the group quota before enabling it")
    b = _group_buckets.get(group)
    if b is None:
        with _state_lock:
            b = _group_buckets.get(group) or TokenBucket(float(gl["rps"]), int(gl["burst"]))
            _group_buckets[group] = b
    try:
        b.take()
    except TimeoutError as e:
        from .errors import SdkError
        raise SdkError("rate_limited", provider=provider["id"],
                       detail=f"Family group '{group}' token bucket wait exceeded (shared group quota {gl['rps']} rps): {e}")


def _host_of(provider) -> str:
    return urlsplit(provider["baseUrl"]).hostname or provider["baseUrl"]


def _take_host_token(provider):
    """(4) host-layer bucket: defaults 5rps/burst10 (a mere second gate when the provider bucket is tighter); provider["hostRate"] overrides."""
    hr = provider.get("hostRate") or {"rps": 5.0, "burst": 10}
    host = _host_of(provider)
    b = _host_buckets.get(host)
    if b is None:
        with _state_lock:
            b = _host_buckets.get(host) or TokenBucket(float(hr["rps"]), int(hr["burst"]))
            _host_buckets[host] = b
    try:
        b.take()
    except TimeoutError as e:
        from .errors import SdkError
        raise SdkError("rate_limited", provider=provider["id"],
                       detail=f"Host-layer token bucket wait exceeded ({host} polite tier {hr['rps']} rps): {e}")


def _host_slot(host: str, limit: int):
    """(5) host concurrency semaphore: default 2 concurrent (provider["concurrency"] overrides); single-threaded callers always pass straight through."""
    sem = _host_slots.get(host)
    if sem is None:
        with _state_lock:
            sem = _host_slots.get(host) or threading.Semaphore(max(1, int(limit)))
            _host_slots[host] = sem
    return sem


def _backoff_wait(i: int, retry_after=None) -> float:
    """(1) Backoff: max(1x2^i, Retry-After) capped at 30s, plus 0~1s jitter (staggering prevents an avalanche)."""
    base = min(MAX_BACKOFF, float(1 << i))
    wait = max(base, float(retry_after or 0.0))
    return min(MAX_BACKOFF, wait) + random.uniform(0.0, 1.0)


class CircuitBreaker:
    """(3) Sliding-window circuit breaker (in-process): 3 consecutive fails or 5 fails in a 60s window -> open 60s
    -> half-open with 1 probe -> a repeat fail extends the open state to 5min, a success closes it."""

    def __init__(self):
        self.fails = []          # failure timestamps inside the 60s sliding window (monotonic)
        self.consec = 0          # consecutive failure count
        self.state = "closed"    # closed | open | half_open
        self.opened_at = 0.0
        self.open_for = 0.0

    def allow(self) -> float:
        """-> 0.0 = pass (including the first probe right after switching to half-open); >0 = N seconds of cooldown left (the request should be refused)."""
        if self.state == "open":
            elapsed = time.monotonic() - self.opened_at
            if elapsed >= self.open_for:
                self.state = "half_open"  # cooldown over: let one probe request through
                return 0.0
            return self.open_for - elapsed
        return 0.0

    def record(self, ok: bool):
        now = time.monotonic()
        self.fails = [t for t in self.fails if now - t <= 60.0]
        if ok:
            self.consec = 0
            self.state = "closed"
            return
        was_half = self.state == "half_open"
        self.consec += 1
        self.fails.append(now)
        if was_half or self.consec >= 3 or len(self.fails) >= 5:
            self.state = "open"
            self.opened_at = now
            self.open_for = 300.0 if was_half else 60.0


_breakers = {}


def _breaker(provider_id: str) -> CircuitBreaker:
    b = _breakers.get(provider_id)
    if b is None:
        with _state_lock:
            b = _breakers.get(provider_id) or CircuitBreaker()
            _breakers[provider_id] = b
    return b


def _reset_rate_state():
    """Test hook: clear the in-process state of the six-pack (buckets/semaphores/circuit breakers/group buckets)."""
    with _state_lock:
        _buckets.clear()
        _host_buckets.clear()
        _group_buckets.clear()
        _host_slots.clear()
        _breakers.clear()


def build_url(base: str, path_tmpl: str, params: dict, query: bool = True, path_safe: str = "") -> str:
    """With query=False only the path template is substituted (POST read semantics: the remaining parameters go into the JSON body, not the query string). path_safe: characters kept unescaped for path params (default = full escaping; the TNA document_uri carries slashes and needs "/" — first use in 0.3.7). List param values explode into repeated keys (doseq; the TNA court/tribunal explode=true shape)."""
    path = path_tmpl
    qs = {}
    for k, v in params.items():
        if v is None:
            continue
        token = "{%s}" % k
        if token in path:
            # absolute-URL op (extension 10): a substituted value that is ITSELF a full http(s)://
            # URL goes in raw — it came from an upstream catalog response and is already a legal
            # URL string; quoting would mangle its own query segment (ic.gc.ca's CCAA archives
            # carry '.../$file/x.xlsx'). First used by ca_osb (0.3.43): the CKAN catalog lives on
            # open.canada.ca while the resource URL it hands back (the CCAA XLSX) lives on
            # ised-isde.canada.ca and rolls quarterly.
            if str(v).startswith(("http://", "https://")):
                path = path.replace(token, str(v))
            else:
                path = path.replace(token, urllib.parse.quote(str(v), safe=path_safe))
        elif query:
            qs[k] = v
    # absolute-URL op (extension 10), host side: when the SUBSTITUTED path is a full http(s)://
    # URL the provider baseUrl is not prefixed; a relative path keeps the base-prefixed
    # behaviour (every existing op).
    if path.startswith(("http://", "https://")):
        url = path
    else:
        url = base.rstrip("/") + (path if path.startswith("/") else "/" + path)
    if qs:
        # when the path already carries a query string (the ukec shape with the full parameter set baked
        # into the path) append with & — a second "?" would turn the query and everything after it into
        # the value of the previous parameter (proven 2026-10-21: the UK EC name filter silently stopped
        # working and always returned the whole register)
        url += ("&" if "?" in path else "?") + urllib.parse.urlencode(qs, doseq=True)
    return url


def multipart_json_field(field: str, obj) -> tuple[bytes, str]:
    """Extension (4) form-channel body: single-field multipart whose field value is a JSON blob. -> (body, content_type)."""
    boundary = "----agentdataForm" + uuid.uuid4().hex
    payload = json.dumps(obj, ensure_ascii=False).encode("utf-8")
    head = (f'--{boundary}\r\n'
            f'Content-Disposition: form-data; name="{field}"; filename="blob"\r\n'
            f'Content-Type: application/json\r\n\r\n').encode("utf-8")
    tail = f"\r\n--{boundary}--\r\n".encode("utf-8")
    return head + payload + tail, f"multipart/form-data; boundary={boundary}"


_RELAXED_SSL_CTX = None


def _relaxed_ssl_context():
    """extension (12): the ssl='relaxed' op/provider flag builds ONE module-level
    unverified SSL context (check_hostname off, CERT_NONE). Exists solely for
    hard-coded government/registry hosts whose legacy certificates lack the
    Subject Key Identifier extension — Python's OpenSSL rejects those outright
    (first met by the four TW hosts 2026-11-30, batch E24). Never exposed as a
    user parameter: only a provider definition in this package can declare it,
    and the URLs it applies to are hard-coded paths on pinned hosts."""
    global _RELAXED_SSL_CTX
    if _RELAXED_SSL_CTX is None:
        import ssl
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        _RELAXED_SSL_CTX = ctx
    return _RELAXED_SSL_CTX


def http_json(url: str, timeout: float, body: dict | None = None, multipart=None, urlencoded=None,
              extra_headers: dict | None = None, raw_bytes: bool = False, ssl_relaxed: bool = False):
    """urllib channel -> {'ok', 'status', 'retry_after', 'json'} (a non-JSON body is left for the status code to judge).
    body not None -> POST JSON; multipart=(bytes, content_type) -> extension (4) form-channel POST;
    urlencoded=bytes -> extension (7) form-urlencoded channel POST (body = standard form encoding)
    (a read-semantics POST only takes part in call_provider retries when the op declares idempotent).
    extra_headers -> extension (8) per-request header overrides (merged over the default UA/Accept: UA-fingerprint-gate
    sites override User-Agent, the ASP.NET anti-forgery pairing carries Cookie/RequestVerificationToken — first used
    by the UNGM collection, 0.3.12); the response's set_cookie list comes back in full (the pairing bootstrap needs
    the session cookie; urllib channel only). ssl_relaxed -> extension (12): ride the unverified context
    (SKI-less legacy certificates; urllib channel only — the curl subprocess verifies on its own stack)."""
    headers = {"User-Agent": _ua(), "Accept": "application/json"}
    if extra_headers:
        headers.update(extra_headers)
    data = None
    if body is not None:
        data = json.dumps(body, ensure_ascii=False).encode("utf-8")
        headers["Content-Type"] = "application/json"
    elif multipart is not None:
        data, ct = multipart
        headers["Content-Type"] = ct
    elif urlencoded is not None:
        data = urlencoded
        headers["Content-Type"] = "application/x-www-form-urlencoded"
    req = urllib.request.Request(url, data=data, headers=headers)
    resp_headers = {}
    _ctx = _relaxed_ssl_context() if ssl_relaxed else None
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=_ctx) as resp:
            status, raw, ra = resp.status, resp.read(), resp.headers.get("Retry-After")
            sc = resp.headers.get_all("Set-Cookie") or []
            resp_headers = dict(resp.headers)
    except urllib.error.HTTPError as e:  # 4xx/5xx land here (the body is still read)
        status, raw, ra = e.code, e.read(), e.headers.get("Retry-After")
        sc = e.headers.get_all("Set-Cookie") or []
        resp_headers = dict(e.headers)
        e.close()
    # gzip response decode (extension 13, 0.3.103 E37): an op that declares an
    # Accept-Encoding: gzip request header (extension 8b) may get the body gzipped back
    # (Content-Encoding: gzip) — urllib never decodes it, so json.loads would see binary
    # noise. Decompressed here, once, guarded by the 1f 8b magic bytes AND the response
    # header (an upstream can only gzip when we asked; plain answers pass through byte-exact).
    # First met by tie/meri/rata.digitraffic.fi: Accept-Encoding: identity -> 406 on every
    # weather v1 door — gzip is not an optimization there, it is the only accepted contract.
    if (resp_headers.get("Content-Encoding") or "").strip().lower() == "gzip" and raw[:2] == b"\x1f\x8b":
        try:
            import gzip as _gzip
            raw = _gzip.decompress(raw)
        except OSError:
            pass  # corrupt body — let the usual json decode path report it
    try:
        doc = None if raw_bytes else json.loads(raw.decode("utf-8", "replace"))
    except (ValueError, UnicodeDecodeError):
        doc = None
    ra = float(ra) if ra is not None else None
    # the full text is brought back: accept:'text' ops (HTML surfaces, e.g. TGA eBS Domino SearchView) pass through on this channel and the provider parses them itself;
    # accept:'bytes' ops (extension 9) get the body as a lossless latin-1 string — .encode('latin-1') at the
    # provider layer restores the exact bytes (utf-8-replace would corrupt a ZIP with U+FFFD)
    # resp_headers (extension 11, 0.3.55): the full response header dict rides along inertly; an op
    # declaring resp_headers=True in call_provider gets them surfaced on the miss-path return — the
    # header-pagination family (MX CNBV: x-total-items/x-total-pages ride the headers, the body is a
    # bare row list). The curl subprocess channel has no header surface (same as set_cookie).
    return {"ok": 200 <= status < 300, "status": status, "retry_after": ra, "json": doc,
            "text": raw.decode("latin-1") if raw_bytes else raw.decode("utf-8", "replace"),
            "body_head": raw[:160].decode("utf-8", "replace"),
            "set_cookie": sc, "resp_headers": resp_headers}


def curl_json(url: str, timeout: float):
    """curl subprocess channel (the trailer line carries the status code and Retry-After — same as the Node curlJson)."""
    mark = "\n__META__"
    p = subprocess.run(
        ["curl", "-sS", "-m", str(math.ceil(timeout)),
         "-H", f"User-Agent: {_ua()}", "-H", "Accept: application/json",
         "-w", mark + "%{http_code}|%{retry_after}", url],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout + 10,
    )
    out = p.stdout
    i = out.rfind(mark)
    body = out if i == -1 else out[:i]
    head = "0|" if i == -1 else out[i + len(mark):]
    status_s, _, ra_s = head.partition("|")
    try:
        doc = json.loads(body)
    except ValueError:
        doc = None
    status = int(status_s or 0)
    return {"ok": 200 <= status < 300, "status": status,
            "retry_after": float(ra_s) if ra_s else None, "json": doc, "text": body,
            "body_head": body[:160]}


def _send(url: str, transport: str, timeout: float, body: dict | None = None, multipart=None,
          urlencoded=None, extra_headers: dict | None = None, raw_bytes: bool = False,
          ssl_relaxed: bool = False):
    # extra_headers (ext 8) rides the urllib channel only and is passed as a kwarg only when declared
    # (absent = zero disturbance to the existing four-argument/http_json patch signature — same
    # discipline as multipart/urlencoded); raw_bytes (ext 9) likewise rides only when declared; the curl
    # subprocess has no per-request header surface and text-decodes its body (intercepted before
    # call_provider for both); ssl_relaxed (ext 12) likewise urllib-only — curl verifies on its own
    # stack, and the TW hosts that need it fail the curl POST handshake regardless.
    kw = {"extra_headers": extra_headers} if extra_headers else {}
    if raw_bytes:
        kw["raw_bytes"] = True
    if ssl_relaxed:
        kw["ssl_relaxed"] = True
    if body is not None:  # POST only via the urllib channel (call_provider already intercepts curl+POST)
        return http_json(url, timeout, body, **kw)
    if multipart is not None:  # extension (4) form channel (urllib only as well; curl+POST is intercepted)
        return http_json(url, timeout, multipart=multipart, **kw)
    if urlencoded is not None:  # extension (7) form-urlencoded channel (urllib only as well)
        return http_json(url, timeout, urlencoded=urlencoded, **kw)
    if extra_headers:  # ext 8 is mutually exclusive with the curl channel (no header surface; silently dropping headers = a wrong-fingerprint request); urllib passes straight through to http_json
        if transport == "curl":
            from .errors import SdkError
            raise SdkError("usage_error", detail="extra_headers is urllib-channel only (the curl subprocess has no per-request header surface)")
        return http_json(url, timeout, **kw)
    if transport == "curl":
        return curl_json(url, timeout)
    return http_json(url, timeout, **kw)


def cache_key_for(op: str, params: dict, scope: str | None = None) -> str:
    """Cache key: exported so a provider can recompute it (dropping an empty-result entry must use the same key as inside call_provider — do not copy the format).

    scope (0.3.52): the upstream the entry belongs to. The cache table is keyed by
    (provider, key), and the provider id alone does not pin the upstream — a provider can be
    repointed at a different base URL (the Comext dedicated dissemination root and the plain
    Eurostat root are two different upstreams behind the same host), and an entry left over from
    the old URL would then answer for the new one. Putting the scope in the key keeps the two
    apart. Omitting it keeps the historical format, so an out-of-tree caller that recomputes a
    key the old way still works (and still misses, rather than hitting the wrong entry)."""
    head = [op] if scope is None else [op, scope]
    return json.dumps(head + sorted(params.items()), ensure_ascii=False)


def _upstream_error_head(r) -> str | None:
    """0.3.90: the upstream's own 4xx explanation, if its body carries one — OpenAlex puts the
    select closed set in `message`, gate families put reasons in `error`/`detail`. Single
    line, capped at 200 chars: enough to attribute the wall, never the whole body. JSON error
    keys are probed in the order small providers actually use them; body_head (the raw
    non-JSON head) is the fallback so WAF banners still surface."""
    j = r.get("json")
    text = None
    if isinstance(j, dict):
        for k in ("message", "error", "detail", "errorMessage", "msg"):
            v = j.get(k)
            if isinstance(v, str) and v.strip():
                text = v.strip()
                break
        if text is None and isinstance(j.get("errors"), dict):
            # RFC 9457 ProblemDetails `errors` (the ASP.NET validation shape — first met by the
            # Elexon BMRs API, 0.3.104 E38): {"type":..., "title": "One or more validation errors
            # occurred.", "errors": {"": ["The date range ... must not exceed 7 days"]}} — the
            # single-value keys above never match, and body_head cuts at 160 chars BEFORE the
            # reason; flatten the per-field message lists so the upstream's own limit rides the error
            parts = []
            for v in j["errors"].values():
                for item in (v if isinstance(v, (list, tuple)) else [v]):
                    if isinstance(item, str) and item.strip():
                        parts.append(item.strip())
            if parts:
                text = "; ".join(parts)
        if text is None and isinstance(j.get("error"), dict):
            # the nested gateway shape (first met by the NESO Carbon Intensity API, 0.3.104 E38):
            # {"error": {"code": "400 Bad Request", "message": "The date range you have specified is
            # greater than 14 days. ..."}} — pretty-printed, so the raw body head cuts the reason
            v = j["error"].get("message") or j["error"].get("code")
            if isinstance(v, str) and v.strip():
                text = v.strip()
        if isinstance(j.get("parameterErrors"), list):
            # the api.weather.gov problem shape (first met 0.3.105 E39): {detail: "Bad Request",
            # parameterErrors: [{parameter: "query.limit", message: "Query parameter \"limit\" is not
            # recognized"}]} — `detail` is only the generic title, the reason is per parameter
            parts = [f"{x.get('parameter')}: {x.get('message')}" for x in j["parameterErrors"]
                     if isinstance(x, dict) and isinstance(x.get("message"), str) and x.get("message").strip()]
            if parts:
                text = "; ".join(parts)
    elif isinstance(j, str) and j.strip():
        text = j.strip()
    if text is None and isinstance(j, dict) and isinstance(j.get("title"), str) and j["title"].strip():
        # RFC 9457/7807 problem details whose only text is `title` (first met by PxWebApi v2,
        # 0.3.114 E48: {"type": "Parameter error", "title": "Non-existent value", "status": 400}) —
        # a last resort, so the shapes above (which carry the fuller reason) keep precedence
        text = j["title"].strip()
    if not text:
        text = (r.get("body_head") or "").strip() or None
    if not text:
        return None
    return " ".join(text.split())[:200]


def call_provider(provider, op: str, params=None, cache=None, no_cache: bool = False,
                  extra_headers: dict | None = None):
    """-> {'ok', 'data', 'from_cache', 'fetched_at', 'provider'}; a cache hit does zero network work; a pass-through is stored under the op TTL."""
    params = {k: v for k, v in (params or {}).items() if v is not None}
    opdef = provider["ops"].get(op)
    if opdef is None:
        from .errors import SdkError
        raise SdkError("op_unknown", provider=provider["id"], detail=f"Undeclared op: {op}")

    # extension (8b, 0.3.88 E28): op-level request headers — an op whose upstream content-
    # negotiates on Accept (Europe PMC fullTextXML 406s on the default application/json) declares
    # its own. Merged UNDER the caller's extra_headers (the caller wins), riding the same
    # urllib-only channel — a curl op declaring headers is refused (no per-request header surface).
    op_headers = opdef.get("headers")
    if op_headers:
        if opdef.get("transport", "urllib") == "curl":
            from .errors import SdkError
            raise SdkError("usage_error", provider=provider["id"],
                           detail=f"op '{op}' declares headers but rides the curl subprocess (no per-request header surface)")
        extra_headers = {**op_headers, **(extra_headers or {})}

    ttl = opdef.get("ttl", provider.get("ttl", {}).get(op))
    cache_key = cache_key_for(op, params, scope=provider.get("baseUrl") or provider["id"])
    if not no_cache and cache is not None:
        hit = cache.get(provider["id"], cache_key, ttl)
        if hit:
            return {"ok": True, "data": hit["payload"], "from_cache": True,
                    "fetched_at": hit["fetched_at_iso"], "provider": provider["id"]}

    from .errors import SdkError

    # POST read semantics (aligned with the Node core's third small extension): for a method=POST op the
    # non-path parameters go into the JSON body; it takes part in retries only when idempotent=True is
    # declared (a read-semantics POST is naturally idempotent; only flush-style write POSTs are barred from retrying).
    # form channel (extension 4): when op.form='<field name>' is declared the body is a single-field
    # multipart (JSON blob) and control parameters go into the query string.
    # form-urlencoded channel (extension 7): when op.urlencoded=True is declared the body is standard form
    # encoding (interfaces that read parameters as a form, e.g. the EMSA portal REST — a JSON body is
    # silently dropped by the upstream, 200 with 0 rows for the whole window, measured on Paris MoU 2026-10-29).
    # The curl subprocess channel has no body-parameter surface (none of JSON/multipart/urlencoded) ->
    # intercepted directly as a usage error (aligned with Node: POST currently supports urllib only).
    is_post = opdef.get("method") == "POST"
    is_form = is_post and isinstance(opdef.get("form"), str)
    if is_post and opdef.get("transport", "urllib") == "curl":
        raise SdkError("usage_error", provider=provider["id"],
                       detail="POST read semantics currently support the urllib channel only (the curl subprocess has no JSON/multipart/urlencoded body-parameter surface)")
    if opdef.get("accept") == "bytes" and opdef.get("transport", "urllib") == "curl":
        raise SdkError("usage_error", provider=provider["id"],
                       detail="accept='bytes' (extension 9) supports the urllib channel only (the curl subprocess text-decodes its body — a binary payload would be corrupted)")
    multipart = None
    urlenc = None
    if is_form:
        url_params = {k: v for k, v in params.items() if k != opdef["form"]}
        url = build_url(provider["baseUrl"], opdef["path"], url_params, query=True,
                        path_safe=opdef.get("path_safe", ""))
        multipart = multipart_json_field(opdef["form"], params.get(opdef["form"]) or {})
        body = None
    else:
        url = build_url(provider["baseUrl"], opdef["path"], params, query=not is_post,
                        path_safe=opdef.get("path_safe", ""))
        if is_post and opdef.get("urlencoded") is True:
            body = None
            # the path-template parameters travel in the path, not in the form body (the JSON
            # branch below already does this): the de_inso postback names the portal's session
            # in the path ("{action}" -> "/ap/suche.jsf;jsessionid=…") and the upstream form
            # has no such field — sending it again would put an unknown key into the form body
            # doseq (0.3.58): a list/tuple value explodes into repeated keys — form surfaces
            # with multi-valued fields need them (BCSC SearchTable posts SearchFields[] three
            # times; scalars encode exactly as before, so every existing urlencoded op is inert)
            urlenc = urllib.parse.urlencode(
                {k: v for k, v in params.items() if ("{%s}" % k) not in opdef["path"]},
                doseq=True).encode("utf-8")
        else:
            body = {k: v for k, v in params.items() if ("{%s}" % k) not in opdef["path"]} if is_post else None
    # (3) circuit-breaker gate: open = refused locally (prevents the IP being collectively banned), error
    # code rate_limited (local protection, not an upstream response)
    breaker = _breaker(provider["id"])
    cooldown = breaker.allow()
    if cooldown > 0:
        raise SdkError("rate_limited", provider=provider["id"],
                       detail=f"Circuit breaker cooling down ({int(cooldown)}s left) — protection after consecutive recent failures; try again later")

    attempts = opdef.get("retries", 2) if (not is_post or opdef.get("idempotent") is True) else 0
    last_was_limited = False
    last_err = None
    clean_round_trip = False  # a successful round trip (incl. not_found) — not counted as a breaker failure
    host = _host_of(provider)
    conc = int(provider.get("concurrency", 2))
    try:
        for i in range(attempts + 1):
            _take_token(provider)
            _take_host_token(provider)  # (4) host-layer bucket (multiple providers on one host share the quota)
            _take_group_token(provider)  # (4b) family group bucket (multiple providers of one official family share the group quota; no group declared = pass through)
            try:
                # multipart is passed as the fifth argument only on the form-channel path, urlencoded as
                # the sixth — every other path keeps the four-argument call shape (the golden vectors
                # patch the four-argument _send signature); extra_headers (ext 8) rides the seventh
                # argument only when declared (absent = zero disturbance — same discipline as above)
                send_kw = {"raw_bytes": True} if opdef.get("accept") == "bytes" else {}
                # extension (12): ssl='relaxed' on the op OR the provider -> the unverified context
                # (SKI-less legacy certificates; declared only inside this package's provider
                # definitions — the TW four hosts, batch E24)
                if opdef.get("ssl") == "relaxed" or provider.get("ssl") == "relaxed":
                    send_kw["ssl_relaxed"] = True
                with _host_slot(host, conc):  # (5) host concurrency cap
                    if extra_headers:
                        if opdef.get("transport", "urllib") == "curl":
                            raise SdkError("usage_error", provider=provider["id"],
                                           detail="extra_headers is urllib-channel only for now (the curl subprocess has no per-request header surface)")
                        r = _send(url, "urllib", opdef.get("timeout", 20.0), body, multipart, urlenc,
                                  extra_headers, **send_kw)
                    elif multipart is not None:
                        r = _send(url, opdef.get("transport", "urllib"), opdef.get("timeout", 20.0),
                                  None, multipart, **send_kw)
                    elif urlenc is not None:
                        r = _send(url, opdef.get("transport", "urllib"), opdef.get("timeout", 20.0),
                                  None, None, urlenc, **send_kw)
                    else:
                        r = _send(url, opdef.get("transport", "urllib"), opdef.get("timeout", 20.0),
                                  body, **send_kw)
            except (subprocess.TimeoutExpired, urllib.error.URLError, OSError, http.client.HTTPException) as e:
                # http.client.HTTPException (IncompleteRead / BadStatusLine — a truncated or broken
                # answer) rides the same retry-then-envelope path as a reset: before 0.3.113 it escaped
                # call_provider raw (met live 2026-12-16: a LuxSE sitemap read stopped at 749,849
                # bytes with more expected, and the IncompleteRead escaped the SDK's error contract)
                last_was_limited, last_err = False, e
                if i < attempts:
                    time.sleep(_backoff_wait(i))
                continue
            _accept = opdef.get("accept")
            if r["ok"] and (isinstance(r.get("text"), str) and (len(r["text"]) > 0 if _accept == "bytes" else True)
                            if _accept in ("text", "bytes") else r["json"] is not None):
                # accept:'text': an HTML-surface op (a 2xx HTML page is the expected payload, not a WAF
                # challenge); payload = the raw string, parsed at the provider layer (aligned with Node).
                # accept:'bytes' (ext 9): same pass-through shape; an empty body FAILS (a real document is
                # never 0 bytes — the ilo_stat empty-200 lesson; the generic non-JSON branch below would
                # blame a WAF, so the empty case is judged here)
                payload = r["text"] if _accept in ("text", "bytes") else r["json"]
                clean_round_trip = True
                if not no_cache and cache is not None:
                    cache.set(provider["id"], cache_key, payload, ttl)
                # set_cookie rides the cache-miss response only (ext 8: session collection such as the ASP.NET
                # anti-forgery bootstrap; the cache-hit path carries no key — the caller judges "session not fresh"
                # from its absence and re-bootstraps itself)
                out = {"ok": True, "data": payload, "from_cache": False,
                       "fetched_at": now_iso(), "provider": provider["id"],
                       "set_cookie": r.get("set_cookie") or []}
                # resp_headers (ext 11, 0.3.55): surfaced only when the op declares it — the header-
                # pagination family reads its totals out of the response headers; a cache replay carries
                # no headers (the cached payload is the body), so the provider treats absence as
                # "totals unknown on this replay" rather than fabricating them
                if opdef.get("resp_headers") is True:
                    out["resp_headers"] = r.get("resp_headers") or {}
                return out
            if r["ok"] and _accept == "bytes":
                # 2xx but 0 bytes on a bytes op — a real document is never empty (the ilo_stat empty-200
                # lesson: a wrong client stack can answer a clean 200 with 0 bytes); judge it here so the
                # message doesn't blame a WAF the way the generic non-JSON branch below does
                raise SdkError("upstream_unavailable", provider=provider["id"], status=r["status"],
                               detail=(f"Upstream {r['status']} returned an EMPTY body where a binary document "
                                       f"was expected (accept='bytes'); verify the client stack/egress and retry, "
                                       f"do not re-pin the channel blindly"))
            if r["ok"]:
                # 2xx but not JSON — the typical AWS WAF bot challenge (202 + x-amzn-waf-action HTML).
                # The gating holds on both the client stack and the egress IP (measured 2026-10-16:
                # undici from this machine is always 202; after switching the proxy egress, curl was
                # all 202 too).
                raise SdkError("upstream_unavailable", provider=provider["id"], status=r["status"],
                               detail=(f"Upstream {r['status']} returned non-JSON (body head {r['body_head'][:80]!r})"
                                       " — suspected AWS WAF bot challenge (x-amzn-waf-action);"
                                       " check the proxy egress IP / verify from another network first, do not blindly pin transport='curl'"))
            if r["status"] in (opdef.get("notFound") or []):
                clean_round_trip = True  # 404 = a clean round trip (zero hits on a search face that declared notFound)
                raise SdkError("upstream_not_found", provider=provider["id"], status=r["status"])
            if r["status"] in (401, 403):
                # (2) no blind retry for the gate/permission family: usually a WAF bot challenge or auth
                # (not rate limiting) — a retry hits the same wall and may deepen the block
                raise SdkError("upstream_unavailable", provider=provider["id"], status=r["status"],
                               detail=(f"Upstream {r['status']} (401/403 not retried — usually a WAF bot gate or auth rather than rate limiting; "
                                       "verify via another network egress or check the parameters; blind retries may escalate into an IP block)"))
            if r["status"] not in RETRYABLE:
                head = _upstream_error_head(r)
                raise SdkError("upstream_unavailable", provider=provider["id"], status=r["status"],
                               upstream=r["json"] if isinstance(r.get("json"), dict) else None,
                               detail=(f"Upstream {r['status']} — upstream says: {head}"
                                       if head else f"Upstream {r['status']}"))
            last_was_limited = r["status"] in (429, 503)
            last_err = OSError(f"Upstream {r['status']}")
            if i < attempts:
                time.sleep(_backoff_wait(i, r["retry_after"]))  # (1) Retry-After first + exponential + jitter (capped at 30s)
        if last_was_limited:
            raise SdkError("upstream_rate_limited", provider=provider["id"], detail=str(last_err))
        raise SdkError("upstream_unavailable", provider=provider["id"],
                       detail=str(last_err)[:200] or "upstream unreachable")
    finally:
        breaker.record(clean_round_trip)

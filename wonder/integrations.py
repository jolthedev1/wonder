"""External-service gateway for NON-inference integrations (Apliiq, Shopify, Meta/Instagram). Mirrors the spend guard's discipline for things that touch the outside world:
 - every call needs the integration AUTHORISED by the owner in authorized_integrations.json (e.g. {"apliiq_read": true, "shopify_read": true, "shopify_write": false, ...}); absent = refused
 - credentials come only from .env (never logged, never sent to models); errors are scrubbed of secrets
 - every call is logged (method, host, path, status; no bodies, no headers) to state/integration_log.jsonl
 - WONDER_MOCK=1 routes to labelled fixture services (wonder/fixtures.py), never the network
 - TRANSPORT can be replaced by tests. Writes also require the caller to pass write=True, so a read integration can never mutate.
Scopes: notion_read (knowledge mirror, read-only), apliiq_read, apliiq_write (artwork/design), shopify_read, shopify_write (product update, files, collection, metaobject), meta_container_test, meta_publish."""
import json, os, ssl, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path
import certifi
from . import llm

ROOT = Path(__file__).resolve().parent.parent
AUTH = ROOT / "authorized_integrations.json"
LOG = ROOT / "state" / "integration_log.jsonl"
_CTX = ssl.create_default_context(cafile=certifi.where())
TRANSPORT = None          # test hook: fn(method, url, headers, body_bytes) -> (status, headers, body_bytes)


class NotAuthorised(Exception): pass


def authorised(scope):
    try: return bool(json.loads(AUTH.read_text()).get(scope))
    except (OSError, ValueError): return False


_MINTED = set()           # short-lived secrets obtained at run time (e.g. Shopify's 24-hour access tokens); scrubbed like .env secrets


def remember_secret(value):
    if value: _MINTED.add(str(value))


def secret_values():
    return [v for k, v in os.environ.items() if v and len(v) > 6 and any(t in k for t in ("KEY", "SECRET", "TOKEN"))] + sorted(_MINTED, key=len, reverse=True)


def scrub(text):
    t = str(text)
    for s in secret_values(): t = t.replace(s, "***")
    return t


def _log(scope, method, url, status):
    LOG.parent.mkdir(exist_ok=True)
    u = urllib.parse.urlparse(url)
    with open(LOG, "a") as f: f.write(json.dumps({"ts": time.time(), "scope": scope, "mock": llm.mock(), "method": method, "host": u.netloc, "path": u.path, "status": status}) + "\n")


def call(scope, method, url, *, headers=None, body=None, write=False, timeout=60, raw=False):
    """Returns (status, parsed_json_or_bytes). body: dict -> JSON, bytes -> as-is."""
    if write and not scope.endswith(("write", "publish", "container_test")): raise NotAuthorised(f"{scope} is a read scope and cannot write")
    data = json.dumps(body).encode() if isinstance(body, (dict, list)) else body
    hdr = {"Content-Type": "application/json", **(headers or {})} if isinstance(body, (dict, list)) else dict(headers or {})
    if llm.mock():
        from . import fixtures
        st, rh, rb = fixtures.external(method, url, hdr, data)
    else:
        if not authorised(scope): raise NotAuthorised(f"integration '{scope}' is not authorised (authorized_integrations.json)")
        if TRANSPORT: st, rh, rb = TRANSPORT(method, url, hdr, data)
        else:
            req = urllib.request.Request(url, data, hdr, method=method)
            try:
                with urllib.request.urlopen(req, timeout=timeout, context=_CTX) as r: st, rh, rb = r.status, dict(r.headers), r.read()
            except urllib.error.HTTPError as e: st, rh, rb = e.code, dict(e.headers or {}), e.read()
    _log(scope, method, url, st)
    if raw: return st, rb
    try: return st, json.loads(rb or b"null")
    except ValueError: return st, rb[:2000]

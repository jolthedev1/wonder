"""Wonder HQ server: the owner's interface (viewer/), the editions' files, and the owner's actions. Python standard library only.

  .venv/bin/python -m wonder.server                      this Mac only (127.0.0.1:8777)
  WONDER_HOST=0.0.0.0 WONDER_ACCESS_CODE=... python -m wonder.server
                                                         also your phone on the same Wi-Fi: http://<this-mac>.local:8777 (asks for the access code once)
  python -m wonder.dev                                   development: restarts on code changes, reloads the browser on interface changes
  python -m wonder.cloud boot                            the cloud container (WONDER_DATA = the persistent volume; see docs/cloud.md)

Security: on 127.0.0.1 only local requests are served (Host/Origin checked against DNS rebinding). On any other address every request needs the
owner's access code (an HttpOnly, SameSite=Strict cookie after one sign-in); without WONDER_ACCESS_CODE the server refuses to start. Credentials
stay in .env on this Mac; the browser never sees them. Spend caps and commercial authorisation are enforced server-side as before.
In the cloud (WONDER_DATA set) there is no loopback exception at all: every request but the sign-in page and /healthz needs the cookie, which is
Secure (HTTPS only); sign-in attempts are rate limited per address; a 16+ character access code is required."""
import hashlib, hmac, json, mimetypes, os, signal, socket, tempfile, threading, time, urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from . import llm, hq, commerce, operate, toolkit

ROOT = Path(__file__).resolve().parent.parent
EDITIONS, VIEWER, TASTE = ROOT / "editions", ROOT / "viewer", ROOT / "taste" / "feedback.jsonl"
PORT = int(os.environ.get("WONDER_PORT", "8777"))
HOST = os.environ.get("WONDER_HOST", "127.0.0.1")
CODE = os.environ.get("WONDER_ACCESS_CODE", "")
DEV = os.environ.get("WONDER_DEV") == "1"
CLOUD = bool(os.environ.get("WONDER_DATA"))
ENV = os.environ.get("WONDER_ENV", "production" if CLOUD else "local")
LOCAL = HOST in ("127.0.0.1", "localhost") and not CLOUD
COOKIE_DAYS = 60 if CLOUD else 30
FAILS = {}                                   # sign-in failures per address: {ip: [timestamps]}; 8 in 15 minutes blocks that address for 15 minutes
TOKEN = hmac.new(CODE.encode(), b"wonder-hq-session-v1", hashlib.sha256).hexdigest() if CODE else ""
mimetypes.add_type("application/manifest+json", ".webmanifest"); mimetypes.add_type("text/javascript", ".js")


def cost_summary():
    by = {}
    for r in llm.ledger_rows():
        by.setdefault(r.get("edition") or "none", {"usd": 0.0, "calls": 0})
        by[r.get("edition") or "none"]["usd"] += r["cost"]; by[r.get("edition") or "none"]["calls"] += 1
    return by


def _finite(x):
    """JSON for the browser: an uncapped budget (inf) is sent as null ("no cap")."""
    if isinstance(x, float): return x if x == x and x not in (float("inf"), float("-inf")) else None
    if isinstance(x, dict): return {k: _finite(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)): return [_finite(v) for v in x]
    return x


def _watch_mtime():
    t = 0.0
    for base in (VIEWER, ROOT / "shopify" / "theme"):
        if base.exists():
            for p in base.rglob("*"):
                if p.is_file(): t = max(t, p.stat().st_mtime)
    return t


class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def _send(self, code, body, ctype="application/json", headers=()):
        body = body if isinstance(body, bytes) else json.dumps(_finite(body), default=str).encode()
        self.send_response(code); self.send_header("Content-Type", ctype); self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff"); self.send_header("Referrer-Policy", "same-origin"); self.send_header("X-Frame-Options", "SAMEORIGIN")
        if ctype.startswith("image/svg"):  # model-produced SVG must never run script on the HQ origin
            self.send_header("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; img-src data:")
        if ctype.startswith(("application/json", "text/html")): self.send_header("Cache-Control", "no-store")
        if CLOUD: self.send_header("Strict-Transport-Security", "max-age=31536000")
        for k, v in headers: self.send_header(k, v)
        self.end_headers(); self.wfile.write(body)

    def _file(self, base, rel):
        try:
            p = (base / rel).resolve()
        except (OSError, ValueError):  # e.g. NUL bytes
            return self._send(404, {"error": "not found"})
        if not p.is_relative_to(base.resolve()) or not p.is_file():  # realpath containment
            return self._send(404, {"error": "not found"})
        ctype = mimetypes.guess_type(p.name)[0] or "application/octet-stream"
        if p.suffix in (".mp4", ".mov", ".webm", ".wav", ".mp3", ".m4a") and self.headers.get("Range"):
            return self._range(p, ctype)
        extra = [("Accept-Ranges", "bytes")] + ([("Content-Disposition", f'attachment; filename="{p.name}"')] if p.suffix in (".zip", ".svg", ".pdf") and "download=1" in self.path else [])
        self._send(200, p.read_bytes(), ctype, extra)

    def _range(self, p, ctype):
        """Byte ranges, so films and sound play and seek on iPhone Safari."""
        size = p.stat().st_size; r = self.headers["Range"].replace("bytes=", "").split("-")
        start = int(r[0] or 0); end = min(int(r[1]) if len(r) > 1 and r[1] else size - 1, size - 1)
        with open(p, "rb") as f: f.seek(start); data = f.read(end - start + 1)
        self._send(206, data, ctype, [("Content-Range", f"bytes {start}-{end}/{size}"), ("Accept-Ranges", "bytes")])

    # ---------------------------------------------------------------- access
    def _cookie_ok(self):
        c = self.headers.get("Cookie", "")
        tok = next((x.split("=", 1)[1] for x in c.split("; ") if x.startswith("wonder_hq=")), "")
        return bool(TOKEN) and hmac.compare_digest(tok, TOKEN)

    def _allowed(self, write=False):
        """Loopback: Host and Origin must be our loopback address (DNS rebinding, cross-site). Anything else: the owner's access cookie, and for writes an Origin equal to the Host."""
        host = self.headers.get("Host", ""); origin = self.headers.get("Origin")
        loop = {f"127.0.0.1:{PORT}", f"localhost:{PORT}"}
        if not CLOUD and self.client_address[0] in ("127.0.0.1", "::1") and host in loop and (not origin or origin.split("//", 1)[-1] in loop): return True
        if LOCAL: self._send(403, {"error": "forbidden"}); return False
        if not self._cookie_ok():
            if not write and self.path.split("?")[0] in ("/", "/index.html"): self._file(VIEWER, "login.html"); return False
            self._send(401, {"error": "sign in with the access code"}); return False
        if write and origin and origin.split("//", 1)[-1] != host: self._send(403, {"error": "forbidden"}); return False
        return True

    def _ip(self):
        """The client's address; behind the cloud's HTTPS proxy, the last hop the proxy added (clients cannot forge it)."""
        xff = self.headers.get("X-Forwarded-For", "") if CLOUD else ""
        return (xff.split(",")[-1].strip() if xff else "") or self.client_address[0]

    def _login(self):
        if LOCAL or not CODE: return self._send(404, {"error": "not found"})
        ip, now = self._ip(), time.time(); recent = [t for t in FAILS.get(ip, []) if now - t < 900]; FAILS[ip] = recent
        if len(recent) >= 8: return self._send(429, {"error": "too many attempts: try again in 15 minutes"})
        data = self._json()
        if not isinstance(data, dict) or not hmac.compare_digest(str(data.get("code", "")).encode(), CODE.encode()):
            FAILS[ip] = recent + [now]; time.sleep(1.5); return self._send(401, {"error": "that code is not right"})
        FAILS.pop(ip, None)
        self._send(200, {"ok": True}, headers=[("Set-Cookie", f"wonder_hq={TOKEN}; HttpOnly; SameSite=Strict; Path=/; Max-Age={60 * 60 * 24 * COOKIE_DAYS}" + ("; Secure" if CLOUD else ""))])

    def _json(self, limit=65536):
        try:
            n = int(self.headers.get("Content-Length", 0))
            return json.loads(self.rfile.read(n) or b"{}") if 0 <= n <= limit else None
        except ValueError:
            return None

    # ---------------------------------------------------------------- GET
    def do_GET(self):
        path = urllib.parse.unquote(self.path.split("?")[0])
        if path == "/healthz": return self._send(200, {"ok": True})
        if path in ("/login.html", "/app.css", "/manifest.webmanifest", "/icon-192.png", "/icon-512.png", "/apple-touch-icon.png"):
            return self._file(VIEWER, path.lstrip("/"))     # the sign-in page and its assets are public; nothing else is
        if not self._allowed():
            return
        from . import hqapi
        q = dict(x.split("=", 1) for x in self.path.split("?", 1)[1].split("&") if "=" in x) if "?" in self.path else {}
        try:
            if path == "/api/home": return self._send(200, hqapi.home())
            if path == "/api/editions": return self._send(200, hqapi.editions())
            if path.startswith("/api/ed/"): return self._send(200, hqapi.edition(path[len("/api/ed/"):]))
            if path == "/api/calendar": return self._send(200, hqapi.calendar())
            if path == "/api/settings": return self._send(200, hqapi.settings())
            if path == "/api/performance": return self._send(200, hqapi.performance())
            if path == "/api/software": return self._send(200, hqapi.software_notes())
            if path.startswith("/api/release/"):
                from . import shoptheme; return self._send(200, shoptheme.release_plan(path[len("/api/release/"):], write=False))
            if path == "/api/register":
                from . import register; return self._send(200, {"entries": register.entries(), "lessons": register.lessons(40)})
        except ValueError as e:
            return self._send(404, {"error": str(e)})
        if path == "/api/dev/events": return self._events()
        if path == "/api/backup": return self._backup()
        if path == "/api/ideation/reveal":
            try:
                from . import bench
                return self._send(200, bench.reveal())
            except (OSError, ValueError, KeyError):
                return self._send(404, {"error": "no benchmark results yet"})
        if path == "/api/overview": return self._send(200, hq.overview())
        if path.startswith("/api/state/"):
            try: return self._send(200, hq.state(path.split("/")[-1]))
            except ValueError: return self._send(404, {"error": "unknown edition"})
        if path == "/api/sessions": return self._send(200, operate.overview())
        if path.startswith("/api/session/"):
            try:
                sid = path[len("/api/session/"):]
                return self._send(200, {"session": operate.load(sid), "spent_usd": llm.spent_upper(session=sid), "events": operate.events(sid, int(q.get("since", 0)))})
            except ValueError: return self._send(404, {"error": "unknown session"})
        if path == "/api/studio":
            st = toolkit.settings(); stage = "mock" if llm.mock() else os.environ.get("WONDER_STAGE", "none"); caps = llm.authorized_caps()
            from . import notion, register
            return self._send(200, {"director": st["director"]["model"], "critic": st["critic"]["model"], "image": st["image"]["default"], "default_cap_usd": st["session"]["default_cap_usd"],
                                    "stage": stage, "stage_cap_usd": caps.get(stage, 0.0), "stage_spent_usd": llm.spent_upper(stage), "mock": llm.mock(),
                                    "notion": notion.status(), "register_entries": len(register.entries())})
        if path == "/api/costs": return self._send(200, cost_summary())
        if path.startswith("/api/edition/"): return self._file(EDITIONS, path[len("/api/edition/"):] + "/edition.json")
        if path.startswith("/brand/"): return self._file(ROOT / "brand", path[len("/brand/"):])
        if path.startswith("/editions/"): return self._file(EDITIONS, path[len("/editions/"):])
        if path.startswith("/knowledge/references/"): return self._file(ROOT / "knowledge" / "references", path[len("/knowledge/references/"):])
        if path == "/shop" or path.startswith("/shop/"): return self._shop(path)
        if path.startswith("/api/feedback/"):
            eid = path.split("/")[-1]
            rows = [json.loads(l) for l in TASTE.read_text().splitlines()] if TASTE.exists() else []
            return self._send(200, [r for r in rows if r["edition"] == eid])
        if path in ("/legacy", "/ideas"): return self._file(VIEWER, path.lstrip("/") + ".html")
        self._file(VIEWER, "index.html" if path == "/" or not Path(path).suffix else path.lstrip("/"))

    def _shop(self, path):
        from . import shoptheme
        try:
            code, ctype, body = shoptheme.preview(path[len("/shop"):] or "/", self.path.split("?", 1)[1] if "?" in self.path else "")
        except Exception as e:
            code, ctype, body = 500, "text/html", f"<pre>Theme preview error: {type(e).__name__}: {e}</pre>".encode()
        self._send(code, body, ctype)

    def _backup(self):
        """The owner's complete data as one download (editions, sessions, approvals, ledger, register, lessons, Notion snapshot, notes)."""
        from . import cloud
        out = Path(tempfile.gettempdir()) / f"wonder-backup-{os.getpid()}-{threading.get_ident()}.tar.gz"
        try:
            cloud.backup(out); size = out.stat().st_size; name = f"wonder-{ENV}-{time.strftime('%Y%m%d-%H%M')}.tar.gz"
            self.send_response(200); self.send_header("Content-Type", "application/gzip"); self.send_header("Content-Length", str(size))
            self.send_header("Content-Disposition", f'attachment; filename="{name}"'); self.send_header("Cache-Control", "no-store"); self.end_headers()
            with open(out, "rb") as f:
                while chunk := f.read(1 << 20): self.wfile.write(chunk)
        except (BrokenPipeError, ConnectionResetError):
            pass
        finally:
            out.unlink(missing_ok=True)

    def _events(self):
        """Development only: tells open HQ/storefront pages to reload when the interface files change."""
        if not DEV: return self._send(404, {"error": "not in development mode"})
        self.send_response(200); self.send_header("Content-Type", "text/event-stream"); self.send_header("Cache-Control", "no-store"); self.send_header("Connection", "close"); self.end_headers()
        t0 = _watch_mtime()
        try:
            for _ in range(3600):
                time.sleep(0.5); t = _watch_mtime()
                if t != t0: self.wfile.write(b"data: reload\n\n"); self.wfile.flush(); return
                if _ % 30 == 0: self.wfile.write(b": ping\n\n"); self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError):
            return

    # ---------------------------------------------------------------- POST
    def do_POST(self):
        if self.path == "/api/login": return self._login()
        if not self._allowed(write=True):
            return
        if self.path in ("/api/instruct", "/api/session/cancel", "/api/session/resume", "/api/session/reply", "/api/select"):
            return self._studio_action()
        if self.path in ("/api/asset/decision", "/api/product/decision", "/api/edition/decision", "/api/creative-feedback", "/api/software-note", "/api/software-note/done"):
            return self._hq_action()
        if self.path == "/api/notion/sync":
            from . import notion
            try: return self._send(200, notion.sync())
            except Exception as e: return self._send(400, {"error": f"Notion sync failed: {type(e).__name__}: {str(e)[:300]}"})
        if self.path in ("/api/decision", "/api/link", "/api/approve", "/api/revoke", "/api/change", "/api/pick", "/api/propose", "/api/apply"):
            return self._owner_action()
        if self.path != "/api/feedback":
            return self._send(404, {"error": "not found"})
        data = self._json(8192)
        if not isinstance(data, dict): return self._send(400, {"error": "bad request"})
        row = {"ts": time.time(), "edition": str(data.get("edition", ""))[:80], "asset": str(data.get("asset", ""))[:300],
               "verdict": data.get("verdict") if data.get("verdict") in ("like", "dislike", "note") else "note", "note": str(data.get("note", ""))[:2000]}
        TASTE.parent.mkdir(exist_ok=True)
        with open(TASTE, "a") as f: f.write(json.dumps(row) + "\n")
        self._send(200, {"ok": True})

    def _hq_action(self):
        from . import hqapi
        data = self._json()
        if not isinstance(data, dict): return self._send(400, {"error": "bad request"})
        e, note = str(data.get("edition", "")), str(data.get("note", ""))[:2000]
        try:
            if self.path == "/api/asset/decision": return self._send(200, hqapi.asset_decision(e, str(data.get("asset", ""))[:80], data.get("verdict"), note))
            if self.path == "/api/product/decision": return self._send(200, hqapi.product_decision(e, str(data.get("product", ""))[:60], data.get("verdict"), note))
            if self.path == "/api/edition/decision": return self._send(200, hqapi.edition_decision(e, data.get("verdict"), note))
            if self.path == "/api/software-note/done": return self._send(200, hqapi.software_done(str(data.get("at", ""))[:20], str(data.get("release", ""))[:40]))
            if self.path == "/api/software-note": return self._send(200, hqapi.software_note(data.get("text", ""), data.get("screen", "")))
            cap = data.get("cap_usd"); cap = float(cap) if cap not in (None, "") else None
            if cap is not None and not (0 < cap <= 100): return self._send(400, {"error": "session cap must be between $0 and $100"})
            return self._send(200, hqapi.creative_feedback(e, data.get("text", ""), data.get("target") or None, cap_usd=cap))
        except (ValueError, AssertionError) as ex:
            return self._send(400, {"error": str(ex)})

    def _owner_action(self):
        try:
            data = self._json()
            if not isinstance(data, dict):
                return self._send(400, {"error": "bad request"})
            if self.path == "/api/decision":
                return self._send(200, hq.decide(data.get("edition"), data.get("target"), data.get("verdict"), data.get("note", "")))
            e, a = data.get("edition"), str(data.get("asset", ""))[:80]
            if self.path == "/api/approve":
                ids = hq.target_assets(e, a) or [a]; out, errs = [], []
                for i in ids:
                    try: out.append(hq.approve_asset(e, i, data.get("axis", "creative"), data.get("note", "")))
                    except ValueError as ex: errs.append(f"{i}: {ex}")
                return self._send(200, {"approved": len(out), "skipped": errs})
            if self.path == "/api/revoke": return self._send(200, hq.revoke_asset(e, a, data.get("axis", "creative"), data.get("note", "")))
            if self.path == "/api/change": return self._send(200, hq.apply_change(e, a, data.get("instruction", ""), confirm=bool(data.get("confirm"))))
            if self.path == "/api/propose": return self._send(200, hq.propose_change(e, str(data.get("text", ""))[:800], data.get("target")))
            if self.path == "/api/apply": return self._send(200, hq.apply_proposal(e, data.get("proposal") or {}, confirm=bool(data.get("confirm"))))
            if self.path == "/api/pick": return self._send(200, hq.proposals_pick(e, str(data.get("world", ""))[:60]))
            ed = hq._edir(data.get("edition"))
            return self._send(200, commerce.link(ed, str(data.get("product", ""))[:60], str(data.get("ref", ""))[:300]))
        except ValueError as e:
            return self._send(400, {"error": str(e)})

    def _studio_action(self):
        """Owner actions for Wonder's director: instruct, reply, cancel, resume, select an edition for production. Sessions run in their own process,
        so they continue when the browser (or the phone) is closed."""
        try:
            data = self._json()
            if not isinstance(data, dict): return self._send(400, {"error": "bad request"})
            cap = data.get("cap_usd"); cap = float(cap) if cap not in (None, "") else None
            if cap is not None and not (0 < cap <= 100): return self._send(400, {"error": "session cap must be between $0 and $100"})
            if self.path == "/api/instruct":
                text = str(data.get("instruction", "")).strip()
                if not text: return self._send(400, {"error": "write an instruction"})
                s = operate.create(text, cap_usd=cap, delegated=data.get("delegated") is True, edition=(str(data["edition"]) if data.get("edition") and toolkit._is_op(str(data["edition"])) else None))
                return self._send(200, operate.start_background(s["id"]))
            if self.path == "/api/select":
                s = operate.select(str(data.get("edition", "")), str(data.get("note", ""))[:2000], cap_usd=cap); return self._send(200, operate.start_background(s["id"]))
            sid = str(data.get("session", ""))
            if self.path == "/api/session/cancel": return self._send(200, operate.cancel(sid))
            if self.path == "/api/session/reply": operate.reply(sid, str(data.get("text", ""))[:4000]); return self._send(200, operate.start_background(sid))
            s = operate.load(sid)
            if s["status"] in operate.TERMINAL: return self._send(400, {"error": f"session is {s['status']}"})
            s["status"] = "queued"; operate.save(s); return self._send(200, operate.start_background(sid))
        except ValueError as e:
            return self._send(400, {"error": str(e)})

    def log_message(self, *a):
        pass


def lan_address():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.connect(("192.0.2.1", 9)); ip = s.getsockname()[0]; s.close(); return ip
    except OSError:
        return None


def main(recover_sessions=False):
    if CLOUD and len(CODE) < 16:
        raise SystemExit("Refusing to serve in the cloud without WONDER_ACCESS_CODE (16+ characters) in the service variables")
    if not LOCAL and len(CODE) < 8:
        raise SystemExit("Refusing to serve beyond this Mac without WONDER_ACCESS_CODE (8+ characters) in .env")
    httpd = ThreadingHTTPServer((HOST, PORT), H); httpd.daemon_threads = True
    if CLOUD:
        from . import cloud
        def stop(*_):
            """An update or restart: let running sessions reach a safe point (bounded by the platform's draining time), then exit; the next boot resumes them."""
            def go():
                left = cloud.drain(max(5.0, float(os.environ.get("RAILWAY_DEPLOYMENT_DRAINING_SECONDS") or os.environ.get("WONDER_DRAIN_SECONDS") or 30) - 5))
                print(json.dumps({"shutdown": True, "still_running": left}), flush=True); httpd.shutdown()
            threading.Thread(target=go, daemon=True).start()
        signal.signal(signal.SIGTERM, stop)
        if recover_sessions: print(json.dumps({"resumed": cloud.recover()}), flush=True)
        print(f"Wonder HQ ({ENV}) serving on {HOST}:{PORT} with data in {os.environ['WONDER_DATA']}", flush=True)
    else:
        print(f"Wonder HQ: http://127.0.0.1:{PORT}" + (f"  ·  phone on this Wi-Fi: http://{socket.gethostname()}:{PORT} or http://{lan_address()}:{PORT}" if not LOCAL else "") + ("  ·  development mode" if DEV else ""), flush=True)
    httpd.serve_forever()


if __name__ == "__main__":
    main()

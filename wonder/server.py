"""Local-only review server: serves the viewer + editions, stores owner feedback. Binds to 127.0.0.1."""
import json, time, mimetypes
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from . import llm, hq, commerce

ROOT = Path(__file__).resolve().parent.parent
EDITIONS, VIEWER, TASTE = ROOT / "editions", ROOT / "viewer", ROOT / "taste" / "feedback.jsonl"


def cost_summary():
    by = {}
    for r in llm.ledger_rows():
        by.setdefault(r.get("edition") or "none", {"usd": 0.0, "calls": 0})
        by[r.get("edition") or "none"]["usd"] += r["cost"]; by[r.get("edition") or "none"]["calls"] += 1
    return by


class H(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="application/json"):
        body = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(code); self.send_header("Content-Type", ctype); self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        if ctype.startswith("image/svg"):  # model-produced SVG must never run script on the viewer origin
            self.send_header("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; img-src data:")
        self.end_headers(); self.wfile.write(body)

    def _file(self, base, rel):
        try:
            p = (base / rel).resolve()
        except (OSError, ValueError):  # e.g. NUL bytes
            return self._send(404, {"error": "not found"})
        if not p.is_relative_to(base.resolve()) or not p.is_file():  # realpath containment
            return self._send(404, {"error": "not found"})
        self._send(200, p.read_bytes(), mimetypes.guess_type(p.name)[0] or "application/octet-stream")

    def _local_only(self):
        """Reject DNS-rebinding and cross-site requests: Host must be our loopback address and any Origin must be ourselves."""
        host = self.headers.get("Host", "")
        origin = self.headers.get("Origin")
        ok_hosts = {"127.0.0.1:8777", "localhost:8777"}
        if host not in ok_hosts or (origin and origin.split("//", 1)[-1] not in ok_hosts):
            self._send(403, {"error": "forbidden"}); return False
        return True

    def do_GET(self):
        if not self._local_only():
            return
        path = self.path.split("?")[0]
        if path == "/api/editions":
            ids = sorted(p.parent.name for p in EDITIONS.glob("*/edition.json"))
            return self._send(200, ids)
        if path == "/api/ideation/reveal":
            try:
                from . import bench
                return self._send(200, bench.reveal())
            except (OSError, ValueError, KeyError):
                return self._send(404, {"error": "no benchmark results yet"})
        if path == "/api/overview":
            return self._send(200, hq.overview())
        if path.startswith("/api/state/"):
            try:
                return self._send(200, hq.state(path.split("/")[-1]))
            except ValueError:
                return self._send(404, {"error": "unknown edition"})
        if path == "/api/costs":
            return self._send(200, cost_summary())
        if path.startswith("/api/edition/"):
            return self._file(EDITIONS, path[len("/api/edition/"):] + "/edition.json")
        if path.startswith("/brand/"):
            return self._file(ROOT / "brand", path[len("/brand/"):])
        if path.startswith("/editions/"):
            return self._file(EDITIONS, path[len("/editions/"):])
        if path.startswith("/api/feedback/"):
            eid = path.split("/")[-1]
            rows = [json.loads(l) for l in TASTE.read_text().splitlines()] if TASTE.exists() else []
            return self._send(200, [r for r in rows if r["edition"] == eid])
        self._file(VIEWER, "index.html" if path == "/" else path.lstrip("/"))

    def do_POST(self):
        if not self._local_only():
            return
        if self.path in ("/api/decision", "/api/link", "/api/approve", "/api/revoke", "/api/change", "/api/pick", "/api/propose", "/api/apply"):
            return self._owner_action()
        if self.path != "/api/feedback":
            return self._send(404, {"error": "not found"})
        try:
            n = int(self.headers.get("Content-Length", 0))
            if not 0 <= n <= 8192:
                return self._send(413, {"error": "too large"})
            data = json.loads(self.rfile.read(n) or b"{}")
        except ValueError:
            return self._send(400, {"error": "bad request"})
        if not isinstance(data, dict):
            return self._send(400, {"error": "bad request"})
        row = {"ts": time.time(), "edition": str(data.get("edition", ""))[:80], "asset": str(data.get("asset", ""))[:300],
               "verdict": data.get("verdict") if data.get("verdict") in ("like", "dislike", "note") else "note",
               "note": str(data.get("note", ""))[:2000]}
        TASTE.parent.mkdir(exist_ok=True)
        with open(TASTE, "a") as f:
            f.write(json.dumps(row) + "\n")
        self._send(200, {"ok": True})

    def _owner_action(self):
        try:
            n = int(self.headers.get("Content-Length", 0))
            data = json.loads(self.rfile.read(n) or b"{}") if 0 <= n <= 65536 else None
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

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    print("Wonder review: http://127.0.0.1:8777")
    ThreadingHTTPServer(("127.0.0.1", 8777), H).serve_forever()

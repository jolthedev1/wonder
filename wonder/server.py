"""Local-only review server: serves the viewer + editions, stores owner feedback. Binds to 127.0.0.1."""
import json, time, mimetypes
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from . import llm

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
        self.end_headers(); self.wfile.write(body)

    def _file(self, base, rel):
        p = (base / rel).resolve()
        if not p.is_relative_to(base.resolve()) or not p.is_file():  # realpath containment
            return self._send(404, {"error": "not found"})
        self._send(200, p.read_bytes(), mimetypes.guess_type(p.name)[0] or "application/octet-stream")

    def do_GET(self):
        path = self.path.split("?")[0]
        if path == "/api/editions":
            ids = sorted(p.parent.name for p in EDITIONS.glob("*/edition.json"))
            return self._send(200, ids)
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
        if self.path != "/api/feedback":
            return self._send(404, {"error": "not found"})
        data = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        row = {"ts": time.time(), "edition": str(data.get("edition", ""))[:80], "asset": str(data.get("asset", ""))[:300],
               "verdict": data.get("verdict") if data.get("verdict") in ("like", "dislike", "note") else "note",
               "note": str(data.get("note", ""))[:2000]}
        TASTE.parent.mkdir(exist_ok=True)
        with open(TASTE, "a") as f:
            f.write(json.dumps(row) + "\n")
        self._send(200, {"ok": True})

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    print("Wonder review: http://127.0.0.1:8777")
    ThreadingHTTPServer(("127.0.0.1", 8777), H).serve_forever()

"""SHORT-LIVED PUBLIC LINKS for print files only, so a supplier (Apliiq) can fetch artwork Wonder asked it to use. HQ is otherwise private: a link is signed
with a key derived from the access code, expires (default one hour), and only ever serves a PNG inside an edition's manufacturing/ folder. Needs a public
https address (the cloud: RAILWAY_PUBLIC_DOMAIN or WONDER_PUBLIC_URL); on the Mac there is none, so there are no links."""
import hashlib, hmac, os, re, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ALLOWED = re.compile(r"editions/[a-z0-9][a-z0-9-]{1,60}/manufacturing/[a-z0-9_]{1,48}/[\w.-]{1,80}\.png")


def _key():
    code = os.environ.get("WONDER_ACCESS_CODE", "")
    return hmac.new(code.encode(), b"wonder-public-print-link-v1", hashlib.sha256).digest() if len(code) >= 8 else None


def base():
    u = os.environ.get("WONDER_PUBLIC_URL") or (f"https://{os.environ['RAILWAY_PUBLIC_DOMAIN']}" if os.environ.get("RAILWAY_PUBLIC_DOMAIN") else "")
    return u.rstrip("/") if u.startswith("https://") else None


def _sig(exp, rel): return hmac.new(_key(), f"{exp}/{rel}".encode(), hashlib.sha256).hexdigest()[:40]


def link(path, ttl=3600):
    """https URL for one print file, or raise if this server cannot give one."""
    rel = str(Path(path).resolve().relative_to(ROOT.resolve()))
    if not ALLOWED.fullmatch(rel): raise ValueError("only print files in an edition's manufacturing folder can be linked")
    if not base() or not _key(): raise ValueError("no public https address here: create Apliiq designs from the cloud HQ")
    exp = int(time.time()) + int(ttl)
    return f"{base()}/pub/{exp}/{_sig(exp, rel)}/{rel}"


def resolve(tail):
    """'<exp>/<sig>/<rel>' from a request -> the file, or None (expired, bad signature, or not a print file)."""
    m = re.fullmatch(r"(\d{10})/([0-9a-f]{40})/(.+)", tail)
    if not m or not _key(): return None
    exp, sig, rel = int(m.group(1)), m.group(2), m.group(3)
    if exp < time.time() or not ALLOWED.fullmatch(rel) or not hmac.compare_digest(sig, _sig(exp, rel)): return None
    f = (ROOT / rel).resolve()
    return f if f.is_file() and f.is_relative_to(ROOT.resolve()) else None

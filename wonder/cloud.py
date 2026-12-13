"""Wonder in the cloud: one container, one persistent volume, nothing else.

The container image holds the CODE (wonder/, viewer/, knowledge guidance, brand, shopify theme, authorized*.json, settings.json). Everything Wonder
MAKES or RECORDS lives on the volume at WONDER_DATA (e.g. /data): editions, sessions, approvals, the ledger, the register and lessons, the Notion
snapshot, taste, software notes. At boot each of those paths in the image is replaced by a link into the volume (seeded once from the image on the
very first boot), so the rest of Wonder is unchanged and runs exactly as it does on the Mac.

Deploys never lose work: on SIGTERM the server asks every running session to pause at its next safe point (sessions persist after every step and
every tool call), and on boot every session an update interrupted is resumed automatically. A session killed mid-call resumes from its last
saved step (the interrupted call is retried; at most that one call is paid twice).

  python -m wonder.cloud boot                       prepare the volume, recover sessions, serve HQ (the container's start command)
  python -m wonder.cloud backup [out.tar.gz]        snapshot of the data (also downloadable from HQ: More > Backup)
  python -m wonder.cloud restore <backup.tar.gz> <dir>   unpack a backup into an EMPTY directory (then point WONDER_DATA at it)
  python -m wonder.cloud pull notes [dev]           from the Mac: the owner's software notes written in HQ (for Claude Code)
  python -m wonder.cloud done "<note time>" [release] [dev]   mark a software note handled once its fix is deployed
  python -m wonder.cloud pull backup [dev]          from the Mac: a complete backup of the cloud data into backups/
                                                    (WONDER_CLOUD_URL + WONDER_CLOUD_CODE in .env; WONDER_CLOUD_DEV_* for development)"""
import io, json, os, shutil, sys, tarfile, time, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# What Wonder makes or records (persistent) - everything else in the image is code and guidance.
DATA_DIRS = ["editions", "sessions", "projects", "state", "taste", "share", "performance", "knowledge/notion", "knowledge/notion_patches", "knowledge/embeddings"]
DATA_FILES = ["ledger.jsonl", "knowledge/register.json", "knowledge/learning.jsonl", "knowledge/changes.jsonl", "knowledge/changes_pending.jsonl", "SOFTWARE_FEEDBACK.md"]
SKIP = ("state/tmp", "/cache/", "/work/", ".lock", ".tmp")          # never backed up: scratch, caches, locks
MARK = ".wonder-data"


def data_dir():
    d = os.environ.get("WONDER_DATA"); return Path(d) if d else None


def cloud(): return bool(os.environ.get("WONDER_DATA"))


MERGE = ("editions", "ledger.jsonl")   # after the first boot, the image may still ADD to these (never overwrite): editions made on the Mac, and their spend records


def _merge(rel, src, dst):
    """Add what the image has and the volume lacks. editions: whole edition folders the volume has no folder for. ledger: lines the volume lacks
    (spend records only ever make the guard more cautious). Nothing on the volume is changed or removed."""
    if rel == "editions":
        new = [c for c in src.iterdir() if c.is_dir() and not (dst / c.name).exists()]
        for c in new: shutil.copytree(c, dst / c.name)
        return bool(new)
    have = set(dst.read_text().splitlines()) if dst.exists() else set()
    add = [l for l in src.read_text().splitlines() if l.strip() and l not in have]
    if add:
        with open(dst, "a") as f: f.write("".join(l + "\n" for l in add))
    return bool(add)


def _retire(data, root):
    """Editions the owner retired (knowledge/retired.json) leave the volume's editions/ for <volume>/.retired/: kept, never deleted, never shown."""
    try: ids = json.loads((root / "knowledge" / "retired.json").read_text()).get("editions", [])
    except (OSError, ValueError): return []
    out = []
    for i in ids:
        src = data / "editions" / str(i)
        if src.is_dir() and "/" not in str(i) and not str(i).startswith("."):
            dst = data / ".retired" / str(i); dst.parent.mkdir(exist_ok=True)
            if dst.exists(): dst = dst.with_name(f"{i}-{int(time.time())}")
            shutil.move(str(src), str(dst)); out.append(str(i))
    return out


def prepare(data=None, root=ROOT):
    """Link every persistent path of the image into the volume. Idempotent; seeds the volume from the image only for paths the volume lacks."""
    data = Path(data or data_dir()); data.mkdir(parents=True, exist_ok=True); seeded, linked, merged = [], [], []
    for rel in DATA_DIRS + DATA_FILES:
        src, dst = root / rel, data / rel; is_dir = rel in DATA_DIRS
        if src.is_symlink():
            if src.resolve() == dst.resolve(): continue
            src.unlink()
        if not dst.exists() and not dst.is_symlink():
            dst.parent.mkdir(parents=True, exist_ok=True)
            if src.exists():
                (shutil.copytree if is_dir else shutil.copy2)(src, dst); seeded.append(rel)
            elif is_dir: dst.mkdir(parents=True)
        elif src.exists() and rel in MERGE:
            if _merge(rel, src, dst): merged.append(rel)
        if src.exists(): shutil.rmtree(src) if is_dir else src.unlink()
        src.parent.mkdir(parents=True, exist_ok=True); src.symlink_to(dst, target_is_directory=is_dir); linked.append(rel)
    retired = _retire(data, root)
    m = data / MARK
    if not m.exists(): m.write_text(json.dumps({"created": time.strftime("%Y-%m-%dT%H:%M:%S"), "env": os.environ.get("WONDER_ENV", "")}))
    return {"data": str(data), "seeded": seeded, "linked": linked, "merged": merged, "retired": retired}


# ------------------------------------------------------------------ sessions across restarts
UPDATE_WHY = "paused for an update; resumes automatically"


def drain(timeout=25.0):
    """SIGTERM: ask running sessions to pause at their next safe point; wait (bounded) for them. Whatever is still running is resumed after boot."""
    from . import operate
    running = [s["id"] for s in operate.overview() if s["status"] in ("running", "queued")]
    for sid in running: (operate.SESSIONS / sid / "pause").write_text(str(time.time()))
    end = time.time() + timeout
    while running and time.time() < end:
        time.sleep(0.5); running = [sid for sid in running if operate.load(sid)["status"] in ("running", "queued") and operate._alive(operate.load(sid).get("pid"))]
    return running


def recover():
    """Boot in the cloud: nothing from the previous container is alive. Clear its spend reservations, and resume every session it was running
    (or that it paused for the update). Sessions waiting for the owner, paused by a cap, or finished are left exactly as they are."""
    from . import llm, operate
    cut = {}
    for r in llm.settle_interrupted():                    # paid calls cut off mid-flight: ledgered at worst case, never silently re-spent
        if r.get("session"): cut.setdefault(r["session"], []).append(r)
    resumed = []
    for f in sorted(operate.SESSIONS.glob("*/session.json")):
        try: s = json.loads(f.read_text())
        except ValueError: continue
        for r in cut.get(s["id"], []):
            operate.event(s["id"], "cost", f"A restart cut off a paid call ({r.get('discipline')}, {r.get('model')}). Its charge is unknown, so up to ${r['possible_cost']:.2f} is counted against the budgets.")
        if s["status"] in ("running", "queued") or (s["status"] == "paused" and s.get("why") == UPDATE_WHY):
            (f.parent / "pause").unlink(missing_ok=True); s["pid"] = None
            if sum(1 for r in llm.ledger_rows() if r.get("kind") == "interrupted" and r.get("session") == s["id"]) >= 2:
                s["status"] = "paused"; s["why"] = "interrupted twice during paid calls: resume when you are ready (nothing is retried automatically)"; operate._atomic(f, s)
                operate.event(s["id"], "status", s["why"]); continue
            s["status"] = "queued"; s["why"] = None; operate._atomic(f, s)
            operate.event(s["id"], "status", "resumed after an update"); operate.start_background(s["id"]); resumed.append(s["id"])
    return resumed


# ------------------------------------------------------------------ backups
def _skip(rel): return any(x in "/" + rel for x in SKIP)


def backup(out):
    """A gzip tarball of the data (editions, sessions, approvals, ledger, register, lessons, Notion snapshot, notes). Atomic: written beside, then renamed."""
    base = data_dir() or ROOT; out = Path(out); out.parent.mkdir(parents=True, exist_ok=True); tmp = out.with_name(out.name + ".part"); n = 0
    with tarfile.open(tmp, "w:gz", compresslevel=1) as t:
        for rel in DATA_DIRS + DATA_FILES:
            p = (base / rel)
            if not p.exists(): continue
            for f in ([p] if p.is_file() else sorted(x for x in p.rglob("*") if x.is_file())):
                r = rel if p.is_file() else str(Path(rel) / f.relative_to(p))
                if _skip(r) or f.resolve() == out.resolve(): continue
                t.add(f, arcname=r); n += 1
        info = json.dumps({"made": time.strftime("%Y-%m-%dT%H:%M:%S"), "files": n, "env": os.environ.get("WONDER_ENV", "local")}).encode()
        ti = tarfile.TarInfo("BACKUP.json"); ti.size = len(info); ti.mtime = time.time(); t.addfile(ti, io.BytesIO(info))
    tmp.replace(out); return {"file": str(out), "files": n, "bytes": out.stat().st_size}


def restore(archive, into):
    """Unpack a backup into an empty directory, refusing any path that would escape it."""
    into = Path(into); into.mkdir(parents=True, exist_ok=True)
    if any(into.iterdir()): raise SystemExit(f"{into} is not empty: restore into a new directory, then point WONDER_DATA at it")
    with tarfile.open(archive, "r:gz") as t:
        for m in t.getmembers():
            if not (m.isfile() or m.isdir()) or m.name.startswith("/") or ".." in Path(m.name).parts: raise SystemExit(f"refusing unsafe entry {m.name}")
        t.extractall(into)
    return {"restored": str(into)}


# ------------------------------------------------------------------ from the Mac
def _session(env):
    """Sign in to a cloud HQ with the access code from .env (WONDER_CLOUD_URL/CODE, or WONDER_CLOUD_DEV_URL/CODE for development)."""
    from . import llm
    llm.load_env(); k = "WONDER_CLOUD_DEV_" if env == "dev" else "WONDER_CLOUD_"
    url = os.environ.get(k + "URL", "").rstrip("/"); code = os.environ.get(k + "CODE", "")
    if not url.startswith("https://") or not code: raise SystemExit(f"Set {k}URL (https://...) and {k}CODE in .env")
    op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor())
    req = lambda p, data=None: urllib.request.Request(url + p, data=data, headers={"Content-Type": "application/json", "Origin": url})
    op.open(req("/api/login", json.dumps({"code": code}).encode()), timeout=30)
    return op, req


def pull(what="notes", env="prod", dest=None):
    """From the Mac: 'notes' = the owner's software notes written in HQ (for Claude Code); 'backup' = the complete data. Writes to backups/ (gitignored)."""
    op, req = _session(env); dest = Path(dest or ROOT / "backups"); dest.mkdir(exist_ok=True)
    if what == "notes":
        notes = json.loads(op.open(req("/api/software"), timeout=30).read()); f = dest / f"software-notes-{env}.json"
        f.write_text(json.dumps(notes, indent=1)); return {"file": str(f), "open": [n for n in notes if not n.get("done")]}
    f = dest / f"wonder-{env}-{time.strftime('%Y%m%d-%H%M')}.tar.gz"; tmp = f.with_name(f.name + ".part")
    with op.open(req("/api/backup"), timeout=1800) as r, open(tmp, "wb") as o: shutil.copyfileobj(r, o, 1 << 20)
    tmp.replace(f); return {"backup": str(f), "bytes": f.stat().st_size}


def note_done(at, release="", env="prod"):
    """From the Mac, after deploying a fix: mark the owner's software note handled in HQ."""
    op, req = _session(env)
    return json.loads(op.open(req("/api/software-note/done", json.dumps({"at": at, "release": release}).encode()), timeout=30).read())


def _notion_refresh():
    """At boot: refresh the Notion snapshot when the owner has connected the read-only integration. Never fatal: the last snapshot stays in use."""
    if not os.environ.get("NOTION_TOKEN"): return "no NOTION_TOKEN: using the snapshot on the volume"
    try:
        from . import notion; return notion.sync()
    except Exception as e:
        return f"not refreshed ({type(e).__name__}: {str(e)[:200]})"


def boot():
    d = data_dir()
    if not d: raise SystemExit("WONDER_DATA is not set: this command is the cloud container's start command")
    print(json.dumps({"prepare": prepare(d)}), flush=True)
    print(json.dumps({"notion": _notion_refresh()}, default=str), flush=True)
    os.environ.setdefault("WONDER_HOST", "0.0.0.0"); os.environ.setdefault("WONDER_PORT", os.environ.get("PORT", "8777"))
    from . import server
    server.main(recover_sessions=True)


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a: print(__doc__); raise SystemExit
    if a[0] == "boot": boot()
    elif a[0] == "backup": print(json.dumps(backup(a[1] if len(a) > 1 else ROOT / "backups" / f"wonder-{time.strftime('%Y%m%d-%H%M')}.tar.gz")))
    elif a[0] == "restore": print(json.dumps(restore(a[1], a[2])))
    elif a[0] == "done": print(json.dumps(note_done(a[1], a[2] if len(a) > 2 and a[2] != "dev" else "", "dev" if "dev" in a else "prod")))
    elif a[0] == "pull": print(json.dumps(pull(a[1] if len(a) > 1 else "notes", "dev" if "dev" in a[2:] else "prod"), indent=1))
    else: print(__doc__)

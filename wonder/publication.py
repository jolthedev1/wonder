"""Publication orchestration: manifest -> schedule -> owner approval bound to the exact bytes and caption -> public hosting -> execution through wonder/publish.py (the crash-safe core) with a Publisher.
Default publisher is the DRY-RUN one; the real Meta publisher needs the meta_publish authorisation and is selected only with live=True. Container-only trials use meta_container_test (never posts).
CLI (run by cron/launchd every few minutes once authorised):  python -m wonder.publication tick <edition> [--live] [--container-test]"""
import fcntl, hashlib, json, sys, time
from pathlib import Path
from . import publish

ROOT = Path(__file__).resolve().parent.parent
OK_STATES = ("accepted", "owner-approved", "commercially-cleared")


def _ed(eid): return ROOT / "editions" / eid


def _sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def _files(r): return r.get("assets") or [r["asset"]]


def _sha_all(eid, r): return hashlib.sha256("|".join(_sha(_ed(eid) / f) for f in _files(r)).encode()).hexdigest()


def _load(eid):
    f = _ed(eid) / "publication" / "schedule.json"
    return json.loads(f.read_text()) if f.exists() else []


def _save(eid, rows):
    d = _ed(eid) / "publication"; d.mkdir(parents=True, exist_ok=True); tmp = d / "schedule.tmp"; tmp.write_text(json.dumps(rows, indent=1)); tmp.replace(d / "schedule.json")


def build_schedule(eid, start_ts, gap_s=86400):
    """Rows in the order the profile grid needs (Barrier panel 3, 2, 1 first so panel 1 lands top-left; then stills and product shots; films as reels). Nothing is approved. Captions come from the edition copy; missing captions are left empty
    so validation refuses to publish them. Only accepted work is scheduled."""
    ro = _ed(eid) / "publication" / "rollout.json"
    if ro.exists():
        plan = json.loads(ro.read_text())
        if plan.get("posts"):
            day0 = start_ts - start_ts % 86400; rows = []
            for r in plan["posts"]:
                if all((_ed(eid) / f).exists() for f in r["assets"]):
                    rows.append({"id": r["id"], "ts": day0 + (r["day"] - 1) * 86400 + r["hour"] * 3600 + len(rows), "asset": r["assets"][0], "assets": r["assets"], "format": "reel" if r["format"] == "reel" else ("carousel" if r["format"] == "carousel" else "image"), "caption": r["caption"],
                                 "alt": r.get("alt", []), "group": r.get("group"), "approved": False, "ai_generated": True, "needs_confirmation": r.get("needs_confirmation", []), "purpose": r.get("purpose")})
            rows.sort(key=lambda x: x["ts"]); errs = publish.validate(rows) + [f"{x['id']}: needs confirmation before posting: {x['needs_confirmation']}" for x in rows if x.get("needs_confirmation")]
            _save(eid, rows); return {"posts": len(rows), "problems": errs, "source": "rollout (publication director)", "timezone": "UTC unless the owner supplies one: hours in the plan are the owner's local time"}
    ed = json.loads((_ed(eid) / "edition.json").read_text()); rows = []; t = start_ts
    def add(i, rel, fmt, cap, group=None):
        nonlocal t
        if rel and (_ed(eid) / rel).exists(): rows.append({"id": i, "ts": t, "asset": rel, "format": fmt, "caption": cap or "", "group": group, "approved": False, "ai_generated": True}); t += gap_s
    for n, rel in reversed(list(enumerate((ed.get("barrier") or {}).get("tiles", []), 1))): add(f"barrier_panel{n}", rel, "image", f"Chapter {ed.get('title', '')} ({n}/3)", "barrier")
    for m in ed.get("media", []):
        if m.get("type") == "image" and "accepted" in (m.get("format") or ""): add(m["id"], m.get("file"), "image", m.get("caption"))
        if m.get("type") == "video": add(m["id"], m.get("file"), "reel", m.get("caption"))
    errs = publish.validate(rows) if rows else []
    _save(eid, rows); return {"posts": len(rows), "problems": errs}


def approve(eid, ids, by="owner"):
    """Bind approval to the exact file bytes and caption: if either changes afterwards the post is refused until re-approved."""
    rows = _load(eid)
    for r in rows:
        if r["id"] in ids:
            r["approved"] = True; r["approved_sha"] = _sha_all(eid, r); r["approved_caption_sha"] = hashlib.sha256(r["caption"].encode()).hexdigest()[:16]; r["approved_by"] = by
    _save(eid, rows); return [r["id"] for r in rows if r.get("approved")]


def host(eid, host_fn=None):
    """Give every approved post a public https URL (Shopify Files by default). Idempotent: already-hosted rows keep their URL."""
    from . import shopify
    host_fn = host_fn or shopify.host_file; rows = _load(eid)
    for r in rows:
        if r.get("approved") and not (r.get("image_url") or r.get("video_url") or r.get("image_urls")):
            if r["format"] == "carousel": r["image_urls"] = [host_fn(_ed(eid) / f, r.get("caption", "")[:100]) for f in _files(r)]; continue
            url = host_fn(_ed(eid) / r["asset"], r.get("caption", "")[:100]); r["video_url" if r["format"] == "reel" else "image_url"] = url
    _save(eid, rows); return sum(1 for r in rows if r.get("image_url") or r.get("video_url") or r.get("image_urls"))


def verify_unchanged(eid, rows):
    bad = []
    for r in rows:
        if r.get("approved"):
            if _sha_all(eid, r) != r.get("approved_sha") or hashlib.sha256(r["caption"].encode()).hexdigest()[:16] != r.get("approved_caption_sha"): bad.append(r["id"]); r["approved"] = False
    return bad


def tick(eid, live=False, container_test=False, now=None, publisher=None):
    d = _ed(eid) / "publication"; d.mkdir(parents=True, exist_ok=True)
    lk = open(d / ".lock", "w")
    try: fcntl.flock(lk, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError: return {"status": "busy"}
    try:
        rows = _load(eid); bad = verify_unchanged(eid, rows)
        if bad: _save(eid, rows)
        errs = publish.validate(rows)
        if errs: return {"status": "invalid-schedule", "problems": errs}
        if publisher is None:
            if live or container_test:
                from . import meta; publisher = meta.MetaPublisher(container_test_only=container_test and not live)
            else: publisher = publish.DryRunPublisher()
        try: r = publish.run(_ed(eid), rows, publisher, now=now)
        except Exception as e: r = {"status": "halted", "error": f"{type(e).__name__}: {str(e)[:200]} (reconcile manually)"}
        return {**r, "changed_since_approval": bad}
    finally: lk.close()


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) >= 2 and a[0] == "tick": print(json.dumps(tick(a[1], live="--live" in a, container_test="--container-test" in a), indent=1, default=str)[:3000])
    else: print(__doc__)

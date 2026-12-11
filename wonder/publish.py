"""Publication engine core (LOCAL, no network): executes an approved publication schedule against a Publisher interface.
The real Instagram publisher (official API, see knowledge/research/instagram-publishing.md) is deferred; DryRunPublisher proves the rules:
  - posts run strictly in schedule order, only when due and approved
  - a failure HALTS the sequence (never skip a Chapter Barrier panel and keep going)
  - idempotent: a post already recorded as published is never published twice, even after a crash/restart
  - emergency pause: editions/<id>/publication/PAUSE stops everything
  - crash safety: an INTENT is written before every publish; if the process dies between the API call and the state write, the next run reconciles with the
    remote (publisher.find_existing) instead of blindly re-posting; a publisher that cannot answer halts for manual reconciliation
  - lateness guard: a post more than max_late_s overdue (e.g. after downtime) is held for re-approval, so old posts never burst out
  - Barrier/group posts must be contiguous in the schedule
State lives in editions/<id>/publication/state.json (ids and remote ids only; no tokens)."""
import json, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class DryRunPublisher:
    """Stands in for the Meta API. fail_on={post_id,...} simulates failures."""
    def __init__(self, fail_on=()):
        self.fail_on, self.sent, self.remote = set(fail_on), [], {}

    def publish(self, post):
        if post["id"] in self.fail_on:
            raise RuntimeError("simulated publish failure")
        self.sent.append(post["id"])
        self.remote[post["id"]] = f"dry-{post['id']}"
        return f"dry-{post['id']}"

    def find_existing(self, post):
        """What the remote already holds for this post (None = not there). Real publisher: match recent media by caption hash/timestamp."""
        return self.remote.get(post["id"])


def validate(schedule):
    """Schedule rows: {id, ts (unix, UTC), asset, format, caption, group?, approved}. Returns problems (empty = ok)."""
    errs, seen = [], set()
    last = -1
    for p in schedule:
        if p["id"] in seen: errs.append(f"duplicate id {p['id']}")
        seen.add(p["id"])
        if p["ts"] < last: errs.append(f"{p['id']} is scheduled before the previous post")
        last = p["ts"]
        if not p.get("caption"): errs.append(f"{p['id']} has no caption")
        if p.get("format") == "carousel" and not 2 <= len(p.get("assets") or []) <= 10: errs.append(f"{p['id']} carousel needs 2-10 images")
    groups, prev = {}, None
    for i, p in enumerate(schedule):
        g = p.get("group")
        if g and g in groups and prev != g: errs.append(f"group {g} is not contiguous at {p['id']}")
        if g: groups.setdefault(g, i)
        prev = g
    return errs


def run(edition_dir, schedule, publisher, now=None, max_late_s=6 * 3600):
    d = Path(edition_dir) / "publication"; d.mkdir(parents=True, exist_ok=True)
    sf = d / "state.json"
    st = json.loads(sf.read_text()) if sf.exists() else {"published": {}, "halted": None, "pending": None}
    st.setdefault("pending", None)
    now = time.time() if now is None else now
    if (d / "PAUSE").exists():
        return {"status": "paused", **st}
    if st["halted"]:
        return {"status": "halted", **st}
    if st["pending"]:  # a previous run died mid-publish: ask the remote before doing anything else
        pid = st["pending"]["post"]; post = next((x for x in schedule if x["id"] == pid), None)
        found = publisher.find_existing(post) if post is not None and hasattr(publisher, "find_existing") else "UNKNOWN"
        if found == "UNKNOWN":
            st["halted"] = {"post": pid, "error": "interrupted publish and publisher cannot verify: reconcile manually, then clear state"}
            sf.write_text(json.dumps(st, indent=1)); return {"status": "halted", **st}
        if found: st["published"][pid] = found
        st["pending"] = None; sf.write_text(json.dumps(st, indent=1))
    for p in schedule:
        if p["id"] in st["published"]:
            continue
        if not p.get("approved"):
            return {"status": "waiting-for-approval", "next": p["id"], **st}
        if p["ts"] > now:
            return {"status": "waiting", "next": p["id"], **st}
        if now - p["ts"] > max_late_s:
            return {"status": "stale-needs-reapproval", "next": p["id"], "late_s": int(now - p["ts"]), **st}
        st["pending"] = {"post": p["id"], "ts": now}; sf.write_text(json.dumps(st, indent=1))  # intent before the irreversible call
        try:
            st["published"][p["id"]] = publisher.publish(p)
            st["pending"] = None
        except Exception as e:  # halt: later posts (e.g. remaining Barrier panels) must not go out of order. pending stays set: a timeout may have posted anyway
            st["halted"] = {"post": p["id"], "error": str(e)[:200]}
            sf.write_text(json.dumps(st, indent=1))
            return {"status": "halted", **st}
        sf.write_text(json.dumps(st, indent=1))  # persisted after every post: crash-safe idempotency
    return {"status": "complete", **st}

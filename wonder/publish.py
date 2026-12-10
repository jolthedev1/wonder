"""Publication engine core (LOCAL, no network): executes an approved publication schedule against a Publisher interface.
The real Instagram publisher (official API, see knowledge/research/instagram-publishing.md) is deferred; DryRunPublisher proves the rules:
  - posts run strictly in schedule order, only when due and approved
  - a failure HALTS the sequence (never skip a Chapter Barrier panel and keep going)
  - idempotent: a post already recorded as published is never published twice, even after a crash/restart
  - emergency pause: editions/<id>/publication/PAUSE stops everything
State lives in editions/<id>/publication/state.json (ids and remote ids only; no tokens)."""
import json, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class DryRunPublisher:
    """Stands in for the Meta API. fail_on={post_id,...} simulates failures."""
    def __init__(self, fail_on=()):
        self.fail_on, self.sent = set(fail_on), []

    def publish(self, post):
        if post["id"] in self.fail_on:
            raise RuntimeError("simulated publish failure")
        self.sent.append(post["id"])
        return f"dry-{post['id']}"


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
    return errs


def run(edition_dir, schedule, publisher, now=None):
    d = Path(edition_dir) / "publication"; d.mkdir(parents=True, exist_ok=True)
    sf = d / "state.json"
    st = json.loads(sf.read_text()) if sf.exists() else {"published": {}, "halted": None}
    now = time.time() if now is None else now
    if (d / "PAUSE").exists():
        return {"status": "paused", **st}
    if st["halted"]:
        return {"status": "halted", **st}
    for p in schedule:
        if p["id"] in st["published"]:
            continue
        if not p.get("approved"):
            return {"status": "waiting-for-approval", "next": p["id"], **st}
        if p["ts"] > now:
            return {"status": "waiting", "next": p["id"], **st}
        try:
            st["published"][p["id"]] = publisher.publish(p)
        except Exception as e:  # halt: later posts (e.g. remaining Barrier panels) must not go out of order
            st["halted"] = {"post": p["id"], "error": str(e)[:200]}
            sf.write_text(json.dumps(st, indent=1))
            return {"status": "halted", **st}
        sf.write_text(json.dumps(st, indent=1))  # persisted after every post: crash-safe idempotency
    return {"status": "complete", **st}

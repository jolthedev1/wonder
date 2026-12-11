"""Institutional learning with traceability. Routine improvements (vocabulary, routing, techniques, guides, role prompts) are APPLIED automatically and versioned; any change to the permanent BRAND
identity is queued for the owner and NOT applied until approved. Every change is a row in knowledge/changes.jsonl with who/why/evidence and the previous value, so it can be inspected or reverted."""
import json, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHANGES = ROOT / "knowledge" / "changes.jsonl"
PENDING = ROOT / "knowledge" / "changes_pending.jsonl"
VOCAB = ROOT / "knowledge" / "vocabulary" / "vocabulary.json"
OWNER_KINDS = {"brand"}                 # needs the owner
AUTO_KINDS = {"vocabulary", "routing", "technique", "guide", "role_prompt"}


def _append(p, row):
    p = Path(p); p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "a") as f: f.write(json.dumps(row) + "\n")


def _rows(p):
    p = Path(p)
    return [json.loads(l) for l in p.read_text().splitlines() if l.strip()] if p.exists() else []


def propose(kind, target, change, why, evidence="", by="agent", changes=CHANGES, pending=PENDING, vocab_path=VOCAB):
    """change for kind 'vocabulary': {'axis': 'medium', 'add': [...], 'retire': [...]} ; other kinds record the change description (applied by the owning module)."""
    cid = f"c{int(time.time() * 1000)}"
    row = {"id": cid, "ts": time.time(), "kind": kind, "target": target, "change": change, "why": why, "evidence": evidence, "by": by}
    if kind in OWNER_KINDS or kind not in AUTO_KINDS:
        _append(pending, {**row, "status": "pending-owner"}); return {"id": cid, "status": "pending-owner"}
    if kind == "vocabulary":
        v = json.loads(Path(vocab_path).read_text()); ax = change["axis"]; prev = list(v.get(ax, []))
        v[ax] = [x for x in prev if x not in change.get("retire", [])] + [x for x in change.get("add", []) if x not in prev]
        v["version"] = v.get("version", 1) + 1; Path(vocab_path).write_text(json.dumps(v, indent=1)); row["previous"] = prev
    _append(changes, {**row, "status": "applied"}); return {"id": cid, "status": "applied"}


def owner_pending(pending=PENDING, changes=CHANGES):
    done = {r["id"] for r in _rows(changes) if r.get("status") in ("approved", "rejected")}
    return [r for r in _rows(pending) if r["id"] not in done]


def decide(cid, approve, note="", pending=PENDING, changes=CHANGES):
    row = next((r for r in _rows(pending) if r["id"] == cid), None); assert row, "no such pending change"
    _append(changes, {**row, "status": "approved" if approve else "rejected", "decided_ts": time.time(), "note": note, "by": "owner"})
    return {"id": cid, "status": "approved" if approve else "rejected"}   # applying an approved brand change is a deliberate manual edit by the owner's instruction

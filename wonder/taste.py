"""Persistent taste memory. Owner feedback (viewer) is stored in taste/feedback.jsonl; context() hands each role
the brand constitution plus recent owner reactions as *evidence to weigh*, never rules. Novelty via embeddings: later."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FEEDBACK = ROOT / "taste" / "feedback.jsonl"


def feedback(n=25):
    if not FEEDBACK.exists():
        return []
    return [json.loads(l) for l in FEEDBACK.read_text().splitlines()[-n:]]


def context(role):
    c = (ROOT / "knowledge" / "brand.md").read_text()
    fb = [f for f in feedback() if f.get("note") or f["verdict"] != "note"]
    if fb:
        c += "\n\n## Owner reactions (evidence of taste; weigh them, do not copy them)\n" + "\n".join(
            f"- {f['verdict']} on {f['asset']}" + (f": {f['note']}" if f.get("note") else "") for f in fb)
    return c

"""Persistent taste memory.

Text: brand constitution + owner taste notes + recent viewer feedback (taste/feedback.jsonl).
Visual: knowledge/references/manifest.json lists positive and negative reference images with tags and owner notes;
visual_refs() picks a small, diverse, role-relevant set (kept small and downscaled to control token cost).
All of it is evidence to weigh, never rules or templates. Novelty via embeddings: later (see ROADMAP)."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KNOW = ROOT / "knowledge"
FEEDBACK = ROOT / "taste" / "feedback.jsonl"

ROLE_TAGS = {  # which reference tags matter most per role
    "director": ["variety", "territories", "charm", "impossible", "photography"],
    "critic": ["charm", "brand", "variety", "apparel", "photography"],
    "art_director": ["brand", "apparel", "photography"],
}


def feedback(n=25):
    if not FEEDBACK.exists():
        return []
    return [json.loads(l) for l in FEEDBACK.read_text().splitlines()[-n:]]


def context(role):
    c = (KNOW / "brand.md").read_text()
    owner = KNOW / "owner_taste.md"
    if owner.exists():
        c += "\n\n" + owner.read_text()
    fb = [f for f in feedback() if f.get("note") or f["verdict"] != "note"]
    if fb:
        c += "\n\n## Recent owner reactions in the viewer (evidence of taste; weigh them, do not copy them)\n" + "\n".join(
            f"- {f['verdict']} on {f['asset']}" + (f": {f['note']}" if f.get("note") else "") for f in fb)
    return c


def visual_refs(role, tags=None, k_pos=4, k_neg=2):
    """Returns [(image_path, caption)]: positives first, then negatives. Diverse (one per source image), tag-ranked."""
    man = json.loads((KNOW / "references" / "manifest.json").read_text())
    want = list(tags or []) + ROLE_TAGS.get(role, [])

    def score(r):
        return sum(len(want) - want.index(t) for t in r["tags"] if t in want)
    pos = sorted([r for r in man if r["polarity"] == "positive"], key=score, reverse=True)[:k_pos]
    neg = sorted([r for r in man if r["polarity"] == "negative"], key=score, reverse=True)[:k_neg]
    return [(KNOW / "references" / r["file"],
             f"{r['polarity'].upper()} reference: {r['shows']}. Owner: {r['owner_note']}") for r in pos + neg]

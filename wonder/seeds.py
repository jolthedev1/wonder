"""Code-drawn seed tuples (anchor, transform, register, persona). Diversity is built into the INPUTS (the evidence-backed lever), not left to model mood.
Constraints apply to the batch, never as brand bans: distinct domains, at least two non-comic registers, at most two 'different inhabitants' transforms.
Used anchors are logged in knowledge/seeds/used.json so later editions draw different ones."""
import json, random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SEEDS = ROOT / "knowledge" / "seeds" / "seeds.json"
USED = ROOT / "knowledge" / "seeds" / "used.json"


def load():
    return json.loads(SEEDS.read_text())


def draw(n=9, seed=None, used=None, data=None):
    d = data or load()
    rng = random.Random(seed)
    used = set(used if used is not None else (json.loads(USED.read_text()) if USED.exists() else []))
    domains = list(d["anchors"])
    for _ in range(200):  # rejection-sample until the batch constraints hold
        doms = rng.sample(domains, min(n, len(domains)))
        tuples = []
        for dom in doms:
            pool = [a for a in d["anchors"][dom] if a not in used] or d["anchors"][dom]
            tuples.append({"domain": dom, "anchor": rng.choice(pool), "transform": rng.choice(list(d["transforms"])),
                           "register": rng.choice(d["registers"]), "persona": rng.choice(d["personas"])})
        if sum(t["register"] in d["non_comic"] for t in tuples) >= 2 and sum(t["transform"] in d["animal_axes"] for t in tuples) <= 2 \
                and len({t["transform"] for t in tuples}) >= min(5, n):
            return tuples
    return tuples


def mark_used(tuples):
    used = set(json.loads(USED.read_text())) if USED.exists() else set()
    used |= {t["anchor"] for t in tuples}
    USED.write_text(json.dumps(sorted(used), indent=1))


def cells(n=12, seed=None):
    """Shot-grid cells assigned by CODE so a world's beats must vary in scale, subject and mood (the model fills them with specifics)."""
    rng = random.Random(seed)
    scales = ["wide landscape", "environment", "medium scene", "close", "detail"]
    subjects = ["place", "person", "object", "activity", "moment", "architecture", "still life"]
    moods = ["beautiful", "funny", "tender", "grand", "quiet", "glamorous", "tense", "festive"]
    out, tries = [], 0
    while len(out) < n and tries < 500:
        tries += 1
        c = (scales[len(out) % len(scales)], rng.choice(subjects), rng.choice(moods))
        if sum(1 for o in out if o[1] == c[1]) < 3 and sum(1 for o in out if o[2] == c[2]) < 3 and c not in out:
            out.append(c)
    return [{"scale": a, "subject": b, "mood": m} for a, b, m in out]

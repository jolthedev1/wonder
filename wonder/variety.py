"""Variety as a CREATIVE INSTRUMENT, not a rule (owner direction). Code encourages diversity, notices repetition and challenges defaults; the art director keeps full discretion over
medium, style, palette, composition, model and finishing and may ignore, edit or overrule every suggestion (recorded as a decision with its reason)."""
import json, random
from pathlib import Path
from . import ledger

VOCAB = Path(__file__).resolve().parent.parent / "knowledge" / "vocabulary" / "vocabulary.json"
AXES = ["medium", "scale", "palette_family", "finishing", "model_class"]


def vocab(): return json.loads(VOCAB.read_text())


def suggest(n, seed=0, history_rows=None, k=300, fixed=None):
    """n SUGGESTED tuples chosen for spread (greedy farthest-point over the categorical axes), nudged away from what recent editions used. Returns suggestions + why; nothing binding."""
    V = vocab(); rng = random.Random(seed); hist = history_rows if history_rows is not None else ledger.recent("style", 2)
    used = {ax: {str(r["attrs"].get(ax)) for r in hist} for ax in AXES}
    def draw(): return {ax: rng.choice(V[ax]) for ax in AXES} | (fixed or {})
    def dist(a, b): return sum(a[x] != b[x] for x in AXES)
    def novelty(a): return sum(a[x] not in used[x] for x in AXES) * 0.5
    pool = [draw() for _ in range(k)]; chosen = [max(pool, key=novelty)]
    while len(chosen) < min(n, len(pool)):
        chosen.append(max(pool, key=lambda c: (min(dist(c, d) for d in chosen) + novelty(c), rng.random())))
    return [{"suggestion": c, "why": "spread across this edition; " + ("avoids recent defaults" if novelty(c) else "reuses recent choices")} for c in chosen]


def repetition_report(items, threshold=0.4):
    """items: list of attribute dicts. Flags axes where one value dominates and near-duplicate pairs: a mirror for the art director, not a gate."""
    out = {"dominant": {}, "near_duplicates": []}
    for ax in AXES:
        vals = [str(i.get(ax)) for i in items if i.get(ax)]
        if vals:
            top = max(set(vals), key=vals.count)
            if vals.count(top) / len(vals) > threshold and len(vals) > 2: out["dominant"][ax] = f"{top} ({vals.count(top)}/{len(vals)})"
    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            same = [ax for ax in AXES if items[i].get(ax) and items[i].get(ax) == items[j].get(ax)]
            if len(same) >= 4: out["near_duplicates"].append((i, j, same))
    return out


def challenge(approach_text, history_defaults=None):
    """Which known defaults does this approach drift toward? Returns questions for the art director ('is this a choice or a habit?')."""
    V = vocab(); t = approach_text.lower(); flags = []
    for d in V["defaults_to_challenge"] + list(history_defaults or []):
        words = [w for w in d.lower().replace("-", " ").split() if len(w) > 4]
        if words and sum(w in t for w in words) >= max(2, len(words) // 2): flags.append(f"Resembles a known default: '{d}'. Is that a deliberate choice for this piece?")
    return flags


def influences(k=12, seed=0, disciplines=None):
    """A random, discipline-balanced sample of real practitioners and traditions from knowledge/vocabulary/influences.json: optional provocations for the art director (cite, bend or ignore), never rules."""
    import json, random
    from pathlib import Path
    f = Path(__file__).resolve().parent.parent / "knowledge" / "vocabulary" / "influences.json"
    if not f.exists(): return []
    rows = [r for r in json.loads(f.read_text()) if not disciplines or r.get("discipline") in disciplines]; rng = random.Random(seed); rng.shuffle(rows)
    by = {}
    for r in rows: by.setdefault(r.get("discipline"), []).append(r)
    out = []
    while len(out) < min(k, len(rows)):
        for d in list(by):
            if by[d] and len(out) < k: out.append(by[d].pop())
    return [{"name": r["name"], "discipline": r["discipline"], "signature": r["signature"], "caution": r.get("caution", "")} for r in out]

"""Selection and judgment instruments (plumbing, no taste in code). A 'judge' is any callable judge(a, b) -> 'a' | 'b' | 'neither' (a cross-family model call in production,
a fake in tests). Every pair is judged in BOTH orders; only order-consistent verdicts count, so position bias cannot decide anything.
Critics are INSTRUMENTS: golden_agreement() measures them against owner labels before they may filter autonomously; planted_defects() checks they catch known-bad items."""
import json, random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def compare(judge, x, y, orders=2):
    """Both orders. Returns (winner|None, consistent). winner is x or y only when the two verdicts agree."""
    v1 = judge(x, y)
    if orders == 1:        # cheap single-order mode (text tournaments): positional bias is tolerated and the result is only evidence for the ECD
        w = {"a": x, "b": y}.get(v1); return w, True
    v2 = judge(y, x)
    w1 = {"a": x, "b": y}.get(v1); w2 = {"a": y, "b": x}.get(v2)   # second call has the items swapped
    if w1 is not None and w1 == w2:
        return w1, True
    return None, (w1 is None and w2 is None) or w1 == w2


def swiss(items, judge, rounds=3, seed=0, keyf=lambda x: x, orders=2):
    """Swiss tournament. Returns ranking [{item, wins, losses, ties}], and order_consistency (share of pairs where both orders agreed or both said neither)."""
    rng = random.Random(seed)
    rec = {keyf(i): {"item": i, "wins": 0, "losses": 0, "ties": 0} for i in items}
    met, cons, total = set(), 0, 0
    for _ in range(rounds):
        order = sorted(rec, key=lambda k: (-rec[k]["wins"] + rec[k]["losses"] * 0.0, rng.random()))
        free = list(order)
        while len(free) >= 2:
            a = free.pop(0)
            b = next((x for x in free if (a, x) not in met and (x, a) not in met), free[0])
            free.remove(b); met.add((a, b))
            w, ok = compare(judge, rec[a]["item"], rec[b]["item"], orders); total += 1; cons += ok
            if w is None: rec[a]["ties"] += 1; rec[b]["ties"] += 1
            elif keyf(w) == a: rec[a]["wins"] += 1; rec[b]["losses"] += 1
            else: rec[b]["wins"] += 1; rec[a]["losses"] += 1
    ranking = sorted(rec.values(), key=lambda r: (-r["wins"], r["losses"]))
    return {"ranking": ranking, "order_consistency": round(cons / total, 3) if total else None}


def vs_anchors(items, anchors, judge, keyf=lambda x: x):
    """Fraction of anchors (known-good exemplars) each candidate beats on consistent verdicts. Absolute quality signal that does not depend on the batch."""
    out = {}
    for it in items:
        won = lost = 0
        for a in anchors:
            w, _ = compare(judge, it, a)
            if w is not None and keyf(w) == keyf(it): won += 1
            elif w is not None: lost += 1
        out[keyf(it)] = {"beats": won, "loses_to": lost, "of": len(anchors)}
    return out


def diverse_top(ranked, k, cluster_of, max_per_cluster=1):
    """Take the best k while capping each cluster (domain/transform/style), so five ideas of the same kind cannot fill the shortlist. Informs; the caller may override."""
    out, count = [], {}
    for r in ranked:
        c = cluster_of(r["item"] if isinstance(r, dict) and "item" in r else r)
        if count.get(c, 0) < max_per_cluster:
            out.append(r); count[c] = count.get(c, 0) + 1
        if len(out) >= k: break
    return out


def should_reinvent(ranking, min_wins_share=0.5, top=3):
    """Batch-level honesty: if even the top candidates mostly tie or lose, the batch is weak: reinvent (new seeds), do not polish."""
    tops = ranking[:top]
    if not tops: return True
    games = [r["wins"] + r["losses"] + r["ties"] for r in tops]
    share = [r["wins"] / g for r, g in zip(tops, games) if g]
    return not share or max(share) < min_wins_share


def golden_labels():
    """Owner-labelled examples: reference manifest (positive vs negative) plus HQ decisions (love/like vs reject). Returns [{'id','label': 1|0,'source'}]. Nothing is invented."""
    out = []
    man = ROOT / "knowledge" / "references" / "manifest.json"
    if man.exists():
        for r in json.loads(man.read_text()):
            if r.get("polarity") in ("positive", "negative"):
                out.append({"id": r["file"], "label": 1 if r["polarity"] == "positive" else 0, "source": "reference"})
    for p in sorted((ROOT / "editions").glob("*/reviews/decisions.jsonl")):
        last = {}
        for l in p.read_text().splitlines():
            try: r = json.loads(l); last[r["target"]] = r
            except (ValueError, KeyError): pass
        for t, r in last.items():
            if r["verdict"] in ("love", "like", "approve"): out.append({"id": f"{p.parent.parent.name}:{t}", "label": 1, "source": "hq"})
            elif r["verdict"] == "reject": out.append({"id": f"{p.parent.parent.name}:{t}", "label": 0, "source": "hq"})
    return out


def golden_agreement(judge, labels, max_pairs=60, seed=0):
    """Share of (positive, negative) pairs where the judge consistently prefers the owner's positive. Ties/inconsistent verdicts are reported separately, not counted as wins."""
    pos = [l["id"] for l in labels if l["label"] == 1]; neg = [l["id"] for l in labels if l["label"] == 0]
    pairs = [(p, n) for p in pos for n in neg]; random.Random(seed).shuffle(pairs); pairs = pairs[:max_pairs]
    right = wrong = undecided = 0
    for p, n in pairs:
        w, _ = compare(judge, p, n)
        if w is None: undecided += 1
        elif w == p: right += 1
        else: wrong += 1
    decided = right + wrong
    return {"pairs": len(pairs), "agree": right, "disagree": wrong, "undecided": undecided,
            "agreement": round(right / decided, 3) if decided else None, "decided_share": round(decided / len(pairs), 3) if pairs else None}


def planted_defects(judge, good, bad):
    """Known-good vs known-bad items (e.g. garbled lettering, extra limbs). The judge must consistently prefer good: returns the share caught."""
    caught = sum(1 for g, b in zip(good, bad) if compare(judge, g, b)[0] == g)
    return {"caught": caught, "of": min(len(good), len(bad))}

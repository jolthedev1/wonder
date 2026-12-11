"""Performance intelligence: PREDICTIONS and OBSERVATIONS are separate append-only ledgers and are never mixed.
A prediction is a recorded hypothesis (tier + reasons + which judges said so); an AI critic liking an asset is NOT evidence that it will perform.
Calibration compares predicted tiers to observed outcomes and refuses to draw conclusions from tiny samples. Guardrail: brand fit is a separate field, engagement never overrides it."""
import json, math, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PRED = ROOT / "performance" / "predictions.jsonl"
OBS = ROOT / "performance" / "observations.jsonl"
TIERS = {"A": 3, "B": 2, "C": 1}
MIN_N = 12


def _append(p, row):
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "a") as f: f.write(json.dumps({**row, "ts": row.get("ts", time.time())}) + "\n")


def _rows(p):
    out = []
    if p.exists():
        for l in p.read_text().splitlines():
            try: out.append(json.loads(l))
            except ValueError: pass
    return out


def predict(asset_id, tier, reasons, judges=(), brand_fit=None, edition=None):
    if tier not in TIERS: raise ValueError("tier must be A, B or C")
    _append(PRED, {"asset": asset_id, "tier": tier, "reasons": reasons, "judges": list(judges), "brand_fit": brand_fit, "edition": edition})


def observe(asset_id, metrics, source, window_days=None):
    """metrics: e.g. {'reach':..,'saves':..,'shares':..,'plays':..,'avg_watch_s':..,'orders':..,'revenue':..}. source: 'instagram_insights' | 'shopify' | 'manual'."""
    _append(OBS, {"asset": asset_id, "metrics": metrics, "source": source, "window_days": window_days})


def _rate(m, num, den):
    n, d = m.get(num), m.get(den)
    return n / d if isinstance(n, (int, float)) and isinstance(d, (int, float)) and d > 0 else None


def spearman(xs, ys):
    def ranks(v):
        order = sorted(range(len(v)), key=lambda i: v[i]); r = [0.0] * len(v); i = 0
        while i < len(v):
            j = i
            while j + 1 < len(v) and v[order[j + 1]] == v[order[i]]: j += 1
            for k in range(i, j + 1): r[order[k]] = (i + j) / 2 + 1
            i = j + 1
        return r
    a, b = ranks(xs), ranks(ys); n = len(a); ma, mb = sum(a) / n, sum(b) / n
    cov = sum((x - ma) * (y - mb) for x, y in zip(a, b)); va = math.sqrt(sum((x - ma) ** 2 for x in a)); vb = math.sqrt(sum((y - mb) ** 2 for y in b))
    return cov / (va * vb) if va and vb else None


def calibration(num="saves", den="reach", pred=None, obs=None):
    """Predicted tier vs observed rate (num/den) per asset. Returns n, Spearman, mean observed rate by tier, and an honest verdict."""
    P = {r["asset"]: r for r in (pred if pred is not None else _rows(PRED))}
    O = {}
    for r in (obs if obs is not None else _rows(OBS)):
        rate = _rate(r["metrics"], num, den)
        if rate is not None: O[r["asset"]] = rate
    both = [a for a in P if a in O]
    by = {}
    for a in both: by.setdefault(P[a]["tier"], []).append(O[a])
    rho = spearman([TIERS[P[a]["tier"]] for a in both], [O[a] for a in both]) if len(both) >= 3 else None
    verdict = f"insufficient data (n={len(both)} < {MIN_N}): no claim about predictive value" if len(both) < MIN_N else \
        ("predictions carry signal" if (rho or 0) > 0.3 else "no evidence the predictions carry signal: do not rely on them")
    return {"n": len(both), "metric": f"{num}/{den}", "spearman": None if rho is None else round(rho, 3), "mean_by_tier": {t: round(sum(v) / len(v), 4) for t, v in by.items()}, "verdict": verdict,
            "guardrail": "Engagement is one input. Never promote or reject work on engagement alone; brand fit and long-term equity are judged separately."}

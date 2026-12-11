"""Model routing by (medium, tier). Preference order comes from knowledge/routing.json; models with a poor MEASURED record in the ledger (failure rate) are demoted; a producer family can be excluded
so that a restyle/edit pass uses a different family (breaks the house style). No per-edition bake-offs: reliability accrues passively from production."""
import json
from pathlib import Path
from . import llm

ROUTES = Path(__file__).resolve().parent.parent / "knowledge" / "routing.json"


def routes(): return json.loads(ROUTES.read_text())


def reliability(model, min_calls=8):
    rows = [r for r in llm.ledger_rows() if r.get("model") == model and r.get("kind") in ("image", "video", "audio")]
    if len(rows) < min_calls: return None
    return sum(1 for r in rows if r.get("failed")) / len(rows)


def pick(medium, tier="draft", avoid_family=None, exclude=()):
    R = routes(); order = (R["media"].get(medium, {}).get(tier)) or R["default"][tier]
    order = [m for m in order if m not in exclude and (not avoid_family or m.split("/")[0] != avoid_family)] or [m for m in R["default"][tier] if m not in exclude]
    ok = [m for m in order if (reliability(m) or 0) < 0.3]
    return (ok or order)[0]

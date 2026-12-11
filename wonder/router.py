"""Model routing by (medium, tier). Preference order comes from knowledge/routing.json; models with a poor MEASURED record in the ledger (failure rate) are demoted; a producer family can be excluded
so that a restyle/edit pass uses a different family (breaks the house style). No per-edition bake-offs: reliability accrues passively from production."""
import json
from pathlib import Path
from . import llm

ROUTES = Path(__file__).resolve().parent.parent / "knowledge" / "routing.json"


def routes(): return json.loads(ROUTES.read_text())


def reliability(model, min_calls=8):
    """Share of a model's media calls that failed for MODEL reasons. Provider 4xx refusals (no credit, auth, a malformed request) are account or request problems, not
    model unreliability, so they never demote a model (a credit outage once demoted every model that happened to be called during it)."""
    acct = ("ProviderRejected", "OutOfCredits", "BudgetExceeded")
    rows = [r for r in llm.ledger_rows() if r.get("model") == model and r.get("kind") in ("image", "video", "audio") and not (r.get("failed") and r.get("error") in acct)]
    if len(rows) < min_calls: return None
    return sum(1 for r in rows if r.get("failed")) / len(rows)


SYN = {"kodachrome": "analogue", "slide": "analogue", "film": "analogue", "color": "colour", "embroidered": "embroidery", "stitched": "embroidery", "claymation": "clay", "stop-motion": "puppet", "oil": "painting", "watercolour": "painting", "tempera": "painting", "fresco": "painting"}


def _match(medium, media):
    """Art directors write free-form media ('1950s Kodachrome travel photograph'); match the routing key sharing the most meaningful word stems (exact key first; ties go to the
    earlier key, so a bare 'photograph' lands on the general analogue colour route), else none."""
    if medium in media: return medium
    import re
    stem = lambda t: {x[:5] for x in re.findall(r"[a-z-]{4,}", t.lower()) if x not in ("with", "style", "image", "illustration")}
    raw = str(medium).lower(); w = stem(raw + " " + " ".join(v for k, v in SYN.items() if k in raw))
    keys = list(media); best = max(keys, key=lambda k: (len(w & stem(k)), -keys.index(k)), default=None)
    return best if best and w & stem(best) else None


def pick(medium, tier="draft", avoid_family=None, exclude=()):
    R = routes(); key = _match(medium, R["media"]); order = (R["media"].get(key, {}).get(tier) if key else None) or R["default"][tier]
    order = [m for m in order if m not in exclude and (not avoid_family or m.split("/")[0] != avoid_family)] or [m for m in R["default"][tier] if m not in exclude]
    ok = [m for m in order if (reliability(m) or 0) < 0.3]
    return (ok or order)[0]

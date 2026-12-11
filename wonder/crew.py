"""The crew: every specialist is a row in knowledge/crew.json (model, effort, refs, contract) + a prompt in knowledge/roles/<role>.md.
call(role, task, ...) runs ONE capped model call with that role's prompt, brand/taste context and reference images, then checks the output contract.
Specialisation is tuned in the registry (swap a model, change reference counts); a role's spend is visible via report()."""
import json
from pathlib import Path
from . import agents, llm

ROOT = Path(__file__).resolve().parent.parent
REG = ROOT / "knowledge" / "crew.json"


def registry():
    return {k: v for k, v in json.loads(REG.read_text()).items() if not k.startswith("_")}


def model_for(role, avoid_family=None):
    """The role's registered model, unless its family equals avoid_family (a critic must not share a family with the producer): then the first pool model of another family."""
    c = registry()[role]; m = c["model"]
    if avoid_family and m.split("/")[0] == avoid_family:
        pool = json.loads(REG.read_text()).get("_pool", {}).get("vision" if c["refs"][0] + c["refs"][1] >= 0 else "text", [])
        m = next((x for x in pool if x.split("/")[0] != avoid_family), m)
    return m


def call(role, task, *, images=(), edition=None, extra="", out=True, raw=False, avoid_family=None, model=None):
    c = registry()[role]
    text = agents.ask(role, task, model or model_for(role, avoid_family), images=images, discipline=role, est_cost=c["est"], edition=edition, json_mode=out,
                      max_tokens=c["max_tokens"], effort=c["effort"], extra_context=extra, refs=c["refs"][0] + c["refs"][1] > 0,
                      k_pos=c["refs"][0], k_neg=c["refs"][1])
    if raw or not out:
        return text
    data = agents.parse_json(text)
    missing = [k for k in c["outputs"] if not (isinstance(data, dict) and k in data)]
    if missing:
        raise ValueError(f"{role}: output missing {missing}")
    return data


def report(stage=None):
    """Spend and call count per role from the ledger (discipline == role name for crew calls)."""
    by = {}
    for r in llm.ledger_rows(stage):
        d = by.setdefault(r.get("discipline", "?"), {"usd": 0.0, "calls": 0})
        d["usd"] += float(r.get("cost") or 0); d["calls"] += 1
    return {k: {"usd": round(v["usd"], 4), "calls": v["calls"]} for k, v in sorted(by.items(), key=lambda kv: -kv[1]["usd"])}

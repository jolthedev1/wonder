"""Executive creative direction: resource allocation, the intervention decision table, and (below, in gates) the go / revise / reject-all decisions.
Defaults here are INITIAL ECONOMIC DEFAULTS, not creative laws: the ECD (a model call informed by potential and evidence) may widen or narrow them per assignment,
always inside the remaining budget."""
import json
from dataclasses import dataclass, field, asdict


@dataclass
class Allowance:
    drafts: int = 3
    finals: int = 1
    interventions: int = 2
    redraws: int = 1                 # fresh briefs after REPLACE-IDEA
    critic_ratio: float = 0.4        # full-critic spend may not exceed this share of the asset's generation spend (+ small floor)
    compare_orders: int = 2
    finalists: int = 2
    rationale: str = "default economic allowance"
    def asdict(self): return asdict(self)


POTENTIAL = {   # ECD-declared potential -> allowance. Hero/lead pieces and high-potential ideas earn more exploration; ordinary slots less; weak ideas none.
    "high": dict(drafts=4, interventions=3, redraws=2, critic_ratio=0.55, finalists=3),
    "normal": dict(),
    "low": dict(drafts=2, interventions=1, redraws=0, critic_ratio=0.3, finalists=1),
}


def allocate(potential="normal", remaining_usd=None, est_attempt_usd=0.05, reason=""):
    """Allowance for an assignment: by declared potential, then clipped so even the draft pass fits in what is left (never silently plan what cannot be paid for)."""
    a = Allowance(**{**POTENTIAL.get(potential, {}), "rationale": f"{potential} potential. {reason}".strip()})
    if remaining_usd is not None:
        while a.drafts > 1 and a.drafts * est_attempt_usd * 1.5 > remaining_usd: a.drafts -= 1; a.rationale += " (drafts reduced to fit remaining budget)"
        if remaining_usd < est_attempt_usd * 2: a.interventions = 0; a.redraws = 0
    return a


# diagnosis class -> ordered intervention kinds. Kinds the discipline cannot execute escalate to the ECD instead of being faked.
LADDER = {
    "mechanical": ["deterministic"],
    "local": ["edit", "redraw"],
    "composition": ["layout", "recrop", "redraw"],
    "style-mismatch": ["restyle", "refs", "medium"],
    "comprehension": ["simplify", "redraw"],
    "anatomy": ["reframe", "edit"],
    "cliche": ["replace_idea"],
    "generic": ["replace_idea"],
    "ai-look": ["recipe", "medium"],
}


def choose_intervention(diagnosis, tried=(), supported=None):
    """First untried rung for the MOST SEVERE diagnosed defect. Returns {'kind','why'} or {'kind':'escalate_ecd'}. `supported` limits to what the discipline can execute."""
    defects = sorted(diagnosis.get("defects") or [], key=lambda d: 0 if d.get("severity") == "major" else 1)
    for d in defects:
        for kind in LADDER.get(d.get("cls"), ["refs", "medium", "model"]):
            if kind in tried: continue
            if supported is None or kind in supported:
                return {"kind": kind, "why": f"{d.get('cls')} defect: {d.get('where', '')}", "defect": d}
    return {"kind": "escalate_ecd", "why": "no untried supported intervention for the diagnosis"}


# ---------------------------------------------------------------- gates (model calls by the ECD role, evidence in, decision out; every decision is recorded by the engine)
def _ecd(task, edition, images=(), avoid_family=None):
    from . import crew
    return crew.call("ecd", task, images=list(images), edition=edition, avoid_family=avoid_family)


def gate0(premises, edition, judge=None, keep=8, rounds=2, pool=16):
    """Concept selection. Tournament (cheap, different-family judge, single order, 'neither' allowed) orders the pool; the ECD then chooses with the ranking AS EVIDENCE and may select none or ask for another round."""
    from . import judgment
    ranked = premises
    if judge and len(premises) > 2:
        import random
        sample = premises if len(premises) <= pool else random.Random(1).sample(premises, pool)     # bounded tournament cost
        rk = judgment.swiss([{"id": p["id"], "text": f"{p['stranger']} | image: {p.get('image', '')} | transformation: {p.get('transformation', '')}"} for p in sample], judge, rounds=rounds, keyf=lambda x: x["id"], orders=1)
        order = [r["item"]["id"] for r in sorted(rk["ranking"] if isinstance(rk, dict) else rk, key=lambda r: -r["wins"])]
        ranked = sorted(premises, key=lambda p: order.index(p["id"]) if p["id"] in order else 500)
    text = "\n".join(f"{p['id']} [{p.get('method')}]: {p['stranger']} | image: {p.get('image', '')} | transformation: {p.get('transformation', '')}" for p in ranked[:max(keep * 3, 24)])
    d = _ecd("Gate 0: concept selection. Premises are listed best-ranked first by an independent tournament (evidence, not a verdict). Choose at most %d to develop, or NONE if none is genuinely good enough "
             "(Wonder: extraordinary imagination with complete seriousness; charming, beautiful, broadly appealing, sophisticated, never quiet conceptual art). Judge the proposition: could it carry 8-16 compelling pieces and desirable apparel? "
             "Preserve distinctive unconventional ideas the tournament may have undervalued. Before deciding, argue the strongest case that a stranger would scroll past each finalist, then weigh it. Return JSON {\"decision\": \"go|more|reject_all\", \"selected\": [ids], \"potential\": {id: \"high|normal|low\"}, \"why\": \"\", \"new_lenses\": \"if more\"}\n\n" % keep + text, edition)
    d["selected"] = [i for i in d.get("selected", []) if any(p["id"] == i for p in premises)][:keep]
    if d.get("decision") == "go" and not d["selected"]: d["decision"] = "reject_all"
    return d


def gate1(world, edition):
    """Assess the WHOLE proposition before any image money: premise, depth, 8-16 pieces, appeal, apparel potential, barrier. May reject or ask for revision."""
    d = _ecd("Gate 1: world assessment. Judge the whole proposition (premise strength, internal logic, emotional and aesthetic identity, interesting subjects/places/activities/objects, editorial narratives, "
             "visual opportunities across photography/illustration/cinematic, apparel opportunities, Chapter Barrier idea). Do not develop a mediocre idea merely because it can support twelve posts. "
             "Return JSON {\"decision\": \"go|revise|reject\", \"why\": \"\", \"revise\": \"what to change if revise\", \"potential\": {\"hero\": \"high|normal|low\", \"stills\": \"normal\", \"apparel\": \"normal\", \"film\": \"normal\"}}\n\n" + json.dumps(world)[:6000], edition)
    return d


def gate2(world, identities, sheet, edition):
    """Art direction: pick the interpretation (or reject all). The ECD sees the cheap mood frames."""
    d = _ecd("Gate 2: art direction. You see a contact sheet of cheap mood frames for each of three distinct visual identities for this world (rows A, B, C in order). Pick the one with the most beauty, character and range, "
             "or reject all if none is good enough. Return JSON {\"decision\": \"go|reject\", \"pick\": 0, \"why\": \"\"} (pick = index 0-2).\n\n" + json.dumps(world.get("name")) + "\n" + json.dumps([i.get("name", "") for i in identities]), edition, images=[sheet])
    return d


def gate4(report, edition):
    """Edition decision with the blind magazine test and department reviews as evidence."""
    return _ecd("Gate 4: edition decision. Evidence: magazine test, department reviews, costs, items held or incomplete. Decide ready | revise | not_ready. For revise give targeted commissions "
                "[{\"asset\": id, \"note\": what to change}] (at most 3). First argue the three strongest reasons a stranger would scroll past this edition, name another publication it resembles, and say which items you would pay for. Never call an edition ready with weak or incomplete lead pieces. Return JSON {\"decision\": \"ready|revise|not_ready\", \"commissions\": [], \"why\": \"\"}\n\n" + json.dumps(report)[:14000], edition)

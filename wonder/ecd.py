"""Executive creative direction: resource allocation, the intervention decision table, and (below, in gates) the go / revise / reject-all decisions.
Defaults here are INITIAL ECONOMIC DEFAULTS, not creative laws: the ECD (a model call informed by potential and evidence) may widen or narrow them per assignment,
always inside the remaining budget."""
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

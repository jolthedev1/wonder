"""The production loop: ONE generic routine every discipline reuses. A discipline is a `Craft` (an ordinary class of 30-120 lines) that knows how to MAKE candidates,
FIX a diagnosed defect with the interventions it really supports, and run its deterministic QC. Everything judgment-related is shared.

  brief -> N drafts -> deterministic QC -> cheap blind read of all -> idea verdict on finalists (KEEP / REPLACE / KILL + level + evidence + PROTECT)
        -> KILL: slot dropped | REPLACE: fresh brief (allowed redraws) | KEEP: accept if the bar is met, else bounded interventions, each compared HOLISTICALLY with the incumbent
        -> keep the best; every attempt stays in the version history.

Outcomes: accepted (bar met) | held (competent or weak: NOT accepted; the ECD decides, with the reason recorded) | killed | incomplete (budget exhausted or unrecoverable failure).
Running out of money can never silently approve lower-quality work: it yields `incomplete`, which the Review Pack shows as unfinished."""
from dataclasses import dataclass
from . import ecd, llm


class BudgetExhausted(Exception):
    pass


class Budget:
    """HARD edition cap enforced by the engine (the guard's stage cap sits above it as the owner's limit). Counts measured + estimated cost + failed-call exposure."""
    def __init__(self, edition, cap_usd):
        self.edition, self.cap = edition, float(cap_usd)

    def spent(self): return llm.spent_upper(edition=self.edition)
    def remaining(self): return round(self.cap - self.spent(), 6)

    def check(self, worst, what=""):
        if self.remaining() < worst:
            raise BudgetExhausted(f"edition cap ${self.cap:.2f}: ${self.spent():.3f} spent, ${worst:.3f} needed for {what or 'next call'}")


class Craft:
    """Interface for a discipline. Override make() (required) and whichever of fix/rebrief/det_qc the discipline really supports."""
    name = "craft"; kind = "still"; ext = ".png"
    family = None            # model family of the producer (critics are routed to a different family)
    supported = set()        # intervention kinds fix() can really execute
    est_attempt = 0.05       # worst-case $ of one make()
    bar = ("strong", "exceptional")

    def make(self, brief, i, ctx):          # -> {"path", "model", "tool", "cost", "estimated", "notes"}
        raise NotImplementedError
    def fix(self, kind, cand, brief, diagnosis, ctx): return None
    def rebrief(self, brief, verdict, ctx): return None
    def det_qc(self, cand): return []       # -> [{"cls","where","severity": minor|major|fatal}]
    def preview(self, cand): return cand["path"]    # what critics look at (an image path; for film a contact frame)


def _rank(level): return ("weak", "competent", "strong", "exceptional").index(level)


def refine(store, aid, craft, budget, allowance=None, crit=None):
    from . import critique
    crit = crit or critique
    a = store.asset(aid); brief = a["brief"]; allowance = allowance or ecd.Allowance()
    ctx = {"store": store, "aid": aid, "budget": budget, "allowance": allowance, "tried": []}
    out = {"asset": aid, "state": "incomplete", "level": None, "reason": "", "interventions": [], "redraws": 0}
    fam = craft.family
    with llm.tag(edition=budget.edition, department=a.get("department") or craft.name, asset=aid):
        try:
            redraws = 0
            while True:
                pool = []
                for i in range(allowance.drafts):
                    budget.check(craft.est_attempt, f"{aid} draft {i + 1}")
                    c = craft.make(brief, i, ctx)
                    v = store.add_version(aid, src=c["path"], ext=craft.ext, model=c.get("model", ""), tool=c.get("tool", ""), cost=c.get("cost", 0), estimated=c.get("estimated", False),
                                          notes=c.get("notes", ""), provenance={"phase": "draft", "i": i, **({"meta": c["meta"]} if c.get("meta") else {})})
                    c.update(n=v["n"], defects=craft.det_qc(c)); pool.append(c)
                alive = [c for c in pool if not any(d.get("severity") == "fatal" for d in c["defects"])] or pool
                for c in alive:
                    budget.check(0.02, "blind read"); c["blind"] = crit.blind_read(craft.preview(c), edition=budget.edition, avoid_family=fam)
                alive.sort(key=lambda c: crit.blind_rank_key(c["blind"]), reverse=True)
                finalists = alive[:allowance.finalists]
                for c in finalists:
                    if _critic_over_ratio(aid, allowance): c["verdict"] = None; continue
                    budget.check(0.05, "idea verdict"); c["verdict"] = crit.idea_verdict([craft.preview(c)], craft.name, edition=budget.edition, avoid_family=fam)
                    store.decide(f"{aid}@v{c['n']}", "verdict", c["verdict"].get("recommend", ""), idea=c["verdict"]["idea"], level=c["verdict"]["level"], by="critic")
                judged = [c for c in finalists if c.get("verdict")]
                if not judged:
                    return _end(store, aid, out, "held", None, "critic budget ratio reached before any verdict: unverified, not accepted", finalists[0] if finalists else None)
                judged.sort(key=lambda c: (c["verdict"]["idea"] == "KEEP", _rank(c["verdict"]["level"])), reverse=True)
                best = judged[0]
                if len(judged) > 1 and best["verdict"]["idea"] == judged[1]["verdict"]["idea"] and best["verdict"]["level"] == judged[1]["verdict"]["level"]:
                    budget.check(0.05, "finalist compare")
                    w = crit.compare(craft.preview(best), craft.preview(judged[1]), discipline=craft.name, edition=budget.edition, avoid_family=fam, orders=allowance.compare_orders)
                    if w == "b": best = judged[1]
                    store.decide(f"{aid}@v{best['n']}", "finalist_compare", f"holistic pairwise: {w}", by="critic")
                v = best["verdict"]
                if v["idea"] == "KILL":
                    store.add_version(aid, notes="idea judged KILL: " + v.get("recommend", ""))
                    return _end(store, aid, out, "killed", v["level"], v.get("recommend", "slot dropped"), best, head=False)
                if v["idea"] == "REPLACE" and all(c["verdict"]["idea"] == "REPLACE" for c in judged):
                    if redraws < allowance.redraws:
                        nb = craft.rebrief(brief, v, ctx)
                        if nb:
                            redraws += 1; out["redraws"] = redraws; brief = nb; store.put_asset(aid, a["kind"], brief, a["parents"], a.get("soft_parents", ()), department=a.get("department"))
                            store.decide(aid, "replace_idea", v.get("recommend", ""), by="ecd"); continue
                    store.set_head(aid, best["n"], "best available; idea judged generic", by="system")
                    return _end(store, aid, out, "held", v["level"], "idea judged REPLACE and no redraw available; ECD to decide", best)
                break
            store.set_head(aid, best["n"], f"best finalist ({v['level']})", by="system")
            inc = best
            tried = ctx["tried"]
            while not _meets_bar(inc["verdict"], craft) and len(tried) < allowance.interventions:
                ch = ecd.choose_intervention(inc["verdict"], tried, craft.supported)
                if ch["kind"] == "escalate_ecd": out["escalate"] = ch["why"]; break
                tried.append(ch["kind"]); budget.check(craft.est_attempt + 0.1, f"intervention {ch['kind']}")
                new = craft.fix(ch["kind"], inc, brief, inc["verdict"], ctx)
                if not new: continue
                nv = store.add_version(aid, src=new["path"], ext=craft.ext, model=new.get("model", ""), tool=new.get("tool", ""), cost=new.get("cost", 0), estimated=new.get("estimated", False),
                                       notes=f"intervention {ch['kind']}: {ch['why']}", provenance={"phase": "intervention", "kind": ch["kind"], "from": inc["n"], **({"meta": new["meta"]} if new.get("meta") else {})})
                new.update(n=nv["n"], defects=craft.det_qc(new)); out["interventions"].append(ch["kind"])
                budget.check(0.1, "compare")
                w = crit.compare(craft.preview(new), craft.preview(inc), discipline=craft.name, protect=inc["verdict"].get("protect", ()), focus=ch["why"], edition=budget.edition, avoid_family=fam, orders=allowance.compare_orders)
                store.decide(f"{aid}@v{new['n']}", "compare_vs_head", f"holistic compare after {ch['kind']}: {'new wins' if w == 'a' else 'tie' if w == 'tie' else 'previous wins'}", by="critic")
                if w == "a":
                    budget.check(0.05, "re-verdict"); new["verdict"] = crit.idea_verdict([craft.preview(new)], craft.name, edition=budget.edition, avoid_family=fam)
                    store.set_head(aid, new["n"], f"{ch['kind']} improved the work holistically", by="system"); inc = new
            if _meets_bar(inc["verdict"], craft):
                return _end(store, aid, out, "accepted", inc["verdict"]["level"], "bar met: " + "; ".join(inc["verdict"].get("evidence", [])[:2]), inc)
            return _end(store, aid, out, "held", inc["verdict"]["level"], f"{inc['verdict']['level']} after bounded refinement: not accepted; ECD decides (accept, replan or drop)", inc)
        except BudgetExhausted as e:
            store.decide(aid, "budget_exhausted", str(e), by="system")
            store.set_status(aid, "incomplete", f"budget exhausted: {e}")
            out.update(state="incomplete", reason=f"budget exhausted: {e}"); return out


def _meets_bar(v, craft):
    return v["level"] in craft.bar and v["idea"] == "KEEP" and not any(d.get("severity") == "major" for d in v.get("defects", []))


def _critic_over_ratio(aid, allowance):
    k = llm.spent_kinds(asset=aid)
    gen = sum(k.get(x, 0.0) for x in ("image", "video", "audio"))
    floor = 0.5 if gen == 0 else 0.04          # deterministic crafts (type, mockups) have no generation spend: the critic still gets a fixed allowance
    return k.get("chat", 0.0) > allowance.critic_ratio * gen + floor


def _end(store, aid, out, state, level, reason, cand, head=True):
    status = {"accepted": "accepted", "held": "held", "killed": "killed", "incomplete": "incomplete"}[state]
    store.set_status(aid, status, reason)
    out.update(state=state, level=level, reason=reason, head=store.asset(aid)["head"]); return out

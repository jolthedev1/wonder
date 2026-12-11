"""Creative origination: structured but flexible exploration across model families and METHODS. The seed deck is one prompt among several, not a cage: methods also include free origination
from the model's own territories, conceptual blending, association chains and research-informed premises. Cheap text, many ideas. Selection happens in ecd.gate0 (tournament + the ECD)."""
import concurrent.futures as cf, json, random, re
from . import agents, crew, mosaic, seeds, taste
from .build import BudgetExhausted

FAMILIES = ["openai/gpt-6.2-sol", "moonshotai/kimi-k3.1-pro", "anthropic/claude-fable-5.2", "google/gemini-4-neon"]
SHAPE = ('Return JSON {"premises":[{"stranger": "ONE sentence a stranger understands instantly", "image": "the single image they would see", "transformation": "the ONE extraordinary change to the familiar", '
         '"emerges": ["6 things that arise from it"], "appeal": "why a broad audience would love it", "cast_hook": "who the audience would fall for", "first_frame": "the picture that earns the follow", "p": 0.05}]}')
METHODS = {
    "lens": "For each tuple below, propose {n} DISTINCT edition premises from the less obvious tail (probability under 0.10 each). The anchor must stay recognisable. {shape}\n\n{tuples}",
    "free": "Ignore any deck. From your own knowledge of the human world (trades, rituals, places, institutions, hobbies, sciences, crafts, sports, cuisines, transport) pick {n} territories nobody picks and propose one edition premise in each: familiar things, one extraordinary transformation, played completely straight. {shape}",
    "blend": "Take two unrelated familiar worlds and blend them into ONE coherent premise where the rules of each still operate: do this {n} times with different pairs, avoiding mash-ups that are merely visual puns. {shape}",
    "association": "Start from a mundane object and follow a chain of 5 associations (material, function, history, place, person) to an unexpected but inevitable-feeling edition premise. Do this {n} times from different starting objects. {shape}",
    "lottery": "Below are random PROVOCATIONS drawn by code within bounds (each a premise form and an emotional register, sometimes a period, setting, subject or activity). Use them as starting points: combine, reinterpret or reject them, and fill what is open from your own imagination. Propose {n} premises across them that differ in subject, world, register and period; do not force any formula. {shape}\n\n{draws}",
    "research": "Using the vocabulary below (real specifics from a territory), propose {n} edition premises that could only come from knowing this territory deeply: a real practice, taken one step further. {shape}\n\n{pack}",
}
ANTI = ("The best-loved Wonder ideas are a familiar ritual made extraordinary and played completely straight; do not copy their subjects. The test: a stranger smiles at the one-line premise and wants to see the next picture. "
        "If your first idea is the obvious one (an animal doing a job, an astronaut doing chores), discard it and find the second. Range widely across worlds, registers (funny, tender, grand, mysterious, serene) and periods: no single formula. "
        "Aim for extraordinary imagination, charm, beauty and broad appeal, presented with complete seriousness. ")


def generate(edition, budget, seed=7, plan=None, log=print):
    """plan: [(model, method, n)] default = 3 families x methods. Returns premises [{id, stranger, image, transformation, emerges, method, by}]. Failures of one cell never stop the others."""
    plan = plan or [(FAMILIES[i % len(FAMILIES)], m, 5) for i, m in enumerate(["lottery", "free", "blend", "association", "lens", "free", "lottery", "association"])]
    while plan and budget.remaining() < 0.12 * len(plan): plan = plan[:-1]      # parallel cells cannot each pass a stale check: afford the whole plan up front
    if not plan: raise BudgetExhausted("no budget for origination")
    tuples = seeds.draw(8, seed=seed); recent = taste_recent()
    def cell(args):
        k, (model, method, n) = args
        try:
            budget.check(0.12, f"origination {method}")
            body = METHODS[method].format(n=n, shape=SHAPE, tuples="\n".join(f"T{i}: anchor='{t['anchor']}'; transform='{t['transform']}'; register='{t['register']}'" for i, t in enumerate(tuples[k % 4::4][:3])), pack="(no pack; use your own knowledge)", draws=json.dumps(mosaic.premise_draws(n + 1, seed=seed * 31 + k)))
            task = ANTI + ("Premises already used recently (do not repeat their territory): " + "; ".join(recent) + ". " if recent else "") + body
            text = agents.ask("director", task, model, est_cost=0.09, edition=edition, json_mode=True, max_tokens=8000, k_pos=4, k_neg=3)
            out = agents.parse_json(text)["premises"]
            return [{**x, "method": method, "by": model.split("/")[0]} for x in out if isinstance(x, dict) and x.get("stranger")]
        except BudgetExhausted: raise
        except Exception as e:
            log("origination cell failed", method, str(e)[:120]); return []
    def safe(a):
        try: return cell(a)
        except BudgetExhausted: log("origination cell skipped: budget"); return []        # keep the other cells' paid results
    with cf.ThreadPoolExecutor(3) as ex: res = list(ex.map(safe, enumerate(plan)))
    ps = [x for r in res for x in r]; random.Random(seed).shuffle(ps)
    ps = dedupe(ps)
    for i, p in enumerate(ps, 1): p["id"] = f"P{i:03d}"
    return ps


def taste_recent():
    f = seeds.USED
    return json.loads(f.read_text())[-12:] if f.exists() else []


def _words(s): return set(re.findall(r"[a-z]{4,}", s.lower()))


def dedupe(ps, thresh=0.6):
    keep = []
    for p in ps:
        w = _words(p["stranger"] + " " + p.get("image", ""))
        if not any(len(w & k) / max(1, len(w | k)) >= thresh for k in (_words(q["stranger"] + " " + q.get("image", "")) for q in keep)): keep.append(p)
    return keep

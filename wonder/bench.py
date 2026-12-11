"""Text-first ideation benchmark (plumbing only; no creative content is written here).
Arms (methods) x models, each given the SAME Wonder context (+ reference images where the model sees images) and assignment. All ideas are pooled, ANONYMISED and sampled by CODE
(no critic filters anything), shown to the owner in HQ as targets 'idea:I###', and revealed afterwards: which models/methods the owner's marks favour.
Files: bench/ideation/roster.json (models), key.json (secret mapping, never served), results.jsonl (raw), editions/ideation-bench/edition.json (anonymous pool)."""
import json, random, time, concurrent.futures as cf
from pathlib import Path
from . import agents, seeds, research, hq, taste, llm

ROOT = Path(__file__).resolve().parent.parent
B = ROOT / "bench" / "ideation"
ED = ROOT / "editions" / "ideation-bench"
ARMS = ["unrestricted", "lens", "research", "blend", "association"]


def lenses():
    return json.loads((ROOT / "knowledge" / "seeds" / "lenses.json").read_text())["lenses"]


def assignment(arm, n, rng, data=None):
    """Return (task_text, meta) for one arm. Code draws the inputs; the model does the imagining."""
    d = data or seeds.load()
    fmt = f'Return JSON {{"ideas":[{{"premise":..., "image":..., "route":"what lens/frame/association produced it"}}]}} with exactly {n} ideas.'
    if arm == "unrestricted":
        return f"Originate {n} extraordinary Wonder edition premises. No method is imposed: use your own judgment and range. {fmt}", {}
    if arm == "lens":
        L = lenses(); keys = rng.sample(list(L), 3)
        ls = "; ".join(f"{k} ({L[k]})" for k in keys)
        return (f"Originate {n} extraordinary Wonder edition premises through these creative lenses (use one per idea, combine them, or name and use a new lens of your own that you think works better): {ls}. {fmt}"), {"lenses": keys}
    if arm == "research":
        dom = rng.choice(list(d["anchors"])); anchor = rng.choice(d["anchors"][dom])
        src = research.wikipedia_extract(anchor)
        return (f"Territory: {anchor}. Real reference material (public, with URLs) follows. Use true, specific details from it to find something extraordinary and unexpected inside or beside this territory, then originate {n} Wonder edition premises. {fmt}\n\n" + research.render(src)), {"anchor": anchor}
    if arm == "blend":
        a, b = rng.sample(list(d["anchors"]), 2)
        x, y = rng.choice(d["anchors"][a]), rng.choice(d["anchors"][b])
        return (f"Conceptual blending: take '{x}' and '{y}'. Find a STRUCTURAL frame they genuinely share (a rule, rhythm, role, ritual or space), not a mash-up of surfaces, and build {n} Wonder edition premises where that shared frame is the idea. {fmt}"), {"anchors": [x, y]}
    if arm == "association":
        dom = rng.choice(list(d["anchors"])); anchor = rng.choice(d["anchors"][dom])
        return (f"Creative association: start from '{anchor}'. Chain outward through five associations by feeling, structure or sensation (not by category), then take the furthest point that is still instantly recognisable and originate {n} Wonder edition premises from where the chain ends up. {fmt}"), {"anchor": anchor}
    raise ValueError(arm)


def run_cell(model, arm, n=6, seed=0, edition="ideation-bench", est=0.03, vision=False):
    rng = random.Random(f"{model}|{arm}|{seed}")
    task, meta = assignment(arm, n, rng)
    refs = taste.visual_refs("ideator", None, 3, 2) if vision else []
    try:
        text = agents.ask("ideator", task, model, discipline=f"ideation:{arm}", est_cost=est, edition=edition, json_mode=True, max_tokens=6000,
                          refs=vision, k_pos=3, k_neg=2)
        ideas = agents.parse_json(text)["ideas"]
    except llm.Truncated as t:  # the money was spent: keep whatever complete ideas the partial reply holds
        text = t.text; ideas = agents.salvage_json_list(text, "ideas")
        if not ideas: raise
    return {"model": model, "arm": arm, "meta": meta, "task": task, "context": {"visual_refs": vision, "ref_captions": [c for _, c in refs], "text_context_chars": len(taste.context("ideator"))},
            "raw_reply": text, "ideas": [i for i in ideas if isinstance(i, dict) and i.get("premise")][:n], "ts": time.time()}


def run(arms=ARMS, per_cell=5, seed=0, workers=4):
    roster = json.loads((B / "roster.json").read_text())["models"]
    B.mkdir(parents=True, exist_ok=True)
    done = {(r["model"], r["arm"]) for r in _results()}
    jobs = [(m, a) for a in arms for m in roster if (m["id"], a) not in done]  # arm-major: if the cap stops us, whole arms are complete

    def one(j):
        m, a = j
        try:
            r = run_cell(m["id"], a, per_cell, seed, est=m.get("est", 0.03), vision=m.get("vision", False))
            with open(B / "results.jsonl", "a") as f: f.write(json.dumps(r) + "\n")
            return len(r["ideas"])
        except Exception as e:
            print("cell failed", m["id"], a, str(e)[:160]); return 0
    with cf.ThreadPoolExecutor(workers) as ex:
        return sum(ex.map(one, jobs))


def _results():
    p = B / "results.jsonl"
    return [json.loads(l) for l in p.read_text().splitlines() if l.strip()] if p.exists() else []


def build_pool(per_cell_shown=3, seed=1):
    """Code samples per_cell_shown ideas per (model, arm) cell at random (NO critic), anonymises, writes the secret key and the owner-facing edition."""
    rng = random.Random(seed); items, key = [], {}
    for r in _results():
        pick = r["ideas"][:]; rng.shuffle(pick)
        for i in pick[:per_cell_shown]:
            items.append({"premise": i["premise"], "image": i.get("image", ""), "_m": r["model"], "_a": r["arm"]})
    rng.shuffle(items)
    pool = []
    for n, it in enumerate(items, 1):
        iid = f"I{n:03d}"; key[iid] = {"model": it.pop("_m"), "arm": it.pop("_a")}; pool.append({"id": iid, **it})
    (B / "key.json").write_text(json.dumps(key, indent=1))
    ED.mkdir(parents=True, exist_ok=True)
    (ED / "edition.json").write_text(json.dumps({"schema": 2, "kind": "ideas", "id": "ideation-bench", "title": "Ideation benchmark: anonymous premises",
        "status": "Anonymous and unfiltered: no critic has seen these. Mark each: Approve = excites me, Request change = something here, Reject = no. Models and methods are hidden until you finish.", "ideas": pool}, indent=1))
    return len(pool)


MARKS = ("love", "like", "potential", "reject")


def cell_costs():
    """Exact per (model, arm) cost from the ledger (one call per cell)."""
    out = {}
    for r in llm.ledger_rows("ideation"):
        d = r.get("discipline", "")
        if d.startswith("ideation:"):
            k = (r["model"], d.split(":", 1)[1]); out[k] = out.get(k, 0.0) + float(r.get("cost") or 0)
    return out


def reveal(eid="ideation-bench"):
    """Join the owner's marks to the hidden key. Per model, per method, per model x method, and vision-vs-text-only groups, with cost per Love/Like.
    Reading guide: models with reference images and text-only models differ in input, so compare within each group first."""
    key = json.loads((B / "key.json").read_text()); st = hq.state(eid)["decisions"]
    roster = {m["id"]: m for m in json.loads((B / "roster.json").read_text())["models"]}
    cost = cell_costs(); results = _results()
    shown = {}
    for k in key.values(): shown[(k["model"], k["arm"])] = shown.get((k["model"], k["arm"]), 0) + 1
    def blank(): return {m: 0 for m in MARKS} | {"n": 0, "usd": 0.0}
    by_m, by_a, by_c, by_g = {}, {}, {}, {}
    for iid, v in st.items():
        k = key.get(iid.split(":", 1)[-1])
        if not k or v["verdict"] not in MARKS: continue
        grp = "with reference images" if roster.get(k["model"], {}).get("vision") else "text-only"
        for tab, name in ((by_m, k["model"]), (by_a, k["arm"]), (by_c, f"{k['model']} | {k['arm']}"), (by_g, grp)):
            c = tab.setdefault(name, blank()); c[v["verdict"]] += 1; c["n"] += 1
    for name, c in by_m.items(): c["usd"] = round(sum(u for (m, a), u in cost.items() if m == name), 4)
    for name, c in by_a.items(): c["usd"] = round(sum(u for (m, a), u in cost.items() if a == name), 4)
    for tab in (by_m, by_a):
        for c in tab.values():
            good = c["love"] + c["like"]; c["love_like_rate"] = round(good / c["n"], 2) if c["n"] else None
            c["usd_per_love_or_like"] = round(c["usd"] / good, 4) if good else None
    return {"by_model": by_m, "by_method": by_a, "by_model_and_method": by_c, "by_input_group": by_g,
            "generated": sum(len(r["ideas"]) for r in results), "shown": len(key), "total_usd": round(sum(cost.values()), 4)}

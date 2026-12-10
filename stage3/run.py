"""Stage 3 (PROPOSED, NOT AUTHORISED): the editorial-world funnel. Any paid call needs "stage3" in authorized.json (owner authorisation in chat).
    python stage3/run.py --through bibles     # 3a: text only (premises -> editor -> research -> world bibles + storyboards)  ~$0.40
    python stage3/run.py --through visuals    # 3b: adds hero + range scenes + Barrier thumbnail, blind read, premise-free critic  ~+$0.45 (run only after the owner has seen 3a)

Method (knowledge/research/creative-methodology.md, critique-methodology.md):
  0 seeds      CODE draws (anchor, transform, register, persona) tuples, distinct domains: diversity is built into the inputs
  1 premises   three model families (different tuples each) give 5 verbalised-sampling premises per tuple: one stranger-sentence, the image, the one transformation
  2 editor     different-family, text-only, premises WITHOUT rationale: Stranger test, frame, emergence, depth; shortlist <= 3 (may be none)
  3 research   free public Wikipedia extracts (URL + licence recorded) compressed to a vocabulary pack for each survivor
  4 bible      world builder: bible + 12 beats, one per code-assigned shot-grid cell, plus an honest thinness verdict
  --- stop here for 3a: owner reads the storyboards ---
  5 visuals    art director briefs; cheap images for hero, 2 range scenes, Barrier thumbnail; free code checks
  6 blind      cheap vision model sees ONLY the hero; a text call grades its read against the premise (code gate: partial/none = cut)
  7 critic     premise-free taste critic on the heroes; then an editorial-depth pass on survivors. Verdicts are show_owner|cut; a quota forces cuts.
Plumbing only: no creative content is written in this file. State cached under editions/stage3-worlds/state; the output is a Review Pack."""
import os, sys, json, math, random, concurrent.futures as cf
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault("WONDER_STAGE", "stage3")  # the cap comes from authorized.json only
from wonder import llm, agents, crew, seeds, checks, research

EDID = "stage3-worlds"
ED = ROOT / "editions" / EDID
ST, A = ED / "state", ED / "assets"
DIRECTOR_FAMILIES = ["openai/gpt-6.2-sol", "moonshotai/kimi-k3.1-pro", "anthropic/claude-fable-5.2"]
IMG = "meta/muse-image"
NOTEXT = " Technical rule: no lettering, words, numbers, logos or watermarks anywhere in the image."


def jload(n, default=None):
    p = ST / f"{n}.json"
    return json.loads(p.read_text()) if p.exists() else default


def jsave(n, o):
    ST.mkdir(parents=True, exist_ok=True); (ST / f"{n}.json").write_text(json.dumps(o, indent=1))


def cuts_required(n):
    """Owner asked for genuine judgment, not reflexive negativity: no forced quota. The critic may cut any or all."""
    return 0


def comprehension_gate(grade):
    return grade in ("full", "partial")  # only "none" is cut; partial may be deliberate mystery and is shown to the owner with the flag


def premises():
    if (p := jload("premises")):
        return p
    tuples = seeds.draw(9, seed=int(os.environ.get("WONDER_SEED", "7")))
    jsave("tuples", tuples)
    groups = [tuples[i::3] for i in range(3)]  # each family gets different tuples first (avoids hivemind on identical input)

    def one(args):
        model, group = args
        lines = "\n".join(f"T{i}: anchor='{t['anchor']}' (domain {t['domain']}); transform='{t['transform']}'; register='{t['register']}'; voice='{t['persona']}'" for i, t in enumerate(group))
        task = ("For each tuple below, propose 5 DISTINCT edition premises, sampled from the less obvious tail (give each a probability under 0.10 that you would produce it). Each premise: "
                "'stranger' = ONE sentence a stranger understands instantly; 'image' = the single image they would see; 'transformation' = the ONE extraordinary change to the familiar anchor; "
                "'emerges' = 6 things that arise from the premise that were in neither the anchor nor the transform. The anchor must stay recognisable; do not mash unrelated things together. "
                'Return JSON {"premises":[{"tuple": "T0", "stranger":..., "image":..., "transformation":..., "emerges":[...], "p": 0.05}]}\n\n' + lines)
        try:
            text = agents.ask("director", task, model, discipline="premises", est_cost=0.09, edition=EDID, json_mode=True, max_tokens=12000, k_pos=5, k_neg=4)
            out = agents.parse_json(text)["premises"]
            for x in out:
                try: x["_tuple"] = group[int(str(x.get("tuple", "T0"))[1:])]
                except (ValueError, IndexError): x["_tuple"] = None
                x["_by"] = model.split("/")[0]
            return out
        except Exception as e:
            print("director failed", model, str(e)[:200]); return []
    with cf.ThreadPoolExecutor(3) as ex:
        res = list(ex.map(one, zip(DIRECTOR_FAMILIES, groups)))
    ps = [x for r in res for x in r]
    random.Random(5).shuffle(ps)
    for i, x in enumerate(ps, 1):
        x["id"] = f"P{i:02d}"
    jsave("premises", ps)
    seeds.mark_used(tuples)
    return ps


def editor(ps):
    if (e := jload("editor")):
        return e
    text = "\n".join(f"{p['id']}: {p['stranger']} | image: {p['image']} | transformation: {p['transformation']}" for p in ps)  # NO rationale, no emerges, no author
    task = ("You are shown anonymous premises (one sentence, the single image, the transformation). For each you consider, apply in order: STRANGER (restate in your own words what a stranger would see and what the familiar anchor is; "
            "say if it needs a caption), FRAME (which rules of the anchor still operate), EMERGENCE (list 6 things this world would naturally contain; are they varied or the same joke?), DEPTH (could it carry 12 different pieces and a film?). "
            "You need only write the full tests for the strongest 12, then shortlist AT MOST 3 for development; choose fewer, or none, if they are not good enough. "
            'Return JSON {"selected":[ids], "restated":{id: your restatement of what the stranger sees}, "notes":{id: 2 sentences}, "batch":"is the pool varied and strong enough? what registers dominate?"}\n\n' + text)
    e = crew.call("editor", task, edition=EDID)
    jsave("editor", e)
    return e


def research_pack(p):
    n = f"research_{p['id']}"
    if (r := jload(n)):
        return r
    anchor = (p.get("_tuple") or {}).get("anchor", p["stranger"])
    srcs = research.wikipedia_extract(anchor)
    task = (f"Territory: {anchor}. Premise: {p['stranger']}. Below are public reference extracts (with URLs). Compress them into a vocabulary pack: terms, roles, equipment, rituals, places, textures, visual traditions, true surprising details. "
            "Mark anything not supported by the extracts or your solid knowledge as 'unsure'. " + 'Return JSON {"territory":..., "specifics":{"terms":[],"roles":[],"objects":[],"rituals":[],"places":[],"visual_traditions":[],"details":[]}}\n\n' + research.render(srcs))
    r = crew.call("researcher", task, edition=EDID)
    r["sources"] = [{"url": s["url"], "licence": s["licence"]} for s in srcs]
    jsave(n, r)
    return r


def bible(p, rp):
    n = f"bible_{p['id']}"
    if (b := jload(n)):
        return b
    cells = seeds.cells(12, seed=hash(p["id"]) % 1000)
    task = (f"Build this world.\nPremise: {p['stranger']}\nThe single image: {p['image']}\nThe transformation: {p['transformation']}\nTuple: {json.dumps(p.get('_tuple'))}\nVocabulary pack: {json.dumps(rp['specifics'])}\n\n"
            f"Plan exactly 12 editorial pieces, one per cell, each a specific moment (not a category): {json.dumps(cells)}. Not every piece shows the transformation. "
            'Return JSON {"bible":{"name":..., "premise":..., "familiar":..., "extraordinary":..., "cast":[...], "places":[...], "rituals":[...], "objects":[...], "sounds":[...], "palette_and_light":..., "tone":..., "commercial_identity":...}, '
            '"beats":[12 one-line pieces, in cell order], "thin":"honest verdict: is this world rich enough for 8-16 varied pieces? what is repetitive?", "apparel_hints":[4-6 candidate products with different garment/graphic strategies, not the hero image reduced], "barrier":"vintage-poster idea"}')
    b = crew.call("world_builder", task, edition=EDID)
    b["cells"] = cells
    jsave(n, b)
    return b


def visuals(p, b):
    n = f"vis_{p['id']}"
    if (v := jload(n)):
        return v
    task = ("Pick the 2 most varied beats to realise as range scenes and write image prompts. Every prompt must show the situation legibly at a glance (who is doing what, to what), be concrete and complete, "
            "and avoid needing hands, pouring or thin lines to cross objects. " 'Return JSON {"hero_prompt":..., "scenes":[{"beat":..., "prompt":...}], "barrier_prompt":"wide vintage-poster illustration"}\n\n' + json.dumps({"bible": b["bible"], "beats": b["beats"], "image": p["image"]}))
    v = crew.call("art_director", task, edition=EDID)
    v["img"] = {}
    for kind, prompt, ar in [("hero", v["hero_prompt"], "4:5")] + [(f"scene{i}", s["prompt"], "4:5") for i, s in enumerate(v["scenes"][:2], 1)] + [("barrier", v["barrier_prompt"], "21:9")]:
        f = A / f"{p['id']}_{kind}"
        have = list(A.glob(f"{p['id']}_{kind}.*"))
        try:
            v["img"][kind] = str((have[0] if have else Path(llm.image(IMG, prompt + NOTEXT, f, discipline=f"image_{kind}", est_cost=0.012, edition=EDID, aspect_ratio=ar)["path"])).relative_to(ED))
        except Exception as ex:
            print("image failed", p["id"], kind, str(ex)[:160]); v["img"][kind] = None
    paths = [ED / x for x in v["img"].values() if x]
    v["checks"] = checks.batch_report(paths) if paths else {}
    jsave(n, v)
    return v


def blind(p, v):
    n = f"blind_{p['id']}"
    if (r := jload(n)):
        return r
    if not v["img"].get("hero"):
        return {"description": "", "grade": "none"}
    r = crew.call("blind_reader", "Look at the image and respond. " 'Return JSON {"description": 2-3 sentences, "first_notice":..., "unclear":..., "want_more": true|false, "legibility": 1-5}', images=[ED / v["img"]["hero"]], edition=EDID)
    g = crew.call("comprehension_grader", f"Intended premise: {p['stranger']}\nThe single intended image: {p['image']}\nWhat an unprimed viewer said: {r['description']} (unclear: {r.get('unclear')})\n\n"
                  'Grade whether the viewer understood the situation: "full" (the core situation and the familiar anchor are understood), "partial" (some but the point is missed or confused), "none". Return JSON {"grade":"full|partial|none","why":...}', edition=EDID)
    r.update(g)
    jsave(n, r)
    return r


def critic(ps, vis, bl):
    """Pass 1: premise-free, heroes only (<= 3 images per call). Pass 2: editorial depth on survivors with the bible."""
    if (c := jload("critic")):
        return c
    alive = [p for p in ps if comprehension_gate(bl[p["id"]].get("grade"))]
    cut_gate = [p["id"] for p in ps if p not in alive]
    out = {"cut_by_comprehension_gate": cut_gate, "taste": None, "depth": None, "show_owner": []}
    if alive:
        order = alive[:]; random.Random(3).shuffle(order)
        imgs = [ED / vis[p["id"]]["img"]["hero"] for p in order]
        k = cuts_required(len(order))
        t = crew.call("critic", f"You see {len(order)} anonymous hero images, in order A.. (A = first). You have NOT been told what any is meant to be: judge only what you see. For each: what is going on, is it beautiful/charming/compelling, "
                      f"would a broad audience want to see more of this world, is it Wonder (extraordinary imagination, completely serious), is anything confusing. Cut (verdict cut) only what is genuinely not good enough; keep what is genuinely good, and say plainly when you are unsure. You may cut all or none. "
                      'Return JSON {"worlds":{"A":{"assessment":..., "verdict":"show_owner|cut"}}, "batch":"is this whole direction right for Wonder? say plainly if not", "reject_direction": true|false}', images=imgs, edition=EDID, extra="")
        letters = {chr(65 + i): p["id"] for i, p in enumerate(order)}
        out["taste"] = {"letters": letters, **t}
        keep = [letters[l] for l, v in t["worlds"].items() if l in letters and v.get("verdict") == "show_owner"]
        if t.get("reject_direction"): keep = []
        if len(order) >= 2 and len(keep) > len(order) - k: keep = keep[:len(order) - k]  # enforce the quota in code
        out["show_owner"] = keep
    jsave("critic", out)
    return out


def build(ps, ed_notes, rps, bibles, vis, bl, crit, selected):
    rows = llm.ledger_rows(os.environ["WONDER_STAGE"]); by = {}
    for r in rows:
        by[r["discipline"]] = by.get(r["discipline"], 0) + float(r.get("cost") or 0)
    worlds = []
    for p in ps:
        if p["id"] in bibles:
            b = bibles[p["id"]]
            worlds.append({"id": p["id"], "name": b["bible"].get("name", p["id"]), "premise": b["bible"].get("premise", p["stranger"]), "familiar": b["bible"].get("familiar", ""),
                           "extraordinary": b["bible"].get("extraordinary", ""), "inhabitants": ", ".join(map(str, b["bible"].get("cast", []))), "environments": b["bible"].get("places", []),
                           "rituals": b["bible"].get("rituals", []), "objects": b["bible"].get("objects", []), "beats": b["beats"], "thin": b.get("thin", ""),
                           "apparel": [a if isinstance(a, dict) else {"category": "", "idea": str(a)} for a in b.get("apparel_hints", [])], "barrier": b.get("barrier", "")})
    ed = {"schema": 2, "kind": "worlds", "id": EDID, "title": "Stage 3: editorial worlds", "worlds": worlds, "selected": selected, "editor": ed_notes, "visuals": vis,
          "blind": bl, "critic": {"batch": ((crit or {}).get("taste") or {}).get("batch", ""), "worlds": {}}, "premise_count": len(ps),
          "costs": {"total_usd": round(sum(by.values()), 4), "by_discipline": {k: round(v, 4) for k, v in by.items()}, "cap_usd": llm.authorized_caps().get(os.environ["WONDER_STAGE"], 0)}}
    (ED / "edition.json").write_text(json.dumps(ed, indent=1))
    return ed


def main():
    through = sys.argv[sys.argv.index("--through") + 1] if "--through" in sys.argv else "bibles"
    if llm.authorized_caps().get(os.environ["WONDER_STAGE"], 0) <= 0:
        sys.exit(f"Stage '{os.environ['WONDER_STAGE']}' is not authorised in authorized.json. Owner authorisation required; nothing was run.")
    A.mkdir(parents=True, exist_ok=True)
    ps = premises()
    e = editor(ps)
    sel = [p for p in ps if p["id"] in e.get("selected", [])][:3]
    print("premises", len(ps), "selected", [p["id"] for p in sel], "spent", round(llm.spent(os.environ["WONDER_STAGE"]), 3))
    rps = {p["id"]: research_pack(p) for p in sel}
    bibles = {p["id"]: bible(p, rps[p["id"]]) for p in sel}
    vis = bl = crit = {}
    if through == "visuals":
        vis = {p["id"]: visuals(p, bibles[p["id"]]) for p in sel}
        bl = {p["id"]: blind(p, vis[p["id"]]) for p in sel}
        crit = critic(sel, vis, bl) if sel else {}
    ed = build(ps, e, rps, bibles, vis, bl, crit, [p["id"] for p in sel])
    print("TOTAL", ed["costs"]); print(crew.report(os.environ["WONDER_STAGE"]))


if __name__ == "__main__":
    main()

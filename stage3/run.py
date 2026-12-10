"""Stage 3 (PROPOSED, NOT AUTHORISED): the editorial-world funnel. Needs "stage3" in authorized.json (owner authorisation in chat) to run any paid call.
Run: python stage3/run.py        (refuses with a clear message until authorised)

  worlds    - two economical directors each commission editorial worlds: premise, familiar + extraordinary, who/where/rituals/objects, 12 varied beats, 4 independent apparel directions, Barrier idea
  gate      - deterministic depth check in code (beat count, repetition, apparel variety): free, flags only, never rejects
  editor    - one cross-family text-only editor judges comprehension, depth, cohesion, appeal, apparel variety; picks up to 3 worlds, may pick none
  visuals   - survivors only: the art director chooses the 3 most varied beats; hero + 3 range scenes + a Barrier thumbnail on cheap image models
  blind     - a cheap vision model sees ONLY the hero image and says what is happening (comprehension test, before any premise is read)
  critic    - one cross-family critic sees images + blind descriptions + premises, judges the 10 dimensions, may reject everything
Plumbing only; no creative content is written in this file. State cached under editions/stage3-worlds/state; output is a Review Pack."""
import os, sys, json, re, concurrent.futures as cf
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault("WONDER_STAGE", "stage3")  # the cap comes from authorized.json only
from wonder import llm, agents

EDID = "stage3-worlds"
ED = ROOT / "editions" / EDID
ST, A = ED / "state", ED / "assets"
DIRECTORS = ["openai/gpt-6.2-sol", "moonshotai/kimi-k3.1-pro"]
EDITOR = "google/gemini-4-neon"
ART = "openai/gpt-6.2-sol"
BLIND = "openai/gpt-6.2-sol"
CRITIC = "google/gemini-4-neon"   # cross-family from the GPT/Kimi producers; cheaper than Claude, sees images
IMG = "meta/muse-image"
NOTEXT = " Technical rule: no lettering, words, numbers, logos or watermarks anywhere in the image."


def jload(n, default=None):
    p = ST / f"{n}.json"
    return json.loads(p.read_text()) if p.exists() else default


def jsave(n, o):
    ST.mkdir(parents=True, exist_ok=True); (ST / f"{n}.json").write_text(json.dumps(o, indent=1))


def depth_gate(w):
    """Free, deterministic flags about a world brief. Informs the editor; never rejects."""
    flags = []
    beats = [b for b in w.get("beats", []) if isinstance(b, str)]
    if len(beats) < 8:
        flags.append(f"only {len(beats)} beats")
    toks = [set(re.findall(r"[a-z]{4,}", b.lower())) for b in beats]
    rep = sum(1 for i in range(len(toks)) for j in range(i + 1, len(toks)) if toks[i] and toks[j] and len(toks[i] & toks[j]) / len(toks[i] | toks[j]) > 0.5)
    if rep >= 3:
        flags.append(f"{rep} near-duplicate beat pairs (possible repetition of one idea)")
    cats = [a.get("category") for a in w.get("apparel", []) if isinstance(a, dict)]
    if len(set(cats)) < min(3, len(cats)):
        flags.append("apparel categories not varied")
    decs = {a.get("decoration") for a in w.get("apparel", []) if isinstance(a, dict)}
    if len(decs) < 2 and len(cats) >= 3:
        flags.append("apparel decoration methods not varied")
    return flags


WORLD_FORMAT = ('Return JSON {"worlds":[{name, premise (2 sentences), familiar (the recognisable thing a stranger already understands), extraordinary (what transforms it), '
                'inhabitants, environments (list), rituals (list), objects (list), tone, '
                'beats (12 one-line editorial pieces, varied in scale/subject/mood/technique), '
                'apparel (4 objects {category: hat|hoodie|tee|crewneck, idea, decoration, placement, scale, colorway}; genuinely different from each other and not the hero image resized), '
                'barrier (one-line vintage-poster idea)}]}')


def worlds():
    if (w := jload("worlds")):
        return w
    task = "Commission 4 editorial worlds for Wonder, across different territories and moods; each must pass the stranger test. " + WORLD_FORMAT

    def one(m):
        try:
            return agents.parse_json(agents.ask("director", task, m, discipline="worlds", est_cost=0.12, edition=EDID, json_mode=True, max_tokens=14000, k_pos=6, k_neg=4))["worlds"]
        except Exception as e:
            print("director failed", m, str(e)[:200]); return []
    with cf.ThreadPoolExecutor(2) as ex:
        out = list(ex.map(one, DIRECTORS))
    ws = []
    for m, xs in zip(DIRECTORS, out):
        for x in xs:
            x["_by"] = m; ws.append(x)
    for i, x in enumerate(ws, 1):
        x["id"] = f"W{i:02d}"; x["gate"] = depth_gate(x)
    jsave("worlds", ws)
    return ws


def editor(ws):
    if (e := jload("editor")):
        return e
    text = "\n\n".join(f"{w['id']}: {w['name']}. {w['premise']} Familiar: {w['familiar']} Extraordinary: {w['extraordinary']} Inhabitants: {w['inhabitants']} Beats: {' | '.join(w['beats'])} "
                       f"Apparel: {json.dumps(w['apparel'])} Free depth-gate flags: {w['gate'] or 'none'}" for w in ws)
    task = ("Judge these anonymous edition worlds. Choose up to THREE that deserve visual exploration; choose fewer, or none, if they are not good enough. "
            'Return JSON {"selected":[ids], "notes":{id: 2-3 sentence judgment}, "batch":"is the set varied and strong enough?"}\n\n' + text)
    e = agents.parse_json(agents.ask("editor", task, EDITOR, discipline="editor", est_cost=0.15, edition=EDID, json_mode=True, max_tokens=8000, k_pos=4, k_neg=4))
    jsave("editor", e)
    return e


def visuals(w):
    n = f"vis_{w['id']}"
    if (v := jload(n)):
        return v
    task = ("For this world, pick the 3 most varied beats (in scale, subject and mood) to realise as range scenes, and write image prompts. Each prompt must be concrete, show the situation "
            "legibly at a glance (who is doing what), and be complete. Return JSON {hero_prompt, scenes:[{beat, prompt}], barrier_prompt (a wide vintage-poster illustration, no lettering)}.\n\n"
            + json.dumps({k: w[k] for k in ("name", "premise", "familiar", "extraordinary", "inhabitants", "environments", "rituals", "objects", "tone", "beats", "barrier")}))
    v = agents.parse_json(agents.ask("art_director", task, ART, discipline="visual_brief", est_cost=0.06, edition=EDID, json_mode=True, max_tokens=8000, k_pos=3, k_neg=2))
    jobs = [("hero", v["hero_prompt"], "4:5")] + [(f"scene{i}", s["prompt"], "4:5") for i, s in enumerate(v["scenes"][:3], 1)] + [("barrier", v["barrier_prompt"], "21:9")]
    v["img"] = {}
    for kind, prompt, ar in jobs:
        f = A / f"{w['id']}_{kind}"
        have = list(A.glob(f"{w['id']}_{kind}.*")) if A.exists() else []
        try:
            v["img"][kind] = str((have[0] if have else Path(llm.image(IMG, prompt + NOTEXT, f, discipline=f"image_{kind}", est_cost=0.012, edition=EDID, aspect_ratio=ar)["path"])).relative_to(ED))
        except Exception as ex:
            print("image failed", w["id"], kind, str(ex)[:160]); v["img"][kind] = None
    jsave(n, v)
    return v


def blind(w, v):
    n = f"blind_{w['id']}"
    if (b := jload(n)):
        return b
    hero = v["img"].get("hero")
    if not hero:
        return {"description": "no hero image"}
    task = ("You see one image from a magazine feature. You are given no title or caption. In 2-3 sentences say what is going on and what you think the feature is about; then say what is unclear, "
            'and rate 1-5 how instantly understandable the situation is. Return JSON {"description":..., "unclear":..., "legibility": n}')
    b = agents.parse_json(llm.chat(BLIND, "You are an attentive magazine reader.", task, [ED / hero], discipline="blind_read", est_cost=0.03, edition=EDID, json_mode=True, max_tokens=3000))
    jsave(n, b)
    return b


def critic(ws, vis, bl):
    if (c := jload("critic")):
        return c
    imgs, text = [], []
    for w in ws:
        for k in ("hero", "scene1", "scene2", "scene3", "barrier"):
            p = vis[w["id"]]["img"].get(k)
            if p:
                im = __import__("PIL.Image", fromlist=["Image"]).open(ED / p).convert("RGB"); im.thumbnail((800, 800))
                q = ST / "crit" / (Path(p).stem + ".jpg"); q.parent.mkdir(exist_ok=True); im.save(q, quality=85); imgs.append(q)
        text.append(f"{w['id']} images: hero, 3 range scenes, Barrier. Premise: {w['premise']} An unprimed reader saw only the hero and said: {bl[w['id']].get('description')} (legibility {bl[w['id']].get('legibility')}). "
                    f"Apparel directions: {json.dumps(w['apparel'])}. Beats: {' | '.join(w['beats'])}")
    task = ("Judge these edition worlds on the actual images in this order (per world: hero, three range scenes, Barrier), after the reference images. Use the 10 dimensions, keep them separate, "
            'be sparing with praise, and say plainly if none is good enough. Return JSON {"worlds":{id:{"assessment":prose,"verdict":"promote|refine|reinvent|reject"}},"batch":prose,"clears_bar":[ids]}\n\n' + "\n".join(text))
    c = agents.parse_json(agents.ask("critic", task, CRITIC, images=imgs, discipline="critic", est_cost=0.2, edition=EDID, json_mode=True, max_tokens=10000, k_pos=4, k_neg=4))
    jsave("critic", c)
    return c


def main():
    if llm.authorized_caps().get(os.environ["WONDER_STAGE"], 0) <= 0:
        sys.exit(f"Stage '{os.environ['WONDER_STAGE']}' is not authorised in authorized.json. Owner authorisation required; nothing was run.")
    A.mkdir(parents=True, exist_ok=True)
    ws = worlds()
    e = editor(ws)
    sel = [w for w in ws if w["id"] in e.get("selected", [])][:3]
    print("selected", [w["id"] for w in sel], "spent", llm.spent(os.environ["WONDER_STAGE"]))
    vis = {w["id"]: visuals(w) for w in sel}
    bl = {w["id"]: blind(w, vis[w["id"]]) for w in sel}
    c = critic(sel, vis, bl) if sel else {}
    rows = llm.ledger_rows(os.environ["WONDER_STAGE"]); by = {}
    for r in rows:
        by[r["discipline"]] = by.get(r["discipline"], 0) + float(r.get("cost") or 0)
    ed = {"schema": 2, "kind": "worlds", "id": EDID, "title": "Stage 3: editorial worlds", "worlds": ws, "selected": [w["id"] for w in sel], "editor": e, "visuals": vis, "blind": bl, "critic": c,
          "costs": {"total_usd": round(sum(by.values()), 4), "by_discipline": {k: round(v, 4) for k, v in by.items()}, "cap_usd": llm.authorized_caps().get(os.environ["WONDER_STAGE"], 0)}}
    (ED / "edition.json").write_text(json.dumps(ed, indent=1))
    print("TOTAL", ed["costs"])


if __name__ == "__main__":
    main()

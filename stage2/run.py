"""Stage 2: the concept funnel. Authorized cap: $1.50 total (WONDER_STAGE=stage2).  Run: python stage2/run.py [--mock]

  seeds    - three economical directors (different families) each propose seeds, with the owner's reference images
  triage   - a different-family critic picks six genuinely different seeds, may flag sameness or reject seeds
  develop  - one cheap model develops each selected seed into a miniature pitch (premise, art direction, apparel, scenes)
  images   - cheap hero + apparel concept image per pitch (prompts written by the agent, not by this file)
  critics  - two independent families review the actual images; either may reject everything
  reinvent - (optional, budget permitting) replace pitches both critics rejected using triage's reserve seeds
Plumbing only: no creative content is written in this file. State is cached under editions/stage2-pitches/state."""
import os, sys, json, random, concurrent.futures as cf
from pathlib import Path
MOCK = "--mock" in sys.argv
ROOT = Path(__file__).resolve().parent.parent
if MOCK:
    os.environ["WONDER_MOCK"] = "1"; os.environ["WONDER_STAGE"] = "stage2-mock"
else:
    os.environ["WONDER_STAGE"] = "stage2"  # cap comes from authorized.json only
sys.path.insert(0, str(ROOT))
from wonder import llm, agents

EDID = "stage2-mock" if MOCK else "stage2-pitches"
ED = ROOT / "editions" / EDID
ST, A = ED / "state", ED / "assets"
for d in (ST, A):
    d.mkdir(parents=True, exist_ok=True)

DIRECTORS = ["openai/gpt-6.2-sol", "moonshotai/kimi-k3.1-pro", "google/gemini-4-neon"]
TRIAGE = "anthropic/claude-fable-5.2"      # not a director this round -> cross-family
DEVELOPER = "openai/gpt-6.2-sol"
CRITICS = ["google/gemini-4-neon", "anthropic/claude-fable-5.2"]
HERO_MODEL, PRODUCT_MODEL = "meta/muse-image", "black-forest-labs/flux-3-1-image"
NOTEXT = " Technical rule: no lettering, words, numbers, logos or watermarks anywhere in the image."


def jload(n, default=None):
    p = ST / f"{n}.json"
    return json.loads(p.read_text()) if p.exists() else default


def jsave(n, o):
    (ST / f"{n}.json").write_text(json.dumps(o, indent=1))


def spent():
    return llm.spent(os.environ["WONDER_STAGE"])


def seeds():
    if (s := jload("seeds")):
        return s
    task = ("Propose 8 seeds for possible Wonder editions. A seed is a title, a premise (2 sentences), and one line on why it would stop a scroll "
            "and what kind of apparel it suggests. Range genuinely widely across subjects, worlds, emotional registers, palettes and tones; "
            "the whole set must not feel like variations on one mood. Return JSON: {\"seeds\":[{\"title\":..., \"premise\":..., \"hook\":...}]}")

    def one(m):
        try:
            r = agents.parse_json(agents.ask("director", task, m, discipline="seed", est_cost=0.12, edition=EDID, json_mode=True,
                                             max_tokens=12000, k_pos=6, k_neg=2))
            return [x for x in r["seeds"]]
        except Exception as e:
            print("director failed", m, e); return []
    with cf.ThreadPoolExecutor(3) as ex:
        out = list(ex.map(one, DIRECTORS))
    pool = [dict(x, _by=m) for m, xs in zip(DIRECTORS, out) for x in xs]
    random.Random(7).shuffle(pool)
    for i, x in enumerate(pool, 1):
        x["id"] = f"S{i:02d}"
    jsave("seeds", pool)
    return pool


def triage(pool):
    if (t := jload("triage")):
        return t
    listing = "\n".join(f"{x['id']}: {x['title']}. {x['premise']} Hook: {x['hook']}" for x in pool)
    task = (f"Below are {len(pool)} anonymous seeds from several directors. Choose the SIX most exciting for Wonder, and together they must be genuinely "
            "different from each other (subject, world, emotional register, palette, tone, storytelling). Say plainly if the pool is too similar or weak, and if fewer than six "
            "deserve development. Also name up to 4 reserve seeds. Judge against the brand constitution and reference images, not against taste for quiet conceptual work. "
            "Return JSON: {\"selected\":[ids], \"reserve\":[ids], \"batch_note\":\"prose on diversity and quality of the pool\", \"why\":{id: one line}}\n\n" + listing)
    t = agents.parse_json(agents.ask("critic", task, TRIAGE, discipline="triage", est_cost=0.2, edition=EDID, json_mode=True, max_tokens=10000, k_pos=6, k_neg=2))
    jsave("triage", t)
    return t


DEV_FORMAT = ('Return JSON with keys: title, tagline (one line), premise (2-3 sentences), overview (2-3 sentences of context), art_direction (3-5 sentences: look, light, '
              'palette logic, typography mood), palette (6 hex colours), hero_prompt (a complete image-generation prompt for ONE compelling hero image; concrete, no text), '
              'apparel: {product: hat|hoodie|tee|crewneck, name, rationale, decoration: embroidery|screenprint|other, graphic_description, '
              'product_prompt (a complete image prompt for a photograph of this garment as a finished product showing the design; no text)}, '
              'scenes (3 potential editorial scenes, one line each), motion (a short film idea, 2 sentences), barrier (one-line idea for the 3-panel vintage-poster Chapter Barrier illustration).')


def develop(seed):
    n = f"dev_{seed['id']}"
    if (d := jload(n)):
        return d
    task = (f"Develop this seed into a miniature visual edition pitch. Keep what makes it special and make it more specific, surprising and visually irresistible; "
            f"you may change it if you can improve it.\nSeed {seed['id']}: {seed['title']}. {seed['premise']} Hook: {seed['hook']}\n\n" + DEV_FORMAT)
    d = agents.parse_json(agents.ask("art_director", task, DEVELOPER, discipline="develop", est_cost=0.06, edition=EDID, json_mode=True,
                                     max_tokens=8000, k_pos=4, k_neg=1))
    d["seed"] = seed["id"]
    jsave(n, d)
    return d


def images(d, suffix=""):
    sid = d["seed"] + suffix
    out = {}
    for kind, model, prompt, ar, est, params in [
        ("hero", HERO_MODEL, d["hero_prompt"], "4:5", 0.012, {}),
        ("product", PRODUCT_MODEL, d["apparel"]["product_prompt"], "1:1", 0.016, {"resolution": "1K", "quality": "high"})]:
        f = A / f"{sid}_{kind}"
        have = [p for p in A.glob(f"{sid}_{kind}.*")]
        if have:
            out[kind] = str(have[0].relative_to(ED)); continue
        try:
            r = llm.image(model, prompt + NOTEXT, f, discipline=f"image_{kind}", est_cost=est, edition=EDID, aspect_ratio=ar, **params)
            out[kind] = str(Path(r["path"]).relative_to(ED))
        except Exception as e:
            print("image failed", sid, kind, str(e)[:200]); out[kind] = None
    return out


def small(p, maxedge=900):
    from PIL import Image
    im = Image.open(ED / p).convert("RGB"); im.thumbnail((maxedge, maxedge))
    q = ST / "crit" / (Path(p).stem + ".jpg"); q.parent.mkdir(exist_ok=True); im.save(q, quality=85)
    return q


def critique(pitches, tag, critics=None):
    if (c := jload(f"critics_{tag}")):
        return c
    ims, text = [], []
    for i, p in enumerate(pitches, 1):
        label = f"P{i}"
        text.append(f"{label} (pitch {p['seed']}): hero image then apparel concept image. Premise: {p['premise']} Apparel: {p['apparel']['name']} ({p['apparel']['product']}, {p['apparel']['decoration']}).")
        for k in ("hero", "product"):
            if p["img"].get(k):
                ims.append(small(p["img"][k]))
    task = ("You are shown anonymous miniature edition pitches. The reference images come first, then, for each pitch in order, its hero image followed by its apparel concept image. "
            "Judge the ACTUAL IMAGES (the text is context only). For each pitch write prose across the eight dimensions and give a verdict: promote, refine (say how), reinvent, or reject. "
            "Then say honestly whether the batch as a whole is too similar, whether anything genuinely clears Wonder's bar, and which single pitch (if any) you would develop first. "
            "You may conclude that nothing is good enough. Return JSON: {\"pitches\":{label:{\"assessment\":prose,\"verdict\":...}}, \"batch\":prose, \"clears_bar\":[labels], \"develop_first\":label or null}\n\n" + "\n".join(text))
    out = {}
    for m in (critics or CRITICS):
        try:
            out[m] = agents.parse_json(agents.ask("critic", task, m, images=ims, discipline="critic", est_cost=0.25, edition=EDID, json_mode=True,
                                                  max_tokens=12000, k_pos=5, k_neg=2))
        except Exception as e:
            print("critic failed", m, str(e)[:200])
    jsave(f"critics_{tag}", out)
    return out


def build(pitches, triage_, crit_rounds):
    rows = llm.ledger_rows(os.environ["WONDER_STAGE"])
    by = {}
    for r in rows:
        by[r["discipline"]] = by.get(r["discipline"], 0) + r["cost"]
    ed = {"id": EDID, "kind": "pitches", "title": "Stage 2: six miniature edition pitches", "mock": MOCK,
          "pitches": pitches, "triage": triage_, "critics": crit_rounds,
          "costs": {"total_usd": round(sum(by.values()), 4), "by_discipline": {k: round(v, 4) for k, v in by.items()}, "cap_usd": llm.authorized_caps().get(os.environ["WONDER_STAGE"], 0)},
          "director_of": {x["id"]: x["_by"] for x in jload("seeds", [])}}
    (ED / "edition.json").write_text(json.dumps(ed, indent=1))
    return ed


def main():
    pool = seeds()
    print("seeds:", len(pool), "spent", round(spent(), 3))
    t = triage(pool)
    byid = {x["id"]: x for x in pool}
    sel = [byid[i] for i in t["selected"] if i in byid][:6]
    print("selected", [s["id"] for s in sel], "spent", round(spent(), 3))
    with cf.ThreadPoolExecutor(3) as ex:
        devs = list(ex.map(develop, sel))
    print("developed; spent", round(spent(), 3))
    with cf.ThreadPoolExecutor(4) as ex:
        imgs = list(ex.map(images, devs))
    pitches = [dict(d, img=i) for d, i in zip(devs, imgs)]
    print("images; spent", round(spent(), 3))
    c1 = critique(pitches, "r1")
    rounds = {"round1": c1}
    build(pitches, t, rounds)
    print("critics done; spent", round(spent(), 3))
    # reinvention round: replace pitches that every critic rejected/reinvented, within budget, using triage reserves
    verdicts = {}
    for m, r in c1.items():
        for lab, v in r.get("pitches", {}).items():
            verdicts.setdefault(lab, []).append(str(v.get("verdict", "")).lower())
    weak = [int(l[1:]) - 1 for l, vs in verdicts.items() if vs and all(v in ("reject", "reinvent") for v in vs)]
    reserve = [byid[i] for i in t.get("reserve", []) if i in byid and i not in t["selected"]]
    if weak and reserve and spent() < 0.8 and "--no-reinvent" not in sys.argv:
        repl = reserve[:min(len(weak), 2)]
        with cf.ThreadPoolExecutor(2) as ex:
            nd = list(ex.map(develop, repl))
        with cf.ThreadPoolExecutor(2) as ex:
            ni = list(ex.map(images, nd))
        new = [dict(d, img=i) for d, i in zip(nd, ni)]
        c2 = critique(new, "r2")
        rounds["round2"] = c2
        rounds["replaced"] = {pitches[w]["seed"]: n["seed"] for w, n in zip(weak, new)}
        pitches = pitches + new
        print("reinvention round done; spent", round(spent(), 3))
    ed = build(pitches, t, rounds)
    print("TOTAL", ed["costs"])


def refine():
    """Refinement round: the developer revises each pitch from the critics' actual feedback; new images; one critic re-reviews.
    The prior round is preserved. Runs only inside the authorized cap (reserve() refuses otherwise)."""
    ed = json.loads((ED / "edition.json").read_text())
    c1 = ed["critics"]["round1"]
    new = []
    for i, p in enumerate(ed["pitches"][:6], 1):
        lab = f"P{i}"
        n = f"ref_{p['seed']}"
        r = jload(n)
        if not r:
            batch = "\n".join(f"Batch note from critic {k}: {c.get('batch','')}" for k, c in enumerate(c1.values(), 1))
            fb = batch + "\n\n" + "\n\n".join(f"Critic {k}: {c['pitches'][lab]['verdict']} - {c['pitches'][lab]['assessment']}" for k, c in enumerate(c1.values(), 1) if lab in c.get("pitches", {}))
            task = (f"Here is your pitch and independent critics' feedback on the actual images. Revise the pitch to fix the real problems (image logic, legibility of the joke, "
                    f"apparel richness and individuality) while keeping what works. The critics also flagged batch-level sameness in the apparel; choose the garment category (hat, hoodie, tee or crewneck) and decoration that best suits THIS idea, and make the design independently desirable and distinct from a generic small centred icon. Pitch: {json.dumps({k: p[k] for k in ('title', 'premise', 'art_direction', 'hero_prompt', 'apparel')})}\n\nFeedback:\n{fb}\n\n"
                    "Return JSON: {hero_prompt, apparel:{product,name,rationale,decoration,graphic_description,product_prompt}, changes: one sentence on what you changed and why}")
            r = agents.parse_json(agents.ask("art_director", task, DEVELOPER, discipline="refine", est_cost=0.05, edition=EDID, json_mode=True, max_tokens=6000, k_pos=3, k_neg=1))
            jsave(n, r)
        d2 = dict(p, hero_prompt=r["hero_prompt"], apparel=r["apparel"], changes=r.get("changes", ""))
        d2["img"] = images(d2, "_v2")
        new.append(d2)
    c2 = critique(new, "r2_refine", critics=[CRITICS[0]])
    ed["pitches_v2"] = new
    ed["critics"]["round2_refined"] = c2
    ed["costs"] = build(ed["pitches"], ed["triage"], ed["critics"])["costs"]
    (ED / "edition.json").write_text(json.dumps(ed, indent=1))
    print("REFINED", ed["costs"])


if __name__ == "__main__":
    refine() if "--refine" in sys.argv else main()


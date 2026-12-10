"""Stage 1: model bake-off + director/critic proving ground. Authorized cap: $5 total (WONDER_STAGE=stage1).

Steps (each caches to editions/bakeoff-1/state/*.json, so reruns resume and never repay):
  directors  - 4 model families each pitch concepts from the owner's broad brief
  pick       - blind critics rank all pitches; winning concept + winning director model chosen
  briefs     - the winning director/art-director writes a production prompt per discipline
  images     - candidate models render each discipline
  critics    - two independent critic families blind-rank each discipline's candidates in prose
  build      - assemble editions/bakeoff-1/edition.json for the local viewer
No creative content is written here: this file only defines the disciplines under test and plumbing.
"""
import os, sys, json, random, concurrent.futures as cf
from pathlib import Path
os.environ["WONDER_STAGE"] = "stage1"; os.environ["WONDER_SPEND_CAP_USD"] = "5"
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from PIL import Image
from wonder import llm, agents, models

ED = ROOT / "editions" / "bakeoff-1"
ST = ED / "state"; A = ED / "assets"
for d in (ST, A):
    d.mkdir(parents=True, exist_ok=True)

# The owner's own suggested broad brief (transition brief, section 20).
OWNER_BRIEF = ("Develop an original Wonder edition that makes an ordinary idea feel extraordinary. Create a visually "
               "sophisticated world, genuinely wearable apparel and a compelling editorial experience. Explore freely; "
               "humor is welcome but not obligatory. Do not repeat historical examples. Select techniques, critique the "
               "actual work, and return only the strongest outcomes.")

DIRECTORS = ["anthropic/claude-fable-5.2", "google/gemini-4-neon", "openai/gpt-6.2-sol", "moonshotai/kimi-k3.1-pro"]
CRITICS = ["google/gemini-4-neon", "openai/gpt-6.2-sol"]  # Claude is a director candidate; cheaper critics protect the $5 cap
ALL_IMG = list(models.IMAGE)
# The disciplines under test (owner's list). Capability definitions only; the creative prompts come from the art director.
CATEGORIES = [
    ("apparel_graphic", "Sophisticated print graphic for the chest of a tee or hoodie: graphic-design composition, may include typography; limited colours; isolated on a plain background, no garment.", ALL_IMG),
    ("embroidery_miniature", "Miniature illustration designed to be embroidered on the front of a cap: small, refined, limited thread palette (6 colours or fewer), stitch-scale shapes; isolated on a plain background.", ALL_IMG),
    ("vector_artwork", "Native vector (SVG) apparel artwork: clean flat shapes, limited colours, scalable, print-ready; plain background.", list(models.VECTOR)),
    ("raster_illustration", "Tactile raster illustration (ink, paper grain, print texture) of a scene from the world; editorial or print quality.", ALL_IMG),
    ("editorial_photo", "Cinematic editorial photograph from the world: believable light, material and scale, sophisticated composition.", ALL_IMG),
    ("impossible_environment", "An impossible but photorealistic environment from the world, treated with complete seriousness.", ALL_IMG),
    ("chapter_barrier", "One continuous panoramic vintage-illustrated poster (sporting/travel/championship poster language, tactile paper grain) that will be sliced into three contiguous panels; includes an elegant italic 'Wonder' masthead and edition number/title. Aspect 21:9.", ALL_IMG),
    ("product_visualization", "Beautiful photograph of the hero garment (a cap, hoodie or tee) with the decoration clearly and truthfully visible: studio or lifestyle, desirable.", ALL_IMG),
    ("reference_edit", "Reference-conditioned editing: the provided artwork must be applied onto a garment in a photograph while the artwork itself is preserved exactly (shapes, colours, lettering).", [m for m in ALL_IMG if m != "meta/muse-image"] ),
]


def jload(name, default=None):
    p = ST / f"{name}.json"
    return json.loads(p.read_text()) if p.exists() else default


def jsave(name, obj):
    (ST / f"{name}.json").write_text(json.dumps(obj, indent=2))
    return obj


def budget():
    print(f"[spent ${llm.spent('stage1'):.3f} of $5.00]")


# ---------- 1. directors ----------
def directors():
    out = jload("directors", {})
    task = (OWNER_BRIEF + "\n\nPitch THREE genuinely different concepts for this edition, each from a different creative territory. "
            "Return JSON: {\"concepts\":[{\"title\":..., \"premise\": 3-4 sentences, \"world_and_feeling\":..., "
            "\"apparel_idea\": hero garment + how it is decorated and why it is desirable without the story, "
            "\"editorial_idea\":..., \"why_extraordinary\":...}]}")
    def one(m):
        if m in out: return
        try:
            out[m] = agents.parse_json(agents.ask("director", task, m, discipline="director_pitch", est_cost=0.12, max_tokens=12000))
        except Exception as e:
            out[m] = {"error": str(e)[:300]}
    with cf.ThreadPoolExecutor(4) as ex: list(ex.map(one, DIRECTORS))
    jsave("directors", out); budget()


# ---------- 2. pick ----------
def pick():
    d = jload("directors")
    pitches = [(m, c) for m in DIRECTORS if "concepts" in d.get(m, {}) for c in d[m]["concepts"]]
    random.Random(7).shuffle(pitches)
    labelled = {chr(65 + i): p for i, p in enumerate(pitches)}
    text = "\n\n".join(f"[{k}] {json.dumps(c, indent=1)}" for k, (m, c) in labelled.items())
    task = (f"Brief given to the directors: {OWNER_BRIEF}\n\nBelow are anonymous concept pitches. Judge them for originality, imaginative power, "
            f"aesthetic sophistication, wearable-apparel potential and editorial richness against the brand. Rank your top 3. "
            f"Return JSON: {{\"ranking\":[\"letter\",...top 3], \"prose\": your honest critique of the best and worst, \"any_good_enough\": true/false}}\n\n{text}")
    res = jload("pick", {"labelled": {k: {"model": m, "concept": c} for k, (m, c) in labelled.items()}, "critics": {}})
    for cr in CRITICS:
        if cr not in res["critics"]:
            try: res["critics"][cr] = agents.parse_json(agents.ask("critic", task, cr, discipline="concept_critic", est_cost=0.12, max_tokens=7000))
            except Exception as e: res["critics"][cr] = {"error": str(e)[:300]}
    pts = {}
    for r in res["critics"].values():
        for i, k in enumerate(r.get("ranking", [])[:3]): pts[k] = pts.get(k, 0) + (3 - i)
    res["borda"] = pts
    if pts:
        win = max(pts, key=pts.get)
        res["winner"] = win; res["winner_model"] = res["labelled"][win]["model"]; res["winner_concept"] = res["labelled"][win]["concept"]
    jsave("pick", res); budget()
    print("winner", res.get("winner"), res.get("winner_model"))


# ---------- 3. briefs ----------
def briefs():
    p = jload("pick"); ad = p["winner_model"]
    cats = "\n".join(f"- {n}: {desc}" for n, desc, _ in CATEGORIES if n != "reference_edit")
    task = (f"You are art-directing production for this chosen edition concept:\n{json.dumps(p['winner_concept'], indent=1)}\n\n"
            f"Write one production prompt per discipline below, all inside this one world and palette, as separate pieces that could belong to one edition "
            f"(not copies of each other). The same prompt will be given to several different image models, so it must be self-contained plain-language instructions. "
            f"Return JSON: {{\"palette\":[hex colours], \"art_direction\": 3-5 sentences, \"items\":[{{\"category\":name,\"aspect_ratio\":one of 1:1,4:5,3:4,4:3,3:2,16:9,21:9,\"prompt\":...}}]}}\n\nDisciplines:\n{cats}")
    jsave("briefs", agents.parse_json(agents.ask("art_director", task, ad, discipline="art_direction", est_cost=0.15, max_tokens=8000)))
    budget()


# ---------- 4. images ----------
def _raster(path):
    path = Path(path)
    if path.suffix == ".svg":
        import resvg_py
        png = path.with_suffix(".svg.png")
        png.write_bytes(bytes(resvg_py.svg_to_bytes(svg_path=str(path), width=1024, background="#f4efe4")))
        return png
    return path


def images():
    b = jload("briefs"); items = {i["category"]: i for i in b["items"]}
    res = jload("images", {})
    jobs = []
    for cat, desc, mods in CATEGORIES:
        if cat == "reference_edit": continue
        for m in mods:
            key = f"{cat}|{m}"
            if key not in res: jobs.append((cat, m, key))
    def run(job):
        cat, m, key = job
        it = items[cat]; spec = {**models.IMAGE, **models.VECTOR}[m]
        try:
            params = dict(spec["params"]); params["aspect_ratio"] = it["aspect_ratio"]
            if m.startswith("recraft") and params["aspect_ratio"] in ("21:9", "16:9"): params["aspect_ratio"] = "16:9"
            if m.startswith("krea") and params["aspect_ratio"] == "21:9": params["aspect_ratio"] = "2.35:1"
            r = llm.image(m, it["prompt"], A / f"{cat}__{m.replace('/', '_')}", discipline=cat, est_cost=spec["est"], edition="bakeoff-1", **params)
            return key, {"file": str(Path(r["path"]).relative_to(ED)), "cost": r["cost"], "model": m, "category": cat}
        except Exception as e:
            return key, {"error": str(e)[:300], "model": m, "category": cat}
    with cf.ThreadPoolExecutor(5) as ex:
        for key, v in ex.map(run, jobs): res[key] = v
    jsave("images", res); budget()


def images_edit():
    """Category 9: reference-conditioned edit. Reference = first successful vector artwork (preservation test)."""
    res = jload("images"); b = jload("briefs"); p = jload("pick")
    ref = next((v for k, v in res.items() if k.startswith("vector_artwork") and "file" in v), None)
    if not ref: print("no vector artwork to use as reference"); return
    ref_png = _raster(ED / ref["file"])
    task = (f"Edition concept:\n{json.dumps(p['winner_concept'], indent=1)}\n\nThe attached image is the artwork for a garment. Write one instruction for an image-editing model: "
            f"apply this exact artwork, unchanged, onto a desirable garment in a beautiful photograph consistent with the concept. State what must be preserved exactly. "
            f"Return JSON: {{\"aspect_ratio\": one of 1:1,4:5,3:4,4:3,3:2, \"prompt\": ...}}")
    brief = jload("edit_brief") or jsave("edit_brief", agents.parse_json(agents.ask("art_director", task, p["winner_model"], images=[ref_png], discipline="art_direction", est_cost=0.1, max_tokens=4000)))
    mods = dict((n, m) for n, _, m in CATEGORIES)["reference_edit"]
    def run(m):
        key = f"reference_edit|{m}"
        if key in res: return key, res[key]
        spec = models.IMAGE[m]
        try:
            params = dict(spec["params"]); params["aspect_ratio"] = brief["aspect_ratio"]
            r = llm.image(m, brief["prompt"], A / f"reference_edit__{m.replace('/', '_')}", discipline="reference_edit", est_cost=spec["est"] * 1.3, refs=[ref_png], edition="bakeoff-1", **params)
            return key, {"file": str(Path(r["path"]).relative_to(ED)), "cost": r["cost"], "model": m, "category": "reference_edit"}
        except Exception as e:
            return key, {"error": str(e)[:300], "model": m, "category": "reference_edit"}
    with cf.ThreadPoolExecutor(4) as ex:
        for key, v in ex.map(run, mods): res[key] = v
    res["_reference"] = {"file": ref["file"], "model": ref["model"]}
    jsave("images", res); budget()


# ---------- 5. critics ----------
def _small(path, maxedge=1024):
    src = _raster(path); im = Image.open(src).convert("RGB")
    s = maxedge / max(im.size)
    if s < 1: im = im.resize((round(im.width * s), round(im.height * s)))
    out = Path(str(src) + ".crit.jpg"); im.save(out, quality=88); return out


def critics():
    res = jload("images"); b = jload("briefs"); eb = jload("edit_brief", {}); cr = jload("critique", {})
    prompts = {i["category"]: i["prompt"] for i in b["items"]}; prompts["reference_edit"] = eb.get("prompt", "")
    for cat, desc, _ in CATEGORIES:
        cands = [v for k, v in res.items() if k.startswith(cat + "|") and "file" in v]
        if len(cands) < 2 or cat in cr and len(cr[cat]["critics"]) == len(CRITICS): continue
        order = cands[:]; random.Random(cat).shuffle(order)
        labels = {chr(65 + i): v for i, v in enumerate(order)}
        imgs = [_small(ED / v["file"]) for v in labels.values()]
        extra = [_small(ED / res["_reference"]["file"])] if cat == "reference_edit" and "_reference" in res else []
        task = (f"Discipline under test: {desc}\n\nProduction prompt that every candidate was given:\n{prompts[cat]}\n\n"
                f"{'The FIRST image is the reference artwork that had to be preserved; the next ones are candidates. ' if extra else ''}"
                f"The candidates are labelled in order {', '.join(labels)}. Compare them as an experienced art director would, from the images themselves. "
                f"Return JSON: {{\"ranking\":[best..worst letters], \"none_good_enough\": true/false, \"per_candidate\":{{letter: short specific critique}}, \"summary\": 2-4 sentences}}")
        cr.setdefault(cat, {"labels": {k: v["model"] for k, v in labels.items()}, "critics": {}})
        for c in CRITICS:
            if c in cr[cat]["critics"]: continue
            try: cr[cat]["critics"][c] = agents.parse_json(agents.ask("critic", task, c, images=extra + imgs, discipline="image_critic", est_cost=0.12, edition="bakeoff-1", max_tokens=7000))
            except Exception as e: cr[cat]["critics"][c] = {"error": str(e)[:300]}
        jsave("critique", cr)
    budget()


# ---------- 6. build ----------
def build():
    p = jload("pick"); b = jload("briefs"); res = jload("images"); cr = jload("critique", {}); eb = jload("edit_brief", {})
    ed = {"id": "bakeoff-1", "title": "Stage 1: model and creative-reasoning bake-off", "bakeoff": True, "created": __import__("datetime").datetime.now().isoformat(timespec="seconds"),
          "premise": p.get("winner_concept", {}).get("premise", ""), "overview": f"Winning concept ({p.get('winner_concept', {}).get('title', '')}) was pitched by a model that the critics ranked first; all outputs below are EXPERIMENTAL, not commercially cleared.",
          "art_direction": {"text": b.get("art_direction", ""), "palette": b.get("palette", [])},
          "pitches": {k: v for k, v in p.get("labelled", {}).items()}, "pitch_critics": p.get("critics", {}), "borda": p.get("borda", {}), "winner": p.get("winner"),
          "categories": [], "costs": {"total_usd": llm.spent("stage1")}, "mock": False}
    by = {}
    for r in llm.ledger_rows("stage1"): by[r["discipline"]] = round(by.get(r["discipline"], 0) + r["cost"], 4)
    ed["costs"]["by_discipline"] = by
    for cat, desc, _ in CATEGORIES:
        c = cr.get(cat)
        cands = [v for k, v in res.items() if k.startswith(cat + "|")]
        prompt = (eb.get("prompt") if cat == "reference_edit" else next((i["prompt"] for i in b["items"] if i["category"] == cat), ""))
        entry = {"name": cat, "definition": desc, "prompt": prompt, "candidates": [], "critics": (c or {}).get("critics", {}), "labels": (c or {}).get("labels", {})}
        inv = {v: k for k, v in (c or {}).get("labels", {}).items()}
        for v in cands:
            entry["candidates"].append({"label": inv.get(v["model"], "?"), "model": v["model"], "file": v.get("file"), "cost": v.get("cost"), "error": v.get("error"), "rights": {**models.IMAGE, **models.VECTOR}[v["model"]]["rights"]})
        entry["candidates"].sort(key=lambda x: x["label"])
        if cat == "reference_edit" and "_reference" in res: entry["reference"] = res["_reference"]["file"]
        ed["categories"].append(entry)
    (ED / "edition.json").write_text(json.dumps(ed, indent=2)); budget()


if __name__ == "__main__":
    for s in sys.argv[1:] or ["directors", "pick"]:
        globals()[s]()

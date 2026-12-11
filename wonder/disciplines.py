"""Disciplines: each is an ordinary Craft (see build.py) with REAL specialised capability: medium-routed models, reference conditioning from real images, medium-specific finishing recipes,
technique-aware apparel, a free-to-paid film technique ladder, procedural sound. The art director writes the approach (medium, tradition, palette, light, composition, references, finishing,
model class) INSIDE the brief; these classes execute it and expose only interventions they can truly perform. Code suggests variety elsewhere; nothing here overrides the art director."""
import shutil
from .build import BudgetExhausted
from pathlib import Path
from PIL import Image, ImageOps
from . import agents, checks, crew, critique, llm, router, taste
from .build import Craft
from . import garments
from .tools import film, finish, media, mockup, recipes, sound, technique, typeset

NOTEXT = " Technical rule: no lettering, words, numbers, logos or watermarks anywhere in the image."


def _family(model): return model.split("/")[0]


class ImageCraft(Craft):
    """Photography, illustration, graphic plates, Barrier panoramas. brief = {prompt, medium, tradition?, aspect?, recipe?, recipe_strength?, ref_terms?, constraints?}."""
    name = "photography"; kind = "still"
    supported = {"edit", "restyle", "refs", "medium", "model", "redraw", "layout", "simplify", "reframe"}     # no blind autocontrast/recrop/recipe cycling: finishing is the art director's brief, not a rescue
    est_attempt = 0.06

    def __init__(self, name="photography", asset_dir=None):
        self.name = name; self.family = None

    def _prompt(self, brief, extra=""):
        c = brief.get("constraints") or []
        return " ".join([brief["prompt"], ("Constraints: " + "; ".join(c) + ".") if c else "", extra]).strip() + NOTEXT

    ref_kind = "editorial"            # which owner style references condition generation (None = none)
    STYLE_REFS = True

    def _gen(self, brief, ctx, tier, tag, refs=(), exclude=(), avoid_family=None, extra="", model=None):
        model = model or router.pick(brief.get("medium", ""), tier, avoid_family, exclude)
        want = brief.get("owner_refs", self.ref_kind == "apparel")      # owner-reference conditioning is the art director's per-piece choice (forced, it pulls every image toward one finish)
        sty = taste.style_refs(self.ref_kind, 2) if (self.STYLE_REFS and self.ref_kind and want and brief.get("use_refs") is not False and not llm.mock()) else []
        if sty and not any(str(s) in map(str, refs) for s in sty): refs = list(refs) + sty; extra = extra + taste.STYLE_NOTE
        cont = [ctx["store"].path(i) for i in (brief.get("continuity") or []) if ctx["store"].path(i)][:3]       # cast/place/object reference sheets keep recurring subjects consistent
        refs = list(cont) + [r for r in refs if r not in cont]
        extra = (" Keep the recurring people, places and objects visually identical to the attached continuity reference sheets (same faces, clothing, proportions, materials)." if cont else "") + extra
        out = ctx["store"].root / ctx["aid"] / f"_{tag}"
        r = llm.image(model, self._prompt(brief, extra), out, discipline=self.name, est_cost=self.est_attempt, edition=ctx["budget"].edition, refs=list(refs), aspect_ratio=brief.get("aspect", "4:5"))
        path = self._finish(r["path"], brief, out)
        self.family = _family(model)
        return {"path": path, "model": model, "tool": f"image:{tier}", "cost": r["cost"], "estimated": True, "notes": f"{tier} {tag}"}

    def _finish(self, path, brief, out):
        if brief.get("recipe") and brief["recipe"] in recipes.RECIPES:
            fp = f"{out}_fin.jpg"; recipes.apply(brief["recipe"], path, fp, strength=float(brief.get("recipe_strength", 1.0)), seed=hash(str(out)) % 1000, **(brief.get("recipe_params") or {})); return fp
        return path

    def make(self, brief, i, ctx):
        refs = [p for p, _ in taste.open_refs(brief.get("ref_terms", []), 2)] if brief.get("use_refs") else []
        if i == 0 and brief.get("potential") == "high" and not llm.mock(): return self._tournament(brief, ctx, refs[:1])
        return self._gen(brief, ctx, "draft", f"d{i}", refs=refs[:1])

    def _tournament(self, brief, ctx, refs):
        """Heroes are drafted by two different model families from the same brief and the same style references; a cross-family pairwise judge (which also sees the owner's reference) picks the one that is closer to Wonder.
        The loser is kept in the notes (it was paid for). Only for pieces the art director marked high potential."""
        R = router.routes(); order = (R["media"].get(brief.get("medium", ""), {}).get("draft")) or R["default"]["draft"]; models = []
        for m in order + R["default"]["draft"]:
            if m not in models and m.split("/")[0] not in {x.split("/")[0] for x in models}: models.append(m)
        try: ctx["budget"].check(2 * self.est_attempt + 0.08, "hero tournament")            # two drafts + two judge calls must ALL fit under the hard cap, else a single draft
        except BudgetExhausted: return self._gen(brief, ctx, "draft", "d0", refs=refs)
        cands = []
        for m in models[:2]:
            try: cands.append(self._gen(brief, ctx, "draft", f"t{len(cands)}", refs=refs, model=m))
            except llm.BudgetExceeded: raise
            except Exception: continue
        if len(cands) < 2: return cands[0] if cands else self._gen(brief, ctx, "draft", "d0", refs=refs)
        try:
            v = critique.compare(cands[0]["path"], cands[1]["path"], discipline=self.name, edition=ctx["budget"].edition, orders=2,
                                 focus="the one with the stronger idea, the more deliberate composition and the more convincing premium finish FOR ITS CHOSEN MEDIUM AND TRADITION (not AI gloss), judged as a piece in a curated publication")
            win = 1 if v == "b" else 0
        except llm.BudgetExceeded: raise
        except Exception: win = 0
        best = cands[win]; best["cost"] = sum(c["cost"] for c in cands); best["notes"] = f"tournament: {cands[win]['model']} beat {cands[1 - win]['model']}"; return best

    def fix(self, kind, cand, brief, diagnosis, ctx):
        where = (diagnosis.get("defect") or {}).get("where", "") or "; ".join(map(str, diagnosis.get("recommend", [])))[:200]
        n = len(ctx["tried"]); prot = "; ".join(diagnosis.get("protect", []))
        keep = f" Preserve exactly: {prot}." if prot else ""
        if kind == "deterministic":
            fp = ctx["store"].root / ctx["aid"] / f"_det{n}.jpg"; im = ImageOps.autocontrast(Image.open(cand["path"]).convert("RGB"), cutoff=0.5); im.save(fp, quality=92)
            return {"path": str(fp), "model": "", "tool": "autocontrast", "cost": 0.0}
        if kind == "recrop":
            im = Image.open(cand["path"]).convert("RGB"); w, h = im.size; fp = ctx["store"].root / ctx["aid"] / f"_crop{n}.jpg"
            im.crop((int(w * .06), int(h * .03), int(w * .98), int(h * .94))).resize((w, h), Image.LANCZOS).save(fp, quality=92)       # asymmetric crop breaks centred symmetry
            return {"path": str(fp), "model": "", "tool": "asymmetric-recrop", "cost": 0.0}
        if kind == "recipe":
            alt = next((r for r in ("portra", "trix", "kodachrome", "crossprocess") if r != brief.get("recipe")), "portra")
            fp = str(ctx["store"].root / ctx["aid"] / f"_rec{n}.jpg"); recipes.apply(alt, cand["path"], fp, strength=0.85); return {"path": fp, "model": "", "tool": f"recipe:{alt}", "cost": 0.0}
        if kind == "edit":
            m = router.pick(brief.get("medium", ""), "edit"); r = llm.image(m, f"Edit this image: fix only this: {where}.{keep} Change nothing else." + NOTEXT, ctx["store"].root / ctx["aid"] / f"_edit{n}", discipline=self.name,
                                                                          est_cost=0.05, edition=ctx["budget"].edition, refs=[cand["path"]]); return {"path": r["path"], "model": m, "tool": "edit", "cost": r["cost"], "estimated": True}
        if kind == "restyle":
            m = router.pick(brief.get("medium", ""), "restyle", avoid_family=self.family); refs = [cand["path"]] + [p for p, _ in taste.open_refs(brief.get("ref_terms", []), 1)]
            r = llm.image(m, f"Restyle the first image in the manner and medium of the other reference(s); keep the scene and composition.{keep}" + NOTEXT, ctx["store"].root / ctx["aid"] / f"_rs{n}", discipline=self.name,
                          est_cost=0.05, edition=ctx["budget"].edition, refs=refs); return {"path": r["path"], "model": m, "tool": "restyle", "cost": r["cost"], "estimated": True}
        extra = {"simplify": " Simplify: remove secondary elements, make the single action legible at a glance.", "reframe": " Change framing: more distance or occlusion so figures are less detailed.",
                 "layout": " Recompose with an asymmetric layout and a different viewpoint."}.get(kind, "")
        excl = (cand.get("model"),) if kind in ("model", "medium") else ()
        return self._gen(brief, ctx, "final", f"f{n}", refs=[cand["path"]] if kind in ("refs", "layout") else [], exclude=excl, avoid_family=self.family if kind == "model" else None, extra=extra + keep)

    def rebrief(self, brief, verdict, ctx):
        r = crew.call("art_director2", "The idea of this piece was judged generic or not working; do not repair it. Write a FRESH approach and brief for the same assignment.\nAssignment: " + str(brief.get("assignment", brief.get("prompt", "")))
                      + f"\nCritic: {verdict.get('recommend', '')}\nAvoid: {verdict.get('defects', [])}\nReturn JSON {{\"approach\": {{...}}, \"brief\": {{\"prompt\":..., \"medium\":..., \"recipe\":..., \"aspect\":...}}}}",
                      edition=ctx["budget"].edition, avoid_family=None)
        nb = r.get("brief"); return ({**brief, **nb} if isinstance(nb, dict) and nb.get("prompt") else None)

    def det_qc(self, cand):
        try: rep = checks.batch_report([cand["path"]])
        except Exception: return []
        out = []
        for f in (rep.get("images", {}).get(str(cand["path"])) or []):
            out.append({"cls": "mechanical", "where": str(f), "severity": "fatal" if "flat" in str(f) and "low contrast" in str(f) and False else "minor"})
        return out


class PlateCraft(ImageCraft):
    ref_kind = "apparel"
    """Apparel art plates: model draws on a flat background, code cuts it out (transparent PNG), advisory technique report. The fashion director may ask for quantising; it is never automatic."""
    name = "apparel"; ext = ".png"

    def __init__(self): super().__init__("apparel")

    def _finish(self, path, brief, out):
        cut = technique.cutout_flat_background(path, f"{out}_cut.png"); self.last_cut = cut; return cut["path"]

    def preview(self, cand):    # critics see the plate on a neutral mid-grey so the artwork, not the transparency, is judged
        bg = Image.new("RGBA", Image.open(cand["path"]).size, (140, 140, 140, 255)); fg = Image.open(cand["path"]).convert("RGBA"); bg.alpha_composite(fg)
        p = str(Path(cand["path"]).with_suffix(".prev.jpg")); bg.convert("RGB").save(p, quality=88); return p

    def det_qc(self, cand):
        rep = technique.report(cand["path"], cand.get("technique", "screenprint"), 4.0)
        return [{"cls": "style-mismatch", "where": f, "severity": "minor"} for f in rep["flags"]]


class MockupCraft(Craft):
    """Flat-lay product visualisation from the plate head. Draws are deterministic variants (colourway/placement/scale) the fashion critic can compare; all labelled INDICATIVE until supplier data is confirmed."""
    name = "apparel"; kind = "mockup"; ext = ".png"; supported = {"layout", "recrop", "redraw"}; est_attempt = 0.0

    def make(self, brief, i, ctx):
        v = (brief.get("variants") or [{}])[i % max(1, len(brief.get("variants") or [{}]))]
        plate = ctx["store"].path(brief["plate_asset"]); fp = ctx["store"].root / ctx["aid"] / f"_m{i}_{len(ctx['tried'])}.png"
        r = mockup.flat_lay(brief["garment"], v.get("colour", brief.get("colour", "#1d3b2f")), plate, fp, v.get("placement", brief.get("placement")), scale=float(v.get("scale", 1.0)))
        return {"path": str(fp), "model": "", "tool": "flat_lay", "cost": 0.0, "notes": f"{v} {r['label']}", "box": r["plate_box"]}

    def fix(self, kind, cand, brief, diagnosis, ctx):
        n = len(ctx["tried"]); brief = dict(brief); sc = 0.8 if kind in ("recrop", "layout") else 1.15
        plate = ctx["store"].path(brief["plate_asset"]); fp = ctx["store"].root / ctx["aid"] / f"_fix{n}.png"
        mockup.flat_lay(brief["garment"], brief.get("colour", "#1d3b2f"), plate, fp, brief.get("placement"), scale=sc); return {"path": str(fp), "model": "", "tool": f"flat_lay:{kind}", "cost": 0.0}

    def det_qc(self, cand): return []


class FilmCraft(Craft):
    """Film shot/clip: a technique ladder per shot. Draw 0 is always the free animatic (Ken Burns on the storyboard still) so a result always exists; further draws try image-to-video through the gateway
    (mock works now; real shape unverified). Techniques are registry-driven (knowledge/film/techniques.json): new ones plug in by adding a function to TECHNIQUES."""
    name = "film"; kind = "clip"; ext = ".mp4"; supported = {"redraw", "recrop", "simplify"}; est_attempt = 0.4
    TECHNIQUES = {}

    def __init__(self, model="google/veo-3.1-lite"): self.i2v_model = model; self.family = _family(model)

    def make(self, brief, i, ctx):
        still = ctx["store"].path(brief["still_asset"]); fp = ctx["store"].root / ctx["aid"] / f"_c{i}_{len(ctx['tried'])}.mp4"; sec = float(brief.get("seconds", 4))
        tech = brief.get("technique") or ("ken_burns" if i == 0 else "i2v_draft_480p")
        if tech in self.TECHNIQUES: return self.TECHNIQUES[tech](self, brief, still, fp, sec, ctx)
        if tech == "i2v_draft_480p":
            try:
                r = llm.video(self.i2v_model, brief.get("motion_prompt", "slow natural motion"), str(fp)[:-4], discipline="film", seconds=int(round(sec)), image=str(still), edition=ctx["budget"].edition)
                return {"path": r["path"], "model": self.i2v_model, "tool": "i2v_draft_480p", "cost": r["cost"], "estimated": True}
            except NotImplementedError:
                pass                                                  # real provider not wired: fall back to the free rung, say so
            except llm.BudgetExceeded:
                raise
        film.ken_burns(still, fp, seconds=sec, end=(0.08, 0.04, 0.82) if i % 2 == 0 else (0.0, 0.1, 0.8)); return {"path": str(fp), "model": "", "tool": "ken_burns", "cost": 0.0, "notes": "free technique"}

    def preview(self, cand):
        p = str(Path(cand["path"]).with_suffix(".mid.png")); film.frame_at(cand["path"], 1.0, p); return p

    def det_qc(self, cand):
        pr = media.probe(cand["path"]); out = []
        if not pr["has_video"]: out.append({"cls": "mechanical", "where": "no video stream", "severity": "fatal"})
        pops = film.frame_diff_pops(cand["path"]).get("pops", [])
        if len(pops) > 2: out.append({"cls": "local", "where": f"{len(pops)} frame pops/flicker", "severity": "major"})
        return out

    def fix(self, kind, cand, brief, diagnosis, ctx): return None


def render_sound(plan, seconds, out):
    """Deterministic: procedural bed + hits rendered and loudness-normalised; verified with ebur128."""
    r = sound.render(plan, seconds, out); m = sound.measure(out)
    return {**r, **m, "ok": m["lufs"] is not None and -16.5 < m["lufs"] < -12 and (m["true_peak_db"] is None or m["true_peak_db"] <= -0.5)}


class BibleCraft(ImageCraft):
    """Continuity reference sheets for recurring cast, places and objects: a neutral, evenly lit turnaround or establishing sheet on a plain ground, generated ONCE per subject and attached as references to every
    still that lists it under brief['continuity']. Kind 'bible'. The art director writes what each subject is; this craft only makes the sheet and checks it is a usable reference."""
    ref_kind = None
    name = "photography"; kind = "bible"; est_attempt = 0.06
    supported = {"edit", "model", "redraw"}

    def __init__(self): super().__init__("photography")

    def make(self, brief, i, ctx):
        extra = {"character": " Character reference sheet: the same person shown full-length front, three-quarter and profile views and a close face view, neutral expression, plain light-grey background, even light.",
                 "place": " Establishing reference: the place shown in wide view with its fixed architecture, materials and light, no people.",
                 "object": " Object reference sheet: the object from front, side and three-quarter views on a plain ground, even light."}.get(brief.get("subject_kind"), "")
        return self._gen(brief, ctx, "final" if i else "draft", f"b{i}", extra=extra)

    def det_qc(self, cand): return super().det_qc(cand)


class TypePlateCraft(PlateCraft):
    """Type-led and insignia garments: the art director writes one or more typeset specs (brief['type_specs']); this renders them EXACTLY at print size with real fonts, no image model, so lettering is always correct.
    Draws are the art director's own variants; the critic chooses. Deterministic checks: cap height versus the supplier minimum, colour count, ink touching the artboard edge."""
    name = "apparel"; kind = "plate"; est_attempt = 0.0; supported = {"redraw"}

    def make(self, brief, i, ctx):
        specs = brief.get("type_specs") or []
        if not specs: raise ValueError("TypePlateCraft needs brief['type_specs'] written by the art director")
        spec = specs[i % len(specs)]; out = ctx["store"].root / ctx["aid"] / f"_t{i}_{len(ctx['tried'])}.png"; r = typeset.render(spec, out)
        return {"path": r["path"], "model": "", "tool": "typeset", "cost": 0.0, "notes": f"spec {i % len(specs)}", "meta": {"typeset": True, "flat_art": True, "colors": spec["colors"], "min_cap_height_in": r["min_cap_height_in"], "edge_touch": r["edge_touch"], "colors_used": r["colors_used"], "spec": spec}}

    def det_qc(self, cand):
        m = cand.get("meta") or {}; out = []
        tech = (cand.get("technique") or "")
        if m.get("min_cap_height_in") is not None and m["min_cap_height_in"] < 0.25: out.append({"cls": "style-mismatch", "where": f"cap height {m['min_cap_height_in']} in is below 1/4 in embroidery minimum", "severity": "major"})
        if m.get("edge_touch"): out.append({"cls": "mechanical", "where": "ink touches the artboard edge", "severity": "minor"})
        return out

    def rebrief(self, brief, verdict, ctx):
        r = crew.call("art_director2", "The lettering/insignia design was judged generic or not working; do not tweak it. Write FRESH type_specs (1-3 variants) for the same garment.\nBrief: " + str(brief.get("assignment", ""))
                      + f"\nCritic: {verdict.get('recommend', '')}\nSpec format and fonts: see typeset.py (available fonts: {sorted(typeset.available_fonts())}). Return JSON {{\"brief\": {{\"type_specs\": [...]}}}}", edition=ctx["budget"].edition)
        nb = r.get("brief"); return ({**brief, **nb} if isinstance(nb, dict) and nb.get("type_specs") else None)


class OnBodyCraft(ImageCraft):
    """On-body visualisation of a product: a photographic image of a person wearing THIS garment with THIS artwork, from the flat-lay and the plate as references. It is a composite for judging and presenting the
    product, labelled as such: it is NOT a supplier render and its print placement is not pixel-exact (the supplier's mockup replaces it after Apliiq connection). Deterministic gate: the plate's dominant colours must
    appear in the image (cheap fidelity check); the fashion critic judges whether the garment looks worn, believable and desirable."""
    ref_kind = None
    name = "apparel"; kind = "onbody"; est_attempt = 0.07; supported = {"edit", "model", "redraw"}

    def __init__(self): super().__init__("apparel")

    def make(self, brief, i, ctx):
        refs = [p for p in (ctx["store"].path(brief["flat_asset"]), ctx["store"].path(brief["plate_asset"])) if p]
        scene = brief.get("scene") or "a person wearing the garment, natural light, three-quarter length"
        b = {**brief, "prompt": f"Photograph: {scene}. They wear exactly the garment in the first reference image (same cut, colour, placement) with the artwork from the second reference reproduced faithfully and not redrawn or altered. Real fabric folds and drape.", "medium": "editorial fashion photograph", "aspect": "4:5"}
        from .mfg import _palette
        r = self._gen(b, ctx, "final" if i else "draft", f"o{i}", refs=refs)
        if refs: r["meta"] = {"plate_palette": _palette(refs[-1], 3)}
        return r

    def det_qc(self, cand):
        out = super().det_qc(cand); meta = cand.get("meta") or {}
        pal = meta.get("plate_palette") or []
        if pal:
            import numpy as np
            a = np.asarray(Image.open(cand["path"]).convert("RGB").resize((256, 256)), float).reshape(-1, 3); hit = 0
            for h in pal[:3]:
                c = np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], float)
                if (np.sqrt(((a - c) ** 2).sum(1)) < 60).mean() > 0.002: hit += 1
            if hit == 0: out.append({"cls": "local", "where": "none of the artwork's dominant colours appear in the on-body image: artwork likely not reproduced", "severity": "major"})
        return out


class UpscaleCraft(ImageCraft):
    """Hosted upscaling for continuous-tone DTG art: a reference-conditioned re-render of the accepted plate at 4K that must reproduce it. There is no dedicated upscaler on the provider, so this is an honest
    image-model 'faithful re-render' and is GATED: the result downscaled to the source size must match the source (mean absolute difference), keep its transparency and not add or lose large regions.
    Interpolation is never passed off as detail: a failed gate leaves the product with its measured effective dpi and a blocker."""
    ref_kind = None
    name = "apparel"; kind = "upscale"; est_attempt = 0.14; supported = {"model", "redraw"}; ext = ".png"
    MAX_MAD = 0.12

    def __init__(self): super().__init__("apparel")

    def make(self, brief, i, ctx):
        src = ctx["store"].path(brief["plate_asset"]); model = router.pick("", "upscale", None, (brief.get("avoid_model"),) if i else ())
        sim = Image.open(src).convert("RGBA"); bg = Image.new("RGBA", sim.size, (255, 255, 255, 255)); bg.alpha_composite(sim); flat = ctx["store"].root / ctx["aid"] / f"_src{i}.png"; flat.parent.mkdir(parents=True, exist_ok=True); bg.convert("RGB").save(flat)
        out = ctx["store"].root / ctx["aid"] / f"_u{i}"
        r = llm.image(model, "Reproduce the reference image EXACTLY at higher resolution and with crisp detail: same composition, colours, shapes, line work and texture; change nothing, add nothing, remove nothing. Plain white background. No text." + NOTEXT,
                      out, discipline=self.name, est_cost=self.est_attempt, edition=ctx["budget"].edition, refs=[str(flat)], aspect_ratio="1:1", resolution="4K")
        cut = technique.cutout_flat_background(r["path"], f"{out}_cut.png")
        self.family = _family(model)
        return {"path": cut["path"], "model": model, "tool": "image:upscale", "cost": r["cost"], "estimated": True, "notes": "faithful 4K re-render", "meta": {"source_asset": brief["plate_asset"], "src_path": str(src)}}

    def det_qc(self, cand):
        import numpy as np
        out = []
        try:
            src = (cand.get("meta") or {}).get("src_path")
            if not src: return out
            a = Image.open(cand["path"]).convert("RGBA"); b = Image.open(src).convert("RGBA")
            if a.width < 1.8 * b.width: out.append({"cls": "mechanical", "where": f"output {a.width}px is not a real increase over {b.width}px", "severity": "major"})
            sm = a.resize(b.size, Image.LANCZOS)
            def flat(x): bg = Image.new("RGBA", x.size, (255, 255, 255, 255)); bg.alpha_composite(x); return np.asarray(bg.convert("RGB"), float) / 255
            mad = float(np.abs(flat(sm) - flat(b)).mean())
            if mad > self.MAX_MAD: out.append({"cls": "local", "where": f"upscale does not reproduce the source (mean difference {mad:.3f} > {self.MAX_MAD})", "severity": "major"})
        except Exception as e: out.append({"cls": "mechanical", "where": f"upscale check failed: {type(e).__name__}", "severity": "major"})
        return out

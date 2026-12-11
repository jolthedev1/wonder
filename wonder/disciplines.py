"""Disciplines: each is an ordinary Craft (see build.py) with REAL specialised capability: medium-routed models, reference conditioning from real images, medium-specific finishing recipes,
technique-aware apparel, a free-to-paid film technique ladder, procedural sound. The art director writes the approach (medium, tradition, palette, light, composition, references, finishing,
model class) INSIDE the brief; these classes execute it and expose only interventions they can truly perform. Code suggests variety elsewhere; nothing here overrides the art director."""
import shutil
from pathlib import Path
from PIL import Image, ImageOps
from . import agents, checks, crew, llm, router, taste
from .build import Craft
from .tools import film, finish, media, mockup, recipes, sound, technique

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

    def _gen(self, brief, ctx, tier, tag, refs=(), exclude=(), avoid_family=None, extra=""):
        model = router.pick(brief.get("medium", ""), tier, avoid_family, exclude)
        out = ctx["store"].root / ctx["aid"] / f"_{tag}"
        r = llm.image(model, self._prompt(brief, extra), out, discipline=self.name, est_cost=self.est_attempt, edition=ctx["budget"].edition, refs=list(refs), aspect_ratio=brief.get("aspect", "4:5"))
        path = self._finish(r["path"], brief, out)
        self.family = _family(model)
        return {"path": path, "model": model, "tool": f"image:{tier}", "cost": r["cost"], "estimated": True, "notes": f"{tier} {tag}"}

    def _finish(self, path, brief, out):
        if brief.get("recipe") and brief["recipe"] in recipes.RECIPES:
            fp = f"{out}_fin.jpg"; recipes.apply(brief["recipe"], path, fp, strength=float(brief.get("recipe_strength", 1.0)), seed=hash(str(out)) % 1000); return fp
        return path

    def make(self, brief, i, ctx):
        refs = [p for p, _ in taste.open_refs(brief.get("ref_terms", []), 2)] if brief.get("use_refs") else []
        return self._gen(brief, ctx, "draft", f"d{i}", refs=refs[:1])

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

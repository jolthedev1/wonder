"""The SEASON MOSAIC: the proposal unit the owner's references actually show. Not one world explored twelve ways, but several short edition seeds, each a hero picture, a second picture and a product tile,
laid out as a profile grid so the OWNER SEES THE MOSAIC before committing to anything.
Code: a bounded random LOTTERY (knowledge/vocabulary/lottery.json) draws provocations; deterministic grid composites; spend control. Agents: the season editor bends/rejects each draw and writes the seeds and image prompts;
two image families draft each hero and a third-family critic picks; a cross-family mosaic critic judges the whole grid and each edition and may reject all. Nothing here judges aesthetics."""
import concurrent.futures as cf, json, random
from pathlib import Path
from PIL import Image, ImageDraw
from . import crew, llm, taste, critique, disciplines
from .build import Budget, BudgetExhausted
from .tools import brand, sheet
from .tools.typeset import _font

ROOT = Path(__file__).resolve().parent.parent
LOT = ROOT / "knowledge" / "vocabulary" / "lottery.json"
HERO_MODELS = ["openai/gpt-image-2.6-sunburst", "google/gemini-nano-banana-3"]
JUDGE_MODEL = "anthropic/claude-fable-5.2"
PRODUCT_MODEL = "google/gemini-nano-banana-3"
AR = "4:5"


def lottery(): return json.loads(LOT.read_text())


def draw(n=6, seed=0, data=None, used=None):
    """n bounded random draws. BOUNDS (batch level, never brand bans): all subjects, activities, settings, palettes and styles distinct; at most 3 animal subjects and at least 1 non-animal;
    at least 3 photographic and at most 3 illustrated styles; at most 2 caps. Rejection-sampled from the seed, so the same seed gives the same lottery."""
    V = data or lottery(); rng = random.Random(seed); used = set(used or [])
    subs = [(k, s) for k, ss in V["subject"].items() for s in ss]; photo, illus = V["style"]["photographic"], V["style"]["illustrated"]
    for _ in range(500):
        picks = rng.sample([x for x in subs if x[1] not in used] or subs, n); acts = rng.sample(V["activity"], n); sets = rng.sample(V["setting"], n); pals = rng.sample(V["palette"], n)
        n_ill = rng.randint(max(0, n - len(photo)), min(3, n // 2)); sty = rng.sample(photo, min(n - n_ill, len(photo))) + rng.sample(illus, n_ill)
        if len(sty) < n: continue
        rng.shuffle(sty); gar = [rng.choice(V["garment"]) for _ in range(n)]
        if sum(k == "animal" for k, _ in picks) > 3 or all(k == "animal" for k, _ in picks) or sum(g.endswith("cap") for g in gar) > 2: continue
        return [{"id": f"M{i + 1}", "subject": picks[i][1], "subject_class": picks[i][0], "activity": acts[i], "setting": sets[i], "palette": pals[i], "style": sty[i], "garment": gar[i]} for i in range(n)]
    raise RuntimeError("lottery bounds could not be satisfied")


def develop(draws, edition, log=print):
    task = ("Here are this season's lottery draws. Turn each into an edition seed (you may keep, bend or replace a draw and must say which). Make the set a mosaic.\n" + json.dumps({"draws": draws}, indent=1))
    r = crew.call("season_editor", task, edition=edition); need = ("id", "title", "gag", "hero_prompt", "second_prompt", "emblem_prompt", "product", "style")
    eds = [e for e in r.get("editions", []) if isinstance(e, dict) and all(e.get(k) for k in need)]
    for e in eds: e["draw"] = next((d for d in draws if d["id"] == e["id"]), {})
    if len(eds) < len(draws): log("season editor returned", len(eds), "usable of", len(draws))
    return eds, r.get("mosaic_note", "")


def _prompt(e, kind):
    s = e["style"]; photo = "photograph" in s.lower(); base = {"hero": e["hero_prompt"], "second": e["second_prompt"]}[kind]
    return f"{base} Rendering: {s}. Palette: {e.get('palette') if isinstance(e.get('palette'), str) else ', '.join(e.get('palette') or [])}. Portrait 4:5. One large clear subject, clean uncluttered picture." + disciplines.NOTEXT


def _img(model, prompt, out, edition, refs=(), est=0.07):
    with llm.tag(edition=edition, department="mosaic"):
        r = llm.image(model, prompt, out, discipline="mosaic", est_cost=est, edition=edition, refs=list(refs), aspect_ratio=AR)
    return r["path"]


def _make_edition(e, outdir, edition, budget, log):
    """hero (two families, a third-family judge picks), second (same winning family, hero as reference for continuity), product (carries the hero's motif). A failed tile is recorded, not faked."""
    mid = e["id"]; photo = "photograph" in e["style"].lower(); refs = [] if (llm.mock() or not photo) else taste.style_refs("editorial", 2); note = taste.STYLE_NOTE if refs else ""
    cands = {}
    for m in (HERO_MODELS[:1] if llm.mock() else HERO_MODELS):
        try: budget.check(0.25, "mosaic hero"); cands[m] = _img(m, _prompt(e, "hero") + note, outdir / f"{mid}_hero_{m.split('/')[1][:12]}", edition, refs)
        except (BudgetExhausted, llm.OutOfCredits): raise
        except Exception as ex: log("hero failed", mid, m, str(ex)[:120])
    if not cands: return {"error": "no hero"}
    win, how = next(iter(cands)), "only candidate"
    if len(cands) == 2:
        (ma, pa), (mb, pb) = list(cands.items())
        try:
            budget.check(0.08, "hero judge"); v = critique.compare(pa, pb, discipline="editorial", focus="", edition=edition, orders=1, model=JUDGE_MODEL); win = {"a": ma, "b": mb}.get(v, ma); how = f"pairwise by {JUDGE_MODEL.split('/')[0]}: {v}"
        except BudgetExhausted: raise
        except Exception as ex: log("hero judge failed", mid, str(ex)[:100])
    hero = cands[win]; out = {"hero": hero, "hero_model": win, "hero_choice": how, "hero_candidates": cands}
    for kind, key, model, rf in (("second", "second", win, [hero]), ("product", "product", PRODUCT_MODEL, [hero] + ([] if llm.mock() else taste.style_refs("apparel", 1)))):
        try:
            budget.check(0.25, f"mosaic {kind}")
            if kind == "second": p = _prompt(e, "second") + " The same world and look as the attached picture, a different picture of it: not a copy."
            else: p = (f"Studio product photograph of a {e['product']} on a warm ivory paper ground, soft even daylight, real garment, true fabric texture, nothing else in frame. It carries a small refined {e['emblem_prompt']} "
                       f"echoing the attached picture's motif. No lettering, no words, no logo." + disciplines.NOTEXT)
            out[key] = _img(model, p, outdir / f"{mid}_{kind}", edition, rf)
        except (BudgetExhausted, llm.OutOfCredits): raise
        except Exception as ex: log(kind, "failed", mid, str(ex)[:120])
    return out


def _tile(path, w, h):
    if not path: return Image.new("RGB", (w, h), (214, 210, 200))
    im = Image.open(path).convert("RGB"); s = max(w / im.width, h / im.height); im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    l, t = (im.width - w) // 2, (im.height - h) // 2; return im.crop((l, t, l + w, t + h))


def grid(rows, out, headers=True, width=1200, title=True):
    """Deterministic profile-grid composite as in the owner's reference: roundel, wordmark, tagline, then one row per edition (italic header + hairline + hero, second, product with the wordmark)."""
    s = brand.house_card_spec(); paper, ink = brand._hex(s["paper_hex"], (245, 240, 230)), brand._hex(s["ink_hex"], (28, 43, 34)); m, g = (36, 10) if headers else (0, 4)
    tw = (width - 2 * m - 2 * g) // 3; th = round(tw * 5 / 4) if headers else round(tw * 4 / 3); head = 150 if (headers and title) else 0; rh = (58 if headers else 0) + th + (26 if headers else g)
    im = Image.new("RGB", (width, head + rh * len(rows) + (m if headers else 0)), paper if headers else (255, 255, 255)); d = ImageDraw.Draw(im)
    if head:
        d.ellipse((m, 24, m + 96, 120), fill=ink); f = _font(s["caption_font"], 62, italic=True); d.text((m + 48, 74), "W.", font=f, fill=paper, anchor="mm")
        wm = brand.wordmark("navy", height=62); im.paste(wm, (m + 120, 30), wm); d.text((m + 122, 100), "Business as usual.", font=_font(s["caption_font"], 26, italic=True), fill=ink); d.line((m, head - 8, width - m, head - 8), fill=tuple(int(c * .8 + p * .2) for c, p in zip(ink, paper)), width=1)
    y = head
    for r in rows:
        if headers:
            d.text((m, y + 10), r["label"], font=_font(s["caption_font"], 30, italic=True), fill=ink); d.line((m, y + 52, width - m, y + 52), fill=tuple(int(c * .75 + p * .25) for c, p in zip(ink, paper)), width=1)
        for k, key in enumerate(("hero", "second", "product")):
            x, yy = m + k * (tw + g), y + (58 if headers else 0); t = _tile(r["files"].get(key), tw, th)
            if key == "product" and r["files"].get(key):
                w2 = brand.wordmark("navy", height=max(14, th // 16)); t.paste(w2, (tw - w2.width - 14, th - w2.height - 12), w2)
            im.paste(t, (x, yy))
        y += rh
    Path(out).parent.mkdir(parents=True, exist_ok=True); im.save(out, quality=90); return str(out)


def run(edition, cap=3.0, n=6, seed=7, root=None, log=print):
    root = Path(root) if root else ROOT / "editions"; d = root / edition; (d / "mosaic").mkdir(parents=True, exist_ok=True); budget = Budget(edition, cap)
    draws = draw(n, seed); log("lottery", json.dumps([{k: v for k, v in x.items() if k in ("id", "subject", "activity", "setting", "style")} for x in draws]))
    budget.check(0.3, "season editor"); eds, note = develop(draws, edition, log)
    if not eds: return {"state": "stopped", "why": "season editor produced nothing usable"}
    made = []
    for e in eds:
        try: made.append(_safe(e, d / "mosaic", edition, budget, log))
        except llm.OutOfCredits: log("STOPPED: the provider account is out of credit (HTTP 402); nothing further was attempted"); made += [{}] * (len(eds) - len(made)); break
    for e, m in zip(eds, made): e["files"] = m; e["label"] = f"Edition No. {int(e['id'][1:]):03d} — {e['title']}"
    ok = [e for e in eds if e["files"].get("hero")]
    if not ok: return {"state": "stopped", "why": "no hero image could be made"}
    sheets = [grid(ok[i:i + 3], d / "mosaic" / f"sheet_{i // 3 + 1}.jpg", True, title=(i == 0)) for i in range(0, len(ok), 3)]; profile = grid(ok, d / "mosaic" / "profile.jpg", False, width=900)
    ref = ROOT / "knowledge" / "references" / "brief_p7_10.jpg"; ims = [sheet.thumb(p, d / "mosaic" / f"t_{Path(p).stem}.jpg", 1600) for p in [profile] + sheets] + ([sheet.thumb(ref, d / "mosaic" / "t_ref.jpg", 1400)] if ref.exists() else [])
    verdict = {}
    try:
        budget.check(0.3, "mosaic critic")
        verdict = crew.call("mosaic_critic", "Images in order: the simulated profile feed (what a follower sees), then the edition rows, then the OWNER'S REFERENCE grid for comparison. Editions: " + "; ".join(f"{e['id']} {e['title']}: {e['gag']}" for e in ok), images=ims, edition=edition)
    except BudgetExhausted: log("critic skipped: budget")
    except Exception as ex: log("mosaic critic failed", str(ex)[:140])
    rec = {"edition": edition, "seed": seed, "draws": draws, "mosaic_note": note, "editions": ok, "profile": profile, "sheets": sheets, "critic": verdict, "spent": budget.spent()}
    (d / "mosaic.json").write_text(json.dumps(rec, indent=1)); return {"state": "awaiting_owner_choice", "editions": [e["id"] for e in ok], "keep": verdict.get("keep"), "verdict": verdict.get("verdict"), "profile": profile, "sheets": sheets, "spent": budget.spent()}


def _safe(e, outdir, edition, budget, log):
    try: return _make_edition(e, outdir, edition, budget, log)
    except BudgetExhausted: log("edition skipped: budget", e["id"]); return {}
    except llm.OutOfCredits: raise
    except Exception as ex: log("edition failed", e["id"], str(ex)[:120]); return {}


def premises_for(edition_dir, ids):
    """The owner's picks as origination premises for the existing world -> art direction -> production engine (Engine.adopt_premises)."""
    rec = json.loads((Path(edition_dir) / "mosaic.json").read_text()); by = {e["id"]: e for e in rec["editions"]}
    ps = [{"id": f"P{i:03d}", "stranger": by[m]["gag"], "image": by[m].get("one_second") or by[m]["hero_prompt"], "transformation": by[m]["gag"], "emerges": [], "method": "mosaic", "by": "openai", "source_mosaic": m, "title": by[m]["title"], "style": by[m]["style"]} for i, m in enumerate(ids, 1)]
    return ps, {"decision": "go", "why": "owner picked these from the season mosaic", "selected": [p["id"] for p in ps]}

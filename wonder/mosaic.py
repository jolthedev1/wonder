"""BOUNDED CREATIVE RANDOMISATION (owner mandate, Dec 2026): structure the exploration, not the outcome.
Code draws PROVOCATIONS from curated vocabularies (knowledge/vocabulary/lottery.json, knowledge/vocabulary/traditions.json, influences.json); agents combine, reinterpret or reject them.
Bounds are batch-level only: within one batch every axis value differs, so a batch spans subjects, premise forms, registers, periods, media, traditions, compositions, textures,
colours and presentation formats. Nothing here is a template: no fixed triplet, no fixed subject formula, no fixed frame. (The earlier fixed 'season mosaic' triplet run was retired by the owner.)"""
import json, random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOT = ROOT / "knowledge" / "vocabulary" / "lottery.json"
TRAD = ROOT / "knowledge" / "vocabulary" / "traditions.json"


def lottery(): return json.loads(LOT.read_text())


def traditions():
    try: return [t for t in json.loads(TRAD.read_text()) if isinstance(t, dict) and t.get("name")]
    except (OSError, ValueError): return []


def _distinct(rng, pool, n): pool = list(pool); return rng.sample(pool, n) if len(pool) >= n else [rng.choice(pool) for _ in range(n)]


def premise_draws(n=6, seed=0):
    """Provocations for ORIGINATION. Each draw mixes some axes and leaves others open; a share are 'free' so freely originated ideas sit alongside. The subject/activity/setting trio is only one possible
    ingredient, never a required formula."""
    V = lottery(); rng = random.Random(seed); subs = [s for ss in V["subject"].values() for s in ss]
    forms, regs, pers, sets, subj, acts = (_distinct(rng, V[k] if k != "subject" else subs, n) for k in ("premise_form", "emotional_register", "period", "setting", "subject", "activity"))
    out = []
    for i in range(n):
        d = {"id": f"L{i + 1}", "premise_form": forms[i], "emotional_register": regs[i]}
        for k, v in (("period", pers[i]), ("setting", sets[i]), ("subject", subj[i]), ("activity", acts[i])):
            if rng.random() < 0.5: d[k] = v                     # partial draws: the agent fills the rest from its own imagination
        out.append(d)
    return out


def art_draws(k=4, seed=0):
    """Provocations for the ART DIRECTOR: distinct medium families, traditions (from the researched traditions library when present), periods, compositions, textures, palettes and presentation formats."""
    V = lottery(); rng = random.Random(seed); T = traditions()
    fams = _distinct(rng, V["medium_family"], k); trad = []
    FAM = {"photography": ["photography"], "illustration": ["illustration"], "printmaking": ["print"], "painting": ["painting"], "three-dimensional": ["three_dimensional"], "textile": ["craft"],
           "graphic": ["graphic_design", "typographic"], "cinema": ["cinematic"]}
    for f in fams:
        want = next((v for k2, v in FAM.items() if f.startswith(k2)), [])
        pool = [t for t in T if t.get("family") in want] or T
        trad.append(rng.choice(pool) if pool else None)
    cols = {ax: _distinct(rng, V[ax], k) for ax in ("period", "composition", "texture", "palette", "presentation", "emotional_register")}
    return [{"medium_family": fams[i], **({"tradition": trad[i]["name"], "tradition_signature": trad[i].get("signature", ""), "model_notes": trad[i].get("model_notes", "")} if trad[i] else {}),
             **{ax: cols[ax][i] for ax in cols}} for i in range(k)]

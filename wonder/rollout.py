"""Release programming. The publication director (an agent) decides what is released when, in what format and with what words; a cross-family critic judges the plan (grid + arc + captions); code enforces the
platform rules and the honesty rules (only accepted work; no invented assets; no unconfirmed prices/links/availability; caption and alt limits; barrier expanded to panels 3,2,1). The plan is saved to
editions/<id>/publication/rollout.json and becomes the proposed schedule (nothing approved, nothing posted). Cost: about 3 text calls."""
import json, re
from pathlib import Path
from . import crew, llm
from .tools import grid

ROOT = Path(__file__).resolve().parent.parent
OK = ("accepted", "owner-approved", "commercially-cleared")
FORMATS = ("single", "carousel", "reel")
CLAIMS = re.compile(r"(\$\s?\d|\d+\s?(usd|dollars)|link in bio|available now|shop now|on sale|pre-?order|drops? (on|at)|in stock|free shipping)", re.I)
BANNED = ("dive into", "unlock", "elevate your", "curated", "step into")


def catalogue(eid, root=None):
    """Accepted work only, as tokens the director may use, from the assembled manifest."""
    edir = Path(root or ROOT / "editions") / eid; ed = json.loads((edir / "edition.json").read_text()); cat = {}
    for m in ed.get("media", []):
        st = m.get("format") or ""
        if m.get("type") == "image" and "accepted" in st and m.get("file"): cat[f"still:{m['id']}"] = {"file": m.get("card") or m["file"], "kind": "still", "caption": m.get("caption"), "slot": m.get("purpose"), "format": st}
        if m.get("type") == "video" and m.get("file"): cat[f"film:{m['id']}"] = {"file": m["file"], "kind": "film", "caption": m.get("caption"), "slot": m.get("purpose")}
    for p in ed.get("products", []):
        mk = (p.get("mockups") or [{}])[0].get("file")
        if mk and p.get("state") in OK: cat[f"product:{p.get('key') or p.get('id')}"] = {"file": mk, "kind": "product", "name": p.get("name"), "caption": p.get("description"), "price_confirmed": False, "availability_confirmed": False, "onbody": (p.get("onbody") or {}).get("file")}
    b = ed.get("barrier") or {}
    if b.get("tiles"): cat["barrier"] = {"file": b["tiles"][0], "kind": "barrier", "panels": b["tiles"], "caption": ed.get("title"), "slot": "chapter title card released as 3 panels"}
    return cat, ed


def validate(plan, cat):
    """Platform and honesty rules. Returns problems (empty = acceptable)."""
    errs, seen, ids = [], set(), set()
    posts = plan.get("posts") or []
    if not posts: return ["no posts"]
    for p in posts:
        i = p.get("id", "?")
        if i in ids: errs.append(f"{i}: duplicate id")
        ids.add(i)
        if p.get("format") not in FORMATS: errs.append(f"{i}: format must be one of {FORMATS}")
        a = p.get("assets") or []
        for t in a:
            if t not in cat: errs.append(f"{i}: unknown or unaccepted asset {t}")
            elif t in seen and t != "barrier": errs.append(f"{i}: {t} is already posted")
            seen.add(t)
        if p.get("format") == "single" and len(a) != 1: errs.append(f"{i}: single needs exactly 1 asset")
        if p.get("format") == "carousel" and not 2 <= len(a) <= 10: errs.append(f"{i}: carousel needs 2-10 assets")
        if p.get("format") == "reel" and not (len(a) == 1 and a[0].startswith("film:")): errs.append(f"{i}: reel needs exactly one film token")
        if p.get("format") != "reel" and any(t.startswith("film:") for t in a): errs.append(f"{i}: films can only be posted as reels")
        if "barrier" in a and (p.get("format") != "single" or len(a) != 1): errs.append(f"{i}: the barrier is its own single post (it expands to three panels)")
        c = p.get("caption") or ""
        if not c.strip(): errs.append(f"{i}: empty caption")
        if len(c) > 2000: errs.append(f"{i}: caption over 2000 characters")
        if len(p.get("hashtags") or []) > 3: errs.append(f"{i}: more than 3 hashtags")
        if any(b in c.lower() for b in BANNED): errs.append(f"{i}: banned marketing phrase in caption")
        if CLAIMS.search(c) and not p.get("confirmed_claims"): errs.append(f"{i}: caption makes a price/availability/link claim that is not confirmed")
        alts = p.get("alt") or []
        if p.get("format") != "reel" and len(alts) < max(1, len(a)) and "barrier" not in a: errs.append(f"{i}: needs one alt text per image")
        if not isinstance(p.get("day"), int) or p["day"] < 1 or not isinstance(p.get("hour"), int) or not 0 <= p["hour"] <= 23: errs.append(f"{i}: day (>=1) and hour (0-23) required")
    days = [p.get("day", 0) for p in posts]
    if days != sorted(days): errs.append("posts must be listed in release order (non-decreasing day)")
    return errs


def expand(plan, cat):
    """Posts -> schedule rows (ts computed later from the owner's start). The barrier becomes panels 3,2,1 as consecutive posts of one group."""
    rows = []
    for p in plan["posts"]:
        base = {"day": p["day"], "hour": p["hour"], "caption": p["caption"] + ((" " + " ".join("#" + h.lstrip("#") for h in p.get("hashtags", []))) if p.get("hashtags") else ""), "purpose": p.get("purpose"), "needs_confirmation": p.get("needs_confirmation", []), "ai_generated": True}
        if p["assets"] == ["barrier"]:
            panels = cat["barrier"]["panels"]
            for n in (3, 2, 1):
                if n <= len(panels): rows.append({**base, "id": f"{p['id']}_panel{n}", "format": "single", "assets": [panels[n - 1]], "alt": [(p.get("alt") or [""])[0]], "group": "barrier", "caption": f"{base['caption']} ({n}/3)"})
        else:
            rows.append({**base, "id": p["id"], "format": p["format"], "assets": [cat[t]["file"] for t in p["assets"]], "alt": p.get("alt") or [], "group": None})
    return rows


def grid_preview(rows, edir, n=12):
    singles = [r["assets"][0] for r in rows if r["format"] in ("single", "carousel") and r["assets"]][:n]
    singles = [str(Path(edir) / s) for s in singles if (Path(edir) / s).exists()]
    singles = singles[:len(singles) // 3 * 3]
    if len(singles) < 3: return None
    out = Path(edir) / "publication" / "grid_preview.png"; out.parent.mkdir(parents=True, exist_ok=True); grid.render_grid(list(reversed(singles)), out); return out


def plan(eid, root=None, voice=""):
    edir = Path(root or ROOT / "editions") / eid; cat, ed = catalogue(eid, root)
    if len([k for k in cat if k.startswith("still:") or k == "barrier"]) < 3: return {"verdict": "thin", "why": "fewer than three accepted still pieces: nothing to programme", "posts": []}
    world = {"title": ed.get("title"), "premise": ed.get("premise"), "identity": (ed.get("overview") or "")[:900]}
    try:
        from . import analytics; perf = analytics.summary()
    except Exception: perf = []
    brief = (("PERFORMANCE FACTS FROM EARLIER RELEASES (small samples, no causal claims; use as evidence, not rules): " + json.dumps(perf)[:1500] + "\n") if perf and len(perf) > 1 else "") + (f"Programme the release of this edition. WORLD: {json.dumps(world)}\nCATALOGUE (accepted work only; use these tokens): {json.dumps(cat)[:9000]}\nBRAND VOICE: {voice or 'dry, specific, warm, deadpan; extraordinary imagination presented with complete seriousness'}\n"
             "Prices, links, drop dates and availability are NOT confirmed for any product. Timezone is the owner's local time.")
    cur = edir / "publication" / "curation.json"
    if cur.exists():
        c = json.loads(cur.read_text()); brief += ("\nTHE CURATOR'S PREFERRED PROFILE ARRANGEMENT (top-left first, i.e. newest first; it was judged against an alternative by an independent critic). Respect it unless you have a strong editorial reason, and say why: "
                                              + json.dumps(c.get("arrangement"))[:1500] + "\nThe curator's view of the edition: " + str((c.get("curator") or {}).get("edition", ""))[:800])
    magazine = edir / "assets" / "magazine.jpg"; imgs = [str(magazine)] if magazine.exists() else []
    with llm.tag(edition=eid, department="publication"):
        pl = crew.call("publication_director", brief, images=imgs, edition=eid)
        errs = validate(pl, cat); tries = 0
        while errs and tries < 2:
            tries += 1; pl = crew.call("publication_director", brief + "\nYOUR PREVIOUS PLAN BROKE THESE RULES; fix exactly these and keep the rest:\n" + "\n".join(errs[:12]) + "\nPREVIOUS PLAN: " + json.dumps(pl)[:6000], edition=eid); errs = validate(pl, cat)
        if errs: return {"verdict": "invalid", "problems": errs, "posts": [], "last": pl}
        rows = expand(pl, cat); g = grid_preview(rows, edir)
        prod_family = crew.registry()["publication_director"]["model"].split("/")[0]
        crit = crew.call("rollout_critic", "Judge this planned release.\nPLAN: " + json.dumps({k: pl.get(k) for k in ("concept", "arc", "grid_note", "left_out")}) + "\nPOSTS IN ORDER: " + json.dumps([{k: r.get(k) for k in ("id", "day", "hour", "format", "caption", "purpose", "needs_confirmation")} for r in rows])[:7000],
                         images=[str(g)] if g else [], edition=eid, avoid_family=prod_family)
        revised = False
        if crit.get("verdict") == "revise":
            pl2 = crew.call("publication_director", brief + "\nA CRITIC FROM ANOTHER HOUSE JUDGED YOUR PLAN. Address the problems (keep what they said to protect; you may disagree and say why in `concept`):\n" + json.dumps(crit)[:3500] + "\nYOUR PLAN: " + json.dumps(pl)[:6000], edition=eid)
            if not validate(pl2, cat): pl, revised = pl2, True; rows = expand(pl, cat); grid_preview(rows, edir)
    out = {"verdict": crit.get("verdict") if crit.get("verdict") in ("thin",) else pl.get("verdict", "ready"), "plan": pl, "critic": crit, "revised_after_critic": revised, "posts": rows, "grid_preview": "publication/grid_preview.png" if g else None,
           "timezone": "needs confirmation: hours are the owner's local time", "left_out": pl.get("left_out", [])}
    d = edir / "publication"; d.mkdir(parents=True, exist_ok=True); (d / "rollout.json").write_text(json.dumps(out, indent=1)); return out

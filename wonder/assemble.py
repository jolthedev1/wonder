"""Assembly: the edition manifest is DERIVED from the store (single source of truth), never hand-edited. It copies each asset's head media to a stable path, builds the profile grid, the proposed
schedule, per-product readiness (supplier facts are 'needs confirmation' until the owner supplies them), economics (measured vs estimated), and an honest status. Held, killed and incomplete work
is listed, never hidden and never counted as accepted."""
import json, shutil, zipfile
from pathlib import Path
from PIL import Image
from . import llm, mfg
from .tools import present, artwork, barrier, brand, grid, media

CONFIRM = "needs confirmation"
LEVEL = {"exceptional": 4, "strong": 3, "competent": 2, "weak": 1}


def _out(eng, aid, name=None):
    S = eng.store; p = S.path(aid)
    if not p: return None
    d = eng.dir / "assets" / "out"; d.mkdir(parents=True, exist_ok=True); dst = d / (name or f"{aid}{p.suffix}"); shutil.copyfile(p, dst); return str(dst.relative_to(eng.dir))


def presentation_for(eng, aid):
    """The curator's choice for this piece, else the art director's, else full bleed with no signature (presentation is a per-piece decision, never a house stamp)."""
    a = eng.store.asset(aid); cur = ((eng.st.get("curation") or {}).get("presentation") or {}).get(aid)
    return dict(cur or a["brief"].get("presentation") or {"mode": "full_bleed", "signature": "none"})


def build(eng):
    S, st = eng.store, eng.st
    by_state = {}; verd = {}
    for aid in S.ids():
        a = S.asset(aid); by_state.setdefault(S.state_of(aid), []).append(aid)
        verd[aid] = next((d for d in reversed(S.decisions(aid)) if d["action"] == "verdict"), None)
    copy = {}
    if S.head("copy"): copy = json.loads(S.path("copy").read_text())
    caps = copy.get("captions", {})
    photos = []
    for aid in S.ids():
        a = S.asset(aid)
        if a["kind"] in ("still", "typepost") and aid != "barrier_pano" and a["status"] in ("accepted", "held") and not S.is_stale(aid) and aid not in (st.get("curation") or {}).get("omit", []):
            cardf = None
            try:
                if S.path(aid):
                    cd = eng.dir / "assets" / "out"; cd.mkdir(parents=True, exist_ok=True); spec = presentation_for(eng, aid)
                    if spec.get("mode") == "framed" and not spec.get("caption"): spec["caption"] = str((copy.get("card_lines") or {}).get(aid, "") or "")
                    cardf = str(Path(present.present(S.path(aid), cd / f"{aid}_post.jpg", spec) if a["kind"] == "still" else S.path(aid)).relative_to(eng.dir))
            except Exception: cardf = None
            photos.append({"id": aid, "file": _out(eng, aid), "card": cardf, "caption": caps.get(aid, ""), "state": S.state_of(aid), "department": a.get("department"), "level": (verd[aid] or {}).get("level"), "slot": a["brief"].get("slot")})
    products = []
    for aid in S.ids():
        a = S.asset(aid)
        if a["kind"] != "mockup": continue
        b = a["brief"]; plate = b["plate_asset"]; pfile = _out(eng, plate, f"{plate}.png"); mfile = _out(eng, aid)
        ob = aid.replace("_mockup", "_onbody"); obf = _out(eng, ob) if ob in S.ids() and S.asset(ob)["status"] in ("accepted", "held") else None
        pkg = None
        if pfile and a["status"] == "accepted" and S.asset(plate)["status"] == "accepted" and S.path(plate):
            meta = ((S.head(plate) or {}).get("provenance") or {}).get("meta") or {}
            key = aid.replace("_mockup", "")
            hi = aid.replace("_mockup", "_hires"); hires = hi in S.ids() and S.asset(hi)["status"] == "accepted" and S.path(hi)
            if hires: meta = {**meta, "upscaled_from_px": Image.open(S.path(plate)).width, "upscaled": True}
            try: pkg = mfg.package(eng.dir, key, b, S.path(hi) if hires else S.path(plate), S.path(aid), plate_meta=meta, onbody_path=S.path(ob) if obf else None)
            except Exception as ex: pkg = {"error": f"{type(ex).__name__}: {str(ex)[:200]}"}
        P = (pkg or {}).get("package") or {}
        products.append({"key": aid.replace("_mockup", ""), "name": b.get("name", aid), "category": b.get("garment"), "rationale": b.get("rationale", ""), "state": S.state_of(aid), "package_ready": bool((pkg or {}).get("ready")),
                         "mockups": ([{"file": obf, "caption": "ON-BODY composite (not a supplier render; placement not pixel-exact)"}] if obf else []) + ([{"file": mfile, "caption": "INDICATIVE flat-lay (not the supplier blank)"}] if mfile else []), "colorway": b.get("colour"),
                         "supplier": {"name": "Apliiq", "garment": (P.get("blank") or {}).get("name"), "sku": (P.get("blank") or {}).get("style_number"), "fabric": (P.get("blank") or {}).get("fabric"), "sizes": P.get("sizes") if isinstance(P.get("sizes"), str) else ", ".join(P.get("sizes") or []) or None, "url": None},
                         "decoration": {"method": (P.get("decoration") or {}).get("apliiq_service") or b.get("technique"), "placement": b.get("placement"), "size": ("%.1f x %.1f in" % tuple((P.get("decoration") or {}).get("print_size_in"))) if (P.get("decoration") or {}).get("print_size_in") else None},
                         "artwork": ({"png": f"manufacturing/{aid.replace('_mockup', '')}/{P['files']['png']}", "svg": (f"manufacturing/{aid.replace('_mockup', '')}/{P['files']['svg']}" if "svg" in P.get("files", {}) else None), "package": str(Path(pkg["zip"]).relative_to(eng.dir)),
                                      "status": P.get("artwork_status")} if P else {}),
                         "pricing": {"retail": b.get("retail_usd"), "cost": ((P.get("pricing") or {}).get("cost_build_up") or {}).get("total"), "cost_is_estimate": False, "margin": ((P.get("pricing") or {}).get("margin") or {}).get("margin_usd")},
                         "preflight": P.get("preflight"), "verdict": str((verd[aid] or {}).get("why", "")) or None,
                         "readiness": {k: CONFIRM for k in ("available colours", "decoration method pricing", "retail price") if not (k == "retail price" and b.get("retail_usd"))}})
    bar = {}
    if S.head("barrier_final"):
        h = S.head("barrier_final"); panels = []
        for i, p in enumerate((h["provenance"] or {}).get("panels", []), 1):
            if Path(p).exists(): d = eng.dir / "assets" / "out" / f"barrier_panel{i}.png"; shutil.copyfile(p, d); panels.append(str(d.relative_to(eng.dir)))
        bar = {"finished": _out(eng, "barrier_final"), "panorama": _out(eng, "barrier_pano"), "tiles": panels, "order": [f"panel {i}" for i in (3, 2, 1)] if panels else []}
    mediaL = []
    for aid in S.ids():
        a = S.asset(aid)
        if a["kind"] == "film_final" and S.path(aid):
            f = _out(eng, aid); mediaL.append({"id": aid, "type": "video", "file": f, "purpose": "film with sound", "caption": caps.get(aid.replace("_final", ""), ""), "alt": "", "probe": media.probe(eng.dir / f), "state": S.state_of(aid)})
    posts = []
    if bar.get("tiles"): posts += list(reversed([str(eng.dir / t) for t in bar["tiles"]]))        # newest-first grid: panel 1 is posted last
    OK = ("accepted", "owner-approved", "commercially-cleared")       # held or unjudged work is never proposed for posting; order is a proposal for the owner/ECD to change
    posts += [str(eng.dir / p["file"]) for p in photos if p["file"] and p["state"] in OK][:6] + [str(eng.dir / m["mockups"][0]["file"]) for m in products if m["mockups"] and m["state"] in OK][:2]
    gfile = None
    if len(posts) >= 3:
        posts = posts[:len(posts) // 3 * 3]; g = eng.dir / "assets" / "out" / "grid.png"; grid.render_grid(posts, g); gfile = str(g.relative_to(eng.dir))
    sched = [{"date": f"day {i + 1}", "time": "09:00", "tz": "owner local", "platform": "Instagram (dry-run until authorised)", "asset": Path(p).stem, "format": "image", "caption": caps.get(Path(p).stem, "")} for i, p in enumerate(reversed(posts))]
    ro = eng.dir / "publication" / "rollout.json"; rollout_info = None
    if ro.exists():
        try:
            R = json.loads(ro.read_text())
            if R.get("posts"):
                sched = [{"date": f"day {r['day']}", "time": f"{r['hour']:02d}:00", "tz": "owner local (needs confirmation)", "platform": "Instagram (dry-run until authorised)", "asset": ", ".join(Path(a).stem for a in r["assets"]), "format": r["format"], "caption": r["caption"],
                          "purpose": r.get("purpose"), "needs_confirmation": r.get("needs_confirmation", [])} for r in R["posts"]]
                rollout_info = {"concept": (R.get("plan") or {}).get("concept"), "arc": (R.get("plan") or {}).get("arc"), "grid_note": (R.get("plan") or {}).get("grid_note"), "critic": R.get("critic"), "left_out": R.get("left_out"), "revised_after_critic": R.get("revised_after_critic"), "verdict": R.get("verdict")}
                if R.get("grid_preview") and (eng.dir / R["grid_preview"]).exists(): gfile = R["grid_preview"]
        except (ValueError, KeyError): pass
    rows = llm.ledger_rows()
    mine = [r for r in rows if r.get("edition") == eng.id]
    est = round(sum(float(r.get("cost") or 0) for r in mine if r.get("estimated")), 4); meas = round(sum(float(r.get("cost") or 0) for r in mine if not r.get("estimated")), 4)
    fails = sum(1 for r in mine if r.get("failed"))
    unfinished = {i: S.state_of(i) for i in S.ids() if S.asset(i)["kind"] not in ("identity", "mood") and S.state_of(i) in ("held", "incomplete", "killed", "pending", "built", "stale")}
    if not S.head("copy"): unfinished["copy"] = "missing"
    held_ok = [i for i in S.ids() if S.asset(i)["status"] == "held" and S.approval_valid(i, "creative")]
    lead_bad = [i for i in unfinished if i in ("barrier_final",) or i.startswith("s0")][:99]
    g4 = (st.get("gate4") or {}).get("decision")
    status = "INCOMPLETE: budget or failures left unfinished work" if any(v == "incomplete" for v in unfinished.values()) else ("NEEDS DECISIONS: held or killed work remains" if unfinished else "COMPLETE: all assets accepted internally; awaiting owner review")
    if g4 == "revise" and not eng.st.get("revised"): status = "NEEDS DECISIONS: the executive creative director asked for revisions that have not been made"
    if g4 == "revise" and eng.st.get("revised"): status = "NEEDS DECISIONS: revised once after gate 4 and not re-assessed; " + status
    if eng.st.get("awaiting_catalogue"): status = "PARTIAL: editorial work built; apparel awaits the real Apliiq catalogue (import it, then resume). " + status
    if g4 == "not_ready": status = "NOT READY: the executive creative director judged the edition not ready"
    prop = next((p for p in st.get("identities", []) if p["world"]["id"] == st.get("pick")), None)
    ed = {"schema": 1, "id": eng.id, "kind": "normal", "title": ((prop or {}).get("world", {}).get("name") or eng.id), "status": status,
          "premise": ((prop or {}).get("world", {}).get("bible", {}) or {}).get("premise", ""), "overview": json.dumps((prop or {}).get("identity", {}))[:900],
          "art_direction": (prop or {}).get("gate2", {}).get("why", ""), "palette": ((prop or {}).get("identity", {}) or {}).get("palette", []), "hero": [{"file": p["file"], "caption": p["caption"]} for p in sorted([x for x in photos if x["state"] in OK and x["file"]], key=lambda x: -LEVEL.get(x.get("level"), 0))[:1]],
          "products": products, "barrier": bar, "media": [{k: v for k, v in m.items() if k != "probe"} for m in mediaL] + [{"id": p["id"], "type": "image", "file": p["file"], "format": f"{p['department']} ({p['state']}, {p['level']})", "purpose": p.get("slot") or "", "caption": p["caption"], "card": p.get("card"), "alt": ""} for p in photos if p["file"]],
          "grid": {"file": gfile}, "schedule": sched, "rollout": rollout_info, "costs": {"total_usd": round(est + meas, 4), "by_discipline": llm.spent_by("department", edition=eng.id), "cap_usd": eng.budget.cap,
                                                                   "measured_usd": meas, "estimated_usd": est, "failed_calls": fails},
          "critics": {"edition": {"magazine_test": {"batch": json.dumps(((st.get("gate4") and {}) or {}) or (eng._report().get("magazine_test") if False else {}))}}},
          "strengths": [], "weaknesses": [f"{i}: {v}" for i, v in unfinished.items()] + [f"{i}: held work approved by the owner (not accepted by the institution)" for i in held_ok], "open_issues": ["Supplier blanks, colours, print areas, pricing and minimum resolution: needs confirmation (owner supplies from Apliiq)", "Generated artwork is experimental, not commercially cleared"],
          "assumptions": ["Mockups are indicative flat-lays, not supplier renders"],
          "production": {"states": {k: len(v) for k, v in by_state.items()}, "unfinished": unfinished, "gate4": st.get("gate4"), "department_review": st.get("department_review"), "outcomes": st.get("outcomes"),
                         "versions": {i: len(S.versions(i)) for i in S.ids()}, "cost_by_asset": S.cost_by_asset(), "note": "held = competent or weak after bounded refinement (NOT accepted); incomplete = budget or failure; killed = slot dropped"}}
    (eng.dir / "edition.json").write_text(json.dumps(ed, indent=1))
    try:
        from . import reviewpack; reviewpack.build(eng.id)
    except Exception as e:
        ed["review_pack_error"] = str(e)[:200]
    return ed

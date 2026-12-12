"""Wonder HQ core (local): owner decisions, refinement requests, product links, and the single 'next action' for each edition.
Decisions are append-only (editions/<id>/reviews/decisions.jsonl) and carry the manifest hash, so an approval always refers to a specific version;
if edition.json changes afterwards, earlier approvals show as stale. Refinement requests queue in reviews/refinements.jsonl for the agents (not yet consumed)."""
import hashlib, json, os, re, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EDITIONS = ROOT / "editions"
VERDICTS = ("approve", "reject", "refine", "note", "love", "like", "potential")


def _edir(eid):
    if not re.fullmatch(r"[\w.-]{1,80}", str(eid)) or not (EDITIONS / eid / "edition.json").is_file():
        raise ValueError("unknown edition")
    return EDITIONS / eid


def manifest_hash(eid):
    return hashlib.sha256((_edir(eid) / "edition.json").read_bytes()).hexdigest()[:12]


def _rows(p):
    out = []
    if p.exists():
        for l in p.read_text().splitlines():
            try:
                r = json.loads(l)
                if isinstance(r, dict): out.append(r)
            except ValueError:
                pass
    return out


def decide(eid, target, verdict, note=""):
    d = _edir(eid)
    if verdict not in VERDICTS or not re.fullmatch(r"[\w:.\- ]{1,80}", str(target)):
        raise ValueError("bad decision")
    row = {"ts": time.time(), "target": target, "verdict": verdict, "note": " ".join(str(note).split())[:2000], "manifest": manifest_hash(eid)}
    (d / "reviews").mkdir(exist_ok=True)
    with open(d / "reviews" / "decisions.jsonl", "a") as f:
        f.write(json.dumps(row) + "\n")
    if verdict == "refine":
        with open(d / "reviews" / "refinements.jsonl", "a") as f:
            f.write(json.dumps({**row, "status": "open"}) + "\n")
    return row


def state(eid):
    """Latest decision per target (with stale flag), links, open refinements."""
    d = _edir(eid); h = manifest_hash(eid)
    latest = {}
    for r in _rows(d / "reviews" / "decisions.jsonl"):
        latest[r["target"]] = {**r, "stale": r.get("manifest") != h}
    links = json.loads((d / "storefront" / "links.json").read_text()) if (d / "storefront" / "links.json").exists() else {}
    refs = [r for r in _rows(d / "reviews" / "refinements.jsonl") if r.get("status") == "open"]
    return {"manifest": h, "decisions": latest, "links": links, "open_refinements": len(refs), "v2": (d / "store").exists()}


def next_action(eid):
    d = _edir(eid)
    ed = json.loads((d / "edition.json").read_text())
    st = state(eid)
    dec = lambda t: (st["decisions"].get(t) or {})
    if st["open_refinements"]:
        return f"{st['open_refinements']} refinement request(s) waiting for Wonder's agents"
    if ed.get("kind") == "ideas":
        n, m = len(ed.get("ideas", [])), len([k for k in st["decisions"] if k.startswith("idea:")])
        return f"Mark the anonymous premises ({m} of {n} marked); results are revealed afterwards" if m < n else "All marked: ask Wonder to reveal which models and methods your taste favoured"
    if ed.get("kind") in ("pitches", "worlds"):
        n = len(ed.get("selected") or ed.get("pitches") or [])
        if not st["decisions"]:
            return "Review the proposals and tell Wonder which excite you (approve / reject / request change)"
        if not any(v["verdict"] == "approve" and not v["stale"] for v in st["decisions"].values()):
            return "No proposal approved yet: next step is a revised creative round (needs your spend authorisation)"
        return "A proposal is approved: authorise the next production stage"
    if ed.get("operator") and ed.get("stage") == "proposal":
        v = ed.get("validation") or {}
        return ("Review the proposal; select it for production when you are ready" if v.get("ok", True) else f"Proposal has {len(v.get('blockers', []))} blocking problem(s): see the Review Pack")
    if ed.get("operator") and not (ed.get("validation") or {}).get("ok", True):
        return f"{len((ed.get('validation') or {}).get('blockers', []))} blocking problem(s) to resolve (ask Wonder in the Studio, or see the Review Pack)"
    prods = [p.get("key") for p in ed.get("products", []) if isinstance(p, dict)]
    ok = [k for k in prods if dec(f"product:{k}").get("verdict") == "approve" and not dec(f"product:{k}").get("stale")]
    if prods and len(ok) < len(prods):
        return f"Approve the products ({len(ok)} of {len(prods)} approved)"
    unl = [k for k in prods if k not in st["links"]]
    if prods and unl:
        return f"Create the products in Apliiq, then link them here ({len(prods) - len(unl)} of {len(prods)} linked)"
    if dec("section:schedule").get("verdict") != "approve" or dec("section:schedule").get("stale"):
        return "Approve the publication schedule"
    return "Ready: the approved schedule can be executed (publisher not yet connected)"


def overview():
    out = []
    for p in sorted(EDITIONS.glob("*/edition.json")):
        try:
            ed = json.loads(p.read_text()); eid = p.parent.name
            thumb = None
            for cand in [(ed.get("hero") or [{}])[0].get("file") if ed.get("hero") else None,
                         next(iter((next(iter((ed.get("visuals") or {}).values()), {}).get("img") or {}).values()), None) if ed.get("visuals") else None,
                         ((ed.get("pitches") or [{}])[0].get("img") or {}).get("hero") if ed.get("pitches") else None]:
                if cand: thumb = f"/editions/{eid}/{cand}"; break
            out.append({"id": eid, "title": ed.get("title", eid), "kind": ed.get("kind", "edition"), "status": ed.get("status", ""), "operator": bool(ed.get("operator")), "stage": ed.get("stage"), "updated": p.stat().st_mtime,
                        "spend": (ed.get("costs") or {}).get("total_usd"), "next": next_action(eid) if (p.parent / "edition.json").exists() else "",
                        "pack": (p.parent / "review-pack.html").exists(), "thumb": thumb})
        except Exception as e:  # one broken edition must not hide the others
            out.append({"id": p.parent.name, "title": p.parent.name, "next": f"manifest problem: {type(e).__name__}"})
    return out


# ------------------------------------------------------------------ store-aware HQ (v2 editions): approvals bound to closure hashes, change requests as rebuild plans
def _store(eid):
    from .store import Store
    d = _edir(eid)
    if not (d / "store").exists(): raise ValueError("this edition has no asset store")
    return Store(d)


def approve_asset(eid, aid, axis="creative", note=""):
    """Owner approval of the CURRENT head and everything it was built from. Commercial approval requires creative approval first and is never implied by it."""
    S = _store(eid)
    if aid not in S.ids() or not S.head(aid): raise ValueError("nothing built to approve")
    if S.asset(aid)["status"] in ("pending", "killed", "incomplete"): raise ValueError(f"asset is {S.asset(aid)['status']}: it has no judged version to approve")
    if axis not in ("creative", "commercial"): raise ValueError("bad axis")
    if axis == "commercial" and not S.approval_valid(aid, "creative"): raise ValueError("approve creatively first")
    if S.is_stale(aid): raise ValueError("this asset is stale (an ancestor changed); rebuild before approving")
    return S.approve(aid, axis, by="owner", note=note)


def revoke_asset(eid, aid, axis="creative", note=""):
    S = _store(eid)
    if aid not in S.ids(): raise ValueError("unknown asset")
    return S.revoke(aid, axis, by="owner", note=note)


def change_plan(eid, aid, instruction):
    """Preview what an owner instruction would rebuild and roughly what it would cost. Nothing is changed or spent. The instruction is appended to the asset's brief as an OWNER REQUEST, which makes the
    asset and its descendants stale; the plan lists them (approvals on them become invalid automatically)."""
    S = _store(eid); a = S.asset(aid) if aid in S.ids() else None
    if not a: raise ValueError("unknown asset")
    desc = S.descendants(aid); est = {"still": 0.35, "plate": 0.3, "clip": 0.4, "mockup": 0.0, "barrier": 0.0, "sound": 0.0, "film_final": 0.0}
    cost = round(sum(est.get(S.asset(i)["kind"], 0.0) for i in [aid] + desc), 2)
    return {"asset": aid, "rebuild": [aid] + desc, "approvals_invalidated": [i for i in [aid] + desc if S.approval_valid(i, "creative") or S.approval_valid(i, "commercial")],
            "estimated_cost_usd": cost, "note": "estimate only; the guard enforces the real cap. Nothing is spent until you confirm."}


def target_assets(eid, target):
    """Map a pack target ('product:a1', an image path like assets/out/s03.png, or an asset id) to store asset ids."""
    S = _store(eid); t = str(target)
    if t in S.ids(): return [t]
    if t.startswith("product:"): k = t.split(":", 1)[1]; return [i for i in (f"{k}_plate", f"{k}_mockup", f"{k}_onbody") if i in S.ids()]
    stem = Path(t).stem
    return [stem] if stem in S.ids() else []


def propose_change(eid, text, target=None):
    """Turn a plain-language owner request into a TARGETED change plan (a model call by the art director role; costs a few cents under an authorised stage, nothing otherwise). The plan lists which asset briefs
    change and how, what must be preserved, and the rebuild set with an estimated cost: the owner confirms before anything is rebuilt. If the request is ambiguous the plan carries a question instead of guesses."""
    from . import crew
    S = _store(eid); ids = target_assets(eid, target) if target else [i for i in S.ids() if S.asset(i)["kind"] not in ("identity", "mood")]
    if not ids: raise ValueError("unknown target")
    ctx = {i: {k: v for k, v in S.asset(i)["brief"].items() if k not in ("variants",)} for i in ids[:14]}
    r = crew.call("change_planner", "OWNER CHANGE REQUEST. Decide which of these assets' briefs must change, and how: change only what the request needs and PRESERVE everything else (the owner's wording overrides the keep-best rule). "
                  "Return JSON {\"targets\": [{\"asset\": id, \"brief_patch\": {field: new value}, \"reason\": \"\"}], \"preserve\": [...], \"question\": null or a clarifying question if the request is ambiguous}.\n\n"
                  f"REQUEST: {str(text)[:800]}\n\nASSET BRIEFS: {json.dumps(ctx)[:7000]}", edition=eid)
    tg = [t for t in r.get("targets", []) if t.get("asset") in S.ids() and isinstance(t.get("brief_patch"), dict)]
    plan = [{"asset": t["asset"], "brief_patch": t["brief_patch"], "reason": t.get("reason", ""), **change_plan(eid, t["asset"], text)} for t in tg]
    rebuild = sorted({i for p in plan for i in p["rebuild"]})
    return {"request": text, "question": r.get("question"), "preserve": r.get("preserve", []), "plan": plan, "rebuild": rebuild, "estimated_cost_usd": round(sum(p["estimated_cost_usd"] for p in plan), 2), "applied": False}


def apply_proposal(eid, proposal, confirm=False, cap_usd=3.0):
    """Apply a confirmed proposal: patch briefs (each patch recorded as an owner decision), then rebuild only stale assets within an ADDITIONAL cap. Not confirmed = nothing changes."""
    if not confirm: return {**proposal, "applied": False}
    S = _store(eid)
    for p in proposal["plan"]:
        a = S.asset(p["asset"])
        if not a: continue
        S.put_asset(p["asset"], a["kind"], {**a["brief"], **p["brief_patch"], "owner_request": proposal["request"]}, a["parents"], a.get("soft_parents", ()), department=a.get("department"))
        S.decide(p["asset"], "owner_change", proposal["request"], by="owner", patch=p["brief_patch"])
    return apply_change(eid, proposal["plan"][0]["asset"] if proposal["plan"] else "", proposal["request"], confirm=True, cap_usd=cap_usd, _already_patched=True) if proposal["plan"] else {"applied": True, "rebuilt": False}


def apply_change(eid, aid, instruction, confirm=False, cap_usd=2.0, _already_patched=False):
    """With confirm=True: record the owner instruction, update the brief, and rebuild ONLY stale assets under a bounded budget. Owner instruction overrides the keep-best rule: the newest version becomes head.
    Spending still needs an authorised stage; without one the rebuild is refused by the guard and the asset is left pending (instruction recorded)."""
    plan = change_plan(eid, aid, instruction)
    if not confirm: return {**plan, "applied": False}
    from . import engine
    S = _store(eid); a = S.asset(aid); instr = " ".join(str(instruction).split())[:1000]
    if not _already_patched: S.put_asset(aid, a["kind"], {**a["brief"], **({"prompt": a["brief"]["prompt"] + f" OWNER REQUEST: {instr}"} if "prompt" in a["brief"] else {}), "owner_request": instr}, a["parents"], a.get("soft_parents", ()), department=a.get("department"))
    if not _already_patched: S.decide(aid, "owner_change", instr, by="owner")
    from . import llm
    e = engine.Engine(eid, cap_usd=llm.spent_upper(llm.stage_now() if hasattr(llm, 'stage_now') else ('mock' if llm.mock() else os.environ.get('WONDER_STAGE', 'none')), edition=eid) + cap_usd, root=_edir(eid).parent)   # cap_usd is ADDITIONAL to what the edition already spent
    try: e._build_all()
    except Exception as ex: return {**plan, "applied": True, "rebuilt": False, "error": f"{type(ex).__name__}: {str(ex)[:200]}"}
    vs = [v for v in S.versions(aid) if v.get("file")]          # only versions that have media
    if vs and S.head(aid)["n"] != vs[-1]["n"]:
        S.set_head(aid, vs[-1]["n"], "owner instruction overrides keep-best", by="owner"); S.set_status(aid, "held", "owner-forced version: not yet judged by a critic")
        try: e._build_all()                 # descendants rebuild from the overridden head
        except Exception as ex: return {**plan, "applied": True, "rebuilt": False, "error": f"{type(ex).__name__}: {str(ex)[:200]}"}
    from . import assemble; assemble.build(e)
    return {**plan, "applied": True, "rebuilt": True}


def proposals_pick(eid, world_id):
    d = _edir(eid); st = json.loads((d / "engine_state.json").read_text())
    if not any(p["world"]["id"] == world_id for p in st.get("identities", [])): raise ValueError("unknown proposal")
    st["pick"] = world_id; st["pick_source"] = "owner via HQ"; tmp = d / f"engine_state.{os.getpid()}.tmp"; tmp.write_text(json.dumps(st, indent=1)); tmp.replace(d / "engine_state.json")
    return {"picked": world_id, "next": "authorise the production stage and cap, then run the engine"}

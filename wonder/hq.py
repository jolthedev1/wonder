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
            cand = (ed.get("hero") or [{}])[0].get("file") if ed.get("hero") else None
            if cand: thumb = f"/editions/{eid}/{cand}"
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

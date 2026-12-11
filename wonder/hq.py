"""Wonder HQ core (local): owner decisions, refinement requests, product links, and the single 'next action' for each edition.
Decisions are append-only (editions/<id>/reviews/decisions.jsonl) and carry the manifest hash, so an approval always refers to a specific version;
if edition.json changes afterwards, earlier approvals show as stale. Refinement requests queue in reviews/refinements.jsonl for the agents (not yet consumed)."""
import hashlib, json, re, time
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
    return {"manifest": h, "decisions": latest, "links": links, "open_refinements": len(refs)}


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
            out.append({"id": eid, "title": ed.get("title", eid), "kind": ed.get("kind", "edition"), "status": ed.get("status", ""),
                        "spend": (ed.get("costs") or {}).get("total_usd"), "next": next_action(eid) if (p.parent / "edition.json").exists() else "",
                        "pack": (p.parent / "review-pack.html").exists(), "thumb": thumb})
        except Exception as e:  # one broken edition must not hide the others
            out.append({"id": p.parent.name, "title": p.parent.name, "next": f"manifest problem: {type(e).__name__}"})
    return out

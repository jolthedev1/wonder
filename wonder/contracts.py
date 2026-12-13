"""OPERATING MODES AND DELIVERABLE CONTRACTS (Notion page 05 task table, page 09 packets). Deterministic checks only: what must exist when the director
says it is finished. They never prescribe how to get there; the director decides that. An unmet contract is not a dead end: the director may finish
with incomplete=true and say exactly what is missing (page 05: "complete or explicitly incomplete").

The director declares the mode at the start of a session (task_declare); the mode also sets two hard rules:
  ideas       no paid media (page 05: "no media spend unless authorized")
  end_to_end  only when the owner explicitly delegated selection for this session (page 12 approval matrix)"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

MODES = {
    "ideas":      {"owner_request": "Give me ideas", "deliverable": "an idea shortlist in the final report: premise, appeal, differentiation, depth, rough product potential", "paid_media": False},
    "proposals":  {"owner_request": "Show me ideas / editions", "deliverable": "1-3 proposal packets (page 09): actual visuals, preliminary apparel and Chapter Barrier, mosaic with neighbours, independent critique, production estimate", "paid_media": True},
    "edition":    {"owner_request": "Make the pictures of the idea I picked (Studio)", "deliverable": "the edition's Chapter Barrier and the owner's number of placed posts, the real profile rendered, an independent critique of the actual grid, built; no apparel yet", "paid_media": True},
    "apparel":    {"owner_request": "Design the apparel range (Studio: counts per garment type)", "deliverable": "the requested number of designs per garment type, each defined on an exact catalogue blank and checked, varied in blank, colour and technique as well as design; built", "paid_media": True},
    "renders":    {"owner_request": "Render the picked SKUs (Studio)", "deliverable": "for each picked SKU the requested renders (product photo and/or on-model), faithful to the mockup, accepted after inspection", "paid_media": True},
    "production": {"owner_request": "Produce this (selected) edition", "deliverable": "the full edition packet (page 09), complete or visibly incomplete", "paid_media": True},
    "end_to_end": {"owner_request": "Create an edition end to end (explicitly delegated)", "deliverable": "a full edition packet from a concept the director chose; owner review, no release", "paid_media": True, "needs_delegation": True},
    "asset":      {"owner_request": "Design a hat / make a film / one asset", "deliverable": "the actual usable asset (accepted, inspected) and its package where relevant; no edition gate", "paid_media": True},
    "change":     {"owner_request": "Change this", "deliverable": "a new version beside the untouched incumbent, before/after, affected approvals named", "paid_media": True},
    "curate":     {"owner_request": "Review / curate", "deliverable": "recorded decisions on actual outputs and a revised mosaic", "paid_media": True},
    "prepare":    {"owner_request": "Prepare / publish", "deliverable": "dry-run preparation only (validated packet, storefront preview, schedule); live actions are the owner's, separately", "paid_media": False},
}
PAID_MEDIA_TOOLS = {"image_generate", "image_edit", "film_make", "render_make"}   # film_make only when method='generate' (checked in the toolkit)


def describe():
    return {k: {kk: v[kk] for kk in ("owner_request", "deliverable")} | ({"needs_delegation": True} if v.get("needs_delegation") else {}) for k, v in MODES.items()}


def _ed(eid):
    f = ROOT / "editions" / eid / "edition.json"
    return json.loads(f.read_text()) if f.exists() else None


def _fresh(eid):
    """The built manifest must be newer than the draft it was built from."""
    d, e = ROOT / "editions" / eid / "draft.json", ROOT / "editions" / eid / "edition.json"
    return e.exists() and e.stat().st_mtime >= d.stat().st_mtime - 1


def _session_log(eid, sid):
    f = ROOT / "editions" / eid / "log.jsonl"
    return [json.loads(l) for l in f.read_text().splitlines() if l.strip() and json.loads(l).get("session") == sid] if f.exists() else []


def check(mode, s, report=""):
    """Unmet items of the mode's contract for session s (a session dict). [] = met."""
    from . import llm, toolkit
    if mode not in MODES: return [f"no task mode declared (task_declare) or unknown mode '{mode}'"]
    eds = [e for e in s.get("editions", []) if toolkit._is_op(e)]; sid = s["id"]; miss = []
    if mode == "ideas" and s.get("project"):
        from . import flow
        try: mine = [i for i in flow.load(s["project"])["ideas"] if i.get("session") == sid]
        except ValueError: mine = []
        if not mine: miss.append("no ideas recorded for the owner (ideas_record)")
        if any(r.get("session") == sid and r.get("kind") in ("image", "video") for r in llm.ledger_rows()): miss.append("paid media was made in an ideas session")
    elif mode == "ideas":
        if len(str(report).strip()) < 200: miss.append("the report must carry the idea shortlist itself (premise, appeal, differentiation, depth, product potential)")
        if any(r.get("session") == sid and r.get("kind") in ("image", "video") for r in llm.ledger_rows()): miss.append("paid media was made in an ideas session")
    elif mode == "proposals":
        props = [e for e in eds if toolkit.draft(e).get("stage") == "proposal"]
        if not 1 <= len(props) <= 3: miss.append(f"1-3 proposals expected, found {len(props)}")
        for e in props:
            ed = _ed(e); d = toolkit.draft(e)
            if not ed or not _fresh(e): miss.append(f"{e}: not built since its last change (edition_build)"); continue
            miss += [f"{e}: {b}" for b in ed["validation"]["blockers"]]
            if not d.get("products"): miss.append(f"{e}: no preliminary apparel")
            if not (d.get("barrier") or {}).get("panels"): miss.append(f"{e}: no preliminary Chapter Barrier")
            if not d.get("production_estimate"): miss.append(f"{e}: no production estimate (edition_update production_estimate)")
    elif mode == "edition":
        from . import flow
        want = flow.load(s["project"])["direction"]["photos"] if s.get("project") else 9
        if not eds: miss.append("no edition in this session")
        for e in eds:
            d = toolkit.draft(e); n = len([p for p in d.get("pieces", []) if p.get("role") in ("hero", "post")])
            if n != want: miss.append(f"{e}: {n} posts placed; the owner asked for {want}")
            if not (d.get("barrier") or {}).get("panels"): miss.append(f"{e}: no Chapter Barrier")
            if not any(c.get("media") and toolkit.family(c.get("model")) != toolkit.family(c.get("director")) for c in d.get("critiques", [])): miss.append(f"{e}: no independent critique of the actual pictures")
            if not _fresh(e): miss.append(f"{e}: not built since its last change (edition_build)")
    elif mode == "apparel":
        from . import flow
        for e in eds:
            want = ((flow.load(s["project"])["apparel"].get(e) or {}).get("counts") if s.get("project") else None) or {}
            have = {}
            for p in toolkit.draft(e).get("products", []): have[p.get("garment")] = have.get(p.get("garment"), 0) + 1
            miss += [f"{e}: {have.get(g, 0)} {g} design(s); the owner asked for {n}" for g, n in want.items() if n and have.get(g, 0) < n]
            if not _fresh(e): miss.append(f"{e}: not built since its last change (edition_build)")
        if not eds: miss.append("no edition in this session")
    elif mode == "renders":
        from . import flow
        for e in eds:
            r = (flow.load(s["project"])["renders"].get(e) or {}) if s.get("project") else {}
            S = toolkit._store(e)
            for k in r.get("keys", []):
                for kind in r.get("kinds", []):
                    if not any(i.startswith(f"render_{k}_{kind}") and S.asset(i)["status"] == "accepted" for i in S.ids()): miss.append(f"{e}: no accepted {kind} render for {k}")
        if not eds: miss.append("no edition in this session")
    elif mode in ("production", "end_to_end"):
        prod = [e for e in eds if toolkit.draft(e).get("stage") == "production"]
        if not prod: miss.append("no edition in production in this session")
        for e in prod:
            ed = _ed(e)
            if not ed or not _fresh(e): miss.append(f"{e}: not built since its last change (edition_build)"); continue
            miss += [f"{e}: {b}" for b in ed["validation"]["blockers"]]
    elif mode == "asset":
        ok = [(e, a) for e in eds for a in toolkit._store(e).ids() if toolkit._store(e).asset(a)["status"] == "accepted"]
        if not ok: miss.append("no accepted asset (set_status accepted after inspecting it)")
    elif mode == "change":
        if not any(len(toolkit._store(e).versions(a)) > 1 for e in eds for a in toolkit._store(e).ids()): miss.append("no new version made beside an incumbent")
        if not any(any(n.get("session") == sid for n in toolkit.draft(e).get("process_notes", [])) for e in eds): miss.append("no process note stating before/after and affected approvals")
    elif mode == "curate":
        if not any(r.get("tool") in ("set_status", "place", "choose_version", "product_remove") for e in eds for r in _session_log(e, sid)): miss.append("no curation decision recorded")
    elif mode == "prepare":
        for e in eds:
            if not _ed(e) or not _fresh(e): miss.append(f"{e}: not built since its last change")
        if not eds: miss.append("no edition prepared")
    return miss

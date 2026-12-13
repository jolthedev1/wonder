"""THE STUDIO FLOW: how the owner makes an edition in HQ, step by step or A to Z.

    Direction -> Ideas -> (owner picks) -> Edition pictures (numbered grid) <-> feedback -> (owner approves)
              -> Apparel (counts per garment type) -> (owner picks designs) -> Renders (product + on-model) -> Pricing -> Launch panel

An edition PROJECT (projects/<id>/project.json) holds the owner's inputs between stages: the direction (words, reference images, photo count), the idea
shortlist and picks, numbered feedback, apparel counts, design picks and render choices. Every stage that needs imagination is ONE focused director
session (wonder/operate.py) with an instruction composed from those inputs; the director decides how. Code never makes creative choices here: it records
the owner's choices, composes instructions, checks deliverables (wonder/contracts.py), estimates cost from the real ledger, and adds up spend per stage.

A to Z (auto): the owner switches it on per project; that is the owner's explicit delegation of selection for that project (page 12). The director then
picks ideas and designs itself; nothing is published, ordered or sent anywhere. A schedule starts a fresh project from the same direction every N days."""
import json, os, re, time, uuid
from pathlib import Path
from . import llm, operate, toolkit

ROOT = Path(__file__).resolve().parent.parent
PROJECTS = ROOT / "projects"
STAGES = ("direction", "ideas", "edition", "apparel", "renders", "pricing", "launch")
GARMENTS = ("tee", "crewneck", "hoodie", "cap")
PHOTO_CHOICES = (3, 6, 9, 12, 15, 18)
RENDER_KINDS = ("product", "model")


# ------------------------------------------------------------------ storage
def _dir(pid):
    if not (isinstance(pid, str) and re.fullmatch(r"[a-z0-9][a-z0-9-]{2,60}", pid) and (PROJECTS / pid / "project.json").exists()): raise ValueError("unknown project")
    return PROJECTS / pid


def load(pid): return json.loads((_dir(pid) / "project.json").read_text())


def _save(p):
    p["updated"] = time.time(); f = PROJECTS / p["id"] / "project.json"; tmp = f.with_name(f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(p, indent=1)); os.replace(tmp, f); return p


def _edit(pid, fn):
    import fcntl
    lk = open(_dir(pid) / ".lock", "w"); fcntl.flock(lk, fcntl.LOCK_EX)
    try: p = load(pid); r = fn(p); _save(p); return r if r is not None else p
    finally: lk.close()


def projects():
    out = []
    for f in sorted(PROJECTS.glob("*/project.json"), key=lambda f: f.stat().st_mtime, reverse=True):
        try: out.append(summary(json.loads(f.read_text())))
        except (OSError, ValueError, KeyError): continue
    return out


DIRECTION = {"brief": "", "avoid": "", "refs": [], "photos": 9, "ideas": 6, "pick": 1}


def create(title, direction=None):
    pid = (re.sub(r"[^a-z0-9]+", "-", str(title or "edition").lower()).strip("-")[:30] or "edition") + "-" + uuid.uuid4().hex[:4]
    (PROJECTS / pid).mkdir(parents=True)
    p = {"id": pid, "title": str(title or "Untitled edition")[:120], "created": time.time(), "direction": dict(DIRECTION), "ideas": [], "editions": {},
         "feedback": [], "apparel": {}, "renders": {}, "sessions": [], "auto": {"on": False, "schedule": None, "log": []}}
    _save(p)
    return set_direction(pid, **(direction or {})) if direction else p


def set_direction(pid, brief=None, avoid=None, refs=None, photos=None, ideas=None, pick=None, title=None):
    def f(p):
        d = p["direction"]
        if brief is not None: d["brief"] = str(brief)[:4000]
        if avoid is not None: d["avoid"] = str(avoid)[:2000]
        if refs is not None: d["refs"] = [r for r in (str(x)[:200] for x in refs) if _ref_ok(r)][:24]
        if photos is not None:
            if int(photos) not in PHOTO_CHOICES: raise ValueError(f"photos per edition: one of {PHOTO_CHOICES} (whole rows of the grid)")
            d["photos"] = int(photos)
        if ideas is not None: d["ideas"] = max(2, min(int(ideas), 12))
        if pick is not None: d["pick"] = max(1, min(int(pick), 3))
        if title: p["title"] = str(title)[:120]
    return _edit(pid, f)


def _ref_ok(r):
    """A reference is the owner's: a reference-library id (knowledge/references) or an image the owner uploaded to this project."""
    if r.startswith("projects/"): return (ROOT / r).is_file() and ".." not in r
    return r in {x["id"] for x in reference_library()}


def reference_library():
    try: rows = json.loads((ROOT / "knowledge" / "references" / "manifest.json").read_text())
    except (OSError, ValueError): return []
    return [{"id": r["id"], "url": "/knowledge/references/" + r["file"], "path": "knowledge/references/" + r["file"], "polarity": r.get("polarity"), "shows": r.get("shows", ""), "note": r.get("owner_note", "")}
            for r in rows if (ROOT / "knowledge" / "references" / r["file"]).exists()]


def add_upload(pid, name, data):
    """An image the owner adds to the mood board (bytes from HQ). Kept in the project; never sent anywhere except as a reference to the director's models."""
    ext = Path(str(name)).suffix.lower()
    if ext not in (".jpg", ".jpeg", ".png", ".webp"): raise ValueError("images only: jpg, png or webp")
    if not 1000 < len(data) <= 12 * 1024 * 1024: raise ValueError("image must be under 12 MB")
    d = _dir(pid) / "refs"; d.mkdir(exist_ok=True); f = d / f"{uuid.uuid4().hex[:8]}{ext}"; f.write_bytes(data)
    rel = str(f.relative_to(ROOT)); _edit(pid, lambda p: p["direction"]["refs"].append(rel) if len(p["direction"]["refs"]) < 24 else None); return rel


# ------------------------------------------------------------------ sessions
def _launch(pid, stage, instruction, cap_usd=None, edition=None, delegated=False, **meta):
    s = operate.create(instruction, cap_usd=cap_usd, edition=edition, delegated=delegated, meta={"project": pid, "stage": stage, **meta})
    _edit(pid, lambda p: p["sessions"].append({"sid": s["id"], "stage": stage, "edition": edition, "ts": time.time(), **meta}))
    return operate.start_background(s["id"])


def _direction_text(p):
    d = p["direction"]; refs = d.get("refs") or []
    return ("THE OWNER'S DIRECTION FOR THIS EDITION\n" + (d["brief"] or "(no words: work from Wonder's guidance and the references)")
            + (f"\nAvoid: {d['avoid']}" if d.get("avoid") else "")
            + (f"\nThe owner's mood board (SEE them with inspect before deciding anything; they set the vibe, not the content): {', '.join(refs)}" if refs else ""))


def _busy(p, stage=None, edition=None):
    live = {s["id"]: s for s in operate.overview()}
    return [x for x in p["sessions"] if (stage is None or x["stage"] == stage) and (edition is None or x.get("edition") == edition)
            and (live.get(x["sid"]) or {}).get("status") in ("queued", "running")]


def run_ideas(pid, cap_usd=None, delegated=False):
    p = load(pid)
    if _busy(p, "ideas"): raise ValueError("ideas are already being made for this project")
    d = p["direction"]; more = [i for i in p["ideas"] if not i.get("picked")]
    text = (f"Give the owner {d['ideas']} edition ideas for Wonder (task mode: ideas; no paid media).\n\n{_direction_text(p)}\n\n"
            f"Record the shortlist with ideas_record(project='{pid}', ideas=[...]) — each idea: title, premise, appeal (why people will love it), differentiation "
            "(against the Edition Register), depth (how it carries a whole edition), product_potential (what people would wear). The owner picks from what you record."
            + (f"\nThe owner already saw: {'; '.join(i['title'] for i in p['ideas'])[:1500]}. Make new ones." if p["ideas"] else ""))
    if delegated: text += f"\n\nA-TO-Z RUN: the owner delegated selection for this project. After recording, pick the strongest {d['pick']} with ideas_pick(project='{pid}', numbers=[...]) and say why in your report."
    return _launch(pid, "ideas", text, cap_usd=cap_usd, delegated=delegated)


def record_ideas(pid, ideas, session=None):
    """The director's shortlist (toolkit ideas_record). Numbers continue across rounds so the owner can say 'number 4'."""
    keep = ("title", "premise", "appeal", "differentiation", "depth", "product_potential")
    rows = [{k: str(i.get(k, ""))[:1500] for k in keep} for i in ideas if isinstance(i, dict) and str(i.get("title", "")).strip()]
    if not rows: raise ValueError("no ideas: each needs at least a title and a premise")
    def f(p):
        n = max([i["n"] for i in p["ideas"]] or [0])
        for k, r in enumerate(rows): p["ideas"].append({"n": n + k + 1, **r, "picked": False, "session": session, "ts": time.time()})
        return [n + k + 1 for k in range(len(rows))]
    return {"numbers": _edit(pid, f)}


def pick_ideas(pid, numbers, by="owner"):
    numbers = {int(n) for n in numbers}
    def f(p):
        have = {i["n"] for i in p["ideas"]}
        if not numbers or not numbers <= have: raise ValueError(f"pick from the recorded ideas: {sorted(have)}")
        for i in p["ideas"]:
            if i["n"] in numbers: i.update(picked=True, picked_by=by, picked_at=time.time())
    return _edit(pid, f)


def run_editions(pid, cap_usd=None, delegated=False):
    """One focused session per picked idea that has no edition yet (they run side by side)."""
    p = load(pid); made = {v.get("idea") for v in p["editions"].values()} | {x.get("idea") for x in _busy(p, "edition")}
    todo = [i for i in p["ideas"] if i.get("picked") and i["n"] not in made]
    if not todo: raise ValueError("pick at least one idea first (or its edition is already made or being made)")
    n = p["direction"]["photos"]; out = []
    for i in todo:
        text = (f"Make the pictures of this Wonder edition (task mode: edition): its Chapter Barrier and exactly {n} placed posts, as the owner will see them on the "
                f"profile grid. No apparel yet: that is a later stage.\n\nTHE IDEA THE OWNER PICKED (#{i['n']}): {i['title']}\n{i['premise']}\nAppeal: {i['appeal']}\nDepth: {i['depth']}\n\n"
                f"{_direction_text(p)}\n\nCreate the edition with edition_create (stage 'proposal'), make and inspect the pictures, place {n} posts, make the Chapter Barrier, "
                "render the real profile, get the independent critic's eye on the actual grid, build it (edition_build), and finish. The owner will review the grid post by post "
                "(numbered in reading order: 1 = the Chapter Barrier, then the posts) and send numbered feedback.")
        out.append(_launch(pid, "edition", text, cap_usd=cap_usd, delegated=delegated, idea=i["n"])["id"])
    return {"sessions": out}


def link_edition(pid, eid, idea=None):
    """operate.py calls this when a project's session creates an edition."""
    def f(p):
        p["editions"].setdefault(eid, {"idea": idea, "status": "making", "created": time.time()})
    try: _edit(pid, f)
    except ValueError: pass


def posts(eid):
    """The numbered grid as the owner sees it (reading order, top-left first): 1 = the Chapter Barrier (three tiles, one number), then each post."""
    if not toolkit._is_op(eid): raise ValueError("unknown edition")
    d = toolkit.draft(eid); ed = toolkit._edir(eid); out = []
    bar = (d.get("barrier") or {}).get("panels") or []
    if bar: out.append({"n": 1, "kind": "barrier", "asset": "barrier_final", "tiles": [f"/editions/{eid}/{t}" for t in bar], "caption": (d.get("barrier") or {}).get("title", "")})
    for p in [p for p in d.get("pieces", []) if p.get("role") in ("hero", "post")]:
        f = ed / "assets" / "posts" / f"{p['asset']}.jpg"
        if f.exists(): out.append({"n": len(out) + 1, "kind": p["role"], "asset": p["asset"], "tiles": [f"/editions/{eid}/assets/posts/{p['asset']}.jpg?v={int(f.stat().st_mtime)}"], "caption": p.get("caption", "")})
    return out


def feedback(pid, eid, text, numbers=None, cap_usd=None):
    """Numbered feedback ('2 and 5: warmer light') or overall. Goes to the director as a change session on the edition; the incumbents stay."""
    text = str(text or "").strip()
    if not text: raise ValueError("write what should change")
    p = load(pid)
    if eid not in p["editions"]: raise ValueError("that edition is not part of this project")
    grid = {x["n"]: x for x in posts(eid)}; numbers = sorted({int(n) for n in (numbers or []) if int(n) in grid})
    which = "; ".join(f"#{n} = {'the Chapter Barrier (barrier_final; remake via its panorama and barrier_make)' if grid[n]['kind'] == 'barrier' else 'asset ' + grid[n]['asset']}" for n in numbers)
    body = (f"The owner's feedback on edition {eid} (task mode: change).\n\n\"{text}\"\n\n" + (f"About these posts (numbered as the owner sees the grid): {which}.\n" if numbers else "About the edition as a whole.\n")
            + "Make new versions beside the incumbents (nothing is deleted), re-place them, re-render the profile, rebuild, and say what changed and why in a process note.")
    _edit(pid, lambda q: q["feedback"].append({"edition": eid, "numbers": numbers, "text": text[:2000], "ts": time.time()}))
    _edit(pid, lambda q: q["editions"][eid].update(status="revising"))
    return _launch(pid, "edition", body, cap_usd=cap_usd, edition=eid, feedback=True)


def approve_edition(pid, eid, note="", by="owner"):
    from . import hq, register
    p = load(pid)
    if eid not in p["editions"]: raise ValueError("that edition is not part of this project")
    hq.decide(eid, "edition", "approve", ("Pictures approved in the Studio flow. " + str(note or "")).strip() + (" (delegated A-to-Z run)" if by != "owner" else ""))
    register.update(eid, title=toolkit.draft(eid).get("title"), status="owner-selected", by=("owner (HQ)" if by == "owner" else "director (delegated by the owner)"), note="Edition pictures approved")
    return _edit(pid, lambda q: q["editions"][eid].update(status="approved", approved_at=time.time(), approved_by=by))


def run_apparel(pid, eid, counts, cap_usd=None, delegated=False):
    counts = {g: max(0, min(int((counts or {}).get(g) or 0), 8)) for g in GARMENTS}
    if not sum(counts.values()): raise ValueError("ask for at least one design")
    p = load(pid)
    if (p["editions"].get(eid) or {}).get("status") != "approved": raise ValueError("approve the edition's pictures first")
    want = ", ".join(f"{n} {g}{'s' if n > 1 else ''}" for g, n in counts.items() if n)
    text = (f"Design the apparel range for edition {eid} (task mode: apparel): {want}.\n\n"
            "Design each piece for its exact blank: search the live Apliiq catalogue (garments_search), choose the blank, colour and decoration it is made for, "
            "and check it (garment_check) BEFORE making the artwork. Vary the range: different blanks, colours, techniques and placements across pieces of the same type, "
            "as well as different designs. Use product_define for every piece (one key each; garment = tee, crewneck, hoodie or cap) and leave retail_usd empty: pricing is "
            "computed from fully burdened cost. Lettering and the wordmark are set by code (type_artwork). Get the critic's eye on the range as a whole, rebuild, and finish."
            f"\n\n{_direction_text(p)}")
    if delegated: text += f"\n\nA-TO-Z RUN: the owner delegated selection. After building, pick the designs you would sell with designs_pick(project='{pid}', edition='{eid}', keys=[...])."
    _edit(pid, lambda q: q["apparel"].setdefault(eid, {}).update(counts=counts, requested=time.time()))
    return _launch(pid, "apparel", text, cap_usd=cap_usd, edition=eid, delegated=delegated)


def pick_designs(pid, eid, keys, by="owner"):
    have = {x["key"] for x in toolkit.draft(eid).get("products", [])}
    keys = [k for k in dict.fromkeys(str(k) for k in keys) if k in have]
    if not keys: raise ValueError(f"pick from this edition's designs: {sorted(have)}")
    return _edit(pid, lambda q: q["apparel"].setdefault(eid, {}).update(picked=keys, picked_by=by, picked_at=time.time()))


def run_renders(pid, eid, kinds=RENDER_KINDS, provider="openrouter", cap_usd=None, delegated=False):
    from . import renders
    p = load(pid); keys = ((p["apparel"].get(eid) or {}).get("picked")) or []
    kinds = [k for k in kinds if k in RENDER_KINDS]
    if not keys: raise ValueError("pick the designs to render first")
    if not kinds: raise ValueError("choose product photos, model photos or both")
    prov = renders.provider(provider)
    text = (f"Make the product renders for edition {eid} (task mode: renders): for each SKU {', '.join(keys)}, " + " and ".join(
            {"product": "a clean product photograph (the garment alone, true to its blank, colour and decoration)", "model": "an on-model photograph (a person wearing it in the edition's world)"}[k] for k in kinds)
            + ". Use render_make (it conditions on the product's mockup and plate, and names the asset render_<key>_<kind>); inspect each against the mockup: the garment, colour, "
            f"placement and artwork must be faithful. Remake what is not. Provider: {prov['name']} ({prov['note']}).\n\n{_direction_text(p)}")
    _edit(pid, lambda q: q["renders"].setdefault(eid, {}).update(kinds=kinds, provider=prov["id"], keys=keys, requested=time.time()))
    return _launch(pid, "renders", text, cap_usd=cap_usd, edition=eid, delegated=delegated, provider=prov["id"])


# ------------------------------------------------------------------ cost: estimates before, spend after
FALLBACK = {"director_step": 0.30, "image": 0.03, "critic": 0.05}


def rates():
    """Average cost per director step, per image (the default model) and per critique, from the real ledger (fallbacks until there is history)."""
    rows = llm.ledger_rows()
    def avg(fn, k):
        xs = [float(r.get("cost") or 0) for r in rows if fn(r) and not r.get("estimated")]
        return (round(sum(xs) / len(xs), 4), len(xs)) if len(xs) >= 3 else (FALLBACK[k], 0)
    d = avg(lambda r: r.get("discipline") == "director", "director_step")
    i = avg(lambda r: r.get("kind") == "image" and float(r.get("cost") or 0) > 0, "image")
    c = avg(lambda r: r.get("tool") == "critique" or r.get("discipline") in ("critique", "critic"), "critic")
    return {"director_step": d[0], "image": i[0], "critic": c[0], "basis": {"director_step": d[1], "image": i[1], "critic": c[1]}}


def estimate(action, **k):
    """Expected cost of one owner action before it is pressed (low/high band). Uses the average of past sessions of the same kind when there are 3+."""
    r = rates(); D, I, C = r["director_step"], r["image"], r["critic"]
    n = int(k.get("photos") or 9); posts_ = max(1, len(k.get("numbers") or []) or 1); designs = max(1, int(k.get("designs") or 1)); skus = max(1, int(k.get("skus") or 1)); kinds = max(1, int(k.get("kinds") or 2))
    model = {"ideas": 6 * D, "edition": (14 + n) * D + (2 * n + 4) * I + 2 * C, "feedback": (6 + 2 * posts_) * D + 2 * posts_ * I + C,
             "apparel": (6 + 3 * designs) * D + 2 * designs * I + C, "renders": (3 + 2 * skus * kinds) * D + 2 * skus * kinds * I}.get(action)
    if model is None: raise ValueError("unknown action")
    past = _past(action) if action == "ideas" else []         # other stages scale with counts the owner sets, so the model is the honest basis
    usd = (sum(past) / len(past)) if len(past) >= 3 else model
    if action == "edition": usd *= int(k.get("count") or 1)
    return {"usd": round(usd, 2), "low": round(usd * 0.6, 2), "high": round(usd * 1.6, 2), "basis": f"ledger averages: ${D:.2f}/director step, ${I:.3f}/image, ${C:.2f}/critique" + (f"; {len(past)} past runs" if past else "")}


def _past(action):
    out = []
    for f in PROJECTS.glob("*/project.json"):
        try: p = json.loads(f.read_text())
        except (OSError, ValueError): continue
        out += [llm.spent_upper(session=x["sid"]) for x in p["sessions"] if x["stage"] == action and not x.get("feedback")]
    return [x for x in out if x > 0]


def spend(p):
    """Spend per stage for a project (every session it started), plus the total."""
    by = {s: 0.0 for s in STAGES}
    for x in p["sessions"]: by[x["stage"]] = by.get(x["stage"], 0.0) + llm.spent_upper(session=x["sid"])
    return {"by_stage": {k: round(v, 3) for k, v in by.items() if v}, "total": round(sum(by.values()), 3)}


# ------------------------------------------------------------------ what HQ shows
def stage_of(p):
    """Where the project is: the first stage still waiting for something."""
    if not p["ideas"]: return "ideas" if p["direction"].get("brief") or p["direction"].get("refs") else "direction"
    if not any(i.get("picked") for i in p["ideas"]) or not p["editions"]: return "ideas" if not any(i.get("picked") for i in p["ideas"]) else "edition"
    eds = p["editions"]
    if not any(v.get("status") == "approved" for v in eds.values()): return "edition"
    ap = [e for e, v in eds.items() if v.get("status") == "approved"]
    if not any((p["apparel"].get(e) or {}).get("picked") for e in ap): return "apparel"
    if not any(p["renders"].get(e) for e in ap): return "renders"
    return "pricing"


def summary(p):
    live = {s["id"]: s for s in operate.overview()}
    running = [x for x in p["sessions"] if (live.get(x["sid"]) or {}).get("status") in ("queued", "running")]
    waiting = [x for x in p["sessions"] if (live.get(x["sid"]) or {}).get("status") in ("awaiting_owner", "paused")]
    thumb = None
    for e in p["editions"]:
        g = posts(e) if toolkit._is_op(e) else []
        if g: thumb = g[min(1, len(g) - 1)]["tiles"][0]; break
    return {"id": p["id"], "title": p["title"], "stage": stage_of(p), "updated": p.get("updated"), "running": len(running), "waiting": len(waiting),
            "ideas": len(p["ideas"]), "editions": len(p["editions"]), "spend": spend(p)["total"], "auto": p["auto"].get("on"), "thumb": thumb}


def view(pid):
    from . import renders
    p = load(pid); live = {s["id"]: s for s in operate.overview()}
    sessions = [{**x, **{k: (live.get(x["sid"]) or {}).get(k) for k in ("status", "why", "question", "report", "incomplete", "missing", "spent_usd")}} for x in p["sessions"]]
    eds = {}
    for e, v in p["editions"].items():
        if not toolkit._is_op(e): continue
        d = toolkit.draft(e); ed = toolkit._edir(e)
        prods = []
        for x in d.get("products", []):
            m = ed / "store" / f"{x['key']}_mockup"
            mock = sorted(m.glob("v*.*"))[-1] if m.is_dir() and list(m.glob("v*.*")) else None
            prods.append({**x, "mockup": f"/editions/{e}/{mock.relative_to(ed)}" if mock else None, "price": price_for(x), "renders": _renders(e, x["key"])})
        eds[e] = {**v, "title": d.get("title"), "tagline": d.get("tagline", ""), "posts": posts(e), "products": prods,
                  "busy": bool(_busy(p, edition=e)) or any(x.get("edition") is None and x["stage"] == "edition" and x.get("idea") == v.get("idea") for x in _busy(p, "edition"))}
    return {**p, "stage": stage_of(p), "sessions": sessions, "editions_view": eds, "spend": spend(p), "references": reference_library(),
            "estimates": {"ideas": estimate("ideas"), "edition": estimate("edition", photos=p["direction"]["photos"], count=max(1, len([i for i in p["ideas"] if i.get("picked")]))),
                          "feedback_one": estimate("feedback", numbers=[1]), "feedback_all": estimate("feedback", numbers=[1, 2, 3])},
            "garments": GARMENTS, "photo_choices": PHOTO_CHOICES, "providers": renders.providers()}


def _renders(eid, key):
    S = toolkit._store(eid); out = []
    for kind in RENDER_KINDS:
        for i in S.ids():
            if i.startswith(f"render_{key}_{kind}"):
                f = S.path(i)
                if f: out.append({"kind": kind, "asset": i, "url": f"/editions/{eid}/{Path(f).resolve().relative_to(toolkit._edir(eid).resolve())}"})
    return out


def price_for(product):
    from . import pricing, garments
    return pricing.quote(garments.resolve(product.get("blank")), product.get("technique"), garment=product.get("garment"))


# ------------------------------------------------------------------ A to Z and the schedule
def set_auto(pid, on, schedule=None):
    """on: the owner delegates selection for THIS project; the flow then advances itself. schedule: {'every_days': N} starts a fresh project from this direction."""
    def f(p):
        p["auto"]["on"] = bool(on)
        if schedule is not None:
            if schedule and not 1 <= int(schedule.get("every_days", 0)) <= 60: raise ValueError("schedule: every 1 to 60 days")
            p["auto"]["schedule"] = ({"every_days": int(schedule["every_days"]), "cap_usd": float(schedule.get("cap_usd") or 0) or None, "next": time.time() + 86400 * int(schedule["every_days"])} if schedule else None)
        p["auto"]["log"].append({"ts": time.time(), "text": f"A to Z {'on' if on else 'off'}" + (f"; every {schedule['every_days']} days" if schedule else "")})
    return _edit(pid, f)


def advance(pid, cap_usd=None):
    """One step of an A-to-Z run: start whatever the project needs next, or nothing while a session is working. Returns what it did."""
    p = load(pid)
    if not p["auto"].get("on"): return None
    live = {s["id"]: s for s in operate.overview()}
    for x in p["sessions"]:
        st = (live.get(x["sid"]) or {}).get("status")
        if st in ("queued", "running"): return None
        if st in ("awaiting_owner", "paused", "failed"):
            _note(pid, f"stopped: a {x['stage']} session is {st} ({(live.get(x['sid']) or {}).get('why') or (live.get(x['sid']) or {}).get('question') or ''})"); set_auto(pid, False); return "stopped"
    stage = stage_of(p)
    if stage in ("direction", "ideas") and not p["ideas"]: run_ideas(pid, cap_usd, delegated=True); return "ideas"
    if stage == "ideas": _note(pid, "stopped: the director recorded ideas but picked none"); set_auto(pid, False); return "stopped"
    if stage == "edition":
        pending = [e for e, v in p["editions"].items() if v.get("status") != "approved"]
        if [i for i in p["ideas"] if i.get("picked") and i["n"] not in {v.get("idea") for v in p["editions"].values()}]: run_editions(pid, cap_usd, delegated=True); return "edition"
        for e in pending: approve_edition(pid, e, by="director (delegated)")
        return "approved"
    if stage == "apparel":
        for e, v in p["editions"].items():
            if v.get("status") == "approved" and not p["apparel"].get(e, {}).get("requested"): run_apparel(pid, e, p["auto"].get("counts") or {"tee": 2, "hoodie": 1, "cap": 1}, cap_usd, delegated=True); return "apparel"
        for e in p["apparel"]:
            if not p["apparel"][e].get("picked"): pick_designs(pid, e, [x["key"] for x in toolkit.draft(e).get("products", [])], by="director (delegated)")
        return "designs"
    if stage == "renders":
        for e, v in p["apparel"].items():
            if v.get("picked") and not p["renders"].get(e): run_renders(pid, e, cap_usd=cap_usd, delegated=True); return "renders"
    _note(pid, "finished: ready for the owner's review"); set_auto(pid, False); return "done"


def _note(pid, text): _edit(pid, lambda p: p["auto"]["log"].append({"ts": time.time(), "text": text}))


def tick():
    """The server calls this every minute: advance A-to-Z projects, and start scheduled ones that are due."""
    did = []
    for f in PROJECTS.glob("*/project.json"):
        try:
            p = json.loads(f.read_text()); pid = p["id"]
            if p["auto"].get("on"): r = advance(pid); did += [(pid, r)] if r else []
            sch = p["auto"].get("schedule")
            if sch and time.time() >= sch.get("next", 0):
                n = create(p["title"] + time.strftime(" (%d %b)"), {k: p["direction"][k] for k in ("brief", "avoid", "refs", "photos", "ideas", "pick")})
                set_auto(n["id"], True); _edit(pid, lambda q: q["auto"]["schedule"].update(next=time.time() + 86400 * sch["every_days"])); did.append((n["id"], "scheduled"))
        except Exception as e:                            # one broken project never stops the others
            did.append((f.parent.name, f"error: {type(e).__name__}: {str(e)[:120]}"))
    return did


# ------------------------------------------------------------------ launch: Apliiq designs for the picked SKUs (owner-authorised writes; never orders)
def apliiq(pid, eid, confirm=False):
    """Dry run by default: what Apliiq would get for each picked design and what is still unknown. confirm=True (the owner's button) uploads the artwork
    through a one-hour signed link and creates the design in Apliiq. Never places an order; nothing reaches Shopify."""
    from . import apliiq as A, publink
    p = load(pid); keys = (p["apparel"].get(eid) or {}).get("picked") or []
    if not keys: raise ValueError("pick designs first")
    ed = toolkit._edir(eid); out = {}
    for k in keys:
        if not (ed / "manufacturing" / k / "package.json").exists(): out[k] = {"dry_run": True, "unknown_or_blocking": ["no print package yet: the edition must be built after the design was defined"]}; continue
        try: out[k] = A.create_product(ed, k, host_fn=lambda path, *a: publink.link(path), confirm=confirm)
        except Exception as e: out[k] = {"dry_run": not confirm, "error": f"{type(e).__name__}: {str(e)[:300]}"}
    if confirm: _edit(pid, lambda q: q.setdefault("launch", {}).setdefault(eid, {}).update({k: {"ts": time.time(), **{x: v for x, v in r.items() if x in ("design_id", "variants", "error", "unknown_or_blocking")}} for k, r in out.items()}))
    return {"results": out, "public_links": bool(publink.base())}

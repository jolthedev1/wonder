"""The production engine: ONE resumable routine that runs the whole creative institution for one edition. Plain control flow over the store; every step is idempotent (recorded in engine_state.json),
so an interrupted run resumes where it stopped. The ECD makes the gate decisions; the owner chooses among 1-3 proposals (and sees an audit sample of what was rejected); production then runs each asset
through build.refine() with an allowance the ECD sets by potential. Budget exhaustion yields an INCOMPLETE edition, never silently lower-quality approved work.

  run(through='proposals')  -> origination, gate0, worlds, gate1, identities + mood frames, gate2, owner proposals (STOP: owner chooses)
  run(through='complete', pick=world_id) -> plan, produce, department review, copy, gate4, assemble, Review Pack"""
import fcntl, json, os, random, time
from pathlib import Path
from . import taste, build, critique, crew, disciplines, ecd, ledger, llm, origination, router, studio, variety, worlds
from .build import Budget, BudgetExhausted
from .store import Store
from .tools import barrier, brand, film, grid, present, sheet, sound

ROOT = Path(__file__).resolve().parent.parent
EDITIONS = ROOT / "editions"
FONT = ROOT / "brand" / "fonts" / "playfairdisplay_PlayfairDisplay-Italic[wght].ttf"


class Engine:
    def __init__(self, edition_id, cap_usd=12.0, seed=7, root=EDITIONS, crit=None, log=print, ledger_path=ledger.F, require_catalogue=None):
        self.id, self.dir = edition_id, Path(root) / edition_id; self.dir.mkdir(parents=True, exist_ok=True)
        self.store = Store(self.dir); self.budget = Budget(edition_id, cap_usd); self.seed = seed; self.explore = 4; self.crit = crit or critique; self.log = log; self.ledger_path = ledger_path; self.require_catalogue = (not llm.mock()) if require_catalogue is None else require_catalogue
        self.sf = self.dir / "engine_state.json"
        self.st = json.loads(self.sf.read_text()) if self.sf.exists() else {"done": [], "started": time.time(), "mock": llm.mock()}     # corrupt state raises: never silently start over
        if self.st.get("mock", False) != llm.mock(): raise RuntimeError(f"edition {edition_id} was started in {'mock' if self.st.get('mock') else 'real'} mode; refusing to resume across modes (use a new edition id)")

    # ------------------------------------------------------------------ state
    def _save(self): tmp = self.sf.with_suffix(f".{os.getpid()}.tmp"); tmp.write_text(json.dumps(self.st, indent=1)); tmp.replace(self.sf)

    def step(self, name, fn):
        if name in self.st["done"]: return self.st[name]
        with llm.tag(edition=self.id, department=name):
            out = fn()
        empty = out in (None, [], {}) or (isinstance(out, dict) and out.get("verdict") == "incomplete")
        if empty: self.log("step produced nothing; not cached", name); return out      # an empty/incomplete result must be retried after the owner authorises more, never frozen as done
        self.st[name] = out; self.st["done"].append(name); self._save(); self.log("step", name); self.st.setdefault("fresh", []).append(name); return out

    def reuse(self, other_id, steps=("premises", "gate0")):
        """Controlled re-run: adopt the completed TEXT steps of an earlier edition (same premises, same gate-0 selection) so only what changed (art direction, generation) is re-made and the comparison is fair."""
        src = json.loads((self.dir.parent / other_id / "engine_state.json").read_text())
        for s in steps:
            if s in src["done"] and s not in self.st["done"]: self.st[s] = src[s]; self.st["done"].append(s)
        self.st["reused"] = {"from": other_id, "steps": list(steps)}; self._save()

    def adopt_premises(self, premises, gate0, note="mosaic"):
        """Start production development from premises chosen elsewhere (the season mosaic): the origination and gate-0 steps are replaced by the owner's own selection."""
        for k, v in (("premises", premises), ("gate0", gate0)):
            if k not in self.st["done"]: self.st[k] = v; self.st["done"].append(k)
        self.st["adopted"] = {"from": note}; self._save()

    def decide(self, target, action, why, **extra): self.store.decide(target, action, why, by="ecd", **extra)

    # ------------------------------------------------------------------ phase 1: proposals
    def proposals(self):
        premises = self.step("premises", lambda: origination.generate(self.id, self.budget, seed=self.seed, log=self.log))
        if not premises: return self._stop("no premises were produced")
        prods = {p["by"] for p in premises}; judge = studio.make_judge(studio.pick_judge(["openai/x"] if "openai" in prods and len(prods) == 1 else [f"{b}/x" for b in prods][:3] or ["openai/x"]), edition=self.id)
        fresh0 = "gate0" not in self.st["done"]; g0 = self.step("gate0", lambda: ecd.gate0(premises, self.id, judge=judge))
        if fresh0: self.decide("edition", "gate0", g0.get("why", ""), decision=g0["decision"], selected=g0.get("selected"))
        if g0["decision"] != "go": return self._stop(f"gate 0: {g0['decision']}: {g0.get('why', '')}")
        sel = [p for p in premises if p["id"] in g0["selected"]][:self.explore]
        ws = self.step("worlds", lambda: [self._world(p) for p in sel])
        ws = [w for w in ws if w.get("gate1", {}).get("decision") == "go"]
        if not ws: return self._stop("gate 1: no world strong enough")
        prev = self.step("previews", lambda: [self._preview(w) for w in ws])
        props = self.step("identities", lambda: self._season(prev) or [{"rejected": True}])
        props = [p for p in props if not p.get("rejected")]
        if not props: return self._stop("profile gate: the curator and the profile critic found nothing that meets the standard")
        self.step("proposals_ready", lambda: self._proposals_manifest(props, premises, g0))
        return {"state": "awaiting_owner_choice", "proposals": [p["world"]["id"] for p in props], "spent": self.budget.spent()}

    def _world(self, p):
        pack = worlds.research_pack(p, self.id); b = worlds.bible(p, pack, self.id)
        w = {"id": p["id"], "premise": p, "pack": pack, "bible": b["bible"], "beats": b.get("beats", []), "thin": b.get("thin", ""), "apparel_hints": b.get("apparel_hints", []), "barrier": b.get("barrier", ""), "name": b["bible"].get("name", p["id"])}
        w["gate1"] = ecd.gate1({k: w[k] for k in ("name", "bible", "beats", "thin", "apparel_hints", "barrier")}, self.id); self.decide(f"world:{p['id']}", "gate1", w["gate1"].get("why", ""), decision=w["gate1"]["decision"])
        if w["gate1"]["decision"] == "revise" and w["gate1"].get("revise"):         # a revise verdict is a REQUEST, not a rejection: the world builder answers it once, then the ECD judges again
            try:
                self.budget.check(0.3, "world revision")
                b2 = worlds.bible(p, pack, self.id, revise_note=w["gate1"]["revise"], previous={k: w[k] for k in ("bible", "beats", "thin")})
                w2 = {**w, "bible": b2["bible"], "beats": b2.get("beats", []), "thin": b2.get("thin", ""), "apparel_hints": b2.get("apparel_hints", []), "barrier": b2.get("barrier", ""), "name": b2["bible"].get("name", w["name"]), "revised": True}
                w2["gate1"] = ecd.gate1({k: w2[k] for k in ("name", "bible", "beats", "thin", "apparel_hints", "barrier")}, self.id); self.decide(f"world:{p['id']}", "gate1_after_revision", w2["gate1"].get("why", ""), decision=w2["gate1"]["decision"])
                return w2
            except BudgetExhausted: pass
        return w

    # ---- exploratory previews + curation (owner mandate: the publication, judged as a real profile, is the product)
    def _preview(self, w, note=None, previous=None, tag="v1"):
        ap = worlds.preview({k: w[k] for k in ("name", "bible", "beats", "barrier", "apparel_hints")}, self.id, note=note, previous=previous)
        pieces = [p for p in (self._preview_piece(w["id"], p, tag) for p in ap["pieces"]) if p]
        self.decide(f"world:{w['id']}", "preview" if not note else "preview_redirected", (ap.get("identity") or {}).get("argument", ""), pieces=[p["tile"] for p in pieces])
        return {"world": w, "identity": ap.get("identity") or {}, "pieces": pieces, "redirected": bool(note)}

    def _preview_piece(self, wid, p, tag):
        """One preview piece: made by the medium-routed craft (heroes marked high potential get the cross-family tournament), presented as the art director or curator chose, then read blind."""
        S = self.store; tile = f"{wid}.{tag}.{p.get('id', 'p')}"; aid = "pv_" + tile.replace(".", "_"); pres = dict(p.get("presentation") or {})
        dept = p.get("department") or "photography"; brief = {**(p.get("brief") or {}), "potential": p.get("potential", "normal")}
        S.put_asset(aid, "mood", {**brief, "presentation": pres, "purpose": p.get("purpose"), "if_removed": p.get("if_removed")}, department=dept)
        try:
            with llm.tag(edition=self.id, department="preview", asset=aid):
                if pres.get("mode") == "typographic" or dept == "typographic":
                    post = present.present(None, S.root / aid / "_post.jpg", {**pres, "mode": "typographic"}); fam = None; model = "code"
                else:
                    self.budget.check(0.3 if brief["potential"] == "high" else 0.1, "preview piece")
                    craft = disciplines.ImageCraft(dept if dept in ("photography", "illustration", "graphic") else "photography"); ctx = {"store": S, "aid": aid, "budget": self.budget, "tried": []}
                    c = craft.make(brief, 0, ctx); S.add_version(aid, src=c["path"], ext=".png", model=c.get("model", ""), cost=c.get("cost", 0), estimated=True, notes=c.get("notes", ""), make_head=True)
                    post = present.present(c["path"], S.root / aid / "_post.jpg", pres); fam = craft.family; model = c.get("model")
                blind = {}
                try:
                    self.budget.check(0.03, "blind read"); b = self.crit.blind_read(post, edition=self.id, avoid_family=fam); blind = {k: b.get(k) for k in ("caption", "happening", "stop_scroll", "cliche", "comprehension", "confusing")}
                except BudgetExhausted: pass
        except (BudgetExhausted, llm.OutOfCredits): raise
        except Exception as ex:
            self.log("preview piece failed", aid, str(ex)[:120]); return None
        return {**p, "tile": tile, "aid": aid, "file": str(post), "model": model, "blind": blind, "edition": wid}

    def _season(self, prev):
        """The curator (with authority) and the independent profile critic, over the REAL profile: these previews among the owner's reference editions. At most two rounds."""
        from . import curator, profile
        eds = {x["world"]["id"]: x for x in prev}; refs = profile.reference_editions(); note = ""; verdict = {}; out = self.dir / "profile"; cur = {}
        def tiles():
            t = {p["tile"]: p["file"] for e in eds.values() for p in e["pieces"]}
            for r in refs: t.update({x["id"]: x["file"] for x in r["tiles"]})
            return t
        def info(): return {eid: {"name": e["world"]["name"], "premise": e["world"]["bible"].get("premise"), "art_direction": {k: e["identity"].get(k) for k in ("name", "argument", "traditions")}, "redirected": e["redirected"]} for eid, e in eds.items()}
        for rnd in (1, 2):
            try:
                self.budget.check(0.4, "curator")
                pieces = {p["tile"]: {**{k: p.get(k) for k in ("edition", "purpose", "if_removed", "presentation", "blind")}, "medium": (p.get("brief") or {}).get("medium"), "tradition": (p.get("brief") or {}).get("tradition")} for e in eds.values() for p in e["pieces"]}
                cur = curator.ask("proposals", pieces, tiles(), out, self.id, editions=info(), round_no=rnd, critic_note=note)
            except BudgetExhausted: break
            self.decide("season", f"curator_round{rnd}", cur.get("profile", ""), editions=cur.get("editions"), pieces={k: v.get("verdict") for k, v in cur["pieces"].items()}, commissions=len(cur["commission"]))
            self._apply_curation(eds, cur, rnd)
            if not eds: return []
            try:
                self.budget.check(0.3, "profile critic"); verdict = curator.judge(cur["arrangements"], tiles(), out, self.id, context="Edition ids are the prefix of each tile id before the first dot. Editions: " + json.dumps(info())[:3000])
            except BudgetExhausted: break
            self.decide("season", f"profile_gate{rnd}", verdict.get("why", ""), verdict=verdict.get("verdict"), keep=verdict.get("keep"), reject_all=verdict.get("reject_all"))
            if rnd == 2 or not (verdict.get("reject_all") or verdict.get("verdict") == "neither" or not verdict.get("keep") or verdict.get("undermine")): break
            note = verdict.get("for_curator", "") + " Undermining tiles: " + json.dumps(verdict.get("undermine"))[:1500]
        rec = {"curator": {k: v for k, v in cur.items() if k != "views"}, "critic": {k: v for k, v in verdict.items() if k != "views"}, "views": verdict.get("views"), "editions": {eid: {"name": e["world"]["name"], "identity": e["identity"], "pieces": e["pieces"]} for eid, e in eds.items()}}
        out.mkdir(parents=True, exist_ok=True); (out / "season.json").write_text(json.dumps(rec, indent=1, default=str))
        if not verdict or verdict.get("reject_all"): return []
        win = 1 if verdict.get("verdict") == "b" else 0; vw = (verdict.get("views") or [{}])[win]
        keep = [e for e in verdict.get("keep", []) if e in eds][:3]
        return [{"world": eds[e]["world"], "identity": eds[e]["identity"], "gate2": {"decision": "go", "why": str((verdict.get("editions") or {}).get(e, "")) + " | curator: " + str(((cur.get("editions") or {}).get(e) or {}).get("why", ""))},
                 "sheet": vw.get("phone", ""), "profile": vw, "preview": eds[e]["pieces"]} for e in keep]

    def _apply_curation(self, eds, cur, rnd):
        """Execute the curator's decisions: omit, re-present, replace via new commissions, redirect an edition's art direction once, reject editions."""
        for e in eds.values():
            keep = []
            for p in e["pieces"]:
                d = cur["pieces"].get(p["tile"]) or {}
                if d.get("verdict") in ("omit", "replace"): continue
                if d.get("presentation") and p.get("model") != "code":
                    S = self.store; base = S.path(p["aid"])
                    if base: p["presentation"] = d["presentation"]; p["file"] = str(present.present(base, S.root / p["aid"] / f"_post_r{rnd}.jpg", d["presentation"]))
                keep.append(p)
            e["pieces"] = keep
        for k, c in enumerate(cur["commission"]):
            eid = c.get("edition") or (str(c.get("replaces") or "").split(".")[0])
            if eid in eds:
                try: np = self._preview_piece(eid, {**c, "id": f"c{k + 1}"}, f"r{rnd}")
                except BudgetExhausted: break
                if np: eds[eid]["pieces"].append(np)
        for eid, d in list((cur.get("editions") or {}).items()):
            if eid not in eds: continue
            if d["verdict"] == "reject": self.decide(f"world:{eid}", "curator_reject", d.get("why", "")); eds.pop(eid); continue
            if d["verdict"] == "redirect" and not eds[eid]["redirected"] and d.get("redirect_note"):
                try: self.budget.check(0.6, "redirect"); eds[eid] = self._preview(eds[eid]["world"], note=d["redirect_note"], previous={"identity": eds[eid]["identity"], "pieces": [{k: p.get(k) for k in ("assignment", "purpose", "brief")} for p in eds[eid]["pieces"]]}, tag=f"d{rnd}")
                except BudgetExhausted: pass

    def _proposals_manifest(self, props, premises, g0):
        rng = random.Random(self.seed); culled = [p for p in premises if p["id"] not in g0["selected"]]; audit = rng.sample(culled, min(4, len(culled)))
        ed = {"schema": 2, "kind": "proposals", "id": self.id, "title": "Edition proposals", "status": "awaiting owner choice",
              "proposals": [{"id": p["world"]["id"], "name": p["world"]["name"], "premise": p["world"]["bible"].get("premise"), "identity": p["identity"], "why_this_identity": p["gate2"].get("why", ""), "mood_sheet": str(Path(p["sheet"]).relative_to(self.dir)) if p.get("sheet") else "", "profile": {k: str(Path(v).relative_to(self.dir)) for k, v in (p.get("profile") or {}).items()},
                             "preview": [{k: (str(Path(x[k]).relative_to(self.dir)) if k == "file" else x.get(k)) for k in ("tile", "file", "purpose", "if_removed", "presentation", "model")} for x in p.get("preview", [])],
                             "gate1": p["world"]["gate1"], "beats": p["world"]["beats"], "apparel_hints": p["world"]["apparel_hints"], "barrier": p["world"]["barrier"]} for p in props],
              "audit_sample": [{"id": a["id"], "premise": a["stranger"], "image": a.get("image")} for a in audit], "costs": self._costs()}
        (self.dir / "edition.json").write_text(json.dumps(ed, indent=1)); return {"path": "edition.json"}

    def _stop(self, why):
        self.st["stopped"] = why; self._save(); self.decide("edition", "stop", why)
        if not (self.dir / "edition.json").exists():      # HQ must be able to show WHY nothing is there
            (self.dir / "edition.json").write_text(json.dumps({"schema": 2, "kind": "stopped", "id": self.id, "title": self.id, "status": "STOPPED: " + why, "costs": self._costs()}, indent=1))
        return {"state": "stopped", "why": why, "spent": self.budget.spent()}

    # ------------------------------------------------------------------ phase 2: production
    def produce(self, pick):
        prop = next((p for p in self.st["identities"] if p["world"]["id"] == pick), None)
        if not prop: return self._stop(f"unknown proposal {pick}")
        if not self.st.get("pick_logged"):
            self.st["pick_logged"] = True; self._save(); self.decide("edition", "owner_pick", f"world {pick} (chosen via {self.st.get('pick_source', 'caller')})", by_owner=True)
        pl = self.step("plan", lambda: worlds.plan(prop["world"], prop["identity"], self.id))
        self.step("assets", lambda: self._create_assets(pl, prop))
        self._build_all()
        if not self._apparel_stage(pl, prop): return self.finish()          # awaiting the real supplier catalogue: a partial edition is presented honestly
        self.step("choices", lambda: self._record_choices(pl))
        self.step("department_review", self._department_review)
        cur = self.step("curation_pass", lambda: self._curate(pl, prop))
        if (cur or {}).get("reject"): self.decide("edition", "curator_reject", cur.get("why", ""))
        self.step("copy", lambda: self._write_copy(pl, prop))
        report = self.step("report", self._report)
        fresh4 = "gate4" not in self.st["done"]; g4 = self.step("gate4", lambda: (self.budget.check(0.1, "gate 4"), ecd.gate4(report, self.id))[1])
        if fresh4: self.decide("edition", "gate4", g4.get("why", ""), decision=g4["decision"])
        if g4["decision"] == "revise" and not self.st.get("revised"):
            self.st["revised"] = True; self._commission(g4.get("commissions", [])[:3]); self._build_all(); self._save()
        if "report" in self.st["done"]: self.step("rollout", self._rollout)
        return self.finish()

    def _rollout(self):
        from . import assemble, rollout
        try: self.budget.check(0.45, "release programming")
        except BudgetExhausted: return {"verdict": "incomplete"}
        assemble.build(self)                       # the manifest the director reads is derived from accepted work only
        r = rollout.plan(self.id, root=self.dir.parent)
        return {"verdict": r.get("verdict"), "posts": len(r.get("posts", [])), "critic": (r.get("critic") or {}).get("verdict")}

    def _apparel_stage(self, pl, prop):
        """Apparel is planned only against the REAL Apliiq catalogue (so nothing is designed that the supplier cannot make). Without it (real mode) the edition is PARTIAL and resumes here once the catalogue is imported."""
        from . import apliiq
        if self.require_catalogue and not apliiq.live_catalogue():
            self.st["awaiting_catalogue"] = True; self._save(); return False
        self.st.pop("awaiting_catalogue", None)
        apl = self.step("apparel_plan", lambda: self.budget.check(0.15, "apparel plan") or worlds.plan_apparel(prop["world"], prop["identity"], pl, self.id))
        self.st["apparel_plan"] = apl; self._save()
        self.step("apparel_assets", lambda: self._create_apparel(apl)); self._build_all(); return True

    def _create_assets(self, pl, prop):
        S = self.store; S.put_asset("identity", "identity", prop["identity"], department="art_direction")
        if not S.head("identity"): S.add_version("identity", data=json.dumps(prop["identity"], indent=1).encode(), ext=".json", make_head=True)
        for b in pl.get("bible", []):
            S.put_asset(f"bible_{b['id']}", "bible", {"prompt": b["prompt"], "medium": b.get("medium", "editorial fashion photograph"), "subject_kind": b.get("subject_kind"), "aspect": "4:5", "potential": "normal", "name": b.get("name")}, soft_parents=["identity"], department="photography")
        for s in pl["stills"]:
            pres = s.get("presentation") or {}
            if pres.get("mode") == "typographic" or s.get("department") == "typographic":      # a typographic post is set by code from the art director's words: no image model
                S.put_asset(s["id"], "typepost", {"presentation": {**pres, "mode": "typographic"}, "assignment": s.get("assignment"), "slot": s.get("slot"), "purpose": s.get("purpose"), "if_removed": s.get("if_removed"), "potential": "normal"}, soft_parents=["identity"], department="typographic"); continue
            cont = [f"bible_{c}" for c in (s["brief"].get("continuity") or []) if f"bible_{c}" in S.ids()]
            S.put_asset(s["id"], "still", {**s["brief"], "continuity": cont, "assignment": s.get("assignment"), "slot": s.get("slot"), "potential": s.get("potential", "normal"), "purpose": s.get("purpose"), "if_removed": s.get("if_removed"), "presentation": pres}, parents=cont, soft_parents=["identity"], department=s.get("department", "photography"))
        S.put_asset("barrier_pano", "still", {**pl["barrier"], "prompt": pl["barrier"]["prompt"], "aspect": "21:9", "potential": "high"}, soft_parents=["identity"], department="graphic")
        S.put_asset("barrier_final", "barrier", {"title": pl["barrier"].get("title", ""), "edition_label": pl["barrier"].get("edition_label", "")}, parents=["barrier_pano"], department="graphic")
        for f in pl["films"][:3]:
            S.put_asset(f["id"], "clip", {"still_asset": f["still"], "seconds": f.get("seconds", 4), "technique": f.get("technique"), "motion_prompt": f.get("motion_prompt", "")}, parents=[f["still"]], department="film")
            S.put_asset(f"{f['id']}_sound", "sound", {"plan": f.get("sound", {}), "seconds": f.get("seconds", 4)}, parents=[f["id"]], department="sound")
            S.put_asset(f"{f['id']}_final", "film_final", {"clip": f["id"], "sound": f"{f['id']}_sound"}, parents=[f["id"], f"{f['id']}_sound"], department="film")
        return {"assets": len(S.ids())}

    def _record_choices(self, pl):
        """Cross-edition choice ledger: what this edition chose (advisory memory for future art directors; never a rule)."""
        for s in pl["stills"]:
            b = s["brief"]; ledger.record(self.id, "still", {"medium": b.get("medium"), "recipe": b.get("recipe"), "aspect": b.get("aspect")}, s["id"], path=self.ledger_path)
        for a in self.st.get("apparel_plan", []): ledger.record(self.id, "apparel", {"garment": a.get("garment"), "technique": a.get("technique"), "content": a.get("content"), "colour": a.get("colour"), "blank": a.get("blank")}, a["id"], path=self.ledger_path)
        return {"recorded": len(pl["stills"]) + len(self.st.get("apparel_plan", []))}

    def _create_apparel(self, apl):
        S = self.store
        for a in apl[:6]:
            typed = bool(a.get("type_specs"))
            S.put_asset(f"{a['id']}_plate", "typeplate" if typed else "plate", {"prompt": a.get("plate_prompt", ""), "medium": a.get("medium", "vector emblem"), "technique": a.get("technique"), "aspect": "1:1", "potential": "normal", "assignment": a.get("rationale"),
                                                                                  **({"type_specs": a["type_specs"]} if typed else {}), "flat_art": bool(a.get("flat_art"))}, soft_parents=["identity"], department="apparel")
            mk = {k: a.get(k) for k in ("name", "garment", "colour", "colour_name", "blank", "placement", "technique", "content", "rationale", "variants", "print_width_in", "retail_usd")}
            S.put_asset(f"{a['id']}_mockup", "mockup", {**mk, "plate_asset": f"{a['id']}_plate"}, parents=[f"{a['id']}_plate"], department="apparel")
            if (a.get("technique") or "").lower() == "dtg" and not typed and not a.get("flat_art"):
                S.put_asset(f"{a['id']}_hires", "upscale", {"plate_asset": f"{a['id']}_plate", "potential": "normal", "aspect": "1:1", "medium": "", "assignment": "faithful 4K re-render of the accepted plate for print resolution"}, parents=[f"{a['id']}_plate"], department="apparel")
            if a.get("onbody"):
                S.put_asset(f"{a['id']}_onbody", "onbody", {"scene": a["onbody"].get("scene") if isinstance(a["onbody"], dict) else None, "plate_asset": f"{a['id']}_plate", "flat_asset": f"{a['id']}_mockup", "potential": "normal", "aspect": "4:5", "medium": "editorial fashion photograph"},
                           parents=[f"{a['id']}_plate", f"{a['id']}_mockup"], department="apparel")
        return {"apparel_assets": len(apl[:6])}

    CRAFTS = {"still": lambda d: disciplines.ImageCraft(d), "plate": lambda d: disciplines.PlateCraft(), "typeplate": lambda d: disciplines.TypePlateCraft(), "mockup": lambda d: disciplines.MockupCraft(), "clip": lambda d: disciplines.FilmCraft(),
              "bible": lambda d: disciplines.BibleCraft(), "onbody": lambda d: disciplines.OnBodyCraft(), "upscale": lambda d: disciplines.UpscaleCraft()}

    def _build_all(self):
        S = self.store; outcomes = self.st.setdefault("outcomes", {})
        todo = set(S.stale()) | {i for i in S.ids() if S.asset(i)["status"] in ("pending", "incomplete") and S.asset(i)["kind"] not in ("identity", "mood", "text")}   # half-built or budget-stopped work is retried
        for aid in [i for i in S.topo() if i in todo]:
            a = S.asset(aid); kind = a["kind"]
            if kind in ("identity", "mood"): continue
            bad = [p for p in a.get("parents", []) if S.asset(p) and S.asset(p)["status"] != "accepted"]
            if bad:
                S.set_status(aid, "held" if all(S.asset(p)["status"] in ("held", "killed") for p in bad) else "incomplete", f"parent(s) not accepted: {bad}"); outcomes[aid] = {"state": S.asset(aid)["status"], "reason": "parent not accepted"}; continue
            try:
                with llm.tag(edition=self.id, department=a.get("department"), asset=aid):
                    if kind in self.CRAFTS:
                        craft = self.CRAFTS[kind](a.get("department") or "photography")
                        al = ecd.allocate(a["brief"].get("potential", "normal"), self.budget.remaining(), craft.est_attempt)
                        nv = len(a["brief"].get("type_specs") or []) if kind == "typeplate" else (len(a["brief"].get("variants") or []) if kind == "mockup" else 0)
                        if nv: al.drafts = max(1, min(al.drafts, nv))          # deterministic crafts draw only the art director's own variants: no identical duplicates
                        outcomes[aid] = build.refine(S, aid, craft, self.budget, al, crit=self.crit)
                    else:
                        outcomes[aid] = self._derived(aid, a)
            except BudgetExhausted as e:
                S.set_status(aid, "incomplete", str(e)); outcomes[aid] = {"state": "incomplete", "reason": str(e)}
            self._save()

    def _derived(self, aid, a):
        S = self.store; kind = a["kind"]; b = a["brief"]
        if kind == "typepost":
            out = S.root / aid / "_t.jpg"; present.present(None, out, b["presentation"])
            S.add_version(aid, src=out, ext=".jpg", tool="present.typographic", provenance={"lettering": "code"}, make_head=True); S.set_status(aid, "accepted", "deterministic typographic post; words by the art director, set by code"); return {"state": "accepted"}
        if kind == "barrier":
            pano = S.path(a["parents"][0])
            if pano is None: S.set_status(aid, "incomplete", "no panorama"); return {"state": "incomplete"}
            out = S.root / aid / "_b.png"
            rep = brand.finish_barrier(pano, out, title=b.get("title", ""), edition_label=b.get("edition_label", ""), font_path=FONT)
            panels = barrier.slice_barrier(out, S.root / aid / "panels")
            S.add_version(aid, src=out, ext=".png", tool="brand.finish_barrier+slice", provenance={"lettering": "code", "panels": [str(p) for p in panels]}, make_head=True); S.set_status(aid, "accepted", "deterministic assembly; lettering by code"); return {"state": "accepted"}
        if kind == "sound":
            out = S.root / aid / "_s.wav"; plan = dict(b["plan"]); gen = (plan.get("generated") or {}).get("music")
            if gen and gen.get("prompt") and not self.st.get("no_generated_audio"):
                try:
                    self.budget.check(0.1, "generated music")
                    m = llm.audio(router.pick("", "music", None, ()), str(gen["prompt"])[:600] + " Instrumental, no vocals.", S.root / aid / "_music", discipline="sound", seconds=30, edition=self.id)
                    plan["stems"] = [{"path": m["path"], "t": 0, "gain": float(gen.get("gain", .45))}]
                except Exception as e: self.log(f"generated music unavailable ({type(e).__name__}); procedural sound only")
            r = disciplines.render_sound(plan, float(b.get("seconds", 4)), out)
            S.add_version(aid, src=r["path"], ext=".wav", tool="procedural", provenance={"lufs": r["lufs"], "true_peak_db": r["true_peak_db"], "hits": r["hit_times"]}, make_head=True)
            S.set_status(aid, "accepted" if r["ok"] else "held", f"loudness {r['lufs']} LUFS"); return {"state": "accepted" if r["ok"] else "held"}
        if kind == "film_final":
            clip, snd = S.path(b["clip"]), S.path(b["sound"])
            if clip is None: S.set_status(aid, "incomplete", "no clip"); return {"state": "incomplete"}
            out = S.root / aid / "_f.mp4"; film.assemble([clip], out, xfade=0, audio=snd) if snd else film.assemble([clip], out, xfade=0)
            S.add_version(aid, src=out, ext=".mp4", tool="ffmpeg", make_head=True); S.set_status(aid, "accepted" if S.asset(b["clip"])["status"] == "accepted" else "held", "assembled"); return {"state": S.asset(aid)["status"]}
        return {"state": "skipped"}

    # ------------------------------------------------------------------ review, copy, decision
    def _department_review(self):
        S = self.store; out = {}
        for dep in ("photography", "illustration", "graphic", "apparel"):
            items = [(i, S.path(i)) for i in S.ids() if (S.asset(i).get("department") == dep) and S.asset(i)["kind"] in ("still", "mockup", "onbody") and S.path(i)]
            if len(items) < 2: continue
            try:
                self.budget.check(0.05, f"{dep} review"); fn = self.crit.fashion_review if dep == "apparel" else self.crit.contact_review
                with llm.tag(edition=self.id, department=dep):
                    out[dep] = fn(items, self.dir / "assets" / f"dept_{dep}.jpg", **({} if dep == "apparel" else {"discipline": dep}), edition=self.id)
                self.decide(f"dept:{dep}", "review", str(out[dep].get("notes", ""))[:300], verdict=out[dep].get("verdict"))
            except BudgetExhausted: out[dep] = {"verdict": "incomplete", "notes": "budget exhausted before review"}
        return out

    def _write_copy(self, pl, prop):
        S = self.store
        try:
            self.budget.check(0.08, "copy")
            with llm.tag(edition=self.id, department="writing", asset="copy"):
                r = crew.call("copywriter", "Write a caption for each still (and one line for each film, a title for the edition and a short description for each apparel product). Voice per your role. Return JSON {\"captions\": {id: text}, \"card_lines\": {still id: a 1-5 word italic line for the printed card (like 'Winter break.'), deadpan, no hype}, \"products\": {id: text}, \"title\": \"\"}\n\n"
                              + json.dumps({"stills": {s["id"]: s.get("assignment") for s in pl["stills"]}, "apparel": {a["id"]: a.get("rationale") for a in self.st.get("apparel_plan", [])}, "world": prop["world"]["bible"].get("premise")}), edition=self.id)
                ed = crew.call("copy_editor", "Judge this copy.\n" + json.dumps(r)[:4000], edition=self.id, avoid_family=crew.registry()["copywriter"]["model"].split("/")[0])
            for k, v in (ed.get("rewrite") or {}).items():
                if k in (r.get("captions") or {}): r["captions"][k] = v
            S.put_asset("copy", "text", {"copy": True}, department="writing"); S.add_version("copy", data=json.dumps({**r, "edit": ed}, indent=1).encode(), ext=".json", model="copywriter", make_head=True); S.set_status("copy", "accepted" if ed.get("verdict") != "weak" else "held", "edited")
            return {"verdict": ed.get("verdict")}
        except BudgetExhausted: return {"verdict": "incomplete"}

    def _curate(self, pl, prop):
        """Edition-level and profile-level curation with authority: the curator sees the edition as a follower would (real profile, Barrier row, the owner's reference editions as neighbours),
        then omits, re-presents, commissions replacements, or has the plan rewritten once; the independent profile critic compares two arrangements. At most two rounds."""
        from . import assemble, curator, profile
        S = self.store; cs = self.st.setdefault("curation", {"omit": [], "presentation": {}}); out = self.dir / "profile"; note = ""; verdict = {}; cur = {}; replanned = False; n_comm = 0
        def mine(): return [i for i in S.ids() if S.asset(i)["kind"] in ("still", "typepost") and i != "barrier_pano" and S.asset(i)["status"] in ("accepted", "held") and S.path(i) and i not in cs["omit"]]
        def bar_panels():
            v = S.head("barrier_final") if "barrier_final" in S.ids() else None; return ((v or {}).get("provenance") or {}).get("panels") or []
        def tiles():
            t = {i: (present.present(S.path(i), S.root / i / "_curated.jpg", assemble.presentation_for(self, i)) if S.asset(i)["kind"] == "still" else str(S.path(i))) for i in mine()}
            t.update({f"barrier{k + 1}": p for k, p in enumerate(bar_panels())})
            for r in profile.reference_editions(): t.update({x["id"]: x["file"] for x in r["tiles"]})
            return t
        def last(aid, action): return next((d for d in reversed(S.decisions(aid)) if d["action"] == action), None) if aid in S.ids() else None
        for rnd in (1, 2):
            try:
                self.budget.check(0.4, "curator")
                pieces = {}
                for i in mine():
                    b = S.asset(i)["brief"]; v = next((d for d in reversed(S.decisions()) if d["target"].startswith(i + "@") and d["action"] == "verdict"), None)
                    pieces[i] = {"edition": self.id, "purpose": b.get("purpose"), "if_removed": b.get("if_removed"), "presentation": assemble.presentation_for(self, i), "medium": b.get("medium"), "tradition": b.get("tradition"),
                                 "level": (v or {}).get("level"), "blind": (v or {}).get("why", "")[:300], "status": S.asset(i)["status"]}
                cur = curator.ask("edition", pieces, tiles(), out, self.id, context=f"This edition: {prop['world']['name']}: {prop['world']['bible'].get('premise')}. Its art direction: {json.dumps({k: prop['identity'].get(k) for k in ('name', 'argument')})[:800]}. "
                                  "Tiles 'barrier1..3' are this edition's Chapter Barrier (its signature format; you may not change it, only place it). ", round_no=rnd, critic_note=note)
            except BudgetExhausted: break
            self.decide("edition", f"curator_round{rnd}", cur.get("edition", ""), pieces={k: v.get("verdict") for k, v in cur["pieces"].items()}, commissions=len(cur["commission"]), replan=bool(cur.get("replan")))
            if cur.get("reject"): return {"reject": True, "why": cur.get("edition", ""), "round": rnd}
            for aid, d in cur["pieces"].items():
                if d["verdict"] in ("omit", "replace") and aid not in cs["omit"]: cs["omit"].append(aid); self.decide(aid, f"curator_{d['verdict']}", d.get("why", ""))
                if d.get("presentation"): cs["presentation"][aid] = d["presentation"]
            for k, c in enumerate(cur["commission"]):
                nid = f"{c.get('replaces') or 'c'}_r{rnd}{k + 1}".replace(".", "_"); b = c["brief"]; pres = c.get("presentation") or {}
                if pres.get("mode") == "typographic" or c.get("department") == "typographic": S.put_asset(nid, "typepost", {"presentation": {**pres, "mode": "typographic"}, "purpose": c.get("purpose"), "if_removed": c.get("if_removed"), "potential": "normal"}, soft_parents=["identity"], department="typographic")
                else: S.put_asset(nid, "still", {**b, "potential": b.get("potential", "normal"), "purpose": c.get("purpose"), "if_removed": c.get("if_removed"), "presentation": pres, "assignment": c.get("purpose")}, soft_parents=["identity"], department=c.get("department") or "photography")
                self.decide(nid, "curator_commission", c.get("purpose", ""), replaces=c.get("replaces")); n_comm += 1
            if cur.get("replan") and not replanned:
                try:
                    self.budget.check(0.2, "replan"); replanned = True; pl2 = worlds.plan(prop["world"], prop["identity"], self.id, note=cur["replan"]); self.decide("edition", "curator_replan", cur["replan"])
                    keep_ids = {x["id"] for x in pl2.get("stills", [])}; cs["omit"] += [i for i in mine() if S.asset(i)["kind"] in ("still", "typepost") and i not in keep_ids and not i.startswith(("c_", "bible_"))]
                    pl2["barrier"] = pl["barrier"]; pl2["films"] = []; self._create_assets(pl2, prop)
                except BudgetExhausted: pass
            self._save(); self._build_all()
            try:
                self.budget.check(0.3, "profile critic"); verdict = curator.judge(cur["arrangements"], tiles(), out, self.id, barrier_ids=("barrier1", "barrier2", "barrier3"),
                                                                                context=f"Wonder's new edition '{prop['world']['name']}' sits among the owner's reference editions (ids 'ref-'). Its Chapter Barrier is barrier1..3. Judge the edition and the whole profile.")
            except BudgetExhausted: break
            self.decide("edition", f"profile_gate{rnd}", verdict.get("why", ""), verdict=verdict.get("verdict"), reject_all=verdict.get("reject_all"))
            if rnd == 2 or not (verdict.get("reject_all") or verdict.get("verdict") == "neither" or verdict.get("undermine")): break
            note = verdict.get("for_curator", "") + " Undermining tiles: " + json.dumps(verdict.get("undermine"))[:1500]
        win = 1 if verdict.get("verdict") == "b" else 0; arr = (verdict.get("arrangements") or [[]])[win] if verdict else []
        cs["arrangement"] = [i for i in arr if not str(i).startswith("ref-")]; self._save()
        pub = self.dir / "publication"; pub.mkdir(parents=True, exist_ok=True)
        (pub / "curation.json").write_text(json.dumps({"arrangement": cs["arrangement"], "omit": cs["omit"], "presentation": cs["presentation"], "curator": {k: v for k, v in cur.items() if k != "views"}, "critic": {k: v for k, v in verdict.items() if k != "views"}}, indent=1, default=str))
        return {"rounds": rnd if cur else 0, "omitted": list(cs["omit"]), "commissioned": n_comm, "replanned": replanned, "profile_verdict": verdict.get("verdict"), "reject_all": verdict.get("reject_all"), "views": verdict.get("views")}

    def _report(self):
        S = self.store; held = [i for i in S.ids() if S.asset(i)["status"] in ("held", "incomplete", "killed")]
        mag = {}
        try:
            self.budget.check(0.05, "magazine test"); items = [(i, S.path(i)) for i in S.ids() if S.asset(i)["kind"] in ("still", "mockup", "barrier") and S.path(i)]
            with llm.tag(edition=self.id, department="edition"): mag = self.crit.magazine_test(items[:16], self.dir / "assets" / "magazine.jpg", edition=self.id)
        except BudgetExhausted: mag = {"note": "budget exhausted before the magazine test"}
        return {"levels": {"asset": "per-piece blind read + idea verdicts (see outcomes)", "edition": "department review + curator", "profile": "curator arrangements judged by the independent profile critic"},
                "curation": {**{k: (self.st.get("curation") or {}).get(k) for k in ("omit", "arrangement")}, **{k: v for k, v in (self.st.get("curation_pass") or {}).items() if k != "views"}},
                "magazine_test": mag, "departments": self.st.get("department_review"), "held_or_incomplete": {i: S.asset(i)["status"] for i in held}, "costs": self._costs(), "outcomes": {k: v.get("state") for k, v in self.st.get("outcomes", {}).items()}}

    def _commission(self, commissions):
        S = self.store
        for c in commissions:
            a = S.asset(c.get("asset", ""))
            if a and a["kind"] in ("still", "plate") and c.get("asset") in S.ids():
                nb = {**a["brief"], "prompt": a["brief"]["prompt"] + " REVISION NOTE from the creative director: " + str(c.get("note", ""))}; S.put_asset(a["id"], a["kind"], nb, a["parents"], a.get("soft_parents", ()), department=a.get("department")); self.decide(a["id"], "commission", str(c.get("note", "")))

    def _costs(self):
        k = llm.spent_by("department", edition=self.id)
        return {"spent_usd": round(self.budget.spent(), 4), "cap_usd": self.budget.cap, "by_department": k, "estimated_share_note": "mock/estimated costs flagged per row in the ledger"}

    def finish(self):
        from . import assemble
        ed = assemble.build(self); self.st["final"] = {"status": ed["status"]}; self._save(); return {"state": ed["status"], "spent": self.budget.spent()}

    def run(self, through="complete", pick=None):
        """Never raises for budget or provider trouble: the engine stops in a recorded, resumable state (completed steps are kept)."""
        lk = open(self.dir / ".run.lock", "w")
        try: fcntl.flock(lk, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError: return {"state": "busy", "why": "another run is active on this edition"}
        try: return self._run(through, pick)
        except (BudgetExhausted, llm.BudgetExceeded) as e: return self._stop(f"budget: {str(e)[:200]}")
        except Exception as e: return self._stop(f"error: {type(e).__name__}: {str(e)[:200]} (resumable: re-run to continue)")
        finally: lk.close()

    def _run(self, through, pick):
        r = self.proposals() if "proposals_ready" not in self.st["done"] else {"state": "awaiting_owner_choice"}
        if through == "proposals" or r.get("state") == "stopped": return r
        ids = [p["world"]["id"] for p in self.st.get("identities", [])]
        if pick == "first" and ids: pick = ids[0]; self.st["pick_source"] = "explicit run(pick='first') (tests/CLI)"      # explicit, never implicit
        pick = pick or self.st.get("pick")
        if not pick: return {"state": "awaiting_owner_choice", "proposals": ids, "note": "choose a proposal in HQ (or run(pick=<world id>)); nothing paid has run past the proposals"}
        self.st["pick"] = pick; self.st.setdefault("pick_source", "hq or caller"); self._save(); return self.produce(pick)


def llm_model(m): return m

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
from .tools import barrier, brand, film, grid, sheet, sound

ROOT = Path(__file__).resolve().parent.parent
EDITIONS = ROOT / "editions"
FONT = ROOT / "brand" / "fonts" / "playfairdisplay_PlayfairDisplay-Italic[wght].ttf"


class Engine:
    def __init__(self, edition_id, cap_usd=12.0, seed=7, root=EDITIONS, crit=None, log=print, ledger_path=ledger.F, require_catalogue=None):
        self.id, self.dir = edition_id, Path(root) / edition_id; self.dir.mkdir(parents=True, exist_ok=True)
        self.store = Store(self.dir); self.budget = Budget(edition_id, cap_usd); self.seed = seed; self.crit = crit or critique; self.log = log; self.ledger_path = ledger_path; self.require_catalogue = (not llm.mock()) if require_catalogue is None else require_catalogue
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
        sel = [p for p in premises if p["id"] in g0["selected"]][:3]
        ws = self.step("worlds", lambda: [self._world(p) for p in sel])
        ws = [w for w in ws if w.get("gate1", {}).get("decision") == "go"]
        if not ws: return self._stop("gate 1: no world strong enough")
        props = self.step("identities", lambda: [self._identities(w) for w in ws])
        props = [p for p in props if p["gate2"].get("decision") == "go"]
        if not props: return self._stop("gate 2: no art-direction interpretation strong enough")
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

    def _carded(self, aid):
        """Mood frames are judged as Wonder cards (house frame applied by code) so the ECD sees publication pages, not bare generations."""
        try:
            out = self.store.root / aid / "_card.jpg"; return Path(brand.house_card(self.store.path(aid), out, ""))
        except Exception: return self.store.path(aid)

    def _identities(self, w):
        ids = worlds.identities({k: w[k] for k in ("name", "bible", "beats")}, self.id)
        items = []
        for k, idn in enumerate(ids):
            for j, fp in enumerate((idn.get("frame_prompts") or [])[:4]):
                aid = f"mood_{w['id']}_{k}_{j}"; self.budget.check(0.05, "mood frame")
                self.store.put_asset(aid, "mood", {"prompt": fp, "identity": k}, department="art_direction")
                if not self.store.head(aid):
                    try:
                        with llm.tag(edition=self.id, department="art_direction", asset=aid):
                            sty = [] if llm.mock() else taste.style_refs("editorial", 2)
                            r = llm.image(llm_model("meta/muse-image"), fp + (taste.STYLE_NOTE if sty else "") + disciplines.NOTEXT, self.store.root / aid / "_m", discipline="mood", est_cost=0.012, edition=self.id, refs=sty, aspect_ratio="4:5")
                        self.store.add_version(aid, src=r["path"], ext=".png", model="mood", cost=r["cost"], estimated=True, make_head=True)
                    except llm.BudgetExceeded: raise
                    except Exception as ex:
                        self.log("mood frame failed", aid, str(ex)[:100]); continue                   # a failed cheap frame is skipped; the ECD sees fewer frames
                items.append((f"{'ABC'[k]}{j + 1}", self._carded(aid)))
        sh = sheet.contact_sheet(items, self.dir / "assets" / f"mood_{w['id']}.jpg", cols=4, cell=240)
        g2 = ecd.gate2({"name": w["name"]}, ids, str(sh), self.id); self.decide(f"world:{w['id']}", "gate2", g2.get("why", ""), decision=g2["decision"], pick=g2.get("pick"))
        pick = int(g2.get("pick", 0)) if str(g2.get("pick", 0)).isdigit() else 0
        return {"world": w, "identities": ids, "gate2": g2, "identity": ids[min(pick, len(ids) - 1)], "sheet": str(sh)}

    def _proposals_manifest(self, props, premises, g0):
        rng = random.Random(self.seed); culled = [p for p in premises if p["id"] not in g0["selected"]]; audit = rng.sample(culled, min(4, len(culled)))
        ed = {"schema": 2, "kind": "proposals", "id": self.id, "title": "Edition proposals", "status": "awaiting owner choice",
              "proposals": [{"id": p["world"]["id"], "name": p["world"]["name"], "premise": p["world"]["bible"].get("premise"), "identity": p["identity"], "why_this_identity": p["gate2"].get("why", ""), "mood_sheet": str(Path(p["sheet"]).relative_to(self.dir)),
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
            cont = [f"bible_{c}" for c in (s["brief"].get("continuity") or []) if f"bible_{c}" in S.ids()]
            S.put_asset(s["id"], "still", {**s["brief"], "continuity": cont, "assignment": s.get("assignment"), "slot": s.get("slot"), "potential": s.get("potential", "normal")}, parents=cont, soft_parents=["identity"], department=s.get("department", "photography"))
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

    def _report(self):
        S = self.store; held = [i for i in S.ids() if S.asset(i)["status"] in ("held", "incomplete", "killed")]
        mag = {}
        try:
            self.budget.check(0.05, "magazine test"); items = [(i, S.path(i)) for i in S.ids() if S.asset(i)["kind"] in ("still", "mockup", "barrier") and S.path(i)]
            with llm.tag(edition=self.id, department="edition"): mag = self.crit.magazine_test(items[:16], self.dir / "assets" / "magazine.jpg", edition=self.id)
        except BudgetExhausted: mag = {"note": "budget exhausted before the magazine test"}
        return {"magazine_test": mag, "departments": self.st.get("department_review"), "held_or_incomplete": {i: S.asset(i)["status"] for i in held}, "costs": self._costs(), "outcomes": {k: v.get("state") for k, v in self.st.get("outcomes", {}).items()}}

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

"""The Studio flow (wonder/flow.py) end to end with a LABELLED scripted director (no spend, no network): direction -> ideas -> pick -> numbered edition grid
-> numbered feedback -> approve -> apparel with counts -> design picks -> renders -> fully burdened pricing; plus the owner-only rules and A to Z."""
import json, shutil
from pathlib import Path
import pytest
from wonder import flow, llm, operate, pricing, register, toolkit

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(autouse=True)
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("WONDER_MOCK", "1"); monkeypatch.setenv("WONDER_MOCK_CAP_USD", "1000")
    monkeypatch.setattr(operate, "SESSIONS", tmp_path / "sessions"); monkeypatch.setattr(flow, "PROJECTS", tmp_path / "projects")
    monkeypatch.setattr(pricing, "POLICY", tmp_path / "pricing.json")
    reg = tmp_path / "register.json"; shutil.copyfile(register.REGISTER, reg)
    monkeypatch.setattr(register, "REGISTER", reg); monkeypatch.setattr(register, "LEARNING", tmp_path / "learning.jsonl"); monkeypatch.setattr(register, "PATCHES", tmp_path / "patches")
    monkeypatch.setattr(operate, "start_background", lambda sid: operate.run(sid))          # run sessions inline
    before = set((ROOT / "editions").iterdir())
    monkeypatch.setattr(llm, "MOCK_TURN", director)
    yield
    for d in set((ROOT / "editions").iterdir()) - before: shutil.rmtree(d, ignore_errors=True)


def _c(_tool, **a):
    _c.n = getattr(_c, "n", 0) + 1
    return {"id": f"t{_c.n}", "type": "function", "function": {"name": _tool, "arguments": json.dumps(a)}}


def _say(calls, text="[FIXTURE]"): return {"role": "assistant", "content": text, "tool_calls": calls} if calls else {"role": "assistant", "content": text}


def director(messages, tools):
    """[FIXTURE] A fixed script per Studio stage, chosen from the instruction. Not creative work."""
    ins = messages[1]["content"]; t = sum(1 for m in messages if m.get("role") == "assistant")
    res = [json.loads(m["content"]) for m in messages if m.get("role") == "tool"]
    sid = json.loads(messages[0]["content"].split("# This session\n", 1)[1])["session"]; s = operate.load(sid)
    pid = s.get("project")
    mode = "ideas" if "ideas_record" in ins else "change" if "feedback on edition" in ins else "apparel" if "apparel range" in ins else "renders" if "product renders" in ins else "edition"
    if t == 0: return _say([_c("task_declare", mode=mode, deliverable="[FIXTURE]")] + [_c("knowledge_read", path=p) for p in operate.routed_pages(mode)])
    eid = (s.get("editions") or [None])[0]
    if mode == "ideas":
        if t == 1: return _say([_c("ideas_record", project=pid, ideas=[{"title": f"[FIXTURE] idea {k}", "premise": "p", "appeal": "a", "differentiation": "d", "depth": "x", "product_potential": "y"} for k in range(3)])]
                               + ([_c("ideas_pick", project=pid, numbers=[1])] if s.get("delegated") else []))
        return _say([_c("finish_session", report="[FIXTURE] three ideas recorded")])
    if mode == "edition":
        n = flow.load(pid)["direction"]["photos"]
        if t == 1: return _say([_c("edition_create", title="[FIXTURE] edition")])
        if t == 2: return _say([_c("image_generate", edition=eid, asset=f"p{k}", prompt="[FIXTURE]") for k in range(n)] + [_c("image_generate", edition=eid, asset="pano", prompt="[FIXTURE]", kind="panorama", aspect_ratio="21:9")])
        if t == 3: return _say([_c("place", edition=eid, asset=f"p{k}", role="hero" if k == 0 else "post", caption="[FIXTURE]") for k in range(n)] + [_c("barrier_make", edition=eid, panorama="pano", title="FIXTURE")])
        if t == 4: return _say([_c("critique", edition=eid, media=["p0", "barrier_final"], question="[FIXTURE] does it cohere?"), _c("edition_build", edition=eid)])
        return _say([_c("finish_session", report="[FIXTURE] edition made")])
    if mode == "change":
        if t == 1: return _say([_c("image_edit", edition=eid, asset="p1", source="p1", instruction="[FIXTURE] warmer"), _c("place", edition=eid, asset="p1", role="post", caption="[FIXTURE] v2"),
                                _c("edition_update", edition=eid, process_note="[FIXTURE] #2 warmer; incumbent kept"), _c("edition_build", edition=eid)])
        return _say([_c("finish_session", report="[FIXTURE] changed #2")])
    if mode == "apparel":
        if t == 1: return _say([_c("garments_search", query="t shirt"), _c("garments_search", query="cap"), _c("image_generate", edition=eid, asset="plate", prompt="[FIXTURE] plate", kind="plate")])
        if t == 2:
            tee = res[-3]["blanks"][0]["name"]; cap = res[-2]["blanks"][0]["name"]
            return _say([_c("product_define", edition=eid, key="tee1", name="[FIXTURE] tee", garment="tee", blank=tee, technique="embroidery", colour_name="black", colour_hex="#111111", plate="plate"),
                         _c("product_define", edition=eid, key="cap1", name="[FIXTURE] cap", garment="cap", blank=cap, technique="embroidery", colour_name="black", colour_hex="#111111", plate="plate", placement="front"),
                         _c("edition_build", edition=eid)] + ([_c("designs_pick", project=pid, edition=eid, keys=["tee1"])] if s.get("delegated") else []))
        return _say([_c("finish_session", report="[FIXTURE] range designed")])
    if mode == "renders":
        r = flow.load(pid)["renders"][eid]; keys, kinds = r["keys"], r["kinds"]
        if t == 1: return _say([_c("render_make", edition=eid, key=k, kind=kd, prompt="[FIXTURE] studio light") for k in keys for kd in kinds])
        if t == 2: return _say([_c("set_status", edition=eid, asset=f"render_{k}_{kd}", status="accepted", why="[FIXTURE] faithful") for k in keys for kd in kinds])
        return _say([_c("finish_session", report="[FIXTURE] renders made")])


def _ok(s): assert s["status"] == "done" and not s.get("incomplete"), (s.get("why"), s.get("missing"), [e for e in operate.events(s["id"]) if e["kind"] == "tool_error"])


def test_studio_flow_step_by_step():
    refs = [r["id"] for r in flow.reference_library()][:1]
    p = flow.create("Studio test", {"brief": "[FIXTURE] direction", "refs": refs + ["not-a-ref"], "photos": 3})
    assert p["direction"]["refs"] == refs and flow.stage_of(p) == "ideas"
    with pytest.raises(ValueError): flow.set_direction(p["id"], photos=4)              # whole grid rows only
    pid = p["id"]

    _ok(flow.run_ideas(pid)); q = flow.load(pid)
    assert [i["n"] for i in q["ideas"]] == [1, 2, 3] and not any(i["picked"] for i in q["ideas"])
    with pytest.raises(ValueError): flow.run_editions(pid)                              # nothing picked yet
    flow.pick_ideas(pid, [2])

    out = flow.run_editions(pid); s = operate.load(out["sessions"][0]); _ok(s)
    eid = s["editions"][0]; q = flow.load(pid)
    assert q["editions"][eid]["idea"] == 2 and flow.stage_of(q) == "edition"
    grid = flow.posts(eid)
    assert [g["n"] for g in grid] == [1, 2, 3, 4] and grid[0]["kind"] == "barrier" and len(grid[0]["tiles"]) == 3 and grid[1]["asset"] == "p0"

    _ok(flow.feedback(pid, eid, "warmer light on this one", numbers=[3, 99]))         # unknown numbers are dropped, #3 maps to an asset
    fb = flow.load(pid)["feedback"][-1]; assert fb["numbers"] == [3]
    ins = operate.load(flow.load(pid)["sessions"][-1]["sid"])["instruction"]; assert "#3 = asset p1" in ins
    assert len(toolkit._store(eid).versions("p1")) == 2                                 # the incumbent stays
    assert [g["asset"] for g in flow.posts(eid)] == [g["asset"] for g in grid]          # the post keeps its number after the change

    with pytest.raises(ValueError): flow.run_apparel(pid, eid, {"tee": 1})              # pictures not approved yet
    flow.approve_edition(pid, eid, "lovely")
    assert flow.load(pid)["editions"][eid]["status"] == "approved" and register.get(eid)["status"] == "owner-selected"

    _ok(flow.run_apparel(pid, eid, {"tee": 1, "cap": 1, "hoodie": 0}))
    keys = {x["key"]: x["garment"] for x in toolkit.draft(eid)["products"]}; assert keys == {"tee1": "tee", "cap1": "cap"}
    with pytest.raises(ValueError): flow.run_renders(pid, eid)                          # pick designs first
    flow.pick_designs(pid, eid, ["cap1", "nope"]); assert flow.load(pid)["apparel"][eid]["picked"] == ["cap1"]
    with pytest.raises(ValueError): flow.run_renders(pid, eid, provider="runpod")       # the GPU service is not connected in tests

    _ok(flow.run_renders(pid, eid, kinds=["product"]))
    v = flow.view(pid); prod = {x["key"]: x for x in v["editions_view"][eid]["products"]}
    assert prod["cap1"]["renders"] and prod["cap1"]["renders"][0]["kind"] == "product" and prod["cap1"]["mockup"]
    assert not prod["cap1"]["price"]["ok"] and "embroidery decoration cost" in prod["cap1"]["price"]["missing"]     # no invented supplier costs
    pricing.set_policy(planning={"decoration_usd": {"embroidery": 9}, "fulfilment_usd": 6})
    pr = flow.price_for(toolkit.draft(eid)["products"][1])
    assert pr["ok"] and pr["suggested_retail"] % 10 == 8 and pr["gross_margin_pct"] >= 62 and pr["ad_pool_usd"] == round(pr["retail"] * 0.10, 2)
    sp = v["spend"]; assert sp["total"] > 0 and {"ideas", "edition", "apparel", "renders"} <= set(sp["by_stage"])
    assert v["estimates"]["edition"]["usd"] > 0 and flow.stage_of(flow.load(pid)) == "pricing"


def test_selection_is_the_owners_unless_delegated():
    p = flow.create("Rules", {"brief": "[FIXTURE]"}); ctx = toolkit.Ctx(session="x", enforce=True, mode="ideas")
    flow.record_ideas(p["id"], [{"title": "a", "premise": "b"}])
    assert "owner's decision" in toolkit.call("ideas_pick", {"project": p["id"], "numbers": [1]}, ctx)["error"]
    ctx.delegated = True; assert toolkit.call("ideas_pick", {"project": p["id"], "numbers": [1]}, ctx) == {"ok": True}
    with pytest.raises(ValueError): flow.pick_ideas(p["id"], [7])


def test_a_to_z_runs_the_whole_flow_and_stops_for_review():
    p = flow.create("Auto", {"brief": "[FIXTURE] auto", "photos": 3}); pid = p["id"]
    flow.set_auto(pid, True); flow._edit(pid, lambda q: q["auto"].update(counts={"tee": 1, "cap": 1}))
    for _ in range(12):
        if flow.advance(pid) in ("done", "stopped", None): break
    q = flow.load(pid)
    assert not q["auto"]["on"] and any(x["text"].startswith("finished") for x in q["auto"]["log"]), q["auto"]["log"]
    eid = next(iter(q["editions"]))
    assert q["editions"][eid]["approved_by"].startswith("director") and q["apparel"][eid]["picked"] == ["tee1"] and q["renders"][eid]["keys"] == ["tee1"]
    assert all(operate.load(x["sid"])["delegated"] for x in q["sessions"])


def test_schedule_starts_a_fresh_project_when_due(monkeypatch):
    p = flow.create("Weekly", {"brief": "[FIXTURE] weekly", "photos": 6}); pid = p["id"]
    flow.set_auto(pid, False, {"every_days": 7})
    monkeypatch.setattr(flow, "advance", lambda pid, cap_usd=None: None)
    assert flow.tick() == []
    flow._edit(pid, lambda q: q["auto"]["schedule"].update(next=0))
    did = flow.tick(); new = [x for x, w in did if w == "scheduled"]
    assert len(new) == 1 and flow.load(new[0])["direction"]["photos"] == 6 and flow.load(new[0])["auto"]["on"] and flow.load(pid)["auto"]["schedule"]["next"] > 0


def test_print_file_links_are_signed_expiring_and_narrow(monkeypatch, tmp_path):
    from wonder import publink
    monkeypatch.setenv("WONDER_ACCESS_CODE", "a-long-test-access-code"); monkeypatch.delenv("RAILWAY_PUBLIC_DOMAIN", raising=False); monkeypatch.delenv("WONDER_PUBLIC_URL", raising=False)
    d = ROOT / "editions" / "linktest-ed" / "manufacturing" / "tee1"; d.mkdir(parents=True); f = d / "art.png"; f.write_bytes(b"png")
    with pytest.raises(ValueError): publink.link(f)                                     # no public https address on the Mac
    monkeypatch.setenv("RAILWAY_PUBLIC_DOMAIN", "wonder.example.app")
    url = publink.link(f); tail = url.split("/pub/", 1)[1]
    assert url.startswith("https://wonder.example.app/pub/") and publink.resolve(tail) == f.resolve()
    assert publink.resolve(tail.replace("art.png", "../../../../authorized_integrations.json")) is None
    exp, sig, rel = tail.split("/", 2); assert publink.resolve(f"{int(exp) - 7200}/{sig}/{rel}") is None          # tampered expiry
    with pytest.raises(ValueError): publink.link(ROOT / "authorized_integrations.json")  # only print files
    monkeypatch.setenv("WONDER_ACCESS_CODE", "another-access-code"); assert publink.resolve(tail) is None          # a new code invalidates old links

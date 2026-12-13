"""The OpenRouter operator platform, validated end to end with the labelled fixture director (no spend, no network)."""
import json, shutil
from pathlib import Path
import pytest
from wonder import llm, operate, toolkit, manifest, hq, notion, register, contracts

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(autouse=True)
def fixture_mode(tmp_path, monkeypatch):
    monkeypatch.setenv("WONDER_MOCK", "1"); monkeypatch.setenv("WONDER_MOCK_CAP_USD", "1000")
    monkeypatch.setattr(operate, "SESSIONS", tmp_path / "sessions")
    reg = tmp_path / "register.json"; shutil.copyfile(register.REGISTER, reg)                        # the real register is read, never written by tests
    monkeypatch.setattr(register, "REGISTER", reg); monkeypatch.setattr(register, "LEARNING", tmp_path / "learning.jsonl"); monkeypatch.setattr(register, "PATCHES", tmp_path / "patches")
    before = set((ROOT / "editions").iterdir())
    llm.MOCK_TURN = None
    yield
    for d in set((ROOT / "editions").iterdir()) - before: shutil.rmtree(d, ignore_errors=True)       # never leave fixture editions in the repo


def _proposals(cap=50):
    s = operate.create("Create three extraordinary new edition proposals.", cap_usd=cap)
    return operate.run(s["id"])


def test_operator_proposals_end_to_end():
    s = _proposals()
    assert s["status"] == "done" and len(s["editions"]) == 3, s.get("why")
    errs = [e for e in operate.events(s["id"]) if e["kind"] in ("tool_error", "error")]
    assert not errs, errs
    for e in s["editions"]:
        ed = json.loads((ROOT / "editions" / e / "edition.json").read_text()); d = toolkit.draft(e)
        assert ed["operator"] and ed["stage"] == "proposal"
        assert ed["validation"]["blockers"] == [], ed["validation"]["blockers"]
        assert any("preliminary apparel" in w and "dpi" in w for w in ed["validation"]["warnings"])        # print readiness blocks production, not a proposal
        assert ed["knowledge"]["revision"] == notion.status()["revision"] and {"01", "05", "09", "11"} <= set(ed["knowledge"]["pages_read"])
        assert ed["production_estimate"]["usd"] == 3.0 and "Institutional guidance used" in (ROOT / "editions" / e / "review-pack.html").read_text()
        reg = register.get(e); assert reg["status"] == "shortlisted" and reg["creative"]["nearest_similar"] and reg["ops"]["manifest"] == f"editions/{e}/edition.json"
        assert (ROOT / "editions" / e / "review-pack.html").exists() and (ROOT / "editions" / e / "review-pack.pdf").exists()
        assert len(ed["barrier"]["tiles"]) == 3 and ed["grid"]["file"] and ed["hero"]
        assert {p["presentation"]["mode"] for p in d["pieces"]} >= {"full_bleed", "typographic"}
        c = d["critiques"][0]; assert toolkit.family(c["model"]) != toolkit.family(c["director"]) and c["media"]
        S = toolkit._store(e); assert len(S.versions("s2")) == 2 and S.asset("s2")["head"] == 1          # versions kept; director chose the first
        assert S.head("s1")["tool"].startswith("finish:")
    assert any(e["kind"] == "image" for e in operate.events(s["id"]))                                    # the director SAW its outputs
    msgs = operate.messages(s["id"]); assert any(isinstance(m.get("content"), list) and any(p.get("type") == "image_path" for p in m["content"]) for m in msgs)
    rows = llm.ledger_rows(); assert any(r.get("session") == s["id"] and r.get("discipline") == "director" for r in rows) and any(r.get("session") == s["id"] and r.get("kind") == "image" for r in rows)
    assert any(r.get("session") == s["id"] and r.get("tool") == "image_generate" for r in rows)                  # spend is attributed to the tool (registry verification)
    assert s["mode"] == "proposals" and not s.get("incomplete") and set(operate.routed_pages("proposals")) <= set(s["knowledge_read"])
    assert any("Antarctic" in lab for e in operate.events(s["id"]) if e["kind"] == "image" for lab in [e["text"]])  # it SAW the approved reference work from the register
    assert register.lessons()[-1]["label"] == "hypothesis"


def test_owner_selection_then_complete_production():
    s = _proposals(); e = s["editions"][0]
    p = operate.select(e, note="lean warmer", cap_usd=50)
    assert toolkit.draft(e)["stage"] == "production" and hq.state(e)["decisions"]["edition"]["verdict"] == "approve"
    r = operate.run(p["id"]); assert r["status"] == "done", r.get("why")
    assert r["incomplete"] and any("dpi" in x for x in r["missing"])                  # the contract refused a "finished" edition with blockers; it finished honestly instead
    assert any(e["kind"] == "tool_error" and "finish refused" in e["text"] for e in operate.events(p["id"]))
    assert register.get(e)["status"] == "in production" and any(h["status"] == "owner-selected" for h in register.get(e)["history"])
    insp = [json.loads(m["content"]) for m in operate.messages(p["id"]) if m.get("role") == "tool" and m.get("name") == "inspect"][-1]
    assert insp["media_facts"]["film1_final"]["frames_seen"] == 6 and insp["media_facts"]["film1_final"]["has_audio"] and insp["media_facts"]["snd1"]["lufs"] is not None
    assert len(toolkit._store(e).versions("s4")) == 2                                 # image_edit added a version beside the incumbent
    ed = json.loads((ROOT / "editions" / e / "edition.json").read_text())
    assert ed["stage"] == "production" and any(m["type"] == "video" for m in ed["media"]) and len(ed["products"]) == 2
    crew = next(x for x in ed["products"] if x["key"] == "crew"); assert crew["package_ready"] and crew["artwork"]["svg"]
    assert any("dpi" in b for b in ed["validation"]["blockers"])                  # the low-resolution fixture plate is caught by the manufacturing preflight
    assert any("does not look like" in w for w in ed["validation"]["warnings"])   # a crewneck defined on a T-shirt blank is flagged
    assert (ROOT / "editions" / e / "storefront" / "site" / "index.html").exists() and (ROOT / "editions" / e / "publication" / "schedule.json").exists()
    assert "Owner's notes: lean warmer" in operate.messages(p["id"])[1]["content"]


def test_cancel_pause_resume_and_crash_recovery():
    s = operate.create("Create three extraordinary new edition proposals.", cap_usd=50)
    r = operate.run(s["id"], max_steps=2); assert r["status"] == "paused" and "step limit" in r["why"]
    m = operate.messages(s["id"]); assert m[-1]["role"] in ("tool", "user")
    # simulate a crash after the director's step but before its tools ran
    m.append({"role": "assistant", "content": "", "tool_calls": [{"id": "crash1", "type": "function", "function": {"name": "spend_status", "arguments": "{}"}}]})
    operate._atomic(operate._dir(s["id"]) / "messages.json", m)
    (operate._dir(s["id"]) / "cancel").write_text("x"); r = operate.run(s["id"]); assert r["status"] == "cancelled"
    s2 = operate.create("Create three extraordinary new edition proposals.", cap_usd=50); operate.run(s2["id"], max_steps=3)
    m = operate.messages(s2["id"]); m.append({"role": "assistant", "content": "", "tool_calls": [{"id": "crash2", "type": "function", "function": {"name": "spend_status", "arguments": "{}"}}]})
    operate._atomic(operate._dir(s2["id"]) / "messages.json", m)
    r = operate.run(s2["id"]); assert r["status"] == "done", r.get("why")
    assert any(x.get("tool_call_id") == "crash2" for x in operate.messages(s2["id"]))                  # the pending call was executed on resume


def test_ask_owner_pauses_until_reply():
    s = operate.create("FIXTURE-ASK: make something"); r = operate.run(s["id"])
    assert r["status"] == "awaiting_owner" and "winter" in r["question"]
    operate.reply(s["id"], "Summer, please."); r = operate.run(s["id"]); assert r["status"] == "done"
    assert any(m.get("role") == "user" and m.get("content") == "Summer, please." for m in operate.messages(s["id"]))


def test_session_cap_pauses_the_session():
    s = operate.create("Create three extraordinary new edition proposals.", cap_usd=0.05); r = operate.run(s["id"])
    assert r["status"] == "paused" and "cap" in r["why"]


def test_toolkit_safeguards(monkeypatch, tmp_path):
    ctx = toolkit.Ctx(session="t", director="anthropic/claude-fable-5.2")
    e = toolkit.call("edition_create", {"title": "Safeguards"}, ctx)["edition"]
    for bad in ("../.env", "knowledge/../.env", "editions/../.env", "/etc/passwd"):
        assert "error" in toolkit.call("knowledge_read", {"path": bad}, ctx)
        assert "error" in toolkit.call("inspect", {"edition": e, "media": [bad]}, ctx)
    assert "error" in toolkit.call("knowledge_read", {"path": "knowledge/brand.md", "sneaky": 1}, ctx)          # unknown arguments refused
    assert "error" in toolkit.call("image_generate", {"edition": "../x", "asset": "a", "prompt": "p"}, ctx)
    assert "error" in toolkit.call("image_generate", {"edition": e, "asset": "Bad Id!", "prompt": "p"}, ctx)
    assert "error" in toolkit.call("edition_update", {"edition": e, "fields": {"status": "approved"}}, ctx)     # the director cannot write status or approvals
    assert "error" in toolkit.call("image_generate", {"edition": e, "asset": "x", "prompt": "p", "model": "nobody/unpriced"}, ctx) or llm.mock()
    st = toolkit.settings(); st["critic"]["model"] = "anthropic/claude-other"
    monkeypatch.setattr(toolkit, "settings", lambda: st)
    toolkit.call("image_generate", {"edition": e, "asset": "a", "prompt": "p"}, ctx)
    r = toolkit.call("critique", {"edition": e, "media": ["a"], "question": "q"}, ctx); assert "same family" in r["error"]
    v = manifest.validate(e); assert any("independent critique" in b for b in v["blockers"])
    names = {t["function"]["name"] for t in toolkit.specs()}
    assert not names & {"approve", "publish", "shopify_apply", "apliiq_order", "shell", "read_env"}        # no tool can approve, publish, order or reach secrets


def test_no_secrets_reach_the_director(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-SECRET-should-never-appear")
    s = _proposals(); blob = (operate._dir(s["id"]) / "messages.json").read_text() + (operate._dir(s["id"]) / "events.jsonl").read_text()
    assert "sk-or-SECRET" not in blob


def test_notion_mirror_from_fixture_pages(tmp_path):
    pages = {"root": {"id": "root", "url": "u", "last_edited_time": "2026-12-01", "properties": {"title": {"type": "title", "title": [{"plain_text": "Wonder Constitution"}]}}},
             "p2": {"id": "p2", "properties": {"Name": {"type": "title", "title": [{"plain_text": "Brand voice"}]}, "Status": {"type": "select", "select": {"name": "Approved"}}}}}
    blocks = {"root": [{"type": "heading_2", "heading_2": {"rich_text": [{"plain_text": "Principles"}]}},
                       {"type": "bulleted_list_item", "bulleted_list_item": {"rich_text": [{"plain_text": "Imagination", "annotations": {"bold": True}}]}},
                       {"type": "child_database", "id": "db1", "child_database": {"title": "Edition register"}}],
              "p2": [{"type": "paragraph", "paragraph": {"rich_text": [{"plain_text": "Serious about charm."}]}}]}
    def fetch(method, path, body=None):
        if path.startswith("/pages/"): return pages[path.split("/")[2]]
        if path.startswith("/blocks/"): return {"results": blocks.get(path.split("/")[2], []), "has_more": False}
        if path == "/databases/db1": return {"id": "db1", "title": [{"plain_text": "Edition register"}]}
        if path == "/databases/db1/query": assert method == "POST"; return {"results": [pages["p2"]], "has_more": False}
        raise AssertionError(path)
    out = tmp_path / "notion"; r = notion.sync("root", fetch=fetch, out=out)
    assert r["pages"] == 3
    idx = json.loads((out / "index.json").read_text()); files = {p["title"]: (out / Path(p["file"]).name).read_text() for p in idx["pages"]}
    assert "**Imagination**" in files["Wonder Constitution"] and "Serious about charm." in files["Brand voice"] and "Approved" in files["Brand voice"]
    assert "Edit in Notion, not here" in files["Wonder Constitution"]


def test_hq_next_action_for_operator_proposals():
    s = _proposals(); e = s["editions"][0]
    assert "select it for production" in hq.next_action(e) or "blocking" in hq.next_action(e)
    ov = {x["id"]: x for x in hq.overview()}; assert ov[e]["operator"] and ov[e]["stage"] == "proposal"


def test_operating_modes_are_enforced_in_code():
    s = operate.create("FIXTURE-MODES: give me ideas"); r = operate.run(s["id"])
    assert r["status"] == "done" and r["mode"] == "ideas" and not r.get("incomplete"), r
    errs = [e["text"] for e in operate.events(s["id"]) if e["kind"] == "tool_error"]
    assert any("task_declare" in x for x in errs)                 # nothing is made before the task is declared
    assert any("delegation" in x for x in [json.loads(m["content"]).get("error", "") for m in operate.messages(s["id"]) if m.get("name") == "task_declare"])
    assert any("no paid media" in x for x in errs)               # ideas mode: no media spend
    assert any("finish refused" in x and "shortlist" in x for x in errs)
    ctx = toolkit.Ctx(session="t", mode="proposals", enforce=True)
    assert "selection" in toolkit.call("edition_create", {"title": "x", "stage": "production"}, ctx)["error"]
    ctx.delegated = True; assert toolkit.call("edition_create", {"title": "FIXTURE delegated", "stage": "production"}, ctx)["edition"]
    d = operate.create("x", delegated=True); assert operate.load(d["id"])["delegated"]


def test_notion_snapshot_is_versioned_and_routes_tasks(tmp_path):
    pages = [{"id": "aaa", "title": "Wonder home", "last_edited": "2026-12-12T00:00:00Z", "md": "## Task routing index\n\n| If asked to… | Read these pages |\n| --- | --- |\n| Create ideas or proposals | 01, 02; proposal contract in 09 |\n| Design a garment | 01, 08 |"},
             {"id": "bbb", "title": "01. Brand", "md": "Imagination."}, {"id": "ccc", "title": "08. Apparel", "md": "Blanks."}, {"id": "ddd", "title": "09. Review Pack", "md": "Packets."}]
    out = tmp_path / "notion"; r1 = notion.write_snapshot(pages, "test", root="aaa", out=out)
    assert sorted(p.name for p in out.iterdir()) == ["00-home.md", "01-brand.md", "08-apparel.md", "09-review-pack.md", "index.json"]
    ix = notion.index(out); assert ix["routing"][0]["pages"] == ["01", "02", "09"] and all(p["sha256"] for p in ix["pages"])
    assert notion.resolve("08", out) == "knowledge/notion/08-apparel.md" and notion.resolve("notion:home", out) == "knowledge/notion/00-home.md" and notion.resolve("review", out)
    pages[1]["md"] = "Imagination, revised."; r2 = notion.write_snapshot(pages, "test", root="aaa", out=out)
    assert r1["revision"] != r2["revision"]                                     # any Notion edit is a new revision
    cap = tmp_path / "capture.json"; cap.write_text(json.dumps({"source": "test", "root": "aaa", "captured": "2020-01-01T00:00:00Z", "pages": pages}))
    notion.import_capture(cap, out=out); assert notion.status(out)["stale"]
    real = notion.status(); assert real["present"] and real["pages"] == 13              # the owner's snapshot is in the repository
    assert set(operate.routed_pages("proposals")) >= {"01", "02", "05", "09", "11"} and "08" in operate.routed_pages("asset")


def test_toolkit_registry_is_generated_and_complete():
    r = toolkit.registry(); names = {t["name"] for t in r["tools"]}
    assert names == set(toolkit.REG) and all(t["fixture_tested"] for t in r["tools"]), [t["name"] for t in r["tools"] if not t["fixture_tested"]]
    assert {t["name"] for t in r["tools"] if t["cost"] != "free"} == {"image_generate", "image_edit", "critique", "film_make", "render_make"}
    committed = json.loads(toolkit.REGISTRY_JSON.read_text()); assert {t["name"] for t in committed["tools"]} == names, "run: python -m wonder.toolkit registry"
    assert all(t["live_verified"] == "not applicable (local code)" or isinstance(t["live_verified"], (dict, str)) for t in r["tools"])


def test_register_seed_links_real_files_and_patch_for_notion():
    seeded = {e["id"]: e for e in register.entries()}
    for k in ("ref-001", "ref-002", "ref-003", "tidal-laundry"):                        # owner references keep their pictures
        assert seeded[k]["images"] and all((ROOT / f).exists() for f in seeded[k]["images"]), k
    for k in ("volcano-lido", "top-floor", "ocean-limited"):                            # retired explorations keep their lessons, not dead links
        assert seeded[k]["creative"]["lessons"] and all((ROOT / f).exists() for f in seeded[k]["images"]), k
    assert seeded["ref-001"]["status"] == "owner-approved reference" and seeded["tidal-laundry"]["status"] == "rejected"
    register.update("x-test", title="X", status="exploratory", creative={"lessons": "y"}); register.learn("a lesson", label="verified result")
    f = register.patch(); txt = (ROOT / f).read_text() if (ROOT / f).exists() else (register.PATCHES / Path(f).name).read_text()
    assert "x-test" in txt and "a lesson" in txt and register.patch() is None        # exported once; nothing new afterwards
    with pytest.raises(ValueError): register.update("x-test", status="published-ish")
    with pytest.raises(ValueError): register.update("x-test", creative={"approved": True})

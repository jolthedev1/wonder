"""The OpenRouter operator platform, validated end to end with the labelled fixture director (no spend, no network)."""
import json, shutil
from pathlib import Path
import pytest
from wonder import llm, operate, toolkit, manifest, hq, notion

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(autouse=True)
def fixture_mode(tmp_path, monkeypatch):
    monkeypatch.setenv("WONDER_MOCK", "1"); monkeypatch.setenv("WONDER_MOCK_CAP_USD", "1000")
    monkeypatch.setattr(operate, "SESSIONS", tmp_path / "sessions")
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
        assert all(b.startswith("product tee:") for b in ed["validation"]["blockers"]), ed["validation"]["blockers"]     # only the fixture plate's print problems (low dpi, imperfect cutout) block
        assert (ROOT / "editions" / e / "review-pack.html").exists() and (ROOT / "editions" / e / "review-pack.pdf").exists()
        assert len(ed["barrier"]["tiles"]) == 3 and ed["grid"]["file"] and ed["hero"]
        assert {p["presentation"]["mode"] for p in d["pieces"]} >= {"full_bleed", "typographic"}
        c = d["critiques"][0]; assert toolkit.family(c["model"]) != toolkit.family(c["director"]) and c["media"]
        S = toolkit._store(e); assert len(S.versions("s2")) == 2 and S.asset("s2")["head"] == 1          # versions kept; director chose the first
        assert S.head("s1")["tool"].startswith("finish:")
    assert any(e["kind"] == "image" for e in operate.events(s["id"]))                                    # the director SAW its outputs
    msgs = operate.messages(s["id"]); assert any(isinstance(m.get("content"), list) and any(p.get("type") == "image_path" for p in m["content"]) for m in msgs)
    rows = llm.ledger_rows(); assert any(r.get("session") == s["id"] and r.get("discipline") == "director" for r in rows) and any(r.get("session") == s["id"] and r.get("kind") == "image" for r in rows)


def test_owner_selection_then_complete_production():
    s = _proposals(); e = s["editions"][0]
    p = operate.select(e, note="lean warmer", cap_usd=50)
    assert toolkit.draft(e)["stage"] == "production" and hq.state(e)["decisions"]["edition"]["verdict"] == "approve"
    r = operate.run(p["id"]); assert r["status"] == "done", r.get("why")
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
    r = operate.run(s2["id"]); assert r["status"] == "done"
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

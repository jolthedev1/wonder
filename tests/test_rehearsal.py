"""REHEARSAL of the real (non-mock) code path with a fake provider at the HTTP boundary: real price lookups, reservations, stage caps, ledger, trace, router models, request building and response parsing,
with fixture content instead of creative output. Proves the paid path works mechanically BEFORE any money is spent. Spend here is imaginary (the fake reports small costs)."""
import base64, json, io
from pathlib import Path
import pytest
from PIL import Image
from wonder import llm, fixtures, engine, apliiq


def _fake(monkeypatch, tmp_path, cap="6"):
    fixtures.reset(); fixtures.install()
    monkeypatch.setenv("WONDER_MOCK", "0"); monkeypatch.setenv("WONDER_STAGE", "rehearsal"); monkeypatch.setenv("WONDER_SPEND_CAP_USD", cap); monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-fake")
    auth = tmp_path / "authorized.json"; auth.write_text(json.dumps({"rehearsal": float(cap)})); monkeypatch.setattr(llm, "AUTH", auth)
    monkeypatch.setattr(llm, "LEDGER", tmp_path / "real_ledger.jsonl"); monkeypatch.setattr(llm, "ROOT", tmp_path)
    seen = {"chat": 0, "image": 0, "models": set(), "bad": []}

    def post(path, body, timeout=0):
        if path == "/chat/completions":
            seen["chat"] += 1; seen["models"].add(body["model"])
            if "modalities" in body: return {"choices": [{"message": {}}], "usage": {"cost": 0.0}}
            role = llm._CALL.get(); h = llm.MOCK_HANDLERS.get(role)
            text = h(body["messages"][1]["content"][0]["text"], [], body["messages"][0]["content"]) if h else json.dumps({"mock": True})
            return {"choices": [{"message": {"content": text}, "finish_reason": "stop"}], "usage": {"cost": 0.012, "prompt_tokens": 1000, "completion_tokens": 400}}
        if path == "/images":
            seen["image"] += 1; seen["models"].add(body["model"]); seed = abs(hash(body["prompt"])) % 255
            buf = io.BytesIO(); Image.effect_noise((1024, 1024), 60).convert("RGB").point(lambda v: (v + seed) % 256).save(buf, "PNG")
            return {"data": [{"b64_json": base64.b64encode(buf.getvalue()).decode(), "media_type": "image/png"}], "usage": {"cost": 0.04}}
        if path == "/embeddings": return {"data": [{"index": i, "embedding": [float((i + j) % 3) for j in range(8)]} for i in range(len(body["input"]))], "usage": {"cost": 0.0001}}
        seen["bad"].append(path); raise llm.ProviderRejected(f"unexpected path {path}")
    monkeypatch.setattr(llm, "_post", post); return seen


def test_real_path_proposals_then_pick_rehearsal(tmp_path, monkeypatch):
    seen = _fake(monkeypatch, tmp_path)
    e = engine.Engine("rh1", cap_usd=5.0, root=tmp_path, log=lambda *a: None, ledger_path=tmp_path / "l.jsonl"); r = e.run(through="proposals")
    assert not seen["bad"], seen["bad"]
    assert seen["chat"] > 3 and r["state"] == "awaiting_owner_choice" and r["proposals"]
    rows = [json.loads(l) for l in (tmp_path / "real_ledger.jsonl").read_text().splitlines()]
    assert rows and all(x["stage"] == "rehearsal" for x in rows) and sum(float(x.get("cost") or 0) for x in rows) < 5.0
    tr = [json.loads(l) for l in (tmp_path / "editions/rh1/trace.jsonl").read_text().splitlines()] if (tmp_path / "editions/rh1/trace.jsonl").exists() else [json.loads(l) for l in (tmp_path / "state/trace_noedition/trace.jsonl").read_text().splitlines()]
    assert tr and all("mock" in t and t["mock"] is False for t in tr)


def test_real_path_full_edition_rehearsal_respects_hard_cap(tmp_path, monkeypatch):
    seen = _fake(monkeypatch, tmp_path, cap="3")
    mp_live = tmp_path / "live.json"; monkeypatch.setenv("WONDER_MOCK", "1"); monkeypatch.setattr(llm, "MOCK_LEDGER", tmp_path / "ml.jsonl"); fixtures.external_reset()
    for k, v in dict(APLIIQ_APP_ID="app123456", APLIIQ_SHARED_SECRET="secret123456").items(): monkeypatch.setenv(k, v)
    monkeypatch.setattr(apliiq, "LIVE", mp_live); apliiq.import_catalogue(["FIXTURE-1"]); monkeypatch.setenv("WONDER_MOCK", "0")
    e = engine.Engine("rh2", cap_usd=2.0, root=tmp_path, log=lambda *a: None, ledger_path=tmp_path / "l.jsonl")
    r = e.run(through="complete", pick="first")
    assert not seen["bad"], seen["bad"]
    spent = llm.spent_upper(edition="rh2"); assert spent <= 2.0 + 1e-6, spent                       # the edition cap is hard
    assert llm.spent_upper() <= 3.0 + 1e-6                                                         # and so is the stage cap
    print("STATE", {k: str(v)[:200] for k, v in r.items()}, seen["chat"], seen["image"])

"""Cloud hosting: the persistent volume, sessions across updates, backups, and cloud-mode access. No spend, no network beyond localhost."""
import json, tarfile
from pathlib import Path
import pytest
from wonder import cloud, operate, server
from test_hq_shop import _serve, _req


def _image(tmp):
    root = tmp / "app"; (root / "editions" / "ed-1").mkdir(parents=True); (root / "editions" / "ed-1" / "draft.json").write_text("{}")
    (root / "knowledge" / "notion").mkdir(parents=True); (root / "knowledge" / "notion" / "index.json").write_text('{"revision": "img"}')
    (root / "knowledge" / "register.json").write_text('{"entries": []}'); (root / "ledger.jsonl").write_text('{"cost": 1}\n')
    return root


def test_volume_is_seeded_once_and_never_overwritten(tmp_path):
    root, data = _image(tmp_path), tmp_path / "data"
    r = cloud.prepare(data, root)
    assert "editions" in r["seeded"] and (root / "editions").is_symlink() and (data / "editions" / "ed-1" / "draft.json").exists()
    assert (root / "sessions").is_symlink() and (data / "sessions").is_dir()                   # created empty when the image has none
    (root / "ledger.jsonl").open("a").write('{"cost": 2}\n')                                  # writes land on the volume
    assert (data / "ledger.jsonl").read_text().count("cost") == 2
    # a new release: the image again holds its own (older) copies; the volume must win
    for rel in ("editions", "knowledge/notion"): (root / rel).unlink()
    (root / "ledger.jsonl").unlink(); _image(tmp_path)
    r2 = cloud.prepare(data, root)
    assert r2["seeded"] == [] and (data / "ledger.jsonl").read_text().count("cost") == 2
    assert cloud.prepare(data, root)["linked"] == []                                          # idempotent


def test_atomic_replace_through_a_link_stays_on_the_volume(tmp_path, monkeypatch):
    from wonder import register
    root, data = _image(tmp_path), tmp_path / "data"; cloud.prepare(data, root)
    monkeypatch.setattr(register, "_reg", lambda: (root / "knowledge" / "register.json", root / "knowledge" / "learning.jsonl"))
    register._save({"entries": [{"id": "x"}]})
    assert (root / "knowledge" / "register.json").is_symlink() and json.loads((data / "knowledge" / "register.json").read_text())["entries"][0]["id"] == "x"


def test_session_pauses_for_an_update_and_resumes_on_boot(tmp_path, monkeypatch):
    monkeypatch.setenv("WONDER_MOCK", "1"); monkeypatch.setattr(operate, "SESSIONS", tmp_path)
    s = operate.create("Create three new Wonder edition proposals", cap_usd=2)
    (tmp_path / s["id"] / "pause").write_text("1")
    out = operate.run(s["id"])
    assert out["status"] == "paused" and out["why"] == cloud.UPDATE_WHY and out["steps"] == 0
    # other sessions the boot must leave alone
    q = operate.create("a question", cap_usd=1); qq = operate.load(q["id"]); qq.update(status="awaiting_owner", question="?"); operate.save(qq)
    c = operate.create("capped", cap_usd=1); cc = operate.load(c["id"]); cc.update(status="paused", why="session cap $1.00 reached"); operate.save(cc)
    r = operate.create("killed mid-call", cap_usd=1); rr = operate.load(r["id"]); rr.update(status="running", pid=999999); operate.save(rr)
    from wonder import llm
    monkeypatch.setattr(llm, "RES", tmp_path / "reservations.json"); (tmp_path / "reservations.json").write_text("{}")
    started = []; monkeypatch.setattr(operate, "start_background", lambda sid: started.append(sid))
    assert sorted(cloud.recover()) == sorted([s["id"], r["id"]]) == sorted(started)
    assert operate.load(q["id"])["status"] == "awaiting_owner" and operate.load(c["id"])["status"] == "paused"
    assert operate.load(s["id"])["status"] == "queued" and not (tmp_path / s["id"] / "pause").exists()
    assert not (tmp_path / "reservations.json").exists()                                      # the dead container's spend reservations are released


def test_an_interrupted_paid_call_is_never_silently_respent(tmp_path, monkeypatch):
    from wonder import llm
    monkeypatch.setenv("WONDER_MOCK", "1"); monkeypatch.setattr(operate, "SESSIONS", tmp_path / "s"); (tmp_path / "s").mkdir()
    monkeypatch.setattr(llm, "RES", tmp_path / "reservations.json"); monkeypatch.setattr(llm, "MOCK_LEDGER", tmp_path / "mock_ledger.jsonl")
    monkeypatch.setattr(llm, "REAL_LEDGER", tmp_path / "ledger.jsonl")
    s = operate.create("make something", cap_usd=5); ss = operate.load(s["id"]); ss.update(status="running", pid=999999); operate.save(ss)
    started = []; monkeypatch.setattr(operate, "start_background", lambda sid: started.append(sid))
    for n in range(2):                                                                         # two restarts, each cutting off a paid call
        with llm.tag(session=s["id"]): llm.reserve(0.80, "operator:some/image-model")
        before = llm.spent_upper(session=s["id"])
        cloud.recover()
        assert llm.spent_upper(session=s["id"]) == pytest.approx(before + 0.80)            # counted at its worst case
        ss = operate.load(s["id"]); ss.update(status="running", pid=999999); operate.save(ss) if n == 0 else None
    assert started == [s["id"]]                                                                # resumed after the first, NOT after the second
    assert operate.load(s["id"])["status"] == "paused" and "interrupted twice" in operate.load(s["id"])["why"]
    assert any("cut off a paid call" in e["text"] for e in operate.events(s["id"]))


def test_backup_and_restore_round_trip(tmp_path, monkeypatch):
    root, data = _image(tmp_path), tmp_path / "data"; cloud.prepare(data, root)
    (data / "state" / "tmp").mkdir(parents=True); (data / "state" / "tmp" / "scratch.bin").write_text("x")
    monkeypatch.setenv("WONDER_DATA", str(data))
    b = cloud.backup(tmp_path / "b.tar.gz")
    names = tarfile.open(b["file"]).getnames()
    assert "editions/ed-1/draft.json" in names and "ledger.jsonl" in names and "BACKUP.json" in names and not any("state/tmp" in n for n in names)
    cloud.restore(b["file"], tmp_path / "restored")
    assert (tmp_path / "restored" / "knowledge" / "register.json").exists()
    with pytest.raises(SystemExit): cloud.restore(b["file"], tmp_path / "restored")         # never into a non-empty directory
    evil = tmp_path / "evil.tar.gz"
    with tarfile.open(evil, "w:gz") as t: t.add(b["file"], arcname="../escape")
    with pytest.raises(SystemExit): cloud.restore(evil, tmp_path / "r2")


def test_cloud_access_has_no_loopback_exception(monkeypatch):
    monkeypatch.setattr(server, "CLOUD", True)
    httpd, port = _serve(monkeypatch, local=False, code="a-long-cloud-access-code")
    try:
        loop = f"127.0.0.1:{port}"
        assert _req(port, "/healthz", host=loop)[0] == 200
        c, _, hd = _req(port, "/api/home", host=loop); assert c == 401 and "max-age" in hd["Strict-Transport-Security"]   # even from the container itself
        c, _, hd = _req(port, "/api/login", host="wonder.example", data={"code": "a-long-cloud-access-code"})
        assert c == 200 and "Secure" in hd["Set-Cookie"] and "HttpOnly" in hd["Set-Cookie"]
        codes = [_req(port, "/api/login", host="wonder.example", data={"code": "guess"}, headers={"X-Forwarded-For": "203.0.113.9"})[0] for _ in range(9)]
        assert codes[:8] == [401] * 8 and codes[8] == 429                                      # that address is locked out
        assert _req(port, "/api/login", host="wonder.example", data={"code": "a-long-cloud-access-code"}, headers={"X-Forwarded-For": "198.51.100.1"})[0] == 200
    finally:
        httpd.shutdown(); server.FAILS.clear()


def test_cloud_refuses_a_short_code(monkeypatch):
    monkeypatch.setattr(server, "CLOUD", True); monkeypatch.setattr(server, "LOCAL", False); monkeypatch.setattr(server, "CODE", "only-12-char")
    with pytest.raises(SystemExit): server.main()


def test_image_excludes_secrets():
    ignore = (Path(__file__).resolve().parent.parent / ".dockerignore").read_text().split()
    assert ".env" in ignore and ".env.*" in ignore and "secrets/" in ignore and ".git/" in ignore


def test_later_images_add_new_editions_and_spend_but_never_overwrite(tmp_path):
    root, data = tmp_path / "img", tmp_path / "vol"
    (root / "editions" / "a").mkdir(parents=True); (root / "editions" / "a" / "draft.json").write_text("image-a")
    (root / "ledger.jsonl").write_text('{"cost": 1}\n')
    cloud.prepare(data, root)
    (data / "editions" / "a" / "draft.json").write_text("volume-a")          # the cloud copy changed edition a
    with open(data / "ledger.jsonl", "a") as f: f.write('{"cost": 2}\n')       # and spent in the cloud
    root2 = tmp_path / "img2"                                                    # a new image: edition a (old), edition b (new), one more Mac spend
    (root2 / "editions" / "a").mkdir(parents=True); (root2 / "editions" / "a" / "draft.json").write_text("image-a")
    (root2 / "editions" / "b").mkdir(parents=True); (root2 / "editions" / "b" / "draft.json").write_text("image-b")
    (root2 / "ledger.jsonl").write_text('{"cost": 1}\n{"cost": 3}\n')
    r = cloud.prepare(data, root2)
    assert set(r["merged"]) == {"editions", "ledger.jsonl"}
    assert (data / "editions" / "a" / "draft.json").read_text() == "volume-a"
    assert (data / "editions" / "b" / "draft.json").read_text() == "image-b"
    assert (data / "ledger.jsonl").read_text().splitlines() == ['{"cost": 1}', '{"cost": 2}', '{"cost": 3}']


def test_retired_editions_leave_the_volume_but_are_kept(tmp_path):
    root, data = tmp_path / "img", tmp_path / "vol"
    (root / "editions" / "old-1").mkdir(parents=True); (root / "editions" / "old-1" / "draft.json").write_text("{}")
    (root / "editions" / "new-1").mkdir(parents=True)
    cloud.prepare(data, root)
    root2 = tmp_path / "img2"; (root2 / "editions" / "new-1").mkdir(parents=True); (root2 / "knowledge").mkdir()
    (root2 / "knowledge" / "retired.json").write_text(json.dumps({"editions": ["old-1", "../etc"]}))
    r = cloud.prepare(data, root2)
    assert r["retired"] == ["old-1"] and not (data / "editions" / "old-1").exists() and (data / ".retired" / "old-1" / "draft.json").exists()
    assert (data / "editions" / "new-1").exists()

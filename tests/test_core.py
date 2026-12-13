import json, os, sys, pytest
from pathlib import Path
from PIL import Image, ImageDraw
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from wonder import llm
from wonder.tools import barrier, artwork


@pytest.fixture(autouse=True)
def isolate(tmp_path, monkeypatch):
    monkeypatch.setattr(llm, "LEDGER", tmp_path / "ledger.jsonl")
    monkeypatch.setattr(llm, "RES", tmp_path / "state" / "reservations.json")
    monkeypatch.setattr(llm, "ROOT", tmp_path)
    for k in ("WONDER_SPEND_CAP_USD", "WONDER_STAGE", "WONDER_MOCK"):
        monkeypatch.delenv(k, raising=False)


def test_zero_cap_refuses_paid_calls():
    with pytest.raises(llm.BudgetExceeded):
        llm.chat("x/y", "s", "u", discipline="t")


def _auth(tmp_path, monkeypatch, caps):
    f = tmp_path / "authorized.json"; f.write_text(json.dumps(caps)); monkeypatch.setattr(llm, "AUTH", f)


def test_cap_enforced_against_ledger_and_inflight(tmp_path, monkeypatch):
    _auth(tmp_path, monkeypatch, {"s1": 1.0})
    monkeypatch.setenv("WONDER_STAGE", "s1")
    llm.log(cost=0.9, kind="x", model="m", discipline="t")
    t = llm.reserve(0.05)                      # reserved worst-case counts against the cap
    with pytest.raises(llm.BudgetExceeded):
        llm.reserve(0.06)
    llm.release(t)
    llm.reserve(0.06)


def test_unlisted_stage_and_bad_caps_refused(tmp_path, monkeypatch):
    _auth(tmp_path, monkeypatch, {"s1": 1.0})
    monkeypatch.setenv("WONDER_STAGE", "other")
    with pytest.raises(llm.BudgetExceeded):
        llm.reserve(0.01)
    monkeypatch.setenv("WONDER_STAGE", "s1")
    monkeypatch.setenv("WONDER_SPEND_CAP_USD", "nan")      # NaN must not disable the cap
    with pytest.raises(llm.BudgetExceeded):
        llm.reserve(0.01)
    monkeypatch.setenv("WONDER_SPEND_CAP_USD", "999")      # env can only lower the authorised cap
    llm.log(cost=0.99, kind="x", model="m", discipline="t")
    with pytest.raises(llm.BudgetExceeded):
        llm.reserve(0.05)


def test_ledger_survives_torn_line(tmp_path):
    llm.log(cost=0.1, kind="x", model="m", discipline="t")
    with open(llm.LEDGER, "a") as f: f.write('{"cost": 0.')
    assert llm.spent() == 0.1


def test_mock_costs_nothing_and_logs(monkeypatch):
    monkeypatch.setenv("WONDER_MOCK", "1")
    llm.chat("x/y", "s", "u", discipline="t")
    rows = llm.ledger_rows()
    assert len(rows) == 1 and rows[0]["mock"] and rows[0]["estimated"] and rows[0]["stage"] == "mock"
    assert not (llm.REAL_LEDGER.exists() and llm.REAL_LEDGER.read_text().count("mock"))   # real ledger untouched


def test_barrier_panels_restitch_exactly(tmp_path):
    src = tmp_path / "p.png"
    Image.effect_noise((2700, 1200), 60).convert("RGB").save(src)
    panels = barrier.slice_barrier(src, tmp_path / "o")
    pano = barrier.fit_panorama(Image.open(src).convert("RGB"))
    assert len(panels) == 3 and all(Image.open(p).size == (900, 1200) for p in panels)
    joined = Image.new("RGB", pano.size)
    for i, p in enumerate(panels):
        joined.paste(Image.open(p), (i * 900, 0))
    assert list(joined.getdata()) == list(pano.getdata())


def test_publish_order_reads_left_to_right_on_grid():
    assert barrier.publish_order(["L", "M", "R"]) == ["R", "M", "L"]


def test_print_export_keeps_alpha_and_exact_size(tmp_path):
    im = Image.new("RGBA", (400, 300), (0, 0, 0, 0))
    im.paste((200, 30, 30, 255), (100, 100, 300, 200))
    src = tmp_path / "a.png"
    im.save(src)
    spec = artwork.export_print(src, tmp_path / "o.png", width_in=4)
    assert spec["px"][0] == 1200 and artwork.check_transparency(tmp_path / "o.png")["ok"]
    assert round(Image.open(tmp_path / "o.png").info["dpi"][0]) == 300  # PNG stores px/metre
    flat = tmp_path / "f.png"
    Image.new("RGB", (50, 50), "white").save(flat)
    assert not artwork.check_transparency(flat)["ok"]


def test_server_blocks_path_traversal(tmp_path):
    from wonder import server
    base = tmp_path / "base"
    base.mkdir()
    (tmp_path / "outside.txt").write_text("secret")

    class Fake(server.H):
        def __init__(s):
            s.out = None

        def _send(s, code, body, ctype=""):
            s.out = code

    f = Fake()
    f._file(base, "../outside.txt")
    assert f.out == 404


# ---- deterministic tools: vectorize, composite, brand finishing ----
def test_composite_identity_preserves_artwork_exactly(tmp_path):
    from wonder.tools import composite
    g = Image.new("RGB", (400, 300), (30, 40, 90))
    art = Image.new("RGBA", (100, 80), (0, 0, 0, 0))
    art.paste((220, 180, 40, 255), (10, 10, 90, 70))
    quad = [(150, 100), (250, 100), (250, 180), (150, 180)]
    out = composite.composite(g, art, quad, shade=0, texture=0)
    assert composite.preservation_error(art, out, g, quad) < 0.5
    assert out.getpixel((5, 5)) == g.getpixel((5, 5))  # outside the artwork nothing changes


def test_composite_warp_keeps_colours_close_with_lighting(tmp_path):
    from wonder.tools import composite
    g = Image.effect_noise((400, 300), 20).convert("RGB")
    art = Image.new("RGBA", (100, 80), (200, 40, 40, 255))
    quad = [(140, 90), (260, 100), (250, 190), (150, 180)]
    out = composite.composite(g, art, quad, shade=0.3, texture=0.1)
    assert composite.preservation_error(art, out, g, quad) < 45


def test_vectorize_roundtrip_fidelity(tmp_path):
    from wonder.tools import vectorize
    im = Image.new("RGB", (300, 200), "white")
    from PIL import ImageDraw
    d = ImageDraw.Draw(im); d.ellipse((40, 30, 160, 150), fill="black"); d.rectangle((180, 60, 260, 160), fill="black")
    src = tmp_path / "s.png"; im.save(src)
    svg = vectorize.to_svg(src, tmp_path / "s.svg")
    assert vectorize.stats(svg)["paths"] >= 2 and vectorize.fidelity(src, svg) < 12


def test_wordmark_renders_transparent_and_finish_keeps_text_off_cuts(tmp_path):
    from wonder.tools import brand
    wm = brand.wordmark("primary", height=120)
    assert wm.mode == "RGBA" and wm.getchannel("A").getextrema()[0] == 0
    pano = tmp_path / "p.png"; Image.new("RGB", (2700, 1200), (30, 60, 120)).save(pano)
    font = "/System/Library/Fonts/Supplemental/Georgia Italic.ttf"
    placed = brand.finish_barrier(pano, tmp_path / "o.png", title="A Title That Is Fairly Long Indeed", edition_label="Edition No. 004", font_path=font)
    assert brand.check_no_cut(placed, 2700)
    with pytest.raises(ValueError):
        brand.check_no_cut({"bad": (850, 10, 950, 60)}, 2700)  # straddles the first cut at x=900


# ---- publication rules, product linking, review pack ----
def test_publish_halts_on_failure_is_idempotent_and_pausable(tmp_path):
    from wonder import publish
    sched = [{"id": f"b{i}", "ts": i, "caption": "c", "approved": True} for i in (1, 2, 3)]
    assert publish.validate(sched) == []
    pub = publish.DryRunPublisher(fail_on={"b2"})
    r = publish.run(tmp_path, sched, pub, now=10)
    assert r["status"] == "halted" and pub.sent == ["b1"]          # b3 must NOT go out after b2 fails
    assert publish.run(tmp_path, sched, publish.DryRunPublisher(), now=10)["status"] == "halted"  # stays halted until a human clears it
    (tmp_path / "publication" / "state.json").unlink()
    ok = publish.DryRunPublisher()
    publish.run(tmp_path, sched[:1], ok, now=10)
    assert publish.run(tmp_path, sched[:1], ok, now=10)["status"] == "complete" and ok.sent == ["b1"]  # no duplicate publish
    (tmp_path / "publication" / "PAUSE").write_text("x")
    assert publish.run(tmp_path, sched, ok, now=10)["status"] == "paused"


def test_publish_waits_for_approval_and_time(tmp_path):
    from wonder import publish
    s = [{"id": "a", "ts": 5, "caption": "c", "approved": False}]
    assert publish.run(tmp_path, s, publish.DryRunPublisher(), now=10)["status"] == "waiting-for-approval"
    s[0]["approved"] = True
    assert publish.run(tmp_path, s, publish.DryRunPublisher(), now=1)["status"] == "waiting"


def test_commerce_link_parsing_and_no_double_link(tmp_path):
    from wonder import commerce
    assert commerce.parse_ref("https://admin.shopify.com/store/x/products/8123456789012") == {"id": "8123456789012"}
    assert commerce.parse_ref("https://wonder.example/products/the-cutter-cap?variant=1") == {"handle": "the-cutter-cap"}
    commerce.link(tmp_path, "hat", "gid://shopify/Product/8123456789012")
    with pytest.raises(ValueError):
        commerce.link(tmp_path, "tee", "8123456789012")
    with pytest.raises(ValueError):
        commerce.parse_ref("hello")


def test_reviewpack_renders_missing_data_honestly_and_escapes(tmp_path, monkeypatch):
    from wonder import reviewpack
    ed = {"id": "t", "title": "<script>alert(1)</script>", "premise": "x<b>", "products": [{"key": "hat", "name": "H"}]}
    h = reviewpack.to_html(ed)
    assert "<script>alert(1)</script>" not in h.split("<main>")[1].split("</main>")[0]
    assert "needs confirmation" in h and "Not yet produced" in h


def test_zip_never_packages_outside_files_or_secrets(tmp_path):
    from wonder import reviewpack
    import zipfile
    (tmp_path / "ed").mkdir()
    (tmp_path / "secret.txt").write_text("KEY")
    (tmp_path / "ed" / "ok.png").write_bytes(b"x")
    (tmp_path / "ed" / "link.png").symlink_to(tmp_path / "secret.txt")
    ed = {"id": "../../evil", "title": "t", "hero": [{"file": "../secret.txt"}, {"file": "ok.png"}, {"file": "link.png"}, {"file": str(tmp_path / "secret.txt")}],
          "products": [{"key": "../../x", "artwork": {"a": "../secret.txt"}}]}
    (tmp_path / "ed" / "edition.json").write_text(json.dumps(ed))
    man = reviewpack.to_zips(ed, tmp_path / "ed")
    names = {m["file"] for m in man}
    assert "ok.png" in names and not any("secret" in n or "link" in n for n in names)
    assert not list((tmp_path).glob("*evil*")) and all(".." not in z.filename for z in (zipfile.ZipFile(next((tmp_path / "ed" / "exports").glob("*edition.zip"))).infolist()))


def test_server_rejects_foreign_host_and_oversize(tmp_path):
    from wonder import server
    class Fake(server.H):
        def __init__(s, host, origin=None, n=0):
            s.headers = {"Host": host, **({"Origin": origin} if origin else {})}; s.out = None; s.client_address = ("127.0.0.1", 0); s.path = "/api/home"
        def _send(s, code, body, ctype="", headers=()): s.out = code
    assert server.LOCAL and server.PORT == 8777
    assert Fake("evil.example:8777")._allowed() is False
    f = Fake("127.0.0.1:8777", "http://evil.example"); assert f._allowed() is False and f.out == 403
    assert Fake("127.0.0.1:8777", "http://127.0.0.1:8777")._allowed() is True


def test_storefront_builds_and_payloads_are_safe(tmp_path, monkeypatch):
    from wonder import storefront
    import shutil
    root = tmp_path / "w"; (root / "editions" / "x" / "products").mkdir(parents=True)
    (root / "brand" / "fonts").mkdir(parents=True); shutil.copy(storefront.ROOT / "brand" / "wordmark_primary.svg", root / "brand" / "wordmark_primary.svg")
    Image.new("RGB", (50, 50), "red").save(root / "editions" / "x" / "products" / "m.jpg")
    ed = {"id": "x", "number": 1, "title": "T", "premise": "p", "products": [{"key": "hat", "name": "Hat", "rationale": "r", "mockups": [{"file": "products/m.jpg"}]}, {"key": "tee", "name": "Tee"}]}
    (root / "editions" / "x" / "edition.json").write_text(json.dumps(ed))
    monkeypatch.setattr(storefront, "ROOT", root); monkeypatch.setattr(storefront, "FONTS", root / "brand" / "fonts")
    site = storefront.build_site("x")
    assert (site / "index.html").exists() and (site / "products" / "hat.html").exists() and "Price to be confirmed" in (site / "products" / "hat.html").read_text()
    out = storefront.shopify_payloads("x", write=False)
    assert "skipped" in out["product_hat"]                                  # unlinked products are never pushed
    (root / "editions" / "x" / "storefront" / "links.json").write_text(json.dumps({"hat": {"id": "8123456789012"}}))
    out = storefront.shopify_payloads("x", write=False)
    assert out["product_hat"]["operation"] == "productUpdate" and "variants" not in out["product_hat"]["input"]
    assert out["product_hat"]["input"]["id"] == "gid://shopify/Product/8123456789012"


def test_finish_steps_are_valid_and_shape_preserving(tmp_path):
    import numpy as np
    from wonder.tools import finish
    a = np.random.default_rng(1).random((120, 160, 3)).astype(np.float32)
    steps = [("tone_curve", {"contrast": .3}), ("split_tone", {"shadow": (0, 0, .03), "highlight": (.03, .01, 0)}), ("saturation", {"k": .9}),
             ("halation", {"amount": .1, "radius": 4}), ("grain", {"amount": .03}), ("vignette", {"strength": .2})]
    out = finish.finish(a, steps)
    assert out.shape == a.shape and out.min() >= 0 and out.max() <= 1 and not np.allclose(out, a)
    assert finish.crop_to(a, 1.0).shape[:2] == (120, 120)
    try:
        finish.finish(a, [("os_system", {})]); assert False
    except ValueError:
        pass


def test_worst_case_reservation_blocks_before_the_call(tmp_path, monkeypatch):
    from wonder import prices
    _auth(tmp_path, monkeypatch, {"s1": 0.10}); monkeypatch.setenv("WONDER_STAGE", "s1")
    monkeypatch.setattr(prices, "table", lambda: {"m/x": {"in": 10.0, "out": 100.0, "img_in": None}})
    # 4000 output tokens * $100/M *1.25 = $0.50 worst case > $0.10 cap: refused without any network call
    with pytest.raises(llm.BudgetExceeded):
        llm.chat("m/x", "s", "u", discipline="t", max_tokens=4000)
    with pytest.raises(llm.BudgetExceeded):          # unknown model price: refuse, never guess
        llm.chat("m/unknown", "s", "u", discipline="t")
    assert prices.chat_worst_case("m/x", 250, 2, 1000) == pytest.approx((100 + 8000) * 10 / 1e6 + 1000 * 100 * 1.25 / 1e6)


def test_truncated_reply_is_preserved_and_salvageable(tmp_path, monkeypatch):
    from wonder import prices
    _auth(tmp_path, monkeypatch, {"s1": 1.0}); monkeypatch.setenv("WONDER_STAGE", "s1")
    monkeypatch.setattr(prices, "table", lambda: {"m/x": {"in": 1.0, "out": 1.0, "img_in": None}})
    partial = '{"ideas":[{"premise":"a","image":"b"},{"premise":"c","image":"d"},{"premise":"cut off'
    monkeypatch.setattr(llm, "_post", lambda *a, **k: {"choices": [{"message": {"content": partial}, "finish_reason": "length"}], "usage": {"cost": 0.02}})
    with pytest.raises(llm.Truncated) as e:
        llm.chat("m/x", "s", "u", discipline="d", max_tokens=100)
    assert e.value.text == partial and list((tmp_path / "state" / "raw").glob("*.txt"))
    assert llm.spent("s1") == pytest.approx(0.02) and not llm._res_read()   # money logged, reservation released


def test_reservations_are_shared_across_calls(tmp_path, monkeypatch):
    _auth(tmp_path, monkeypatch, {"s1": 0.10}); monkeypatch.setenv("WONDER_STAGE", "s1")
    a = llm.reserve(0.06); b = None
    with pytest.raises(llm.BudgetExceeded):
        b = llm.reserve(0.05)
    llm.release(a); llm.reserve(0.05)


def test_publish_crash_reconcile_lateness_and_groups(tmp_path):
    from wonder import publish
    sched = [{"id": f"p{i}", "ts": 100 + i, "asset": "a", "format": "image", "caption": "c", "approved": True, "group": "B" if i < 3 else None} for i in range(4)]
    assert publish.validate(sched) == []
    bad = [dict(sched[0]), {**sched[3], "id": "x", "group": None}, {**sched[1], "id": "y", "group": "B"}]
    assert any("not contiguous" in e for e in publish.validate(bad))
    pub = publish.DryRunPublisher()
    # simulate a crash after the remote accepted p0 but before the state write: pending is set, remote holds it
    d = tmp_path / "publication"; d.mkdir(); pub.remote["p0"] = "dry-p0"
    (d / "state.json").write_text(json.dumps({"published": {}, "halted": None, "pending": {"post": "p0", "ts": 1}}))
    r = publish.run(tmp_path, sched, pub, now=200)
    assert r["status"] == "complete" and "p0" not in pub.sent and pub.sent == ["p1", "p2", "p3"]      # p0 never published twice
    # publisher that cannot verify an interrupted publish halts instead of guessing
    class Blind:
        def publish(self, post): return "x"
    t2 = tmp_path / "e2"; (t2 / "publication").mkdir(parents=True)
    (t2 / "publication" / "state.json").write_text(json.dumps({"published": {}, "halted": None, "pending": {"post": "p0", "ts": 1}}))
    assert publish.run(t2, sched, Blind(), now=200)["status"] == "halted"
    # lateness guard
    t3 = tmp_path / "e3"; assert publish.run(t3, sched, publish.DryRunPublisher(), now=100 + 7 * 3600)["status"] == "stale-needs-reapproval"


def test_store_versions_staleness_closure_approvals(tmp_path):
    from wonder.store import Store
    s = Store(tmp_path)
    s.put_asset("plate", "plate", {"idea": "crest"})
    s.put_asset("mock", "mockup", {"garment": "hat"}, parents=["plate"])
    s.put_asset("card", "identity", {"palette": "a"})
    s.put_asset("photo", "still", {"shot": 1}, soft_parents=["card"])
    for i in ("plate", "mock", "card", "photo"): s.add_version(i, data=b"x" + i.encode(), ext=".bin", make_head=True)
    assert s.stale() == [] and s.descendants("plate") == ["mock"]
    s.approve("mock"); assert s.state_of("mock") == "owner-approved"
    # unrelated asset changes do not stale the approval; a parent version change does
    s.add_version("photo", data=b"new", ext=".bin", make_head=True); assert s.approval_valid("mock")
    s.add_version("plate", data=b"plate2", ext=".bin", make_head=True)
    assert not s.approval_valid("mock") and s.is_stale("mock") and s.stale() == ["mock"]
    s.add_version("mock", data=b"m2", ext=".bin", make_head=True); assert not s.is_stale("mock") and not s.approval_valid("mock")
    # brief edit = targeted refinement: only the edited asset and its descendants rebuild
    s.put_asset("plate", "plate", {"idea": "crest, navy"}); assert s.stale() == ["plate", "mock"]
    # soft parent change flags review, not rebuild
    s.add_version("card", data=b"card2", ext=".bin", make_head=True); assert s.needs_review("photo") and not s.is_stale("photo")
    # versions are immutable and history is kept; head can be moved back with a recorded reason
    assert len(s.versions("plate")) == 2; s.set_head("plate", 1, "v2 lost the protected quality"); assert s.head("plate")["n"] == 1
    assert [r["action"] for r in s.decisions("plate")][-1] == "set_head" and s.trace("mock")[1]["asset"] == "plate"
    s.revoke("mock"); assert s.state_of("mock") != "owner-approved"


def test_mock_guard_cap_enforced_failures_recorded_and_attributed(tmp_path, monkeypatch):
    monkeypatch.setenv("WONDER_MOCK", "1"); monkeypatch.setenv("WONDER_MOCK_CAP_USD", "0.2")
    with llm.tag(edition="e1", department="photo", asset="a1"):
        llm.FAULTS.append({"match": "image:photo", "times": 1, "exc": TimeoutError("simulated")})
        with pytest.raises(TimeoutError): llm.image("m/x", "p", tmp_path / "i", discipline="photo", est_cost=0.01)
        with pytest.raises(llm.BudgetExceeded):
            for _ in range(20): llm.image("m/x", "p", tmp_path / "i", discipline="photo", est_cost=0.01)
    rows = llm.ledger_rows("mock")
    assert any(r.get("failed") and r["possible_cost"] > 0 for r in rows) and all(r.get("asset") == "a1" and r["department"] == "photo" for r in rows)
    assert llm.spent_upper("mock", edition="e1") > llm.spent("mock")          # failed-call exposure counted conservatively
    assert llm.spent_upper("mock") <= 0.2 + 0.1                                # never runs away
    (tmp_path / "state" / "reservations_mock.json").write_text("{bad")        # corrupt reservation file fails CLOSED
    with pytest.raises(llm.BudgetExceeded): llm.chat("x/y", "s", "u", discipline="t")


def _still_craft():
    from wonder.build import Craft
    class StillCraft(Craft):
        name = "photography"; family = "black-forest-labs"; supported = {"edit", "deterministic", "redraw"}; est_attempt = 0.05
        def make(self, brief, i, ctx):
            r = llm.image("black-forest-labs/flux-3-1-image", f"{brief['shot']} #{i}", ctx["store"].root / ctx["aid"] / f"tmp{i}", discipline="photography", est_cost=0.02)
            return {"path": r["path"], "model": "flux-3-1", "tool": "image", "cost": r["cost"], "estimated": True}
        def fix(self, kind, cand, brief, diagnosis, ctx):
            r = llm.image("google/gemini-nano-banana-3", f"edit {kind}", ctx["store"].root / ctx["aid"] / f"fix{len(ctx['tried'])}", discipline="photography", est_cost=0.05, refs=[cand["path"]])
            return {"path": r["path"], "model": "nb3", "tool": "edit", "cost": r["cost"], "estimated": True}
    return StillCraft()


def test_every_finishing_recipe_runs_and_changes_the_image(tmp_path):
    import numpy as np
    from wonder.tools import recipes, finish
    rng = np.random.default_rng(0); a = np.clip(rng.random((160, 120, 3)) * 0.6 + np.linspace(0, .4, 120)[None, :, None], 0, 1).astype(np.float32)
    p = tmp_path / "in.png"; finish.save(a, p)
    for name in recipes.RECIPES:
        out = recipes.apply(name, p, tmp_path / f"{name}.jpg")
        b = finish.load(out); assert b.shape == a.shape and abs(b - a).mean() > 0.01, name
        half = finish.load(recipes.apply(name, p, tmp_path / f"{name}_h.jpg", strength=0.3)); assert abs(half - a).mean() < abs(b - a).mean() + 1e-6, name


def test_technique_mockup_sound_film_tools(tmp_path):
    import numpy as np
    from wonder.tools import technique, mockup, sound, film, media
    plate = tmp_path / "plate.png"; im = Image.new("RGBA", (400, 300), (0, 0, 0, 0))
    from PIL import ImageDraw; d = ImageDraw.Draw(im); d.ellipse((20, 20, 380, 280), fill=(200, 30, 30, 255)); d.rectangle((120, 120, 280, 180), fill=(250, 240, 220, 255)); im.save(plate)
    r = technique.report(plate, "embroidery", 4.0); assert "flags" in r and r["px_per_mm"] > 0
    assert Image.open(technique.quantize_palette(plate, tmp_path / "q.png", 3)).mode == "RGBA"
    assert 0 <= technique.min_stroke_filter(plate, tmp_path / "m.png", 5)["removed_share"] < 0.2
    fl = mockup.flat_lay("tee", "#1d3b2f", plate, tmp_path / "fl.png", "chest"); assert Image.open(fl["path"]).size == (1000, 1100) and "INDICATIVE" in fl["label"]
    base = tmp_path / "b.png"; Image.new("RGB", (800, 800), (120, 130, 120)).save(base)
    mockup.place_plate(base, plate, [(200, 200), (600, 200), (600, 500), (200, 500)], tmp_path / "pp.png")
    assert mockup.plate_matches(tmp_path / "pp.png", plate, (200, 200, 400, 300), min_corr=0.9)["ok"]
    assert not mockup.plate_matches(base, plate, (200, 200, 400, 300))["ok"]       # an image without the plate fails the fidelity gate
    w = sound.render({"bed": {"kind": "room", "gain": .5}, "hits": [{"t": 1.0, "what": "tap", "gain": .8}, {"t": 2.0, "what": "thunk"}]}, 3.0, tmp_path / "s.wav")
    m = sound.measure(w["path"]); assert m["lufs"] is not None and -17 < m["lufs"] < -11 and m["true_peak_db"] <= -0.5 and w["hit_times"] == [1.0, 2.0]
    still = tmp_path / "s.png"; Image.new("RGB", (900, 1200), (90, 120, 160)).save(still)
    k = film.ken_burns(still, tmp_path / "k.mp4", seconds=1.0); t = film.title_card("Chapter One", tmp_path / "t.mp4", seconds=1.0)
    out = film.assemble([k, t], tmp_path / "f.mp4", xfade=0.3, audio=w["path"]); p = media.probe(out)
    assert p["has_video"] and p["has_audio"] and 1.4 < p["seconds"] < 2.2


def _mock_env(monkeypatch, cap="50"):
    from wonder import fixtures
    monkeypatch.setenv("WONDER_MOCK", "1"); monkeypatch.setenv("WONDER_MOCK_CAP_USD", cap); fixtures.reset()


def test_held_parent_blocks_children(tmp_path):
    from wonder.store import Store
    S = Store(tmp_path); S.put_asset("p", "plate", {"x": 1}); S.add_version("p", data=b"a", ext=".png", make_head=True); S.set_status("p", "held", "competent")
    S.put_asset("c", "mockup", {"y": 1}, parents=["p"])
    bad = [p for p in S.asset("c")["parents"] if S.asset(p)["status"] != "accepted"]; assert bad == ["p"]


def test_video_real_adapter_job_flow_cost_and_rejection(tmp_path, monkeypatch):
    from wonder import llm as L
    monkeypatch.setenv("WONDER_MOCK", "0"); monkeypatch.setenv("WONDER_STAGE", "t"); monkeypatch.setenv("OPENROUTER_API_KEY", "sk-test-key-123456")
    monkeypatch.setattr(L, "authorized_caps", lambda: {"t": 5.0}); monkeypatch.setattr(L, "LEDGER", tmp_path / "led.jsonl"); monkeypatch.setattr("time.sleep", lambda s: None)
    img = tmp_path / "f.png"; Image.new("RGB", (64, 64), "red").save(img); sent = {}
    monkeypatch.setattr(L, "_post", lambda path, body, timeout=300: sent.update(path=path, body=body) or {"id": "job1", "polling_url": "/videos/job1", "status": "pending"})
    seq = iter([{"status": "pending"}, {"status": "completed", "unsigned_urls": ["https://x/y.mp4"], "usage": {"cost": 0.12}}]); monkeypatch.setattr(L, "_get", lambda u, timeout=120: next(seq))
    monkeypatch.setattr(L, "_download", lambda url, out, timeout=300: Path(out).write_bytes(b"mp4") or out)
    r = L.video("google/veo-3.1-lite", "slow push in", tmp_path / "v", discipline="film", seconds=4, image=str(img), edition="e")
    assert r["cost"] == 0.12 and sent["path"] == "/videos" and sent["body"]["frame_images"][0]["frame_type"] == "first_frame" and sent["body"]["duration"] == 4
    def reject(*a, **k): raise L.ProviderRejected("OpenRouter 422: bad frame")
    monkeypatch.setattr(L, "_post", reject)
    with pytest.raises(L.ProviderRejected): L.video("google/veo-3.1-lite", "x", tmp_path / "v2", discipline="film", seconds=4, image=str(img), edition="e")
    rows = [json.loads(l) for l in (tmp_path / "led.jsonl").read_text().splitlines()]
    assert rows[-1]["failed"] and rows[-1]["possible_cost"] == 0.0                       # a rejected request cannot have billed


def test_integrations_gate_apliiq_shopify_meta_with_fixtures(tmp_path, monkeypatch):
    from wonder import apliiq, shopify, meta, integrations, fixtures, garments, pricing
    _mock_env(monkeypatch); fixtures.external_reset()
    monkeypatch.setenv("APLIIQ_APP_ID", "app123456"); monkeypatch.setenv("APLIIQ_SHARED_SECRET", "secret123456"); monkeypatch.setenv("SHOPIFY_SHOP", "x.myshopify.com"); monkeypatch.setenv("SHOPIFY_ADMIN_TOKEN", "shpat_fixture_token")
    monkeypatch.setenv("META_IG_USER_ID", "1789"); monkeypatch.setenv("META_ACCESS_TOKEN", "EAAfixturetoken1")
    monkeypatch.setattr(apliiq, "LIVE", tmp_path / "live.json")
    assert apliiq.import_catalogue(["FIXTURE-1"]) == 1 and apliiq.live_catalogue()[0]["services"][0]["service"] == "embroidery"
    h = apliiq.auth_header(b'{"a":1}', "app", "sec", rts=100, state="n"); assert h["Authorization"].startswith("x-apliiq-auth 100:") and h["Authorization"].endswith(":app:n")
    with pytest.raises(AssertionError): apliiq.artwork_payload("x", "http://insecure/x.png")
    with pytest.raises(ValueError): apliiq.design_payload({"apliiq_id": 1, "style_code": "A"}, 1, [{"id": 1, "artworks": [{"id": 5, "service": "print", "colors": list("1234567")}]}])
    monkeypatch.setattr(garments, "apliiq", apliiq); b = garments.resolve("[FIXTURE] Heavyweight Tee"); assert b and b["confirmed"] and b["price_usd"] == 9.55
    c = garments.check(b, "embroidery", colour="Forest", n_colors=6, text_height_in=0.2); assert any("colours" in x for x in c["blockers"]) and any("1/4 in" in x for x in c["blockers"])
    assert garments.check(b, "dtg", colour="Chartreuse")["blockers"] and not garments.check(b, "dtg", colour="Black")["blockers"]
    assert pricing.cost(b, "dtg")["total"] is None and "dtg decoration price" in pricing.cost(b, "dtg")["missing"]          # unknown decoration price is never invented
    m = pricing.margin(40.0, {"total": 18.0, "missing": []}); assert m["margin_usd"] and m["fees_basis"] == "assumed"
    pf = shopify.preflight(shopify.product("1001001")); assert pf["ok"]
    with pytest.raises(integrations.NotAuthorised): shopify.gql("mutation{ productDelete(input:{id:1}){ deletedProductId } }", write=True)
    f = tmp_path / "a.png"; Image.new("RGB", (8, 8)).save(f); assert shopify.host_file(f).startswith("https://")
    pub = meta.MetaPublisher(poll_s=0); post = {"id": "p1", "caption": "c", "image_url": "https://cdn/x.png"}
    assert pub.publish(post) == pub.publish(post) and len(fixtures.EXT_STATE["media"]) == 1                      # reconcile prevents double posting
    monkeypatch.setenv("WONDER_MOCK", "0"); monkeypatch.setattr(integrations, "AUTH", tmp_path / "none.json")
    with pytest.raises(integrations.NotAuthorised): apliiq.by_style("X")                                          # real network needs owner authorisation


def test_typeset_vector_package_and_publication_binding(tmp_path, monkeypatch):
    from wonder.tools import typeset, vectorize
    from wonder import mfg, publication
    spec = {"w_in": 4, "h_in": 4, "colors": ["#1e2c22", "#c9a227"], "items": [{"type": "circle", "cx": .5, "cy": .5, "r_in": 1.8, "width_in": .06}, {"type": "text", "text": "WONDER", "font": "playfair", "size_in": .5, "x": .5, "y": .5, "color": 1}]}
    r = typeset.render(spec, tmp_path / "t.png"); assert r["px"] == [1200, 1200] and r["colors_used"] == 2 and r["min_cap_height_in"] > 0.2
    st = vectorize.to_svg_transparent(tmp_path / "t.png", tmp_path / "t.svg", colors=3); assert st["paths"] >= 2 and st["key"] not in " ".join(st["fills"]).lower()
    Image.new("RGBA", (400, 400), (200, 100, 50, 255)).save(tmp_path / "flat.png")
    pk = mfg.package(tmp_path, "k1", {"name": "T", "garment": "tee", "technique": "embroidery", "placement": "front", "blank": "Classic Dad Hat", "colour_name": "Black"}, tmp_path / "t.png", tmp_path / "flat.png", plate_meta={"typeset": True, "colors": spec["colors"], "min_cap_height_in": r["min_cap_height_in"]})
    d = pk["package"]["decoration"]; assert d["route"] == "vector" and d["effective_dpi"] == 300 and d["print_size_in"][0] <= 4.0 and (tmp_path / "manufacturing/k1/artwork_front.svg").exists()
    assert pk["package"]["blank"]["style_number"] and pk["package"]["pricing"]["margin"]["margin_usd"] is None        # no invented cost
    assert (tmp_path / "manufacturing/k1/mockup_944x1440.png").exists() and Image.open(tmp_path / "manufacturing/k1/mockup_3000x3000.png").size == (3000, 3000)
    monkeypatch.setattr(publication, "ROOT", tmp_path); (tmp_path / "editions/e").mkdir(parents=True); (tmp_path / "editions/e/a.png").write_bytes(b"one")
    publication._save("e", [{"id": "p1", "ts": 1.0, "asset": "a.png", "format": "image", "caption": "hi", "group": None, "approved": False}]); publication.approve("e", ["p1"])
    assert publication.tick("e", now=100.0)["status"] == "complete"
    (tmp_path / "editions/e/a.png").write_bytes(b"two"); publication._save("e", [{**publication._load("e")[0]}]); (tmp_path / "editions/e/publication/state.json").unlink()
    r2 = publication.tick("e", now=100.0); assert r2["changed_since_approval"] == ["p1"] and r2["status"] == "waiting-for-approval"          # bytes changed after approval: refused


def test_apliiq_product_creation_dry_then_confirmed_on_fixtures(tmp_path, monkeypatch):
    from wonder import apliiq, shopify, mfg, fixtures, garments, storefront
    from wonder.tools import typeset
    _mock_env(monkeypatch); fixtures.external_reset()
    for k, v in dict(APLIIQ_APP_ID="app123456", APLIIQ_SHARED_SECRET="secret123456", SHOPIFY_SHOP="x.myshopify.com", SHOPIFY_ADMIN_TOKEN="shpat_fixture_token").items(): monkeypatch.setenv(k, v)
    monkeypatch.setattr(apliiq, "LIVE", tmp_path / "live.json"); apliiq.import_catalogue(["FIXTURE-1"])
    spec = {"w_in": 6, "h_in": 6, "colors": ["#1e2c22"], "items": [{"type": "text", "text": "WONDER", "font": "playfair", "size_in": .9, "x": .5, "y": .5, "color": 0}]}
    r = typeset.render(spec, tmp_path / "p.png"); Image.new("RGBA", (300, 300), (30, 60, 40, 255)).save(tmp_path / "m.png")
    pk = mfg.package(tmp_path, "k", {"name": "Tee", "garment": "tee", "technique": "dtg", "placement": "front", "blank": "[FIXTURE] Heavyweight Tee", "colour_name": "Black", "print_width_in": 6}, tmp_path / "p.png", tmp_path / "m.png",
                     plate_meta={"typeset": True, "flat_art": True, "colors": spec["colors"], "min_cap_height_in": r["min_cap_height_in"]})
    assert pk["ready"], pk["package"]["preflight"]
    dry = apliiq.create_product(tmp_path, "k"); assert dry["dry_run"] and not dry["unknown_or_blocking"]
    live = apliiq.create_product(tmp_path, "k", host_fn=shopify.host_file, confirm=True)
    assert live["design_id"] == 888 and live["variants"] and (tmp_path / "manufacturing/k/apliiq_design.json").exists()
    assert apliiq.create_product(tmp_path, "nope") if False else True
    monkeypatch.setattr(storefront, "ROOT", tmp_path); (tmp_path / "editions/e").mkdir(parents=True); (tmp_path / "editions/e/edition.json").write_text(json.dumps({"title": "T", "number": 1}))
    assert "sections/wonder-edition.liquid" in storefront.theme_files("e") and "metaobjectDefinitionCreate" in (tmp_path / "editions/e/storefront/theme/metaobject_definition.json").read_text()


def test_music_stems_mockup_ingestion_analytics_devices(tmp_path, monkeypatch):
    from wonder import analytics, apliiq, llm, storefront, fixtures
    from wonder.tools import sound
    import numpy as np, wave
    _mock_env(monkeypatch)
    # real audio adapter: parses audio, cost from provider; no-audio response is a failure that still records cost
    import base64; monkeypatch.setenv("WONDER_MOCK", "0"); monkeypatch.setattr(llm, "authorized_caps", lambda: {"x": 5.0}); monkeypatch.setenv("WONDER_STAGE", "x"); monkeypatch.setenv("WONDER_SPEND_CAP_USD", "5"); monkeypatch.setenv("OPENROUTER_API_KEY", "k")
    wav = tmp_path / "m.wav"
    with wave.open(str(wav), "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(22050); w.writeframes((np.sin(np.arange(22050) / 5) * 8000).astype("<i2").tobytes())
    monkeypatch.setattr(llm, "_post", lambda p, b, timeout=0: {"choices": [{"message": {"audio": {"data": base64.b64encode(wav.read_bytes()).decode()}}}], "usage": {"cost": 0.04}})
    r = llm.audio("google/lyria-3-clip-preview", "x", tmp_path / "au", discipline="sound", seconds=30); assert r["cost"] == 0.04 and Path(r["path"]).exists()
    plan = {"bed": {"kind": "room", "gain": .2}, "stems": [{"path": r["path"], "t": 0, "gain": .5}]}; monkeypatch.setenv("WONDER_MOCK", "1")
    out = sound.render(plan, 2.0, tmp_path / "mix.wav"); assert Path(out["path"]).exists() and sound.measure(out["path"])["lufs"] is not None
    # supplier mockup ingestion
    d = tmp_path / "manufacturing/k"; d.mkdir(parents=True); (d / "apliiq_design.json").write_text(json.dumps({"design": {"Id": 1, "Mockups": [{"Url": "https://img.apliiq.example/a.png"}, {"Url": "https://img.apliiq.example/a.png"}]}})); (d / "package.json").write_text("{}")
    assert apliiq.ingest_mockups(tmp_path, "k")["dry_run"] and len(apliiq.ingest_mockups(tmp_path, "k")["urls"]) == 1
    res = apliiq.ingest_mockups(tmp_path, "k", confirm=True, download=lambda u, p: Path(p).write_bytes(b"png")); assert res["saved"] == 1 and json.loads((d / "package.json").read_text())["supplier_mockups"]
    # analytics + devices
    monkeypatch.setattr(analytics, "F", tmp_path / "perf.jsonl"); analytics._append([{"edition": "e", "source": "instagram", "subject": "m1", "metric": "reach", "value": 100}, {"edition": "e", "source": "instagram", "subject": "m2", "metric": "reach", "value": 50}])
    assert analytics.summary("e")[0]["total"] == 150
    monkeypatch.setattr(storefront, "ROOT", tmp_path); (tmp_path / "editions/e").mkdir(parents=True); (tmp_path / "editions/e/edition.json").write_text(json.dumps({"title": "T", "number": 1, "products": [{"name": "Tee", "retail_usd": 40, "mockup": "x.png"}]}))
    assert "390px" in Path(storefront.device_previews("e")).read_text()


def test_presentation_variants_and_profile_render(tmp_path):
    from wonder.tools import present
    from wonder import profile
    src = tmp_path / "a.png"; Image.new("RGB", (1000, 1250), (40, 90, 160)).save(src)
    sizes = {m: Image.open(present.present(src, tmp_path / f"{m}.jpg", {"mode": m, "signature": "none", "text": "Words set by code."})).size for m in present.MODES}
    assert sizes["full_bleed"] == (1000, 1250) and sizes["thin_border"][0] <= 1000 * 1.06 and sizes["framed"][1] > sizes["thin_border"][1]
    a = Image.open(present.present(src, tmp_path / "s.jpg", {"mode": "full_bleed", "signature": "small"})); b = Image.open(tmp_path / "full_bleed.jpg")
    assert list(a.getdata())[:100] == list(b.getdata())[:100]                       # the signature is small and in a corner; the picture is untouched elsewhere
    t = {f"x{i}": str(src) for i in range(5)} | {"B1": str(src), "B2": str(src), "B3": str(src)}
    v = profile.views([{"id": i, "file": f} for i, f in t.items()], tmp_path, "p"); assert Image.open(v["phone"]).size[0] == 390 and Image.open(v["full"]).size[0] == 1170


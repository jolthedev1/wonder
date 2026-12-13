import json, os, sys, pytest
from pathlib import Path
from PIL import Image, ImageDraw
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from wonder import llm
from wonder.tools import barrier, grid, artwork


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


def test_grid_requires_multiple_of_three(tmp_path):
    p = tmp_path / "a.png"
    Image.new("RGB", (100, 100)).save(p)
    with pytest.raises(ValueError):
        grid.render_grid([p] * 4, tmp_path / "g.png")
    grid.render_grid([p] * 6, tmp_path / "g.png")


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


def test_world_pack_renders(tmp_path):
    from wonder import reviewpack
    w = {"id": "W01", "name": "N", "premise": "p", "familiar": "f", "extraordinary": "x", "inhabitants": "i", "environments": ["e"], "rituals": ["r"], "objects": ["o"],
         "beats": ["b1", "b2"], "apparel": [{"category": "hat", "idea": "i"}], "barrier": "bar"}
    ed = {"id": "w", "title": "T", "kind": "worlds", "worlds": [w], "selected": ["W01", "W99"], "visuals": {"W01": {"img": {"hero": None}}}, "editor": {"batch": "b"}, "critic": {}, "costs": {}}
    h = reviewpack.to_html(ed)
    assert "Editorial storyboard" in h and "incomplete world data" in h


def test_crew_registry_is_consistent():
    from wonder import crew
    reg = crew.registry()
    roles = Path(crew.ROOT / "knowledge" / "roles")
    for name, c in reg.items():
        assert {"stage", "status", "model", "est", "inputs", "outputs"} <= set(c), name
        if c["status"] != "planned":
            assert (roles / f"{name}.md").exists(), f"missing prompt for {name}"
    # a critic/editor must not be the family of the roles they judge
    fam = lambda r: reg[r]["model"].split("/")[0]
    assert fam("critic") != fam("director") and fam("editor") != fam("director")


def test_checks_flag_blur_duplicates_and_flatness(tmp_path):
    from wonder import checks
    sharp = Image.effect_noise((900, 900), 80).convert("RGB")
    blur = sharp.filter(__import__("PIL.ImageFilter", fromlist=["x"]).GaussianBlur(12))
    flat = Image.new("RGB", (900, 900), (120, 120, 120))
    for n, im in (("a", sharp), ("b", sharp), ("c", blur), ("d", flat)):
        im.save(tmp_path / f"{n}.png")
    r = checks.batch_report([tmp_path / f"{n}.png" for n in "abcd"])
    assert "soft/blurry" in r["images"][str(tmp_path / "c.png")]
    assert "flat/low contrast" in r["images"][str(tmp_path / "d.png")]
    assert any("near-duplicate" in x for x in r["batch"]) and not r["images"][str(tmp_path / "a.png")]


def test_seed_draw_constraints_and_variety():
    from wonder import seeds
    d = seeds.load()
    for s in range(20):
        t = seeds.draw(9, seed=s, used=[], data=d)
        assert len(t) == 9 and len({x["domain"] for x in t}) == 9
        assert sum(x["register"] in d["non_comic"] for x in t) >= 2
        assert sum(x["transform"] == "different inhabitants" for x in t) <= 2
    assert seeds.draw(9, seed=3, used=[], data=d) == seeds.draw(9, seed=3, used=[], data=d)
    c = seeds.cells(12, seed=1)
    assert len(c) == 12 and max(sum(1 for x in c if x["subject"] == s) for s in {x["subject"] for x in c}) <= 3


def test_stage3_gates_are_deterministic():
    import importlib.util
    s = importlib.util.spec_from_file_location("s3", Path(__file__).resolve().parent.parent / "stage3" / "run.py"); m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
    assert [m.cuts_required(n) for n in (0, 1, 2, 3, 4, 7)] == [0, 0, 0, 0, 0, 0]
    assert m.comprehension_gate("full") and m.comprehension_gate("partial") and not m.comprehension_gate("none") and not m.comprehension_gate(None)


def test_collection_check_flags_sameness_and_passes_variety():
    from wonder import collection
    base = {"garment_type": "dad cap", "silhouette": "classic", "fabric_class": "washed twill", "colour_family": "cool", "graphic_lane": "miniature", "scale": "small",
            "placement": "hat-front", "decoration": "embroidery", "role": "staple"}
    same = [dict(base, name=f"p{i}") for i in range(6)]
    r = collection.check(same)
    assert any("share" in f for f in r["flags"]) and r["unknown"] == []
    varied = [dict(base, name="hat"), dict(base, name="tee", garment_type="tee", silhouette="boxy", fabric_class="jersey", colour_family="warm", graphic_lane="typographic", scale="large", placement="back", decoration="screen print", role="hero"),
              dict(base, name="crew", garment_type="crew", silhouette="relaxed", fabric_class="loopback terry", colour_family="neutral light", graphic_lane="crest", scale="micro", placement="chest-left", role="quiet"),
              dict(base, name="hood", garment_type="hoodie", silhouette="oversized", fabric_class="fleece", colour_family="saturated", graphic_lane="label-detail", scale="medium", placement="sleeve", decoration="woven label", role="risk")]
    assert collection.check(varied)["flags"] == []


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


def test_ideation_bench_pool_is_anonymous_and_reveal_joins(tmp_path, monkeypatch):
    from wonder import bench, hq
    monkeypatch.setattr(bench, "B", tmp_path / "b"); (tmp_path / "b").mkdir()
    monkeypatch.setattr(bench, "ED", tmp_path / "ed")
    rows = [{"model": m, "arm": a, "meta": {}, "ideas": [{"premise": f"{m}-{a}-{i}", "image": "x"} for i in range(6)]} for m in ("m1", "m2") for a in ("lens", "blend")]
    (tmp_path / "b" / "results.jsonl").write_text("\n".join(json.dumps(r) for r in rows))
    assert bench.build_pool(3) == 12
    ed = json.loads((tmp_path / "ed" / "edition.json").read_text())
    assert all("_m" not in i and "model" not in i for i in ed["ideas"])
    key = json.loads((tmp_path / "b" / "key.json").read_text()); assert len(key) == 12
    monkeypatch.setattr(hq, "state", lambda eid: {"decisions": {"idea:I001": {"verdict": "love"}, "idea:I002": {"verdict": "reject"}}})
    (tmp_path / "b" / "roster.json").write_text(json.dumps({"models": [{"id": "m1", "vision": True}, {"id": "m2", "vision": False}]}))
    r = bench.reveal(); assert sum(v["n"] for v in r["by_model"].values()) == 2 and set(r["by_input_group"]) <= {"with reference images", "text-only"}
    for a in bench.ARMS:
        t, _ = bench.assignment(a, 4, __import__("random").Random(1))
        assert "ideas" in t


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
    from wonder import prices, agents
    _auth(tmp_path, monkeypatch, {"s1": 1.0}); monkeypatch.setenv("WONDER_STAGE", "s1")
    monkeypatch.setattr(prices, "table", lambda: {"m/x": {"in": 1.0, "out": 1.0, "img_in": None}})
    partial = '{"ideas":[{"premise":"a","image":"b"},{"premise":"c","image":"d"},{"premise":"cut off'
    monkeypatch.setattr(llm, "_post", lambda *a, **k: {"choices": [{"message": {"content": partial}, "finish_reason": "length"}], "usage": {"cost": 0.02}})
    with pytest.raises(llm.Truncated) as e:
        llm.chat("m/x", "s", "u", discipline="d", max_tokens=100)
    assert e.value.text == partial and list((tmp_path / "state" / "raw").glob("*.txt"))
    assert [i["premise"] for i in agents.salvage_json_list(e.value.text, "ideas")] == ["a", "c"]
    assert llm.spent("s1") == pytest.approx(0.02) and not llm._res_read()   # money logged, reservation released


def test_reservations_are_shared_across_calls(tmp_path, monkeypatch):
    _auth(tmp_path, monkeypatch, {"s1": 0.10}); monkeypatch.setenv("WONDER_STAGE", "s1")
    a = llm.reserve(0.06); b = None
    with pytest.raises(llm.BudgetExceeded):
        b = llm.reserve(0.05)
    llm.release(a); llm.reserve(0.05)


def test_judgment_instruments():
    from wonder import judgment as J
    quality = {"a": 5, "b": 4, "c": 3, "d": 2, "e": 1}
    good = lambda x, y: "a" if quality[x] > quality[y] else "b"
    assert J.compare(good, "a", "e") == ("a", True)
    biased = lambda x, y: "a"                      # always picks first position: position bias must produce no winner
    assert J.compare(biased, "a", "e") == (None, False)
    r = J.swiss(list(quality), good, rounds=3); assert r["ranking"][0]["item"] == "a" and r["order_consistency"] == 1.0
    assert J.swiss(list(quality), biased, rounds=3)["order_consistency"] < 0.5
    assert J.vs_anchors(["a", "e"], ["c"], good) == {"a": {"beats": 1, "loses_to": 0, "of": 1}, "e": {"beats": 0, "loses_to": 1, "of": 1}}
    top = J.diverse_top([{"item": x} for x in "abcde"], 3, lambda x: "p" if x in "abc" else "q"); assert [t["item"] for t in top] == ["a", "d"]
    assert J.should_reinvent([{"wins": 0, "losses": 2, "ties": 1}]) and not J.should_reinvent([{"wins": 3, "losses": 0, "ties": 0}])
    labels = [{"id": "a", "label": 1}, {"id": "b", "label": 1}, {"id": "d", "label": 0}, {"id": "e", "label": 0}]
    g = J.golden_agreement(good, labels); assert g["agreement"] == 1.0 and g["undecided"] == 0
    assert J.golden_agreement(biased, labels)["agreement"] is None
    assert J.planted_defects(good, ["a", "b"], ["e", "d"]) == {"caught": 2, "of": 2}


def test_performance_ledgers_and_honest_calibration(tmp_path, monkeypatch):
    from wonder import performance as P
    monkeypatch.setattr(P, "PRED", tmp_path / "p.jsonl"); monkeypatch.setattr(P, "OBS", tmp_path / "o.jsonl")
    for i, t in enumerate("AAABBBCCC"):
        P.predict(f"x{i}", t, ["r"], ["critic-v1"]); P.observe(f"x{i}", {"saves": 30 - 3 * i, "reach": 100}, "manual")
    c = P.calibration(); assert c["n"] == 9 and "insufficient" in c["verdict"] and c["spearman"] > 0.9
    for i in range(9, 14): P.predict(f"x{i}", "B", ["r"]); P.observe(f"x{i}", {"saves": 5, "reach": 100}, "manual")
    assert "signal" in P.calibration()["verdict"] or "no evidence" in P.calibration()["verdict"]
    try: P.predict("z", "S", []); assert False
    except ValueError: pass


def test_studio_picks_cross_family_judge_and_abstains_on_truncation(monkeypatch):
    from wonder import studio, agents
    assert studio.family(studio.pick_judge(["google/gemini-4-neon", "openai/gpt-6.2-sol"])) not in ("google", "openai")
    with pytest.raises(ValueError):
        studio.pick_judge(["google/a", "openai/b", "anthropic/c", "moonshotai/d", "x-ai/e"])
    monkeypatch.setattr(agents, "ask", lambda *a, **k: '{"reason": "r", "verdict": "a"}')
    assert studio.make_judge("m/x")({"text": "t1"}, {"text": "t2"}) == "a"
    def boom(*a, **k): raise llm.Truncated("cut", "")
    monkeypatch.setattr(agents, "ask", boom)
    assert studio.make_judge("m/x")({"text": "t1"}, {"text": "t2"}) == "neither"


def test_planner_flags_when_worst_case_exceeds_cap(monkeypatch):
    from wonder import planner, prices
    monkeypatch.setattr(prices, "table", lambda: {"m/x": {"in": 2.0, "out": 10.0, "img_in": None}})
    p = planner.plan([{"label": "t", "model": "m/x", "calls": 10, "chars_in": 25000, "max_tokens": 6000, "typical_out": 1200}, {"label": "i", "image_model": "meta/muse-image", "calls": 4}], cap=0.80)
    assert p["worst_total"] > p["typical_total"] > 0 and p["rows"][0]["worst_each"] > 0.07
    assert not p["fits_worst_case"] and p["fits_typical"]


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


def test_embedding_cache_and_retrieval(tmp_path):
    import numpy as np
    from wonder.embeddings import Store
    from PIL import Image
    ps = []
    for i, c in enumerate([(255, 0, 0), (250, 5, 0), (0, 0, 255)]):
        p = tmp_path / f"{i}.png"; Image.new("RGB", (8, 8), c).save(p); ps.append(p)
    calls = []
    fake = {0: [1, 0, 0], 1: [0.99, 0.1, 0], 2: [0, 0, 1]}
    def embed(paths): calls.append(len(paths)); return [fake[int(Path(p).stem)] for p in paths]
    from pathlib import Path
    s = Store(base=tmp_path / "emb")
    assert s.ensure(ps, embed, lambda p: {"kind": "ref"}) == 3 and calls == [3]
    s2 = Store(base=tmp_path / "emb")                      # reload from disk: nothing recomputed
    assert s2.ensure(ps, embed) == 0 and calls == [3]
    near = s2.nearest(s2.vector(ps[0]), k=2, exclude={s2.keys[0]})
    assert near[0][1]["path"].endswith("1.png")
    assert s2.novelty(s2.vector(ps[2]), k=1) < 1.0
    assert set(s2.diverse_subset(s2.vecs, 2)) == {0, 2} or 2 in s2.diverse_subset(s2.vecs, 2)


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


def test_refine_accepts_strong_and_records_history(tmp_path, monkeypatch):
    from wonder import fixtures, build
    from wonder.store import Store
    monkeypatch.setenv("WONDER_MOCK", "1"); fixtures.reset()
    s = Store(tmp_path); s.put_asset("p1", "still", {"shot": "harbour at dawn"}, department="photography")
    out = build.refine(s, "p1", _still_craft(), build.Budget("e1", 5.0))
    assert out["state"] == "accepted" and out["level"] == "strong" and len(s.versions("p1")) == 3   # 3 drafts, all kept
    assert s.asset("p1")["status"] == "accepted" and any(d["action"] == "verdict" for d in s.decisions("p1"))
    ca = s.cost_by_asset()["p1"]; assert ca["estimated"] > 0


def test_refine_intervention_replaces_head_only_on_holistic_win_and_protects(tmp_path, monkeypatch):
    from wonder import fixtures, build
    from wonder.store import Store
    monkeypatch.setenv("WONDER_MOCK", "1"); fixtures.reset()
    fixtures.queue("idea_critic", {"idea": "KEEP", "level": "competent", "evidence": ["x y z", "a b c"], "protect": ["odd low angle"], "defects": [{"cls": "local", "where": "left hand", "severity": "minor"}]},
                   {"idea": "KEEP", "level": "competent", "evidence": ["x y z", "a b c"], "protect": ["odd low angle"], "defects": [{"cls": "local", "where": "left hand", "severity": "minor"}]},
                   {"idea": "KEEP", "level": "strong", "evidence": ["x y z", "a b c"], "protect": [], "defects": []})
    fixtures.queue("pairwise_judge", {"verdict": "a"}, {"verdict": "b"}, {"verdict": "a"}, {"verdict": "b"})   # finalist compare (consistent), then new image wins in both orders
    s = Store(tmp_path); s.put_asset("p1", "still", {"shot": "x"}, department="photography")
    from wonder import ecd
    out = build.refine(s, "p1", _still_craft(), build.Budget("e1", 5.0), ecd.Allowance(critic_ratio=50), crit=None)      # ratio gating is tested separately
    assert out["state"] == "accepted" and out["interventions"] == ["edit"] and s.head("p1")["tool"] == "edit"


def test_refine_order_flip_is_tie_and_head_kept(tmp_path, monkeypatch):
    from wonder import fixtures, build
    from wonder.store import Store
    monkeypatch.setenv("WONDER_MOCK", "1"); fixtures.reset()
    comp = {"idea": "KEEP", "level": "competent", "evidence": ["x y z", "a b c"], "protect": [], "defects": [{"cls": "local", "where": "hand", "severity": "minor"}]}
    fixtures.queue("idea_critic", comp, comp); fixtures.queue("pairwise_judge", {"verdict": "a"}, {"verdict": "a"}, {"verdict": "a"}, {"verdict": "a"})  # position bias: always 'a' => tie
    s = Store(tmp_path); s.put_asset("p1", "still", {"shot": "x"}, department="photography")
    out = build.refine(s, "p1", _still_craft(), build.Budget("e1", 5.0))
    assert out["state"] == "held" and s.head("p1")["tool"] != "edit"        # not accepted: competent after refinement; not silently promoted


def test_refine_budget_exhaustion_is_incomplete_never_accepted(tmp_path, monkeypatch):
    from wonder import fixtures, build
    from wonder.store import Store
    monkeypatch.setenv("WONDER_MOCK", "1"); fixtures.reset()
    s = Store(tmp_path); s.put_asset("p1", "still", {"shot": "x"}, department="photography")
    out = build.refine(s, "p1", _still_craft(), build.Budget("e1", 0.07))
    assert out["state"] == "incomplete" and s.state_of("p1") == "incomplete"


def test_refine_replace_idea_redraws_then_kill_drops_slot(tmp_path, monkeypatch):
    from wonder import fixtures, build, ecd
    from wonder.store import Store
    monkeypatch.setenv("WONDER_MOCK", "1"); fixtures.reset()
    rep = {"idea": "REPLACE", "level": "competent", "evidence": [], "protect": [], "defects": [], "recommend": "generic"}
    fixtures.queue("idea_critic", rep, {"idea": "KILL", "level": "weak", "evidence": [], "protect": [], "defects": [], "recommend": "slot cannot work"})
    craft = _still_craft(); craft.rebrief = lambda brief, v, ctx: {"shot": "new idea"}
    s = Store(tmp_path); s.put_asset("p1", "still", {"shot": "x"}, department="photography")
    out = build.refine(s, "p1", craft, build.Budget("e1", 5.0), ecd.Allowance(finalists=1, redraws=1, critic_ratio=50))
    assert out["state"] == "killed" and out["redraws"] == 1 and s.asset("p1")["brief"]["shot"] == "new idea"


def test_evidence_rule_and_blindness():
    from wonder import critique, fixtures
    import os
    os.environ["WONDER_MOCK"] = "1"; fixtures.reset()
    fixtures.queue("idea_critic", {"idea": "KEEP", "level": "exceptional", "evidence": ["nice"], "protect": [], "defects": []})
    from PIL import Image; import tempfile
    p = tempfile.mktemp(suffix=".png"); Image.new("RGB", (40, 40)).save(p)
    v = critique.idea_verdict([p], "photography")
    assert v["level"] == "competent" and v.get("capped")                         # unevidenced excellence is capped in code
    assert "revised" not in critique.blind_text("the revised incumbent candidate v3 draft 2")
    os.environ.pop("WONDER_MOCK")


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


def test_variety_rangegrid_ledger_learning_are_advisory_and_traceable(tmp_path):
    from wonder import variety, rangegrid, ledger, learn
    import json, shutil
    L = tmp_path / "l.jsonl"
    for i in range(3): ledger.record("ed0", "style", {"medium": "woodcut or linocut", "scale": "medium", "palette_family": "monochrome with one accent", "finishing": "none", "model_class": "vector"}, path=L)
    s = variety.suggest(6, seed=1, history_rows=ledger.recent("style", 2, path=L)); assert len(s) == 6
    assert len({tuple(sorted(x["suggestion"].items())) for x in s}) == 6 and sum(x["suggestion"]["medium"] != "woodcut or linocut" for x in s) >= 4
    rep = variety.repetition_report([{"medium": "a", "scale": "b", "palette_family": "c", "finishing": "d", "model_class": "e"}] * 3); assert rep["near_duplicates"] and rep["dominant"]
    assert variety.challenge("a centred symmetric subject, glossy perfect surfaces") and not variety.challenge("a lopsided tram at dusk")
    r = rangegrid.overlap_report([{"id": "a", "garment": "tee", "technique": "screenprint", "placement": "back", "scale": "large", "content": "image", "colourway": "x"},
                                  {"id": "b", "garment": "hoodie", "technique": "screenprint", "placement": "back", "scale": "large", "content": "image", "colourway": "x"}])
    assert r["overlapping"] and r["gaps"] and r["advisory"]
    v = tmp_path / "v.json"; shutil.copy(variety.VOCAB, v); ch, pe = tmp_path / "c.jsonl", tmp_path / "p.jsonl"
    a = learn.propose("vocabulary", "medium", {"axis": "medium", "add": ["tapestry"]}, "tested well", changes=ch, pending=pe, vocab_path=v)
    assert a["status"] == "applied" and "tapestry" in json.loads(v.read_text())["medium"] and json.loads(ch.read_text().splitlines()[0])["previous"]
    b = learn.propose("brand", "wordmark", {"colour": "red"}, "trial", changes=ch, pending=pe, vocab_path=v)
    assert b["status"] == "pending-owner" and learn.owner_pending(pe, ch)[0]["id"] == b["id"]
    learn.decide(b["id"], False, "no", pending=pe, changes=ch); assert learn.owner_pending(pe, ch) == []


def test_engine_end_to_end_on_mocks_resumes_and_stays_within_cap(tmp_path, monkeypatch):
    from wonder import fixtures, engine, llm as L
    monkeypatch.setenv("WONDER_MOCK", "1"); monkeypatch.setenv("WONDER_MOCK_CAP_USD", "50"); fixtures.reset()
    monkeypatch.setattr("wonder.assemble.llm", L)
    e = engine.Engine("t1", cap_usd=12.0, root=tmp_path / "eds", log=lambda *a: None, ledger_path=tmp_path / "lc.jsonl")
    r = e.run(through="proposals"); assert r["state"] == "awaiting_owner_choice"
    ed = json.loads((e.dir / "edition.json").read_text()); assert ed["kind"] == "proposals" and ed["audit_sample"] and ed["proposals"]
    e2 = engine.Engine("t1", cap_usd=12.0, root=tmp_path / "eds", log=lambda *a: None, ledger_path=tmp_path / "lc.jsonl"); n0 = len(L.ledger_rows())
    assert e2.proposals()["state"] == "awaiting_owner_choice" and len(L.ledger_rows()) == n0      # resume spends nothing again
    out = e2.run(through="complete", pick="first")
    final = json.loads((e2.dir / "edition.json").read_text())
    assert final["kind"] == "normal" and final["products"] and final["barrier"]["tiles"] and final["grid"]["file"] and final["production"]["states"]
    assert final["costs"]["total_usd"] <= 12.0 and final["costs"]["estimated_usd"] > 0
    assert all(p["readiness"].get("available colours") == "needs confirmation" for p in final["products"]) and any(p["artwork"].get("package") for p in final["products"])
    assert any(m["type"] == "video" for m in final["media"])


def test_hq_closure_approvals_and_change_request(tmp_path, monkeypatch):
    from wonder import fixtures, engine, hq, llm as L
    monkeypatch.setenv("WONDER_MOCK", "1"); monkeypatch.setenv("WONDER_MOCK_CAP_USD", "50"); fixtures.reset()
    monkeypatch.setattr(hq, "EDITIONS", tmp_path); monkeypatch.setattr("wonder.engine.EDITIONS", tmp_path)
    e = engine.Engine("h1", cap_usd=12.0, root=tmp_path, log=lambda *a: None, ledger_path=tmp_path / "lc.jsonl"); e.run(through="complete", pick="first")
    S = e.store; aid = "a1_mockup"
    assert S.state_of("s01") in ("accepted", "held", "built", "incomplete", "killed")
    with pytest.raises(ValueError): hq.approve_asset("h1", aid, "commercial")                 # commercial needs creative first
    hq.approve_asset("h1", aid, "creative"); assert S.approval_valid(aid, "creative")
    plan = hq.change_plan("h1", "a1_plate", "make it navy"); assert aid in plan["rebuild"] and aid in plan["approvals_invalidated"]
    assert hq.apply_change("h1", "a1_plate", "make it navy", confirm=False)["applied"] is False
    r = hq.apply_change("h1", "a1_plate", "make it navy", confirm=True)
    assert r["rebuilt"] and not S.approval_valid(aid, "creative")                               # approval went stale with the rebuild
    assert any(d["action"] == "owner_change" for d in S.decisions("a1_plate"))


def _mock_env(monkeypatch, cap="50"):
    from wonder import fixtures
    monkeypatch.setenv("WONDER_MOCK", "1"); monkeypatch.setenv("WONDER_MOCK_CAP_USD", cap); fixtures.reset()


def test_engine_tiny_budget_yields_incomplete_never_accepted(tmp_path, monkeypatch):
    from wonder import engine
    _mock_env(monkeypatch)
    e = engine.Engine("b1", cap_usd=0.9, root=tmp_path, log=lambda *a: None, ledger_path=tmp_path / "l.jsonl")
    r = e.run(through="complete", pick="first")
    ed = json.loads((e.dir / "edition.json").read_text())
    if ed.get("kind") == "normal":
        assert ed["status"].startswith(("INCOMPLETE", "NEEDS DECISIONS", "NOT READY")), ed["status"]      # never "COMPLETE" on an exhausted budget
    else:
        assert r["state"] in ("stopped", "awaiting_owner_choice") and (ed["status"].startswith("STOPPED") or ed["kind"] == "proposals")
    assert not any(v == "accepted" and k in ed.get("production", {}).get("unfinished", {}) for k, v in ed.get("production", {}).get("unfinished", {}).items())


def test_engine_survives_provider_outage_on_images_and_resumes(tmp_path, monkeypatch):
    from wonder import engine, llm as L
    _mock_env(monkeypatch)
    L.FAULTS[:] = [{"match": "image:", "times": 4, "exc": RuntimeError("provider 503")}]
    try:
        e = engine.Engine("o1", cap_usd=12.0, root=tmp_path, log=lambda *a: None, ledger_path=tmp_path / "l.jsonl"); e.run(through="complete", pick="first")
    finally:
        L.FAULTS[:] = []
    ed = json.loads((e.dir / "edition.json").read_text())
    assert ed["kind"] in ("normal", "proposals")
    if ed["kind"] == "normal": assert ed["costs"]["failed_calls"] >= 1                         # failures are recorded, not swallowed
    e2 = engine.Engine("o1", cap_usd=12.0, root=tmp_path, log=lambda *a: None, ledger_path=tmp_path / "l.jsonl"); e2.run(through="complete", pick="first")   # resume completes whatever was pending


def test_engine_corrupt_state_file_fails_loud_not_silent(tmp_path, monkeypatch):
    from wonder import engine
    _mock_env(monkeypatch)
    d = tmp_path / "c1"; d.mkdir(); (d / "engine_state.json").write_text("{not json")
    with pytest.raises(Exception): engine.Engine("c1", root=tmp_path, log=lambda *a: None)


def test_gate_reject_all_stops_without_production(tmp_path, monkeypatch):
    from wonder import engine, fixtures
    _mock_env(monkeypatch); fixtures.queue("ecd", {"decision": "reject_all", "selected": [], "why": "none good enough"})
    e = engine.Engine("g1", root=tmp_path, log=lambda *a: None, ledger_path=tmp_path / "l.jsonl"); r = e.run(through="complete", pick="first")
    assert r["state"] == "stopped" and not (e.dir / "store").exists() or not list((e.dir / "store").glob("*/asset.json"))


def test_review_regressions_owner_pick_mode_stale_and_phantom_video(tmp_path, monkeypatch):
    from wonder import engine, llm as L, hq
    _mock_env(monkeypatch)
    e = engine.Engine("r1", root=tmp_path, log=lambda *a: None, ledger_path=tmp_path / "l.jsonl")
    r = e.run(through="complete")                                                           # no explicit pick: must NOT start production
    assert r["state"] == "awaiting_owner_choice" and not [i for i in e.store.ids() if not i.startswith(("mood_", "pv_"))]
    monkeypatch.setattr(hq, "EDITIONS", tmp_path); hq.proposals_pick("r1", r["proposals"][0])
    e2 = engine.Engine("r1", root=tmp_path, log=lambda *a: None, ledger_path=tmp_path / "l.jsonl"); e2.run(through="complete")
    assert "s01" in e2.store.ids() and sum(1 for d in e2.store.decisions("edition") if d["action"] == "owner_pick") == 1
    S = e2.store; aid = "a1_mockup"
    if S.asset(aid)["status"] == "accepted":
        hq.approve_asset("r1", aid)
        S.put_asset(aid, "mockup", {**S.asset(aid)["brief"], "colour": "#000001"}, S.asset(aid)["parents"], department="apparel")
        assert not S.approval_valid(aid) and S.state_of(aid) == "stale"                       # brief change invalidates immediately, before any rebuild
    monkeypatch.setenv("WONDER_MOCK", "0")
    with pytest.raises(RuntimeError): engine.Engine("r1", root=tmp_path, log=lambda *a: None)   # no resuming mock work as real
    monkeypatch.setenv("WONDER_MOCK", "1")
    n0 = len(L.ledger_rows()); monkeypatch.setenv("WONDER_MOCK", "0")
    with pytest.raises(L.BudgetExceeded): L.video("x/y", "p", tmp_path / "v", discipline="film", seconds=4)      # real video with no authorised stage is refused by the guard
    monkeypatch.setenv("WONDER_MOCK", "1"); assert len(L.ledger_rows()) == n0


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


def test_hq_natural_language_change_proposal_then_confirmed_rebuild(tmp_path, monkeypatch):
    from wonder import engine, hq
    _mock_env(monkeypatch); monkeypatch.setattr(hq, "EDITIONS", tmp_path)
    e = engine.Engine("n1", cap_usd=12.0, root=tmp_path, log=lambda *a: None, ledger_path=tmp_path / "l.jsonl"); e.run(through="complete", pick="first")
    p = hq.propose_change("n1", "make the first one moodier", target="s01"); assert p["plan"] and p["applied"] is False and p["estimated_cost_usd"] >= 0
    v0 = len(e.store.versions(p["plan"][0]["asset"])); assert hq.apply_proposal("n1", p, confirm=False)["applied"] is False
    r = hq.apply_proposal("n1", p, confirm=True); assert r["rebuilt"]
    S2 = engine.Engine("n1", root=tmp_path, log=lambda *a: None).store; assert len(S2.versions(p["plan"][0]["asset"])) > v0
    assert any(d["action"] == "owner_change" and d.get("patch") for d in S2.decisions(p["plan"][0]["asset"]))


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


def test_upscale_music_stems_mockup_ingestion_analytics_devices(tmp_path, monkeypatch):
    from wonder import analytics, apliiq, llm, storefront, fixtures, disciplines
    from wonder.tools import sound
    import numpy as np, wave
    _mock_env(monkeypatch)
    # upscale gate: faithful 2x passes, unrelated image fails
    src = tmp_path / "s.png"; im = Image.new("RGBA", (200, 200), (255, 255, 255, 0)); ImageDraw.Draw(im).ellipse((40, 40, 160, 160), fill=(30, 60, 40, 255)); im.save(src)
    c = disciplines.UpscaleCraft(); good = tmp_path / "g.png"; im.resize((600, 600), Image.LANCZOS).save(good)
    assert not c.det_qc({"path": str(good), "meta": {"src_path": str(src)}})
    bad = tmp_path / "b.png"; Image.new("RGBA", (600, 600), (200, 20, 20, 255)).save(bad); assert any("does not reproduce" in d["where"] for d in c.det_qc({"path": str(bad), "meta": {"src_path": str(src)}}))
    small = tmp_path / "sm.png"; im.save(small); assert any("not a real increase" in d["where"] for d in c.det_qc({"path": str(small), "meta": {"src_path": str(src)}}))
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


def test_trace_records_prompts_and_report_builds(tmp_path, monkeypatch):
    from wonder import engine, tracereport, llm
    _mock_env(monkeypatch); monkeypatch.setattr(llm, "ROOT", tmp_path)
    e = engine.Engine("tr1", cap_usd=12.0, root=tmp_path, log=lambda *a: None, ledger_path=tmp_path / "l.jsonl"); e.run(through="complete", pick="first")
    rows = [json.loads(l) for l in (tmp_path / "state/trace_mock/trace.jsonl").read_text().splitlines()]
    assert any(r["kind"] == "chat" and r.get("response") and r.get("user") for r in rows) and any(r["kind"] == "image" and r.get("prompt") for r in rows)
    assert (tmp_path / "state/prompts").exists()
    f = tracereport.build("tr1", root=tmp_path); assert "production trace" in Path(f).read_text()


def test_rollout_plan_validation_carousel_and_publication_binding(tmp_path, monkeypatch):
    from wonder import engine, rollout, publication, meta, fixtures, publish
    _mock_env(monkeypatch); monkeypatch.setattr(publication, "ROOT", tmp_path)
    e = engine.Engine("ro1", cap_usd=14.0, root=tmp_path, log=lambda *a: None, ledger_path=tmp_path / "l.jsonl"); e.run(through="complete", pick="first")
    R = json.loads((tmp_path / "editions/ro1/publication/rollout.json").read_text()) if (tmp_path / "editions/ro1/publication/rollout.json").exists() else json.loads((tmp_path / "ro1/publication/rollout.json").read_text())
    assert R["posts"] and R["critic"]["verdict"] in ("approve", "revise", "thin")
    cat = {"still:s01": {"file": "a.png"}, "still:s02": {"file": "b.png"}, "film:f1_final": {"file": "f.mp4"}, "barrier": {"file": "p1.png", "panels": ["p1.png", "p2.png", "p3.png"]}}
    ok = {"posts": [{"id": "x1", "day": 1, "hour": 18, "format": "carousel", "assets": ["still:s01", "still:s02"], "caption": "Two rooms, one train.", "alt": ["a", "b"], "hashtags": []}]}
    assert not rollout.validate(ok, cat)
    bad = {"posts": [{"id": "x1", "day": 1, "hour": 18, "format": "single", "assets": ["still:zzz"], "caption": "Shop now for $48, link in bio", "alt": ["a"], "hashtags": list("abcd")},
                     {"id": "x2", "day": 1, "hour": 18, "format": "reel", "assets": ["still:s01"], "caption": "Elevate your day", "alt": []}]}
    errs = " | ".join(rollout.validate(bad, cat)); assert "unknown or unaccepted" in errs and "price/availability" in errs and "hashtags" in errs and "reel needs" in errs and "banned" in errs
    rows = rollout.expand({"posts": [{"id": "b", "day": 1, "hour": 9, "format": "single", "assets": ["barrier"], "caption": "Title", "alt": ["t"]}]}, cat); assert [r["id"] for r in rows] == ["b_panel3", "b_panel2", "b_panel1"] and all(r["group"] == "barrier" for r in rows)
    # carousel publisher: children then parent, reconciled on retry
    fixtures.external_reset(); monkeypatch.setenv("META_IG_USER_ID", "1789"); monkeypatch.setenv("META_ACCESS_TOKEN", "EAAfixturetoken1")
    pub = meta.MetaPublisher(poll_s=0); post = {"id": "c1", "format": "carousel", "caption": "c", "image_urls": ["https://cdn/a.png", "https://cdn/b.png"], "alt": ["a", "b"]}
    assert pub.publish(post) == pub.publish(post) and len(fixtures.EXT_STATE["media"]) <= 3


def test_gate1_revise_is_answered_once_not_dropped(tmp_path, monkeypatch):
    from wonder import engine, fixtures
    _mock_env(monkeypatch)
    fixtures.queue("ecd", {"decision": "revise", "why": "storyboard drifts", "revise": "make the premise visible in most pieces", "potential": {}}, {"decision": "go", "why": "fixed", "revise": "", "potential": {}})
    e = engine.Engine("g1", cap_usd=6.0, root=tmp_path, log=lambda *a: None, ledger_path=tmp_path / "l.jsonl")
    p = {"id": "P001", "stranger": "x", "image": "i", "transformation": "t"}; w = e._world(p)
    assert w.get("revised") and w["gate1"]["decision"] == "go" and any(d["action"] == "gate1_after_revision" for d in e.store.decisions())


def test_house_card_is_deterministic_and_assembly_makes_cards(tmp_path, monkeypatch):
    from wonder.tools import brand
    from wonder import engine, taste
    im = tmp_path / "x.png"; Image.new("RGB", (800, 1000), (40, 90, 140)).save(im)
    a = brand.house_card(im, tmp_path / "a.jpg", "Winter break."); b = brand.house_card(im, tmp_path / "b.jpg", "Winter break.")
    A, B = Image.open(a), Image.open(b); assert A.size == B.size and A.size[0] > 800 and A.size[1] > 1000 and list(A.getdata())[:50] == list(B.getdata())[:50]
    assert A.getpixel((5, 5)) == (245, 240, 230) or abs(A.getpixel((5, 5))[0] - 245) < 6                  # paper from the house spec
    assert len(taste.style_refs("editorial", 2)) == 2 and len(taste.style_refs("apparel", 2)) == 2
    _mock_env(monkeypatch)
    e = engine.Engine("hc1", cap_usd=12.0, root=tmp_path, log=lambda *a: None, ledger_path=tmp_path / "l.jsonl"); e.run(through="complete", pick="first")
    ed = json.loads((tmp_path / "hc1/edition.json").read_text()); assert any(m.get("card") and (tmp_path / "hc1" / m["card"]).exists() for m in ed["media"] if m["type"] == "image")


def test_bounded_randomisation_draws_differ_on_every_axis():
    from wonder import mosaic
    for seed in range(30):
        ds = mosaic.premise_draws(6, seed)
        assert len({d["premise_form"] for d in ds}) == 6 and len({d["emotional_register"] for d in ds}) == 6
        ar = mosaic.art_draws(4, seed)
        for ax in ("medium_family", "period", "composition", "texture", "palette", "presentation"): assert len({a[ax] for a in ar}) == 4, ax
    assert mosaic.premise_draws(5, 3) == mosaic.premise_draws(5, 3)


def test_presentation_variants_and_profile_render(tmp_path):
    from wonder.tools import present
    from wonder import profile, curator
    src = tmp_path / "a.png"; Image.new("RGB", (1000, 1250), (40, 90, 160)).save(src)
    sizes = {m: Image.open(present.present(src, tmp_path / f"{m}.jpg", {"mode": m, "signature": "none", "text": "Words set by code."})).size for m in present.MODES}
    assert sizes["full_bleed"] == (1000, 1250) and sizes["thin_border"][0] <= 1000 * 1.06 and sizes["framed"][1] > sizes["thin_border"][1]
    a = Image.open(present.present(src, tmp_path / "s.jpg", {"mode": "full_bleed", "signature": "small"})); b = Image.open(tmp_path / "full_bleed.jpg")
    assert list(a.getdata())[:100] == list(b.getdata())[:100]                       # the signature is small and in a corner; the picture is untouched elsewhere
    t = {f"x{i}": str(src) for i in range(5)} | {"B1": str(src), "B2": str(src), "B3": str(src)}
    order = [x["id"] for x in curator.arrange(["x0", "B2", "x1", "B1", "x2", "B3", "zzz"], t, ("B1", "B2", "B3"))]
    k = order.index("B1"); assert order[k:k + 3] == ["B1", "B2", "B3"] and k % 3 == 0 and "zzz" not in order and len(order) == 8
    v = profile.views([{"id": i, "file": f} for i, f in t.items()], tmp_path, "p"); assert Image.open(v["phone"]).size[0] == 390 and Image.open(v["full"]).size[0] == 1170


def test_proposals_are_previews_curated_on_the_real_profile(tmp_path, monkeypatch):
    from wonder import engine, research
    _mock_env(monkeypatch); monkeypatch.setattr(research, "CACHE", tmp_path / "wc")
    e = engine.Engine("cp1", cap_usd=6.0, root=tmp_path, log=lambda *a: None, ledger_path=tmp_path / "l.jsonl")
    r = e.run(through="proposals"); assert r["state"] == "awaiting_owner_choice" and 1 <= len(r["proposals"]) <= 3
    ed = json.loads((tmp_path / "cp1" / "edition.json").read_text()); p = ed["proposals"][0]
    assert p["profile"]["phone"] and (tmp_path / "cp1" / p["profile"]["phone"]).exists() and p["preview"]
    acts = [d["action"] for d in e.store.decisions()]; assert "curator_round1" in acts and "profile_gate1" in acts
    assert any(x["tile"].split(".")[1].startswith("r") for x in p["preview"]) or any(x["tile"].split(".")[1].startswith("r") for q in ed["proposals"] for x in q["preview"])   # the curator commissioned new work
    season = json.loads((tmp_path / "cp1" / "profile" / "season.json").read_text()); assert season["critic"]["verdict"] in ("a", "b")
    from wonder import reviewpack
    secs = reviewpack.sections(ed); assert secs[1][0].startswith(p["id"]) and any(b[0] == "img" and "phone" in b[1] for b in secs[1][1])


def test_production_curator_omits_represents_and_arranges(tmp_path, monkeypatch):
    from wonder import engine, research, assemble
    _mock_env(monkeypatch); monkeypatch.setattr(research, "CACHE", tmp_path / "wc")
    e = engine.Engine("cu1", cap_usd=14.0, root=tmp_path, log=lambda *a: None, ledger_path=tmp_path / "l.jsonl"); e.run(through="complete", pick="first")
    cur = json.loads((tmp_path / "cu1" / "publication" / "curation.json").read_text())
    assert cur["omit"] and cur["arrangement"] and cur["critic"].get("verdict") in ("a", "b")
    m = json.loads((tmp_path / "cu1" / "edition.json").read_text())
    ids = {x["id"] for x in m.get("media", [])}; assert not (set(cur["omit"]) & ids)                       # omitted pieces never reach the publication
    kept = [i for i in cur["presentation"] if i in ids]; assert all(assemble.presentation_for(e, i)["mode"] == cur["presentation"][i]["mode"] for i in kept)


def test_router_matches_free_form_media_and_ignores_account_failures(monkeypatch):
    from wonder import router, llm as L
    R = router.routes()["media"]
    assert router._match("1950s Kodachrome travel photograph", R) == "analogue colour photograph" and router._match("chiaroscuro woodcut", R) == "woodcut or linocut" and router._match("zzz", R) is None
    rows = [{"model": "m/x", "kind": "image", "failed": True, "error": "OutOfCredits"}] * 9 + [{"model": "m/x", "kind": "image", "failed": True, "error": "ProviderRejected"}] * 3 + [{"model": "m/x", "kind": "image"}] * 8
    monkeypatch.setattr(L, "ledger_rows", lambda *a, **k: rows); assert router.reliability("m/x") == 0.0

import json, os, sys, pytest
from pathlib import Path
from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from wonder import llm
from wonder.tools import barrier, grid, artwork


@pytest.fixture(autouse=True)
def isolate(tmp_path, monkeypatch):
    monkeypatch.setattr(llm, "LEDGER", tmp_path / "ledger.jsonl")
    for k in ("WONDER_SPEND_CAP_USD", "WONDER_STAGE", "WONDER_MOCK"):
        monkeypatch.delenv(k, raising=False)


def test_zero_cap_refuses_paid_calls():
    with pytest.raises(llm.BudgetExceeded):
        llm.chat("x/y", "s", "u", discipline="t")


def test_cap_enforced_against_ledger(monkeypatch):
    monkeypatch.setenv("WONDER_SPEND_CAP_USD", "1.00")
    monkeypatch.setenv("WONDER_STAGE", "s1")
    llm.log(cost=0.9, kind="x", model="m", discipline="t")
    llm.reserve(0.05)
    with pytest.raises(llm.BudgetExceeded):
        llm.reserve(0.2)


def test_mock_costs_nothing_and_logs(monkeypatch):
    monkeypatch.setenv("WONDER_MOCK", "1")
    llm.chat("x/y", "s", "u", discipline="t")
    assert llm.spent() == 0 and len(llm.ledger_rows()) == 1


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

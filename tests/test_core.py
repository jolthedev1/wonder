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

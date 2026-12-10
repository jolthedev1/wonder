"""Edition orchestrator. Plain Python control flow; each step is a function over the edition folder.

Stage 0 ships only run_mock(): a free end-to-end run with placeholder media that exercises every
deterministic tool and the viewer. Real production steps are added in Stage 1-3 behind llm.py.
"""
import json, sys, datetime
from pathlib import Path
from PIL import Image, ImageDraw
from . import llm
from .tools import barrier, grid, artwork, media

ROOT = Path(__file__).resolve().parent.parent
EDITIONS = ROOT / "editions"


def _placeholder(path, size, label, seed, alpha=False):
    import random
    r = random.Random(seed)
    base = tuple(r.randint(70, 220) for _ in range(3))
    im = Image.new("RGBA" if alpha else "RGB", size, (0, 0, 0, 0) if alpha else base)
    d = ImageDraw.Draw(im)
    if alpha:
        d.ellipse((size[0] * .1, size[1] * .1, size[0] * .9, size[1] * .9), fill=base + (255,))
    else:
        for i in range(0, size[0], max(size[0] // 12, 1)):
            d.line((i, 0, i - size[0] // 3, size[1]), fill=tuple(min(255, c + 35) for c in base), width=6)
    d.text((14, 14), f"MOCK · {label}", fill=(255, 255, 255, 255) if not alpha else (0, 0, 0, 255))
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    im.save(path)
    return path


def run_mock(edition_id="mock-001"):
    d = EDITIONS / edition_id
    a = d / "assets"
    # barrier
    pano = _placeholder(a / "barrier_panorama.png", (2700, 1200), "Chapter Barrier panorama", 1)
    panels = barrier.slice_barrier(pano, a / "barrier")
    # photos + product mockups
    photos = [_placeholder(a / f"photo_{i}.png", (1080, 1350), f"photo {i}", 10 + i) for i in range(1, 4)]
    mockups = [_placeholder(a / f"mockup_{i}.png", (1080, 1350), f"mockup {i}", 20 + i) for i in range(1, 3)]
    # artwork: transparent print file + spec pack
    raw = _placeholder(a / "art_raw.png", (1600, 1200), "artwork", 30, alpha=True)
    printed = artwork.export_print(raw, a / "hat_front_print.png", width_in=4.0)
    tcheck = artwork.check_transparency(a / "hat_front_print.png")
    spec = {"mock": True, "blank": "MOCK-SKU", "placement": "front center", "size_in": printed["inches"], "transparency": tcheck}
    artwork.spec_zip(a / "hat_manufacturing.zip", [a / "hat_front_print.png"], spec)
    # film + sound (ffmpeg synthetic)
    film = a / "film_silent.mp4"; tone = a / "tone.wav"
    media.run("-f", "lavfi", "-i", "testsrc=size=540x960:rate=24:duration=3", "-pix_fmt", "yuv420p", film)
    media.run("-f", "lavfi", "-i", "sine=frequency=440:duration=3", tone)
    media.mix(str(film), [{"file": str(tone), "gain": 0.3}], str(a / "film.mp4"))
    # grid: 3 barrier panels (post order) + 3 photos + 3 more = 9, newest first
    order = barrier.publish_order(panels)  # post right-most first -> appears left->right once all posted
    posts = list(reversed(order)) + photos + mockups + [photos[0]]
    posts = posts[:9]
    grid.render_grid(posts, a / "grid.png")
    rel = lambda p: str(Path(p).relative_to(d))
    ed = {
        "id": edition_id, "mock": True, "title": "MOCK Edition", "created": datetime.datetime.now().isoformat(timespec="seconds"),
        "premise": "Placeholder premise. Real editions are originated by the director agent.",
        "overview": "Placeholder overview.", "art_direction": {"text": "Placeholder.", "palette": ["#f4efe4", "#1d3b2f", "#16243d"]},
        "products": [{"name": "MOCK cap", "garment": {"supplier": "Apliiq", "sku": "MOCK-SKU", "color": "Navy"},
                      "mockups": [rel(m) for m in mockups], "artwork": [rel(a / "hat_front_print.png")],
                      "download": rel(a / "hat_manufacturing.zip"), "price": 36.0, "est_cost": 14.0}],
        "barrier": {"panorama": rel(pano), "panels": [rel(p) for p in panels]},
        "photos": [{"file": rel(p), "caption": "Placeholder caption."} for p in photos],
        "films": [{"file": rel(a / "film.mp4"), "note": "Synthetic test tone and pattern.", "probe": media.probe(a / "film.mp4")}],
        "grid": {"board": rel(a / "grid.png"), "post_order": [rel(p) for p in posts]},
        "schedule": [{"day": i + 1, "post": rel(p), "time": "09:00"} for i, p in enumerate(order)],
        "critiques": [{"subject": "mock", "text": "Placeholder critique: real critics inspect the actual images and write prose."}],
        "costs": {"total_usd": llm.spent(), "by_discipline": {}},
    }
    (d / "edition.json").write_text(json.dumps(ed, indent=2))
    return ed


if __name__ == "__main__":
    print(json.dumps(run_mock(*(sys.argv[1:2] or [])), indent=1)[:400])

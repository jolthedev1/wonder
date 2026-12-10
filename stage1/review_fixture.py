"""Builds a clearly-labelled FIXTURE edition (editions/fixture-001) to exercise the whole Review Pack pipeline with no model calls.
It uses deterministic tool outputs and Stage 2 exploration images; nothing here is a produced Wonder edition."""
import sys, json, shutil
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from PIL import Image, ImageDraw
from wonder.tools import artwork, barrier, grid, composite, brand
from wonder import reviewpack

ED = ROOT / "editions" / "fixture-001"
for d in ("products/hat", "chapter-barrier", "editorial", "publication", "storefront", "exports"):
    (ED / d).mkdir(parents=True, exist_ok=True)
T = ROOT / "dist" / "tooling"
S2 = ROOT / "editions" / "stage2-pitches" / "assets"
hero = next(S2.glob("S13_hero.*"))
shutil.copy(hero, ED / "editorial" / "hero_fixture.webp") if hero.suffix == ".webp" else shutil.copy(hero, ED / "editorial" / ("hero_fixture" + hero.suffix))
heroname = next((ED / "editorial").glob("hero_fixture.*")).name

# artwork: fixture PNG -> exact 300dpi print file, transparency verified
art = ED / "products/hat/artwork_source.png"
shutil.copy(T / "fixture_artwork.png", art)
pr = ED / "products/hat/artwork_print_300dpi.png"
artwork.export_print(art, pr, 3.0, 1.8)
assert artwork.check_transparency(pr)
# mockup: deterministic composite
g = Image.open(T / "fixture_panorama.png").convert("RGB").resize((900, 700))
gar = Image.new("RGB", (900, 700), (28, 40, 82))
quad = [(300, 250), (600, 270), (590, 430), (310, 420)]
composite.composite(gar, Image.open(art), quad, shade=0.45, texture=0.15).save(ED / "products/hat/mockup_front.jpg", quality=90)
# barrier: panorama + code-applied masthead + slices
pano = T / "fixture_panorama.png"
fin = ED / "chapter-barrier" / "barrier_finished.png"
brand.finish_barrier(pano, fin, title="Fixture Title", edition_label="Edition No. 000", font_path="/System/Library/Fonts/Supplemental/Georgia Italic.ttf")
panels = barrier.slice_barrier(fin, ED / "chapter-barrier")
order = barrier.publish_order(panels)
# grid
gp = ED / "publication" / "grid.png"
grid.render_grid([str(p) for p in order[::-1]] if False else [str(p) for p in order], gp)

cat = json.loads((ROOT / "knowledge/catalog/apliiq_blanks.json").read_text())[0]
rel = lambda p: str(Path(p).relative_to(ED))
ed = {
    "schema": 2, "id": "fixture-001", "number": 0, "title": "Fixture Edition", "tagline": "Review Pack format demonstration",
    "status": "FIXTURE: demonstrates the pack format with deterministic-tool outputs and Stage 2 exploration images. Not a produced edition.",
    "premise": "Placeholder premise. In a real edition this is the original creative premise written by Wonder's creative director.",
    "overview": "Concise context goes here.", "palette": ["#1e2c22", "#fbefdf", "#16243d", "#c4302b", "#e8b23c"],
    "typography": {"Display": "Playfair Display Italic (OFL, candidate)", "Body": "Libre Baskerville (OFL, candidate)"},
    "hero": [{"file": "editorial/" + heroname, "caption": "Stage 2 exploration render (stand-in hero)"}],
    "products": [{"key": "hat", "name": "Fixture Cap", "category": "hat", "rationale": "Demonstrates product sheet layout.",
                  "mockups": [{"file": "products/hat/mockup_front.jpg", "caption": "Deterministic composite on a fixture garment (artwork pixels preserved)"}],
                  "supplier": {"name": "Apliiq", "garment": cat["apliiq_name"], "sku": None, "url": cat["apliiq_url"], "fabric": None, "sizes": None},
                  "colorway": None, "decoration": {"method": "embroidery (to confirm)", "placement": "front centre", "size": "76 x 46 mm (3.0 x 1.8 in)"},
                  "artwork": {"source": "products/hat/artwork_source.png", "print_300dpi": "products/hat/artwork_print_300dpi.png", "status": "conceptual fixture artwork; not supplier-approved"},
                  "pricing": {"retail": None, "cost": None, "margin": None}}],
    "barrier": {"finished": rel(fin), "tiles": [rel(p) for p in panels], "order": [Path(p).stem for p in order]},
    "grid": {"file": rel(gp)},
    "media": [{"id": "post-1", "type": "image", "file": "editorial/" + heroname, "format": "4:5 feed (3:4 grid crop)", "purpose": "edition opener", "caption": None, "alt": None}],
    "schedule": [{"date": "TBD", "time": "TBD", "tz": "TBD", "platform": "Instagram", "asset": "post-1", "format": "image", "caption": "needs confirmation"}],
    "costs": {"total_usd": 0.0, "by_discipline": {"fixture (no model calls)": 0.0}},
    "open_issues": ["Supplier SKU, colours, print area and price need confirmation", "Real garment photography not yet available"],
    "assumptions": ["Instagram grid tile is 3:4 (vendor sources; Meta page silent)"],
}
(ED / "edition.json").write_text(json.dumps(ed, indent=1))
print(reviewpack.build("fixture-001"))

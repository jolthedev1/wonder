"""Free validation of the deterministic tools on test fixtures (no model calls). Outputs go to dist/tooling/."""
import sys, json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from wonder.tools import brand, composite, vectorize

OUT = ROOT / "dist" / "tooling"
OUT.mkdir(parents=True, exist_ok=True)
FONT = "/System/Library/Fonts/Supplemental/Georgia Italic.ttf"  # TEST ONLY: not a licensed brand font
rep = {}

# 1. Barrier finishing: a fixture panorama (gradient + horizon), brand applied by code
W, H = 2700, 1200
y = np.linspace(0, 1, H)[:, None, None]
pano = (np.array([40, 90, 170])[None, None, :] * (1 - y) + np.array([235, 170, 90])[None, None, :] * y) * np.ones((H, W, 1))
im = Image.fromarray(pano.astype("uint8"))
ImageDraw.Draw(im).polygon([(0, H), (0, 760), (700, 640), (1350, 780), (2000, 600), (2700, 740), (2700, H)], fill=(24, 40, 70))
im.save(OUT / "fixture_panorama.png")
placed = brand.finish_barrier(OUT / "fixture_panorama.png", OUT / "barrier_finished.png", title="Title Set By Code", edition_label="Edition No. 004", font_path=FONT)
rep["barrier_boxes"] = placed
f = Image.open(OUT / "barrier_finished.png").convert("RGB")
d = ImageDraw.Draw(f)
for c in (1, 2):
    d.line((c * W // 3, 0, c * W // 3, H), fill=(255, 255, 255), width=3)
f.resize((1350, 600)).save(OUT / "barrier_finished_cuts.jpg", quality=88)

# 2. Compositing: textured navy fixture garment, artwork warped on with lighting, three shading levels
gw, gh = 900, 700
yy, xx = np.mgrid[0:gh, 0:gw]
folds = 0.55 + 0.25 * np.sin(xx / 70.0 + yy / 190.0) + 0.12 * np.sin(yy / 45.0)
rng = np.random.default_rng(3)
grain = rng.normal(0, 7, (gh, gw))
base = np.array([28, 40, 82])[None, None, :] * folds[..., None] + grain[..., None]
garment = Image.fromarray(np.clip(base, 0, 255).astype("uint8"))
art = Image.new("RGBA", (600, 360), (0, 0, 0, 0))
ad = ImageDraw.Draw(art)
ad.ellipse((20, 20, 340, 340), fill=(244, 239, 228, 255)); ad.ellipse((70, 70, 290, 290), fill=(196, 48, 43, 255))
ad.rectangle((370, 80, 580, 130), fill=(244, 239, 228, 255)); ad.rectangle((370, 160, 540, 200), fill=(232, 178, 60, 255)); ad.rectangle((370, 230, 580, 262), fill=(244, 239, 228, 255))
art.save(OUT / "fixture_artwork.png")
quad = [(250, 220), (650, 250), (640, 460), (260, 440)]
tiles, errs = [], {}
for label, kw in [("flat (exact colours)", dict(shade=0, texture=0)), ("lit", dict(shade=0.45, texture=0.15)), ("lit + fabric texture", dict(shade=0.6, texture=0.5))]:
    o = composite.composite(garment, art, quad, **kw)
    errs[label] = round(composite.preservation_error(art, o, garment, quad), 1)
    t = o.copy(); ImageDraw.Draw(t).text((12, 10), f"{label}  |  artwork colour drift {errs[label]}/255", fill=(255, 255, 255))
    tiles.append(t)
sheet = Image.new("RGB", (gw * 3, gh))
for i, t in enumerate(tiles):
    sheet.paste(t, (i * gw, 0))
sheet.resize((1800, 467)).save(OUT / "composite_levels.jpg", quality=88)
rep["composite_drift"] = errs

# 3. Raster -> vector on a real Stage 1 output (capability test only), colour layers
src = ROOT / "dist" / "bakeoff-1" / "img" / "embroidery_miniature__google_gemini-nano-banana-3.jpg"
s = Image.open(src).convert("RGB"); s.thumbnail((900, 900)); s.save(OUT / "vec_src.png")
res = {}
sheet2 = Image.new("RGB", (900 * 3, 900), "white")
sheet2.paste(s, (0, 0))
for k, n in enumerate((6, 12), start=1):
    svg = vectorize.to_svg(OUT / "vec_src.png", OUT / f"vec_{n}.svg", colors=n, speckle=12, smooth=60)
    st = vectorize.stats(svg); st["drift"] = round(vectorize.fidelity(OUT / "vec_src.png", svg), 1); res[f"{n} colours"] = st
    r = vectorize.rasterize(svg, s.width); sheet2.paste(r, (900 * k, 0))
sheet2.resize((1800, 600)).save(OUT / "vectorize_levels.jpg", quality=88)
rep["vectorize"] = res
(OUT / "report.json").write_text(json.dumps(rep, indent=1, default=str))
print(json.dumps({k: v for k, v in rep.items() if k != "barrier_boxes"}, indent=1))

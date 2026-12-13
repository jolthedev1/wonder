"""Product visualisation. Two honest routes, both labelled INDICATIVE until supplier blanks, colours and print areas are confirmed:
 (1) flat_lay: a garment silhouette drawn in code (tee/hoodie/crewneck/cap) in a chosen colour with seam/shadow lines, the real plate composited with multiply shading and a fabric texture.
 (2) place_plate: put the TRUE plate onto any base photo or model-made garment image at a given quad, with optional shading: so image models never own the print.
plate_matches() verifies the print on a mockup equals the plate (the pixel-fidelity gate)."""
import numpy as np
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter


def _hex(c):
    c = c.lstrip("#"); return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


SHAPES = {   # polygon outlines on a 1000x1100 canvas (coarse, deterministic; smoothed by blur)
    "tee": [(300, 120), (420, 120), (500, 175), (580, 120), (700, 120), (930, 260), (850, 400), (740, 340), (740, 1000), (260, 1000), (260, 340), (150, 400), (70, 260)],
    "crewneck": [(300, 120), (420, 120), (500, 165), (580, 120), (700, 120), (950, 300), (900, 900), (790, 900), (760, 400), (740, 1000), (260, 1000), (240, 400), (210, 900), (100, 900), (50, 300)],
    "hoodie": [(290, 140), (400, 60), (500, 110), (600, 60), (710, 140), (950, 320), (900, 930), (790, 930), (760, 420), (740, 1010), (260, 1010), (240, 420), (210, 930), (100, 930), (50, 320)],
    "cap": [(180, 640), (230, 380), (400, 250), (600, 250), (770, 380), (820, 640), (960, 700), (900, 760), (100, 760), (40, 700)],
}
PLACEMENTS = {   # (cx, cy, max_w, max_h) as fractions of the 1000x1100 canvas
    "tee": {"chest": (500, 400, 420, 420), "left_chest": (390, 330, 130, 130), "back": (500, 420, 440, 480)},
    "crewneck": {"chest": (500, 420, 420, 420), "left_chest": (390, 340, 130, 130)},
    "hoodie": {"chest": (500, 480, 400, 380), "left_chest": (390, 400, 130, 130)},
    "cap": {"front": (500, 470, 300, 200)},
}


def _fabric(size, seed=3):
    rng = np.random.default_rng(seed); n = rng.normal(0, 1, (size[1] // 2 + 1, size[0] // 2 + 1)).astype(np.float32)
    t = np.asarray(Image.fromarray((n * 25 + 128).clip(0, 255).astype(np.uint8)).resize(size, Image.BICUBIC), np.float32) / 255 - .5
    return t


def flat_lay(garment, color, plate, out, placement=None, size=(1000, 1100), scale=1.0):
    W, H = size; col = np.array(_hex(color), np.float32) / 255
    mask = Image.new("L", size, 0); ImageDraw.Draw(mask).polygon(SHAPES[garment], fill=255); mask = mask.filter(ImageFilter.GaussianBlur(2.2))
    m = np.asarray(mask, np.float32)[..., None] / 255
    yy = np.linspace(0, 1, H)[:, None, None]; xx = np.linspace(-1, 1, W)[None, :, None]
    shade = 1 - 0.10 * yy - 0.10 * xx ** 2 + _fabric(size)[..., None] * 0.07
    base = col[None, None, :] * shade
    cx, cy, mw, mh = PLACEMENTS[garment].get(placement) or next(iter(PLACEMENTS[garment].values()))     # an unknown placement for this garment: its main one
    p = Image.open(plate).convert("RGBA"); r = min(mw * scale / p.width, mh * scale / p.height); p = p.resize((max(1, int(p.width * r)), max(1, int(p.height * r))), Image.LANCZOS)
    layer = Image.new("RGBA", size, (0, 0, 0, 0)); layer.paste(p, (int(cx - p.width / 2), int(cy - p.height / 2)), p)
    la = np.asarray(layer, np.float32) / 255; a = la[..., 3:4]
    ink = la[..., :3] * (0.82 + 0.18 * shade) * (1 - 0.05 * (_fabric(size, 7)[..., None] + .5))   # print sits in the weave
    comp = base * (1 - a) + ink * a
    out_img = np.ones((H, W, 3), np.float32) * 0.94 * (1 - m) + comp * m
    Image.fromarray((np.clip(out_img, 0, 1) * 255).astype(np.uint8)).save(out)
    return {"path": str(out), "placement": placement, "label": "INDICATIVE flat-lay (not the supplier blank)", "plate_box": (int(cx - p.width / 2), int(cy - p.height / 2), p.width, p.height)}


def place_plate(base, plate, quad, out, shade=0.0, blur=0.0):
    """Perspective-place the exact plate onto `base` inside quad [(x0,y0),(x1,y1),(x2,y2),(x3,y3)] (TL,TR,BR,BL). shade=0 keeps the plate pixel-exact in the interior."""
    b = Image.open(base).convert("RGBA"); p = Image.open(plate).convert("RGBA")
    (x0, y0), (x1, y1), (x2, y2), (x3, y3) = quad
    w, h = p.size; coeffs = _persp([(x0, y0), (x1, y1), (x2, y2), (x3, y3)], [(0, 0), (w, 0), (w, h), (0, h)])
    warped = p.transform(b.size, Image.PERSPECTIVE, coeffs, Image.BICUBIC)
    if blur: warped = warped.filter(ImageFilter.GaussianBlur(blur))
    if shade:
        a = np.asarray(warped, np.float32); g = np.asarray(b.convert("L"), np.float32)[..., None] / 255
        a[..., :3] *= (1 - shade) + shade * (g * 1.4).clip(0, 1); warped = Image.fromarray(a.clip(0, 255).astype(np.uint8))
    b.alpha_composite(warped); b.convert("RGB").save(out); return out


def _persp(dst, src):
    A = []; B = []
    for (x, y), (u, v) in zip(dst, src):
        A += [[x, y, 1, 0, 0, 0, -u * x, -u * y], [0, 0, 0, x, y, 1, -v * x, -v * y]]; B += [u, v]
    return np.linalg.solve(np.array(A, np.float64), np.array(B, np.float64)).tolist()


def plate_matches(mockup, plate, box, min_corr=0.985):
    """Fidelity gate for an UNSHADED composite: normalised correlation of the plate region (box = x,y,w,h in mockup pixels) vs the plate resized. Shaded mockups use a lower threshold."""
    x, y, w, h = box; m = np.asarray(Image.open(mockup).convert("L").crop((x, y, x + w, y + h)), np.float32)
    p = Image.open(plate).convert("RGBA").resize((w, h), Image.LANCZOS); pa = np.asarray(p, np.float32); sel = pa[..., 3] > 200
    if sel.sum() < 50: return {"ok": False, "corr": None, "why": "plate region too small"}
    pl = np.asarray(p.convert("L"), np.float32)[sel]; mm = m[sel]
    c = float(np.corrcoef(pl, mm)[0, 1]) if pl.std() > 1e-3 and mm.std() > 1e-3 else 0.0
    return {"ok": c >= min_corr, "corr": round(c, 4)}

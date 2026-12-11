"""THE REAL PROFILE, rendered deterministically: how a follower actually meets Wonder. Three columns of 3:4 crops (Instagram profile grid), newest first, with optional neighbours
(the owner's reference editions, other proposals, a Chapter Barrier row). Rendered at phone size (390 pt wide, the size people judge at) and full resolution, plus an annotated copy
with tile ids for the curator and critics. Code only lays out; agents decide what goes where."""
import json
from pathlib import Path
from PIL import Image, ImageDraw
from .tools import brand
from .tools.typeset import _font

ROOT = Path(__file__).resolve().parent.parent
REF_EDITIONS = ROOT / "knowledge" / "references" / "editions" / "editions.json"


def reference_editions():
    """The owner's approved reference editions as neighbour tiles (cropped from brief_p7_10 by code)."""
    if not REF_EDITIONS.exists(): return []
    return [{"id": e["id"], "title": e["title"], "tiles": [{"id": f"{e['id']}.{k + 1}", "file": str(ROOT / t) if not Path(t).is_absolute() else t} for k, t in enumerate(e["tiles"])]} for e in json.loads(REF_EDITIONS.read_text())]


def _crop34(path, w):
    h = round(w * 4 / 3)
    try: im = Image.open(path).convert("RGB")
    except Exception: return Image.new("RGB", (w, h), (200, 200, 200))
    s = max(w / im.width, h / im.height); im = im.resize((max(w, round(im.width * s)), max(h, round(im.height * s))), Image.LANCZOS)
    l, t = (im.width - w) // 2, (im.height - h) // 2; return im.crop((l, t, l + w, t + h))


def render(tiles, out, width=1170, header=True, labels=False, gap=None):
    """tiles: [{"id", "file"}] in profile order (top-left = newest). A Barrier is three consecutive tiles at a row start. Returns the path."""
    gap = gap if gap is not None else max(1, width // 390 * 1); tw = (width - 2 * gap) // 3; th = round(tw * 4 / 3); rows = (len(tiles) + 2) // 3
    hh = round(width * 0.26) if header else 0; im = Image.new("RGB", (width, hh + rows * (th + gap)), (255, 255, 255)); d = ImageDraw.Draw(im)
    if header:
        r = round(width * 0.085); cx, cy = round(width * 0.04) + r, round(hh * 0.42); d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(28, 43, 34))
        d.text((cx, cy), "W.", font=_font("playfairdisplay", r * 1.05, italic=True), fill=(245, 240, 230), anchor="mm")
        wm = brand.wordmark("primary", height=round(r * 0.7)); im.paste(wm, (cx + r + round(width * 0.04), cy - wm.height), wm)
        d.text((cx + r + round(width * 0.04), cy + round(r * 0.15)), "Business as usual.", font=_font("playfairdisplay", r * 0.38, italic=True), fill=(40, 40, 40))
        d.line((0, hh - 2, width, hh - 2), fill=(225, 225, 225), width=max(1, width // 390))
    lab = _font("playfairdisplay", max(10, tw // 16)) if labels else None
    for i, t in enumerate(tiles):
        x, y = (i % 3) * (tw + gap), hh + (i // 3) * (th + gap); im.paste(_crop34(t["file"], tw), (x, y))
        if labels:
            txt = str(t["id"]); bw = d.textlength(txt, font=lab) + 12; d.rectangle((x + 4, y + 4, x + 4 + bw, y + 8 + lab.size), fill=(255, 255, 255)); d.text((x + 10, y + 5), txt, font=lab, fill=(0, 0, 0))
    Path(out).parent.mkdir(parents=True, exist_ok=True); im.save(out, quality=90); return str(out)


def views(tiles, outdir, name):
    """Phone-size, full-resolution and annotated renders of one arrangement."""
    outdir = Path(outdir)
    return {"phone": render(tiles, outdir / f"{name}_phone.jpg", width=390), "full": render(tiles, outdir / f"{name}_full.jpg", width=1170), "annotated": render(tiles, outdir / f"{name}_ids.jpg", width=1170, labels=True)}


def barrier_tiles(panels, eid):
    """Barrier panels in profile order: the grid shows newest first, so panels are POSTED 3,2,1 and DISPLAY left-to-right 1,2,3."""
    return [{"id": f"{eid}.barrier{k + 1}", "file": str(p)} for k, p in enumerate(panels)]

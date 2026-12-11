"""Labelled contact sheets: how critics see a SET (sameness and gaps are invisible one image at a time) and how thumbnails are made for cheap vision calls."""
from pathlib import Path
from PIL import Image, ImageDraw


def thumb(path, out, max_side=1024, quality=85):
    im = Image.open(path).convert("RGB"); im.thumbnail((max_side, max_side))
    Path(out).parent.mkdir(parents=True, exist_ok=True); im.save(out, quality=quality); return out


def contact_sheet(items, out, cols=4, cell=300, label=True):
    """items: [(id, image_path)] -> one JPEG with each id printed under its image."""
    rows = (len(items) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * cell, rows * (cell + 22)), "white"); d = ImageDraw.Draw(sheet)
    for i, (ident, p) in enumerate(items):
        try:
            im = Image.open(p).convert("RGB"); im.thumbnail((cell - 8, cell - 8))
        except Exception:
            im = Image.new("RGB", (cell - 8, cell - 8), (200, 200, 200))
        x, y = (i % cols) * cell + 4, (i // cols) * (cell + 22) + 2
        sheet.paste(im, (x, y))
        if label: d.text((x, y + cell - 4), str(ident), fill=(0, 0, 0))
    Path(out).parent.mkdir(parents=True, exist_ok=True); sheet.save(out, quality=85); return out

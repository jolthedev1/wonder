"""Render the profile grid exactly as a visitor would see it (newest post top-left)."""
from pathlib import Path
from PIL import Image, ImageDraw
from .barrier import PANEL_RATIO

COLS, GAP = 3, 4


def render_grid(posts_newest_first, out, tile_w=360, bg=(250, 247, 240)):
    """posts: image paths in posting order, newest first. Each post is center-cropped to a 3:4 tile."""
    if len(posts_newest_first) % COLS:
        raise ValueError("Edition post counts must be a multiple of 3.")
    tile_h = tile_w * PANEL_RATIO[1] // PANEL_RATIO[0]
    rows = len(posts_newest_first) // COLS
    W, H = COLS * tile_w + (COLS + 1) * GAP, rows * tile_h + (rows + 1) * GAP
    board = Image.new("RGB", (W, H), bg)
    for i, p in enumerate(posts_newest_first):
        im = Image.open(p).convert("RGB")
        s = max(tile_w / im.width, tile_h / im.height)
        im = im.resize((round(im.width * s), round(im.height * s)))
        l, t = (im.width - tile_w) // 2, (im.height - tile_h) // 2
        r, c = divmod(i, COLS)
        board.paste(im.crop((l, t, l + tile_w, t + tile_h)), (GAP + c * (tile_w + GAP), GAP + r * (tile_h + GAP)))
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    board.save(out)
    return out

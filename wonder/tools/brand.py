"""Deterministic brand finishing. The Wonder wordmark, edition numbers and exact titles are applied by code, never by
image models. All placements are checked against the three-panel cut lines so lettering is never split."""
import io, json
from pathlib import Path
import resvg_py
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent.parent
BRAND = ROOT / "brand"
KIT = json.loads((BRAND / "brand.json").read_text()) if (BRAND / "brand.json").exists() else {}


def wordmark(variant="primary", height=None, width=None):
    """Render the canonical wordmark (brand/wordmark_<variant>.svg) as transparent RGBA at the requested size."""
    svg = (BRAND / f"wordmark_{variant}.svg").read_text()
    w = width or round((height or 200) * 1876 / 514)
    return Image.open(io.BytesIO(bytes(resvg_py.svg_to_bytes(svg_string=svg, width=w, background=None)))).convert("RGBA")


def panel_bounds(width, n=3):
    pw = width // n
    return [(i * pw, (i + 1) * pw) for i in range(n)]


def _fit_text(draw, text, font_path, max_w, start=200, tracking=0):
    size = start
    while size > 8:
        f = ImageFont.truetype(str(font_path), size)
        if draw.textlength(text, font=f) + tracking * len(text) <= max_w:
            return f
        size -= 2
    return ImageFont.truetype(str(font_path), 8)


def finish_barrier(panorama, out, *, title, edition_label, font_path, wordmark_variant="reversed", n=3, margin=0.07, text_color=(244, 239, 228)):
    """Place the masthead (wordmark), edition label and title inside the MIDDLE panel only, within safe margins, so no
    lettering crosses a cut line. Returns a placement report; raises if anything would cross a cut."""
    im = Image.open(panorama).convert("RGBA")
    W, H = im.size
    bounds = panel_bounds(W, n)
    lo, hi = bounds[n // 2]
    pw = hi - lo
    m = round(pw * margin)
    box_w = pw - 2 * m
    d = ImageDraw.Draw(im)
    placed = {}
    wm = wordmark(wordmark_variant, width=round(box_w * 0.78))
    x = lo + (pw - wm.width) // 2
    y = round(H * 0.05)
    im.alpha_composite(wm, (x, y))
    placed["wordmark"] = (x, y, x + wm.width, y + wm.height)
    f = _fit_text(d, edition_label.upper(), font_path, box_w * 0.8, start=int(H * 0.03))
    ty = y + wm.height + round(H * 0.015)
    tw = d.textlength(edition_label.upper(), font=f)
    d.text((lo + (pw - tw) / 2, ty), edition_label.upper(), font=f, fill=text_color)
    placed["edition"] = (round(lo + (pw - tw) / 2), ty, round(lo + (pw + tw) / 2), ty + f.size)
    ft = _fit_text(d, title, font_path, box_w, start=int(H * 0.08))
    tw = d.textlength(title, font=ft)
    ty2 = H - m - ft.size - round(H * 0.03)
    d.text((lo + (pw - tw) / 2, ty2), title, font=ft, fill=text_color)
    placed["title"] = (round(lo + (pw - tw) / 2), ty2, round(lo + (pw + tw) / 2), ty2 + ft.size)
    check_no_cut(placed, W, n)
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    im.convert("RGB").save(out)
    return placed


def check_no_cut(boxes, width, n=3, gutter=0.02):
    """Every box must lie entirely inside one panel and clear of the cut lines by a gutter."""
    pw = width // n
    g = round(pw * gutter)
    for name, (x0, y0, x1, y1) in boxes.items():
        for c in range(1, n):
            cut = c * pw
            if x0 < cut + g and x1 > cut - g:
                raise ValueError(f"{name} crosses or touches the cut line at x={cut}")
    return True


HOUSE = ROOT / "knowledge" / "house_look.json"


def house_card_spec():
    """The card parameters written by the house stylist agent (knowledge/house_look.json), clamped to sane ranges; defaults if absent."""
    d = {"paper_hex": "#F5F0E6", "ink_hex": "#1C2B22", "border_pct": 0.045, "bottom_band_pct": 0.13, "caption_font": "playfairdisplay", "caption_size_pct": 0.35, "caption_placement": "left", "wordmark_placement": "bottom-right", "wordmark_height_pct": 0.5, "inner_hairline": True}
    try: d.update({k: v for k, v in (json.loads(HOUSE.read_text()).get("card") or {}).items() if v is not None})
    except (OSError, ValueError): pass
    d["border_pct"] = min(max(float(d["border_pct"]), 0.008), 0.03); d["bottom_band_pct"] = min(max(float(d["bottom_band_pct"]), 0.05), 0.1); d["wordmark_height_pct"] = min(max(float(d["wordmark_height_pct"]), 0.25), 0.45)   # owner: thinner borders, smaller signature; d["caption_size_pct"] = min(max(float(d["caption_size_pct"]), 0.2), 0.6)
    return d


def _hex(h, default):
    try: h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    except Exception: return default


def house_card(image_path, out, caption="", spec=None):
    """THE WONDER CARD: the permanent presentation of every editorial image (warm paper, margin, hairline, an italic caption line and the canonical wordmark), applied by code. The photograph is never altered; caption text
    and wordmark are drawn deterministically, never by an image model. Returns the output path."""
    from .typeset import _font
    s = spec or house_card_spec(); im = Image.open(image_path).convert("RGB"); w, h = im.size
    b = round(w * s["border_pct"]); band = round(h * s["bottom_band_pct"]); W, H = w + 2 * b, h + b + band
    paper, ink = _hex(s["paper_hex"], (245, 240, 230)), _hex(s["ink_hex"], (28, 43, 34)); card = Image.new("RGB", (W, H), paper); card.paste(im, (b, b)); d = ImageDraw.Draw(card)
    if s.get("inner_hairline"): d.rectangle((b - 1, b - 1, b + w, b + h), outline=tuple(int(c * 0.82 + p * 0.18) for c, p in zip(ink, paper)), width=1)
    wm_h = round(band * s["wordmark_height_pct"]); wm = wordmark("navy", height=wm_h); y = b + h + (band - wm.height) // 2 + round(band * 0.04)
    placement = s.get("wordmark_placement", "bottom-right"); x = W - b - wm.width if "right" in placement else b; card.paste(wm, (x, y), wm)
    if caption:
        f = _font(s.get("caption_font", "playfairdisplay"), band * s["caption_size_pct"], italic=True); tw = d.textlength(caption, font=f); room = W - 2 * b - wm.width - b
        while tw > room and f.size > 10: f = _font(s.get("caption_font", "playfairdisplay"), f.size - 2, italic=True); tw = d.textlength(caption, font=f)
        cx = (b if ("right" in placement) else b + wm.width + b); d.text((cx, b + h + (band - f.size) // 2 - round(band * 0.04)), caption, font=f, fill=ink)
    Path(out).parent.mkdir(parents=True, exist_ok=True); card.save(out, quality=94); return str(out)

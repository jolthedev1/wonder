"""PRESENTATION VARIANTS, chosen per piece by the art director or the curator (owner direction, Dec 2026: no mandatory card; thinner borders where used; a smaller, quieter,
OPTIONAL Wonder. signature; full bleed encouraged where appropriate). Code only executes the choice: the photograph is never altered, and the wordmark and any
lettering are drawn deterministically, never by an image model. The Chapter Barrier keeps its own format (brand.finish_barrier) and is not handled here.

spec = {"mode": "full_bleed" | "thin_border" | "framed" | "typographic",
        "signature": "none" | "small",          default "none": the signature is a choice, not a stamp
        "corner": "br" | "bl" | "tr" | "tl",    where a small signature sits
        "paper": "#hex",                        border / frame / typographic ground (any colour; not a fixed ivory)
        "ink": "#hex",                          caption and typographic text colour
        "caption": "...",                       framed mode only: one short line set by code
        "text": "...", "font": "font slug",     typographic mode: the words and the edition's typeface
        "aspect": "4:5"}                        typographic canvas aspect
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageStat
from . import brand

MODES = ("full_bleed", "thin_border", "framed", "typographic")
BORDER = (0.008, 0.025)          # thin: 0.8-2.5% of width
SIG_W = (0.09, 0.14)             # signature width as a share of the image width (min 96 px, brand.json digital minimum)


def _hex(h, d): return brand._hex(h, d) if h else d


def normalize(spec):
    s = dict(spec or {}); s["mode"] = s.get("mode") if s.get("mode") in MODES else "full_bleed"
    s["signature"] = "small" if s.get("signature") in ("small", True, "yes") else "none"
    s["corner"] = s.get("corner") if s.get("corner") in ("br", "bl", "tr", "tl") else "br"
    s["border"] = min(max(float(s.get("border", 0.015)), BORDER[0]), BORDER[1])
    return s


def _signature(im, corner, share=0.11):
    """Paste a small wordmark in a corner, choosing the light or dark variant from the luminance under it (legible without a plate)."""
    W, H = im.size; w = max(96, round(W * min(max(share, SIG_W[0]), SIG_W[1]))); m = round(W * 0.035)
    probe = brand.wordmark("navy", width=w); x = W - m - probe.width if corner[1] == "r" else m; y = H - m - probe.height if corner[0] == "b" else m
    lum = ImageStat.Stat(im.convert("L").crop((x, y, x + probe.width, y + probe.height))).mean[0]
    mark = probe if lum > 140 else brand.wordmark("reversed", width=w)
    im.paste(mark, (x, y), mark); return im


def _canvas_size(aspect, w=1080):
    try: a, b = (float(x) for x in str(aspect).split(":")); return w, round(w * b / a)
    except Exception: return w, round(w * 5 / 4)


def present(image_path, out, spec=None):
    """Render one presented post. Returns the output path."""
    s = normalize(spec); mode = s["mode"]
    paper = _hex(s.get("paper"), (245, 240, 230)); ink = _hex(s.get("ink"), (28, 43, 34))
    if mode == "typographic":
        from .typeset import _font
        W, H = _canvas_size(s.get("aspect", "4:5")); im = Image.new("RGB", (W, H), paper); d = ImageDraw.Draw(im); text = str(s.get("text") or "").strip()
        size = round(W * 0.09); f = _font(s.get("font") or "playfairdisplay", size, italic=bool(s.get("italic", True)))
        words, lines = text.split(), []
        while True:                              # greedy wrap, shrinking until it fits 80% of the width and 70% of the height
            lines, cur = [], ""
            for wd in words:
                t = (cur + " " + wd).strip()
                if d.textlength(t, font=f) <= W * 0.8 or not cur: cur = t
                else: lines.append(cur); cur = wd
            if cur: lines.append(cur)
            if len(lines) * f.size * 1.25 <= H * 0.7 or f.size < 18: break
            f = _font(s.get("font") or "playfairdisplay", f.size - 4, italic=bool(s.get("italic", True)))
        y = (H - len(lines) * f.size * 1.25) / 2
        for ln in lines: d.text((W / 2, y), ln, font=f, fill=ink, anchor="ma"); y += f.size * 1.25
    else:
        src = Image.open(image_path).convert("RGB"); w, h = src.size
        if mode == "full_bleed": im = src.copy()
        elif mode == "thin_border":
            b = round(w * s["border"]); im = Image.new("RGB", (w + 2 * b, h + 2 * b), paper); im.paste(src, (b, b))
        else:                                    # framed: thin even border plus a modest caption band (no oversized card)
            b = round(w * max(s["border"], 0.02)); band = round(h * 0.075) if s.get("caption") else b
            im = Image.new("RGB", (w + 2 * b, h + b + band), paper); im.paste(src, (b, b))
            if s.get("caption"):
                from .typeset import _font
                d = ImageDraw.Draw(im); f = _font(s.get("font") or "playfairdisplay", band * 0.38, italic=True)
                d.text((b, b + h + band / 2), str(s["caption"])[:90], font=f, fill=ink, anchor="lm")
    if s["signature"] == "small": im = _signature(im, s["corner"])
    Path(out).parent.mkdir(parents=True, exist_ok=True); im.save(out, quality=94); return str(out)

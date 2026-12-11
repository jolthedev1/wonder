"""Decoration-technique tools for apparel artwork. ADVISORY: they report what a technique can hold and can produce a constrained version for the fashion director to compare;
the director may override or break them when it makes a better garment (owner direction). Supplier minimums are NOT verified: thresholds below are starting values marked 'needs confirmation'
and Apliiq's own digitising/stitch estimate remains the authority (research/apparel-craft.md)."""
import numpy as np
from PIL import Image, ImageFilter

LIMITS = {   # needs confirmation against supplier specs; conservative craft defaults
    "embroidery": {"max_colors": 6, "min_stroke_mm": 1.0, "gradients": False},
    "screenprint": {"max_colors": 6, "min_stroke_mm": 0.3, "gradients": False},
    "dtg": {"max_colors": None, "min_stroke_mm": 0.1, "gradients": True},
    "patch": {"max_colors": 8, "min_stroke_mm": 0.8, "gradients": False},
}


def _rgba(path): return Image.open(path).convert("RGBA")


def report(plate_path, technique, width_in, dpi=300):
    im = _rgba(plate_path); a = np.asarray(im, np.uint8); alpha = a[..., 3] > 16
    rgb = a[..., :3][alpha]
    q = (rgb // 16).reshape(-1, 3) if len(rgb) else np.zeros((0, 3), np.uint8)
    ncol = len({tuple(x) for x in q[:: max(1, len(q) // 20000)]}) if len(q) else 0
    d = np.abs(np.diff(a[..., :3].astype(np.int16), axis=1)).sum(-1); both = alpha[:, 1:] & alpha[:, :-1]
    grad = float(((d > 2) & (d < 40))[both].mean()) if both.any() else 0.0     # share of neighbouring pixels with small non-zero steps: soft gradients/antialiasing
    L = LIMITS[technique]; px_per_mm = im.width / (width_in * 25.4)
    flags = []
    if L["max_colors"] and ncol > L["max_colors"] * 6: flags.append(f"~{ncol} tonal buckets: far more than {L['max_colors']} flat colours; {technique} would need reduction")
    if not L["gradients"] and grad > 0.35: flags.append("soft gradients present; this technique holds flat colour")
    return {"technique": technique, "tonal_buckets": ncol, "gradient_share": round(grad, 3), "px_per_mm": round(px_per_mm, 2), "min_stroke_px": round(L["min_stroke_mm"] * px_per_mm, 1),
            "flags": flags, "note": "advisory; limits need supplier confirmation"}


def quantize_palette(src, out, colors=5):
    """Flat-colour version of a plate keeping transparency: for the director to compare against the original, not to apply blindly."""
    im = _rgba(src); alpha = im.getchannel("A")
    q = im.convert("RGB").quantize(colors=colors, method=Image.MEDIANCUT, dither=Image.NONE).convert("RGB")
    r = q.convert("RGBA"); r.putalpha(alpha); r.save(out); return out


def min_stroke_filter(src, out, min_px=3):
    """Remove isolated specks and thin hairlines below min_px (opening on the alpha mask); returns removed-pixel share so the director sees what changed."""
    im = _rgba(src); al = im.getchannel("A").point(lambda v: 255 if v > 127 else 0)
    k = max(3, int(min_px) | 1); opened = al.filter(ImageFilter.MinFilter(k)).filter(ImageFilter.MaxFilter(k))
    removed = float((np.asarray(al, np.int16) - np.asarray(opened, np.int16)).clip(0).mean() / 255)
    r = im.copy(); r.putalpha(opened); r.save(out); return {"path": str(out), "removed_share": round(removed, 4)}


def cutout_flat_background(src, out, tol=38, feather=1.5):
    """Make a plate transparent when a model returned it on a flat background: sample the corners, key out that colour with a soft edge. Deterministic; reports how much was removed."""
    im = Image.open(src).convert("RGB"); a = np.asarray(im, np.float32); h, w = a.shape[:2]
    corners = np.concatenate([a[:6, :6].reshape(-1, 3), a[:6, -6:].reshape(-1, 3), a[-6:, :6].reshape(-1, 3), a[-6:, -6:].reshape(-1, 3)])
    bg = np.median(corners, 0); d = np.sqrt(((a - bg) ** 2).sum(-1))
    alpha = np.clip((d - tol * 0.6) / (tol * 0.8), 0, 1)
    al = Image.fromarray((alpha * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(feather)); r = im.convert("RGBA"); r.putalpha(al); r.save(out)
    return {"path": str(out), "transparent_share": round(float((alpha < 0.05).mean()), 3), "bg": [int(x) for x in bg]}

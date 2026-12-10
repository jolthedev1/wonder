"""Deterministic garment compositing: place approved artwork onto a garment photograph without any generative model.
The artwork pixels are warped (perspective) into a quad and tinted only by the photo's own lighting, so shapes, colours
and lettering are preserved. shade=0, texture=0 gives the artwork's exact pixels."""
import numpy as np
from PIL import Image, ImageFilter


def _coeffs(src_quad, dst_quad):
    """PIL PERSPECTIVE wants coefficients mapping output (dst) coordinates to input (src) coordinates."""
    A, B = [], []
    for (x, y), (u, v) in zip(dst_quad, src_quad):
        A += [[x, y, 1, 0, 0, 0, -u * x, -u * y], [0, 0, 0, x, y, 1, -v * x, -v * y]]
        B += [u, v]
    return np.linalg.solve(np.array(A, float), np.array(B, float))


def warp(art: Image.Image, size, quad):
    """quad: 4 (x, y) points on the garment photo for the artwork's TL, TR, BR, BL corners."""
    w, h = art.size
    return art.convert("RGBA").transform(size, Image.PERSPECTIVE, _coeffs([(0, 0), (w, 0), (w, h), (0, h)], quad), Image.BICUBIC)


def composite(garment, art, quad, *, shade=0.6, texture=0.25, opacity=1.0):
    """shade: how much the photo's low-frequency lighting/folds modulate the artwork (0 = flat, exact colours).
    texture: how much of the photo's fine fabric texture shows through the artwork (0 = none)."""
    G = garment.convert("RGB")
    W = warp(art, G.size, quad)
    wa = np.asarray(W, float)
    alpha = wa[..., 3:4] / 255.0 * opacity
    L = np.asarray(G.convert("L"), float) / 255.0
    inside = alpha[..., 0] > 0.01
    mean = L[inside].mean() if inside.any() else 1.0
    light = np.clip(L / max(mean, 1e-3), 0.45, 1.6)[..., None]
    blur = np.asarray(G.convert("L").filter(ImageFilter.GaussianBlur(max(2, G.width // 150))), float) / 255.0
    fine = ((L - blur) * 255.0)[..., None]
    rgb = wa[..., :3] * (1 - shade + shade * light) + fine * texture
    out = np.asarray(G, float) * (1 - alpha) + np.clip(rgb, 0, 255) * alpha
    return Image.fromarray(np.clip(out, 0, 255).astype("uint8"))


def preservation_error(art, out, garment, quad):
    """How faithfully the artwork survives: mean abs colour difference (0-255) between the artwork and the
    composited result, measured inside the artwork's own opaque area (in the garment frame)."""
    W = np.asarray(warp(art, garment.size, quad), float)
    inside = W[..., 3] > 250
    o = np.asarray(out.convert("RGB"), float)
    return float(np.abs(o[inside] - W[..., :3][inside]).mean()) if inside.any() else 0.0

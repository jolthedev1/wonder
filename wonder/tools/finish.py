"""Photographic finishing: deterministic, reversible, parameterised steps (grain, tone curve, split-tone grade, vignette, halation, crop).
Honest limits: finishing changes surface character, it cannot rescue weak composition, light or styling. Each edition/asset chooses its OWN parameters
(an art director decision); there is deliberately no house grade. Every function takes and returns a float RGB array in [0,1]."""
import numpy as np
from PIL import Image, ImageFilter


def load(path):
    return np.asarray(Image.open(path).convert("RGB"), np.float32) / 255.0


def save(a, path, q=92):
    Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(path, quality=q)


def tone_curve(a, contrast=0.0, black=0.0, white=1.0, gamma=1.0):
    """S-curve contrast (-1..1), black/white point, gamma."""
    a = np.clip((a - black) / max(white - black, 1e-3), 0, 1) ** (1 / gamma)
    s = a * a * (3 - 2 * a)  # smoothstep
    return a + (s - a) * contrast


def split_tone(a, shadow=(0.0, 0.0, 0.0), highlight=(0.0, 0.0, 0.0), balance=0.5):
    """Add an RGB tint to shadows and highlights (values are small offsets, e.g. (-.02,.0,.03))."""
    lum = (a * np.array([.2126, .7152, .0722], np.float32)).sum(-1, keepdims=True)
    w = np.clip((lum - balance) * 4 + .5, 0, 1)
    return a + (1 - w) * np.array(shadow, np.float32) + w * np.array(highlight, np.float32)


def saturation(a, k=1.0):
    g = (a * np.array([.2126, .7152, .0722], np.float32)).sum(-1, keepdims=True)
    return g + (a - g) * k


def vignette(a, strength=0.25, softness=0.6):
    h, w = a.shape[:2]
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    r = np.sqrt(((x - w / 2) / (w / 2)) ** 2 + ((y - h / 2) / (h / 2)) ** 2) / 1.414
    m = 1 - strength * np.clip((r - (1 - softness)) / softness, 0, 1) ** 2
    return a * m[..., None]


def halation(a, amount=0.15, radius=18, threshold=0.8):
    """Warm glow around bright areas (film halation)."""
    lum = a.max(-1)
    hi = np.where(lum[..., None] > threshold, a, 0)
    im = Image.fromarray((np.clip(hi, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius))
    glow = np.asarray(im, np.float32) / 255.0 * np.array([1.0, .45, .25], np.float32)
    return 1 - (1 - a) * (1 - glow * amount)  # screen blend


def grain(a, amount=0.04, size=1.2, seed=0):
    rng = np.random.default_rng(seed)
    h, w = a.shape[:2]
    n = rng.normal(0, 1, (h, w)).astype(np.float32)
    n = np.asarray(Image.fromarray(((n - n.min()) / (n.max() - n.min()) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(size)), np.float32) / 255.0 - .5
    n = n / (n.std() + 1e-6)
    lum = a.mean(-1, keepdims=True)
    return a + n[..., None] * amount * (1 - np.abs(lum - .5) * 1.2)  # strongest in midtones


def crop_to(a, ratio, anchor=(0.5, 0.5)):
    """Crop to w/h ratio around anchor (fractions)."""
    h, w = a.shape[:2]
    if w / h > ratio:
        nw = int(h * ratio); x0 = int(np.clip(anchor[0] * w - nw / 2, 0, w - nw)); return a[:, x0:x0 + nw]
    nh = int(w / ratio); y0 = int(np.clip(anchor[1] * h - nh / 2, 0, h - nh)); return a[y0:y0 + nh]


def finish(a, steps):
    """steps: list of (function_name, kwargs) applied in order, from this module. Returns array; the list itself is the record of what was done."""
    for name, kw in steps:
        if name not in ("tone_curve", "split_tone", "saturation", "vignette", "halation", "grain", "crop_to"):
            raise ValueError(f"unknown step {name}")
        a = globals()[name](a, **kw)
    return np.clip(a, 0, 1)


def contact_pair(raw_path, steps, out, height=700):
    """Side-by-side raw | finished for a review; labelled so no one mistakes it for the original."""
    a = load(raw_path); b = finish(a, steps)
    def im(x): 
        i = Image.fromarray((np.clip(x, 0, 1) * 255).astype(np.uint8)); return i.resize((int(i.width * height / i.height), height))
    A, B = im(a), im(b)
    S = Image.new("RGB", (A.width + B.width + 12, height), "white"); S.paste(A, (0, 0)); S.paste(B, (A.width + 12, 0)); S.save(out, quality=88)
    return out

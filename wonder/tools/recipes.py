"""Per-tradition finishing recipes (deterministic numpy/Pillow, no scipy). Each recipe makes the SAME image look made by a different medium, which is how two pieces from one
generator stop looking alike and how the glossy 'AI sheen' is stripped. They are TOOLS for the art director (who chooses recipe, strength and overrides per piece); there is no house grade
and nothing here is applied automatically. Parameters are craft-convention starting points (research/image-craft-capabilities.md section 4), to be calibrated by eye.
Finishing changes surface character; it cannot rescue weak composition, light or styling."""
import numpy as np
from PIL import Image, ImageFilter
from . import finish


def _blur(a, sigma):
    if sigma <= 0: return a
    ch = [np.asarray(Image.fromarray((np.clip(a[..., i], 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(sigma)), np.float32) / 255 for i in range(a.shape[-1])]
    return np.stack(ch, -1)


def _luma(a): return (a * np.array([.2126, .7152, .0722], np.float32)).sum(-1)


def _sig(x, k, m):
    f = lambda v: 1 / (1 + np.exp(-k * (v - m)))
    return (f(x) - f(0)) / (f(1) - f(0))


def _grain(a, amount, size, seed=1):
    h, w = a.shape[:2]; rng = np.random.default_rng(seed)
    scale = max(1.0, size * max(h, w) / 2000.0)
    n = rng.normal(0, 1, (max(1, int(h / scale)), max(1, int(w / scale)))).astype(np.float32)
    n = np.asarray(Image.fromarray(((n * 40) + 128).clip(0, 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), np.float32) / 255 - 0.5
    l = _luma(a); wgt = 4 * l * (1 - l) * 0.8 + 0.2
    return a + (n * 2 * amount * wgt)[..., None] if a.ndim == 3 else a


def _halation(a, thr, amount, rad):
    l = _luma(a); m = np.clip((l - thr) / max(1 - thr, 1e-3), 0, 1)[..., None] * a
    glow = _blur(m * np.array([1.0, 0.45, 0.25], np.float32), rad)
    return a + amount * glow


def kodachrome(a, strength=1.0, seed=1):
    out = np.stack([_sig(a[..., 0], 6.5, .48), _sig(a[..., 1], 6.0, .50), _sig(a[..., 2], 5.5, .52)], -1)
    out = finish.saturation(np.clip(out, 0, 1) * 0.985 + 0.015, 1.12)
    out = finish.split_tone(out, shadow=(-.008, 0, .008), highlight=(.02, 0, -.015))
    out = _halation(_grain(out, 0.025, 0.9, seed), 0.85, 0.05, 6)
    return a + (out - a) * strength


def portra(a, strength=1.0, seed=1):
    out = _sig(a, 3.2, .5) * 0.915 + 0.05
    out = finish.saturation(out, 0.90); out = finish.split_tone(out, shadow=(-.008, .010, .012), highlight=(.020, .010, -.012))
    out = _halation(_grain(out, 0.035, 1.4, seed), 0.8, 0.08, 8)
    return a + (np.clip(out, 0, 1) - a) * strength


def trix(a, strength=1.0, seed=1):
    l = (a * np.array([.35, .45, .20], np.float32)).sum(-1)
    l = _sig(l, 7, .45) * 0.96 + 0.02; g = np.repeat(l[..., None], 3, -1)
    g = finish.vignette(_halation(_grain(g, 0.09, 1.7, seed), 0.85, 0.10, 6), 0.22, 0.7)
    return a + (np.clip(g, 0, 1) - a) * strength


def crossprocess(a, strength=1.0, seed=1):
    r = _sig(a[..., 0], 7, .5); g = np.clip(a[..., 1], 0, 1) ** 0.85 + 0.03 * a[..., 1]; b = 0.09 + 0.73 * a[..., 2]
    out = finish.saturation(np.stack([r, g, b], -1), 1.30)
    out = finish.split_tone(out, shadow=(.02, -.01, .04), highlight=(.02, .04, -.04))
    out = finish.vignette(_grain(out, 0.045, 1.2, seed), 0.30)
    return a + (np.clip(out, 0, 1) - a) * strength


def cyanotype(a, strength=1.0, seed=1):
    l = np.clip(_sig(_luma(a), 5, .55) * 0.96 + 0.04, 0, 1)
    stops = np.array([[.02, .11, .23], [.14, .38, .59], [.89, .92, .93]], np.float32)
    lo, hi = (l < .5), (l >= .5)
    out = np.zeros(a.shape, np.float32)
    t = np.where(lo, l / .5, (l - .5) / .5)[..., None]
    out = np.where(lo[..., None], stops[0] + (stops[1] - stops[0]) * t, stops[1] + (stops[2] - stops[1]) * t)
    out = _grain(_blur(out, 0.7), 0.03, 1.0, seed)
    return a + (np.clip(out, 0, 1) - a) * strength


def _screen(shape, angle_deg, pitch):
    h, w = shape; y, x = np.mgrid[0:h, 0:w].astype(np.float32); t = np.deg2rad(angle_deg)
    u = (x * np.cos(t) + y * np.sin(t)) / pitch; v = (-x * np.sin(t) + y * np.cos(t)) / pitch
    return (np.cos(2 * np.pi * u) + np.cos(2 * np.pi * v) + 2) / 4     # 0..1 threshold field


def _plate(cov, angle, pitch, gain=0.8):
    return (np.clip(cov, 0, 1) ** gain > _screen(cov.shape, angle, pitch)).astype(np.float32)


def _shift(p, dx, dy):
    return np.roll(np.roll(p, int(round(dy)), 0), int(round(dx)), 1)


def newspaper(a, strength=1.0, pitch=None, seed=1):
    h, w = a.shape[:2]; pitch = pitch or max(4.0, 8 * max(h, w) / 2000)
    ink = np.array([.12, .11, .12], np.float32); paper = np.array([.89, .86, .78], np.float32)
    cov = 1 - np.clip(_luma(a), .08, .92); d = _blur(_plate(cov, 45, pitch, 0.75)[..., None], 0.6)[..., 0]; d = (d > .5).astype(np.float32)
    out = paper + (ink - paper) * d[..., None]
    out = _grain(out, 0.03, 1.0, seed)
    return a + (np.clip(out, 0, 1) - a) * strength


def offset_litho(a, strength=1.0, pitch=None, seed=1):
    h, w = a.shape[:2]; pitch = pitch or max(4.0, 8 * max(h, w) / 2000); s = max(h, w) / 2000
    k = np.minimum(np.minimum(1 - a[..., 0], 1 - a[..., 1]), 1 - a[..., 2]) * 0.85
    d = 1 - k + 1e-4; c = (1 - a[..., 0] - k) / d; m = (1 - a[..., 1] - k) / d; y = (1 - a[..., 2] - k) / d
    plates = [(c, 15, (1.2, -.6), (0, .6, .8)), (m, 75, (-.9, 1.1), (.85, .05, .45)), (y, 0, (.4, 1.4), (1, .88, .1)), (k, 45, (0, 0), (.1, .1, .12))]
    out = np.ones(a.shape, np.float32) * np.array([.97, .95, .90], np.float32)
    for cov, ang, (dx, dy), ink in plates:
        p = _shift(_plate(cov, ang, pitch), dx * s, dy * s)[..., None]
        out = out * (1 - p * (1 - np.array(ink, np.float32)) * 0.92)
    out = _grain(out, 0.025, 1.0, seed)
    return a + (np.clip(out, 0, 1) - a) * strength


def riso(a, strength=1.0, ink1=(1.0, .28, .69), ink2=(0.0, .47, .75), pitch=None, seed=1):
    h, w = a.shape[:2]; pitch = pitch or max(4.0, 6 * max(h, w) / 2000); rng = np.random.default_rng(seed)
    l = _luma(a); p1 = _plate(1 - l, 45, pitch, 1.0); p2 = _plate(np.clip(1 - a[..., 0], 0, 1) * 0.9, 15, pitch, 1.0)
    low = np.asarray(Image.fromarray((rng.random((h // 12 + 1, w // 12 + 1)) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), np.float32) / 255
    drop = (low > 0.08).astype(np.float32)
    paper = np.array([.96, .94, .89], np.float32); out = np.ones(a.shape, np.float32) * paper
    for p, ink, dx, dy in ((p1, ink1, 0, 0), (p2, ink2, 2 * h / 2000, -1.5 * h / 2000)):
        q = _shift(p, dx, dy) * drop * 0.88
        out = out * (1 - q[..., None] * (1 - np.array(ink, np.float32)))
    out = _grain(out, 0.02, 0.7, seed)
    return a + (np.clip(out, 0, 1) - a) * strength


def gouache(a, strength=1.0, colors=10, seed=1):
    h, w = a.shape[:2]; small = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.MedianFilter(5))
    q = small.quantize(colors=colors, method=Image.MEDIANCUT).convert("RGB"); out = np.asarray(q, np.float32) / 255
    out = finish.saturation(out, 1.08) * 0.89 + 0.06
    rng = np.random.default_rng(seed); n = rng.normal(0, 1, (h // 40 + 2, w // 40 + 2)).astype(np.float32)
    tooth = np.asarray(Image.fromarray(((n * 30) + 128).clip(0, 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), np.float32) / 255 - 0.5
    out = out + (tooth * 0.06)[..., None]
    return a + (np.clip(out, 0, 1) - a) * strength


def crt(a, strength=1.0, seed=1):
    h, w = a.shape[:2]; y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    nx, ny = (x / w - .5) * 2, (y / h - .5) * 2; r2 = nx ** 2 + ny ** 2
    sx = np.clip(((nx * (1 + .10 * r2)) / 2 + .5) * (w - 1), 0, w - 1).astype(int); sy = np.clip(((ny * (1 + .10 * r2)) / 2 + .5) * (h - 1), 0, h - 1).astype(int)
    out = a[sy, sx]
    out = out * (1 - 0.35 * np.sin(np.pi * y / max(3, 3 * h / 1080)) ** 2)[..., None]
    g = np.ones((w, 3), np.float32) * .72; g[np.arange(w), np.arange(w) % 3] = 1; out = out * g[None]
    out = _blur(out, 0.8); br = _blur(np.clip(out - .7, 0, 1), max(2, .015 * w)); out = 1 - (1 - out) * (1 - .25 * br)
    out = finish.vignette(_grain(np.clip(out, 0, 1) ** (1 / 1.1), 0.02, 0.8, seed), 0.35)
    return a + (np.clip(out, 0, 1) - a) * strength


RECIPES = {
    "kodachrome": (kodachrome, "saturated warm slide film: strong reds/yellows, deep contrast, fine grain, slight halation"),
    "portra": (portra, "soft low-contrast colour negative: lifted blacks, gentle skin, yellow-teal greens"),
    "trix": (trix, "gritty pushed black-and-white: strong contrast, coarse grain, halation"),
    "crossprocess": (crossprocess, "cross-processed slide: magenta shadows, yellow-green highlights, heavy saturation"),
    "cyanotype": (cyanotype, "blue sun-print: three-stop blue gradient, paper fibre"),
    "newspaper": (newspaper, "coarse black halftone on newsprint with ink spread"),
    "offset_litho": (offset_litho, "four-colour halftone with plate misregistration"),
    "riso": (riso, "two-ink risograph overprint with dropout and offset"),
    "gouache": (gouache, "flat posterised gouache with paper tooth, no gradients"),
    "crt": (crt, "television still: curvature, scanlines, aperture grille, bloom"),
}


def apply(name, src, out, strength=1.0, **params):
    """Apply a recipe to an image file; the original is untouched. Returns the output path."""
    fn = RECIPES[name][0]
    a = finish.load(src); r = fn(a, strength=strength, **params); finish.save(r, out); return out


def catalogue():
    return {k: v[1] for k, v in RECIPES.items()}

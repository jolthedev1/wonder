"""Free deterministic image checks that run BEFORE any model critic is paid for. They flag, they never judge taste.
blur (Laplacian variance), tiny size, near-duplicates (dHash), palette diversity across a batch, and contrast."""
import numpy as np
from PIL import Image, ImageFilter


def _gray(path, size=None):
    im = Image.open(path).convert("L")
    if size:
        im = im.resize(size, Image.LANCZOS)
    return np.asarray(im, float)


def sharpness(path):
    g = _gray(path)
    if min(g.shape) > 768:
        g = _gray(path, (768, int(768 * g.shape[0] / g.shape[1]))) if g.shape[1] >= g.shape[0] else _gray(path, (int(768 * g.shape[1] / g.shape[0]), 768))
    lap = g[1:-1, 1:-1] * 4 - g[:-2, 1:-1] - g[2:, 1:-1] - g[1:-1, :-2] - g[1:-1, 2:]
    return float(lap.var())


def dhash(path, n=8):
    g = _gray(path, (n + 1, n))
    return (g[:, 1:] > g[:, :-1]).flatten()


def hamming(a, b):
    return int((a != b).sum())


def contrast(path):
    g = _gray(path)
    return float(np.percentile(g, 95) - np.percentile(g, 5))


def mean_colour(path):
    return np.asarray(Image.open(path).convert("RGB").resize((32, 32)), float).reshape(-1, 3).mean(0)


def batch_report(paths, min_sharp=40.0, min_px=768, dup_bits=6, min_contrast=45.0):
    """Returns {path: [flags]} plus a 'batch' list (near-duplicates, palette sameness)."""
    flags = {str(p): [] for p in paths}
    hs = {str(p): dhash(p) for p in paths}
    for p in paths:
        w, h = Image.open(p).size
        if min(w, h) < min_px: flags[str(p)].append(f"small ({w}x{h})")
        if sharpness(p) < min_sharp: flags[str(p)].append("soft/blurry")
        if contrast(p) < min_contrast: flags[str(p)].append("flat/low contrast")
    batch, ks = [], list(hs)
    for i in range(len(ks)):
        for j in range(i + 1, len(ks)):
            if hamming(hs[ks[i]], hs[ks[j]]) <= dup_bits: batch.append(f"near-duplicate: {ks[i]} / {ks[j]}")
    if len(paths) >= 3:
        cols = np.array([mean_colour(p) for p in paths])
        if cols.std(0).mean() < 12: batch.append("palette sameness across the batch")
    return {"images": flags, "batch": batch}

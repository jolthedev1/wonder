"""Chapter Barrier: slice one panorama into 3 contiguous panels and order them for posting."""
from pathlib import Path
from PIL import Image

PANEL_RATIO = (3, 4)  # width:height of one profile-grid tile (verify against current Instagram before launch)


def fit_panorama(img: Image.Image, n=3, ratio=PANEL_RATIO) -> Image.Image:
    """Center-crop so the panorama divides exactly into n panels of the target ratio."""
    h = img.height
    w = round(h * ratio[0] / ratio[1]) * n
    if w > img.width:  # too narrow: crop height instead
        w = img.width - img.width % n
        h = round(w / n * ratio[1] / ratio[0])
    l, t = (img.width - w) // 2, (img.height - h) // 2
    return img.crop((l, t, l + w, t + h))


def slice_barrier(src, outdir, n=3):
    """Returns panel paths left->right, named by *visual position*. Pixel-exact: panels re-stitch to the crop."""
    outdir = Path(outdir); outdir.mkdir(parents=True, exist_ok=True)
    pano = fit_panorama(Image.open(src).convert("RGB"), n)
    pw = pano.width // n
    paths = []
    for i in range(n):
        p = outdir / f"barrier_{i+1}of{n}.png"
        pano.crop((i * pw, 0, (i + 1) * pw, pano.height)).save(p)
        paths.append(p)
    return paths


def publish_order(panels):
    """Instagram shows newest first, left to right. To read left->right on the grid, post right-most first."""
    return list(reversed(panels))

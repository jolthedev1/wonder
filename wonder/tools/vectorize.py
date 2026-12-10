"""Raster -> vector (VTracer) as a technical capability, with a fidelity check. Vector is a means, not a quality claim:
use it only where the design and decoration method want flat shapes. Free, deterministic, no model calls."""
from pathlib import Path
import numpy as np
import vtracer
import resvg_py
from PIL import Image


def to_svg(src, out, *, colors=None, speckle=8, smooth=60):
    """colors=None or 2 -> single-colour (black/white threshold); N>2 -> posterised colour layers."""
    cfg = vtracer.Config.bw() if not colors or colors <= 2 else vtracer.Config.poster()
    cfg.filter_speckle = speckle
    cfg.corner_threshold = smooth
    cfg.path_precision = 2
    if colors and colors > 2:
        cfg.max_colors = colors
    vtracer.convert_file(str(src), str(out), cfg)
    return Path(out)


def rasterize(svg, width):
    return Image.open(__import__("io").BytesIO(bytes(resvg_py.svg_to_bytes(svg_path=str(svg), width=width, background="#ffffff")))).convert("RGB")


def fidelity(src, svg):
    """Mean absolute per-pixel difference (0-255) between the source raster and the rendered SVG. Lower is closer."""
    a = Image.open(src).convert("RGB")
    b = rasterize(svg, a.width).resize(a.size)
    return float(np.abs(np.asarray(a, float) - np.asarray(b, float)).mean())


def stats(svg):
    s = Path(svg).read_text()
    import re
    return {"paths": s.count("<path"), "fills": sorted(set(re.findall(r'fill="([^"]+)"', s))), "bytes": len(s)}

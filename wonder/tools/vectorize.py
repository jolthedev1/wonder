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


def to_svg_transparent(src, out, *, colors=6, speckle=6, smooth=60):
    """Vectorise an RGBA artwork WITHOUT a background rectangle: flatten on a key colour that is far from every colour in the art, trace, then drop the paths filled with the key. Returns stats incl. the key.
    Limitation: shapes the same colour as the key are lost; the key is chosen to be far from the palette so this cannot happen by accident."""
    import re, tempfile
    im = Image.open(src).convert("RGBA"); a = np.asarray(im, float)
    vis = a[a[..., 3] > 127][:, :3]
    cands = [(255, 0, 255), (0, 255, 0), (0, 255, 255), (255, 255, 0), (128, 128, 128)]
    key = max(cands, key=lambda c: (np.abs(vis - np.array(c)).sum(1).min() if len(vis) else 999))
    bg = Image.new("RGBA", im.size, key + (255,)); bg.alpha_composite(im)
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as t: bg.convert("RGB").save(t.name); tmp = t.name
    to_svg(tmp, out, colors=colors, speckle=speckle, smooth=smooth)
    s = Path(out).read_text(); kh = "#%02x%02x%02x" % key
    def near(h):
        v = [int(h[i:i + 2], 16) for i in (1, 3, 5)]; return sum(abs(x - y) for x, y in zip(v, key)) < 40
    s2 = re.sub(r'<path[^>]*fill="(#[0-9a-fA-F]{6})"[^>]*/>', lambda m: "" if near(m.group(1)) else m.group(0), s)
    Path(out).write_text(s2); Path(tmp).unlink(missing_ok=True)
    return {**stats(out), "key": kh}

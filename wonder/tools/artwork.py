"""Manufacturing artwork: transparent PNG at real decoration size, SVG rasterising, integrity checks."""
import json, zipfile
from pathlib import Path
from PIL import Image


def svg_to_png(svg_path, out, width_px):
    import resvg_py
    data = resvg_py.svg_to_bytes(svg_path=str(svg_path), width=width_px, background=None)
    Path(out).write_bytes(bytes(data))
    return out


def export_print(src, out, width_in, height_in=None, dpi=300):
    """Resize to exact decoration size and embed dpi. Keeps alpha; never flattens onto white."""
    im = Image.open(src).convert("RGBA")
    w = round(width_in * dpi)
    h = round((height_in or width_in * im.height / im.width) * dpi)
    im = im.resize((w, h), Image.LANCZOS)
    im.save(out, dpi=(dpi, dpi))
    return {"file": str(out), "px": [w, h], "inches": [round(w / dpi, 3), round(h / dpi, 3)],
            "mm": [round(w / dpi * 25.4, 1), round(h / dpi * 25.4, 1)], "dpi": dpi}


def check_transparency(path):
    """Deterministic fidelity check: a real cutout must have transparent pixels, esp. at the corners."""
    im = Image.open(path)
    if im.mode != "RGBA":
        return {"ok": False, "reason": "no alpha channel"}
    a = im.getchannel("A")
    corners = [a.getpixel(p) for p in [(0, 0), (im.width - 1, 0), (0, im.height - 1), (im.width - 1, im.height - 1)]]
    opaque = sum(1 for v in a.getdata() if v > 0) / (im.width * im.height)
    return {"ok": max(corners) == 0 and opaque < 0.98, "corner_alpha": corners, "opaque_fraction": round(opaque, 3)}


def spec_zip(out, files, spec: dict):
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for f in files:
            z.write(f, Path(f).name)
        z.writestr("spec.json", json.dumps(spec, indent=2))
    return out

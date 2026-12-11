"""Film techniques as a MODULAR registry (knowledge/film/techniques.json documents cost class, needs, when/when-not and status). Free techniques are implemented here and always available
as the fallback rung; paid techniques (image-to-video, first/last frame, reference-conditioned, multi-shot chains, extension) go through llm.video() and are added as the provider shapes are verified.
Editing (xfade dissolves, cuts, title cards with exact lettering, grain) is done in ffmpeg here, so a shot from ANY technique drops into the same assembly."""
import shutil, tempfile
from pathlib import Path
from PIL import Image, ImageDraw
from . import media

FPS = 24


def ken_burns(still, out, seconds=3.0, start=(0.0, 0.0, 1.0), end=(0.1, 0.05, 0.8), size=(720, 1280)):
    """Slow push/pan on a still. start/end = (x, y, scale) crop windows as fractions of the image; scale<1 zooms in."""
    im = Image.open(still).convert("RGB"); W, H = im.size; n = int(seconds * FPS); tmp = Path(tempfile.mkdtemp())
    try:
        for i in range(n):
            t = i / max(n - 1, 1); t = t * t * (3 - 2 * t)
            x = start[0] + (end[0] - start[0]) * t; y = start[1] + (end[1] - start[1]) * t; sc = start[2] + (end[2] - start[2]) * t
            cw, ch = W * sc, H * sc; l = min(max(x * W, 0), W - cw); u = min(max(y * H, 0), H - ch)
            im.crop((int(l), int(u), int(l + cw), int(u + ch))).resize(size, Image.LANCZOS).save(tmp / f"f{i:04d}.jpg", quality=92)
        media.run("-framerate", FPS, "-i", tmp / "f%04d.jpg", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", FPS, out)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return out


def parallax(layers, out, seconds=3.0, depth=(0.0, 0.02, 0.05), size=(720, 1280)):
    """Layered parallax: layers = [back, mid, front] RGBA/RGB images (front/mid with alpha). Farther layers move less; cheap depth without a model."""
    n = int(seconds * FPS); tmp = Path(tempfile.mkdtemp()); ims = [Image.open(p).convert("RGBA").resize(size, Image.LANCZOS) for p in layers]
    try:
        for i in range(n):
            t = i / max(n - 1, 1); frame = Image.new("RGBA", size, (0, 0, 0, 255))
            for im, d in zip(ims, depth):
                dx = int((t - .5) * d * size[0] * 2); sc = 1 + d * t; big = im.resize((int(size[0] * sc), int(size[1] * sc)), Image.LANCZOS)
                frame.alpha_composite(big, (int((size[0] - big.width) / 2 + dx), int((size[1] - big.height) / 2)))
            frame.convert("RGB").save(tmp / f"f{i:04d}.jpg", quality=92)
        media.run("-framerate", FPS, "-i", tmp / "f%04d.jpg", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", FPS, out)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return out


def title_card(text, out, seconds=2.0, size=(720, 1280), bg=(244, 239, 228), fg=(30, 44, 34), font=None):
    """Exact lettering by code (never a model)."""
    from PIL import ImageFont
    im = Image.new("RGB", size, bg); d = ImageDraw.Draw(im)
    try: f = ImageFont.truetype(font, 56) if font else ImageFont.load_default(size=56)
    except Exception: f = ImageFont.load_default()
    d.multiline_text((size[0] / 2, size[1] / 2), text, font=f, fill=fg, anchor="mm", align="center")
    tmp = Path(tempfile.mkdtemp()); im.save(tmp / "c.png")
    try: media.run("-loop", 1, "-i", tmp / "c.png", "-t", seconds, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", FPS, out)
    finally: shutil.rmtree(tmp, ignore_errors=True)
    return out


def assemble(clips, out, xfade=0.4, audio=None):
    """Join shots with crossfades (0 = hard cut), optionally lay a mixed audio file on top. Every clip must share size and fps (normalised here)."""
    if len(clips) == 1 and not audio: shutil.copyfile(clips[0], out); return out
    tmp = Path(tempfile.mkdtemp()); norm = []
    try:
        for i, c in enumerate(clips):
            p = tmp / f"n{i}.mp4"; media.run("-i", c, "-vf", "scale=720:1280:force_original_aspect_ratio=increase,crop=720:1280,fps=24,format=yuv420p", "-an", "-c:v", "libx264", p); norm.append(p)
        durs = [media.probe(p)["seconds"] for p in norm]; cur = norm[0]; acc = durs[0]
        for i in range(1, len(norm)):
            nxt = tmp / f"x{i}.mp4"
            if xfade > 0: media.run("-i", cur, "-i", norm[i], "-filter_complex", f"xfade=transition=fade:duration={xfade}:offset={acc - xfade:.3f}", "-c:v", "libx264", "-pix_fmt", "yuv420p", nxt); acc = acc + durs[i] - xfade
            else: media.run("-i", cur, "-i", norm[i], "-filter_complex", "concat=n=2:v=1:a=0", "-c:v", "libx264", "-pix_fmt", "yuv420p", nxt); acc += durs[i]
            cur = nxt
        if audio: media.run("-i", cur, "-i", audio, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-shortest", out)
        else: shutil.copyfile(cur, out)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return out


def frame_at(video, t, out):
    media.run("-ss", t, "-i", video, "-frames:v", 1, out); return out


def frame_diff_pops(video, thresh=0.25):
    """Deterministic check for flicker/pops in generated video: mean absolute difference between consecutive frames, flagged when a step exceeds thresh x the median step. Needs numpy only."""
    import numpy as np, subprocess
    tmp = Path(tempfile.mkdtemp())
    try:
        media.run("-i", video, "-vf", "fps=8,scale=96:-1", tmp / "f%03d.png")
        fr = [np.asarray(Image.open(p).convert("L"), np.float32) for p in sorted(tmp.glob("f*.png"))]
        d = [float(abs(fr[i + 1] - fr[i]).mean()) for i in range(len(fr) - 1)]
        if not d: return {"frames": len(fr), "pops": []}
        med = float(np.median(d)) + 1e-3
        return {"frames": len(fr), "pops": [i for i, x in enumerate(d) if x > max(3 * med, thresh * 255 * 0.2)]}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

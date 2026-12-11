"""Labelled FIXTURES for no-spend development: deterministic placeholder media and scripted model replies.
Nothing here is creative output. It exists to exercise orchestration, guard, QC routing, versioning and failure handling without paid calls.
Placeholder media are visibly marked MOCK and vary with the prompt so version histories and comparisons behave realistically."""
import hashlib, math, struct, wave
from pathlib import Path
from PIL import Image, ImageDraw
from . import llm


def _seed(*parts):
    return int(hashlib.sha256("|".join(map(str, parts)).encode()).hexdigest()[:8], 16)


def image(prompt, out, refs, model, size=(768, 960), alpha=False):
    s = _seed(prompt, model, len(list(refs)))
    r = [(s >> (8 * i)) & 255 for i in range(3)]
    base = tuple(70 + c % 150 for c in r)
    im = Image.new("RGBA" if alpha else "RGB", size, (0, 0, 0, 0) if alpha else base)
    d = ImageDraw.Draw(im)
    for i in range(6):
        c = tuple(min(255, base[k] + 20 * (i + 1)) % 255 for k in range(3))
        x = (s >> i) % size[0]
        d.ellipse((x - 120, (i * 150 + s % 97) % size[1] - 90, x + 120, (i * 150 + s % 97) % size[1] + 90), fill=c + ((255,) if alpha else ()))
    d.text((14, 14), f"MOCK FIXTURE {model.split('/')[-1]}", fill=(255, 255, 255))
    path = Path(str(out) + ".png"); path.parent.mkdir(parents=True, exist_ok=True); im.save(path)
    return path


def audio(prompt, out, refs, model, seconds=8):
    path = Path(str(out) + ".wav"); path.parent.mkdir(parents=True, exist_ok=True)
    f = 110 + _seed(prompt) % 500; sr = 22050
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(b"".join(struct.pack("<h", int(3000 * math.sin(2 * math.pi * f * i / sr) * (1 - i / (sr * seconds)))) for i in range(int(sr * seconds))))
    return path


def video(prompt, out, refs, model, seconds=5):
    from .tools import media
    path = Path(str(out) + ".mp4"); path.parent.mkdir(parents=True, exist_ok=True)
    col = "0x%06x" % (_seed(prompt, model) & 0xFFFFFF)
    media.run("-f", "lavfi", "-i", f"color=c={col}:s=360x640:r=12:d={seconds}", "-vf", "drawbox=x=t*40:y=200:w=80:h=80:color=white@0.8:t=fill", "-pix_fmt", "yuv420p", path)
    return path


SCRIPT = {}     # role -> list of replies (dict or str) consumed in order; tests script critic outcomes with queue()


def queue(role, *replies):
    SCRIPT.setdefault(role, []).extend(replies)


def reset():
    SCRIPT.clear()


def _json(d): return d if isinstance(d, str) else __import__("json").dumps(d)


def _h(images): return _seed(*[str(i) for i in images]) if images else 0


DEFAULTS = {
    "blind_read": lambda u, im, s: {"caption": "a mock scene", "happening": "something mock happens", "stop_scroll": _h(im) % 2 == 0, "stop_why": "fixture", "cliche": "", "comprehension": "clear", "confusing": ""},
    "idea_critic": lambda u, im, s: {"idea": "KEEP", "level": "strong", "evidence": ["a fixture detail one is visible", "a fixture detail two is visible"], "protect": ["fixture-protect"], "defects": [], "axes": {}, "recommend": "accept", "contested": False},
    "pairwise_judge": lambda u, im, s: {"reason": "fixture", "verdict": "a"},
    "contact_critic": lambda u, im, s: {"same_pairs": [], "missing": [], "weakest": "", "range": "ok", "lead": "", "verdict": "ok", "notes": "fixture"},
    "fashion_critic": lambda u, im, s: {"products": [], "range": "fixture", "verdict": "ok", "notes": ""},
    "magazine_test": lambda u, im, s: {"what_it_is": "a mock publication", "for_whom": "mocks", "feel": "fixture", "remember": [], "repetitive": "", "want_more": "", "would_follow": True, "why": "fixture"},
    "ecd": lambda u, im, s: {"decision": "go", "reason": "fixture", "potential": "normal"},
    "art_director2": lambda u, im, s: {"approach": {"medium": "fixture", "tradition": "fixture"}, "brief": "fixture brief"},
    "cinematographer": lambda u, im, s: {"shots": [{"id": "s1", "technique": "ken_burns", "seconds": 3}]},
    "sound_designer": lambda u, im, s: {"bed": {"kind": "room"}, "hits": [{"t": 1.0, "what": "tap", "source": "procedural", "gain": 0.5}], "music": {}, "mix": {}, "notes": ""},
}


def _handler(role):
    def h(user, images, system):
        q = SCRIPT.get(role)
        if q: return _json(q.pop(0))
        d = DEFAULTS.get(role)
        return _json(d(user, images, system)) if d else _json({"mock": True})
    return h


def install():
    llm.MOCK_MEDIA.update({"image": image, "audio": audio, "video": video})
    for role in DEFAULTS: llm.MOCK_HANDLERS.setdefault(role, _handler(role))

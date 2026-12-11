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


def _ecd_default(u):
    if "Gate 0" in u: return {"decision": "go", "selected": ["P001", "P002"], "potential": {}, "why": "fixture"}
    if "Gate 1" in u: return {"decision": "go", "why": "fixture", "potential": {"hero": "high"}}
    if "Gate 2" in u: return {"decision": "go", "pick": 1, "why": "fixture"}
    if "Gate 4" in u: return {"decision": "ready", "commissions": [], "why": "fixture"}
    return {"decision": "go", "why": "fixture"}


def _ad_default(u):
    if "production plan" in u: return _plan(u, [], "")
    if "DISTINCT art-direction identities" in u: return {"approach": [{"name": f"Identity {k}", "argument": "fixture", "traditions": ["x"], "palette": ["#111111"], "frame_prompts": [f"[FIXTURE] frame {k}{j}" for j in range(2)]} for k in range(3)]}
    return {"approach": {"medium": "fixture"}, "brief": {"prompt": "[FIXTURE] fresh brief", "medium": "analogue colour photograph"}}


SCRIPT = {}     # role -> list of replies (dict or str) consumed in order; tests script critic outcomes with queue()


def queue(role, *replies):
    SCRIPT.setdefault(role, []).extend(replies)


def reset():
    SCRIPT.clear()


def _json(d): return d if isinstance(d, str) else __import__("json").dumps(d)


def _h(images): return _seed(*[str(i) for i in images]) if images else 0


def _premises(u, im, s):
    base = [("a ferry where the passengers are the cargo of a lighthouse", "lighthouse keepers' ferry"), ("a weekend school for brass-band tuners", "brass tuning"), ("a bakery that bakes weather", "weather bakery"),
            ("a library whose shelves are tidal", "tidal library"), ("a tram depot run like an observatory", "tram observatory"), ("a postal service for the moon's mail", "lunar post"), ("a chess club in a greenhouse", "greenhouse chess"), ("a lido at the top of a lift shaft", "lift lido")]
    return {"premises": [{"stranger": f"[FIXTURE {i}] {a}", "image": f"[FIXTURE] image of {b}", "transformation": f"[FIXTURE] transform {i}", "emerges": ["x"] * 6, "appeal": "fixture", "p": 0.05} for i, (a, b) in enumerate(base)]}


def _world_bible(u, im, s):
    return {"bible": {"name": "Fixture World", "premise": "[FIXTURE] a world", "familiar": "f", "extraordinary": "e", "cast": ["a"], "places": ["p"], "rituals": ["r"], "objects": ["o"], "sounds": ["s"], "palette_and_light": "pl", "tone": "t", "commercial_identity": "c"},
            "beats": [f"[FIXTURE] beat {i}" for i in range(10)], "thin": "fixture: rich enough", "apparel_hints": ["h1", "h2", "h3", "h4"], "barrier": "[FIXTURE] barrier idea"}


def _plan(u, im, s):
    stills = [{"id": f"s{i:02d}", "department": ["photography", "illustration", "graphic"][i % 3], "slot": f"slot {i}", "assignment": f"moment {i}", "potential": "high" if i == 0 else "normal",
               "brief": {"prompt": f"[FIXTURE] moment {i}", "medium": ["analogue colour photograph", "woodcut or linocut", "mid-century poster illustration"][i % 3], "aspect": "4:5", "recipe": ["kodachrome", "none", "riso"][i % 3], "ref_terms": ["poster"], "use_refs": False}} for i in range(1, 7)]
    spec = {"w_in": 8, "h_in": 8, "colors": ["#1e2c22", "#c9a227"], "items": [{"type": "circle", "cx": .5, "cy": .5, "r_in": 3.6, "width_in": .08}, {"type": "text", "text": "FIXTURE", "font": "playfair", "size_in": 1.0, "x": .5, "y": .5, "color": 1}]}
    apparel = [{"id": f"a{i}", "name": f"[FIXTURE] garment {i}", "garment": g, "blank": bl, "colour": c, "colour_name": None, "placement": pl, "technique": t, "content": ct, "plate_prompt": f"[FIXTURE] plate {i}", "rationale": "fixture", "print_width_in": 8, "retail_usd": 48,
                "flat_art": i == 2, **({"type_specs": [spec]} if ct == "type-led" else {}), **({"onbody": {"scene": "[FIXTURE] a person wearing it"}} if i == 1 else {}), "variants": [{"colour": c, "placement": pl, "scale": 1.0}, {"colour": "#222222", "placement": pl, "scale": 0.9}]}
               for i, (g, bl, c, pl, t, ct) in enumerate([("tee", "Comfort Colors Heavyweight Tee", "#1d3b2f", "chest", "dtg", "image"), ("hoodie", "Unisex Premium Pullover Hoodie", "#223355", "left_chest", "embroidery", "insignia"), ("crewneck", "Heavyweight Crewneck Sweatshirt", "#8a2b2b", "chest", "dtg", "type-led"), ("cap", "Classic Dad Hat", "#e8dfc8", "front", "embroidery", "no image")], 1)]
    bible = [{"id": "b1", "subject_kind": "character", "name": "[FIXTURE] the ferryman", "prompt": "[FIXTURE] a ferryman", "medium": "editorial fashion photograph"}]
    for s_ in stills[:2]: s_["brief"]["continuity"] = ["b1"]
    films = [{"id": "f1", "still": "s01", "seconds": 3, "technique": "ken_burns", "motion_prompt": "fixture", "sound": {"bed": {"kind": "room", "gain": 0.4}, "hits": [{"t": 1.0, "what": "tap", "gain": 0.7}]}}]
    return {"approach": {"identity": {"name": "Fixture identity", "palette": ["#1e2c22", "#f4efe4"]}, "stills": stills, "bible": bible, "barrier": {"prompt": "[FIXTURE] barrier", "medium": "mid-century poster illustration", "title": "Fixture Chapter", "edition_label": "No. 001"}, "apparel": apparel, "films": films}}


DEFAULTS = {
    "director": _premises,
    "researcher": lambda u, im, s: {"territory": "fixture", "specifics": {"terms": ["t"]}},
    "world_builder": _world_bible,
    "copywriter": lambda u, im, s: {"captions": {"s01": "[FIXTURE] caption"}, "products": {}, "title": "[FIXTURE]"},
    "copy_editor": lambda u, im, s: {"verdict": "competent", "notes": "fixture", "rewrite": {}},
    "blind_read": lambda u, im, s: {"caption": "a mock scene", "happening": "something mock happens", "stop_scroll": _h(im) % 2 == 0, "stop_why": "fixture", "cliche": "", "comprehension": "clear", "confusing": ""},
    "idea_critic": lambda u, im, s: {"idea": "KEEP", "level": "strong", "evidence": ["a fixture detail one is visible", "a fixture detail two is visible"], "protect": ["fixture-protect"], "defects": [], "axes": {}, "recommend": "accept", "contested": False},
    "pairwise_judge": lambda u, im, s: {"reason": "fixture", "verdict": "a"},
    "contact_critic": lambda u, im, s: {"same_pairs": [], "missing": [], "weakest": "", "range": "ok", "lead": "", "verdict": "ok", "notes": "fixture"},
    "fashion_critic": lambda u, im, s: {"products": [], "range": "fixture", "verdict": "ok", "notes": ""},
    "magazine_test": lambda u, im, s: {"what_it_is": "a mock publication", "for_whom": "mocks", "feel": "fixture", "remember": [], "repetitive": "", "want_more": "", "would_follow": True, "why": "fixture"},
    "ecd": lambda u, im, s: _ecd_default(u),
    "art_director2": lambda u, im, s: _ad_default(u),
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

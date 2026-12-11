"""Labelled FIXTURES for no-spend development: deterministic placeholder media and scripted model replies.
Nothing here is creative output. It exists to exercise orchestration, guard, QC routing, versioning and failure handling without paid calls.
Placeholder media are visibly marked MOCK and vary with the prompt so version histories and comparisons behave realistically."""
import hashlib, json, math, struct, wave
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
    if "OWNER CHANGE REQUEST" in u:
        import re as _re; m = _re.search(r'ASSET BRIEFS: \{"([^"]+)"', u)
        return {"targets": [{"asset": m.group(1), "brief_patch": {"constraints": ["[FIXTURE] owner wants it changed"]}, "reason": "fixture"}] if m else [], "preserve": ["everything else"], "question": None}
    if "apparel products for this edition" in u: a = _plan(u, [], "")["approach"]["apparel"]; return {"approach": {"apparel": a}}
    if "EXPLORATORY PREVIEW" in u:
        return {"approach": {"identity": {"name": "[FIXTURE] direction", "argument": "fixture", "traditions": ["x"], "palette": ["#223344"]},
                             "pieces": [{"id": f"p{k}", "department": "photography" if k < 3 else "typographic", "assignment": f"[FIXTURE] piece {k}", "purpose": ["reveal", "deepen", "surprise", "connect"][k], "if_removed": "fixture",
                                         "presentation": {"mode": ["full_bleed", "thin_border", "framed", "typographic"][k], "signature": "small" if k == 1 else "none", "text": "Fixture words." if k == 3 else ""},
                                         "brief": {"prompt": f"[FIXTURE] preview {k}", "medium": "analogue colour photograph", "aspect": "4:5"}} for k in range(4)]}}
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


def _curator_default(u):
    import re as _re
    tiles = list(dict.fromkeys(_re.findall(r'"(P\d+\.[a-z0-9]+\.[a-z0-9]+)"', u))); eds = list(dict.fromkeys(t.split(".")[0] for t in tiles))
    if "MODE: edition" in u:
        ids = list(dict.fromkeys(_re.findall(r'"(s\d+[a-z0-9_]*)": \{"edition"', u)))
        return {"edition": "fixture", "pieces": ({ids[-1]: {"verdict": "omit", "why": "fixture filler"}, ids[0]: {"verdict": "keep", "why": "fixture", "presentation": {"mode": "thin_border", "signature": "small"}}} if len(ids) > 1 else {}),
                "commission": [], "replan": "", "reject": False, "arrangements": [ids, list(reversed(ids))]}
    return {"profile": "fixture", "pieces": ({tiles[0]: {"verdict": "keep", "why": "fixture", "presentation": {"mode": "full_bleed", "signature": "small"}}, tiles[-1]: {"verdict": "omit", "why": "fixture filler"}} if tiles else {}),
            "commission": ([{"edition": eds[0], "replaces": None, "purpose": "contrast", "if_removed": "fixture", "department": "photography", "presentation": {"mode": "full_bleed"}, "brief": {"prompt": "[FIXTURE] commissioned", "medium": "analogue colour photograph"}}] if eds else []),
            "editions": {e: {"verdict": "shortlist", "why": "fixture"} for e in eds}, "arrangements": [tiles, list(reversed(tiles))]}


def _profile_critic_default(u):
    import re as _re
    eds = list(dict.fromkeys(_re.findall(r'"(P\d+)": \{"name"', u))) or list(dict.fromkeys(_re.findall(r'"(P\d+)"', u)))
    return {"verdict": "a", "why": "fixture", "memorable": [], "undermine": [], "editions": {e: "fixture" for e in eds}, "keep": eds[:2], "reject_all": False, "for_curator": ""}


def _pub_default(u):
    import json as _j, re as _re
    m = _re.search(r"CATALOGUE \(accepted work only; use these tokens\): (\{.*?\})\nBRAND VOICE", u, _re.S)
    cat = _j.loads(m.group(1)) if m else {}
    toks = [t for t in cat if t.startswith("still:")]; posts = []
    if "barrier" in cat: posts.append({"id": "p01", "day": 1, "hour": 18, "format": "single", "assets": ["barrier"], "caption": "[FIXTURE] An invitation.", "alt": ["[FIXTURE] title card"], "hashtags": [], "purpose": "invitation"})
    for n, t in enumerate(toks[:6]): posts.append({"id": f"p{n + 2:02d}", "day": 2 + n, "hour": 19, "format": "single", "assets": [t], "caption": f"[FIXTURE] World, piece {n + 1}.", "alt": ["[FIXTURE] alt text"], "hashtags": [], "purpose": "world"})
    if len(toks) >= 8: posts.append({"id": "p90", "day": 9, "hour": 19, "format": "carousel", "assets": toks[6:8], "caption": "[FIXTURE] A sequence.", "alt": ["a", "b"], "hashtags": [], "purpose": "world"})
    return {"concept": "[FIXTURE] concept", "arc": "[FIXTURE] arc", "verdict": "ready", "posts": posts, "left_out": [], "grid_note": "fixture"}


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
    "copywriter": lambda u, im, s: {"captions": {"s01": "[FIXTURE] caption"}, "card_lines": {"s01": "Fixture line."}, "products": {}, "title": "[FIXTURE]"},
    "copy_editor": lambda u, im, s: {"verdict": "competent", "notes": "fixture", "rewrite": {}},
    "blind_read": lambda u, im, s: {"caption": "a mock scene", "happening": "something mock happens", "stop_scroll": _h(im) % 2 == 0, "stop_why": "fixture", "cliche": "", "comprehension": "clear", "confusing": ""},
    "idea_critic": lambda u, im, s: {"idea": "KEEP", "level": "strong", "evidence": ["a fixture detail one is visible", "a fixture detail two is visible"], "protect": ["fixture-protect"], "defects": [], "axes": {}, "recommend": "accept", "contested": False},
    "pairwise_judge": lambda u, im, s: {"reason": "fixture", "verdict": "a"},
    "contact_critic": lambda u, im, s: {"same_pairs": [], "missing": [], "weakest": "", "range": "ok", "lead": "", "verdict": "ok", "notes": "fixture"},
    "fashion_critic": lambda u, im, s: {"products": [], "range": "fixture", "verdict": "ok", "notes": ""},
    "magazine_test": lambda u, im, s: {"what_it_is": "a mock publication", "for_whom": "mocks", "feel": "fixture", "remember": [], "repetitive": "", "want_more": "", "would_follow": True, "why": "fixture"},
    "ecd": lambda u, im, s: _ecd_default(u),
    "art_director2": lambda u, im, s: _ad_default(u),
    "change_planner": lambda u, im, s: _ad_default(u),
    "publication_director": lambda u, im, s: _pub_default(u),
    "rollout_critic": lambda u, im, s: {"verdict": "approve", "grid": "fixture", "arc": "fixture", "captions": "fixture", "problems": [], "protect": [], "overall": "fixture"},
    "curator": lambda u, im, s: _curator_default(u),
    "profile_critic": lambda u, im, s: _profile_critic_default(u),
    "season_editor": lambda u, im, s: {"editions": [{"id": i, "title": f"Mock {i}", "gag": f"a mock gag {i}", "one_second": "mock", "draw_status": "kept", "draw_note": "", "hero_prompt": "a mock hero", "second_prompt": "a mock second", "product": "washed cotton cap", "emblem_prompt": "a tiny mock emblem", "caption": "Mock.", "style": "crisp high-key daylight colour photograph", "palette": ["navy", "cream"], "why_it_belongs": "mock"} for i in __import__("re").findall(r'"id": "(M\d+)"', u)], "mosaic_note": "mock"},
    "mosaic_critic": lambda u, im, s: {"verdict": "present", "mosaic": "fixture", "editions": {}, "keep": ["M1"], "redo": [], "cut": [], "against_reference": "fixture"},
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


# ---------------------------------------------------------------- labelled fixture services for NON-inference integrations (mock mode only; never the network)
EXT_STATE = {"files": {}, "containers": {}, "media": [], "products": {}}


def external_reset():
    EXT_STATE.update(files={}, containers={}, media=[], products={})


def _fx_product(pid="1001"):
    return {"id": f"gid://shopify/Product/{pid}", "title": "[FIXTURE] product", "handle": "fixture-product", "status": "DRAFT", "descriptionHtml": "", "tags": [], "onlineStoreUrl": None,
            "variants": {"nodes": [{"id": f"gid://shopify/ProductVariant/{pid}{i}", "sku": f"APQ-FIXTURE{i}", "price": "0.00", "title": s} for i, s in enumerate(["S", "M", "L"])]}, "media": {"nodes": []}}


def external(method, url, headers, data):
    """Returns (status, headers, body_bytes) like the real services' documented shapes. Everything is labelled FIXTURE; none of it is a supplier or store fact."""
    import urllib.parse
    u = urllib.parse.urlparse(url); host, path = u.netloc, u.path; js = lambda o, st=200: (st, {}, json.dumps(o).encode())
    if host == "api.apliiq.com":
        if method == "GET" and path.endswith("/Products"):
            q = urllib.parse.parse_qs(u.query)
            prod = {"Id": 4090, "Code": "FIXTURE-1", "SKU": "FIXTURE-1", "Name": "[FIXTURE] Heavyweight Tee", "DetailName": "fixture", "Price": 9.55, "Currency_Code": "USD", "Colors": [{"Id": 1, "Name": "Black"}, {"Id": 2, "Name": "Forest"}],
                    "Sizes": [{"Id": 1, "Name": "S", "Weight": 6, "PlusSize_Fee": 0}, {"Id": 2, "Name": "M", "Weight": 6, "PlusSize_Fee": 0}], "Services": [{"Name": "embroidery", "AvailableColors": 5}, {"Name": "digital print", "AvailableColors": None}],
                    "Locations": [{"Id": 11, "Name": "Front", "DesignBox": {"Width": 10, "Height": 12}, "ImagePath": None}]}
            return js([prod] if (q.get("StyleCode") or q.get("PageNumber") == ["1"]) else [])
        if method == "POST" and path.endswith("/Artwork"): return js({"Id": 777, "WtoHRatio": 1.0, "Name": "fixture"})
        if method == "POST" and path.endswith("/Design"): return js({"Id": 888, "Variants": [{"SKU": "APQ-FIXTURE0S0A0", "Size": "S"}], "Mockups": []})
    if host.endswith("myshopify.com") and path.endswith("graphql.json"):
        q = json.loads(data)["query"]; v = json.loads(data).get("variables", {})
        if "stagedUploadsCreate" in q: return js({"data": {"stagedUploadsCreate": {"stagedTargets": [{"url": "https://shopify-staged.fixture/upload", "resourceUrl": "https://shopify-staged.fixture/r/1", "parameters": [{"name": "key", "value": "k"}]}], "userErrors": []}}})
        if "fileCreate" in q: EXT_STATE["files"]["gid://shopify/MediaImage/1"] = 1; return js({"data": {"fileCreate": {"files": [{"id": "gid://shopify/MediaImage/1", "fileStatus": "PROCESSING"}], "userErrors": []}}})
        if "node(id" in q: return js({"data": {"node": {"id": v["id"], "fileStatus": "READY", "image": {"url": "https://cdn.shopify.fixture/files/fixture.png"}}}})
        if "product(id" in q: return js({"data": {"product": EXT_STATE["products"].get(v["id"].split("/")[-1], _fx_product(v["id"].split("/")[-1]))}})
        if "products(first" in q: return js({"data": {"products": {"nodes": [_fx_product()]}}})
        for op in ("productUpdate", "productVariantsBulkUpdate", "collectionCreate", "collectionAddProductsV2", "metaobjectUpsert"):
            if op in q: EXT_STATE.setdefault("writes", []).append((op, v)); return js({"data": {op: {"userErrors": [], "product": {"id": "x"}, "collection": {"id": "c", "handle": "h"}, "metaobject": {"id": "m", "handle": "h"}}}})
    if host == "graph.facebook.com":
        if method == "POST" and path.endswith("/media"):
            cid = f"cont{len(EXT_STATE['containers']) + 1}"; q = urllib.parse.parse_qs((data or b"").decode()); EXT_STATE["containers"][cid] = {"caption": q.get("caption", [""])[0]}; return js({"id": cid})
        if method == "POST" and path.endswith("/media_publish"):
            cid = urllib.parse.parse_qs((data or b"").decode())["creation_id"][0]; mid = f"media{len(EXT_STATE['media']) + 1}"; EXT_STATE["media"].append({"id": mid, "caption": EXT_STATE["containers"][cid]["caption"]}); return js({"id": mid})
        if method == "GET" and path.endswith("/media"): return js({"data": EXT_STATE["media"][-25:]})
        if method == "GET": return js({"status_code": "FINISHED"})
    if host == "shopify-staged.fixture": return 201, {}, b""
    return 404, {}, b'{"error":"fixture: no route"}'

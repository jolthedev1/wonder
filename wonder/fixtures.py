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


SCRIPT = {}     # role -> list of replies (dict or str) consumed in order; tests script outcomes with queue()


def queue(role, *replies):
    SCRIPT.setdefault(role, []).extend(replies)


def reset():
    SCRIPT.clear()


def _json(d): return d if isinstance(d, str) else __import__("json").dumps(d)


DEFAULTS = {}   # the operator's labelled fixture director and critic live in wonder/fixtures_operator.py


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

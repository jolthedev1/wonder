"""Apliiq REST client (https://api.apliiq.com/v1). Built from Apliiq's published API docs (knowledge/research/apliiq-integration.md); request shapes marked UNVERIFIED there are verified at the first
authorised read. Two scopes: apliiq_read (GET catalogue; safe) and apliiq_write (POST Artwork / POST Design: creates objects in the owner's Apliiq account; never orders). There is NO order call here on purpose
(Shopify's Apliiq app does fulfilment; duplicate orders would double-produce).
Credentials: .env APLIIQ_APP_ID and APLIIQ_SHARED_SECRET (from the Apliiq Stores page of a custom store). Auth header x-apliiq-auth: RTS:SIG:APPID:STATE with
SIG = Base64(HMAC-SHA256(secret, APPID + RTS + STATE + Base64(body) or '')). The doc has inconsistencies (hex vs Base64); `auth_variant` lets the first read try the alternative without code changes."""
import base64, hashlib, hmac, json, os, time, uuid
from pathlib import Path
from . import integrations

ROOT = Path(__file__).resolve().parent.parent
BASE = "https://api.apliiq.com/v1"
LIVE = ROOT / "knowledge" / "catalog" / "apliiq_live.json"


def auth_header(body=None, app_id=None, secret=None, rts=None, state=None, variant="base64"):
    app_id = app_id or os.environ.get("APLIIQ_APP_ID"); secret = secret or os.environ.get("APLIIQ_SHARED_SECRET")
    if not app_id or not secret: raise integrations.NotAuthorised("APLIIQ_APP_ID / APLIIQ_SHARED_SECRET not set in .env")
    rts = str(rts or int(time.time())); state = state or uuid.uuid4().hex
    b = (base64.b64encode(body).decode() if body else "")
    mac = hmac.new(secret.encode(), (app_id + rts + state + b).encode(), hashlib.sha256)
    sig = base64.b64encode(mac.digest()).decode() if variant == "base64" else mac.hexdigest()
    return {"x-apliiq-auth": f"{rts}:{sig}:{app_id}:{state}"}


def _get(path, scope="apliiq_read"):
    st, js = integrations.call(scope, "GET", BASE + path, headers=auth_header(None, variant=os.environ.get("APLIIQ_AUTH_VARIANT", "base64")))
    if st != 200: raise RuntimeError(f"Apliiq GET {path.split('?')[0]} -> {st}: {integrations.scrub(str(js)[:200])}")
    return js


def products(page=1, size=100): return _get(f"/Products?PageNumber={page}&PageSize={size}")
def product(pid): return _get(f"/Product/{int(pid)}")
def by_style(code): return _get(f"/Products?StyleCode={code}")


def normalise(p):
    """API product -> catalogue row. Only fields the API returned are filled; everything else stays None ('needs confirmation')."""
    colors = [{"id": c.get("Id"), "name": c.get("Name")} for c in p.get("Colors") or []]
    sizes = [{"id": s.get("Id"), "name": s.get("Name"), "plus_fee": s.get("PlusSize_Fee"), "weight": s.get("Weight")} for s in p.get("Sizes") or []]
    svc = [{"service": s.get("Name") or s.get("Service"), "colors": s.get("AvailableColors")} for s in p.get("Services") or []]
    loc = [{"id": l.get("Id"), "name": l.get("Name"), "design_box": l.get("DesignBox"), "image": l.get("ImagePath")} for l in p.get("Locations") or []]
    return {"apliiq_id": p.get("Id"), "style_code": p.get("Code") or p.get("SKU"), "sku": p.get("SKU"), "name": p.get("Name"), "detail": p.get("DetailName"), "description": p.get("Description"),
            "price_usd": p.get("Price"), "currency": p.get("Currency_Code"), "colors": colors, "sizes": sizes, "services": svc, "locations": loc, "source": "apliiq-api", "verified_ts": time.time()}


def import_catalogue(style_codes=None, max_pages=20):
    """Read-only. With style_codes: fetch those blanks; otherwise page the whole catalogue (~1,600 items; bounded by max_pages). Writes knowledge/catalog/apliiq_live.json atomically."""
    rows = []
    if style_codes:
        for c in style_codes:
            r = by_style(c); rows += r if isinstance(r, list) else [r]
    else:
        for pg in range(1, max_pages + 1):
            r = products(pg)
            if not r: break
            rows += r
    out = [normalise(r) for r in rows if isinstance(r, dict)]
    tmp = LIVE.with_suffix(f".{os.getpid()}.tmp"); tmp.write_text(json.dumps(out, indent=1)); tmp.replace(LIVE); return len(out)


def live_catalogue():
    try: return json.loads(LIVE.read_text())
    except (OSError, ValueError): return []


# ---- write side (scope apliiq_write): artwork then design. Both need HTTPS image URLs (no base64, no query string on mockups): host files first (shopify.host_file or any public URL)
def artwork_payload(name, image_url):
    assert image_url.startswith("https://"), "Apliiq needs an https image URL (no base64)"
    return {"Name": str(name)[:50], "ImagePath": image_url}


def design_payload(blank, colour_id, locations, name="", description="", mockup_url=None, template_id=None):
    """locations: [{"id": location id, "artworks": [{"id": artwork id, "service": 'embroidery|print|dtgprint|...', "colors": [hex<=6], "note": str, "box_id": optional}]}]"""
    for l in locations:
        seen = set()
        for a in l["artworks"]:
            if a["id"] in seen: raise ValueError("the same artwork id may not repeat within one request")
            seen.add(a["id"])
            if len(a.get("colors") or []) > 6: raise ValueError("Apliiq allows at most 6 print/embroidery colours online")
    body = {"ProductId": blank["apliiq_id"], "ProductCode": blank["style_code"], "ColorId": colour_id, "Name": str(name)[:100], "Description": description,
            "Locations": [{"Id": l["id"], **({"ImagePath": mockup_url} if mockup_url else {}), "Artworks": [{"Id": a["id"], "Service": a["service"], "PrintColors": a.get("colors", []), "Note": a.get("note", ""), **({"BoxId": a["box_id"]} if a.get("box_id") else {})} for a in l["artworks"]]} for l in locations]}
    if template_id: body["MockupTemplateId"] = template_id
    return body


def create_artwork(name, image_url, confirm=False):
    p = artwork_payload(name, image_url)
    if not confirm: return {"dry_run": True, "payload": p}
    body = json.dumps(p).encode()
    st, js = integrations.call("apliiq_write", "POST", BASE + "/Artwork", headers=auth_header(body), body=body, write=True)
    if st not in (200, 201): raise RuntimeError(f"Apliiq artwork -> {st}: {integrations.scrub(str(js)[:200])}")
    return js


def create_design(payload, confirm=False):
    if not confirm: return {"dry_run": True, "payload": payload}
    body = json.dumps(payload).encode()
    st, js = integrations.call("apliiq_write", "POST", BASE + "/Design", headers=auth_header(body), body=body, write=True)
    if st not in (200, 201): raise RuntimeError(f"Apliiq design -> {st}: {integrations.scrub(str(js)[:200])}")
    return js

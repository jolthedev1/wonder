"""Apliiq REST client (https://api.apliiq.com/v1). Built from Apliiq's published API docs (knowledge/research/apliiq-integration.md); request shapes marked UNVERIFIED there are verified at the first
authorised read. Two scopes: apliiq_read (GET catalogue; safe) and apliiq_write (POST Artwork / POST Design: creates objects in the owner's Apliiq account; never orders). There is NO order call here on purpose
(Shopify's Apliiq app does fulfilment; duplicate orders would double-produce).
Credentials: .env APLIIQ_APP_ID and APLIIQ_SHARED_SECRET (from the Apliiq Stores page of a custom store). Auth header (verified 2026-12-12 against the live API): "Authorization: x-apliiq-auth RTS:SIG:APPID:STATE" (raw secret, Base64 HMAC); a bare x-apliiq-auth header gets a 500. With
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
    return {"Authorization": f"x-apliiq-auth {rts}:{sig}:{app_id}:{state}"}


def _get(path, scope="apliiq_read"):
    st, js = integrations.call(scope, "GET", BASE + path, headers=auth_header(None, variant=os.environ.get("APLIIQ_AUTH_VARIANT", "base64")))
    if st != 200: raise RuntimeError(f"Apliiq GET {path.split('?')[0]} -> {st}: {integrations.scrub(str(js)[:200])}")
    return js


def _list(r): return r.get("Products") or [] if isinstance(r, dict) else (r or [])     # the live API wraps lists as {"Products": [...]} (verified 2026-12-12)
def products(page=1, size=100): return _list(_get(f"/Products?PageNumber={page}&PageSize={size}"))
def product(pid): return _get(f"/Product/{int(pid)}")
def by_style(code): return _list(_get(f"/Products?StyleCode={code}"))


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
    tmp = LIVE.with_suffix(f".{os.getpid()}.tmp"); tmp.write_text(json.dumps(out, separators=(",", ":"))); tmp.replace(LIVE); return len(out)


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


LOCATION = {"chest": "front", "front": "front", "left_chest": "front", "back": "back", "sleeve": "sleeve"}   # Wonder placement -> Apliiq location name (left chest is a small print on the Front location)


def create_product(edir, key, host_fn=None, confirm=False):
    """Apliiq product creation from a manufacturing package: host the artwork at an https URL, upload it (POST /Artwork), then create the design (POST /Design) for the chosen blank, colour, location and service.
    DRY-RUN by default: returns the exact payloads and what is still unknown ('needs confirmation'). With confirm=True it needs apliiq_write and an https-hosting function (shopify.host_file). Never places an order.
    Refuses when the package has preflight blockers or the blank/colour/location ids are not confirmed from the API catalogue."""
    edir = Path(edir); pk = json.loads((edir / "manufacturing" / key / "package.json").read_text()); fl = []
    if pk["preflight"]["blockers"]: fl.append(f"preflight blockers: {pk['preflight']['blockers']}")
    from . import garments
    blank = garments.resolve(pk["blank"]["name"])
    if not blank or not blank.get("apliiq_id"): fl.append("blank has no confirmed Apliiq id: import the live catalogue first (apliiq.import_catalogue)")
    cid = next((v for k, v in ((blank or {}).get("color_ids") or {}).items() if k.lower() == str(pk["colour"]["requested"]).lower()), None)
    if not cid: fl.append(f"colour '{pk['colour']['requested']}' has no confirmed Apliiq colour id")
    want = LOCATION.get((pk["decoration"]["placement"] or "front").lower(), (pk["decoration"]["placement"] or "").lower())
    loc = next((l for l in (blank or {}).get("locations", []) if (l.get("name") or "").lower() == want), None)
    if not loc: fl.append(f"placement '{pk['decoration']['placement']}' has no matching confirmed Apliiq location")
    png = edir / "manufacturing" / key / pk["files"]["png"]
    plan = {"unknown_or_blocking": fl, "artwork_file": str(png), "service": pk["decoration"]["apliiq_service"], "colors": pk["decoration"]["print_colors_hex"], "payload_preview": pk.get("apliiq_payload")}
    if not confirm or fl: return {"dry_run": True, **plan}
    url = (host_fn or (lambda p, a="": (_ for _ in ()).throw(RuntimeError("no hosting function"))))(png, pk["product"])
    art = create_artwork(f"{pk['product']} {pk['decoration']['placement']}", url, confirm=True)
    body = design_payload({"apliiq_id": blank["apliiq_id"], "style_code": blank["style"]}, cid, [{"id": loc["id"], "artworks": [{"id": art["Id"], "service": pk["decoration"]["apliiq_service"], "colors": pk["decoration"]["print_colors_hex"][:6], "note": pk["production_note"]}]}], name=pk["product"])
    d = create_design(body, confirm=True)
    (edir / "manufacturing" / key / "apliiq_design.json").write_text(json.dumps({"artwork": art, "design": d}, indent=1))
    return {"dry_run": False, "design_id": d.get("Id"), "variants": [v.get("SKU") for v in d.get("Variants", [])], "next": "dropship this design to your Shopify store in Apliiq (draft), then register the product in HQ"}


def ingest_mockups(edir, key, confirm=False, download=None):
    """SUPPLIER MOCKUP INGESTION. After create_design the response (saved as apliiq_design.json) is scanned for image URLs (design/mockup/preview/variant images: the response shape is verified on the first live design, so
    this walks the JSON generically). The supplier's own mockups are the truthful ones: they land in manufacturing/<key>/supplier_mockups/ and the package is flagged `supplier_mockups: true`, replacing the indicative flat-lay in the review pack.
    Reading from the design needs apliiq_read; downloading is a plain https GET of Apliiq's own image URLs. Dry-run by default: lists what it WOULD fetch."""
    import re, urllib.request
    edir = Path(edir); d = edir / "manufacturing" / key; f = d / "apliiq_design.json"
    if not f.exists(): return {"dry_run": True, "urls": [], "note": "no apliiq_design.json yet: create the design first"}
    urls = []
    def walk(o, path=""):
        if isinstance(o, dict): [walk(v, f"{path}.{k}") for k, v in o.items()]
        elif isinstance(o, list): [walk(v, f"{path}[]") for v in o]
        elif isinstance(o, str) and re.match(r"https://[^\s]+\.(png|jpe?g|webp)(\?[^\s]*)?$", o, re.I): urls.append({"url": o, "field": path})
    walk(json.loads(f.read_text()))
    seen, uniq = set(), []
    for u in urls:
        if u["url"] not in seen: seen.add(u["url"]); uniq.append(u)
    if not confirm or not uniq: return {"dry_run": True, "urls": uniq[:40]}
    out = d / "supplier_mockups"; out.mkdir(exist_ok=True); got = []
    for n, u in enumerate(uniq[:40]):
        p = out / f"supplier_{n:02d}{Path(u['url'].split('?')[0]).suffix.lower()}"
        try:
            (download or (lambda url, to: Path(to).write_bytes(urllib.request.urlopen(url, timeout=60).read())))(u["url"], p); got.append({"file": p.name, "field": u["field"]})
        except Exception as e: got.append({"file": None, "field": u["field"], "error": type(e).__name__})
    pk = json.loads((d / "package.json").read_text()); pk["supplier_mockups"] = [g for g in got if g["file"]]; (d / "package.json").write_text(json.dumps(pk, indent=1))
    return {"dry_run": False, "saved": len([g for g in got if g["file"]]), "files": got}

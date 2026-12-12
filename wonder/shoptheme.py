"""The Wonder Shopify theme (shopify/theme/, Online Store 2.0) rendered LOCALLY from the real editions, plus the dry release plan that would publish an
approved edition to Shopify. Nothing here talks to Shopify.

One data model: an edition's manifest (editions/<id>/edition.json) becomes
  - a `wonder_edition` metaobject entry (title, number, subtitle, intro, story, hero, mosaic, paper/ink/accent, collection, release date)
  - a collection (the edition's products), and
  - products whose Wonder-owned fields (story, garment, fabric, decoration, edition link) are metafields in the `wonder` namespace.
The preview renders the theme's own Liquid with exactly those objects; the release plan emits the Admin API inputs for the same fields.

Preview:  HQ -> Shop, or http://127.0.0.1:8777/shop/   (python-liquid renders the theme; Shopify-only tags are translated, see _prep)
Release:  python -m wonder.shoptheme plan <edition>   -> editions/<id>/storefront/release/plan.json (DRY; lists what is missing)"""
import json, os, re, time, urllib.parse
from pathlib import Path
from liquid import Environment, Undefined
from liquid.loaders import FileSystemLoader

ROOT = Path(__file__).resolve().parent.parent
THEME = ROOT / "shopify" / "theme"
EDITIONS = ROOT / "editions"
DEFINITION = ROOT / "shopify" / "wonder_edition.definition.json"
BASE = "/shop/"
SIZES = ["XXS", "XS", "S", "M", "L", "XL", "2XL", "3XL", "4XL", "5XL"]


# ------------------------------------------------------------------ edition -> Shopify-shaped objects
def _slug(s): return re.sub(r"[^a-z0-9]+", "-", str(s).lower()).strip("-")[:60] or "edition"
def _img(url, alt=""): return {"src": url, "alt": alt, "width": None, "height": None} if url else None
def _f(v): return {"value": v}


def _lum(h):
    h = h.lstrip("#"); r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)); return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _sat(h):
    h = h.lstrip("#"); c = [int(h[i:i + 2], 16) for i in (0, 2, 4)]; return (max(c) - min(c)) / 255


def identity(ed):
    """The edition's own colours on the site. Explicit storefront colours win (the director can set storefront.paper/ink/accent); otherwise a fixed rule
    over the edition palette: a light colour becomes paper, a dark one ink, the most saturated remaining one the accent. Unusable palettes keep the house colours."""
    st = ed.get("storefront") or {}; pal = [p for p in (ed.get("palette") or []) if isinstance(p, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", p)]
    paper = st.get("paper") or next((p for p in sorted(pal, key=_lum, reverse=True) if _lum(p) > 0.82), None)
    ink = st.get("ink") or next((p for p in sorted(pal, key=_lum) if _lum(p) < 0.2), None)
    rest = [p for p in pal if p not in (paper, ink) and 0.15 < _lum(p) < 0.75]
    accent = st.get("accent") or (max(rest, key=_sat) if rest else None)
    return {"paper": paper, "ink": ink, "accent": accent}


def _sizes(rng):
    m = re.match(r"\s*(\w+)\s*[-–]\s*(\w+)", str(rng or "").upper())
    if m and m.group(1) in SIZES and m.group(2) in SIZES: return SIZES[SIZES.index(m.group(1)):SIZES.index(m.group(2)) + 1]
    return []


def _edition_objects(eid, n):
    from . import hq
    ed = json.loads((EDITIONS / eid / "edition.json").read_text()); u = lambda r: f"/editions/{eid}/{r}" if r else None
    handle = _slug(ed.get("title") or eid); num = ed.get("number") if isinstance(ed.get("number"), int) else n
    imgs = [m for m in ed.get("media", []) if m.get("type") == "image" and m.get("file")]
    bar = ed.get("barrier") or {}; tiles = [t if isinstance(t, str) else t.get("file") for t in bar.get("tiles", [])]
    mosaic = [_img(u(t), "Chapter Barrier") for t in reversed(tiles) if t] + [_img(u(m["file"]), m.get("alt") or m.get("caption") or "") for m in reversed(imgs)]
    hero = next((h["file"] for h in ed.get("hero") or [] if h.get("file")), imgs[0]["file"] if imgs else None)
    try: st = hq.state(eid); dec = (st.get("decisions") or {})
    except Exception: dec = {}
    approved = (dec.get("edition") or {}).get("verdict") == "approve" and not (dec.get("edition") or {}).get("stale")
    ident = identity(ed); fixture = "FIXTURE" in json.dumps(ed.get("status", "")) or "[FIXTURE]" in str(ed.get("title", ""))
    products = []
    for p in ed.get("products", []) or []:
        sup, deco = p.get("supplier") or {}, p.get("decoration") or {}; retail = (p.get("pricing") or {}).get("retail")
        sizes = _sizes(sup.get("sizes")); ph = f"{handle}-{_slug(p.get('key', 'piece'))}"
        variants = [{"id": abs(hash((ph, s))) % 10 ** 9, "title": s, "price": int(round(retail * 100)) if isinstance(retail, (int, float)) else None, "available": True, "option1": s} for s in sizes] or \
                   [{"id": abs(hash(ph)) % 10 ** 9, "title": "Default Title", "price": int(round(retail * 100)) if isinstance(retail, (int, float)) else None, "available": True, "option1": "Default Title"}]
        images = [_img(u(m.get("file")), f"{p.get('name', '')}") for m in p.get("mockups", []) if m.get("file")]
        products.append({"id": abs(hash(ph)) % 10 ** 9, "title": p.get("name", ""), "handle": ph, "url": f"{BASE}products/{ph}", "price": variants[0]["price"], "available": True, "vendor": "Wonder",
                         "description": f"<p>{_esc(p.get('rationale', ''))}</p>" if p.get("rationale") else "", "images": images, "featured_image": images[0] if images else None,
                         "variants": variants, "selected_or_first_available_variant": variants[0], "has_only_default_variant": not sizes,
                         "options_with_values": [{"name": "Size", "values": sizes, "selected_value": sizes[0] if sizes else None}] if sizes else [],
                         "metafields": {"wonder": {"garment": _f(sup.get("garment")), "fabric": _f(sup.get("fabric")),
                                                   "decoration": _f(", ".join(x for x in (deco.get("method"), deco.get("placement")) if x) or None), "story": _f(None)}},
                         "_key": p.get("key"), "_decision": dec.get(f"product:{p.get('key')}"), "_sizes_unverified": bool(sizes)})
    coll = {"title": ed.get("title", ""), "handle": handle, "url": f"{BASE}collections/{handle}", "description": f"<p>{_esc(ed.get('tagline') or '')}</p>" if ed.get("tagline") else "",
            "products": products, "metafields": {"wonder": {}}}
    entry = {"title": _f(ed.get("title", eid)), "number": _f(f"{num:03d}" if isinstance(num, int) else num), "subtitle": _f(ed.get("tagline")), "intro": _f(ed.get("premise")),
             "story": _f(ed.get("overview")), "hero": _f(_img(u(hero), ed.get("title", ""))), "mosaic": _f([m for m in mosaic if m]), "credits": _f(None),
             "paper": _f(ident["paper"]), "ink": _f(ident["ink"]), "accent": _f(ident["accent"]), "collection": _f(coll), "release_date": _f(None), "sample": _f(False),
             "system": {"handle": handle, "type": "wonder_edition", "url": f"{BASE}editions/{handle}"},
             "_id": eid, "_approved": approved, "_fixture": fixture, "_stage": ed.get("stage"), "_updated": (EDITIONS / eid / "edition.json").stat().st_mtime}
    coll["metafields"]["wonder"]["edition"] = _f(entry)
    for p in products: p["metafields"]["wonder"]["edition"] = _f(entry)
    return entry


def _samples():
    """The owner-approved reference editions, shown in the preview archive as labelled SAMPLES so the design can be judged with real pictures. Never released."""
    f = ROOT / "knowledge" / "references" / "editions" / "editions.json"
    out = []
    for i, r in enumerate(json.loads(f.read_text()) if f.exists() else []):
        tiles = [_img("/" + t, r["title"]) for t in r.get("tiles", [])]; h = _slug(r["title"])
        out.append({"title": _f(r["title"]), "number": _f("ref"), "subtitle": _f("Sample: an owner-approved reference edition, shown to judge the design"), "intro": _f(None), "story": _f(None),
                    "hero": _f(tiles[0] if tiles else None), "mosaic": _f(tiles), "credits": _f(None), "paper": _f(None), "ink": _f(None), "accent": _f(None), "collection": _f(None),
                    "release_date": _f(None), "sample": _f(True), "system": {"handle": h, "type": "wonder_edition", "url": f"{BASE}editions/{h}"}, "_id": r["id"], "_approved": False, "_fixture": False, "_updated": 0})
    return out


def _esc(s): return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def catalog():
    """Every edition made by Wonder's director, approved ones first, newest first; then the labelled samples."""
    ids = [p.parent.name for p in EDITIONS.glob("*/draft.json") if (p.parent / "edition.json").exists()]
    eds = []
    for i, eid in enumerate(sorted(ids)):
        try: eds.append(_edition_objects(eid, i + 1))
        except (OSError, ValueError, KeyError) as e: continue
    eds.sort(key=lambda e: (not e["_approved"], -e["_updated"]))
    return eds + _samples()


# ------------------------------------------------------------------ Liquid environment (Shopify filters, Shopify-only tags translated)
class _Loader(FileSystemLoader):
    def get_source(self, env, template_name):
        src = super().get_source(env, template_name)
        return src._replace(source=_prep(src.source))


def _prep(s):
    s = re.sub(r"\{%-?\s*schema\s*-?%\}.*?\{%-?\s*endschema\s*-?%\}", "", s, flags=re.S)
    s = re.sub(r"\{%-?\s*javascript\s*-?%\}.*?\{%-?\s*endjavascript\s*-?%\}", "", s, flags=re.S)
    s = re.sub(r"\{%-?\s*style\s*-?%\}", "<style>", s); s = re.sub(r"\{%-?\s*endstyle\s*-?%\}", "</style>", s)
    s = re.sub(r"\{%-?\s*(paginate\s[^%]*|endpaginate\s*|layout\s[^%]*)-?%\}", "", s)
    s = re.sub(r"\{%-?\s*section\s+'([\w-]+)'\s*-?%\}", lambda m: "{{ wonder_section_" + m.group(1).replace("-", "_") + " }}", s)
    s = re.sub(r"\{%(-?)\s*render\s+'([\w-]+)'", r"{%\1 render 'snippets/\2.liquid'", s)

    def form(m):
        attrs = " ".join(f'{k}="{v}"' if v else k for k, v in re.findall(r"([\w-]+):\s*'([^']*)'", m.group(2)))
        action = {"product": "{{ routes.cart_add_url }}", "customer": "{{ routes.root_url }}contact#newsletter", "storefront_password": "{{ routes.root_url }}password",
                  "localization": "{{ routes.root_url }}localization"}.get(m.group(1), "#")
        return f'<form method="post" action="{action}" accept-charset="UTF-8" enctype="multipart/form-data" {attrs}><input type="hidden" name="form_type" value="{m.group(1)}">'
    s = re.sub(r"\{%-?\s*form\s+'(\w+)'((?:\s*,\s*[^%]+)?)\s*-?%\}", form, s)
    return re.sub(r"\{%-?\s*endform\s*-?%\}", "</form>", s)


def _locale():
    return json.loads((THEME / "locales" / "en.default.json").read_text())


def _env():
    env = Environment(loader=_Loader(str(THEME)), undefined=Undefined)
    loc = _locale()

    def t(key, **kw):
        v = loc
        for k in str(key).split("."): v = v.get(k) if isinstance(v, dict) else None
        if not isinstance(v, str): return str(key)
        for k, x in kw.items(): v = re.sub(r"\{\{\s*" + k + r"\s*\}\}", str(x), v)
        return v
    src = lambda x: (x.get("src") if isinstance(x, dict) else x) or ""
    money = lambda c: "" if c in (None, "") else f"${int(c) / 100:,.2f}"
    env.add_filter("t", t)
    env.add_filter("asset_url", lambda f: f"{BASE}assets/{f}")
    env.add_filter("stylesheet_tag", lambda u: f'<link rel="stylesheet" href="{u}">')
    env.add_filter("script_tag", lambda u: f'<script src="{u}" defer></script>')
    env.add_filter("image_url", lambda x, width=None, height=None: src(x))
    env.add_filter("image_tag", lambda u, **kw: "<img src=\"%s\" %s>" % (u, " ".join(f'{k}="{_esc(v)}"' for k, v in kw.items() if v not in (None, ""))) if u else "")
    env.add_filter("money", money)
    env.add_filter("money_without_trailing_zeros", lambda c: money(c).replace(".00", ""))
    env.add_filter("json", lambda x: json.dumps(x, default=str))
    env.add_filter("handleize", _slug)
    env.add_filter("money_without_currency", lambda c: "" if c in (None, "") else f"{int(c) / 100:.2f}")
    env.add_filter("format_code", lambda c: " ".join(str(c)[i:i + 4] for i in range(0, len(str(c)), 4)))
    env.add_filter("shopify_asset_url", lambda f: f"https://cdn.shopify.com/s/assets/{f}")
    env.add_filter("structured_data", lambda p: json.dumps({"@context": "https://schema.org", "@type": "Product", "name": p.get("title"), "brand": {"@type": "Brand", "name": "Wonder"},
                   "offers": [{"@type": "Offer", "price": f"{v['price'] / 100:.2f}", "availability": "https://schema.org/InStock"} for v in p.get("variants", []) if v.get("price")]}) if isinstance(p, dict) else "{}")
    return env


def _schema_defaults(stype):
    s = (THEME / "sections" / f"{stype}.liquid").read_text()
    m = re.search(r"\{%-?\s*schema\s*-?%\}(.*?)\{%-?\s*endschema", s, re.S)
    try: return {x["id"]: x["default"] for x in json.loads(m.group(1)).get("settings", []) if "default" in x} if m else {}
    except ValueError: return {}


def render(template, ctx):
    """Render a JSON template the way Shopify does: each section with its own `section`, then the layout with content_for_layout."""
    env = _env(); tj = json.loads((THEME / "templates" / f"{template}.json").read_text())
    def sec(sid, stype, settings):
        html = env.get_template(f"sections/{stype}.liquid").render(**ctx, section={"id": sid, "settings": {**_schema_defaults(stype), **settings}})
        return f'<div id="shopify-section-{sid}" class="shopify-section">{html}</div>'
    body = "".join(sec(sid, tj["sections"][sid]["type"], tj["sections"][sid].get("settings") or {}) for sid in tj["order"] if not tj["sections"][sid].get("disabled"))
    layout = env.get_template(f"layout/{tj.get('layout', 'theme')}.liquid")
    return layout.render(**ctx, content_for_layout=body, wonder_section_header=sec("header", "header", {}), wonder_section_footer=sec("footer", "footer", {}),
                         template={"name": template.split(".")[0].split("/")[0], "suffix": template.split(".")[1] if "." in template else None})


def _ctx(eds, current=None):
    settings = json.loads((THEME / "config" / "settings_data.json").read_text())["current"]
    real = [e for e in eds if not e["sample"]["value"]]
    if current: real = sorted(real, key=lambda e: e["_id"] != current)
    values = real + [e for e in eds if e["sample"]["value"]]
    allp = [p for e in real for p in (e["collection"]["value"] or {}).get("products", [])]
    return {"settings": settings, "shop": {"name": "Wonder.", "url": BASE, "policies": [], "metaobjects": {"wonder_edition": {"values": values}}},
            "routes": {"root_url": BASE, "cart_url": f"{BASE}cart", "account_url": f"{BASE}account", "all_products_collection_url": f"{BASE}collections/all", "cart_add_url": f"{BASE}cart/add",
                       "search_url": f"{BASE}search", "collections_url": f"{BASE}collections"},
            "cart": {"item_count": 0, "items": [], "total_price": 0, "currency": {"iso_code": "USD"}}, "request": {"locale": {"iso_code": "en"}}, "content_for_header": "", "_all": allp,
            "canonical_url": BASE, "paginate": {"pages": 1, "current_page": 1}, "localization": {"available_countries": [{"iso_code": "US", "name": "United States", "currency": {"iso_code": "USD", "symbol": "$"}}], "country": {"iso_code": "US"}},
            "collections": [e["collection"]["value"] | {"products_count": len(e["collection"]["value"]["products"]), "featured_image": e["hero"]["value"]} for e in real if e["collection"]["value"]],
            "blog": {"title": "Journal", "url": f"{BASE}blogs/journal", "articles": _articles(real)}}


def _articles(real):
    """Preview stand-ins for the Journal: each edition's own premise and overview as an article (on the live store the Journal holds articles written in Shopify)."""
    out = []
    for e in real:
        if not (e["intro"]["value"] or e["story"]["value"]): continue
        h = e["system"]["handle"]
        out.append({"title": e["title"]["value"], "handle": h, "url": f"{BASE}blogs/journal/{h}", "image": e["hero"]["value"], "excerpt": _esc(e["intro"]["value"] or ""),
                    "content": "".join(f"<p>{_esc(x)}</p>" for x in (e["intro"]["value"], e["story"]["value"]) if x), "published_at": time.strftime("%Y-%m-%d", time.localtime(e["_updated"])),
                    "tags": [], "author": "Wonder"})
    return out


def _banner(eds, current):
    real = [e for e in eds if not e["sample"]["value"]]
    if not real: return "Local theme preview. No editions by Wonder's director yet: the archive shows labelled samples."
    e = next((x for x in real if x["_id"] == current), real[0])
    state = "approved by the owner" if e["_approved"] else "not approved for release"
    fx = " · FIXTURE content (scripted, placeholder pictures)" if e["_fixture"] else ""
    return f"Local theme preview · not the live store · front page shows “{_esc(e['title']['value'])}” ({state}){fx} · prices and sizes need supplier confirmation"


def preview(path, query=""):
    """(status, content type, body) for a /shop path."""
    path = "/" + path.strip("/"); q = dict(x.split("=", 1) for x in query.split("&") if "=" in x)
    if path.startswith("/assets/"):
        f = (THEME / "assets" / path[8:]).resolve()
        if not f.is_relative_to((THEME / "assets").resolve()) or not f.is_file(): return 404, "text/plain", b"not found"
        import mimetypes
        return 200, mimetypes.guess_type(f.name)[0] or "application/octet-stream", f.read_bytes()
    eds = catalog(); cur = q.get("edition"); ctx = _ctx(eds, cur); parts = path.strip("/").split("/")
    vals = ctx["shop"]["metaobjects"]["wonder_edition"]["values"]; code = 200
    if path == "/": tpl = "index"
    elif parts[0] == "editions" and len(parts) == 2 and (e := next((x for x in vals if x["system"]["handle"] == parts[1]), None)): tpl = "metaobject/wonder_edition"; ctx["metaobject"] = e; ctx["page_title"] = e["title"]["value"]
    elif parts[0] == "collections" and len(parts) == 2:
        if parts[1] == "all": ctx["collection"] = {"title": "Shop", "handle": "all", "url": f"{BASE}collections/all", "description": "", "products": ctx["_all"], "metafields": {"wonder": {}}}; tpl = "collection"
        elif (e := next((x for x in vals if x["collection"]["value"] and x["collection"]["value"]["handle"] == parts[1]), None)): ctx["collection"] = e["collection"]["value"]; tpl = "collection"
        else: tpl, code = "404", 404
        if code == 200: ctx["page_title"] = ctx["collection"]["title"]
    elif parts[0] == "products" and len(parts) == 2 and (p := next((x for x in ctx["_all"] if x["handle"] == parts[1]), None)): tpl = "product"; ctx["product"] = p; ctx["page_title"] = p["title"]
    elif path == "/pages/archive": tpl = "page.archive"; ctx["page"] = {"title": "Archive", "content": ""}
    elif path == "/pages/about": tpl = "page.about"; ctx["page"] = {"title": "About", "content": "<p><em>[Preview placeholder] The About text is written by the owner in Shopify’s page editor.</em></p>"}
    elif path == "/cart": tpl = "cart"
    elif path == "/collections": tpl = "list-collections"; ctx["page_title"] = "Shop"
    elif path == "/search":
        terms = urllib.parse.unquote_plus(q.get("q", "")).strip(); tpl = "search"; ctx["page_title"] = "Search"
        hits = [x | {"object_type": "product"} for x in ctx["_all"] if terms and terms.lower() in (x["title"] + " " + x["description"]).lower()] + \
               [a | {"object_type": "article"} for a in ctx["blog"]["articles"] if terms and terms.lower() in (a["title"] + " " + a["content"]).lower()]
        ctx["search"] = {"performed": bool(terms), "terms": terms, "results": hits, "results_count": len(hits)}
    elif path == "/blogs/journal": tpl = "blog"; ctx["page_title"] = "Journal"
    elif parts[0] == "blogs" and len(parts) == 3 and (a := next((x for x in ctx["blog"]["articles"] if x["handle"] == parts[2]), None)):
        tpl = "article"; ctx["article"] = a; ctx["page_title"] = a["title"]; arts = ctx["blog"]["articles"]; i = arts.index(a)
        ctx["blog"] = ctx["blog"] | {"previous_article": arts[i - 1] if i > 0 else None, "next_article": arts[i + 1] if i + 1 < len(arts) else None}
    elif path == "/password": tpl = "password"; ctx["shop"] = ctx["shop"] | {"password_message": ""}
    elif path == "/gift_card":
        body = _env().get_template("templates/gift_card.liquid").render(**ctx, gift_card={"balance": 5000, "code": "PREVIEWCODE0000", "enabled": True, "expired": False, "pass_url": None})
        return 200, "text/html; charset=utf-8", body.encode()
    elif path == "/account": tpl = "page"; ctx["page"] = {"title": "Account", "content": "<p>Customer accounts are Shopify’s own (sign-in by email code). They appear here on the live store.</p>"}
    else: tpl, code = "404", 404
    html = render(tpl, ctx)
    bar = (f'<div style="background:#f3e3bd;color:#5f4612;font:500 12px/1.4 -apple-system,system-ui,sans-serif;padding:7px 16px;text-align:center">{_banner(eds, cur)}</div>'
           "<script>window.WONDER_PREVIEW=1;fetch('/api/dev/events').then(r=>{if(r.ok){r.body&&r.body.cancel();const s=new EventSource('/api/dev/events');s.onmessage=()=>location.reload();s.onerror=()=>{s.close();setTimeout(()=>location.reload(),1500)}}}).catch(()=>{})</script>")
    html = re.sub(r"(<body[^>]*>)", lambda m: m.group(1) + bar, html, count=1)
    return code, "text/html; charset=utf-8", html.encode()


# ------------------------------------------------------------------ release plan (DRY): what publishing an approved edition to Shopify would do, and what is missing
def release_plan(eid, write=True):
    from . import storefront, hqapi
    e = next((x for x in catalog() if x["_id"] == eid), None)
    if not e: raise ValueError("unknown edition (only editions made by Wonder's director can be released)")
    ed = json.loads((EDITIONS / eid / "edition.json").read_text())
    links = json.loads((EDITIONS / eid / "storefront" / "links.json").read_text()) if (EDITIONS / eid / "storefront" / "links.json").exists() else {}
    integ = {i["name"]: i for i in hqapi.settings()["integrations"]}
    checks = [{"item": "Owner approved the edition", "ok": e["_approved"]},
              {"item": "Shopify connected and live writes authorised", "ok": bool(integ["Shopify"]["connected"] and integ["Shopify"]["authorised"])},
              {"item": "Wonder theme installed on the store (shopify/theme)", "ok": None, "note": "owner: upload the theme as an unpublished theme first"},
              {"item": "wonder_edition metaobject definition created", "ok": None, "note": "shopify/wonder_edition.definition.json"}]
    for p in (e["collection"]["value"] or {}).get("products", []):
        k = p["_key"]; src = next((x for x in ed.get("products", []) if x.get("key") == k), {})
        checks += [{"item": f"{p['title']}: owner approved the design", "ok": (p["_decision"] or {}).get("verdict") == "approve" and not (p["_decision"] or {}).get("stale")},
                   {"item": f"{p['title']}: created in Apliiq and linked (Apliiq owns variants and fulfilment)", "ok": bool(links.get(k))},
                   {"item": f"{p['title']}: retail price confirmed", "ok": p["price"] is not None and bool(links.get(k)), "note": "price from the proposal; confirm against Apliiq cost"},
                   {"item": f"{p['title']}: sizes and colours confirmed with the supplier", "ok": False, "note": "public-page data only"},
                   {"item": f"{p['title']}: print artwork ready and commercially cleared", "ok": bool(src.get("package_ready")) and "cleared" in str((src.get("artwork") or {}).get("status", "")).lower() and "not commercially" not in str((src.get("artwork") or {}).get("status", "")).lower()}]
    entry = {"type": "wonder_edition", "handle": e["system"]["handle"], "fields": {k: (v["value"]["src"] if isinstance(v.get("value"), dict) and "src" in v["value"] else
                                                                                  [i["src"] for i in v["value"]] if isinstance(v.get("value"), list) else
                                                                                  f"collection:{v['value']['handle']}" if k == "collection" and v.get("value") else v.get("value"))
                                                                              for k, v in e.items() if not k.startswith("_") and k not in ("system", "sample") and isinstance(v, dict)}}
    plan = {"edition": eid, "generated": time.strftime("%Y-%m-%d %H:%M"), "dry_run": True, "ready": False,
            "checks": checks, "metaobject_upsert": {"operation": "metaobjectUpsert", **entry, "files_to_upload_first": [x for x in [entry["fields"].get("hero")] + (entry["fields"].get("mosaic") or []) if x]},
            "shopify": storefront.shopify_payloads(eid, write=False),
            "rules": ["never productSet or delete variants: Apliiq owns them", "only products the owner linked are updated", "Wonder writes only the 'wonder' metafield namespace",
                      "the owner previews the unpublished theme before anything goes live"]}
    plan["ready"] = all(c["ok"] is True for c in checks if c["ok"] is not None)
    if write:
        d = EDITIONS / eid / "storefront" / "release"; d.mkdir(parents=True, exist_ok=True); (d / "plan.json").write_text(json.dumps(plan, indent=1, default=str))
    return plan


if __name__ == "__main__":
    import sys
    a = sys.argv[1:]
    if a[:1] == ["plan"]: print(json.dumps(release_plan(a[1]), indent=1, default=str)[:6000])
    elif a[:1] == ["render"]: c, t, b = preview(a[1] if len(a) > 1 else "/"); print(c, t, len(b))
    else: print(__doc__)

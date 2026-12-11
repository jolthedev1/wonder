"""Local storefront preview + Shopify payloads, both generated from the ONE edition manifest (nothing re-typed by hand).
 - build_site(id): editions/<id>/storefront/site/  home, edition page, collection, product pages (static, responsive). A design preview of what Shopify (Horizon) should present.
 - shopify_payloads(id): editions/<id>/storefront/shopify/*.json  Admin GraphQL inputs per knowledge/research/shopify-integration.md section 6. DRY: nothing is sent anywhere.
   Rules baked in: never productSet (it deletes omitted variants); only productUpdate on products the owner has LINKED (Apliiq owns variants and fulfilment);
   Wonder writes only its own namespace ('wonder') metafields; supplier facts that are unverified are omitted, never invented."""
import html, json, re, shutil
from pathlib import Path
from .reviewpack import safe_file, safe_name, ROOT, CONFIRM

e = lambda x: html.escape(str(x))
FONTS = ROOT / "brand" / "fonts"
CSS = """@font-face{font-family:PF;font-style:italic;font-weight:400 900;src:url(assets/fonts/playfair-italic.ttf)}
@font-face{font-family:LB;font-style:normal;src:url(assets/fonts/librebaskerville-italic.ttf)}
:root{--ivory:#fbefdf;--ink:#1e2c22;--mute:#6f6a5c;--line:#e4d9c3}*{box-sizing:border-box}body{margin:0;background:var(--ivory);color:#1b2420;font:17px/1.65 Georgia,serif}
a{color:inherit}.top{display:flex;align-items:center;justify-content:space-between;padding:16px 5vw;border-bottom:1px solid var(--line);position:sticky;top:0;background:var(--ivory);z-index:3}
.top img{height:34px}.top nav a{margin-left:22px;font:13px system-ui;letter-spacing:.1em;text-transform:uppercase;text-decoration:none;color:var(--mute)}
.hero{position:relative;min-height:78vh;background:#1e2c22 center/cover;color:#fbefdf;display:flex;align-items:flex-end}.hero .in{padding:6vw 5vw;max-width:760px;background:linear-gradient(0deg,rgba(0,0,0,.55),rgba(0,0,0,0))}
.k{font:12px system-ui;letter-spacing:.18em;text-transform:uppercase;opacity:.85}h1,h2,h3{font-family:PF,Georgia,serif;font-style:italic;font-weight:700;line-height:1.05}h1{font-size:clamp(40px,8vw,84px);margin:8px 0}
h2{font-size:clamp(28px,4vw,40px);margin:0 0 10px}.btn{display:inline-block;margin-top:16px;padding:12px 22px;background:#fbefdf;color:#1e2c22;text-decoration:none;font:13px system-ui;letter-spacing:.12em;text-transform:uppercase}
.btn.d{background:#1e2c22;color:#fbefdf}section{padding:64px 5vw;max-width:1200px;margin:0 auto}.lead{font-size:clamp(20px,2.4vw,26px);max-width:760px}
.g{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:22px}.card img{width:100%;aspect-ratio:1;object-fit:cover;background:#eadfc8}.card h3{font-size:22px;margin:10px 0 2px}.p{font:14px system-ui;color:var(--mute)}
.strip{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:14px}.strip img{width:100%;aspect-ratio:3/4;object-fit:cover}
.prod{display:grid;grid-template-columns:1.1fr 1fr;gap:5vw;align-items:start}@media(max-width:800px){.prod{grid-template-columns:1fr}}.prod img{width:100%}
table{border-collapse:collapse;width:100%;font:14px/1.5 system-ui}td{padding:6px 10px 6px 0;border-bottom:1px solid var(--line);vertical-align:top}
footer{padding:48px 5vw;border-top:1px solid var(--line);font:14px system-ui;color:var(--mute);text-align:center}.fx{background:#fff8ec;border-bottom:1px solid var(--line);padding:8px 5vw;font:13px system-ui;color:#8a5a00}"""


def _copy(edir, site, rel):
    r = safe_file(edir, rel) if rel else None
    if not r:
        return ""
    dst = site / "assets" / "media" / r.name
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(r, dst)
    return "assets/media/" + r.name


def _page(title, body, depth=0, banner=""):
    pre = "../" * depth
    return (f"<!DOCTYPE html><html lang=en><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>{e(title)}</title>"
            f"<style>{CSS.replace('url(assets/', 'url(' + pre + 'assets/')}</style></head><body>{banner}"
            f"<div class=top><a href='{pre}index.html'><img src='{pre}assets/wordmark.svg' alt='Wonder.'></a><nav><a href='{pre}edition.html'>The edition</a><a href='{pre}collection.html'>Shop</a></nav></div>{body}"
            f"<footer>Conventional products. Unconventional imagination.<br>Local design preview generated from the edition manifest. Not live.</footer></body></html>")


def build_site(eid):
    edir = ROOT / "editions" / eid
    ed = json.loads((edir / "edition.json").read_text())
    site = edir / "storefront" / "site"; site.mkdir(parents=True, exist_ok=True)
    (site / "assets" / "fonts").mkdir(parents=True, exist_ok=True)
    shutil.copy(ROOT / "brand" / "wordmark_primary.svg", site / "assets" / "wordmark.svg")
    for src, dst in (("playfairdisplay_PlayfairDisplay-Italic[wght].ttf", "playfair-italic.ttf"), ("librebaskerville_LibreBaskerville-Italic[wght].ttf", "librebaskerville-italic.ttf")):
        if (FONTS / src).exists(): shutil.copy(FONTS / src, site / "assets" / "fonts" / dst)
    banner = f"<div class=fx>{e(ed.get('status') or '')}</div>" if ed.get("status") else ""
    hero = _copy(edir, site, ((ed.get("hero") or [{}])[0]).get("file"))
    num = f"Edition No. {ed['number']:03d}" if isinstance(ed.get("number"), int) else "Edition"
    prods = [p for p in ed.get("products", []) if isinstance(p, dict)]
    cards, pages = [], []
    for p in prods:
        key = safe_name(p.get("key", "product"))
        img = _copy(edir, site, ((p.get("mockups") or [{}])[0]).get("file"))
        price = p.get("pricing", {}).get("retail")
        pr = f"${price:,.2f}" if isinstance(price, (int, float)) else "Price to be confirmed"
        cards.append(f"<a class=card href='products/{key}.html'><img src='{img}' alt='{e(p.get('name', ''))}'><h3>{e(p.get('name', ''))}</h3><div class=p>{pr}</div></a>")
        sup, dec = p.get("supplier", {}), p.get("decoration", {})
        rows = [("Garment", sup.get("garment")), ("Fabric", sup.get("fabric")), ("Colour", p.get("colorway")), ("Decoration", dec.get("method")), ("Sizes", sup.get("sizes"))]
        tbl = "".join(f"<tr><td>{k}</td><td>{e(v) if v else CONFIRM}</td></tr>" for k, v in rows)
        body = (f"<section><div class=prod><img src='../{img}' alt=''><div><div class=p>{e(ed.get('title', ''))}</div><h1 style='font-size:clamp(32px,5vw,52px)'>{e(p.get('name', ''))}</h1>"
                f"<p class=lead style='font-size:19px'>{e(p.get('rationale', ''))}</p><p class=p>{pr}</p><table>{tbl}</table><a class='btn d' href='#'>Add to bag (Shopify checkout)</a></div></div></section>")
        (site / "products").mkdir(exist_ok=True)
        (site / "products" / f"{key}.html").write_text(_page(p.get("name", "Product"), body, 1, banner))
    scenes = "".join(f"<img src='{_copy(edir, site, m.get('file'))}' alt=''>" for m in ed.get("media", []) if isinstance(m, dict) and m.get("type") != "video" and _copy(edir, site, m.get("file")))
    home = (f"<div class=hero style=\"background-image:url('{hero}')\"><div class=in><div class=k>{e(num)}</div><h1>{e(ed.get('title', ''))}</h1><div class=lead>{e(ed.get('tagline') or ed.get('premise', ''))}</div>"
            f"<a class=btn href='edition.html'>Read the edition</a></div></div><section><h2>The collection</h2><div class=g>{''.join(cards) or '<p class=p>Products to be announced.</p>'}</div></section>")
    (site / "index.html").write_text(_page(ed.get("title", "Wonder"), home, 0, banner))
    edition = (f"<section><div class=k>{e(num)}</div><h1 style='color:#1e2c22'>{e(ed.get('title', ''))}</h1><p class=lead>{e(ed.get('premise', ''))}</p><p>{e(ed.get('overview', ''))}</p>"
               f"<div class=strip>{scenes}</div></section><section><h2>Wear it</h2><div class=g>{''.join(cards)}</div></section>")
    (site / "edition.html").write_text(_page(ed.get("title", "Edition"), edition, 0, banner))
    (site / "collection.html").write_text(_page("Shop", f"<section><h2>{e(ed.get('title', ''))}</h2><div class=g>{''.join(cards)}</div></section>", 0, banner))
    return site


FORBIDDEN = ("productSet", "productVariantsBulkDelete", "productDelete", "productVariantDelete")


def shopify_payloads(eid, write=True):
    """Dry Admin GraphQL inputs derived from the manifest. Returns {name: payload}; products appear only if LINKED."""
    edir = ROOT / "editions" / eid
    ed = json.loads((edir / "edition.json").read_text())
    links = json.loads((edir / "storefront" / "links.json").read_text()) if (edir / "storefront" / "links.json").exists() else {}
    slug = f"edition-{ed['number']:03d}" if isinstance(ed.get("number"), int) else safe_name(eid)
    out = {"edition_metaobject": {"operation": "metaobjectUpsert", "handle": {"type": "wonder_edition", "handle": slug},
                                  "fields": [{"key": "title", "value": ed.get("title", "")}, {"key": "subtitle", "value": ed.get("tagline", "")}, {"key": "number", "value": str(ed.get("number", ""))},
                                             {"key": "intro", "value": ed.get("premise", "")}]},
           "collection": {"operation": "collectionCreate", "input": {"title": ed.get("title", ""), "handle": slug, "descriptionHtml": f"<p>{e(ed.get('overview', ''))}</p>"}}}
    for p in ed.get("products", []):
        if not isinstance(p, dict):
            continue
        key = safe_name(p.get("key", "product"))
        ref = links.get(key)
        if not ref:
            out[f"product_{key}"] = {"skipped": "not linked yet: create the product in Apliiq, then paste its Shopify URL/ID in Wonder HQ"}
            continue
        inp = {"id": ref.get("id") and f"gid://shopify/Product/{ref['id']}", "handle": ref.get("handle"), "title": p.get("name"), "descriptionHtml": f"<p>{e(p.get('rationale', ''))}</p>",
               "tags": ["wonder", slug], "metafields": [{"namespace": "wonder", "key": "product_id", "type": "single_line_text_field", "value": key},
                                                         {"namespace": "wonder", "key": "story", "type": "multi_line_text_field", "value": p.get("rationale", "")}]}
        # supplier-confirmed facts only
        for k, src in (("fabric", _g(p, "supplier", "fabric")),):
            if src: inp["metafields"].append({"namespace": "wonder", "key": k, "type": "single_line_text_field", "value": src})
        pr = _g(p, "pricing", "retail")
        out[f"product_{key}"] = {"operation": "productUpdate", "input": {k: v for k, v in inp.items() if v}, "price_note": f"retail {pr} applies via productVariantsBulkUpdate on EXISTING variants only" if pr else "price needs confirmation",
                                 "media_append": [m.get("file") for m in p.get("mockups", []) if isinstance(m, dict)]}
    for name, pl in out.items():
        assert not any(f in json.dumps(pl) for f in FORBIDDEN), f"{name}: forbidden operation"
    if write:
        d = edir / "storefront" / "shopify"; d.mkdir(parents=True, exist_ok=True)
        for name, pl in out.items():
            (d / f"{name}.json").write_text(json.dumps(pl, indent=1))
    return out


def _g(d, *ks):
    for k in ks:
        if not isinstance(d, dict) or not d.get(k):
            return None
        d = d[k]
    return d


M_DEFINITION = """mutation($definition: MetaobjectDefinitionCreateInput!){ metaobjectDefinitionCreate(definition:$definition){ metaobjectDefinition{ id type } userErrors{ field message } } }"""


def theme_files(eid, write=True):
    """Shopify-native edition presentation, generated from the manifest: a metaobject definition (wonder_edition), a Liquid section that renders the edition from the metaobject and the edition collection, and a page template. The owner
    (or a later authorised theme-write stage) adds these to the Horizon/Dawn theme; nothing here edits a theme. Pure files, no network."""
    edir = ROOT / "editions" / eid; ed = json.loads((edir / "edition.json").read_text()); out = {}
    out["metaobject_definition.json"] = json.dumps({"query": M_DEFINITION, "variables": {"definition": {"type": "wonder_edition", "name": "Wonder edition", "access": {"storefront": "PUBLIC_READ"}, "fieldDefinitions": [
        {"key": "title", "name": "Title", "type": "single_line_text_field"}, {"key": "number", "name": "Number", "type": "single_line_text_field"}, {"key": "intro", "name": "Intro", "type": "multi_line_text_field"},
        {"key": "hero", "name": "Hero image", "type": "file_reference"}]}}}, indent=1)
    out["sections/wonder-edition.liquid"] = """{%- comment -%} Generated by Wonder from the edition manifest. Add as a section; point 'edition' at the wonder_edition entry and 'collection' at the edition collection. {%- endcomment -%}
<section class="wonder-edition" style="background:#fbefdf;color:#1e2c22;padding:6vw 5vw">
  {%- assign e = section.settings.edition -%}
  {%- if e -%}<p style="font:12px system-ui;letter-spacing:.18em;text-transform:uppercase">Edition {{ e.number }}</p>
  <h1 style="font-family:'Playfair Display',Georgia,serif;font-style:italic;font-size:clamp(36px,6vw,72px);margin:.2em 0">{{ e.title }}</h1>
  <p style="max-width:44rem;font-size:1.25rem">{{ e.intro }}</p>{%- endif -%}
  <div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:22px;margin-top:3rem">
  {%- for p in section.settings.collection.products -%}<a href="{{ p.url }}" style="text-decoration:none;color:inherit"><img src="{{ p.featured_image | image_url: width: 600 }}" alt="{{ p.title | escape }}" style="width:100%"><h3>{{ p.title }}</h3><span>{{ p.price | money }}</span></a>{%- endfor -%}
  </div>
</section>
{% schema %}{"name":"Wonder edition","settings":[{"type":"metaobject","id":"edition","label":"Edition","metaobject_type":"wonder_edition"},{"type":"collection","id":"collection","label":"Edition collection"}],"presets":[{"name":"Wonder edition"}]}{% endschema %}
"""
    out["templates/page.wonder-edition.json"] = json.dumps({"sections": {"main": {"type": "wonder-edition", "settings": {}}}, "order": ["main"]}, indent=1)
    if write:
        d = edir / "storefront" / "theme"
        for name, body in out.items():
            f = d / name; f.parent.mkdir(parents=True, exist_ok=True); f.write_text(body)
    return list(out)


DEVICES = [("iPhone", 390, 844), ("iPad", 820, 1180), ("Laptop", 1440, 900)]


def device_previews(eid):
    """Device-sized storefront preview WITHOUT a store: a static responsive rendering of the generated edition section (same markup and CSS as the Liquid section, with the edition's real accepted images and prices) at phone,
    tablet and laptop widths side by side in one page (editions/<id>/storefront/devices.html). Indicative of layout, not of the owner's theme chrome."""
    import html
    edir = ROOT / "editions" / eid; ed = json.loads((edir / "edition.json").read_text()); e = lambda x: html.escape(str(x))
    prods = [p for p in ed.get("products", []) if p.get("mockup") or p.get("image")]
    cards = "".join(f"<a style='text-decoration:none;color:inherit'><img src='../{e(p.get('mockup') or p.get('image'))}' style='width:100%'><h3 style='margin:.4em 0 0'>{e(p.get('name', ''))}</h3><span>${e(p.get('retail_usd', ''))}</span></a>" for p in prods)
    hero = ed.get("hero") or {}; himg = hero.get("file") or hero.get("image") or ""
    page = (f"<!DOCTYPE html><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><body style='margin:0;background:#fbefdf;color:#1e2c22;font-family:Georgia,serif'>"
            f"<section style='padding:6vw 5vw'><p style='font:12px system-ui;letter-spacing:.18em;text-transform:uppercase'>Edition {e(ed.get('number', ''))}</p>"
            f"<h1 style='font-style:italic;font-size:clamp(34px,6vw,72px);margin:.2em 0'>{e(ed.get('title', ''))}</h1><p style='max-width:44rem;font-size:1.2rem'>{e(ed.get('tagline', ''))}</p>"
            + (f"<img src='../{e(himg)}' style='width:100%;margin:1rem 0'>" if himg else "") +
            f"<div style='display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:20px;margin-top:2rem'>{cards}</div></section>")
    d = edir / "storefront"; d.mkdir(parents=True, exist_ok=True); (d / "section_preview.html").write_text(page)
    frames = "".join(f"<figure style='margin:0'><figcaption style='font:13px system-ui;margin-bottom:6px'>{n} {w}px</figcaption><iframe src='section_preview.html' style='width:{w}px;height:{min(h, 900)}px;border:1px solid #cdbf9f;background:#fff'></iframe></figure>" for n, w, h in DEVICES)
    (d / "devices.html").write_text(f"<!DOCTYPE html><meta charset=utf-8><title>Storefront devices</title><body style='background:#eee;padding:20px;display:flex;gap:24px;align-items:flex-start;flex-wrap:wrap'>{frames}")
    return str(d / "devices.html")

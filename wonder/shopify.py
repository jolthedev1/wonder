"""Shopify Admin GraphQL client for Wonder's commercial layer. Principle (research/apliiq-integration.md, shopify-integration.md): Apliiq owns the physical product, variants and fulfilment link; Wonder owns presentation.
 - read scope (shopify_read): look up a product by id/handle, preflight a registration, read analytics later.
 - write scope (shopify_write): ONLY targeted updates on products the owner has LINKED: productUpdate (copy, tags, SEO, status, metafields), productVariantsBulkUpdate (price on EXISTING variants by id), media append,
   collection create/add, metaobject upsert, and file hosting (stagedUploadsCreate + fileCreate) which also yields the public https URLs Apliiq and Instagram need.
 - never: productSet, product/variant delete, variant create/replace, SKU edits, orders. Every mutation passes forbidden() before it is sent; dry-run is the default; apply() needs confirm=True AND the shopify_write authorisation.
Credentials (.env): SHOPIFY_SHOP (my-store.myshopify.com) and EITHER SHOPIFY_CLIENT_ID + SHOPIFY_CLIENT_SECRET (an app made in Shopify's Dev Dashboard,
the only kind Shopify allows since 2026: exchanged for a 24-hour access token with the client-credentials grant, cached in memory, renewed before it
expires and once on a 401) OR a legacy SHOPIFY_ADMIN_TOKEN (admin-created custom app from before 2026); optional SHOPIFY_API_VERSION. Request shapes follow the public Admin API docs and are verified on the first authorised read."""
import json, os, re, time, urllib.parse, uuid
from pathlib import Path
from . import commerce, integrations, llm, pricing

ROOT = Path(__file__).resolve().parent.parent
FORBIDDEN = ("productSet", "productVariantsBulkDelete", "productDelete", "productVariantDelete", "productVariantsBulkCreate", "orderCreate", "draftOrder", "inventoryAdjust")
API_VERSION = "2025-10"
SKU_RE = re.compile(r"^APQ-", re.I)

Q_PRODUCT = """query($id: ID!){ product(id:$id){ id title handle status descriptionHtml tags onlineStoreUrl variants(first:100){ nodes{ id sku price title } } media(first:50){ nodes{ id } } } }"""
Q_BY_HANDLE = """query($q: String!){ products(first:2, query:$q){ nodes{ id title handle status tags variants(first:100){ nodes{ id sku price title } } media(first:50){ nodes{ id } } } } }"""
M_UPDATE = """mutation($product: ProductUpdateInput!, $media: [CreateMediaInput!]){ productUpdate(product:$product, media:$media){ product{ id title status } userErrors{ field message } } }"""
M_PRICE = """mutation($productId: ID!, $variants: [ProductVariantsBulkInput!]!){ productVariantsBulkUpdate(productId:$productId, variants:$variants){ productVariants{ id price } userErrors{ field message } } }"""
M_COLLECTION = """mutation($input: CollectionInput!){ collectionCreate(input:$input){ collection{ id handle } userErrors{ field message } } }"""
M_COLL_ADD = """mutation($id: ID!, $productIds: [ID!]!){ collectionAddProductsV2(id:$id, productIds:$productIds){ job{ id } userErrors{ field message } } }"""
M_METAOBJECT = """mutation($handle: MetaobjectHandleInput!, $metaobject: MetaobjectUpsertInput!){ metaobjectUpsert(handle:$handle, metaobject:$metaobject){ metaobject{ id handle } userErrors{ field message } } }"""
M_STAGED = """mutation($input: [StagedUploadInput!]!){ stagedUploadsCreate(input:$input){ stagedTargets{ url resourceUrl parameters{ name value } } userErrors{ field message } } }"""
M_FILE = """mutation($files: [FileCreateInput!]!){ fileCreate(files:$files){ files{ id fileStatus } userErrors{ field message } } }"""
Q_FILE = """query($id: ID!){ node(id:$id){ ... on MediaImage{ id fileStatus image{ url } } } }"""


def forbidden(query):
    bad = [f for f in FORBIDDEN if f in query]
    if bad: raise integrations.NotAuthorised(f"forbidden Shopify operation: {bad}")


_TOKEN = {"value": None, "expires": 0.0, "shop": None}
RENEW_EARLY = 300         # seconds: renew a minted token five minutes before Shopify says it expires


def configured():
    """True when .env has a shop and a usable credential (either kind). Says nothing about authorisation."""
    return bool(os.environ.get("SHOPIFY_SHOP") and (os.environ.get("SHOPIFY_ADMIN_TOKEN") or (os.environ.get("SHOPIFY_CLIENT_ID") and os.environ.get("SHOPIFY_CLIENT_SECRET"))))


def _token(scope="shopify_read", fresh=False):
    """The Admin API access token: the legacy static token if set, else a client-credentials token minted from the Dev Dashboard app's ID and secret."""
    if os.environ.get("SHOPIFY_ADMIN_TOKEN"): return os.environ["SHOPIFY_ADMIN_TOKEN"]
    shop, cid, sec = os.environ.get("SHOPIFY_SHOP"), os.environ.get("SHOPIFY_CLIENT_ID"), os.environ.get("SHOPIFY_CLIENT_SECRET")
    if not (shop and cid and sec): raise integrations.NotAuthorised("SHOPIFY_SHOP and SHOPIFY_CLIENT_ID + SHOPIFY_CLIENT_SECRET (or a legacy SHOPIFY_ADMIN_TOKEN) are not set in .env")
    if not fresh and _TOKEN["value"] and _TOKEN["shop"] == shop and time.time() < _TOKEN["expires"] - RENEW_EARLY: return _TOKEN["value"]
    form = urllib.parse.urlencode({"grant_type": "client_credentials", "client_id": cid, "client_secret": sec}).encode()
    st, js = integrations.call(scope, "POST", f"https://{shop}/admin/oauth/access_token", headers={"Content-Type": "application/x-www-form-urlencoded", "Accept": "application/json"}, body=form)
    if st != 200 or not isinstance(js, dict) or not js.get("access_token"):
        raise RuntimeError(f"Shopify refused the app credentials ({st}): {integrations.scrub(str(js)[:200])}. Check the app is released and installed on {shop}.")
    integrations.remember_secret(js["access_token"])
    _TOKEN.update(value=js["access_token"], shop=shop, expires=time.time() + float(js.get("expires_in") or 86399), scope=js.get("scope", ""))
    return _TOKEN["value"]


def _endpoint(scope="shopify_read", fresh=False):
    shop = os.environ.get("SHOPIFY_SHOP")
    if not shop: raise integrations.NotAuthorised("SHOPIFY_SHOP is not set in .env")
    tok = "fixture-token" if llm.mock() else _token(scope, fresh)
    return f"https://{shop}/admin/api/{os.environ.get('SHOPIFY_API_VERSION', API_VERSION)}/graphql.json", {"X-Shopify-Access-Token": tok}


def gql(query, variables=None, write=False):
    forbidden(query)
    scope = "shopify_write" if write else "shopify_read"
    if not llm.mock() and not integrations.authorised(scope): raise integrations.NotAuthorised(f"integration '{scope}' is not authorised (authorized_integrations.json)")
    url, hdr = _endpoint(scope)
    st, js = integrations.call(scope, "POST", url, headers=hdr, body={"query": query, "variables": variables or {}}, write=write)
    if st == 401 and not os.environ.get("SHOPIFY_ADMIN_TOKEN") and not llm.mock():          # token revoked or expired early: mint once more, retry once
        url, hdr = _endpoint(scope, fresh=True)
        st, js = integrations.call(scope, "POST", url, headers=hdr, body={"query": query, "variables": variables or {}}, write=write)
    if st != 200 or not isinstance(js, dict): raise RuntimeError(f"Shopify {st}: {integrations.scrub(str(js)[:200])}")
    if js.get("errors"): raise RuntimeError("Shopify GraphQL errors: " + integrations.scrub(json.dumps(js["errors"])[:300]))
    return js["data"]


def _errs(d, key):
    ue = (d.get(key) or {}).get("userErrors") or []
    if ue: raise RuntimeError(f"Shopify {key} userErrors: {json.dumps(ue)[:300]}")


# ------------------------------------------------------------------ read: lookup and registration preflight
def product(ref):
    r = commerce.parse_ref(ref) if isinstance(ref, str) else ref
    if r.get("id"): p = gql(Q_PRODUCT, {"id": f"gid://shopify/Product/{r['id']}"})["product"]
    else:
        nodes = gql(Q_BY_HANDLE, {"q": f"handle:{r['handle']}"})["products"]["nodes"]; p = nodes[0] if len(nodes) == 1 else None
    return p


def preflight(p, expected_sizes=None):
    """Safety checks before Wonder is allowed to touch a product. Returns {'ok', 'blockers', 'warnings'}."""
    B, W = [], []
    if not p: return {"ok": False, "blockers": ["product not found (Wonder never creates products)"], "warnings": []}
    vs = (p.get("variants") or {}).get("nodes", [])
    if not vs: B.append("no variants")
    non = [v.get("sku") for v in vs if not SKU_RE.match(v.get("sku") or "")]
    if non: B.append(f"variants without an Apliiq SKU (APQ-...): {non[:3]}; not an Apliiq-fulfilled product")
    if expected_sizes and len(vs) < len(expected_sizes): W.append(f"{len(vs)} variants but {len(expected_sizes)} sizes expected")
    if (p.get("status") or "").upper() == "ACTIVE": W.append("product is ACTIVE (live): changes are customer-visible immediately")
    return {"ok": not B, "blockers": B, "warnings": W}


def register(edir, key, ref_text):
    """Owner pastes the Shopify product URL/ID: read it, preflight it, then record the link plus a snapshot. Refuses a product that fails preflight."""
    p = product(ref_text); pf = preflight(p)
    if not pf["ok"]: raise ValueError("; ".join(pf["blockers"]))
    ref = commerce.link(edir, key, ref_text)
    snap = Path(edir) / "storefront" / "snapshots"; snap.mkdir(parents=True, exist_ok=True); (snap / f"{key}_{int(time.time())}.json").write_text(json.dumps(p, indent=1))
    return {"ref": ref, "preflight": pf, "product": {"id": p["id"], "title": p["title"], "status": p["status"], "variants": len(p["variants"]["nodes"])}}


# ------------------------------------------------------------------ write: plan (dry) then apply
def plan(eid, media_urls=None):
    """Targeted operations derived from the manifest, in safe order. Each op: {name, query, variables, target}. Only LINKED products appear. media_urls: {local relpath: https url} (from host_file)."""
    edir = ROOT / "editions" / eid; ed = json.loads((edir / "edition.json").read_text())
    links = json.loads((edir / "storefront" / "links.json").read_text()) if (edir / "storefront" / "links.json").exists() else {}
    slug = f"edition-{ed['number']:03d}" if isinstance(ed.get("number"), int) else re.sub(r"[^a-z0-9-]+", "-", eid.lower())
    ops = [{"name": "edition_metaobject", "query": M_METAOBJECT, "variables": {"handle": {"type": "wonder_edition", "handle": slug}, "metaobject": {"fields": [{"key": "title", "value": ed.get("title", "")}, {"key": "number", "value": str(ed.get("number", ""))}, {"key": "intro", "value": ed.get("premise", "")}]}}, "target": "edition"},
           {"name": "collection", "query": M_COLLECTION, "variables": {"input": {"title": ed.get("title", ""), "handle": slug, "descriptionHtml": f"<p>{ed.get('overview', '')[:400]}</p>"}}, "target": "edition"}]
    for p in ed.get("products", []):
        key = p.get("key"); ref = links.get(key)
        if not ref: ops.append({"name": f"product_{key}", "skipped": "not linked: create the product in Apliiq, then register it in HQ", "target": key}); continue
        gid = f"gid://shopify/Product/{ref['id']}" if ref.get("id") else None
        if not gid: ops.append({"name": f"product_{key}", "skipped": "linked by handle only: register by URL/ID so the id is known", "target": key}); continue
        media = [{"originalSource": media_urls[m["file"]], "mediaContentType": "IMAGE", "alt": m.get("caption", "")[:200]} for m in p.get("mockups", []) if media_urls and m.get("file") in media_urls]
        ops.append({"name": f"update_{key}", "query": M_UPDATE, "variables": {"product": {"id": gid, "title": p.get("name"), "descriptionHtml": f"<p>{p.get('rationale', '')}</p>", "tags": ["wonder", slug],
                                                                                    "metafields": [{"namespace": "wonder", "key": "product_id", "type": "single_line_text_field", "value": key}, {"namespace": "wonder", "key": "story", "type": "multi_line_text_field", "value": p.get("rationale", "")}]}, "media": media or None}, "target": key})
        retail = (p.get("pricing") or {}).get("retail")
        if retail: ops.append({"name": f"price_{key}", "query": M_PRICE, "variables": {"productId": gid, "variants": "FILLED_FROM_EXISTING_VARIANTS"}, "retail": retail, "target": key, "floor": (p.get("pricing") or {}).get("floor_retail")})
    for o in ops:
        if o.get("query"): forbidden(o["query"])
    return ops


def apply(eid, ops, confirm=False):
    """Execute a plan. Dry-run (default) returns what would be sent. With confirm=True: snapshot each product, send each mutation, stop at the first error, log to editions/<id>/storefront/shopify_log.jsonl."""
    edir = ROOT / "editions" / eid
    if not confirm: return {"dry_run": True, "operations": [{k: v for k, v in o.items() if k != "query"} for o in ops]}
    log = edir / "storefront" / "shopify_log.jsonl"; log.parent.mkdir(parents=True, exist_ok=True); done = []
    links = json.loads((edir / "storefront" / "links.json").read_text()) if (edir / "storefront" / "links.json").exists() else {}
    snapped = set()
    for o in ops:
        if o.get("skipped"): done.append({"op": o["name"], "skipped": o["skipped"]}); continue
        v = o["variables"]
        if o["name"].startswith(("update_", "price_")) and o["target"] not in snapped:
            ref = links[o["target"]]; p = product(ref); pf = preflight(p)
            if not pf["ok"]: raise RuntimeError(f"{o['target']}: preflight failed: {pf['blockers']}")
            (edir / "storefront" / "snapshots").mkdir(exist_ok=True); (edir / "storefront" / "snapshots" / f"{o['target']}_{int(time.time())}_pre.json").write_text(json.dumps(p, indent=1)); snapped.add(o["target"]); o["_variants"] = p["variants"]["nodes"]
        if o["name"].startswith("price_"):
            if o.get("floor") and o["retail"] < o["floor"]: raise RuntimeError(f"{o['target']}: retail {o['retail']} is below the margin-floor price {o['floor']}")
            vs = o.get("_variants") or product(links[o["target"]])["variants"]["nodes"]
            v = {**v, "variants": [{"id": x["id"], "price": f"{o['retail']:.2f}"} for x in vs]}
        if o["name"].startswith("update_"): v = {**v, "media": v.get("media")}
        d = gql(o["query"], v, write=True); key = next(iter(d))
        _errs(d, key)
        row = {"ts": time.time(), "op": o["name"], "target": o["target"], "ok": True}; done.append(row)
        with open(log, "a") as f: f.write(json.dumps(row) + "\n")
    return {"dry_run": False, "done": done}


def host_file(path, alt=""):
    """Upload a local file to Shopify Files and return its public https CDN URL (needed by Apliiq's ImagePath and Instagram's image_url). Scope: shopify_write. Raises if the file is not ready after polling."""
    import mimetypes
    path = Path(path); mime = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    d = gql(M_STAGED, {"input": [{"filename": path.name, "mimeType": mime, "httpMethod": "POST", "resource": "IMAGE" if mime.startswith("image/") else "FILE"}]}, write=True); _errs(d, "stagedUploadsCreate")
    t = d["stagedUploadsCreate"]["stagedTargets"][0]
    boundary = uuid.uuid4().hex; parts = b""
    for prm in t["parameters"]: parts += f'--{boundary}\r\nContent-Disposition: form-data; name="{prm["name"]}"\r\n\r\n{prm["value"]}\r\n'.encode()
    parts += f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{path.name}"\r\nContent-Type: {mime}\r\n\r\n'.encode() + path.read_bytes() + f"\r\n--{boundary}--\r\n".encode()
    st, _ = integrations.call("shopify_write", "POST", t["url"], headers={"Content-Type": f"multipart/form-data; boundary={boundary}"}, body=parts, write=True, raw=True)
    if st not in (200, 201, 204): raise RuntimeError(f"staged upload failed: {st}")
    d = gql(M_FILE, {"files": [{"originalSource": t["resourceUrl"], "contentType": "IMAGE" if mime.startswith("image/") else "FILE", "alt": alt[:200]}]}, write=True); _errs(d, "fileCreate")
    fid = d["fileCreate"]["files"][0]["id"]
    for _ in range(20):
        n = gql(Q_FILE, {"id": fid})["node"] or {}
        if n.get("fileStatus") == "READY" and (n.get("image") or {}).get("url"): return n["image"]["url"]
        time.sleep(0 if integrations.TRANSPORT is None and os.environ.get("WONDER_MOCK") == "1" else 1.5)
    raise RuntimeError("Shopify file did not become READY in time")

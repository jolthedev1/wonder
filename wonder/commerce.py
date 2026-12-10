"""Product linking (LOCAL): the owner creates products in Apliiq (which creates the Shopify product), then pastes the Shopify product URL or id in
Wonder HQ. This module parses the reference and records the link; it never contacts Shopify or Apliiq. Registration against the live store is deferred
(see knowledge/research/shopify-integration.md: use productUpdate, never productSet, on Apliiq-linked products)."""
import json, re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def parse_ref(text):
    """Accepts an admin URL (.../products/123456789), a storefront URL (.../products/<handle>), a gid, or a bare numeric id."""
    t = text.strip()
    if m := re.search(r"gid://shopify/Product/(\d+)", t):
        return {"id": m.group(1)}
    if m := re.search(r"/products/(\d{6,})", t):
        return {"id": m.group(1)}
    if m := re.search(r"/products/([a-z0-9][a-z0-9\-]*)", t, re.I):
        return {"handle": m.group(1).lower()}
    if re.fullmatch(r"\d{6,}", t):
        return {"id": t}
    raise ValueError("not a recognisable Shopify product reference")


def link(edition_dir, product_key, ref_text):
    """Record that edition product `product_key` corresponds to a Shopify product. Refuses to link one Shopify product to two Wonder products."""
    ref = parse_ref(ref_text)
    f = Path(edition_dir) / "storefront" / "links.json"; f.parent.mkdir(parents=True, exist_ok=True)
    links = json.loads(f.read_text()) if f.exists() else {}
    for k, v in links.items():
        if k != product_key and v == ref:
            raise ValueError(f"already linked to {k}")
    links[product_key] = ref
    f.write_text(json.dumps(links, indent=1))
    return ref

"""Apparel range grid as a PROVOCATION (owner direction): shows the space of garment x silhouette x colourway x technique x placement x scale x content, exposes overlap and gaps in a proposed range.
The fashion director and critic may delete cells, merge them or break the grid whenever that makes a better garment; nothing here can reject a product."""
GARMENTS = ["tee", "hoodie", "crewneck", "cap"]
AXES = ["garment", "silhouette", "colourway", "technique", "placement", "scale", "content"]
OPTIONS = {"silhouette": ["classic", "boxy", "oversized", "cropped", "dad cap", "5-panel", "trucker"], "technique": ["embroidery", "screenprint", "dtg", "puff", "patch", "woven label", "all-over", "none (plain with detail)"],
           "placement": ["left chest", "centre chest", "back", "sleeve", "nape", "hem", "cap front", "cap side"], "scale": ["small", "medium", "oversized"], "content": ["image", "type-led", "insignia", "no image"]}


def cells(garment=None): return {"axes": AXES, "options": OPTIONS, "garments": [garment] if garment else GARMENTS}


def overlap_report(products, threshold=2):
    """products: [{id, garment, silhouette, colourway, technique, placement, scale, content}]. Pairs sharing more than `threshold` attributes (excluding garment) and missing roles."""
    pairs = []
    for i in range(len(products)):
        for j in range(i + 1, len(products)):
            same = [a for a in AXES[1:] if products[i].get(a) and products[i].get(a) == products[j].get(a)]
            if len(same) > threshold: pairs.append({"a": products[i].get("id", i), "b": products[j].get("id", j), "shared": same})
    contents = {p.get("content") for p in products}; techs = {p.get("technique") for p in products}
    gaps = []
    if not contents & {"type-led", "insignia", "no image"}: gaps.append("every product is image-led: consider a type-led, insignia or no-image garment")
    if len(techs) < min(3, len(products)): gaps.append("few decoration techniques: range may feel formulaic")
    if len({p.get("garment") for p in products}) < len(products): gaps.append("repeated garment type")
    return {"overlapping": pairs, "gaps": gaps, "advisory": True}

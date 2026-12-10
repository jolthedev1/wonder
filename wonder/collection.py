"""Free deterministic diversity check for an apparel capsule (research: knowledge/research/apparel-methodology.md 8.5).
The apparel director fills closed-vocabulary attributes per product; this code COUNTS. It flags sameness (it informs, never rejects) so the director
revises the SET, not one piece. Fashion-first rule: collections are designed as a set, not per hero image."""
ATTRS = ["garment_type", "silhouette", "fabric_class", "colour_family", "graphic_lane", "scale", "placement", "decoration", "role"]
VOCAB = {
    "garment_type": {"dad cap", "trucker", "snapback", "beanie", "bucket", "tee", "crew", "hoodie", "zip hoodie"},
    "silhouette": {"classic", "boxy", "oversized", "cropped", "structured", "relaxed"},
    "fabric_class": {"washed twill", "mesh", "knit", "jersey", "fleece", "loopback terry", "garment-dyed"},
    "colour_family": {"neutral light", "neutral dark", "warm", "cool", "saturated"},
    "graphic_lane": {"typographic", "crest", "miniature", "repeat", "label-detail", "tonal", "artefact", "vintage-vocabulary"},
    "scale": {"micro", "small", "medium", "large", "all-over"},
    "placement": {"chest-left", "chest-centre", "centre-front", "back", "sleeve", "hem", "neck", "hat-front", "hat-side", "hat-back"},
    "decoration": {"embroidery", "screen print", "woven label", "patch", "dtg", "sublimation", "transfer"},
    "role": {"hero", "staple", "quiet", "risk", "bridge"},
}


def check(products):
    """products: list of dicts with ATTRS. Returns {'flags': [...], 'unknown': [...]} (empty flags = healthy set)."""
    flags, unknown, n = [], [], len(products)
    for p in products:
        for a in ATTRS:
            if str(p.get(a, "")).lower() not in {v.lower() for v in VOCAB[a]}:
                unknown.append(f"{p.get('name', '?')}: {a}='{p.get(a)}' not in closed list")
    for i in range(n):
        for j in range(i + 1, n):
            same = [a for a in ATTRS if a != "role" and p_eq(products[i], products[j], a)]
            if len(same) >= 5:
                flags.append(f"{products[i].get('name')} and {products[j].get('name')} share {len(same)} attributes ({', '.join(same)})")
    if n >= 3:
        for a in ATTRS:
            vals = [str(p.get(a, "")).lower() for p in products]
            top = max(set(vals), key=vals.count)
            if a != "role" and n >= 4 and vals.count(top) > max(2, 0.4 * n):
                flags.append(f"{vals.count(top)} of {n} products share {a}='{top}'")
        need = {"graphic_lane": 4, "garment_type": 3, "scale": 3, "placement": 3, "decoration": 2, "colour_family": 3}
        for a, k in need.items():
            if n >= k + 1 and len({str(p.get(a, "")).lower() for p in products}) < k:
                flags.append(f"only {len({str(p.get(a, '')).lower() for p in products})} distinct {a} values (want at least {k})")
    roles = [str(p.get("role", "")).lower() for p in products]
    if n >= 4 and "hero" not in roles: flags.append("no hero piece")
    if n >= 4 and "quiet" not in roles: flags.append("no quiet piece")
    return {"flags": flags, "unknown": unknown}


def p_eq(a, b, attr):
    return str(a.get(attr, "")).lower() == str(b.get(attr, "")).lower() and str(a.get(attr, "")) != ""

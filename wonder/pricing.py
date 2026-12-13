"""Cost, price and margin. Nothing is invented: every figure is tagged 'confirmed' (from the Apliiq API or the owner), 'assumed' (a labelled planning default in knowledge/catalog/pricing_inputs.json) or missing.
Owner supplies pricing_inputs.json after reading Apliiq's base-cost step: {"decoration": {"embroidery": {"base_usd": x, "per_1000_stitches_over_15000": 0.40}, "dtg": {"base_usd": ...}},
"shipping_to_customer_usd": ..., "payment_fee_pct": 2.9, "payment_fee_fixed_usd": 0.30, "target_margin_pct": 50, "floor_margin_pct": 35}. The retail price itself is a creative/commercial proposal (the art director's, with a
rationale); code computes what it means and flags it."""
import json
from pathlib import Path

INPUTS = Path(__file__).resolve().parent.parent / "knowledge" / "catalog" / "pricing_inputs.json"
DEFAULTS = {"payment_fee_pct": 2.9, "payment_fee_fixed_usd": 0.30, "floor_margin_pct": 35, "target_margin_pct": 50}      # Shopify card fee: assumed, check the plan


def inputs():
    try: d = json.loads(INPUTS.read_text())
    except (OSError, ValueError): d = {}
    return d


def _fee_basis(d, key):
    return ("confirmed" if key in d else "assumed"), d.get(key, DEFAULTS.get(key))


def cost(blank, technique, *, stitches=None):
    """Unit cost build-up. Returns {'total': float|None, 'lines': [...], 'missing': [...], 'basis': ...}."""
    d = inputs(); lines, missing = [], []
    bp = (blank or {}).get("price_usd")
    if bp: lines.append({"item": "blank", "usd": float(bp), "basis": "confirmed" if blank.get("source") == "api" else "public-page"})
    else: missing.append("blank price")
    dec = (d.get("decoration") or {}).get(technique)
    if dec and dec.get("base_usd") is not None:
        usd = float(dec["base_usd"])
        if technique == "embroidery" and stitches and stitches > 15000: usd += (stitches - 15000) / 1000 * float(dec.get("per_1000_stitches_over_15000", 0.40))
        lines.append({"item": f"{technique} decoration", "usd": round(usd, 2), "basis": "confirmed (owner-supplied)"})
    else: missing.append(f"{technique} decoration price")
    sh = d.get("shipping_to_customer_usd")
    if sh is not None: lines.append({"item": "shipping to customer", "usd": float(sh), "basis": "confirmed (owner-supplied)"})
    else: missing.append("shipping")
    total = round(sum(l["usd"] for l in lines), 2) if not missing else None
    return {"total": total, "lines": lines, "missing": missing}


def margin(retail, c):
    """Contribution margin after payment fees. None when cost or retail is unknown."""
    d = inputs()
    if retail is None or c.get("total") is None: return {"margin_usd": None, "margin_pct": None, "reason": "cost or retail unknown: " + ", ".join(c.get("missing", []) or ["retail price"])}
    pct = d.get("payment_fee_pct", DEFAULTS["payment_fee_pct"]); fix = d.get("payment_fee_fixed_usd", DEFAULTS["payment_fee_fixed_usd"])
    fees = round(retail * pct / 100 + fix, 2); m = round(retail - c["total"] - fees, 2)
    fl = d.get("floor_margin_pct", DEFAULTS["floor_margin_pct"]); mp = round(100 * m / retail, 1)
    return {"retail": retail, "cost": c["total"], "fees_usd": fees, "fees_basis": _fee_basis(d, "payment_fee_pct")[0], "margin_usd": m, "margin_pct": mp, "below_floor": mp < fl, "floor_pct": fl}


def band(c):
    """Lowest retail that reaches the owner's floor and target margins: a reference for the art director's price, not a price."""
    d = inputs()
    if c.get("total") is None: return None
    pct = d.get("payment_fee_pct", DEFAULTS["payment_fee_pct"]) / 100; fix = d.get("payment_fee_fixed_usd", DEFAULTS["payment_fee_fixed_usd"])
    f = lambda tm: round((c["total"] + fix) / (1 - pct - tm / 100), 2)
    return {"floor_retail": f(d.get("floor_margin_pct", DEFAULTS["floor_margin_pct"])), "target_retail": f(d.get("target_margin_pct", DEFAULTS["target_margin_pct"]))}


# ------------------------------------------------------------------ the owner's pricing policy (HQ > Settings > Pricing): fully burdened, adjustable
POLICY = Path(__file__).resolve().parent.parent / "state" / "pricing.json"
POLICY_DEFAULTS = {
    "target_margin_pct": 62,          # gross margin on unit cost: retail = cost / (1 - target)
    "floor_margin_pct": 50,           # below this the price is flagged
    "ad_pool_pct": 10,                # of each sale, set aside for ads / end-of-day sales budget
    "returns_pct": 4,                 # returns and misprints allowance, of each sale
    "payment_fee_pct": 2.9, "payment_fee_fixed_usd": 0.30,      # card processing (assumed until the Shopify plan is confirmed)
    "price_ending": 8,                # retail rounds UP to a whole dollar ending in this digit (8 -> $58, $118); null = whole dollars
    "planning": {"decoration_usd": {}, "fulfilment_usd": None},  # the owner's planning figures until Apliiq's price sheet is in (labelled, never presented as supplier facts)
}


def policy():
    try: d = json.loads(POLICY.read_text())
    except (OSError, ValueError): d = {}
    out = {**POLICY_DEFAULTS, **{k: v for k, v in d.items() if k in POLICY_DEFAULTS}}
    out["planning"] = {**POLICY_DEFAULTS["planning"], **(d.get("planning") or {})}
    return out


def set_policy(**kw):
    p = policy()
    for k in ("target_margin_pct", "floor_margin_pct", "ad_pool_pct", "returns_pct", "payment_fee_pct", "payment_fee_fixed_usd"):
        if kw.get(k) is not None:
            v = float(kw[k])
            if not 0 <= v <= (95 if k.endswith("pct") else 10): raise ValueError(f"{k} out of range")
            p[k] = v
    if "price_ending" in kw: p["price_ending"] = None if kw["price_ending"] in (None, "") else int(kw["price_ending"]) % 10
    if isinstance(kw.get("planning"), dict):
        pl = kw["planning"]
        if isinstance(pl.get("decoration_usd"), dict): p["planning"]["decoration_usd"] = {str(t): float(v) for t, v in pl["decoration_usd"].items() if v not in (None, "") and 0 <= float(v) < 200}
        if "fulfilment_usd" in pl: p["planning"]["fulfilment_usd"] = None if pl["fulfilment_usd"] in (None, "") else float(pl["fulfilment_usd"])
    if p["target_margin_pct"] + p["ad_pool_pct"] + p["returns_pct"] + p["payment_fee_pct"] >= 95: raise ValueError("those percentages leave nothing to cover the cost")
    POLICY.parent.mkdir(exist_ok=True); POLICY.write_text(json.dumps(p, indent=1)); return p


def _round_up(x, ending):
    import math
    if ending is None: return float(math.ceil(x))
    n = math.ceil(x); return float(n + ((ending - n) % 10))


def quote(blank, technique, *, garment=None, retail=None):
    """Fully burdened unit economics for one SKU under the owner's policy. Every line says where its number comes from; a missing input means no price."""
    P = policy(); d = inputs(); lines, missing = [], []
    bp = (blank or {}).get("price_usd")
    if bp: lines.append({"item": "blank", "usd": round(float(bp), 2), "basis": "Apliiq API" if (blank or {}).get("source") == "api" else "public page (unconfirmed)"})
    else: missing.append("blank price")
    dec = ((d.get("decoration") or {}).get(technique) or {}).get("base_usd")
    if dec is not None: lines.append({"item": f"{technique} decoration", "usd": float(dec), "basis": "owner-supplied supplier price"})
    elif P["planning"]["decoration_usd"].get(technique) is not None: lines.append({"item": f"{technique} decoration", "usd": float(P["planning"]["decoration_usd"][technique]), "basis": "owner's planning figure (needs confirmation)"})
    else: missing.append(f"{technique} decoration cost")
    sh = d.get("shipping_to_customer_usd")
    if sh is not None: lines.append({"item": "fulfilment and shipping", "usd": float(sh), "basis": "owner-supplied supplier price"})
    elif P["planning"]["fulfilment_usd"] is not None: lines.append({"item": "fulfilment and shipping", "usd": float(P["planning"]["fulfilment_usd"]), "basis": "owner's planning figure (needs confirmation)"})
    else: missing.append("fulfilment and shipping cost")
    if missing: return {"ok": False, "lines": lines, "missing": missing, "policy": P, "note": "no price until every cost is known: add planning figures in Settings > Pricing, or the supplier's price sheet"}
    c = round(sum(l["usd"] for l in lines), 2)
    suggested = _round_up(c / (1 - P["target_margin_pct"] / 100), P["price_ending"])
    r = float(retail) if retail else suggested
    fees = round(r * P["payment_fee_pct"] / 100 + P["payment_fee_fixed_usd"], 2); ret = round(r * P["returns_pct"] / 100, 2); ads = round(r * P["ad_pool_pct"] / 100, 2)
    gross = round(r - c, 2); contrib = round(r - c - fees - ret - ads, 2)
    return {"ok": True, "lines": lines, "unit_cost": c, "suggested_retail": suggested, "retail": r, "gross_margin_pct": round(100 * gross / r, 1),
            "fees_usd": fees, "returns_usd": ret, "ad_pool_usd": ads, "contribution_usd": contrib, "contribution_pct": round(100 * contrib / r, 1),
            "fully_burdened_usd": round(c + fees + ret, 2), "below_floor": 100 * gross / r < P["floor_margin_pct"], "garment": garment, "policy": P}

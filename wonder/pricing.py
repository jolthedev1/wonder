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

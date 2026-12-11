"""Exact garment selection and supplier-rule checking. The catalogue is the union of (a) the live Apliiq API import (authoritative once the owner connects) and (b) the 42 blanks recorded from public pages
(many fields null = 'needs confirmation'). The art director CHOOSES a blank by name/style from this catalogue; code only checks that the choice is real, offers the decoration services it lists, and that the artwork obeys the
supplier's published rules. Nothing here picks a garment or judges taste. Generic rules come from Apliiq's help-centre pages (knowledge/catalog/apliiq_artwork_specs.md) and are flagged source='help-center' until a product's
own DesignBox arrives from the API."""
import json, re
from pathlib import Path
from . import apliiq

ROOT = Path(__file__).resolve().parent.parent
STATIC = ROOT / "knowledge" / "catalog" / "apliiq_blanks.json"
CONFIRM = "needs confirmation"
KIND = {"tee": ("tee", "t shirt", "t-shirt", "crew"), "hoodie": ("hoodie", "hoody"), "crewneck": ("crewneck", "crew neck", "sweatshirt"), "cap": ("hat", "cap", "snapback", "trucker"), "beanie": ("beanie",), "bucket": ("bucket",)}
SERVICE = {"embroidery": ("embroidery",), "screenprint": ("screen print", "print", "screenprint"), "dtg": ("digital print", "dtg", "dtgprint", "print"), "patch": ("patches", "patch", "applique"), "label": ("woven label", "private label")}
# generic limits from Apliiq help-centre articles (inches); per-product DesignBox overrides when the API supplies it
GENERIC = {"embroidery": {"w": 4.0, "h": 4.0, "max_colors": 5, "min_text_in": 0.25, "rec_text_in": 0.5, "min_stitch_mm": 2, "hat_w": 4.0, "hat_h": 2.0},
           "screenprint": {"w": 13.5, "h": 15.5, "max_colors": 6},
           "dtg": {"w": 13.5, "h": 15.5, "max_colors": None, "min_dpi": 150, "rec_dpi": 300},
           "patch": {"min_detail_mm": 2}, "label": {"max_sq_in": 4.0, "max_colors": 5, "min_detail_mm": 1, "min_text_pt": 9}}
DROPSHIP_EXCLUDED = ("screenprint",)       # Apliiq: screen-printed products cannot be dropshipped to Shopify


def _is(row, kind): return any(k in (row.get("apliiq_name") or row.get("name") or "").lower() for k in KIND.get(kind, (kind,)))


def catalogue():
    rows = []
    for r in apliiq.live_catalogue():
        rows.append({"source": "api", "name": r["name"], "style": r["style_code"], "manufacturer": None, "apliiq_id": r["apliiq_id"], "colors": [c["name"] for c in r["colors"]], "color_ids": {c["name"]: c["id"] for c in r["colors"]},
                     "sizes": [s["name"] for s in r["sizes"]], "services": [s["service"] for s in r["services"] if s["service"]], "locations": r["locations"], "price_usd": r["price_usd"], "confirmed": True})
    have = {r["name"].lower() for r in rows}
    for r in json.loads(STATIC.read_text()):
        if r["apliiq_name"].lower() in have: continue
        rows.append({"source": "public-page", "name": r["apliiq_name"], "style": r.get("style_number"), "manufacturer": r.get("manufacturer"), "apliiq_id": None, "colors": r.get("colors"), "color_ids": {}, "sizes": r.get("sizes"),
                     "services": r.get("decoration_methods"), "locations": [], "price_usd": r.get("starting_price_usd"), "category": r.get("category"), "fabric": r.get("fabric"), "weight": r.get("weight"), "confirmed": False})
    return rows


def menu(kinds=None, limit=60):
    """Compact catalogue for the art director's prompt: name | style | manufacturer | services | confirmed?"""
    out = []
    for r in catalogue():
        if kinds and not any(_is(r, k) for k in kinds): continue
        out.append(f"{r['name']} | style {r.get('style') or CONFIRM} | {r.get('manufacturer') or CONFIRM} | {', '.join(r.get('services') or []) or CONFIRM}" + ("" if r["confirmed"] else " | public-page data"))
    return out[:limit]


def resolve(choice):
    """choice: a blank name or style code the art director wrote. Returns the catalogue row, or None (then the product is flagged 'blank not found: choose from the catalogue')."""
    c = str(choice or "").lower().strip()
    if not c: return None
    rows = catalogue()
    for r in rows:
        if c == (r["name"] or "").lower() or c == str(r.get("style") or "").lower(): return r
    cand = [r for r in rows if c in (r["name"] or "").lower() or (r["name"] or "").lower() in c]
    return cand[0] if len(cand) == 1 else None


def service_for(blank, technique):
    names = [s.lower() for s in (blank.get("services") or [])]
    want = SERVICE.get(technique, (technique,))
    return next((s for s in blank.get("services") or [] if any(w in s.lower() for w in want)), None) if names else None


def print_area_in(blank, technique, placement=""):
    """(w, h, source). Per-product DesignBox when known (units unverified until the first API read), else the generic help-centre limit, else None."""
    g = GENERIC.get(technique) or {}
    cap = _is(blank, "cap") or _is(blank, "beanie")
    if technique == "embroidery" and cap: return g["hat_w"], g["hat_h"], "help-center (hats and beanies about 4 x 2 in)"
    if g.get("w"): return g["w"], g["h"], "help-center (generic maximum; sleeves, youth and ladies may be smaller)"
    return None, None, CONFIRM


def check(blank, technique, *, colour=None, n_colors=None, text_height_in=None, placement="", effective_dpi=None, commercial=True):
    """Supplier-rule issues for a product decision. Returns {'blockers': [...], 'warnings': [...], 'needs_confirmation': [...]}; nothing is silently fixed."""
    B, W, N = [], [], []
    if not blank: return {"blockers": ["blank not found in the catalogue: choose an exact blank by name or style code"], "warnings": [], "needs_confirmation": []}
    svc = service_for(blank, technique)
    if technique in DROPSHIP_EXCLUDED: B.append("screen-printed products cannot be dropshipped through Apliiq to Shopify; use embroidery, DTG/digital print, patch or label")
    if not svc: (N if not blank.get("services") else B).append(f"decoration service '{technique}' not listed for this blank" if blank.get("services") else "decoration services for this blank: " + CONFIRM)
    cols = blank.get("colors")
    if colour and cols and colour not in cols and not any(colour.lower() in c.lower() for c in cols): B.append(f"colour '{colour}' is not offered on this blank")
    if colour and not cols: N.append("available colours: " + CONFIRM)
    g = GENERIC.get(technique) or {}
    if n_colors and g.get("max_colors") and n_colors > g["max_colors"]: B.append(f"{n_colors} colours exceeds the {g['max_colors']}-colour limit for {technique}")
    if technique == "embroidery" and text_height_in is not None:
        if text_height_in < g["min_text_in"]: B.append(f"text height {text_height_in:.2f} in is below the 1/4 in embroidery minimum")
        elif text_height_in < g["rec_text_in"]: W.append(f"text height {text_height_in:.2f} in is acceptable but below the recommended 1/2 in")
    if effective_dpi is not None and technique in ("dtg", "screenprint"):
        if effective_dpi < 150: B.append(f"effective resolution {effective_dpi:.0f} dpi is below Apliiq's 150 dpi minimum")
        elif effective_dpi < 300: W.append(f"effective resolution {effective_dpi:.0f} dpi (300 recommended)")
    if not blank.get("confirmed"): N.append("blank data comes from public web pages, not the Apliiq API: verify colours, sizes, print area and price after connecting")
    if commercial: N.append("artwork clearance: generated art is experimental until the owner clears it for commercial use")
    return {"blockers": B, "warnings": W, "needs_confirmation": N}

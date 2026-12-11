"""Per-product manufacturing package. Everything here is DETERMINISTIC and supplier-rule aware; nothing is invented: unknown supplier facts are 'needs confirmation'.
Inputs: the product's mockup asset (its brief carries the art director's choices: blank, colour, placement, technique, size, retail) and its plate asset. Output folder editions/<id>/manufacturing/<key>/:
  artwork_<placement>.png   transparent, EXACT print size at 300 dpi (resolution-independent route for flat art: traced to vector and re-rasterised at size)
  artwork_<placement>.svg   true vector (flat-colour art, type, insignia; DTG photographic art gets no SVG, by design)
  mockup_944x1440.png / mockup_3000x3000.png   indicative flat-lay in Apliiq's documented mockup sizes (supplier mockups replace them after connection)
  onbody.jpg                when an on-body visualisation exists (labelled composite, not a supplier render)
  package.json + README.txt exact blank, colour, decoration service, placement, print size, <=6 hex colours, preflight results, pricing build-up, Apliiq payload (dry), owner steps
  <key>_package.zip"""
import hashlib, json, zipfile
from pathlib import Path
import numpy as np
from PIL import Image
from . import apliiq, garments, pricing
from .tools import artwork, technique, vectorize

CONFIRM = "needs confirmation"


def _palette(path, n=6):
    im = Image.open(path).convert("RGBA"); a = np.asarray(im)
    vis = Image.fromarray(a[a[..., 3] > 127][:, :3].reshape(-1, 1, 3)) if (a[..., 3] > 127).any() else None
    if vis is None: return []
    q = vis.quantize(colors=n, method=Image.MEDIANCUT).convert("RGB"); cols = {}
    for px in q.getdata(): cols[px] = cols.get(px, 0) + 1
    tot = sum(cols.values()); return ["#%02x%02x%02x" % c for c, k in sorted(cols.items(), key=lambda kv: -kv[1]) if k / tot > .01][:n]


def _pad(im, size, bg=(255, 255, 255, 255)):
    im = im.convert("RGBA"); r = min(size[0] / im.width, size[1] / im.height); im2 = im.resize((round(im.width * r), round(im.height * r)), Image.LANCZOS)
    c = Image.new("RGBA", size, bg); c.alpha_composite(im2, ((size[0] - im2.width) // 2, (size[1] - im2.height) // 2)); return c.convert("RGB")


def _sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()[:16]


def package(edir, key, mockup_brief, plate_path, mockup_path, plate_meta=None, onbody_path=None, art_status="conceptual: experimental generated art, not commercially cleared"):
    edir = Path(edir); out = edir / "manufacturing" / key; out.mkdir(parents=True, exist_ok=True); b = mockup_brief; meta = plate_meta or {}
    tech = b.get("technique") or "dtg"; blank = garments.resolve(b.get("blank")); place = b.get("placement") or "chest"
    aw, ah, asrc = garments.print_area_in(blank or {}, tech, place) if blank else (None, None, CONFIRM)
    want = float(b.get("print_width_in") or (aw or 10.0))
    if aw: want = min(want, aw)
    src = Image.open(plate_path).convert("RGBA"); ratio = src.height / src.width; w_in, h_in = want, want * ratio
    if ah and h_in > ah: h_in = ah; w_in = ah / ratio
    eff_dpi = src.width / w_in; vector_route = tech in ("embroidery", "patch", "label", "screenprint") or bool(meta.get("flat_art")) or bool(meta.get("typeset"))
    files, notes = {}, []
    pal = list(meta.get("colors") or []) or _palette(plate_path, 6 if tech != "embroidery" else 5)
    svg = None
    if vector_route or tech == "dtg" and meta.get("flat_art"):
        svg = out / f"artwork_{place}.svg"; st = vectorize.to_svg_transparent(plate_path, svg, colors=max(2, min(6, len(pal) or 6)))
        png_px = (round(w_in * 300), round(h_in * 300)); r = vectorize.rasterize(svg, png_px[0]) if False else None
        import resvg_py
        data = bytes(resvg_py.svg_to_bytes(svg_path=str(svg), width=png_px[0], background=None)); (out / f"artwork_{place}.png").write_bytes(data)
        im = Image.open(out / f"artwork_{place}.png").convert("RGBA"); im.save(out / f"artwork_{place}.png", dpi=(300, 300)); files["svg"] = svg.name; svg_stats = st
        eff_dpi = 300.0; notes.append("flat art traced to vector and re-rasterised at exact print size: resolution-independent")
    else:
        r = artwork.export_print(plate_path, out / f"artwork_{place}.png", w_in, h_in, 300); svg_stats = None
        notes.append(f"photographic/continuous-tone art upscaled from {src.width}px: effective {eff_dpi:.0f} dpi at {w_in:.1f} in" + ("; a real upscaler is needed" if eff_dpi < 200 else ""))
    files["png"] = f"artwork_{place}.png"
    tr = artwork.check_transparency(out / files["png"]); sp = technique.report(str(out / files["png"]), tech, w_in) if tech in technique.LIMITS else {"flags": []}
    chk = garments.check(blank, tech, colour=b.get("colour_name"), n_colors=len(pal) or None, text_height_in=meta.get("min_cap_height_in"), placement=place, effective_dpi=None if vector_route else eff_dpi)
    if not tr["ok"]: chk["blockers"].append(f"artwork is not a clean transparent cutout ({tr})")
    chk["warnings"] += list(sp.get("flags", []))
    mock = Image.open(mockup_path) if mockup_path and Path(mockup_path).exists() else None
    if mock is not None:
        _pad(mock, (944, 1440)).save(out / "mockup_944x1440.png"); _pad(mock, (3000, 3000)).save(out / "mockup_3000x3000.png"); files["mockups"] = ["mockup_944x1440.png", "mockup_3000x3000.png"]
    if onbody_path and Path(onbody_path).exists(): Image.open(onbody_path).convert("RGB").save(out / "onbody.jpg", quality=92); files["onbody"] = "onbody.jpg"
    c = pricing.cost(blank, tech, stitches=meta.get("stitches")); retail = b.get("retail_usd"); m = pricing.margin(retail, c)
    svc = garments.service_for(blank or {}, tech)
    payload = None
    if blank and blank.get("apliiq_id"):
        payload = {"note": "dry payload: artwork must first be hosted at an https URL and uploaded; ids are filled by the Apliiq responses", "design": apliiq.design_payload(
            {"apliiq_id": blank["apliiq_id"], "style_code": blank["style"]}, (blank.get("color_ids") or {}).get(b.get("colour_name"), "COLOR_ID_" + CONFIRM.upper().replace(" ", "_")),
            [{"id": "LOCATION_ID_NEEDS_CONFIRMATION", "artworks": [{"id": "ARTWORK_ID_FROM_UPLOAD", "service": svc or tech, "colors": pal[:6], "note": "production note"}]}], name=b.get("name", key))}
    pkg = {"product": b.get("name", key), "key": key, "garment_type": b.get("garment"), "blank": {"name": blank["name"] if blank else None, "style_number": blank.get("style") if blank else CONFIRM, "manufacturer": (blank or {}).get("manufacturer") or CONFIRM,
                                                                                                  "apliiq_id": (blank or {}).get("apliiq_id") or CONFIRM, "data_source": (blank or {}).get("source", CONFIRM), "fabric": (blank or {}).get("fabric") or CONFIRM},
           "colour": {"requested": b.get("colour_name") or b.get("colour"), "available": (blank or {}).get("colors") or CONFIRM, "apliiq_color_id": ((blank or {}).get("color_ids") or {}).get(b.get("colour_name")) or CONFIRM},
           "sizes": (blank or {}).get("sizes") or CONFIRM, "decoration": {"technique": tech, "apliiq_service": svc or CONFIRM, "placement": place, "print_size_in": [round(w_in, 2), round(h_in, 2)], "max_area_in": [aw, ah] if aw else CONFIRM, "max_area_source": asrc,
                                                                      "print_colors_hex": pal[:6], "effective_dpi": round(eff_dpi), "route": "vector" if svg else "raster"},
           "files": files, "file_sha": {n: _sha(out / n) for n in [files["png"]] + ([files["svg"]] if "svg" in files else [])}, "preflight": chk, "artwork_notes": notes, "svg": svg_stats,
           "artwork_status": art_status, "pricing": {"cost_build_up": c, "retail_usd": retail, "margin": m, "suggested_band": pricing.band(c)}, "apliiq_payload": payload,
           "production_note": f"{tech} at {round(w_in, 1)} x {round(h_in, 1)} in, {place}; colours {', '.join(pal[:6]) or CONFIRM}. See README.",
           "owner_steps": ["Confirm the blank, colour and sizes in Apliiq (this package lists what Wonder chose)", "Upload artwork_*.png (or the SVG where accepted) in the Apliiq customiser or via the API once authorised", "Read Apliiq's base cost, enter it in knowledge/catalog/pricing_inputs.json, set the retail price",
                           "Order a sample before publishing", "Dropship to Shopify (draft), register the product in Wonder HQ", "Clear the artwork for commercial use before any live sale"]}
    (out / "package.json").write_text(json.dumps(pkg, indent=1))
    (out / "README.txt").write_text(f"{pkg['product']}\n\nBlockers: {chk['blockers'] or 'none'}\nWarnings: {chk['warnings'] or 'none'}\nNeeds confirmation: {chk['needs_confirmation']}\n\nOwner steps:\n" + "\n".join(f"{i + 1}. {s}" for i, s in enumerate(pkg["owner_steps"])))
    z = out.parent / f"{key}_package.zip"
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
        for f in sorted(out.iterdir()): zf.write(f, f.name)
    return {"dir": str(out), "zip": str(z), "package": pkg, "ready": not chk["blockers"]}

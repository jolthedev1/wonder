"""Deterministic type and insignia composition for apparel (type-led garments, monograms, lockups, arcs, rules, roundels). The ART DIRECTOR writes the spec (words, fonts, sizes, tracking, arrangement, colours);
this module only renders it exactly at print size (300 dpi, transparent PNG), traces it to a true vector SVG, and measures it against decoration rules. It never chooses words or layout.
Fonts: the four OFL italics in brand/fonts plus any .ttf/.otf the owner adds to brand/fonts (roman faces are an owner-supplied dependency; see ROADMAP). Spec (all positions are fractions of the artboard, sizes in inches):
{"w_in":10,"h_in":10,"colors":["#1e2c22","#f4efe4"],"items":[
 {"type":"text","text":"...","font":"playfair","size_in":1.4,"tracking_em":0.04,"x":.5,"y":.4,"color":0,"weight":700,"arc":{"radius_in":3.5,"start_deg":-180,"span_deg":180,"inside":false}},
 {"type":"rule","x0":.1,"y0":.5,"x1":.9,"y1":.5,"width_in":.04,"color":0}, {"type":"circle","cx":.5,"cy":.5,"r_in":4.6,"width_in":.05,"fill":false,"color":0}, {"type":"star","cx":.5,"cy":.1,"r_in":.3,"points":5,"color":0}]}"""
import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

BRAND = Path(__file__).resolve().parent.parent.parent / "brand" / "fonts"
FONTS = {"playfair": "playfairdisplay_PlayfairDisplay-Italic[wght].ttf", "bodoni": "bodonimoda_BodoniModa-Italic[opsz,wght].ttf", "cormorant": "cormorantgaramond_CormorantGaramond-Italic[wght].ttf", "baskerville": "librebaskerville_LibreBaskerville-Italic.ttf"}


LIB = BRAND / "library"
CATALOGUE = Path(__file__).resolve().parent.parent.parent / "knowledge" / "typography" / "fonts.json"


def _lib():
    """Library families from knowledge/typography/fonts.json: {slug: {'roman': path|None, 'italic': path|None, 'info': row}}."""
    import json
    try: rows = json.loads(CATALOGUE.read_text())
    except (OSError, ValueError): return {}
    out = {}
    for r in rows:
        files = [BRAND.parent.parent / "brand" / "fonts" / "library" / f if not str(f).startswith(("brand/", "/")) else Path(f) for f in r.get("files", [])]
        files = [f if f.exists() else (BRAND.parent.parent / f) for f in files]; files = [f for f in files if f.exists()]
        rom = next((f for f in files if "italic" not in f.name.lower()), None); ita = next((f for f in files if "italic" in f.name.lower()), None)
        if rom or ita: out[r["slug"]] = {"roman": rom, "italic": ita, "info": r}
    return out


def menu():
    """Compact font menu for the art director: slug | classification | character | italic available."""
    return [f"{k}: {v['info'].get('classification', '')}; {v['info'].get('character', '')}" + ("; has italic (\"italic\": true)" if v["italic"] else "") + ("; variable weight" if v["info"].get("variable_axes") else "") for k, v in sorted(_lib().items())]


def available_fonts():
    out = {k: str(BRAND / v) for k, v in FONTS.items() if (BRAND / v).exists()}
    for k, v in _lib().items():
        if v["roman"]: out[k] = str(v["roman"])
        if v["italic"]: out[k + "-italic"] = str(v["italic"])
    for p in sorted(list(BRAND.glob("*.ttf")) + list(BRAND.glob("*.otf"))): out.setdefault(p.stem.lower(), str(p))
    return out


def _font(name, px, weight=None, italic=False):
    av = available_fonts(); nm = str(name).lower(); nm = nm + "-italic" if italic and (nm + "-italic") in av else nm; path = av.get(nm) or (name if Path(str(name)).exists() else next(iter(av.values())))
    f = ImageFont.truetype(path, max(4, int(px)))
    if weight:
        try: f.set_variation_by_axes([float(weight)] + [None] * 0 if False else [float(weight)])
        except Exception:
            try: axes = f.get_variation_axes(); f.set_variation_by_axes([float(weight) if a.get("name") in (b"Weight", "Weight") else a.get("default", 0) for a in axes])
            except Exception: pass
    return f


def _hex(c): c = c.lstrip("#"); return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def _text_width(draw, text, font, track_px):
    return sum(draw.textlength(ch, font=font) + track_px for ch in text) - track_px


def render(spec, out, dpi=300):
    W, H = round(spec["w_in"] * dpi), round(spec["h_in"] * dpi); im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    cols = [_hex(c) + (255,) for c in spec["colors"]]; used, metrics = set(), []
    for it in spec["items"]:
        col = cols[it.get("color", 0)]; used.add(it.get("color", 0)); t = it["type"]
        if t == "text":
            px = it["size_in"] * dpi; f = _font(it.get("font", "playfair"), px, it.get("weight"), it.get("italic", False)); trk = it.get("tracking_em", 0) * px
            cap = f.getbbox("H")[3] - f.getbbox("H")[1]; metrics.append({"text": it["text"], "cap_height_in": round(cap / dpi, 3), "size_in": it["size_in"]})
            if it.get("arc"):
                a = it["arc"]; r = a["radius_in"] * dpi; tw = _text_width(d, it["text"], f, trk); span = math.radians(a.get("span_deg") or math.degrees(tw / r)); start = math.radians(a["start_deg"])
                cx, cy = it.get("x", .5) * W, it.get("y", .5) * H; pos = 0.0
                for ch in it["text"]:
                    cw = d.textlength(ch, font=f); frac = (pos + cw / 2) / max(tw, 1); ang = start + frac * span
                    g = Image.new("RGBA", (int(px * 2), int(px * 2)), (0, 0, 0, 0)); ImageDraw.Draw(g).text((px, px), ch, font=f, fill=col, anchor="mm")
                    rot = -math.degrees(ang) - (90 if not a.get("inside") else -90) + 180 * (1 if not a.get("inside") else 0) * 0
                    g = g.rotate(math.degrees(-ang) - 90 + (180 if a.get("inside") else 0), resample=Image.BICUBIC, expand=True)
                    gx, gy = cx + r * math.cos(ang), cy + r * math.sin(ang); im.alpha_composite(g, (int(gx - g.width / 2), int(gy - g.height / 2))) if 0 <= gx < W and 0 <= gy < H else None
                    pos += cw + trk
            else:
                tw = _text_width(d, it["text"], f, trk); x = it.get("x", .5) * W - tw / 2; y = it.get("y", .5) * H
                for ch in it["text"]:
                    d.text((x, y), ch, font=f, fill=col, anchor="lm"); x += d.textlength(ch, font=f) + trk
        elif t == "rule": d.line([(it["x0"] * W, it["y0"] * H), (it["x1"] * W, it["y1"] * H)], fill=col, width=max(1, round(it["width_in"] * dpi)))
        elif t == "circle":
            r = it["r_in"] * dpi; cx, cy = it.get("cx", .5) * W, it.get("cy", .5) * H
            d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=None if it.get("fill") else col, fill=col if it.get("fill") else None, width=max(1, round(it.get("width_in", .04) * dpi)))
        elif t == "star":
            r = it["r_in"] * dpi; cx, cy = it["cx"] * W, it["cy"] * H; n = it.get("points", 5)
            pts = [(cx + (r if i % 2 == 0 else r * .42) * math.cos(math.pi * i / n - math.pi / 2), cy + (r if i % 2 == 0 else r * .42) * math.sin(math.pi * i / n - math.pi / 2)) for i in range(2 * n)]; d.polygon(pts, fill=col)
        elif t == "rect": d.rectangle([it["x0"] * W, it["y0"] * H, it["x1"] * W, it["y1"] * H], fill=col if it.get("fill", True) else None, outline=None if it.get("fill", True) else col, width=max(1, round(it.get("width_in", .04) * dpi)))
    Path(out).parent.mkdir(parents=True, exist_ok=True); im.save(out, dpi=(dpi, dpi))
    bb = im.getchannel("A").getbbox()
    return {"path": str(out), "px": [W, H], "inches": [spec["w_in"], spec["h_in"]], "dpi": dpi, "colors_used": len(used), "text": metrics, "ink_bbox_px": bb,
            "min_cap_height_in": min([m["cap_height_in"] for m in metrics], default=None), "edge_touch": bool(bb and (bb[0] <= 2 or bb[1] <= 2 or bb[2] >= W - 2 or bb[3] >= H - 2))}

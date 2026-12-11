"""Download a DIVERSE library of openly licensed reference thumbnails (owner-approved, ~300 items, 2026-12-11). Sources: Cleveland Museum of Art (CC0), Art Institute of Chicago
(is_public_domain, CC0), Wikimedia Commons (only items whose licence field is Public domain / CC0 / PD), Library of Congress FSA/OWI color photographs (US federal work, public domain).
Thumbnails are resized to <=640 px JPEG into knowledge/references/open/<category>/, with a per-item record in knowledge/references/open_index.jsonl (source, licence field, creator, date, page URL, style slug).
Polite: descriptive User-Agent without personal details, serial requests, delays. Re-running skips files already present."""
import json, io, re, ssl, time, urllib.parse, urllib.request
from pathlib import Path
import certifi
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "knowledge" / "references" / "open"
INDEX = ROOT / "knowledge" / "references" / "open_index.jsonl"
CTX = ssl.create_default_context(cafile=certifi.where())
UA = {"User-Agent": "WonderReferenceIndex/0.1 (thumbnails of openly licensed works; local research tool)"}
PD_OK = ("public domain", "cc0", "pd", "pdm")

# (category, style slug, query)  -- slug links into knowledge/style_library; mapping is by query and needs a spot check
CLE = [("graphic", "travel-poster", "poster"), ("graphic", "vintage-lithography", "lithograph"), ("illustration", "woodcut", "woodcut"), ("illustration", "engraving", "engraving"),
       ("illustration", "ukiyo-e", "ukiyo-e"), ("illustration", "botanical-plate", "botanical"), ("graphic", "textile-print", "printed textile"), ("fashion", "fashion-editorial", "costume dress"),
       ("graphic", "heraldic-crest", "emblem"), ("photography", "fine-art-landscape", "photograph landscape"), ("photography", "documentary-reportage", "photograph street"),
       ("photography", "art-directed-still-life", "photograph still life"), ("illustration", "fine-ink-linework", "pen and ink"), ("graphic", "expressive-typography", "lettering"),
       ("photography", "architectural-surrealism", "photograph architecture"), ("illustration", "gouache-painting", "gouache")]
AIC = [("graphic", "travel-poster", "poster"), ("graphic", "swiss-modernist", "modernist design"), ("illustration", "vintage-lithography", "lithograph"), ("fashion", "textile-print", "textile"),
       ("fashion", "fashion-editorial", "fashion"), ("photography", "documentary-reportage", "photograph"), ("illustration", "woodcut", "woodcut"), ("graphic", "expressive-typography", "advertisement"),
       ("illustration", "hand-drawn-sketchbook", "drawing sketch"), ("photography", "new-topographics", "photograph architecture")]
COM = [("fashion", "fashion-editorial", "fashion plate 1890"), ("fashion", "fashion-editorial", "fashion plate 1920s"), ("cinematic", "silent-comedy-staging", "silent film still 1920s"),
       ("cinematic", "long-take-choreography", "film still 1920s Keaton"), ("graphic", "travel-poster", "travel poster 1930s"), ("graphic", "wpa-poster", "WPA poster"),
       ("graphic", "expressive-typography", "type specimen 19th century"), ("illustration", "mid-century-illustration", "illustration 1950s magazine cover"), ("graphic", "enamel-badge", "enamel sign advertising")]
LOC = [("photography", "kodachrome-travel", q) for q in ("diner", "farm", "street", "market", "gas station", "school", "harbor", "railroad", "factory", "portrait")]


def _get(url, raw=False, delay=0.4):
    time.sleep(delay)
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40, context=CTX) as r:
        b = r.read()
    return b if raw else json.loads(b)


def _save(img_bytes, cat, name):
    d = OUT / cat; d.mkdir(parents=True, exist_ok=True)
    p = d / re.sub(r"[^\w.-]", "_", name)[:90]
    p = p.with_suffix(".jpg")
    im = Image.open(io.BytesIO(img_bytes)).convert("RGB"); im.thumbnail((640, 640)); im.save(p, quality=82)
    return str(p.relative_to(ROOT))


def cle(cat, slug, q, n):
    d = _get("https://openaccess-api.clevelandart.org/api/artworks/?" + urllib.parse.urlencode({"q": q, "cc0": 1, "has_image": 1, "limit": n * 2}))
    for o in d.get("data", []):
        im = (o.get("images") or {}).get("web") or {}
        if o.get("share_license_status") == "CC0" and im.get("url"):
            yield {"source": "Cleveland Museum of Art", "licence": "CC0 (share_license_status=CC0)", "id": f"cma{o['id']}", "title": o.get("title"), "creator": ", ".join(c.get("description", "") for c in o.get("creators", [])[:1]) or "unknown",
                   "date": o.get("creation_date"), "page": o.get("url"), "img": im["url"]}


def aic(cat, slug, q, n):
    d = _get("https://api.artic.edu/api/v1/artworks/search?" + urllib.parse.urlencode({"q": q, "query[term][is_public_domain]": "true", 
             "fields": "id,title,artist_display,date_display,image_id,is_public_domain", "limit": n * 4}))
    for o in d.get("data", []):
        if o.get("is_public_domain") and o.get("image_id"):
            yield {"source": "Art Institute of Chicago", "licence": "CC0 (is_public_domain=true)", "id": f"aic{o['id']}", "title": o.get("title"), "creator": (o.get("artist_display") or "unknown").split("\n")[0],
                   "date": o.get("date_display"), "page": f"https://www.artic.edu/artworks/{o['id']}", "img": f"https://www.artic.edu/iiif/2/{o['image_id']}/full/600,/0/default.jpg"}


def com(cat, slug, q, n):
    d = _get("https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode({"action": "query", "generator": "search", "gsrsearch": q + " filetype:bitmap", "gsrnamespace": 6, "gsrlimit": n * 3,
             "prop": "imageinfo", "iiprop": "url|extmetadata", "iiurlwidth": 640, "format": "json"}), delay=1.2)
    for p in (d.get("query", {}).get("pages") or {}).values():
        ii = (p.get("imageinfo") or [{}])[0]; lic = (ii.get("extmetadata", {}).get("LicenseShortName", {}).get("value") or "").lower()
        if ii.get("thumburl") and any(lic == k or lic.startswith(k) for k in PD_OK):
            yield {"source": "Wikimedia Commons", "licence": lic, "id": "com" + str(p["pageid"]), "title": p["title"].removeprefix("File:"), "creator": re.sub("<[^>]+>", "", ii["extmetadata"].get("Artist", {}).get("value", "unknown"))[:80],
                   "date": ii["extmetadata"].get("DateTimeOriginal", {}).get("value", ""), "page": ii.get("descriptionurl"), "img": ii["thumburl"]}


def loc(cat, slug, q, n):
    d = _get("https://www.loc.gov/pictures/search/?" + urllib.parse.urlencode({"q": q, "co": "fsac", "fo": "json", "c": n * 2}), delay=3.5)
    for r in d.get("results", []):
        full = (r.get("image") or {}).get("full")
        if full:
            yield {"source": "Library of Congress FSA/OWI color", "licence": "Public domain (US federal government work; verify per item)", "id": "loc" + (r["links"]["item"].rstrip("/").split("/")[-1]),
                   "title": r.get("title", "")[:120], "creator": "FSA/OWI photographer", "date": "1939-1944", "page": r["links"]["item"], "img": full}


def run(per_query=(6, 6, 7, 5), log=print):
    have = {json.loads(l)["id"] for l in INDEX.read_text().splitlines() if l.strip()} if INDEX.exists() else set()
    rows = [json.loads(l) for l in INDEX.read_text().splitlines() if l.strip()] if INDEX.exists() else []
    rows = [r for r in rows if r.get("file")]  # drop the earlier metadata-only rows; they are re-created with files
    have = {r["id"] for r in rows}
    for src, plan, fn, n in (("cle", CLE, cle, per_query[0]), ("aic", AIC, aic, per_query[1]), ("com", COM, com, per_query[2]), ("loc", LOC, loc, per_query[3])):
        for cat, slug, q in plan:
            got = 0
            try:
                for it in fn(cat, slug, q, n):
                    if got >= n: break
                    if it["id"] in have: continue
                    try:
                        b = _get(it["img"], raw=True, delay=0.3 if src != "loc" else 1.5)
                        f = _save(b, cat, f"{it['id']}")
                    except Exception as e:
                        log("img skip", it["id"], type(e).__name__); continue
                    rows.append({**{k: v for k, v in it.items() if k != "img"}, "file": f, "category": cat, "style": slug, "query": q}); have.add(it["id"]); got += 1
            except Exception as e:
                log("query skip", src, q, type(e).__name__)
            INDEX.write_text("\n".join(json.dumps(r) for r in rows) + "\n")
            log(src, q, got, "total", len(rows))
    return rows


if __name__ == "__main__":
    r = run(); print(len(r), "items")

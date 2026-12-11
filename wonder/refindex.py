"""Metadata-only reference index from open museum APIs (no image downloads). Writes knowledge/references/open_index.jsonl: source, licence field, creator, date,
title, image URL (hotlink only), mapped style slug. Met Open Access (isPublicDomain) and Cleveland Museum of Art (share_license_status == CC0).
Politeness: descriptive User-Agent without personal details, serial requests, small delay. Mapping is by the QUERY that retrieved the object (deterministic); a
precision spot-check by a model or the owner is still required before relying on a mapping."""
import json, ssl, time, urllib.parse, urllib.request
from pathlib import Path
import certifi

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "knowledge" / "references" / "open_index.jsonl"
CTX = ssl.create_default_context(cafile=certifi.where())
UA = "WonderReferenceIndex/0.1 (metadata only; local research tool)"
# style slug -> search queries (the mapping is only as good as the query; verify before use)
QUERIES = {
    "vintage-lithography": ["lithograph poster"], "woodcut": ["woodcut"], "engraving": ["engraving"], "ukiyo-e": ["ukiyo-e woodblock"],
    "botanical-plate": ["botanical plate"], "travel-poster": ["travel poster"], "heraldic-crest": ["coat of arms crest"], "textile-print": ["printed textile"],
    "dutch-still-life-lighting": ["still life flowers fruit"], "fine-ink-linework": ["pen and ink drawing"], "gouache-painting": ["gouache"],
    "art-directed-still-life": ["still life"], "fine-art-landscape": ["landscape photograph"], "documentary-reportage": ["documentary photograph"],
    "fashion-editorial": ["fashion photograph"], "wpa-poster": ["WPA poster"], "mid-century-illustration": ["illustration 1950s"], "sign-painting": ["trade sign"],
}


def _get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=25, context=CTX) as r:
        return json.loads(r.read())


def met(slug, q, n=6):
    ids = _get("https://collectionapi.metmuseum.org/public/collection/v1/search?" + urllib.parse.urlencode({"q": q, "isPublicDomain": "true", "hasImages": "true"})).get("objectIDs") or []
    out = []
    for oid in ids[:40]:
        if len(out) >= n: break
        time.sleep(0.15)
        try: o = _get(f"https://collectionapi.metmuseum.org/public/collection/v1/objects/{oid}")
        except Exception: continue
        if o.get("isPublicDomain") and o.get("primaryImageSmall"):
            out.append({"source": "Met Open Access", "licence": "CC0 (isPublicDomain=true)", "id": str(oid), "title": o.get("title"), "creator": o.get("artistDisplayName") or "unknown",
                        "date": o.get("objectDate"), "medium": o.get("medium"), "image_url": o["primaryImageSmall"], "page": o.get("objectURL"), "style": slug, "query": q})
    return out


def cleveland(slug, q, n=4):
    d = _get("https://openaccess-api.clevelandart.org/api/artworks/?" + urllib.parse.urlencode({"q": q, "cc0": 1, "has_image": 1, "limit": n}))
    out = []
    for o in d.get("data", []):
        im = (o.get("images") or {}).get("web") or {}
        if o.get("share_license_status") == "CC0" and im.get("url"):
            out.append({"source": "Cleveland Museum of Art", "licence": "CC0 (share_license_status=CC0)", "id": str(o.get("id")), "title": o.get("title"),
                        "creator": ", ".join(c.get("description", "") for c in o.get("creators", [])[:1]) or "unknown", "date": o.get("creation_date"), "medium": o.get("technique"),
                        "image_url": im["url"], "image_bytes": im.get("filesize"), "page": o.get("url"), "style": slug, "query": q})
    return out


def build(per_met=6, per_cle=4):
    rows = []
    for slug, qs in QUERIES.items():
        for q in qs:
            for fn, n in ((met, per_met), (cleveland, per_cle)):
                try: rows += fn(slug, q, n)
                except Exception as e: print("skip", fn.__name__, q, type(e).__name__)
                time.sleep(0.3)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(json.dumps(r) for r in rows) + "\n")
    return rows


if __name__ == "__main__":
    r = build(); print(len(r), "entries;", len({x["style"] for x in r}), "styles")

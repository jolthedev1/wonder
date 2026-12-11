"""Worst-case cost bounds used for spend reservations. Text: input tokens * input price + max_tokens * output price (output multiplied 1.25 for reasoning/billing slack).
Image: a conservative per-image ceiling per model. Unknown model = refused (we do not guess). Refresh text prices from the public catalogue: python -m wonder.prices"""
import json, ssl, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
P = ROOT / "knowledge" / "prices.json"
IMAGE_CEILING = {  # USD per image, deliberately above published prices (from creative-models.md) because many are token-billed
    "meta/muse-image": 0.03, "black-forest-labs/flux-3-1-image": 0.15, "google/gemini-nano-banana-3": 0.20, "openai/gpt-image-2.6-sunburst": 0.25,
    "krea/krea-2-large": 0.12, "microsoft/mai-image-2.7": 0.20, "sourceful/riverflow-v2.6-pro": 0.25, "bytedance-seed/seedream-5-5": 0.06,
    "recraft/recraft-v4.1": 0.06, "recraft/recraft-v4.1-pro": 0.30, "recraft/recraft-v4.1-vector": 0.12, "recraft/recraft-v4.1-pro-vector": 0.40,
    "x-ai/grok-imagine-image-2.0": 0.12, "black-forest-labs/flux-3-image": 0.15, "krea/k3-edit": 0.10,
}
IMG_TOKENS = 4000      # per attached image, worst case
CHARS_PER_TOKEN = 2.5  # conservative: more tokens than the typical ~4 chars/token


def table():
    return json.loads(P.read_text())["text"] if P.exists() else {}


def chat_worst_case(model, chars_in, n_images, max_tokens):
    t = table().get(model)
    if not t:
        return None
    tin = chars_in / CHARS_PER_TOKEN + IMG_TOKENS * n_images
    return (tin * max(t["in"], t.get("img_in") or 0) + max_tokens * t["out"] * 1.25) / 1e6


def image_worst_case(model):
    return IMAGE_CEILING.get(model)


def refresh():
    req = urllib.request.Request("https://openrouter.ai/api/v1/models", headers={"User-Agent": "WonderPriceRefresh/0.1"})  # public, no key
    import certifi
    d = json.loads(urllib.request.urlopen(req, timeout=30, context=ssl.create_default_context(cafile=certifi.where())).read())["data"]
    out = {}
    for m in d:
        p = m.get("pricing") or {}
        try:
            out[m["id"]] = {"in": float(p.get("prompt") or 0) * 1e6, "out": float(p.get("completion") or 0) * 1e6, "img_in": float(p["image"]) * 1e6 if p.get("image") else None}
        except (TypeError, ValueError):
            pass
    P.write_text(json.dumps({"_doc": "USD per million tokens, public OpenRouter catalogue. Refresh: python -m wonder.prices", "text": out}, indent=0))
    return len(out)


if __name__ == "__main__":
    print(refresh(), "models")

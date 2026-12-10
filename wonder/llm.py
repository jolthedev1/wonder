"""Single gateway for every model call. Enforces spend caps, logs every call to the ledger.

Nothing else in Wonder talks to a provider. Paid calls need WONDER_STAGE + WONDER_SPEND_CAP_USD (>0)
in .env. With cap 0 (default) every real call is refused; WONDER_MOCK=1 returns free placeholders.
"""
import base64, json, os, ssl, time, urllib.request, urllib.error
import certifi
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LEDGER = ROOT / "ledger.jsonl"
OPENROUTER = "https://openrouter.ai/api/v1"
_CTX = ssl.create_default_context(cafile=certifi.where())


class BudgetExceeded(Exception):
    pass


def load_env():
    f = ROOT / ".env"
    if f.exists():
        for line in f.read_text().splitlines():
            if "=" in line and not line.startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


load_env()


def mock() -> bool:
    return os.environ.get("WONDER_MOCK", "0") == "1"


def ledger_rows(stage=None):
    if not LEDGER.exists():
        return []
    rows = [json.loads(l) for l in LEDGER.read_text().splitlines() if l.strip()]
    return [r for r in rows if stage is None or r.get("stage") == stage]


def spent(stage=None) -> float:
    return round(sum(r["cost"] for r in ledger_rows(stage)), 6)


def log(**row):
    row.setdefault("ts", time.time())
    row.setdefault("stage", os.environ.get("WONDER_STAGE", "none"))
    with open(LEDGER, "a") as f:
        f.write(json.dumps(row) + "\n")


def reserve(est_cost: float):
    """Refuse the call if the stage cap would be exceeded by this call's worst-case cost."""
    cap = float(os.environ.get("WONDER_SPEND_CAP_USD", "0"))
    stage = os.environ.get("WONDER_STAGE", "none")
    if cap <= 0:
        raise BudgetExceeded("No spend authorized (WONDER_SPEND_CAP_USD=0).")
    if spent(stage) + est_cost > cap:
        raise BudgetExceeded(f"Stage {stage}: spent ${spent(stage):.3f} + est ${est_cost:.3f} exceeds cap ${cap:.2f}.")


def _post(path, body, timeout=300):
    key = os.environ["OPENROUTER_API_KEY"]
    req = urllib.request.Request(OPENROUTER + path, json.dumps(body).encode(),
                                 {"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=_CTX) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:  # never include headers (they hold the key)
        raise RuntimeError(f"OpenRouter {e.code}: {e.read()[:500]!r}") from None


def _img_part(p):
    p = Path(p)
    mime = {"jpg": "jpeg"}.get(p.suffix[1:].lower(), p.suffix[1:].lower())
    return {"type": "image_url", "image_url": {"url": f"data:image/{mime};base64,{base64.b64encode(p.read_bytes()).decode()}"}}


def chat(model, system, user, images=(), *, discipline, est_cost=0.05, edition=None, json_mode=False, max_tokens=4000, effort="low"):
    """Text / vision call (director, critics, copywriter). Returns text."""
    if mock():
        log(kind="chat", model=model, discipline=discipline, edition=edition, cost=0.0, mock=True)
        return json.dumps({"mock": True, "note": f"mock reply from {model}"}) if json_mode else f"[mock {model} reply]"
    reserve(est_cost)
    content = [{"type": "text", "text": user}] + [_img_part(i) for i in images]
    body = {"model": model, "max_tokens": max_tokens, "usage": {"include": True}, "reasoning": {"effort": effort},
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": content}]}
    if json_mode:
        body["response_format"] = {"type": "json_object"}
    r = _post("/chat/completions", body)
    cost = float(r.get("usage", {}).get("cost", est_cost))
    log(kind="chat", model=model, discipline=discipline, edition=edition, cost=cost, tokens=r.get("usage", {}))
    ch = r["choices"][0]
    text = ch["message"].get("content") or ""
    if ch.get("finish_reason") == "length" or not text.strip():  # truncated output is never trusted
        raise RuntimeError(f"unusable reply from {model} (finish_reason={ch.get('finish_reason')}, cost ${cost:.3f}); raise max_tokens or lower effort")
    return text


def image(model, prompt, out, *, discipline, est_cost, refs=(), edition=None, **params):
    """Image generation/editing via OpenRouter /images. `params`: aspect_ratio, resolution, quality, output_format...
    Saves the file at `out` (extension follows media_type) and returns {'path','cost','media_type'}."""
    out = Path(out); out.parent.mkdir(parents=True, exist_ok=True)
    if mock():
        from PIL import Image as _I
        _I.new("RGB", (512, 512), (120, 120, 120)).save(str(out) + ".png")
        log(kind="image", model=model, discipline=discipline, edition=edition, cost=0.0, mock=True)
        return {"path": str(out) + ".png", "cost": 0.0, "media_type": "image/png"}
    reserve(est_cost)
    body = {"model": model, "prompt": prompt, "response_format": "b64_json", **params}
    if refs:
        body["input_references"] = [_img_part(r) for r in refs]
    r = _post("/images", body, timeout=600)
    item = r["data"][0]
    mt = item.get("media_type", "image/png")
    path = Path(str(out) + {"image/svg+xml": ".svg", "image/jpeg": ".jpg", "image/webp": ".webp"}.get(mt, ".png"))  # not with_suffix: model ids contain dots
    path.write_bytes(base64.b64decode(item["b64_json"]))
    cost = float(r.get("usage", {}).get("cost", est_cost))
    log(kind="image", model=model, discipline=discipline, edition=edition, cost=cost, params=params, file=str(path.relative_to(ROOT)) if ROOT in path.parents else str(path))
    return {"path": str(path), "cost": cost, "media_type": mt}

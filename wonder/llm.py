"""Single gateway for every model call. Enforces spend caps, logs every call to the ledger.

Nothing else in Wonder talks to a provider. A paid call needs WONDER_STAGE to name a stage listed in authorized.json
(owner-authorised stage -> cap in USD; edit it only when the owner authorises a stage in chat). A global ceiling (sum of all
authorised caps) also applies. WONDER_SPEND_CAP_USD may only LOWER a cap. WONDER_MOCK=1 returns free placeholders.
"""
import base64, json, math, os, ssl, threading, time, urllib.request, urllib.error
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
            line = line.strip()
            if "=" in line and not line.startswith("#"):
                k, v = line.removeprefix("export ").split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip("'\""))


load_env()


def mock() -> bool:
    return os.environ.get("WONDER_MOCK", "0") == "1"


_LOCK = threading.Lock()
AUTH = ROOT / "authorized.json"


def ledger_rows(stage=None):
    if not LEDGER.exists():
        return []
    rows = []
    for l in LEDGER.read_text().splitlines():
        try:
            r = json.loads(l)
        except ValueError:
            continue  # a torn or blank line must never take the pipeline down
        if isinstance(r, dict) and (stage is None or r.get("stage") == stage):
            rows.append(r)
    return rows


def spent(stage=None) -> float:
    return round(sum(float(r.get("cost") or 0) for r in ledger_rows(stage)), 6)


def log(**row):
    row.setdefault("ts", time.time())
    row.setdefault("stage", os.environ.get("WONDER_STAGE", "none"))
    line = json.dumps(row) + "\n"
    with _LOCK, open(LEDGER, "a") as f:
        f.write(line)


def authorized_caps():
    try:
        return {k: float(v) for k, v in json.loads(AUTH.read_text()).items()}
    except (OSError, ValueError):
        return {}


class Truncated(RuntimeError):
    """Reply hit max_tokens. The partial text is preserved on .text and in state/raw/ (never silently discarded; the money was spent)."""
    def __init__(self, msg, text=""):
        super().__init__(msg); self.text = text


RES = ROOT / "state" / "reservations.json"


def _res_read():
    try:
        d = json.loads(RES.read_text())
    except (OSError, ValueError):
        return {}
    now = time.time()
    return {k: v for k, v in d.items() if now - v["ts"] < 1800}  # a crashed process's reservation expires after 30 min


def reserve(worst_case: float, label=""):
    """Refuse the call unless its stage is authorised and spent + ALL reserved worst-cases (every thread AND every process, via a file lock)
    + this call's worst-case stay under the stage cap and the global ceiling. Returns a ticket. worst_case is a true upper bound
    (prices.chat_worst_case / image_worst_case), not an estimate. Unknown limit: reasoning tokens might bill beyond max_tokens on some providers."""
    import fcntl
    w = max(float(worst_case), 0.0)
    stage = os.environ.get("WONDER_STAGE", "none")
    caps = authorized_caps()
    cap = caps.get(stage, 0.0)
    env = os.environ.get("WONDER_SPEND_CAP_USD")
    if env:
        try:
            e = float(env)
            cap = min(cap, e) if math.isfinite(e) else 0.0
        except ValueError:
            cap = 0.0
    if not (math.isfinite(cap) and cap > 0):
        raise BudgetExceeded(f"Stage '{stage}' is not authorised (authorized.json).")
    RES.parent.mkdir(exist_ok=True)
    with _LOCK, open(str(RES) + ".lock", "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        res = _res_read()
        pend = sum(v["usd"] for v in res.values()); pend_stage = sum(v["usd"] for v in res.values() if v["stage"] == stage)
        if spent(stage) + pend_stage + w > cap:
            raise BudgetExceeded(f"Stage {stage}: spent ${spent(stage):.3f} + reserved ${pend_stage:.3f} + this call's worst case ${w:.3f} exceeds cap ${cap:.2f}.")
        if spent() + pend + w > sum(caps.values()):
            raise BudgetExceeded("Global authorised ceiling would be exceeded.")
        t = f"{os.getpid()}-{time.time_ns()}"
        res[t] = {"usd": w, "stage": stage, "ts": time.time(), "label": label}
        RES.write_text(json.dumps(res))
        return t


def release(ticket):
    import fcntl
    with _LOCK, open(str(RES) + ".lock", "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        res = _res_read(); res.pop(ticket, None); RES.write_text(json.dumps(res))


def _post(path, body, timeout=300):
    key = os.environ["OPENROUTER_API_KEY"]
    req = urllib.request.Request(OPENROUTER + path, json.dumps(body).encode(),
                                 {"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=_CTX) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:  # never include headers (they hold the key)
        raise RuntimeError(f"OpenRouter {e.code}: {e.read()[:500]!r}".replace(key, "***")) from None


EMBED_CEILING_PER_IMAGE = 0.002   # ~16x the listed $0.00012/image; text embeddings are far cheaper


def embed_images(model, paths, *, discipline="embeddings", edition=None, dims=None):
    """Hosted image embeddings via OpenRouter /embeddings (request shape UNVERIFIED until the first authorised spike: multimodal input is sent as
    [{'content':[{'type':'image_url',...}]}]). Reserved at a generous per-image ceiling; every call is ledgered. Returns list of float lists."""
    paths = list(paths)
    if mock():
        log(kind="embed", model=model, discipline=discipline, edition=edition, cost=0.0, mock=True)
        return [[float((hash(str(p)) >> i) & 1) for i in range(8)] for p in paths]
    out = []
    for i in range(0, len(paths), 6):  # provider limit: 6 images per request
        batch = paths[i:i + 6]
        ticket = reserve(EMBED_CEILING_PER_IMAGE * len(batch), f"{discipline}:{model}")
        try:
            body = {"model": model, "input": [{"content": [_img_part(p)]} for p in batch], "encoding_format": "float"}
            if dims: body["dimensions"] = dims
            r = _post("/embeddings", body, timeout=120)
            cost = float((r.get("usage") or {}).get("cost") or EMBED_CEILING_PER_IMAGE * len(batch))
            log(kind="embed", model=model, discipline=discipline, edition=edition, cost=cost, n=len(batch))
            out += [d["embedding"] for d in sorted(r["data"], key=lambda d: d["index"])]
        except Exception:
            log(kind="embed", model=model, discipline=discipline, edition=edition, cost=0.0, failed=True); raise
        finally:
            release(ticket)
    return out


def _img_part(p):
    p = Path(p)
    mime = {"jpg": "jpeg"}.get(p.suffix[1:].lower(), p.suffix[1:].lower())
    return {"type": "image_url", "image_url": {"url": f"data:image/{mime};base64,{base64.b64encode(p.read_bytes()).decode()}"}}


def chat(model, system, user, images=(), *, discipline, est_cost=0.05, edition=None, json_mode=False, max_tokens=4000, effort="low"):
    """Text / vision call (director, critics, copywriter). Returns text."""
    if mock():
        log(kind="chat", model=model, discipline=discipline, edition=edition, cost=0.0, mock=True)
        return json.dumps({"mock": True, "note": f"mock reply from {model}"}) if json_mode else f"[mock {model} reply]"
    from . import prices
    w = prices.chat_worst_case(model, len(system) + len(user), len(images), max_tokens)
    if w is None:
        raise BudgetExceeded(f"No price known for {model}: run `python -m wonder.prices` (refusing to guess).")
    ticket = reserve(w, f"{discipline}:{model}")
    try:
        return _chat(model, system, user, images, discipline, est_cost, edition, json_mode, max_tokens, effort, w)
    except Exception:
        log(kind="chat", model=model, discipline=discipline, edition=edition, cost=0.0, failed=True)
        raise
    finally:
        release(ticket)


def _chat(model, system, user, images, discipline, est_cost, edition, json_mode, max_tokens, effort, worst=None):
    content = [{"type": "text", "text": user}] + [_img_part(i) for i in images]
    body = {"model": model, "max_tokens": max_tokens, "usage": {"include": True}, "reasoning": {"effort": effort},
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": content}]}
    if json_mode:
        body["response_format"] = {"type": "json_object"}
    r = _post("/chat/completions", body)
    cost = float(r.get("usage", {}).get("cost") or (worst if worst is not None else est_cost))
    ch = r["choices"][0]
    text = ch["message"].get("content") or ""
    raw = _save_raw(model, discipline, text, ch.get("finish_reason"))
    log(kind="chat", model=model, discipline=discipline, edition=edition, cost=cost, tokens=r.get("usage", {}), finish=ch.get("finish_reason"), raw=raw,
        overrun=bool(worst is not None and cost > worst))
    if ch.get("finish_reason") == "length" or not text.strip():  # truncated output is never trusted as complete, but is preserved
        raise Truncated(f"unusable reply from {model} (finish_reason={ch.get('finish_reason')}, cost ${cost:.3f}); partial reply saved at {raw}", text)
    return text


def _save_raw(model, discipline, text, finish):
    d = ROOT / "state" / "raw"; d.mkdir(parents=True, exist_ok=True)
    f = d / f"{time.strftime('%Y%m%d-%H%M%S')}-{time.time_ns() % 10**6}-{model.replace('/', '_')}-{discipline.replace(':', '_')}.txt"
    f.write_text(f"finish_reason={finish}\n---\n{text}")
    return str(f.relative_to(ROOT))


def image(model, prompt, out, *, discipline, est_cost, refs=(), edition=None, **params):
    """Image generation/editing via OpenRouter /images. `params`: aspect_ratio, resolution, quality, output_format...
    Saves the file at `out` (extension follows media_type) and returns {'path','cost','media_type'}."""
    out = Path(out); out.parent.mkdir(parents=True, exist_ok=True)
    if mock():
        from PIL import Image as _I
        _I.new("RGB", (512, 512), (120, 120, 120)).save(str(out) + ".png")
        log(kind="image", model=model, discipline=discipline, edition=edition, cost=0.0, mock=True)
        return {"path": str(out) + ".png", "cost": 0.0, "media_type": "image/png"}
    from . import prices
    w = prices.image_worst_case(model)
    if w is None:
        raise BudgetExceeded(f"No worst-case price known for image model {model}: add it to wonder/prices.py IMAGE_CEILING (refusing to guess).")
    ticket = reserve(w, f"{discipline}:{model}")
    try:
        return _image(model, prompt, out, discipline, w, refs, edition, params)
    except Exception:
        log(kind="image", model=model, discipline=discipline, edition=edition, cost=0.0, failed=True)
        raise
    finally:
        release(ticket)


def _image(model, prompt, out, discipline, est_cost, refs, edition, params):
    body = {"model": model, "prompt": prompt, "response_format": "b64_json", **params}
    if refs:
        body["input_references"] = [_img_part(r) for r in refs]
    r = _post("/images", body, timeout=600)
    item = r["data"][0]
    mt = item.get("media_type", "image/png")
    path = Path(str(out) + {"image/svg+xml": ".svg", "image/jpeg": ".jpg", "image/webp": ".webp"}.get(mt, ".png"))  # not with_suffix: model ids contain dots
    path.write_bytes(base64.b64decode(item["b64_json"]))
    cost = float(r.get("usage", {}).get("cost") or est_cost)
    log(kind="image", model=model, discipline=discipline, edition=edition, cost=cost, params=params, file=str(path.relative_to(ROOT)) if ROOT in path.parents else str(path))
    return {"path": str(path), "cost": cost, "media_type": mt}


def preflight():
    """Effective spend configuration, printed by every stage runner so a stale env cap or missing price table is never a surprise."""
    from . import prices
    caps = authorized_caps(); env = os.environ.get("WONDER_SPEND_CAP_USD"); warn = []
    if env:
        warn.append(f"WONDER_SPEND_CAP_USD={env} (in .env or shell) lowers EVERY stage cap to at most that value")
    if not prices.table():
        warn.append("knowledge/prices.json missing: text calls will be refused (python -m wonder.prices)")
    if not os.environ.get("OPENROUTER_API_KEY"):
        warn.append("OPENROUTER_API_KEY not set (value never printed)")
    stage = os.environ.get("WONDER_STAGE", "none")
    eff = caps.get(stage, 0.0)
    if env:
        try: eff = min(eff, float(env))
        except ValueError: eff = 0.0
    return {"stage": stage, "authorized_caps": caps, "effective_cap_for_stage": eff, "spent_stage": spent(stage), "spent_total": spent(), "warnings": warn,
            "limitation": "Hard per-call worst-case reservation (tokens in x price + max_tokens x price x1.25). Not covered: a provider billing reasoning tokens beyond max_tokens, or price changes since the last refresh. A true hard stop is a spend limit set on the OpenRouter key itself (owner action)."}


if __name__ == "__main__":
    print(json.dumps(preflight(), indent=1))

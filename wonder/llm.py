"""Single gateway for every model call. Enforces spend caps, logs every call to the ledger.

Nothing else in Wonder talks to a provider. A paid call needs WONDER_STAGE to name a stage listed in authorized.json
(owner-authorised stage -> cap in USD; edit it only when the owner authorises a stage in chat). A global ceiling (sum of all
authorised caps) also applies. WONDER_SPEND_CAP_USD may only LOWER a cap. WONDER_MOCK=1 returns free placeholders.
"""
import base64, json, math, os, ssl, threading, time, urllib.request, urllib.error
import certifi
from pathlib import Path

import contextvars, contextlib
ROOT = Path(__file__).resolve().parent.parent
REAL_LEDGER = ROOT / "ledger.jsonl"
MOCK_LEDGER = ROOT / "state" / "mock_ledger.jsonl"   # mock runs use the SAME guard logic but a separate ledger, stage "mock" and cap WONDER_MOCK_CAP_USD (default 5)
LEDGER = REAL_LEDGER                                   # kept for callers/tests that monkeypatch it
_TAGS = contextvars.ContextVar("wonder_tags", default={})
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


def _ledger_path():
    return MOCK_LEDGER if mock() else LEDGER


@contextlib.contextmanager
def tag(**kw):
    """Attribute every ledger row inside the block to an edition / department / asset (cost attribution). Nesting merges."""
    tok = _TAGS.set({**_TAGS.get(), **{k: v for k, v in kw.items() if v is not None}})
    try:
        yield
    finally:
        _TAGS.reset(tok)


FAULTS = []   # failure injection for tests: [{"match": "chat:director", "times": 1, "exc": RuntimeError("...")}] (mock mode only)


def _fault(label):
    if not mock():
        return
    for f in FAULTS:
        if f["match"] in label and f["times"] > 0:
            f["times"] -= 1
            raise f["exc"]


_LOCK = threading.Lock()
AUTH = ROOT / "authorized.json"


def ledger_rows(stage=None):
    lp = _ledger_path()
    if not lp.exists():
        return []
    rows = []
    for l in lp.read_text().splitlines():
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
    """Append one ledger row. Cross-process safe (flock). Rows carry edition/department/asset tags, and `estimated` when cost was not reported by the provider."""
    import fcntl
    row.setdefault("ts", time.time())
    row.setdefault("stage", "mock" if mock() else os.environ.get("WONDER_STAGE", "none"))
    for k, v in _TAGS.get().items():
        if row.get(k) is None:
            row[k] = v
    line = json.dumps(row) + "\n"
    lp = _ledger_path(); lp.parent.mkdir(parents=True, exist_ok=True)
    with _LOCK, open(str(lp) + ".lock", "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        with open(lp, "a") as f:
            f.write(line)


def spent_upper(stage=None, **match) -> float:
    """Conservative spend: measured cost, plus the possible cost of failed calls whose billing is unknown (timeouts etc.). Optional exact-match filters, e.g. edition='e1'."""
    t = 0.0
    for r in ledger_rows(stage):
        if all(r.get(k) == v for k, v in match.items()):
            t += float(r.get("cost") or 0) + (float(r.get("possible_cost") or 0) if r.get("failed") else 0.0)
    return round(t, 6)


def spent_kinds(**match):
    """{'chat': usd, 'image': usd, 'video': usd, ...} (measured+estimated, incl. failed exposure) for rows matching e.g. asset='x'. Used to cap critic spend vs generation spend."""
    out = {}
    for r in ledger_rows():
        if all(r.get(k) == v for k, v in match.items()):
            out[r.get("kind", "?")] = out.get(r.get("kind", "?"), 0.0) + float(r.get("cost") or 0) + (float(r.get("possible_cost") or 0) if r.get("failed") else 0.0)
    return out


def spent_by(key, stage=None, **match):
    out = {}
    for r in ledger_rows(stage):
        if all(r.get(k) == v for k, v in match.items()):
            out[r.get(key, "?")] = round(out.get(r.get(key, "?"), 0.0) + float(r.get("cost") or 0), 6)
    return out


def authorized_caps():
    if mock():
        try:
            return {"mock": float(os.environ.get("WONDER_MOCK_CAP_USD", "5"))}
        except ValueError:
            return {"mock": 0.0}
    try:
        return {k: float(v) for k, v in json.loads(AUTH.read_text()).items()}
    except (OSError, ValueError):
        return {}


class Truncated(RuntimeError):
    """Reply hit max_tokens. The partial text is preserved on .text and in state/raw/ (never silently discarded; the money was spent)."""
    def __init__(self, msg, text=""):
        super().__init__(msg); self.text = text


RES = ROOT / "state" / "reservations.json"


def _res_path():
    return RES.with_name("reservations_mock.json") if mock() else RES


def _res_read():
    p = _res_path()
    if not p.exists():
        return {}
    try:
        d = json.loads(p.read_text())
    except (OSError, ValueError):
        raise BudgetExceeded("Reservation file is corrupt: refusing to spend (fail closed). Inspect state/reservations*.json.")
    now = time.time()
    return {k: v for k, v in d.items() if now - v["ts"] < 1800}  # a crashed process's reservation expires after 30 min


def reserve(worst_case: float, label=""):
    """Refuse the call unless its stage is authorised and spent + ALL reserved worst-cases (every thread AND every process, via a file lock)
    + this call's worst-case stay under the stage cap and the global ceiling. Returns a ticket. worst_case is a true upper bound
    (prices.chat_worst_case / image_worst_case), not an estimate. Unknown limit: reasoning tokens might bill beyond max_tokens on some providers."""
    import fcntl
    w = max(float(worst_case), 0.0)
    stage = "mock" if mock() else os.environ.get("WONDER_STAGE", "none")
    caps = authorized_caps()
    cap = caps.get(stage, 0.0)
    env = None if mock() else os.environ.get("WONDER_SPEND_CAP_USD")      # mock mode is capped by WONDER_MOCK_CAP_USD only
    if env:
        try:
            e = float(env)
            cap = min(cap, e) if math.isfinite(e) else 0.0
        except ValueError:
            cap = 0.0
    if not (math.isfinite(cap) and cap > 0):
        raise BudgetExceeded(f"Stage '{stage}' is not authorised (authorized.json).")
    _res_path().parent.mkdir(exist_ok=True)
    with _LOCK, open(str(_res_path()) + ".lock", "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        res = _res_read()
        pend = sum(v["usd"] for v in res.values()); pend_stage = sum(v["usd"] for v in res.values() if v["stage"] == stage)
        if spent_upper(stage) + pend_stage + w > cap:
            raise BudgetExceeded(f"Stage {stage}: spent ${spent_upper(stage):.3f} + reserved ${pend_stage:.3f} + this call's worst case ${w:.3f} exceeds cap ${cap:.2f}.")
        if spent_upper() + pend + w > sum(caps.values()):
            raise BudgetExceeded("Global authorised ceiling would be exceeded.")
        t = f"{os.getpid()}-{time.time_ns()}"
        res[t] = {"usd": w, "stage": stage, "ts": time.time(), "label": label}
        _res_write(res)
        return t


def _res_write(res):
    p = _res_path(); tmp = p.with_name(p.name + f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(res)); os.replace(tmp, p)    # atomic: a crash never leaves a torn file


def release(ticket):
    import fcntl
    with _LOCK, open(str(_res_path()) + ".lock", "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        try:
            res = _res_read()
        except BudgetExceeded:
            return
        res.pop(ticket, None); _res_write(res)


def _post(path, body, timeout=300):
    key = os.environ["OPENROUTER_API_KEY"]
    req = urllib.request.Request(OPENROUTER + path, json.dumps(body).encode(),
                                 {"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=_CTX) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:  # never include headers (they hold the key)
        msg = f"OpenRouter {e.code}: {e.read()[:500]!r}".replace(key, "***")
        raise (ProviderRejected(msg) if 400 <= e.code < 500 and e.code not in (408, 429) else RuntimeError(msg)) from None


class ProviderRejected(RuntimeError):
    """HTTP 4xx (validation, auth, not found): the provider refused the request, so nothing was billed."""


def _get(url_or_path, timeout=120):
    key = os.environ["OPENROUTER_API_KEY"]
    url = url_or_path if url_or_path.startswith("http") else OPENROUTER + url_or_path
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {key}"})
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=_CTX) as r: return json.loads(r.read())
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"OpenRouter {e.code}: {e.read()[:300]!r}".replace(key, "***")) from None


def _download(url, out, timeout=300):
    key = os.environ.get("OPENROUTER_API_KEY", "")
    hdr = {"Authorization": f"Bearer {key}"} if url.startswith(OPENROUTER) else {}
    with urllib.request.urlopen(urllib.request.Request(url, headers=hdr), timeout=timeout, context=_CTX) as r: Path(out).write_bytes(r.read())
    return out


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
    from . import prices
    w = prices.chat_worst_case(model, len(system) + len(user), len(images), max_tokens)
    if w is None and mock():
        w = 0.01 + (len(system) + len(user)) / 2.5 * 3e-6 + max_tokens * 1e-5   # mock: unknown model still gets a worst case so the guard is exercised
    if w is None:
        raise BudgetExceeded(f"No price known for {model}: run `python -m wonder.prices` (refusing to guess).")
    ticket = reserve(w, f"{discipline}:{model}")
    try:
        if mock():
            return _mock_chat(model, system, user, images, discipline, edition, json_mode, min(w, est_cost) if est_cost else w * 0.3)
        return _chat(model, system, user, images, discipline, est_cost, edition, json_mode, max_tokens, effort, w)
    except Exception as e:
        log(kind="chat", model=model, discipline=discipline, edition=edition, cost=0.0, failed=True, possible_cost=0.0 if isinstance(e, Truncated) else w, error=type(e).__name__)
        raise
    finally:
        release(ticket)


MOCK_HANDLERS = {}   # discipline/role -> fn(user, images, system) -> str ; registered by wonder.fixtures (clearly labelled fixtures, not creative output)


def _mock_chat(model, system, user, images, discipline, edition, json_mode, w):
    _fault(f"chat:{discipline}")
    if not MOCK_HANDLERS:
        from . import fixtures; fixtures.install()
    h = MOCK_HANDLERS.get(discipline)
    text = h(user, images, system) if h else (json.dumps({"mock": True, "note": f"mock reply from {model}"}) if json_mode else f"[mock {model} reply]")
    log(kind="chat", model=model, discipline=discipline, edition=edition, cost=round(w, 6), estimated=True, mock=True)      # w = the caller's expected cost (est_cost), so mock budgets behave like realistic ones
    return text


def _chat(model, system, user, images, discipline, est_cost, edition, json_mode, max_tokens, effort, worst=None):
    content = [{"type": "text", "text": user}] + [_img_part(i) for i in images]
    body = {"model": model, "max_tokens": max_tokens, "usage": {"include": True}, "reasoning": {"effort": effort},
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": content}]}
    if json_mode:
        body["response_format"] = {"type": "json_object"}
    r = _post("/chat/completions", body)
    reported = r.get("usage", {}).get("cost")
    cost = float(reported or (worst if worst is not None else est_cost))
    ch = r["choices"][0]
    text = ch["message"].get("content") or ""
    raw = _save_raw(model, discipline, text, ch.get("finish_reason"))
    log(kind="chat", model=model, discipline=discipline, edition=edition, cost=cost, estimated=not reported, tokens=r.get("usage", {}), finish=ch.get("finish_reason"), raw=raw,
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
    from . import prices
    w = prices.image_worst_case(model)
    if w is None and mock():
        w = 0.05
    if w is None:
        raise BudgetExceeded(f"No worst-case price known for image model {model}: add it to wonder/prices.py IMAGE_CEILING (refusing to guess).")
    ticket = reserve(w, f"{discipline}:{model}")
    try:
        if mock():
            return _mock_media("image", model, prompt, out, discipline, edition, w, refs, exp=est_cost)
        return _image(model, prompt, out, discipline, w, refs, edition, params)
    except Exception as e:
        log(kind="image", model=model, discipline=discipline, edition=edition, cost=0.0, failed=True, possible_cost=w, error=type(e).__name__)
        raise
    finally:
        release(ticket)


MOCK_MEDIA = {}      # kind -> fn(prompt, out, refs, model) -> path ; installed by wonder.fixtures


def _mock_media(kind, model, prompt, out, discipline, edition, w, refs, exp=None, **kw):
    _fault(f"{kind}:{discipline}")
    h = MOCK_MEDIA.get(kind)
    if h is None:
        from . import fixtures; fixtures.install()
        h = MOCK_MEDIA[kind]
    path = h(prompt, out, refs, model, **kw)
    cost = round(min(w, exp) if exp else w * 0.3, 6)
    log(kind=kind, model=model, discipline=discipline, edition=edition, cost=cost, estimated=True, mock=True, file=str(path))
    return {"path": str(path), "cost": cost, "media_type": {"image": "image/png", "video": "video/mp4", "audio": "audio/wav"}[kind]}


VIDEO_CEILING_PER_S = {"default": 0.60}     # USD/second worst case, deliberately high; refine per model when verified (research/film-sound-capabilities.md)
AUDIO_CEILING_PER_CALL = {"default": 0.25}


def video(model, prompt, out, *, discipline, seconds=5, image=None, last_image=None, edition=None, **params):
    """Image-to-video / text-to-video gateway. REAL REQUEST SHAPE UNVERIFIED (providers use async jobs; to be confirmed at the first authorised probe):
    reserved at a per-second worst case, ledgered, estimated flag set when the provider reports no cost. Mock mode is fully functional."""
    out = Path(out); out.parent.mkdir(parents=True, exist_ok=True)
    w = VIDEO_CEILING_PER_S.get(model, VIDEO_CEILING_PER_S["default"]) * seconds
    ticket = reserve(w, f"{discipline}:{model}")
    try:
        if mock():
            return _mock_media("video", model, prompt, out, discipline, edition, w, [x for x in (image, last_image) if x], exp=0.04 * seconds, seconds=seconds)
        return _video_real(model, prompt, out, discipline, edition, w, seconds, image, last_image, params)
    except Exception as e:
        log(kind="video", model=model, discipline=discipline, edition=edition, cost=0.0, failed=True, possible_cost=0.0 if isinstance(e, ProviderRejected) else w, error=type(e).__name__)
        raise
    finally:
        release(ticket)


def _video_real(model, prompt, out, discipline, edition, w, seconds, image, last_image, params, poll_s=5.0, max_wait_s=900):
    """OpenRouter async video job (shape from the documented API, VERIFIED ON THE FIRST AUTHORISED PROBE): POST /videos -> id + polling_url -> poll to completed -> download unsigned_urls[0]. Real cost from usage.cost
    when reported, else the worst case. 4xx = rejected before billing (possible cost 0). A job that outlives max_wait_s keeps its worst-case exposure in the ledger (it may still bill)."""
    body = {"model": model, "prompt": prompt, "duration": int(seconds), "aspect_ratio": params.get("aspect_ratio", "16:9"), "resolution": params.get("resolution", "480p"), "generate_audio": bool(params.get("generate_audio", False))}
    frames = []
    if image: frames.append({"type": "image_url", "image_url": _img_part(image)["image_url"], "frame_type": "first_frame"})
    if last_image: frames.append({"type": "image_url", "image_url": _img_part(last_image)["image_url"], "frame_type": "last_frame"})
    if frames: body["frame_images"] = frames
    if params.get("input_references"): body["input_references"] = [_img_part(r) for r in params["input_references"]]
    job = _post("/videos", body); jid = job.get("id"); url = job.get("polling_url") or f"/videos/{jid}"; t0 = time.time(); st = job
    while st.get("status") not in ("completed", "failed", "cancelled", "expired"):
        if time.time() - t0 > max_wait_s: raise TimeoutError(f"video job {jid} not finished after {max_wait_s}s")
        time.sleep(poll_s); st = _get(url)
    if st.get("status") != "completed": raise RuntimeError(f"video job {jid} {st.get('status')}")
    urls = st.get("unsigned_urls") or []
    if not urls: raise RuntimeError(f"video job {jid} completed without a download URL")
    path = _download(urls[0], str(out) + ".mp4"); rep = (st.get("usage") or {}).get("cost")
    cost = float(rep) if rep is not None else w
    log(kind="video", model=model, discipline=discipline, edition=edition, cost=cost, estimated=rep is None, job=jid, file=str(path), seconds=seconds)
    return {"path": str(path), "cost": cost, "media_type": "video/mp4"}


def audio(model, prompt, out, *, discipline, seconds=8, edition=None, **params):
    """Sound-effect / music generation gateway (same status as video(): shape unverified; mock works)."""
    out = Path(out); out.parent.mkdir(parents=True, exist_ok=True)
    if not mock(): raise NotImplementedError("Real audio provider adapter is not wired until the request shape is verified in an authorised probe.")
    w = AUDIO_CEILING_PER_CALL.get(model, AUDIO_CEILING_PER_CALL["default"])
    ticket = reserve(w, f"{discipline}:{model}")
    try:
        if mock():
            return _mock_media("audio", model, prompt, out, discipline, edition, w, [], seconds=seconds)
        raise NotImplementedError("Real audio provider adapter is not wired until the request shape is verified in an authorised probe.")
    except Exception as e:
        log(kind="audio", model=model, discipline=discipline, edition=edition, cost=0.0, failed=True, possible_cost=w, error=type(e).__name__)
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
    reported = r.get("usage", {}).get("cost")
    cost = float(reported or est_cost)
    log(kind="image", model=model, discipline=discipline, edition=edition, cost=cost, estimated=not reported, params=params, file=str(path.relative_to(ROOT)) if ROOT in path.parents else str(path))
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
    stage = "mock" if mock() else os.environ.get("WONDER_STAGE", "none")
    eff = caps.get(stage, 0.0)
    if env:
        try: eff = min(eff, float(env))
        except ValueError: eff = 0.0
    return {"stage": stage, "authorized_caps": caps, "effective_cap_for_stage": eff, "spent_stage": spent(stage), "spent_total": spent(), "warnings": warn,
            "limitation": "Hard per-call worst-case reservation (tokens in x price + max_tokens x price x1.25). Not covered: a provider billing reasoning tokens beyond max_tokens, or price changes since the last refresh. A true hard stop is a spend limit set on the OpenRouter key itself (owner action)."}


if __name__ == "__main__":
    print(json.dumps(preflight(), indent=1))

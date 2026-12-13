"""WONDER'S PRODUCTION TOOLKIT: the existing capabilities exposed as plain callable functions (one registry, JSON-schema described) for Wonder's OpenRouter
director, for tests and for the CLI (`python -m wonder.toolkit <tool> '<json args>'`).

Rules enforced HERE, deterministically, whatever the model asks:
 * Every paid call goes through wonder/llm.py (stage cap, reservations, ledger). Tools never see or return secrets.
 * Files: the director reads only knowledge/ and editions/; it writes only inside the edition it is working on, through the versioned store.
 * The Wonder wordmark, edition labels, titles and lettering are applied by code (present / barrier / type), never by an image model.
 * Supplier facts come only from the catalogue (garments.py); unknown = "needs confirmation". Mockups are labelled indicative.
 * The independent critic is a different model family from the director (checked here).
 * Nothing here publishes, orders, uploads or writes to Shopify, Apliiq, Meta or Notion. Owner approval happens only in HQ.
A tool returns a JSON-able dict; the key "_images" ([(path, label)]) asks the operator to SHOW those images to the director."""
import fcntl, json, os, re, shutil, time, uuid
from pathlib import Path
from . import llm, models
from .store import Store

ROOT = Path(__file__).resolve().parent.parent
EDITIONS, KNOW = ROOT / "editions", ROOT / "knowledge"
SETTINGS = ROOT / "settings.json"
FONT = ROOT / "brand" / "fonts" / "playfairdisplay_PlayfairDisplay-Italic[wght].ttf"
CONFIRM = "needs confirmation"
REG = {}


class ToolError(ValueError):
    """A refused or invalid tool call: reported back to the director as an error result, never a crash."""


def settings():
    return json.loads(SETTINGS.read_text())


def family(model):
    return (models.TEXT.get(model) or {}).get("family") or str(model).split("/")[0]


def tool(name, desc, props=None, required=(), cost="free"):
    """cost: 'free' (local, deterministic), 'paid' (a model call through llm.py's spend guard) or 'paid when ...' (depends on arguments)."""
    def deco(fn):
        REG[name] = {"fn": fn, "cost": cost, "spec": {"type": "function", "function": {"name": name, "description": desc,
                     "parameters": {"type": "object", "properties": props or {}, "required": list(required), "additionalProperties": False}}}}
        return fn
    return deco


S_, N_, B_, I_ = {"type": "string"}, {"type": "number"}, {"type": "boolean"}, {"type": "integer"}
L_ = lambda t=S_: {"type": "array", "items": t}
O_ = {"type": "object"}
ED = {"type": "string", "description": "edition id"}
AS = {"type": "string", "description": "asset id: lowercase letters, digits, underscore"}


def specs():
    return [v["spec"] for v in REG.values()]


class Ctx:
    """Who is calling: the session (attribution, session cap), the director model (critic-family rule) and, inside an operator session, the declared task
    mode and whether the owner delegated selection (contracts.py). enforce=False for owner/engineer use from the shell."""
    def __init__(self, session=None, director=None, cap_usd=None, mode=None, delegated=False, enforce=False):
        self.session = session; self.director = director or settings()["director"]["model"]; self.cap_usd = cap_usd
        self.mode = mode; self.delegated = delegated; self.enforce = enforce


READ_ONLY = {"knowledge_index", "knowledge_read", "knowledge_search", "references", "register_read", "inspect", "edition_read", "spend_status", "analytics_summary", "garments_search"}


def _gate(name, args, ctx):
    """Deterministic operating rules (Notion pages 05 and 12). Creative choices are never gated."""
    from . import contracts
    if not ctx.enforce: return None
    if not ctx.mode and name not in READ_ONLY:
        return "declare the task first with task_declare (mode, target, deliverable): reading knowledge, references and the register is allowed before that"
    if ctx.mode and not contracts.MODES[ctx.mode]["paid_media"]:
        if name in ("image_generate", "image_edit", "render_make") or (name == "film_make" and args.get("method") == "generate"):
            return f"'{ctx.mode}' mode makes no paid media (page 05); ask the owner (ask_owner) if visuals are wanted, or declare the task again"
    if name == "edition_create" and args.get("stage") == "production" and not ctx.delegated:
        return "full production needs the owner's selection (HQ 'Select for production') or explicit delegation of selection for this session (page 12)"
    return None


def call(name, args, ctx=None):
    """Run one tool. Never raises for a bad call: returns {'error': ...} so the director can correct itself."""
    ctx = ctx or Ctx()
    if name not in REG: return {"error": f"unknown tool {name}"}
    if not isinstance(args, dict): return {"error": "arguments must be a JSON object"}
    allowed = REG[name]["spec"]["function"]["parameters"]["properties"]
    extra = [k for k in args if k not in allowed]
    if extra: return {"error": f"unknown argument(s) {extra} for {name}"}
    miss = [k for k in REG[name]["spec"]["function"]["parameters"]["required"] if k not in args]
    if miss: return {"error": f"missing argument(s) {miss} for {name}"}
    refused = _gate(name, args, ctx)
    if refused: return {"error": "refused: " + refused}
    try:
        with llm.tag(session=ctx.session, edition=args.get("edition"), tool=name):
            out = REG[name]["fn"](ctx, **args)
    except (llm.BudgetExceeded, llm.OutOfCredits):
        raise                                 # the operator pauses the session; it is not the director's to work around
    except Exception as e:                    # any other failure is reported to the director, never a crash of the session
        out = {"error": f"{type(e).__name__}: {str(e)[:400]}"}
    if args.get("edition") and _is_op(args["edition"]):
        _log(args["edition"], {"ts": time.time(), "session": ctx.session, "tool": name, "args": _short(args), "result": _short({k: v for k, v in out.items() if k != "_images"})})
    return out


def _short(o, n=600):
    s = json.dumps(o, default=str); return json.loads(s) if len(s) <= n else s[:n] + "..."


# ------------------------------------------------------------------ editions, drafts, paths
def _is_op(eid):
    return bool(re.fullmatch(r"[a-z0-9][a-z0-9-]{1,60}", str(eid))) and (EDITIONS / eid / "draft.json").exists()


def _edir(eid):
    if not _is_op(eid): raise ToolError(f"'{eid}' is not a Wonder operator edition (create one with edition_create)")
    return EDITIONS / eid


def _log(eid, row):
    with open(EDITIONS / eid / "log.jsonl", "a") as f: f.write(json.dumps(row, default=str) + "\n")


def draft(eid):
    return json.loads((_edir(eid) / "draft.json").read_text())


def _save_draft(eid, d):
    p = _edir(eid) / "draft.json"; tmp = p.with_name(f"draft.{os.getpid()}.tmp"); d["updated"] = time.time()
    tmp.write_text(json.dumps(d, indent=1)); os.replace(tmp, p)


def _edit(eid, fn):
    lk = open(_edir(eid) / ".draft.lock", "w"); fcntl.flock(lk, fcntl.LOCK_EX)
    try:
        d = draft(eid); r = fn(d); _save_draft(eid, d); return r
    finally:
        lk.close()


def _aid(a):
    a = str(a or "").strip().lower()
    if not re.fullmatch(r"[a-z0-9][a-z0-9_]{0,47}", a): raise ToolError(f"bad asset id '{a}': use lowercase letters, digits and underscores")
    return a


def media_path(eid, ref):
    """Resolve a media reference: 'asset', 'asset@v3', 'other-edition:asset', or a file under knowledge/ (read-only references)."""
    ref = str(ref)
    if ref.startswith("knowledge/"):
        p = (ROOT / ref).resolve()
        if not p.is_relative_to(KNOW.resolve()) or not p.is_file(): raise ToolError(f"no such reference file {ref}")
        return p
    if ref.startswith("projects/"):                  # the owner's mood-board uploads for a Studio project: read-only
        p = (ROOT / ref).resolve()
        if not p.is_relative_to((ROOT / "projects").resolve()) or "/refs/" not in ref or not p.is_file(): raise ToolError(f"no such mood-board image {ref}")
        return p
    if ref.startswith("editions/"):                  # rendered files (profile views, grids) inside an edition folder: read-only
        p = (ROOT / ref).resolve()
        if not p.is_relative_to(EDITIONS.resolve()) or not p.is_file() or p.suffix.lower() not in (".jpg", ".jpeg", ".png", ".webp"): raise ToolError(f"no such image file {ref}")
        return p
    e, a = (ref.split(":", 1) if ":" in ref else (eid, ref))
    a, n = (a.split("@v", 1) if "@v" in a else (a, None))
    S = Store(_edir(e)); p = S.path(_aid(a), int(n) if n else None)
    if not p: raise ToolError(f"asset '{ref}' has no media yet")
    return p


def _store(eid): return Store(_edir(eid))


def _put(eid, aid, kind, brief, src, *, model="", tool="", cost=0.0, estimated=False, provenance=None, rights=None, ext=None, parents=()):
    S = _store(eid); aid = _aid(aid); S.put_asset(aid, kind, brief, parents=[p for p in parents if p in S.ids()], rights=rights, department="operator")
    v = S.add_version(aid, src=src, ext=ext or Path(src).suffix, model=model, tool=tool, cost=cost, estimated=estimated, provenance=provenance or {}, make_head=True)
    return {"asset": aid, "version": v["n"], "path": str(S.path(aid).relative_to(ROOT))}


def _tmp(eid, name):
    d = _edir(eid) / "work"; d.mkdir(exist_ok=True); return d / f"{name}_{uuid.uuid4().hex[:8]}"


def _session_guard(ctx, worst):
    """Session cap (owner-set per session) on top of the stage cap llm.py always enforces."""
    if ctx.session and ctx.cap_usd is not None:
        spent = llm.spent_upper(session=ctx.session)
        if spent + worst > ctx.cap_usd: raise llm.BudgetExceeded(f"session cap ${ctx.cap_usd:.2f} reached (spent ${spent:.3f}; this call could cost ${worst:.3f})")


# ------------------------------------------------------------------ knowledge
TEXT_EXT = (".md", ".json", ".txt")


@tool("knowledge_index", "Wonder's institutional knowledge. FIRST the Notion snapshot (the owner's authoritative guidance: pages 00-12, its revision and the task routing table), then the repository's own knowledge files (research, vocabulary, catalogue, typography...). Read with knowledge_read.",
      {"folder": {"type": "string", "description": "optional sub-folder of knowledge/, e.g. 'research' or 'vocabulary'"}})
def knowledge_index(ctx, folder=""):
    from . import notion
    base = (KNOW / folder).resolve()
    if not base.is_relative_to(KNOW.resolve()) or not base.is_dir(): raise ToolError("no such knowledge folder")
    files = [p for p in sorted(base.rglob("*")) if p.is_file() and p.suffix in TEXT_EXT and "wiki_cache" not in p.parts and "archive" not in p.parts and "notion" not in p.relative_to(KNOW).parts[:1]]
    ix = notion.index()
    return {"notion": {"status": notion.status(), "pages": [{"page": p["number"], "title": p["title"], "path": p["file"]} for p in ix["pages"]], "routing": ix["routing"]} if ix else notion.status(),
            "files": [{"path": str(p.relative_to(ROOT)), "kb": round(p.stat().st_size / 1024, 1)} for p in files][:400]}


@tool("knowledge_read", "Read one knowledge file: a Notion page by number ('05', 'notion:09', 'home') or any text file under knowledge/. Long files come in parts: pass offset (characters) to continue.",
      {"path": S_, "offset": I_}, ["path"])
def knowledge_read(ctx, path, offset=0):
    from . import notion
    path = notion.resolve(path) or str(path)
    p = (ROOT / str(path)).resolve()
    if not p.is_relative_to(KNOW.resolve()) or not p.is_file() or p.suffix not in TEXT_EXT: raise ToolError("only text files under knowledge/ can be read")
    n = min(12000, int((settings()["session"]["tool_result_chars"] - 600) / 1.2))       # a part always fits in one tool result (JSON escaping included)
    t = p.read_text(errors="replace"); chunk = t[int(offset):int(offset) + n]
    return {"path": str(path), "text": chunk, "next_offset": int(offset) + n if int(offset) + n < len(t) else None, "chars": len(t)}


@tool("knowledge_search", "Case-insensitive search across knowledge/ text files. Returns matching lines with file paths.", {"query": S_, "limit": I_}, ["query"])
def knowledge_search(ctx, query, limit=40):
    q = str(query).lower().strip()
    if len(q) < 2: raise ToolError("query too short")
    hits = []
    for p in sorted(KNOW.rglob("*")):
        if p.is_file() and p.suffix in TEXT_EXT and "wiki_cache" not in p.parts and "archive" not in p.parts and p.stat().st_size < 3_000_000:
            for i, line in enumerate(p.read_text(errors="replace").splitlines(), 1):
                if q in line.lower():
                    hits.append({"path": str(p.relative_to(ROOT)), "line": i, "text": line.strip()[:300]})
                    if len(hits) >= int(limit): return {"hits": hits, "truncated": True}
    return {"hits": hits, "truncated": False}


@tool("references", "The owner's visual references (positive and negative, with notes) and the approved reference editions. Set show=true to SEE a selection (up to 8 images).",
      {"polarity": {"type": "string", "enum": ["positive", "negative", "all"]}, "show": B_, "ids": L_()})
def references(ctx, polarity="all", show=False, ids=None):
    man = json.loads((KNOW / "references" / "manifest.json").read_text()); rows = man if isinstance(man, list) else man.get("references", man.get("items", []))
    out = []
    for r in rows:
        if not isinstance(r, dict): continue
        pol = r.get("polarity") or ("negative" if r.get("negative") else "positive")
        if polarity != "all" and pol != polarity: continue
        f = r.get("file") or r.get("path")
        out.append({"id": r.get("id") or Path(str(f)).stem, "file": f"knowledge/references/{Path(str(f)).name}" if f and not str(f).startswith("knowledge/") else f, "polarity": pol, "note": " ".join(str(x) for x in (r.get("shows"), r.get("owner_note") or r.get("note")) if x)})
    from . import profile
    eds = [{"id": e["id"], "title": e["title"], "tiles": [str(Path(t["file"]).relative_to(ROOT)) for t in e["tiles"]]} for e in profile.reference_editions()]
    res = {"references": out, "reference_editions": eds}
    if show:
        pick = [r for r in out if not ids or r["id"] in ids][:8]
        res["_images"] = [(str(ROOT / r["file"]), f"{r['id']} ({r['polarity']}): {r['note'][:120]}") for r in pick if r.get("file") and (ROOT / r["file"]).exists()]
    return res


@tool("register_read", "The Edition Register (Notion page 11, kept with the actual files): every past edition, exploration and approved reference with status, lessons, creative record, owner decisions and the real images. Check it before committing to a premise (compare mechanism, subject, setting, visual grammar, apparel motif; note nearest similarities). show=true lets you SEE the matching work (up to 8 images). Also returns recent dated lessons.",
      {"query": S_, "show": B_, "ids": L_()})
def register_read(ctx, query="", show=False, ids=None):
    from . import hq, register
    out = []
    for e in register.entries(query or None):
        if ids and e["id"] not in ids: continue
        row = {k: e.get(k) for k in ("id", "title", "kind", "status", "images")} | {"creative": e.get("creative", {}), "where": e.get("ops", {}).get("where") or e.get("ops", {}).get("manifest"),
               "history": e.get("history", [])[-4:]}
        if _is_op(e["id"]) and (EDITIONS / e["id"] / "edition.json").exists(): row["owner_decisions"] = {k: {"verdict": v["verdict"], "note": v.get("note", "")[:200]} for k, v in hq.state(e["id"])["decisions"].items()}
        out.append(row)
    fb = ROOT / "taste" / "feedback.jsonl"
    res = {"entries": out, "lessons": register.lessons(30), "recent_owner_feedback": [json.loads(l) for l in fb.read_text().splitlines()[-20:]] if fb.exists() else []}
    if show:
        pics = [(ROOT / f, f"{e['title']} ({e['status']})") for e in out for f in e["images"][:2] if (ROOT / f).exists()][:8]
        res["_images"] = [(str(p), lab) for p, lab in pics]
    return res


@tool("register_update", "Record this edition in the Edition Register at meaningful milestones: its creative record (premise, lenses, subjects, settings, emotional_register, traditions, palette, compositions, formats, barrier, products, apparel_motifs, nearest_similar, differences, rejected_alternatives, lessons, avoid_repeating). Status, manifest, previews and cost are kept by code; history is appended, never rewritten.",
      {"edition": ED, "fields": O_, "note": S_}, ["edition", "fields"])
def register_update(ctx, edition, fields, note=""):
    from . import register
    d = draft(_edir(edition) and edition)
    e = register.update(edition, title=d.get("title"), kind="edition", creative=fields, note=note, by=f"director ({ctx.session or 'shell'})",
                        status=None if register.get(edition) else register.status_of(edition))
    return {"ok": True, "entry": {k: e[k] for k in ("id", "status")}}


@tool("lesson_record", "Record a durable lesson for Wonder's institutional learning (Notion page 12): what was observed, the outcome, the reusable lesson, an open question. label: owner decision | verified result | hypothesis | historical report | proposed method. Never infer owner taste from model criticism.",
      {"lesson": S_, "observation": S_, "outcome": S_, "label": {"type": "string", "enum": ["owner decision", "verified result", "hypothesis", "historical report", "proposed method"]}, "edition": S_, "open_question": S_}, ["lesson", "label"])
def lesson_record(ctx, lesson, label, observation="", outcome="", edition=None, open_question=""):
    from . import register
    return {"ok": True, "recorded": register.learn(lesson, observation, label, edition=edition, session=ctx.session, outcome=outcome, open_question=open_question)}


# ------------------------------------------------------------------ looking
@tool("inspect", "SEE images (up to 8): your own outputs (asset ids), other editions' assets ('edition:asset'), or reference files under knowledge/. Use it before deciding anything about an image.",
      {"edition": ED, "media": L_(), "note": S_}, ["media"])
def inspect(ctx, media, edition=None, note=""):
    from .tools import media as M, sheet, film, sound
    media = list(media)[:8]; imgs, facts = [], {}
    def tmp(n):                                       # keep the extension: ffmpeg picks the format from it
        stem, ext = n.rsplit(".", 1)
        if edition: return str(_tmp(edition, stem)) + "." + ext
        (ROOT / "state" / "tmp").mkdir(parents=True, exist_ok=True); return str(ROOT / "state" / "tmp" / f"{stem}_{uuid.uuid4().hex[:8]}.{ext}")
    for m in media:
        p = media_path(edition, m)
        if p.suffix.lower() in (".mp4", ".mov", ".webm"):            # a film: frames ACROSS TIME and its sound, never just a cover frame (page 07)
            pr = M.probe(p); n = 6; dur = pr["seconds"] or 0
            frames = [film.frame_at(p, round(dur * (k + 0.5) / n, 2), tmp(f"insp_{_aid(str(m).split(':')[-1].split('@')[0])}_{k}.jpg")) for k in range(n)] if dur else []
            frames = [f for f in frames if f and Path(f).exists()]
            if frames:
                cs = tmp(f"insp_{_aid(str(m).split(':')[-1].split('@')[0])}_sheet.jpg"); sheet.contact_sheet([(f, f"{dur * (k + 0.5) / n:.1f}s") for k, f in enumerate(frames)], cs, cols=3, cell=360)
                imgs.append((str(cs), f"{m}: {len(frames)} frames across {dur:.1f}s"))
            facts[str(m)] = {"seconds": dur, "has_audio": pr["has_audio"], **(sound.measure(p) if pr["has_audio"] else {}), "frames_seen": len(frames)}
        elif p.suffix.lower() in (".wav", ".mp3", ".m4a", ".aac"):
            pr = M.probe(p); facts[str(m)] = {"seconds": pr["seconds"], **sound.measure(p), "note": "audio is measured, not heard: judge it by its plan and these levels, or say so"}
        else:
            imgs.append((str(p), str(m)))
    return {"shown": media, **({"media_facts": facts} if facts else {}), "_images": imgs}


# ------------------------------------------------------------------ editions
@tool("edition_create", "Start a new edition (a proposal first). Returns its id. Everything you make for it is versioned in its store.",
      {"title": S_, "stage": {"type": "string", "enum": ["proposal", "asset", "production"], "description": "proposal (default), asset (a single-asset task: no edition gates), production (only with the owner's delegation)"}}, ["title"])
def edition_create(ctx, title, stage="proposal"):
    from . import notion
    slug = re.sub(r"[^a-z0-9]+", "-", str(title).lower()).strip("-")[:40] or "edition"
    eid = f"{slug}-{uuid.uuid4().hex[:5]}"; d = EDITIONS / eid; d.mkdir(parents=True)
    _save_draft_new(d, {"id": eid, "operator": True, "stage": stage, "title": str(title)[:120], "created": time.time(), "sessions": [ctx.session] if ctx.session else [],
                        "pieces": [], "products": [], "barrier": {}, "films": [], "critiques": [], "process_notes": [],
                        "knowledge_revision": (notion.status() or {}).get("revision")})
    Store(d)
    return {"edition": eid}


def _save_draft_new(d, data):
    (d / "draft.json").write_text(json.dumps(data, indent=1))


FIELDS = {"title", "tagline", "premise", "overview", "art_direction", "palette", "typography", "consumer_experience", "rationale", "production_estimate"}


@tool("edition_update", "Set the edition's words: title, tagline, premise, overview, art_direction, rationale, consumer_experience, palette (list of #hex), typography ({use: font}), production_estimate (proposals: {usd, basis}). Also add a process note (what you tried, rejected and why: the owner reads it).",
      {"edition": ED, "fields": O_, "process_note": S_}, ["edition"])
def edition_update(ctx, edition, fields=None, process_note=""):
    bad = [k for k in (fields or {}) if k not in FIELDS]
    if bad: raise ToolError(f"unknown field(s) {bad}; allowed: {sorted(FIELDS)}")
    def f(d):
        d.update({k: v for k, v in (fields or {}).items()})
        if process_note: d["process_notes"].append({"ts": time.time(), "session": ctx.session, "note": str(process_note)[:3000]})
        return {"ok": True}
    return _edit(edition, f)


@tool("edition_read", "The edition's current draft: words, placed pieces, products, barrier, films, critiques, and every asset with its versions.", {"edition": ED}, ["edition"])
def edition_read(ctx, edition):
    S = _store(edition)
    return {"draft": draft(edition), "assets": {i: {"kind": S.asset(i)["kind"], "head": S.asset(i)["head"], "status": S.asset(i)["status"], "versions": len(S.versions(i))} for i in S.ids()}}


# ------------------------------------------------------------------ making images
def _gen_image(ctx, edition, asset, prompt, model, refs, aspect_ratio, kind, brief_extra=None, tool_name="image", resolution=None):
    s = settings(); from . import prices
    w = prices.image_worst_case(model) or (0.05 if llm.mock() else None)
    if w is None: raise ToolError(f"no worst-case price known for {model}: pick a model listed in settings.json image.alternatives")
    _session_guard(ctx, w)
    ref_paths = [str(media_path(edition, r)) for r in (refs or [])][:6]
    out = _tmp(edition, _aid(asset)); params = {k: v for k, v in (("aspect_ratio", aspect_ratio), ("resolution", resolution)) if v}
    r = llm.image(model, str(prompt), str(out), discipline="operator", est_cost=w * 0.5, refs=ref_paths, edition=edition, **params)
    rights = (models.IMAGE.get(model) or models.VECTOR.get(model) or {}).get("rights", CONFIRM)
    res = _put(edition, asset, kind, {"prompt": str(prompt)[:4000], "model": model, "refs": refs or [], **(brief_extra or {})}, r["path"], model=model, tool=tool_name, cost=r["cost"],
               estimated=llm.mock(), provenance={"prompt": str(prompt)[:4000], "refs": refs or [], "params": params}, rights={"model_terms": rights, "status": "experimental (not commercially cleared)"})
    res["cost"] = r["cost"]; res["_images"] = [(str(ROOT / res["path"]), f"{res['asset']} v{res['version']}")]
    return res


@tool("image_generate", "Generate an image with a specialised image model (default from settings.json; pass model to choose another). Re-using an asset id adds a new VERSION (earlier ones are kept). refs: media to condition on (asset ids or knowledge/ reference files). You SEE the result. Never ask an image model to write the Wonder wordmark, titles or lettering: code applies those.",
      {"edition": ED, "asset": AS, "prompt": S_, "model": S_, "refs": L_(), "aspect_ratio": {"type": "string", "description": "e.g. 4:5, 3:4, 1:1, 16:9, 21:9"},
       "kind": {"type": "string", "enum": ["still", "panorama", "plate", "texture", "keyframe"]}, "resolution": {"type": "string", "enum": ["1K", "2K", "4K"], "description": "print plates need enough pixels: 4K costs more"}},
      ["edition", "asset", "prompt"], cost="paid")
def image_generate(ctx, edition, asset, prompt, model=None, refs=None, aspect_ratio=None, kind="still", resolution=None):
    return _gen_image(ctx, edition, asset, prompt, model or settings()["image"]["default"], refs, aspect_ratio, kind, resolution=resolution)


@tool("image_edit", "Edit an existing image with an editing model: the source asset's current version plus your instruction (plus optional extra refs). Result becomes a new version of `asset` (may be the same id as the source).",
      {"edition": ED, "asset": AS, "source": S_, "instruction": S_, "model": S_, "refs": L_(), "aspect_ratio": S_}, ["edition", "asset", "source", "instruction"], cost="paid")
def image_edit(ctx, edition, asset, source, instruction, model=None, refs=None, aspect_ratio=None):
    return _gen_image(ctx, edition, asset, instruction, model or settings()["image"]["edit"], [source] + list(refs or []), aspect_ratio, _store(edition).asset(_aid(asset))["kind"] if _store(edition).asset(_aid(asset)) else "still",
                      {"edited_from": source}, "image_edit")


@tool("image_finish", "Deterministic photographic/print finishing (free): a tradition recipe (e.g. kodachrome, portra, trix, cyanotype, offset_litho, riso, linocut, engraving, gouache, newspaper, crt, bloom) at a strength 0..1. Adds a new version.",
      {"edition": ED, "asset": AS, "recipe": S_, "strength": N_}, ["edition", "asset", "recipe"])
def image_finish(ctx, edition, asset, recipe, strength=0.8):
    from .tools import recipes
    if recipe not in recipes.RECIPES: raise ToolError(f"unknown recipe; available: {sorted(recipes.RECIPES)}")
    src = media_path(edition, asset); out = Path(str(_tmp(edition, _aid(asset))) + ".jpg")
    recipes.apply(recipe, str(src), str(out), strength=max(0.0, min(1.0, float(strength))))
    a = _store(edition).asset(_aid(asset))
    res = _put(edition, asset, a["kind"], {**a["brief"], "finish": recipe}, out, tool=f"finish:{recipe}", provenance={"finish": recipe, "strength": strength, "from": str(src.relative_to(ROOT))})
    res["_images"] = [(str(ROOT / res["path"]), f"{asset} finished ({recipe})")]; return res


@tool("choose_version", "Make an earlier version the current one (nothing is deleted).", {"edition": ED, "asset": AS, "version": I_, "why": S_}, ["edition", "asset", "version", "why"])
def choose_version(ctx, edition, asset, version, why):
    _store(edition).set_head(_aid(asset), int(version), str(why)[:500], by=f"director:{ctx.session}"); return {"ok": True}


@tool("set_status", "Record your verdict on an asset: accepted (good enough to show the owner), held (not good enough; kept for the record) or rejected.",
      {"edition": ED, "asset": AS, "status": {"type": "string", "enum": ["accepted", "held", "rejected"]}, "why": S_}, ["edition", "asset", "status", "why"])
def set_status(ctx, edition, asset, status, why):
    _store(edition).set_status(_aid(asset), status, str(why)[:1000]); return {"ok": True}


# ------------------------------------------------------------------ presentation and curation
@tool("place", "Place a piece in the edition's publication (or change/omit it). role: hero, post, film or omit. presentation: {mode: full_bleed|thin_border|framed|typographic, signature: small|none, corner: br|bl|tr|tl, border: 0.008-0.025, caption (framed), text + paper/ink hex (typographic)}. "
      "A typographic piece needs no source image: give a new asset id and presentation.text. You SEE the presented post (rendered by code, including any signature).",
      {"edition": ED, "asset": AS, "role": {"type": "string", "enum": ["hero", "post", "film", "omit"]}, "order": I_, "caption": S_, "alt": S_, "purpose": S_, "presentation": O_}, ["edition", "asset", "role"])
def place(ctx, edition, asset, role, order=None, caption="", alt="", purpose="", presentation=None):
    from .tools import present
    aid = _aid(asset); S = _store(edition); spec = present.normalize(presentation or {}); post = None
    if role in ("hero", "post"):
        if spec["mode"] == "typographic":
            if not str(spec.get("text", "")).strip(): raise ToolError("a typographic piece needs presentation.text")
            out = Path(str(_tmp(edition, aid)) + ".jpg"); present.present(None, out, spec)
            if not S.asset(aid) or S.asset(aid)["kind"] == "typepost":
                _put(edition, aid, "typepost", {"text": spec["text"]}, out, tool="present.typographic", provenance={"lettering": "code"})
        elif not S.path(aid): raise ToolError(f"asset {aid} has no image yet")
        post = _edir(edition) / "assets" / "posts" / f"{aid}.jpg"
        present.present(S.path(aid) if spec["mode"] != "typographic" else None, post, spec)
        if S.asset(aid)["status"] in ("pending", "built"): S.set_status(aid, "accepted", f"placed in the publication as {role} by the director")
    def f(d):
        nonlocal order
        was = next((p["order"] for p in d["pieces"] if p["asset"] == aid), None)        # re-placing keeps the post's place in the grid (the owner calls posts by number)
        if order is None and was is not None: order = was
        d["pieces"] = [p for p in d["pieces"] if p["asset"] != aid]
        if role != "omit":
            d["pieces"].append({"asset": aid, "role": role, "order": int(order) if order is not None else len(d["pieces"]) + 1, "caption": str(caption)[:2200], "alt": str(alt)[:500],
                                "purpose": str(purpose)[:600], "presentation": spec})
        d["pieces"].sort(key=lambda p: p["order"])
        return {"placed": [p["asset"] for p in d["pieces"]]}
    r = _edit(edition, f)
    if post: r["_images"] = [(str(post), f"{aid} as presented ({spec['mode']}, signature {spec['signature']})")]
    return r


@tool("barrier_make", "Make the Chapter Barrier (Wonder's signature format): a wide panorama asset is lettered BY CODE (wordmark, edition label, title in the middle panel only) and sliced into three contiguous profile tiles. You SEE the result.",
      {"edition": ED, "panorama": AS, "title": S_, "edition_label": S_, "idea": S_}, ["edition", "panorama", "title"])
def barrier_make(ctx, edition, panorama, title, edition_label="", idea=""):
    from .tools import brand, barrier
    pano = media_path(edition, panorama); out = Path(str(_tmp(edition, "barrier")) + ".png")
    rep = brand.finish_barrier(pano, out, title=str(title)[:80], edition_label=str(edition_label)[:40], font_path=FONT)
    pd = _edir(edition) / "assets" / "barrier"; shutil.rmtree(pd, ignore_errors=True); panels = barrier.slice_barrier(out, pd)
    res = _put(edition, "barrier_final", "barrier", {"title": title, "panorama": panorama}, out, tool="brand.finish_barrier+slice", provenance={"lettering": "code", "panels": [str(p) for p in panels], "placement": rep}, parents=[_aid(panorama)])
    _edit(edition, lambda d: d.update(barrier={"panorama": _aid(panorama), "title": title, "edition_label": edition_label, "idea": idea, "panels": [str(Path(p).relative_to(_edir(edition))) for p in panels]}))
    res["_images"] = [(str(out), "Chapter Barrier, finished")]; return res


def edition_tiles(e):
    """One edition's profile tiles, newest first: its Chapter Barrier opens a row (it is posted last, so it sits on top), then its posts in order."""
    d = draft(e); ed = _edir(e); tiles = []
    if d.get("barrier", {}).get("panels"): tiles += [{"id": f"{e}.barrier{k + 1}", "file": str(ed / p)} for k, p in enumerate(d["barrier"]["panels"])]
    for p in [p for p in d["pieces"] if p["role"] in ("hero", "post")]:
        f = ed / "assets" / "posts" / f"{p['asset']}.jpg"
        if f.exists(): tiles.append({"id": f"{e}.{p['asset']}", "file": str(f)})
    return tiles


@tool("profile_render", "Render the REAL Instagram profile (3 columns of 3:4 tiles, newest first) as a visitor sees it, at phone size and full size: these editions' placed posts and barrier, optionally beside the owner's approved reference editions. Judge the mosaic here, not one image at a time.",
      {"editions": L_(), "include_references": B_, "name": S_}, ["editions"])
def profile_render(ctx, editions, include_references=True, name="profile"):
    from . import profile
    tiles = []
    for e in editions:
        tiles += edition_tiles(e)
    if include_references:
        for r in profile.reference_editions(): tiles += r["tiles"]
    if not tiles: raise ToolError("nothing placed yet")
    outdir = (_edir(editions[0]) / "profile") ; v = profile.views(tiles, outdir, re.sub(r"[^a-z0-9_]", "", str(name).lower()) or "profile")
    return {"phone": str(Path(v["phone"]).relative_to(ROOT)), "full": str(Path(v["full"]).relative_to(ROOT)), "tiles": [t["id"] for t in tiles],
            "_images": [(v["phone"], "profile at phone size"), (v["annotated"], "profile, full size, with tile ids")]}


# ------------------------------------------------------------------ the independent critic
CRITIC_BRIEF = KNOW / "operator" / "critic.md"


@tool("critique", "Ask Wonder's independent critic (a DIFFERENT model family from you, set in settings.json) to look at actual images and answer your question. Use it where an outside eye genuinely matters, at least once before work goes to the owner. It may say nothing is good enough.",
      {"edition": ED, "media": L_(), "question": S_}, ["edition", "media", "question"], cost="paid")
def critique(ctx, edition, media, question):
    s = settings()["critic"]; m = s["model"]
    if family(m) == family(ctx.director): raise ToolError(f"critic {m} is the same family as the director {ctx.director}: change settings.json critic.model")
    paths = [str(media_path(edition, x)) for x in list(media)[:8]]
    from . import prices
    _session_guard(ctx, prices.chat_worst_case(m, 8000 + len(question), len(paths), s.get("max_tokens", 3000)) or 0.2)
    brief = CRITIC_BRIEF.read_text() if CRITIC_BRIEF.exists() else ""
    text = llm.chat(m, brief, f"{question}\n\nImages, in order: " + ", ".join(str(x) for x in media), images=paths, discipline="operator_critic", edition=edition,
                    max_tokens=s.get("max_tokens", 3000), effort=s.get("effort", "low"), est_cost=0.05)
    row = {"ts": time.time(), "session": ctx.session, "model": m, "family": family(m), "director": ctx.director, "question": str(question)[:1000], "media": list(media), "verdict": text}
    _edit(edition, lambda d: d["critiques"].append(row))
    return {"critic": m, "verdict": text}


# ------------------------------------------------------------------ apparel
@tool("garments_search", "Search the Apliiq catalogue (live API rows when imported, else public-page rows flagged unconfirmed). Returns blanks with colours, sizes, decoration services and price where known.",
      {"query": S_, "limit": I_})
def garments_search(ctx, query="", limit=10):
    """Compact rows (the live catalogue lists up to ~70 colours per blank): every word of the query must appear in the name, style or services."""
    from . import garments
    q = " ".join(re.findall(r"[a-z0-9]+", str(query).lower())); words = q.split()
    def text(r): return " ".join(re.findall(r"[a-z0-9]+", " ".join([str(r.get("name")), str(r.get("style")), " ".join(r.get("services") or [])]).lower()))
    rows = [r for r in garments.catalogue() if all(w in text(r).split() for w in words)]
    rows.sort(key=lambda r: (q not in " ".join(re.findall(r"[a-z0-9]+", str(r.get("name")).lower())), not r.get("confirmed")))     # whole-phrase name matches, then confirmed rows, first
    out = []
    for r in rows[:max(1, min(int(limit), 25))]:
        cols = r.get("colors") or []
        out.append({"name": r.get("name"), "style": r.get("style"), "services": r.get("services"), "sizes": r.get("sizes"), "price_usd": r.get("price_usd"), "source": r.get("source"),
                    "confirmed": r.get("confirmed"), "n_colors": len(cols), "colors": cols[:24], "more_colors": max(0, len(cols) - 24),
                    "print_areas": [l.get("name") for l in (r.get("locations") or []) if isinstance(l, dict)]})
    return {"blanks": out, "matches": len(rows), "note": "price_usd is the BLANK only (decoration and shipping: needs confirmation). Null = needs confirmation; never fill it in. "
            "For a colour not listed here, garment_check(blank, technique, colour) confirms it."}


@tool("garment_check", "Check a garment decision against supplier rules (blank exists, service offered, colour offered, colour count, text height, resolution). Blockers must be fixed.",
      {"blank": S_, "technique": {"type": "string", "enum": ["dtg", "embroidery", "screenprint", "patch", "label"]}, "colour": S_, "n_colors": I_, "text_height_in": N_}, ["blank", "technique"])
def garment_check(ctx, blank, technique, colour=None, n_colors=None, text_height_in=None):
    from . import garments
    return garments.check(garments.resolve(blank), technique, colour=colour, n_colors=n_colors, text_height_in=text_height_in)


@tool("artwork_prepare", "Prepare a plate for printing (free, deterministic): cutout (key out a flat background to transparency) or quantize (reduce to n flat colours). Adds a new version you SEE.",
      {"edition": ED, "asset": AS, "operation": {"type": "string", "enum": ["cutout", "quantize"]}, "colors": I_}, ["edition", "asset", "operation"])
def artwork_prepare(ctx, edition, asset, operation, colors=5):
    from .tools import technique
    src = media_path(edition, asset); out = Path(str(_tmp(edition, _aid(asset))) + ".png")
    info = technique.cutout_flat_background(str(src), str(out)) if operation == "cutout" else technique.quantize_palette(str(src), str(out), colors=int(colors))
    a = _store(edition).asset(_aid(asset)); res = _put(edition, asset, a["kind"], a["brief"], out, tool=f"artwork:{operation}", provenance={"op": operation, "info": info if isinstance(info, dict) else {}})
    res["_images"] = [(str(out), f"{asset} after {operation}")]; return res


@tool("type_artwork", "Exact typography / insignia for garments, set BY CODE at print size (transparent PNG, 300 dpi): spec = {w_in, h_in, colors:[#hex], items:[{type:text,text,font,size_in,x,y,italic,tracking_em,color, arc?}, {type:rule|circle|star|rect,...}]}. Fonts: see knowledge/typography.",
      {"edition": ED, "asset": AS, "spec": O_}, ["edition", "asset", "spec"])
def type_artwork(ctx, edition, asset, spec):
    from .tools import typeset
    out = Path(str(_tmp(edition, _aid(asset))) + ".png"); r = typeset.render(spec, out)
    res = _put(edition, asset, "plate", {"typeset": spec}, out, tool="typeset", provenance={"lettering": "code", "meta": {"typeset": True, "min_cap_height_in": r.get("min_cap_height_in"), "colors": spec.get("colors")}})
    res.update(metrics={k: r[k] for k in ("px", "inches", "colors_used", "min_cap_height_in", "edge_touch")}); res["_images"] = [(str(out), f"{asset} typeset")]; return res


@tool("product_define", "Define (or redefine) a garment in the edition: exact blank from the catalogue, technique, colour, placement, print width, proposed retail price, and the plate asset. Code makes an INDICATIVE flat-lay mockup you SEE and runs the supplier checks.",
      {"edition": ED, "key": AS, "name": S_, "garment": {"type": "string", "enum": ["tee", "crewneck", "hoodie", "cap"]}, "blank": S_, "technique": {"type": "string", "enum": ["dtg", "embroidery", "screenprint", "patch", "label"]},
       "colour_name": S_, "colour_hex": S_, "placement": {"type": "string", "description": "tee: chest, left_chest, back; crewneck/hoodie: chest, left_chest; cap: front"}, "print_width_in": N_, "retail_usd": N_, "plate": AS, "rationale": S_}, ["edition", "key", "name", "garment", "blank", "technique", "colour_name", "colour_hex", "plate"])
def product_define(ctx, edition, key, name, garment, blank, technique, colour_name, colour_hex, plate, placement="chest", print_width_in=None, retail_usd=None, rationale=""):
    from . import garments
    from .tools import mockup
    key = _aid(key); plate_p = media_path(edition, plate); out = Path(str(_tmp(edition, key)) + ".png")
    mockup.flat_lay(garment, colour_hex, str(plate_p), str(out), placement)
    brief = {"name": name, "garment": garment, "blank": blank, "technique": technique, "colour_name": colour_name, "colour": colour_hex, "placement": placement, "print_width_in": print_width_in,
             "retail_usd": retail_usd, "plate_asset": _aid(plate), "rationale": rationale}
    res = _put(edition, f"{key}_mockup", "mockup", brief, out, tool="mockup.flat_lay", provenance={"indicative": True}, parents=[_aid(plate)])
    chk = garments.check(garments.resolve(blank), technique, colour=colour_name)
    def f(d):
        d["products"] = [p for p in d["products"] if p["key"] != key] + [{"key": key, **brief}]
    _edit(edition, f)
    res.update(checks=chk, _images=[(str(out), f"{name}: INDICATIVE flat-lay, not the supplier blank")]); return res


# ------------------------------------------------------------------ the Studio flow (wonder/flow.py): the owner's choices live in the project
@tool("ideas_record", "Record your idea shortlist for the owner in the Studio project (they pick by number). Each idea: title, premise, appeal, differentiation, depth, product_potential.",
      {"project": S_, "ideas": L_(O_)}, ["project", "ideas"])
def ideas_record(ctx, project, ideas):
    from . import flow
    return flow.record_ideas(str(project), ideas, session=ctx.session)


@tool("ideas_pick", "A-to-Z runs only (the owner delegated selection for this project): pick the ideas to make into editions, by number.", {"project": S_, "numbers": L_(I_)}, ["project", "numbers"])
def ideas_pick(ctx, project, numbers):
    from . import flow
    if ctx.enforce and not ctx.delegated: raise ToolError("picking ideas is the owner's decision in this session (they pick in the Studio)")
    flow.pick_ideas(str(project), numbers, by="director (delegated)"); return {"ok": True}


@tool("designs_pick", "A-to-Z runs only (the owner delegated selection): pick the designs to take to renders, by product key.", {"project": S_, "edition": ED, "keys": L_()}, ["project", "edition", "keys"])
def designs_pick(ctx, project, edition, keys):
    from . import flow
    if ctx.enforce and not ctx.delegated: raise ToolError("picking designs is the owner's decision in this session (they pick in the Studio)")
    flow.pick_designs(str(project), edition, keys, by="director (delegated)"); return {"ok": True}


@tool("render_make", "Render a defined product (product_define) as a photograph: kind 'product' (the garment alone, true to its blank, colour and decoration) or 'model' (a person wearing it). "
      "Conditions on the product's mockup and plate automatically; your prompt describes the photograph (light, setting, person, pose). The asset is render_<key>_<kind>[_variant]. provider: openrouter (an image model) or runpod (Wonder's GPU service, when connected). You SEE it: check it is faithful.",
      {"edition": ED, "key": AS, "kind": {"type": "string", "enum": ["product", "model"]}, "prompt": S_, "variant": S_, "provider": {"type": "string", "enum": ["openrouter", "runpod"]}, "model": S_, "refs": L_()},
      ["edition", "key", "kind", "prompt"], cost="paid")
def render_make(ctx, edition, key, kind, prompt, variant="", provider="openrouter", model=None, refs=None):
    from . import renders
    key = _aid(key); prod = next((p for p in draft(edition).get("products", []) if p["key"] == key), None)
    if not prod: raise ToolError(f"no product '{key}' in this edition (product_define first)")
    aid = f"render_{key}_{kind}" + (f"_{_aid(variant)}" if variant else "")
    base = [f"{key}_mockup", prod["plate_asset"]] + list(refs or [])
    fixed = (f" The garment: {prod['garment']} ({prod['blank']}), colour {prod['colour_name']}, {prod['technique']} decoration at {prod['placement']}. Reproduce the decoration exactly as in the "
             "reference mockup and plate; do not invent or alter lettering.")
    prov = renders.provider(provider)
    if prov["id"] == "runpod":
        return renders.runpod_render(ctx, edition, aid, kind, prod, [str(media_path(edition, r)) for r in base], str(prompt) + fixed)
    return _gen_image(ctx, edition, aid, str(prompt) + fixed, model or settings()["image"]["edit"], base, "4:5", "still", {"product": key, "render": kind}, f"render:{kind}")


@tool("product_remove", "Remove a product from the edition (its assets stay in the store).", {"edition": ED, "key": AS}, ["edition", "key"])
def product_remove(ctx, edition, key):
    _edit(edition, lambda d: d.update(products=[p for p in d["products"] if p["key"] != _aid(key)])); return {"ok": True}


# ------------------------------------------------------------------ film and sound
@tool("film_make", "Make a short film asset from a still: method 'generate' (image-to-video model, paid, default from settings.json) or 'ken_burns' (free camera move). seconds 2-8.",
      {"edition": ED, "asset": AS, "still": S_, "method": {"type": "string", "enum": ["generate", "ken_burns"]}, "prompt": S_, "seconds": N_, "model": S_}, ["edition", "asset", "still", "method"], cost="paid when method='generate'")
def film_make(ctx, edition, asset, still, method, prompt="", seconds=5, model=None):
    from .tools import film
    sec = max(2.0, min(8.0, float(seconds))); src = media_path(edition, still); out = _tmp(edition, _aid(asset))
    if method == "generate":
        m = model or settings()["video"]["default"]; _session_guard(ctx, llm.VIDEO_CEILING_PER_S.get(m, llm.VIDEO_CEILING_PER_S["default"]) * sec)
        r = llm.video(m, str(prompt or "slow, natural motion"), str(out), discipline="operator", seconds=int(round(sec)), image=str(src), edition=edition); path, cost = r["path"], r.get("cost", 0.0)
    else:
        m, path, cost = "", str(out) + ".mp4", 0.0; film.ken_burns(str(src), path, seconds=sec)
    res = _put(edition, asset, "film", {"still": still, "method": method, "prompt": prompt, "seconds": sec}, path, model=m, tool=f"film:{method}", cost=cost, provenance={"from": still})
    fr = Path(str(out) + "_frame.jpg"); film.frame_at(str(ROOT / res["path"]), sec / 2, str(fr))
    res["_images"] = [(str(fr), f"{asset}: middle frame")]; return res


@tool("sound_make", "Procedural sound bed and foley (free, numpy): plan = {bed:{kind: room|wind|rain, gain}, hits:[{t, what: tap|thunk|whoosh|chime|footstep, gain}]}; loudness-normalised WAV.",
      {"edition": ED, "asset": AS, "plan": O_, "seconds": N_}, ["edition", "asset", "plan", "seconds"])
def sound_make(ctx, edition, asset, plan, seconds):
    from .tools import sound
    out = Path(str(_tmp(edition, _aid(asset))) + ".wav"); r = sound.render(dict(plan), float(seconds), str(out))
    return {**_put(edition, asset, "sound", {"plan": plan, "seconds": seconds}, out, tool="sound.render"), "hits": r["hit_times"]}


@tool("film_finish", "Mix a sound asset onto a film asset -> a finished film asset (with sound) placed in the edition's media.",
      {"edition": ED, "asset": AS, "film": AS, "sound": AS, "caption": S_, "purpose": S_}, ["edition", "asset", "film", "sound"])
def film_finish(ctx, edition, asset, film, sound, caption="", purpose=""):
    from .tools import media
    out = Path(str(_tmp(edition, _aid(asset))) + ".mp4"); media.mix(str(media_path(edition, film)), [{"file": str(media_path(edition, sound)), "gain": 1.0}], str(out))
    res = _put(edition, asset, "film_final", {"film": film, "sound": sound}, out, tool="media.mix", parents=[_aid(film), _aid(sound)])
    _edit(edition, lambda d: d.update(films=[f for f in d["films"] if f["asset"] != _aid(asset)] + [{"asset": _aid(asset), "caption": caption, "purpose": purpose}]))
    return res


# ------------------------------------------------------------------ assembly, validation, review pack, schedule
@tool("edition_validate", "Deterministic checks before the owner sees an edition (blocking problems and warnings). Fix blockers; explain unfixable ones in a process note.", {"edition": ED}, ["edition"])
def edition_validate(ctx, edition):
    from . import manifest
    return manifest.validate(edition)


@tool("edition_build", "Assemble the edition for HQ: manifest, profile grid, manufacturing packages for products, storefront preview, proposed schedule and the Review Pack (HTML/PDF/ZIP). Run edition_validate first.",
      {"edition": ED, "schedule_start": {"type": "string", "description": "optional ISO date for the proposed schedule (dry run; nothing is posted)"}}, ["edition"])
def edition_build(ctx, edition, schedule_start=None):
    from . import manifest
    return manifest.build(edition, schedule_start=schedule_start)


@tool("spend_status", "What this session and the authorised stage have spent and what is left. Paid calls stop automatically at either cap.")
def spend_status(ctx):
    stage = "mock" if llm.mock() else os.environ.get("WONDER_STAGE", "none"); cap = llm.authorized_caps().get(stage, 0.0)
    return {"stage": stage, "stage_cap_usd": cap, "stage_spent_usd": llm.spent_upper(stage), "session_cap_usd": ctx.cap_usd, "session_spent_usd": llm.spent_upper(session=ctx.session) if ctx.session else None,
            "image_models": settings()["image"], "director": ctx.director, "critic": settings()["critic"]["model"]}


@tool("analytics_summary", "Read-only performance data already collected locally (predictions vs observations, sales). Empty until publication is authorised.", {"edition": ED})
def analytics_summary(ctx, edition=None):
    from . import analytics
    return {"summary": analytics.summary(edition)}


# ------------------------------------------------------------------ CLI
# ------------------------------------------------------------------ the registry (Notion page 06: every tool with path, schema, cost, rights, failure behaviour, tests, verification)
REGISTRY_JSON, REGISTRY_MD = KNOW / "operator" / "toolkit.json", KNOW / "operator" / "toolkit.md"
MODEL_OF = {"image_generate": ("image", "default"), "image_edit": ("image", "edit"), "critique": ("critic", "model"), "film_make": ("video", "default")}


def registry():
    """The toolkit as it actually is: generated from the code, the tests and the ledger, never written by hand."""
    import inspect as _i
    st = settings(); fx = (ROOT / "wonder" / "fixtures_operator.py").read_text(); tests = "".join(p.read_text() for p in (ROOT / "tests").glob("test_*.py"))
    live = {}
    for r in llm.ledger_rows():
        if r.get("tool") and not r.get("mock") and not r.get("failed"): live.setdefault(r["tool"], []).append(r)
    out = []
    for name, t in REG.items():
        fn = t["fn"]; line = _i.getsourcelines(fn)[1]; f = t["spec"]["function"]; mk = MODEL_OF.get(name)
        rows = live.get(name, [])
        out.append({"name": name, "path": f"wonder/toolkit.py:{line}", "description": f["description"], "parameters": f["parameters"],
                    "cost": t["cost"], "model": st[mk[0]][mk[1]] if mk else None,
                    "cost_bound": "worst case reserved by llm.py before the call; refused beyond the session cap or the authorised stage cap" if t["cost"] != "free" else "free (local code)",
                    "rights": "per-model terms from wonder/models.py, else 'needs confirmation'; outputs are experimental until commercially cleared" if name in ("image_generate", "image_edit", "film_make") else None,
                    "failure": "returns {error}: the director sees it and can correct itself; BudgetExceeded pauses the session",
                    "external_writes": "none",
                    "fixture_tested": f'"{name}"' in fx or f"'{name}'" in fx or f'"{name}"' in tests,
                    "live_verified": {"calls": len(rows), "last": time.strftime("%Y-%m-%d", time.localtime(rows[-1]["ts"]))} if rows else ("not applicable (local code)" if t["cost"] == "free" else "not yet: no real call on record")})
    return {"generated": time.strftime("%Y-%m-%d"), "tools": out,
            "control_tools": {"task_declare": "declare the task mode, target and deliverable (contracts.py)", "ask_owner": "pause for the owner's answer in HQ", "finish_session": "end with a report; the mode's contract is checked first (incomplete=true with what is missing is allowed)"},
            "server_tools": st.get("server_tools", []),
            "not_available_to_the_director": ["credentials and .env", "shell or arbitrary network", "approve / publish / order / supplier upload / store writes", "writing to Notion"]}


def write_registry():
    r = registry(); REGISTRY_JSON.write_text(json.dumps(r, indent=1))
    L = ["# Wonder production toolkit registry", "", f"Generated from the code, tests and spend ledger by `python -m wonder.toolkit registry` ({r['generated']}). Do not edit by hand.", "",
         "| Tool | Cost | Model (settings.json) | Fixture-tested | Live-verified | Code |", "| --- | --- | --- | --- | --- | --- |"]
    for t in r["tools"]:
        lv = t["live_verified"]; lv = f"{lv['calls']} calls, last {lv['last']}" if isinstance(lv, dict) else lv
        L.append(f"| `{t['name']}` | {t['cost']} | {t['model'] or ''} | {'yes' if t['fixture_tested'] else 'NO'} | {lv} | `{t['path']}` |")
    L += ["", "## Tools", ""]
    for t in r["tools"]:
        ps = t["parameters"]["properties"]; req = set(t["parameters"]["required"])
        L += [f"### `{t['name']}`", t["description"], "", "Arguments: " + (", ".join(f"`{k}`{'*' if k in req else ''} ({v.get('type', 'any')}{': ' + '|'.join(v['enum']) if v.get('enum') else ''})" for k, v in ps.items()) or "none") + " (* required)", ""]
    L += ["## Control tools (the session loop, wonder/operate.py)", ""] + [f"- `{k}`: {v}" for k, v in r["control_tools"].items()]
    L += ["", "## OpenRouter server tools", ""] + [f"- `{x}`" for x in r["server_tools"]]
    L += ["", "## Never available to the director", ""] + [f"- {x}" for x in r["not_available_to_the_director"]]
    REGISTRY_MD.write_text("\n".join(L) + "\n"); return {"tools": len(r["tools"]), "json": str(REGISTRY_JSON.relative_to(ROOT)), "md": str(REGISTRY_MD.relative_to(ROOT))}


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2: print("\n".join(sorted(REG))); raise SystemExit
    if sys.argv[1] == "registry": print(json.dumps(write_registry(), indent=1)); raise SystemExit
    print(json.dumps(call(sys.argv[1], json.loads(sys.argv[2]) if len(sys.argv) > 2 else {}), indent=1, default=str))

"""WONDER'S OPERATOR: one frontier model (settings.json director) working through the production toolkit on an owner instruction. No crew, no stages, no gates:
the director decides how to research, explore, generate, inspect, critique, refine and curate. This file is only the loop around it:

  sessions/<id>/session.json   status, instruction, model, cap, editions touched, owner question, counters
  sessions/<id>/messages.json  the full conversation (persisted after EVERY step: resume continues exactly where it stopped)
  sessions/<id>/events.jsonl   human-readable progress for HQ (tool calls, images made, costs, owner questions)
  sessions/<id>/cancel         flag file: the loop stops at the next step boundary

Statuses: queued, running, awaiting_owner (the director asked a question), paused (budget/credit/step limit: resumable), cancelled, done, failed.
Spend: every model call is guarded by llm.py (stage cap) and by this session's cap. The director never sees credentials and cannot approve anything for the owner.
Run: python -m wonder.operate new "<instruction>" [--cap 5]   |   run <id>   |   reply <id> "<text>"   |   cancel <id>   |   list"""
import json, os, signal, subprocess, sys, time, uuid
from pathlib import Path
from . import llm, toolkit

ROOT = Path(__file__).resolve().parent.parent
SESSIONS = ROOT / "sessions"
BRIEF = ROOT / "knowledge" / "operator" / "brief.md"
TERMINAL = ("done", "failed", "cancelled")


def _dir(sid):
    if not (isinstance(sid, str) and sid.replace("-", "").isalnum() and len(sid) < 40 and (SESSIONS / sid).is_dir()): raise ValueError("unknown session")
    return SESSIONS / sid


def _atomic(p, obj):
    tmp = p.with_name(p.name + f".{os.getpid()}.tmp"); tmp.write_text(json.dumps(obj, indent=1, default=str)); os.replace(tmp, p)


def load(sid): return json.loads((_dir(sid) / "session.json").read_text())


def save(s): s["updated"] = time.time(); _atomic(_dir(s["id"]) / "session.json", s)


def messages(sid):
    f = _dir(sid) / "messages.json"; return json.loads(f.read_text()) if f.exists() else []


def event(sid, kind, text, **kw):
    with open(_dir(sid) / "events.jsonl", "a") as f: f.write(json.dumps({"ts": time.time(), "kind": kind, "text": str(text)[:2000], **kw}, default=str) + "\n")


def events(sid, since=0):
    f = _dir(sid) / "events.jsonl"
    if not f.exists(): return []
    rows = [json.loads(l) for l in f.read_text().splitlines() if l.strip()]
    return rows[since:]


def system_prompt(s):
    st = toolkit.settings(); brief = BRIEF.read_text() if BRIEF.exists() else ""
    return (brief + "\n\n# This session\n" + json.dumps({"session": s["id"], "director_model": s["model"], "critic_model": st["critic"]["model"], "session_cap_usd": s["cap_usd"],
            "image_models": st["image"], "video_model": st["video"]["default"], "editions_in_this_session": s.get("editions", []), "date": time.strftime("%Y-%m-%d")}, indent=1))


def create(instruction, cap_usd=None, edition=None, model=None):
    st = toolkit.settings(); sid = time.strftime("%Y%m%d-%H%M%S") + "-" + uuid.uuid4().hex[:4]
    d = SESSIONS / sid; d.mkdir(parents=True)
    s = {"id": sid, "instruction": str(instruction)[:4000], "status": "queued", "model": model or st["director"]["model"], "cap_usd": float(cap_usd if cap_usd is not None else st["session"]["default_cap_usd"]),
         "created": time.time(), "steps": 0, "editions": [edition] if edition else [], "question": None, "pid": None}
    _atomic(d / "session.json", s)
    user = s["instruction"] + (f"\n\n(The owner selected edition '{edition}' for this instruction.)" if edition else "")
    _atomic(d / "messages.json", [{"role": "system", "content": system_prompt(s)}, {"role": "user", "content": user}])
    event(sid, "owner", s["instruction"]); return s


def cancel(sid):
    (_dir(sid) / "cancel").write_text(str(time.time())); s = load(sid)
    if s["status"] in ("queued", "awaiting_owner", "paused"): s["status"] = "cancelled"; save(s)
    event(sid, "status", "cancel requested by the owner"); return load(sid)


def reply(sid, text):
    """The owner answers the director's question (or adds an instruction); the session can then be resumed."""
    s = load(sid)
    if s["status"] in ("running",): raise ValueError("the session is running; wait for it to pause or ask")
    m = messages(sid); m.append({"role": "user", "content": str(text)[:4000]}); _atomic(_dir(sid) / "messages.json", m)
    s["question"] = None; s["status"] = "queued"; save(s); event(sid, "owner", text); return s


def _result_message(call_id, name, out, limit):
    body = {k: v for k, v in out.items() if k != "_images"}; txt = json.dumps(body, default=str)
    if len(txt) > limit: txt = txt[:limit] + f"... [truncated {len(txt) - limit} chars]"
    return {"role": "tool", "tool_call_id": call_id, "name": name, "content": txt}


def _look(images):
    """Tool results are text in chat completions; images the director must SEE follow as one user message (stored as paths, sent as pixels)."""
    parts = [{"type": "text", "text": "Images from the tool results above:"}]
    for p, label in images:
        parts += [{"type": "text", "text": str(label)}, {"type": "image_path", "path": str(p), "label": str(label)}]
    return {"role": "user", "content": parts}


ASK_TOOL = {"type": "function", "function": {"name": "ask_owner", "description": "Stop and ask the owner a question in HQ (use sparingly: only for decisions that are genuinely theirs). The session pauses until they reply.",
            "parameters": {"type": "object", "properties": {"question": {"type": "string"}}, "required": ["question"], "additionalProperties": False}}}
FINISH_TOOL = {"type": "function", "function": {"name": "finish_session", "description": "End the session with a short report to the owner of what you made and where it is in HQ.",
               "parameters": {"type": "object", "properties": {"report": {"type": "string"}}, "required": ["report"], "additionalProperties": False}}}


def tools_for(s):
    st = toolkit.settings()
    return toolkit.specs() + [ASK_TOOL, FINISH_TOOL] + [{"type": t} for t in st.get("server_tools", [])]


def run(sid, max_steps=None):
    """Run (or resume) a session until it finishes, asks the owner, is cancelled, or hits a cap. Safe to call again after any stop."""
    s = load(sid); st = toolkit.settings()
    if s["status"] in TERMINAL: return s
    s.update(status="running", pid=os.getpid()); save(s); event(sid, "status", "running")
    ctx = toolkit.Ctx(session=sid, director=s["model"], cap_usd=s["cap_usd"]); lim = st["session"]["tool_result_chars"]
    max_steps = max_steps or st["director"]["max_steps"]; steps = 0
    try:
        while True:
            if (_dir(sid) / "cancel").exists():
                s = load(sid); s["status"] = "cancelled"; save(s); event(sid, "status", "cancelled"); return s
            m = messages(sid)
            pending = _unanswered(m)
            if pending:                                   # resumed after a crash between the director's step and its tool results
                _execute(sid, s, ctx, m, pending, lim); continue
            if steps >= max_steps:
                s = load(sid); s.update(status="paused", why=f"step limit {max_steps} reached (resume to continue)"); save(s); event(sid, "status", s["why"]); return s
            spent = llm.spent_upper(session=sid)
            if spent >= s["cap_usd"]:
                s = load(sid); s.update(status="paused", why=f"session cap ${s['cap_usd']:.2f} reached"); save(s); event(sid, "status", s["why"]); return s
            with llm.tag(session=sid):
                r = llm.chat_turn(s["model"], m, tools_for(s), discipline="director", max_tokens=st["director"]["max_tokens"], effort=st["director"]["effort"], keep_images=st["session"]["images_in_context"], budget_left=s["cap_usd"] - spent)
            msg = r["message"]; m.append(msg); s = load(sid); s["steps"] += 1; steps += 1; save(s); _atomic(_dir(sid) / "messages.json", m)
            if msg.get("content"): event(sid, "director", msg["content"], cost=r["cost"])
            calls = msg.get("tool_calls") or []
            if not calls:
                s = load(sid); s.update(status="done", report=msg.get("content", "")); save(s); event(sid, "status", "done"); return s
            stop = _execute(sid, s, ctx, m, calls, lim)
            if stop: return load(sid)
    except (llm.BudgetExceeded, llm.OutOfCredits) as e:
        s = load(sid); s.update(status="paused", why=f"{type(e).__name__}: {str(e)[:300]}"); save(s); event(sid, "status", s["why"]); return s
    except Exception as e:
        s = load(sid); s.update(status="failed", why=f"{type(e).__name__}: {str(e)[:300]}"); save(s); event(sid, "error", s["why"]); return s


def _unanswered(m):
    """Tool calls of the director's last step that have no result yet (a crash between its step and the tools)."""
    i = next((k for k in range(len(m) - 1, -1, -1) if m[k].get("role") == "assistant"), None)
    if i is None: return []
    done = {x.get("tool_call_id") for x in m[i + 1:] if x.get("role") == "tool"}
    return [c for c in m[i].get("tool_calls") or [] if c["id"] not in done]


def _execute(sid, s, ctx, m, calls, lim):
    """Run the director's tool calls in order; persist after each. Returns True when the session must stop (owner question or finish)."""
    images, stop = [], False
    for c in calls:
        name = c["function"]["name"]
        try: args = json.loads(c["function"].get("arguments") or "{}")
        except ValueError: args = None
        if name == "ask_owner" and isinstance(args, dict):
            out = {"ok": True, "note": "question shown to the owner in HQ; wait for the reply"}
            s = load(sid); s.update(status="awaiting_owner", question=str(args.get("question", ""))[:2000]); save(s); event(sid, "question", s["question"]); stop = True
        elif name == "finish_session" and isinstance(args, dict):
            out = {"ok": True}; s = load(sid); s.update(status="done", report=str(args.get("report", ""))[:6000]); save(s); event(sid, "status", "done: " + s["report"][:400]); stop = True
        else:
            event(sid, "tool", f"{name} {json.dumps(args, default=str)[:300]}", tool=name)
            out = toolkit.call(name, args, ctx) if isinstance(args, dict) else {"error": "arguments were not valid JSON"}
            if isinstance(args, dict) and name == "edition_create" and out.get("edition"):
                s = load(sid); s["editions"] = list(dict.fromkeys(s.get("editions", []) + [out["edition"]])); save(s)
            if out.get("error"): event(sid, "tool_error", out["error"], tool=name)
            for p, label in out.get("_images", []): event(sid, "image", label, path=str(Path(p).resolve().relative_to(ROOT)) if Path(p).resolve().is_relative_to(ROOT) else None)
            images += out.get("_images", [])
        m.append(_result_message(c["id"], name, out, lim)); _atomic(_dir(sid) / "messages.json", m)
    if images: m.append(_look(images)); _atomic(_dir(sid) / "messages.json", m)
    return stop


def start_background(sid):
    """Run a session in its own process (HQ uses this). Its output goes to the session's events; the process ends when the session stops."""
    s = load(sid)
    if s["status"] == "running" and _alive(s.get("pid")): return s
    (_dir(sid) / "cancel").unlink(missing_ok=True)
    log = open(_dir(sid) / "process.log", "a")
    p = subprocess.Popen([sys.executable, "-m", "wonder.operate", "run", sid], cwd=str(ROOT), stdout=log, stderr=log, start_new_session=True, env={**os.environ})
    s["pid"] = p.pid; s["status"] = "queued"; save(s); return s


def _alive(pid):
    try: os.kill(int(pid), 0); return True
    except (TypeError, ValueError, OSError): return False


def overview():
    out = []
    for f in sorted(SESSIONS.glob("*/session.json"), reverse=True):
        try:
            s = json.loads(f.read_text())
            if s["status"] == "running" and not _alive(s.get("pid")): s["status"] = "paused"; s["why"] = "process ended unexpectedly (resume to continue)"; _atomic(f, s)
            out.append({k: s.get(k) for k in ("id", "instruction", "status", "question", "why", "editions", "steps", "cap_usd", "report", "created", "updated", "model")} | {"spent_usd": llm.spent_upper(session=s["id"])})
        except Exception:
            continue
    return out


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or a[0] == "list": print(json.dumps(overview(), indent=1)); raise SystemExit
    if a[0] == "new":
        cap = float(a[a.index("--cap") + 1]) if "--cap" in a else None; s = create(a[1], cap_usd=cap); print(s["id"]); s = run(s["id"]); print(json.dumps({k: s.get(k) for k in ("status", "why", "question", "editions", "report")}, indent=1))
    elif a[0] == "run": s = run(a[1]); print(json.dumps({k: s.get(k) for k in ("status", "why", "question", "editions")}, indent=1))
    elif a[0] == "reply": reply(a[1], a[2]); print(json.dumps(run(a[1]).get("status")))
    elif a[0] == "cancel": print(cancel(a[1])["status"])


def select(eid, note="", cap_usd=None, instruction=None):
    """OWNER ACTION (HQ only): select a proposal for complete production. Records the owner's decision against the exact manifest, moves the edition to the
    production stage and opens a production session for the director. The session still needs the stage cap and credit to spend anything."""
    from . import hq
    if not toolkit._is_op(eid): raise ValueError("only operator editions can be selected for production")
    hq.decide(eid, "edition", "approve", ("Selected for production. " + str(note or "")).strip())
    toolkit._edit(eid, lambda d: d.update(stage="production"))
    text = instruction or "Produce this edition completely: the full editorial mosaic, the Chapter Barrier, film and sound where they serve it, apparel with print-ready artwork checked against the catalogue, captions, a proposed publication schedule and the Review Pack."
    if note: text += f"\n\nOwner's notes: {note}"
    return create(text, cap_usd=cap_usd, edition=eid)

"""What Wonder HQ shows and what the owner can do there, in one place. Everything reads the real platform state (manifests, the versioned stores, sessions,
the spend ledger, the register, the Notion snapshot); every action goes through the existing owner functions (hq, operate, Store approvals). No logic of
its own beyond shaping data for the screen.

Creative feedback goes to Wonder's director (a targeted session on the edition) and into institutional learning. Software feedback goes to Claude Code
(SOFTWARE_FEEDBACK.md). The two never mix."""
import json, os, re, time
from pathlib import Path
from . import hq, llm, notion, operate, register, toolkit
from .store import Store

ROOT = Path(__file__).resolve().parent.parent
EDITIONS = ROOT / "editions"
SOFTWARE = ROOT / "SOFTWARE_FEEDBACK.md"


def _url(eid, rel): return f"/editions/{eid}/{rel}" if rel else None


def _ed(eid):
    f = EDITIONS / eid / "edition.json"
    return json.loads(f.read_text()) if f.exists() else None


def _thumb(eid, ed):
    for h in ed.get("hero") or []:
        if h.get("file"): return _url(eid, h["file"])
    for m in ed.get("media") or []:
        if m.get("type") == "image" and m.get("file"): return _url(eid, m["file"])
    if (ed.get("grid") or {}).get("file"): return _url(eid, ed["grid"]["file"])
    for o in hq.overview():
        if o["id"] == eid and o.get("thumb"): return o["thumb"]
    return _any_image(eid)


def _any_image(eid):
    """Historical editions without a recorded hero: the first real picture in the edition folder (not critic contact sheets)."""
    d = EDITIONS / eid
    for sub in ("mosaic", "assets", "publication", "media", ""):
        for p in sorted((d / sub).glob("*")) if (d / sub).is_dir() else []:
            if p.suffix.lower() in (".jpg", ".jpeg", ".png") and ".crit" not in p.name and "sheet" not in p.name: return _url(eid, str(p.relative_to(d)))
    return None


def editions():
    """Every edition the owner can open: operator editions first (newest), then the historical work."""
    out = []
    for o in hq.overview():
        ed = _ed(o["id"]) or {}
        op = bool(ed.get("operator"))
        out.append({"id": o["id"], "title": ed.get("title") or o["title"], "tagline": ed.get("tagline", ""), "stage": ed.get("stage") or ("history" if not op else "proposal"),
                    "operator": op, "status": ed.get("status", ""), "next": o.get("next", ""), "updated": o.get("updated", 0), "thumb": _thumb(o["id"], ed) if ed else (o.get("thumb") or _any_image(o["id"])),
                    "spend": (ed.get("costs") or {}).get("total_usd"), "fixture": "FIXTURE" in str(ed.get("status", "")) or o["id"].startswith(("fixture", "mock")),
                    "pieces": len([m for m in ed.get("media", []) if m.get("type") == "image"]), "products": len(ed.get("products", []) or []),
                    "register": (register.get(o["id"]) or {}).get("status")})
    out.sort(key=lambda r: (not r["operator"], -r["updated"]))
    return out


def home():
    eds = editions(); sess = operate.overview(); st = toolkit.settings()
    stage = "mock" if llm.mock() else os.environ.get("WONDER_STAGE", "none"); caps = llm.authorized_caps()
    needs = []
    for s in sess:
        if s["status"] == "awaiting_owner": needs.append({"kind": "question", "text": s["question"], "session": s["id"]})
        if s["status"] == "paused": needs.append({"kind": "paused", "text": s.get("why", ""), "session": s["id"]})
    for e in eds:
        if e["operator"] and e["stage"] == "proposal" and "ready" in e["status"] and e["register"] not in ("owner-selected", "rejected"):
            needs.append({"kind": "proposal", "text": f"Review the proposal “{e['title']}”", "edition": e["id"]})
        if e["operator"] and e["stage"] == "production" and "ready" in e["status"]:
            needs.append({"kind": "edition", "text": f"Approve “{e['title']}”", "edition": e["id"]})
    return {"needs": needs[:8], "sessions": sess[:6], "editions": eds, "spend": {"stage": stage, "cap": caps.get(stage, 0.0), "spent": llm.spent_upper(stage)},
            "notion": notion.status(), "models": {"director": st["director"]["model"], "critic": st["critic"]["model"], "image": st["image"]["default"], "video": st["video"]["default"]},
            "default_cap": st["session"]["default_cap_usd"], "mock": llm.mock(), "register": len(register.entries()), "system": access_info()}


def _assets(eid):
    d = EDITIONS / eid
    if not (d / "store").exists(): return []
    S = Store(d); out = []
    for i in S.ids():
        a = S.asset(i); vs = S.versions(i); head = (S.head(i) or {}).get("n")
        out.append({"id": i, "kind": a["kind"], "status": a["status"], "head": head, "stale": S.is_stale(i),
                    "approved": {ax: S.approval_valid(i, ax) for ax in ("creative", "commercial")},
                    "versions": [{"n": v["n"], "file": _url(eid, f"store/{i}/{v['file']}") if v.get("file") else None, "model": v.get("model") or "", "tool": v.get("tool") or "",
                                  "cost": v.get("cost") or 0, "estimated": bool(v.get("estimated")), "at": v.get("created") or v.get("ts")} for v in vs]})
    return out


def edition(eid):
    ed = _ed(eid)
    if ed is None: raise ValueError("unknown edition")
    op = toolkit._is_op(eid); d = toolkit.draft(eid) if op else {}
    try: st = hq.state(eid)
    except ValueError: st = {}
    rel = lambda r: _url(eid, r)
    media = [{**m, "url": rel(m.get("file")), "raw_url": rel(m.get("raw"))} for m in ed.get("media", [])]
    prods = []
    for p in ed.get("products", []) or []:
        art = p.get("artwork") or {}
        prods.append({**p, "mockup_urls": [rel(m.get("file")) for m in p.get("mockups", []) if m.get("file")],
                      "files": {k: rel(v) for k, v in (("png", art.get("png")), ("svg", art.get("svg")), ("package", art.get("package"))) if v},
                      "decision": (st.get("decisions") or {}).get(f"product:{p['key']}")})
    bar = ed.get("barrier") or {}
    sessions = [s for s in operate.overview() if eid in (s.get("editions") or [])]
    return {"id": eid, "operator": op, "edition": {k: v for k, v in ed.items() if k not in ("media", "products")}, "media": media, "products": prods,
            "barrier": {"finished": rel(bar.get("finished")), "tiles": [rel(t if isinstance(t, str) else t.get("file")) for t in bar.get("tiles", [])], "idea": bar.get("idea")},
            "grid": rel((ed.get("grid") or {}).get("file")), "review_pack": rel("review-pack.html") if (EDITIONS / eid / "review-pack.html").exists() else None,
            "review_pdf": rel("review-pack.pdf") if (EDITIONS / eid / "review-pack.pdf").exists() else None,
            "storefront": rel("storefront/site/index.html") if (EDITIONS / eid / "storefront" / "site" / "index.html").exists() else None,
            "assets": _assets(eid), "decisions": st.get("decisions", {}), "register": register.get(eid), "sessions": sessions,
            "pieces": d.get("pieces", []), "process_notes": d.get("process_notes", []), "critiques": d.get("critiques", []), "stage": d.get("stage") or ed.get("stage")}


def calendar():
    rows = []
    for e in editions():
        ed = _ed(e["id"]) or {}
        sched = ed.get("schedule") or []
        pub = EDITIONS / e["id"] / "publication" / "schedule.json"
        if pub.exists():
            try: sched = json.loads(pub.read_text()).get("posts", sched) or sched
            except ValueError: pass
        for r in sched:
            rows.append({"edition": e["id"], "title": e["title"], "date": r.get("date") or r.get("when"), "time": r.get("time", ""), "tz": r.get("tz", ""), "asset": r.get("asset"),
                         "format": r.get("format"), "caption": r.get("caption", ""), "platform": r.get("platform", "Instagram (dry run)"), "fixture": e["fixture"]})
    return rows


def settings():
    st = toolkit.settings(); auth = ROOT / "authorized_integrations.json"
    granted = json.loads(auth.read_text()) if auth.exists() else {}
    present = lambda k: bool(os.environ.get(k))
    integrations = [
        {"name": "OpenRouter", "role": "creative intelligence (director, critic, image, video)", "connected": present("OPENROUTER_API_KEY"), "authorised": True},
        {"name": "Notion", "role": "institutional guidance (read-only snapshot)", "connected": notion.status().get("present"), "authorised": bool(granted.get("notion_read")),
         "note": "snapshot " + str(notion.status().get("revision")) + ("; automatic sync needs a read-only integration token" if not present("NOTION_TOKEN") else "")},
        {"name": "Shopify", "role": "storefront and checkout", "connected": present("SHOPIFY_ADMIN_TOKEN") or (present("SHOPIFY_CLIENT_ID") and present("SHOPIFY_CLIENT_SECRET")), "authorised": bool(granted.get("shopify_write")), "note": "local theme preview only; no live writes"},
        {"name": "Apliiq", "role": "garments, decoration and fulfilment", "connected": present("APLIIQ_APP_ID") and present("APLIIQ_SHARED_SECRET"), "authorised": bool(granted.get("apliiq_read")), "note": ("live catalogue read; designs need separate write authorisation" if granted.get("apliiq_read") else "catalogue from public pages; supplier facts need confirmation")},
        {"name": "Instagram (Meta)", "role": "publication", "connected": present("META_ACCESS_TOKEN"), "authorised": bool(granted.get("meta_publish")), "note": "schedules are dry runs"},
    ]
    stage = "mock" if llm.mock() else os.environ.get("WONDER_STAGE", "none")
    return {"models": {k: st[k] for k in ("director", "critic", "image", "video")}, "session": st["session"], "stage": stage, "caps": llm.authorized_caps(),
            "spent": llm.spent_upper(stage), "integrations": integrations, "notion": notion.status(), "access": access_info()}


def access_info():
    host = os.environ.get("WONDER_HOST", "127.0.0.1"); cloud = bool(os.environ.get("WONDER_DATA"))
    return {"host": host, "lan": host not in ("127.0.0.1", "localhost"), "code_required": cloud or host not in ("127.0.0.1", "localhost"), "cloud": cloud,
            "env": os.environ.get("WONDER_ENV", "production" if cloud else "local"), "release": os.environ.get("RAILWAY_GIT_COMMIT_SHA", "")[:7] or None,
            "backup": "/api/backup", "notion_token": bool(os.environ.get("NOTION_TOKEN")), "disk": _disk()}


def _disk():
    """Space on the data volume (cloud) or this Mac's disk, so HQ can warn before it fills."""
    import shutil
    try: u = shutil.disk_usage(os.environ.get("WONDER_DATA") or ROOT); return {"used_gb": round(u.used / 1e9, 2), "total_gb": round(u.total / 1e9, 2), "free_gb": round(u.free / 1e9, 2)}
    except OSError: return None


def performance():
    from . import analytics
    try: return analytics.summary() if hasattr(analytics, "summary") else {}
    except Exception as e: return {"note": f"no performance data ({type(e).__name__})"}


# ------------------------------------------------------------------ owner actions on assets, products and editions
def asset_decision(eid, aid, verdict, note=""):
    """approve (binds to the exact current version and what it was built from) | reject | hold. Changing the asset later invalidates only its own approval."""
    S = Store(hq._edir(eid))
    if aid not in S.ids(): raise ValueError("unknown asset")
    if verdict == "approve":
        r = S.approve(aid, "creative", by="owner", note=note)
    elif verdict in ("reject", "hold"):
        S.set_status(aid, "rejected" if verdict == "reject" else "held", f"owner: {note}".strip()); r = S.decide(aid, f"owner_{verdict}", note, by="owner")
    else: raise ValueError("verdict must be approve, reject or hold")
    if note: register.learn(note, observation=f"owner {verdict} of {aid} (version {(S.head(aid) or {}).get('n')})", label="owner decision", edition=eid)
    return {"ok": True, "asset": aid, "verdict": verdict, "record": r}


def product_decision(eid, key, verdict, note=""):
    if verdict not in ("approve", "reject", "note"): raise ValueError("bad verdict")
    r = hq.decide(eid, f"product:{key}", verdict, note)
    if note: register.learn(note, observation=f"owner {verdict} of product {key}", label="owner decision", edition=eid)
    return r


def edition_decision(eid, verdict, note=""):
    if verdict not in ("approve", "reject", "note"): raise ValueError("bad verdict")
    r = hq.decide(eid, "edition", verdict, note)
    if verdict == "reject": register.update(eid, status="rejected", by="owner (HQ)", note=note)
    if note: register.learn(note, observation=f"owner {verdict} of the edition", label="owner decision", edition=eid)
    return r


def creative_feedback(eid, text, target=None, cap_usd=None):
    """Owner feedback on an asset, a product, the mosaic or the whole edition becomes a targeted session for Wonder's director: change only what the
    feedback needs, keep the incumbent versions, preserve what the owner approved, and show before/after. Also recorded as an owner decision."""
    text = " ".join(str(text).split())[:2000]
    if not text: raise ValueError("write the feedback")
    if not toolkit._is_op(eid): raise ValueError("feedback to the director works on editions made by the director")
    hq.decide(eid, f"asset:{target}" if target and not str(target).startswith(("product:", "mosaic", "edition")) else (target or "edition"), "note", text)
    register.learn(text, observation=f"owner feedback on {target or 'the edition'}", label="owner decision", edition=eid)
    S = Store(EDITIONS / eid); keep = [i for i in S.ids() if S.approval_valid(i, "creative")]
    what = {None: "the edition as a whole", "mosaic": "the profile mosaic (arrangement, sequence and which pieces earn their place)"}.get(target, f"'{target}'")
    instr = (f"The owner's feedback on {what} in edition '{eid}':\n\n“{text}”\n\nAct on this feedback ({'change' if target not in (None, 'mosaic') else 'curate'} mode). "
             f"Change only what it needs; never overwrite: make new versions beside the incumbents and show before/after. Preserve what the owner approved"
             + (f" ({', '.join(keep)})" if keep else "") + ". Rebuild the edition when done so HQ shows the result, and say which approvals the change affects.")
    s = operate.create(instr, cap_usd=cap_usd, edition=eid)
    return operate.start_background(s["id"])


# ------------------------------------------------------------------ software feedback for Claude Code (separate from creative feedback)
def software_done(at, release=""):
    """Claude Code marks a software note handled once the change is deployed (matched by its timestamp)."""
    if not SOFTWARE.exists(): raise ValueError("no software notes")
    lines = SOFTWARE.read_text().splitlines(); hit = False
    for i, line in enumerate(lines):
        if line.startswith(f"- [ ] {at} "): lines[i] = line.replace("- [ ]", "- [x]", 1) + (f" (done in {release})" if release else ""); hit = True
    if not hit: raise ValueError("no open note with that time")
    SOFTWARE.write_text("\n".join(lines) + "\n"); return {"ok": True}


def software_notes():
    if not SOFTWARE.exists(): return []
    rows = []
    for line in SOFTWARE.read_text().splitlines():
        m = re.match(r"- \[( |x)\] (\d{4}-\d\d-\d\d \d\d:\d\d) (?:\(([^)]*)\) )?(.*)", line)
        if m: rows.append({"done": m.group(1) == "x", "at": m.group(2), "screen": m.group(3) or "", "text": m.group(4)})
    return rows


def software_note(text, screen=""):
    text = " ".join(str(text).split())[:1500]
    if not text: raise ValueError("write the note")
    if not SOFTWARE.exists():
        SOFTWARE.write_text("# Software feedback for Claude Code\n\nNotes from the owner about Wonder HQ and the storefront (the software, not the creative work). Claude Code ticks them off when done.\n\n")
    screen = re.sub(r"[^\w /#:-]", "", str(screen))[:60]
    with open(SOFTWARE, "a") as f: f.write(f"- [ ] {time.strftime('%Y-%m-%d %H:%M')} " + (f"({screen}) " if screen else "") + text + "\n")
    return {"ok": True}

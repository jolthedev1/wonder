"""THE EDITION REGISTER (Notion page 11) and institutional learning (page 12), kept in the repository where the work actually is.

knowledge/register.json   one entry per edition or named reference: stable id, status (page 11 vocabulary), the actual files to look at, creative
                          record (lenses, subjects, traditions, motifs...), owner decisions, lessons, and an append-only history.
knowledge/learning.jsonl  dated lessons: observation, outcome, reusable lesson, label (owner decision | verified result | hypothesis | historical report).

The director reads and adds to both through the toolkit; code keeps the operational fields true (status, manifest, previews, cost) whenever an edition is
built or the owner decides. Notion stays the institutional index: `python -m wonder.register patch` writes a Markdown patch of everything not yet in Notion
for the owner (or a future write-enabled sync) to apply. Nothing here is ever written to Notion automatically.

  python -m wonder.register list | patch | seed"""
import fcntl, json, re, sys, time
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REGISTER = ROOT / "knowledge" / "register.json"
LEARNING = ROOT / "knowledge" / "learning.jsonl"
PATCHES = ROOT / "knowledge" / "notion_patches"
STATUSES = ("idea", "exploratory", "shortlisted", "owner-selected", "in production", "internally accepted", "owner-approved", "commercially cleared",
            "scheduled", "published", "held", "rejected", "retired", "incomplete", "owner-approved reference")
CREATIVE = ("premise", "lenses", "subjects", "settings", "emotional_register", "traditions", "palette", "compositions", "formats", "barrier", "products",
            "apparel_motifs", "nearest_similar", "differences", "rejected_alternatives", "lessons", "avoid_repeating")
LABELS = ("owner decision", "verified result", "hypothesis", "historical report", "proposed method")


_REAL = (REGISTER, LEARNING)


def _reg():
    """Fixture runs (WONDER_MOCK=1) read a copy of the real register and never write into it."""
    from . import llm
    if llm.mock() and (REGISTER, LEARNING) == _REAL:
        m = ROOT / "state" / "mock_register.json"
        if not m.exists() and REGISTER.exists(): m.parent.mkdir(parents=True, exist_ok=True); m.write_text(REGISTER.read_text())
        return m, ROOT / "state" / "mock_learning.jsonl"
    return REGISTER, LEARNING


@contextmanager
def _locked():
    r = _reg()[0]; r.parent.mkdir(parents=True, exist_ok=True)
    with open(str(r) + ".lock", "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX); yield


def load():
    r = _reg()[0]; return json.loads(r.read_text()) if r.exists() else {"entries": []}


def _save(reg):
    r = _reg()[0].resolve(); tmp = r.with_suffix(".tmp"); tmp.write_text(json.dumps(reg, indent=1, ensure_ascii=False)); tmp.replace(r)


def _now(): return time.strftime("%Y-%m-%d %H:%M")


def get(eid):
    return next((e for e in load()["entries"] if e["id"] == eid), None)


def entries(query=None):
    out = load()["entries"]
    if query:
        q = str(query).lower(); out = [e for e in out if q in json.dumps(e, ensure_ascii=False).lower()]
    return out


def update(eid, *, status=None, note="", by="code", creative=None, ops=None, title=None, kind=None):
    """Upsert one entry. creative: director-written fields (CREATIVE); ops: code-owned facts (manifest, previews, cost...). History is appended, never rewritten."""
    if status and status not in STATUSES: raise ValueError(f"status must be one of {STATUSES}")
    bad = [k for k in (creative or {}) if k not in CREATIVE]
    if bad: raise ValueError(f"unknown register field(s) {bad}; allowed: {CREATIVE}")
    with _locked():
        reg = load(); e = next((x for x in reg["entries"] if x["id"] == eid), None)
        if e is None:
            e = {"id": eid, "title": title or eid, "kind": kind or "edition", "status": status or "exploratory", "images": [], "creative": {}, "ops": {}, "history": [], "notion_synced": None}
            reg["entries"].append(e)
        if title: e["title"] = title
        if kind: e["kind"] = kind
        if creative: e["creative"].update({k: v for k, v in creative.items()})
        if ops: e["ops"].update(ops); e["images"] = ops.get("images", e["images"])
        changed = status and status != e["status"]
        if status: e["status"] = status
        if changed or note: e["history"].append({"at": _now(), "status": e["status"], "by": by, "note": str(note)[:1000]})
        e["updated"] = _now(); _save(reg); return e


def learn(lesson, observation="", label="hypothesis", edition=None, session=None, outcome="", cost_usd=None, open_question=""):
    if label not in LABELS: raise ValueError(f"label must be one of {LABELS}")
    row = {"at": _now(), "label": label, "observation": str(observation)[:2000], "outcome": str(outcome)[:1000], "lesson": str(lesson)[:2000],
           "edition": edition, "session": session, "cost_usd": cost_usd, "open_question": str(open_question)[:500], "notion_synced": None}
    with _locked(), open(_reg()[1], "a") as f: f.write(json.dumps(row, ensure_ascii=False) + "\n")
    return row


def lessons(n=40):
    f = _reg()[1]; return [json.loads(l) for l in f.read_text().splitlines()[-n:] if l.strip()] if f.exists() else []


def status_of(eid):
    """Status from the deterministic record: the draft stage, validation and the owner's decisions in HQ."""
    from . import hq, toolkit
    d = toolkit.draft(eid)
    try: st = hq.state(eid).get("decisions", {}).get("edition") or {}
    except ValueError: st = {}                            # not built yet: HQ does not know it
    ed = json.loads((toolkit.EDITIONS / eid / "edition.json").read_text()) if (toolkit.EDITIONS / eid / "edition.json").exists() else {}
    blockers = (ed.get("validation") or {}).get("blockers", [])
    if st.get("verdict") == "reject": return "rejected"
    if d.get("stage") == "production":
        if st.get("verdict") == "approve" and "Selected for production" not in (st.get("note") or ""): return "owner-approved"
        return "internally accepted" if ed and not blockers else "in production"
    if st.get("verdict") == "approve": return "owner-selected"
    if d.get("stage") == "asset": return "internally accepted" if ed else "exploratory"
    return "shortlisted" if ed and not blockers else "exploratory"


def from_build(eid, ed):
    """Called by manifest.build: keep the operational record exact (status, manifest, previews, cost, knowledge revision)."""
    base = f"editions/{eid}/"
    imgs = list(dict.fromkeys([base + h["file"] for h in ed.get("hero") or [] if h.get("file")] + [base + m["file"] for m in ed.get("media", []) if m.get("type") == "image" and m.get("file")]))[:6]
    ops = {"manifest": f"editions/{eid}/edition.json", "review_pack": f"editions/{eid}/review-pack.html", "grid": (ed.get("grid") or {}).get("file"),
           "images": imgs, "stage": ed.get("stage"), "cost_usd": (ed.get("costs") or {}).get("total_usd"), "knowledge_revision": (ed.get("knowledge") or {}).get("revision"),
           "products": [p.get("name") for p in ed.get("products", [])], "blockers": len((ed.get("validation") or {}).get("blockers", [])), "fixture": "[FIXTURE RUN]" in str(ed.get("status", ""))}
    st = status_of(eid)
    return update(eid, title=ed.get("title"), kind="edition", status=st, ops=ops, note=f"built: {ed.get('status', '')[:200]}")


# ------------------------------------------------------------------ Notion patch (the platform never writes to Notion itself)
def patch(mark=True):
    reg = load(); new = [e for e in reg["entries"] if e.get("notion_synced") != e.get("updated")]
    ls = [r for r in lessons(10_000) if not r.get("notion_synced")]
    if not new and not ls: return None
    PATCHES.mkdir(parents=True, exist_ok=True); f = PATCHES / f"{time.strftime('%Y-%m-%d-%H%M')}-register-and-lessons.md"
    lines = ["# Proposed Notion update (generated; apply by hand to pages 11 and 12, or by a write-enabled sync)", ""]
    if new:
        lines += ["## Page 11. Edition Register: new or changed entries", ""]
        for e in new:
            c = e.get("creative", {}); o = e.get("ops", {})
            lines += [f"### {e['title']} (`{e['id']}`)", f"- **Status:** {e['status']}" + (" (fixture run, not real work)" if o.get("fixture") else "")]
            for k in CREATIVE:
                if c.get(k): lines.append(f"- **{k.replace('_', ' ').capitalize()}:** {c[k] if isinstance(c[k], str) else json.dumps(c[k], ensure_ascii=False)}")
            for k in ("manifest", "review_pack", "grid", "cost_usd", "knowledge_revision"):
                if o.get(k) is not None: lines.append(f"- **{k.replace('_', ' ').capitalize()}:** {o[k]}")
            lines += [f"- {h['at']} {h['status']} ({h['by']}): {h['note']}" for h in e.get("history", [])[-5:]] + [""]
    if ls:
        lines += ["## Page 12. Knowledge upkeep: lessons", ""]
        lines += [f"- {r['at']} [{r['label']}] {r['lesson']}" + (f" (observed: {r['observation']})" if r.get("observation") else "") + (f" edition {r['edition']}" if r.get("edition") else "") for r in ls]
    f.write_text("\n".join(lines) + "\n")
    rel = str(f.relative_to(ROOT)) if f.resolve().is_relative_to(ROOT) else str(f)
    if mark:
        with _locked():
            reg = load()
            for e in reg["entries"]:
                if any(x["id"] == e["id"] for x in new): e["notion_synced"] = e.get("updated")
            _save(reg)
            lf = _reg()[1]
            if ls and lf.exists():
                rows = [json.loads(l) for l in lf.read_text().splitlines() if l.strip()]
                for r in rows: r["notion_synced"] = r.get("notion_synced") or _now()
                lf.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    return rel


# ------------------------------------------------------------------ seed: Notion page 11's seed history, linked to the actual files in this repository
def _imgs(*globs):
    out = []
    for g in globs: out += sorted(str(p.relative_to(ROOT)) for p in ROOT.glob(g) if p.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp") and ".crit." not in p.name)
    return out


SEED = [  # (id, title, kind, status, lesson from Notion page 11 / 01, where the work is, image globs)
    ("ref-001", "The Antarctic Open", "reference", "owner-approved reference", "Familiar golf, charming penguins, premium miniature embroidery", "knowledge/references", ["knowledge/references/editions/ref-001_*", "knowledge/references/brief_p1_1.jpg"]),
    ("ref-002", "Another Saturday", "reference", "owner-approved reference", "Ordinary lunar lawn care, immediately readable", "knowledge/references", ["knowledge/references/editions/ref-002_*", "knowledge/references/brief_p6_6.jpg"]),
    ("ref-003", "Winter Break", "reference", "owner-approved reference", "Polar bear leisure, aspirational setting", "knowledge/references", ["knowledge/references/editions/ref-003_*", "knowledge/references/brief_p6_5.jpg"]),
    ("tidal-laundry", "Tidal Laundry", "exploration", "rejected", "Too quiet/conceptual", "editions/bakeoff-1", ["knowledge/references/negative/editorial_photo__*", "knowledge/references/negative/raster_illustration__*", "knowledge/references/negative/apparel_graphic__*"]),
    ("savile-row-octopus", "The Savile Row Octopus", "exploration", "rejected", "Confusing, contrived or thin", "editions/stage2-pitches (S18)", ["editions/stage2-pitches/assets/S18_*"]),
    ("cloud-herding", "The Cloud Herding Championships", "exploration", "rejected", "Confusing, contrived or thin; hard to read", "editions/stage2-pitches (S24)", ["editions/stage2-pitches/assets/S24_*"]),
    ("lighthouse-regatta", "The Lighthouse Regatta", "exploration", "rejected", "Confusing, contrived or thin; hard to read", "editions/stage2-pitches (S13)", ["editions/stage2-pitches/assets/S13_*"]),
    ("autumn-crew", "The Autumn Crew", "exploration", "rejected", "Confusing, contrived or thin", "editions/stage2-pitches (S16)", ["editions/stage2-pitches/assets/S16_*"]),
    ("last-stop-before-saturn", "Last Stop Before Saturn", "exploration", "held", "Mixed, not approved: recognizable world; execution insufficient", "editions/stage2-pitches (S10)", ["editions/stage2-pitches/assets/S10_*"]),
    ("volcano-lido", "The Volcano Lido", "exploration", "held", "Mixed, not approved: recognizable world; execution insufficient", "editions/stage2-pitches (S04)", ["editions/stage2-pitches/assets/S04_*"]),
    ("top-floor", "Top Floor", "exploration", "exploratory", "Not selected: editorial mechanics improved, taste not proven", "editions/stage3-worlds (P14)", ["editions/stage3-worlds/assets/P14_*"]),
    ("small-captains", "The Small Captains", "exploration", "exploratory", "Not selected: editorial mechanics improved, taste not proven", "editions/stage3-worlds (P15)", ["editions/stage3-worlds/assets/P15_*"]),
    ("ice-road-caravan", "The Ice Road Caravan", "exploration", "exploratory", "Not selected: editorial mechanics improved, taste not proven", "editions/stage3-worlds (P42)", ["editions/stage3-worlds/assets/P42_*"]),
    ("daily-loaf", "The Daily Loaf", "exploration", "retired", "Retired: repetitive, insufficiently premium, filler", "editions/edition-002 (P003)", ["editions/edition-002/assets/mood_P003*"]),
    ("club-sleeper", "The Club Sleeper", "exploration", "retired", "Retired: repetitive, insufficiently premium, filler", "editions/edition-002 (P005)", ["editions/edition-002/assets/mood_P005*"]),
    ("ocean-limited", "The Ocean Limited", "exploration", "retired", "Retired: repetitive, insufficiently premium, filler", "editions/edition-001, edition-002 (P006)", ["editions/edition-002/assets/mood_P006*"]),
]


def _stage3_names():
    """Check the stage3 world ids against their names in the repository (the seed must point at the right files)."""
    f = ROOT / "editions" / "stage3-worlds" / "edition.json"
    return {w["id"]: w.get("name") for w in json.loads(f.read_text()).get("worlds", [])} if f.exists() else {}


def seed():
    """Create the seed entries that do not exist yet (never overwrites an entry). Source: Notion page 11 seed history."""
    made = []
    for eid, title, kind, status, lesson, where, globs in SEED:
        if get(eid): continue
        e = update(eid, title=title, kind=kind, status=status, by="notion:11 seed history", note=lesson,
                   creative={"lessons": lesson}, ops={"where": where, "images": _imgs(*globs), "source": "Notion page 11 seed history (historical report, not finished inventory)"})
        with _locked():                                   # it came from Notion: nothing to send back
            reg = load(); next(x for x in reg["entries"] if x["id"] == eid)["notion_synced"] = e["updated"]; _save(reg)
        made.append(eid)
    return made


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or a[0] == "list": print(json.dumps([{k: e.get(k) for k in ("id", "title", "kind", "status")} | {"images": len(e.get("images", []))} for e in entries()], indent=1))
    elif a[0] == "seed": print(seed())
    elif a[0] == "patch": print(patch() or "nothing new for Notion")

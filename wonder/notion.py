"""READ-ONLY Notion mirror: Wonder's institutional knowledge lives in the owner's Notion workspace; the director reads a versioned Markdown copy in
knowledge/notion/ (fast, offline, free, works with any model, and git records how the constitution changed).

  python -m wonder.notion sync [root_page_id]      (default root: NOTION_ROOT_PAGE in .env, else the Wonder workspace page the owner gave)
  python -m wonder.notion import <capture.json>    (a read-only capture of the same pages, e.g. taken in the owner's signed-in browser)
  python -m wonder.notion status                   (snapshot revision, age, staleness)

The snapshot: knowledge/notion/NN-<slug>.md per page (00 = the homepage, the agent entry point), each headed by its Notion id, last edit time, content hash
and source; index.json holds the revision (hash of every page hash), the pages and the homepage's task routing table. Written atomically: a failed sync
leaves the last good snapshot in place. Git versions it; every session and edition records the revision it worked from.

Needs, all set by the OWNER: a Notion internal integration with READ content capability only, the Wonder pages shared with it, NOTION_TOKEN in .env, and
"notion_read": true in authorized_integrations.json. Every request goes through wonder/integrations.py (authorisation, logging, secret scrubbing). Nothing
is ever written to Notion. Pinned API version 2022-06-28 (pages, blocks, databases/query)."""
import hashlib, json, os, re, shutil, sys, time
from pathlib import Path
from . import integrations

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "knowledge" / "notion"
API = "https://api.notion.com/v1"
VERSION = "2022-06-28"
DEFAULT_ROOT = "434066a544b4817ca161dfe58a1f3ecb"
MAX_PAGES = 400


def _fetch(method, path, body=None):
    tok = os.environ.get("NOTION_TOKEN")
    if not tok: raise RuntimeError("NOTION_TOKEN is not set in .env (the owner creates a read-only Notion integration)")
    st, js = integrations.call("notion_read", method, API + path, headers={"Authorization": f"Bearer {tok}", "Notion-Version": VERSION}, body=body)
    if st != 200: raise RuntimeError(integrations.scrub(f"Notion {st} on {path}: {str(js)[:300]}"))
    return js


def _rt(items):
    out = ""
    for t in items or []:
        s = t.get("plain_text", ""); a = t.get("annotations") or {}
        if not s.strip(): out += s; continue
        if a.get("code"): s = f"`{s}`"
        if a.get("bold"): s = f"**{s}**"
        if a.get("italic"): s = f"*{s}*"
        if t.get("href"): s = f"[{s}]({t['href']})"
        out += s
    return out


def _children(fetch, bid):
    out, cur = [], None
    while True:
        js = fetch("GET", f"/blocks/{bid}/children?page_size=100" + (f"&start_cursor={cur}" if cur else ""))
        out += js.get("results", [])
        if not js.get("has_more"): return out
        cur = js.get("next_cursor")


def _title(page):
    for v in (page.get("properties") or {}).values():
        if v.get("type") == "title": return _rt(v.get("title")) or "Untitled"
    return "Untitled"


def _prop(v):
    t = v.get("type"); x = v.get(t)
    if t in ("title", "rich_text"): return _rt(x)
    if t in ("select", "status"): return (x or {}).get("name", "")
    if t == "multi_select": return ", ".join(o.get("name", "") for o in x or [])
    if t in ("number", "checkbox", "url", "email", "phone_number"): return "" if x is None else str(x)
    if t == "date": return (x or {}).get("start", "") or ""
    if t == "people": return ", ".join(p.get("name", "") for p in x or [])
    if t == "relation": return ", ".join(r.get("id", "")[:8] for r in x or [])
    if t == "files": return ", ".join(f.get("name", "") for f in x or [])
    if t in ("formula", "rollup"): return json.dumps(x)[:200]
    return ""


def _blocks_md(fetch, blocks, queue, depth=0):
    lines, ind = [], "  " * depth
    for b in blocks:
        t = b.get("type"); x = b.get(t) or {}; txt = _rt(x.get("rich_text"))
        if t == "paragraph": lines.append(ind + txt)
        elif t in ("heading_1", "heading_2", "heading_3"): lines.append("\n" + "#" * (int(t[-1]) + 1) + " " + txt)
        elif t == "bulleted_list_item": lines.append(f"{ind}- {txt}")
        elif t == "numbered_list_item": lines.append(f"{ind}1. {txt}")
        elif t == "to_do": lines.append(f"{ind}- [{'x' if x.get('checked') else ' '}] {txt}")
        elif t in ("quote", "callout"): lines.append(f"{ind}> {txt}")
        elif t == "code": lines.append(f"```{x.get('language', '')}\n{txt}\n```")
        elif t == "divider": lines.append("---")
        elif t == "toggle": lines.append(f"{ind}**{txt}**")
        elif t == "table_row": lines.append(ind + "| " + " | ".join(_rt(c) for c in x.get("cells", [])) + " |")
        elif t == "child_page": queue.append(("page", b["id"])); lines.append(f"{ind}- (sub-page) {x.get('title', '')} -> see its own file")
        elif t == "child_database": queue.append(("database", b["id"])); lines.append(f"{ind}- (database) {x.get('title', '')} -> see its own file")
        elif t in ("image", "file", "pdf", "video"):
            src = (x.get("file") or x.get("external") or {}).get("url", ""); cap = _rt(x.get("caption"))
            lines.append(f"{ind}[{t}: {cap or 'no caption'}] (Notion-hosted file; not downloaded)" if "amazonaws" in src or "notion" in src else f"{ind}[{t}: {cap}]({src})")
        elif t == "bookmark": lines.append(f"{ind}[bookmark]({x.get('url', '')})")
        elif txt: lines.append(ind + txt)
        if b.get("has_children") and t not in ("child_page", "child_database"):
            lines += _blocks_md(fetch, _children(fetch, b["id"]), queue, depth + 1)
    return lines


def _slug(s): return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:60] or "page"


STALE_DAYS = 14


def _h(text): return hashlib.sha256(text.encode()).hexdigest()


def _fname(page, root):
    m = re.match(r"\s*(\d{1,2})[.\s]", page["title"])
    if page["id"] == root: return "00-home.md"
    return f"{int(m.group(1)):02d}-{_slug(page['title'][m.end():])}.md" if m else f"{_slug(page['title'])}-{page['id'][:8]}.md"


def routing(md):
    """The homepage's 'If asked to... / Read these pages' table -> [{task, pages:[NN], note}]."""
    out = []
    for line in md.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")] if line.strip().startswith("|") else []
        if len(cells) >= 2 and cells[0] and not set(cells[0]) <= set("- ") and not cells[0].lower().startswith("if asked"):
            nums = re.findall(r"\b(\d{2})\b", cells[1]) if cells[1] else []
            out.append({"task": cells[0], "pages": nums, "note": cells[1]})
    return out


def write_snapshot(pages, source, root=DEFAULT_ROOT, out=OUT, captured=None):
    """pages: [{id, title, last_edited, url, parent, md}] -> versioned Markdown snapshot, swapped in atomically."""
    root = root.replace("-", ""); out = Path(out).resolve(); tmp = Path(str(out) + ".tmp"); shutil.rmtree(tmp, ignore_errors=True); tmp.mkdir(parents=True)
    index, names = [], set()
    for p in pages:
        pid = p["id"].replace("-", ""); name = _fname({**p, "id": pid}, root)
        if name in names: name = name[:-3] + f"-{pid[:8]}.md"
        names.add(name); body = p["md"].strip() + "\n"; h = _h(body)
        head = (f"<!-- Notion snapshot (read-only). Edit in Notion, not here. id={pid} last_edited={p.get('last_edited', '')} sha256={h[:16]} source={source} -->\n"
                f"# {p['title']}\n\n")
        (tmp / name).write_text(head + body)
        index.append({"id": pid, "title": p["title"], "file": f"knowledge/notion/{name}", "number": name[:2] if name[:2].isdigit() else None,
                      "last_edited": p.get("last_edited"), "url": p.get("url"), "parent": p.get("parent"), "sha256": h})
    index.sort(key=lambda r: r["file"])
    home = next((p["md"] for p in pages if p["id"].replace("-", "") == root), "")
    rev = _h("".join(r["sha256"] for r in index))[:12]
    meta = {"revision": rev, "captured": captured or time.strftime("%Y-%m-%dT%H:%M:%S"), "source": source, "root": root, "pages": index, "routing": routing(home)}
    (tmp / "index.json").write_text(json.dumps(meta, indent=1))
    old = Path(str(out) + ".old"); shutil.rmtree(old, ignore_errors=True)
    if out.exists(): out.rename(old)
    tmp.rename(out); shutil.rmtree(old, ignore_errors=True)
    return {"revision": rev, "pages": len(index), "out": str(out)}


def import_capture(path, out=OUT):
    d = json.loads(Path(path).read_text())
    return write_snapshot(d["pages"], d.get("source", "capture"), d.get("root", DEFAULT_ROOT), out, captured=d.get("captured"))


def index(out=OUT):
    f = Path(out) / "index.json"
    return json.loads(f.read_text()) if f.exists() else None


def status(out=OUT):
    ix = index(out)
    if not ix: return {"present": False, "note": "No Notion snapshot: the director works from the repository's knowledge only."}
    import datetime as _dt
    try:
        t = _dt.datetime.fromisoformat(ix["captured"].replace("Z", "+00:00"))
        age = (time.time() - (t.timestamp() if t.tzinfo else time.mktime(t.timetuple()))) / 86400
    except ValueError: age = None
    return {"present": True, "revision": ix["revision"], "captured": ix["captured"], "source": ix["source"], "pages": len(ix["pages"]),
            "age_days": None if age is None else round(age, 1), "stale": age is not None and age > STALE_DAYS}


def resolve(ref, out=OUT):
    """'05', 'notion:05', 'home', or part of a title -> the snapshot file path (relative to the repo), else None."""
    ix = index(out)
    if not ix: return None
    r = str(ref).strip().lower().removeprefix("notion:").strip()
    if r in ("home", "00", "0", "index", "homepage"): r = "00"
    if r.isdigit(): r = f"{int(r):02d}"
    for p in ix["pages"]:
        if p["number"] == r: return p["file"]
    hits = [p["file"] for p in ix["pages"] if r and r in p["title"].lower()]
    return hits[0] if len(hits) == 1 else None


def sync(root=None, fetch=None, out=OUT):
    """Mirror the root page and everything beneath it through the official API, then write the snapshot (atomic; git keeps the history)."""
    fetch = fetch or _fetch; root = (root or os.environ.get("NOTION_ROOT_PAGE") or DEFAULT_ROOT).replace("-", "")
    queue, seen, pages = [("page", root)], set(), []
    while queue and len(seen) < MAX_PAGES:
        kind, pid = queue.pop(0)
        if pid in seen: continue
        seen.add(pid)
        if kind == "page":
            pg = fetch("GET", f"/pages/{pid}"); title = _title(pg)
            props = {k: _prop(v) for k, v in (pg.get("properties") or {}).items() if v.get("type") != "title" and _prop(v)}
            body = _blocks_md(fetch, _children(fetch, pid), queue)
        else:
            db = fetch("GET", f"/databases/{pid}"); title = _rt(db.get("title")) or "Untitled database"; props = {}
            rows, cur = [], None
            while True:
                js = fetch("POST", f"/databases/{pid}/query", {"page_size": 100, **({"start_cursor": cur} if cur else {})}); rows += js.get("results", [])
                if not js.get("has_more"): break
                cur = js.get("next_cursor")
            body = [f"Database with {len(rows)} entries (each entry has its own file)."]
            for r in rows:
                queue.append(("page", r["id"])); body.append(f"- {_title(r)}: " + "; ".join(f"{k}: {_prop(v)}" for k, v in (r.get("properties") or {}).items() if v.get("type") != "title" and _prop(v)))
            pg = db
        md = ("\n".join(f"- **{k}:** {v}" for k, v in props.items()) + "\n\n" if props else "") + "\n".join(body).strip()
        pages.append({"id": pid, "title": title, "last_edited": pg.get("last_edited_time"), "url": pg.get("url"), "parent": "", "md": md})
    r = write_snapshot(pages, "Notion API (read-only integration)", root, out)
    return {**r, "truncated": bool(queue)}


if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "sync": print(json.dumps(sync(a[1] if len(a) > 1 else None), indent=1))
    elif a and a[0] == "import": print(json.dumps(import_capture(a[1]), indent=1))
    elif a and a[0] == "status": print(json.dumps(status(), indent=1))
    else: print(__doc__)

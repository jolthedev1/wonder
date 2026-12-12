"""READ-ONLY Notion mirror: Wonder's institutional knowledge lives in the owner's Notion workspace; the director reads a versioned Markdown copy in
knowledge/notion/ (fast, offline, free, works with any model, and git records how the constitution changed).

  python -m wonder.notion sync [root_page_id]      (default root: NOTION_ROOT_PAGE in .env, else the Wonder workspace page the owner gave)

Needs, all set by the OWNER: a Notion internal integration with READ content capability only, the Wonder pages shared with it, NOTION_TOKEN in .env, and
"notion_read": true in authorized_integrations.json. Every request goes through wonder/integrations.py (authorisation, logging, secret scrubbing). Nothing
is ever written to Notion. Pinned API version 2022-06-28 (pages, blocks, databases/query)."""
import json, os, re, sys, time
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


def sync(root=None, fetch=None, out=OUT):
    """Mirror the root page and everything beneath it. Replaces the previous mirror atomically (git keeps the history)."""
    fetch = fetch or _fetch; root = (root or os.environ.get("NOTION_ROOT_PAGE") or DEFAULT_ROOT).replace("-", "")
    tmp = Path(str(out) + ".tmp"); import shutil; shutil.rmtree(tmp, ignore_errors=True); tmp.mkdir(parents=True)
    queue, seen, index = [("page", root)], set(), []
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
        name = f"{_slug(title)}-{pid.replace('-', '')[:8]}.md"
        head = f"<!-- Mirrored read-only from Notion. Edit in Notion, not here. id={pid} last_edited={pg.get('last_edited_time', '')} -->\n# {title}\n"
        if props: head += "\n" + "\n".join(f"- **{k}:** {v}" for k, v in props.items()) + "\n"
        (tmp / name).write_text(head + "\n" + "\n".join(body).strip() + "\n")
        index.append({"id": pid, "kind": kind, "title": title, "file": f"knowledge/notion/{name}", "last_edited": pg.get("last_edited_time"), "url": pg.get("url")})
    (tmp / "index.json").write_text(json.dumps({"synced": time.strftime("%Y-%m-%d %H:%M:%S"), "root": root, "pages": index, "truncated": bool(queue)}, indent=1))
    old = Path(str(out) + ".old"); shutil.rmtree(old, ignore_errors=True)
    if Path(out).exists(): Path(out).rename(old)
    tmp.rename(out); shutil.rmtree(old, ignore_errors=True)
    return {"pages": len(index), "truncated": bool(queue), "out": str(out)}


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "sync": print(json.dumps(sync(sys.argv[2] if len(sys.argv) > 2 else None), indent=1))
    else: print(__doc__)

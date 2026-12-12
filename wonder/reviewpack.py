"""Review Pack: ONE canonical edition manifest (editions/<id>/edition.json) -> three synchronized outputs:
  review-pack.html (local Wonder HQ page / shareable), review-pack.pdf, exports/<id>-edition.zip (+ per-product ZIPs, file manifest).
Sections are turned into neutral blocks first, then rendered to HTML and PDF from the same blocks, so they cannot drift apart.
Missing data renders as an honest 'not yet produced' / 'needs confirmation' note; nothing is invented.
Manifest v2 (all keys optional except id/title): see knowledge/review_pack_schema.md.   CLI: python -m wonder.reviewpack <edition-id>"""
import hashlib, html, io, json, re, sys, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EDITIONS = ROOT / "editions"
NYP = "Not yet produced."
CONFIRM = "needs confirmation"


def _g(d, *keys, default=None):
    for k in keys:
        if not isinstance(d, dict) or k not in d or d[k] in (None, "", []):
            return default
        d = d[k]
    return d


_HEX = re.compile(r"^#[0-9a-fA-F]{3,8}$")


def safe_name(x, default="x"):
    return re.sub(r"[^\w.-]", "_", str(x))[:60] or default


def safe_file(edir, rel):
    """A manifest path is model-written data: only plain files inside the edition dir (not symlinks, not exports/ or state/) may be packaged or embedded."""
    try:
        p = (Path(edir) / str(rel))
        r = p.resolve()
        if p.is_symlink() or not r.is_file() or not r.is_relative_to(Path(edir).resolve()):
            return None
        if r.relative_to(Path(edir).resolve()).parts[0] in ("exports", "state"):
            return None
        return r
    except (OSError, ValueError):
        return None


def money(v):
    return f"${v:,.2f}" if isinstance(v, (int, float)) else CONFIRM


def blocks(ed):
    """Return [(section_title, [block...])]. Block = ('p',text) ('img',relpath,caption) ('table',[[..]]) ('note',text) ('list',[..]) ('h',text)"""
    S = []
    status = ed.get("status") or ("PITCH (preliminary concept, not a produced edition)" if ed.get("kind") == "pitches" else "")
    # 1 The edition
    b = [("note", f"{ed.get('label', '')} {status}".strip())] if (ed.get("label") or status) else []
    for k, t in [("premise", "Premise"), ("overview", "Overview"), ("rationale", "Creative rationale"), ("consumer_experience", "Intended consumer experience"),
                 ("art_direction", "Art direction")]:
        if ed.get(k):
            b.append(("h", t)); b.append(("p", ed[k]))
    for h in ed.get("hero", []):
        b.append(("img", h["file"], h.get("caption", "")))
    pal = [c for c in (ed.get("palette") or []) if isinstance(c, str) and _HEX.match(c)]
    if pal:
        b.append(("palette", pal))
    if ed.get("typography"):
        b.append(("table", [["Typography", "Use"]] + [[k, v] for k, v in ed["typography"].items()]))
    S.append((f"1. The edition: {ed.get('title', '')}" + (f" (Edition No. {ed['number']:03d})" if isinstance(ed.get("number"), int) else ""), b or [("note", NYP)]))
    # 2 Apparel
    b = []
    for p in ed.get("products", []):
        b.append(("target", f"product:{safe_name(p.get('key', 'product'))}", p.get("name", "Product"), "product"))
        b.append(("h", f"{p.get('name', p.get('key', 'Product'))} ({p.get('category', '')})"))
        b.append(("p", p.get("rationale", "")))
        for m in p.get("mockups", []):
            b.append(("img", m["file"], m.get("caption", "")))
        sup = p.get("supplier", {}); dec = p.get("decoration", {}); pr = p.get("pricing", {})
        rows = [["Supplier", sup.get("name") or CONFIRM], ["Manufacturer / garment model", sup.get("garment") or CONFIRM], ["Supplier SKU", sup.get("sku") or CONFIRM],
                ["Supplier URL", sup.get("url") or CONFIRM], ["Fabric / weight / construction", sup.get("fabric") or CONFIRM],
                ["Sizes", sup.get("sizes") or CONFIRM], ["Selected colourway", p.get("colorway") or CONFIRM], ["Alternative colourways", ", ".join(p.get("alt_colorways", [])) or CONFIRM],
                ["Decoration", dec.get("method") or CONFIRM], ["Placement", dec.get("placement") or CONFIRM], ["Artwork size", dec.get("size") or CONFIRM],
                ["Retail price (proposed)", money(pr.get("retail"))], ["Manufacturing cost", money(pr.get("cost")) + (" (estimate)" if pr.get("cost_is_estimate", True) and pr.get("cost") else "")],
                ["Contribution margin", money(pr.get("margin"))]]
        b.append(("table", rows))
        if p.get("verdict"):
            b.append(("note", "Critic/director verdict on this product: " + p["verdict"]))
    S.append(("2. The apparel collection", b or [("note", NYP)]))
    # 3 Manufacturing artwork
    b = []
    for p in ed.get("products", []):
        a = p.get("artwork", {})
        if a:
            b.append(("h", p.get("name", p.get("key", ""))))
            b.append(("table", [["File", "Path"]] + [[k, v] for k, v in a.items() if isinstance(v, str)]))
            if a.get("status"):
                b.append(("note", "Artwork status: " + a["status"]))
    S.append(("3. Manufacturing artwork", b or [("note", NYP + " Conceptual graphics only at pitch stage; supplier-compatible files are produced for chosen concepts.")]))
    # 4 Chapter Barrier
    bar = ed.get("barrier", {})
    b = []
    if bar.get("idea"):
        b.append(("p", bar["idea"]))
    for k, cap in [("finished", "Finished panorama (wordmark, number and title applied by code)"), ("panorama", "Continuous panoramic illustration")]:
        if bar.get(k):
            b.append(("img", bar[k], cap))
    for i, t in enumerate(bar.get("tiles", []), 1):
        b.append(("img", t, f"Panel {i}"))
    if bar.get("order"):
        b.append(("p", "Publication order: " + " then ".join(bar["order"])))
    S.append(("4. Chapter Barrier", b or [("note", NYP)]))
    # 5 Media
    b = []
    for m in ed.get("media", []):
        b.append(("h", f"{m.get('id', '')}: {m.get('purpose', '')}"))
        if m.get("type") == "video":
            b.append(("video", m["file"], m.get("cover")))
        else:
            b.append(("img", m["file"], m.get("format", "")))
        b.append(("p", "Caption: " + (m.get("caption") or CONFIRM) + "  |  Alt: " + (m.get("alt") or CONFIRM)))
    for s in ed.get("scenes", []):
        b.append(("p", "Storyboard idea: " + s))
    if ed.get("motion"):
        b.append(("p", "Motion / film idea: " + ed["motion"]))
    S.append(("5. Individual media", b or [("note", NYP)]))
    # 6 Publication design / 7 schedule
    g = ed.get("grid", {})
    S.append(("6. Publication design (profile grid)", ([("img", g["file"], "Profile grid, 3:4 tiles, multiples of three")] if g.get("file") else [("note", NYP)])))
    sched = ed.get("schedule", [])
    rows = [["#", "Date", "Time", "TZ", "Platform", "Asset", "Format", "Caption"]] + [
        [str(i), x.get("date", ""), x.get("time", ""), x.get("tz", ""), x.get("platform", ""), x.get("asset", ""), x.get("format", ""), x.get("caption", "")]
        for i, x in enumerate(sched, 1)]
    ri = ed.get("rollout") or {}; rb = []
    if ri:
        rb += [("h", "Release concept"), ("p", str(ri.get("concept") or "")), ("p", str(ri.get("arc") or "")), ("p", "First nine tiles: " + str(ri.get("grid_note") or ""))]
        c = ri.get("critic") or {}
        if c: rb += [("h", f"Cross-family critic: {c.get('verdict')}" + (" (plan revised after it)" if ri.get("revised_after_critic") else "")), ("p", str(c.get("overall") or "")), ("list", [f"{x.get('post')}: {x.get('issue')}" for x in (c.get("problems") or [])])]
        if ri.get("left_out"): rb.append(("list", ["Left out on purpose: " + f"{x.get('token')}: {x.get('why')}" for x in ri["left_out"]]))
    if sched and any("purpose" in x for x in sched):
        rows = [["#", "Day", "Time", "Format", "Purpose", "Assets", "Caption", "Before posting"]] + [[str(i), x.get("date", ""), x.get("time", ""), x.get("format", ""), x.get("purpose") or "", x.get("asset", ""), x.get("caption", ""), "; ".join(map(str, x.get("needs_confirmation") or []))] for i, x in enumerate(sched, 1)]
    S.append(("7. Publishing schedule", rb + ([("table", rows)] if sched else [("note", NYP)])))
    # 8 Shopify
    sf = ed.get("storefront", {})
    S.append(("8. Shopify presentation", [("img", f["file"], f.get("caption", "")) for f in sf.get("previews", [])] or [("note", NYP)]))
    # 9 Economics
    eco = ed.get("economics") or {}
    c = ed.get("costs", {})
    b = []
    if c:
        b.append(("table", [["Creative production cost (verified from ledger)", "USD"]] + [[k, f"{v:.3f}"] for k, v in c.get("by_discipline", {}).items()] +
                  [["TOTAL", f"{c.get('total_usd', 0):.3f}" + (f" of authorised cap ${c['cap_usd']:.2f}" if c.get("cap_usd") else "")]]))
    if eco.get("products"):
        b.append(("table", [["Product", "Retail", "Cost", "Fees/shipping", "Margin", "Basis"]] + [
            [x["name"], money(x.get("retail")), money(x.get("cost")), x.get("fees", CONFIRM), money(x.get("margin")), x.get("basis", "estimate")] for x in eco["products"]]))
    S.append(("9. Economics", b or [("note", NYP)]))
    # 10 Criticism and owner actions
    b = []
    for rnd, per in (ed.get("critics") or {}).items():
        if not isinstance(per, dict):
            continue
        for m, r in per.items():
            if isinstance(r, dict) and r.get("batch"):
                b.append(("h", f"Independent critic ({rnd}, {'Critic ' + str(list(per).index(m) + 1)})"))
                b.append(("p", r["batch"]))
    for k, t in [("process_notes", "The director's process notes (what was tried, rejected and why)"), ("strengths", "Strongest elements"), ("weaknesses", "Material weaknesses"), ("open_issues", "Outstanding manufacturing / commercial issues"),
                 ("assumptions", "Unverified assumptions")]:
        if ed.get(k):
            b.append(("h", t)); b.append(("list", ed[k]))
    if ed.get("knowledge"):
        k = ed["knowledge"]
        b.append(("h", "Institutional guidance used")); b.append(("list", [f"Notion snapshot revision {k.get('revision') or 'none'}" + (f" (current snapshot is {k['current']}: guidance changed since this edition began)" if k.get("current") and k.get("current") != k.get("revision") else ""),
                                                                      "Pages read by the director: " + (", ".join(k.get("pages_read") or []) or "none recorded")]))
    if ed.get("production_estimate"):
        b.append(("h", "Estimated cost to produce in full")); b.append(("p", json.dumps(ed["production_estimate"]) if not isinstance(ed["production_estimate"], str) else ed["production_estimate"]))
    b.append(("h", "Owner checklist"))
    b.append(("list", ["Review the edition", "Approve the individual products", "Download the manufacturing artwork", "Create the products in Apliiq",
                       "Order samples if appropriate", "Link the resulting products in Wonder HQ", "Approve the commercial release and publication schedule"]))
    S.append(("10. Independent criticism and owner actions", b))
    return S


def pitch_sections(ed):
    """Pitch boards (kind='pitches'): same block vocabulary, one section per miniature pitch, plus batch judgments and costs."""
    S = []
    c = ed.get("costs", {})
    S.append(("Overview", [("note", "Preliminary creative pitches, not produced editions. Images are cheap exploration renders; lettering is deliberately absent (applied by code later). "
                                    f"Spend ${c.get('total_usd', 0):.2f} of ${c.get('cap_usd', 0):.2f} authorised.")]))
    v2 = {p["seed"]: p for p in ed.get("pitches_v2", [])}
    verdicts = {}
    for rnd in ("round1",):
        for m, r in (ed.get("critics", {}).get(rnd) or {}).items():
            for lab, v in r.get("pitches", {}).items():
                verdicts.setdefault(lab, []).append((v.get("verdict", ""), v.get("assessment", "")))
    for i, p in enumerate(ed["pitches"], 1):
        a = p["apparel"]; lab = f"P{i}"
        b = [("note", p.get("tagline", "")), ("h", "Premise"), ("p", p["premise"]), ("h", "Overview"), ("p", p["overview"])]
        if p["img"].get("hero"):
            b.append(("img", p["img"]["hero"], "Hero image (round 1)"))
        if p["img"].get("product"):
            b.append(("img", p["img"]["product"], f"Apparel concept: {a['name']} ({a['product']}, {a['decoration']}): {a['graphic_description']}"))
        b += [("h", "Art direction"), ("p", p["art_direction"]), ("palette", [c for c in p.get("palette", []) if isinstance(c, str) and _HEX.match(c)]), ("h", "Potential editorial scenes"), ("list", p["scenes"]),
              ("h", "Motion / film potential"), ("p", p["motion"]), ("h", "Chapter Barrier idea"), ("p", p["barrier"])]
        if p["seed"] in v2:
            q = v2[p["seed"]]
            b.append(("h", "Refined after criticism"))
            b.append(("p", q.get("changes", "")))
            for k, cap in (("hero", "Hero (refined)"), ("product", f"Apparel (refined): {q['apparel']['name']} ({q['apparel']['product']})")):
                if q["img"].get(k): b.append(("img", q["img"][k], cap))
        for j, (vd, asx) in enumerate(verdicts.get(lab, []), 1):
            b.append(("h", f"Independent critic {j}: {vd}")); b.append(("p", asx))
        S.append((f"{i}. {p['title']}", [("target", f"pitch:{safe_name(p['seed'])}", p["title"], "proposal")] + b))
    cb = []
    for rnd, per in ed.get("critics", {}).items():
        if isinstance(per, dict):
            for j, (m, r) in enumerate(per.items(), 1):
                if isinstance(r, dict) and r.get("batch"):
                    cb.append(("h", f"{rnd}, critic {j}")); cb.append(("p", r["batch"]))
    if cb: S.append(("Batch judgments", cb))
    if c:
        S.append(("Spend", [("table", [["Discipline", "USD (verified from ledger)"]] + [[k, f"{v:.3f}"] for k, v in c["by_discipline"].items()] + [["TOTAL", f"{c['total_usd']:.3f}"]])]))
    return S


def _join(items):
    items = [str(x).strip() for x in (items if isinstance(items, (list, tuple)) else [items]) if str(x).strip()]
    return " ".join(x if x.endswith((".", "!", "?")) else x + "." for x in items) if any(x.endswith((".", "!", "?")) for x in items) else ", ".join(items)


def world_sections(ed):
    """Editorial-world proposals (kind='worlds'): per selected world the premise, world-building, hero + range scenes, 12-beat storyboard, apparel directions,
    Barrier idea, blind comprehension read and critic judgment; then the editor's notes on every world and spend."""
    c = ed.get("costs", {})
    S = [("Overview", [("note", "Preliminary editorial-world proposals: storyboards plus a few cheap visual explorations, not produced editions. "
                                f"Spend ${c.get('total_usd', 0):.2f} of ${c.get('cap_usd', 0):.2f} authorised.")])]
    worlds = {w["id"]: w for w in ed.get("worlds", [])}
    for wid in ed.get("selected", []):
        try:
            w, v = worlds[wid], ed["visuals"][wid]
            b = [("h", "The world"), ("p", f"{w['premise']}"), ("p", f"Familiar: {w['familiar']}  |  Extraordinary: {w['extraordinary']}"),
                 ("p", f"Inhabitants: {w['inhabitants']}"), ("p", "Environments: " + _join(w["environments"])),
                 ("p", "Rituals: " + _join(w["rituals"])), ("p", "Objects: " + _join(w["objects"]))]
            for k, cap in (("hero", "Hero"), ("scene1", "Range scene 1"), ("scene2", "Range scene 2"), ("scene3", "Range scene 3"), ("barrier", "Chapter Barrier thumbnail (lettering applied later by code)")):
                if v["img"].get(k): b.append(("img", v["img"][k], cap))
            bl = ed.get("blind", {}).get(wid)
            if bl: b += [("h", "Blind read of the hero (a reader shown only the image)"), ("p", f"{bl.get('description', '')} Unclear: {bl.get('unclear', '')} Legibility: {bl.get('legibility', '?')}/5")]
            b += [("h", "Editorial storyboard (12 beats)"), ("list", w["beats"]), ("h", "Apparel directions"),
                  ("table", [["Category", "Idea", "Decoration", "Placement", "Scale", "Colourway"]] + [[a.get("category", ""), a.get("idea", ""), a.get("decoration", ""), a.get("placement", ""), a.get("scale", ""), a.get("colorway", "")] for a in w["apparel"]]),
                  ("h", "Chapter Barrier direction"), ("p", w["barrier"])]
            cr = (ed.get("critic", {}).get("worlds") or {}).get(wid)
            if cr: b += [("h", f"Independent critic: {cr.get('verdict', '')}"), ("p", cr.get("assessment", ""))]
            S.append((f"{wid}: {w['name']}", [("target", f"world:{safe_name(wid)}", w["name"], "proposal")] + b))
        except (KeyError, TypeError) as e:
            S.append((f"{wid}", [("note", f"incomplete world data ({e})")]))
    eb = [("p", ed.get("editor", {}).get("batch", ""))] + [("p", f"{k}: {v}") for k, v in (ed.get("editor", {}).get("notes") or {}).items()]
    if ed.get("critic", {}).get("batch"): eb += [("h", "Critic on the batch"), ("p", ed["critic"]["batch"])]
    S.append(("Editor and critic notes on the whole batch", eb))
    if c: S.append(("Spend", [("table", [["Discipline", "USD (verified from ledger)"]] + [[k, f"{v:.3f}"] for k, v in c.get("by_discipline", {}).items()] + [["TOTAL", f"{c.get('total_usd', 0):.3f}"]])]))
    return S


def proposal_sections(ed):
    """Proposals (kind='proposals'): the strongest 1-3 editions as they would sit on the REAL profile (phone size first, then full size), each preview piece with its editorial purpose,
    the art direction and the curator's and profile critic's reasons; then spend. The owner judges the publication as a whole, not isolated mood sheets."""
    c = ed.get("costs", {}); S = [("Overview", [("note", ed.get("status", "") + f". Spend ${c.get('spent_usd', 0):.2f} of ${c.get('cap_usd', 0):.2f} for this run.")])]
    for p in ed.get("proposals", []):
        pr = p.get("profile") or {}; idn = p.get("identity") or {}
        b = [("target", f"world:{safe_name(p['id'])}", p.get("name", p["id"]), "proposal"), ("p", str(p.get("premise", "")))]
        if pr.get("phone"): b.append(("img", pr["phone"], "The profile at phone size, with the other proposals and the owner's reference editions as neighbours"))
        if pr.get("full"): b.append(("img", pr["full"], "The same profile at full size"))
        b += [("h", f"Art direction: {idn.get('name', '')}"), ("p", str(idn.get("argument", ""))), ("h", "Why it was chosen"), ("p", str(p.get("why_this_identity", "")))]
        for x in p.get("preview", []):
            if x.get("file"): b.append(("img", x["file"], f"{x.get('tile')}: {x.get('purpose', '')}. Without it: {x.get('if_removed', '')}. Presentation: {(x.get('presentation') or {}).get('mode', '')}"))
        S.append((f"{p['id']}: {p.get('name', '')}", b))
    if ed.get("audit_sample"): S.append(("Audit sample (premises not selected)", [("list", [f"{a['id']}: {a.get('premise', '')}" for a in ed["audit_sample"]])]))
    return S


def ideas_sections(ed):
    b = [("note", ed.get("status", ""))]
    for i in ed.get("ideas", []):
        b += [("target", f"idea:{safe_name(i['id'])}", i["id"], "idea"), ("p", i.get("premise", "")), ("p", "Image: " + str(i.get("image", "")))]
    return [("Premises", b)]


SLUGS = ["edition", "apparel", "artwork", "barrier", "media", "grid", "schedule", "storefront", "economics", "criticism"]


def sections(ed):
    try:
        if ed.get("kind") == "worlds": return world_sections(ed)
        if ed.get("kind") == "proposals": return proposal_sections(ed)
        if ed.get("kind") == "ideas": return ideas_sections(ed)
        if ed.get("kind") == "pitches": return pitch_sections(ed)
        out = []
        for title, bl in blocks(ed):
            m = re.match(r"(\d+)\.", title)
            if m and 1 <= int(m.group(1)) <= len(SLUGS):
                bl = [("target", f"section:{SLUGS[int(m.group(1)) - 1]}", title.split(": ")[0], "section")] + bl
            out.append((title, bl))
        return out
    except (KeyError, TypeError, AttributeError, ValueError) as e:  # a malformed model-written manifest must not stop the pack
        return [("Manifest problem", [("note", f"Could not render some sections from edition.json ({type(e).__name__}: {e}). Fix the manifest and rebuild.")])]


# ---------------- HTML ----------------
CSS = """:root{--ivory:#fbefdf;--ink:#1e2c22;--mute:#6f6a5c;--line:#e4d9c3}*{box-sizing:border-box}body{margin:0;background:var(--ivory);color:#1b2420;font:17px/1.6 Georgia,serif}
main{max-width:940px;margin:0 auto;padding:30px 5vw 120px}.wm{height:54px;border:0}h1{font-weight:400;font-size:clamp(32px,6vw,54px);line-height:1.05;margin:20px 0 4px}
h2{font:600 13px system-ui;letter-spacing:.16em;text-transform:uppercase;color:var(--mute);margin:56px 0 12px;border-top:1px solid var(--line);padding-top:20px}h3{font-size:19px;margin:22px 0 4px}
img,video{max-width:100%;display:block;margin:12px 0;border:1px solid var(--line)}.cap{font:13px system-ui;color:var(--mute)}table{border-collapse:collapse;font:14px/1.45 system-ui;width:100%;margin:10px 0}
td,th{padding:6px 10px 6px 0;text-align:left;border-bottom:1px solid var(--line);vertical-align:top}.note{background:#fff8ec;border:1px solid var(--line);padding:10px 14px;font:14px system-ui}
.bar{display:flex;flex-wrap:wrap;gap:6px;align-items:center;background:#fff8ec;border:1px solid var(--line);padding:8px 10px;margin:8px 0;font:13px system-ui}.hb{border:1px solid #cdbf9f;background:#fff;border-radius:4px;padding:4px 10px;cursor:pointer;font:13px system-ui}.hb.ok{background:#1e2c22;color:#fff;border-color:#1e2c22}.st{color:#6f6a5c;margin-left:6px}.st.approve{color:#1e6b3a}.st.reject{color:#b8332c}.lk{flex-basis:100%;display:flex;gap:6px}.lk input{flex:1;padding:5px 8px;border:1px solid #cdbf9f;border-radius:4px;font:13px system-ui}.sw{display:inline-block;width:44px;height:44px;margin:0 6px 6px 0;border:1px solid var(--line);vertical-align:top}"""


JS = '''<script>(function(){if(location.hostname!=="127.0.0.1"&&location.hostname!=="localhost")return;var E=%s;
function post(u,o){return fetch(u,{method:"POST",body:JSON.stringify(o)}).then(function(r){return r.json()})}
function btn(l,f,c){var b=document.createElement("button");b.textContent=l;b.className="hb "+(c||"");b.onclick=f;return b}
fetch("/api/state/"+E).then(function(r){return r.json()}).then(function(S){
document.querySelectorAll(".bar").forEach(function(bar){var t=bar.dataset.t,k=bar.dataset.k;
function paint(){var d=S.decisions[t];st.textContent=d?(d.verdict+(d.stale?" (stale: edition changed since)":"")+(d.note?": "+d.note:"")):"no decision yet";st.className="st "+(d&&!d.stale?d.verdict:"")}
var st=document.createElement("span");
function dec(v,ask){return function(){var n="";if(ask){n=prompt(ask)||"";if(!n)return}
if(v==="refine"&&S.v2){post("/api/propose",{edition:E,text:n,target:t}).then(function(p){if(p.error){alert(p.error);return}if(p.question){alert("Wonder asks: "+p.question);return}
var msg="Wonder would change: "+p.plan.map(function(x){return x.asset+" ("+x.reason+")"}).join("; ")+"\nRebuild: "+p.rebuild.join(", ")+"\nEstimated cost: $"+p.estimated_cost_usd+" (guard-enforced)\nProceed?";
if(confirm(msg))post("/api/apply",{edition:E,proposal:p,confirm:true}).then(function(r){alert(r.error||"Rebuilt; reload to see the new version")})});return}
if(v==="approve"&&S.v2)post("/api/approve",{edition:E,asset:t});post("/api/decision",{edition:E,target:t,verdict:v,note:n}).then(function(r){if(r.target){S.decisions[t]=r;paint()}})}}
bar.appendChild(btn("Approve",dec("approve"),"ok"));bar.appendChild(btn("Reject",dec("reject","Why not?")));bar.appendChild(btn("Request change",dec("refine","What should change?")));bar.appendChild(st);
if(k==="product"){var key=t.split(":")[1],i=document.createElement("input");i.placeholder="Paste Shopify product URL or ID once created in Apliiq";i.value=(S.links[key]||{}).handle||(S.links[key]||{}).id||"";
var l=btn("Link",function(){post("/api/link",{edition:E,product:key,ref:i.value}).then(function(r){alert(r.error?r.error:"Linked")})});var w=document.createElement("div");w.className="lk";w.appendChild(i);w.appendChild(l);bar.appendChild(w)}
paint()})});
document.querySelectorAll("main img:not(.wm)").forEach(function(im){var d=document.createElement("div");d.style.cssText="font:13px system-ui;margin:-6px 0 14px";
["like","dislike","note"].forEach(function(v){var b=document.createElement("button");b.textContent=v;b.className="hb";
b.onclick=function(){var n=v=="note"?prompt("Your note"):"";if(v=="note"&&!n)return;post("/api/feedback",{edition:E,asset:im.getAttribute("src"),verdict:v,note:n||""}).then(function(){b.style.background="#d9ead3"})};d.appendChild(b)});im.after(d)})})()</script>'''


def to_html(ed, base_prefix=""):
    e = lambda x: html.escape(str(x))
    out = [f"<!DOCTYPE html><html lang=en><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>{e(ed['title'])}: Review Pack</title>"
           f"<meta name='claude:search' content='Review pack for a Wonder editorial edition: premise, art direction, apparel, artwork, publication plan, economics and critic judgments.'><style>{CSS}</style></head><body><main>"]
    wm = ROOT / "brand" / "wordmark_primary.svg"
    if wm.exists():
        out.append(f"<img class=wm src='{base_prefix}brand/wordmark_primary.svg' alt='Wonder.'>")
    out.append(f"<h1>{e(ed['title'])}</h1><div class=cap>{e(ed.get('tagline', ''))}</div>")
    for title, bl in sections(ed):
        out.append(f"<h2>{e(title)}</h2>")
        for b in bl:
            t = b[0]
            if t == "p": out.append(f"<p>{e(b[1])}</p>")
            elif t == "h": out.append(f"<h3>{e(b[1])}</h3>")
            elif t == "note": out.append(f"<div class=note>{e(b[1])}</div>")
            elif t == "img": out.append(f"<img src='{e(b[1])}' loading=lazy alt='{e(b[2])}'><div class=cap>{e(b[2])}</div>")
            elif t == "target": out.append(f"<div class=bar data-t='{e(b[1])}' data-k='{e(b[3])}' data-n='{e(b[2])}'></div>")
            elif t == "video": out.append(f"<video src='{e(b[1])}' controls playsinline" + (f" poster='{e(b[2])}'" if b[2] else "") + "></video>")
            elif t == "list": out.append("<ul>" + "".join(f"<li>{e(str(x))}</li>" for x in b[1]) + "</ul>")
            elif t == "palette": out.append("".join(f"<span class=sw style='background:{e(c)}' title='{e(c)}'></span>" for c in b[1]))
            elif t == "table":
                rows = b[1]
                out.append("<table><tr>" + "".join(f"<th>{e(str(c))}</th>" for c in rows[0]) + "</tr>" +
                           "".join("<tr>" + "".join(f"<td>{e(str(c))}</td>" for c in r) + "</tr>" for r in rows[1:]) + "</table>")
    out.append("</main>" + (JS % json.dumps(str(ed["id"])).replace("</", "<\\/")) + "</body></html>")
    return "".join(out)


# ---------------- PDF ----------------
def to_pdf(ed, edir, out):
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image as RImage, Table, TableStyle, PageBreak, KeepTogether
    from reportlab.lib import colors
    from PIL import Image
    ss = getSampleStyleSheet()
    title_font = "Times-Roman"
    try:  # brand display face (OFL): Playfair Display Italic (variable font: reportlab uses its default instance)
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont
        ttf = ROOT / "brand" / "fonts" / "playfairdisplay_PlayfairDisplay-Italic[wght].ttf"
        if ttf.exists():
            pdfmetrics.registerFont(TTFont("PlayfairItalic", str(ttf))); title_font = "PlayfairItalic"
    except Exception:
        title_font = "Times-Roman"
    H1 = ParagraphStyle("h1", parent=ss["Title"], fontName=title_font, fontSize=30, leading=34, alignment=0)
    H2 = ParagraphStyle("h2", parent=ss["Heading2"], fontName="Helvetica-Bold", fontSize=9, textColor=colors.HexColor("#6f6a5c"), spaceBefore=18)
    H3 = ParagraphStyle("h3", parent=ss["Heading3"], fontName=title_font, fontSize=14)
    P = ParagraphStyle("p", parent=ss["BodyText"], fontName="Times-Roman", fontSize=10.5, leading=14.5)
    C = ParagraphStyle("c", parent=P, fontName="Helvetica", fontSize=8, textColor=colors.HexColor("#6f6a5c"))
    T = ParagraphStyle("t", parent=P, fontName="Helvetica", fontSize=8, leading=10)
    esc = lambda s: html.escape(str(s))
    W = A4[0] - 30 * mm
    st = []
    wm = ROOT / "brand" / "wordmark_primary.png"
    if wm.exists():
        st.append(RImage(str(wm), width=60 * mm, height=60 * mm * 514 / 1876, hAlign="LEFT"))
    st += [Spacer(1, 6), Paragraph(esc(ed["title"]), H1), Paragraph(esc(ed.get("tagline", "")), C)]

    def img(rel):
        p = safe_file(edir, rel)
        if not p:
            return None
        try:
            im = Image.open(p); w, h = im.size
            sc = min(W / w, 120 * mm / h)
            cache = edir / "state" / "pdfcache"; cache.mkdir(parents=True, exist_ok=True)  # downsized copy keeps the PDF shareable
            q = cache / (p.stem + ".png" if im.mode in ("RGBA", "LA", "P") else p.stem + ".jpg")
            im.thumbnail((1400, 1400))
            im.save(q, **({} if q.suffix == ".png" else {"quality": 82}))
            return RImage(str(q), width=w * sc, height=h * sc, hAlign="LEFT")
        except Exception:
            return None
    for title, bl in sections(ed):
        st.append(Paragraph(esc(title).upper(), H2))
        for b in bl:
            t = b[0]
            if t == "p": st.append(Paragraph(esc(b[1]), P))
            elif t == "h": st.append(Paragraph(esc(b[1]), H3))
            elif t == "note": st.append(Paragraph("<i>" + esc(b[1]) + "</i>", P))
            elif t == "list": st += [Paragraph("• " + esc(x), P) for x in b[1]]
            elif t == "img":
                i = img(b[1])
                if i: st.append(KeepTogether([i, Paragraph(esc(b[2]), C)]))
            elif t == "video":
                st.append(Paragraph(f"[film: {esc(b[1])} (playable in the HTML pack / ZIP)]", C))
            elif t == "palette":
                tb = Table([[""] * len(b[1])], colWidths=[12 * mm] * len(b[1]), rowHeights=[12 * mm])
                tb.setStyle(TableStyle([("BACKGROUND", (i, 0), (i, 0), colors.HexColor(c)) for i, c in enumerate(b[1])]))
                st.append(tb)
            elif t == "table":
                data = [[Paragraph(esc(c), T) for c in r] for r in b[1]]
                tb = Table(data, colWidths=None, repeatRows=1)
                tb.setStyle(TableStyle([("LINEBELOW", (0, 0), (-1, -1), 0.25, colors.HexColor("#e4d9c3")), ("VALIGN", (0, 0), (-1, -1), "TOP")]))
                st.append(tb)
    SimpleDocTemplate(str(out), pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm, topMargin=15 * mm, bottomMargin=15 * mm, title=ed["title"]).build(st)


# ---------------- ZIP + file manifest ----------------
def _referenced(ed, edir):
    files = set()

    def walk(o):
        if isinstance(o, dict):
            for v in o.values(): walk(v)
        elif isinstance(o, list):
            for v in o: walk(v)
        elif isinstance(o, str) and len(o) < 200 and "." in o.rsplit("/", 1)[-1] and not o.startswith(("http", "#")):
            if (r := safe_file(edir, o)):
                files.add(str(r.relative_to(Path(edir).resolve())))
    walk(ed)
    return files


def _sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def to_zips(ed, edir):
    exp = edir / "exports"; exp.mkdir(exist_ok=True)
    present = sorted(_referenced(ed, edir))
    extra = [f for f in ("edition.json", "review-pack.html", "review-pack.pdf") if (edir / f).is_file()]
    man = [{"file": f, "bytes": (edir / f).stat().st_size, "sha256": _sha(edir / f)} for f in extra + [f for f in present if f not in extra]]
    (exp / "file_manifest.json").write_text(json.dumps(man, indent=1))
    eid = safe_name(ed.get("id", "edition"))
    with zipfile.ZipFile(exp / f"{eid}-edition.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for m in man:
            z.write(edir / m["file"], m["file"])
        z.write(exp / "file_manifest.json", "exports/file_manifest.json")
        wm = ROOT / "brand" / "wordmark_primary.svg"
        if wm.exists():
            z.write(wm, "brand/wordmark_primary.svg")
    for p in ed.get("products", []):
        if not isinstance(p, dict):
            continue
        cands = [v for v in (p.get("artwork") or {}).values() if isinstance(v, str)] + [m.get("file") for m in p.get("mockups", []) if isinstance(m, dict)]
        fs = [str(r.relative_to(Path(edir).resolve())) for f in cands if f and (r := safe_file(edir, f))]
        if fs:
            with zipfile.ZipFile(exp / f"{safe_name(p.get('key', 'product'))}-manufacturing.zip", "w", zipfile.ZIP_DEFLATED) as z:
                for f in sorted(set(fs)): z.write(edir / f, f)
                z.writestr("README.txt", f"{p.get('name', '')}\nSupplier SKU / colour: {_g(p, 'supplier', 'sku', default=CONFIRM)} / {p.get('colorway') or CONFIRM}\n"
                           f"Status: conceptual unless stated in edition.json; not supplier-approved production artwork.\n")
    return man


def build(edid):
    edir = EDITIONS / edid
    ed = json.loads((edir / "edition.json").read_text())
    (edir / "review-pack.html").write_text(to_html(ed, "../../"))
    to_pdf(ed, edir, edir / "review-pack.pdf")
    man = to_zips(ed, edir)
    return {"html": "review-pack.html", "pdf": "review-pack.pdf", "files": len(man)}


if __name__ == "__main__":
    print(build(sys.argv[1]))

/* Wonder HQ. Plain JavaScript, no build step. Every control calls a real platform endpoint (wonder/server.py -> wonder/hqapi.py). */
"use strict";
const $ = (s, el = document) => el.querySelector(s), $$ = (s, el = document) => [...el.querySelectorAll(s)];
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));
const money = v => { if (v == null || v === "") return "—"; const n = Number(v); return "$" + (n > 0 && n < 1 ? n.toFixed(3).replace(/0+$/, "") : n.toFixed(2)); };
const ago = t => { if (!t) return ""; const s = Date.now() / 1000 - t; return s < 60 ? "just now" : s < 3600 ? `${Math.round(s / 60)} min ago` : s < 86400 ? `${Math.round(s / 3600)} h ago` : new Date(t * 1000).toLocaleDateString(undefined, {day: "numeric", month: "short"}); };
const app = $("#app");
const enc = encodeURIComponent;
const numOf = id => { const m = /^(?:edition|season)-(\d{1,3})$/.exec(String(id)); return m ? m[1].padStart(3, "0") : ""; };
const numEl = id => numOf(id) ? `<span class="num" aria-label="Edition ${numOf(id)}">${numOf(id)}</span>` : "";
const nice = e => e.title && e.title !== e.id ? e.title : String(e.id).replace(/-/g, " ").replace(/^./, c => c.toUpperCase());
const STATUS = {awaiting_owner: "Waiting for you", running: "Working", queued: "About to start", done: "Done", paused: "Paused", failed: "Stopped", cancelled: "Cancelled"};
const statusText = st => STATUS[st] || String(st).replace("_", " ");
const plural = (n, one, many) => `${n} ${n === 1 ? one : many}`;
let timers = [], HOME = null;

async function api(p) {
  const r = await fetch(p, {cache: "no-store"});
  if (r.status === 401) { location.reload(); throw new Error("signed out"); }
  const j = await r.json().catch(() => ({error: `HTTP ${r.status}`}));
  if (!r.ok) throw new Error(j.error || `HTTP ${r.status}`);
  return j;
}
async function post(p, body) {
  const r = await fetch(p, {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(body || {})});
  const j = await r.json().catch(() => ({error: `HTTP ${r.status}`}));
  if (!r.ok || j.error) throw new Error(j.error || `HTTP ${r.status}`);
  return j;
}
function toast(msg) { const t = $("#toast"); t.textContent = msg; t.classList.add("on"); clearTimeout(t._h); t._h = setTimeout(() => t.classList.remove("on"), 2600); }
function every(ms, fn) { const h = setInterval(fn, ms); timers.push(h); return h; }
function skeleton(n = 4) { return `<div class="sk sk-line" style="height:48px;width:70%;margin-top:24px"></div><div class="sk sk-line" style="width:45%"></div><div class="covers" style="margin-top:28px">${"<div><div class='sk sk-cover'></div><div class='sk sk-line' style='width:70%'></div></div>".repeat(n)}</div>`; }
function failed(e, retry) { app.innerHTML = `<div class="err-box"><h2>Something went wrong</h2><p>${esc(e.message || e)}</p><button class="btn" onclick="route()">Try again</button></div>`; }

/* ----------------------------------------------------------------- sheet (bottom sheet on phone, dialog on desktop) */
function sheet(html, mount) {
  const s = $("#sheet"), bg = $("#sheet-bg"); $("#sheet-body").innerHTML = html; s.hidden = bg.hidden = false;
  requestAnimationFrame(() => { s.classList.add("on"); bg.classList.add("on"); });
  const close = () => { s.classList.remove("on"); bg.classList.remove("on"); setTimeout(() => { s.hidden = bg.hidden = true; }, 260); };
  bg.onclick = close; s._close = close; if (mount) mount(s, close); const f = $("textarea,input", s); if (f && matchMedia("(min-width:900px)").matches) f.focus();
  return close;
}
document.addEventListener("keydown", e => { if (e.key === "Escape") { $("#sheet")._close?.(); closeLb(); } });

/* ----------------------------------------------------------------- full-screen viewer: swipe, pinch, keys, video */
let lbItems = [];
function lightbox(items, i = 0) {
  lbItems = items; const st = $("#lb-stage");
  st.innerHTML = items.map(it => `<div class="slide">${/\.(mp4|mov|webm)$/i.test(it.src) ? `<video src="${esc(it.src)}" controls playsinline preload="metadata"></video>` : `<img src="${esc(it.src)}" alt="${esc(it.alt || it.cap || "")}">`}</div>`).join("");
  $("#lb").classList.add("on"); document.body.style.overflow = "hidden";
  requestAnimationFrame(() => { st.scrollLeft = i * st.clientWidth; lbInfo(); });
}
function lbInfo() { const st = $("#lb-stage"), i = Math.round(st.scrollLeft / (st.clientWidth || 1)), it = lbItems[i] || {}; $("#lb-n").textContent = lbItems.length > 1 ? `${i + 1} / ${lbItems.length}` : ""; $("#lb-cap").textContent = it.cap || ""; }
function closeLb() { if (!$("#lb").classList.contains("on")) return; $$("#lb video").forEach(v => v.pause()); $("#lb").classList.remove("on"); document.body.style.overflow = ""; }
$("#lb-stage").addEventListener("scroll", () => { clearTimeout(lbInfo._t); lbInfo._t = setTimeout(lbInfo, 60); });
$("#lb-x").onclick = closeLb;
document.addEventListener("keydown", e => { if (!$("#lb").classList.contains("on")) return; const st = $("#lb-stage"); if (e.key === "ArrowRight") st.scrollBy({left: st.clientWidth, behavior: "smooth"}); if (e.key === "ArrowLeft") st.scrollBy({left: -st.clientWidth, behavior: "smooth"}); });
document.addEventListener("click", e => { const z = e.target.closest("[data-zoom]"); if (!z) return; const g = z.dataset.zoom, all = $$(`[data-zoom="${g}"]`); lightbox(all.map(x => ({src: x.dataset.src, cap: x.dataset.cap})), all.indexOf(z)); });

/* ----------------------------------------------------------------- chrome */
async function chrome() {
  try {
    HOME = await api("/api/home");
    const s = HOME.spend; $("#spend").innerHTML = HOME.mock ? "<b>Fixture mode</b>, no spend" : (s.cap == null ? `Spent <b>${money(s.spent)}</b>, no cap` : `Budget <b>${money(s.spent)}</b> of ${money(s.cap)}`);
    const env = HOME.system?.env;
    $("#fixture").innerHTML = (env === "development" ? `<div class="fixture-banner dev">Development, for trying changes before they reach your real Wonder</div>` : "")
      + (HOME.mock ? `<div class="fixture-banner">Fixture mode: scripted director, placeholder media, nothing is spent</div>` : "");
    const need = HOME.needs.length; $$('[data-tab="today"]').forEach(a => { a.querySelector(".dot")?.remove(); if (need) a.insertAdjacentHTML("beforeend", `<span class="dot" aria-label="${need} need you"></span>`); });
  } catch (e) { /* the page itself shows errors */ }
}

/* ----------------------------------------------------------------- router */
const views = {today, studio, session, project, editions, edition, shop, more, calendar, register, settings, software, performance};
async function route() {
  timers.forEach(clearInterval); timers = []; closeLb(); document.body.classList.remove("focus");
  const [, name = "", a, b] = location.hash.split("/");
  const v = {"": "today", studio: a ? "session" : "studio", make: "project", editions: "editions", e: "edition", shop: "shop", more: "more", calendar: "calendar", register: "register", settings: "settings", software: "software", performance: "performance"}[name] || "today";
  const tab = {session: "studio", project: "studio", edition: "editions", calendar: "more", register: "more", settings: "more", software: "more", performance: "more"}[v] || v;
  $$("[data-tab]").forEach(x => x.classList.toggle("on", x.dataset.tab === tab));
  app.innerHTML = skeleton(); window.scrollTo(0, 0);
  try { await views[v](a, b); } catch (e) { failed(e); }
  document.title = `Wonder HQ: ${({today: "Today", studio: "Studio", session: "Studio", editions: "Editions", edition: "Edition"})[v] || v[0].toUpperCase() + v.slice(1)}`;
}
addEventListener("hashchange", route);

/* ----------------------------------------------------------------- Today */
function coverCard(e) {
  const tag = e.fixture ? "Fixture" : e.stage === "proposal" ? "Proposal" : e.stage === "production" ? "In production" : e.stage === "asset" ? "Asset" : "";
  return `<a class="cover" href="#/e/${enc(e.id)}"><div class="im">${e.thumb ? `<img loading="lazy" src="${esc(e.thumb)}" alt="">` : `<div class="placeholder">W.</div>`}${tag ? `<span class="tag">${tag}</span>` : ""}${numEl(e.id)}</div>
    <h3>${esc(nice(e))}</h3><span class="meta">${e.operator ? `${plural(e.pieces, "piece", "pieces")}, ${plural(e.products, "product", "products")}` : esc((e.register || e.status || "").slice(0, 60))}</span></a>`;
}
function sessRow(s) {
  const pct = Math.min(100, Math.round(100 * (s.spent_usd || 0) / (s.cap_usd || 1)));
  return `<a class="sess" href="#/studio/${s.id}"><span class="status ${esc(s.status)}">${esc(statusText(s.status))}</span>${s.incomplete ? ` <span class="badge warn">incomplete</span>` : ""}
    <div class="ins">${esc(s.instruction)}</div><div class="meta">${money(s.spent_usd)} of ${money(s.cap_usd)} after ${plural(s.steps, "step", "steps")}${s.mode ? ` in ${esc(s.mode)} mode` : ""}, ${ago(s.updated)}</div>
    <div class="progress"><i style="width:${pct}%"></i></div></a>`;
}
async function today() {
  const h = HOME = await api("/api/home"); chrome();
  const op = h.editions.filter(e => e.operator && (!e.fixture || h.mock)), live = h.sessions.filter(s => ["running", "queued", "awaiting_owner", "paused"].includes(s.status));
  const pool = op.length ? op : h.editions.filter(e => !e.fixture), lead = pool.find(e => e.thumb && e.title !== e.id) || pool.find(e => e.thumb), rest = pool.filter(e => e !== lead).slice(0, 8);
  const line = h.needs.length ? `${h.needs.length === 1 ? "One thing needs" : h.needs.length + " things need"} you.` : live.length ? "Wonder is at work. Nothing needs you right now." : "Nothing needs you. Tell Wonder what to make next.";
  const need = h.needs.map(n => {
    const href = n.session ? `#/studio/${n.session}` : `#/e/${enc(n.edition)}`;
    return `<a class="need ${n.kind}" href="${href}"><span class="ic"></span><span class="t">${esc(n.kind === "question" ? "Wonder asks: " + n.text : n.kind === "paused" ? (/BudgetExceeded/.test(n.text) ? "A session stopped at its budget. Open it to give it more." : /OutOfCredits/.test(n.text) ? "A session paused: OpenRouter credit ran out." : "A session paused: " + n.text) : n.text)}</span><span class="go" aria-hidden="true">›</span></a>`;
  }).join("");
  app.innerHTML = (lead ? `<a class="lead" href="#/e/${enc(lead.id)}"><div class="im"><img src="${esc(lead.thumb)}" alt="" fetchpriority="high"></div>
      <div class="cap">${numEl(lead.id)}<h1>${esc(nice(lead))}</h1><p>${line}</p></div></a>` : `<section class="page-head"><h1>${new Date().toLocaleDateString(undefined, {weekday: "long"})}</h1><p class="lede">${line}</p></section>`)
    + (need ? `<div class="needs">${need}</div>` : "")
    + `<a class="ask-wonder" href="#/studio"><span>What shall we make next?</span><b>Open the studio</b></a>`
    + (live.length ? `<section class="section"><header><h2>In the studio</h2><a href="#/studio">All sessions</a></header>${live.map(sessRow).join("")}</section>` : "")
    + `<section class="section"><header><h2>${op.length ? "On the table" : "From the archive"}</h2><a href="#/editions">All editions</a></header>
      <div class="shelf">${rest.map(coverCard).join("") || `<div class="quiet">No other editions yet.</div>`}</div></section>`;
  every(8000, async () => { const n = await api("/api/home").catch(() => null); if (n && (n.needs.length !== h.needs.length || n.sessions.map(s => s.status).join() !== h.sessions.map(s => s.status).join())) route(); });
}

/* ----------------------------------------------------------------- Studio: edition projects (wonder/flow.py), then free instructions */
const PROMPTS = ["Create three extraordinary new edition proposals.", "Develop this selected edition.", "Improve the apparel collection.", "Make this image more sophisticated.", "Reconsider the overall editorial mosaic."];
const STAGE_NAME = {direction: "Direction", ideas: "Ideas", edition: "Pictures", apparel: "Apparel", renders: "Renders", pricing: "Pricing", launch: "Launch"};
const STAGE_LINE = {direction: "Waiting for your direction.", ideas: "At the ideas.", edition: "At the pictures.", apparel: "At the apparel.", renders: "At the renders.", pricing: "Priced and ready for your review.", launch: "Ready to launch."};
const about = e => e ? `about ${money(e.usd)}` : "";
const costBtn = (id, label, est, cls = "btn") => `<button class="${cls} costed" id="${id}"><span>${esc(label)}</span>${est ? `<small>${about(est)}</small>` : ""}</button>`;
function projRow(p) {
  return `<a class="li" href="#/make/${enc(p.id)}">${p.thumb ? `<img loading="lazy" src="${esc(p.thumb)}" alt="">` : `<span class="li-blank" aria-hidden="true">W.</span>`}
    <div class="grow"><h3 class="li-title">${esc(p.title)}</h3><p class="small" style="margin:4px 0 0">${esc(p.running ? "Wonder is working on it. " : p.waiting ? "Something here needs you. " : "")}${esc(STAGE_LINE[p.stage] || "")}${p.auto ? " Running A to Z." : ""} ${p.spend ? `${money(p.spend)} so far.` : ""}</p></div></a>`;
}
async function studio() {
  const [h, ss, ps] = await Promise.all([HOME ? Promise.resolve(HOME) : api("/api/home"), api("/api/sessions"), api("/api/projects")]);
  const eds = h.editions.filter(e => e.operator);
  app.innerHTML = `<section class="page-head"><h1>What shall we make?</h1><p class="lede">Start an edition and take it step by step: direction, ideas, pictures, apparel, renders, prices. Or let Wonder run it A to Z.</p></section>
    <div class="composer"><input class="title-in" id="pt" placeholder="A working title (only for you)" aria-label="Working title" maxlength="120">
      <textarea class="field" id="pb" placeholder="What is the vibe? Describe the feeling, the world, what you want people to love…" aria-label="Direction"></textarea>
      <div class="bar"><span class="cap" style="color:var(--ink-2)">You add pictures for the mood board on the next screen.</span><button class="btn p" id="pgo">Start the edition</button></div></div>
    <section class="section"><header><h2>Editions in the making</h2></header><div id="projs">${ps.map(projRow).join("") || `<div class="quiet">None yet. Start one above.</div>`}</div></section>
    <section class="section"><header><h2>Or tell Wonder anything</h2></header>
    <div class="composer"><textarea class="field" id="ins" placeholder="Tell Wonder what to make, in your own words…" aria-label="Instruction"></textarea>
      <div class="chips" id="chips">${PROMPTS.map(p => `<button class="chip" type="button">${esc(p)}</button>`).join("")}</div>
      <div class="bar"><label class="cap">On <select id="ed"><option value="">a new piece of work</option>${eds.map(e => `<option value="${esc(e.id)}">${esc(e.title)}</option>`).join("")}</select></label>
        <label class="cap">Budget $<input id="cap" type="number" min="0.5" max="100" step="0.5" value="${h.default_cap}" inputmode="decimal"></label>
        <label class="toggle" title="Wonder may choose a concept and produce it fully without your selection. It never publishes."><input type="checkbox" id="dl">Delegate selection</label>
        <button class="btn" id="go">Begin</button></div></div>
    <p class="small" style="margin:14px 0 0;max-width:62ch">${h.mock ? "Fixture mode: nothing is spent." : `This stage has spent ${money(h.spend.spent)}${h.spend.cap == null ? "" : ` of ${money(h.spend.cap)}`}. `}Sessions keep running when you close this page.</p></section>
    <section class="section"><header><h2>Sessions</h2></header><div id="sess">${ss.map(sessRow).join("") || `<div class="quiet">No sessions yet.</div>`}</div></section>`;
  $("#pgo").onclick = async () => {
    const title = $("#pt").value.trim(), brief = $("#pb").value.trim(); if (!title && !brief) { $("#pb").focus(); return toast("Give it a title or a few words of direction"); }
    $("#pgo").disabled = true;
    try { const p = await post("/api/project/new", {title: title || brief.split(/[.,\n]/)[0].slice(0, 60), direction: {brief}}); location.hash = `#/make/${p.id}/direction`; }
    catch (e) { toast(e.message); $("#pgo").disabled = false; }
  };
  $("#chips").onclick = e => { const c = e.target.closest(".chip"); if (c) { $("#ins").value = c.textContent; $("#ins").focus(); } };
  $("#go").onclick = async () => {
    const t = $("#ins").value.trim(); if (!t) { $("#ins").focus(); return toast("Write an instruction first"); }
    const dl = $("#dl").checked; if (dl && !confirm("Delegate selection: Wonder may choose a concept and produce it fully in this session, within the budget. Nothing is published. Continue?")) return;
    $("#go").disabled = true;
    try { const s = await post("/api/instruct", {instruction: t, cap_usd: $("#cap").value, delegated: dl, edition: $("#ed").value || null}); location.hash = `#/studio/${s.id}`; }
    catch (e) { toast(e.message); $("#go").disabled = false; }
  };
  every(5000, async () => { const n = await api("/api/sessions").catch(() => null); if (n && $("#sess")) $("#sess").innerHTML = n.map(sessRow).join("") || `<div class="quiet">No sessions yet.</div>`; });
}

/* ----------------------------------------------------------------- one edition project, stage by stage */
async function project(pid, stage) {
  const P = await api(`/api/project/${enc(pid)}`), st = stage || P.stage;
  const eds = Object.entries(P.editions_view), busy = P.sessions.filter(s => ["queued", "running"].includes(s.status)), stuck = P.sessions.filter(s => ["awaiting_owner", "paused", "failed"].includes(s.status));
  const sp = P.spend, spLine = sp.total ? `It has cost ${money(sp.total)} so far (${Object.entries(sp.by_stage).map(([k, v]) => `${STAGE_NAME[k].toLowerCase()} ${money(v)}`).join(", ")}).` : "Nothing spent yet.";
  const tabs = ["direction", "ideas", "edition", "apparel", "renders", "pricing", "launch"];
  app.innerHTML = `<section class="page-head"><h1>${esc(P.title)}</h1><p class="lede">${busy.length ? "Wonder is working on it now. " : ""}${esc(STAGE_LINE[P.stage])} ${spLine}${P.auto.on ? " Running A to Z: Wonder picks for you and stops before anything goes public." : ""}</p></section>
    ${stuck.map(s => `<a class="need ${s.status === "awaiting_owner" ? "question" : "paused"}" href="#/studio/${s.sid}"><span class="ic"></span><span class="t">${esc(s.status === "awaiting_owner" ? "Wonder asks: " + (s.question || "") : `The ${STAGE_NAME[s.stage].toLowerCase()} work stopped: ${s.why || "open it to see why"}.`)}</span><span class="go" aria-hidden="true">›</span></a>`).join("")}
    <div class="seg" role="tablist">${tabs.map(k => `<button role="tab" aria-selected="${k === st}" class="${k === st ? "on" : ""}" onclick="location.hash='#/make/${enc(pid)}/${k}'">${STAGE_NAME[k]}</button>`).join("")}</div>
    <div id="stage"></div>
    ${P.sessions.length ? `<section class="section"><header><h2>Wonder's work on this edition</h2></header>${P.sessions.slice().reverse().map(workRow).join("")}</section>` : ""}`;
  const S = $("#stage"), act = async (path, body, msg) => { try { await post(path, {project: pid, ...body}); toast(msg); route(); } catch (e) { toast(e.message); } };
  ({direction: stDirection, ideas: stIdeas, edition: stPictures, apparel: stApparel, renders: stRenders, pricing: stPricing, launch: stLaunch})[st](S, P, act, busy);
  if (busy.length) every(6000, async () => { const n = await api(`/api/project/${enc(pid)}`).catch(() => null); if (n && n.sessions.map(s => s.status).join() !== P.sessions.map(s => s.status).join()) route(); });
}

function workRow(x) {
  const what = {ideas: "Imagining ideas", edition: x.feedback ? "Changing pictures after your feedback" : "Making the pictures", apparel: "Designing the apparel", renders: "Rendering the designs"}[x.stage] || STAGE_NAME[x.stage];
  return `<a class="li" href="#/studio/${x.sid}"><div class="grow"><span class="status ${esc(x.status)}">${esc(statusText(x.status))}</span>${x.incomplete ? ` <span class="badge warn">incomplete</span>` : ""}
    <h3 class="li-title" style="font-size:var(--step-1);margin-top:6px">${esc(what)}</h3><p class="small" style="margin:4px 0 0">${esc((x.report || x.why || x.question || "").replace(/\s+/g, " ").slice(0, 180))}${x.report || x.why || x.question ? "<br>" : ""}Cost ${money(x.spent_usd)}, ${ago(x.ts)}.</p></div><span class="go" aria-hidden="true">›</span></a>`;
}

function stDirection(S, P, act) {
  const d = P.direction, mine = new Set(d.refs), lib = P.references.filter(r => r.polarity !== "negative"), ups = d.refs.filter(r => r.startsWith("projects/"));
  S.innerHTML = `<div class="composer"><textarea class="field" id="db" aria-label="Direction" placeholder="What is the vibe? The feeling, the world, what people should love…">${esc(d.brief)}</textarea>
      <input class="title-in small-in" id="da" value="${esc(d.avoid)}" placeholder="Anything to avoid (optional)" aria-label="Avoid"></div>
    <section class="section"><header><h2>Mood board</h2></header><p class="small" style="margin:0 0 12px">Tap the pictures that carry the vibe, or add your own. Wonder sees them before it imagines anything.</p>
      <div class="board" id="board">${lib.map(r => `<button type="button" class="pick ${mine.has(r.id) ? "on" : ""}" data-ref="${esc(r.id)}" aria-pressed="${mine.has(r.id)}" title="${esc(r.shows)}"><img loading="lazy" src="${esc(r.url)}" alt="${esc(r.shows)}"></button>`).join("")}
        ${ups.map(u => `<button type="button" class="pick on" data-ref="${esc(u)}" aria-pressed="true"><img loading="lazy" src="/${esc(u)}" alt="Your picture"></button>`).join("")}
        <label class="pick add"><input type="file" id="up" accept="image/jpeg,image/png,image/webp" multiple hidden><span>Add pictures</span></label></div></section>
    <section class="section"><header><h2>Shape of the edition</h2></header>
      <div class="facts"><div><b>Pictures in the grid</b><span class="steps" id="ph">${P.photo_choices.map(n => `<button type="button" class="${n === d.photos ? "on" : ""}" data-n="${n}">${n}</button>`).join("")}</span></div>
      <div><b>Ideas to see</b><span><input class="num-in" id="di" type="number" min="2" max="12" value="${d.ideas}" inputmode="numeric"></span></div></div>
      <p class="small">Plus the Chapter Barrier on top, which is always number 1.</p></section>
    <div class="actions-row"><button class="btn" id="dsave">Save the direction</button>${costBtn("dgo", "Save and make ideas", P.estimates.ideas, "btn p")}</div>
    <section class="section"><header><h2>A to Z</h2></header><p class="small" style="max-width:60ch">Wonder runs every stage itself, picks the ideas and designs, approves its own pictures and stops when the edition is priced and ready for you. Nothing is published, ordered or sent. ${P.auto.on ? "It is running now." : ""}</p>
      <div class="actions-row"><label class="toggle"><input type="checkbox" id="az" ${P.auto.on ? "checked" : ""}>Run this edition A to Z</label>
        <label class="cap">Repeat with this direction every <input id="every" type="number" min="1" max="60" value="${P.auto.schedule?.every_days || ""}" placeholder="—" inputmode="numeric"> days</label></div>
      ${P.auto.log.length ? `<p class="small">${esc(P.auto.log.slice(-1)[0].text)}, ${ago(P.auto.log.slice(-1)[0].ts)}.</p>` : ""}</section>`;
  let photos = d.photos;
  $("#ph").onclick = e => { const b = e.target.closest("button"); if (!b) return; photos = +b.dataset.n; $$("#ph button").forEach(x => x.classList.toggle("on", x === b)); };
  $("#board").onclick = e => { const b = e.target.closest(".pick[data-ref]"); if (!b) return; b.classList.toggle("on"); b.setAttribute("aria-pressed", b.classList.contains("on")); };
  const save = () => post("/api/project/direction", {project: P.id, brief: $("#db").value, avoid: $("#da").value, photos, ideas: +$("#di").value, refs: $$("#board .pick.on").map(b => b.dataset.ref)});
  $("#up").onchange = async e => {
    for (const f of e.target.files) {
      try { await save(); const r = await fetch(`/api/project/upload?project=${enc(P.id)}&name=${enc(f.name)}`, {method: "POST", body: f}); const j = await r.json(); if (!r.ok) throw new Error(j.error); }
      catch (x) { toast(x.message); }
    }
    route();
  };
  $("#dsave").onclick = async () => { try { await save(); toast("Direction saved"); } catch (e) { toast(e.message); } };
  $("#dgo").onclick = async () => { try { await save(); } catch (e) { return toast(e.message); } act("/api/project/ideas", {}, "Wonder is imagining ideas"); location.hash = `#/make/${enc(P.id)}/ideas`; };
  $("#az").onchange = async e => {
    if (e.target.checked && !confirm("A to Z: Wonder picks ideas and designs for you and approves its own pictures, within each session's budget. Nothing is published. Start?")) { e.target.checked = false; return; }
    try { await save(); } catch (x) { return toast(x.message); }
    act("/api/project/auto", {on: e.target.checked, schedule: +$("#every").value ? {every_days: +$("#every").value} : null}, e.target.checked ? "Wonder is running it A to Z" : "A to Z is off");
  };
  $("#every").onchange = () => act("/api/project/auto", {on: P.auto.on, schedule: +$("#every").value ? {every_days: +$("#every").value} : null}, +$("#every").value ? `A new edition every ${$("#every").value} days` : "No repeat");
}

function stIdeas(S, P, act, busy) {
  const working = busy.some(s => s.stage === "ideas"), picked = new Set(P.ideas.filter(i => i.picked).map(i => i.n));
  S.innerHTML = (working ? `<p class="quiet">Wonder is imagining. Ideas appear here when they are ready.</p>` : "")
    + (P.ideas.length ? `<p class="small" style="margin:0 0 6px">Pick one or several. Each becomes its own edition.</p><div class="ideas" id="ideas">${P.ideas.map(i => `
      <button type="button" class="idea ${i.picked ? "on" : ""}" data-n="${i.n}" aria-pressed="${i.picked}" ${P.editions_view && Object.values(P.editions).some(v => v.idea === i.n) ? "disabled" : ""}>
        <span class="n">${i.n}</span><span class="body"><h3>${esc(i.title)}</h3><p>${esc(i.premise)}</p>
        ${i.appeal ? `<p class="small"><b>Why people will love it.</b> ${esc(i.appeal)}</p>` : ""}${i.product_potential ? `<p class="small"><b>What they would wear.</b> ${esc(i.product_potential)}</p>` : ""}</span></button>`).join("")}</div>`
      : working ? "" : `<div class="empty"><h3>No ideas yet</h3><p>Set the direction, then ask Wonder for ideas.</p></div>`)
    + `<div class="actions-row">${costBtn("more", P.ideas.length ? "More ideas" : "Make ideas", P.estimates.ideas)}${P.ideas.length ? costBtn("make", "Make the picked editions", P.estimates.edition, "btn p") : ""}</div>`;
  $("#ideas")?.addEventListener("click", e => { const b = e.target.closest(".idea"); if (!b || b.disabled) return; b.classList.toggle("on"); b.setAttribute("aria-pressed", b.classList.contains("on")); });
  $("#more").onclick = () => act("/api/project/ideas", {}, "Wonder is imagining more ideas");
  $("#make") && ($("#make").onclick = async () => {
    const ns = $$("#ideas .idea.on:not([disabled])").map(b => +b.dataset.n); if (!ns.length) return toast("Pick at least one idea");
    try { await post("/api/project/pick", {project: P.id, numbers: ns}); await post("/api/project/editions", {project: P.id}); toast(`Wonder is making ${plural(ns.length, "edition", "editions")}`); location.hash = `#/make/${enc(P.id)}/edition`; }
    catch (e) { toast(e.message); }
  });
}

function stPictures(S, P, act, busy) {
  const eds = Object.entries(P.editions_view), making = busy.filter(s => s.stage === "edition");
  if (!eds.length) { S.innerHTML = making.length ? `<p class="quiet">Wonder is making the pictures. The grid appears here as it comes together.</p>` : `<div class="empty"><h3>No pictures yet</h3><p>Pick an idea first.</p><a class="btn" href="#/make/${enc(P.id)}/ideas">Go to ideas</a></div>`; return; }
  S.innerHTML = eds.map(([eid, e]) => {
    const bar = e.posts.find(x => x.kind === "barrier"), rest = e.posts.filter(x => x.kind !== "barrier");
    return `<section class="ed-grid" data-ed="${esc(eid)}"><header><h2>${esc(e.title || "Untitled")}</h2><p class="small">${e.busy ? "Wonder is working on these pictures now." : e.status === "approved" ? "You approved these pictures." : "Tap pictures by number to talk about them, or write about the whole edition."}</p></header>
      <div class="grid3">${bar ? `<button type="button" class="tile bar-row" data-n="1" aria-pressed="false" aria-label="Number 1, the Chapter Barrier">${bar.tiles.map(t => `<img loading="lazy" src="${esc(t)}" alt="">`).join("")}<span class="no">1 <em>Chapter Barrier</em></span></button>` : ""}
        ${rest.map(x => `<button type="button" class="tile" data-n="${x.n}" aria-pressed="false" aria-label="Number ${x.n}"><img loading="lazy" src="${esc(x.tiles[0])}" alt="${esc(x.caption)}"><span class="no">${x.n}</span></button>`).join("")}</div>
      ${e.status === "approved" ? `<div class="actions-row"><a class="btn" href="#/make/${enc(P.id)}/apparel">On to the apparel</a><a class="btn q" href="#/e/${enc(eid)}">Open the edition</a></div>` : `
      <div class="composer fb"><p class="about" data-about>About the whole edition.</p><textarea class="field" data-text placeholder="What should change? For example: 2 and 5 need warmer light…" aria-label="Feedback"></textarea>
        <div class="bar">${costBtn("", "Send to Wonder", P.estimates.feedback_one).replace('id=""', `data-send`)}<button class="btn p" data-approve ${e.busy ? "disabled" : ""}>Approve these pictures</button></div></div>`}</section>`;
  }).join("") + (making.some(s => !s.edition) ? `<p class="quiet">Wonder is making another edition from your picks.</p>` : "");
  $$(".ed-grid").forEach(sec => {
    const eid = sec.dataset.ed, sel = new Set(), about = $("[data-about]", sec);
    sec.addEventListener("click", e => {
      const t = e.target.closest(".tile"); if (!t || !about) return;
      const n = +t.dataset.n; sel.has(n) ? sel.delete(n) : sel.add(n); t.classList.toggle("on"); t.setAttribute("aria-pressed", sel.has(n));
      about.textContent = sel.size ? `About ${[...sel].sort((a, b) => a - b).map(n => "number " + n).join(", ").replace(/, ([^,]*)$/, " and $1")}.` : "About the whole edition.";
    });
    $("[data-send]", sec)?.addEventListener("click", () => {
      const txt = $("[data-text]", sec).value.trim(), typed = [...txt.matchAll(/\b(\d{1,2})\b/g)].map(m => +m[1]);
      if (!txt) return toast("Write what should change");
      act("/api/project/feedback", {edition: eid, text: txt, numbers: [...new Set([...sel, ...typed])]}, "Sent to Wonder's director");
    });
    $("[data-approve]", sec)?.addEventListener("click", () => act("/api/project/approve", {edition: eid}, "Approved. On to the apparel."));
  });
}

function stApparel(S, P, act, busy) {
  const ok = Object.entries(P.editions_view).filter(([, e]) => e.status === "approved");
  if (!ok.length) { S.innerHTML = `<div class="empty"><h3>Approve the pictures first</h3><p>The apparel is designed for an edition you have approved.</p><a class="btn" href="#/make/${enc(P.id)}/edition">Go to the pictures</a></div>`; return; }
  const LBL = {tee: "T-shirts", crewneck: "Crewnecks", hoodie: "Hoodies", cap: "Caps"};
  S.innerHTML = ok.map(([eid, e]) => {
    const a = P.apparel[eid] || {}, c = a.counts || {tee: 2, hoodie: 1, crewneck: 0, cap: 2}, picked = new Set(a.picked || []), working = busy.some(s => s.stage === "apparel" && s.edition === eid);
    return `<section class="ed-grid" data-ed="${esc(eid)}"><header><h2>${esc(e.title)}</h2><p class="small">${working ? "Wonder is designing the range now." : "How many designs of each? Wonder designs each one for a real blank from the catalogue, and varies blanks, colours and techniques as well as the art."}</p></header>
      <div class="counts">${P.garments.map(g => `<label class="count"><span>${LBL[g]}</span><input class="num-in" type="number" min="0" max="8" value="${c[g] || 0}" data-g="${g}" inputmode="numeric"></label>`).join("")}</div>
      <div class="actions-row">${costBtn("", e.products.length ? "Design the range again" : "Design the range", null, e.products.length ? "btn" : "btn p").replace('id=""', "data-design")}</div>
      ${e.products.length ? `<p class="small" style="margin-top:var(--space-m)">Tap the designs you want. Only the ones you pick are rendered and priced.</p><div class="designs">${e.products.map(x => `
        <button type="button" class="design ${picked.has(x.key) ? "on" : ""}" data-k="${esc(x.key)}" aria-pressed="${picked.has(x.key)}">${x.mockup ? `<img loading="lazy" src="${esc(x.mockup)}" alt="">` : ""}
          <h3>${esc(x.name)}</h3><p class="small">${esc(x.blank)}, ${esc(x.colour_name)}, ${esc(x.technique)} on the ${esc(String(x.placement || "").replace("_", " "))}</p></button>`).join("")}</div>
        <div class="actions-row"><button class="btn p" data-pick>Take the picked designs to renders</button></div>` : ""}</section>`;
  }).join("");
  $$(".ed-grid").forEach(sec => {
    const eid = sec.dataset.ed, counts = () => Object.fromEntries($$("[data-g]", sec).map(i => [i.dataset.g, +i.value || 0]));
    const label = async () => { const n = Object.values(counts()).reduce((a, b) => a + b, 0); const est = n ? await api(`/api/estimate?action=apparel&designs=${n}`).catch(() => null) : null; const s = $("[data-design] small", sec) || $("[data-design]", sec).appendChild(document.createElement("small")); s.textContent = n ? `${plural(n, "design", "designs")}, ${about(est)}` : "choose at least one"; };
    $$("[data-g]", sec).forEach(i => i.oninput = label); label();
    $("[data-design]", sec).onclick = () => act("/api/project/apparel", {edition: eid, counts: counts()}, "Wonder is designing the range");
    sec.addEventListener("click", e => { const d = e.target.closest(".design"); if (d) { d.classList.toggle("on"); d.setAttribute("aria-pressed", d.classList.contains("on")); } });
    $("[data-pick]", sec)?.addEventListener("click", async () => { const ks = $$(".design.on", sec).map(d => d.dataset.k); if (!ks.length) return toast("Pick at least one design"); await act("/api/project/designs", {edition: eid, keys: ks}, `${plural(ks.length, "design", "designs")} picked`); location.hash = `#/make/${enc(P.id)}/renders`; });
  });
}

function stRenders(S, P, act, busy) {
  const ready = Object.entries(P.editions_view).filter(([eid]) => (P.apparel[eid] || {}).picked?.length);
  if (!ready.length) { S.innerHTML = `<div class="empty"><h3>Pick designs first</h3><p>Renders are made for the designs you pick.</p><a class="btn" href="#/make/${enc(P.id)}/apparel">Go to the apparel</a></div>`; return; }
  S.innerHTML = ready.map(([eid, e]) => {
    const keys = P.apparel[eid].picked, prods = e.products.filter(x => keys.includes(x.key)), r = P.renders[eid] || {}, working = busy.some(s => s.stage === "renders" && s.edition === eid);
    return `<section class="ed-grid" data-ed="${esc(eid)}" data-skus="${keys.length}"><header><h2>${esc(e.title)}</h2><p class="small">${working ? "Wonder is rendering now." : `${plural(keys.length, "design", "designs")} to render.`}</p></header>
      <div class="actions-row"><label class="toggle"><input type="checkbox" data-kind="product" ${!r.kinds || r.kinds.includes("product") ? "checked" : ""}>Product photos</label><label class="toggle"><input type="checkbox" data-kind="model" ${!r.kinds || r.kinds.includes("model") ? "checked" : ""}>On a model</label></div>
      <div class="providers">${P.providers.map((p, k) => `<label class="toggle ${p.connected ? "" : "off"}"><input type="radio" name="prov-${esc(eid)}" value="${p.id}" ${(r.provider || "openrouter") === p.id ? "checked" : ""} ${p.connected ? "" : "disabled"}><span><b>${esc(p.name)}</b><br><span class="small">${esc(p.note)}</span></span></label>`).join("")}</div>
      <div class="actions-row">${costBtn("", "Make the renders", null, "btn p").replace('id=""', "data-render")}</div>
      <div class="designs">${prods.map(x => `<div class="design static">${x.mockup ? `<img loading="lazy" src="${esc(x.mockup)}" alt="Mockup" data-zoom="r-${esc(eid)}" data-src="${esc(x.mockup)}" data-cap="${esc(x.name)}, mockup">` : ""}
        ${x.renders.map(rr => `<img loading="lazy" src="${esc(rr.url)}" alt="${esc(rr.kind)} render" data-zoom="r-${esc(eid)}" data-src="${esc(rr.url)}" data-cap="${esc(x.name)}, ${rr.kind === "model" ? "on a model" : "product photo"}">`).join("")}
        <h3>${esc(x.name)}</h3><p class="small">${x.renders.length ? plural(x.renders.length, "render", "renders") : "Not rendered yet."}</p></div>`).join("")}</div></section>`;
  }).join("");
  $$(".ed-grid").forEach(sec => {
    const eid = sec.dataset.ed, kinds = () => $$("[data-kind]", sec).filter(i => i.checked).map(i => i.dataset.kind);
    const label = async () => { const k = kinds().length; const est = k ? await api(`/api/estimate?action=renders&skus=${sec.dataset.skus}&kinds=${k}`).catch(() => null) : null; const b = $("[data-render]", sec); (b.querySelector("small") || b.appendChild(document.createElement("small"))).textContent = k ? about(est) : "choose a kind"; };
    $$("[data-kind]", sec).forEach(i => i.onchange = label); label();
    $("[data-render]", sec).onclick = () => act("/api/project/renders", {edition: eid, kinds: kinds(), provider: ($(`input[name="prov-${eid}"]:checked`, sec) || {}).value || "openrouter"}, "Wonder is rendering");
  });
}

async function stPricing(S, P) {
  const pol = await api("/api/pricing"), rows = Object.entries(P.editions_view).flatMap(([eid, e]) => e.products.filter(x => ((P.apparel[eid] || {}).picked || []).includes(x.key)));
  const pct = v => `${Math.round(v)}%`;
  S.innerHTML = (rows.length ? `<div class="products">${rows.map(x => { const q = x.price; return `<div class="product"><h2>${esc(x.name)}</h2>
      ${q.ok ? `<p class="lede" style="margin:0">Sell at <b>$${Math.round(q.suggested_retail)}</b>. Each sale leaves ${money(q.contribution_usd)} (${pct(q.contribution_pct)}) after costs, fees, returns and ${money(q.ad_pool_usd)} for ads.</p>` : `<p class="lede" style="margin:0">No price yet: ${esc(q.missing.join(", "))} needs confirmation.</p>`}
      <table class="spec">${q.lines.map(l => `<tr><td>${esc(l.item[0].toUpperCase() + l.item.slice(1))}</td><td>${money(l.usd)} <span class="small">${esc(l.basis)}</span></td></tr>`).join("")}
        ${q.ok ? `<tr><td>Unit cost</td><td>${money(q.unit_cost)}</td></tr><tr><td>Card fees and returns</td><td>${money(q.fees_usd + q.returns_usd)}</td></tr><tr><td>Fully burdened</td><td>${money(q.fully_burdened_usd)}</td></tr><tr><td>Gross margin</td><td>${pct(q.gross_margin_pct)}${q.below_floor ? " <span class='badge warn'>below your floor</span>" : ""}</td></tr><tr><td>Ad and sales budget</td><td>${money(q.ad_pool_usd)} a sale</td></tr>` : ""}</table></div>`; }).join("")}</div>`
      : `<div class="empty"><h3>Nothing to price yet</h3><p>Pick designs in the apparel stage.</p></div>`)
    + `<section class="section"><header><h2>Your pricing rules</h2></header><p class="small" style="max-width:62ch">These apply to every product. Costs Wonder cannot confirm from Apliiq are your planning figures until the price sheet is in, and are labelled that way.</p>
      <div class="facts" id="pol">${[["target_margin_pct", "Target margin %"], ["floor_margin_pct", "Lowest margin %"], ["ad_pool_pct", "For ads, % of each sale"], ["returns_pct", "Returns allowance %"], ["payment_fee_pct", "Card fee %"], ["price_ending", "Prices end in"]].map(([k, l]) => `<div><b>${l}</b><span><input class="num-in" type="number" step="0.5" data-k="${k}" value="${pol[k] ?? ""}" inputmode="decimal"></span></div>`).join("")}</div>
      <div class="facts">${["embroidery", "dtg", "screenprint", "patch"].map(t => `<div><b>${t === "dtg" ? "Digital print" : t[0].toUpperCase() + t.slice(1)} decoration $</b><span><input class="num-in" type="number" step="0.5" data-dec="${t}" value="${pol.planning.decoration_usd[t] ?? ""}" placeholder="needs confirmation" inputmode="decimal"></span></div>`).join("")}
        <div><b>Fulfilment and shipping $</b><span><input class="num-in" type="number" step="0.5" id="ful" value="${pol.planning.fulfilment_usd ?? ""}" placeholder="needs confirmation" inputmode="decimal"></span></div></div>
      <div class="actions-row"><button class="btn" id="psave">Save the rules</button></div></section>`;
  $("#psave").onclick = async () => {
    const body = Object.fromEntries($$("#pol [data-k]").map(i => [i.dataset.k, i.value === "" ? null : +i.value]));
    body.planning = {decoration_usd: Object.fromEntries($$("[data-dec]").filter(i => i.value !== "").map(i => [i.dataset.dec, +i.value])), fulfilment_usd: $("#ful").value === "" ? null : +$("#ful").value};
    try { await post("/api/pricing", body); toast("Pricing rules saved"); route(); } catch (e) { toast(e.message); }
  };
}

async function session(sid) {
  let n = 0, last = null;
  const d = await api(`/api/session/${sid}`);
  app.innerHTML = `<a href="#/studio" class="small" style="text-decoration:none">‹ Studio</a><div id="head"></div><div id="act"></div>
    <section class="section"><header><h2>Progress</h2><label class="toggle small"><input type="checkbox" id="tools"> show tool calls</label></header><ul class="timeline" id="tl"></ul></section>`;
  const paint = (d, add) => {
    const s = d.session; last = s;
    $("#head").innerHTML = `<div style="margin-top:14px"><span class="status ${esc(s.status)}">${esc(statusText(s.status))}</span>${s.incomplete ? ` <span class="badge warn">finished incomplete</span>` : ""}</div>
      <p class="headline">${esc(s.instruction.split("\n")[0].slice(0, 160))}</p>
      <div class="facts"><div><b>Spent</b><span>${money(d.spent_usd)} of ${money(s.cap_usd)}</span></div><div><b>Steps</b><span>${s.steps}</span></div><div><b>Task</b><span>${esc(s.mode || "not declared yet")}</span></div>
      <div><b>Guidance</b><span>${plural((s.knowledge_read || []).length, "Notion page", "Notion pages")} read (${esc(s.knowledge_revision || "no snapshot")})</span></div>${d.costs ? `<div><b>Thinking</b><span>${money(d.costs.reasoning)}</span></div><div><b>Media</b><span>${money(d.costs.media)}</span></div><div><b>Critic</b><span>${money(d.costs.critic)}</span></div>` : ""}</div>
      ${(s.editions || []).length ? `<div class="row" style="margin-top:14px">${s.editions.map(e => `<a class="btn sm q" href="#/e/${encodeURIComponent(e)}">Open ${esc(e)}</a>`).join("")}</div>` : ""}`;
    const live = ["running", "queued"].includes(s.status);
    const sig = JSON.stringify([s.status, s.question, s.report, s.why, s.missing]);   // repaint actions only when they change: never wipe what the owner is typing
    if (sig !== paint.sig) { paint.sig = sig; $("#act").innerHTML =(s.question ? `<div class="ask"><div class="eyebrow">Wonder asks</div><p style="font-size:19px;margin:8px 0 12px">${esc(s.question)}</p>
        <textarea class="field" id="rp" placeholder="Your answer"></textarea><div class="row" style="margin-top:10px"><button class="btn p" id="send">Reply</button></div></div>` : "")
      + (s.report ? `<div class="report"><div class="eyebrow" style="margin-bottom:8px">Wonder's report</div>${esc(s.report)}${(s.missing || []).length ? `<div class="warn" style="margin-top:14px"><b>Not done:</b> ${esc(s.missing.join("; "))}</div>` : ""}</div>` : "")
      + (s.why && !live ? `<div class="warn" style="margin:14px 0">${esc(s.why)}</div>` : "")
      + `<div class="row" style="margin-top:14px">${live ? `<button class="btn danger" id="cancel">Cancel session</button>` : ""}${s.status === "paused" ? `<button class="btn p" id="resume">Resume</button>` : ""}
         ${s.status === "done" ? `<input class="field" id="more" placeholder="A follow-up instruction…" style="flex:1;min-width:220px;padding:12px 14px;font-size:16px"><button class="btn" id="cont">Continue</button>` : ""}</div>`; }
    if (add.length) { $("#tl").insertAdjacentHTML("beforeend", add.map(evRow).join("")); }
    $("#tl").classList.toggle("hide-tools", !$("#tools").checked);
    $("#send") && ($("#send").onclick = () => act("/api/session/reply", {session: sid, text: $("#rp").value}));
    $("#cancel") && ($("#cancel").onclick = () => confirm("Cancel this session? Work made so far is kept.") && act("/api/session/cancel", {session: sid}));
    $("#resume") && ($("#resume").onclick = () => act("/api/session/resume", {session: sid}));
    $("#cont") && ($("#cont").onclick = () => $("#more").value.trim() && act("/api/session/reply", {session: sid, text: $("#more").value}));
  };
  const act = async (p, b) => { try { await post(p, b); toast("Sent to Wonder"); const d = await api(`/api/session/${sid}?since=${n}`); n += d.events.length; paint(d, d.events); } catch (e) { toast(e.message); } };
  n = d.events.length; paint(d, d.events);
  $("#tools").onchange = () => $("#tl").classList.toggle("hide-tools", !$("#tools").checked); $("#tl").classList.add("hide-tools");
  every(2500, async () => {
    if (last && !["running", "queued"].includes(last.status) && (every.tick = (every.tick || 0) + 1) % 4) return;   // idle sessions: check every 10 s
    const d =await api(`/api/session/${sid}?since=${n}`).catch(() => null); if (!d) return; n += d.events.length;
    const atBottom = innerHeight + scrollY > document.body.scrollHeight - 200; paint(d, d.events); if (atBottom && d.events.length) scrollTo({top: document.body.scrollHeight, behavior: "smooth"});
  });
}

/* ----------------------------------------------------------------- Editions */
async function editions(filter) {
  const all = await api("/api/editions"), f = filter || (all.some(e => e.operator && !e.fixture) ? "current" : "archive");
  const groups = {current: e => e.operator && !e.fixture, proposals: e => e.operator && e.stage === "proposal", production: e => e.operator && e.stage === "production", archive: e => !e.operator || e.fixture};
  const list = all.filter(groups[f] || groups.current);
  app.innerHTML = `<section class="page-head"><h1>Editions</h1></section>
    <div class="seg" role="tablist">${[["current", "Current"], ["proposals", "Proposals"], ["production", "Production"], ["archive", "Archive"]].map(([k, l]) => `<button class="${k === f ? "on" : ""}" onclick="location.hash='#/editions/${k}'">${l}</button>`).join("")}</div>
    ${list.length ? `<div class="covers">${list.map(coverCard).join("")}</div>` : `<div class="empty"><h3>Nothing here yet</h3><p>${f === "archive" ? "" : "Ask Wonder for new proposals in the Studio."}</p><a class="btn" href="#/studio">Open the Studio</a></div>`}`;
}

function feedbackSheet(eid, target, label) {
  sheet(`<h3 style="margin:0 0 6px">${esc(label)}</h3><p class="small" style="margin:0">A note for Wonder's director.</p>
    <p class="small">Wonder changes only what your note needs, keeps the current version beside the new one, and preserves what you approved.</p>
    <textarea class="field" id="fb" placeholder="e.g. More sophisticated: quieter palette, stronger composition, keep the subject."></textarea>
    <div class="row" style="margin-top:12px"><label class="cap">Budget $<input id="fbcap" type="number" value="2" min="0.5" max="100" step="0.5" inputmode="decimal"></label><button class="btn p" id="fbgo" style="margin-left:auto">Send to Wonder</button></div>`,
    (s, close) => $("#fbgo", s).onclick = async () => {
      const text = $("#fb", s).value.trim(); if (!text) return toast("Write your feedback first");
      try { const r = await post("/api/creative-feedback", {edition: eid, target, text, cap_usd: $("#fbcap", s).value}); close(); toast("Wonder is on it"); location.hash = `#/studio/${r.id}`; } catch (e) { toast(e.message); }
    });
}
function decideSheet(title, verbs, go) {
  sheet(`<h3 style="margin:4px 0 12px">${esc(title)}</h3><textarea class="field" id="dn" placeholder="A note (optional; it becomes part of Wonder's institutional learning)"></textarea>
    <div class="row" style="margin-top:12px;justify-content:flex-end">${verbs.map(([v, l, c]) => `<button class="btn ${c || ""}" data-v="${v}">${l}</button>`).join("")}</div>`,
    (s, close) => $$("[data-v]", s).forEach(b => b.onclick = async () => { try { await go(b.dataset.v, $("#dn", s).value); close(); toast("Recorded"); route(); } catch (e) { toast(e.message); } }));
}

async function edition(id, tab) {
  const d = await api(`/api/ed/${encodeURIComponent(id)}`), ed = d.edition, op = d.operator, t = tab || "mosaic";
  const assets = Object.fromEntries((d.assets || []).map(a => [a.id, a]));
  const imgs = d.media.filter(m => m.type === "image"), films = d.media.filter(m => m.type === "video");
  const hero = (ed.hero || [])[0]?.file ? `/editions/${id}/${ed.hero[0].file}` : imgs[0]?.url || d.grid || (d.register?.images?.[0] ? "/" + d.register.images[0] : null);
  const stage = d.stage || "archive", fx = String(ed.status || "").includes("FIXTURE");
  const decision = d.decisions?.edition;
  let actions = "", bar = "";
  if (op && stage === "proposal") bar = `<button class="btn q" id="rej">Not this</button><button class="btn q" id="fbE">Talk it over</button><button class="btn p" id="sel">Make this edition</button>`;
  else if (op && stage === "production") bar = `<button class="btn q" id="fbE">Talk it over</button><button class="btn p" id="apprE">Approve the edition</button>`;
  else if (op) actions = `<button class="btn" id="fbE">Talk to the director</button>`;
  const said = decision ? ` You ${decision.verdict === "approve" ? "approved" : decision.verdict === "reject" ? "declined" : "commented on"} ${decision.stale ? "an earlier version" : "it"}.` : "";
  const where = (fx ? "A fixture run. " : "") + ({proposal: "A proposal, waiting for your choice.", production: "In production.", asset: "A single asset."}[stage] || "From the archive.") + said;
  const tabs = [["mosaic", "Mosaic"], ["pieces", `Pieces${imgs.length ? " (" + imgs.length + ")" : ""}`], ...(films.length ? [["films", "Films"]] : []), ["apparel", `Apparel${d.products.length ? " (" + d.products.length + ")" : ""}`], ["notes", "Notes"]];
  app.innerHTML = `<div class="ed-hero">${hero ? `<img src="${esc(hero)}" alt="" fetchpriority="high" data-zoom="hero" data-src="${esc(hero)}">` : ""}
      <div class="ed-head"><div class="id">${numEl(id)}<h1>${esc(ed.title || id)}</h1></div><p class="eyebrow" style="margin:12px 0 0">${esc(where)}</p>${ed.tagline ? `<p class="lede" style="font-style:italic">${esc(ed.tagline)}</p>` : ""}${ed.premise ? `<p class="lede">${esc(ed.premise)}</p>` : ""}
        ${actions || d.review_pack ? `<div class="actions">${actions}${d.review_pack ? `<a class="btn q" href="${d.review_pack}" target="_blank" rel="noopener">Open the Review Pack</a>` : ""}</div>` : ""}
        <div class="facts">${[["Status", String(ed.status || d.register?.status || "").replace(" [FIXTURE RUN]", "").split(/[:.(]/)[0]], ["Cost so far", ed.costs?.total_usd ? money(ed.costs.total_usd) : ""],
          ["To produce", ed.production_estimate ? money(ed.production_estimate.usd) : ""], ["Guidance", ed.knowledge?.revision ? "Notion " + ed.knowledge.revision : ""]].filter(([, v]) => v).map(([k, v]) => `<div><b>${k}</b><span>${esc(/^[A-Z\s-]+$/.test(v) ? v[0] + v.slice(1).toLowerCase() : v)}</span></div>`).join("")}</div></div></div>
    <div class="seg" role="tablist">${tabs.map(([k, l]) => `<button role="tab" aria-selected="${k === t}" class="${k === t ? "on" : ""}" onclick="location.hash='#/e/${encodeURIComponent(id)}/${k}'">${l}</button>`).join("")}</div><div id="tab"></div>
    ${bar ? `<div class="decide" role="group" aria-label="Your decision">${bar}</div>` : ""}`;
  document.body.classList.toggle("focus", !!bar);
  const T = $("#tab");
  if ($("#sel")) $("#sel").onclick = () => sheet(`<h3 style="margin:0 0 10px">Make “${esc(ed.title)}”</h3><p class="small">Wonder's director will produce the complete edition: the full mosaic, the Chapter Barrier, film and sound where they serve it, apparel with print-ready artwork, captions, a schedule and the Review Pack. Nothing is published or ordered.</p>
      <textarea class="field" id="sn" placeholder="Anything Wonder should know (optional)"></textarea><div class="row" style="margin-top:12px"><label class="cap">Budget $<input id="sc" type="number" value="${HOME?.default_cap || 5}" min="0.5" max="100" step="0.5"></label><button class="btn p" id="sgo" style="margin-left:auto">Produce this edition</button></div>`,
    (s, close) => $("#sgo", s).onclick = async () => { try { const r = await post("/api/select", {edition: id, note: $("#sn", s).value, cap_usd: $("#sc", s).value}); close(); location.hash = `#/studio/${r.id}`; } catch (e) { toast(e.message); } });
  if ($("#fbE")) $("#fbE").onclick = () => feedbackSheet(id, null, `The whole of “${ed.title}”`);
  if ($("#rej")) $("#rej").onclick = () => decideSheet("Decline this proposal", [["reject", "Decline", "danger"]], (v, note) => post("/api/edition/decision", {edition: id, verdict: v, note}));
  if ($("#apprE")) $("#apprE").onclick = () => decideSheet("Approve this edition (creative approval only; commercial release stays separate)", [["reject", "Not yet", "q"], ["approve", "Approve", "p"]], (v, note) => post("/api/edition/decision", {edition: id, verdict: v, note}));

  if (t === "mosaic") {
    const tiles = [...(d.barrier.tiles || []).slice().reverse().map(u => ({src: u, cap: "Chapter Barrier"})), ...imgs.slice().reverse().map(m => ({src: m.url, cap: m.caption}))];
    T.innerHTML = tiles.length ? `<div class="phone"><div class="ph-head"><div class="av">W.</div><div><b style="font-family:var(--sans)">wonder</b><div class="small">${esc(ed.title)}</div></div></div>
        <div class="mosaic">${tiles.map((x, i) => `<button data-zoom="mosaic" data-src="${esc(x.src)}" data-cap="${esc(x.cap || "")}"><img loading="lazy" src="${esc(x.src)}" alt=""></button>`).join("")}</div></div>
        <p class="small" style="text-align:center;margin:12px 0 0">As the profile shows it: newest first, three columns, real crops.</p>
        ${d.grid ? `<div class="row" style="justify-content:center;margin-top:16px"><button class="btn q" data-zoom="grid" data-src="${esc(d.grid)}" data-cap="Profile with neighbouring editions">See it beside the reference editions</button>${op ? `<button class="btn" id="fbM">Reconsider the mosaic</button>` : ""}</div>` : ""}
        ${d.barrier.finished ? `<section class="section"><header><h2>Chapter Barrier</h2></header><img src="${esc(d.barrier.finished)}" data-zoom="bar" data-src="${esc(d.barrier.finished)}" data-cap="${esc(d.barrier.idea || "")}" style="width:100%;border-radius:4px;cursor:zoom-in" alt="">${d.barrier.idea ? `<p class="small">${esc(d.barrier.idea)}</p>` : ""}</section>` : ""}`
      : (d.register?.images?.length ? `<div class="covers">${d.register.images.map(u => `<button class="cover" style="all:unset;cursor:zoom-in" data-zoom="reg" data-src="/${esc(u)}"><div class="im"><img src="/${esc(u)}" alt=""></div></button>`).join("")}</div>` : `<div class="empty">No mosaic for this edition.</div>`);
    if ($("#fbM")) $("#fbM").onclick = () => feedbackSheet(id, "mosaic", "The editorial mosaic");
  }
  if (t === "pieces") {
    T.innerHTML = imgs.length ? `<div class="pieces">${imgs.map(m => {
      const a = assets[m.id] || {}, vs = (a.versions || []).filter(v => v.file), ok = a.approved?.creative;
      return `<article class="piece" data-asset="${esc(m.id)}"><figure><div class="im" id="im-${esc(m.id)}"><img loading="lazy" src="${esc(m.url)}" alt="${esc(m.alt || m.caption || "")}" data-zoom="pieces" data-src="${esc(m.url)}" data-cap="${esc(m.caption || "")}"></div>
        <figcaption><div class="row" style="gap:6px">${ok ? `<span class="badge ok">approved v${a.head}</span>` : a.status === "rejected" ? `<span class="badge bad">rejected</span>` : a.status ? `<span class="badge">${esc(a.status)}</span>` : ""}${vs.length > 1 ? `<span class="badge">${vs.length} versions</span>` : ""}${m.presentation?.mode ? `<span class="badge">${esc(m.presentation.mode.replace(/_/g, " "))}</span>` : ""}</div>
        ${m.caption ? `<div class="cap">${esc(m.caption)}</div>` : ""}${m.purpose ? `<div class="why">${esc(m.purpose)}</div>` : ""}
        ${vs.length > 1 ? `<div class="versions">${vs.map(v => `<button class="${v.n === a.head ? "on" : ""}" data-cmp="${esc(m.id)}" data-n="${v.n}" title="version ${v.n}${v.model ? ", " + esc(v.model) : ""}"><img loading="lazy" src="${esc(v.file)}" alt="version ${v.n}"></button>`).join("")}</div>` : ""}
        ${op ? `<div class="row" style="margin-top:8px"><button class="btn sm" data-act="approve" data-a="${esc(m.id)}">Approve</button><button class="btn sm q" data-act="fb" data-a="${esc(m.id)}">Refine</button><button class="btn sm q" data-act="reject" data-a="${esc(m.id)}">Reject</button></div>` : ""}</figcaption></figure></article>`;
    }).join("")}</div>` : `<div class="empty">No pieces placed yet.</div>`;
    T.onclick = async e => {
      const b = e.target.closest("[data-act]"), c = e.target.closest("[data-cmp]");
      if (c) { const a = assets[c.dataset.cmp], v = a.versions.find(x => x.n == c.dataset.n), head = a.versions.find(x => x.n == a.head); compareIn($(`#im-${CSS.escape(a.id)}`), head, v); $$(`[data-cmp="${CSS.escape(a.id)}"]`).forEach(x => x.classList.toggle("on", x === c)); return; }
      if (!b) return; const aid = b.dataset.a;
      if (b.dataset.act === "fb") return feedbackSheet(id, aid, `Piece “${aid}”`);
      decideSheet(b.dataset.act === "approve" ? `Approve “${aid}” (this exact version)` : `Reject “${aid}”`, [[b.dataset.act, b.dataset.act === "approve" ? "Approve" : "Reject", b.dataset.act === "approve" ? "p" : "danger"]],
        (v, note) => post("/api/asset/decision", {edition: id, asset: aid, verdict: v, note}));
    };
  }
  if (t === "films") T.innerHTML = `<div class="films">${films.map(f => `<figure style="margin:0"><video src="${esc(f.url)}" controls playsinline preload="metadata"></video><figcaption class="small" style="margin-top:8px">${esc(f.caption || "")}</figcaption></figure>`).join("")}</div>`;
  if (t === "apparel") {
    T.innerHTML = d.products.length ? `<div class="products">${d.products.map(p => {
      const dec = p.decision, mk = p.mockup_urls || [], pre = p.preflight || {}, sup = p.supplier || {}, deco = p.decoration || {}, pr = p.pricing || {};
      return `<article class="product"><div><div class="swipe" id="sw-${esc(p.key)}">${mk.map(u => `<img src="${esc(u)}" alt="${esc(p.name)} mockup" data-zoom="p-${esc(p.key)}" data-src="${esc(u)}" data-cap="${esc(p.name)} (indicative mockup)">`).join("") || `<div class="placeholder" style="aspect-ratio:1">W.</div>`}</div>
          ${mk.length > 1 ? `<div class="dots">${mk.map((_, i) => `<i class="${i ? "" : "on"}"></i>`).join("")}</div>` : ""}<p class="small" style="text-align:center">Indicative mockup, not the supplier's render</p></div>
        <div><div class="eyebrow">${esc(p.category || "Apparel")}${dec ? `, you ${dec.verdict === "approve" ? "approved" : dec.verdict === "reject" ? "declined" : "noted"}${dec.stale ? " an earlier version" : ""}` : ""}</div><h2 style="margin:6px 0 8px">${esc(p.name)}</h2>${p.rationale ? `<p>${esc(p.rationale)}</p>` : ""}
          <table class="spec"><tr><td>Blank</td><td>${esc(sup.garment || "needs confirmation")}${sup.sku ? `, ${esc(sup.sku)}` : ""}</td></tr><tr><td>Colour</td><td>${esc(p.colorway || "—")}</td></tr>
          <tr><td>Decoration</td><td>${esc(deco.method || "—")}${deco.placement ? `, ${esc(deco.placement)}` : ""}${deco.size ? `, ${esc(deco.size)}` : ""}</td></tr><tr><td>Retail</td><td>${money(pr.retail)}</td></tr>
          <tr><td>Cost (estimate)</td><td>${money(pr.cost)}</td></tr><tr><td>Print readiness</td><td>${p.package_ready ? `<span class="badge ok">ready</span>` : `<span class="badge warn">not ready</span>`} ${esc((pre.blockers || []).join("; "))}</td></tr></table>
          ${Object.keys(p.files || {}).length ? `<div class="files">${p.files.png ? `<a class="file" href="${esc(p.files.png)}?download=1"><b>Print artwork</b> PNG<span>Download</span></a>` : ""}${p.files.svg ? `<a class="file" href="${esc(p.files.svg)}?download=1"><b>Vector artwork</b> SVG<span>Download</span></a>` : ""}${p.files.package ? `<a class="file" href="${esc(p.files.package)}?download=1"><b>Manufacturing package</b> ZIP<span>Download</span></a>` : ""}</div>` : ""}
          ${op ? `<div class="row" style="margin-top:16px"><button class="btn sm" data-pact="approve" data-k="${esc(p.key)}">Approve design</button><button class="btn sm" data-pact="fb" data-k="${esc(p.key)}">Refine</button><button class="btn sm q" data-pact="reject" data-k="${esc(p.key)}">Decline</button></div>` : ""}</div></article>`;
    }).join("")}</div>${op ? `<div class="row" style="justify-content:center;margin-top:30px"><button class="btn" id="fbA">Improve the apparel collection</button></div>` : ""}` : `<div class="empty"><h3>No apparel yet</h3>${op ? `<button class="btn" id="fbA">Ask for an apparel collection</button>` : ""}</div>`;
    $$(".swipe", T).forEach(sw => sw.addEventListener("scroll", () => { const i = Math.round(sw.scrollLeft / sw.clientWidth); $$("i", sw.nextElementSibling || document.createElement("div")).forEach((d, k) => d.classList.toggle("on", k === i)); }));
    if ($("#fbA")) $("#fbA").onclick = () => feedbackSheet(id, "product:collection", "The apparel collection");
    T.onclick = e => { const b = e.target.closest("[data-pact]"); if (!b) return; const k = b.dataset.k;
      if (b.dataset.pact === "fb") return feedbackSheet(id, `product:${k}`, `Product “${k}”`);
      decideSheet(b.dataset.pact === "approve" ? "Approve this design (creative approval; creating the supplier product stays with you)" : "Decline this design", [[b.dataset.pact, b.dataset.pact === "approve" ? "Approve" : "Decline", b.dataset.pact === "approve" ? "p" : "danger"]],
        (v, note) => post("/api/product/decision", {edition: id, product: k, verdict: v, note})); };
  }
  if (t === "notes") {
    const crit = d.critiques || [], notes = d.process_notes || [], ses = d.sessions || [], reg = d.register;
    T.innerHTML = `${ed.overview || ed.art_direction ? `<section><h3>The world</h3>${ed.overview ? `<p>${esc(ed.overview)}</p>` : ""}${ed.art_direction ? `<p class="small">${esc(ed.art_direction)}</p>` : ""}</section>` : ""}
      ${notes.length ? `<section class="section"><header><h2>How it was made</h2></header>${notes.map(n => `<div class="note"><div class="meta">${ago(n.ts)}</div><div class="body">${esc(n.note)}</div></div>`).join("")}</section>` : ""}
      ${crit.length ? `<section class="section"><header><h2>Independent criticism</h2></header>${crit.map(c => `<div class="note"><div class="q">${esc(c.question)}</div><div class="body">${esc(c.verdict)}</div><div class="meta" style="margin-top:6px">${esc(c.model)}</div></div>`).join("")}</section>` : ""}
      ${reg ? `<section class="section"><header><h2>In the register</h2></header><p><span class="badge">${esc(reg.status)}</span></p>${Object.entries(reg.creative || {}).map(([k, v]) => `<div class="note"><div class="eyebrow">${esc(k.replace(/_/g, " "))}</div><div class="body">${esc(typeof v === "string" ? v : JSON.stringify(v))}</div></div>`).join("")}</section>` : ""}
      ${ses.length ? `<section class="section"><header><h2>Sessions</h2></header>${ses.map(sessRow).join("")}</section>` : ""}
      ${ed.validation ? `<section class="section"><header><h2>Checks</h2></header>${(ed.validation.blockers || []).map(b => `<div class="warn" style="margin:6px 0">${esc(b)}</div>`).join("") || `<p class="small">No blocking problems.</p>`}
        <details><summary class="small">${(ed.validation.warnings || []).length} notes and open questions</summary><ul class="small">${(ed.validation.warnings || []).map(w => `<li>${esc(w)}</li>`).join("")}</ul></details></section>` : ""}
      <div class="row" style="margin-top:24px">${d.review_pdf ? `<a class="btn q" href="${d.review_pdf}?download=1">Review Pack PDF</a>` : ""}${d.storefront ? `<a class="btn q" href="${d.storefront}" target="_blank" rel="noopener">Storefront preview</a>` : ""}</div>`;
  }
}
function compareIn(box, a, b) {
  if (!a || !b || a.n === b.n) { box.innerHTML = `<img src="${esc((b || a).file)}" alt="">`; return; }
  box.innerHTML = `<div class="compare"><img src="${esc(a.file)}" alt="current version"><div class="after"><img src="${esc(b.file)}" alt="version ${b.n}"></div><div class="handle"></div>
    <span class="lbl" style="left:10px">v${a.n} current</span><span class="lbl" style="right:10px">v${b.n}</span></div>`;
  const c = $(".compare", box), set = x => { const r = c.getBoundingClientRect(), p = Math.max(0, Math.min(1, (x - r.left) / r.width)); $(".after", c).style.clipPath = `inset(0 0 0 ${p * 100}%)`; $(".handle", c).style.left = p * 100 + "%"; };
  c.addEventListener("pointerdown", e => { c.setPointerCapture(e.pointerId); set(e.clientX); }); c.addEventListener("pointermove", e => e.buttons && set(e.clientX));
}

/* ----------------------------------------------------------------- Shop */
async function shop(mode) {
  const eds = (await api("/api/editions")).filter(e => e.operator), m = mode || "phone";
  app.innerHTML = `<section class="page-head"><h1>Wonder, as customers see it</h1></section>
    <p class="lede">A local preview of the Shopify theme, rendered from the real editions. Nothing here touches the live store.</p>
    <div class="seg">${[["phone", "Phone"], ["desktop", "Desktop"]].map(([k, l]) => `<button class="${k === m ? "on" : ""}" onclick="location.hash='#/shop/${k}'">${l}</button>`).join("")}</div>
    <div class="device ${m === "desktop" ? "wide" : ""}"><iframe src="/shop/" title="Storefront preview" loading="lazy"></iframe></div>
    <div class="row" style="justify-content:center"><a class="btn q" href="/shop/" target="_blank" rel="noopener">Open full screen</a></div>
    <section class="section"><header><h2>Releasing an edition</h2></header><p class="small">An approved edition becomes an edition page, a collection and its products on Shopify. Here is what each one would still need. Nothing is sent to Shopify from here.</p>
      <div class="list">${eds.map(e => `<button class="li rel" data-rel="${esc(e.id)}">${e.thumb ? `<img src="${esc(e.thumb)}" alt="">` : ""}<div class="grow"><b>${esc(e.title)}</b><div class="small">${esc(e.stage)}, ${e.products} products</div></div><span class="small">Checklist ›</span></button>`).join("") || `<div class="quiet">Editions made by Wonder's director appear here.</div>`}</div></section>`;
  $$("[data-rel]").forEach(b => b.onclick = async () => {
    try {
      const p = await api(`/api/release/${encodeURIComponent(b.dataset.rel)}`);
      const mark = c => c.ok === true ? `<span class="badge ok">done</span>` : c.ok === false ? `<span class="badge bad">needed</span>` : `<span class="badge warn">owner</span>`;
      sheet(`<p class="small" style="margin:0">Release checklist, as a dry run</p><h3 style="margin:4px 0 6px">${esc(b.querySelector("b").textContent)}</h3>
        <p class="small">${p.ready ? "Everything Wonder can check is in place." : "Not ready to release."} The plan lists the exact Shopify changes; sending them still needs your authorisation.</p>
        <table class="spec">${p.checks.map(c => `<tr><td>${mark(c)}</td><td>${esc(c.item)}${c.note ? `<div class="small">${esc(c.note)}</div>` : ""}</td></tr>`).join("")}</table>
        <details style="margin-top:14px"><summary class="small">The Shopify changes it would make</summary><pre class="small" style="white-space:pre-wrap;max-height:40vh;overflow:auto">${esc(JSON.stringify({metaobject: p.metaobject_upsert, shopify: p.shopify}, null, 1))}</pre></details>
        <div class="row" style="margin-top:14px"><a class="btn sm q" href="/shop/?edition=${encodeURIComponent(p.edition)}" target="_blank" rel="noopener">Preview it as the front page</a></div>`);
    } catch (e) { toast(e.message); }
  });
}

/* ----------------------------------------------------------------- More */
async function more() {
  app.innerHTML = `<section class="page-head"><h1>The house</h1></section><div class="more-grid">
    <a href="#/calendar">Publication calendar <span>schedules</span></a><a href="#/performance">Performance <span>observed results</span></a>
    <a href="#/register">Edition Register <span>history &amp; lessons</span></a><a href="#/settings">Settings &amp; integrations <span>models, budgets, access</span></a>
    <a href="#/software">Notes for Claude Code <span>software feedback</span></a></div>`;
}
async function calendar() {
  const rows = await api("/api/calendar"); const by = {};
  rows.forEach(r => (by[r.date || "unscheduled"] = by[r.date || "unscheduled"] || []).push(r));
  app.innerHTML = `<section class="page-head"><h1>Calendar</h1></section><p class="lede">Proposed schedules from each edition. All are dry runs until you authorise publication.</p>
    <div class="list" style="margin-top:20px">${Object.entries(by).map(([day, rs]) => `<div class="cal-day"><div class="d">${esc(String(day).replace("day ", "Day ").split("T")[0])}<small>${esc(rs[0].time || "")} ${esc(rs[0].tz || "")}</small></div>
      <div>${rs.map(r => `<a href="#/e/${encodeURIComponent(r.edition)}" style="text-decoration:none;display:block;margin-bottom:8px"><b>${esc(r.title)}</b>${r.fixture ? ` <span class="badge">fixture</span>` : ""}<div class="small">${esc(r.format || "")}, ${esc(r.asset || "")}, ${esc(r.platform)}</div>${r.caption ? `<div style="font-style:italic">${esc(r.caption)}</div>` : ""}</a>`).join("")}</div></div>`).join("") || `<div class="empty">No schedules yet.</div>`}</div>`;
}
async function performance() {
  const p = await api("/api/performance");
  const has = p && Object.keys(p).some(k => Array.isArray(p[k]) ? p[k].length : p[k] && typeof p[k] === "object" && Object.keys(p[k]).length);
  app.innerHTML = `<section class="page-head"><h1>What happened</h1></section>
    ${has ? `<pre class="small" style="white-space:pre-wrap">${esc(JSON.stringify(p, null, 1))}</pre>` : `<div class="empty"><h3>No observations yet</h3><p>Reach, saves, sales and margin appear here once editions are published and the store and Instagram are connected. Nothing here is a prediction.</p></div>`}`;
}
async function register() {
  const r = await api("/api/register");
  app.innerHTML = `<section class="page-head"><h1>Edition Register</h1></section><p class="lede">Everything Wonder has made or been shown, with what was learned. Wonder's director reads this before it commits to an idea.</p>
    <div class="list" style="margin-top:20px">${r.entries.slice().reverse().map(e => `<a class="li" href="${e.kind === "edition" ? `#/e/${encodeURIComponent(e.id)}` : "javascript:void 0"}" ${e.images?.[0] ? `data-zoom="reg-${esc(e.id)}" data-src="/${esc(e.images[0])}" data-cap="${esc(e.title)}"` : ""}>${e.images?.[0] ? `<img loading="lazy" src="/${esc(e.images[0])}" alt="">` : ""}<div class="grow"><b>${esc(e.title)}</b> <span class="badge ${/approved/.test(e.status) ? "ok" : /reject|retired/.test(e.status) ? "bad" : ""}">${esc(e.status)}</span>
      <div class="small">${esc(e.creative?.lessons || (e.history?.slice(-1)[0]?.note) || "")}</div></div></a>`).join("")}</div>
    <section class="section"><header><h2>Lessons</h2></header>${r.lessons.length ? r.lessons.slice().reverse().map(l => `<div class="note"><div class="meta">${esc(l.at)}, ${esc(l.label)}</div><div class="body">${esc(l.lesson)}</div></div>`).join("") : `<div class="quiet">No lessons recorded yet.</div>`}</section>`;
}
async function settings() {
  const s = await api("/api/settings");
  app.innerHTML = `<section class="page-head"><h1>Models, budgets, connections</h1></section>
    <section><header class="section" style="margin:0"><h3>Models</h3></header><table class="spec"><tr><td>Creative director</td><td>${esc(s.models.director.model)}</td></tr><tr><td>Independent critic</td><td>${esc(s.models.critic.model)}</td></tr>
      <tr><td>Images</td><td>${esc(s.models.image.default)}${s.models.image.edit ? `, edits ${esc(s.models.image.edit)}` : ""}</td></tr><tr><td>Film</td><td>${esc(s.models.video.default)}</td></tr></table>
      <p class="small">Changed in settings.json by Claude Code on your instruction.</p></section>
    <section class="section"><header><h2>Budget</h2></header><table class="spec"><tr><td>Authorised stage</td><td>${esc(s.stage)}</td></tr><tr><td>Spent in this stage</td><td>${money(s.spent)} ${s.caps[s.stage] == null ? ", no cap" : " of " + money(s.caps[s.stage])}</td></tr><tr><td>Default session budget</td><td>${money(s.session.default_cap_usd)}</td></tr></table></section>
    <section class="section"><header><h2>Connections</h2></header><div class="integr list">${s.integrations.map(i => `<div class="li"><div class="grow"><b>${esc(i.name)}</b><div class="small">${esc(i.role)}${i.note ? ", " + esc(i.note) : ""}</div></div>
      <span class="st" style="color:${i.connected && i.authorised ? "var(--ok)" : "var(--mute)"}">${i.connected ? (i.authorised ? "connected" : "not authorised") : "not connected"}</span></div>`).join("")}</div>
      <p class="small">Credentials stay on this Mac in .env and are never shown here. Live store writes, supplier orders and publishing each need your separate authorisation.</p></section>
    <section class="section"><header><h2>Access</h2></header><p>${s.access.cloud ? `Wonder is running in the cloud (${esc(s.access.env)}${s.access.release ? ", release " + esc(s.access.release) : ""}), private behind your access code. Sessions keep working when your phone and Mac are off.`
      : s.access.lan ? "HQ is open to your phone on this Wi-Fi, behind your access code." : "HQ is private to this Mac."}</p></section>
    <section class="section"><header><h2>Your data</h2></header>${s.access.cloud && s.access.disk ? `<p class="small">Storage: ${s.access.disk.used_gb} GB used of ${s.access.disk.total_gb} GB${s.access.disk.free_gb < 0.5 ? `, <b style="color:var(--bad,#a4472b)">almost full</b>` : ""}</p>` : ""}<p>Download everything Wonder has made and recorded (editions, sessions, approvals, costs, register, lessons, Notion snapshot) as one file.</p>
      <div class="bar" style="gap:10px;display:flex;flex-wrap:wrap"><a class="btn" href="/api/backup" download>Download a backup</a><button class="btn" id="nsync">Refresh Notion guidance</button></div>
      <p class="small">Notion snapshot ${esc(s.notion?.revision || "none")}${s.notion?.captured ? ", " + esc(s.notion.captured) : ""}${s.access.notion_token ? "" : ", automatic refresh needs the read-only Notion token"}</p></section>`;
  $("#nsync").onclick = async e => { e.target.disabled = true; try { const r = await post("/api/notion/sync"); toast(`Notion guidance refreshed (${r.pages} pages)`); route(); } catch (x) { toast(x.message); e.target.disabled = false; } };
}
async function software() {
  const rows = await api("/api/software");
  app.innerHTML = `<section class="page-head"><h1>Software notes</h1></section><p class="lede">Notes about HQ and the storefront themselves: layout, ease of use, bugs. Creative feedback goes to Wonder's director from each edition instead.</p>
    <div class="composer" style="margin-top:18px"><textarea class="field" id="sw" placeholder="e.g. The product review screen is too complicated."></textarea><div class="bar"><input class="field" id="scr" placeholder="Which screen? (optional)" style="flex:1;padding:10px 12px;font-size:15px"><button class="btn p" id="swgo">Add note</button></div></div>
    <div class="list" style="margin-top:24px">${rows.slice().reverse().map(r => `<div class="li"><div class="grow"><div class="meta">${esc(r.at)}${r.screen ? ", " + esc(r.screen) : ""}</div><div style="${r.done ? "text-decoration:line-through;color:var(--mute)" : ""}">${esc(r.text)}</div></div>${r.done ? `<span class="badge ok">done</span>` : ""}</div>`).join("") || `<div class="quiet">No notes yet.</div>`}</div>`;
  $("#swgo").onclick = async () => { const t = $("#sw").value.trim(); if (!t) return; try { await post("/api/software-note", {text: t, screen: $("#scr").value}); toast("Noted for Claude Code"); route(); } catch (e) { toast(e.message); } };
}

/* ----------------------------------------------------------------- boot */
if ("serviceWorker" in navigator && location.protocol === "https:") navigator.serviceWorker.register("/sw.js").catch(() => {});
fetch("/api/dev/events").then(r => { if (r.ok) { r.body?.cancel(); const es = new EventSource("/api/dev/events"); es.onmessage = () => location.reload(); es.onerror = () => { es.close(); setTimeout(() => location.reload(), 1500); }; } }).catch(() => {});
chrome(); route();

async function stLaunch(S, P) {
  const eds = Object.entries(P.editions_view).filter(([, e]) => e.status === "approved");
  if (!eds.length) { S.innerHTML = `<div class="empty"><h3>Nothing to launch yet</h3><p>An edition reaches this panel once you approve its pictures.</p></div>`; return; }
  const cal = await api("/api/calendar").catch(() => []);
  S.innerHTML = eds.map(([eid, e]) => {
    const keys = (P.apparel[eid] || {}).picked || [], done = (P.launch || {})[eid] || {}, sched = cal.filter(r => r.edition === eid), first = sched.map(r => r.date).filter(Boolean).sort()[0];
    return `<section class="ed-grid" data-ed="${esc(eid)}"><header><h2>${esc(e.title)}</h2><p class="small">Pictures approved. ${plural(keys.length, "design", "designs")} picked. ${first ? `First post planned for ${esc(first)} (a plan only: nothing is posted).` : "No posting dates planned yet."}</p></header>
      <table class="spec">${[["Status", "Ready for your review. Not published."], ["Queue", sched.length ? plural(sched.length, "post planned", "posts planned") : "Nothing queued"], ["Published", "Not yet"]].map(([a, b]) => `<tr><td>${a}</td><td>${esc(b)}</td></tr>`).join("")}</table>
      <h3 class="li-title" style="font-size:var(--step-2);margin-top:var(--space-l)">Apliiq</h3>
      <p class="small" style="max-width:62ch">Wonder can upload each picked design's artwork to Apliiq and create the product there for you to review. It never places an order and nothing reaches your shop.</p>
      ${keys.map(k => { const x = e.products.find(p => p.key === k) || {name: k}, d = done[k]; return `<div class="li"><div class="grow"><h3 class="li-title" style="font-size:var(--step-1)">${esc(x.name)}</h3><p class="small" style="margin:4px 0 0" data-k="${esc(k)}">${d?.design_id ? `Created in Apliiq as design ${esc(d.design_id)}.` : d?.error ? `Last try failed: ${esc(d.error)}` : "Not in Apliiq yet."}</p></div></div>`; }).join("")}
      <div class="actions-row"><button class="btn" data-check>Check what Apliiq would get</button><button class="btn p" data-create>Create in Apliiq</button></div>
      <h3 class="li-title" style="font-size:var(--step-2);margin-top:var(--space-l)">How it is doing</h3>
      <p class="small">These fill in once the edition is live and connected to the shop and Instagram.</p>
      <div class="facts">${["Sales", "Margin", "Ad spend", "Purchases", "Engagement per post"].map(m => `<div><b>${m}</b><span class="small">No data yet</span></div>`).join("")}</div></section>`;
  }).join("");
  $$(".ed-grid").forEach(sec => {
    const eid = sec.dataset.ed;
    const show = r => Object.entries(r.results).forEach(([k, v]) => { const el = $(`[data-k="${k}"]`, sec); if (el) el.textContent = v.error ? v.error : v.design_id ? `Created in Apliiq as design ${v.design_id}.` : (v.unknown_or_blocking || []).length ? "Not ready: " + v.unknown_or_blocking.join("; ") : "Ready: Apliiq would get the artwork, blank, colour and placement."; });
    $("[data-check]", sec).onclick = async () => { try { show(await post("/api/project/apliiq", {project: P.id, edition: eid})); } catch (e) { toast(e.message); } };
    $("[data-create]", sec).onclick = async () => {
      if (!confirm("Create these designs in Apliiq? Wonder uploads the artwork and creates each product there. No order is placed and nothing reaches your shop.")) return;
      try { show(await post("/api/project/apliiq", {project: P.id, edition: eid, confirm: true})); toast("Sent to Apliiq"); } catch (e) { toast(e.message); }
    };
  });
}

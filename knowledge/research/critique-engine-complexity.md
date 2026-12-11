# Critique of proposal-engine.md: engineering complexity and missing capabilities (2026-12-11)

Basis: read CLAUDE.md, the proposal, and wonder/ (2.9k lines total incl. stage3/run.py 225). Blunt verdict: the proposal's *ideas* are mostly right; its *structure* introduces ~8 named subsystems where 4 files and 1 convention would do. The creative sophistication belongs in role prompts, knowledge and the loop policy, not in registry/memory/gate components.

## 1. Over-engineered or duplicated (cut or collapse)

| Proposal item | Problem | Simpler concrete alternative |
|---|---|---|
| `registry.json` + `route(task,tier,need_vision)` | Duplicates `knowledge/crew.json` (model/effort/refs/contract per role), `models.py` (IMAGE/VECTOR/TEXT), `prices.py` (worst-case) and `judgment.pick_judge`. Rules-based router = a mini-DSL. | Extend crew.json rows with `tier` and `alts: [model,...]`; add `crew.model_for(role, avoid_family=None)` (~15 lines). "Reliability stats" = `llm.ledger_rows()` grouped by model (a 20-line report, not a registry field). "remote" adapter type: delete until a remote exists. |
| "MEMORY" component with `retrieve(task,k)` | `taste.py` already does tag-filtered visual refs, `refindex.py`+`embeddings.py` already do the cosine part. A new "institutional memory" layer is a rename. | Add `taste.retrieve(role, tags, query_text, k)` using existing index; log the pack used into the version record. Visual vocabulary = one markdown/JSON file in knowledge/ that roles read; "learning loop edits it" = owner-reviewed text diff, not code. |
| ECD as a subsystem with four "gates" G0-G4 | A gate is `crew.call("ecd", ...)` plus a code branch. Making it a component invites a state machine (CLAUDE.md forbids). | `ecd.py`: five plain functions `g0_select`, `g1_worlds`, `g2_direction`, `g3_review_set`, `g4_edition`, each = gather inputs -> one cross-family call -> write a decision row. Orchestrator is a straight-line script with `if not decision.ok: stop`. |
| Generic production loop + "discipline configs" (brief-writer, producers, tools, critic, interventions) | Configs become a DSL that must express photo, film (multi-step), sound, apparel (art plate -> mockup). Film and apparel are pipelines, not configs. Abstraction leaks immediately. | One tiny shared helper `build.refine(asset, produce, check, critique, max_rounds)` (<=80 lines) and each discipline is an ordinary function (30-80 lines) that calls it or not. Share code, not configuration. |
| Intervention table as data-driven dispatch | 8 diagnosis classes x unproven edit tools. Encoding it as a table that code interprets hides that most rows (inpaint, change model tier) are untested. | Critic returns prose + one `next_step` from a short enum {accept, deterministic_fix, regenerate_revised_brief, change_reference, escalate_ecd, stop}. A 25-line `intervene()` handles only rows that have a real tool today (finish.*, regenerate, change refs); the rest = `escalate_ecd`. |
| L0-L3 "hierarchical QC" | L0 = existing `checks.py`. L1/L2/L3 are the same critic role with different inputs (single image, contact sheet, storyboard). Not three systems. | One `critique.review(subject_files, level, context)`; level only selects which guidance paragraph and whether a contact sheet (`tools/grid`) is built. |
| Per-department budget percentages | Sub-caps before any measured acceptance rate = fiction; guard already does worst-case reservation per stage. Extra caps create stalls mid-edition. | Keep stage cap. Add an *informational* `planner` dry-run and a `llm.tag` per asset so spend is reportable by discipline. Hard sub-caps only after one validation run produces real numbers. |
| `versions.jsonl` per asset + manifest v2 + dependency graph + approvals binding + jobs, as separate pieces | These are one data structure (see section 3). | One store module. |
| Mock provider + failure injection (step 11) | `WONDER_MOCK=1` already exists in llm.py; `edition.run_mock` already builds an end-to-end mock. | Extend mock: `llm.image` mock already writes a gray PNG; add env `WONDER_FAIL=rate` raising in `_post` (10 lines) and test resume. |
| Reviewpack v2, HQ v2 | reviewpack.py is 455 lines and works on edition.json; hq.py already hashes manifest and keeps append-only decisions. | Keep `edition.json` as a *derived view* generated from the store by `assemble.py`; reviewpack/hq/viewer/publish keep reading it unchanged. Only change hq: `target` may be `asset@version` (already free text). |
| Periodic "lessons digest" agent, monthly probe, cross-edition diversity penalty, engagement guardrails | Premature: no edition shipped, no performance data. performance.py already separates predictions from observations. | Defer all. Learning = decisions.jsonl + ledger + one `lessons.md` that the owner and Claude Code append to. |
| "Protect the unconventional" wildcard slot, audit sample, embedding novelty as a held-slot | Policy, not engineering; fine, but implement as ONE field `wildcard: true` in a decision row, not a mechanism. | Field on the decision row; ECD prompt reads it. |
| Embedding-based variety "coverage check" | `checks.dhash` + `diverse_top` already exist. Hosted-embedding behaviour on style is unverified (proposal admits). | Variety plan lives in the shot list as tags (tradition, scale, subject, medium); a 15-line counter flags >N per tag. |

## 2. Missing, against the 24 capabilities

Covered adequately by the proposal: research, origination, selection, art direction (as prompts), criticism, learning (as ledgers).
Thin or missing:
- **Executive creative direction**: the ECD is defined by outputs, not by *what it sees*. It must see actual pieces (contact sheets), the brand/taste pack AND the rejected alternatives. Also missing: ECD is producer-family risk (see risk 5).
- **World-building continuity**: nothing keeps characters/places/objects consistent across 12+ images and film. Missing: a per-edition **continuity pack** (canonical reference images for recurring subjects, chosen by ECD, passed as `refs` to every later generation) and a drift check.
- **Photography/illustration/cinematography**: capability is "approach card -> prompt". Missing: shot-grammar knowledge (lens, light, blocking, shot-reverse, continuity of screen direction) as knowledge files per discipline, and a per-clip storyboard-to-motion spec. Mostly knowledge authoring, not code.
- **Text-in-image detection**: proposal says "OCR-less heuristics"; that cannot detect garbled lettering. Use the cheap vision model with one narrow question ("any legible or pseudo-text? where?") as a QC step, plus the planted-defect test in judgment.py.
- **Sound**: no source of licensed/original audio is chosen; `media.mix` exists but nothing produces sound. Needs a capability probe (model or royalty-free library), rights status per file.
- **Rights/provenance** per asset: CLAUDE.md demands experimental vs cleared. The proposal has no field. Put `rights` and `provenance` (model, params, ref ids) on every version record.
- **QC of assembled outputs**: feed-size thumbnail legibility, grid reading order, Barrier no-cut check exist as tools (`check_no_cut`, `grid`); proposal doesn't wire them into assembly as blocking checks.
- **Fashion/product viz**: composite.py is quad-warp onto a garment photo; no verified garment templates exist (supplier unknown). Missing honest state: "mockup = illustrative until template confirmed" flag in the record.
- **Refinement**: no *scoped* regeneration semantic (what exactly is re-run and what is kept) - see section 3.
- **Owner review of media**: viewer must play video/audio and compare versions side by side (v1 vs v2). Small viewer task, easy to forget.
- **Commercial prep**: price/economics per product exist only as numbers in the mock; supplier facts "needs confirmation" must be a first-class value, not a missing key.
- **Publication**: publish.py exists; missing alt text / caption per asset and post-level schema (what slot, which asset version) in the store.
- **Cost attribution by asset**: llm ledger rows carry edition+discipline only; no asset id -> cannot answer "cost per accepted asset". Fix with one contextvar.
- **Idempotent resume / crash safety** of the *creative* pipeline (llm guard is crash-safe; stage3 uses ad hoc `jload/jsave`). Needs the store.
- **Failure handling of providers**: content-moderation refusals, truncation (`Truncated` exists), image model returns text. Needs an `outcome` field and "retry same input once, then mark failed", never infinite.

## 3. Minimal data model (one idea: a make-style build graph on files)

Principle: an **asset** is a named slot with declared **parents**; a **version** is an immutable result stamped with the exact parent versions and brief hash it was built from. Staleness = stamp mismatch. No job table, no scheduler, no DB.

```
editions/<id>/
  store/<asset_id>/asset.json      {id, kind, discipline, parents:[asset_id], brief:{...}, current:"v3"|null, status}
  store/<asset_id>/v001.json       {v, file, built_from:{brief_hash, parents:{pid:"vN"}, refs:[ids], model, params, seed},
                                    cost, rights, provenance, qc:{...}, critique:"prose", outcome:"ok|failed|refused", ts}
  store/<asset_id>/v001.png        (or .mp4/.wav/.svg)
  decisions.jsonl                  {ts, actor:"ecd|critic|owner", target:"asset@vN"|"asset", verdict, reason, wildcard?, manifest}
  edition.json                     DERIVED by assemble.py (viewer, reviewpack, publish read this unchanged)
```
Parent examples: `hat_mockup_1 <- hat_plate <- hat_brief(garment)`; `grid <- {photo_*, barrier_panel_*, mockup_*}`; `reviewpack` is not an asset (always rebuilt). Edition constants (palette, type pairing, continuity pack) = asset `identity`; make it a **soft** parent (changing it flags dependents "review", not auto-stale) to avoid a rebuild-everything explosion.

Key functions (`wonder/store.py`):
```python
def asset(ed, id, kind, brief, parents=(), discipline=None) -> dict     # create or update brief (changing brief changes brief_hash)
def versions(ed, id) -> list[dict]; def current(ed, id) -> dict | None
def commit(ed, id, file, built_from, cost, **meta) -> str              # new immutable vN; does NOT change current
def choose(ed, id, v, by, reason)                                       # sets current + writes a decision row
def is_stale(ed, id) -> bool                                            # any parent's current != built_from.parents, or brief_hash differs
def downstream(ed, id) -> list[str]                                     # reverse parents scan (a few hundred assets: a loop is fine)
def stale(ed) -> list[str]                                              # topo order for rebuild
def trace(ed, id) -> dict                                               # full lineage: brief, refs, models, costs, decisions, ancestors
def decide(ed, target, actor, verdict, reason, **kw)                    # appends decision (hq.decide delegates)
```
Orchestration (`wonder/build.py`):
```python
def make(ed, id, producer, check=None, critic=None, max_rounds=2, budget_usd=None) -> str   # skip if not stale and current ok (RESUME = rerun the script)
def refine(ed, id, note, scope="asset|downstream") -> list[str]         # appends owner note to brief (new brief_hash), rebuilds asset then only stale descendants; siblings untouched
def regen_only(ed, ids)                                                 # selective regeneration: marks given assets as forced-stale
```
Behaviours this gives for free: **resume** (rerun; unchanged assets are skipped, cost 0), **targeted refinement** ("make the hat navy" = edit `hat_brief`, rebuild hat plate, mockups, hat pack section, grid if it includes a hat mockup), **selective regeneration**, **approval binding** (decision target `asset@vN`; if current != vN approval displays stale; manifest hash stays as a coarse check), **traceability** (`trace`), **cost per accepted asset** (ledger row tagged `asset` via `llm.tag` contextvar, joined in a report).
Job = a call, with a lockfile `store/<id>/.lock` to avoid concurrent double-spend. Nothing else.

## 4. Module list and budgets (new code ~1,500-1,900 lines incl. discipline functions; the proposal implies several thousand)

New:
- `store.py` 200 | `build.py` 150 (make/refine/intervene) | `critique.py` 150 (review levels, diagnosis enum, text-in-image probe, contact sheet) | `ecd.py` 150 | `origination.py` 150 (extracted from stage3/run.py: seeds, premises, editor, tournament) | `worlds.py` 120 (bible, continuity pack, art-direction interpretations, mood frames) | `assemble.py` 150 (store -> edition.json, blocking checks, schedule) | `memory` functions inside `taste.py` +60 | `qc.py` 80 (extend checks: text probe wrapper, safe zones, loudness via media.probe, thumbnail legibility) | `disc/` photo 70, illustration 70, apparel 100, product 60, barrier 40 (wraps existing tools), film 120, sound 70, writing 70, pubdesign 70 (rhythm/variety counter) | `tests/` ~400 (store resume/stale/refine, mock end-to-end, failure injection).
Reuse UNCHANGED: `llm.py` (except +8 lines asset tag contextvar), `prices.py`, `models.py`, `agents.py`, `judgment.py`, `studio.py`, `checks.py`, `tools/*` (all), `embeddings.py`, `refindex.py`, `refdownload.py`, `seeds.py`, `research.py`, `performance.py`, `publish.py`, `commerce.py`, `storefront.py`, `planner.py`, `collection.py`, `server.py`, `import_marks.py`, `bench.py` (as a tool).
Small edits: `crew.py` (+`model_for`, tier/alts rows in crew.json), `hq.py` (target may be `asset@vN`; refinement rows consumed by `build.refine`; staleness uses store), `reviewpack.py` (add video/audio playback + version compare; no restructure), `edition.py` (run_mock builds through store; keep as the mock end-to-end test), `taste.py` (+retrieve).
Retire: `stage3/run.py` as an engine path (keep as historical script; extract functions into origination/worlds).
Role files to add (knowledge, not code, the real work): ecd, photographer/cinematographer approach card, illustrator brief, fashion critic, fixer (diagnosis), sound designer, copy editor, publication designer.

## 5. Five riskiest design decisions

1. **Automated critic -> diagnosis -> intervention loops.** Critics are unmeasured (proposal admits), cannot reliably localize defects, and the edit/inpaint tools are unproven. A loop that spends on its own diagnosis converts critic noise into money and weak-concept "rescue" (explicitly banned). Mitigation: default max 1 automatic round; only mechanical/finish fixes are auto; everything else goes to ECD/owner; run `golden_agreement` and `planted_defects` BEFORE letting any critic gate spend.
2. **Building the whole engine against a mock before capabilities are proven.** Image-edit, image-to-video, sound generation and garment mockup realism are the apparel/film pillars and all untested; a green mocked end-to-end test creates false confidence. Order of work: tiny cost-capped capability probes (owner-authorised) first, loops second. Anything unproven is documented "needs real inference".
3. **Dependency graph granularity and invalidation.** Declared parents can be wrong (silent under-invalidation: owner approves a stale hat) or too coarse (identity change invalidates 60 assets and burns the budget). Mitigations: parents declared in code only, never inferred; soft vs hard edges; `refine` prints the rebuild plan with estimated cost and requires a yes (or a `--max-usd`) before spending; never auto-rebuild on brand-constant changes.
4. **ECD/critic independence and a self-grading loop.** Proposal says critics are different-family, but the ECD both commissions work and judges the set it commissioned, and the learning loop lets agents edit the visual vocabulary that guides future agents (drift/homogenisation, hive-mind). Mitigation: ECD call picked with `pick_judge(producers)`; owner sees the audit sample of rejected options at G2; vocabulary changes are diffs the owner approves; retain the code-drawn seed diversity.
5. **Scope creep through "disciplines as config" and the 16-step build sequence.** It is a framework by another name (violates KISS), with 12 steps before any real asset exists, and Claude Code authoring discipline "approach cards" risks originating creative content. Mitigation: build store+build+assemble first (about 500 lines), then ONE vertical slice (one still, one garment art plate+mockup, one 6-second clip) end-to-end through the same store, and add disciplines only when a real asset needs them. Role/knowledge text stays minimal and is improved from recorded failures.

Additional smaller risks: hosted embedding behaviour on style unverified; `ledger.jsonl` becomes the cost source of truth for per-asset attribution (needs the tag); OpenRouter model ids in crew/judgment are hard-coded and will rot (registry-by-edit is fine, but `FAMILIES` in studio.py duplicates `models.TEXT`).

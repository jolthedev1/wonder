# Wonder: master development roadmap

*Updated 2026-12-10 (overnight session 1). One file, kept short and true. Claude Code builds Wonder; Wonder's agents do the creative work.*

**Immediate objective:** one extraordinary, complete, original edition. **Ultimate:** an autonomous editorial + apparel business the owner operates by reviewing packs, approving products and linking them. Four pillars share one edition manifest: (1) creative production, (2) Wonder HQ, (3) publication engine, (4) Shopify commerce.





# NOTION AS INSTITUTIONAL GUIDANCE (2026-12-12, owner direction)
- Snapshot of the owner's audited Notion workspace (13 pages, revision ab50d2a5afc8) in `knowledge/notion/`, captured read-only from the owner's signed-in browser; `wonder/notion.py` writes it atomically with page ids, edit times, content hashes, revision and the homepage routing table. Automatic refresh needs the owner's read-only Notion integration token (`sync`).
- Director: Notion homepage in its system prompt; `task_declare` returns the pages routed for the task (from Notion's own routing table); reads are recorded per session and per edition (Review Pack shows revision + pages read); finish refuses if routed pages were not read.
- Modes and contracts (page 05/09) in `wonder/contracts.py`; proposals now carry preliminary apparel, Barrier and a production estimate; manufacturing preflight blocks production, not proposals; single-asset editions (`stage: asset`) skip edition gates.
- Edition Register (`knowledge/register.json`): Notion's seed history linked to the actual files (3 approved references, 13 explorations); operator editions updated by code on build/selection; director adds creative records (`register_update`) and lessons (`lesson_record`); `python -m wonder.register patch` -> Markdown patch for Notion. Fixture runs write to state/ copies only.
- Toolkit registry generated from code/tests/ledger (`knowledge/operator/toolkit.md`); every tool fixture-tested; paid tools show "not yet live-verified" until a real call is on record (ledger rows now carry the tool name).
- `inspect` shows films as frames across their length plus measured loudness; any tool exception is reported to the director instead of ending the session.
- Owner actions: read-only Notion integration token for automatic sync; decide whether register/lesson patches go into Notion by hand or via a write-enabled integration; paid pilot authorisation.

# OPERATOR PLATFORM (2026-12-12, owner direction: "Claude Code builds Wonder. OpenRouter-powered frontier intelligence operates Wonder.")
Branch `operator-platform`. No spend; validated end to end with the labelled fixture director (`wonder/fixtures_operator.py`).
- `wonder/operate.py`: one director model (settings.json) in a plain tool-calling loop over OpenRouter chat completions; sessions persisted after every step (`sessions/<id>/`), cancel flag, resume (including crash between step and tools), owner questions (`ask_owner`), session cap + stage cap, OpenRouter server tools (web search/fetch/datetime) passed through.
- `wonder/toolkit.py`: 31 callable tools over existing modules (knowledge, references, history, inspect, image generate/edit/finish, versions, place/present, Barrier, profile render, independent critique, garments search/check, artwork prep, exact typography, products + mockups, film, sound, mix, validate, build, spend, analytics). Safeguards in code: path sandbox, no secrets, lettering by code, supplier facts from catalogue, critic family rule, no approve/publish/order tools.
- `wonder/manifest.py`: edition.json derived from draft + store; validation (critique on record, Barrier, captions, supplier checks, manufacturing preflight). Review Pack, storefront preview, schedule, manufacturing packages reuse existing code unchanged.
- `wonder/notion.py`: read-only Notion mirror to `knowledge/notion/` (needs owner: read-only integration, NOTION_TOKEN, `notion_read` authorisation).
- HQ: Studio panel (instruction, session cap, live progress with images, reply, cancel, resume, follow-up), "Select for production" on proposals.
- Agent SDK decision: OpenRouter's Python Agent SDK (`openrouter-agent-sdk`, `callModel` with stop conditions and hooks) was assessed; not adopted yet because Wonder needs a per-step spend reservation, persistence after every step and cross-process resume, which our 150-line loop gives directly with no new dependency. Server tools ARE used. Revisit if the SDK gains durable session state.
- Next: owner connects Notion + tops up OpenRouter; paid pilot (owner-authorised cap) of "Create three extraordinary new edition proposals"; then retire the old orchestration with approval.

# COMPLETE PRODUCTION ENGINE (2026-12-11): proposal v2 awaiting owner approval
See `knowledge/proposal-engine.md` and `share/wonder-engine-proposal.pdf`; critiques in knowledge/research/critique-engine-*.md. Build order: store/build/assemble + guard fixes -> mocked vertical slice (still, garment plate+mockup, 6 s clip) -> critique/ECD/origination -> variety sampler, range grid, finishing recipes, quantiser -> disciplines -> Review Pack v2 + HQ closure-hash approvals -> publish/Shopify hardening -> failure-injection tests -> docs of implemented vs validated vs needs real inference -> propose itemised validation run. No spend.

# OWNER DECISIONS 2026-12-11
- No local ML; hosted embeddings (cache in `wonder/embeddings.py`, `llm.embed_images`; request shape unverified until an authorised spike); serverless GPU only if needed and authorised.
- Reference library: 250 open thumbnails downloaded (see knowledge/references/open/README.md). Gap: contemporary imagery.
- Economics: target <$10 per produced edition (lean $5.7 / target $9.7 / generous $31, estimates; research/production-economics.md). Needs measured acceptance rates; cheapest experiments about $2.5 (not authorised).
- Platform continues (not frozen): Review Pack Playfair titles, crash-safe/late-safe publisher done; next no-spend items: HQ approval-to-schedule flow, Shopify/Apliiq checklist, cross-edition product ledger.

# FIRST-PRINCIPLES ENGINE (2026-12-11): see `knowledge/architecture.md` (v2)
Selection engine with a taste model: generate wide and cheap, select by validated cross-family judgment (pairwise, both orders, golden anchors), develop narrow, produce only winners, learn from outcomes. Built (no spend): hard worst-case spend guard + preflight + planner, `judgment.py`, `studio.py`, `performance.py`, `refindex.py` (57 Cleveland CC0 metadata entries; Met API refused from here). Critique and research in `knowledge/research/` (architecture-critique, creative-ai-and-judgment, performance-and-fashion-intelligence). Platform code (commerce/publish/storefront) frozen until an edition is approved. All stages are closed at their spent amounts; the next paid stage needs a new authorisation sized by `wonder/planner.py`.
**Next experiments (cheap, pre-stated pass/fail):** E1 critic vs owner labels on existing artifacts (>=70% agreement, critics agreeing with the owner more than with each other); E5 blind reader vs Stage 2 images the owner could not read; E3 text-tournament rank vs owner image rank; E4 cheap vs final-tier renders with sketch-conditioned escalation. Owner permissions pending: install torch + ~2 GB for embedding spike; download ~300 CC0 thumbnails (~20-50 MB) for the reference library; set a spend limit on the OpenRouter key.

# CAPABILITY ROADMAP (owner direction 2026-12-10: specialise first, integrate later)
**Philosophy.** Simple architecture, extraordinary creative intelligence. Each discipline is a role prompt + knowledge + references + model choice + tools + a specialist critic + owner calibration + cost tracking. Prove each capability alone with a focused, cheap benchmark; the owner gives focused feedback; only then integrate into a full edition. Fixture-based tests are labelled as fixtures, never as autonomous origination. No paid run without an owner-authorised stage and cap. Detail and costs: `share/` report and `knowledge/research/*`.

| # | Workstream | Status now | Validation (benchmark, owner sees) | Est. cost | No-spend work |
|---|---|---|---|---|---|
| 1 | Creative ideation | Benchmark RAN (partial: 18 of 40 cells, $0.885 of $0.80 cap, overshoot disclosed); 54 anonymous premises await owner marks in HQ (/ideas.html) | owner marks, then reveal | top-up needs new authorisation | lens/seed decks |
| 2 | Editorial world-building | Roles + 12-beat bibles proven in Stage 3 | develop only owner-approved premises | ~$0.2 per world | depth gate |
| 3 | Art direction | Role exists; 48-file style library written (`knowledge/style_library/`) | same premise, 3 interpretations, shown as images | ~$0.5 | deepen thin style files |
| 4 | Photography | Stage 3 photos clean but "AI look"; finishing not built | 4 briefs x 5 models x 2 direction styles, raw vs finished | $1.5-4 (cap ~$3) | finishing module, contact sheets, owner labels on existing photos |
| 5 | Illustration | Barrier thumbnails promising; no tests | 6-8 identical briefs across Recraft/Riverflow/MAI/NB3/GPT/FLUX | ~$2 | separations pipeline |
| 6 | Graphic design / typography | Deterministic tools exist | font specimen method, text-on-texture compositing | free | specimen sheets |
| 7 | Fashion / apparel | Repeats caps, back-print tees, W crewnecks | text-only garment-first dry run, then art plates | ~$1.0 total | closed garment menu, cross-edition product ledger |
| 8 | Product visualization | Perspective-warp compositor; honest labels | flat lays by code | free | |
| 9 | Chapter Barrier | Three-panel slice tools proven; art unvalidated | complete poster compositions | ~$0.4 | |
| 10 | Cinematography | Not started | 6 clips + one 8-10 s | $5-12 (first cap ~$6) | |
| 11 | Sound | Not started | finished audiovisual clips | ~$0.5 + mixing free | FFmpeg cue-list mixer |
| 12 | Editorial writing | Not started | captions/features in house voice | ~$0.2 | |
| 13 | Publication design / sequencing | Grid + schedule tools exist | sequencing review in HQ | free | |
| 14 | Edition integration | Funnel + Review Pack exist | only after 1-9 are earned | ~$3+ | |

**Order (owner's):** 1 ideation methods and models -> 2 text-first ideation benchmark -> 3 style library + 4 art-direction and photography benchmarks -> 5 apparel and graphic design -> 6 remaining disciplines -> 7 integration. Independent no-spend engineering runs in parallel. Specialist critics (photography, fashion, editorial, creative direction) are single cross-family calls with a short discipline brief, calibrated by owner-labelled examples, prose only, allowed to praise and to reject.

**Open owner decisions:** authorise `ideation` stage and cap; mark existing Stage 3 photos approved/rejected (builds the photography golden set); wordmark; fonts. Folio and Manyworlds folders were not found under ~/Desktop: give a path if research there is wanted.

Status legend: **Impl** implemented · **Tested** locally tested · **Proven** proven with real model calls · **Validated** owner-validated creatively · **Live** live-integration validated · **Deferred**

## Spend ledger (owner-authorised caps only)
Stage 1: $3.33 of $5.00 (closed; remainder NOT authorised). Stage 2: $1.32 of $1.50 (closed; owner holds further spend until authorised). No other paid work authorised. `ledger.jsonl` is the source of truth.

## Status by area
| Area | Impl | Validation / evidence | Remaining | Depends on |
|---|---|---|---|---|
| Model gateway, spend cap, ledger (`llm.py`) | Impl, Tested | Proven (2 stages, ~90 calls). Cap held. | Together AI route, video/audio endpoints; review findings | owner caps |
| Creative org: director, art director, critic roles + references (`knowledge/`, `taste.py`, `agents.py`) | Impl | **Proven (Stage 2)**: broad, on-brand seeds; critics reject nothing outright yet | Calibrate critics against owner judgments; portfolio-aware product design; logic pre-check for hero prompts | owner feedback on Stage 2 |
| Concept funnel v1 (`stage2/run.py`) | Impl | Proven but **owner-rejected creatively**: seed/hero-centric, contrived, critics too keen | Superseded by v2 | n/a |
| Editorial-world funnel v2 (`stage3/run.py`, roles director/editor/critic) | Impl, Tested (gate, renderer); **not run, not authorised** | Worlds with 12 beats, depth gate, text editor, blind hero read, one critic; world pack renderer | Owner authorises stage (proposed $0.90 cap); calibrate on owner reaction | owner |
| Creative intelligence / taste memory | Impl | Feedback stored in `taste/feedback.jsonl`; refs distinguished by polarity | Separate stores for brand refs, taste, critic, consumer; embedding novelty (Marqo-FashionSigLIP) | owner feedback |
| Brand kit (`brand/`) | Impl | Wordmark traced from approved ref: **PROVISIONAL, awaiting owner approval**. 4 OFL fonts downloaded, licences kept | Owner approval; choose title/body fonts; SVGO tidy; embroidery-size confirmation | owner |
| Deterministic finishing (`tools/brand.py`, `barrier.py`, `grid.py`, `composite.py`, `vectorize.py`, `artwork.py`) | Impl, Tested | Fixture-tested; barrier masthead/cut-line safety checked visually | Real garment blank photos + placement presets; typeset-text-into-artwork tool; approved font | fonts, blanks |
| Apparel design & artwork | Partial | Stage 2 showed cheap models garble lettering in mockups and homogenise products | Text-free isolated artwork, then code composite; per-product SVG/PNG/300dpi exports | Stage 3 test |
| Photography / illustration | Partial | Stage 2 heroes strong in look, weak in logic (hands, pouring) | Escalate chosen concept to a stronger model; logic checklist | Stage 3 |
| Motion / sound | Not started | Research only (registry): Together Wan 2.7 ~$0.02/s; HyperFrames for titles | Stage 4 film test; sound mix; rights review | caps |
| Review Pack (`reviewpack.py`, `knowledge/review_pack_schema.md`) | Impl, Tested | One manifest -> HTML + PDF + ZIPs + file manifest; fixture and Stage 2 pack generated | Real product/media sections need real artifacts; mobile storefront previews | first full edition |
| Wonder HQ (`server.py`, `viewer/`) | Impl (viewer + feedback in pack) | Local only | Approvals, versioning, refinement requests that trigger agents, product linking UI, schedule view | Review Pack |
| Apliiq integration | Research done (`apliiq-integration.md`) | REST API exists (HMAC), no sandbox; Shopify link = Apliiq SKU on variant (inferred) | Owner: Apliiq account, custom store, API key, ask support about linking/pricing. Then read-only catalog client | owner |
| Shopify integration | Research + link parser (`commerce.py`) | Dev Dashboard app + client credentials from a local script; productUpdate not productSet | Owner creates app; local read-only client; data contract mapping | owner |
| Storefront | Research only | Horizon recommended, Dawn fallback | Local prototype from real artifacts after first edition | first edition |
| Publication automation (`publish.py`) | Impl, Tested | Dry-run rules proven: ordered, halt-on-failure, idempotent, pause | Official Instagram publisher; public media hosting; token refresh; account setup (owner) | owner, hosting |
| Instagram facts (`instagram-publishing.md`) | Research | Grid tile now 3:4 (vendor sources); API images 4:5 to 1.91:1; no native scheduling; no idempotency key; no grid pinning | Verify 3:4 upload acceptance in dev mode | owner account |
| Economics | Partial | Verified creative costs per discipline in every pack | Supplier cost/price data (needs Apliiq) | Apliiq data |
| Rights | Partial | `model-terms.md`: nothing cleared; new registry notes licences | Owner decisions before commercial use | owner |
| Security | Partial | Keys only in `.env`; ledger excludes headers; independent review launched | Apply review findings; hosting-time hardening | review |
| Learning loops (taste vs critics vs consumer) | Concept | `lessons.md` records failures | Consumer signals need a live store | launch |

## Resource registry
`knowledge/research/resource-registry.md` (adopted / hosted-route / candidate / deferred / rejected). Headlines: adopt VTracer, resvg, FontTools, FFmpeg, PySceneDetect, Playwright, Marqo-FashionSigLIP (novelty), Met Open Access (CC0); hosted-route for image/video models; HyperFrames over Remotion (Remotion needs a paid company licence); reject non-commercial try-on and audio models; Ink/Stitch only as an external tool.

## Phases
1 Evaluation (mostly done) · 2 Creative foundation (**now**) · 3 One complete edition · 4 HQ edition experience · 5 Shopify · 6 Publication automation · 7 Integrated rehearsal · 8 Launch readiness · 9 Continuous improvement. Parallel work allowed; no commercial build ahead of creative quality.

## Owner actions pending
1. Judge the six Stage 2 pitches (what excites you, what doesn't): becomes calibration evidence.
2. Approve or redirect the provisional wordmark; choose fonts from the specimen.
3. Authorise the next paid stage and cap (recommendation in the morning handoff).
4. Later: Apliiq account + API key, Shopify Dev Dashboard app, Instagram professional account and app (see research files). None started.

## Known limitations
Critics untested against owner taste; cheap image models mishandle logic and lettering; compositing proven only on fixtures; supplier colours/prints/prices unverified; commercial rights uncleared; no film or sound yet; Instagram 3:4 upload acceptance unverified.

## Near-term priorities
1. Owner authorises Stage 3 editorial-world funnel (~$0.60, cap $0.90). 2. Only then full production of one approved world (text-free artwork, composite, stronger image model, deterministic Barrier). 3. Apply security review. 4. Real blank photos + placement presets. 5. Film/sound test design.


## Update 2026-12-10 (post Stage 2 feedback; no spend)
- Owner rejected all six Stage 2 proposals; recorded in taste/lessons. Stage 3 NOT authorised; `stage3/run.py` rebuilt as a two-part funnel (3a text-only ~$0.40, 3b visuals ~$0.45), exits unless authorised.
- Built (free): crew registry + roles (researcher, world_builder, apparel_director, blind_reader, comprehension_grader), seed deck (`seeds.py`), research grounding (`research.py`), image checks (`checks.py`), apparel diversity check (`collection.py`), process doc (`knowledge/process.md`).
- Research written: creative-, apparel-, critique-methodology.md (claims tagged V/S/M; verify before quoting).
- HQ: home page, decisions/refinements/links API, approve/reject/change bars in Review Pack. Storefront static preview + dry Shopify payloads (`storefront.py`).
- Open: critic golden-set calibration (~$0.3, needs authorisation); inspect rendered PDF pages; HQ refinements not yet consumed by agents; Apliiq/Shopify/Instagram unchanged (owner actions needed).

## Stage 3 (authorised $0.90 by owner; spent $0.805)
Ran 3a+3b in one go: 45 premises from 3 families, editor picked 3 (Top Floor, The Small Captains, The Ice Road Caravan), research packs, 12-beat storyboards, 4-5 apparel directions each, hero + 2 scenes + Barrier thumbnails. Independent taste critic NOT run (worst-case estimate $0.20 > $0.095 left; guard refused, not bypassed). Gates softened per owner: only comprehension "none" is cut; no forced critic quota. Pack: editions/stage3-worlds/review-pack.html/.pdf. Notes: premise pool clustered into ~9 templates (seed tuples are reused 5x each: fix by one premise per tuple per family); no apparel mockups yet; no stage budget left.


## ENGINE BUILD COMPLETE (no-spend implementation), 2026-12-11
Spend: nothing since the owner's hold; lifetime ≈ $6.34; every stage closed; `.env` cap 0. 57 tests pass (mock mode through the same guard logic).

### Implemented capabilities
- One institution: `wonder/engine.py` (resumable, locked, stops at the owner's proposal choice and refuses to start production without an explicit pick), `origination.py` (5 methods × 4 model families), `ecd.py` (gates 0/1/2/4 with steelmanned scroll-past case; allowance by potential), `worlds.py` (research pack, bible, 3 identities, plan), `disciplines.py` (photo/illustration/graphic, apparel plate, flat-lay mockup, film technique ladder, procedural sound), `build.py` (draw → QC → blind read → idea verdict → bounded interventions → holistic compare), `critique.py`, `store.py` (versioned build graph, closure-hash approvals), `assemble.py` (manifest derived from the store), `hq.py` + `server.py` (approve/revoke, change plan → confirm → rebuild only stale descendants, proposal pick), `router.py`, `learn.py`, `variety.py`, `rangegrid.py`, `ledger.py` (all advisory).
- Safety: worst-case reservation guard, hard edition budget (`Budget`, default $12) → `incomplete`/`held`/`NEEDS DECISIONS`, never silently accepted; mock/real isolation; unwired video/audio gateways cost nothing.
### Technically validated (mock mode only)
- Full edition end to end on fixtures; resume spends nothing again; tiny budget → INCOMPLETE; provider outage injection; corrupt state fails loud; reject-all stops; approvals die on brief change; owner change request rebuilds only stale descendants; mode isolation; independent technical review (15 findings, all material ones fixed and regression-tested).
### Creatively validated
- NOTHING. Fixtures are labelled placeholders. Independent creative review (12 findings) led to prompt rewrites (art director point-of-view brief, positive origination test, delight/friend-sentence critics, devil's-advocate gates, film honesty). Still open from that review: cast/place bible as rolling reference images; medium-honouring post-steps (woodcut/riso/engraving); type-led garment layout tool; on-body hero mockup; vocabulary of named practitioners; separate-family judges per gate; film remains a bonus until a video model is verified.
### Remaining assumptions and external dependencies
- Every model/route in `routing.json` is a hypothesis; real image-edit/regional-edit, video (async job shape, reference support) and hosted embeddings request shapes are unverified; prices may have moved; provider reasoning-token overrun is not bounded by max_tokens.
- Critics are advisory until calibrated on owner-labelled examples; critic-vs-owner agreement unmeasured.
- Apliiq blanks, colours, print areas, minimum resolution, prices: needs confirmation (owner). Generated art is experimental, not commercially cleared. Wordmark provisional.
- Hard stop beyond our guard: owner may set a credit limit on the OpenRouter key.
- $12 is the engine-enforced edition cap; $17-19 is the unconstrained worst case if every bound were hit (not reachable under the cap).


## PLATFORM READINESS AUDIT, 2026-12-11 (no spend)
See `knowledge/readiness-audit.md` (matrix, remaining development, owner asks). Built this round: `integrations.py` (authorised external gateway), `apliiq.py`, `garments.py`, `pricing.py`, `mfg.py`, `shopify.py`, `meta.py`, `publication.py`, `doctor.py`, `tools/typeset.py`, four new finishing recipes, bible/typeplate/on-body crafts, real video adapter, natural-language change proposals. 62 tests pass. Mock ledger isolated per test (it had been shared and committed).


## VALIDATION STAGE (owner authorised $15 on 2026-12-11; constraints in the owner's message)
- Proposals phase run for real (edition-001): $1.81, 48 traced calls, ONE proposal reached the owner (P006 The Ocean Limited). P003 and P005 were sent to "revise" by the ECD and dropped by the engine: fixed (a revise verdict is now answered once by the world builder, then re-judged). Production is NOT started: it waits for the owner's pick.
- Built after authorisation (no spend): apparel planned only against the real Apliiq catalogue (engine stops PARTIAL until imported); 20-family OFL font library + menu; 220-entry influences library; UpscaleCraft (4K faithful re-render, gated); generated music gateway (Lyria) mixed into procedural sound; supplier-mockup ingestion; analytics read-back; device-sized storefront previews; full call trace (editions/<id>/trace.jsonl) + production_trace.html; real-path rehearsal with a fake provider; `python -m wonder.run`.
- Release programming (publication director + cross-family rollout critic, validated by code): carousels, reels, barrier expansion, no unconfirmed price/link/availability claims, approvals bound to bytes of every image.
- Open: video/audio/upscale request shapes are still unverified until production; Apliiq catalogue import awaits owner credentials.

## SEASON MOSAIC (2026-12-11, owner direction)
Owner on round 2: better, but not premium; prefers the penguin/polar-bear references; wants "randomisation within bounds" so the profile grid reads as a mosaic of different subjects and art styles.
Engineering diagnosis: the proposal unit was wrong (one world x 12 frames). Built `wonder/mosaic.py`: a bounded lottery (`knowledge/vocabulary/lottery.json`: subject x activity x setting x palette x style x garment; batch bounds in code), `season_editor` agent (keeps/bends/replaces each draw, writes seeds + prompts), per-edition triplet (hero drafted by two image families with a third-family pairwise judge; second picture referenced on the hero; product tile carrying the hero motif), deterministic profile-grid composites (as in reference brief_p7_10), and a cross-family `mosaic_critic` that may reject all.
CLI: `python -m wonder.run mosaic <edition> --cap 3`, then `python -m wonder.run develop <new> <mosaic edition> M2,M5` adopts the owner's picks as premises for world + art direction. Status: built and mock-tested; first real mosaic run pending.
Shared brief: `share/wonder-status-and-direction.pdf`.
First real mosaic (season-001, seed 11, 2026-12-11): season editor + M1 triplet ran (M1 bent chef -> octopus photographer, gpt-image vs nano-banana hero judged by Claude); every later call got OpenRouter HTTP 402 (account out of credit). Measured $0.29. Fixes: 402 = `llm.OutOfCredits` (unbilled, zero exposure; runs stop at once); 4xx chat/image rejections no longer count as possible spend; hero tournament and gate 4 / apparel plan now check the edition budget first (rehearsal hard-cap test had been failing since the aesthetic-repair commit). BLOCKED on the owner topping up OpenRouter credit; then re-run `python -m wonder.run mosaic season-002 --cap 3.5 --seed 11`.

## OWNER MANDATE: CURATED PUBLICATION (2026-12-11)
Owner PDF "Creative Direction and Production Mandate" + clarifications (recorded in `knowledge/owner_mandate.md`, injected into every agent's context and outranking the house look). Round-2 proposals (edition-002) and the fixed-triplet season mosaic (season-001) RETIRED by the owner. $15 validation cap unchanged; OpenRouter credit to be replenished by the owner.
Engineering diagnosis of uniformity: (1) agent-written house look made ivory card / daylight / single subject / grid rows constants; (2) the same two owner references + a "clean daylight" note conditioned every photograph; (3) every still got the ivory card at assembly; (4) the tournament judge was told to prefer clean daylight; (5) fixed triplet in the season mosaic.
Built:
- `wonder/tools/present.py`: per-piece presentation (full_bleed / thin_border / framed / typographic), optional small auto-contrast signature, thin borders; card clamps tightened. `assemble.presentation_for`: curator > art director > full bleed, no signature.
- Owner-reference conditioning is now an art-director choice per piece (`owner_refs`); STYLE_NOTE carries quality of judgment, not light/palette; tournament judged for its own medium and tradition.
- Plan schema: `purpose`, `if_removed`, `presentation`, `period`, `composition`, `texture`; 8-16 pieces, fewer strong beats a full list, no generic coverage. Typographic posts set by code (`typepost`).
- Bounded randomisation (`wonder/mosaic.py` rewritten): partial premise draws (premise form, register, sometimes period/setting/subject/activity; lottery is one origination method beside free/blend/association/lens) and art draws (medium family, tradition from `knowledge/vocabulary/traditions.json`, period, composition, texture, palette, presentation), distinct on every axis per batch.
- Proposal stage: exploratory previews (art director picks 3-6 pieces of any kind) -> blind reads -> CURATOR with authority (`wonder/curator.py`, `knowledge/roles/curator.md`: keep/replace/omit/re-present, commission, redirect art direction once, reject editions; two arrangements) -> independent PROFILE CRITIC (`profile_critic`) at phone size and full size among the owner's reference editions (`knowledge/references/editions/`, cropped by code) -> at most 2 rounds -> strongest 1-3 shown as real profile mosaics (`editions/<id>/profile/`).
- Production stage: `_curate` after department review: same authority (omit, re-present, commission replacements through the normal refine path, rewrite the plan once), Barrier kept as a row-aligned signature, profile critic compares arrangements; `publication/curation.json` feeds release programming. Three-level evaluation recorded in the gate-4 report.
- `wonder/profile.py`: true 3-column 3:4 profile renders (phone 390 px, full 1170 px, annotated).
Next: house stylist rewrites the house look under the mandate (small paid call) once credit is back; first real proposal round.

## OWNER EXPERIENCE & STOREFRONT (2026-12-12, owner workstream; no spend)
Built (details: `docs/owner-experience.md`):
- Wonder HQ rebuilt mobile first (`viewer/index.html`, `app.css`, `app.js`; plain JS, no build). Today / Studio / Editions / Shop / More. Full-screen swipe viewer, version compare slider, mosaic in a phone frame, apparel with downloads, session progress with images, reply/cancel/resume/continue, installable to the iPhone home screen. Previous HQ kept at `/studio-v1.html`.
- `wonder/hqapi.py`: what HQ shows and does, over the existing platform (no new logic). Owner feedback on a piece/product/mosaic/edition opens a targeted director session (change only what is asked, new versions beside the old, approvals preserved) and becomes an owner-decision lesson. Software feedback for Claude Code is kept apart in `SOFTWARE_FEEDBACK.md`.
- Phone access: `WONDER_HOST` + `WONDER_ACCESS_CODE` (owner code -> HttpOnly SameSite cookie; refuses to open to the network without a code); byte ranges for iPhone film playback. Tailscale proposed for away-from-home (owner approval).
- `python -m wonder.dev`: restarts on code changes; pages reload on interface changes.
- Shopify: `shopify/theme/` Online Store 2.0 theme (editorial home, edition pages via the `wonder_edition` metaobject, collection, product, archive, about, cart; per-edition colours; native cart/checkout/accounts). `wonder/shoptheme.py` renders it locally with python-liquid from the real editions (owner references as labelled samples) and emits a DRY release plan with a readiness checklist. Nothing is sent to Shopify.
Tested: `tests/test_hq_shop.py`; browser at 375x812 and 1440x900 in fixture mode.
Outstanding: see the table at the end of `docs/owner-experience.md`.

## CLOUD HOSTING (2026-12-12): prepared, not deployed (owner approval + accounts needed)
- Recommendation: Railway Hobby ($5/mo incl. $5 usage; est. total $5-12/mo for production + development). Render compared: ~$15+/mo for the same. docs/cloud.md has costs, security, setup steps, workflow, backups.
- One container per environment (Dockerfile) + one volume at /data. wonder/cloud.py: links every data path into the volume (seeded once from the image), resumes sessions after updates/crashes, backups (HQ download, `cloud pull backup`), restore, software-notes loop (`cloud pull notes`, `cloud done`).
- Sessions: new `pause` flag; on SIGTERM the server drains (sessions pause at a safe point) and the next boot resumes them; dead container's reservations released.
- Server (cloud mode): no loopback exception, Secure 60-day cookie, 16+ char code, per-address sign-in lockout, HSTS, /healthz, /api/backup, /api/notion/sync, /api/software-note/done. HQ shows environment, release, storage, backup and Notion refresh.
- One production environment (owner, 2026-12-12): Railway deploys GitHub `main`; one volume, one OpenRouter key. The Mac is development (fixtures, hot reload). Push to main only on the owner's word.
- Storefront (Shopify theme) continued: password/opening-soon page, search, Journal (blog + article), collections list, gift card, "More from this edition", product structured data, Open Graph tags, footer newsletter (Shopify customer form), policies, country/currency selector.
- NEXT (owner): private GitHub repo, Railway Hobby account, two OpenRouter keys with limits, two access codes; then Claude Code deploys development first.

## DESIGN: "the clubhouse" (2026-12-12)
- Done: research (agent design skills, Shopify practice, editorial commerce and creative-workspace references: `knowledge/design/research.md`);
  three directions rendered with real imagery and judged by an independent critic (`docs/design/screenshots/directions/`); HQ and the storefront
  rebuilt in the chosen direction; design system `docs/design/system.md`; skills `.claude/skills/wonder-design` + Anthropic `frontend-design`;
  Notion proposal `docs/design/notion-proposal.md`; screenshots at SE / iPhone 15 / Pro Max / desktop (`after/`, `qa/`).
- Next (owner feedback first): pins on images for feedback; reversible Keep/Maybe/Cut cull with swipe and K/M/X; remembered scroll position;
  native-range compare slider; Lighthouse run of the storefront once it is on Shopify; owner approval of the typefaces (brand.json still lists
  them as "to be approved").

## STUDIO FLOW AND CLEAN SLATE (2026-12-12)
- Owner: "get rid of anything placeholder or legacy". The pre-operator engine, its 9 editions and legacy HQ pages are retired (tags `orchestrated-engine-v1`, `pre-cleanup-2026-12-12`). The cloud moves retired editions to `/data/.retired/`. The register keeps their lessons.
- New `wonder/flow.py` and the HQ Studio: edition projects (direction with a mood board, then ideas, picks, a numbered grid with numbered feedback, approval, apparel counts per garment, design picks, renders, pricing, launch). Each stage is one focused director session with a deliverable contract (`contracts.py` modes edition, apparel, renders). Cost estimates come from ledger averages; spend is shown per stage. A to Z runs with owner-delegated selection, plus a schedule every N days.
- Pricing (`pricing.policy/quote`): fully burdened cost; target margin 62%, floor 50%, 10% ad pool, 4% returns, card fees; prices end in 8. All adjustable in HQ. Unknown supplier costs block the price ("needs confirmation") unless the owner enters a labelled planning figure.
- Renders: `render_make` (OpenRouter, conditioned on the mockup and plate) and RunPod GPU (`llm.gpu`, `gpu/` worker spec: Qwen-Image-Edit-2509 and FASHN VTON 1.5, both reported Apache-2.0). Needs the owner's RunPod account, keys and the price per second.
- Apliiq writes authorised by the owner for picked designs (artwork + design; never orders), through one-hour signed print-file links from the cloud HQ (`wonder/publink.py`).
- Next: the first real edition through the Studio (owner); RunPod endpoint (owner account); Apliiq decoration price sheet into pricing; the ad lab (ideas and ads per edition and SKU, single or batch).

# Wonder: master development roadmap

*Updated 2026-12-10 (overnight session 1). One file, kept short and true. Claude Code builds Wonder; Wonder's agents do the creative work.*

**Immediate objective:** one extraordinary, complete, original edition. **Ultimate:** an autonomous editorial + apparel business the owner operates by reviewing packs, approving products and linking them. Four pillars share one edition manifest: (1) creative production, (2) Wonder HQ, (3) publication engine, (4) Shopify commerce.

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

# Production economics: single-digit dollars per edition (2026-12-10)

Tags: **V** = read in our own files this session (`ledger.jsonl` measured costs, `knowledge/prices.json`, `creative-models.md`, `photography-film-sound.md`, `architecture-critique.md`). **S** = secondary snippet (none relied on). **M** = my estimate/assumption, UNMEASURED. No paid calls, no `.env`, no downloads. All acceptance rates below are **M** until the experiments in section 9 run. Arithmetic is a small script (scratchpad), reproduced by hand in the tables.

## 0. Verdict up front
- **A single-digit PRODUCED edition (approx. $5-10) is realistic. Single-digit per OWNER-ACCEPTED edition is realistic only in the lean scenario and only if owner gates are staged cheaply** (section 7). The critic's $37 central is roughly 4x too high for the model mix we can actually use; its $70-120 per accepted figure divides the full production cost by an owner-acceptance rate, which is the wrong structure (a rejection should cost $1-2, not $37).
- Three scenarios (all-in, 15% contingency, stills+Barrier+apparel+2 films+text+review): **lean about $5.7, target about $9.7, generous about $31**.
- Cost drivers (target): **stills ~29%, video ~27%, apparel ~15%, text/direction ~12%, Barrier ~8%, review ~6%**. In generous, **stills + video + apparel pro-vector = 75%**.
- The levers that matter, in order: (1) cheap draft then **image-conditioned** escalation, (2) fix one defect instead of regenerating, (3) cheapest adequate video tier with draft at 480p and a deterministic fallback, (4) finishing/mockups/type/grid in Python (zero model cost), (5) staged owner gates before expensive assets.
- Biggest uncertainty: **acceptance rates** (all M). Single digit needs stills final-attempt acceptance >= ~0.30, apparel plate >= ~0.35, video per attempt >= ~0.35 (or accept the deterministic-motion fallback).

## 1. Where the critic's $37 over-counts (first principles)
Critic table (V, architecture-critique.md sec 4): text tournament $8 central; cheap exploration $2; visual critic $2; production images $7 (48-80 images at "$0.04-0.13"); apparel $4; Barrier $1; video $8 (best-of-6); review $1; total $37.
1. **Per-image prices are inflated vs measured.** Ledger (V): muse-image $0.010 (31 calls), flux-3-1 1K high $0.015 (21 calls; 1K low $0.0075), gpt-image-2.6 medium $0.02-0.048 (avg $0.040), nano-banana-3 $0.042-0.049 (avg $0.047), krea-2-large $0.06, recraft-v4.1-vector $0.08, recraft-v4.1-pro-vector $0.30. Stage 2's 24 hero+product images cost $0.30 in total (V). The critic's $0.04-0.13 band is the NB3-to-Riverflow range; flux-3-1 at 2K is $0.03 (V, creative-models sec 2), a quarter to a half of the band's middle.
2. **"best-of-4 everywhere" is the expensive way to raise quality.** Best-of-N at final price pays the final price N times. Draft-cheap, escalate-once, fix-one-defect pays final price about 2.5 times per accepted asset and the drafts at $0.01.
3. **Judging at "$0.05 x 30 calls" and tournaments at $3-20 assume long contexts and many rounds.** Measured judge calls (V): Stage 3 blind reader $0.0097/call, comprehension grader $0.003/call; Stage 1 image critic $0.028/call (18 calls, gemini-4-neon, multi-image); Stage 3 text agents $0.03-0.12 per call. A bounded cull (section 6) costs $0.5-1.5, not $8. The critic itself flagged the long-context risk; the fix is a narrower funnel, which the v2 architecture already half-adopted.
4. **Video best-of-6 at $0.10/s x 8 s** is a cost-per-attempt of $0.8 at full tier. With a 480p draft at $0.02/s (grok-imagine-video-1.5-lite, V) the exploratory attempt costs $0.10 for 5 s, 8x cheaper.
5. **Structural error:** dividing the whole $37 by owner acceptance p treats a rejected edition as fully produced. A staged review (concept cards, draft storyboard, finals) makes rejected editions stop at the cheap gate (section 7).
6. **What the critic got right:** best-of-N with a cleanliness-biased VLM judge picks generic images; cheap-sketch rank does not predict final rank (A3, A5). My model keeps both warnings: drafts are a **brief test and layout carrier** (image-conditioned), and I carry 3-4 concepts through the draft gate, not 1.

## 2. Unit prices used (V unless marked)
| item | price | source |
|---|---|---|
| muse-image | $0.010 / image | ledger, creative-models |
| flux-3-1-image | 1K low $0.0075; 1K high $0.015; 2K high $0.03; 4K high $0.14 | ledger + creative-models |
| seedream-5-5 | $0.02 (high-res $0.035); rights unverified | creative-models |
| nano-banana-3 | $30/M out tokens; measured $0.042-0.049 at 1K | ledger |
| gpt-image-2.6 medium | measured $0.02-0.048 | ledger |
| krea-2-large | $0.06 (medium $0.03, turbo $0.015) | ledger + creative-models |
| riverflow-v2.6-pro | $0.13 / 2K $0.15 / 4K $0.17 | creative-models |
| recraft v4.1 / vector / pro-vector | $0.035 / $0.08 / $0.30 (flash $0.007 text-only) | ledger + creative-models |
| video 5 s | grok-lite 480p $0.02/s ($0.10), 720p $0.03/s ($0.15); veo-3.1-lite $0.03-0.05/s silent, $0.05-0.08 with audio; veo-fast $0.08-0.10 / $0.10-0.12 audio; gemini-omni-1.2-flash about $0.07/s 720p with audio; veo-3.1 $0.20 / $0.40 audio; runway gen-4.5 $0.12/s | creative-models |
| music | lyria-3-clip $0.04 / 30 s, lyria-3-pro $0.08 / song (preview, terms unverified) | creative-models |
| text critics | gemini-4-hydrogen $1.5/$7.5 per M (batch $0.75/$3.75); gemini-4-neon $3/$15 (batch $1.5/$7.5); gpt-6.2-sol $2/$10 (batch $1/$5); deepseek-v4.1-flash $0.045/$0.25 (batch $0.035/$0.149); fable-5.2 $8/$40 (batch $4/$20) | prices.json |
| **cache discounts** | **none in prices.json** (zero cache fields; `grep -c cache` = 0). Cannot claim any prompt-cache saving; check the live catalogue `pricing.input_cache_read` before relying on it. | V (absence) |
| **batch/flex** | `:batch` text variants are exactly 50% (gemini-4-*, gpt-6.x, fable, kimi, deepseek). No batch tier for image/video models in our catalogue. | V |

Measured per-call text costs (V, ledger): fable-5.2 chat $0.16/call (9), gemini-4-neon $0.053 (24), gpt-6.2-sol $0.0175 (44), kimi $0.033, opus-5.5 $0.05, deepseek-flash $0.0011. Stage 1 total $3.33 was dominated by 18 image-critic calls ($0.50) and director pitches ($0.63), not by images ($1.58 over about 33 calls with many models).

## 3. Per-asset-class model: attempt cost, acceptance, cost per accepted asset
"Accepted" = passes deterministic gates plus the cheap image critic, ready for the owner pack. It is NOT owner approval. Per accepted = draft share + (1/p_final) x (final attempt + judge) + P(fix) x fix.
Drafts are judged in batches of 3 images per call with gemini-4-hydrogen (about 2k tokens in per image, ~$0.002 each; M from V prices).

### 3.1 Stills (12 accepted)
| tier | draft model x n | final model | final $ | p_final (M) | expected finals | $/accepted | x12 |
|---|---|---|---|---|---|---|---|
| lean | muse $0.01 x3 | flux-3-1 2K high $0.03, image-conditioned on draft | 0.03 | 0.50 | 2.0 | ~$0.13 | **$1.6** |
| target | muse/flux-low x4 | flux 2K for scenes ($0.03), NB3 for character/edit shots ($0.047); blended $0.038; fix 40% with NB3 edit | 0.038 | 0.40 | 2.5 | ~$0.20 | **$2.4** |
| generous | flux-low x6 | riverflow-v2.6-pro 2K | 0.15 | 0.35 | 2.9 | ~$0.63 | **$7.5** |
Per-attempt costs at several tiers (single image, no judge): muse $0.010; flux 1K high $0.015; flux 2K $0.03; gpt-image medium $0.04; NB3 $0.047; krea $0.06; riverflow 2K $0.15. Acceptance is lower for cheap models when the brief is hard (anatomy, hands, multi-figure) and higher with reference conditioning (M).
Note on beats: 12 accepted need about 15 drafted beats (80% survive the draft gate; the other 20% are concept kills, not retries).

**Raising p_final (all M, to be measured):**
1. **Image-conditioned escalation**: pass the approved draft as reference to the final model (flux-3-1 takes 10 refs, NB3 14, V). Keeps the composition the reviewer saw (critique A3 fix) and removes the largest cause of retries (composition drift). Expected effect: p from about 0.25 (text-only re-prompt) to 0.4-0.55.
2. **Direction before pixels**: a short shot card (subject, lens, light, one flaw to avoid) written by the art director agent from the owner's reference IMAGES; reduces "AI look" regressions. Costs about $0.01/shot in text.
3. **Reference conditioning from the owner's references** (positive, 2-3 per call) lifts style fit; rotate references to avoid cap homogenisation.
4. **Aspect ratio control**: the ledger shows requested ratios were not honoured in Stage 3 (V photography doc: all 1296x1616). Force native aspect via params or crop in code; otherwise composition retries are wasted.
5. **Fix, don't regenerate** (section 5.3).

### 3.2 Chapter Barrier (1 accepted)
Hero plate generated, wordmark/edition number/title applied by code (V CLAUDE.md). Lean flux 2K x5 attempts at p 0.2: about $0.23 with drafts. Target NB3/riverflow 2K ($0.15) x4 at p 0.25: **$0.74**. Generous riverflow 4K ($0.17) plus pro-vector/Recraft comparison x8: **$1.1**. Low in all tiers; an 8x spend on the single most visible asset is justified.

### 3.3 Apparel: 4 products (art plate + mockup)
- Plate: Recraft v4.1 vector $0.08 (native SVG, user owns assets per model-terms.md, V creative-models) or raster plate at flux $0.03 then deterministic vectorisation if a vectoriser is available (not installed; do not install without owner OK; M).
- Mockup: **deterministic Python compositing onto supplier template photos** costs $0. Supplier colours/print areas are "needs confirmation" (CLAUDE.md), so mockups must remain flagged as indicative. Add one lifestyle edit per product ($0.047 x 1-2) only if the owner wants a worn view.
| tier | plate path | $/product | x4 |
|---|---|---|---|
| lean | muse draft x3, flux 2K x2 (p 0.5), recraft vector x1.5 | ~$0.28 (plate $0.17 + one NB3 lifestyle edit $0.047 + judge) | **$1.1** |
| target | drafts x4, Recraft v4.1 vector at p 0.45 (2.2 attempts), judge; mockup edit 1.5 x $0.047 | ~$0.32 | **$1.3** |
| generous | Recraft pro-vector $0.30 at p 0.45, more drafts, 2 lifestyle edits plus 1 hero edit | ~$1.1 | **$4.4** |
Raising plate acceptance: plates are simple graphics with a few shapes; give the model the owner's miniature/embroidery references, cap the palette (embroidery thread colours need confirmation), ask for flat colour and no lettering (lettering is code). Deterministic checks (palette count, edge contrast, no tiny detail below stitch minimum) filter for free.

### 3.4 Short films, 2 x 5-8 s with sound
Principle: **image-to-video from an already-accepted still** (the still is paid for). Cheapest adequate model chosen by a 480p draft, then one final at the approved tier.
| tier | draft | final | audio | $/film | x2 |
|---|---|---|---|---|---|
| lean | grok-lite 480p x2 = $0.20 | grok-lite 720p x1.6 (p ~0.6) 6 s = $0.29 | lyria clip $0.04 x2 per film, or deterministic mix from licensed samples ($0) | ~$0.5 | **$1.1** |
| target | grok-lite 480p x2 = $0.20 | veo-3.1-lite with audio ~$0.065/s x 6 s x 2.2 attempts (p 0.45) = $0.86 | native Veo audio included, plus code mixing | ~$1.1 | **$2.2** |
| generous | grok-lite x2 | veo-3.1-fast with audio $0.12/s x 8 s x 3.3 attempts (p 0.30) = $3.2 | lyria-3-pro, VO | ~$3.6 | **$7.2** |
Raising video acceptance: short (5 s), one subject, one camera move, still has clear depth; negative prompt for morphing; image-conditioned start frame; choose a still that animates well (cloth, water, steam, parallax) at the shot-card stage. **Deterministic fallback**: if 2 attempts fail, ship a Ken Burns/parallax render of the still in ffmpeg/Python ($0, quality moderate). Critics: only gemini-4 and muse-wonder judge video/audio (V creative-models sec 7); judge a 3-frame contact sheet first (3 images, cheap), the full clip only for the final.

### 3.5 Captions, grid, text
Captions, titles, grid/composition: Python plus 1-3 text calls ($0.05 each). Included in "text/direction".

## 4. Edition totals (worked)
| asset class | lean | target | generous |
|---|---|---|---|
| ideation + development text (concepts, bible, shot cards, captions, cull) | 0.8 | 1.2 | 4.0 |
| 12 stills (draft + final + fixes + judging) | 1.6 | 2.4 | 7.5 |
| Chapter Barrier | 0.2 | 0.7 | 1.1 |
| 4 apparel products (plates + mockups) | 1.1 | 1.3 | 4.4 |
| 2 short films with sound | 1.1 | 2.2 | 7.2 |
| end review (3-image calls, neon/opus) | 0.3 | 0.5 | 2.0 |
| subtotal | 5.1 | 8.4 | 26.2 |
| contingency (failed/lost calls charged; ledger logs failures at $0, V critique) 12/15/20% | 0.6 | 1.3 | 5.2 |
| **total per produced edition** | **~$5.7** | **~$9.7** | **~$31** |
Compare critic: $19 / $37 / $78. Generous is still well under the critic's central because pricier models were chosen only for the hero-visible assets.

**Dominance (target):** stills $2.4 (29%), video $2.2 (27%), apparel $1.3 (15%), text $1.2 (14%), Barrier $0.7 (8%), review $0.5 (6%). Per asset, one film (about $1.1) costs as much as 5 stills; one Barrier attempt at riverflow ($0.15) as much as 15 muse drafts.
Claude Code build tokens, owner time and the already-spent $3.33 are not included.

## 5. Levers investigated
1. **Economical routing (which model for which job)** (M choices; test in section 9):
   - ideation/culling text: deepseek-v4.1-flash batch ($0.035/$0.149) and gpt-6.2-sol batch; director/art director: gemini-4-hydrogen or sol, fable only for final pitch (fable $0.16/call measured);
   - drafts: muse $0.01 / flux low $0.0075; finals: flux 2K $0.03 (scenes, textures), NB3 (edits, characters, reference-heavy) $0.047; riverflow only for Barrier;
   - plates: Recraft v4.1 vector $0.08; **pro-vector only if v4.1 fails a bake-off** ($0.30 is 3.75x);
   - critic must differ in family from producer: Google producers (NB3, Veo) judged by Claude/GPT; flux/muse/Recraft outputs judged cheaply by gemini-hydrogen.
2. **Low-res exploration then targeted upscale.** Draft at 1K, finals at 2K; 4K (flux $0.14) only for the Barrier/poster print master; deterministic Lanczos upscaling to print size is free but needs the owner's print-resolution requirement (supplier fact: needs confirmation). Saves about 20-30% of still cost vs 2K everywhere.
3. **Targeted editing / selective regeneration.** NB3, gpt-image, krea k3-edit, riverflow edit ($0.02-0.07 per edit, V creative-models sec 4) can repair one defect (hand, stray limb, wrong prop) at 1x edit price instead of 1/p regeneration. Assume fix success 60% (M): fix cost $0.047 x 1.7 versus another full attempt at $0.03-0.15 with 40% odds. Gain is largest on riverflow-priced assets; negligible on muse drafts. Avoid fixing when the composition is the defect (regenerate from the draft).
4. **Reusable assets across pieces and editions.** Backgrounds (one painted environment reused behind 3 stills), textures/paper grain, type plates (code-rendered, $0), character reference sheets (one sheet conditions all 12 stills, 14 refs on NB3), a house colour grade and film grain applied in Python. Estimated saving 10-20% of stills and 30-50% of text per later edition (M); first edition pays the capital cost, which is why the single-edition target is conservative.
5. **Deterministic finishing/compositing in Python ($0):** wordmark, edition numbers, titles, captions, grid layout, mockups on supplier templates, crops, colour grade, grain, vignette, contact sheets, ffmpeg cuts, parallax/Ken Burns, audio mix. Every pixel-level job moved from a model to code removes its retry loop. Existing `wonder/tools/brand.py`, `checks.py` do part of this (V CLAUDE.md, architecture).
6. **Text-only judging first, image judging last.** Premises and shot cards are judged as text (hydrogen batch or deepseek batch, listwise 10 at a time, about $0.002-0.005 per batch); images are judged only after deterministic gates, 3 per call. 12 stills + 4 plates + Barrier ≈ 6 calls of 3 images at neon ($0.03-0.06 per call, V ledger) ≈ $0.3, or hydrogen ≈ $0.1. The critic's `$0.05 x 30 calls` ($1.5-2) drops to $0.3-0.6 once drafts are not image-judged individually. Cost of a missed defect is a late fix ($0.05), cheaper than judging every draft.
7. **Caching.** Prompt-cache discount: no cache pricing fields exist in our catalogue snapshot (V), so assume 0 saving; keep taste/reference text compact instead (a 4k-token reference preamble on 200 hydrogen calls = 0.8M tokens = $1.2, comparable to a whole film). Artefact caching in code is free: store prompt hash + seed + params + file per image (critique under-built #4), reuse accepted drafts, never re-judge unchanged files, and resume without re-calling (ledger already preserves raw replies).
8. **Batch/flex.** `:batch` is 50% off text (V). Applicable to ideation, cull, captions: saves about $0.3-0.6 per edition; real but small. Not available for images/video here, so no change to the dominant costs. Latency hours is fine for ideation, not for the interactive review step.
9. **Video economics.** Cheapest adequate: grok-lite for drafts and possibly finals in lean (V $0.02-0.03/s), veo-3.1-lite with audio for the target ($0.05-0.08/s), veo-fast/omni only in generous. 5 s clips, 1-2 attempts, a 3-frame contact-sheet check before the clip is judged in full. Audio: use the model's native audio when it exists (Veo lite) and replace or layer in Python; otherwise deterministic mix of licensed samples + a $0.04 lyria clip. Video terms for commercial use unverified (model-terms.md): treat as experimental output.

## 6. Ideation and cull, bounded (replaces the critic's $8)
Generate 300 one-line premises with deepseek-flash batch (300 x about 150 tokens out = 45k tokens = $0.007 output); cull listwise by hydrogen batch in groups of 10 (30 calls x about 2.5k in / 0.5k out = $0.06+$0.056 ≈ $0.12); pairwise on top 40 with sol (about 120 comparisons x 1.5k in, 150 out = $0.18 in + $0.18 out = $0.36); owner sees top 12 plus 4 random culled (audit sample, v2 architecture B/A2) as a one-screen card with one muse thumbnail each (16 x $0.01 = $0.16). Total about **$0.7**, not $8. Add the world bible, shot cards, captions: $0.4-0.6 with sol or hydrogen. Fable only for a final directorial pass.

## 7. Per ACCEPTED edition (staged owner gates)
Let gate 0 = concept cards (text + 1 thumbnail each), gate 1 = draft storyboard with 12 drafts + 4 plate sketches, gate 2 = finished edition. Chain cost = C0 + p0 (C1 + p1 C2); accepted probability = p0 p1 p2 (rework cost, p2 means "accepted without a re-do of finals").
| | C0 | C1 | C2 | p0 / p1 / p2 (M) | chain cost | P(accepted) | $ per accepted |
|---|---|---|---|---|---|---|---|
| lean | 0.5 | 1.0 | 4.2 | 0.5 / 0.7 / 0.8 | 2.5 | 0.28 | **~$8.8** |
| lean, pessimistic | 0.5 | 1.0 | 4.2 | 0.4 / 0.6 / 0.8 | 1.9 | 0.19 | ~$10 |
| target | 0.6 | 1.4 | 7.7 | 0.5 / 0.7 / 0.8 | 3.8 | 0.28 | **~$13.5** |
| target, pessimistic | 0.6 | 1.4 | 7.7 | 0.4 / 0.6 / 0.8 | 2.9 | 0.19 | ~$14.9 |
Versus the critic's $70-120: staged gates cut it 5-8x, because most rejections stop before finals. **Honest conclusion: lean is single-digit per accepted edition; the target scenario is single-digit per produced edition and about $13-15 per accepted one.** Raising p0/p1 is worth more than shaving model prices: each owner approval at gate 0 saves roughly $2-4 of downstream spend. This depends on gates being owner-readable cheaply (a concept card must read in under 10 s; the HQ review UI exists, V).

## 8. Minimum acceptance rates for the target budget (sensitivity, M)
Baseline target sub-total $8.4; contingency brings it to $9.7. Single digit holds if the post-contingency total < $10. Margin about $0.3, so the target is only just inside. Deltas to the subtotal:
| parameter | baseline | pessimistic | extra $ (sub) | needed minimum |
|---|---|---|---|---|
| stills p_final | 0.40 | 0.25 | +0.9 | >= 0.30 |
| apparel plate p | 0.45 | 0.30 | +0.2 | >= 0.35 |
| video p per final attempt | 0.45 | 0.30 | +0.9 | >= 0.35, else Ken Burns fallback for one film |
| Barrier p | 0.25 | 0.12 | +0.3 | any |
| all pessimistic together | | | +2.3 (about $2.6 with contingency) | total about $12.3: breaks single digit |
Lean ($5.7) survives all-pessimistic (+about $1.2 -> about $7). Therefore, if early measurements show p_final stills < 0.30 or video < 0.30, **switch to lean for video and use image-conditioned escalation harder**, rather than raising the budget.

## 9. Experiments that measure real acceptance cheaply (all need owner authorisation; OWNER HOLD in CLAUDE.md applies)
| # | measures | design | est. cost |
|---|---|---|---|
| X1 | p_final with vs without image conditioning | 12 shot cards written by the art-director agent; 4 muse drafts each ($0.48); 2 finals per card with flux 2K: text-only vs conditioned on best draft (24 x $0.03 = $0.72); gemini-hydrogen defect screen + a cross-family blind pairwise (about $0.2); owner marks accept/reject (5 min) | **~$1.5** |
| X2 | draft rank vs final rank | same set; Spearman between draft rank and final rank, with and without conditioning (critique E4) | $0 extra |
| X3 | targeted fix success | 12 images with a real defect, 1 NB3 edit each ($0.56), screen again | **~$0.7** |
| X4 | plate p | 8 plate briefs x Recraft v4.1 vector x 2 ($1.3) vs flux plate + vectorise (if tool exists) | **~$1.4** |
| X5 | video p and tier | 4 stills x grok-lite 480p ($0.4) + 4 stills x veo-lite audio 5 s ($1.6) + 2 x veo-fast ($1.2); owner marks | **~$3** |
| X6 | critic cost/recall | planted defects in 20 images; hydrogen 3-per-call vs neon; recall of defects and false-reject rate | **~$0.3** |
| X7 | text cull cost | run section 6 on 300 premises with actual tokens logged | **~$0.8** |
| X8 | batch/flex or cache | check live catalogue for image/video batch and `input_cache_read` fields (no spend; public page) | $0 |
Total about **$7-8** to turn the M acceptance rates into measured ones; X1+X3+X6 (about $2.5) are the highest value. Pre-register pass rules: stills conditioned p >= 0.40 and text-only p <= 0.30 adopts conditioning; video p < 0.30 at the lean tier adopts the fallback.

## 10. Risks and honest uncertainty
- Acceptance rates, owner gate probabilities and fix success are M. A factor-of-two error in video p moves the target total by about $1; a factor-of-two error in owner p0 moves cost per accepted by about $3.
- Rights: cheap models (muse, krea, seedream, grok, riverflow, MAI) have unverified or restrictive commercial terms (model-terms.md, V critique); a rights-cleared tier may cost more. Re-price after the owner decides on rights; flux and Recraft terms were the better-documented ones (M).
- Reasoning models charge hidden reasoning tokens; the critic's text lines (judges at $0.003-0.05/call) hold only with low effort and bounded `max_tokens` (V critique: 32% waste once).
- Provider failures are billed but logged at $0 (V critique); the 12-20% contingency is a placeholder until gateway usage logging is verified.
- Humans: owner review time is still the binding resource; cheaper pipelines do not make the owner faster.
- Not covered: Claude Code build tokens, hosting, store, ads; re-pricing every month (models and prices moved repeatedly in this catalogue).

## 11. Recommended default policy for the next paid stage (once authorised)
1. Plan with `wonder/planner.py` at lean prices; cap the stage at the lean total x 2 (about $12) until X1-X6 are measured.
2. Order of spend: text cull ($0.7), concept-card gate, drafts ($0.7), draft gate, finals with image-conditioning ($2-3), plates ($1.3), films last and only from accepted stills, Barrier last.
3. Hard kill rules: stop a class at 3x its budget share; if two consecutive finals fail the same defect, change the shot card, not the dice.
4. Record measured p_final per model and class in the performance ledger so section 3 becomes measured, and refresh this note.

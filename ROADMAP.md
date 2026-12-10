# Wonder: master development roadmap

*Updated 2026-12-10. One Markdown file; keep it short and true. Principle: Claude Code builds Wonder; Wonder's agents do the creative work.*

## The business
An autonomous editorial publication (social-first, Instagram) that also makes desirable clothes. Immediate milestone: **one extraordinary, complete, original edition** reviewed by the owner. Four pillars, one cohesive codebase, shared edition data:
1. **Creative production**: concepts, art direction, apparel, photography, illustration, Chapter Barrier, film, sound, copy, criticism.
2. **Wonder HQ**: the owner's visual operating console (review, feedback, approve, download artwork, register products).
3. **Publication engine**: sequencing, grid, schedule, official Instagram/Meta publishing, failure handling.
4. **Shopify commerce**: native storefront, private single-store app, product registration, edition pages.

## Status legend
`Impl` implemented · `Tested` locally tested · `Proven` proven with real model calls · `Validated` creatively validated by the owner · `Live` live-integration validated · `Deferred`

## Current state (spend: $3.33 of $5.00 Stage 1 cap; **all spend on hold** by owner)
| Capability | Status | Notes / known limits |
|---|---|---|
| Spend-capped model gateway + ledger (`wonder/llm.py`) | Impl, Tested, Proven | Text/vision/image via OpenRouter. Video, audio, Together AI not wired. |
| Agent runner, role prompts, brand context (`agents.py`, `knowledge/`) | Impl, Proven (Stage 1) | Recalibrated 2026-12-10; recalibration **not yet proven** with a real run. |
| Visual reference library + owner taste file | Impl | 8 positive, 5 negative refs; passed to agents as images. Untested with real calls. |
| Taste memory from viewer feedback | Impl | Stored, injected as evidence. No novelty/embedding check yet. |
| Brand kit (`brand/`): wordmark SVG/PNG, variants, kit config | Impl | **Provisional**: traced from approved reference, awaiting owner approval. Typefaces/licensing pending. |
| Deterministic finishing: wordmark, edition/title, cut-line safety (`tools/brand.py`) | Impl, Tested | Fixture-tested only. Needs licensed font. |
| Barrier slicing, post order, grid render (`tools/barrier.py`, `grid.py`) | Impl, Tested | 3:4 tile assumption to verify against current Instagram. |
| Artwork export, transparency checks, manufacturing ZIP (`tools/artwork.py`) | Impl, Tested | |
| Garment compositing preserving artwork (`tools/composite.py`) | Impl, Tested | Fixture garment only. Real blank photos, placement presets: not done. |
| Raster to vector (`tools/vectorize.py`) | Impl, Tested | Fine for flat isolated graphics; poor on photoreal embroidery renders. |
| Native vector generation (Recraft) | Deferred | Stage 1 test invalid (filename bug, fixed). Needs a clean re-test. |
| Local review viewer + feedback capture | Impl, Tested | Bake-off view. No edition-package view yet. |
| Model bake-off (5 image models, 9 disciplines) | Proven (provisional) | One disliked creative direction: rankings are provisional only. |
| Apliiq blank catalog (42 blanks) | Impl (data) | Colours, print areas, prices mostly unknown: mark "needs confirmation". |
| Commercial rights register | Partial | `knowledge/research/model-terms.md`; no model is cleared; owner decisions listed there. |
| Concept funnel (cheap ideation to visual proposals to one full production) | Not started | Proposed Stage 2 test. |
| Complete edition package | Not started | |
| Film, sound | Not started | Together Wan 2.7 and Veo/Seedance to evaluate. |
| HQ owner console, Shopify, Meta publishing, learning loop | Deferred | See pillars below. |

## Pillar 1: Creative production
**Architecture (KISS):** plain Python orchestrator; role prompts + one model call each; deterministic tools; ledger. A **funnel** so money follows promise:
1. Director generates many seeds across deliberately different registers (cheap reasoning model, references attached).
2. One cross-family critic triages to ~6 (prose, 8-dimension rubric incl. entertainment and brand alignment).
3. Cheap visual exploration for each (hero scene, apparel graphic, barrier thumbnail) on economical image models.
4. Pitch board in the viewer; owner reacts (becomes taste evidence); critic reviews.
5. Only the chosen concept gets full production: stronger models per discipline, 1-2 candidates, deterministic finishing, one independent critic per decision.
Rejection or reinvention is a normal outcome at every gate.

**Acceptance:** one edition the owner genuinely wants to publish and wear; produced by agents; every asset carries provenance and cost; no wordmark or exact lettering ever drawn by a model; economics tracked as cost per accepted output.

## Pillar 2: Wonder HQ (evolve the viewer)
Edition package view (premise, products with real supplier SKUs, artwork downloads, mockups, photos, Barrier, films with sound, captions, grid, schedule, economics, critics, costs, owner checklist); like/dislike/notes per asset; section approvals with content-hash versions; scoped refinement (change a hat's typography without regenerating the edition); product registration by pasting a Shopify URL/ID. No prompts, models or GPU controls in the owner UI. **Deferred** beyond the edition view until Pillar 1 is validated.

## Pillar 3: Publication engine (Deferred)
Sequencer (visual weight, adjacency, rhythm), cadence and schedule, Chapter Barrier posting order, official Instagram/Meta API (images, carousels, Reels, covers, captions), idempotency, reconciliation, failure handling, pause. Local fixtures and test doubles first; no live account until authorized.

## Pillar 4: Shopify (Deferred)
Native storefront (customise an established theme vs a light native theme: research when we get there), private single-store app, product registration/reconciliation (never duplicate products or break Apliiq fulfilment), edition pages and media as native content, webhooks. Storefront must run without HQ.

## Phases
1. Model/tool evaluation: **mostly done**; remaining: vector re-test, film/sound. 2. Agentic creative foundation: in progress (recalibration, funnel). 3. One complete edition. 4. HQ edition experience. 5. Shopify. 6. Publication automation. 7. Integrated rehearsal. 8. Launch readiness. 9. Continuous improvement. Parallel work allowed; no commercial build before creative quality.

## Technical decisions so far
Python, stdlib server, no agent framework, hosted inference only (OpenRouter now; Together AI available and notably cheaper for some open models and video), self-hosting deferred, per-stage owner-authorised spend caps, reasoning effort capped and truncation treated as error, wordmark/exact text applied deterministically, vector only where the design and decoration method want it, critics from a different model family than the producer and blind.

## Owner actions pending
- Approve the wordmark (or request typeset alternatives) and approve OFL font downloads (see proposal).
- Authorise the next paid stage and cap (proposed Stage 2: concept funnel, expected ~$0.60, cap $1.50).
- Provide the original higher-resolution wordmark file if one exists.
- Rights decisions in `knowledge/research/model-terms.md` before any commercial use.

## Known limitations
Critic calibration unproven after recalibration; two critic families may favour their own; owner taste evidence so far is one review plus the references; supplier data incomplete; commercial rights unverified for all models; no film/sound evidence; fixture-only compositing.

## Near-term priorities
1. Owner approves brand kit direction. 2. Stage 2 concept funnel (recalibrated context, visual references, cheap exploration). 3. Real garment blank photos + placement presets for compositing. 4. Typeset-text-into-artwork tool for apparel typography. 5. Edition package data structure + viewer view.

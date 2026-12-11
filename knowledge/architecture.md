# Wonder creative engine: first-principles architecture (v2, 2026-12-11; revised after independent critique, research/architecture-critique.md)

## 1. What creative institutions actually do
Magazines, agencies and studios do not get quality from one brilliant prompt. They get it from **selection pressure applied to wide, cheap exploration, by people with trained taste, with memory of what worked**. A creative director's job is mostly choosing and killing. The scarce things are (a) good judgment, (b) production money. Ideas and sketches are cheap. So Wonder is a **selection engine with a taste model**, not a pipeline of prompts:

generate wide (cheap, diverse) -> select (independent judgment, tournaments) -> develop narrow -> select -> produce only winners -> select -> owner sees the best -> learn from outcomes.

## 2. Components (capabilities, not persistent agents)
1. **Memory / taste corpus** (`knowledge/`, `taste/`): owner references with polarity and notes; public-canon exemplars with licences; past editions with every decision; observed performance. Retrieved by tags and embeddings; never pasted wholesale.
2. **Origination salon**: code-drawn seed tuples and lenses (inputs carry the diversity), research packs, 3 model families writing in different voices; many cheap premises as text.
3. **Selection (the core)**: `wonder/tournament.py`. Blind comprehension first, then pairwise tournaments (position-swapped, anchors from the golden set, "neither" allowed), cross-family judges, diversity-aware shortlist (do not pick five of the same thing), forced reinvention when the whole batch is weak. A judge never sees its own family's output, never sees the premise for visual judgments.
4. **Development**: world bible + 12 beats; art-direction salon (three different artistic identities for one premise, chosen by tournament); apparel salon (garment-first, collection-level).
5. **Production**: cheap exploration, then escalate only the winner to a stronger model; best-of-N with technical gates; deterministic finishing (type, brand, Barrier, grid, artwork exports).
6. **Edition review**: a holistic pass on the assembled storyboard with images: cohesion, variety, depth, product desirability. This is a different judgment from individual asset quality.
7. **Owner gate**: sees only 1-3 proposals per decision as a Review Pack; approvals, rejections and notes are labels that flow back into memory.
8. **Learning**: prediction ledger (what we expected and why) vs observed outcomes (engagement, saves, shares, retention, conversion, sales). Predictions and observations are never mixed.

## 3. Judgment as an instrument, not an opinion
An AI critic has no proven taste. We treat each critic like a measuring instrument and test it:
- **Golden-set agreement**: leave-one-out on the owner's labelled references (and public canon), pairwise.
- **Planted defects**: known-bad items (garbled lettering, extra limbs, flat light) must be caught; known-good must not be rejected.
- **Cross-critic agreement** across families; disagreement is a signal, not noise.
- **Drift check** against owner decisions and observed performance over time.
A critic earns the right to filter autonomously only after passing; until then its output is advisory and the owner sees flagged-but-unfiltered work. Separate verdicts: technical quality, artistic quality, consumer appeal, brand fit, edition strength.

## 4. Economics
Cost per **accepted** output, not per call. Rules: text before images; low-resolution before high; one winner escalated; cached knowledge; one critic per decision; worst-case reservation on every call (no overshoot); raw responses always preserved.

## 5. What this replaces
The linear Stage 2/3 funnel (hero-centric, critics unvalidated, premise-primed, no memory, owner as label source for hundreds of items). Kept: crew registry, roles, seed deck, research, deterministic tools, Review Pack, HQ, publication and commerce modules, style library.


---
# v2 revisions (after adversarial critique and judgment research)

## A. What the critique got right, and what changed
1. **AI critics are the weakest link.** The owner's labelled set is ~16 items (6 apparel), so agreement estimates carry about +/-25 points. Cross-family agreement is weak evidence (shared RLHF-era taste). CHANGE: critics are *advisory instruments* until `judgment.golden_agreement` clears a pre-stated bar on a held-out set; until then **critics never cull alone**.
2. **Owner never seeing culled work makes taste erosion invisible (Goodhart).** CHANGE: every owner review shows the top proposals **plus a small audit sample (about 4 randomly drawn culled items and any items the critics split on)**, logged as counterfactuals. The owner can ignore the audit; if he picks from it, that is the most valuable signal we get. This keeps his load to a few exceptional proposals per round, not hundreds.
3. **Text tournaments predict comprehension and depth, not visual or commercial success; cheap sketches do not rank the top few.** CHANGE: carry **3-4** concepts (not 1) to mid-tier images; escalate **image-conditioned** (pass the cheap sketch as a reference) and **re-select after escalation**, because the escalated image is a different image.
4. **Gateway.** Done: per-call worst-case reservation across threads and processes, truncated replies preserved and salvageable, price table, preflight, all stages closed at their spent amounts, dry-run planner (`wonder/planner.py`). Still not covered: provider billing reasoning tokens beyond `max_tokens`; the only hard stop is a spend limit on the OpenRouter key itself (owner action).
5. **Over-built / under-built.** Commerce, publish and storefront code is frozen (no new features until an edition is approved). Built instead: owner-label capture and reuse, critic evaluation harness, cost planner. Video and sound are deferred until a stills edition is approved.
6. **Role prompts carry Claude Code's own taste.** Mitigation: role prompts stay short and method-only; taste comes from owner references and notes; periodically let a Wonder agent critique and rewrite a role prompt, with the owner approving.

## B. Judgment stack (priority order, all cheap)
1. Deterministic gates (`checks.py`): blur, flat, duplicates, palette: free.
2. Blind comprehension read + grade (does not forbid mystery: partial reads pass with a flag).
3. Pairwise Swiss tournament by a cross-family judge, both orders, 'neither' allowed, at most 3 images per call, golden anchors (`judgment.py`, `studio.py`).
4. Nearest-owner-neighbour context: retrieve the owner's closest labelled items **and his written reasons** and show them to the judge (reasons carry more signal than labels; adding ratings barely moves a strong prior).
5. Embedding spike (needs owner permission to install ~2 GB): novelty vs past editions, batch diversity, nearest labelled neighbours; advisory only.
6. Aesthetic reward models (LAION, ImageReward): at most a polish floor, tested against the golden set first; they favour conventional polish and penalise deliberate unconventionality, so never the taste signal.
Rejected: multi-round multi-agent debate (reduces diversity), fine-tuning on a learned reward, PickScore/MPS/pyiqa (licence unclear or non-commercial).

## C. Quality-diversity
An archive with code-assigned bins (domain x transform x register x visual style); the engine keeps the best per bin and measures coverage, so selection cannot collapse everything into the owner's one reference template (cap, miniature embroidery, animal doing a chore). Diverse shortlist via `judgment.diverse_top`.

## D. Performance intelligence
`wonder/performance.py`: separate append-only prediction and observation ledgers; predictions are hypotheses (tier, reasons, judge versions, brand fit), never forecasts. Calibration refuses claims below n=12 (research suggests no calibration before ~20 comparable posts and no claims under ~30). Instagram metrics: reach, views, shares, saved, avg watch time, skip rate (insights scope must be added to the token); no retention curve; Shopify orders with `asset_id` in utm_content. Brand-fit veto outranks engagement.

## E. Cost realism (critic's estimate, to be confirmed by planner as stages are designed)
A fully produced edition with video and best-of-N images: ~$19 low, $37 central, $78 high; at a 10-30% owner acceptance rate roughly $70-120 per accepted edition. Ideation text is negligible; money goes to production retries, video and judge volume. Hence: stills first, video last, narrow before producing.

## F. Retained / improved / replaced
- **Retain:** gateway (hardened), crew registry and roles, seed deck and lenses, research packs, deterministic tools, finishing module, Review Pack, HQ, style library, reference manifest.
- **Improve:** critics become instruments with golden-set agreement; apparel via garment-first capsule and cross-edition ledger; reference index (metadata-only, `open_index.jsonl`).
- **Replace:** linear Stage 2/3 funnel with the select-loop (`studio.py` + `judgment.py`); hero-centric proposals with edition-level proposals; 1-winner escalation with 3-4 mid-tier then re-select.
- **Freeze:** commerce, publish, storefront features; video and sound.


---
# v3 owner decisions (2026-12-11) and what they change
1. **No local ML.** No torch or weights on the Mac. Embeddings come from a hosted API (OpenRouter lists `google/gemini-embedding-2`, about $0.00012/image; research/embeddings-and-remote-compute.md) with a permanent cache keyed by sha256(image bytes)+model+version (plain .npy + JSONL, cosine in numpy). Serverless GPU (Modal/RunPod) only if a specific open model is needed and hosted embeddings prove inadequate; nothing is provisioned without authorisation. Embeddings inform similarity, diversity and reference retrieval only; they never accept, reject or rank quality.
2. **Economics.** Target single-digit dollars per produced edition. research/production-economics.md models lean about $5.7, target about $9.7, generous about $31 (all acceptance rates are estimates, not measurements). The $70-120 figure was an over-estimate (it priced every image at full tier with best-of-4, and divided by owner acceptance). Levers: cheap drafts then one image-conditioned escalation, targeted edit of one defect, Python for all lettering/mockups/grading/mixing, image judging only at the end (3 per call), 480p video drafts, staged owner gates so a rejected edition costs $1-2.
3. **Simplicity.** No new evaluation machinery. Judgment instruments stay small and are used inside production; the measure of success is exceptional accepted work.
4. **Platform is not frozen.** No-spend improvements continue in production system, Review Pack, HQ, Shopify/Apliiq workflow and publication engine (this session: Playfair titles in the pack, crash-safe/late-safe publisher).

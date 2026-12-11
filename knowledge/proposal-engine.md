# Wonder complete production engine: PROPOSAL v2 (refined after three independent critiques, 2026-12-11)

## 0. What changed after critique
Three focused subagents attacked v1 (files: research/critique-engine-complexity.md, -creative.md, -ops.md). Their verdicts, and what I changed:
- **Complexity:** v1 had about 8 named subsystems where 4 files and one convention suffice. Cut: separate registry/router, memory subsystem, department percentage caps, lessons digest, "disciplines as config" (would become a DSL). New code is about 1,700 lines; about 20 existing modules are reused unchanged.
- **Creative:** v1 was a good defect-removal machine and a weak taste-generation machine; built as written it would give a clean, coherent "competent, not Wonder" edition. Changes: the first verdict on every asset is about the IDEA, not its defects; "draw more, then pick" replaces repair loops; diversity is forced by code (variety sampler, finishing recipes, reference restyle, non-AI base layers), not by prompts.
- **Economics/ops:** v1's loop as specified was a $37 machine (worst case $82-95) on a $9.70 budget, because critique calls cost more than cheap images. Changes: tight bounds, one critic call per decision, cheap blind read on all candidates and the full critic only on finalists. Plus a list of concrete spend-guard, approval, publishing and security fixes.
Honest restatement: expected cost about $10-11 per produced edition, worst case about $17-19 with hard bounds (estimates; unmeasured).

## 1. Architecture
![[diagram:architecture]]
Plain Python, one shared store. A **discipline is an ordinary function** (30-120 lines) that calls one shared helper, `build.refine()`. There is no agent framework, no service, no config language.
New modules (line budgets): `store.py` 200 (versioned build graph), `build.py` 150 (the production loop), `critique.py` 150 (all critic calls, one entry point), `ecd.py` 150 (five gate functions), `origination.py` 150 (extracted from stage3/run.py), `worlds.py` 120, `assemble.py` 150, `qc.py` 80, `taste.retrieve` +60, disciplines about 570, tests about 400. Extended not new: `crew.json` gains per-model fields plus a 15-line `crew.model_for(task, medium, avoid_family)`.

## 2. End-to-end workflow
![[diagram:workflow]]
1. **Origination (cents).** 150-300 short premises from 3 model families x methods (lens, blend, research-informed, association, free), including territories the model proposes itself (the seed deck is a prompt, not a cage), plus an anti-list of recent premises and AI-surrealism clichés.
2. **G0 Concept selection (ECD).** Dedupe, diversity-capped shortlist, pairwise tournament (different-family judge, single order, "neither" allowed). All-reject is legal; one extra round with new lenses allowed. 5-8 survive.
3. **G1 World (ECD).** Survivors become worlds (premise, logic, tone, inhabitants, places, objects, rituals, 8-16 content opportunities, apparel opportunities, Barrier idea). The ECD judges the whole proposition. Mediocre worlds die here, before image money.
4. **G2 Art direction.** For the top 2-3 worlds, three divergent visual identities (different model families propose them), cheap mood frames, ECD picks. **The owner sees 1-3 edition proposals here**, plus an audit sample of rejected alternatives (mandatory).
5. **G3 Production** (after the owner picks). A **variety plan** assigns every piece a tuple (medium, scale/camera, subject type, palette family, model, finishing recipe) sampled by code for maximum spread; the art director writes the brief inside the tuple. Each piece runs the loop in its discipline.
6. **Department review.** Contact-sheet check for sameness and gaps ("which two are the same picture; what medium is missing; which piece is the weakest link").
7. **G4 Edition decision (ECD).** One blind "magazine test" (a model that never saw the premise is shown the storyboard and says what this publication is and which pieces it remembers) plus the ECD's holistic call. Targeted revisions commissioned at any level, or stop.
8. **Review Pack** with real media; owner approvals; targeted refinements; commercial prep; publication.

## 3. Shared creative intelligence (institutional memory)
Layers: permanent brand constants (code-applied); owner references with polarity and the owner's own words; the open reference library (250 CC0 thumbnails, to be curated by an art-director pass, plus owner-supplied images); style and technique notes; past decisions with reasons; production results; observed performance. **Retrieval, not dumping:** `taste.retrieve(task, k)` filters by discipline/tradition/garment tag, then cosine over cached hosted embeddings, attaching the owner's reasons to neighbours; at most about 6 images and a short pack per call, and the pack is logged. Embeddings inform retrieval and diversity only. Before trusting style retrieval we test nearest-neighbour precision on style tags (embeddings may group by content). The "visual vocabulary" is a growing table of named approaches (tradition, light, camera, palette, type, finishing recipe, constraints, sample references, failure modes, past outcomes). Agent-proposed edits to it require owner approval.

## 4. Origination and selection
Models rotate across families; one cheap exploration model, one stronger. Appeal tests (charm, immediate read, depth, breadth, sophistication), not weirdness. The ECD can: accept, "explore this territory deeper", "like #17 but less twee", or "none good, new lenses". Critics are advisory until the planted-set test (section 18) passes; ECD is a different family from the producers. A wildcard slot (15-20% of final pieces and one of the top-3 proposals) is reserved for items rated low on safety and high on distinctiveness, chosen by the ECD from a list, not by vote.

## 5. Production capabilities
- **Photography:** approach card (tradition, light, lens/perspective, subject, location, styling); real multi-reference conditioning from DIFFERENT traditions per piece; a cheap model does the draft, one image-conditioned final; a per-tradition deterministic finishing recipe (Kodachrome-like curve+grain+halation; offset-litho halftone+misregistration; gouache posterise+paper) so two pieces from one model look like different media. No house grade.
- **Illustration/graphics/type:** vector or illustration-biased models by medium; non-AI base layers (code-set layout, palette, type, halftone/riso, collage from CC0 elements); odd constraints ("3 inks + paper"); lettering always by code.
- **Apparel:** a **range grid** built in code (garment x silhouette x colourway x decoration technique x placement x scale; reject sets where two items share more than 2 attributes; always one type-led or no-image cell); plates **quantised to the real technique** (embroidery 3-6 flat colours, min line weight; screen print flat inks) by code; cross-edition attribute ledger. Fashion critic asks "would you buy this", judged on a four-up range sheet and at thumbnail size.
- **Product viz:** flat-lay renders drawn in code (garment silhouette SVG, fabric colour, seam/shadow, displacement from fabric texture) or a masked composite on a CC0 garment photo with the **true plate re-pasted by code** so the model never owns the print. Mockups are labelled indicative until supplier data is confirmed.
- **Barrier:** illustrated poster, code lettering, accurate 3-way slice, order validated.
- **Film:** design for what hosted models do well: one locked shot with environmental motion, 3-4 shots stitched from existing storyboard stills (continuity comes from stills), parallax/Ken Burns on layers plus one real video shot, 480p draft first, at most 2 attempts, free fallback. ffmpeg for edit, title cards, grain, grade. Film is limited in the first validation run.
- **Sound:** layered ambience, 2-3 foley hits, simple music bed (CC0/library or hosted), mixed and loudness-normalised in code; native video audio optional. (Sound source is still to be chosen; flagged as an uncertainty.)
- **Writing:** voice guide + examples; copy by a writer role, edited by a different family; alt text and a caption per post slot.
- **Publication design:** rhythm plan across grid/carousels/films/Barrier/product reveals; feed-size legibility check.
- **Continuity pack:** canonical reference images for recurring subjects passed to every later generation, with a drift check.

## 6. Model and tool routing
Extend `crew.json` (no separate registry): per model task capabilities, modalities, prices (from catalogue), licence/commercial status, measured reliability (failure/truncation rates from the ledger), last verified date. Routing is by (task, **medium**, tier), not just cost: vector model for flat insignia, photo-biased for analogue pieces, illustration-biased for woodcut/ukiyo; mixing three families inside one edition also breaks sameness. Critic must be a different family from the producer. Remote inference (RunPod/Modal) is a registry entry type, off until authorised. No per-edition bake-offs; measurements accrue from production.

## 7. Iterative refinement
![[diagram:loop]]
Per assignment: (1) brief; (2) **3 cheap drafts**; (3) deterministic QC; (4) cheap blind read on every draft (caption, what is happening, stop-scroll yes/no, nearest cliché); (5) full critic on the best 1-2 only; (6) **idea verdict first: KEEP-IDEA / REPLACE-IDEA / KILL**; (7) if KEEP: at most **2 interventions** (one targeted edit, one escalation); (8) one pairwise compare asking about the property the change was meant to alter; an order-flip disagreement is a tie and both stay in the pool; (9) a "protect list" (the 1-2 things that make it distinct) must survive or the change is reverted. Default for "wrong" is a fresh draw from a new brief, not a repair. Stop on: accept bar met, interventions used, marginal gain below threshold, or critic spend above 40% of the asset's generation spend. Everything versioned.

## 8. Hierarchical QC and criticism
- **L0 deterministic:** blur, flat, duplicate, size/aspect, safe zones, palette, clip duration, loudness, plate-equals-print pixel diff on mockups, similarity to owner NEGATIVES and to past editions (flag, never reject). Lettering is checked by one narrow vision question (OCR-less heuristics cannot catch garbled text).
- **L1 asset:** cheap blind read on all candidates; full critic on finalists. Critic inputs are blind **by construction in code** (no premise, brief, version, "incumbent/revised" words); the brief enters only in a second call, after the blind verdict passes.
- **L2 department:** contact-sheet check for sameness and gaps, not quality.
- **L3 edition:** merged into the ECD gate plus the magazine test.
- **Every critic prompt** carries owner exemplars as images with the owner's words (3 positive, 3 negative), "distinctive is not defective", mandatory quoted evidence for any "delight" claim (no evidence = capped at competent), separate prose axes (comprehension, charm, beauty, originality-vs-cliché, technical, desirability), a base-rate statement (most work is not exceptional), and an abstain option. Forced choices replace polite grades. Reject-all always legal.

## 9. Intervention framework (diagnosis -> action; bounded)
| Diagnosis | Action |
|---|---|
| Mechanical (levels, cast, crop, banding, size) | deterministic correction |
| Local defect (one wrong element) | one targeted edit, then fresh draw |
| Idea is generic / names a cliché | REPLACE-IDEA: new brief, cliché added to a don't-do list (never repaired) |
| Right idea, weak execution | change reference set or medium first, then model family, then prompt |
| Wrong composition | code-drawn layout as conditioning, or deterministic recrop |
| Reads as AI/stock | per-tradition degrade-and-ground recipe, asymmetric recrop, switch medium |
| Charming but not understood | simplify, add a visual cue, change scale, re-run blind read |
| Sibling sameness | change the SET plan (swap the weakest sibling), do not edit the piece |
| Uncanny anatomy | change framing before inpainting |
| Critics disagree | do not average: keep both as wildcard or show owner |
| Batch has nothing above fine | one batch-level replan, then stop |
| Premise cannot support the slot | ECD reconsiders the world; second failure abandons the edition |
Lettering failure is not an intervention: code owns lettering. Rows with no working tool yet escalate to the ECD.

## 10. Cohesion and diversity (four levels)
(1) brand constants by code; (2) an edition identity card (palette family, type pairing, register, motifs), proposed in 3 divergent versions at G2; (3) within-edition variety forced by the sampler, with banned defaults (the 3 most used traditions of the last two editions); (4) cross-publication ledger of styles, palettes, products and compositions. Measured by embedding spread plus a blind "group by how it was made" check, never by embeddings alone.

## 11. Edition assembly and Review Pack
`edition.json` becomes **derived** from the store. The pack shows real playable media, grid, Barrier panels and slices, schedule, four apparel products with mockups, a per-product **readiness panel** (blank, colours, print area, decoration, minimum resolution, pricing: "needs confirmation" until the owner supplies supplier data, plus a "what I need from you" checklist), manufacturing packages, Shopify presentation, economics (estimated vs measured, flagged), rights lineage, open issues, v1-vs-v2 comparison, and the audit sample.

## 12. HQ and owner workflow
Unchanged goals, concrete rules. States per asset: **accepted** (internal) -> **owner-approved** -> **commercially cleared**; creative and commercial approvals are separate axes. Approvals bind to content-addressed versions and a **closure hash** (the asset plus its parent versions), not the whole manifest, so a cost or timestamp change does not stale everything and an in-place overwrite cannot keep an approval. A change request ("make the hat navy") edits the brief and rebuilds only stale descendants (hat -> plate -> mockups -> pack section -> Shopify item -> grid if affected); the owner sees a **rebuild plan with its cost before anything is spent**. An explicit owner instruction overrides "keep the best". Undo restores prior approvals. Identity-card changes flag dependents for review rather than rebuilding everything.

## 13. Commercial and publication
Shopify-native. Apliiq product creation is manual; the owner pastes the link. Shopify writes go through a **read-only preflight and diff first** (productUpdate can overwrite tags and descriptions; media append duplicates on rerun; handle linking unverified). Publisher additions: run lock (two schedulers cannot double-post), approval bound to asset bytes and caption, Barrier order validated, an empty reconcile answer after a timeout is treated as UNKNOWN (halt), and a single owner-observed **canary post** before any schedule. Instagram needs a public media URL: unauthorised infrastructure, so publication stays dry-run.

## 14. Learning and performance
Decision log with reasons (`decisions.jsonl`, append-only, targets `asset@version`); per-asset cost attribution; measured results by model/tool/medium/intervention; predictions vs observations separate; critic calibration vs owner labels. "Defect-free rate vs owner approval rate" is tracked: if the first rises while the second does not, the loop is Goodharting. Brand-fit veto outranks engagement. Deferred: lessons digest, monthly probes.

## 15. Economics and spend control
Edition cap about $12 (stage cap sized by planner). **Bounds:** 3 drafts + 1 final per asset, <=2 interventions, one compare, critics <=40% of an asset's generation spend, video 1 draft + 1 final then fallback, <=1 redirect per department, <=1 extra round at G0 and G1. Estimated **about $10-11 expected, $17-19 worst case** (revised from the earlier $9.7, which under-priced critics: the tournament really costs about $0.0175 per call). Department split on $12: stills 22%, apparel 17%, film+sound 17%, owner-refinement reserve 8%, origination+gates the rest. **Spend-guard fixes to build:** department/asset/edition tags on every call; fail-closed reservation file with atomic writes; ledger appends under a lock; failed or timed-out calls recorded at their possible cost; `estimated` vs `measured` flag on every row (today missing usage silently charges worst case); price ceilings and a gateway for video and audio; mock mode that exercises the guard; a hard stop that only the owner can set (a credit limit on the OpenRouter key; verified the key endpoint exposes it). Every other call is cached by input hash.

## 16. Data model (the key engineering decision)
A make-style build graph on plain files, no database:
`store/<asset_id>/asset.json` {kind, parents, brief, rights, provenance}; `vNNN.json` immutable versions stamped with exact parent versions and `brief_hash`, cost (measured/estimated), model, tool, verdict; `decisions.jsonl` append-only. An asset is stale when a stamp mismatches. Consequences: resume = rerun (fresh things skip); targeted refinement = edit a brief, rebuild stale descendants; selective regeneration = force stale; approvals bind to versions; `trace()` gives lineage. `llm.py` gets about 8 lines for an asset-tag contextvar. Per-asset **rights and provenance** (models touched, licences, "experimental vs cleared"; owner references never condition final print plates).

## 17. Implementation sequence (all no-spend)
1. `store`, `build`, `assemble` (about 500 lines) with fixtures; guard fixes. 2. **Vertical slice on mocks: one still, one garment plate + mockup, one 6-second clip**, end to end, to prove the data model before widening. 3. `critique` + structured diagnosis + blind builders. 4. `ecd` gates + `origination` + `worlds` extracted from stage3. 5. variety sampler, range grid, finishing recipes, technique quantiser (all deterministic and testable now). 6. disciplines. 7. Review Pack v2 (media playback, readiness panel, packages), HQ refinement jobs and closure-hash approvals. 8. publish/Shopify hardening. 9. failure-injection tests (outage, truncation, corrupt state, concurrent runs, stale approvals). 10. docs: implemented vs technically validated vs needs real inference. Then propose the validation run.

## 18. Validation run to propose after the build (itemised budget to follow)
The experiments the critics recommended, each with pass/fail: **loop A/B** (4 plain draws + blind pick vs full loop at equal spend; the loop must win >=60% at <=1.5x cost or the repair machinery is deleted); **all-reject drill**; **critic vs owner on a planted set** (references above negatives >=90%; <40% of generated pieces called excellent); **blind comprehension** (>=75%); **homogeneity** (variety plan on vs off, >=4 clusters); **plate-equals-print** pixel fidelity; **apparel range test**; **owner surprise** (<=1 in 5 rejects preferred); **critic spend <=25%** of edition cost; one **film probe** (parallax + sound is acceptable fallback).

## 19. Retain / improve / replace
**Retain unchanged (about 20):** llm, prices, models, agents, judgment, studio, checks, all tools, hq, server, publish, performance, embeddings, refindex, refdownload, commerce, storefront, seeds, research. **Improve:** edition.py (derive from store), reviewpack (real media, readiness panel), collection (cross-edition ledger), taste (retrieve), crew (model fields). **Replace:** stage3/run.py funnel and bench.py as engine paths (bench stays a tool).

## 20. Remaining uncertainties
Critic reliability unmeasured; image-edit/inpaint quality and prices unproven; mockup realism without supplier templates; supplier specs unknown (needs Apliiq data and an owner account); video/sound quality, cost and sound source; whether hosted embeddings group by style or content; OpenRouter embeddings call untested; Apliiq AI-artwork terms; commercial licence terms for print-on-apparel not covered by model-terms.md; trademark search for "Wonder"; Instagram API and hosting later; the owner-set credit limit on the key.

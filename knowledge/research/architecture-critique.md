# Adversarial critique of the proposed architecture and the current implementation
*Reviewer: independent, no paid calls, read-only. Inputs: CLAUDE.md, architecture.md (DRAFT v1), lessons.md, ROADMAP.md, process.md, owner_taste.md, references manifest, creative-models.md, wonder/*.py, crew.json, ledger (186 rows). Evidence tags: [repo] seen in files, [infer] my inference, [guess] estimate.*

## 0. Verdict in one paragraph
The diagnosis ("institutions = selection pressure + taste + memory") is right. The proposed fix is a selection machine whose selector (AI critics) is the least validated part of the whole system, and whose calibration set (8 positive, 8 negative, 2 mixed owner references, 6 of 18 are caps [repo: manifest]) is too small and too cap-biased to validate anything. Everything downstream (tournaments, diversity-aware shortlist, "critics earn the right to filter") is built on the premise that critic agreement with 16 labels means something. It does not. Meanwhile `wonder/tournament.py` does not exist yet [repo], the one real selection experiment (ideation bench) is unrated by the owner, and the single most valuable signal in the system, the owner's reactions, is consumed as prose in a prompt rather than as a growing labelled dataset. The risk is not over-engineering code; it is spending the next $20-60 of inference selecting for what Gemini and GPT think is charming.

## 1. Assumptions that may be false (ranked by how much weight rests on them)

**A1. Cross-family LLM critics can approximate this owner's taste.** Weak evidence for, some against.
- Against: critique-methodology (cited in creative-models §7) already notes VLM taste ranking is weak. In Stage 2 both critics "rejected nothing outright", disagreed with each other on P3 vs P4, and praised work the owner could not understand [repo: lessons]. Lessons say the fix is "critic told praise is rare" - that is a prompt patch, not a measured improvement.
- Cross-family does not mean independent. All frontier VLMs share RLHF-era preferences (polished, tasteful, narratively coherent, "charming"). Different labs, correlated errors. Agreement between Gemini and GPT is weak evidence of owner agreement; it may mainly measure shared bias. architecture.md treats disagreement as signal but agreement as reassurance; agreement is the more dangerous one.
- The owner's actual taste (penguins golfing, astronaut mowing) is specific: *deadpan familiar activity, extraordinary situation, warmth*. LLMs recognise that template once told, which makes them good at *scoring against the written rubric* and bad at *telling which of two rubric-conforming ideas is the better one*. That second discrimination is the whole job.

**A2. Tournaments over text premises predict visual and commercial success.** Probably false for the half that matters.
- Stage 2 already demonstrated the inversion: premises that won in words ("cloud herding", "lighthouse regatta") failed as images because the joke needed a caption or the image model could not render the logic [repo: lessons]. Text selection is a legitimate cheap *filter for comprehension and depth*, not a predictor of image success, because image success depends on (a) whether the image model can draw the gag, (b) whether it reads in one glance, (c) composition. None of these are visible in text.
- Text-tournament winners will skew to what is *well-written*: wit, narrative irony, layered wording. Owner taste is *visual, instantly legible, warm*. The best sentences and the best pictures are different populations.
- Pairwise text tournaments also have a known length/polish bias and position bias; swapping fixes position only.
- Premise-to-merch is a second leap: a great edition world does not imply a desirable garment. Nothing in the pipeline tests the text premise against "would someone wear this" until after development spend.

**A3. Selection from cheap exploration transfers to final-quality assets.** Partially, with a hard limit.
- Composition, gag legibility and concept transfer across models. Rendering fidelity, anatomy, lettering, texture, finish do not; the cheap-model failures you logged (extra arms, wrong pouring) are exactly the ones a stronger model might fix or might break in new ways [repo: lessons]. Selecting on cheap images selects for "survives cheap-model errors", not "best at the final model".
- Worse: escalation of a winner to a stronger model is not deterministic. The same prompt on NB3/Riverflow changes composition. The "winner" you escalate is not the image you reviewed. Treat the cheap pass as a *brief test*, and plan to re-select after escalation (the architecture's "select -> produce winners -> select" implies this but costs it nowhere).

**A4. ~15 owner references are enough calibration.** No.
- 8 positive / 8 negative / 2 mixed, 6 apparel and 3 hats [repo]. Leave-one-out with n=16 gives a confidence interval of roughly +/-25 points on agreement; a critic scoring 75% is statistically indistinguishable from a coin flip biased by cap-ness. The set also confounds *taste* with *category*: if all positives are caps with miniature embroidery and negatives are muted documentary, a critic can pass by detecting "has colour and an animal".
- The positives share one register (charming, embroidered, animal/space/sport). That is also precisely the trap you already noticed (six dad caps). Calibrating critics on this set will reward cap-shaped cuteness and punish range.
- Planted defects are a legitimate and cheap test, but they test *technical* catch rate, not taste. Do not let a high planted-defect score license taste filtering.

**A5. Cheap-model sketches predict expensive-model outputs.** True for layout, false for quality ordering.
- Rank order between two concepts at $0.01 per image frequently flips at $0.13 (different failure surfaces; tiny details like faces and hands matter more at quality). Expect Spearman correlation between cheap and final judgments of maybe 0.3-0.6 [guess]. That is useful for *killing the clearly bad* and nearly useless for *picking the best of the top five*.
- Therefore the "narrow" step should widen, not narrow: carry 3-4 concepts to mid-tier rather than 1, and treat the top-1 pick as a coin flip among them.

**A6. Judges are measurement instruments that can be calibrated.** They are stochastic, version-drifting and prompt-sensitive.
- Model IDs in this repo (claude-fable-5.2, gemini-4-neon) are aliases that may change behaviour without notice. A calibrated instrument that silently changes is a liability. Nothing in `crew.json` pins a version or stores a calibration hash.
- "Neither allowed" and "praise rare" prompts shift the base rate, not the discrimination. A critic can be made harsh without becoming more accurate.

**A7. The owner is a stable, queryable oracle.** The owner already shifted between Stage 1 (too serious), Stage 2 ("somewhat contrived surrealism") and the reference set; the stated tastes are post-hoc ("not a formula"). Taste evolves with exposure. A static golden set will fossilise a Dec-2026 snapshot; also owner approvals depend on what else was in the pack (context effects), so a label is "preferred among these", not absolute.

**A8. "Autonomous institution" is compatible with "owner sees 1-3 proposals".** Owner approval rate is the unknown that dominates economics (see §4). If the owner rejects 80% of proposed packs, the system runs five editions per accepted one and the "autonomy" is a very expensive loop with a human in it.

## 2. Component failure modes and how they will show up in this repo

| Component | Failure mode | Manifestation here |
|---|---|---|
| Memory / taste corpus (`taste.py`, `taste_visual_refs`) | Retrieval by tag + k_pos/k_neg injects the same few references into every call [repo: agents.ask, crew.json refs 6/4]. Becomes the strongest prior on output. | Homogenisation toward cap embroidery and "penguin golf" template. Agents copy references despite "never to copy". Text context (`taste.context(role)`) is already long; long taste prose is followed literally (you saw the developer copy the last batch instruction). |
| Origination salon | Seed diversity is code-drawn from `seeds.json` anchors + lenses. Variety is bounded by that list; models then regress to the same stage-3 register (sports/regattas/ritual). The ideation bench is the right design but only 18/40 cells ran and the owner has not marked it. | If the owner marks show no model/method beats `unrestricted` by a clear margin, the whole "salon" overhead is unjustified. Also verbalised sampling on reasoning models eats tokens (10 failed calls = 32% of budget [repo]). |
| Tournament (not yet written) | Combinatorial blow-up of calls; judge sees text, picks the best-written; positional and verbosity bias; ranking of 300 near-equal premises has near-zero reliability beyond top/bottom decile. "Diversity-aware shortlist" needs an embedding model and a definition of "same" that does not exist. | Cost balloons (§4), and the output is a ranked list that looks authoritative. Worse: ties get broken by noise yet recorded as "decisions". |
| Blind comprehension | Good idea, but a VLM describing an image is not the owner failing to understand it. VLMs are very good at "reading" even confused images and will over-credit comprehension. | The comprehension gate will pass images the owner calls unreadable (the Stage 2 problem recurs). Needs calibration against *owner-stated* "I couldn't tell" cases (you have 4-5 labelled cases from Stage 2 - use them). |
| Art-direction salon | "Three artistic identities for one premise" generated by the same LLM family collapse to three prompts with different adjectives; image model then renders them in the same default look. | Output shows 3 variants that are one aesthetic. Style library (48 files) is LLM-written prose, not images; with no visual exemplars per style it cannot cause visual divergence. |
| Production best-of-N + gates | Technical gates (lettering, limbs) are cheap but have false-negative rate; best-of-N with a VLM judge picks the "cleanest" image, not the most striking (cleanliness bias). | Edition looks polished and generic; the "AI look" you already flagged in Stage 3 photos [repo: ROADMAP #4]. |
| Edition review | A holistic pass on an assembled storyboard by one LLM tends to produce "cohesion: good, variety: could be improved" regardless. Unfalsifiable. | Rubber-stamp or mush. |
| Owner gate | Review burden grows with every pack field (reviewpack.py is 441 lines, the largest module). Owner labelling throughput is the real bottleneck; HQ UI exists but owner has not marked the 54 ideas yet. | The system is idle waiting on the one scarce resource while the architecture adds more things to review. |
| Learning loop | Observed outcomes (engagement, sales) require a live store, deferred. So "learning" is only owner labels for the foreseeable future, at maybe 50-300 labels. | The prediction ledger will have no observations for months; it is dead weight until launch. |
| Spend gateway (`llm.py`) | Reservation uses a 1.5x multiple of a hand-set `est`, not worst-case from max_tokens x price. Image calls with `est` wrong still overshoot. Failed calls are logged `cost=0.0` even though upstream may have charged (the ideation failures cost $0.28 and the replies were lost [repo: lessons]). `ledger.jsonl` therefore *undercounts* real spend on failures. | Caps are soft. A tournament with hundreds of small calls multiplies the error. Fix: log provider usage on failure and keep the raw body; reserve from max_tokens x output price. |
| `crew.call` / `agents.parse_json` | Contract check is key-presence only; JSON extraction picks the first parsable object in prose; no retry, no schema. | Silent partial outputs; one malformed JSON kills a $0.10 call. Fine at 50 calls, brittle at 1,000. |
| HQ / reviewpack / storefront / publish / commerce | 1,000+ lines of dry-run commerce and publishing code exist while the creative engine has never produced an owner-approved edition. | Sunk maintenance cost; interfaces designed before real artifacts exist will be redesigned. Not harmful, but premature. |

## 3. KISS: over-built and under-built

**Over-built (relative to evidence)**
1. The *tournament framework* as a general engine. A 300-premise Swiss tournament is overkill for a selection that the owner will override. A single "cull to 12 + owner picks 3" is simpler and uses the scarce human where it is cheapest to use (reading 12 one-line premises costs the owner 2 minutes).
2. Five separate judgment dimensions (technical / artistic / consumer / brand / edition) each as a model call. Technical can be deterministic + one VLM pass; the other four are one prompt with four short paragraphs. One call, four paragraphs.
3. Prediction ledger, drift checks against "observed performance", embeddings-based novelty, and a retrieval layer for the taste corpus. With 18 references and no sales these are speculative abstractions; `tag grep` does the job.
4. The commerce stack (Shopify payload dry-runs, Instagram publisher, storefront prototype, publish scheduler). Not needed to answer "can this system make something the owner loves".
5. A roster of 8 text model families and 5 ideation methods. The ideation bench's own result will say if variety across models pays; do not build roster logic before it does.

**Under-built (will hurt)**
1. **Owner label capture and reuse.** The most valuable asset is labelled owner reactions, yet `taste.py` selects references by tag and injects prose. There is no dataset format with (item, context shown, verdict, free-text reason, timestamp) that critics can be *evaluated* on and that grows with every pack. HQ stores decisions per edition; the owner-facing cost of labelling is not minimised (e.g. fast A/B swipe).
2. **Evaluation harness for critics.** The architecture says critics earn trust by golden-set agreement but there is no code, no held-out split, no confidence intervals, no rule for how many labels are enough.
3. **Cost forecasting before runs.** Overshoot happened twice (Stage 2 funnel, ideation +11%). Need per-call worst-case reservation and a dry-run planner that prints expected calls x price before WONDER_STAGE is allowed.
4. **Variation control for image generation.** No seed/prompt-hash storage per image so that "re-render the winner at higher quality with the same composition" is possible; no deterministic sketch-to-final path (e.g. image-to-image from the cheap sketch as reference to the strong model). That is the one technique that makes A3 true.
5. **A real visual style system.** 48 prose style files; no exemplar images. The agents get 6+4 owner references, so everything looks like caps.
6. **Raw-response retention and idempotent resumes** for long runs. The ideation failures lost replies. Trivial to fix, high value.
7. **Human time budget.** Nobody accounts for the owner's review minutes per decision, which is the real binding constraint.

## 4. Cost realism: per accepted edition (prices from creative-models.md)

Assumptions [guess where marked]: one edition = 1 world, 12 beats, 6-8 apparel items, Barrier, 1 short film with sound. Mid-tier images $0.04-0.13; 2K Riverflow $0.15; Veo 3.1 fast ~$0.10/s silent; Gemini hydrogen critic ~$0.008-0.02 per image call; Gemini neon ~$0.03-0.06 per image call with 3 images.

| Phase (as per architecture.md) | Calls / units | $ low | $ central | $ high |
|---|---|---|---|---|
| Origination (8 models x 40 premises, text) | 8 calls (+ retries) | 0.5 | 0.9 | 1.5 |
| Text tournament + blind comprehension + shortlist (300 premises; 2 judge families; swap; Swiss ~7 rounds, ~1,000 pairwise at ~$0.007-0.015; plus anchors) | ~1,000-2,000 | 3 | 8 | 20 |
| Development: world bible x3, art-direction salon x3, apparel salon | ~20 text calls + 9 sketches | 1.0 | 2.0 | 4.0 |
| Cheap visual exploration: 3 worlds x 6 beats x 3 variants at $0.01-0.03 + blind reads at $0.01 | ~54 + 54 | 1.0 | 2.0 | 3.5 |
| Visual selection critic (images, premise-free) multiple rounds | ~30 calls x $0.05 | 1.0 | 2.0 | 4.0 |
| Production: 12 beats x best-of-4 at mid/pricey tier + escalations + retries of failed logic | 48-80 images | 4 | 7 | 12 |
| Apparel plates: 6-8 products x best-of-4 + vector (Recraft $0.08-0.30) + composites | 30-60 | 2 | 4 | 8 |
| Barrier / poster hero, best-of-6 | 6 | 0.5 | 1.0 | 2.0 |
| Video: 1 hero clip 8 s, best-of-6 at $0.1/s (+ some at $0.40/s audio) | 6-8 | 5 | 8 | 20 |
| Music/VO | 4-8 | 0.3 | 0.6 | 1.5 |
| Edition review + wrap-up | ~10 | 0.5 | 1.0 | 2.0 |
| **Subtotal per *produced* edition** | | **~19** | **~37** | **~78** |

Where the budget actually goes: (1) video attempts and (2) production best-of-N images (together ~40% in the central case); (3) judging volume, which is *invisible because each call is tiny* but multiplies (the Stage 2 precedent: critics were 41% of spend [repo]); text ideation is a rounding error. The text-tournament phase is the one most likely to be underestimated since judge calls with long context (premises + rubric + 5-12 reference images) cost an order of magnitude more than the $0.007 figure.

**Per *accepted* edition.** Let p = P(owner accepts a produced edition without major redo). Stage 1-3 history suggests p is low for edition 1 (zero of three stages passed; owner called Stage 2 "somewhat contrived"). With p=0.3 and partial reuse of earlier phases, expected cost per accepted edition is ~$37 / 0.3, minus reuse savings -> **~$70-120** [guess], range $50-300. At p=0.1 (plausible with unvalidated critics) it exceeds $250. Not including Claude Code token spend building this (not in ledger) or the owner's time, which is the real cost (see §3).

Budget implication: so far $3.33 + $1.32 + ~$0.9 + stage 3 (small) is under $7 total [repo]. The next stage would be the first at the $10-40 scale. The cap process (owner authorises stage + cap) is right; but the per-stage plan should state *kill criteria*: "stop at $X if the owner marks fewer than N items Like".

## 5. Goodhart, homogenisation, loss of the owner's taste

1. **Goodhart through the critic.** Any generator in the loop that sees critic verdicts (revision requests, refinement briefs, "forced reinvention", anchors from the golden set) will drift toward what the critic rewards. Concretely: if the critic prompt contains the owner's descriptors (charm, warmth, instantly understood), generators and critics both optimise those *words*. Expect premises that announce charm (an animal doing a chore, deckchair, "Winter break.").
2. **Template lock-in.** The references are 6 caps with miniature embroidery and an animal/space doing a human chore. "Not a formula" is in the prompts, but the exemplars are the formula. After a tournament every survivor will be a variation: [animal/astronaut] + [leisure activity] + [italic caption]. Diversity-aware shortlist does not fix this if the entire candidate pool shares the same prior.
3. **Mean-reversion by committee.** Pairwise tournaments with multiple judges select for broadly acceptable options, which are the least surprising. "Unconventional imagination" is by definition a tail event; selection by consensus removes tails. Add a "someone strongly loves it, others dislike it" slot explicitly.
4. **Taste erosion.** If the owner is only shown the 1-3 winners, the owner's labels are conditioned on the critic's prior; the system never learns what the owner would have chosen from the rejected 99. Without sampled "rejected" items shown to the owner, selection bias is unfixable. This is the single most important design point: **show the owner a small random sample of what the critic killed**.
5. **Critic taste capture.** Over time the critic prompt accumulates owner quotes and fixes ("praise is rare", "judge blind"), becoming a long prose manifesto. Models treat long manifestos as rubric and become formulaic reviewers. Keep critic prompts short and test them against held-out labels.
6. **Homogenisation across editions.** With a cross-edition product ledger and memory of what was selected, the system will avoid repeating, but also drift to the median of its own history. Plan explicit "range" budgets: 1 in 4 candidates must come from outside past-edition clusters.
7. **The owner's tastes the LLMs cannot see:** sophistication-without-pretension is a delicate balance. LLM critics collapse it into "tasteful + whimsical" (the Stage 1 muted documentary and the Stage 2 cute surrealism are the two poles they oscillate between).

## 6. What I would change (ranked by expected value) and what to cut

**Do**
1. **Make the owner's labels the product and the critics' ground truth.** Build a one-screen A/B + "which would you wear" labelling mode in HQ; target 150-300 labels from existing artifacts (Stage 1-3 images, ideation pool) *before* any new paid generation. Store (item, pair, verdict, reason, context-shown). All critic validation uses held-out labels with confidence intervals. Cost: free (code) + owner 30-45 minutes. Highest EV.
2. **Advisory critics only until validated; show the owner a random sample of the culled set.** Replace "critic earns the right to filter" with "critic *ranks*, the owner reads the top-12 plus 4 random rejects plus 2 critic-vetoed-but-divisive." Log whether the owner disagrees. Auto-filter only for deterministic defects.
3. **Cap the funnel width and move judgment to where it is validated.** Cull text with a simple cheap pairwise pass to ~12 (one family, one pass, no multi-round Swiss), then go to images for ~4, then to the owner. Skip full tournaments until the critic-vs-owner agreement (item 1) beats a stated threshold (e.g. >=70% on >=60 held-out pairs).
4. **Treat cheap exploration as a gate, not a ranker, and carry 3-4 concepts into mid-tier.** And make escalation *image-conditioned* (pass the cheap sketch as a reference to the strong model) so the composition reviewed is the composition produced. Test this one technique before anything else on the production side.
5. **Fix the gateway honestly before scaling call count:** worst-case reservation (max_tokens x output price + input estimate), log provider-reported usage on failure, retain raw replies on error, planner that prints expected calls x cost before a stage can start. Required before a 1,000-call tournament is even safe.
6. **Visual style exemplars, not prose.** Replace some style-library prose with 1-2 actual reference images per style (public domain / Met Open Access per resource-registry) so the art-direction salon has divergent pixels to condition on.
7. **Expand the reference set deliberately toward range**: at least 30 positives across product types (tees, posters, scenes, objects, not caps), including *owner-liked items that do not fit the template* and 20+ negatives that are technically excellent but un-Wonder. Rotate which references each call sees (random k from a tag-balanced pool) so no single exemplar dominates.
8. **Kill criteria per stage** (owner-visible): spend X, expect Y owner Likes; if fewer, stop and diagnose rather than escalate.

**Cut or defer (until a real edition is approved)**
- Tournament engine generality, 5-dimension separate critic calls, embedding-based novelty/diversity, prediction ledger, learning from observed sales, drift monitors.
- Shopify/Instagram/Apliiq/storefront/publish code paths; stop adding to `reviewpack.py`, `storefront.py`, `publish.py`, `commerce.py` (they are tested dry-runs; leave frozen).
- Video and sound, until one still-image edition is owner-approved. Video is the largest variance in cost and has the least validated critics (no video-judging evidence).
- Eight-family roster. Use 3 families (cheap, mid, premium) until ideation marks prove otherwise.
- Aion/fiction-specialist and exotic models as defaults.

## 7. Cheap experiments to falsify the riskiest assumptions
All can use existing artifacts; cost listed.

| # | Falsifies | Experiment | Cost | Pass / fail rule (set before running) |
|---|---|---|---|---|
| E1 | A1, A4 | Owner labels 60-100 pairs from *existing* images (Stage 1-3, heroes, ideation pool). Run 3 critics (e.g. gpt-6.2-sol, claude-opus-5.5, gemini-4-hydrogen) blind on the same pairs, 2 orderings. | ~$1-2 + 20-30 owner minutes | Critic agrees with owner >=70%, and agreement does not drop on non-cap items. If critic agreement is <=60%, critics are advisory only; remove from any filter. |
| E2 | A1 (shared bias) | Compute critic-critic agreement vs critic-owner agreement. | $0 (from E1) | If critics agree with each other far more than with the owner (e.g. 85% vs 62%), they share bias; "cross-family" gives no protection. |
| E3 | A2 | Take 12 premises, rank them by text-tournament, render each as one image at the same model, owner ranks images blind to premise. Spearman between text rank and owner image rank. | ~$1-3 | rho < 0.3 means text tournaments are useless beyond a coarse cull. |
| E4 | A3, A5 | Render 8 concepts at cheap tier and at final tier (same briefs). Owner blindly ranks both sets; compute rank correlation and top-3 overlap. Variant: image-conditioned escalation (cheap sketch as reference). | ~$2-4 | If top-3 overlap < 50% for independent renders but > 70% for image-conditioned escalation, adopt conditioned escalation as the rule. |
| E5 | Blind comprehension | Use the 4-5 Stage 2 heroes the owner could not understand + the ones the owner understood. Run the blind-reader and grader; check they flag the same ones the owner flagged. | ~$0.2 | If the VLM "understands" what the owner did not, comprehension gating is invalid as designed; fall back to owner spot-check. |
| E6 | Template lock-in | Embed the 54 ideation premises + final tournament winners; measure whether winners cluster closer to owner references than the pool average (cluster collapse), and how many winners are "[animal] doing [human leisure]". | ~$0.1 | If >50% of winners fit one template, add range quotas and rotate references. |
| E7 | Goodhart | Give a generator the critic's feedback twice and see if critic score rises while owner score does not (use 10 items, owner blind). | ~$1-2 | If critic score rises and owner score is flat/falls, forbid critic text from entering generator prompts. |
| E8 | A6 drift | Re-run the same 20 critic pairs now and one week later (and with temperature/effort variants). | ~$0.3 | If verdict flip-rate > 15%, instruments are not stable enough to calibrate; use majority of 3 or deterministic checks. |
| E9 | A8 / economics | Dry-run planner on the architecture to print the expected number of calls and $ for one edition (no calls). Compare with §4. | $0 | If > $60 expected per attempt, shrink the funnel before spending. |
| E10 | Owner stability | Re-show the owner 15 items they labelled earlier (shuffled) after a few days. | $0 | Self-consistency < 80% means the golden set is noisy; do not claim >80% critic agreement. |

Run order: E9, E1+E2, E5, E3, E4, then E6/E7 only if E1 passes.

## 8. Other concerns worth recording
- **Process risk: Claude Code writes role instructions that encode its own taste.** The rule "Claude Code must not judge aesthetics" is violated indirectly in role prompts (what counts as "contrived" etc.). Those prompts are the real taste model; version and test them against owner labels like any critic.
- **Rights:** nothing is commercially cleared [repo: model-terms]. If the first extraordinary edition uses MAI/Seedream/Riverflow, it may be un-sellable. Make rights-cleared models the default for production; experimental ones only for exploration.
- **Reasoning-model cost surprise:** max_tokens too low on reasoning models caused 32% waste; add per-model smoke test and a "minimum viable max_tokens" table before any run.
- **No negative-results tracking for the architecture itself.** lessons.md is excellent; add an "assumptions register" listing each assumption in §1, its experiment, and its result so the next design draft cannot silently re-assume them.

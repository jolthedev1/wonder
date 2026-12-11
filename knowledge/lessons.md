# Lessons and recorded failures (diagnosis, not rescue)

## Stage 1 (bake-off, $3.33)
- Text-only, over-restrictive context produced one quiet civic-documentary register across all models. Fixed by recalibrated brand + visual references.
- My own bugs wasted about $0.90 (token budget on reasoning models; filename collision made the vector test invalid).

## Stage 2 (concept funnel, $1.3153 of $1.50)
- Seeds from three economical families (24) were broad and on-brand; critic found clustering (4 regatta/yacht, 4 water-sport) and chose six genuinely different worlds. Recalibration worked for ideation.
- Heroes were a leap, but cheap-model image logic failed on the joke in several: extra human arms (octopus tailor), roper missing the cloud, pouring into the wrong place, roller without paint. Escalating the chosen concept to a stronger image model and a logic pre-check is the next lever, not more regeneration.
- Round 1 apparel was uniform (six small centred-icon dad caps). The reference set is cap-heavy, which probably biased it. Refinement flipped it to six back-print tees/crewnecks: the developer follows batch feedback literally. Product assignment needs portfolio-level reasoning (art_director.md updated).
- Product mockups with an image model garbled lettering ("JUGE", "Peonmury Brete Los") despite a no-text rule. Confirms: generate text-free isolated artwork, composite and typeset with code.
- Critic agreement: both critics promoted the lighthouse regatta (P4) first round; second-round critic preferred the space diner (P3). Critics also disagree on the apparel; the owner's view is the tie-breaker and is not yet recorded.
- Critic calibration: both critics rejected nothing outright and kept most as "refine". Whether they are too lenient needs the owner's judgment.
- Wall-clock: sequential refine calls and slow image calls made the run take ~40 minutes; parallelise next time.

## Owner calibration after Stage 2 (2026-12-10): diagnosis
- **We optimised the picture, not the edition.** The funnel started from one-line seeds and one hero image, so cleverness that needs a caption ("cloud herding", "regatta of lighthouses") survived triage: the triage and critics read the premise text and judged the idea in words, while the owner saw only the image and could not read the situation. Fix: edition worlds first (familiar element + transformation + who/where/rituals/objects + 12 varied beats), an editor that judges comprehension and depth in text for pennies, and a BLIND read of the hero image before any premise is shown.
- **Contrivance vs imagination.** Mashing two unrelated things (clouds + rodeo, lighthouse + yacht race, octopus + tailor) reads as contrived. The references transform one familiar, universally understood activity. The director role now says so as a principle, not a formula.
- **Critics too enthusiastic**, and they were shown the premise alongside the image. Critic role now compares against a blind description and is told praise is rare.
- **Apparel repeated twice**: the developer copies the batch's last instruction literally. Collections must be designed as a set, per product, from the world (not the hero), in the director/art-director/editor roles.
- **Economics, Stage 2 (verified):** critics $0.544 (41%), images $0.300 (23%), triage $0.140, refinement $0.112, development $0.110, seeds $0.110. The expensive thing was critiquing large batches that were misaligned. New funnel moves judgment earlier and cheaper (text-only editor on 8 worlds, ~$0.07) and spends on pictures for at most 3 worlds; one critic call, Gemini not Claude (~$0.12 vs ~$0.25); blind read by a cheap vision model (~$0.02 each); free deterministic gates in code first. Expected ~$0.55-0.70 for a funnel that outputs storyboards and range scenes, proposed cap $0.90.

## Ideation benchmark (stage "ideation", cap $0.80; actual spend $0.885, an overshoot of $0.085)
- Only 18 of 40 (model x method) cells completed; 90 ideas generated, 54 shown. DeepSeek and Mistral produced no usable cell; association produced none.
- Cause 1: `max_tokens=3000` was too low for reasoning-heavy models (finish_reason=length); 10 failed calls still cost about $0.28 (32% of the budget) and their replies were not kept. Should have smoke-tested one cell per model first.
- Cause 2: my per-call cost estimates ran low (Gemini ~$0.07 vs 0.045 est; Opus ~$0.08 vs 0.05), and calls in flight finished after the guard let them start, so the cap was exceeded by ~11%. Guard now reserves 1.5x the estimate. A hard guarantee would need a per-call max_tokens-based worst-case cost.
- Fable 5.2 was replaced by Opus 5.5 to fit the cap.
- Interpretation caution: the grid is incomplete and unbalanced, so by-model comparisons are provisional; association is untested; Gemini, Kimi, Opus have missing cells.

## First-principles review (2026-12-11)
- Critique (independent subagent): the critic layer is unvalidated and the owner label set is tiny; owner must see an audit sample of culled work to prevent invisible taste erosion; text tournaments do not predict image/commercial success; escalate 3-4 concepts image-conditioned and re-select; freeze commerce/publish code; defer video/sound.
- Met Open Access API returned HTTP errors from this machine (also 429 earlier); Cleveland CC0 API works.

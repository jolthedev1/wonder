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

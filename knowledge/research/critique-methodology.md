# Critique methodology: making model critics discriminating and cheap (2026-12-10)

Tags: V = read primary source; S = search snippet/abstract only; M = memory or unverified; OWN = our own ledger/repo evidence.
No API was called and nothing was installed. Nearly all external claims below are S or M: verify the paper before quoting a number in a decision.
Several 2026 arXiv ids appear in snippets; treat the ids as "as seen in search".

## 0. Diagnosis of our critics (OWN)
- Stage 2: 12 reviews, zero rejections. The critic saw the premise next to the image, judged against a "10 dimensions" prose rubric, and had a middle verdict ("refine") to hide in.
- Stage 3 `critic()` has the same shape: premise + blind description + beats + apparel are all in the prompt text, verdict set is `promote|refine|reinvent|reject`, one call judges up to 3 worlds x 5 images, and the blind read is only *quoted* to the critic (it is not compared by code).
- Cost: critic ~$0.13-0.28 per call; image_critic Gemini ~$0.039 per call (9 calls, $0.348). Critics were 41% of Stage 2.
- Likely causes, in order of evidence: (a) text anchoring, (b) no forced cost to saying "keep", (c) no ground truth measuring the critic, (d) many-image listwise judging, (e) same-family leakage in the describe step (BLIND = ART = `openai/gpt-6.2-sol`, the same model that wrote the image prompts).

## 1. Known judge failure modes and measured fixes

| Failure | Evidence | Fix that is measured or plausible |
|---|---|---|
| Position bias | Positional preference varies by judge, "Position Consistency" metric (S, CALM / Justice or Prejudice, arXiv 2410.02736, ICLR 2025, 12 bias types, GPT-4o/Claude-3.5/Qwen-72B); original MT-Bench finding (M, Zheng 2023) | Run every pairwise/listwise judgement in two orders; count only agreement; disagreement = "abstain, ask owner". |
| Self-preference | Judges favour their own style/outputs (S, arXiv 2410.21819; M, Panickssery 2024) | Judge family != producer family (already a project rule). Extend it to the *describer* (blind read), which is currently same-family as the art director. |
| Verbosity / length | Both pointwise and pairwise (S, survey snippets); a 2026 preprint reports judge verbosity ratings track length r=.87 vs .44 for humans (S, arXiv 2604.23178, single source) | Fixed-length structured output; no prose length reward; judge from image-derived facts, not from prompt prose. |
| Scale compression / leniency | MLLM-as-a-Judge (ICML 2024): MLLMs agree with humans in pair comparison but poorly in scoring and batch ranking; Gemini scores cluster around 4 and agreement was 0.304 (S, arXiv 2402.04788) | Do not use numeric scores. Use forced binary or forced rank outputs. Remove the middle verdict. |
| Text dominates image | VLM judges give images little weight and favour the more "informative" text even when it contradicts the picture (S, ACL 2026 "When VLMs Judge Without Seeing", BIRCH mitigation cuts bias up to 17%); VLMs trust text over image on modality conflict, stronger when text precedes image tokens (S, "blind faith in text" 2025); MM-JudgeBias covers 26 MLLMs (S, ACL 2026); text rendered inside the image inflates scores for every judge tested (S, EMNLP 2025 "Fooling the LVLM Judges") | **Never show the premise to the aesthetic judge.** Blind describe first; put images before text; show the judge only a code-computed match result. Our blind-first design is right but the premise still leaks in `critic()`. |
| Hallucinated visual detail | Judges describe things not in the image; MJ1 (S, 2026) forces recording visual observations first and checks claims against them | Make the first field of every critic output "what I literally see" (short), then judgement. Cheap and gives a place to audit. |
| Pairwise fragility | A 2025 study found pairwise preferences flipped in ~35% of cases under distractor features vs ~9% for absolute scores (S, one of the arXiv results, "Comparative paper review" family; not read) | Order-swap, and keep comparisons to 2-3 images with matched subject. |
| Large candidate sets | Visual Aesthetic Benchmark (ICML 2026): best of 20 frontier MLLMs gets best AND worst right across 3 shuffles in only 26.5% of tasks vs 68.9% for human experts; accuracy for best model falls 7.1x going from 2 to 4+ images (humans 2.0x) (S, icml.cc/virtual/2026/68543) | Never rank more than 3 images in one call. Models are weak at fine aesthetic ranking; use them for **comprehension, defect and appeal screening**, and treat their taste ranking as advisory against the owner's labels. |

Honest bottom line: frontier VLMs are still poor aesthetic judges (VAB, S). Our best use is discriminating comprehension, logic errors, genericness and "would a stranger smile", then letting the owner decide among the few survivors.

## 2. Critique techniques: what the evidence supports

**Pairwise vs absolute.** Pairwise generally agrees better with humans for image tasks: GenArena (S, arXiv 2602.06013) reports 0.8628 pairwise vs 0.7256 pointwise agreement on GenAI-Bench; an aesthetics study on paintings (S, arXiv 2605.19776) finds pairwise gives higher inter-expert agreement and that raw VLM pointwise scores are poorly calibrated; MLLM-as-a-Judge (S) agrees. Caveats: pairwise needs order-swap (above), is not calibrated across queries (so it cannot say "none is good enough" by itself), and costs more calls. Therefore: pairwise/rank for *which*, a separate binary absolute gate for *whether*.

**Forced rejection quotas ("you must cut X").** I found no verified paper on quotas for creative critique (M). Rationale is mechanical: a closed verdict set with no "refine" option removes the lenient sink. Implement as a quota *in code*, not trust: the critic must output `cut` for at least ceil(N/3) candidates and name the single reason; code then compares against the independent comprehension check (below). Test the quota on the golden set (section 3); if it cuts known-good items, loosen it. Allow "reject the entire batch" as an explicit output.

**Pre-mortem / devil's advocate.** No verified measured effect for VLM critics (M). Cheap to include as a phrasing: "Assume the owner rejected this. Give the most likely reason in one sentence, then say whether you can refute it from the image." Count a world as at risk if the reason concerns comprehension, contrivance or genericness. Keep only if it raises golden-set agreement.

**Comprehension-first blind pass (strongest idea, matches the owner's complaint).** Procedure:
1. A model of a *different family from the producer* sees only the image (no title, no premise) and answers a fixed form: who/what is in it, what they are doing, where, what the feature is about, what is unclear, "title a magazine would give this". Structured, <=60 words per field.
2. A second step compares that description with the intended premise. Do it by a *text-only* cheap call returning `match: full|partial|none` and listing missed elements, or in code by sentence-embedding cosine (informing, not auto-rejecting, per project rule). Text-only matching has no image to be fooled by and costs ~$0.005 (M).
3. Result gates the critic: `none` or `partial` on the hero = the proposal fails comprehension; the aesthetic critic is not called for that world (or is told the failure and may not overrule it).
- This mirrors VQA-based checking ideas: generate premise-derived yes/no questions and ask a VLM per image (TIFA 2023, Davidsonian Scene Graph/DSG ICLR 2024, both M). Use for logic errors we saw (extra arms, missing paint, rope not touching cloud): the text-only director step writes 4-6 factual questions ("How many arms does the tailor have? Is the roller wet with paint? Does the rope touch the cloud?"), the VLM answers from the image alone, code compares to expected. ~$0.01 per image on a cheap model (M).

**Test-viewer simulation.** The blind read is exactly this. Extend with 3 cheap varied "stranger" personas in a single call is NOT recommended (correlated outputs, M). Better: two different-family describers, disagreement between them is itself a comprehension warning (ambiguous image).

**Rubric design for taste.** Replace 10 prose dimensions with few concrete, answerable questions grounded in the owner's own words (OWN, `owner_taste.md`):
1. In three seconds, can a stranger say who is doing what? (from blind pass, not from critic)
2. Is the absurdity from the situation or from confusing staging?
3. Would you send this to a friend without explaining it? yes/no
4. Does it look like a magazine feature/product people buy, or a museum catalogue/conceptual photo?
5. Which positive reference is it closest to, and which negative? (forces retrieval-style comparison)
6. Is anything about it generic (could be any prompt output)?
Output: observation first, then yes/no answers, then one verdict `show_owner | cut`. Binary beats a 1-10 scale (S, scale compression above). Technique and brand alignment judged separately but the verdict is on 2-5.

## 3. Calibrating against the owner and testing the critic

### 3.1 What we have (OWN)
`knowledge/references/manifest.json`: 8 positive (apparel cap miniatures, etc), about 9 negative files on disk (5 Stage 1 category outputs + 5 Stage 2 heroes: clouds, lido, lighthouse, octopus, saturn; the owner calls saturn/lido "not approved" so they are weak negatives/mixed), written verdicts in `owner_taste.md`. Each manifest entry has a `shows` description and `owner_note`.

### 3.2 Tiny golden set procedure (no new owner time beyond ~15 minutes)
1. Create `taste/golden.jsonl`, one row per image: `{id, file, label: pos|neg|mixed, owner_words, category, source}`. Take labels from the manifest and `owner_taste.md`; do not invent labels. Mark "mixed" explicitly (octopus: charm but chaos; saturn/lido: recognisable world, not approved).
2. Build pairs: every pos x neg pair (8x5 = 40), plus mixed vs pos (pos should win) and mixed vs neg (mixed should win, weak test). Tag each pair `same_category` when possible; positives are cap embroidery and negatives are mixed categories, so a critic can score high agreement just by detecting "cap with embroidery". Report agreement separately on same-category pairs; if none exist, say the test is confounded.
3. **Leave-one-out**: the few-shot/retrieval context for a test pair must exclude both test images, or the score is leakage.
4. Run each pair in both orders (80 trials max). To keep it near $0.40: downscale to 512 px, use the production critic model and prompt, ask only "which would the owner prefer, and would you show the loser to customers? yes/no". Sample 20 pairs first (~$0.2), run all 40 only when changing models.
5. Metrics (small-n, so smoke test not proof; with n=40 a 95% interval is about +-15 points, M):
   - pairwise agreement with owner (target >= 85% on pos-vs-neg, >= 70% on same-category pairs)
   - order consistency (target >= 90%)
   - **rejection rate on known negatives** (target >= 70% `cut`, and `show_owner` rate on positives >= 70%): this measures the leniency we actually suffered. The S2 critic would have scored ~0% here.
   - text-anchor probe: rerun 6 images with a flattering fake caption and with the true caption; verdict change rate should be near 0 (the production design shows no caption, so this tests the safety margin).
6. Version it: `taste/calibration_report.md` records model, prompt hash, date, metrics. A critic prompt or model change must be re-run before use. Record failures in `lessons.md`.
7. Grow the set for free: add three one-click buttons to the viewer (keep / cut / "I can't tell what it is") on every reviewed image; each owner reaction appends a row. After two editions there are ~60 labels and the 40-pair test becomes ~500 pairs.

### 3.3 Calibration methods, ranked by cost-effectiveness
- Few-shot with the owner's quotes attached to images (already `k_pos/k_neg`): try 2 pos + 2 neg + the written reason each. Evidence that calibration alone cannot fix noisy labels (S, PAIRS paper and a voice-agent study): fix the rubric/labels first. Do not expect supervised-data tricks to rescue it at n=15.
- Retrieval: embed candidate with FashionSigLIP/CLIP (registry, Apache-2.0) and fetch nearest 2 pos + 2 neg; shows the critic its closest owner-labelled neighbours. Informs, never auto-rejects. Also guards against the cap-heavy reference bias (retrieve by category).
- Fine-tuning: reported to help (35B fine-tuned on 2,000 expert examples approaches a much larger model, S, VAB) but we have ~15 labels; skip.
- Specialist signals as inputs (S, WACV 2026 workshop: adding specialist assessments gave +2% to +8% judge alignment): feed the critic the code-computed defect/duplicate/palette facts (section 4).

## 4. Deterministic checks in code (free, run before any model sees the image)

Installed now: Pillow 12 and numpy 2.2 only (OWN, `.venv`). Prefer solutions with those; each additional dependency would be a separate decision.

| Check | How | Needs | Licence |
|---|---|---|---|
| Resolution, aspect ratio, mode, file integrity | `PIL.Image.open().verify()`, compare to requested ar +-2% | Pillow | HPND |
| Sharpness/blur | Variance of Laplacian on a 1024-px grayscale (numpy convolution, 10 lines); compare to batch median not an absolute threshold (illustration is naturally smooth) | numpy | BSD |
| Blank / near-flat image, clipping | stddev of luminance, % pixels at 0/255 | numpy | BSD |
| Duplicate / near-duplicate in batch | 64-bit dHash written by hand (resize 9x8, compare) or the `imagehash` package (BSD-2, M); flag Hamming <= 8 | Pillow/numpy | BSD |
| Semantic similarity across batch and vs references | cosine on FashionSigLIP/CLIP embeddings (registry: Apache-2.0); informs only | open_clip/onnx (new dep) | Apache-2.0 / MIT (M) |
| Palette diversity across a batch | quantise to 6 colours (`Image.quantize`), convert to Lab, mean pairwise delta-E between world hero palettes; flag batch if all within ~15 (M threshold, calibrate on references) | Pillow/numpy | n/a |
| Colour contrast (for code-applied lettering and wordmark) | WCAG relative luminance ratio of type colour vs sampled ground; flag < 4.5 body, < 3 display | numpy | n/a |
| Text in image (we forbid generated text) | RapidOCR (ONNX Runtime, CPU, Apache-2.0 code and Paddle-derived Apache-2.0 models; `pip install rapidocr onnxruntime`) (S, github.com/RapidAI/RapidOCR). Flag any detection with confidence > 0.6 and >= 3 characters; also catches fake lettering. Tesseract (Apache-2.0, S) is the fallback but worse on stylised text. | new dep | Apache-2.0 |
| Face/hand anomalies | MediaPipe landmarkers (Apache-2.0, M) can count hands but fail on stylised/animal art; false positives expected. **Skip**; instead ask the VLM targeted counting questions in the comprehension pass (arms, fingers, tails, legs). | -- | -- |

Return value: a small dict per image (`blur_ratio`, `dup_of`, `text_detected`, `palette`), passed to the critic as facts and used by code to drop unusable images. Do not auto-reject on style metrics (project rule: novelty informs).

## 5. Which hosted VLM to use as the describer / comprehension reader

Not verifiable in Dec 2026: I did not fetch the live OpenRouter catalogue and snippet prices are late-2025 snapshots (S). What the repo shows (OWN): `google/gemini-4-neon` is the current critic/editor, ~$0.039 per single-image call; `openai/gpt-6.2-sol` and `moonshotai/kimi-k3.1-pro` are the producers; Claude Fable costs about twice Gemini. Snippet prices for Qwen3-VL on OpenRouter were ~$0.10-0.26 per 1M input tokens (S: 8B ~$0.12, 32B ~$0.10, 235B ~$0.20-0.26); the Qwen3-VL line may have been superseded (M).

Recommendation (pending a $0.05 bake-off):
- Describer must be a different family from the producers: candidates are the cheapest Gemini-flash-class tier, a Qwen-VL tier, or Claude Haiku-class. Do not use the GPT/Kimi producers (self-preference, section 1).
- **Ground-truth test for the describer is free of owner time**: the 8 positive references have a `shows` string in the manifest. Run candidates on ~8 reference images with no context; score by whether a cheap text model judges the description to cover who/what/doing. ~8 calls x ~$0.003 = ~$0.03 per candidate.
- Keep outputs short (60-100 words) and low reasoning effort; description quality is a perception task and rarely needs thinking tokens.
- Two different describers on the hero only (disagreement flags ambiguity) if budget allows: +$0.01.

## 6. Recommended architecture for our Python pipeline

Principle: the model that judges taste never sees the premise; code, not prose, makes the cut; spend goes where the owner's complaints are (comprehension, genericness).

```
Stage A  code gates (free)            all images
Stage B  blind describe (model 1)     hero of each surviving world (+ scenes optional)
Stage C  premise match (text-only)    hero; plus VQA checklist answers (model 1)
Stage D  comparative critique (model 2, different family)   <=3 candidates, image-only, 2 orders
Stage E  code verdict + batch rule    no model
Stage F  owner review + labels        feeds golden set
```

A. **Code gates** (section 4): drop broken/blank/duplicate/text-contaminated images; compute facts. Model calls: 0.

B. **Blind describe**: one call per image, cheap describer from section 5, image only. Structured JSON: `{who_what_doing, setting, topic_guess, magazine_title, unclear, anything_wrong}`. Hero only by default (5 images/world only for the one winning world). Calls: 1 per world.

C. **Premise match + checklist**: text-only call `{premise, blind description} -> {match: full|partial|none, missed:[...]}` (~$0.005). Checklist: director step (already a text call) emits 4-6 factual questions per hero; the describer answers them in the same call as B if asked *after* the free description (keeps blindness) or as a second call (+1). Code rule: `match == none` or any checklist answer contradicting the premise = **comprehension fail**. Comprehension fail = cut, regardless of appeal. Calls: 1 text + (0-1).

D. **Comparative critic** (Gemini-class or Claude, whichever is the other family from the producer; Gemini is cheaper and our golden set decides). Input: <=3 surviving heroes (contact sheet or separate images, images first), 2 positive + 2 negative owner references with their written reasons, the six rubric questions (section 2). NO premise, no beats, no apparel prose. Output JSON, per candidate: `sees` (<=40 words), six yes/no answers, `devils_advocate_rejection_reason`, `verdict: show_owner|cut`, plus `ranking` and `none_good_enough: bool`. Quota in prompt: cut at least ceil(N/3), and "if you believe none clear the bar, say none". Run twice with candidate order reversed (2 calls). Code accepts a `show_owner` only if both orders say so; split decision = `abstain` (shown to owner marked "uncertain"). Max calls per decision: **2**.
   - Scenes/apparel/Barrier: one separate pairwise-or-binary call (1 image or 2 images each, same prompt skeleton) only for the surviving world: <=3 calls. Do not critique images from worlds already cut.

E. **Code verdict**: per world `status` is `cut` if: comprehension fail, OR critic cut in either order, OR code gate failure on the hero. `show_owner` only if all pass. If `show_owner` count is 0, or >= 2/3 of candidates were cut for comprehension: **reject the whole direction** = write `batch_verdict: "reject_direction"` plus a one-call text-only diagnosis ("what shared cause produced these; what should the director change", ~$0.03), spend no more image money, and stop for the owner or a new director round. Never refine silently. If forced cuts remove something the owner later likes, that is signal: log it in `taste/` and adjust the quota.

F. **Owner review**: viewer buttons keep / cut / can't tell (appends to golden set). Weekly/each edition: rerun `calibration_report`.

### Model calls per decision (maximum)
| Decision | Calls |
|---|---|
| World triage (text-only editor, already exists) | 1 (existing, ~$0.07) |
| Comprehension (per hero) | 1 describe (+1 checklist) + 1 text match |
| Pick among <=3 worlds | 2 (swap orders) |
| Range scenes + Barrier + apparel for surviving world | <=3 |
| Reject-direction diagnosis | 1 text |

### Estimated cost per run (M; ledger-anchored)
- Blind describe: 3 heroes x ~$0.005 (cheap describer) = $0.015; checklist +$0.015; text matches 3 x $0.005 = $0.015.
- Comparative critic: 2 calls x ~$0.08 (3 images + 4 reference images at 512 px, Gemini-class; today's critic call is $0.13 with more images) = ~$0.16.
- Scenes/apparel/Barrier critique for the winner: 3 x ~$0.05 = $0.15.
- Total ~$0.35-0.40 vs $0.54 for Stage 2 critics and ~$0.26 for the Stage 3 critic call alone, and with 2-order voting and a hard comprehension gate. If the first gates cut everything, the run ends at ~$0.07 (no images judged beyond the heroes).
- One-time calibration test: ~$0.2 (20 pairs) to ~$0.45 (all 80 trials). Describer bake-off ~$0.05 per candidate. Rerun only when model/prompt changes.

### Implementation notes for Claude Code (tools only; no creative judgement)
- New `wonder/tools/gates.py` (Pillow/numpy: blur, dup, palette, contrast; optional OCR import guarded) with tests on synthetic images.
- New `wonder/critique.py` (blind describe, premise match, comparative critic with order swap, code verdict) replacing `stage3/run.py::critic`.
- New `tests/test_critic_calibration.py` that loads `taste/golden.jsonl` and is **skipped unless a paid stage is authorised** (it spends money), and `tests/test_gates.py` that is free and always runs.
- Update `knowledge/roles/critic.md`: delete "refine" from the verdict set; move numeric/verbose dimensions to observation-then-yes/no; remove premise from inputs.
- Schema: the review pack should show the blind description beside each image so the owner can see what the stranger saw (also explains cuts).

## 7. Sources (all S unless marked)
- MLLM-as-a-Judge (Chen et al., ICML 2024): https://arxiv.org/abs/2402.04788
- Justice or Prejudice? / CALM, 12 biases (ICLR 2025): https://arxiv.org/abs/2410.02736
- Self-Preference Bias in LLM-as-a-Judge: https://arxiv.org/abs/2410.21819
- LLMs-as-Judges survey: https://arxiv.org/abs/2412.05579 ; A Survey on LLM-as-a-Judge: https://arxiv.org/abs/2411.15594
- GenArena (pairwise vs pointwise, 0.8628 vs 0.7256): https://arxiv.org/abs/2602.06013
- Preferences Order, Ratings Anchor (paintings, pairwise vs ratings): https://arxiv.org/abs/2605.19776
- Visual Aesthetic Benchmark (ICML 2026): https://icml.cc/virtual/2026/68543
- When VLMs Judge Without Seeing (informativeness bias, ACL 2026): https://aclanthology.org/2026.acl-long.703/
- Fooling the LVLM Judges (EMNLP 2025): https://arxiv.org/abs/2505.15249
- Specialists + VLM judge (WACVW 2026): https://openaccess.thecvf.com/content/WACV2026W/WVAQ/papers/V._Vision_Language_Models_Learn_to_Assess_Images_with_Specialists_WACVW_2026_paper.pdf
- LLM-as-a-jury for comparative assessment: https://arxiv.org/abs/2602.16610
- RapidOCR (Apache-2.0): https://github.com/RapidAI/RapidOCR
- OpenRouter Qwen3-VL listings (late-2025 prices): https://openrouter.ai/qwen/qwen3-vl-32b-instruct/pricing
- Not verified, from memory (M): MT-Bench position bias (Zheng 2023), Panickssery self-recognition 2024, TIFA 2023, DSG 2024, imagehash, MediaPipe, open_clip licences.

## 8. Open items
1. Fetch the live OpenRouter catalogue and price the describer candidates (section 5).
2. Read the VAB and GenArena papers fully before relying on their numbers.
3. Owner: confirm the golden-set labels (especially "mixed": octopus, saturn, lido) so we do not encode our reading of his words as his taste.

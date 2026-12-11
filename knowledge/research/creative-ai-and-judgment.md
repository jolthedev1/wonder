# Creative AI systems and the judgment layer (research, 2026-12-10)

Tags: **V** = read on a primary page (repo README / HF model card / arXiv abstract page) this session; **S** = search snippet only; **M** = memory, unverified. "Abstract" = I read only the abstract, not methods. No paid calls, no downloads, nothing installed. Overlaps with `creative-methodology.md` (VS, personas, pooling, QDAIF idea) and `critique-methodology.md` (judge biases, golden set, order-swap) are NOT repeated; read those first. Env fact (V, local): `.venv` has only numpy and Pillow. No torch, so every local model below implies an install plus a weights download = owner permission.

## 0. Headline
1. Selection beats generation. What the evidence supports is: independent wide generation, then pairwise selection by a different family, with abstention. Debate and "perspective" chatter between agents is mostly theatre for creative output (section 1.4).
2. Off-the-shelf image preference/aesthetic scorers (LAION, PickScore, HPS, ImageReward, MPS) were trained to rank *prompt-matched generations from diffusion models on "pretty"*. They measure polish, not Wonder. They are documented to penalise deliberately unconventional work (V abstract, 2512.11883). Use them at most as a **defect/polish floor**, never as the taste signal.
3. Wonder's taste signal should come from: owner-labelled images + embeddings (retrieval / tiny linear probe) + a cross-family VLM pairwise critic shown the nearest labelled neighbours. With 20-100 labels, expect a *coarse* model: it can flag "looks like a known negative", not rank two good things.
4. Cheapest large win: a CPU-only embedding spike (Marqo-FashionSigLIP, Apache-2.0, ~0.2B params) for novelty, batch diversity and reference-proximity. Needs owner OK for torch + ~1 GB download.

---------------------------------------------------------------------------------------------------

## 1. Creative-AI system architectures

### 1.1 What the verified record says
| Idea | Evidence | Verdict |
|---|---|---|
| **QDAIF / MAP-Elites with LM feedback** (arXiv 2310.13032) | LM generates mutations and scores both quality and the niche coordinates; covers more of a specified space with high-quality samples than non-QD controls; AI/human agreement "reasonable" (V via search abstract text; S for details). Follow-ups: in-context QD (2404.15794, S), MEliTA multimodal (2403.07182, S), QD-LLM 2026 (2605.09781, S). I found no clearly 2025-26 QD-for-creative-writing paper that beats these (S, one search). | **ADOPT the idea, not the library.** 30-line plain-Python archive: bins on 2-3 axes the code can assign cheaply (garment type x mood x world-source; see `apparel-methodology.md` attribute list), best-per-bin retained by tournament. Axes must be cheap and decided by code or a tiny classifier, otherwise the LM-axis judge adds noise. OpenELM licence NOT confirmed (S: search returned Apple's unrelated "OpenELM"); do not depend on it. |
| **Best-of-N / generate-many-then-pick** | Works only as well as the picker; creative-quality pickers are weak (section 1.3). Reward models themselves bias toward shorter outputs and typical text (S, 2505.16245 and 2503.17126 snippets). | **ADOPT with a diversity-aware shortlist**, N small (8-16) and cheap (text/low-res) before escalation. Never "top-1 by score". |
| **Tournament / Swiss-system + Bradley-Terry** | HumorRank (arXiv 2604.19786, V abstract): adaptive Swiss pairing then Bradley-Terry MLE; two independent judges (Llama 3.3 70B, Qwen 2.5 72B) reached Kendall tau 0.889; human-LLM agreement tracked human-human on hard pairs. It ranked 9 *models*, i.e. large coarse differences, not 16 near-equal proposals. Swim/Swiss matchmaking is cheaper than round-robin (S, 2502.14074). Conformal Elo (2606.13221, S): judges favour stronger models; judge choice moves a leaderboard. Pairwise Elo can reward style/judge bias (2606.09409, S). | **ADOPT** Swiss rounds (3-4 rounds, ~N*log N comparisons) with position swap, golden anchors, and "neither" outcome. Report uncertainty; treat the top 2-3 as a *tier*, not a strict rank. ~40 lines of Python. |
| **Elo tournament in an agent system** (Google AI co-scientist, Nature 2026) | Elo auto-eval correlated with GPQA accuracy and, in a *small* expert sample, with expert preference (S; vendor blog, no independent replication). Correctness-like domain; creative taste is not verifiable like GPQA. | Pattern supports "tournament selects"; does not show it selects *taste*. Fine as architecture precedent only. |
| **Generation-time diversity levers** (VS, personas, pooling) | Already in `creative-methodology.md`. New: Magic/Madness/Heaven/Sin (2604.01504, V abstract) argues diversity is task-dependent; DPWriter (2601.09609, S) RL for diversity (training = not for us); an n=200 RCT found people incentivised for *originality relative to peers* produced collectively more diverse co-written text because they copied fewer AI suggestions (S, April 2026). | **ADOPT as a process rule**: owner and agents are scored/prompted on distinctness from the pool, and any model-written text is a starting material that must be transformed. Cheap prompt-level change. |

### 1.2 Multi-agent debate / "competing perspectives"
- Diversity Collapse in Multi-Agent LLM Systems (ICML 2026, V abstract): interaction itself often *loses* diversity ("structural coupling"). Stronger aligned models add less diversity per extra sample; groups led by authoritative agents are semantically narrower than junior-dominated groups; more agents = diminishing returns; densely connected communication causes premature convergence. Recommendation: preserve independence and disagreement.
- SIGDIAL 2025 research-ideation dialogue study (2507.08350, S): more interaction depth and persona heterogeneity enrich diversity; diverse *critics* improve feasibility. Mixed evidence, but it is research-ideation (feasibility), not taste.
- Heterogeneous models rescue multi-agent idea diversity vs homogeneous (2604.18005, S; already cited in creative-methodology).
- **Verdict.** Multi-round debate where agents *read each other's drafts* = **AVOID** (converges; produces a more elaborate version of the modal idea). What works instead: **independent drafts from different families/seeds, no cross-reading before selection; critics with different mandates run in parallel and blind (a "comprehension reader", a "would a stranger smile" reader, a "is it generic" reader); a single adversarial *rewrite-or-kill* pass on the finalist only.** Persona diversity helps ideation inputs; "committee of critics debating" is theatre. Disagreement between cross-family critics is useful signal => route to owner or abstain, do not average.

### 1.3 LLM-as-judge pitfalls specific to creative work (beyond critique-methodology.md)
- Judge-vs-human agreement on creativity/marketing creativity is not established; rankings flip with prompt, judge or decoding (2509.09702, S).
- Artificial Hivemind: judges/reward models poorly calibrated where humans disagree (in creative-methodology; V abstract). Consequence for Wonder: a *taste-contested* pair (two good ideas) will produce arbitrary judge verdicts. Detect it by order-swap disagreement and by cross-family disagreement; those pairs go to the owner or are skipped.
- Judges prefer clean/typical; reward models prefer "conventionally beautiful" and penalise anti-aesthetic images even when the prompt asked for them (V abstract 2512.11883). Expect the same lean from VLM judges: hence the existing rule that critics may conclude "nothing is good" and must separate technical from Wonder-fit.

### 1.4 What works in practice vs academically interesting (section 1 summary)
- **Works in practice, cheap:** input-side diversity (seeds, personas, VS), cross-family pooling, blind pairwise Swiss tournament with abstention, code-computed bins and diversity gates, one adversarial pass on finalist, owner as final selector among 1-3.
- **Academic / do not build now:** RL/post-training for diversity (DPWriter, 2503.17126), MEliTA-style learned multimodal coherence models, fine-tuned creative judges (e.g. a 4B "creative writing judge" HF card with Swiss tournaments: developer claims only, S), multi-round agent debate, LM-generated QD axes.

---------------------------------------------------------------------------------------------------

## 2. Image aesthetic / preference models

What each is, licence (V = read this session), compute, what it measures.

| Model | Licence | Size / compute | Measures | Notes and caveats |
|---|---|---|---|---|
| **LAION aesthetic predictor** (improved-aesthetic-predictor, Schuhmann) | Repo Apache-2.0 (V). Needs CLIP ViT-L/14 weights (OpenAI CLIP, MIT per M). | Tiny MLP head on CLIP-L/14 embeddings (V filenames suggest linear/ReLU; head size not stated); CLIP-L ~1.7 GB (M). CPU fine (~1 s/img, M). | Image-only "average liking" trained on AVA etc. (V list: AVA, logos, sac). No prompt adherence (S). | Rates pretty/photographic; biased toward clean, conventional beauty (S 2507.19002, V abstract 2512.11883). Use only as a floor. |
| **PickScore** (Kirstain) | Code MIT (V). HF card has NO licence metadata (V); Pick-a-Pic dataset licence not stated on README (V). | 1.0B (V), fine-tuned CLIP-H; card hardcodes CUDA (V) but CPU works in principle (M). ~4 GB (M). | Human preference on text-to-image pairs from Pick-a-Pic users (prompt-conditioned). | **Commercial status unclear -> avoid as production dependency.** Biased: amplifies NSFW and demographic narrowing when optimised against (S/V abstract 2604.13305). |
| **HPSv2 / v2.1** | Apache-2.0 (V) | CLIP-H-class (M), CPU ok (M) | Preference on prompt-matched pairs; trained on 2023-era generators (V: CogView2, SD 1.4/2.0...). | Accuracy drops on images from newer, better models (84.1% on its own test set vs 74.8% on newer, V). Scores meaningful only for same-prompt comparisons (V). |
| **HPSv3** (ICCV 2025) | **MIT (V)** | **7B** on Qwen2-VL-7B (V); needs GPU/flash-attn per README (V). Hosted? none found. Not CPU-viable on a Mac in practice (M). | Human preference; 1.08M-pair HPDv3 data; beats others on 3 of 4 benchmarks, e.g. HPDv3 76.9 vs PickScore 65.6 (V). | Position paper finds HPSv3 scores professionally anti-aesthetic images lower than clean but off-topic ones (S). Cross-check HPSv3 on own planted set before any use. |
| **ImageReward** | **Apache-2.0 (V)** | `pip install image-reward`; BLIP-based, ~1-2 GB (M). Authors' env is CUDA but CPU runs (M). | Prompt+image preference (137k expert comparisons, V); scores ~N(0,1) (V). | Older (2023); lower accuracy than HPSv3/MPS in HPSv3 table (V). Partly measures prompt alignment (good for "does image match the brief" check). |
| **MPS** (Kuaishou Kolors) | Repo MIT (V); weights hosted on Google Drive, no separate licence stated (V) -> status unclear | CLIP-H style (V processor), size not stated | Pairwise probability of which image is preferred; only the "overall" checkpoint released (V). Beats PickScore/HPS on its tables (V). | Weights on Google Drive = awkward and unclear provenance; AVOID until licence confirmed. |
| **VisionReward** (THUDM) | **Apache-2.0 (V)** | **19B** CogVLM2 base (V) -> GPU only, not Mac-viable | Multi-dimensional yes/no checklist (60 image dimensions, V) aggregated by weights; interpretable. | The *checklist idea* is useful: copy the dimension list into our critic rubrics. Do not run the model. |
| **ArtiMuse** (CVPR 2026) | **Not stated** for code or weights (V: README gives terms only for the ArtiMuse-10K dataset: research use only) | InternVL-3 base (V), CUDA/FlashAttention (V), size not stated | Overall score + 8 attributes: composition, visual elements, technical execution, originality & creativity, theme, emotion, gestalt (V project page). SRCC 0.827 AVA, 0.614 on ArtiMuse-10K, 0.51 TAD66K (V). | Interesting because it names originality and emotion; but unknown licence, GPU, and 0.51-0.61 correlation on the hardest sets = weak. **AVOID as dependency; borrow attribute names.** Hosted demo exists (V) but sending Wonder art to a third-party demo violates the local-only rule. |
| **pyiqa** (MUSIQ, CLIP-IQA, NIQE, NIMA, TOPIQ, Q-Align family) | **Conflicting (V): README says PolyForm Noncommercial 1.0.0 + NTU S-Lab licence; file-list shows "MIT".** Per-model weight licences not stated; datasets "academic only". | CPU supported (V). Q-Align variants (qrealign-mini 0.8B / lite 4B / pro 9B, V) need transformers>=5. | Technical quality (blur, noise, compression) for MUSIQ/NIQE/CLIPIQA; NIMA = AVA aesthetic (V). | **Treat as non-commercial -> AVOID in pipeline.** Blur/noise/exposure are trivially computed with Pillow/numpy in our deterministic checks anyway (critique-methodology section 4). |

Cross-cutting facts:
- All except HPSv3/VisionReward/ArtiMuse are 2023-2024 trained on SD-era images; they have never seen Wonder-style graphic/apparel art and are weak on flat vector/embroidery miniatures (M, inference; test on our golden set before trusting).
- Prompt-conditioned scorers (PickScore, HPS, ImageReward, MPS) compare images *for the same prompt*; they are not absolute quality (V, HPSv2 README). Wonder's critics should not see the prompt anyway, which makes them a mismatch.
- Documented bias: converge toward polished, conventional, demographically narrow output when used as an optimisation target (V abstracts 2512.11883, 2604.13305). Wonder uses a scorer only as a veto floor, never as an optimiser.
- **VLM-as-judge**: frontier VLMs are weak at fine aesthetic ranking; pairwise beats pointwise; pairwise strong when differences are perceptually separable (S: GenArena 0.8628 vs 0.7256; PPaint Kendall W 0.795 vs 0.697; Visual Aesthetic Benchmark; WACVW 2026: adding specialist scores to the VLM judge gave +2% to +8% alignment). Details in critique-methodology.md.
- **Verdicts:** LAION predictor = **TEST** (free, only as a "is this obviously ugly/degenerate" floor, with CLIP-L download); ImageReward = **TEST** (as prompt-adherence sanity for specs we write, optional); HPSv2 = **TEST-low**; HPSv3, VisionReward, ArtiMuse = **AVOID running** (GPU, size, licence); PickScore, MPS, pyiqa = **AVOID** (licence unclear/non-commercial). VLM pairwise critic with retrieved owner neighbours = **ADOPT** (already design).
- Measurement honesty: none of these has been validated against *this owner*. The only valid test is our own golden set (below). Expect agreement near chance on same-category pairs (cap vs cap).

---------------------------------------------------------------------------------------------------

## 3. Visual embeddings and reference retrieval

| Model | Licence (V) | Size / CPU | Fit |
|---|---|---|---|
| **Marqo-FashionSigLIP** | **Apache-2.0 (V)** | ~0.2B params (V), ViT-B/16 SigLIP fine-tune; ~0.8 GB F32 download (M, est.). ONNX tag and Transformers.js listed (V); card gives no CPU numbers (V). Expect ~0.1-0.5 s/img on an M-series CPU (M). | Beats FashionCLIP2.0 on all reported retrieval metrics (V: text-to-image recall 0.231 vs base SigLIP 0.212). Trained for product retrieval, i.e. garments on plain backgrounds; weaker for editorial scenes or painted worlds (M, inference). |
| **SigLIP2** (google/siglip2-base-patch16-224) | **Apache-2.0 (V)** | 0.4B (V, includes text tower; ~1.6 GB F32 est.). Open_clip loads SigLIP2 (V list). | Better general semantics than fashion models for non-product art (M). Use for world/scene similarity. |
| **DINOv2** (base) | **Apache-2.0 (V)** | 86.6M (V), ~350 MB F32 (est.). CPU fine. | Visual-structure/style similarity rather than semantics (M); good at "this is a near-duplicate / same composition". Good for batch diversity of *images*. |
| **DINOv3** | Custom Meta licence; official page and secondary sources say commercial use allowed with indemnity and delete-on-termination, gated HF download (S, excerpts only; one non-official site claims CC-BY-NC and contradicts). | larger | **AVOID** for now: not needed; custom licence risk. |
| **OpenAI CLIP / OpenCLIP** | OpenAI CLIP MIT (M); open_clip repo licence file not read (V: links LICENSE, text not shown; third-party mirrors say MIT, S). | CLIP-L 1.7 GB | Required only for the LAION predictor. Skip unless that test is wanted. |

Practical use (all informs, never auto-rejects, per CLAUDE.md):
1. **Novelty vs past editions and public canon**: cosine to nearest neighbour across the stored embeddings; show the neighbour image to the critic.
2. **Batch diversity**: greedy max-min (farthest-point) selection of the shortlist; or flag pairs above a threshold calibrated on *our own* known near-duplicates (no universal threshold exists; M).
3. **Reference proximity**: nearest 2 positive + 2 negative owner images shown to the critic (design already in critique-methodology 3.3). Mind the cap-heavy bias in the positives (embeddings cluster by garment type, not by taste): retrieve within category first.
4. Use **two** embedding models at most: FashionSigLIP for products, DINOv2 for image structure; SigLIP2 only if world/scene art needs it.
**Download for the first spike:** torch+CPU wheels (~200-800 MB, M) + FashionSigLIP (~0.8 GB) + DINOv2-base (~0.35 GB) = roughly 1.5-2 GB. Owner permission required for installs and downloads. Verdict: **TEST (CPU)**, highest value per cost of anything in this file.

---------------------------------------------------------------------------------------------------

## 4. Building an owner-taste model from 20-100 labels

Options, cheapest first:
1. **Retrieval + VLM few-shot (ADOPT).** Embed all labelled images; for each candidate show the critic the 2-4 nearest labelled images with the owner's *words*. Zero training; text reasons carry more taste than a label. Leave-one-out evaluation from critique-methodology 3.2.
2. **Linear probe on frozen embeddings (TEST).** Logistic regression (or ridge on a 1-5 rating) with strong regularisation on 512-1152-dim vectors. At n < 100 it will overfit categories (garment type, background) rather than taste; use cross-validation grouped by category, report AUC with confidence interval, and compare with a trivial baseline "same-category-as-a-positive". Expect usable ranking only for coarse "looks like known negatives" (M, standard small-sample statistics). Do not use it to order the top candidates.
3. **Frozen-VLM personalised judge (WATCH).** Undertone (arXiv 2609.27110, V abstract; 4-page WVAQ workshop paper): learns a prior over how individual raters deviate from the crowd from many other raters, then 10-100 user ratings pick the deviation; on PARA Spearman .640 with zero ratings, .648 at 10 ratings, .676 at 100; fitting a per-person model from scratch fails at 10 ratings. Lesson, which transfers even if the method does not: **at n of 10-100 the gain from the owner's labels is small relative to a good prior; the information is mostly in the prior + the owner's *written reasons*.** The method needs a rater pool Wonder does not have. PIAA literature (S) says few-shot personalisation helps some users much more than others, and ground-truth averages mislead.
4. **LLM-interview features (WATCH).** A 2026 paper (2605.14761, V abstract) predicts individual aesthetic ratings via LLM-led interviews plus semantic and low-level features and claims to beat humans and the person's own re-ratings after a gap; sample sizes unknown to me. Related to the owner's written verdicts in `owner_taste.md`: cheap to emulate by converting those into a rubric of "what the owner rewards/punishes" and testing it on the golden set. Treat as TEST (text only).
- Sample-size realism: with n=40 pairs, 95% CI is about +-15 points (as in critique-methodology). 100 labels allow detecting only large effects. Pairwise labels (A vs B) give more signal per owner second than 1-5 ratings (S: PPaint, Kendall W 0.795 vs 0.697).
- Best owner-time investment: add one-click keep/cut/"can't tell" plus optional one-line reason in the viewer (already proposed). Each reason is worth more than the label.

## 5. Preference learning from sparse owner feedback

- **Do** keep a signed ledger: each owner action stores prediction made by the system (so we can compute the system's hit rate), the label, and the words.
- **Do** use *pairwise* choices of finalists (what the owner will actually do) as the strongest labels, and book them as Bradley-Terry observations alongside the critic's tournament so the owner pairs reweight anchors.
- **Do** treat negatives with reasons as hard rules for the critic prompt ("never ship X because Y"), and positives as exemplars, refreshed each edition. Drift check: re-run the golden set when the critic model/prompt changes.
- **Do not** fine-tune anything, train a reward model, or optimise generators against a learned taste score: n is too small, the metric becomes the target, and the evidence above shows reward-optimisation collapses toward conventional polish and narrow output (V abstracts 2512.11883, 2604.13305).
- Active selection: ask the owner about the pairs where cross-family critics disagree and the embedding cluster is under-labelled (uncertainty sampling; M). Cap at ~10 questions per edition.

---------------------------------------------------------------------------------------------------

## 6. Existing creative systems, repos and skills worth adopting

| Item | What | Licence | Verdict |
|---|---|---|---|
| Verbalized Sampling (CHATS-lab) | prompt method for diversity | Apache-2.0 (V in creative-methodology) | ADOPT (already) |
| Idea-tournament architecture (co-scientist, HumorRank) | Elo/Swiss pairwise selection with structured rationales | papers only | ADOPT pattern; build own |
| QDAIF paper/OpenELM | QD archive + LM axes | OpenELM licence unconfirmed | Pattern only |
| EQ-Bench creative-writing-bench (S) | Elo + hybrid rubric benchmark, judge Claude Sonnet 4.6, anchored reference models | unknown | Study the rubric format; could serve as an external sanity check of an ideation judge. Do not import. |
| Qwen3.5-4B Creative-Writing-Judge (HF, S) | fine-tuned pairwise judge, Swiss | unknown; developer claims only | AVOID |
| Existing agent frameworks (LangGraph/CrewAI etc.) | orchestration | n/a | AVOID per CLAUDE.md |
I found no mature, licensed "AI creative director" repo or Claude skill pack worth adopting; the credible assets are the *patterns* above (S/M; two searches only, so absence is weak evidence). Art-critique or taste skill packs found in public skill lists would be unreviewed prompts; if the owner wants one, it must be read in full before use.

---------------------------------------------------------------------------------------------------

## 7. Recommended judgment stack for Wonder (ordered by build priority)

| # | Component | Cost (est., M) | Permission needed |
|---|---|---|---|
| 1 | Deterministic gates in Pillow/numpy: size, blur (Laplacian variance), exposure, contrast, palette, near-duplicate hash, text-OCR-free lettering checks as in critique-methodology section 4 | $0 | none |
| 2 | `taste/golden.jsonl` + calibration harness (leave-one-out, planted defects, order-swap) | $0.20-0.40 per full run of VLM calls | paid-stage authorisation (already required) |
| 3 | Blind comprehension read, then pairwise Swiss tournament, cross-family VLM judge, "neither" allowed, max 3 images/call, rationale-first schema | $0.05-0.30 per decision tier (ledger-anchored in critique-methodology) | stage + cap |
| 4 | CPU embedding spike: FashionSigLIP (+ DINOv2): novelty, diversity, nearest-owner-neighbour retrieval | $0, ~1.5-2 GB disk, ~1 h build | **owner OK to install torch + download weights (~1.5-2 GB)** |
| 5 | Linear probe on embeddings as an *advisory* "closer to positives or negatives" flag; CV by category; reported with CI | $0 | none beyond item 4 |
| 6 | Optional: LAION aesthetic head (CLIP-L ~1.7 GB) as a polish floor; ImageReward for prompt-adherence; compare both on the golden set, keep only if they separate known negatives from positives | $0, +2-4 GB | separate owner OK; decide after item 4 and a golden-set result |
| 7 | Viewer one-click labels + reason; prediction ledger; per-edition drift check | $0 | none |

Not recommended now: HPSv3 (7B GPU), VisionReward (19B), ArtiMuse (licence unknown), PickScore/MPS (licence unclear), pyiqa (non-commercial per README), any reward-model optimisation, multi-agent debate, fine-tuning.

Critical-failure caveats: (a) every scorer is blind to the owner; run it on the golden set first, not on production; (b) embeddings measure similarity, not quality; (c) all licence reads are for *code and weights* only; outputs of evaluators are not shipped, so commercial risk is limited to those used in a commercial product pipeline, but record the licence in the registry before adopting; (d) the golden set has ~8 positives mostly caps, so agreement may reflect category rather than taste.

## 8. Open items (cheap)
1. Owner decision on item 4 (install + ~2 GB download).
2. Confirm licences by reading LICENSE files directly: open_clip, ArtiMuse repo, MPS weights, Pick-a-Pic dataset, pyiqa (PolyForm vs MIT conflict).
3. Read the full Undertone and Diversity-Collapse papers if the personalised-judge or debate decisions become contentious (abstracts only so far).
4. Nature version of co-scientist not read; Elo evidence is vendor blog (S).
5. Verify the 2025-26 absence of QD-for-creative-text work with a second search before claiming it.

## Sources
V: github.com/MizzenAI/HPSv3, THUDM/ImageReward, THUDM/VisionReward, Kwai-Kolors/MPS, tgxs002/HPSv2, yuvalkirstain/PickScore, christophschuhmann/improved-aesthetic-predictor, thunderbolt215/ArtiMuse, chaofengc/IQA-PyTorch, mlfoundations/open_clip; huggingface.co/yuvalkirstain/PickScore_v1, google/siglip2-base-patch16-224, facebook/dinov2-base, Marqo/marqo-fashionSigLIP; thunderbolt215.github.io/ArtiMuse-project; arxiv.org/abs/2512.11883, 2604.13305, 2604.19786, 2604.01504, 2605.14761, 2609.27110; icml.cc/virtual/2026/77869.
S: arXiv 2310.13032, 2404.15794, 2403.07182, 2605.09781, 2502.14074, 2606.13221, 2606.09409, 2509.09702, 2507.19002, 2507.08350, 2604.18005, 2601.09609, 2503.17126, 2505.16245, 2602.06013, 2605.19776; github.com/EQ-bench/creative-writing-bench; HF Qwen3.5-4B-Creative-Writing-Judge; DeepMind/Google co-scientist blogs; Meta DINOv3 licence page (excerpts).

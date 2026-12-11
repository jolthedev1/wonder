# Image model selection by medium (research, 2026-12-11)

Scope: image-output models on OpenRouter today, what public evidence says each is good or bad at by medium, and a proposed routing order. This complements `image-craft-capabilities.md` (edit/reference mechanics, recipes) and `creative-models.md`; it does not repeat their tables. Rights remain governed by `model-terms.md`.

Tags: **[official]** vendor or OpenRouter catalogue/docs. **[reported]** independent benchmark or credible third-party test. **[anecdotal]** single review, vendor-adjacent blog, or my inference. Every tag carries a source and the date the page was read (all 2026-12-11 unless stated). No paid calls were made. Nothing here is a finding about Wonder's own outputs; only blind pairwise tests on Wonder briefs settle routing.

## 1. Catalogue facts (OpenRouter, [official], read 2026-12-11)
Sources: https://openrouter.ai/api/v1/images/models (67 models) and per-model `/endpoints` JSON.

| id | price (per image unless stated) | refs | resolution / ratios | notable params |
|---|---|---|---|---|
| openai/gpt-image-2.6-sunburst / -flare | tokens: $8/M text in, $5/M img in, $30/M img out (same for both) | 0-16 | no res enum; 15 ratios | quality, output_compression, `complexity` passthrough |
| google/gemini-nano-banana-3 | $1.5/M in, $7.5/M out, $30/M img out | 0-14 | 1K/2K/4K/8K; 14 ratios incl 1:8, 8:1 | background transparent |
| microsoft/mai-image-2.7 (-flash) | $5/M in, $8/M img in, $34/M out (flash $10/M out) | 0-5 | 8 ratios | web_grounding |
| black-forest-labs/flux-3-1-image | low 1K $0.0075 ... high 4K $0.14 | 0-10 | 1K-4K (6 tiers); 16 ratios incl auto | quality low/high; passthrough mask, bounding_boxes, grounding |
| black-forest-labs/flux-3-image | 1K $0.048, 2K $0.10, 4K $0.607 | 0-10 | 768-4K | grounding |
| black-forest-labs/flux.2-pro / -flex / -max | $0.03 / $0.06 / $0.07 per MP | 0-8 | 9-10 ratios | steps, guidance (only family exposing guidance) |
| bytedance-seed/seedream-5-5 | $0.02 (high-res $0.035) | 0-10 | 1K-2K; 18 ratios | layer_decomposition |
| bytedance-seed/seedream-5-0-pro | $0.045 (high-res $0.09) | 0-14 | 1K-2K | seed |
| krea/krea-2-large / -medium / -medium-turbo | $0.06 / $0.03 / $0.015 (+ style refs, moodboards surcharge) | 0-1 | 1K only; 9 ratios | image_style_references, moodboards, creativity, intensity, complexity, movement |
| krea/k3-edit | 1K $0.03, 2K $0.06, +$0.02 per input | 1-8 | 1K-2K | regions, regional_edit, preserve_references |
| recraft/recraft-v4.1 / -pro | $0.035 / $0.21 | 0-1 | ~1K / ~2K; 12 ratios | style, controls, text_layout |
| recraft/recraft-v4.1-vector / -pro-vector | $0.08 / $0.30 | 0-1 | SVG | style, controls |
| recraft/recraft-v4-styles (+pro, +vector) | $0.035 (+pro $0.10, vector $0.05) + $0.005/request | 1-10 required | 12 ratios | style_id, style_match, controls |
| meta/muse-image | $0.01 | 0-10 | 27 ratios | reasoning_strength, tool_enablement |
| minimax/minimax-h3-image | tokens ($3.8/M out) | 0-16 | 1K-4K; 24 ratios | |
| qwen/qwen-image-3 / -3-pro | $0.03 / 1K $0.04, 2K $0.075 | 0-3 | 1K-2K | |
| tencent/hy-image-v3.5-preview | $1.6/M tokens | 0-20 | 1K-4K | |
| x-ai/grok-imagine-image-2.0 | 1K low $0.04 ... 2K medium $0.08 (+$0.01 input) | 0-5 | 1K-2K | quality |
| sourceful/riverflow-v2.6-pro | $0.13 / 2K $0.15 / 4K $0.17 | 0-10 | 1K-4K | font_inputs |

New since `image-craft-capabilities.md`: nothing structural; Nano Banana 3 (created 2026-12-08) now lists 8K, FLUX 3.1 (2026-12-03) is the newest BFL tier. Google says Nano Banana 3 generates natively at 1K/2K and *upscales* to 4K/8K [official, https://blog.google/innovation-and-ai/models-and-research/gemini-models/nano-banana-3/, 2026-12-08], so "8K" is upscale, not native detail.

## 2. What the leaderboards say (and what they cannot)

**Artificial Analysis text-to-image (Overall, no as-of date on page)** [reported, https://artificialanalysis.ai/text-to-image/arena/leaderboard-text]: 1 GPT Image 2.6 Sunburst 1266; 2 GPT Image 2.6 Flare 1228; 3 GPT Image 2.5 Sunburst 1227; 5 Nano Banana 3 1212; 6 MAI-Image-2.7 1206; 8-9 FLUX 3.1 Image Fast/Quality 1186/1183; 13 Grok Imagine 2.0 1167; 17 Seedream 5.5 1133; 18 Muse Image 1126; 27 Qwen-Image-3.0-Pro 1091; 30 H3-Image 1065; 37 Krea 2 Large 1034; 40 Recraft V4.1 Utility 1026; 44 FLUX.2 flex 1024; 76 HunyuanImage 3.5 Preview 969. Standard Recraft V4.1, Recraft styles and Riverflow 2.6 are not listed.

**Artificial Analysis image editing (Overall)** [reported, https://artificialanalysis.ai/image/leaderboard/editing]: 1 MAI-Image-2.7 1217; 2 GPT Image 2.6 Sunburst 1211; 3 GPT Image 2.6 Flare 1207; 5 Nano Banana 3 1189; 9 FLUX 3.1 Quality 1170; 11 Seedream 5.5 1157; 18-19 H3-Image 1134/1131; 20 Muse 1131; 26 Grok Imagine 2.0 1116.

**LMArena/Arena text-to-image, dated Dec 8, 2026** [reported, https://arena.ai/leaderboard/text-to-image and category pages]: Overall 1 GPT-Image-2.5 Sunburst 1429, 2 GPT-Image-2.6 Sunburst 1415, 5 MAI-Image-2.7 1377, 7 Nano Banana 3 1356, 9 Grok Imagine 2.0 1317, 12 Seedream 5.5 1296, 15 Muse 1265. Category top-15s are near-identical in order:
- Photorealistic & Cinematic: GPT family 1-5, MAI-2.7 6, Nano Banana 3 7, Seedream 5.5 10 (1311). https://arena.ai/leaderboard/text-to-image/photorealistic
- Art: GPT-2.5 Sunburst 1422, MAI-2.7 4th (1391), Nano Banana 3 drops to 9th (1308), Seedream 5.5 10th (1306), Seedream 5.0 Pro 15th. https://arena.ai/leaderboard/text-to-image/art
- Portraits: GPT family 1-5 (1468-1424), MAI-2.7 6, Nano Banana 3 7. https://arena.ai/leaderboard/text-to-image/portraits
- Text rendering: GPT-2.5 Sunburst 1466, MAI-2.7 5th, Nano Banana 3 7th. https://arena.ai/leaderboard/text-to-image/text-rendering
FLUX, Recraft, Krea, Qwen and Ideogram are outside the Art top 15 (ranks not shown in what I could read).

**img.ly text reliability (26 models, 8 exact-string tasks, 24 runs each; no date)** [reported, https://img.ly/ai-benchmarks/findings/text-reliability/]: 11 models scored a perfect 5.00, including FLUX.2 pro, FLUX 3 Klein, GPT Image 2.5 Flare, Grok Imagine 2.0, Muse, Nano Banana 2.1, Qwen Image 3.0 and Recraft V4.1. GPT 2.5 Sunburst 4.96, Seedream 4.5-5.0 4.88-4.92. Its own recommendation: keep headlines as editable layers, not baked text.

**OpenRouter showcase benchmarks** (https://openrouter.ai/benchmarks/media/images/...): categories include painting, flat vector, style switching, posters, patterns; the pages say "nothing on this page is scored" and most models carry an undefined "Pass" label. Useful as a free visual gallery for an art director agent; not evidence of ranking. [official, no scores]

**Interpretation for Wonder** [anecdotal, my inference]: (1) Arena "Art" is broad user prompts, dominated by the same polished models as Photoreal; it does not measure authenticity of a print or painting medium. (2) Preference arenas reward finish and prompt adherence, which correlates with the glossy house style Wonder is trying to escape. (3) Text rendering is solved enough at the top that it no longer differentiates, and Wonder sets all lettering in code anyway. So leaderboards are good for picking a *competent* tier; medium authenticity must come from Wonder's own blind pairwise tests, reference conditioning and finishing recipes.

## 3. Per-model evidence by medium

**GPT Image 2.6 Sunburst / Flare (OpenAI).** Description: "dense compositions, text-heavy layouts, edits that keep details consistent" [official, OpenRouter catalogue]. #1 AA T2I, #2-3 AA edit, top 2 every Arena category [reported, above]. Sunburst slow (~2m15s/image) and wins 7 of 10 AA use cases [anecdotal, https://hermes-ai.net/news/openai-s-gpt-image-2-6-flare-and-sunburst-top-every-image-leaderboard/ via search snippet]. A single 9-model test: 161/180 overall, tied best on photoreal skin/light (19/20) and on ukiyo-e (19/20), but "drifted into glowing gradients on flat illustration" and added unprompted logos [reported but vendor-run, ImagineArt, https://www.imagine.art/insights/best-ai-image-generators, 2026-11-25]. Weak on clean flat vector/logo graphics and occasional missed text detail [anecdotal, https://myclaw.ai/blog/images-2-6-review, 2026-11-06]. Warm/golden default tint [anecdotal, prior note in image-craft-capabilities.md]. Verdict: strongest generalist and dense-scene/illustration coherence; watch gradients in flat media and ensure no invented logos.

**Nano Banana 3 (Google).** Official claims: richer lighting, finer textures, object-isolated edits, layers (background/objects/text), hex recolour, multi-reference style consistency, SynthID + C2PA on every output; no benchmarks published [official, Google blog 2026-12-08]. AA T2I #5, AA edit #5; Arena overall #7 but Art #9 [reported]. Prior generation (2.1) best on glass, liquid, reflections in ImageArt test [reported, vendor-run]. Verdict: precise local edits and studio materials; comparatively weaker on "art" prompts; SynthID/C2PA is a provenance plus for publishing.

**MAI-Image-2.7 (Microsoft).** #1 AA editing, #6 AA T2I, #4 Arena Art (ahead of Nano Banana 3) [reported]. ~$35/1,000 images, Flash ~$10/1,000 (Microsoft estimate) [reported via secondary coverage, https://magica.com/news/microsoft-mai-image-2-7-preview-rankings]. Public preview. Only 5 refs. Verdict: strong editing and art-category candidate at low cost; rights/terms still UNVERIFIED in model-terms.md.

**FLUX 3.1 Image (BFL).** Released 2026-12-03; 3 s at 1 MP, multi-reference compositing; vendor claims quality above Nano Banana 2.1 [reported via secondary coverage, https://unite.ai/black-forest-labs-releases-flux-3-1-image-with-4k-editing, https://www.producthunt.com/posts/1342326; BFL post not read]. AA T2I #8-9, edit #9-10 [reported]. FLUX 3 tied best on photoreal and won flat vector (19/20) in the ImagineArt test; weak hands [reported, vendor-run]. Cheapest frontier-tier price ($0.0075-0.03 at 1-2K) [official]. Verdict: best value photographic and flat-graphic draft/final; check hands.

**Seedream 5.5 (ByteDance).** AA T2I #17, edit #11; Arena Art #10 [reported]. Output "breaks from the uniform composition and lighting look" of Nano Banana and GPT Image; film-stock names steer it well; does not hold face identity from references [anecdotal, https://www.mindstudio.ai/blog/seedream-5-5-image-model-review, 2026-12-02]. "Most authentic art-style result" (ukiyo-e 19/20) but darker, flatter night/portrait shots [reported, vendor-run ImagineArt]. Native RGBA and layer decomposition [official param; reported]. Verdict: the best-evidenced *anti-house-style* option for print traditions and cinematic drafts at $0.02.

**Krea 2 Large / Medium / Turbo.** Official: Large best for "photorealism, raw textures, motion blur"; Medium for illustration, anime, painting and expressive styles; Turbo for fast expressive illustration; style refs (up to 4 with strength), moodboards, Creativity (Raw/Low/Medium/High) and Intensity/Complexity/Movement sliders [official, https://www.krea.ai/docs/user-guide/features/krea-2.md]. Note OpenRouter exposes only 1 input reference plus passthrough style params. Kittl review (Large): style fidelity 4.6, surface quality 4.6, skin realism 3.8, lighting 3.8, text 4.2; "best-in-field" style transfer, weaker on multi-constraint control and set consistency [reported, https://www.kittl.com/blogs/kittl-review-krea-2/, 2026-07]. AA T2I #37 [reported]. Verdict: low leaderboard rank but the most explicit controls for texture and for staying close to an owner reference; worth testing for analogue/painting media where the polish arenas reward is not wanted.

**Recraft V4.1 / V4 Styles.** Official: V4.1 "most expressive, built for exploration"; Utility = flat light, front-facing, simple scenes; Vector = editable SVG; claims better candid people and illustration styles [official, https://www.recraft.ai/docs/recraft-models/recraft-v4-1]. Styles family requires 1-10 style references and "reproduces the reference's rendering" [official, OpenRouter]. Text 5.00 [reported, img.ly]. ImagineArt test: 124/180, "graphic and design-oriented, weak on photography", ignored the reference photo in editing [reported, vendor-run]. Verdict: vector and reference-styled illustration only; not photography.

**Muse Image (Meta).** Agentic (reasons, searches, can write code for charts) [official catalogue]. Arena #15, AA T2I #18, edit #20; text 5.00 on img.ly but reviewers report garbled small text, uncanny realism, weak long edit chains [anecdotal, https://www.eesel.ai/blog/meta-muse-image-review]. Verdict: fine as $0.01 draft explorer; not a final.

**Grok Imagine 2.0 (xAI).** Arena #9 overall, Art 1331 / Cartoon 1353 / Photoreal 1315 per model page snippet [reported, arena.ai via search]; "consistent, punchy product and portrait shots", ignored reference in edit test [reported, vendor-run]. Verdict: untested candidate for cartoon/comic media.

**Qwen 3, MiniMax H3, Hunyuan 3.5 preview, Riverflow 2.6.** Qwen AA #27-28; H3 AA edit #18-19 with 16 refs; Hunyuan AA T2I #76 (East Asian-traditions hypothesis UNVERIFIED); Riverflow: no independent medium evidence [reported].

## 4. Evidence by medium (summary)
- **Photorealism / portrait:** GPT 2.6 > MAI-2.7 ≈ Nano Banana 3 > FLUX 3.1 > Seedream 5.5 on preference [reported]. Preference ≠ Wonder's analogue look.
- **Film-like finish:** no benchmark exists. Seedream 5.5 (film-stock prompting, non-uniform look) and Krea 2 Large (raw textures, grain, low dynamic range) are the only models with even anecdotal support [anecdotal]. Deterministic recipes (kodachrome, portra, trix, bloom) matter more than the model.
- **Illustration / print media:** Arena Art favours GPT and MAI [reported]; one vendor test favours Seedream 5.5 and GPT 2.6 for ukiyo-e and FLUX 3 for flat vector [reported, single test]. Recraft Styles is the only purpose-built reference-style tool [official]. Halftone, hatching and registration should be done by code regardless (see traditions.json `model_notes`).
- **Text rendering:** largely solved at the top tier [reported]; irrelevant to Wonder because code sets type.
- **Reference / edit fidelity:** MAI-2.7, GPT 2.6, Nano Banana 3, FLUX 3.1 lead AA editing [reported]; Seedream 5.5 poor at face identity [anecdotal]; Recraft and Grok ignored references in one test [reported, vendor-run].
- **Composition control:** GPT 2.6 and Nano Banana 3 best at multi-constraint prompts [anecdotal, Kittl comparison note]; Krea sliders give explicit complexity/movement control [official].
- **Animals / anatomy:** hands remain a failure point for FLUX 3 [reported]; no animal-specific ranking found (OpenRouter animals page is unscored).
- **Style range:** broadest evidence for GPT 2.6 and MAI-2.7 (Art category); Seedream 5.5 and Krea 2 are the "different-looking" options.

## 5. Proposed routing update (for the owner/learning loop to accept; routing.json NOT edited)
Principle: draft on a cheap, *different-looking* model; finalise on a stronger model conditioned on the chosen draft; always finish with a recipe where the medium has one. Confidence: L = low (single vendor test or inference), M = medium (consistent leaderboard plus official claim). All rows need one blind pairwise test on a Wonder brief before adoption.

| medium | draft | final | confidence / note |
|---|---|---|---|
| analogue colour photograph | seedream-5-5, flux-3-1-image (low) | flux-3-1-image (high), krea-2-large | L; add Seedream for its non-uniform look; recipe portra/kodachrome |
| black-and-white photograph | flux-3-1-image, seedream-5-5 | flux-3-1-image, krea-2-large | L; trix recipe does most work |
| studio still life photograph | flux-3-1-image (low), muse | gemini-nano-banana-3, gpt-image-2.6-sunburst | M; Nano Banana materials/reflections reported strong |
| architectural photograph | flux-3-1-image | flux-3-1-image, gemini-nano-banana-3 | M (unchanged) |
| documentary reportage | seedream-5-5, flux-3-1-image (low) | krea-2-large, flux-3-1-image | L |
| portrait photograph | muse, flux-3-1-image (low) | gpt-image-2.6-sunburst, mai-image-2.7 | M on preference; Nano Banana 3 as alt |
| editorial fashion photograph | flux-3-1-image (low) | gpt-image-2.6-sunburst, mai-image-2.7, gemini-nano-banana-3 | M; garment refs need 5+ refs (MAI max 5) |
| woodcut / linocut, engraving, pen and ink | flux-3-1-image | recraft-v4-styles (with owner plates), gpt-image-2.6-sunburst | L; code recipes linocut/engraving decide |
| ukiyo-e print | seedream-5-5 | gpt-image-2.6-sunburst, seedream-5-5 | L (single vendor test) |
| storybook gouache | krea-2-medium, recraft-v4.1 | gpt-image-2.6-sunburst, recraft-v4-styles | L; watch GPT gradients; gouache recipe |
| mid-century poster | recraft-v4.1 | recraft-v4.1, gpt-image-2.6-sunburst | L (unchanged) |
| risograph / screenprint / vector emblem | recraft-v4.1-vector, flux-3-1-image | recraft-v4.1-vector | M (unchanged); FLUX 3 flat vector reported strong |
| paper collage | seedream-5-5 (layers) | gemini-nano-banana-3 (layers, transparent bg) | M; both have official layer features |
| typographic poster | code | code (plate from any) | unchanged |
| cyanotype | flux-3-1-image | flux-3-1-image | unchanged; recipe decides |
| cinematic still | seedream-5-5, flux-3-1-image | gpt-image-2.6-sunburst, gemini-nano-banana-3 | L |
| painting traditions (new) | krea-2-medium, seedream-5-5 | mai-image-2.7, gpt-image-2.6-sunburst | L; Arena Art basis |
| comic / cartoon (new) | grok-imagine-image-2.0, krea-2-medium-turbo | gpt-image-2.6-sunburst | L |
| edit tier (default) | — | mai-image-2.7, gpt-image-2.6-sunburst, gemini-nano-banana-3 | M; AA edit top 3 |

Cost note: GPT 2.6 and MAI-2.7 are token-priced; Arena's cost view puts GPT 2.5 at ~$0.04 and MAI-2.7 at ~$0.03 per image [reported]. Use ledger costs before escalating.

## 6. Could not verify
- No as-of date on Artificial Analysis pages; Arena category data below rank 15 not readable.
- No independent, medium-specific benchmark (woodcut, engraving, film emulation, gouache) exists that I could find; all medium claims for print traditions rest on one vendor-run test (ImagineArt ranks its own model) or on vendor docs.
- BFL, OpenAI and Microsoft primary announcement pages for FLUX 3.1, GPT Image 2.6 and MAI-2.7 were not read; details come from catalogue text and secondary coverage.
- Hunyuan 3.5, MiniMax H3, Riverflow 2.6: no medium evidence found.
- GPT warm tint and Nano Banana "glossy" default remain anecdotal.

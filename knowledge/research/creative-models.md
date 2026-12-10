# Creative model shortlist for Wonder benchmarks (research, 2026-12-10)

Tags: **V** = read on a primary page this session (OpenRouter public `/api/v1/models`, `/images/models`, `/videos/models`, per-model `/endpoints`, together.ai/pricing, Hugging Face licence line); **S** = search snippet (none used); **M** = memory/inference. No paid calls, no key used. Catalogue snapshot: 474 text-listed models, 78 image-output, 33 video, 4 audio-output. Prices are USD; text = per 1M tokens in/out. "Arena" = `design_arena` Elo in the OpenRouter catalogue (V; a third-party preference ranking, advisory only). "AAII" = Artificial Analysis intelligence index as embedded in the catalogue (V; measures reasoning, NOT creativity). Licence notes: HF licence lines read this session are V; everything else is "unverified, read the model page". Rights for API outputs live in `model-terms.md`; do not re-derive here.

Already used in Stages 1-2 (ledger, V): text claude-fable-5.2, gemini-4-neon, gpt-6.2-sol, kimi-k3.1-pro; image krea-2-large, nano-banana-3, gpt-image-2.6-sunburst, muse-image, flux-3-1-image, recraft-v4.1(-pro)-vector. Everything else below is untested by us.

## 1. (a) Original creative ideation (text)

Principle (from creative-methodology.md): diversity comes from structured inputs plus family pooling; a model that scores high on reasoning (AAII) is not thereby more original. So the benchmark is about **distinctness across families and within-model spread**, with the owner's tests (instantly understood, deep world, desirable) applied by a different-family judge.

| id | lab/family | $ in/out (V) | ctx, created | open? | why it may be creative | needed for |
|---|---|---|---|---|---|---|
| anthropic/claude-fable-5.2 | Anthropic | 8 / 40 | 1M, 2026-11 | no | AAII 65 (top). Already our director on one family; strongest long-form voice/prose. Pricey | roster anchor; premise quality ceiling |
| anthropic/claude-opus-5.5 | Anthropic | 4 / 20 | 1M, 2026-09 | no | Half the Fable price, same family; test whether Fable's premium buys originality | within-family price test |
| openai/gpt-6.2-sol | OpenAI | 2 / 10 | 1M, 2026-11 | no | Current director/researcher; mid price. Baseline we already know converges on one register | control |
| openai/gpt-6.2-astra | OpenAI | 8 / 40 | 1M, 2026-11 | no | Flagship, AAII 62. Only if Sol-vs-Astra price test is wanted | optional |
| google/gemini-4-neon | Google | 3 / 15 | 1M, 2026-11 | no | AAII 62, mid price; a different training lineage to GPT/Claude; also our editor and a video/audio-capable critic | roster; also critic |
| google/gemini-4-hydrogen | Google | 1.5 / 7.5 | 1M, 2026-11 | no | "high-efficiency workhorse", AAII 54; cheap Gemini | cheap-tier Google |
| x-ai/grok-4.7 | xAI | 2 / 6 | 500k, 2026-09 | no | Different lab and, by reputation, looser/edgier tone (M). Cheap output | roster |
| meta/muse-wonder | Meta | 4 / 20 | 1M, 2026-10 | no | Meta frontier reasoning, omni input (V). Name coincidence only; a fresh lineage vs GPT/Claude/Gemini | roster candidate; critic |
| moonshotai/kimi-k3.1-pro | Moonshot | 0.25 / 8.1 (cheapest host; Moonshot direct 2 / 10; Together 2 / 10 V) | 1M, 2026-10 | yes (HF: "Kimi K3.1 Pro License", terms not stated on page, V) | Open-weight, AAII 47. Already used (cost $0.17), so we know its register | roster, open-weight representative |
| z-ai/glm-5.4 | Z.ai | 1.4 / 4.4 | 1M, 2026-12 | yes (licence page 401, unverified) | Native vision, AAII 42; GLM is also base of Aion | open-weight, cheaper |
| qwen/qwen4-max | Alibaba | 1.42 / 4.27 (Together 1.5 / 4.5 V) | 1M, 2026-11 | closed; qwen4-35b-a3b is Apache-2.0 (V) | Different lineage; Chinese-web/cultural priors may yield different premises | roster candidate |
| deepseek/deepseek-v4.1-flash-1017 | DeepSeek | 0.045 / 0.25 (Together 0.30 / 1.20 V) | 1M, 2026-10 | yes, MIT (V, HF) | Near-free: can generate hundreds of premises for the diversity pool; quality floor unknown | cheap-tier, volume sampling |
| mistralai/mistral-large-4-0 | Mistral | 0.7 / 2.1 | 1M, 2026-10 | yes (licence unverified) | European lineage; AAII 26 so weaker reasoning but less RLHF-polished voice (M) | roster candidate |
| minimax/minimax-m4 | MiniMax | 0.8 / 3.1 | 1M, 2026-12 | open-weight flag (V); licence unverified | AAII 47; newest flagship | alt open |
| stepfun/step-5 | StepFun | 1 / 2.7 | 1M, 2026-11 | yes (licence unverified) | Another lineage, cheap | alt |
| sakana/fugu-max | Sakana | 2 / 6 | 1M, 2026-09 | no | Learned multi-agent orchestrator, not one model (V description) | exotic wildcard |

**Creatively specialised / roleplay / fiction-tuned** (catalogue keyword search for roleplay, fiction, storytelling, creative writing; V):
| id | notes | $ in/out | needed for |
|---|---|---|---|
| aion-labs/aion-3.5 | AionLabs "multi-model roleplaying and storytelling system", GLM-based, several specialist models collaborate per generation (V). Likely strong on narrative, tension, characters; weak on structured JSON (M) | 3 / 6, 262k | ideation roster (narrative voice) |
| aion-labs/aion-3.5-mini | Smaller, lower-cost sibling | 0.7 / 1.4 | cheap narrative probe |
| aion-labs/aion-2.0 | DeepSeek V3.2 variant "particularly strong at introducing tension, crises and conflict" (V) | 0.8 / 1.6 | optional older comparison |
| thedrummer/cydonia-24b-v4.1, skyfall-36b-v2, unslopnemo-12b | Open community fiction fine-tunes (Mistral/Nemo bases), 2025 (V). Dated and small; base-model licences unverified | 0.3-0.55 / 0.4-0.8 | only if we want a "de-slopped" small-model extreme; low priority |
Note: no 2026 fiction-tuned open models other than Aion appear in the catalogue (V). Together's catalogue has no creative-specific category (V, pricing page).

**Ideation-benchmark roster (8 models, 6 labs + wildcard)**; cost to generate ~40 short premises each, assuming ~3k tokens in and ~6-10k out incl. low-effort reasoning (M assumption; compute = V prices x that):
| # | model | tier | est. $ per 40 premises |
|---|---|---|---|
| 1 | anthropic/claude-fable-5.2 | frontier | 0.26-0.42 |
| 2 | openai/gpt-6.2-sol | mid (control) | 0.07-0.11 |
| 3 | google/gemini-4-neon | mid | 0.10-0.16 |
| 4 | x-ai/grok-4.7 | mid-cheap, different lab | 0.04-0.07 |
| 5 | moonshotai/kimi-k3.1-pro | open-weight | 0.05-0.08 |
| 6 | aion-labs/aion-3.5 | fiction-specialised | 0.05-0.07 |
| 7 | mistralai/mistral-large-4-0 | economical, EU lineage | 0.02 |
| 8 | deepseek/deepseek-v4.1-flash-1017 | near-free open | 0.003 |
Total about $0.6-0.9 for one pass of all eight. Swap-ins: claude-opus-5.5 (0.13-0.21) for Fable if budget is tight; meta/muse-wonder (0.13-0.21) for Mistral if a 4th frontier lineage is wanted; qwen4-max (0.03-0.05) as a ninth. Design: same verbalised-sampling prompt and the same code-drawn seed tuples for all eight; blind-shuffle premises; judge with a model outside the producing family (Gemini judges Claude/GPT output, Claude judges Gemini, etc.), pairwise, using the owner's three quality tests; also measure set diversity by embedding spread per model (informs only).

## 2. (b) Photography-style image generation

OpenRouter flat per-image prices come from `/images/models/{id}/endpoints` (V). Token-billed models do not publish tokens/image; their per-image figure is M unless Together lists it.
| id | lab | $ per image | notes (V unless M) | arena |
|---|---|---|---|---|
| google/gemini-nano-banana-3 | Google | $30/M output tokens; about $0.04-0.07 (M; Together lists Nano Banana 2 at $0.047, Nano Banana Pro $0.134) | Used Stage 1; 14 refs; 1K-8K; aspect 1:8 to 8:1; AI Studio terms | image rank 3, 1394 |
| microsoft/mai-image-2.7 | Microsoft | $34/M out tokens, $5/M text-in, $8/M image-in; per image unverified (est. $0.04-0.08 M) | New; arena image #2 (1402), imageediting #1 (1342); 5 refs. Flash variant 2.7-flash $10/M out (rank 4, 1378), clearly cheaper | rank 2 |
| sourceful/riverflow-v2.6-pro | Sourceful | $0.13 (2K $0.15, 4K $0.17) | Pricey end. v2.5-pro: arena image #1 (1404), graphicdesign #1 (1469), editing #2. 10 refs, custom fonts. Vendor "owns Results" per terms (model-terms.md) | v2.5-pro rank 1 |
| black-forest-labs/flux-3-1-image | BFL | low 1K $0.0075, high 1K $0.015, high 2K $0.03, high 4K $0.14 | Used Stage 1; cheapest quality tier with 10 refs; flux-3-image $0.048-0.10 (1K-2K); flux-3-image-klein $0.009-0.014 | n/a |
| bytedance-seed/seedream-5-5 | ByteDance Seed | $0.02 (high-res $0.035) | New; 10 refs; rights unverified (model-terms.md) | n/a |
| meta/muse-image | Meta | $0.01 | Used Stage 1; cheap control | n/a |
| openai/gpt-image-2.6-sunburst (and -flare) | OpenAI | token-billed; GPT Image 2 = $0.053 on Together (V) | Used Stage 1; 16 refs; sunburst vs flare variants undocumented in catalogue | n/a |
| x-ai/grok-imagine-image-2.0 | xAI | low 1K $0.04, medium 1K $0.06, medium 2K $0.08 | New, 5 refs; different lineage (M: looser content policy) | n/a |
| krea/krea-2-large | Krea | $0.06 (medium $0.03, medium-turbo $0.015) | Used; style refs/moodboards; commercial tier terms unclear | n/a |
| open-weight: black-forest-labs/flux.2-klein-4b | BFL | $0.014/MP BFL, $0.001/MP AkashML | HF licence line: Apache-2.0 (V, "open weights for commercial use"); small and old (2026-01) | rank 15 |

**Photography benchmark roster (5, spans cheap to pricey):**
1. google/gemini-nano-banana-3 (mid, known control)
2. microsoft/mai-image-2.7 (new, top-2 arena; est. $0.04-0.08)
3. sourceful/riverflow-v2.6-pro ($0.13, pricey end)
4. black-forest-labs/flux-3-1-image, quality high, 2K ($0.03)
5. bytedance-seed/seedream-5-5 ($0.02), or meta/muse-image ($0.01) if one known cheap control is preferred
Cost for 20 prompts each at ~2K: about $0.6 (NB3, M) + ~$1.0 (MAI, M) + $3.0 (Riverflow, at 2K $0.15) + $0.6 + $0.4 = **about $5-6**; 10 prompts each is about **$2.5-3**. Fixed protocol: the same 10 prompts written by agents (not Claude Code), one render per model, blind pairwise judging by a different-family VLM plus the owner's eye on the winners. Rights caveat: MAI (Azure), Seedream and Riverflow carry unverified or restrictive output terms (model-terms.md); treat as experimental output until the owner clears them.

## 3. (c) Illustration / graphic image generation (vintage Barrier, apparel miniatures)
- **recraft/recraft-v4.1 family** (V price per image): v4.1 $0.035, v4.1-pro $0.21, v4.1-vector $0.08, v4.1-pro-vector $0.30, v4.1-flash $0.007 (text only), v4-styles $0.035 (styles-pro $0.10, 10 style refs +$0.005/ref), utility $0.035. Native SVG output suits embroidery/screen-print-ready art. Recraft terms: API user owns assets (model-terms.md). Needed for: apparel graphics, Barrier panels, vector comparison.
- **sourceful/riverflow-v2.5-pro / v2.6-pro** ($0.13): arena graphicdesign #1 (1469) and logo #1 (V). Custom-font passthrough but Wonder applies type by code anyway.
- **microsoft/mai-image-2.6** ($38/M out tokens): arena graphicdesign #2 (1388), logo #2; **gemini-3.1-flash-image** ($60/M out tokens): graphicdesign #4 (1319). Both V rankings.
- **gemini-nano-banana-3 / gpt-image-2.6**: strong general illustration with up to 14-16 reference images (so the owner's references can be passed as pictures).
- **Ideogram 4.0 $0.06 and Ideogram 3.0 $0.06** (Together price, V): typography-led design; not on OpenRouter list. We never let models draw lettering, so low priority. Together also lists FLUX.2 [pro] $0.03, Seedream 5.0 Lite $0.035, Qwen Image 2.0 Pro $0.075 (V).
- Cheap experiments: recraft-v4.1-flash ($0.007), qwen-image-3 ($0.03 at 1K; Alibaba terms unverified, model-terms.md says do not use for apparel yet).
Comparison: 6-8 identical illustration briefs (miniature cap emblem, vintage poster panel) across Recraft v4.1 / v4.1-pro, Riverflow 2.6, MAI 2.6, NB3, gpt-image-2.6, FLUX 3.1; est. $2.

## 4. (d) Image editing / reference conditioning
Max reference images (V from `/images/models`): gpt-image-2.x 16, minimax-h3-image 16, nano-banana-3 14, seedream-5.x 10-14, flux-3-1 10, flux-3-image 10, muse-image 10, riverflow-pro 10, krea k3-edit 8, flux.2-pro/max 8, MAI 5, grok-imagine 5, recraft-v4 styles 10 (v4.1 only 1). Edit-specific arena: mai-image-2.7 #1 (1342), mai-image-2.7-flash #3 (1328), riverflow-v2.5-pro #2 (1332), gemini-3-pro-image #5 (1277), flux.2-pro 1161.
Shortlist for the edit/consistency tests: nano-banana-3, gpt-image-2.6-sunburst, mai-image-2.7-flash (est. cheap), flux-3-1-image, riverflow-v2.6-pro, krea/k3-edit ($0.02-0.07 per edit, V), seedream-5-5. Tests: (1) recolour/restyle a garment from supplier mockup photos (supplier facts stay "needs confirmation"); (2) character consistency across 6 scenes from 3 refs; (3) reference-as-taste (owner's cap images as style refs, without copying). Open-weight edit: flux.2-klein-4b (4 refs, Apache-2.0, V) is the only freely licensed option seen; run locally later if wanted (no download now).

## 5. (e) Video
Per-second prices from `/videos/models` (V). Typical 5 s test clip in brackets.
| id | $/s | notes |
|---|---|---|
| google/veo-3.1 | 0.20 silent, 0.40 with audio (4K 0.40/0.60) | 4-8 s only, 16:9/9:16; premium audio+video ($3.2 per 8 s with audio) |
| google/veo-3.1-fast | 0.08-0.10 silent, 0.10-0.12 audio at 720p/1080p | good mid benchmark |
| google/veo-3.1-lite | 0.03-0.05 silent, 0.05-0.08 audio | cheapest Google (together.ai lists Veo 3.1 Lite $0.05 per lowest-res video) |
| google/gemini-omni-1.2-flash | ~0.07 at 720p with audio, 0.10 default, 0.02 at 360p, 0.21 at 4K | native video generation and editing, up to 15 s; text/image/video in |
| bytedance/seedance-2.5 and -flash, 2.0 and -fast/-mini | token billed ($10.7/$7/$5.6/$3.5 per M video tokens); $/s unverified | strong refs (video/audio in), up to 30 s; Together lists Seedance 2.5 at $0.115 per lowest video (V); rights unverified |
| runway/gen-4.5 | 0.12 | 2-10 s; runway/aleph-2 (video edit) 0.28/s, min $0.56 |
| black-forest-labs/flux-3-1-video | 0.10 (low 720p) to 0.41 (4K high) | 5-20 s, audio, up to 8 mixed refs; BFL terms |
| x-ai/grok-imagine-video-1.5 | 0.08 / 0.14 / 0.25 (480p/720p/1080p); -lite 0.02 / 0.03 / 0.14 | 1-15 s; image refs; cheapest "lite" for drafts |
| alibaba/happyhorse-1.1 / wan-3.0 / happywan | 0.099-0.128 / 0.05-0.20 / 0.05-0.20 | Alibaba terms unverified (do not use for commercial) |
| minimax/hailuo-3 / hailuo-3-max | 0.13 / 0.05-0.08 | 5-15 s; terms unverified |
| tbc/mischief-1 | 0.005-0.01 | cheapest; unknown lab, treat as wildcard |
Video benchmark (animate one approved still, 5 s, same motion brief): veo-3.1-fast ($0.5), gemini-omni-1.2-flash (~$0.4), seedance-2.5-flash (est. under $0.5, M), flux-3-1-video (~$0.5-1), runway gen-4.5 ($0.6), grok-imagine-video-1.5-lite ($0.15). About $3 per brief across six. Audio-native outputs matter for the sound question below. Video is deferred beyond the first edition per owner priority; test only after stills are strong.

## 6. (f) Audio / sound
- **Music**: google/lyria-3-pro-preview $0.08 per song, lyria-3-clip-preview $0.04 per 30 s (V catalogue description; token price shows 0). Takes text + image; preview status, SynthID and commercial terms unverified. Only music-output models on OpenRouter besides OpenAI speech (V).
- **Speech/voice-over**: openai/gpt-audio $2.5/$10 plus $32/$64 per M audio in/out tokens; gpt-audio-mini $0.6/$2.4 plus $0.6/$2.4 per M audio (V). Together TTS: Kokoro-82M $4 per M characters (open weights, 82M; licence M: Apache-2.0, unverified), Qwen3 TTS 12Hz 1.7B $20/M chars, Cartesia Sonic-3 $65/M chars (V).
- **Sound effects / ambience**: no dedicated SFX model in the OpenRouter catalogue or Together pricing (V). Options: video models that generate synchronized audio (veo-3.1 audio tiers, seedance-2.5, gemini-omni, flux-3-1-video, hailuo-3, grok-imagine-video) and strip the audio track, or deterministic mixing from licensed samples. Mark as a gap; do not invent.
- Benchmark: one lyria clip x 6 mood prompts ($0.24), gpt-audio-mini voice-over x 3 ($<0.05), compare against audio extracted from veo-3.1-fast/gemini-omni clips. Critics with audio input: google/gemini-4-* and meta/muse-wonder only (V).

## 7. (g) Vision critics (must differ in family from the producer; see critique-methodology.md)
| id | $ in/out (V) | modalities in | notes |
|---|---|---|---|
| google/gemini-4-neon | 3 / 15 (flex 1.5 / 7.5) | text, image, audio, video | current critic; AAII 62; cannot judge Google (Nano Banana, Veo, Lyria) output fairly |
| google/gemini-4-hydrogen | 1.5 / 7.5 | text, image, audio, video | cheap screening critic |
| anthropic/claude-fable-5.2 / opus-5.5 / sonnet-5.5 | 8/40, 4/20, 2/10 | text, image | judge Google/GPT/open image models; no video/audio |
| openai/gpt-6.2-sol / terra | 2/10; 1/5 (gpt-6.1-terra) | text, image | judge Gemini/Claude outputs; no video |
| moonshotai/kimi-k3.1-pro | 0.25 / 8.1 | text, image, video | cheap, open-weight, video-capable |
| qwen/qwen4-max | 1.42 / 4.27 | text, image, video | AAII 43 |
| z-ai/glm-5.4 | 1.4 / 4.4 | text, image, video | AAII 42 |
| meta/muse-wonder | 4 / 20 | text, image, video, audio, PDF | omni; independent lineage |
| minimax/minimax-m4 | 0.8 / 3.1 | text, image, video | |
| elorian/glimpse | 0.6 / 3 | text, image, video | "visual reasoning in the physical world" (V); small-lab wildcard |
| mistralai/mistral-large-4-0, x-ai/grok-4.7 | 0.7/2.1; 2/6 | text, image | alt families |
Critic benchmark (cheap): the existing 15 owner labels as ground truth (critique-methodology.md plan, about $0.2 per model on 20 pairs, M), candidates gpt-6.2-sol, claude-opus-5.5, kimi-k3.1-pro, qwen4-max, glm-5.4, gemini-4-hydrogen. Pairwise, blind to premise, fixed question set. Reminder: ranking taste is weak across all VLMs (VAB result noted in critique-methodology.md); use them for comprehension and defect screening.

## 8. What I could not verify (do not rely on)
- Per-image price for token-billed models (NB3, MAI, GPT Image): flat figures above are M except Together's V list prices for older versions.
- Licences: V only for DeepSeek V4.1 Flash (MIT), Qwen4-35B-A3B (Apache-2.0), FLUX.2-klein-4B (Apache-2.0), Muse Spark Open ("Muse Model License": attribution "Built with Muse Spark Open" for commercial products; notice duty above $20M revenue, V). Kimi K3.1 Pro licence name only; GLM-5.4 page 401. Everything else unverified; for hosted API use, terms differ from weights licence (see model-terms.md).
- The OpenRouter `design_arena` and AAII numbers come from the catalogue JSON; their methodology was not read, so use them only to choose what to test.
- Aion's internals, Sakana Fugu performance, and fiction-quality of any model are unmeasured: that is exactly what the ideation benchmark tests.

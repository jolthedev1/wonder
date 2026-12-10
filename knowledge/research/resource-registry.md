# Wonder resource registry (researched 2026-12-10)

Method: web pages only (GitHub READMEs, Hugging Face cards, search summaries). Nothing installed or downloaded.
"V" = read on the primary page this session. "S" = secondary/search summary only. "M" = from model memory, UNVERIFIED (treat as a lead, re-check before use).
GitHub pages often did not show last-commit dates through the fetcher; "date n/s" = not shown. Licences below are not legal advice; read the LICENSE file before any commercial use.
Verdicts: ADOPT / HOSTED-ROUTE / CANDIDATE / DEFER / REJECT.
Key rule for Wonder: code licence and weights licence are different things; apparel = commercial, so non-commercial weights are experimental-only (see `model-terms.md`).

## 0. Headline findings
1. FLUX.2 weights split: klein 4B = Apache-2.0 (commercial OK); klein 9B and dev = FLUX Non-Commercial (V). Hosted klein 4B is on OpenRouter (S, ~$0.014/first MP, created 2026-01-14). Use hosted route for 9B/dev/pro only through the provider's commercial terms.
2. Remotion needs a paid Company License for orgs over 3 people (free up to 3 incl. one-person companies; AI agents do not count as seats) (V). HyperFrames (Apache-2.0, HTML to MP4, agent-native skills) is the licence-clean alternative (V).
3. Higgs Audio: v2/v2.5 research-style licence, v3 research/non-commercial, tokenizer has 100k-MAU clause (S). REJECT for commercial audio. ACE-Step 1.5 is MIT (V), local-only needs GPU.
4. Virtual try-on / garment generators are mostly non-commercial or unclear: OpenTryOn CC BY-NC 4.0 (S); IMAGDressing weights non-commercial (S); IMAGGarment/HiGarment/MagicClothing licences unverified. FASHN VTON 1.5 code Apache-2.0, weights licence not stated (V) and a hosted FASHN API exists (V).
5. Embroidery: Ink/Stitch is GPL-3.0 and needs Inkscape (V): fine as a separate tool run, never link it into Wonder code. ZigZag (Apache-2.0, SVG to PES/DST/EXP/JEF/VP3, has MCP) is the better fit but young (V). Apliiq digitises itself after first order and limits online orders to 5 thread colours (S); we must still never invent supplier facts.
6. Marqo-FashionSigLIP/CLIP (Apache-2.0) beat FashionCLIP 2.0 on all reported retrieval benchmarks (V): the right embedding model for novelty/similarity and catalogue search.
7. SAM 3 is under a custom Meta "SAM License" (commercial OK with conditions, not Apache) (S). BiRefNet MIT is the simpler matting choice (S).
8. Public-domain archives: Met Open Access is CC0 with a JSON API and CSVs (V); check per-object rights elsewhere. Qwen-Image / Z-Image / FireRed-Image-Edit are Apache-2.0 families; Qwen image models are on OpenRouter (S).

## 1. Vector and graphics

| Tool | What / status | Licence (code / weights) | Compute | Verdict |
|---|---|---|---|---|
| VTracer | Raster to SVG (colour, photo, pixel art); Rust core, `pip install vtracer` (pyo3). Release date n/s. (V) | MIT / n/a | CPU, trivial | ADOPT. Deterministic tool for logo/print-art tracing; pairs with art-direction tools. |
| SVGO | SVG optimiser, Node. (M) status unverified | MIT / n/a | CPU | ADOPT (verify current version). Cheap clean-up of generated SVG. Simpler alt: none needed. |
| resvg | Rust SVG renderer, CLI/lib; 1,293 commits, 4.3k stars; no Python bindings noted (V) | Apache-2.0 OR MIT | CPU | ADOPT as the deterministic SVG rasteriser (CLI subprocess). Alt: CairoSVG (M, unverified). |
| Inkscape | Full vector editor, CLI actions. (M) | GPL-2+ | CPU | ADOPT as an external CLI tool only (boolean ops, text-to-path). No linking. |
| FontTools | Python font library (subset, instancing, glyph outlines). (M) unverified this session | MIT | CPU | ADOPT. Needed for exact lettering, text-to-outline in brand.py. |
| Clipper2 | Polygon clipping/offsetting (C++/Python bindings exist). (M) | Boost | CPU | CANDIDATE. Only if we need robust offsets/knockouts for print/embroidery geometry; shapely may be enough. |
| Satori | HTML/CSS to SVG (Vercel), Node. (M) | MPL-2.0 | CPU | DEFER. Useful for OG/social cards; viewer needs none now. |
| OmniSVG | VLM SVG generator, text/image-to-SVG; 1.1 weights Dec 2025, OmniLottie news Mar 2026; 17 GB (3B/4B) to 26 GB (8B) VRAM (V) | Apache-2.0 / weights licence not stated (check HF cards); MMSVG dataset CC BY-NC-SA | GPU heavy | DEFER. No hosted route found; experimental icon generation only. |
| StarVector | Image/text to SVG VLM. GitHub URL guessed returned 404; not verified (M) | unverified | GPU | DEFER (unverified). |

Simpler alternative for most vector needs: ask a text model to write SVG directly and render with resvg, trace with VTracer.

## 2. Embroidery and manufacturing

| Tool | What / status | Licence | Verdict |
|---|---|---|---|
| Ink/Stitch | Inkscape extension, SVG to PES/DST etc.; needs Inkscape; no clear headless route (V); releases not shown | GPL-3.0 | CANDIDATE. Best-known digitising engine; GPL means external process/manual only. |
| ZigZag (simpsoka/zigzag) | Rust desktop embroidery editor, SVG to PES/DST/EXP/JEF/VP3, built-in MCP for agents; 122 commits (V) | Apache-2.0 (code) | CANDIDATE. Check stitch quality on our own artwork before relying on it. Last-commit date n/s. |
| Apliiq docs | Estimated stitch counts by artwork size; their artwork team digitises after first order and pricing steps by stitch count (e.g. +$2 at 20k, +$6 at 30k); online orders up to 5 thread colours; patch artwork by emailing vector files (S) | n/a | USE AS REFERENCE ONLY. Record facts as "per Apliiq help centre, needs confirmation". Never invent colours/print areas/prices. No contact authorised. |

Design rule from the docs: embroidery art = few flat colours, bold shapes, no gradients; keep under ~15-20k stitches (supplier limits vary: Gooten 15k, others lower; none is Apliiq's) (S).

## 3. Fashion understanding and garment tools

| Tool | What / status | Licence (code / weights) | Verdict |
|---|---|---|---|
| Marqo-FashionCLIP / FashionSigLIP | Fashion embeddings; SigLIP version best on 7 datasets (text-to-image recall 0.231 vs 0.163 for FashionCLIP 2.0) (V). Latest cite Aug 2024 | Apache-2.0 | ADOPT (CPU-feasible). Novelty/similarity and catalogue retrieval. Informs, never auto-rejects. |
| FashionCLIP (patrickjohncyh) | Original; HF card showed no licence in my fetch (S) | unverified | REJECT in favour of Marqo (verified Apache-2.0). |
| Fashionpedia | Fashion attribute/segmentation dataset and ontology (M) | Annotations CC BY 4.0 (M); images Flickr/mixed rights (M). UNVERIFIED | CANDIDATE as a vocabulary/taxonomy for critics, not training data for commercial output. |
| FASHN VTON 1.5 | Maskless try-on, ~2 GB weights, bf16 Ampere+ GPU; hosted FASHN API (V) | Apache-2.0 / weights not stated | HOSTED-ROUTE candidate (confirm terms of their API). Only needed once there are real garment mock-ups. DEFER now. |
| OpenTryOn | Try-on toolkit (tryonlabs), v0.0.2 Dec 2025 (S) | CC BY-NC 4.0 (S) | REJECT for commercial; wrappers only. |
| IMAGGarment / HiGarment / MagicClothing / IMAGDressing | Garment-conditioned generation/sketch-to-garment (ICCV25/AAAI-era papers) (S) | IMAGDressing code commercial-OK but weights non-commercial research only (S); others unverified | REJECT/DEFER. Research quality, weights unfit for commercial path; sketch-to-garment is covered by modern edit models. |
| Grounding DINO | Open-vocab detection (S: Apache-2.0; NVIDIA sells a commercially licensed TAO version) | Apache-2.0 / check weights | CANDIDATE. For auto-cropping garments/print regions in QA. |
| SAM 3 | Concept segmentation; released Nov 2025 (S) | Meta SAM License (custom: commercial OK, no military/nuclear, termination on suing Meta, export limits) / same | CANDIDATE (GPU; also on hosted platforms such as Roboflow). |
| BiRefNet | Background removal/matting (S) | MIT / MIT (check each checkpoint); on fal.ai | ADOPT (hosted or local small GPU). Simpler alt: rembg (M). |
| DWPose | Whole-body pose (M); also bundled in FASHN under Apache-2.0 (V) | Apache-2.0 (M for repo) | CANDIDATE. Only for pose-controlled generation. |
| RefControl (thedeoxen) | LoRAs fusing a reference image with control (pose/depth/lineart/canny) for FLUX.2 klein and FLUX.1 Kontext, ComfyUI workflows; 4 commits, date n/s (V) | Apache-2.0 LoRAs; base-model licence applies (klein 4B Apache; 9B/Kontext-dev non-commercial) | CANDIDATE. Interesting for consistent garment/character with klein 4B; needs ComfyUI+GPU. Very young. |

## 4. Image and photo

| Tool | What / status | Licence (code / weights) | Compute / route | Verdict |
|---|---|---|---|---|
| FLUX.2 (BFL) | dev 32B; klein 4B, 9B (distilled 4 steps; Base 50). klein announced 2026-01-15 (V) | Apache-2.0 / klein 4B Apache-2.0; klein 9B & dev FLUX Non-Commercial (V); outputs/hosting terms not stated on card (read LICENSE.md) | klein 4B ~8 GB VRAM; hosted: OpenRouter lists klein 4B plus flux.2 pro/flex/max pages (S). Together listing not found (S) | HOSTED-ROUTE. Use paid hosted models for commercial; 9B/dev local = experimental only. |
| Z-Image (Tongyi-MAI) | Turbo (8 steps, 16 GB), Base released 2026-01-27; Omni-Base and Edit "to be released" at time of README (V) | Apache-2.0 repo; weights licence not stated on README (verify HF) | Fits 16 GB; hosted route not confirmed | CANDIDATE. Strong Apache-licensed generator if weights are Apache; check whether Edit has shipped since. |
| Qwen-Image / Edit | Qwen-Image-2512 (Dec 2025), Edit-2511 (Dec 2025), Layered; Qwen-Image-2.0 announced Feb 2026 (V). OpenRouter lists newer Qwen Image 3 / 3 Pro / 2.1 (S, naming inconsistent) | Apache-2.0 stated (V) for 2512/2511; newer hosted models proprietary (assumed) | OpenRouter yes (S); Together "launching soon" (S) | HOSTED-ROUTE. Check the live OpenRouter model list; slugs/prices change. |
| FireRed-Image-Edit | Editing model, arXiv 2602.13344; fal and Replicate host it (S) | Apache-2.0 code and weights (S, HF card) | GPU or fal | CANDIDATE. Compare against Qwen-Edit in a cheap pairwise test. |
| Diffusers | HF inference library (M) | Apache-2.0 | n/a | DEFER (self-hosting deferred). |
| ComfyUI | Node graph runner; needed by RefControl (V) | GPL-3.0 (M) | GPU | DEFER (self-hosting deferred). |
| PortraitAes | Aesthetic-assessment VLM, fine-tuned from Qwen3.5-9B; paper 2026-10-04; JSON scores in six dimensions + reasons (V) | Apache-2.0 card, but weights "subject to upstream Qwen3.5-9B licence" (V) | 9B VLM GPU | CANDIDATE as input only. Wonder rules prefer prose critics and pairwise comparison; use for techniques/rubrics, not as a gate. Portraits only. |
| CameraQ | Search found nothing (S) | unverified | | UNVERIFIED. Not located; ask owner for the link. |
| IQA-PyTorch (pyiqa) | Metrics collection (NIQE, MUSIQ, CLIPIQA, etc.) (M) | Mixed, repo Apache-2.0 / per-metric weights vary (M) | CPU/GPU small | CANDIDATE for cheap technical-sanity signals (blur/noise). Not taste. |
| OpenColorIO | Colour management (M) | BSD-3 | CPU | DEFER; relevant only for ACES/video colour pipelines. |
| libvips | Fast image library, pyvips (M) | LGPL-2.1+ | CPU | CANDIDATE for large-image tiling/resizing (print files). Pillow suffices now. |
| Pillow | Image Python lib (M) | HPND | CPU | ADOPT (already default). |
| ImageMagick | CLI image toolkit (M) | ImageMagick licence (Apache-like) | CPU | ADOPT as optional CLI for conversions/colour profiles. |

## 5. Film and sound

| Tool | What / status | Licence | Verdict |
|---|---|---|---|
| LTX (LTX-2 / 2.3 / 2.5) | Audio+video DiT with synchronised sound; LTX-2.5 recommended; ~66 GiB of files, fp8/offload options; console.ltx.video API (V) | Code Apache-2.0; weights under "LTX-2.x Community License" (terms not read: check revenue threshold) | HOSTED-ROUTE via LTX API or aggregators; confirm terms first. Local = heavy GPU, deferred. |
| HyperFrames (heygen-com) | HTML/CSS/JS to MP4, headless Chrome + FFmpeg, Node 22.19+; agent skills, CLI; ~98k stars; releases section empty (V) | Apache-2.0 | ADOPT/CANDIDATE: likely the best deterministic titles/credits/typography-in-motion engine. Run a small spike. |
| Remotion | React video renderer. Licence FAQ (V): free for individuals/non-profits and orgs up to 3 people; larger orgs need Company License; Creators $25/mo/person, Automators $0.01/render with $100/mo min; AI agents are not seats; LLM-generated-code services allowed but users cannot upload their own code | Source-available custom licence | REJECT for now (cost + licence nuance); HyperFrames covers need. Revisit if React tooling matters. |
| Motion Canvas | TS programmatic animation (M) | MIT (M) | DEFER. Unverified; overlaps HyperFrames. |
| Blender | 3D/VSE/compositing, headless Python (M) | GPL-3 (our outputs are ours) | CANDIDATE for later 3D/mock-up scenes; heavy. |
| FFmpeg | Encode/mux/filters (M; also required by HyperFrames) | LGPL/GPL depending on build | ADOPT (CLI). Core of every video step. |
| OpenTimelineIO | Edit-decision interchange (M) | Apache-2.0 (M) | DEFER. Own simple JSON edit list is simpler until we need NLE round-trips. |
| PySceneDetect | Cut detection; v0.7.4 on 2026-12-05 (V) | BSD-3-Clause | ADOPT for critic prep (shot boundaries of generated video). |
| ACE-Step 1.5 | Music generation incl. cover, repaint/edit, stem separation; XL 4B DiT variants Apr 2026; runs <4 GB to 20 GB VRAM by config (V) | MIT code and weights (V/S); model card says generated music may be used commercially, training data claimed licensed/royalty-free (project claim only) | CANDIDATE. Best commercially clean music option found; local GPU only, no hosted route confirmed. |
| Higgs Audio (Boson) | Expressive TTS; v2 renamed Higgs TTS 2; v3 4B (S) | Weights research/non-commercial, tokenizer 100k MAU clause, v3 non-commercial (S) | REJECT for commercial. |
| Other audio understanding | Whisper-family ASR (M, MIT), Qwen audio/omni models and Gemini via OpenRouter can listen to audio for critics (M; confirm per model) | various | CANDIDATE: use a different-family hosted multimodal model as the audio critic. Unverified which OpenRouter models accept audio today. |

## 6. Web and design

| Tool | What / status | Licence | Verdict |
|---|---|---|---|
| Shopify Horizon | Shopify's flagship free theme; 4.1.3 July 2026 reported (S) | Shopify theme licence (check) | DEFER (commerce deferred). Best base when the time comes. |
| Dawn | Older reference theme; last known 15.3.0 and ~July 2025 update (S) | MIT (M) | DEFER. |
| Theme Check | `shopify theme check` linter (S); noisy translation errors after Horizon 3.5.0 reported | MIT (M) | DEFER. |
| anthropics/skills frontend-design | Anthropic skill steering away from generic UI (S) | Apache-2.0 (M) | ADOPT for the local viewer and future editorial site; zero cost. |
| Impeccable (pbakaus) | Design skill: 24 commands (critique, audit, polish, typeset...), 62 deterministic "AI slop" rules, no API key needed, Chrome extension; 5,136 commits; started from Anthropic's skill (V) | Apache-2.0 | CANDIDATE: use the deterministic detector and audit on the viewer. Skill commands are a Claude Code aid; fine because they touch tooling, not creative content. |
| Playwright | Browser automation + screenshots (M) | Apache-2.0 | ADOPT: render viewer/web pages for critic screenshots and regression checks. |
| axe-core | Accessibility engine (M) | MPL-2.0 | ADOPT (with Playwright) when a public site exists. |
| Lighthouse | Perf/a11y audit (M) | Apache-2.0 | DEFER until a site exists. |

## 7. Creative knowledge (public-domain / open archives)

| Source | Rights | Notes |
|---|---|---|
| Met Open Access | CC0 for public-domain works' images and basic data; JSON REST API (Collection API v2 page), CSV dumps; ~492k images (V) | ADOPT as primary textile/costume/object reference. Filter to `isPublicDomain`. |
| Cooper Hewitt | Collection data CC0 on GitHub; images and API rules vary by object; API key needed (M, UNVERIFIED this session) | CANDIDATE: strong on textiles/wallpaper/design. Verify per-image rights. |
| LACMA | Open-access public-domain images via Collections site/Github data dump (M, UNVERIFIED) | CANDIDATE (costume and textile collection is excellent). Verify. |
| Others to evaluate | Art Institute of Chicago API (CC0 data, PD images, M), Rijksmuseum (CC0 for PD works, M), Smithsonian Open Access (CC0, M), Wikimedia Commons (per-file licence), Biodiversity Heritage Library (PD plates, M), NYPL (PD digitised, M), Europeana (varies) | All UNVERIFIED: confirm rights per source before use. |
| Fashionpedia | See section 3 | Vocabulary only. |

Rule: reference use (agents look at images for inspiration) is lower risk than reproducing a public-domain artwork on garments; record provenance either way. Public-domain work from a museum is not always "free of other rights" (trademarks, photographer claims in some jurisdictions).

## 8. Techniques worth learning without adopting the dependency
- Photographic intelligence (PortraitAes, pyiqa, photography literature): structure, composition, tone, image quality, theme/style, emotion as separate critic dimensions; intent-conditioned judgement (what kind of picture was this meant to be?). Write into critic role prompts; do not score numerically.
- Cinematic composition: shot size ladder, lens/aperture/ISO vocabulary, lighting ratio and motivated light, 180-degree rule, eyeline match, rule of thirds vs deliberate symmetry, colour scripting per scene, shot-reverse-shot, J-/L-cuts. Provide as a knowledge file for the director agent.
- Editing: cut on action, match cut, rhythm and cutting to beat, shot-length variance, holding on faces, ending on strongest frame. Detect cuts with PySceneDetect so critics can see edit rhythm.
- Foley / sound sync: sync points to picture, hard effects vs ambience bed vs score vs foley layers, room tone, ducking under voice/dialogue, audio-visual onset alignment, loudness targets (LUFS) via FFmpeg `loudnorm`. All achievable with FFmpeg and a small timing JSON.
- Garment/print craft: flat colour separation, minimum line weights, embroidery fill vs satin, underlay, push-pull, stitch-density economics; these come from supplier docs and Ink/Stitch documentation (read, do not install).
- Fashion semantics: use Fashionpedia categories/attributes and Marqo embeddings to build a "this reads as a garment" check.
- Reference-fusion control (RefControl idea): keep identity from a reference while following pose/edge maps; reproduce conceptually with Kontext-style edit models via hosted APIs.

## 9. Open questions to resolve next (cheap)
1. Read FLUX klein 9B/dev LICENSE.md and BFL API terms re outputs and hosted use.
2. Read LTX-2.x Community License (revenue threshold, outputs).
3. Confirm Z-Image weights licence and whether Edit/Omni-Base shipped.
4. Fetch live OpenRouter image/audio model list (slugs, prices, audio-input support).
5. Check dates and licences for StarVector, Cooper Hewitt, LACMA, Fashionpedia, Motion Canvas, OpenTimelineIO, Clipper2, Satori, IQA-PyTorch, CameraQ (not verified here).
6. Find the Apliiq "how to prepare artwork for custom embroidery" article text and record exact limits as "per Apliiq help centre; needs confirmation".
7. Small, free, CPU-only spikes (no paid inference): VTracer + resvg round trip; Marqo-FashionSigLIP embeddings (download of ~hundreds of MB needs owner OK); HyperFrames hello-world.

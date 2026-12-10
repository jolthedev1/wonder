# Photography, film and sound: craft, diagnostics, critics (2026-12-10)

Tags: V = read on a primary page or in our own files this session. S = search summary / secondary page. M = model memory, UNVERIFIED lead. Pricing and model names move monthly: re-check on the provider page before any spend. No paid calls, installs or downloads were made for this note. This is capability/knowledge for Wonder's agents; it contains no production creative content.

## 0. What the Stage 3 images show (V, viewed P14_hero, P42_hero; read vis_*.json prompts)
- Prompts are long, specific, and mostly good as scene descriptions. The pictures are technically clean yet share an "AI look": evenly sharp everywhere, saturated and clarity-boosted, symmetric/clean light, clone-like repetition (P42's five receding camels are near-identical, evenly spaced), flat tonal range with no real darks or film-like highlight roll-off, objects tidily separated (a rule we wrote into the prompts: "separate, clear silhouettes"), plastic-looking surfaces.
- P14 (high oblique wide angle): strong idea read and scale, but wide-lens stretching on figures at frame edge, faces/hands small and generic, all pupils equally lit and equally posed: no hierarchy of attention beyond the red cardigan.
- Requested ratios (3:2, 2:1) are not honoured: hero, scene1 files are all 1296x1616 (V, PIL). Either the provider ignores aspect text or we crop. Test this first: it is a composition-control cause that prompt wording cannot fix.
- Prompt style so far = long descriptive prose that also prescribes layout ("upper left clean sky for finishing", "keep gaps between heads"). Layout rules in prose partly cause the diagrammatic, catalogue-like feel. Hypothesis, to be tested in section 3.
- Owner verdicts (V, owner_taste.md): wants charm, imagination, broad appeal; judged on comprehension from the image alone; critics were too generous. Photographic polish alone is not the goal.

## 1. Photographic craft, as editorial photographers think and brief

### 1.1 How professionals brief (M, standard practice)
A commission is a picture editor's brief, not a lens list: (a) the one-sentence job of the picture ("what must the reader feel/understand in two seconds"), (b) the moment (decisive instant, what just happened, what happens next), (c) the point of view and distance (where the viewer stands and why: witness, participant, voyeur, surveyor), (d) light as the main actor, (e) a short set of references (mood boards of 3-6 frames, each with a note on what to borrow: "the light, not the subject"), (f) constraints. Directors/DPs additionally block the frame: foreground / midground / background, where the eye enters, travels, rests. Fashion briefs add styling: silhouette, fabric behaviour, colour story, fit/wear imperfection. Treat these as the ordered fields of Wonder's photography brief.

### 1.2 Craft elements and what each does
| Element | Principle | AI-specific note |
|---|---|---|
| Camera position | Height changes the relationship: eye level = equal, low = heroic/childlike scale, high = overview/diagram (M). Move the camera before changing the lens. | Models default to roughly eye-level, centred, slightly above. Say where the camera stands and what it can see behind itself. |
| Focal length / perspective | Wide (24-28mm) exaggerates depth and distorts edges; 35mm = reportage; 50mm natural; 85-135mm compresses planes, isolates subject, flatters faces (M). | Models respond to lens numbers weakly and inconsistently: they learned "85mm f/1.4" as a look (shallow depth, blur) more than as geometry. Describe the effect ("planes stacked and compressed", "shot from across the street with a long lens") alongside the number. |
| Subject placement and hierarchy | One dominant element, one secondary, the rest supports. Thirds, diagonals, leading lines, frame-within-frame, deliberate symmetry (Wes Anderson-style) all work if chosen on purpose (M). | Models over-use centre and even distribution. Specify the hierarchy ("the eye lands on X first, then Y") and an off-centre anchor. Avoid "evenly spaced" (clone look). |
| Scale cues | A tiny human in a huge space needs a familiar-size object nearby; scale comedy depends on ordinary objects (V: our brand principle of familiarity transformed). | Models mis-scale when two sizes are prompted; check tool sizes and hands. |
| Light | Direction (side/back/top), quality (hard/soft), colour temperature (golden hour, blue hour, tungsten vs daylight mix), ratio (key:fill), motivated sources. Great editorial pictures usually have one clear key and real shadow (M). Rim/back light separates subject; overcast = soft but flat; mixed colour temperature feels filmic and real. | The most reliable lever. Name the source and its direction ("low sun from camera left through a half-open door, shadow falling across the table"), not "cinematic lighting". Ask for real darkness: models fear shadows. |
| Colour grade | Limited palette beats full-range; 2-3 hues plus a neutral; complementary or analogous schemes; skin kept natural; shadows tinted slightly, highlights rolled off (M). | Say what palette and what film-like treatment, then finish deterministically in code (section 4). |
| Atmosphere | Haze, steam, dust, rain, breath, backlit particles add depth layers and tactility (M). | Over-used by models (fog everywhere); P42 brief wisely bans blizzard haze. Use specific, motivated atmosphere. |
| Styling / wardrobe | Wear and imperfection (creases, scuffs, repairs, hand-knit irregularities) make fashion credible; clothes should fit the world, not the catalogue (M). | Say what is worn and how it is worn: collar half up, sleeves pushed, mud on boots. |
| Material realism | Specular behaviour (matte wool vs glossy glaze), micro-texture, believable wear, contact shadows where objects touch (M). | Ask for few, named, tangible materials; models smooth skin and fabric by default. |
| Depth | Foreground element out of focus, subject sharp, background layered and separated by light or tone; aerial perspective (M). | Say what is soft and what is sharp. A foreground "intruding" element often adds the missing photographic feel. |
| Negative space | Space where the eye rests; lets type/finishing sit (editorial cover logic) (M). | Our "leave clean sky for finishing" does this but must be placed deliberately, not as an afterthought. |
| Finishing | Real photographers dodge/burn, grade, add grain, crop, retouch. Nothing straight out of camera is published (M). | Our pipeline has zero finishing now; that alone explains part of the "AI look". |
| The decisive moment | The best editorial images capture a gesture mid-action with an incomplete, readable story (Cartier-Bresson idea, M). | Prompt for the instant before/after, an off-model glance, mid-gesture, not a posed lineup. |

### 1.3 How image models respond to which direction (mostly M; verify with our own test, section 3)
1. Descriptive scene language (who/where/what/light) is understood best by all families; long prose works on LLM-text-encoder models (GPT-image, Gemini image, Qwen, FLUX.2-class), weaker on older CLIP-style encoders (M).
2. Photographic jargon: strong on look-tokens (shallow DoF, film stock names, "35mm", "Kodachrome"), weak on exact geometry. Film-stock/photographer-style names reliably move grade and grain; living photographers' names raise IP/ethics issues, so use descriptive style language instead (M).
3. Reference images: powerful for palette, light mood, texture and styling; risk of copying subject or composition. Say what to borrow ("same colour palette and soft north light, new subject"). Edit-capable models take multiple references (M for specific limits).
4. Composition control: prose alone is weak at exact layout and aspect ratio. Stronger options: an explicit aspect-ratio API parameter (check each provider; our files suggest it is ignored or cropped, V), a rough sketch/blocking image or crude 3D/greybox render passed as a reference to an edit-capable model, inpainting/outpainting for adding sky space, or generate larger and crop deterministically (cheap and reliable).
5. Over-long prompts: many constraints dilute attention and produce "checklist" pictures. Negative lists ("No lettering, logos...") sometimes plant the very thing (M); test with and without.
6. Cheap models often fail on logic of the joke (V lessons.md: extra arms, roper missing the cloud). That is a model/logic cause, distinct from photography.

## 2. Diagnostic experiment: why are the photographs poor?
Goal: separate causes at minimum cost, WITHOUT Claude Code judging aesthetics. Claude Code sets up inputs and records observations; Wonder's critic agents (non-Claude vision model) and the owner judge. Owner authorisation of stage + cap is required before running (OWNER HOLD in CLAUDE.md).

### 2.1 Causes and what separates them
| Cause | Signature | How isolated |
|---|---|---|
| Concept | Idea itself not photographable or not instantly readable | Same brief, all models, simple/plain direction: all fail alike = concept |
| Direction (what we ask) | Result obeys brief but looks like a catalogue | Compare style A vs B on the same model |
| Prompt construction | Layout dictation, negative lists, length harm result | Style A long-prescriptive vs style B short-photographic |
| Model | Same prompt, different families, different quality/logic | Model axis |
| Reference conditioning | Refs help or cause copying | Add 1 reference variant on best 2 models only |
| Composition control | Ratio ignored, subject not where requested | Record delivered size, check placement |
| Post-production | Raw looks "AI", finished looks real | Same image raw vs finished (free, no model call) |
| Critic | Critic verdict disagrees with owner | Compare critic vs owner on same pairs |

### 2.2 Design
- 4 controlled briefs, each a different photographic problem, written from existing Stage 3 worlds (reuse the editor-approved bible text; do not write new creative content): (1) establishing wide environment with tiny figures (scale/depth/light); (2) intimate portrait or two-person scene (faces, hands, expression, lens compression); (3) detail/still life of one material-rich object (material realism, DoF); (4) action moment mid-gesture with a funny logic requirement (comprehension, physical interaction).
- 4-5 models, different families, at least one cheap and one flagship: pick from the current OpenRouter/fal list (resource-registry sec 4: Gemini image, GPT image, FLUX.2 variants, Qwen-Image, Seedream-class). Exact slugs/prices must be fetched live (open question 4 in registry).
- 2 direction styles per brief, same content, same seed/size where supported:
  - Style A "layout prose": the current Stage 3 style (long, geometry-prescriptive).
  - Style B "photographer's brief": 5-7 lines: the job of the picture, camera position and effect of lens in plain words, one named light source and direction, palette of 3 colours, one imperfection per material, one decisive-moment cue; no negative list; aspect ratio via parameter and, if ignored, generate and crop.
- Count: 4 x 5 x 2 = 40 images. At 0.02-0.08 USD per image (S/M; check live) = about 0.8-3.2 USD. Cap the run at 3.00 and run cheap models first; flagship only on briefs 1 and 4 if the cap is tight. One optional reference-conditioning arm (2 models x 2 briefs x 1 style B = 4 images, ~0.3 USD).
- Post arm (free): apply the deterministic finish (section 4) to the best 8 raws; no model cost.
- Critic arm: one cross-family critic (Gemini-class if producers are not Gemini) does blind pairwise comparison on a contact sheet per brief (see section 5): about 4-8 calls, est. 0.1-0.3 USD (S, lessons.md: one critic ~0.12). Then the owner ranks the same sheets in the viewer. Total expected 1.5-4 USD; propose cap 4.00.

### 2.3 Observations to record (per image, in a JSON line in the experiment folder; no numeric taste scores)
- Provenance: model slug, style, seed, prompt, delivered pixel size vs requested ratio, latency, cost.
- Mechanical checks (code): aspect ratio delivered, mean/percentile luminance, clipped highlight and crushed shadow fractions, saturation mean, sharpness map uniformity, near-duplicate regions (clone detection), face/hand count mismatch if cheap detector available.
- Blind read (cheap vision model, before premise): "what is going on?" and "is this a photograph or generated?" and what gave it away.
- Critic prose: ranked pairs, "which would you publish/hang", and the specific reason in photographic terms.
- Owner: pick-best and reject-all per brief, free-text reason, 1 line.
- Attribution rule afterwards: if all five models fail a brief in style B = concept/brief; if style B > style A on 3+ briefs = prompt construction; if one model wins on all = model; if finished > raw on most = post-production; if critic and owner disagree on 2+ of 4 = critic calibration; if aspect ratio is ignored by some models = composition-control tooling.
- Record the result in lessons.md as diagnosis, not rescue.

## 3. Deterministic post-production (free, Python/Pillow/NumPy; ImageMagick CLI optional) 
Tools: Pillow (HPND), NumPy/SciPy/OpenCV-class libs (M; check licences, OpenCV is Apache-2.0 M). All are available without model calls.
| Step | What | Risk |
|---|---|---|
| Crop / reframe | Crop to target ratio on a rule (thirds, safe areas for type); render multiple crops for a critic | Cuts important detail; deciding crop by taste is a creative decision, so crop on explicit art-director coordinates, not Claude Code's eye |
| Grain | Luminance-weighted monochrome or colour grain, finer than pixel size, scaled to output size; adds photographic texture | Visible banding on webp compression; too strong looks fake; do after resize |
| Tone curve | Gentle S-curve, lift blacks slightly, roll highlights | Can crush skin/clip; apply moderately; keep a raw copy |
| Colour grade | Split-toning (cool shadows, warm highlights), selective saturation reduction, 3D LUT (.cube, via ImageMagick or own code, M) | Global grade can fight the palette the art director chose; one "look" for all editions becomes house style, violating "no single palette" |
| Local contrast / clarity | Reducing AI over-clarity: slight blur on large frequencies is as useful as sharpening | Halos |
| Vignette | Gentle radial darkening | Cheap-looking if visible; keep under ~15% |
| Chromatic aberration / lens softness | Tiny edge fringing, corner softness to mimic optics | Gimmicky; can read as filter |
| Perspective correction | Keystone fix (homography) on architecture for straight verticals | Distorts content; only with explicit corner points |
| Depth/halation | Light bloom on highlights (blur + screen blend) | Muddies fine detail; subtle only |
| Dither before 8-bit save | Avoids gradient banding in skies | none |
| Resize/sharpen for output | Lanczos then mild unsharp | Over-sharpening revives the AI look |
Rules: finish is an editor-approved parameter set per edition (palette-aware), logged in state; always keep the unfinished master; finish must be reversible and recorded; never use post to hide failures (CLAUDE.md: do not rescue weak outputs). The finishing step is also an experimental arm (2.2), so we learn whether it helps before enabling it. Wordmark/titles remain code-applied (V CLAUDE.md).

## 4. FILM: a 5-10 second cinematic piece

### 4.1 What makes a short piece work (M, standard film craft)
- One idea, three beats: setup (the situation readable in the first second), build/anticipation (something is about to happen; a look, a pause, a held object), payoff (the gesture or reveal), optional button (a reaction or a held final frame). Ten seconds only supports one turn.
- Physical interaction is the believable part: contact, weight, force transfer (a hand lifting a cup and the liquid following). Hosted models are weakest here; plan shots where interaction is minimal or hidden by framing.
- Camera movement serves the beat: a slow push-in builds anticipation; a locked-off frame suits deadpan humour (matching Wonder's "complete seriousness"); handheld implies documentary; avoid showy orbits that expose model drift (M).
- Pacing: let the first 1-2 s breathe; put the payoff in the last third; leave 0.5-1 s of held final frame for the logo/outro and for cutting.
- Sound sync: audio is half of the impact. Hard sync points (a thud, a splash) should land on the visual contact frame (a few frames either side; audio slightly late reads as wrong more than slightly early, M); room tone and ambience first; score restrained; short silence before the payoff increases effect.
- Frame one is the hero still: image-to-video from an approved photograph keeps art direction.

### 4.2 Hosted video models in general terms (S; verify live)
Families available through first-party or aggregator APIs: Google Veo 3.x (native audio; Gemini API roughly 0.40 USD/s standard, 0.10 USD/s Fast, 0.05 Lite at 720p, S invideo/json2video Aug 2026), Kuaishou Kling 3.x (roughly 0.09-0.17 USD/s, S), Runway Gen-4.5 (about 0.12 USD/s via credits, S), Luma Ray (credit-based, a 5 s clip from 0.15 to 1.20 USD by resolution, S), ByteDance Seedance 2.x (0.18-0.30 USD/s depending on host, S), plus LTX (audio+video, Community License, V in registry), Wan-family open models (M). Aggregators (fal, Replicate, Runway, OpenRouter if listed) disagree on price; resolution and audio toggle change cost several-fold. Commercial-use terms differ per provider and output ownership clauses must be read before any customer-facing use (open question; also see `model-terms.md`).

### 4.3 Image-to-video vs text-to-video (M)
- Image-to-video (I2V): preferred. Keeps composition, palette, characters and the grade already approved; fewer wasted generations; the prompt only needs motion + camera + sound. Risks: model drifts from the start frame over time, textures melt, characters morph.
- Text-to-video (T2V): more freedom and more luck; identity and brand consistency suffer; used only for exploration.
- First/last frame conditioning (offered by several providers, M) gives control of the payoff pose; test it.
- Always prompt motion in plain physical language: who moves, what the camera does, what stays still; say "locked camera" when wanted.

### 4.4 Validation plan and costs (assuming authorisation; all numbers S/M and to be re-priced)
1. Choose 2 approved still images (one with figures, one environment/animal).
2. Run 5 s I2V on 3 models x 2 clips = 6 clips, 720p, no audio first: Fast/low-price tiers at about 0.1-0.2 USD/s = 3-6 USD worst case; use Veo Fast, Kling, Seedance or whichever aggregator is cheapest. Cap 6.00.
3. Pick the best 1-2; run one 8-10 s with native audio if offered (about 1-4 USD).
4. Free steps: PySceneDetect (BSD, V) to check no accidental cuts; extract 8 frames evenly with FFmpeg to a contact sheet for a vision critic; compute frame-difference and optical-flow metrics for jitter/drift.
5. Critic (cross-family model that accepts video, or the frame sheet + audio transcript) judges the questions in 5.3.
Total expected 5-12 USD for a decisive answer; do not run without owner cap.

### 4.5 Failure modes to log (M)
Morphing identities and extra limbs; texture crawl; liquids and cloth physics wrong; unwanted camera moves or cuts; characters turning to stare at camera; text/logos appearing (apply typography in code); duration/resolution limits; slow-motion default look; loops that do not resolve; audio hallucinated to wrong events; end frame mismatching start frame; watermark on lower-tier outputs (check each provider).

## 5. SOUND

### 5.1 Design principles (M)
- Layers: room tone/ambience bed (continuous, establishes place), spot effects/foley (sync to action), occasional sweetener (subtle low hit for payoff), optional music. Ambience carries realism; most amateur AI clips fail by lacking it.
- Foley: cloth movement, footsteps, props contact: record fewer, clearer events; slightly exaggerate those that carry the joke.
- Music: for a ten-second piece, music is optional and often harmful to deadpan; if used, a simple motif or a single sustained texture, ending cleanly.
- Mix: dialogue-less piece: ambience at about -30 to -26 LUFS-ish under effects, effects peak below -3 dBTP; duck ambience around hits; leave headroom; fade in 100-300 ms, fade out 300-800 ms (M).
- Silence is a tool: drop the bed for 0.3-0.6 s before the payoff.

### 5.2 Hosted and open audio models (S/V)
- Video-to-audio / foley: MMAudio (research model; licence not confirmed in search, S) and commercial APIs offering video-to-sound; Veo 3.x and LTX generate audio natively (S, V registry). ElevenLabs Sound Effects (S: priced about 0.12 USD/min on one aggregator; one comparison article claims film/TV/large-game rights need an Enterprise plan, unverified).
- Music: ACE-Step 1.5 MIT (V registry; local GPU), Stable Audio Open: sources conflict between Stability Community License (commercial under 1M USD revenue, S) and earlier non-commercial wording; treat as unclear until the LICENSE file is read. Higgs Audio = REJECT (V registry).
- Libraries: Freesound has per-file CC0/CC-BY/CC-BY-NC licences (M): CC0 and CC-BY only, record attribution; BBC/other archives vary (M, verify).
- Audio critic: needs a model that accepts audio input (unverified which OpenRouter models do, V registry).

### 5.3 Deterministic mixing with FFmpeg (V for afade/adelay semantics from docs; others M)
`adelay` (ms offsets to place effects at timestamps), `afade` (in/out), `amix` or `amerge` (layer; normalize=0 to control level), `volume`/`dynaudnorm` (level), `sidechaincompress` (duck ambience under effects), `loudnorm` (EBU R128, two-pass for accuracy; typical online target about -14 to -16 LUFS integrated, true peak -1 dBTP, M), `highpass`/`lowpass`/`equalizer` for cleanup, `aloop` for ambience, `-shortest` and `-itsoffset` for muxing, `-c:v copy` to avoid re-encoding picture. Drive it from a small JSON cue list (file, start, gain, fade) so the mix is reproducible and a critic can inspect the cue sheet. Check FFmpeg build licence (LGPL vs GPL) only if distributing binaries; using the CLI is fine.
- Licence checklist per audio asset: source, licence text, generated vs recorded, commercial clearance (written), attribution requirement. Store alongside the edition. Synthetic outputs are experimental until terms are verified (CLAUDE.md distinction).

## 6. Specialist critic prompt design (photography and film)

### 6.1 Principles (consistent with CLAUDE.md and critique-methodology.md)
- Different model family from the producer; sees the actual images/frames/audio; no numeric scores; prose + pairwise; allowed to conclude nothing is good enough; judge technique and Wonder fit separately; comprehension tested blind first (V lessons.md).
- Process in fixed order: (1) BLIND READ: with the premise hidden, describe in 2 sentences what is happening and who/where; list anything unclear. (2) Then premise revealed: does the picture deliver it? (3) Photographic craft. (4) Brand/entertainment/consumer appeal. (5) Comparison and verdict.

### 6.2 What a photography critic should look for (checklist embedded in role text as prose prompts)
- Eye path: where does the eye land first, second, last? Is there one dominant subject? Is there depth and a place to rest?
- Light: single clear source? shadow with direction and colour? real darks and highlight roll-off, or even "AI" lighting? Is the light motivated by the world?
- Camera: believable position and lens; distortion on faces; horizon and verticals; does the viewpoint make the idea clearer?
- Moment: is anything actually happening, is it mid-gesture, or is it a posed tableau? Does the expression feel candid?
- Materials: tangible textures, believable wear and contact, plastic skin/fabric, uniform sharpness.
- Colour: limited palette, intent, skin, harmony; "grade vs filter".
- Repetition/cloning, anatomy, object logic (arms, hands, mismatched tools), physical plausibility of the joke.
- Scale cues and negative space; room for type if needed.
- "What gives it away as generated?" and "could a magazine run it unretouched?"
- Film additions: does the first frame read, is there anticipation then payoff, is motion physically plausible, is camera movement purposeful, do sound events align with contact, is ambience present, does the last frame hold.

### 6.3 Taste calibration without numbers
- Provide from `knowledge/references/manifest.json` (V, 18 entries: 8 positive, 5 negative, 2 mixed, 3 more) 3-4 positives and 3-4 negatives as images, each with its `owner_note` and a one-line reason. Ask the critic first to describe in its own words what the positives share and what the negatives lack (a "what the owner is reacting to" paragraph), then reuse that paragraph as a stable calibration text in later calls (cheaper than re-sending all images). Refresh it when the owner adds feedback to `taste/`.
- Caveat: the references are mostly apparel/product/layout images, not editorial photography (V manifest). For photographic taste we need 4-8 owner-approved and rejected PHOTOGRAPHS (e.g. Stage 3 outputs ranked by the owner). Ask the owner to mark them; until then, calibrate on charm, clarity, craft, scale and seriousness only.
- Pairwise format: show A and B (randomise order, run twice swapped to detect position bias); ask: "Which would you hang? which would you publish on the cover? why? what would a better photographer change?" Always allow "neither" and "both are generic".
- Compare against an external anchor: include one image from the owner-approved set as a "benchmark". Ask: "Is either as good as the benchmark? If not, what is missing?" This keeps praise rare without a score.
- Ban phrases: "publishable", "high quality", "stunning"; require concrete evidence from pixels ("the shadow on the left of the bowl falls at...").
- Record critic output verbatim plus the owner's verdict on the same pairs to measure critic drift (experiment arm 2.1).
- Film critic: sample 8 evenly spaced frames plus 1 s thumbnails around the payoff, scene-cut list, motion description, and (if audio capable) the audio file; ask about the same questions, and separately "explain what happens in this clip" before the premise is shown.

## 7. Repositories, skills and papers worth adopting (licences verified only where tagged V)
| Item | Use | Licence | Verdict |
|---|---|---|---|
| Pillow, NumPy, OpenCV (M) | Deterministic finishing | HPND / BSD / Apache-2.0 (M) | ADOPT (verify OpenCV on install, none now) |
| ImageMagick (M) | LUTs, conversions | Apache-like (M) | ADOPT optional |
| FFmpeg (V registry) | Mux, mix, loudnorm | LGPL/GPL by build | ADOPT CLI |
| PySceneDetect (V registry) | Cut detection | BSD-3 | ADOPT |
| HyperFrames (V registry) | Titles/outros in motion | Apache-2.0 | CANDIDATE spike |
| pyiqa / IQA-PyTorch (M) | Technical-quality signals (noise, blur) | repo Apache-2.0, weights vary | CANDIDATE, signal only |
| PortraitAes (V registry) | Technique: separate dimensions, intent-conditioned judgement | upstream Qwen licence | Ideas only, no scoring |
| ACE-Step 1.5 (V registry) | Local music | MIT | CANDIDATE (needs GPU) |
| MMAudio (M) | Video-to-audio research | unverified | UNVERIFIED, read licence first |
| Stable Audio Open (S) | SFX/music | conflicting (Community License, revenue cap) | DEFER until LICENSE read |
| Freesound CC0 sounds (M) | Foley library | CC0 only | CANDIDATE, per-file check |
| Non-commercial items (Higgs Audio, OpenTryOn, FLUX dev/9B weights, MagicClothing etc., V registry) | none | NC | DO NOT ADOPT for commercial path |
Papers/ideas (M, unverified citations; cite only after reading): photographic aesthetic assessment benchmarks and LAION-aesthetic-style predictors (a known bias toward generic "pretty" images: do not use as a gate), VBench-style video metrics (motion smoothness, subject consistency, M), LLM-as-judge position bias literature (supports swap-and-repeat pairwise, M).

## 8. Next steps (cheap, free first)
1. Free: measure delivered aspect ratio per model in existing state (already shows 1296x1616 only); build the finishing module and raw-vs-finished contact sheets for the 12 existing Stage 3 images; no paid calls.
2. Free: owner ranks/marks existing Stage 3 photographs approved/rejected so the critic gets photographic taste anchors.
3. Add role text: photographer's brief template (1.1, 1.3 rule 4), critic prompt (section 6) to the agents' knowledge, reviewed by owner.
4. On authorisation, run the 40-image diagnostic (cap 4.00) and the critic arm; write results to lessons.md.
5. Only then: the 5-12 USD film/sound validation, plus read the LICENSE/terms for the chosen providers.

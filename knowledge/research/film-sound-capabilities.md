# Film, motion and sound: actual capabilities and a modular engine design (2026-12-10)

Tags: V = read on a primary page this session (OpenRouter `/api/v1/videos/models` and video-generation docs, together.ai pricing and docs, GitHub/HF repo pages, Freesound FAQ, Sonniss page, Google developer blog). S = secondary (reviews, search snippets, press). M = my inference or craft knowledge, unverified. All fetched 2026-12-10. No paid calls, no key, no installs. ffmpeg is NOT installed on this machine (V: `which ffmpeg` empty), so every filter claim below is untested locally. Prices and model ids move monthly: re-pull `/videos/models` before any spend. This file is capability knowledge for Wonder's agents; it contains no production creative content.

## 1. What can be called right now

### 1.1 OpenRouter video API shape (V, docs page)
- `POST https://openrouter.ai/api/v1/videos`, async. Submit returns 202 with `id`, `polling_url`, `status: pending`. Poll until `completed | failed | cancelled | expired`; download from `unsigned_urls`; `usage.cost` gives the real cost. Webhook option (`callback_url`). Each job holds its estimated cost against the in-flight spend budget until done. Not eligible for Zero Data Retention.
- Request fields: `model`, `prompt`, `duration` (int s), `resolution` or `size`, `aspect_ratio`, `generate_audio` (default may be false), `seed`, `task` (`generate|edit|extend`), `previous_job_id` (extension chaining), `frame_images[]` (`frame_type: first_frame|last_frame`; wins over `input_references`), `input_references[]` (style/content guidance, not exact frames; for upscale holds a `video_url`), `provider` passthrough params.
- Discovery: `GET /api/v1/videos/models` (33 models today) or `/api/v1/models?output_modalities=video`. The second URL returned only 10 text models when fetched via a summariser, so treat `/videos/models` as the source of truth (V).
- GAP: the model list exposes `supported_frame_images` but no flag saying which models accept `input_references` or how many. Must be probed per model (cheapest first). Do not assume.

### 1.2 Models worth knowing (V, `/videos/models`, USD per output second unless noted)
| id | durations / res | frames | audio | price | notes |
|---|---|---|---|---|---|
| google/veo-3.1 | 4,6,8 s; 720p-4K; 16:9, 9:16 | first+last | yes | 0.20 silent, 0.40 audio (4K 0.40/0.60) | Google blog (V): up to 3 reference images, first/last frame, scene extension from last second ("a minute or more"), native synced audio |
| google/veo-3.1-fast | 4,6,8; 720p-4K | first+last | yes | 0.08 silent, 0.10 audio @720p; 0.12 at 1080p | mid benchmark |
| google/veo-3.1-lite | 4,6,8; 720p, 1080p | first+last | yes | 0.03 silent, 0.05 audio @720p; 0.05/0.08 default | cheapest with last-frame |
| google/gemini-omni-1.2-flash | 3-15 s; 360p-4K | first+last | yes | 0.023 @360p, 0.070 @720p, 0.104 default, 0.209 4K (audio always on) | tasks generate/edit/extend; video editing |
| bytedance/seedance-2.0 (+fast, +mini) | 4-15 s; 480p-4K | first+last | yes | token-billed: 7 USD/M (2.0), 5.6 (fast), 3.5 (mini) | S: up to 9 images + 3 videos + 3 audio references (12 total), native stereo audio; "no LoRA"; may block realistic faces. Tokens per second not published, so USD/s unknown |
| bytedance/seedance-2.5 / -flash | 4-30 s (or -1 auto); 480p-1080p | first+last | yes | 10.7 / 7 USD/M tokens | S: higher reference limits, multi-shot |
| alibaba/wan-3.0 (+prime) | 2-30 s; 480p-1080p | first+last | yes | 0.05 / 0.10 / 0.20 (480/720/1080); prime 0.068/0.14/0.28 | generate/edit/extend (happywan, 2-45 s) |
| alibaba/happyhorse-1.1 | 3-15 s; 720p, 1080p | first only | yes | 0.099 / 0.128 | |
| minimax/hailuo-3 | 5-15 s; 2K | first+last | yes | 0.13; refs 0.04 each | `reference_images` is a priced SKU, so refs are supported (V) |
| minimax/hailuo-3-max | 5-15; 480p/768p | first+last | no | 0.05 / 0.08 | |
| runway/gen-4.5 | 2-10 s; 720p | first only | no | 0.12 | aleph-2: video-to-video edit 0.28/s, min 0.56 |
| black-forest-labs/flux-3-video (-1-video) | 5-20 s; 720p-4K | first+last (3-1: first) | yes | 0.17 (720p) to 0.41 (4K); continuation 0.41-0.53 | draft flag, up to 8 refs (S earlier note); `flux-video-edit` 0.03/s |
| x-ai/grok-imagine-video-1.5 / -lite | 1-15 s; 480p-1080p | first(+last on 1.5) | yes | 0.08/0.14/0.25; lite 0.02/0.03/0.14 | image input 0.01 each; lite = draft tier |
| tbc/mischief-1 | 3,5 s; 480p/720p | first | no | 0.005 / 0.01 | unknown vendor; probe only |
| heygen avatar / video models | audio-driven talking avatars | | | 0.05-0.145 | not relevant (presenters) |
Together AI (V, pricing page; price per lowest-spec video): Seedance 2.5 0.115, Seedance 2.0 0.16, Veo 3.1 0.08 (sic, lowest setting), Veo 3.1 Lite 0.05, FLUX 3 0.17, HappyHorse 1.1 0.14, Vidu Q3 0.0975, PixVerse v6 0.09, Wan 2.7 (T2V, I2V, reference-to-video) 0.10, MiniMax H3 0.139, Seedance 1.0 Lite 0.143. API (V, docs): `client.videos.create` with `model, prompt, width, height, seconds, fps, steps, guidance_scale, negative_prompt`; poll `videos.retrieve(id)` (`queued|in_progress|completed|failed|cancelled`), result in `outputs.video_url` (URLs expire: download at once), `outputs.cost`. Docs page does not show frame/reference/audio parameters (they are on separate pages not read); not ZDR-compatible. Together has a Wan 2.7 "Reference-to-Video" model (V name only).
Cost class for a 6 s 720p clip (V arithmetic): grok lite ~0.18, veo-lite silent 0.18, wan-3.0 0.60, veo-fast audio 0.60, gen-4.5 0.72, veo-3.1 audio 2.40.

### 1.3 Honest strengths and weaknesses
Evidence quality is poor: vendor demos and marketing-driven reviews; no independent repeated-trial benchmark was reachable (Artificial Analysis arena page returned no data, V). Everything below is S/M and must become OUR measured table (section 7).
- Image-to-video with an approved first frame: all families do it; this keeps art direction (M). Drift and texture melt grow with duration (M); 4-6 s clips are safest.
- First/last frame: Veo supports it (V), but S reports of failure modes: a developer forum says last-frame only worked at 8 s; an Adobe forum anecdote of keyframe mode failing. Treat the end frame as a request, not a guarantee; design start and end frames to be near each other (S: "sensitive to how frames are designed").
- Multi-shot continuity from reference stills: the real route is reference-image conditioning (Veo up to 3 refs V; Seedance 9 refs S; Hailuo-3 refs V) or chaining each shot's first frame from an approved still of the same character/set made by the image model. No hosted model reliably holds a garment, a face and a prop across separate generations (M); expect the image model's reference conditioning to carry more of continuity than the video model.
- Physical interaction (hands on small objects, cloth, liquids, contact): S reviews describe hands and physics as "inconsistent, not solved" (flowith, pxz.ai); one bounce-height failure reported. M: simple rigid-body arcs and large gestures work; grip, pouring, tying, pulling fabric fail often. Plan shots that frame contact out of shot or use cutaway-and-reaction grammar instead.
- Camera control: prompts like "locked camera", "slow push-in" are honoured moderately well (M); Seedance page claims controllable camera/lighting (V marketing, no numbers). Orbits and complex moves expose drift (M).
- Lip sync/dialogue: Veo 3.1 variously "best" (Decrypt S) and "approximate at best, garbled" (pxz.ai S). Our brand is wordless, so avoid dialogue entirely.
- Native audio: tends to give plausible ambience and rough sync of obvious impacts (M); can hallucinate sounds not in frame (M). Cheap to extract the track and compare with our own mix.
- Clip length ceiling: 4-8 s (Veo), 15 s (Seedance, Omni, Grok), 30 s (Seedance 2.5, Wan): longer clips drift (M); a 6-15 s social film is better built from 3-5 short shots.

## 2. Open-weight and local options (V repo pages)
- LTX-Video (Lightricks): code Apache-2.0; weights under LTX Community licence (terms at ltx.io, not read); repo now "no longer under active development", points to LTX-2.5 with native multi-shot and audio (V claim). Keyframe/multi-keyframe conditioning, video extension, depth/pose/canny control (V). Tested on Apple MPS with PyTorch 2.3 (V) but no speed figures; 13B practically needs a CUDA GPU. Remote GPU, not our Mac.
- MMAudio (video-to-audio): code MIT, checkpoints CC-BY-NC 4.0, "no guarantee suitable for commercial use" (V). Needs CUDA (~6 GB VRAM). NOT usable commercially.
- Stable Audio Open 1.0: Stability Community Licence, commercial terms only via stability.ai/license (V, not read); up to 47 s, 44.1 kHz stereo, "better at sound effects and field recordings than music", no realistic vocals (V). Needs GPU. DEFER until licence read.
- Depth Anything V2 Small: 24.8M params, Apache-2.0; Base/Large/Giant CC-BY-NC (V). Code picks CUDA, then Apple MPS, then CPU (V). Good fit for local parallax.
- RIFE (rife-ncnn-vulkan): MIT; macOS builds via MoltenVK; `-g -1` selects CPU (V). Frame interpolation (2x) without CUDA.
- MoviePy 2.0: MIT, numpy-frame based, slower than raw ffmpeg (V); breaking changes from 1.x (V). Prefer raw ffmpeg commands generated by our code; MoviePy only for convenience.
- Wan/other open video weights: not re-verified this session (M: Apache-2.0 for earlier Wan, large GPU).

## 3. Methodology to encode as knowledge files (all M unless noted; this is standard craft)
Proposed files: `knowledge/film/shot_grammar.md`, `edit_rhythm.md`, `silent_staging.md`, `shotlist_format.md`, `failure_modes.md`. Each is short, prose plus a small table, written for an LLM director role and a separate editor role.
- Shot size ladder: extreme wide (place), wide (body in space), medium (action and gesture), medium close (reaction), close-up (face/object significance), insert/extreme close (the object that carries the joke). Rule: every shot must answer one question the previous one raised.
- Lens as storytelling: wide 24-28 mm = environment and distortion; 35-50 mm = neutral; 85 mm+ = compression, isolation. Models respond to the effect words more than numbers (carried from photography-film-sound.md).
- Camera movement vocabulary: static/locked, pan, tilt, push-in (dolly in), pull-back/reveal, track/follow, crane/jib, handheld, whip pan, rack focus. Each with a motivation: reveal information, follow action, change relationship, express state. Default for Wonder: locked or very slow push (deadpan); every move needs a reason in the shot list.
- Continuity: 180-degree rule (keep subjects on consistent screen sides; cross only with a visible move or a neutral shot), 30-degree rule (successive shots of the same subject differ by 30 deg or size change, else a jump cut), screen direction (exit right, enter left), eyeline match, match on action, cutting on action (cut mid-gesture, 2-3 frames into the move), shot-reverse-shot for relationships, cutaway and reaction shot to hide contact, insert for props. Because generated clips are short and continuity is weak, "cut on action to a different size" is also the main tool for hiding drift.
- Rhythm for 6-15 s films: 3-5 shots; first shot readable in 1 s; average shot 2-4 s; one slower held shot before the turn; payoff in the last third; 0.5-1 s hold at the end for the wordmark/title card; cut to end on a held frame, not on motion mid-stream. Hook within the first second because feeds autoplay muted (M); picture must read without sound, sound must reward with it.
- Silent-comedy staging (Keaton, Tati, Lloyd; M, and well documented in film studies): keep the whole gag in one wide, deep-focus, static frame so the audience sees cause and effect (Keaton's long takes, no cut to fake a stunt); deadpan face, never acknowledging the absurd; the world obeys a strict logic and the character plays it straight; set-up, escalation by repetition with variation (rule of three: establish, repeat, subvert); Tati: layered background action, wide frames, sound design more than dialogue, geometry of modern spaces as co-star; gags built on objects behaving like other objects (the thing becomes something else). Complete seriousness maps to: locked camera, calm acting, no mugging, no music sting on the joke.
- Staging for generative video: one clear action per shot; one moving subject, the rest still; simple blocking along a diagonal; avoid crowds, mirror reflections, fine finger work; state what stays still. Prefer action seen from side/three-quarter rather than hands close up.
- Storyboard-to-shot-list conventions: shot id, scene, size, angle, lens look, camera move, subject action (verb in present tense), start frame (still id), end frame (still id or "free"), duration, transition (cut/dissolve/hold), sound notes (ambience, 1-3 spot events with time offsets), continuity notes (what must match the previous shot), technique id (from the registry below). The shot list is a JSON file; the director writes it, a different-family critic reads the contact sheet of start frames before any video money is spent.
- Editing: cut length follows information, not formula; reaction after action; sound leads or lags the cut by a few frames (J- and L-cuts); sound is mixed after picture lock. Transitions: hard cut by default, dissolve only to imply time, match cut (shape/motion match) for imaginative leaps, hold for deadpan.

## 4. Sound
### 4.1 Generative audio on the routes we have (V)
- Music: google/lyria-3-pro-preview (0.08 per song) and lyria-3-clip-preview (0.04 per ~30 s clip), via Chat Completions (V: model page documents only that endpoint, no audio return shape, no terms, no SynthID mention). Return format of audio is unverified: needs one cheap probe. Preview status; commercial terms unverified.
- Speech: openai/gpt-audio and gpt-audio-mini (token-billed audio, V in creative-models.md); Together TTS: Kokoro-82M 4 USD/M chars, Qwen3 TTS 20, Cartesia Sonic 65 (V). Not needed for wordless film.
- SFX/ambience: NO dedicated SFX model on OpenRouter or Together (V pricing page: "none listed"). Options: (a) the native audio track from Veo/Seedance/Omni/Wan/Grok (strip and layer), (b) a licensed sample library, (c) numpy synthesis, (d) a remote GPU running Stable Audio Open (licence pending). Audio-capable critics are only Gemini-4 and muse-wonder (V, creative-models.md), so when Google makes the clip, a Gemini critic is the same family: use muse-wonder or a human for audio judgement of Google output.
### 4.2 Libraries and licences
| Source | Terms (V unless marked) | Verdict |
|---|---|---|
| Freesound CC0 | CC0: "do pretty much what you want", can sell, cannot claim authorship; CC-BY needs credit; CC-BY-NC and Sampling+ forbid commercial use (V FAQ). Per-file licence; API filtering by licence not described on the FAQ page | ADOPT CC0 only; store per-file licence record; CC-BY only with attribution file |
| Sonniss GDC bundles | royalty free, commercial, no attribution, media production only, no AI/ML training, no resale as SFX library, 9-48 GB per year (V) | GOOD quality source for foley; owner must accept licence and download (needs authorisation); never feed to a training/fine-tune |
| BBC Sound Effects | S: RemArc licence = personal, educational, research only; commercial use needs a separate licence; site refused automated fetch | DO NOT USE commercially |
| Internet Archive | page read gave no licence text; per-item licence varies (M) | Only items explicitly CC0/PD with a stated source |
| Generated audio | terms unverified (Lyria), non-commercial (MMAudio weights), clip audio inherits video model terms | experimental only until cleared (CLAUDE.md distinction) |
### 4.3 Method (M, standard post-production)
- Layers: (1) room tone/ambience bed 20-45 s loopable, (2) spot foley synced to contact frames (typically 2-5 events for a 10 s film), (3) one designed accent (low hit, whoosh, riser) for the turn, (4) optional music bed, (5) silence of 0.3-0.6 s before payoff. Work to picture: detect the contact frame in the final video (shot list gives approximate time, then a frame check), place sample within +-1-2 frames; sound slightly late reads worse than slightly early (M).
- Foley craft: layer 2-3 small sounds per event (surface contact + cloth + low thump), vary pitch/gain per repeat to avoid machine-gun repetition, add room reverb matched to the space (convolution with a small impulse response via `afir`, or `aecho` fallback).
- Loudness: Instagram publishes no official target (S: search found no Meta page; Meta engineering blog says playback client handles loudness). Common third-party guidance is -14 LUFS integrated, -1 dBTP true peak (S), some say -16 (S). Plan: master at about -14 to -16 LUFS integrated with true peak at or below -1 dBTP, so the platform has little to do. Since feeds often play muted and on phone speakers: check the mix on a mono phone-speaker simulation (highpass 150 Hz) and keep key events in 300 Hz-4 kHz (M).
- ffmpeg filters (M for options; docs page only partly read: `adelay`, `afade`, `acrossfade`, `acompressor`, `afftdn`, `afir` verified V): `adelay` placement, `afade`, `amix=normalize=0`, `sidechaincompress` ducking ambience under hits, `loudnorm` two-pass with `measured_*` values (`I=-14:TP=-1:LRA=11`), `aloop`, `highpass/lowpass/equalizer`, `acrossfade` for loops, `apad`/`atrim` for fixed length.
- Procedural synthesis in numpy (M; free, deterministic, always licensed): room tone and wind (filtered noise, slow LFO on cutoff), rain (dense short noise bursts through a band-pass), crowd murmur (many band-passed noise voices, formant-like), footsteps/thumps (decaying low sine + noise burst, material changes decay and cutoff), cloth rustle (high-passed noise, amplitude envelope), whooshes (noise with swept band-pass), clicks/ticks, simple pitched hits and drones, tape-like bed. Ceiling: convincing for ambience, abstract hits, whooshes; weak for organic foley (cloth, voice, animals). Use as fallback and as layering "body" under sampled sounds, not as the hero.

## 5. Local tools: what runs without big weights
| Tool | Use | Licence | Where it runs |
|---|---|---|---|
| ffmpeg `zoompan`, `crop+scale` expressions | Ken Burns; do upscale first (2x) to avoid jitter (M) | LGPL/GPL by build | CPU, install needed |
| ffmpeg `xfade`, `acrossfade` | dissolve, wipe, slide transitions | same | CPU |
| ffmpeg `minterpolate` (mci), `framerate` | motion-compensated frame blending; ghosts on fast motion (M) | same | CPU |
| ffmpeg `tmix`, `noise`, `curves`/`lut3d`, `unsharp`, `vignette`, `colorchannelmixer` | grain, grade, vignette, halation by blur+blend | same | CPU |
| ffmpeg `vidstabdetect/transform` (needs libvidstab build) | stabilise clips (M) | GPL build | CPU |
| OpenCV / numpy | depth-based parallax warping, optical-flow metrics, scene frames | Apache-2.0/BSD (M) | CPU |
| Depth Anything V2 Small | depth map for 2.5D parallax (V Apache-2.0, 25M params) | Apache-2.0 | CPU or Apple MPS |
| rife-ncnn-vulkan | 2x/4x interpolation | MIT (V) | Vulkan GPU, CPU fallback (`-g -1`), macOS ok |
| PySceneDetect | cut detection QC | BSD-3 (registry V) | CPU |
| HyperFrames | titles in motion | Apache-2.0 (registry V) | spike only |
| MoviePy 2.0 | scripted editing | MIT (V) | CPU (ffmpeg backend) |
Remote GPU only: LTX-class video, MMAudio (and NC), Stable Audio Open, ACE-Step music, any diffusion-based interpolation or video upscaling. Not authorised now.
Parallax honesty (M): 2.5D camera-projection of a depth-estimated still gives convincing slow push-ins on landscapes and interiors; fails with thin structures, hair and transparency (tearing/stretching at occlusion edges) and cannot show a subject moving. It is a camera move on a photograph, not film.

## 6. Recommended module design
A technique is a plain Python function plus a one-record entry in `knowledge/film/techniques.json`. No framework. Registry fields: `id`, `name`, `inputs` (still(s), mask, depth, first/last frame, reference list, audio cues), `outputs` (clip, duration range), `cost_class`, `typical_cost_usd` (computed from `prices` for the shot), `needs` (ffmpeg, depth model, key, remote GPU), `when_to_use`, `fails_when`, `rights_status` (cleared/experimental), `last_verified`, `measured` (pass rate from our ledger, filled by use). The director chooses a `technique_id` per shot; code checks the shot's needs and the stage cap; the critic sees frames and, later, sound.
| Cost class | Technique ids | Typical cost (6 s) | When |
|---|---|---|---|
| C0 free, deterministic | `kenburns` (zoompan on upscaled still), `parallax_depth` (Depth-Anything-Small or hand mask layers), `held_frame_with_grain`, `typographic_card`, `crossfade_stills`, `flipbook_cut` (stills cut on rhythm), `speed_ramp_stills` | 0 | anchors, establishing shots, titles, rhythm padding, all fallbacks |
| C1 cheap i2v draft | `i2v_draft_lite` (grok-lite 480p, veo-lite 720p, wan-3.0 480p), 1 clip, silent | 0.1-0.4 | test whether the motion idea reads; prove subject drift risk; deadpan environmental motion |
| C2 standard i2v | `i2v_first_frame`, `i2v_first_last` (veo-fast/lite, seedance-2.0-fast, wan-3.0 720p, hailuo) | 0.4-1.0 | the one hero motion per film; payoff pose controlled by end frame |
| C3 reference-driven | `i2v_refs` (3 refs Veo, up to 9 Seedance, Hailuo refs), `shot_chain` (each shot's first frame from approved stills of the same set; previous_job_id extend) | 1-3 | multi-shot continuity of the same character/garment; interaction shots |
| C4 premium/multi-shot | `multishot_native` (seedance-2.5 etc.), 1080p/4K upgrades, native audio tier | 3-8 | only for a film the owner has already marked as the edition's hero |
| C5 remote GPU | `ltx_keyframes`, `v2a_foley`, `interp_diffusion` | not authorised | later |
Escalation ladder (code-enforced, each rung needs the critic's reason): 1) storyboard stills and shot list with C0 animatic (a free cut of the stills at planned durations with temp sound; the critic judges rhythm and comprehension here before any video spend); 2) replace only the shots whose action requires real motion with C1 drafts at 480p; 3) promote surviving drafts to C2 with first/last frames; 4) C3 only if a character/garment must persist across 2+ generated shots; 5) at most 2 attempts per shot, then fall back to the C0 treatment of the same still. Never regenerate a whole film to fix one shot; shots are separate assets in the build graph.
Sound modules, same pattern: `sound_ambience_numpy`, `sound_library_cc0` (per-file licence record), `sound_native_extract`, `sound_lyria_bed`, `sound_mix` (cue-sheet JSON to ffmpeg filtergraph, `loudnorm` two-pass, true-peak limit, `-c:v copy`). Cue sheet is a critic input. Audio spend precedes nothing: free synthesis and CC0 first, native tracks if already paid for, Lyria only for a bed.
Roles: director (shot list, different family from the image producer), cinematographer-check (reads shot list for continuity and generation-risk flags using failure_modes.md), editor (cut order and durations over an animatic), sound designer (cue sheet), critic (blind: describe what happens from frames and audio, then judge against premise; separately technique vs Wonder fit). Failures go to `lessons.md`, not rescued by hand.

## 7. First measurements to schedule (need owner stage and cap; zero cost to plan)
Probe table, 6 s clips, one approved still, same motion sentence: grok-lite 480p (~0.12), veo-lite silent 720p (0.18), wan-3.0 480p (0.30), veo-fast silent 720p (0.48), gen-4.5 (0.72); plus one last-frame test and one input_references test on a model that exposes it; cost about 2-3 USD. Record per row: honoured aspect/duration, drift (frame-diff and a vision critic), whether `input_references` is accepted, real `usage.cost` vs table, native-audio sync quality. This replaces all S claims above with our own V.

## 8. Honest uncertainties
- Which models accept `input_references`, and the count limit: not in the model list (V gap); only Veo (3) and Seedance (S: 9) have stated numbers.
- Seedance and Seedance-2.5 tokens per second: unpublished here, so USD per clip unknown; guard must reserve against a ceiling until `usage.cost` is learned.
- Several catalogue entries are unfamiliar (tbc/mischief-1, happywan, happyhorse): quality unknown, possibly resellers. Probe cheaply before trusting.
- No independent benchmark of physics, hands, continuity; reviews contradict each other (S). Our probe is the only reliable answer.
- Lyria: audio return format, duration, licence, SynthID unknown. Native video-audio licence and commercial clearance follow each video provider's terms (not read; see model-terms.md).
- Instagram loudness target is community consensus, not an official number (S).
- ffmpeg is not installed locally; filter syntax and availability (libvidstab, zoompan quality) untested. Installing it needs owner approval.
- Parallax and interpolation artifacts are my expectation (M), not measured here.
- Freesound API licence-filtering detail and Internet Archive per-item terms not verified; BBC terms only via press.
- The 180-degree rule, silent-comedy and rhythm material is professional craft knowledge (M), not tied to citations; cite film-school or primary sources before putting it in role text if the owner wants provenance.

# Illustration, graphic design, fashion and specialist critics (2026-12-10)

Tags: **V** = verified this session on a primary page or local file; **S** = search/snippet or second-hand; **M** = memory / professional convention, unverified. No paid calls, installs or downloads were made. Nothing here authorises spend. Verify any M-tagged licence before adoption.

Local facts used (V): `knowledge/catalog/apliiq_blanks.json` holds 42 blanks: ~19 caps/beanies/buckets, 7 tees, 4 hoodies (+zip, +light), ~9 crewneck variants; 31 of 42 have empty `decoration_methods` and almost every colour/size/price/print area is null = "needs confirmation". `apliiq_artwork_specs.md`: embroidery 4x4 in / 15k stitches (hats ~4x2 in), 5 thread colours, text >= 1/4 in (1/2 recommended), 2 mm min detail; DTG and screen print 13.5x15.5 in, screen print up to 6 colours with Apliiq artists doing separations (V) but screen print not drop-shippable (earlier doc); woven label 4 sq in, 5 flat colours, 1 mm detail.

---
## PART 1. Illustration and graphic design are two capabilities

**Rule of thumb (M):** illustration = *making a picture with a hand* (generative is strong); graphic design = *making decisions about type, grid, colour, separation, scale and placement* (deterministic code is strong; models are weak and garble text, lessons.md V). Build them as two roles with two toolchains and a clean hand-off: a text-free illustration plate goes in, a composed, print-ready layout comes out.

### 1.1 Illustration capability: which tool for which technique
| Technique | Best route | Why / caveat |
|---|---|---|
| Vintage lithograph / travel-poster (Chapter Barrier) | Hosted image model, plate only, no text; then deterministic palette reduction (k-means to 4-6 inks) + grain/misregistration overlay in Pillow/numpy | Flat colour fields, limited inks and paper tone are easy to impose afterward. Text added by code (V rule). |
| Screen print (flat spot colours) | Generate line/shape art, then quantise to N flat colours (N <= 6), clean with morphology, vectorise (VTracer colour mode or potrace per layer) | Image models give gradients and soft edges; quantise + trace removes them. Then check min line weight. |
| Woodcut / linocut | Generate high-contrast black-and-white plate (ask for carved marks, no shading), threshold, potrace; add gouge texture via a procedural noise mask | Models over-render detail; threshold is the "carving" step. Good fit for emblems and embroidery. |
| Engraving / etching / banknote | Hosted model for plate, then deterministic hatching: convert tone to line density (line-screen / contour-hatch) in code | Genuine engraving look comes from line-screen conversion, not from the model; also reduces model-style tell. M |
| Flat vector / geometric / mid-century | Direct SVG generation by an LLM (text model writes SVG; render with resvg/CairoSVG, critic sees raster) or Paper.js/Cairo scripted geometry | LLMs do geometry and palettes in SVG decently for simple shapes; complex figures need a raster-then-trace route. M |
| Embroidery miniature | Generate colour-blocked illustration with <= 5 flat colours and no hairlines; trace; simulate stitch look in Pillow only for visualisation | Final stitches are digitised by Apliiq (V). The deliverable is a clean flat-colour file at real size (<= 4x2 in on hats) plus a thread-colour list. |
| Typographic (type as the image) | 100% deterministic: FontTools outlines + SVG + shapely/Paper.js path ops (arch, circle, stack, knockout), optional generated texture masked in | Models are not trusted with letterforms. |
| Painterly / photographic-illustration | Hosted models directly; no deterministic reduction | Not print-separable; fine for editorial, risky on apparel. |

**Models (M unless noted; routes already in `resource-registry.md` V):** ordering by usefulness for illustration plates is an empirical question: run a cheap bake-off per technique (Section 4.4). Prefer models whose outputs are text-free on request and that support reference-image input (the owner's references are images). Open-weight options (FLUX.2 klein 4B Apache-2.0, Qwen-Image, Z-Image: V in registry) are candidates only if self-hosting is later authorised; weights licences for some are non-commercial (V registry). Hosted outputs are *experimental* until `model-terms.md` clears them.

**Deterministic vs generative split (the decision table):**
- Deterministic (always): all lettering; wordmark; borders; colour palette enforcement (snap to a declared palette); flat-colour quantisation; vectorisation; separation layers; mockup compositing; size/DPI export; registration marks; thread/ink lists; contrast and min-detail checks.
- Generative (only): the drawn subject, characters, scene composition, texture/grain *source* images, decorative ornament sources.
- Hybrid: generated texture (halftone, ink bleed, paper grain, worn print) is applied as a multiply/mask over deterministic vector shapes, never over type edges you need crisp. Generate the texture once per edition, free of subject matter, and reuse it.

### 1.2 Graphic design capability: programmatic tools
| Tool | Use | Licence | Verdict |
|---|---|---|---|
| FontTools (fontTools.pens, ttLib, subset) | glyph outlines to paths, kerning pairs, OpenType features (small caps, ligatures), variable-font instancing | MIT (M) | ADOPT (already in registry) |
| shapely (+ pyclipper/Clipper2 if needed) | offset, union, boolean, knockout, trapping, min-feature erosion/dilation checks | BSD-3 (M) | ADOPT for separations |
| resvg (CLI) / CairoSVG | deterministic SVG to PNG at exact pixel size/DPI | resvg Apache-2.0 or MIT (V registry); CairoSVG LGPL (M) | ADOPT |
| Pillow + numpy + scikit-image/OpenCV | quantise, halftone, threshold, morphology, compositing, ICC | HPND / BSD / Apache (M) | ADOPT |
| VTracer | colour raster to SVG | MIT (V registry) | ADOPT |
| potrace (pypotrace/CLI) | best-in-class two-tone tracing, smooth beziers | **GPL-2+** (V: potrace.sourceforge.net; commercial "Professional" licence exists) | TEST as an external CLI only (subprocess; we ship no code, outputs are ours); prefer VTracer if sufficient |
| Inkscape CLI (actions: path boolean, object-to-path) | text-to-path fallback, EPS/PDF export | GPL-2+ (registry V) | ADOPT as external CLI only |
| Cairo / pycairo (PDF/SVG surface) | precise vector layout, PDF export with spot colours is awkward | LGPL/MPL (M) | OPTIONAL |
| Skia / CanvasKit | GPU-grade 2D, path ops, runs in Node/browser | BSD-3 (M) | DEFER (overlaps Cairo/Playwright) |
| Paper.js | path booleans, text on path, scriptable | MIT (M) | OPTIONAL: nice for arches; shapely+FontTools covers it in Python |
| p5.js / Processing | generative patterns (ditsy repeats, hatching fields) | LGPL-2.1 (M) | OPTIONAL; Python numpy is simpler |
| Playwright + HTML/CSS (headless Chromium) | layout-heavy composition: lookbook pages, labels, hang-tags, with real OpenType via @font-face, `text-wrap`, CSS grid; screenshot at device-scale-factor for DPI | Apache-2.0 (M) | ADOPT-if-already-installed (check venv); it is the pragmatic "InDesign" and gives true kerning/ligatures |
| Pantone, commercial colour libraries | spot-colour names | proprietary | AVOID embedding; use Apliiq's thread chart / ask Apliiq artists for matches (V) |

Principle: SVG is the master format for every graphic (vector, inspectable, diffable); raster texture goes in as a clipped `<image>` or is baked at export.

### 1.3 Print-ready separations (spot-colour layers)
Pipeline (all deterministic, M design; Apliiq facts V):
1. Declare the **ink/thread palette** (<= 6 for screen, <= 5 for embroidery/woven) as named swatches with hex *as seen on screen* and a "needs confirmation" flag; Pantone/thread numbers only after Apliiq confirms.
2. **Quantise to palette** (Lab nearest colour, no dithering for screen/embroidery; halftone allowed only if Apliiq confirms the process).
3. **One layer per ink** as a black-on-transparent PNG at final size and >= 300 dpi (V spec) plus a combined preview over the garment colour. Write layer names such as `ink1_<name>.png`.
4. **Clean-up:** remove specks (< 0.5 mm area), enforce min line weight (screen: not published, assume >= 0.25 pt as M; embroidery: 2 mm V; woven label 1 mm V), close tiny gaps.
5. **Trapping** (0.1-0.25 mm overlap between adjacent inks, M) via shapely buffer; **underbase** layer for light ink on dark garment (M) only when Apliiq says they add it (V: they auto white-base DTG).
6. **Registration marks and info slug** (job, ink names, size in inches) on a proof sheet; not in the artwork.
7. **Embroidery:** hand Apliiq a flat-colour, <= 5-colour, hairline-free file at true size with a stitch-count *estimate* (area x density heuristic, flagged as estimate); never promise stitch appearance. A free simulation (flat fill with a twill texture overlay) is allowed in the viewer as "visualisation, not proof" (see 2.5).
8. A deterministic **QA** script reports: min feature size, colour count, bounding box vs print area (V limits), DPI, whether any ink is within 10% lightness of the garment (tone-on-tone intentional only).

### 1.4 Typography selection method (OFL fonts)
- **Sources (V for Google Fonts existence, licence per family M):** Google Fonts families are overwhelmingly SIL OFL 1.1 (embedding in artwork for products is allowed; we cannot sell the font itself, and reserved font names matter only if we modify it). Also Fontshare (ITF Free Font licence, commercial use allowed but read terms, M), Fontsource packages, Velvetyne/League of Moveable Type (OFL, M). Record per used font: family, version, licence text path, date. Avoid "free for personal use" display fonts.
- **Method (a model call + code):** (1) Role chooses a **type brief**: era/voice, 2 contrasting roles (display + text), constraint from the decoration (embroidery: bold, even stroke, no fine hairlines, 1/2 in letters, serif only with letterspacing: V). (2) Code renders a **specimen sheet** of 12-20 candidate OFL families set in the *actual string* (exact edition title, 'Winter break.'-style caption) at the real size, on the garment colour, via Pillow/resvg. (3) A multimodal *different-family* critic compares pairwise on the image (prose), choosing 1-2 and explaining. (4) Code freezes the choice in `type.json` (family, weight, tracking, case) for the edition; products may differ by lane but share a rationale.
- **Pair with consequences:** the owner's wordmark is a heavy italic serif; edition type is free. Do not let every edition choose "an elegant italic serif" (anti-repetition: log type choices across editions, 3.6).
- **Typesetting details in code:** optical kerning review on display words (FontTools GPOS pairs), arch/baseline offsets, drop caps, small-caps via OpenType `smcp` if present, replace straight quotes/hyphens with typographic ones, letterspace all-caps +5-12% (M).
- **Combining generated texture with deterministic type:** set type as vector; apply a texture mask (ink-bleed, letterpress squash, worn edges) as a *multiply* of a generated grain image clipped to the glyph shapes, then re-threshold if the output must be flat colour. Never regenerate letters. For embroidery the "texture" is a visual only.

---
## PART 2. Fashion and apparel workstream (beyond `apparel-methodology.md`)

### 2.1 Why we keep getting caps, back-print tees and generic W crewnecks (diagnosis)
1. **The brief contains no garment decision.** Roles ask "design a product for this edition", so the model picks the cheapest garment+graphic pair from its prior: cap + small icon (the owner's references are cap-heavy, V lessons.md), then, when told "not caps", tee + back print. The *graphic* is chosen and the *garment* is a slot.
2. **The catalogue is effectively 4 garment types** (caps, tees, hoodies, crewnecks, V counts above) with 31/42 records having no confirmed decoration method; nothing in the brief tells the role what is physically possible, so it invents or defaults.
3. **Batch-local feedback:** the developer obeys the last instruction literally (V lessons.md), and no state survives to the next edition, so every edition re-derives the same "average" capsule.
4. **No fashion reference retrieval:** the role has the story and the owner's cap images, but not a vocabulary of how real garments are designed (placements, construction details, labels, trims).
5. **No product-level critic with fashion knowledge** judges "would a stranger buy this", so sameness passes.

### 2.2 What structurally prevents it (mechanisms, cheap, mostly code)
1. **Closed garment menu from a verified catalogue.** Code builds `garment_menu.json` from `apliiq_blanks.json`: every blank x every confirmed decoration x placement x max area (V specs), with unknowns marked "needs confirmation". The director may choose only from the menu; anything unconfirmed is allowed as a *concept* but flagged "needs Apliiq confirmation" and cannot be the sole hero. Also add menu rows for *non-print* levers that exist regardless of print: garment colour, thread colour, woven label, hem tag, tonal embroidery, puff, patch, neck print, hat strap/back (V decoration list).
2. **Garment-first brief.** Step 1 (a separate call, before any graphic): choose the garment, silhouette, fabric, colour, and decoration *method + placement* for each capsule slot from the menu; Step 2: only then brief the illustrator/graphic role for that slot. Each product row records `garment_id, colour, method, placement, size_in, lane` (lanes = apparel-methodology 2). Deterministic **diversity check** (apparel-methodology 8.5) rejects a set where > 2 share garment type, method, or placement, or where > 1 is "small centred icon".
3. **Fashion-reference retrieval step.** Before the garment call, retrieve 6-10 *garment* references (not story art) for the chosen lanes from the legal sources in 2.4 and from `knowledge/references/` (the owner's approved hats and hoodie, labelled approved), each with a one-line "what makes this garment work" note (placement, proportion, type, colour pairing). The director must name which references informed which product and write how the product *differs*. References are method, not images to copy.
4. **Stranger test (a critic call, 3.2).** Show only the product image (no title/story). Question: "A stylish stranger sees this in a shop or a street. Would they buy it, and for what? Name the garment, the idea, and what is wrong." The verdict is prose, may be "no".
5. **Anti-repetition memory across editions.** Append-only `taste/ledger_products.jsonl` written by code per accepted/pending product: `{edition, garment_id, colour_name, method, placement, size_class, lane, type_family, palette_hex[], motif_tags[], embedding_ref}`. At the start of each apparel brief, code computes counts and nearest-neighbour similarity (image/text embeddings; novelty informs, never auto-rejects: project rule V) and injects "last 3 editions did X; you must change at least 3 of: garment, colour family, method, placement, scale, type voice, lane". The brief states quotas ("max one cap, at most one big back print, at least one quiet piece and one label/detail piece") computed from the ledger, not remembered by the model.
6. **Independent roles per product (V brand.md):** one call per product that sees only: world summary, its slot, its garment-menu row, and 2-3 references; not the hero image. This breaks "hero shrunk/enlarged".
7. **W crewneck guardrail:** a monogram/wordmark-only piece is allowed only as the single BRIDGE slot, with a reason that is not "no idea" (apparel-methodology 1.1).

### 2.3 Honest product visualisation with existing tools
- **Honesty contract (V CLAUDE.md):** every visual is labelled `visualisation`, `stylised proof` or `photo of sample`; garment colours/prints are "needs confirmation" until a sample exists. Never show a colour Apliiq has not listed as a real blank colour name.
- **Flat lay / technical flat:** deterministic. Draw or reuse a garment silhouette (SVG per blank; we draw them from measurements once, or composite on a neutral blank photo if rights are clear: do not scrape Apliiq images, V 429 and terms), multiply garment colour, place the print layer at true proportion (inches to pixels using a size-chart-derived scale; unknown scale = "needs confirmation" and shown with a ruler-less label), add a fabric-texture multiply and soft shadow. Resvg/Pillow only; free.
- **Embroidery close-up:** deterministic "twill + satin stitch" shader over the flat-colour file for visualisation (Pillow: per-pixel direction field from region orientation, thread-sheen noise); caption "visualisation, not a digitised proof".
- **Mockup with a generative model (lettering risk, lessons.md V):** use image-edit models only for *photographic styling* of an already-correct composite (garment + art placed by code) and then **re-composite the exact lettering/art** over the result, or crop and verify with OCR. Block any output whose lettering differs from the exact string (cheap OCR check, M).
- **On-model:** weakest and most dishonest option. Use only for editorial (not product proof) and label as illustration; do not claim fit. Hosted try-on (FASHN, V registry) needs a clear flat garment photo and is a later step.
- **Hang-tag/lookbook layouts:** Playwright/HTML at 2x with real fonts (like the approved hoodie page, V image: wordmark masthead, front/back, embroidery close-up, short caption).
- **What the owner's approved references show (V, viewed):** a washed navy cap with a 1-2 in embroidered miniature and caption in an italic serif (polar bear, penguins), a hoodie with a tiny chest crest, a big arched-type laurel crest on the back and a sleeve wordmark hit, plus macro texture close-ups. Negative (V): the laundry/tide graphic is a blurry glowing tiny block on black: low contrast, no placement logic, no object. These are positive/negative calibration examples (3.4).

### 2.4 Legally usable fashion history / knowledge sources (verify each licence before ingesting; no downloads done)
- **Public-domain / open-access museum images (images + metadata):** The Met Open Access (CC0 for designated works; page returned HTTP 429 this session so terms are **S/M**), Smithsonian Open Access (CC0, M), Cooper Hewitt/Smithsonian, Rijksmuseum, Cleveland Museum of Art, Art Institute of Chicago (CC0 for public domain, M), Library of Congress (check each item's rights statement), Internet Archive pre-1929 US catalogues (US public domain, M), Wikimedia Commons *only* items tagged PD/CC0 (CC-BY needs attribution; CC-BY-SA is a share-alike risk for product art, M). Use them for silhouette/placement/lettering research and as retrieval references **in-house only**; never print them as artwork without a rights review.
- **Text knowledge:** Wikipedia (CC BY-SA 4.0, M) for definitions and chronology (paraphrase, no copying), Wikibooks/Wikisource public-domain texts, Gutenberg pre-1929 books on dress and heraldry (M). Fashionpedia ontology (annotations CC BY 4.0 M; images mixed rights M) = **vocabulary only** (registry V: CANDIDATE).
- **Heraldry/emblem and sign-painting vocabulary:** 19th-c. trade catalogues and type specimens on Internet Archive (public domain, M).
- **Do NOT use:** brand lookbooks/product pages/Pinterest/Instagram scrapes (copyright and ToS), stock sites, any real brand mark (apparel-methodology 2.9 V). Record brand names only as *method* labels ("collegiate club lettering"), never as references to copy.
- **Process:** a human-authored `knowledge/fashion/` note set (code, not a model, checks it has source URL, licence, date) is the retrieval corpus. Embeddings via Marqo-FashionSigLIP (Apache-2.0, V registry) are optional for retrieval; a plain tagged JSON index is enough for 30-60 references (KISS).

### 2.5 Focused apparel-only validation plan (needs owner authorisation of stage and cap: none exists now)
Goal: prove the *structure* (menu + garment-first + retrieval + stranger test + memory) produces visibly different, desirable capsules **without** new hero art. Stages, cheapest first:
0. **Free (no API):** build garment_menu.json from the catalogue, the product ledger, diversity checker, flat-lay/embroidery visualiser, golden set. Run unit tests. Seed the ledger with Stage 1-2 products (caps, tees) to prove the checker flags them.
1. **Text-only dry run (~$0.05-0.15):** two or three cheap-model garment-first briefs for an *existing* edition world (e.g. Antarctic Open from the references: no regeneration of rejected Stage 2 worlds), output JSON only; deterministic diversity check. Success: >= 4 distinct garment+method+placement combos, <= 1 small-centred-icon, >= 1 quiet piece, >= 1 label/detail piece.
2. **Art plates (~$0.30-0.60 at current hosted image prices, M):** for the 2-3 products that need drawings, generate text-free plates at low resolution with a cheap model, run the deterministic separation + typesetting + flat-lay visualiser (free), assemble one proof sheet.
3. **Critic panel (~$0.10-0.25):** stranger test + fashion critic + graphic critic, one cross-family call each on the proof sheet (3.5), compared against the golden set.
Total target <= $1.00 including 2x retry; stop-loss at $1.00. Record failures to `lessons.md`; do not rescue weak outputs by hand (project rule V).

---
## PART 3. Specialist critics

### 3.1 Common design (applies to all five)
- **One model call each, different family from the producer, sees the actual images** (V rule). Inputs: (a) a **discipline brief** (<= 400 words, written once, versioned, containing what excellence and failure look like in that discipline and the Wonder-specific signature: "extraordinary imagination with complete seriousness", V brand.md); (b) 2-4 **calibration pairs** from the golden set, each shown as images with the owner's verdict as prose (approved vs rejected, same subject class); (c) the **candidate(s)**; (d) a **blind-first** instruction: describe what you see and what is going on before reading any premise (V critic roles already do this for comprehension).
- **Output:** prose in a fixed order: blind description; what works (specifics, may be "exceptional"); what fails; technical execution verdict **separately** from Wonder fit, entertainment and desirability (V project rule); pairwise winner if two or more; final one-line verdict from {`excellent`, `good but not Wonder`, `fix X`, `reject`, `none good enough`}. No numeric scores. Pairwise comparison against the nearest golden example beats scoring in isolation (M, supported by LLM-judge literature on pairwise preferences).
- **Anti-sycophancy and anti-negativity:** instruct that praise must name a concrete observable; that excellence is permitted; that "nothing here is good enough" is valid; and that a rejected verdict must name what *would* make it good (otherwise the critique is unactionable).
- **Cost per run (M, estimates):** ~1.5-3k input tokens of text plus 2-6 images (each ~1-1.6k tokens on typical vision models) and ~500 output tokens: about $0.01-0.04 on cheap vision models, $0.05-0.15 on top-tier. With 3 critics per decision and pairwise reruns for stability: $0.10-0.40 per decision. Stage 2 spent 41% on critics (V lessons.md), so critique only at gates, not for whole batches.

### 3.2 The five specialist briefs (each = discipline knowledge + what to ask)
1. **Fashion/apparel critic.** Knowledge: garment proportion and placement conventions (chest hit at ~3-4 in below collar, hat front 2 in height, sleeve/hem/label details), fabric/colour logic (washed bases, tone-on-tone), the decoration realities (V Apliiq specs), merchandising roles (hero, staple, quiet, risk, bridge: V apparel-methodology), the souvenir-vs-fashion test. Asks: stranger test (no story); is the garment choice deliberate; is the decoration method appropriate; does it repeat a sibling product in garment, method, scale, placement or colour; would the product survive being put in a shop next to real brands; construction honesty (does the visual show something that cannot be produced). Verdict may be "souvenir" or "looks like generic AI merch".
2. **Editorial cohesion critic.** Knowledge: magazine feature structure (cover, opener, spreads, portraits, details, still lifes), series coherence (palette, type, recurring motifs, varying scale/viewpoint), "world supports 8-16 non-repeating pieces" (V brand.md). Input: contact sheet of the whole edition + the blind-first request ("what is this world?"). Asks: can a stranger name the situation from the set; is there variety of scale/shot type/register; any piece that breaks the world; any pair that repeats; is the Barrier visually of the same world but distinct from photos.
3. **Creative direction critic.** Knowledge: idea quality (transformation of a familiar thing vs contrivance: V owner taste), comprehension, charm, entertainment, seriousness of presentation, broad appeal, "stops the scroll". Input: image + blind reading *before* concept text. Asks: could you say what is happening without the caption; is the absurdity from the situation (good) or from not understanding (bad); is it charming/warm/surprising; could another house have made this (genericness); any quiet-conceptual-art drift.
4. **Illustration critic.** Knowledge: drawing, composition, silhouette legibility at small size, colour harmony, ink/line quality, period authenticity of the technique (lithograph registration, woodcut gouge, engraving hatch), model-tells (plastic gradients, extra limbs, melted text), whether the plate survives reduction to <= 5-6 flat colours. Asks: does the image read at thumbnail size; is the gesture clear; flaws list; will it separate/embroider (cheap deterministic check summary supplied as text).
5. **Graphic design critic.** Knowledge: hierarchy, spacing, kerning, type pairing and voice, contrast, alignment, placement, lockups, colour economy, print/embroidery feasibility (V specs). Input: final composite *and* the specimen sheet. Asks: type-image fit, legibility at actual size, tracking/kerning faults, contrast against the garment, whether the wordmark/edition lettering is exact (deterministic check passed as text), and whether the layout feels designed or decorated.

### 3.3 Calibration and a small golden set (free to build)
- **Corpus (V, local):** 5 approved apparel/brand images (`ctx/`: penguin cap, astronaut cap, polar-bear cap, hoodie lookbook, Instagram profile/Barrier) + 3 approved editorial/collage (`brief_p7_8/9/10`); negatives: 5 Stage 1 outputs and 3 Stage 2 hero rejects (`negative/`), 2 "mixed" (saturn, lido). This is ~18 labelled images, enough to start.
- **Golden-set schema (`taste/golden/*.json`):** `{image, discipline, polarity: approved|rejected|mixed, owner_note_verbatim, why_it_works_or_fails (human-written one-liner, owner's words only), pair_id}`. Claude Code writes the file mechanically from `manifest.json`; it must not invent verdicts. Where the owner gave no reason (e.g. the Stage 2 apparel set), leave `needs owner note`.
- **Pairs:** pair each rejected image with the nearest approved image in the same discipline (laundry graphic vs polar-bear cap; Stage 1 barrier vs `brief_p1_2`). Few-shot those pairs into the brief; hold out 2-3 for tests.
- **Test of the critic (free-ish, ~$0.30 once):** ask each critic to order the held-out pairs blind; target >= 80% agreement with the owner label, and "tie/none good enough" allowed. If critics fail on a pair, diagnose the brief, not the model, and add the pair to the few-shot set. The owner's later reviews append to the set (taste/ already exists).
- **Overfit warning:** the set is cap- and polar-bear-heavy; only 5 apparel positives. Do not let critics reward "navy cap + cream thread + animal". Include in the brief: "approved examples are taste evidence, not a template; reward comparable *qualities* in different forms" (V brand.md).

### 3.4 Detecting over-negativity (and over-positivity)
Track in code per critic run (free): (a) verdict distribution (`reject`/`none good enough` rate); (b) on the golden approved items, **false-reject rate** (should be low, e.g. < 20%), and on rejected items **false-accept rate** (Stage 2 critics rejected nothing, V lessons.md, so check for leniency too); (c) **praise specificity** (does each praise cite an observable? simple regex plus spot check); (d) **actionability** (every rejection names a fix); (e) **swap test:** run pairs in both orders, flag position bias (> 20% flips); (f) a **known-good injection** (an approved reference) occasionally slipped into a batch: it should be praised; a known-bad one should be rejected; (g) cross-critic disagreement logged, owner is tie-breaker. Remedy for over-negativity: add a "what is already excellent here" required paragraph and more approved pairs, never lowering the bar for weak work. A critic with a reject rate > ~70% on non-golden batches, or 0% (as in Stage 2), is miscalibrated.

### 3.5 Run order for apparel (min cost)
Deterministic checks (free) then fashion critic (stranger test, pairwise within the capsule) then graphic critic on survivors then cohesion critic on the whole edition once. Maximum one call per critic per round; maximum two rounds.

---
## PART 4. Registry: repos, papers, skills (verdict: ADOPT / TEST / AVOID)
Licences marked V only where read on a page this session; otherwise M/S and must be verified.

| Resource | For | Licence | Commercial | Verdict |
|---|---|---|---|---|
| fontTools | lettering, outlines | MIT (M) | yes | ADOPT |
| shapely | separations, trapping | BSD-3 (M) | yes | ADOPT |
| resvg | render SVG | Apache-2.0/MIT (V registry) | yes | ADOPT |
| VTracer | colour trace | MIT (V registry) | yes | ADOPT |
| potrace | two-tone trace | GPL-2+ (V) / paid Pro | outputs ours; do not link | TEST (CLI only) |
| Inkscape CLI | text-to-path, booleans | GPL-2+ (registry V) | CLI only | TEST |
| Playwright (Chromium) | HTML/CSS composition and proofs | Apache-2.0 (M) | yes | ADOPT if present, else TEST |
| Pillow, numpy, scikit-image, OpenCV | quantise, texture, comp | permissive (M) | yes | ADOPT |
| Paper.js / p5.js | path ops / generative patterns | MIT / LGPL (M) | yes | AVOID for now (Python covers) |
| Ink/Stitch, ZigZag | embroidery digitising | GPL-3.0 / Apache-2.0 (registry V) | check | TEST only to *preview* stitches; Apliiq digitises (V) |
| Marqo-FashionSigLIP | fashion embeddings for retrieval and cross-edition similarity | Apache-2.0 (V registry) | yes | TEST (CPU) |
| Fashionpedia ontology | critic vocabulary | CC BY 4.0 annot. (M) | attribution | TEST as vocabulary; images AVOID |
| OmniSVG / StarVector | text/image-to-SVG | Apache-2.0 repo, weights unclear (V/M registry) | unclear | AVOID until weights licence and GPU route exist; hosted LLM-written SVG instead |
| IMAGDressing/MagicClothing/OpenTryOn | try-on | CC BY-NC or NC weights (S registry) | no | AVOID |
| FASHN try-on (hosted) | on-model visual | Apache-2.0 code; API terms unread (V) | check | TEST later, editorial-only |
| BiRefNet | cutouts for mockups | MIT (S) | yes | ADOPT when mockups start |
| Agent skills / MCP for design (e.g. Anthropic `skill-creator`, `pptx`/`docx`/`pdf` skills, frontend-design-type skills) | writing workflows | Anthropic skills: terms vary (M) | check | TEST only as *prompt references* for the critic briefs; we do not import them |
| Papers (all M, verify): pairwise LLM-as-judge (Zheng et al. 2023 "Judging LLM-as-a-Judge with MT-Bench"), position bias and self-preference in judges, "Vision-language models as judges" literature, Fashionpedia (ECCV 2020), FashionCLIP (2022), Marqo-FashionCLIP report | critic design, calibration | n/a | n/a | USE as rationale for pairwise + cross-family + swap tests; read abstracts before citing |
| Folio / Manyworlds | creative-discipline structure | not found | n/a | NOT FOUND |

**Folio / Manyworlds:** searched `~/Desktop/ClaudeStuff` (depth 4) and `~/Desktop` (depth 3) for names containing "folio" or "manyworld": no matches. Nothing to summarise; if these are elsewhere (outside Desktop, inside a repo, or under another spelling), the owner should give the path. I did not search outside the Desktop.

---
## PART 5. What to build (in order, all free, no creative content)
1. `wonder/tools/garment_menu.py` + test: catalogue -> menu with confirmed/unconfirmed flags.
2. `wonder/tools/product_ledger.py` + diversity/quota checker + test seeded with Stage 1-2 products.
3. `wonder/tools/separate.py` (quantise, per-ink layers, min-feature QA, trapping) + `flatlay.py` (garment silhouette composite, embroidery visualiser).
4. `knowledge/roles/` briefs for the five critics and for `garment_director`, `illustrator`, `graphic_designer` (the last two as separate roles with the hand-off contract in 1.1); `knowledge/fashion/` reference notes with source+licence fields.
5. `taste/golden/` built mechanically from `manifest.json`; critic calibration harness with swap test.
6. Then, only with owner authorisation and a cap: the validation plan (2.5).

## Open items / needs confirmation
- Apliiq per-blank colours, print areas, screen-print minimums and which blanks accept which decoration (V gaps in artwork specs); Apliiq screen-print drop-ship status.
- Met/Smithsonian/other open-access terms read on their primary pages (Met page 429 this session).
- OFL/Fontshare licence texts per chosen family.
- Whether Playwright is already in the venv; hosted-image-model text-free reliability (needs a cheap bake-off).
- Owner notes on Stage 2 apparel and any additional golden-set labels.

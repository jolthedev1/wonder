# Wonder production toolkit registry

Generated from the code, tests and spend ledger by `python -m wonder.toolkit registry` (2026-12-12). Do not edit by hand.

| Tool | Cost | Model (settings.json) | Fixture-tested | Live-verified | Code |
| --- | --- | --- | --- | --- | --- |
| `knowledge_index` | free |  | yes | not applicable (local code) | `wonder/toolkit.py:193` |
| `knowledge_read` | free |  | yes | not applicable (local code) | `wonder/toolkit.py:205` |
| `knowledge_search` | free |  | yes | not applicable (local code) | `wonder/toolkit.py:217` |
| `references` | free |  | yes | not applicable (local code) | `wonder/toolkit.py:231` |
| `register_read` | free |  | yes | not applicable (local code) | `wonder/toolkit.py:251` |
| `register_update` | free |  | yes | not applicable (local code) | `wonder/toolkit.py:270` |
| `lesson_record` | free |  | yes | not applicable (local code) | `wonder/toolkit.py:280` |
| `inspect` | free |  | yes | not applicable (local code) | `wonder/toolkit.py:288` |
| `edition_create` | free |  | yes | not applicable (local code) | `wonder/toolkit.py:315` |
| `edition_update` | free |  | yes | not applicable (local code) | `wonder/toolkit.py:335` |
| `edition_read` | free |  | yes | not applicable (local code) | `wonder/toolkit.py:347` |
| `image_generate` | paid | bytedance-seed/seedream-5-5 | yes | 3 calls, last 2026-12-12 | `wonder/toolkit.py:369` |
| `image_edit` | paid | microsoft/mai-image-2.7 | yes | not yet: no real call on record | `wonder/toolkit.py:377` |
| `image_finish` | free |  | yes | not applicable (local code) | `wonder/toolkit.py:384` |
| `choose_version` | free |  | yes | not applicable (local code) | `wonder/toolkit.py:396` |
| `set_status` | free |  | yes | not applicable (local code) | `wonder/toolkit.py:401` |
| `place` | free |  | yes | not applicable (local code) | `wonder/toolkit.py:408` |
| `barrier_make` | free |  | yes | not applicable (local code) | `wonder/toolkit.py:439` |
| `profile_render` | free |  | yes | not applicable (local code) | `wonder/toolkit.py:461` |
| `critique` | paid | google/gemini-4-neon | yes | 1 calls, last 2026-12-12 | `wonder/toolkit.py:480` |
| `garments_search` | free |  | yes | not applicable (local code) | `wonder/toolkit.py:497` |
| `garment_check` | free |  | yes | not applicable (local code) | `wonder/toolkit.py:516` |
| `artwork_prepare` | free |  | yes | not applicable (local code) | `wonder/toolkit.py:523` |
| `type_artwork` | free |  | yes | not applicable (local code) | `wonder/toolkit.py:533` |
| `product_define` | free |  | yes | not applicable (local code) | `wonder/toolkit.py:542` |
| `ideas_record` | free |  | yes | not applicable (local code) | `wonder/toolkit.py:561` |
| `ideas_pick` | free |  | yes | not applicable (local code) | `wonder/toolkit.py:568` |
| `designs_pick` | free |  | yes | not applicable (local code) | `wonder/toolkit.py:575` |
| `render_make` | paid |  | yes | not yet: no real call on record | `wonder/toolkit.py:582` |
| `product_remove` | free |  | yes | not applicable (local code) | `wonder/toolkit.py:600` |
| `film_make` | paid when method='generate' | google/veo-3.1-lite | yes | not yet: no real call on record | `wonder/toolkit.py:606` |
| `sound_make` | free |  | yes | not applicable (local code) | `wonder/toolkit.py:621` |
| `film_finish` | free |  | yes | not applicable (local code) | `wonder/toolkit.py:629` |
| `edition_validate` | free |  | yes | not applicable (local code) | `wonder/toolkit.py:640` |
| `edition_build` | free |  | yes | not applicable (local code) | `wonder/toolkit.py:646` |
| `spend_status` | free |  | yes | not applicable (local code) | `wonder/toolkit.py:653` |
| `analytics_summary` | free |  | yes | not applicable (local code) | `wonder/toolkit.py:660` |

## Tools

### `knowledge_index`
Wonder's institutional knowledge. FIRST the Notion snapshot (the owner's authoritative guidance: pages 00-12, its revision and the task routing table), then the repository's own knowledge files (research, vocabulary, catalogue, typography...). Read with knowledge_read.

Arguments: `folder` (string) (* required)

### `knowledge_read`
Read one knowledge file: a Notion page by number ('05', 'notion:09', 'home') or any text file under knowledge/. Long files come in parts: pass offset (characters) to continue.

Arguments: `path`* (string), `offset` (integer) (* required)

### `knowledge_search`
Case-insensitive search across knowledge/ text files. Returns matching lines with file paths.

Arguments: `query`* (string), `limit` (integer) (* required)

### `references`
The owner's visual references (positive and negative, with notes) and the approved reference editions. Set show=true to SEE a selection (up to 8 images).

Arguments: `polarity` (string: positive|negative|all), `show` (boolean), `ids` (array) (* required)

### `register_read`
The Edition Register (Notion page 11, kept with the actual files): every past edition, exploration and approved reference with status, lessons, creative record, owner decisions and the real images. Check it before committing to a premise (compare mechanism, subject, setting, visual grammar, apparel motif; note nearest similarities). show=true lets you SEE the matching work (up to 8 images). Also returns recent dated lessons.

Arguments: `query` (string), `show` (boolean), `ids` (array) (* required)

### `register_update`
Record this edition in the Edition Register at meaningful milestones: its creative record (premise, lenses, subjects, settings, emotional_register, traditions, palette, compositions, formats, barrier, products, apparel_motifs, nearest_similar, differences, rejected_alternatives, lessons, avoid_repeating). Status, manifest, previews and cost are kept by code; history is appended, never rewritten.

Arguments: `edition`* (string), `fields`* (object), `note` (string) (* required)

### `lesson_record`
Record a durable lesson for Wonder's institutional learning (Notion page 12): what was observed, the outcome, the reusable lesson, an open question. label: owner decision | verified result | hypothesis | historical report | proposed method. Never infer owner taste from model criticism.

Arguments: `lesson`* (string), `observation` (string), `outcome` (string), `label`* (string: owner decision|verified result|hypothesis|historical report|proposed method), `edition` (string), `open_question` (string) (* required)

### `inspect`
SEE images (up to 8): your own outputs (asset ids), other editions' assets ('edition:asset'), or reference files under knowledge/. Use it before deciding anything about an image.

Arguments: `edition` (string), `media`* (array), `note` (string) (* required)

### `edition_create`
Start a new edition (a proposal first). Returns its id. Everything you make for it is versioned in its store.

Arguments: `title`* (string), `stage` (string: proposal|asset|production) (* required)

### `edition_update`
Set the edition's words: title, tagline, premise, overview, art_direction, rationale, consumer_experience, palette (list of #hex), typography ({use: font}), production_estimate (proposals: {usd, basis}). Also add a process note (what you tried, rejected and why: the owner reads it).

Arguments: `edition`* (string), `fields` (object), `process_note` (string) (* required)

### `edition_read`
The edition's current draft: words, placed pieces, products, barrier, films, critiques, and every asset with its versions.

Arguments: `edition`* (string) (* required)

### `image_generate`
Generate an image with a specialised image model (default from settings.json; pass model to choose another). Re-using an asset id adds a new VERSION (earlier ones are kept). refs: media to condition on (asset ids or knowledge/ reference files). You SEE the result. Never ask an image model to write the Wonder wordmark, titles or lettering: code applies those.

Arguments: `edition`* (string), `asset`* (string), `prompt`* (string), `model` (string), `refs` (array), `aspect_ratio` (string), `kind` (string: still|panorama|plate|texture|keyframe), `resolution` (string: 1K|2K|4K) (* required)

### `image_edit`
Edit an existing image with an editing model: the source asset's current version plus your instruction (plus optional extra refs). Result becomes a new version of `asset` (may be the same id as the source).

Arguments: `edition`* (string), `asset`* (string), `source`* (string), `instruction`* (string), `model` (string), `refs` (array), `aspect_ratio` (string) (* required)

### `image_finish`
Deterministic photographic/print finishing (free): a tradition recipe (e.g. kodachrome, portra, trix, cyanotype, offset_litho, riso, linocut, engraving, gouache, newspaper, crt, bloom) at a strength 0..1. Adds a new version.

Arguments: `edition`* (string), `asset`* (string), `recipe`* (string), `strength` (number) (* required)

### `choose_version`
Make an earlier version the current one (nothing is deleted).

Arguments: `edition`* (string), `asset`* (string), `version`* (integer), `why`* (string) (* required)

### `set_status`
Record your verdict on an asset: accepted (good enough to show the owner), held (not good enough; kept for the record) or rejected.

Arguments: `edition`* (string), `asset`* (string), `status`* (string: accepted|held|rejected), `why`* (string) (* required)

### `place`
Place a piece in the edition's publication (or change/omit it). role: hero, post, film or omit. presentation: {mode: full_bleed|thin_border|framed|typographic, signature: small|none, corner: br|bl|tr|tl, border: 0.008-0.025, caption (framed), text + paper/ink hex (typographic)}. A typographic piece needs no source image: give a new asset id and presentation.text. You SEE the presented post (rendered by code, including any signature).

Arguments: `edition`* (string), `asset`* (string), `role`* (string: hero|post|film|omit), `order` (integer), `caption` (string), `alt` (string), `purpose` (string), `presentation` (object) (* required)

### `barrier_make`
Make the Chapter Barrier (Wonder's signature format): a wide panorama asset is lettered BY CODE (wordmark, edition label, title in the middle panel only) and sliced into three contiguous profile tiles. You SEE the result.

Arguments: `edition`* (string), `panorama`* (string), `title`* (string), `edition_label` (string), `idea` (string) (* required)

### `profile_render`
Render the REAL Instagram profile (3 columns of 3:4 tiles, newest first) as a visitor sees it, at phone size and full size: these editions' placed posts and barrier, optionally beside the owner's approved reference editions. Judge the mosaic here, not one image at a time.

Arguments: `editions`* (array), `include_references` (boolean), `name` (string) (* required)

### `critique`
Ask Wonder's independent critic (a DIFFERENT model family from you, set in settings.json) to look at actual images and answer your question. Use it where an outside eye genuinely matters, at least once before work goes to the owner. It may say nothing is good enough.

Arguments: `edition`* (string), `media`* (array), `question`* (string) (* required)

### `garments_search`
Search the Apliiq catalogue (live API rows when imported, else public-page rows flagged unconfirmed). Returns blanks with colours, sizes, decoration services and price where known.

Arguments: `query` (string), `limit` (integer) (* required)

### `garment_check`
Check a garment decision against supplier rules (blank exists, service offered, colour offered, colour count, text height, resolution). Blockers must be fixed.

Arguments: `blank`* (string), `technique`* (string: dtg|embroidery|screenprint|patch|label), `colour` (string), `n_colors` (integer), `text_height_in` (number) (* required)

### `artwork_prepare`
Prepare a plate for printing (free, deterministic): cutout (key out a flat background to transparency) or quantize (reduce to n flat colours). Adds a new version you SEE.

Arguments: `edition`* (string), `asset`* (string), `operation`* (string: cutout|quantize), `colors` (integer) (* required)

### `type_artwork`
Exact typography / insignia for garments, set BY CODE at print size (transparent PNG, 300 dpi): spec = {w_in, h_in, colors:[#hex], items:[{type:text,text,font,size_in,x,y,italic,tracking_em,color, arc?}, {type:rule|circle|star|rect,...}]}. Fonts: see knowledge/typography.

Arguments: `edition`* (string), `asset`* (string), `spec`* (object) (* required)

### `product_define`
Define (or redefine) a garment in the edition: exact blank from the catalogue, technique, colour, placement, print width, proposed retail price, and the plate asset. Code makes an INDICATIVE flat-lay mockup you SEE and runs the supplier checks.

Arguments: `edition`* (string), `key`* (string), `name`* (string), `garment`* (string: tee|crewneck|hoodie|cap), `blank`* (string), `technique`* (string: dtg|embroidery|screenprint|patch|label), `colour_name`* (string), `colour_hex`* (string), `placement` (string), `print_width_in` (number), `retail_usd` (number), `plate`* (string), `rationale` (string) (* required)

### `ideas_record`
Record your idea shortlist for the owner in the Studio project (they pick by number). Each idea: title, premise, appeal, differentiation, depth, product_potential.

Arguments: `project`* (string), `ideas`* (array) (* required)

### `ideas_pick`
A-to-Z runs only (the owner delegated selection for this project): pick the ideas to make into editions, by number.

Arguments: `project`* (string), `numbers`* (array) (* required)

### `designs_pick`
A-to-Z runs only (the owner delegated selection): pick the designs to take to renders, by product key.

Arguments: `project`* (string), `edition`* (string), `keys`* (array) (* required)

### `render_make`
Render a defined product (product_define) as a photograph: kind 'product' (the garment alone, true to its blank, colour and decoration) or 'model' (a person wearing it). Conditions on the product's mockup and plate automatically; your prompt describes the photograph (light, setting, person, pose). The asset is render_<key>_<kind>[_variant]. provider: openrouter (an image model) or runpod (Wonder's GPU service, when connected). You SEE it: check it is faithful.

Arguments: `edition`* (string), `key`* (string), `kind`* (string: product|model), `prompt`* (string), `variant` (string), `provider` (string: openrouter|runpod), `model` (string), `refs` (array) (* required)

### `product_remove`
Remove a product from the edition (its assets stay in the store).

Arguments: `edition`* (string), `key`* (string) (* required)

### `film_make`
Make a short film asset from a still: method 'generate' (image-to-video model, paid, default from settings.json) or 'ken_burns' (free camera move). seconds 2-8.

Arguments: `edition`* (string), `asset`* (string), `still`* (string), `method`* (string: generate|ken_burns), `prompt` (string), `seconds` (number), `model` (string) (* required)

### `sound_make`
Procedural sound bed and foley (free, numpy): plan = {bed:{kind: room|wind|rain, gain}, hits:[{t, what: tap|thunk|whoosh|chime|footstep, gain}]}; loudness-normalised WAV.

Arguments: `edition`* (string), `asset`* (string), `plan`* (object), `seconds`* (number) (* required)

### `film_finish`
Mix a sound asset onto a film asset -> a finished film asset (with sound) placed in the edition's media.

Arguments: `edition`* (string), `asset`* (string), `film`* (string), `sound`* (string), `caption` (string), `purpose` (string) (* required)

### `edition_validate`
Deterministic checks before the owner sees an edition (blocking problems and warnings). Fix blockers; explain unfixable ones in a process note.

Arguments: `edition`* (string) (* required)

### `edition_build`
Assemble the edition for HQ: manifest, profile grid, manufacturing packages for products, storefront preview, proposed schedule and the Review Pack (HTML/PDF/ZIP). Run edition_validate first.

Arguments: `edition`* (string), `schedule_start` (string) (* required)

### `spend_status`
What this session and the authorised stage have spent and what is left. Paid calls stop automatically at either cap.

Arguments: none (* required)

### `analytics_summary`
Read-only performance data already collected locally (predictions vs observations, sales). Empty until publication is authorised.

Arguments: `edition` (string) (* required)

## Control tools (the session loop, wonder/operate.py)

- `task_declare`: declare the task mode, target and deliverable (contracts.py)
- `ask_owner`: pause for the owner's answer in HQ
- `finish_session`: end with a report; the mode's contract is checked first (incomplete=true with what is missing is allowed)

## OpenRouter server tools

- `openrouter:web_search`
- `openrouter:web_fetch`
- `openrouter:datetime`

## Never available to the director

- credentials and .env
- shell or arbitrary network
- approve / publish / order / supplier upload / store writes
- writing to Notion

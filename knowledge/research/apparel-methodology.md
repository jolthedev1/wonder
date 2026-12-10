# Apparel methodology: designing a capsule from a world without making "event merch" (2026-12-10)

Tags: **V** = read on a primary page this session; **S** = search snippet; **M** = memory / professional convention, unverified. Apliiq numbers are constraints to design WITH, not reasons to shrink the idea. Nothing here authorises spend, accounts or contact.

## 0. The diagnosis in one paragraph
Merch = the product is a souvenir of the story (logo/hero/icon of the event, "I was there"). Fashion = the product is a good garment first, and the world shows up as taste: a vocabulary, a material, a label, a colour, an insider detail. Test: remove the edition name and caption; would a stranger buy it for the garment, colour, lettering or drawing? Round 1 failed by sameness of garment, scale and treatment (six small centred icons); round 2 by flipping to six back prints. Cause: the brief was per-batch, not per-collection. Fix: design the SET first (assortment matrix), then each piece.

## 1. Assortment / capsule logic
**1.1 Roles (6-8 pieces is a real capsule; 10+ needs a reason).** M, standard merchandising practice:
- HERO (1): the piece that carries the idea at full volume; photographed first; may be the only loud one. Often an embroidered miniature or a big illustrated front on a heavyweight blank.
- STAPLES (2-3): garments someone wears weekly (plain-ish crew, tee, dad cap) elevated by one deliberate detail: colour, label, tonal stitch, small mark. They sell and they set the "brand voice".
- QUIET PIECES (1-2): near-blank. Tonal embroidery, woven label only, neck print, sleeve hit. These make the loud pieces look intentional.
- ONE RISK (1): the piece that might fail: odd colour, big all-over, unusual placement, a weird garment. Without it the set is safe; with three it is a mess.
- Optional BRIDGE (1): a piece that quotes the house identity only (monogram W., wordmark), so the set also works for people who do not care about the edition.
**1.2 Rules of variation.** No two pieces share more than two of: garment type, colour family, graphic scale, placement, decoration method, type style, illustration technique. Vary silhouette (boxy/classic/oversized/drop-shoulder), fabric hand (washed twill, heavy fleece, loopback terry, garment-dyed, mesh/trucker, acrylic knit) and weight, not just the artwork.
**1.3 Garment-to-graphic matching** (M, craft convention):
- Washed/unstructured dad cap, bucket, beanie: small-to-medium embroidered miniatures, monogram, short italic wordmark; the cap is the best canvas for charm because small is the format. Not for fine detail or long text.
- Structured/trucker/snapback: bolder, flatter shapes; patch or leather-look label; two-tone fronts suit crest/emblem.
- Heavy tee (Comfort Colors/heavyweight): one print idea with room: chest pocket-size hit, big front, back, or allover small repeat; washed-garment colours suit vintage sports/outdoor vocabularies.
- Crewneck/hoodie (heavy fleece is preferred for embroidery, V-Apliiq): embroidery with real stitch mass, arched collegiate type, chest crests, appliqué-like blocks, neck-label details; hoodie chest/sleeve works, kangaroo-pocket area is dead for graphics.
- Lightweight tees: low stitch counts only; avoid dense fills or sharp edges (V-Apliiq: embroidery can create holes).
**1.4 Colourways and dyes.** Think in 4-6 garment colours for the whole capsule plus 1 accent. Garment colour does most of the "sophistication" work: washed, slightly off-white, faded, muted pigment-dyed bases read as expensive; saturated can be the risk piece. Use the blanks' real colour names only (catalogue colours are mostly "needs confirmation"; never invent). Apliiq offers garment-dyed, pigment-dyed, snow-washed, tie-dye and faded blanks in the catalogue (V, `apliiq_blanks.json`): these are the fabric-dye vocabulary available for free.
**1.5 Seasonal palettes (M).** Pick a palette per edition from the world (e.g. 1 field colour + 1 deep + 1 pale + 1 accent + 1 neutral), then allow a garment-colour set and a thread set drawn from it. Winter: heavier fleece, deep ink/forest/oxblood/cream; summer: tees, buckets, chalk/sun-faded; but editions need not be seasonal and the palette may be loud. No house palette.

## 2. Graphic strategies beyond icons and back prints
Treat each as a distinct lane; a collection should use at least four lanes.
1. **Typographic / wordmark piece.** The graphic IS lettering: arched or stacked collegiate lettering, a place name, a club name, a made-up institution in an old serif. Exact text set by code (project rule). Reads as a real institution, not a joke. (Pattern M: Aimé Leon Dore/Noah-style prep and club lettering, S: ALD builds identity on atmosphere over logos.)
2. **Emblem / crest / seal.** Round or shield insignia with a miniature illustration, border text, year/place line. Works embroidered (patch-like) or printed. The world's "organisation" mark.
3. **Embroidered miniature.** The owner's approved vocabulary: 1-2" illustrated vignette, 3-5 thread colours, optional italic caption. Best on washed caps and chest. Keep ONE or TWO of these in a capsule, not six.
4. **All-over / small repeat print.** Tiny ditsy motif, stripes, gingham, houndstooth-like tessellation derived from the world's objects. Needs sublimation (fabric print) or large print areas; check blank `Services`. For tees, a small-repeat chest-to-hem print or a bucket hat with a repeat. High sophistication per cost. (M)
5. **Label / hem / sleeve / neck details.** Woven label with the monogram or a tiny caption; neck print inside with a "washing instructions" in-world text (the care label as an artefact); sleeve hit (small embroidered mark on the cuff); hem tag; hat back strap or side-panel mark. Cheap, additive, signals craft; makes the staple special.
6. **Tonal treatment.** Tone-on-tone embroidery (thread 1-2 shades off garment colour) for quiet pieces; puff embroidery (V: 3D puff exists; puff needs thickness .2-.5", gaps >= .07", simple shapes, bold fonts).
7. **Vintage vocabularies** (M): varsity/collegiate (arched type, block numerals, chenille-look), sports club (crest + stripes), workwear (stencil, chest-pocket hit, name-tape, "Co." marks), outdoor/trail brand (mountain-badge, trail-maps, contour lines), union/trade (guild badge), airline/ferry/rail (route stamps), hospitality (diner/hotel laundry mark), school-supply and field-guide plates. Borrow the GRAMMAR (placement, scale, type, colour economy), not a specific brand.
8. **In-world artefact pieces.** Garment as the object itself: staff jacket-style crew with a name-tape embroidery, a club membership "card" back patch, a numbered bib print, a stamped inventory mark, a care-label lettering. Understated and plausible; the world is implied by design, not shown.
9. **Collaboration framing.** Fictional or real-seeming collaborators (an in-world manufacturer, an institution) give a reason for a co-branded label and a different graphic hand. Use fictional ones only; no real brand names or marks.
10. **Do not assume the hero belongs on the product** (brand.md). A piece can be a beautiful thing that "fits": a colour, an insignia, a texture, or a typographic idea.

## 3. Typography on apparel
- **Embroidery sizes (V Apliiq):** minimum lettering height 1/2" recommended, 1/4" acceptable, under 1/4" not acceptable; smallest single stitch/detail 2 mm; Apliiq advises avoiding decorative, highly stylised or serif faces (use extra letter-spacing if serif); connected scripts work best then large sans. (S other vendors: 0.25" lowercase / 0.3" uppercase, ~1 mm stroke; Melco, Printful, Fourthwall.) Hats: embroidery is capped near 4" x 2" (V), so a cap line of text is roughly 3-6 characters at 1/2", more only if condensed/low.
- **Implication for the owner's italic wordmark look:** italic serif works in a short word, heavy weights, generous spacing, 1/2"+ cap height; long captions do not. Put long text in print, label, or neck print, not on cap embroidery.
- **Display vs text:** Embroidery = display only (1-4 words, high contrast, even stroke). Text size (>= 3-4 words in small type, dates, coordinates) belongs in woven label, neck print or large print areas where fine strokes survive. A woven label can carry small serif lettering the embroidery cannot (label type size needs "needs confirmation").
- **Type voice choices (not a rulebook):** high-contrast Didone italic for fashion; slab/Egyptian for sports clubs; condensed grotesque for workwear and signage; script for hospitality; blackletter or wood-type for American retro; stencil for institutional. Pair at most two voices per product. The wordmark and monogram are fixed assets applied by code.
- **Compose type as shape:** arch, circle, baseline-shift, drop-cap monogram; type as the illustration (letters made of or inhabited by the motif) is a high-leverage lane.
- Exact strings are always set by `wonder/tools/brand.py`/FontTools, never by image models (lessons.md: garbled mockup lettering).

## 4. Colour theory for garments
- Think of THREE decisions: garment colour, graphic colours, and contrast relationship. Garment is ~85% of what the eye sees: choose it first, as the key colour.
- **Limited palettes work harder:** 2-4 colours total including the garment; one accent. Apliiq online embroidery orders accept up to 5 thread colours (V); API/print up to 6 colours (V). Treat that as a style choice (poster-like economy) not a limit.
- **Contrast on washed fabrics:** washed/faded garments lower contrast and pull colours toward warm-grey; thread/ink should be 1-2 steps more saturated and darker (or lighter) than it seems on screen. Light-on-dark and dark-on-light both read; mid-on-mid disappears. Check value contrast in greyscale (code check, see 8.6).
- **Tone-on-tone** for quiet pieces: thread within about 10-20% lightness of garment; relies on stitch texture/sheen (rayon/poly thread catches light).
- **Harmony recipes (M):** analogous + one complement accent; warm garment + deep cool ink; cream garment + two inks (one deep, one bright); monochrome family with a single off-hue stitch. Avoid pure black and pure white as default; pick off-black/ink and cream/bone.
- **Thread vs ink:** thread colours are matched automatically to Apliiq's thread library (V: "colours matched automatically; custom colours require a quote"); expect shifts, no gradients (gradients are not addressed by Apliiq, treat as unavailable in embroidery). Print (DTG) can do gradients and photographic tones but sits on the fabric surface and fades differently on dark garments (underbase, hand-feel: needs confirmation).
- Use the garment's real blank colour names and treat hex values as "needs confirmation".

## 5. Decoration realities for Apliiq (constraints to be imaginative within)
Sources: Apliiq help pages read this session (V) plus `apliiq-integration.md`/`apliiq_blanks.json` (older, partly S).
- **Embroidery default max 4" x 4" or 15,000 stitches (V)**; larger designs need an "oversized-embroidery" garment (filter in catalogue), cost +$0.40 per extra 1,000 stitches above 15,000 (V); heavy garments (hoodies, joggers, outerwear) take large embroideries (V); page gives no max dimension. Hats/beanies about 4" x 2" (V). Colours: online order up to 5 thread colours; more by estimate email (V). Artwork prepared at exact size, 300 dpi preferred, 150 minimum, PNG/JPG for upload, vector supplied separately (V). Tee front embroidery max 4" x 4" (V).
- **Digitisation**: Apliiq estimates stitch count from size and corrects after the first order's digitising (V); recommends ordering a sample before selling (V). Fine detail under 2 mm will be altered by their artist (V). So: design in shapes, not hairlines; shading by colour blocks and stitch direction, not gradients.
- **Puff embroidery** exists (V rules in section 2.6).
- **Patches, woven labels, private label, neck print, transfers, DTG** are listed decoration services (S/V from integration doc; exact availability per blank must be read from `Services[]`). **Screen print is not drop-shippable** and house/deadstock fabrics are not (V per integration doc, older reading); default to DTG/DTF/transfer, embroidery, patches, labels. Do not promise all-over sublimation until a blank's `Services` shows it ("needs confirmation").
- **Design for the method:** embroidery loves flat colour shapes, bold outline, a few colours, small ornament, monograms, textures like satin vs fill; DTG loves tonal range, large areas, fine line and photographic images but is less "tactile". Pair them deliberately: embroidery for charm (caps, chests), print for scale and detail (tees), label for text.
- **Constraint to imagination mapping:** 4x4 or 4x2" = a designed miniature, not a shrunk poster; 5 colours = a poster palette; small lettering limit = fewer, bigger words; no gradients = flat colour illustration like vintage badges. These are in line with the owner's references. Unknown costs/areas = "needs confirmation".

## 6. Brands that do this well (method only; M unless tagged)
- **Aimé Leon Dore** (S): brand as a world of family/New York/Greek-American atmosphere; logos secondary; collegiate/club lettering, tonal detail, cafe/lookbook as extension. Lesson: product pieces borrow identity from lived-in institutions, not from slogans.
- **Noah** (S): skate and surf background crossed with prep/collegiate; workwear and prep silhouettes with tasteful graphics and patterns; vintage details like herringbone and argyle. Lesson: a quiet, wearable base with one odd/graphic hit.
- **Patagonia/outdoor labels (M):** emblematic badge, tonal back print, label as hero; simple, honest, one icon repeated with different colours.
- **Pop Trading Company, Kapital, Beams-style Japanese/Dutch labels (M):** playful illustrations plus craft finishing (embroidery, sashiko, patches), strong colour; irreverent but garment-first.
- **Museum/art-institution shops and stores like MoMA, Cooper Hewitt (M):** tote/tee print from collection archives: type-led, pattern-led, small marks.
- **Online Ceramics / Cactus Plant Flea Market / Stüssy / Carhartt WIP (M):** graphic-first but via lettering, repeat, mascot-as-brand-mark and art-collab; shows full-front graphic works when it is confident and the rest of the line is quiet.
- **Varsity/club makers and golf-club merch (M):** stitched crest on a heavy cap/sweatshirt that real people wear without the origin story: the proof that a "fictional club" can feel plausible when typography, colour and placement follow real club grammar.
Method common to all: (a) one consistent rule of voice (palette + type + label), (b) wide variation inside the rule, (c) real garment quality and fit, (d) a hidden detail for the owner.

## 7. Open-source resources and cheap use (from `resource-registry.md`)
| Resource | Licence (registry) | Cheap agent use |
|---|---|---|
| Marqo-FashionSigLIP / FashionCLIP | Apache-2.0 (V in registry) | CPU embeddings. (a) diversity check: embed each product MOCKUP or graphic image; flag pairs with cosine >= a threshold, informing, never auto-rejecting; (b) text-to-image retrieval: "arched varsity lettering", "tonal embroidery" against a reference folder; (c) check "reads as a garment". Needs a ~hundreds-of-MB download: owner OK. |
| Fashionpedia ontology | annotations CC BY 4.0 (M, UNVERIFIED); images mixed rights | Use only the vocabulary (garment categories ~46, attributes: silhouette, neckline, sleeve, length, textile pattern, nickname) as the closed list for the director's garment/silhouette fields and the diversity matrix. Do not train on or redistribute images. |
| Met Open Access | CC0 for public-domain works; JSON API/CSV (V in registry) | Look up costume, textile, uniform, regalia, badge, heraldry, wallpaper by `isPublicDomain` + department; pass 3-5 image URLs or captions to the director as vocabulary inspiration (pattern, colour, ornament, lettering), not for copying. Costume Institute and textile pieces give real cuts and prints. |
| Cooper Hewitt (CC0 data; per-image rights vary; M) | CANDIDATE | Textiles/wallpaper/design drawings: pattern-repeat references. API key needed (not authorised). |
| LACMA, Art Institute of Chicago, Rijksmuseum, Smithsonian, NYPL, BHL (all M, UNVERIFIED) | CC0/PD varies | Optional vocabulary sources; confirm rights per object. |
| FontTools | MIT (registry) | Deterministic lettering to outline/PNG at exact embroidery sizes; measure x-height/cap-height in inches at design scale; refuse text below 1/4" height. |
| Typefaces | Use only OFL/SIL or public-domain faces (Google Fonts, Font Squirrel OFL, League of Moveable Type, Velvetyne). Not scanned from registry; confirm each font's licence file before use on products (M). |
| Grounding DINO / SAM, BiRefNet | Apache/MIT/custom (registry) | QA of mockups; probably deferred. |
How to use cheaply: pre-compute a small reference pack per edition (10-20 Met/Cooper Hewitt images by keyword derived from the world: e.g. "uniform badge", "sports club crest", "ticket", "label"), store paths + IDs + licence in `editions/<id>/refs/`, feed captions (text) to the director first and images only to the critic. No GPU spend.

## 8. Process: the "apparel director" model call

### 8.1 Inputs (from the edition, text first)
World summary (familiar element, transformation, who/where/rituals, 12 beats), edition palette and visual world, the owner's reference images (positive and negative; images attached), `owner_taste.md` distilled, `lessons.md` distilled, the Apliiq blank list (name, category, decoration, "needs confirmation" gaps), the capsule role template (hero/staples/quiet/risk), and optional reference pack captions. NOT the hero image alone: the world, not the hero, is the source.

### 8.2 Steps (one call to plan, one per product only if needed; low reasoning effort)
1. List 8-12 "world vocabularies": institutions, objects, trades, uniforms, signage, places, ceremonies, people, textiles, materials the world implies. This is the raw material for pieces.
2. Choose the capsule roster (6-8) with roles: hero, staples, quiet, risk, bridge. Fill the attribute matrix (see 8.5) BEFORE any design; check it satisfies the diversity rules.
3. For each role, pick a graphic lane (section 2) different from its neighbours, and a vocabulary item. Prefer one the viewer instantly understands.
4. Pick the garment from the blank list to match the lane (1.3), then silhouette, fabric and weight.
5. Choose colourway: garment colour first, then <= 4 graphic colours total, tied to the edition palette, with contrast notes for a washed fabric.
6. Write the typography brief: exact text (if any), voice, case, size class (cap height in inches), what is set by code.
7. Placement and scale: location, size in inches, reason; the Apliiq limit check.
8. Decoration method + constraints: embroidery/DTG/patch/label; colours count; stitch estimate class (low/med/high); fallback if the limit bites.
9. Write "why desirable without the story" in one sentence about the garment (who wears it, with what), not about the lore.
10. Write a short art brief for the image model if artwork is needed: flat-colour, isolated, text-free; typography applied by code.
11. Self-check against the checklist (8.4); revise the weakest product, not all.

### 8.3 Output per product (JSON; every field required)
`role`, `garment` (blank name from catalogue or "needs confirmation"), `silhouette`, `fabric_hand_and_weight`, `colourway` (garment colour + thread/ink list, <= 5), `graphic_lane` (one of: type, emblem, miniature, allover, label-detail, tonal, artefact, vintage-vocab), `graphic_idea` (2-3 sentences, understandable in a second), `world_source` (what in the world it came from), `typography_brief` (text string(s), voice, case, cap height in inches), `placement` and `scale_in` (w x h), `decoration` (method, thread/ink count, stitch class), `constraint_notes`, `why_desirable_without_story`, `risk_note`, `artwork_brief` (text-free, isolated).

### 8.4 Director checklist (compact)
- [ ] 6-8 products; roles assigned; exactly one risk; at least one quiet piece.
- [ ] No two products share more than two of the attribute dimensions in 8.5.
- [ ] At least 4 different graphic lanes; no more than 2 miniature embroideries; at most 2 caps.
- [ ] Hero is not copied onto every item; at least 2 products do not depict the hero motif at all.
- [ ] Each product states a different scale (micro / small / medium / large / all-over) and placement; at least 2 non-centred placements (sleeve, hem, neck, back strap, side).
- [ ] Garment colours span at least 3 families; at least one light, one mid/dark, one saturated or unusual.
- [ ] Type: at least 3 voices, lettering never below 1/4" and a bold shape for embroidery.
- [ ] Every item passes "stranger test": desirable with the caption removed.
- [ ] Decoration within stated Apliiq limits or flagged "needs confirmation".
- [ ] Cap embroidery is 4" x 2" at most; tee embroidery 4" x 4" at most unless a large-embroidery blank is chosen.
- [ ] All wordmark/numbers/titles are code-applied; image prompts are text-free.
- [ ] Reasoning stated in garment terms, no event-merch words ("official", "tournament tee", "I survived").
- [ ] No fabricated supplier facts (colour, price, size) in outputs.

### 8.5 Diversity matrix (deterministic, free)
Table of products x attributes, each from a CLOSED list (so the code can count):
`garment_type` {dad cap, trucker, snapback, beanie, bucket, tee, crew, hoodie, zip}, `silhouette` {classic, boxy, oversized, cropped, structured, relaxed}, `fabric_class` {washed twill, mesh, knit, jersey, fleece, loopback, terry, garment-dyed}, `garment_colour_family` {neutral light, neutral dark, warm, cool, saturated}, `graphic_lane` (8 values), `scale` {micro, small, medium, large, all-over}, `placement` {chest-left, chest-centre, centre-front, back, sleeve, hem, neck, hat-front, hat-side, hat-back, label}, `decoration` {embroidery, puff, DTG, transfer, patch, woven label, neck print}, `type_voice` {none, didone italic, slab, grotesk condensed, script, stencil, blackletter, mono/numeral}, `thread_count` {1-2, 3-4, 5+}.
Pure Python checks (no model): (1) pairwise match count over these 10 attributes; fail if any pair shares >= 5; (2) any single value covering > 40% of products fails (e.g. 6 of 8 caps); (3) require >= 4 distinct lanes, >= 3 garment types, >= 3 scales, >= 3 placements, >= 2 decoration methods, >= 3 colour families; (4) role counts: 1 hero, 1 risk, >= 1 quiet; (5) text-height check: parse `typography_brief` cap height, reject < 0.25" for embroidery; (6) greyscale value-contrast check on each colourway (code, from supplied hex, with the garment hex marked unconfirmed); (7) hat embroidery area <= 4 x 2; embroidery <= 4 x 4 unless large-blank; (8) colour count <= 5 for embroidery. Optional soft check: embed mockups with Marqo-FashionSigLIP and report clusters, informing the critic only. Thresholds are starting points to tune after the first run; record changes.

### 8.6 What a critic (different model family, sees images) should ask per product
1. From the image alone, what garment is it and what is the idea? (blind read, before the brief)
2. Would you buy/wear it without knowing the story? Who is it for? If the answer is "fans of the event", it is merch.
3. Is the garment right for the graphic (weight, silhouette, colour)? Does the colour look expensive or like a default?
4. Is the typography beautiful and legible at real embroidery/print size, and is it a deliberate voice?
5. Does the scale and placement have a reason, or is it centred-by-default? Does it look designed for this garment, not pasted?
6. Does it duplicate another product in the set (garment, scale, colour, lane)? Name the closest pair.
7. Is the detail craft-level (label, sleeve, stitching, tonal choices) or generic?
8. Is the decoration plausible for Apliiq (colours, size, detail, no gradients in thread)?
9. Technical execution vs brand alignment vs desirability: three separate verdicts; "technically good but not Wonder" is allowed; "nothing here is good enough" is allowed.
10. Which one product would you cut, and which one would you build the set around? Use pairwise comparison between two products rather than numbers.

## 9. What the director prompt should stop doing
- Starting from the hero image and shrinking/enlarging it per product.
- Defaulting to the dad cap (the reference set is cap-heavy) or to the back print.
- Following the last batch instruction literally; always design the whole set.
- Treating "small" or "minimal" as sophisticated.
- Using the story's literal motif as the only graphic idea; ignoring type, labels, details, colour.
- Asking image models to render lettering or mockups.
- Giving thresholds as rulebooks that shrink imagination: state constraints as palette/scale choices.

## 10. Open items / needs confirmation
Per-blank print areas, decorated prices, thread colour library, stitch limits for oversized blanks, whether all-over/sublimation is available per blank; Fashionpedia and Cooper Hewitt licences; font licences; Apliiq terms on AI art. The owner must approve any model download (Marqo ~hundreds of MB).

Sources read this session (V): help.apliiq.com articles "how-to-prepare-artwork-for-custom-embroidery", "new-large-embroideries-on-demand-for-premium-apparel", "i-can-t-expand-my-artwork-to-it-s-full-size". (S): Printful/Printify/Fourthwall/Melco embroidery guidelines; Mr Porter and Hypebeast pieces on Aime Leon Dore and Noah. Met Open Access page returned HTTP 429 (CC0 status from registry, V there).

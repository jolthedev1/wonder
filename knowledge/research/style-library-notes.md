# Style library: how to use it (notes, 2026-12-10)

## Retrieval
- Index first, files second. The art director sees `style_library/index.json` (slug, tags, summary, ~50 lines), not 48 files.
- It chooses 2-4 candidates by reading the edition world, not by tag matching alone. Candidates may be a single style, a combination (e.g. travel-poster structure with gouache surface), or an invention that borrows from two files.
- Only then does code load the chosen files. Prose pairing beats keyword scoring; tags exist for filtering, not decisions.
- If nothing fits, the agent may invent a style and write a short new file in the same schema; propose it, do not silently add it.

## Edition identity vs publication diversity
- One edition = one coherent visual world (a small set of styles, a palette, a lens language). Different editions should pick clearly different styles; avoid reusing the previous edition's primary style.
- The fixed layer is deterministic: wordmark, edition number, titles, product lettering, borders. Everything under that varies.
- Keep photographic editorial and the illustrated Barrier visually distinct, per the brand.
- Vary apparel treatment per garment (embroidery, print, patch, textile) rather than shrinking a hero image; use graphic and illustration territories there.
- Record style usage per edition so the director can see what recent editions used and choose differently (novelty informs, never auto-rejects).

## Using the library well
- Styles are vocabulary, not recipes. The brief decides intent; the style informs craft. Do not hardcode prompt templates from these files.
- Model notes are hypotheses; test cheaply before escalation and write results to lessons.
- Deterministic finishing (grain, registration, paper, halftone, panel splitting, lettering) belongs in tools, not in model prompts.
- Owner taste: charm, immediate comprehension, saturation where apt. Avoid styles that read as museum, almanac or quiet conceptual art unless contrasted with warmth.

## Licence and legal cautions
- Do not request "in the style of" a living artist, photographer, director or illustrator. Practitioner lists are for understanding traditions; describe techniques and qualities instead.
- Style itself is not copyrightable, but specific works, characters, signature motifs and trademarks are. Do not reproduce them. The Wes Anderson-type symmetry file treats symmetry as a compositional tradition; do not name or imitate a living director in prompts.
- Reference collections: use only public-domain/CC0/open-access items, confirm rights per item (collection-level claims can have exceptions; Commons PD must hold in the US and the country of origin). Met, Smithsonian, Cooper Hewitt, NYPL and BHL licence pages were not verified this session.
- Experimental model output is not commercially cleared artwork (see `research/model-terms.md`). Reference images are study material; no downloading without owner approval.
- Never invent supplier facts (print areas, thread counts, colour limits): "needs confirmation".

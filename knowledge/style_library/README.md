# Wonder Artistic Style Library

Reusable knowledge about artistic traditions, written for Wonder's agents. It contains no production creative content and no prompt templates. A style file describes a tradition so an agent can understand it, then invent something new.

## Layout
`style_library/<territory>/<slug>.md`, territories: photography, illustration, graphic, cinematic. `index.json` lists every style (slug, territory, path, tags, one-line summary). Regenerate it if files change (it is derived from the files).

## File schema (<= 40 lines)
Frontmatter: name, slug, territory, tags, best_for, risky_for. Sections: Characteristics; Composition principles; Colour and light; Production technique (hosted image models and deterministic finishing); Model strengths and weaknesses (hypotheses to test, not facts); Applications (editorial, film, Barrier, apparel); Known limitations; Legally appropriate reference sources; Practitioners and traditions (names only).

Source tags: V = visual reference (look and feel), S = structure/layout study, M = material/texture/medium study.

## Retrieval (no vector DB)
1. The art director receives `index.json` (short: slug, tags, summary). 
2. It picks, combines or invents 2-4 candidate directions, and may name a style that is not in the library.
3. Code loads only the chosen files by path (plain file read). Tag filtering is a simple list match if wanted.
4. The agent records which styles it used and what it changed, in the edition's own files.
See `research/style-library-notes.md`.

## Licence status of source collections (checked 2026-12-10)
- Verified on the collection pages: Library of Congress Free to Use and Reuse; Rijksmuseum data policy; Wikimedia Commons licensing policy.
- NOT re-verified this session (pages rate-limited or blocked): Met Open Access, Smithsonian Open Access, Cooper Hewitt, NYPL Digital Collections, Biodiversity Heritage Library. Their files mark this. Confirm per item before any use.
- Rights always apply per item. Reference images are for study; do not download without owner approval (project rule).

## Quality note
Early photography files are richer; many later files are concise first drafts and should be deepened by research as editions need them. Model-behaviour statements are hypotheses until tested and recorded in `knowledge/lessons.md`.

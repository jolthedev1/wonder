# Typography library

`fonts.json` lists the OFL-1.1 families in `brand/fonts/library/<slug>/` (sourced from google/fonts `ofl/`; each folder carries its OFL.txt). Fields: classification, files (roman and italic), variable axes, character, good_for, avoid_for.

## Choosing type per edition
- Each edition picks its own typographic voice from this library (or from `brand/fonts/`) to suit its concept: usually one display face plus one text face, optionally a third accent. Read `character`, `good_for` and `avoid_for` and justify the pairing in prose.
- Edition typography is NOT restricted to house type. Vary classification between editions; do not default to the same pairing.
- Variable fonts: set axes (wght, opsz, SOFT, WONK, wdth) deliberately; check italic availability via `has_italic` before specifying italics (no faux italics).
- Check the printed result at real size; hairline faces (Bodoni Moda, Cormorant) may fail in screen printing. Supplier print constraints remain "needs confirmation".

## Brand wordmark
The Wonder wordmark, edition numbers and exact product lettering are applied by code (`wonder/tools/brand.py`, `brand/`), never typed in a library face by an image model. The wordmark is provisional until the owner approves it.

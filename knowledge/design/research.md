# Design research (2026-12-12)

The evidence behind `docs/design/system.md`. Sources were inspected directly where noted. Treat this as reference, not instruction.

## Agent design skills and guidelines

| Source | Licence | Verdict | What we took |
|---|---|---|---|
| Anthropic `frontend-design` skill (github.com/anthropics/skills) | Apache-2.0 | installed at `.claude/skills/frontend-design/` | plan → check against defaults → build → critique from screenshots; the list of AI-design tells; "spend your boldness in one place" |
| Vercel Web Interface Guidelines (github.com/vercel-labs/web-interface-guidelines) | MIT | vendored `knowledge/design/vendor/vercel/AGENTS.md` | testable rules: 44 px targets, 16 px inputs, safe areas, no `transition: all`, concentric radii, tabular numbers |
| Impeccable (github.com/pbakaus/impeccable) | Apache-2.0 | vendored `craft-floor.md`, `critique-rubric.md` | the quality floor (contrast on tinted grounds, 65–75ch measure, themed browser surfaces) and the refuse list |
| Utopia (utopia.fyi; utopia-core has no licence) | — | formula reimplemented | fluid type and space with `clamp()` |
| Emil Kowalski: Vaul, Sonner, "great animations" | MIT | numbers adopted | sheet 500 ms `cubic-bezier(.32,.72,0,1)`; drag closes past 25 % or 0.4 px/ms; responses under 300 ms |
| Rauno Freiberg, "Invisible details of interaction design" | essay | principles | interruptible motion, gestures follow the finger, destructive actions fire on release |
| Shopify theme best practices + Theme Store requirements | docs | adopted as the storefront gate | LCP image eager, `image_url`/`image_tag`, `| t`, `routes.*`, Lighthouse ≥60 performance / ≥90 accessibility |
| Shopify Skeleton (`AGENTS.md`) | Shopify licence | conventions only | routes, translations, Theme Check with no overrides |
| Shopify Horizon, Dawn | restrictive Shopify licences | study only, no code copied | view-transition opt-in pattern; accessible drawers |
| PhotoSwipe v5 | MIT | candidate if HQ needs a zoomable viewer | gesture model |
| img-comparison-slider | MIT | rejected (no slider ARIA) | build compare on a native range input when it is next touched |
| taste-skill, ui-skills, web-artifacts-builder | MIT / Apache-2.0 | ignored | React/Tailwind or SaaS-oriented rules |

## Editorial commerce references (storefront)

Aimé Leon Dore (monochrome chrome, film photography carries colour, no urgency language); Drake's (story and product alternate; wit in small
doses); Bode (alt text written as captions); Noah (a monthly named release); Story mfg. (whimsy in naming); Pop Trading Company (the whole
season archive in the nav); Sunspel ("Icons" rail for the core blank); Studio Nicholson (story, then its products); The Gentlewoman (formal,
witty, generous; merch as a membership token: the closest tonal model); Apartamento (issue credits like a cover); Cereal (archive by year).

Patterns kept: the edition is the unit of navigation; a story is followed by the products it explains; colour lives in the pictures; drops are
named and numbered like issues, never counted down; the archive is shown as an asset; the footer is a colophon; no overlays on arrival.

## Creative workspace references (HQ)

Frame.io (version stacks, compare with wipe, comments pinned to a point), Lightroom mobile (pick/reject flags, reject is reversible), Figma
(comment mode, resolvable pins), Are.na and Cosmos (blocks in several contexts; provenance labelling), Vogue Runway (full-bleed images; users hate
losing their place), Apple Photos (pinch density, swipe down to dismiss).

Patterns kept: images first, chrome last; review in the shape the public will see (the mosaic); versions stack, never multiply; prose feedback
attached to a piece, not scores; long jobs say what stage they are at, how long and how much; money visible but quiet; calm, not gamified.

Patterns for later (not yet built): pins on an image for feedback, a reversible Keep/Maybe/Cut cull with swipe and keys (K/M/X), remembered scroll
position per edition, a native-range compare slider.

## Typefaces considered

Kept: Newsreader (italic titles, storefront reading), Schibsted Grotesk (UI), Big Shoulders Display (numerals). All SIL OFL; licence files beside
the fonts in `brand/fonts/web/`. Rejected: Playfair Display (the previous display face; overfamiliar), Graduate (varsity face whose dotted zeros
read as a digital clock), Archivo condensed (generic).

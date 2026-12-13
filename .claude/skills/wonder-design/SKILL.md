---
name: wonder-design
description: Use before changing how Wonder HQ (viewer/) or the Shopify storefront theme (shopify/theme/) looks or behaves: layouts, styles, components, copy in the interface, mobile behaviour. Applies Wonder's "clubhouse" design system and its screenshot checks.
---

# Wonder interface design

You are changing the software that presents Wonder, an imaginative editorial and apparel house. You design the interface; you never originate
Wonder's creative content (editions, artwork, captions, product names). Placeholder copy in a mock must come from existing editions or say
plainly that it is a placeholder.

1. **Read first**: `docs/design/system.md` (tokens, rules, components), then `knowledge/brand.md`. For a new kind of screen, also read
   `.claude/skills/frontend-design/SKILL.md` and `knowledge/design/vendor/impeccable/craft-floor.md`.
2. **Plan in a few lines** before coding: what the screen's one bold thing is, which existing components it uses, what it says in plain sentences.
   If the plan would fit any app, revise it.
3. **Build with the tokens in `viewer/app.css` / `shopify/theme/assets/wonder.css`.** No new colours, faces, frameworks or dependencies.
   Plain JavaScript, no build step. Keep every existing function working.
4. **Never**: tracked all-caps labels, labels above headings, ` · ` meta strings, `→` on links, text over artwork, boxes inside boxes, green/red
   judgement colours, spend in the masthead, more than one red button per screen, invented supplier facts or prices.
5. **Check with real screenshots**, then look at them:
   - `python -m wonder.shots --label <name> --sizes se,iphone15,promax,desktop` (HQ must be running: `python -m wonder.dev`).
   - For screens that need operator editions (proposals, pieces, apparel, decision bar), use the design-QA copy in fixture mode described in
     `docs/design/README.md`; never create fixture editions in the owner's real `editions/`.
   - Fix overflow, clipped buttons, targets under 44 px, contrast problems and anything that reads as a generic template.
6. Run `.venv/bin/python -m pytest -q tests/test_hq_shop.py`.
7. If the owner gave the feedback through HQ, mark the note done after the change ships (`python -m wonder.cloud done ...`).

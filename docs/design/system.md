# Wonder design system: "the clubhouse"

The design rules for HQ (`viewer/`) and the storefront (`shopify/theme/`). The brand itself is in `knowledge/brand.md` and Notion pages 01, 09 and 10;
this file is about the software that presents it. The research behind it is in `knowledge/design/research.md`. Screens are in `docs/design/screenshots/`.

## 1. The idea

Wonder is a creative institution with the manners of an old sporting club: imaginative work presented with complete seriousness.
Both experiences borrow from the owner's own references (navy and cream corduroy caps, italic lettering, embroidered patches, red accents, vivid sky):

- **HQ is the clubhouse study.** A midnight-navy room where the pictures hang. Everything is image-first; words are plain sentences; there is one red
  button on any screen, and it is the decision that matters.
- **The storefront is the club shop.** Warm white paper, navy ink, the edition numeral like the number on a team shirt, the shop floor in sky blue,
  and red only on "Add to bag".

Why this direction (decided 2026-12-12): three directions were rendered with real Wonder imagery and judged by an independent critic
(`docs/design/screenshots/directions/`). "Light Table" (graphite + grotesk) was the best review tool but looked like any photo editor; "Gallery Wall"
(white + huge condensed numerals) had the best device but read as generic. "Clubhouse" was the only one recognisably Wonder. HQ uses it with Light
Table's full-bleed review mechanics and Gallery Wall's numeral.

Known risk, chosen deliberately: warm white + italic serif is a common generated-design look. We keep it only because it comes from the owner's
references and is anchored by things a template does not have: the brand navy, the traced wordmark, the club numerals, sky blue as a working colour,
and real edition imagery carrying the colour. If a screen would look the same with those removed, it is not finished.

## 2. Tokens

| Token | Value | Use |
|---|---|---|
| navy | `#16243d` (brand.json midnight navy) | HQ ground; storefront ink |
| warm white | `#f4efe4` (wordmark reversed) | HQ text; storefront paper; HQ sheets |
| mist | `#aeb8ca` | secondary text on navy (7.8:1) |
| dim | `#7f8ba3` | tertiary text on navy, large or non-essential only |
| red | `#b8352b` (hover `#cf4a3e`) | the one primary action; buying. Warm white on red is 5.1:1 |
| sky | `#9cc9e6` | HQ numerals, focus rings, progress; storefront shop floor |
| deep sky | `#2a6592` | storefront default accent: numerals, links (5.4:1 on paper) |
| quiet ink | `#5b6780` | secondary text on paper (4.95:1) |

Each edition may bring its own `paper`, `ink` and `accent` (storefront metaobject fields); the numeral takes the edition's accent.

**Type** (all OFL, self-hosted, subset with `pyftsubset` into `brand/fonts/web/` and `shopify/theme/assets/`):

| Role | Face | Where |
|---|---|---|
| Wordmark | traced SVG, never a font | `brand/wordmark_*.svg`, applied by code |
| Titles | Newsreader italic, weight 400 | edition and page titles, product names, quotations, the director's voice |
| Everything else | Schibsted Grotesk 400/500/600 | UI, body, labels, buttons, data |
| Long reading (storefront) | Newsreader roman | story, standfirst, rich text |
| Numerals | Big Shoulders Display 800 | edition numbers only (`001`), never prose |

Fluid scale (Utopia method, 360 → 1440 px viewport; regenerate with the snippet in §8): step −1 13→14 px, 0 16→17, 1 18→21, 2 22→28, 3 28→40,
4 36→58, 5 46→84. Space: xs 6→8, s 12→16, m 20→28, l 32→48, xl 48→80.

Corners: 2 px on buttons and fields, 14 px only on the phone sheet's top edge, 0 on pictures. No shadows except the toast and the sheet.

## 3. Composition rules

1. **The picture leads.** Every screen that has an image opens with it, full-bleed on phones. Titles go under pictures, never over them.
2. **One bold thing per screen.** Usually the image; on Today, the lead edition; on a proposal, the red decision.
3. **Words are sentences.** "Four of nine plates done", not `4/9 · 6m · $0.41`. No middle-dot meta strings, no `→` on links, no tracked all-caps
   labels, no label above a heading (delete it, or make it a sentence below).
4. **Edition numerals** (`001`) identify editions: Today's lead, the edition page, covers, storefront heroes and archive cards. Zero-padded, three digits.
5. **Structure only where it carries meaning.** Hairlines separate list rows; there are no boxes around content, no cards inside cards, no
   decorative borders. The composer, questions and sheets are warm-white "cards on the table": that contrast means "you write here".
6. **Money is quiet but always findable**: in the session, in the Studio sentence under the composer, and in Settings. Never in the masthead.
7. **Decisions**: one pinned bar at the bottom of a proposal ("Not this", "Talk it over", red "Make this edition"); the tab bar hides while it shows.
   No green/red judgement colours: approval is warm white, rejection is quiet text.
8. **Storefront rhythm**: story, then the products it explains (on sky blue), then the statement, then the archive. Never a wall of identical cards.
   No overlays on arrival, no countdowns, no "only 3 left", no prices or sizes until confirmed (the preview labels unconfirmed facts).

## 4. Components (HQ, `viewer/app.css`)

| Component | Notes |
|---|---|
| Masthead | reversed wordmark left; desktop nav as text with a red underline for the current page |
| Tab bar (phone) | Today, Studio, Editions, Shop, House; 60 px plus safe area; red dot when something needs the owner |
| Lead | full-bleed hero, numeral + title + one sentence below |
| Needs | rows with a coloured dot (red: your decision; sky: paused) and a sentence |
| Composer | warm-white card, italic serif instruction field, prompt chips, budget, red Begin |
| Session | status sentence, instruction as italic headline, facts grid, director's words in italic serif, tool calls hidden by default |
| Edition | hero, numeral + title, status sentence, premise, facts, underline tabs, pinned decision bar |
| Pieces | full-bleed images, caption in italic serif, version thumbnails, compare slider, quiet Approve / Refine / Reject |
| Apparel | mockup swipe on warm white, spec table, files list, "needs confirmation" never hidden |
| Sheet | warm white, slides up (500 ms, `cubic-bezier(.32,.72,0,1)`), centred dialog on desktop |
| Viewer | near-black, swipe between items, pinch zoom, caption in italic serif |

## 5. Responsive behaviour

Phone first (375, 393, 430 px), then 768 and 1440. At 900 px and above: the tab bar becomes the masthead nav, the edition hero sits beside its text,
the decision bar becomes sticky under the content, sheets become dialogs. Safe areas: `viewport-fit=cover` and `env(safe-area-inset-*)` on every
fixed bar. Full-height areas use `dvh`/`svh`, never bare `vh`.

## 6. Motion

- Response animation under 300 ms, ease-out; only `transform` and `opacity` (and `clip-path` for the compare slider). Never `transition: all`.
- Sheets 500 ms `cubic-bezier(.32,.72,0,1)`. Status dots pulse only while Wonder is working.
- No entrance animations on sections. The storefront has no scroll reveals (content is never hidden waiting for script).
- Everything respects `prefers-reduced-motion: reduce`.

## 7. Accessibility and quality floor

- Contrast: body 4.5:1, large text and icons 3:1, checked against the actual ground (values in §2).
- Targets at least 44 × 44 px (48 px for primary actions). Inputs at least 16 px so iOS does not zoom. Pinch zoom is never disabled.
- Visible `:focus-visible` rings in sky (HQ) or the edition accent (storefront). Tabs carry `role="tab"`/`aria-selected`.
- Every gesture has a tap or key alternative (viewer arrows, compare slider by click).
- Edition numerals are `aria-hidden` with the edition number in screen-reader text.
- Tabular figures only for numerals and number inputs: in Schibsted Grotesk `tnum` also widens commas and full stops.
- Storefront: the LCP image is eager with `fetchpriority="high"`; strings go through `| t`, URLs through `routes.*`.

### Checks before calling a screen done

1. `python -m wonder.shots --label <name>` (HQ and storefront at iPhone and desktop; `--sizes se,iphone15,promax,desktop`), and look at every image.
2. For screens that need operator editions, use a design-QA copy in fixture mode (see `docs/design/README.md`).
3. Search the diff for ` · `, `→`, `text-transform:uppercase`, `letter-spacing:.1`, `eyebrow` above headings, and new colours not in §2.
4. Run `tests/test_hq_shop.py`.

## 8. Good and unacceptable

Good (see `docs/design/screenshots/after/`):
- Today on a phone: the edition picture fills the screen, `002` in sky beside the italic title, one sentence, then the rows that need you.
- A proposal: full-bleed plates, the critic's prose under them, one red "Make this edition".
- The storefront home: cover image, numeral and title, the mosaic, the products on sky blue, the statement, the archive with numerals.

Unacceptable (see `docs/design/screenshots/before/` and `directions/`):
- Grey dashboards, KPI tiles, rounded card grids, pill badges in capitals, `$7.68 of $0.00` in the header.
- A greeting ("Good afternoon.") as the largest thing on the studio's front page.
- Text laid over artwork; framed pictures inside framed cards; two stacked bottom bars.
- Generic Shopify: centred announcement with emoji, rounded pill buttons, trust badges, countdowns, a 10%-off pop-up.

Utopia snippet (regenerate the steps):

```python
def clamp(a, b, lo=360, hi=1440):
    s = (b - a) / (hi - lo); i = a - s * lo
    return f"clamp({a/16:.3f}rem, {i/16:.3f}rem + {s*100:.3f}vw, {b/16:.3f}rem)"
```

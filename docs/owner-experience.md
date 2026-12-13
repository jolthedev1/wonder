# Wonder HQ and the storefront

This guide covers how to use Wonder HQ (on the Mac and the phone), how the Shopify theme connects to approved editions, and what is still needed before anything goes live.

## Wonder HQ

Start it:

```
.venv/bin/python -m wonder.server        # http://127.0.0.1:8777
```

There are five places, the same on the phone (bottom bar) and the desktop (top bar):

| Place | What it is for |
| --- | --- |
| **Today** | What needs you (questions from Wonder, proposals to review, editions to approve), sessions at work, latest editions, budget. |
| **Studio** | Make an edition step by step (below), or instruct Wonder's director in plain words, on new work or on an existing edition, with a budget. You can watch progress, see intermediate pictures, reply to questions, and cancel, resume or continue. Sessions keep running when the page or phone is closed. |
| **Editions** | Each edition has five views. **Mosaic**: the three-column profile as a phone shows it, plus the Chapter Barrier. **Pieces**: tap to see full screen, compare versions with a slider, approve, refine or reject. **Films**. **Apparel**: swipeable mockups, specification, print-readiness, and downloads of the artwork and manufacturing package. **Notes**: how it was made, the independent criticism, the register entry and checks. Proposals have *Select for production*, *Give feedback* and *Not this one*. |
| **Shop** | The storefront theme previewed on a phone or desktop frame, and a release checklist per edition. |
| **More** | The publication calendar, observed performance, the Edition Register and lessons, settings and connections, and notes for Claude Code. |

### Making an edition in the Studio

**Studio > Start the edition** opens an edition project. Its tabs are the stages. Every button that spends money shows its expected cost underneath, based on the real ledger, and the page says what the project has cost so far, stage by stage.

1. **Direction**: the vibe in your words, anything to avoid, and a mood board. Tap the reference pictures that carry the vibe, or add your own. Also set how many pictures the grid gets (whole rows: 3 to 18, plus the Chapter Barrier) and how many ideas to see.
2. **Ideas**: Wonder imagines numbered ideas (no images, cheap). Tap one or several; each becomes its own edition.
3. **Pictures**: the profile grid, numbered in reading order. **1 is the Chapter Barrier**, then the posts. Tap pictures by number, or type numbers ("2 and 5 need warmer light"), and send it to Wonder. New versions keep their numbers, and the old versions are kept. When you like it, **Approve these pictures**.
4. **Apparel**: how many T-shirts, crewnecks, hoodies and caps. Wonder designs each for a real Apliiq blank and varies blanks, colours and techniques. Tap the designs you want.
5. **Renders**: product photos and/or on-model photos of the picked designs, made by an OpenRouter image model or by Wonder's GPU service once RunPod is connected (`gpu/README.md`).
6. **Pricing**: fully burdened unit cost, suggested retail, gross margin, the ad budget per sale and what is left. Your rules (target margin, floor, ad %, returns, card fee, price ending, and planning figures for decoration and shipping until Apliiq's price sheet is in) are on the same tab.
7. **Launch**: status, queue, planned dates, **Create in Apliiq** for the picked designs (from the cloud HQ; never orders) and places for sales, margin, ad spend, purchases and engagement once the edition is live.

**A to Z** (Direction tab): Wonder runs every stage itself, picks for you, and stops when the edition is priced and ready for review. It never publishes. You can also repeat it every N days with the same direction.

### Feedback

- **Creative feedback** goes to Wonder's director. It works on a piece, a product, the mosaic, the apparel collection or the whole edition, and it starts a targeted session. That session changes only what the note needs, makes new versions beside the current ones (nothing is overwritten), and keeps what you approved. Each note is also recorded as an owner decision in Wonder's learning log.
- **Approvals** apply to the exact version you saw. If the piece, or anything it was built from, changes later, that approval lapses and every other approval stays.
- **Software feedback** is for Claude Code, about HQ or the shop itself (More → Notes for Claude Code). It is kept in `SOFTWARE_FEEDBACK.md`, away from creative feedback.

### Development loop (Claude Code changing HQ while you watch)

```
.venv/bin/python -m wonder.dev
```

Open pages reload themselves when interface files change, and the server restarts when its code changes. Creative sessions are not interrupted. Add `WONDER_MOCK=1` to try HQ with the labelled fixture director, which spends nothing.

## Using HQ from the phone

**Superseded by cloud hosting:** Wonder is being prepared to run in the cloud, reachable from anywhere with your phone and Mac switched off. See [cloud.md](cloud.md). The Wi-Fi setup below remains for local use.

**Now (free): same Wi-Fi.** Add these two lines to `.env`, then restart HQ:

```
WONDER_HOST=0.0.0.0
WONDER_ACCESS_CODE=<a long phrase only you know>
```

On the iPhone, open `http://<this-mac-name>.local:8777`, enter the code once, then use Share → *Add to Home Screen*. It then opens full screen like an app.

- The server refuses to open to the network without a code of at least 8 characters.
- Every request needs the code's cookie, which is HttpOnly, SameSite=Strict and lasts 30 days. Cross-site writes are refused.
- API keys never leave the Mac, and spend caps and commercial authorisation are still enforced on the Mac.
- Limitation: on the home network the connection is plain HTTP. Use it only on Wi-Fi you trust. macOS may ask once to allow incoming connections.

**Away from home (proposed, needs your approval): Tailscale.** It is free for personal use. You install it on the Mac and the iPhone and sign in with your own account. HQ then becomes reachable only from your own devices, over an encrypted private network, with a proper HTTPS address (`tailscale serve`). Nothing is exposed to the public internet, and Tailscale Funnel would not be used. The setup needs you to create the account and install the two apps.

**Later: a hosted, authenticated deployment.** This is not authorised. It would also mean moving the editions and sessions off this Mac. It is not needed while the Mac is the studio.

## The Shopify theme

`shopify/theme/` is a complete Online Store 2.0 theme, made to be uploaded to Shopify as-is. It uses Shopify's own cart, checkout and customer accounts, with no headless setup. It covers:

- an editorial front page: the current edition as a cover, its mosaic, its collection, a statement, and earlier editions;
- edition pages, with an opening, the story, the mosaic and "Wear the edition";
- collection pages and product pages (swipe gallery, sizes, details, a sticky "Add to bag" on the phone);
- the archive, the About page (its text is yours, written in Shopify's page editor), the cart and accounts.

**Every edition looks like itself.** Its paper, ink and accent colours come from the edition and carry through to its products.

**One data model.** An edition's manifest becomes:

- a `wonder_edition` entry (definition: `shopify/wonder_edition.definition.json`) holding the title, number, subtitle, intro, story, hero, mosaic, colours, collection and release date;
- its collection;
- its products, whose Wonder fields are `wonder.*` metafields.

**Preview.** The local preview (HQ → Shop, or `/shop/`) renders the theme's own Liquid files with those exact objects. The owner's three reference editions appear in the archive as labelled samples. A banner on every preview page says it is not the live store, whether the edition is approved, and that prices and sizes still need supplier confirmation.

**Release plan (dry).** HQ → Shop → an edition's checklist, or `python -m wonder.shoptheme plan <edition>`. It lists:

- what is already in place and what is missing (owner approval, Shopify connection and authorisation, theme installed, products created in Apliiq and linked, prices confirmed, sizes and colours confirmed, artwork commercially cleared);
- the exact Shopify changes it would make.

It never uses `productSet` and never deletes variants, because Apliiq owns them. It only updates products you linked. Nothing is sent.

## Software dependencies

The storefront preview needs `python-liquid` (version 1.x) in `.venv`: `.venv/bin/pip install "python-liquid<2"`. It is installed here. `fonttools` and `brotli` were used once to make the theme's web fonts. Nothing else is new.

## Outstanding credentials, dependencies and decisions

| Item | Needed for | Cost | Status |
| --- | --- | --- | --- |
| OpenRouter credit on the key in `.env` | Any creative session (the $5 pilot is waiting for it) | Pay as you go | **Blocking**: the key still reports $0.75 |
| Phone on Wi-Fi: `WONDER_HOST` + `WONDER_ACCESS_CODE` in `.env` | HQ on the phone at home | Free | Your choice of code |
| Tailscale account and apps | HQ on the phone away from home | Free personal tier | Needs your approval |
| Shopify store and plan | Live storefront | Shopify subscription (your choice of plan) | Not authorised |
| Upload `shopify/theme` as an **unpublished** theme | Previewing on the real store | Free | You do this, or authorise a theme-write stage |
| Shopify Admin API token (custom app: metaobjects, products, files, themes) in `.env` | Release plan → live | Free | Not authorised; `authorized_integrations.json` absent |
| Create the `wonder_edition` metaobject definition | Edition pages | Free | Part of the first authorised release |
| Apliiq account linked to Shopify; products created in Apliiq, then linked in HQ | Real products, variants, fulfilment | Apliiq pricing per order | Not authorised; garment facts are from public pages and need confirmation |
| Retail prices against real Apliiq costs | Release | None | Needs your decision |
| Commercial clearance of generated artwork | Selling any design | None | Needs your decision per design (see `knowledge/research/model-terms.md`) |
| About page text, policies (shipping, returns, privacy) | Launch | None | Yours to write in Shopify |
| Domain | Launch | Registrar fee | Not decided |
| Instagram / Meta publishing | Publication calendar → live | Free | Not authorised; schedules are dry runs |
| Notion read-only integration token | Automatic snapshot refresh | Free | Optional; manual capture works |

# Wonder: end-to-end readiness audit

Status key: **1** fully implemented (real code exercised on real files, no external dependency); **2** implemented, mock-tested only; **3** awaiting your credentials or authorisation; **4** requires real-inference validation; **5** not yet implemented. A row can carry more than one. Mock tests use labelled fixtures; they prove the code path and the safety rules, not supplier or store facts and not creative quality. 62 tests pass.

## Readiness matrix
| Capability | Status | What exists now | What it still needs |
|---|---|---|---|
| Apliiq catalogue integration | 2, 3 | REST client with HMAC auth, paged catalogue import, normaliser; read and write scopes separate; no order call by design | Your Apliiq API ID and secret in `.env`, and authorising `apliiq_read`. The auth header has documented inconsistencies (Base64 versus hex): the first read settles it, a switch exists |
| Exact garment, manufacturer, SKU, colours, sizes | 2, 3 | 42 blanks from public pages (many fields unknown) are offered to the art director by name; the live import replaces them with API facts (ids, colours, sizes, services, locations, blank price). Choice is the art director's; code only checks it is real | Live catalogue import. Until then every colour, size and price is "needs confirmation" |
| Supplier decoration rules, dimensions, placement, artwork requirements | 2, 3 | Apliiq help-centre rules encoded and enforced as blockers and warnings: embroidery 4 x 4 in (hats 4 x 2), minimum text 1/4 in, colour limits, 150/300 dpi, DTG 13.5 x 15.5 in, screen print not dropshippable | Per-product print boxes (units unverified) arrive with the API read |
| Manufacturing-ready SVG and transparent PNG | 1 for type, insignia and flat art; 2, 4 for model-drawn plates | Exact print size at 300 dpi, true vector traced without a background, re-rasterised at size (resolution independent), colour list, preflight, file hashes. Type-led garments are composed by code with real fonts | Continuous-tone DTG art from a 1-2 megapixel model image falls below 150 dpi at larger sizes: it is flagged as a blocker. A hosted upscaler must be probed (not built) |
| Accurate product mockups | 1 indicative flat-lay; 2, 4 on-body; 3 supplier | Flat-lay in Apliiq's 944 x 1440 and 3000 x 3000 sizes, labelled indicative. On-body visualisation from the flat-lay and the plate as references, with a colour-fidelity gate and fashion critic | Real inference to see whether the on-body composite is believable and keeps the art. Placement is not pixel exact: the supplier's own mockup (returned when a design is created) replaces it |
| Per-product manufacturing packages | 1 | Folder and zip: exact blank, colour, service, placement, size, hex colours, PNG, SVG, both mockups, on-body, pricing build-up, dry Apliiq payload, preflight, owner steps | Nothing structural |
| Supplier costs, retail price, margins | 2, 3 | Cost build-up (blank, decoration, shipping), fees, margin, floor and target bands. Nothing invented: unknown cost gives no margin. Retail is the art director's proposal with rationale | Apliiq blank prices from the API and your decoration price table (`pricing_inputs.json`) |
| Apliiq product creation | 2, 3 | Host artwork, upload, create design: dry-run by default, refuses on blockers or unconfirmed blank, colour or location ids | `apliiq_write`, Shopify file hosting for https URLs, your Apliiq terms review. The "dropship to Shopify" click is manual in Apliiq (not documented for the API) |
| Shopify product linking | 2, 3 | Register by URL or ID: read, preflight (every variant has an APQ- SKU, status), snapshot, link | Shopify store, token, Apliiq app installed |
| Shopify-native storefront and automated edition presentation | 2, 3 | Metaobject definition, edition metaobject, collection, targeted product updates, price on existing variants only (blocked below the margin floor), media append, Liquid section and page template generated from the manifest. Forbidden operations (product set, delete, variant create) are refused in code | Token with product, file and metaobject scopes; installing the generated theme section (manual, or a later theme-write authorisation) |
| Editorial media: stills | 4 | Medium-routed models, reference conditioning, cast and place bibles, finishing recipes including linocut, engraving, ink set and bloom | Real inference. Routing is a hypothesis |
| Editorial media: film | 1 for the free animatic; 2, 4 for image-to-video | Real OpenRouter async video adapter (submit, poll, download, real cost, rejected requests cost nothing); technique registry; free Ken Burns floor | One cheap probe: request shape, reference-image support, audio. Film is a bonus until verified |
| Editorial media: sound | 1 procedural; 5 generated | Procedural beds and hits, two-pass loudness to -14 LUFS, verified | Generated music or foley is not built and not needed for validation |
| Publication scheduling and automated execution | 2, 3 | Schedule from the manifest, approval bound to exact bytes and caption, public hosting, crash-safe runner with reconcile, pause switch, lateness guard, Meta publisher with container test, runnable by cron | Instagram professional account, Meta app and token, `meta_container_test` then `meta_publish`; a scheduler entry on your machine |
| Owner feedback and targeted refinement | 2, 4 | Closure-hash approvals; plain-language request becomes a targeted brief patch plan with rebuild set and cost; confirm, then only stale assets rebuild; undo by revoking | Real inference to rebuild |
| Reference continuity | 2, 4 | Bible sheets as parents of every still that shows the subject, attached as references | Real inference: does the face and clothing hold |
| Photographic finishing | 1 mechanics; 4 taste | 14 recipes, applied at the art director's discretion | Real inference and your eye |
| Apparel layout | 1 | Type, arcs, rules, roundels, stars at exact size; checked against embroidery text minimums | Roman typefaces (only four OFL italics are installed); needs your approval to add |
| Review Pack and HQ | 2 | Per-product readiness, preflight, on-body, packages, held and incomplete lists, approve, request change with confirmation | Real edition to review |
| Local viewer only | 1 | Loopback only, no deployment | Hosting is deliberately not built |

## Remaining development (small, none blocks the first run)
1. Real hosted upscaler for continuous-tone DTG art (probe first).
2. Ingest Apliiq-generated mockups from the design response into the package (shape unverified until a design exists).
3. Audio generation gateway (music, foley), only if sound proves worth it.
4. Creative-review leftovers: named practitioners and eras in the vocabulary, a distinct model family per gate judge, device-sized preview of the Shopify section.
5. Analytics read-back from Shopify and Instagram into the performance ledger.

## What I need from you
1. **Authorise inference:** stage and cap (proposal: $15). I cannot write the authorisation.
2. **Integration scopes:** create `authorized_integrations.json` yourself, for example `{"apliiq_read": true, "shopify_read": true, "shopify_write": true, "meta_container_test": true}` (leave `apliiq_write` and `meta_publish` false until after your first review).
3. **Apliiq:** account, a custom store, and `APLIIQ_APP_ID` and `APLIIQ_SHARED_SECRET` in `.env`; read Apliiq's terms before the first upload; your decoration base costs for `pricing_inputs.json`.
4. **Shopify:** a store, the Apliiq app installed, a custom app with an Admin API token (products, files, metaobjects, collections), `SHOPIFY_SHOP` and `SHOPIFY_ADMIN_TOKEN` in `.env`. Keep products draft.
5. **Instagram:** a professional account, a Meta app, `META_IG_USER_ID` and `META_ACCESS_TOKEN` in `.env`.
6. **Fonts:** permission to download two or three OFL roman typefaces (name, source and size will be asked first).
7. **Optional:** a credit limit on the OpenRouter key; clearance decision on generated artwork before any live sale.

Order of use: inference run and Apliiq and Shopify reads first (no cost beyond inference); writes (hosting, product updates) and container tests next; publish and product creation only after you approve the edition.

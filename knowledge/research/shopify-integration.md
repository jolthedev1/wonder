# Shopify integration research (2026-12-10)

Method: read-only reading of shopify.dev, GitHub READMEs and search results. Nothing was created or run against any store. **[UNVERIFIED]** = not confirmed on an official page I could read (recalled, inferred, or from secondary sources). Admin GraphQL `latest` = **2026-10** per the docs page; pin the version in code (e.g. `2026-10`) and bump deliberately.

Sources:
- Dev Dashboard apps: https://shopify.dev/docs/apps/build/dev-dashboard/create-apps-using-dev-dashboard
- Client credentials: https://shopify.dev/docs/apps/build/authentication-authorization/client-credentials-grant
- Admin GraphQL: https://shopify.dev/docs/api/admin-graphql/latest
- productSet / productUpdate / productByIdentifier: https://shopify.dev/docs/api/admin-graphql/latest/mutations/productSet (and /productUpdate, /queries/productByIdentifier)
- Metaobjects: https://shopify.dev/docs/apps/build/metaobjects
- Rate limits: https://shopify.dev/docs/api/usage/limits and https://shopify.dev/docs/apps/build/apis/graphql-admin/rate-limits
- App template: https://github.com/Shopify/shopify-app-template-react-router
- Horizon: https://github.com/Shopify/horizon ; theme CLI: https://shopify.dev/docs/storefronts/themes/getting-started/create

## 1. Simplest architecture: private app + client credentials + local Python

**Facts (documented):**
- Custom apps can **no longer be created in the Shopify admin**; create the app in the **Dev Dashboard** (Apps -> Create app -> Start from Dev Dashboard), make a **version** (set scopes, leave redirect URL empty for client credentials), **Release** it, then **Install** on the store.
- **Client credentials grant** is for server-side apps acting on stores **in your own organisation**. The app and the store must both appear under the same Dev Dashboard organisation (owning or installing is not enough; check the store is listed there). Exchange Client ID + Client secret at the store's token endpoint (POST `https://{shop}.myshopify.com/admin/oauth/access_token`, body `grant_type=client_credentials`, `client_id`, `client_secret` **[exact path/body: the page defers to the linked example repo; confirm]**). Response: `access_token`, `scope`, `expires_in` (always 86399 s, i.e. **24 h**). Do not send a `scope` parameter. Send the token as `X-Shopify-Access-Token`. Client ID/secret cannot be sent straight to the GraphQL API.
- Scope changes require releasing a new app version and the merchant (store owner) approving it in admin.
- Endpoint: `POST https://{shop}.myshopify.com/admin/api/2026-10/graphql.json`.

**Conclusion:** no hosted component needed for the admin side. A local Python module (`wonder/tools/shopify.py`) can: read `SHOPIFY_SHOP`, `SHOPIFY_CLIENT_ID`, `SHOPIFY_CLIENT_SECRET` from `.env`, fetch a token on demand (cache in memory/file with mode 0600, refresh when <5 min left), and POST GraphQL with `requests`/`httpx`. No Shopify CLI, no React Router template, no Prisma, no tunnel. The React Router template (embedded admin app, App Bridge, Prisma sessions, needs hosting) is only worth it if Wonder HQ must live inside Shopify admin or receive webhooks; it is **not** needed now. Wonder HQ (local viewer) is the UI.

**Needs a hosted component only for:** (a) receiving Shopify webhooks (order/product events) - skip, poll instead; (b) a public storefront-facing app/proxy; (c) Apliiq's Product Search endpoint, if ever used (Apliiq must reach a public URL). None are needed for the one-edition goal. Theme work needs the Shopify CLI (local) with a staff/owner login, not an app token.

**Owner steps (manual, not done by Wonder):** create Dev Dashboard org/app, choose scopes, release, install, place client ID/secret in `.env`. Also confirm the store is in the same organisation as the app; if the store was created independently this may need a store transfer/association **[UNVERIFIED how; check Dev Dashboard store list]**.

## 2. Scopes (propose least privilege, phase them)

Phase A, register + read: `read_products`, `read_inventory`, `read_publications`.
Phase B, commercial prep: add `write_products` (productUpdate, variant price, media attach, collection membership), `write_publications` (publish to Online Store), `read_files`/`write_files` (staged uploads of images are usually covered by write_files **[UNVERIFIED]**).
Phase C, editorial content: `read_metaobject_definitions`, `write_metaobject_definitions`, `read_metaobjects`, `write_metaobjects`, `read_content`, `write_content` (pages, blog articles), `read_online_store_navigation`/`write_online_store_navigation` (menus), `read_themes`/`write_themes` only if Wonder pushes theme files by API (prefer CLI; theme write scopes can be restricted **[UNVERIFIED for private apps]**).
Phase D, analytics: `read_analytics`, `read_reports` (ShopifyQL `shopifyqlQuery` **[UNVERIFIED scope name/availability]**), `read_orders` (only 60 days by default; `read_all_orders` needs approval; protected customer data restrictions apply, avoid customer fields entirely).

Avoid: `write_orders`, any customer scopes, `write_inventory`, `write_fulfillments`, discounts, payments. The Apliiq app owns orders/fulfilment.

## 3. Admin GraphQL operations needed

(Mutation and query names: verified present for productSet/productUpdate/productByIdentifier; others from memory of the stable API, **[UNVERIFIED for 2026-10 -> check schema via introspection or shopify.dev before coding]**.)

| Need | Operation | Notes |
|---|---|---|
| Read product by id | `product(id: "gid://shopify/Product/123")` | numeric id from URL -> build GID |
| By handle | `productByIdentifier(identifier:{handle:"x"})` (verified; `customId` also supported = metafield of type `id`) | returns null if absent |
| By variant | `productVariant(id:)`, or `productVariants(first:, query:"sku:APQ-*")` | SKU search syntax **[UNVERIFIED]** |
| Read variants/options/media/collections/metafields | fields on `Product` | read before any write; store snapshot |
| Update text/SEO/tags/status/handle/metafields | `productUpdate(product: {id, title, descriptionHtml, seo{title,description}, tags, status, metafields:[...]})`. Verified: needs `write_products`; `input` arg deprecated, use `product`; **does not update variants** |
| Variant price | `productVariantsBulkUpdate(productId, variants:[{id, price, compareAtPrice}])` | by existing variant id only |
| Add media | `productCreateMedia` or the media arg of productUpdate (verified: `originalSource` URL, `alt`, `mediaContentType`, async `UPLOADED` -> `READY`); for local files use `stagedUploadsCreate` then attach **[UNVERIFIED which is current]** | append only; reorder with `productReorderMedia`; never delete Apliiq-created media |
| Variant-specific image | `productVariantAppendMedia` **[UNVERIFIED]** | |
| Collections | `collectionCreate` (manual collection), `collectionAddProducts`/`collectionAddProductsV2`, `collectionUpdate`, or `productUpdate` collectionsToJoin **[UNVERIFIED field]** | smart collections use rules on tags: simplest = tag products `edition-001` and use a smart collection rule |
| Metafield definitions | `metafieldDefinitionCreate` (owner type PRODUCT) | pin storefront visibility |
| Metaobject definitions/entries | `metaobjectDefinitionCreate`, `metaobjectCreate`, `metaobjectUpsert` (handle-based, idempotent) **[upsert UNVERIFIED]**, `metaobjectUpdate` | merchant-owned types via API (verified: TOML cannot create merchant-owned) |
| Publish | `publishablePublish` / `publishableUnpublish` to Online Store publication | |
| Pages/articles | `pageCreate`, `pageUpdate`, `articleCreate` **[UNVERIFIED shapes]** | |
| Menus | `menuUpdate` **[UNVERIFIED]** | |
| Analytics | `shopifyqlQuery` (reports) or Orders aggregates | owner consent; avoid PII |
| Draft products | `status: DRAFT` on productUpdate/productCreate | |
| Bulk/large reads | `bulkOperationRunQuery` | for >1000-cost reads |

**productSet warning (verified):** list fields omitted from input (variants, collections, metafields) are **deleted**, and empty options/variants collapse to a default variant. **Do not use `productSet` on Apliiq-linked products.** Use `productUpdate` + targeted bulk variant update.

## 4. Rate limits

- Cost-based leaky bucket. Verified from docs example: `maximumAvailable 2000`, `restoreRate 100`/s (varies by plan **[recalled: standard 1000 pts / 50 per s; advanced 2000/100; Plus 10000/500: UNVERIFIED]**). Single-query max cost 1000; use bulk operations beyond. Array inputs <= 250 items; pagination caps 25,000 objects; on `THROTTLED` back off >= 1 s. Resource throttles: 500k-variant stores limited to 10k new variants/day (irrelevant here).
- Wonder's volume (tens of products) is far below limits. Read `extensions.cost.throttleStatus` from each response and sleep if `currentlyAvailable` low.
- Mutations may fail after partially saving; always check `userErrors` and re-read before retry (documented note).

## 5. Storefront approach

Options:
1. **Horizon** (Shopify's flagship first-party theme, built on theme blocks / nested blocks; Liquid, server-rendered; richer block-level composition; MIT-style repo, Shopify copyright, LICENSE.md not read; derived themes can't be listed in the Theme Store - irrelevant here). Secondary sources say it handles dynamic sources/metaobjects better and ships more sections; also reports of quirks (hard-coded jumbo text styles, no recent-posts block) **[secondary, anecdotal]**.
2. **Dawn** (older reference, section-based, simpler, stable; fewer blocks; more manual Liquid for custom layouts).
3. **Skeleton** (Shopify's recommended minimal starter for new custom themes).
4. Headless (Hydrogen/Storefront API): rejected (hosting, complexity).

**Recommendation:** fork **Horizon** into a local git repo (`storefront/` outside `wonder/` code, or its own repo) and develop with `shopify theme dev` / `theme push --unpublished`. Build a small number of Wonder-specific sections/blocks (Edition cover, Edition story chapter, Look/Product feature, Colophon) that read from **metaobjects** and product metafields via dynamic sources. Keep Horizon's cart/checkout/product templates untouched so Apliiq fulfilment and Shopify checkout stay standard. Keep the first release minimal: home (latest edition cover + product grid), edition page, product pages, about. Theme files are code (Wonder may write them). Final visual judgement stays with critics/owner. Dawn is a fine fallback if Horizon blocks prove awkward. **[Choice is a recommendation; do a time-boxed spike before committing.]**

Editorial edition page: native **metaobject** `wonder_edition` (renderable/publishable capability gives an online store URL **[capability names verified, behaviour UNVERIFIED]**) with child metaobjects `wonder_chapter` / `wonder_look`. Theme template `metaobject/wonder_edition.json` renders sections bound to the entry's fields. Alternatively an Online Store **Page** with a custom template plus metafields; metaobjects are better for structured reuse. Storefront access defaults to none: set public read if the theme/Storefront API needs it (verified).

Brand: wordmark, edition numbers, titles and product lettering are applied by code; ship them as theme assets/files, not model output.

## 6. Proposed data contract (Wonder edition manifest -> Shopify)

`editions/<id>/edition.json` (source of truth) -> mapping:

| Wonder field | Shopify object/field |
|---|---|
| `edition.id` e.g. `001` | metaobject `wonder_edition.handle = edition-001`; product tag `edition-001`; collection handle `edition-001` |
| `edition.number`, `title`, `subtitle`, `date` | `wonder_edition` fields: `number` (integer), `title`, `subtitle`, `published_on` (date) |
| `edition.cover_image` | `wonder_edition.cover` (file_reference) |
| `edition.essay` (rich text) | `wonder_edition.intro` (rich_text) |
| `edition.chapters[]` | `wonder_chapter` metaobjects (`title`, `body` rich_text, `image` file_reference list, `order` integer), referenced via `wonder_edition.chapters` (list.metaobject_reference) |
| `edition.looks[]` / lookbook | `wonder_look` (`title`, `image`, `products` list.product_reference, `caption`) |
| `edition.collection` | Shopify collection (title, description, image, handle) |
| `products[].id` (Wonder id) | product metafield `wonder.product_id` (single_line_text) |
| `products[].shopify_product_id` / `shopify_url` | stored in Wonder (registry), verified by query; never written to Shopify |
| `products[].title`, `description_html`, `seo` | product `title`, `descriptionHtml`, `seo.title/description` (title/description only if owner enabled "Wonder owns copy") |
| `products[].tags`, `edition_id` | `tags` incl. `edition-001`, `wonder` |
| `products[].story` (short) | metafield `wonder.story` (multi_line_text) |
| `products[].edition` | metafield `wonder.edition` (metaobject_reference -> wonder_edition) |
| `products[].care/fabric/fit` | metafields `wonder.fabric`, `wonder.care`, `wonder.fit` - only if supplier-confirmed; otherwise omitted ("needs confirmation") |
| `products[].images[]` (path, alt, role, order) | product media (append, `alt`), `role` in filename or alt prefix |
| `products[].retail_price`, `compare_at` | per-variant `price`, `compareAtPrice` by existing variant id |
| `products[].status` (`draft`/`ready`/`live`) | product `status` DRAFT/ACTIVE; publication to Online Store |
| `products[].provenance` (AI-generated, clearance) | internal metafield `wonder.provenance` (not storefront visible) |
| `homepage.featured_edition`, hero | theme `templates/index.json` and settings via theme file push, or metaobject `wonder_home` |
| `analytics` | read-only pull to `editions/<id>/analytics/` |

All Wonder-owned metafields live under namespace `wonder` with explicit definitions. Do not write namespaces used by Apliiq or other apps (inspect existing metafields on first read **[Apliiq's own metafields UNKNOWN]**).

## 7. Safe "register existing product by URL" flow

Input: pasted admin URL `https://admin.shopify.com/store/<store>/products/<numeric id>`, `https://<store>.myshopify.com/admin/products/<id>`, storefront URL `.../products/<handle>`, bare numeric id, or GID.

1. **Parse locally** (regex). Admin URLs/IDs -> GID `gid://shopify/Product/<id>`. Storefront URL -> handle -> `productByIdentifier`. Reject anything whose host is not the configured store or its custom domain.
2. **Dry-run read only** (needs `read_products`): fetch id, title, handle, status, vendor, tags, options, variants (id, sku, title, price, inventoryItem tracked), media (id, alt), collections, metafields (namespace/key list), `onlineStoreUrl`. Do not request customer data.
3. **Validate** and show results in Wonder HQ before saving:
   - Product exists, belongs to this shop.
   - Not already registered to another Wonder product (registry check, one-to-one).
   - Variants' SKUs match `APQ-` pattern (Apliiq-linked); warn if some or none do (may be unlinked/manual).
   - Variant count equals expected colours x sizes from the package (warn, not block).
   - Status is DRAFT (warn if ACTIVE: live product, edits are customer-visible).
   - Vendor/tags noted. Currently-set price vs package price band shown.
4. **Owner confirms** the match (title + first image + variant list) in HQ. Record `registry.json`: `{wonder_product_id, shopify_gid, handle, apliiq_skus[], variant_ids[], registered_at, snapshot_hash, snapshot_path}`. Save full raw snapshot under `editions/<id>/shopify/snapshots/`.
5. **Plan** (dry-run default): generate a diff of intended changes (copy, SEO, tags, new media, metafields, collection join, variant price). Highlight forbidden changes (none allowed: SKU/options/variant add-remove/inventory/title-change if the owner says Apliiq depends on the title **[UNVERIFIED that title matters]**).
6. **Apply** with explicit owner approval and `WONDER_STAGE` allowing Shopify writes: `productUpdate` (no variants), `productVariantsBulkUpdate` for price only, media append, `collectionAddProducts`, metafields. Re-read after each write and compare with the plan; log each mutation and its `userErrors` to the ledger. Idempotency via read-compare.
7. **Drift check** on each HQ load: compare the product's SKUs/variant ids against the registry; if SKUs changed or variants disappeared, mark "Apliiq link may be broken" and stop writes.
8. **Never**: `productCreate`, `productSet`, `productDelete`, variant create/delete, inventory mutations, order or fulfilment mutations.

Duplicate-prevention: registry key = Shopify GID; additional check on SKUs; creation is not offered anywhere in HQ for Apliiq-fulfilled products.

## 8. Reading analytics

Prefer ShopifyQL via `shopifyqlQuery` (needs `read_reports`; plan/availability **[UNVERIFIED]**) or order aggregates with `read_orders` limited to 60 days. Poll daily by script; no webhook server. Do not export customer fields. Store-level online-store analytics may not exist without these scopes; the owner can also paste CSV exports into `taste/` as a fallback.

## 9. Risks and open items

- Dev Dashboard / org / store association (section 1) is owner-only and may differ from docs; verify before assuming client credentials will work for the existing store.
- Apliiq app permissions include "edit products", so its sync may overwrite things on re-push; keep Wonder edits after the Apliiq push, and record snapshots so drift is detectable.
- Theme push to a live theme is irreversible-ish; always push `--unpublished` and let the owner publish.
- Token handling: never log the secret or token; the 24 h token is memory/short-lived only.
- Exact scope strings, `shopifyqlQuery` access, metaobject `renderable` online-store behaviour, and the `Product` field names in 2026-10 need confirmation by schema introspection (read-only `__schema` query) when the owner authorises the connection.

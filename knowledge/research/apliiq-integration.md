# Apliiq integration research (2026-12-10)

Method: read-only. Sources are official Apliiq help-centre pages (help.apliiq.com) and the Shopify App Store listing. apliiq.com itself was not needed. Nothing was run, no accounts, no contact. Items marked **[UNVERIFIED]** come from search snippets, a truncated page, or inference. Re-read the live page before building against any of it.

Key sources:
- API overview: https://help.apliiq.com/portal/en/kb/articles/apliiq-api-overview
- Authentication: https://help.apliiq.com/portal/en/kb/articles/authentication
- Product API: https://help.apliiq.com/portal/en/kb/articles/product-api
- Design API (Create Design): https://help.apliiq.com/portal/en/kb/articles/create-design
- Artwork API: https://help.apliiq.com/portal/en/kb/articles/artwork-api
- Create Order: https://help.apliiq.com/portal/en/kb/articles/create-order
- Product Search endpoint: https://help.apliiq.com/portal/en/kb/articles/using-product-search-endpoint
- Mockup templates: https://help.apliiq.com/portal/en/kb/articles/how-to-generate-product-mockups-via-apliiq-api-with-mock-up-templates
- Shopify app listing: https://apps.shopify.com/apliiq
- Adding products to Shopify: https://help.apliiq.com/portal/en/kb/articles/how-do-i-add-products-to-my-shopify-store
- Inventory sync: https://help.apliiq.com/portal/en/kb/articles/how-to-sync-inventory-from-apliiq-warehouse-to-shopify
- Unlink: https://help.apliiq.com/portal/en/kb/articles/how-to-unlink-dropshipping-products
- Multi-colour variants: https://help.apliiq.com/portal/en/kb/articles/how-to-add-more-than-one-color-to-a-product

## 1. Two separate integration paths exist

A. **Apliiq's native Shopify app** ("Apliiq - Print On Demand", free install, charges only per fulfilled order; optional VIP $39.99/mo). The designer in Apliiq's web customiser pushes a design to Shopify ("add to store" / "create new product"). The app then auto-forwards Shopify orders to Apliiq and posts tracking back.

B. **Apliiq REST API** (`https://api.apliiq.com/v1`, JSON over HTTPS, HMAC auth). Intended for custom stores / ERP / POD platforms. Apliiq states that anything the native connectors (Shopify, Etsy) do can generally be done via the API.

Both operate on Apliiq "designs" (a blank product + colour + artwork per location + decoration service). A Shopify product is a downstream mirror of an Apliiq design.

## 2. Officially documented AND automatable via API

| Capability | Endpoint / detail |
|---|---|
| Blank catalogue list | `GET /v1/Products?PageNumber=1&PageSize=50` (PageSize cap currently 500; empty array = end; ~1,600+ items) |
| Blank by id | `GET /v1/Product/{Id}` |
| Blank by style code | `GET /v1/Products?StyleCode={sku}` (only documented filter) |
| Blank data returned | `Id`, `Code`, `SKU`, `Name`, `DetailName`, `Features`, `Benefits`, `Description`; `Sizes[]` (Id, Name, Weight, PlusSize_Fee); `Colors[]` (Id, Name); `Services[]` = decoration types with `AvailableColors`; `Locations[]` = print areas (Id, Name, `DesignBox`, `ImagePath` on style-code query); `Subscriptions[]` (labels/placements, RemainInventory); `Price`, `Currency_Code` |
| Decoration services listed | transfer print, neck print, patches, private label, woven label, embroidery, fabric print (sublimation), screen print. Design API accepts `print`, `applique`, `dtgprint`, `sublimation`, `embroidery`, `transfer_print` (availability depends on product) |
| Example blank | Id 409, SKU C1717, Comfort Colors Heavyweight Tee, 9.55 USD, sizes S-XXXL, ~70 colours, locations Front/Back/Left/Right |
| Artwork upload | `POST /v1/Artwork` JSON `{Name (<=50 chars), ImagePath (https URL, no base64)}`; max 12 MB; returns `Id`, `WtoHRatio`, `DateCreated`, `Name`. File types not listed. |
| Design creation | `POST /v1/Design`: `ProductId`/`ProductCode` (required, must agree), `ColorId` (required), optional Name/Description, `Locations[].Id`, `Locations[].ImagePath` (https mockup, ideal 944x1440, no query string), `Locations[].Artworks[]` (Id, `Service`, `PrintColors` hex max 6 for print/embroidery, `Note` for production team, `BoxId`), `Subscriptions[]` (placement + Label.Id; only one private-label per request), `MockupTemplateId`. Response returns design `Id` and `Variants[]` (SKU, size name, weight, PlusSize_Fee) and generated mockup paths. Max file 6 MB; same artwork Id may not repeat within one request. |
| Variants / SKUs | Created per size as part of the Design response. Order line SKU format `APQ-########S#A#` (documented in Create Order). |
| Order creation | `POST /v1/Order` with `id`, `number`, `name`, `order_number`, `line_items[]` (`id`, `title`/`name`, `quantity`, `price`, `sku`), `shipping_address` (required), optional billing, `shipping_lines.code` = `standard`/`upgraded`/`rush`. 200 OK, 202 accepted-not-processed, 401. Items are identified only by Apliiq SKU. |
| Get orders | list by month/year, or single order |
| Fulfilment webhook | Apliiq POSTs tracking to a URL you register on the Stores page; signed with `x-apliiq-hmac` header |
| Auth | Header `x-apliiq-auth: RTS:SIG:APPID:STATE`. RTS = unix seconds; STATE = unique nonce; SIG = Base64(HMAC-SHA256(secret, APPID+RTS+STATE+Base64(UTF8 body) or "")). Page contains inconsistencies (header shown as `Authorization: x-apliiq-auth ...` in one place; "HMACSHA265" typo; hex vs Base64 ambiguity) -> confirm against a first harmless GET. |
| Credential access | API key (APPID) + Shared_SECRET appear on the Apliiq **Stores** page, and you must **add a custom store** first. Secret stays server-side; reset from the custom store if leaked. |

Caveats stated by Apliiq: no sandbox (testing = real order with valid payment, then cancel); rate limits "TBD"; docs expect a "full stack developer"; support `developer@apliiq.com` (via the API technical-support article).

## 3. Possible but UNVERIFIED

- **Pricing for a given decorated design**: Product API gives blank `Price` and `PlusSize_Fee`; decoration fees per location/colour/stitch count are not documented in what was read. The remaining ~21k characters of the Product API page were not read. Decorated unit cost is probably visible in the customiser's "base cost" step (documented as a manual UI step), not via API. **[UNVERIFIED]**
- **Whether `POST /Design` links a design to a Shopify product.** No Shopify/store product id field is documented in the request. Designs created by API may exist only inside Apliiq and still need the UI "dropship this product / add to store" step to create the Shopify product. **[UNVERIFIED]**
- **Product Search endpoint** (`store_ProductId`, `name`, `imageUrls`): this is a URL *you* host and register under the store's webhook settings; Apliiq calls it to find/match store products ("link store products to products in Apliiq", "update existing products"). It exists for custom-store integrations. Whether the Shopify app uses an equivalent internally is unknown. **[UNVERIFIED]**
- How Apliiq stores the Shopify link: the strongest evidence is that the **Apliiq SKU on each Shopify variant is the identifier** (inventory-sync article: "your SKU is the identifier"; unlink article: deleting the Apliiq SKU on a variant stops fulfilment of that variant). So the link is most likely `Shopify variant SKU (APQ-...) -> Apliiq design variant`, plus possibly a stored Shopify product id on Apliiq's side. **[inference; high plausibility]**
- Shopify app scopes: listing shows it requests "edit products (inventory, products, collections)", "edit orders (fulfilment, third-party fulfilment, 60 days order history)", "edit other data (locations, product publications)", customer data and staff data. Exact scope strings are not published in what was read.
- Whether editing title/description/images/price/tags/collections in Shopify afterwards is safe. Apliiq itself tells sellers to "review and edit the listing in Shopify after it loads", and the price is set by the seller at add-to-store. Nothing read says that editing these breaks fulfilment. **[safe in practice by inference, not documented]**
- Whether the app re-syncs and overwrites Shopify product content on later pushes from Apliiq. Documented only that "add variants to existing products" attaches new colour variants to an existing Shopify product. **[UNVERIFIED overwrite behaviour]**
- Embroidery stitch-count/size limits, print-area dimensions in inches/px: `Locations[].DesignBox` exists in the API but units/meaning were not read. The mockup article shows 10"x10" centre chest = 3000x3000 px (300 dpi). Anything beyond that = "needs confirmation".

## 4. Manual only (as documented)

- Creating the Apliiq account/store connection, installing the Shopify app, approving permissions.
- Generating API key + secret (needs a custom store; keep the Shopify app store separate).
- Building products in the web customiser, clicking "dropship this product" -> "add to store" -> "create new product" (new Shopify product with one variant per size, images copied).
- Setting retail price after seeing base cost.
- Adding extra colours: create design in new colour, "add variants to existing products", pick the Shopify product. Wrong product choice must be undone manually in Shopify. Newer flow can add up to 3 colour variants at once.
- Inventory sync from Apliiq warehouse (select variants, "Sync Inventory").
- Test orders (place + cancel), taxes, VIP membership, cancel membership.
- Order review mode (auto-process by default; manual review optional).

## 5. Restrictions

- **Screen-printed products cannot be dropshipped/sent to Shopify**, nor can products using Apliiq's house/deadstock fabric library. If "dropship this product" is greyed out, it can't be done. Screen print via the API Design call may still be creatable but is not an on-demand SKU. **Wonder must default to DTG/DTF-style print, embroidery, transfer, patches, labels** and check each blank's `Services`.
- Max 6 colours for embroidery/print; 6 MB design artwork; 12 MB artwork upload; https URLs only; no query strings on mockup URL.
- Shopify app must be installed before any sync.
- Experimental AI output vs cleared artwork: see `model-terms.md`. Do not upload anything to Apliiq that is not cleared for commercial use.
- Apliiq terms of service (IP warranties on uploaded art, brand-name use, content rules) were not read. **[needs owner review before first upload]**

## 6. Recommended architecture for Wonder

Principle: Apliiq owns the *physical product and fulfilment link*; Wonder owns the *commercial presentation*. Wonder never creates Shopify products and never touches SKUs or variant structure.

1. **Wonder produces a manufacturing package** per product (local, no API): print-ready artwork files (named per location), mockup images at 944x1440 and 3000x3000 variants, blank style code/colour shortlist (names only, "needs confirmation" for any id), placement + decoration service + hex print colours (<=6), size run, production notes, artwork provenance/clearance status, and intended retail price band. Format: `editions/<id>/manufacturing/<product>/package.json` + files.
2. **Optional (Phase 2, read-only API)**: a local script with the owner's API key calls `GET /Products?StyleCode=` to validate that a chosen blank offers the colour, service, and location, and records `Id`, `ColorId`, `Locations[].Id`, blank `Price`. Needs the owner to create the custom store and put key/secret in `.env`. No writes. Sandbox absence means keep it GET-only.
3. **Owner creates/approves in Apliiq**: uploads package artwork in the customiser (or later via Artwork+Design API once the owner authorises that stage), reviews base cost, dropships to the connected Shopify store. This yields a Shopify product in **draft** status where possible. **[UNVERIFIED whether Apliiq creates it draft or active; the owner should unpublish it/keep it draft immediately]**
4. **Owner registers it in Wonder HQ** by pasting the Shopify admin product URL or numeric ID. Wonder extracts the id, then (with the Shopify integration, see `shopify-integration.md`) reads the product and runs the safe-registration checks: variants have SKUs starting `APQ-`, one variant per expected size/colour, status is draft, no duplicate registration, and records a snapshot.
5. **Wonder prepares commercial content**: copy, images (lifestyle plus mockups), tags, collection membership, SEO, metafields, edition links. It applies them with **targeted updates** to the existing product only (description, SEO, tags, media append, metafields, collection join, status, and price on variants *by existing variant id*). It never uses create/replace semantics and never edits or removes SKUs, options, variants, or inventory settings.
6. **Owner publishes** (or approves Wonder publishing) after a test order through the Apliiq-connected flow (documented first-time step: place test order, confirm it appears in Apliiq orders, cancel).

Guardrails (hard rules for Wonder tools):
- Never create a product when a URL/ID is supplied; fail if not found.
- Never delete/rename variants or SKUs; never touch products without the `APQ-` SKU pattern unless the owner marks them "manual".
- Never replace the media list wholesale; append new media and reorder by id (Apliiq-copied mockups stay).
- Price changes: only variant price (retail), never below Apliiq base cost + shipping band recorded in the package (cost data is "needs confirmation" until the owner supplies it).
- Preflight snapshot before every write; log to ledger; dry-run default.
- Do not call `POST /Order` or the Apliiq order API from Wonder; the Shopify app does fulfilment. Duplicate sending would create double production orders.

Why not the Apliiq API end-to-end now: no sandbox, undocumented Shopify linking via API, undocumented pricing for decoration, and a hands-on owner approval step is wanted anyway. The API is useful later for read-only validation and (optionally) artwork/design creation.

## 7. Questions to resolve (owner or Apliiq support, via the owner only)

1. Does `POST /Design` + some flag create/link the Shopify product, or only the UI path? Is the product created draft?
2. What exactly does Apliiq key on to link a Shopify product (SKU, product id, tags, metafield)? Does it overwrite title/description/images on re-push?
3. Is editing price/description/images/tags/collections in Shopify safe? (Believed yes.)
4. Decoration price sheet (DTG, embroidery per-stitch tiers, labels), minimum print resolution, print area sizes per blank, file types accepted by Artwork API.
5. API access eligibility ("full stack developer" wording) and rate limits.
6. Apliiq terms on AI-generated artwork and IP indemnity.

# Performance and fashion intelligence (2026-12-10)

Tags: **V** = read on an official page this session; **S** = search snippet / secondary page; **M** = memory or professional convention, unverified. Nothing here authorises spend, accounts, scraping, downloads or contact. No API was called; only public documentation pages were read. Failures to fetch are noted as UNVERIFIED.

## Part 1. Creative performance intelligence

### 1.1 What the evidence says predicts social performance (M unless tagged)
Honest status: there is no published, reliable model of "what will perform" for a new small brand. What exists is platform behaviour, practitioner convention and a few robust regularities.
- **Distribution-driving signals (strongest practitioner consensus):** watch/hold rate and first-3-seconds retention for video; shares (sends) and saves for everything; replays/loops. Meta's own metric set mirrors this: Reels expose `reels_skip_rate` (share of views skipped in the first 3 seconds), `ig_reels_avg_watch_time`, `shares`, `saved` (V, section 1.3). Likes are the weakest signal (cheap, low intent).
- **Intent signals:** saves = "I want this later" (good for product/reference content); shares/sends = "someone else should see this" (best for reach to non-followers and for brand discovery); profile visits and follows after a post = acquisition; link taps/site sessions = commerce intent.
- **Comprehension in the first second:** a stranger must grasp "what is this" in one glance with sound off. Posts that need the caption to make sense underperform. This is testable pre-launch by the existing blind-comprehension step, and is one of the few useful pre-launch predictors.
- **Novelty vs familiarity:** the audience rewards the familiar format with a surprising content; wholly novel formats are under-distributed because the system has no prior. For Wonder: keep a recognisable container (consistent grid logic, caption voice, wordmark placement) and put the invention inside it.
- **Small-account reality:** with a few hundred followers, reach is dominated by non-follower distribution, so one post's numbers are very noisy (an order of magnitude between near-identical posts is normal). Account size, posting time and topic seasonality confound everything. Treat any single post as an anecdote.

### 1.2 Pre-launch predictors: weak vs useful
| Useful (cheap, falsifiable) | Weak / misleading |
|---|---|
| Blind comprehension: can a naive model/person name what it is in one glance (already in the tournament) | LLM aesthetic scores (numeric) of any kind |
| Thumbnail test at feed size (grid tile 3:4 and 1:1 crop, sound off) | Embedding novelty used as quality (it measures difference, not appeal) |
| Pairwise preference between two candidates from a cross-family critic, with reasons | Producer-family self-assessment |
| "Would a stranger send this to a friend, and what would they say?" (forces a concrete share motive) | Owner's gut on a single item (valuable as taste, poor as a predictor of audience reaction; log it anyway) |
| Hook-in-first-frame check for video; text-free legibility | Trend-matching without a point of view |
| Technical defects caught by planted-defect checks | Hashtag/caption optimisation tools |
Pre-launch predictors are hypotheses to be calibrated (1.6). None is allowed to reject or approve on its own (project rule: novelty informs, never auto-rejects).

### 1.3 Why AI-critic scores must not be treated as performance predictions
1. Critics were validated against owner taste and planted defects (architecture section 3), not against audience behaviour. Agreement with the owner is not predictive validity for strangers.
2. LLM judges show known biases (position, length, self-family preference, favouring polished/"AI-looking" imagery M). Cross-family judging reduces but does not remove them.
3. Scores are ordinal at best; averaged numeric scores create false precision. Use prose and pairwise wins.
4. Base rates matter: if most posts get median reach, a critic with no information still "predicts" the median. Judge against a naive baseline (always guess "middle").
5. Outcome noise at our size (1.1) means we cannot detect a modest effect for a long time. Say "not yet known" in reports.
Rule: critic output is labelled `judgment`, never `forecast`. A forecast is only a ledger entry (1.4) that is later scored.

### 1.4 Official metrics available
**Instagram Graph API, media insights (V, developers.facebook.com media insights reference):**
- Feed posts: `reach`, `views`, `likes`, `comments`, `saved`, `shares`, `reposts`, `follows`, `profile_visits`, `profile_activity`, `total_interactions`, `facebook_views`. `impressions` deprecated for media created after 2024-07-02 (older media keep it).
- Reels: `reach`, `views`, `likes`, `comments`, `saved`, `shares`, `reposts`, `total_interactions`, `ig_reels_avg_watch_time` (average play time), `ig_reels_video_view_total_time` (total incl. replays; page says "in development"), `reels_skip_rate` (share of views skipped in first 3 s; "estimated, in development"), `crossposted_views`.
- Stories: `views`, `reach`, `replies`, `navigation` (breakdown `story_navigation_action_type`), `link_clicks`, `follows`, `profile_visits`, `shares`. Story insights expire after about a day; a `story_insights` webhook (Facebook Login only; not supported on Instagram Login) is the official capture route; stories with fewer than 5 viewers return error 10; `replies` is 0 in Europe/Japan.
- Carousel: the media insights table lists no carousel column and says insights are unavailable for media inside an album; the album parent behaves as a feed post. Per-slide retention/swipe depth is NOT available. M: check live; UNVERIFIED for album-parent fields.
- Behaviour: data can lag up to 48 hours (V); unavailable insights return an empty data set not 0 (V); metrics stored up to 2 years (V); `total_*` variants only with Facebook Login (V). Poll at 24 h, 72 h, 7 d, 28 d and store each snapshot with timestamp.
- Permissions: Instagram Login: `instagram_business_basic` + `instagram_business_manage_insights`; Facebook Login: `instagram_basic` + `instagram_manage_insights` (+ `pages_read_engagement`) (V). The publishing doc assumed only `basic`; the token needs the insights scope added (owner action, later).
- No per-viewer retention curve, no per-second graph, no audience-by-post demographics via API (M; the app shows a retention curve but the API gives average watch time and skip rate only).
**Account-level (V, user insights reference):** `reach`, `views` (breakdowns `media_product_type`, `follower_type`), `accounts_engaged`, `likes`, `comments`, `saves`, `shares`, `reposts`, `replies`, `total_interactions`, `follows_and_unfollows`, `profile_links_taps`, `follower_demographics`, `engaged_audience_demographics`. `period=day`; `metric_type=time_series` or `total_value` (breakdowns need `total_value`); `since`/`until` Unix timestamps, default last 24 h; up to 48 h delay; follower count/online followers/follows_and_unfollows/demographics need 100+ followers. `profile_views` and `follower_count` were not in the page's metric table (check the live docs index). Account-level `reach` is de-duplicated, so it is not the sum of per-post reach.
**Shopify (S/M; see shopify-integration.md section 8, which marks scope names UNVERIFIED):** orders and line items via Admin API (`read_orders`, 60 days by default, `read_all_orders` needs approval; customer fields are protected data: do not export); product-level sales = aggregate `lineItems` by product id/variant; ShopifyQL (`shopifyqlQuery`, `read_reports`) for sessions, conversion rate, sales by product, referrer and UTM (availability by plan UNVERIFIED); admin Analytics > Reports has CSV export as a fallback (owner pastes into `taste/`). UTM attribution: tag every outbound link `utm_source=instagram&utm_medium=social&utm_campaign=<edition>&utm_content=<asset_id>`; Instagram link-in-bio and story link taps are the only click path for most small accounts, so session counts will be tiny and attribution partial (M). Never put personal data in UTM.

### 1.5 Ledgers (plain JSONL, append-only, files in `editions/<id>/ledger/`; separate files so predictions and observations never mix)
**Prediction ledger `predictions.jsonl`, written BEFORE publish (decision time), immutable:**
```
{"pred_id","ts","edition","asset_id","media_type","surface":"feed|reel|story|carousel|product",
 "content_hash","caption_hash","planned_slot","angle":"what the post is for (reach|save|product|brand)",
 "predicted_tier":"low|mid|high|breakout","tier_basis":"reach|saves_per_reach|shares_per_reach|avg_watch",
 "reasons":["<=3 concrete sentences incl. the share motive"],"confidence":"low|med|high",
 "features":{"comprehension_blind":"pass/fail","hook_in_first_frame":bool,"text_on_image":bool,"faces":bool,
   "palette":"...","style_slugs":[...],"novelty_nn_dist":0.0,"format_family":"...","duration_s":0},
 "judges":[{"role","model_family","model_id","prompt_version","verdict_hash"}],
 "pairwise_context":"won against <asset_id> in <tournament_id>",
 "owner_gut":"optional high|mid|low","knowledge_version":"git sha"}
```
Tiers are defined by the account's OWN trailing distribution (terciles of the last N posts' reach or per-reach rates), recomputed at scoring time, not absolute numbers.
**Observation ledger `observations.jsonl`:** `{obs_id, asset_id, media_id, permalink, snapshot_age_h, ts, metrics{...raw API names...}, followers_at_time, publish_ts, boosted:false, api_empty:[names]}` plus `shopify.jsonl` rows `{asset_id|product_id, window, sessions, atc, orders, units, revenue, source:"utm|admin"}`. Raw values only, no derived fields; derived rates computed in analysis code. Store `media_id` and permalink from publish day one (as instagram-publishing.md says).
**Join key:** `asset_id` (stable hash). A product linked to a post carries `asset_id` in the UTM content field and in an internal metafield.

### 1.6 Calibration for very small samples
- **Do not calibrate on the first 10 posts.** Before ~20 posts of a comparable format, only log. At ~20-30 start reporting; claim nothing at under 30 per tier comparison (M: standard minimum for rank statistics).
- **Rank correlation:** Spearman (or Kendall tau, better for ties/small n) between predicted tier (ordinal) and observed rate (per-reach saves, shares, avg watch). Report tau with a bootstrap interval; at n=20 an interval of roughly +-0.4 is normal, so "tau 0.3" is not evidence. Compare to a shuffle baseline.
- **Hit rate by tier:** share of "high" predictions landing in the top third of observed outcomes vs 33% by chance. Report counts, not percentages alone ("4 of 7").
- **Beta updating per judge/feature:** treat "predicted high and was top-third" as a Bernoulli trial per judge version, prior Beta(1,2) (expect 1/3 by chance); posterior mean and 80% interval. Tells you "is this judge better than chance yet", sample-size-honestly. Weakly informative priors, nothing fancy.
- **Normalise for confounds:** use rates (saves/reach, shares/reach), same age snapshot (7 d), same surface; flag posts that had unusual events (reshared by a large account). Do not pool Reels with carousels.
- **A/B and bandit caveats:** you cannot split-test one audience on Instagram without Meta's tools (ads cost money; out of scope). Sequential posts are not independent (audience fatigue, algorithm state). Bandits need hundreds of trials per arm; at <100 posts use "rotate deliberately, log, compare in pairs", not an allocation algorithm. Holdout idea: occasionally post a candidate the system ranked LOW (clearly marked `explore`) so calibration sees both ends; otherwise selection bias hides critic errors.
- **Minimum sizes (M):** to detect a 2x difference in save-rate between two formats you need on the order of 15-30 posts each; to detect a 20% difference, hundreds. State that plainly in reports.
- **Report format:** a short prose "what we expected, what happened, what we still cannot tell", never a dashboard with a single number.

### 1.7 Guardrails: do not optimise engagement at the expense of brand equity
1. Engagement metrics are inputs to LEARNING, never the objective. The objective is brand quality + eventual sales; owner decides.
2. Metric hierarchy: shares/saves/profile-follows and (later) product sessions and sales over likes/reach/views.
3. A brand-fit veto outranks performance: a high performer judged "technically strong but not Wonder" is not repeated. Log the veto.
4. No engagement bait (giveaway loops, "comment to get", rage/shock hooks), no trend-chasing that breaks the editorial voice, no purchased reach, no auto-reposting of whatever worked.
5. Cap exploitation: no more than about 1 in 4 posts may imitate a prior winner's format; novelty/variety is protected.
6. Watch for homogenisation drift: track format diversity across posts and run the existing diversity-aware shortlist on the calendar, not only on assets.
7. Never change a past post's media to chase numbers; learn forward only. Keep AI disclosure (`is_ai_generated`) on regardless of its effect on reach.
8. Pair every performance review with a qualitative owner review of the grid as a whole.

## Part 2. Fashion intelligence

### 2.1 How independent studios find commercially desirable products (M; consistent with apparel-methodology.md)
- **Assortment architecture:** capsule roles already defined (hero, staples, quiet pieces, one risk, optional bridge). Commercial practice adds: most revenue comes from a few staples (M, roughly 60-70% from the top 20-30% of styles is a common retail rule of thumb, UNVERIFIED for POD); heroes sell attention more than units; risks are R&D. Plan the capsule so one piece is the obvious first purchase (cheapest credible entry) and one is the aspirational item.
- **Price architecture:** an entry item (cap, tee or sticker-class), a core band (tee/crew/hoodie), a top item (embroidered hoodie/jacket). Keep gaps meaningful (about 1.3-1.6x between adjacent tiers, M). Price from perceived value of the garment and finishing (embroidery, label, heavy blank), not from edition lore. Prices of Apliiq base cost and shipping are "needs confirmation" (apliiq-integration.md); never invent margins.
- **Trend vs perennial:** perennial silhouettes (boxy tee, crewneck, dad cap, tote) carry a distinctive idea; a trend colour or print is a seasonal accent. Rule M: 70-80% perennial garment, 20-30% of the capsule carrying the current note.
- **Drop cadence:** small independents typically do tight drops (4-8 pieces) every 4-8 weeks, or one seasonal capsule with a restock of winners (M). With print-on-demand there is no inventory risk, so cadence is limited by creative quality and content calendar, not stock; do not drop faster than Wonder can maintain quality (one extraordinary edition first).
- **Sell-through learning:** with POD, "sell-through" becomes: units per page view, add-to-cart rate, units per colour/size, returns, per-piece repeat interest (email/wishlist later). Learn per ROLE (did the staple outsell the hero?) rather than per design; sizes and colourways sold are as informative as the design. Keep learning forward into the next capsule's role mix.
- **Pre-sale validation without inventory:** with POD, listing a piece can itself be the test; but listing is a publishing/store action and needs owner authorisation.

### 2.2 Free/legal signals
| Signal | Status |
|---|---|
| Google Trends (trends.google.com, public interface; no official stable API, M) | Free; manual/low-volume use; relative interest only; do not automate heavy scraping (terms UNVERIFIED) |
| Resale/marketplace listings (eBay sold listings, Etsy, Grailed, Depop) | Public pages viewable by hand; their ToS generally forbid automated scraping (M); use an owner-run manual sample and record observations, or each site's official API with owner-approved account later |
| Museum costume collections (Met Costume Institute via Met Open Access CC0, Cooper Hewitt, Smithsonian, Rijksmuseum, V&A rules differ) | Legal for study; verify per-object rights |
| Fashionpedia vocabulary | See apparel-methodology.md (licence UNVERIFIED) |
| Retailer public pages, runway/lookbook photo sites | View for analysis by hand; do not scrape or reuse imagery (copyright) |
| Pinterest, Instagram | Do NOT scrape or use unofficial APIs (ToS; project rule). Only the official APIs for our own account |
| Own Instagram/Shopify data | The primary legitimate signal once live |

### 2.3 How an apparel critic should evaluate desirability
Critics see the actual garment mock/photograph (not the concept text) and answer separately, in prose:
1. **Garment first:** would you wear this specific garment with the decoration removed? Colour, silhouette, fabric weight plausibility.
2. **Stranger test:** remove edition name and caption (already in methodology); would a person who never read the story buy it?
3. **Wearability map:** who wears it, where, with what three other items they own? If no answer, it is a costume.
4. **Price-story fit:** is the finish (embroidery, label, heavy blank) enough to justify a plausible price band? (Do not state prices as fact.)
5. **Decoration legibility on body:** scale at conversation distance, placement logic, colour contrast against the garment; reads as fashion not merch.
6. **Risk role:** is it the one risk, or has the capsule drifted into three?
7. **Separate verdicts (project rule):** technical execution vs Wonder fit vs entertainment vs consumer desirability; "technically strong but not Wonder" and "nothing is good enough" are valid outputs.
Critic must be a different family from the producer, see images, and prefer pairwise comparison against a real-brand anchor product it is told is a good benchmark.

### 2.4 Print-on-demand economics realities
- **General (M):** POD gives zero inventory risk but thin margins, per-piece cost far above bulk (M), longer unit lead time, limited fabric/decoration choice, and sample-before-selling needs. Shipping and returns often erase margin on low-price items. Discounting hurts more than on bulk-made goods.
- **Apliiq (V only from earlier sessions, see apparel-methodology.md section 5 and apliiq-integration.md):** embroidery default max 4x4 in or 15,000 stitches; oversized embroidery on hoodies/joggers/outerwear at +$0.40 per extra 1,000 stitches above 15,000; up to 5 thread colours online; first-order digitising correction and sample recommendation; screen print is not drop-shippable. All base prices, minimums, lead times, margins and shipping: "needs confirmation" (not verified in this task; not re-fetched).
- Implication: price on perceived value of finishing (embroidery, labels, heavy blanks) and keep the entry tier price low enough to be an impulse buy for a new brand; compute margin only from owner-confirmed supplier quotes.
- Avoid unproven claims such as "average POD margin X%".

## Part 3. Reference imagery strategy

### 3.1 Open archive APIs (checked 2026-12-10; V = read official page now)
| Source | Access / limits | Useful fields | Licence field |
|---|---|---|---|
| Met Open Access (V, metmuseum.github.io) | No key. "Limit request rate to 80 requests per second". Endpoints `/public/collection/v1/objects`, `/objects/{id}`, `/departments`; `v1.1/search` paginated (limit default 100, max 500, offset+limit <= 10,000); old `/search` retired 2026-10-01 | `primaryImage` (full JPEG), `primaryImageSmall`, `additionalImages`, `tags` (AAT/Wikidata URLs), `objectBeginDate/EndDate`, `artistDisplayName`, `department`, `medium`, `objectURL` | `isPublicDomain` boolean per object; `rightsAndReproduction` for credit lines. Check per object; data CC0 |
| Art Institute of Chicago (S: api.artic.edu docs returned 403 to my fetcher) | No key for read (S); rate limit conflicting in secondary sources (60/min per IP vs none documented), treat as <= 1 req/s and verify | `image_id` + `config.iiif_url` -> IIIF URLs you construct (so thumbnails of chosen width are server-side, no download needed to index); `is_public_domain`; `term_titles`/`style_titles` | `is_public_domain`; API data CC0 (S) |
| Cleveland Museum of Art (V, openaccess-api.clevelandart.org) | No key mentioned, no rate limit stated; be polite (<=1-2 req/s). Data CC0 | `images.web` (900 px JPEG), `print` (3400 px), `full` (TIFF) each with url/filesize/width/height (filesize lets us estimate bytes without downloading); `creators`, `creation_date_earliest/latest`, `artist_tags` filter (no tags field) | `share_license_status`: CC0 / Copyrighted / Other; only CC0 works give CC0 images |
| Rijksmuseum (V, data.rijksmuseum.nl) | New API: Search `https://data.rijksmuseum.nl/search/collection` (Linked Art), "No API key is needed"; also OAI-PMH, LDES, data dumps, IIIF. Rate limit not stated. Old key-based api (`rijksmuseum.nl/api`) is superseded (M) | Search returns 100 IDs per page; each resolves via Linked Art record to creator, date, subject terms, IIIF image service (details on /docs/iiif/, not read) | Public domain data policy (earlier session V: Rijksmuseum data policy); per-object rights in record, not read |
| Smithsonian Open Access (S: official page returned 403) | API key from api.data.gov (free signup); api.data.gov default 1,000 requests/hour; DEMO_KEY far lower (S). Docs: edan.si.edu/openaccess/apidocs. Needs owner to register a key = account creation: ask first | EDAN JSON with `online_media`, `content.descriptiveNonRepeating`, `freetext` (dates, names, topics); CC0 flag per media | Check `usage.access = "CC0"` per media (M, UNVERIFIED) |
| Library of Congress (V, loc.gov/apis) | No key; JSON/YAML API 20 requests/minute; exceeding blocks you for an hour; may serve 429/CAPTCHA earlier | `?fo=json` on collections/search; `image_url` list at multiple sizes, `date`, `contributor`, `subject`, `rights` | Free to Use and Reuse collections (earlier V); `rights` text per item must still be read |
| NYPL Digital Collections (UNVERIFIED: api.nypl.org did not resolve) | M: needs a free token from the NYPL developer site; Digital Collections has a public-domain filter and per-item `rightsStatement`; rate limits unknown | `image` links, `rights`, dates | Confirm before use |
| Wikimedia Commons (V, mediawiki API etiquette) | MediaWiki Action API, no key; read requests no hard limit but serial requests only, `maxlag`, gzip, mandatory descriptive User-Agent with contact (generic client name is fine; no personal details) | `imageinfo` with `url`, `thumburl` (width param), `extmetadata` (License, LicenseShortName, Artist, DateTimeOriginal, Categories) - field list from M, not on page read | Per-file `extmetadata.LicenseShortName`; mixed licences incl. CC BY-SA; filter for PD/CC0 |
| Internet Archive (V partial) | Item metadata API and search; rate limits referred to under a "Bots, LLMs and Automated Access" section but not read; be conservative; no key for public reads (M) | pre-1929 catalogues: `licenseurl`, `date`, `creator`, `subject`, `mediatype`; page images via IIIF/derivative URLs (M) | `licenseurl`/`rights` often blank; US pre-1929 publication date is the practical test (not legal advice) |
Rule across all: rights attach per item; records are metadata (CC0), images may differ; log `retrieved_at`, the exact licence string and the source URL.

### 3.2 Metadata-only reference index (no image downloads)
Purpose: the art director can say "fetch me references like X" and an agent gets URLs + provenance + a mapping to our `style_library` slugs, without any file stored.
- **Storage:** one JSONL, `knowledge/references/open_index.jsonl`, plus a small SQLite or in-memory dict for lookup (M; stdlib only). Do not use a vector DB.
- **Record:** `{id:"<src>:<native_id>", source, source_url, image_url_small, image_url_large, iiif_base, licence:{field, value, checked_at}, is_open: bool, creator, date_begin, date_end, title, medium, culture, subjects:[...], source_tags:[...], style_slugs:[...], mapping_basis:"tag|date|medium|manual", mapping_confidence, retrieved_at, api_version}`.
- **Mapping to style_library slugs (48 slugs, index.json):** deterministic first pass: keyword/tag + date-range + medium rules per slug (a small `slug -> {tags, media, date_range}` table, maintained as knowledge, written by the style-library owner). Then ONE cheap model call per batch of records (text only, metadata not images) proposes slugs and a confidence, flagged `mapping_basis:"llm"`; owner or a critic samples 20 to measure precision. Unmapped records stay valid. Do not invent a slug; allow `none`.
- **Collection harvest plan (when authorised; all read-only GETs):**
  1. Met: `v1.1/search?isPublicDomain=true&hasImages=true&q=...&departmentId=...` then `objects/{id}` (about 1 request per object); at 5 req/s 300 records = about 1 minute. 2. CMA: `?cc0&has_image=1&q=...&limit=100`; one call returns full records. 3. AIC: `/artworks/search?query[term][is_public_domain]=true` with `fields=` list. 4. Rijksmuseum: Search then resolve IDs, rate unknown: <= 1 req/s. 5. LoC: stay <= 15 req/min, cache, stop on 429. 6. Commons: serial, descriptive User-Agent. Add a global cap (`WONDER_REFERENCE_MAX_REQUESTS`), exponential backoff and a cache in `knowledge/wiki_cache`-style folder.
- **Why metadata-only is sufficient for most uses:** text-only agents get provenance, dates, tags, licence; vision models can be given the public image URL where the model API accepts URLs (provider support for URL images is M; provider fetches the URL, so no local file, but the request goes to a third party: this still counts as sending data out and needs the same stage authorisation as any paid call).
- **When downloads are needed (requires owner permission, per project rule):** (a) a critic or art director must SEE the image through an API that does not accept URLs (base64 upload); (b) golden-set/anchor sets that must be stable if the source link changes; (c) embedding for novelty/retrieval (needs pixels); (d) side-by-side viewing in the local viewer without hotlinking. Without permission, hotlinking from the viewer in a browser is itself a fetch by the owner's browser, which is fine for legal open sources but is not "stored".
- **Size estimates for ~300 thumbnails (M, estimates only; use API filesize fields where given):**
  - AIC IIIF at width 400: roughly 30-60 KB each = 10-20 MB; at 843 px: about 100-200 KB each = 30-60 MB.
  - Met `primaryImageSmall` (about 400-700 px): about 50-150 KB = 15-45 MB.
  - CMA `web` (900 px): about 150-500 KB (read exact `filesize` in the record) = 45-150 MB.
  - Commons `thumburl` at 500 px: about 50-120 KB = 15-36 MB.
  - Mixed 300-image set at ~600 px, JPEG q80: plan on 20-50 MB total; full-resolution/print files multiply this by 10-50x and are not needed for reference.
  Verify with HEAD requests (Content-Length) on the index first: HEAD of 300 images is cheap and gives exact totals before asking permission.
- **Permission request template for the owner:** source list, count, thumbnail size, total MB (from HEAD), licence filter used, storage path (`knowledge/references/open/` gitignored), and the deletion plan.

## Part 4. Open items (do not guess)
- Live Meta changelog check: whether `reels_skip_rate`, `ig_reels_video_view_total_time` are GA; carousel insights; story webhook; profile_views/follower_count location; any 2026 metric changes (instagram-publishing.md notes churn through June 2026).
- Shopify: exact scope names for reports, ShopifyQL plan availability, UTM visibility in analytics for the store plan.
- AIC and NYPL official rate limits and tokens; Smithsonian licence field; Rijksmuseum IIIF/rights details; Internet Archive limits.
- Apliiq prices, margins, lead times, terms on AI art (owner/supplier-only).
- All Part 1 sample-size guidance is rule-of-thumb; revisit after first 30 posts.

# Instagram publishing via official API (research, 2026-12-10)

Sources: Meta developer docs fetched 2026-12-10 (Instagram Platform: content-publishing, IG User Media reference, Business Login for Instagram, Get Started) plus vendor blogs for grid facts. Items marked **[UNVERIFIED]** were not confirmed on an official page. Nothing here was connected, created, or published. Meta docs contradict themselves in places; those are flagged.

## 1. Accounts, login paths, permissions
- Publishing needs an Instagram **professional** account (Business or Creator; the API reports `account_type` as `Business` or `Media_Creator`). Personal accounts cannot publish. Conversion is free, in-app, by the owner.
- Three API paths. Wonder should use **Instagram API with Instagram Login** (graph.instagram.com): no Facebook Page needed, scopes `instagram_business_basic` + `instagram_business_content_publish`, Instagram User token. (Old `business_*` scopes were deprecated 2025-01-27.)
- Facebook Login path needs a Page, `instagram_basic`, `instagram_content_publish`, `pages_read_engagement`, and possibly Page Publishing Authorization/2FA. More moving parts; avoid unless needed. Some features (resumable upload, poll/comment-prompt add-ons, partnership labels) are Facebook-Login-only.
- App must be a **Business**-type app (Meta developer account needed).
- Access levels: Standard Access suffices for accounts you own/manage and have added to the app in the App Dashboard; Advanced Access (App Review) is only for serving accounts you do not own. Dev mode with app roles for own account: docs imply it works without review but **[UNVERIFIED]** (page silent). Expect to test early in dev mode; if blocked, App Review with a screencast is the fallback.
- Hard limits stated: `media_publish` allowed only for the connected account; tagged/collab users must be professional accounts.

## 2. Tokens
- App Dashboard "Generate token" gives a **long-lived 60-day** token directly (no OAuth code flow needed for own account). Business Login yields a 1-hour short-lived token, exchanged at `GET graph.instagram.com/access_token?grant_type=ig_exchange_token&client_secret=...&access_token=...` for a 60-day one (server-side only).
- Refresh: `GET graph.instagram.com/refresh_access_token?grant_type=ig_refresh_token&access_token=...`. Token must be >=24h old, unexpired, and have `instagram_business_basic`. A token unrefreshed for 60 days is dead and requires manual re-generation.
- Plan: refresh every ~30 days from the scheduler, record expiry (not the token) in a state file, alarm at <10 days. Token lives only in `.env`.

## 3. Publishing flow (all types)
1. `POST /<IG_ID>/media` creates a container (`image_url`/`video_url`, `caption`, etc.).
2. Poll `GET /<CONTAINER_ID>?fields=status_code` until `FINISHED` (values: `IN_PROGRESS`, `FINISHED`, `ERROR`, `EXPIRED` (unpublished after 24h), `PUBLISHED`). Docs: poll once/min, max 5 minutes (images usually instant; video slower).
3. `POST /<IG_ID>/media_publish` with `creation_id`. Returns media id.
4. Then `GET /<MEDIA_ID>?fields=permalink,media_product_type,timestamp` to confirm.

### Hosting
- Media must be on a **publicly reachable URL at publish time**; Meta cURLs it (ASCII-only URL, no auth walls, no redirects-to-login, stable until container FINISHED). The local viewer (127.0.0.1) cannot serve it. Options: a temporary tunnel, or a throwaway public object-store URL. Both are deferred/unauthorized infrastructure: owner decision needed. Delete the file after publish (copyright/privacy hygiene).
- Resumable upload (`rupload.facebook.com/ig-api-upload/<version>/<container>`, headers `offset`, `file_size`, or `file_url`) lets you upload a local video file without hosting. Docs say it is available only on the **Facebook Login** path **[UNVERIFIED for Instagram Login; docs inconsistent]**. For images there is no direct-upload route: a public URL is required.

### Specs
- **Image**: JPEG only (no PNG/MPO/JPS), <=8 MB, sRGB, aspect ratio **4:5 to 1.91:1** (so 3:4 = 0.75 is officially outside the API range, see section 4), width 320-1440 px (scaled). Use 1080x1350 for portrait.
- **Carousel**: up to **20** items (images/videos); every item is cropped to the **first item's** ratio (default 1:1). Create children with `is_carousel_item=true`, then a `CAROUSEL` container with `children=id,id,...`. Caption, `location_id`, `is_ai_generated` go on the carousel container only (setting `is_ai_generated` on children errors). Reels cannot be carousel items.
- **Reels** (`media_type=REELS`): MOV/MP4, moov atom first, no edit lists; H.264 or HEVC, progressive, closed GOP, 4:2:0; 23-60 fps; AAC audio <=48 kHz; video <=25 Mbps; max width 1920; duration **3 s - 15 min**; <=300 MB; aspect 0.01:1-10:1, **9:16 recommended**. (A third-party guide claims 5-90 s: contradicted by Meta docs; trust Meta, but keep Reels <=90 s anyway for discovery.)
- **Cover**: `cover_url` (public JPEG <=8 MB, sRGB, 9:16 recommended; non-9:16 is center-cropped to 9:16, and a 1:1 centre square is used if shared to feed) or `thumb_offset` (milliseconds into video, default 0). `cover_url` wins if both given. `share_to_feed=true|false` controls feed/grid appearance.
- **Stories**: API supports image/video Stories (`media_type=STORIES`; 9:16 recommended, video <=60 s, <=100 MB). Link/poll/location stickers cannot be published; mentions without sticker OK. Expire after 24 h.
- Other fields: `alt_text` (images/carousel images, <=1000 chars, since 2025-03-24), `is_ai_generated=true` (AI disclosure label: **Wonder should set this**, consistent with editorial honesty), `user_tags` (images need x,y), `collaborators` (<=3; feed, carousel, Reels), `location_id` (needs a Page with location), caption <=2200 chars, <=30 hashtags, <=20 @mentions. Trial Reels via `trial_params`.

## 4. Profile grid (critical for the Chapter Barrier panorama)
- **Current grid tile is 3:4 (vertical)**, not 1:1 and not 4:5. Rolled out from January 2025; native 3:4 uploads (1080x1440) added around May 2025 (vendor blogs: Kapwing, Buffer, Planoly, Oktopost, Neal Schaffer; dates vary by source; **[UNVERIFIED on a Meta page]**). Every thumbnail is **center-cropped to 3:4** regardless of upload ratio; the opened post still shows its full uploaded ratio. Reel covers are also center-cropped to 3:4 in the grid. Three tiles per row, newest first, left to right.
- Consequence: a 4:5 (0.8) upload loses ~6.25% of its width in the grid (~3.1% each side). A 1:1 upload loses 25% of width. A 1.91:1 loses far more.
- **API/doc conflict**: the API says images must be 4:5 to 1.91:1, yet the app now allows 3:4. Whether the API accepts 1080x1440 is **[UNVERIFIED]**: test with a throwaway container (`media` creation without publish, container expires in 24 h and does not post). Fallback is 4:5 upload with bleed (below).
- **Chapter Barrier recipe (3 posts forming one panorama)**:
  - Master art at 3 x (3:4) = 9:4, e.g. 3240x1440. Cut into three 1080x1440 tiles.
  - If 3:4 upload is accepted: upload tiles as-is; the grid shows exact tiles. Gutters between tiles (a few px) appear in the grid; design should tolerate a thin seam.
  - If only 4:5 accepted: export each tile as 1080x1350 containing the 3:4 tile **plus ~3.1% (34 px at 1080 w) bleed per side**, continuing the panorama (outer edges need extended art or neutral margin), and keep vital content out of the outer bleed so the grid's crop restores the true 3:4. Vertical: 1440 vs 1350 means the tile is shorter than 3:4: 1080x1350 content is cropped by grid to 1013x1350 (3:4). So design the master at tile ratio 3:4 with height 1350 (tile 1013x1350, panorama 3039x1350) and add 33.5 px bleed/side to reach 1080 wide. Code (deterministic tool), not an image model, does the slicing.
  - **Post order**: grid shows newest first at top-left, so publish **right panel first, then middle, then left**. Verify against the live profile before committing to a layout.
  - **Row alignment**: the triple aligns only if the number of posts above/before it is a multiple of 3 at the moment of the final post (newest three occupy the top row). The scheduler must know the current post count (`GET /me?fields=media_count`) and, if misaligned, the owner must decide on filler posts. Pinned posts (up to 3, owner-set in app) shift the grid; pinning is not available via API, so owner should leave pins empty or account for them.
  - Add a human check: after publish, owner views the profile on a phone. Each panel must also work alone in feed (opened view shows the full uploaded ratio, no panorama continuity there): consider carousel alternative (swipe) as the in-feed experience.

## 5. Rate limits
- Docs: **100 API-published posts per rolling 24 h** (carousel = 1); check with `GET /<IG_ID>/content_publishing_limit`. Carousel section says 50: contradictory, assume 50 to be safe. Also **400 containers per rolling 24 h**. Irrelevant at Wonder's volume, but check the endpoint before each publish.
- General Graph API call rate limits apply but are not a concern for a handful of calls.

## 6. Scheduling
- **No native scheduling** in the Instagram API (docs tell apps to schedule themselves). `media_publish` publishes immediately. Containers expire after 24 h, so create the container **shortly before** the slot (e.g. T-10 min), poll, then publish at T. Do not pre-create containers days ahead.
- Wonder must run its own always-on scheduler (the Mac must be awake: `caffeinate`/launchd). If the machine is off at T, the post is late, not lost: policy below.

## 7. Errors, idempotency, duplicates
- The API has **no idempotency key**. `media_publish` retried after a timeout can double-post. A published container returns status `PUBLISHED`; re-publishing the same container id fails (use this: always re-poll container status before any retry).
- Common failures: expired/invalid token (code 190), permission (10/200), rate limit, media fetch failure (URL not public/ASCII/slow), format rejected (ratio, non-JPEG), container `ERROR`/`EXPIRED`, "media not ready" (error 9007 when publishing before FINISHED **[UNVERIFIED code]**), transient 5xx/`is_transient`. Treat only network timeouts, 5xx, and transient flags as retryable; everything else halts.
- Duplicate prevention recipe: (a) persist `{panel_id, container_id, state}` before each call; (b) on ambiguity after `media_publish` (timeout/5xx), do NOT blindly retry: query `GET /<IG_ID>/media?fields=id,caption,timestamp,permalink&limit=10` and look for a manifest-embedded marker (e.g. an invisible-ish tag such as a unique token in the caption, or match by timestamp + caption hash); only if absent, retry using the same container if still `FINISHED`; (c) a manifest entry in state `published` is never re-run.
- Note: caption must not be altered after approval; the match hash is of the approved caption text.

## 8. Not possible via the API (as of fetched docs)
- Pinning posts to the profile grid; reordering/backdating posts; editing a published post's media (caption edit via Graph is limited **[UNVERIFIED]**, deletion of published media is not supported by Instagram API **[UNVERIFIED]**: assume removal is manual in app).
- Filters, shopping/product tags on Instagram Login path, link/poll/location stickers in Stories, music-library audio (only original audio; `audio_name` renames original audio), scheduling, posting to personal accounts, profile bio/photo edits.
- Facebook cross-posting needs a different setup; skip.

## 9. Insights (read side)
- Media insights and user insights are available on professional accounts (same token; `instagram_business_basic` and, for insights, possibly more **[UNVERIFIED]**). `impressions` and `plays` are deprecated for media created after 2024-07-02; **`views`** replaced them (feed, stories, Reels). Others in use: `reach`, `likes`, `comments`, `shares`, `saved`, `total_interactions`, Reels `ig_reels_avg_watch_time`/`ig_reels_video_view_total_time`; Meta added metrics Dec 2025 and changed totals June 2026. Status of each metric must be re-checked against the live changelog before building analytics. Empty data set returned (not 0) when unavailable; insights for media <24 h old are partial. Audience demographics need >=100 followers.
- Analytics are deferred per project rules, but the `media_id` and permalink of each post should be stored from day one.

## 10. Proposed minimal architecture (when owner authorizes the stage)
Principle: plain Python, one file-based state, no framework. Module `wonder/tools/instagram.py` (API calls) + `wonder/publish.py` (scheduler). Everything off by default (`WONDER_PUBLISH_ENABLED` unset).

**Publication manifest** `editions/<id>/publication.json`, approved by the owner (a field `approved_by_owner: true`, plus content hash of all listed files; any change to files/captions invalidates approval):
```
{ "edition": "...", "account_id_ref": "env", "posts": [
  {"id":"cb-3","group":"chapter-barrier","seq":1,"type":"image|carousel|reel",
   "files":["..."], "caption":"...", "alt_text":"...", "ai_generated":true,
   "not_before":"2026-..Z", "requires":[]},
  {"id":"cb-2","group":"chapter-barrier","seq":2,"requires":["cb-3"], ...}, ... ] }
```
Only code-prepared (sliced, JPEG sRGB, size-checked) assets are listed; a pre-flight validator (deterministic) checks format, ratio, size, ASCII URL, caption length, hashtag count, `expected_media_count` alignment.

**State** `editions/<id>/publication_state.json`, written atomically before and after every API step: per post `{state: pending|container_created|ready|publishing|published|failed|skipped, container_id, media_id, permalink, attempts, last_error}`. Append every event to `editions/<id>/publication_log.jsonl`. Never log tokens.

**Scheduler loop** (one process, `launchd` or `python -m wonder.publish run`, tick every 60 s):
1. If `PAUSE` file exists in repo root (or `publication.json` lacks approval/hash mismatch): do nothing, log, exit tick. **Emergency pause** = `touch PAUSE` (also a viewer button later). Checked before every API call, not just per tick.
2. Pick the next post in manifest order whose `not_before` <= now and all `requires` are `published`. Posts in a `group` run strictly in `seq` order, one at a time.
3. Pre-flight: token validity/expiry, `content_publishing_limit`, public URL reachable (HEAD), asset hash matches manifest.
4. T-10 min: create container, poll to `FINISHED`. At/after `not_before`: re-check PAUSE, re-check container status, `media_publish`, record media id, fetch permalink.
5. After publish: verify via `GET /<MEDIA_ID>`; compare timestamp/caption.
6. **Lateness policy**: if now > `not_before` + grace (default 2 h, per manifest), mark `skipped_late` and halt group; owner decides. Containers older than 24 h are recreated only on explicit owner command.

**Halting rules**: any non-retryable error, or retries exhausted (max 2 retries, backoff 1/5 min, only for transient errors), sets the post `failed` and **halts its whole group** (later seq stay `pending`, never auto-run). Chapter Barrier: a failed panel stops the sequence; the scheduler never publishes later panels out of order. If an earlier panel is already live and a later one fails, state `group_partial`: alert owner; remediation (fix and resume, or delete the live panel(s) manually in the app, since API deletion is **[UNVERIFIED]**) is the owner's call. Ambiguous publish outcome (timeout) => `needs_reconcile`, halt, run the reconcile query (section 7) before anything else. Global halt on auth errors/rate limits.

**Alerts**: local macOS notification plus a line at the top of the viewer; no external services.

**Dry-run mode (default)**: full pipeline through pre-flight and container creation is NOT dry; dry-run stops before any network call and prints the plan. A separate "container-only test" (creates containers, never publishes; they expire in 24 h) is the only network trial before go-live, and still needs owner stage approval.

**Tests (no network)**: fake API client; cases for ordering, halt-on-fail, pause file, hash mismatch, timeout reconciliation, duplicate prevention, lateness, token expiry.

## 11. One-time owner manual steps
1. Decide/create the Instagram account for Wonder; convert to **professional (Business or Creator)** in app (Settings > Account type). Creator vs Business both work.
2. Create a Meta developer account (developers.facebook.com), create an app of type **Business**, add the "Instagram" product (API setup with Instagram login). Add the Wonder Instagram account to the app (it must accept the tester/role invite in-app).
3. In the Dashboard, generate the long-lived token for the account (grants `instagram_business_basic`, `instagram_business_content_publish`); copy into `.env` as `INSTAGRAM_ACCESS_TOKEN`, plus `INSTAGRAM_USER_ID` and app secret (for refresh). Never paste into chats.
4. Calendar a re-generation fallback in case refresh lapses (60 days).
5. Decide the public-hosting method for images (section 3) and authorize it explicitly.
6. Authorize the stage and cap in `.env`; first live test post should be a throwaway on a private/test account, or accepted as visible on the real one.
7. Manually verify on a phone: grid tile ratio, panel alignment, and that no Page Publishing Authorization/2FA prompt blocks (Facebook path only).
8. Owner-only ops: pinning, in-app deletion of a failed partial group, comment/DM handling, branded content disclosure.

## 12. Open questions to verify before building
- Does Instagram Login + dev mode publish to own account with no App Review? **[UNVERIFIED]**
- Does the API accept 3:4 (1080x1440) images now? **[UNVERIFIED]**; test with an unpublished container.
- Exact grid crop behaviour of 3:4 uploads and gutter width on current app version: owner phone check.
- Resumable upload availability on the Instagram Login path. **[UNVERIFIED]**
- 100 vs 50 posts/24h; media deletion via API; current insights metric list.
- Whether `is_ai_generated` should be applied to every post (recommended yes).

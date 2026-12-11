# Publication craft: Instagram formats, limits and editorial practice (as of Dec 2026)

Confidence tags: **[official]** = verified in Meta developer docs/changelog read during this research; **[reported]** = consistent trade/press reporting, no primary page read; **[anecdotal]** = opinion, correlation or single-vendor data; **[unverified]** = known from memory or not confirmed this session; check before relying.

## 1. Formats and limits

**API publishing (what Wonder's code can actually do)**
- Content Publishing needs an Instagram professional account; permissions `instagram_content_publish` / `instagram_business_content_publish`. Media must be on a publicly reachable URL at publish time. Images are JPEG only. [official] https://developers.facebook.com/documentation/instagram-platform/content-publishing.md
- Carousel: up to **20** images/videos, mixed allowed; the API page says all carousel images are cropped to the first image's ratio (default 1:1). Keep every slide the same ratio as slide one. [official] same URL. The app limit rose from 10 to 20 in Aug 2024. [reported] https://www.macrumors.com/2024/08/08/instagram-20-photos-carousel-posts/
- Daily quota: the same Meta page says both **100** API-published posts per rolling 24h (rate-limit section) and **50** (carousel section). It does not reconcile them. Carousels count as one post. Plan for 50 and read the live figure from `GET /<IG_ID>/content_publishing_limit` before publishing. [official, internally contradictory] same URL. Wonder will post a handful a week, so this never binds.
- Container status: poll `status_code` about once a minute, max 5 minutes; states EXPIRED, ERROR, FINISHED, IN_PROGRESS, PUBLISHED. [official] same URL.
- **AI label:** set `is_ai_generated=true` when creating the media container; for carousels set it on the carousel container only (setting it on children errors). Added to the changelog 22 June 2026. [official] https://developers.facebook.com/documentation/instagram-platform/changelog.md
- **Alt text:** `alt_text` field on image posts via `/{ig-user-id}/media` since 24 Mar 2025; not supported for Reels or Stories. Carousel children: per-image support is [unverified], so test in the dry-run. [official] changelog URL above.
- Reels: `media_type=REELS` with `video_url`; Stories: `media_type=STORIES`. The page gives no length, ratio or codec limits. [official] content-publishing URL. One scheduler's developer notes say API video items are MP4/MOV, 3-90 s. [reported] https://helpx.adobe.com/express/using/social-media-character-limits-in-scheduler.html . Reel `cover_url` and `thumb_offset` exist in the media reference [unverified this session].
- Trial Reels via `trial_params` (graduation `MANUAL` or `SS_PERFORMANCE`), since 3 Dec 2025. [official] changelog.
- **Collabs:** the changelog covers accepting/declining invites (3 Dec 2025) and reading collab media (Apr 2026). It mentions no step for creating a collab post. A `collaborators` parameter on container creation is [unverified]. Treat collabs as manual and out of scope.
- **Scheduling:** the current publishing page has no `scheduled_publish_time`; it only tells apps that schedule posts to enforce rate limits themselves. A 2021 Meta post announced API scheduling for feed posts, but the field is not in the current doc. [official, absence] Decision: Wonder holds the schedule locally and calls publish at the chosen time. Do not assume native scheduling.

**In-app formats (not API-verifiable)**
- Reels up to 20 minutes since late 2025; Buffer says only 3 minutes or less is recommended to non-followers. [reported] https://buffer.com/library/instagram-reels-length and https://betanews.com/2025/11/24/meta-is-rolling-out-improvements-to-the-instagram-reels-camera/
- Caption max 2,200 characters; feed truncates after about 125 characters ("...more"). [reported, consistent across vendors] https://metricool.com/instagram-limits/ . The 125 figure is not in any Meta page I read; treat as approximate and keep line one under about 110.
- Feed image ratios accepted roughly 4:5 to 1.91:1; 4:5 (1080x1350) is the portrait standard. [reported] Adobe URL above and https://buffer.com/resources/instagram-grid/ . Reels 9:16, 1080x1920. [reported] Buffer grid page.
- Stories: 9:16, up to 60 s per clip [reported] Metricool URL above.
- **Hashtags:** reported cap of **5** per post/Reel from about 19 Dec 2025, attributed to Adam Mosseri; Instagram had tested lower caps. Mosseri reportedly said hashtags help search but do not raise reach. [reported; primary post not found] https://www.socialmediatoday.com/news/instagram-implements-new-limits-on-hashtag-use/808309/ . The director's rule of at most 3 sits inside any such cap.

## 2. Editorial and indie publications on Instagram

Verified only that these accounts are well-known and what trade or press says of them; I could not verify cadence, carousel share or grid method from primary material, and I did not open the account pages.
- Kinfolk: its co-founder said the account's aesthetic spread beyond the magazine and is partly out of their control. [reported] https://www.dezeen.com/tag/nathan-williams
- Cereal (travel/lifestyle, minimalist feed) and Apartamento (interiors) are cited as strong indie-magazine accounts. [reported, thin] https://www.stackmagazines.com/update/top-10-independent-magazines-instagram-vol-2/
- No evidence was found that any specific publication's cadence or carousel use *caused* growth. Everything below section 4 about "what works" is hypothesis, not finding.

## 3. Not known / anecdotal (do not state as fact)

- **Best posting time:** vendors disagree. Buffer (9.6M posts, Jan 2024 to Dec 2025) favours Thursday 9am, Wed noon, Wed 6pm; Sprout favours Mon-Thu afternoons; SocialPilot (7M posts) says 7am; HubSpot's Friday claim is a marketer survey. Differences in metric, sample and timezone handling explain much of it. [anecdotal for any single slot] https://buffer.com/library/best-time-to-post-on-instagram , https://sproutsocial.com/best-times-to-post/instagram-media , https://www.shopify.com/ca/blog/time-post-instagram . None is about small editorial accounts. Wonder's hours are a creative choice to be tested on its own insights.
- **Hashtag effect on reach:** Mosseri's reported statement is that there is none; older folklore says otherwise. [reported/anecdotal]
- **Carousel vs single reach, optimal slide count, posting frequency:** vendor studies exist; I could not fetch one (Buffer carousel page returned an error). [unverified]
- **AI-label effect on reach:** no evidence found either way. [unverified]

## 4. Grid composition

- Instagram moved the profile grid from square to **3:4 vertical tiles**: tested from about Aug 2024 (reported), announced by Mosseri in Jan 2025, rolled out gradually from roughly Jan-Feb 2025, with no switch back to squares. [reported; primary post not read] https://planoly.com/blog/instagram-updates-jan-2025 , https://buffer.com/resources/instagram-grid/ , https://fstoppers.com/news/instagram-kills-square-grid-how-adapt-new-45-layout-and-keep-your-feed-looking-690705
- Tiles are cropped to 3:4 whatever the source ratio; a 4:5 image loses a little at the sides. Opening the post shows the full image. Keep subject and any lettering inside the central ~1012x1350 region of a 1080x1350 image. [reported] Planoly and Oktopost via search; Buffer's page conflicts (it calls the grid preview 4:5 and 3:4 only for Reels), so **verify with a real test account crop** before locking a 3-panel Barrier design.
- Reels show a 3:4 crop in the grid (1080x1440 of 1080x1920); set the cover with the grid crop in mind. [reported] Buffer grid page.
- Three-up panoramic splits: with 3:4 tiles, three adjacent tiles form a 9:4 strip (a 3:4 tile is 0.75 wide x 1 tall, so the strip is 2.25:1). Slice the source at 1012x1350-equivalent crops, and expect a small gutter. The sliced Barrier must be re-checked against this ratio. [derived arithmetic; the crop itself is reported]
- Carousel first slide is the grid tile; the order of slides matters twice.

## Rules of thumb we adopt, rules we do not

1. Adopt: all carousel slides share slide one's ratio, 4:5 portrait by default.
2. Adopt: line one of every caption stands alone and fits inside about 110 characters.
3. Adopt: alt text on every image; the API applies it for image posts only.
4. Adopt: `is_ai_generated=true` on every post, on the container (carousel level only).
5. Adopt: at most 3 hashtags, usually none; the 5-cap and "no reach effect" are reported.
6. Adopt: keep critical content in the central 3:4 area; test the Barrier crop on a real profile.
7. Adopt: schedule locally and publish via API at the chosen moment; read the live quota first.
8. Adopt: choose hours for a stated reason, then compare against Wonder's own insights.
9. Do not adopt: "post daily", "best time is X", or any single-vendor timing chart as law.
10. Do not adopt: hashtag blocks, "carousels always outperform", or copying the style of Kinfolk/Cereal as proven strategy.

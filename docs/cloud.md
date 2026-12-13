# Wonder in the cloud

**Status: approved, not yet deployed.** The owner approved Railway Hobby (2026-12-12): ONE production environment, ONE volume, ONE OpenRouter key.
Development stays on the Mac (fixtures + hot reload). Railway deploys from the GitHub repository's `main` branch. No other paid service.

## 1. Recommendation: Railway (Hobby plan)

| | Railway, Hobby | Render |
|---|---|---|
| Fixed fee | $5/month, which includes $5 of usage | Starter instance $7/month per service |
| Usage | RAM $10/GB-month, CPU $20/vCPU-month, billed per minute; you pay for what idles, not for an instance size | fixed instance (512 MB, 0.5 CPU) |
| Persistent disk | volume $0.15/GB-month; 5 GB maximum on Hobby (Pro: up to 1 TB) | $0.25/GB-month |
| Backups | volume backups: daily (kept 6 days), weekly (27 days), monthly (89 days); restore is one click | automatic daily disk snapshots (kept at least 7 days) |
| Deploy with a disk | a few seconds of downtime (no overlap with a volume) | the same (zero-downtime deploys are disabled when a disk is attached) |
| HTTPS | automatic, on `*.up.railway.app` or your own domain | automatic |

Railway is the simplest and the cheapest for Wonder's shape: one always-on process that is mostly waiting on OpenRouter. Render charges for a fixed
instance per environment, and Render's free tier sleeps, which would stop sessions.
Sources: [Railway pricing](https://docs.railway.com/pricing/plans), [volumes](https://docs.railway.com/reference/volumes), [backups](https://docs.railway.com/reference/backups),
[environments](https://docs.railway.com/reference/environments), [deployments](https://docs.railway.com/reference/deployments); [Render pricing](https://render.com/pricing), [Render disks](https://render.com/docs/disks).

Nothing is Railway-specific except four dashboard settings. The same `Dockerfile` runs on Render or Fly.io if that ever matters.

## 2. Shape

```
iPhone (home-screen app) ──HTTPS──▶  Railway: service "wonder-hq", environment "production" (branch main)
                                      one container  = Wonder HQ server (python -m wonder.cloud boot)
                                                       + one process per running director session
                                      one volume /data = editions, sessions, approvals, ledger (costs), register, lessons,
                                                         Notion snapshot, taste, software notes
                                      variables      = OpenRouter key, access code, stage and cap; later Notion, Shopify, Apliiq, Meta
                                      ──▶ OpenRouter (all inference) · Notion (read-only) · later Shopify / Apliiq / Meta

```

- **No database, queue, worker service or GPU.** Sessions already persist after every step and every tool call (`sessions/<id>/messages.json`),
  so files on one volume are enough.
- **Code is in the image, data is on the volume.** At boot, `wonder/cloud.py` links each data path into `/data`. The first boot seeds the volume
  from the image (the Mac's history: editions, register, ledger, Notion snapshot). Later boots never overwrite the volume.
- **The storefront is separate.** The Shopify theme runs on Shopify (section 9). HQ only prepares release plans and, once authorised, writes
  products through the Admin API.

## 3. What happens when…

| Event | What Wonder does |
|---|---|
| Phone and Mac switched off | Nothing changes. Sessions run in the container and HQ shows their progress when you return. |
| A new version is deployed | Railway sends SIGTERM. HQ asks every running session to pause at its next safe point (between steps or tool calls) and waits up to `RAILWAY_DEPLOYMENT_DRAINING_SECONDS`. The new container then resumes every session the update paused. The cost is a few seconds of downtime. A paid call that the update cut off is recorded in the ledger at its full reserved cost, so caps stay honest; after two such interruptions a session pauses for you instead of retrying. |
| The container crashes or the host restarts | The restart policy starts it again. Sessions that were running resume from their last saved step, and the dead container's spend reservations are released. Sessions waiting for you, stopped by a cap, or finished stay as they were. |
| You cancel a session | Same as today: it stops at its next step boundary. |
| OpenRouter credit runs out | The session pauses ("OutOfCredits") and resumes when you press Resume. |

## 4. Security

- **One owner, one access code.** Use a passphrase of 16 or more characters; the server refuses to start in the cloud with a shorter one.
  - Signing in sets an HttpOnly, Secure, SameSite=Strict cookie that lasts 60 days. The iPhone home-screen app keeps its own sign-in.
  - Changing the code signs out every device.
  - After 8 wrong attempts from one address within 15 minutes, that address is blocked for 15 minutes. Every wrong attempt is also slowed.
- **Nothing is public except the sign-in page and `/healthz`.** That includes media, the storefront preview, backups and every API. In the cloud
  there is no loopback exception. Writes must come from HQ's own origin. HSTS is on.
- **Secrets are only in Railway's service variables.** They are never in git, the image (`.dockerignore` excludes `.env*`), HQ
  pages or model prompts. The image runs as root because Railway volumes need it; there is nothing else in the container.
- **Spend is controlled server-side, deterministically:**
  - `authorized.json` sets the authorised stage caps. It is in the image, so it changes only with a reviewed commit.
  - `WONDER_STAGE` and `WONDER_SPEND_CAP_USD` are service variables (the cap can only lower a stage cap).
  - Each session has its own cap.
  - The ledger and reservations are on the volume.
  - Interrupted paid calls are never silently repeated: the reservation is settled at worst case on the next boot and shown in HQ.
  - Optional hard stop: a credit limit on the OpenRouter key itself (set on OpenRouter).
- **Commercial authorisation is unchanged.** Shopify, Apliiq and Meta writes still need `authorized_integrations.json` (a reviewed commit) and their
  tokens. None are set.
- **Optional later:** a custom domain such as `hq.<your-domain>` (free on Railway), and Cloudflare Access in front if you ever want a second factor.

## 5. What the owner does (about 10 minutes, once)

Done already: the GitHub repository `jolthedev1/wonder` (private), the Railway Hobby account, connected to it.

1. In Railway: **New project › Deploy from GitHub repo › `wonder`**. Railway finds the `Dockerfile` by itself.
2. **Variables** (you type the secret ones; Claude Code never handles them):
   - `OPENROUTER_API_KEY`: the existing Wonder key (secret).
   - `WONDER_ACCESS_CODE`: a passphrase of 16+ characters (secret). This is your sign-in on the phone.
   - the plain settings in section 6.
3. **Volume**: right-click the service › Attach volume › mount path `/data`.
4. **Settings**: healthcheck path `/healthz`; Networking › Generate domain. Turn on volume backups (daily + weekly).
5. Open the domain on your iPhone, sign in, Share › Add to Home Screen.

Claude Code can do steps 1, 3 and 4 with you in the browser pane while you're signed in to Railway; step 2's secrets are always yours.

## 6. Railway settings

| Setting | Value |
|---|---|
| Source | GitHub `jolthedev1/wonder`, branch `main`, builder Dockerfile |
| Volume | mount path `/data` (Hobby maximum 5 GB) |
| Healthcheck path | `/healthz` |
| Restart policy | on failure |
| Volume backups | daily + weekly |
| Networking | generated `*.up.railway.app` domain (a custom domain later, free) |

| Variable | Value |
|---|---|
| `OPENROUTER_API_KEY` | the Wonder key (secret) |
| `WONDER_ACCESS_CODE` | owner's passphrase, 16+ characters (secret) |
| `WONDER_ENV` | `production` |
| `WONDER_STAGE` | the authorised stage, e.g. `validation` |
| `WONDER_SPEND_CAP_USD` | optional extra ceiling (can only lower the stage cap) |
| `RAILWAY_DEPLOYMENT_DRAINING_SECONDS` | `120` (time for sessions to pause cleanly; Railway's default is 0) |
| `NOTION_TOKEN` | read-only integration token (secret), when you create it |
| later: `SHOPIFY_SHOP`, `SHOPIFY_CLIENT_ID`, `SHOPIFY_CLIENT_SECRET` (secret) | when Shopify writes are authorised: the Dev Dashboard app's ID and secret; Wonder exchanges them for 24-hour tokens |
| later: `APLIIQ_*`, `META_*` | only when each integration is authorised |

`WONDER_DATA=/data` and `WONDER_HOST=0.0.0.0` are set in the Dockerfile. Railway sets `PORT`.

## 7. Change workflow

```
you (iPhone) ── More › Notes for Claude Code ──▶ note saved on the volume
Claude Code (Mac):  python -m wonder.cloud pull notes          ← reads your notes
                    change code, try it locally: python -m wonder.dev (fixtures, live reload, no spend)
                    tests pass  →  you say "ship it"  →  git push origin main  → Railway deploys
                    (running sessions pause at a safe point and resume by themselves)
                    python -m wonder.cloud done "<note time>" <release>   ← the note shows as done in HQ
```

- **Production changes only when you say so.** Settings › Access shows the running release (commit).
- **The Mac is the development environment.** It runs in fixture mode, or without a key, so all paid sessions and the one cost ledger live in
  the cloud. `python -m wonder.cloud pull backup` brings production data to the Mac when a fix needs real data.

## 8. Backups and recovery

| Layer | What | Restore |
|---|---|---|
| Railway volume backups (production) | daily (kept 6 days) + weekly (27 days); incremental; billed like the volume (pennies) | Service › Backups › Restore, then Deploy. The old volume is kept, unmounted. |
| Owner download | HQ › More › Settings › **Download a backup**: everything in one `.tar.gz` | `python -m wonder.cloud restore <file> <empty dir>` |
| Mac copy | `python -m wonder.cloud pull backup` into `backups/` (gitignored) | the same |
| Code | git (GitHub) + Railway keeps recent images; rollback = redeploy an earlier deployment | Railway › Deployments › Redeploy |

**Full rebuild from nothing:** create a new service with a new volume, then upload a backup and unpack it into `/data` once. That takes one command over
`railway ssh`, or a new volume seeded from the image plus the restore command. Wiping a volume deletes its Railway backups, so keep a downloaded copy too.

**Proposed later (needs approval):** an automatic nightly copy to off-site storage, such as Cloudflare R2 (10 GB free) or a Railway storage bucket.

## 9. Integrations, when authorised

- **Notion:**
  - Add `NOTION_TOKEN` (read-only integration) and `"notion_read": true` in `authorized_integrations.json`.
  - The snapshot refreshes at every boot and from HQ › Settings › Refresh Notion guidance.
  - Wonder never writes to Notion.
- **Shopify:**
  - The storefront is a Shopify theme (`shopify/theme/`), hosted by Shopify and independent of HQ. If HQ is down, the store is unaffected.
  - HQ's release plan becomes real writes only with the owner's authorisation, a Dev Dashboard app's client ID and secret in the production variables
    (Shopify no longer issues permanent admin tokens for new apps; Wonder mints 24-hour tokens itself and renews them), and
    `shopify_write` in `authorized_integrations.json`.
  - Order and inventory webhooks would arrive at a dedicated `/hooks/shopify` endpoint that verifies Shopify's HMAC signature. Not built yet.
- **Apliiq and Instagram (Meta):** the same pattern: token in production variables, authorisation flag in a reviewed commit, every call logged
  through `wonder/integrations.py`.

## 10. Monthly cost estimate (Railway)

| Item | Estimate |
|---|---|
| Memory: HQ ~120 MB idle; a running session adds ~250 MB | ~$2–4 |
| CPU: mostly waiting on OpenRouter | ~$0.5–2 |
| Volume: 1–5 GB at $0.15 | ~$0.15–0.75 |
| Volume backups (incremental) | ~$0.2–0.8 |
| Egress: viewing media on the phone, ~10–30 GB at $0.05 | ~$0.5–1.5 |
| **Usage** | **~$3.5–9** |

**Total: about $5–9 a month.** That is the $5 Hobby fee, which already includes $5 of usage, plus any usage above it. OpenRouter inference is
separate and stays under your caps.

The 5 GB Hobby volume holds a lot of images, but film-heavy editions could fill it within months. HQ will show usage. The options then are Pro
($20/month, which includes $20 of usage, volumes up to 1 TB) or moving finished editions to archive storage.

## 11. Caveats

- A deploy means a few seconds when HQ doesn't answer (a volume prevents overlap). The iPhone app simply retries.
- A paid call cut off by an update is charged to the ledger at its reserved maximum (it may or may not have completed at OpenRouter); it is not retried more than once without you.
- Railway is replacing its `railway.json` config-as-code with a newer "infrastructure as code" format, and the old files work only until
  2027-01-01. Wonder therefore uses no Railway config file: the four settings in section 6 live in the dashboard.
- This setup has been simulated on the Mac but not run on Railway itself (no Docker here, no account). The Linux packages are confirmed
  available. The first deploy is the real test; check `/healthz`, sign-in and one fixture-free page before running a paid session.

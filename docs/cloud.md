# Wonder in the cloud

**Status: prepared, NOT deployed.** No accounts exist yet, no hosting cost has been incurred, nothing has been sent anywhere.
Deploying needs the owner's approval and the account steps in section 5.

## 1. Recommendation: Railway (Hobby plan)

| | Railway, Hobby | Render |
|---|---|---|
| Fixed fee | $5/month, which includes $5 of usage | Starter instance $7/month **per service**: dev + prod = $14 |
| Usage | RAM $10/GB-month, CPU $20/vCPU-month, billed per minute; you pay for what idles, not for an instance size | fixed instance (512 MB, 0.5 CPU) |
| Persistent disk | volume $0.15/GB-month; 5 GB maximum on Hobby (Pro: up to 1 TB) | $0.25/GB-month |
| Backups | volume backups: daily (kept 6 days), weekly (27 days), monthly (89 days); restore is one click | automatic daily disk snapshots (kept at least 7 days) |
| Dev + prod | environments in one project, each with its own volume, variables and GitHub branch | two separate services |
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

                                     the same again as environment "development" (branch dev), with its own volume, code and key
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
| A new version is deployed | Railway sends SIGTERM. HQ asks every running session to pause at its next safe point (between steps or tool calls) and waits up to `RAILWAY_DEPLOYMENT_DRAINING_SECONDS`. The new container then resumes every session the update paused. The cost is a few seconds of downtime; a session that was mid-call repeats that one call. |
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
- **Secrets are only in Railway's service variables**, per environment. They are never in git, the image (`.dockerignore` excludes `.env*`), HQ
  pages or model prompts. The image runs as root because Railway volumes need it; there is nothing else in the container.
- **Spend is controlled server-side, deterministically:**
  - `authorized.json` sets the authorised stage caps. It is in the image, so it changes only with a reviewed commit.
  - `WONDER_STAGE` and `WONDER_SPEND_CAP_USD` are service variables (the cap can only lower a stage cap).
  - Each session has its own cap.
  - The ledger and reservations are on the volume.
  - Hard stop: give each environment its **own OpenRouter key with a credit limit** set on OpenRouter.
- **Commercial authorisation is unchanged.** Shopify, Apliiq and Meta writes still need `authorized_integrations.json` (a reviewed commit) and their
  tokens. None are set.
- **Optional later:** a custom domain such as `hq.<your-domain>` (free on Railway), and Cloudflare Access in front if you ever want a second factor.

## 5. Account setup the owner does (about 20 minutes)

1. **GitHub**: create a free **private** repository (for example `wonder`). I will push the code to it. The `.env` file is never pushed.
2. **Railway**: sign up, choose **Hobby ($5/month)**, and connect your GitHub account to Railway when asked (repository access: the Wonder repository only).
3. **OpenRouter**: create two keys.
   - "Wonder production": with the credit limit you want as the hard ceiling.
   - "Wonder development": with a limit of $1–2, or none at all, since development runs in fixture mode.
4. **Choose two access codes**: long passphrases, one for production and one for development.
5. **Tell me when that's done.** I then create the project and environments, set the variables and volumes, deploy development first, and send you
   both URLs.
   - I can do this through the Railway dashboard in the browser pane while you're signed in, or with the Railway CLI on this Mac.
   - You type the secret values into Railway yourself (OpenRouter keys, access codes, later tokens). I never handle them.

## 6. Railway settings (per environment)

**Service**: deploy from the GitHub repository; builder: Dockerfile (detected automatically).

| Setting | production | development |
|---|---|---|
| Branch | `main` | `dev` |
| Volume | mount path `/data`, 5 GB | mount path `/data`, 1 GB |
| Healthcheck path | `/healthz` | `/healthz` |
| Restart policy | on failure | on failure |
| Backups (volume) | daily + weekly | none needed |
| Networking | generate a domain (or add `hq.<your-domain>`) | generate a domain |

**Variables** (the owner types the secret ones):

| Variable | production | development |
|---|---|---|
| `WONDER_ENV` | `production` | `development` |
| `WONDER_ACCESS_CODE` | owner's passphrase (secret) | a different passphrase (secret) |
| `OPENROUTER_API_KEY` | production key (secret) | development key (secret), or unset |
| `WONDER_STAGE` | the authorised stage, e.g. `validation` | unset |
| `WONDER_SPEND_CAP_USD` | optional extra ceiling | unset |
| `WONDER_MOCK` | unset | `1` (fixture director, placeholder media, no spend) |
| `WONDER_MOCK_CAP_USD` | unset | `1000` |
| `RAILWAY_DEPLOYMENT_DRAINING_SECONDS` | `90` | `20` |
| `NOTION_TOKEN` | read-only integration token (secret), when you create it | optional |
| later: `SHOPIFY_*`, `APLIIQ_*`, `META_*` | only when each integration is authorised | never |

`WONDER_DATA=/data` and `WONDER_HOST=0.0.0.0` are set in the Dockerfile. Railway sets `PORT`.

## 7. Development and deployment workflow

```
you (iPhone, production HQ) ── More › Notes for Claude Code ──▶ note saved on the production volume
Claude Code (Mac):  python -m wonder.cloud pull notes        ← reads your notes
                    change code + tests  →  git push origin dev   → Railway deploys DEVELOPMENT (fixture mode)
you: try it on the development URL on your phone, then say "ship it"
Claude Code:        merge dev → main, git push                   → Railway deploys PRODUCTION
                    (running sessions pause at a safe point and resume by themselves)
                    python -m wonder.cloud done "<note time>" <release>   ← the note shows as done in HQ
```

- **Two separate worlds.** Development has its own URL, access code, volume, OpenRouter key and data. It runs in fixture mode by default, and
  HQ shows a green "Development" banner. Nothing you do there touches production.
- **Production deploys only when you say so.** Settings › Access shows the running release (commit).
- **Local HQ on the Mac stays.** `python -m wonder.dev` gives the instant-reload loop while I work. `python -m wonder.cloud pull backup` brings
  production data to the Mac when a fix needs real data.
- **Cost ledgers.** Once production is live, paid sessions run there only, so the stage caps keep one ledger. The Mac stays in fixture mode or
  without a key.

## 8. Backups and recovery

| Layer | What | Restore |
|---|---|---|
| Railway volume backups (production) | daily (kept 6 days) + weekly (27 days); incremental; billed like the volume (pennies) | Service › Backups › Restore, then Deploy. The old volume is kept, unmounted. |
| Owner download | HQ › More › Settings › **Download a backup**: everything in one `.tar.gz` | `python -m wonder.cloud restore <file> <empty dir>` |
| Mac copy | `python -m wonder.cloud pull backup` into `backups/` (gitignored) | the same |
| Code | git (GitHub) + Railway keeps recent images; rollback = redeploy an earlier deployment | Railway › Deployments › Redeploy |

**Full rebuild from nothing:** create a new environment, then upload a backup and unpack it into `/data` once. That takes one command over
`railway ssh`, or a new volume seeded from the image plus the restore command. Wiping a volume deletes its Railway backups, so keep a downloaded copy too.

**Proposed later (needs approval):** an automatic nightly copy to off-site storage, such as Cloudflare R2 (10 GB free) or a Railway storage bucket.

## 9. Integrations, when authorised

- **Notion:**
  - Add `NOTION_TOKEN` (read-only integration) and `"notion_read": true` in `authorized_integrations.json`.
  - The snapshot refreshes at every boot and from HQ › Settings › Refresh Notion guidance.
  - Wonder never writes to Notion.
- **Shopify:**
  - The storefront is a Shopify theme (`shopify/theme/`), hosted by Shopify and independent of HQ. If HQ is down, the store is unaffected.
  - HQ's release plan becomes real writes only with the owner's authorisation, a custom app's Admin API token in the production variables, and
    `shopify_write` in `authorized_integrations.json`.
  - Order and inventory webhooks would arrive at a dedicated `/hooks/shopify` endpoint that verifies Shopify's HMAC signature. Not built yet.
- **Apliiq and Instagram (Meta):** the same pattern: token in production variables, authorisation flag in a reviewed commit, every call logged
  through `wonder/integrations.py`.

## 10. Monthly cost estimate (Railway)

| Item | Production | Development |
|---|---|---|
| Memory: HQ ~120 MB idle; a running session adds ~250 MB | ~$2–4 | ~$1.5 |
| CPU: mostly waiting on OpenRouter | ~$0.5–2 | ~$0.3 |
| Volume: 1–5 GB at $0.15 | ~$0.15–0.75 | ~$0.15 |
| Volume backups (incremental) | ~$0.2–0.8 | — |
| Egress: viewing media on the phone, ~10–30 GB at $0.05 | ~$0.5–1.5 | ~$0.1 |
| **Usage** | **~$3.5–9** | **~$2** |

**Total: about $5–12 a month.** That is the $5 Hobby fee, which already includes $5 of usage, plus any usage above it. OpenRouter inference is
separate and stays under your caps.

The 5 GB Hobby volume holds a lot of images, but film-heavy editions could fill it within months. HQ will show usage. The options then are Pro
($20/month, which includes $20 of usage, volumes up to 1 TB) or moving finished editions to archive storage.

## 11. Caveats

- A deploy means a few seconds when HQ doesn't answer (a volume prevents overlap). The iPhone app simply retries.
- A session interrupted mid-call repeats that call after the update (at most one director step or one image or film).
- Railway is replacing its `railway.json` config-as-code with a newer "infrastructure as code" format, and the old files work only until
  2027-01-01. Wonder therefore uses no Railway config file: the four settings in section 6 live in the dashboard.
- This setup has been simulated on the Mac but not run on Railway itself (no Docker here, no account). The Linux packages are confirmed
  available. The first development deploy is the real test, and it costs nothing beyond the Hobby fee.

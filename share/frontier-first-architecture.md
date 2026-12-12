# Wonder: a simplified, frontier-first operating platform (v2)

This is a proposal for the owner to approve, dated 12 December 2026. It replaces v1 (11 December), which is in git history as commit "Frontier-first architecture reassessment v1".

No code has been changed and nothing has been paid for or sent outside this machine.

## 0. Everything is preserved

| What | Where |
|---|---|
| Full code and knowledge at today's state | branch `archive/orchestrated-engine-v1` and tag `orchestrated-engine-v1` (commit `8544ad7`) |
| Independent full-history copy | `../Wonder-backups/wonder-2026-12-11-orchestrated-engine-v1.bundle` (211 MB, checked as complete) |
| Untracked working state: `state/`, `dist/`, ledger | `../Wonder-backups/wonder-untracked-state-2026-12-12.tgz` (1.3 GB) |
| Secrets | `.env` is deliberately **not** copied. Back it up yourself, for example with Time Machine. |

## 1. Summary

Wonder is not short of intelligence; it is short of a clean surface for intelligence to operate.

About 70% of the code is a working business platform:
- the spend guard
- the versioned asset store
- approvals
- the Review Pack
- deterministic media, brand, apparel and manufacturing tools
- the Apliiq, Shopify and Meta clients (still gated)
- the publication schedule
- analytics and HQ

The other 30% is a hand-built creative organisation: an engine step machine, a crew of 30 roles, ECD gates, world plans, origination methods, curator wrappers and tournaments written as code.

A frontier agent makes that 30% unnecessary. The rest stays.

**The proposed architecture is three things:**
1. **A Wonder command-line toolkit** over the existing code.
2. **A short brief plus a few skills,** which tell any agent how Wonder works and where the knowledge lives (Notion).
3. **HQ,** which shows the work and takes your decisions.

The frontier agent is whatever harness and model we point at it: Claude Code first.

## 2. The five layers, mapped to what exists

| Layer | Role | What it is concretely | State today |
|---|---|---|---|
| 1. Wonder HQ | Workspace, review, instructions, approvals, commerce | `wonder/server.py` and `hq.py`, `viewer/` on 127.0.0.1:8777 | Exists. It has decisions, approvals tied to the manifest version, change proposals, costs and product links. It needs an instruction box, a live progress view and an edition gallery that doesn't depend on the engine. |
| 2. Frontier agent | Creative director and production orchestrator | Claude Code now; configurable later (section 5) | Replaces `engine.py`, the crew and the gates |
| 3. Notion | Institutional knowledge: constitution, taxonomy, vocabulary, playbooks, standards, Review Pack requirements, edition register, governance | Your workspace, synced to Markdown in the repo (section 6) | Your workspace exists. **I have not read it:** no Notion connection exists in this session, and connecting it is an external action this instruction doesn't authorise. |
| 4. Production toolkit | Reliable executable tools | `wonder <command>`: one command-line interface printing JSON, over existing modules (section 3) | The logic exists; the uniform command-line layer does not |
| 5. Persistent storage | Assets, versions, costs, decisions, product links, schedules | Plain files: `editions/<id>/` (store, versions, decisions, reviews, schedule), `ledger.jsonl` | Exists. No database is needed. Media should move out of git (section 9). |

**The one contract that makes the agent swappable is the edition manifest.** The agent creates and changes editions only through toolkit commands. Those commands write to the store and to `edition.json`. HQ, the Review Pack, the storefront, manufacturing and publication all read the manifest.

**Today's gap:** `assemble.py` builds the manifest from engine state. It needs to build it from the store alone.

## 3. Production toolkit: every capability you listed

Each command does one job and:
- prints JSON;
- logs to `editions/<id>/log.jsonl`;
- registers its outputs in the store with provenance (model, prompt, references, cost, rights);
- spends only through `llm.py`.

| Capability | Command | Built on | Status |
|---|---|---|---|
| Image generation and editing | `wonder image make / edit / upscale` | `llm.image`, `disciplines._gen`, `router` (routing becomes a default the agent can override) | wrap |
| Photography and illustration finish | `wonder finish --recipe` | `tools/finish`, `tools/recipes` (per-tradition grading, grain, print looks) | wrap |
| Film | `wonder film gen / ken-burns / parallax / title / assemble` | `llm.video`, `tools/film`, `tools/media` | wrap |
| Sound | `wonder sound bed / foley / mix` | `tools/sound` (procedural, free), `tools/media` | wrap. Music generation is a gap (research exists). |
| Graphic design and exact typography | `wonder type`, `wonder present --mode full_bleed\|thin_border\|framed\|typographic` | `tools/typeset`, `tools/brand`, `tools/present` | wrap. **This is the only route for the wordmark and any lettering.** |
| SVG and transparent PNG | `wonder artwork png / svg / vectorize / check` | `tools/artwork`, `tools/vectorize` | wrap |
| Apliiq catalogue search | `wonder garments search / show` | `garments.menu/resolve` over `knowledge/catalog/apliiq_blanks.json`; live API in `apliiq.py` | wrap. Live API stays gated by integration authorisation. |
| Garment selection and manufacturing validation | `wonder garments check`, `wonder technique` | `garments.check` (print area, colours, text height, DPI), `tools/technique` | wrap |
| Apparel visualisation and mockups | `wonder mockup flat-lay / place / composite` | `tools/mockup`, `tools/composite` (labelled INDICATIVE until supplier facts are confirmed) | wrap |
| Manufacturing packages | `wonder mfg package` | `mfg.py`, `pricing.py` | wrap |
| Chapter Barrier | `wonder barrier` | `tools/barrier` | wrap |
| Social mosaic | `wonder profile [--with-references]` | `profile.py`, `tools/grid` (phone and full grid, including your reference editions) | wrap |
| Review Pack | `wonder edition validate / pack` | `reviewpack.py` (HTML, PDF, zip) plus a new deterministic validator | wrap, plus a small manifest builder |
| Shopify | `wonder shop preview / payload` (live push gated) | `storefront.py`, `shopify.py`, `commerce.py` | wrap |
| Publication scheduling | `wonder schedule propose / approve` (posting gated) | `publication.build_schedule/approve/tick`, `meta.py` | wrap |
| Performance analytics | `wonder analytics` | `analytics.py`, `performance.py` (predictions and observations kept separate) | wrap. Live reads are gated. |
| Independent critique | `wonder critique --images … --question …` | `critique.py`, `llm.chat` with images | wrap |
| Novelty, optional provocations, spend | `wonder novelty`, `wonder draw`, `wonder spend` | `embeddings` / `refindex`, `mosaic` draws, `llm` ledger | wrap |
| Knowledge sync | `wonder knowledge sync` | new (section 6) | new, small |

Almost all of this is wrapping. The genuinely new pieces are:
- the command-line entry point;
- the edition commands and validator;
- the store-only manifest builder;
- the progress log;
- Notion sync;
- the HQ additions.

## 4. Assessment of the existing code

**Keep unchanged:**
- **Platform:** `llm.py`, `prices.py`, `models.py`, `ledger.py`, `store.py`, `hq.py`, `server.py`, `import_marks.py`.
- **Review and publication:** `reviewpack.py`, `storefront.py`, `publication.py`, `publish.py`, `meta.py`.
- **Commerce and integrations:** `shopify.py`, `apliiq.py`, `commerce.py`, `integrations.py`, `doctor.py`.
- **Apparel and manufacturing:** `garments.py`, `mfg.py`, `pricing.py`, `collection.py`.
- **Analytics and references:** `analytics.py`, `performance.py`, `embeddings.py`, `refindex.py`, `refdownload.py`, `profile.py`.
- **All of `wonder/tools/`,** plus `brand/` and the reference images.
- **Tests** for all of the above.

**Become command-line tools:** the table above.

**Become portable skills** (the open `SKILL.md` format, about 6). Each skill describes standards and methods rather than steps, and points to its Notion pages and commands. The 30 role prompts (47 KB) are condensed into these:
1. **make-edition:** what extraordinary means for Wonder and what "done" means.
2. **image-craft:** mediums and traditions, model strengths, avoiding AI gloss.
3. **curate-and-present:** the mosaic, the earn-its-place rule, presentation modes, the Barrier, judging at phone size among the reference editions.
4. **apparel-and-manufacturing**
5. **film-and-sound**
6. **handoff:** writing the manifest, the Review Pack, reading owner feedback.

**Custom orchestration that is no longer needed:** it moves to the archive branch after a successful pilot, never deleted before then.

| Module | Why it goes |
|---|---|
| `engine.py` | The agent sequences the work; the store and log make it resumable. |
| `crew.py`, `crew.json`, `agents.py`, `studio.py` | There is no crew. |
| `ecd.py`, `worlds.py`, `origination.py`, `seeds.py` | These are prescribed creative stages. Their useful judgment moves into skills. |
| `curator.py`, `judgment.py`, `styleguide.py`, `rollout.py`, `learn.py` | Curating and judging is the agent's job. A pairwise option survives in `wonder critique`. |
| `bench.py`, `planner.py`, `tracereport.py`, `edition.py`, `build.py` (the budget check already lives in `llm.py`) | Scaffolding for the engine. |
| Most of `fixtures.py` | Scripted model replies existed to test orchestration. |
| HQ's engine-specific endpoints (`/api/ideation/reveal`, `proposals_pick` writing engine state) and `viewer/ideas.html`, `legacy.html` | Replaced by a "select for production" decision the agent reads. |

**Independent second model.** It runs **once per decision that reaches you**, not at every step:
- before proposals appear in HQ;
- before a production edition is marked ready.

The agent may also call it when it genuinely wants an outside eye. The validator only checks that one cross-family critique of the actual media is on record for each edition presented to you. "Nothing here is good enough" is an allowed verdict.

## 5. Which agent harness

| Option | Strengths | Limits | Verdict |
|---|---|---|---|
| **Claude Code in the repo** | Already works here: reads images, runs the command-line tools, loads `CLAUDE.md`/`AGENTS.md` and skills, uses subagents, compacts long sessions. No code to write. | Tuned for Claude models. Its own token use is billed to your Claude plan or API key, outside our ledger. | **Start here.** |
| **Claude Code headless (`claude -p`) launched by HQ** | The same agent, triggered from an HQ instruction box, with streamed progress. A run reports its own cost, so HQ can log it. | Whether a subscription or an API key covers headless or unattended use needs confirmation against Anthropic's current terms. | **Phase B**, for the "type in HQ" experience. |
| **Claude Agent SDK (Python)** | The same harness as a library: permission callbacks, so an approval prompt can appear in HQ, plus custom tools. | More code than a subprocess. Built around Anthropic models; gateways such as OpenRouter or LiteLLM work by changing the API base address, but OpenRouter warns other models may not behave correctly. | Only if HQ needs finer control than a subprocess gives. |
| **Our own OpenRouter tool-calling loop** | Any model. | We would own context management, file tools, compaction, retries and safety: an agent framework, which is exactly what we're avoiding. | **No.** |
| **Other command-line agents** (Codex CLI `codex exec`; open-source OpenCode or Goose, both multi-provider including OpenRouter) | Run any frontier model against the same repo. | Features differ; support for skills and `AGENTS.md` varies by tool and should be checked per tool. | This is how we stay model-agnostic, without building anything. |

**How the model stays configurable without hardcoding intelligence:**
1. **Media and critic models are data.** They are set in `knowledge/routing.json` and `models.py`, or by `--model` on any command. Any OpenRouter model works, and a new image or video model is a one-line change.
2. **The director is a setting.** HQ launches `WONDER_AGENT` from a small table of command templates, for example `claude -p`, `codex exec` or `opencode run`, with the model as a parameter.
3. **The business lives in portable files:**
   - `AGENTS.md`, the open cross-agent convention;
   - `CLAUDE.md`, reduced to importing `AGENTS.md` plus any Claude-specific notes;
   - `skills/` in `SKILL.md` format, linked into `.claude/skills` and `.agents/skills`;
   - the command-line toolkit;
   - plain files for storage.

   Switching agent means switching the command, not rebuilding Wonder.
4. **The critic rule becomes "a different family from the director".** `WONDER_DIRECTOR_FAMILY` tells `wonder critique` which families to exclude.

## 6. Connecting Notion

Notion offers an official hosted connector (an MCP server at `mcp.notion.com`, signed in with OAuth) and a REST API with read-only integration tokens.

**Recommendation: Notion is the human-edited source of truth; the agent reads a local Markdown mirror.**
- `wonder knowledge sync` (read-only) exports the shared Notion pages and databases to `knowledge/notion/<section>/<page>.md`. Each file records its page id and last-edited time, and the sync logs what changed.
- **Why a mirror rather than live calls:**
  - It's fast and searchable.
  - It works offline and costs no tokens.
  - It works in every agent, including ones without a Notion connector.
  - Git records how the constitution changes over time.
  - Every edition can record which version of the constitution it was made under.
- **The live Notion connector stays optional,** for when you work with Claude Code interactively, for example to look something up or draft a playbook change.
- **Writing back to Notion comes later and needs approval.** For example, adding a row to the edition register when you approve an edition.

**There is one source of truth per topic:**
- **Notion** holds what people author: the constitution, taxonomy, vocabulary, principles, playbooks, standards and governance.
- **The repo** holds what machines read: the Apliiq catalogue, prices, routing, the traditions JSON, reference images and research notes.
- **Existing files that overlap Notion** (`brand.md`, `owner_mandate.md`, `owner_taste.md`, `house_look.md`, `process.md`, `review_pack_schema.md`) get compared with Notion after the first sync. Duplicates retire only with your approval.

**Your action when you're ready (external, so yours):**
- either create a read-only Notion integration, share the Wonder workspace with it, and put the token in `.env`;
- or connect the Notion connector in Claude.

## 7. The owner experience

1. **You type an instruction:** "Create three extraordinary new edition proposals". To begin with you type it in Claude Code; in phase B you can type it in HQ's instruction box.
2. **The agent prepares:**
   - It reads `AGENTS.md`, the Notion mirror, your HQ feedback and past editions.
   - It checks the budget with `wonder spend`.
   - It decides its own process: research, exploring across mediums, generating, inspecting, rendering the profile among your reference editions, refining or abandoning.
3. **It gets one independent critique per proposal set,** then writes three editions through `wonder edition …` commands, runs `validate`, then `pack`.
4. **HQ shows the work** as it arrives: live progress, the mosaics among the reference editions, the actual media, the critic's verdict, the agent's process notes and costs.
5. **You choose.** You press *Select for production* on one edition (optionally with notes), plus *Produce*, once you've set the stage cap.
6. **The agent produces the edition completely.** That means the full mosaic and Chapter Barrier, film and sound, apparel artwork checked against the real catalogue, indicative mockups, manufacturing packages, prices and margins (confirmed or needs confirmation), a storefront preview and a proposed publication schedule.
7. **HQ shows the finished edition.** You approve pieces and the edition. Approvals are tied to the version, so a later change marks them stale.
8. **External steps** (Shopify push, Apliiq order, Meta publishing) each wait for authorisation and your explicit approval. Today none is authorised.

**HQ, simplified to three screens:**
1. **Home:** what needs you, the instruction box, running and recent jobs, spend against the cap.
2. **Edition:** mosaic, media, Barrier, apparel, manufacturing files, supplier facts, costs, schedule, approvals and comments.
3. **Ledger:** costs by stage, edition and model.

These are mostly existing views pointed at the manifest instead of engine state.

## 8. Safeguards that stay in code

1. **Spend:**
   - Every generation and critique call goes through `llm.py`, with your stage and cap, reservations, the ledger, and a hard stop when the cap or credit runs out.
   - **Recommended:** set a per-key credit limit on OpenRouter's side too (needs confirmation of their current setting). It is the only limit an agent with a shell cannot get round.
   - The agent's own cost is logged from each headless run when available.
2. **Secrets:**
   - They stay only in `.env`, and tools read them themselves.
   - Agent permission settings deny reading `.env` and calling providers directly.
   - A pre-commit check blocks anything that looks like a key.
3. **Brand marks:** the wordmark, edition numbers, titles and lettering go on only through `present`, `type` and `brand`. The validator checks this from each asset's history.
4. **Supplier truth:** every garment, colour, print area or price comes from the catalogue, API or price files, tagged confirmed or needs confirmation. Invented facts fail validation.
5. **Rights:** every asset carries its model's rights status; experimental work is never labelled commercially cleared.
6. **Approvals:** append-only and tied to the manifest version.
7. **External actions:** Apliiq, Shopify and Meta stay behind `authorized_integrations.json` (which does not exist) plus your approval. Publishing also checks the file hashes haven't changed since approval.
8. **Audit trail:**
   - each tool call is logged in `log.jsonl`;
   - the agent writes `process.md`;
   - the store keeps full provenance;
   - HQ shows all of it.

## 9. Repository, backups, media

- **Today:**
  - There is no git remote.
  - Git tracks 244 MB, including 660 media files.
- **Hosting:** a private **GitLab.com** project (free tier: up to 5 users, 10 GiB per project). It works with any agent through git and the `glab` command-line tool. This app's built-in pull-request tools are GitHub-only, so we'd use `glab`. Creating the account is yours to do.
- **Media out of git:**
  - Generated media is git-ignored and lives on disk in each edition.
  - The manifest records each file's SHA-256, so a manifest always proves which media it means.
  - Shrinking the 244 MB of history means rewriting it on a fresh clone. That needs your approval, after backups are confirmed.
- **Backups:**
  - the GitLab copy (source);
  - Time Machine or an external drive (everything, including `.env`, the ledger and media);
  - periodic git bundles in `Wonder-backups/`.

  Paid cloud media storage is deferred.

## 10. Risks, stated plainly

- **Self-preference:** a director judging its own work. Mitigated by one critique per decision from a different model family, plus your review.
- **Variance between runs:** mitigated by the validator, spend caps and the pilot.
- **A standing rule reverses:** `CLAUDE.md` currently forbids Claude Code from originating creative work. This plan makes the agent Wonder's creative director in studio sessions; in engineering sessions it builds tools and doesn't rescue output. This needs your decision.
- **Agent cost sits outside OpenRouter** (your Claude plan or API key). Headless and unattended use needs a check against the provider's terms.

## 11. Migration plan

| Phase | Work | Spend | Changes anything destructively? |
|---|---|---|---|
| 0 | Branch, tag, bundle, state backup | none | no (**done**) |
| 1 | `AGENTS.md`, slimmer `CLAUDE.md`, ~6 skills, `wonder knowledge sync` (runs once you connect Notion) | none | no |
| 2 | Command-line toolkit; store-only manifest builder; `edition validate/pack`; `log.jsonl`; HQ Home/Edition/Ledger with instruction box and progress (the instruction box can queue a task for Claude Code to pick up before headless launch exists) | none | no (old modules untouched) |
| 3 | **Pilot:** Claude Code runs "three proposals" end to end through the toolkit | needs your authorisation (e.g. ~$5 of the unchanged $15 cap, after an OpenRouter top-up) | no |
| 4 | HQ launches the agent headless (`WONDER_AGENT`); try a second harness or model on the same repo | needs authorisation | no |
| 5 | Retire orchestration modules (still on the archive branch) and engine-specific HQ endpoints; update `ROADMAP.md` | none | yes, with your approval |
| 6 | GitLab remote; media out of git; history rewrite on a fresh clone | none | history rewrite needs your approval |

Phases 1 and 2 reorganise and wrap existing code; they don't rebuild it.

## 12. Decisions needed from you

1. Approve phases 1–2 (no spend, nothing deleted).
2. Approve the rule change: in studio sessions the frontier agent is Wonder's creative director, with one cross-family critique per decision and your review in HQ as the checks.
3. When convenient: connect Notion (integration token or connector), top up OpenRouter, set a per-key limit there, and create the GitLab project.

## Sources consulted
- OpenRouter: Anthropic Agent SDK via OpenRouter — https://openrouter.ai/docs/guides/community/anthropic-agent-sdk
- OpenRouter: Claude Code integration and its caveats — https://openrouter.ai/docs/guides/guides/claude-code-integration
- LiteLLM: Claude Agent SDK through a gateway — https://docs.litellm.ai/docs/tutorials/claude_agent_sdk
- Command-line agent comparison (OpenCode, Codex, Goose and others; community source) — https://ryanalberts.github.io/best-of-Agent-Harnesses/compare/terminal-coding-agents/
- GitLab free-tier limits — https://docs.gitlab.com/user/free_user_limit and https://docs.gitlab.com/user/storage_usage_quotas
- Agent Skills portability (community source) — https://codex.danielvaughan.com/2026/05/05/agent-skills-open-standard-portable-skills-codex-cli-cross-agent/
- Notion connector listing (MCP registry): https://mcp.notion.com/mcp

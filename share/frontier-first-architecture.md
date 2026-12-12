# Wonder: frontier-first architecture reassessment

Proposal for owner approval, 11 December 2026. Nothing has been deleted or restructured. No inference was paid for.

## 0. Preserved before anything changes

- **Branch** `archive/orchestrated-engine-v1` and **tag** `orchestrated-engine-v1` at commit `8544ad7`. This is the full orchestrated engine as it stands today.
- **Independent backup:** `../Wonder-backups/wonder-2026-12-11-orchestrated-engine-v1.bundle` (211 MB, verified complete history). Restore with `git clone <bundle>`.
- **Not in that bundle,** because these files are not in git:
  - `.env`
  - `ledger.jsonl`
  - `state/`
  - untracked caches
  
  They need a separate copy, for example Time Machine or an external drive.

## 1. Verdict in one paragraph

Your suspicion is right. Wonder has two very different halves:

- **The platform is useful and largely right.** About 70% of the code is the spend gateway, asset store, deterministic production tools, brand application, manufacturing and supplier logic, Review Pack, HQ, Shopify and Apliiq clients, and the knowledge library.
- **The creative orchestration is the part we over-engineered.** About 30% of the code (around 2,300 dense lines) plus 30 role prompts and the crew registry does this job. It consists of:
  - the engine's step machine;
  - executive creative direction (ECD) gates;
  - crew roles;
  - world plans;
  - origination methods;
  - the triplet, mosaic and curator wrappers;
  - tournaments-as-code;
  - the house-look stylist;
  - the rollout director.

The evidence is in our own failure record. Almost every sameness problem we diagnosed was caused by the orchestration itself:

- the house look's constants;
- one pair of references conditioning every image;
- the mandatory ivory card;
- the fixed triplet;
- the exact-match router fallback;
- gates that rewarded safe work.

We kept encoding taste into code, then writing more code to undo it.

**The recommendation:** keep the platform, turn the tools into a clean command-line toolkit, distil the role prompts into a small set of portable skills and knowledge, and let a frontier agent be the creative director. Software keeps only the objective rules.

## 2. The four layers, concretely

| Layer | What it is | Where it lives |
|---|---|---|
| 1. Institutional knowledge | Brand, owner mandate, owner taste, reference images (positive and negative), reference editions, traditions library, research, catalogue, past editions and decisions, owner feedback | `knowledge/`, `taste/`, `brand/`, `editions/*/edition.json` (Markdown, JSON, images) |
| 2. Frontier intelligence | Claude Code today; Codex, Gemini CLI or a later model tomorrow | `AGENTS.md` (canonical brief) plus `skills/*/SKILL.md` (methods). No Wonder code here. |
| 3. Production toolkit | Deterministic and model-backed tools with one command-line entry point (`wonder …`) that print JSON | `wonder/tools/`, plus thin wrappers over the existing modules |
| 4. Operating platform | HQ, asset store, approvals, costs, Review Pack, manufacturing packages, Apliiq, Shopify, Meta (still unauthorised), analytics | `wonder/` (store, hq, server, reviewpack, mfg, apliiq, shopify, …), `viewer/` |

**The contract between layer 2 and layer 4 is a file, not an API.** Each edition has an `editions/<id>/edition.json` manifest plus the assets in the store. Whatever agent made the work, HQ, the Review Pack, storefront and manufacturing all read the same manifest. That is what makes the creative intelligence swappable.

## 3. Module-by-module assessment

### Retain unchanged (the platform)
- **Spend and secrets:** `llm.py` (spend cap, reservations, ledger, trace, failure accounting, OutOfCredits), `prices.py`, `models.py` (honest rights status), `ledger.py`.
- **Assets and approvals:** `store.py` (versioned asset graph, decisions, approvals tied to manifest hash), `hq.py`, `server.py`, `import_marks.py`, `viewer/`.
- **Review Pack and publication:** `reviewpack.py` (HTML, PDF and zip packs), `storefront.py`, `publication.py`.
- **Commerce and manufacturing:** `mfg.py`, `garments.py`, `pricing.py`, `collection.py`, `apliiq.py`, `shopify.py`, `meta.py`, `integrations.py` (still gated by an authorisations file that does not exist), `commerce.py`, `publish.py`, `doctor.py`.
- **Performance and references:** `performance.py`, `analytics.py`, `embeddings.py`, `refindex.py`, `refdownload.py`.
- **All of `wonder/tools/`:** brand, present, barrier, grid, sheet, typeset, finish, recipes, artwork, vectorize, technique, mockup, composite, film, sound, media.
- **Assets:** `brand/` (provisional wordmark and fonts), `knowledge/references/`.

### Becomes a standalone command-line tool (thin wrappers; logic mostly exists)
Each command is one action and prints JSON. Each command:
- logs to `editions/<id>/log.jsonl`;
- registers its output in the store with full provenance (model, prompt, references, cost, rights);
- spends only through `llm.py`.

| Command | Wraps |
|---|---|
| `wonder image make --medium … --prompt … [--ref …] [--model …]` | `disciplines._gen` and `router` (routing becomes a **default suggestion** the agent can override, not a decision) |
| `wonder image edit / upscale` | existing edit tier |
| `wonder finish --recipe <tradition>` | `tools/finish`, `tools/recipes` |
| `wonder present --mode full_bleed\|thin_border\|framed\|typographic [--signature corner]` | `tools/present`, `tools/brand` (the **only** way the wordmark and lettering get onto work) |
| `wonder barrier --panorama …` | `tools/barrier` |
| `wonder profile --tiles … [--with-references]` | `profile.py`, `tools/grid` (renders the real phone grid among the reference editions) |
| `wonder sheet` | `tools/sheet` (contact sheets) |
| `wonder critique --images … --question …` | `critique.py`, `crew.call`. Always a **different model family from the director**; blind first, then the specific question; pairwise if two sets are given; "neither / none is good enough" allowed |
| `wonder novelty --image …` | `embeddings`, `refindex` (informs, never rejects) |
| `wonder draw [--axes …]` | `mosaic.premise_draws/art_draws`: an **optional** provocation, not a mandatory step |
| `wonder type / artwork / vectorize / technique / mockup / composite` | apparel tools |
| `wonder film / sound / mix` | film, sound and media tools |
| `wonder garments / mfg package / price` | supplier-checked catalogue, manufacturing exports, margins |
| `wonder edition new / add / set / validate / pack` | manifest editing, **deterministic validation**, Review Pack build |
| `wonder spend` | stage, cap, spent so far, what is left |

### Becomes a portable skill (`skills/<name>/SKILL.md`, the open Agent Skills format)

Skills describe **standards, methods and judgment**, not fixed steps. Each one points to its knowledge files and tools. About 30 role prompts (47 KB) distil into roughly seven skills:

1. **wonder-edition**. What makes a Wonder edition extraordinary, and what "done" means: the manifest, the critic record, the Review Pack. Explicitly includes "you choose the process".
2. **image-craft**. Medium and tradition craft, what each model is good and bad at, how to avoid AI gloss, finishing recipes, when to condition on references.
3. **critique**. How to use the cross-family critic well: blind read, pairwise comparison, technical quality judged separately from Wonder-ness, and accepting "nothing is good enough".
4. **curation-and-profile**. The mosaic principle, every piece earning its place, presentation modes, the Chapter Barrier, and judging at phone size among the reference editions.
5. **apparel**. Desirable garments first, real catalogue only, decoration-technique limits, print files, and honest mockups.
6. **film-and-sound**.
7. **handoff**. Writing the manifest and `process.md`, building the Review Pack, what the owner approves, and how to read owner feedback.

### Becomes knowledge (Markdown or JSON, read by any agent)
- **Already knowledge, kept:** `brand.md`, `owner_mandate.md`, `owner_taste.md`, `lessons.md`, research notes, `vocabulary/traditions.json`, `vocabulary/lottery.json`, `routing.json` (as advice), the catalogue, the reference manifest, film techniques, typography and the style library.
- **Distilled from code into knowledge:** the useful judgment hidden in `ecd.py` (when to escalate spend, when to stop), `variety.py` and the ledger's repetition checks, and the house-look history (archived, not imposed).

### Orchestration that becomes unnecessary (retire to the archive branch after a successful pilot)

| Module | Why it goes |
|---|---|
| `engine.py` (step machine, gates, resumability) | The agent decides the order of work. The store plus `log.jsonl` provide resumability. |
| `crew.py`, `knowledge/crew.json`, `agents.py`, `studio.py` | There is no crew. The agent works directly and calls `wonder critique` for an outside view. |
| `ecd.py`, `worlds.py`, `origination.py`, `seeds.py` | Prescribed creative stages. Their methods survive as skill guidance. |
| `curator.py`, `mosaic.py` as a stage | Curation is the agent's job. The draws survive as `wonder draw`. |
| `judgment.py` tournaments as code | Kept as an option inside `wonder critique --pairwise`. |
| `styleguide.py`, `rollout.py`, `learn.py` | Prescribed roles. Learning becomes the agent updating `lessons.md` with your approval. |
| `bench.py`, `planner.py`, `tracereport.py`, `edition.py`, `build.py` (except the budget check, which stays in `llm.py`) | Scaffolding for the engine. |
| Most of `fixtures.py` | Scripted model replies existed to test orchestration. Tool tests keep the media placeholders. |

This retires about 30% of the code. Nothing above is deleted until you approve and a pilot shows the agent route is at least as good.

## 4. Safeguards that must stay deterministic (enforced by tools and validation, not by instructions)

1. **Spend.** Every paid model call for generation and critique goes through `llm.py`: an owner-set stage and cap, reservations, the ledger, and refusal when the cap is exceeded or credit has run out.
   - **Recommended addition:** a per-key credit limit set by you on OpenRouter's side. *(Needs confirmation of the current OpenRouter setting.)* On one machine an agent with a shell can technically reach anything a tool can, so the provider-side limit is the only cap that cannot be bypassed.
   - **The agent's own reasoning tokens are not in our ledger.** They come out of your Claude (or other) subscription.
2. **Secrets.** Keys stay only in `.env`. Tools read them; they are never printed, logged or put in a prompt. Agent permission settings deny reading `.env` and calling provider endpoints directly. That stops mistakes, not a determined adversary, which is why item 1 matters.
3. **Brand marks.** The wordmark, edition numbers, titles and garment lettering come only from `wonder present/type/brand`. Validation rejects a published tile whose provenance did not pass through those tools.
4. **Independent critique.** `edition validate` refuses an owner-facing edition unless:
   - a critic from a **different model family from the director** has seen the actual images, film or sound;
   - that verdict is recorded.
   
   The director is Claude today, so the critic is Gemini or GPT.
5. **Supplier truth.** Garment, colour, print-area and price facts come only from the catalogue, API or price files, tagged confirmed or needs confirmation. Validation flags any invented fact.
6. **Rights.** Every asset carries its model's rights status from `models.py`. "Experimental" and "commercially cleared" are never merged.
7. **Approvals.** Approvals are append-only and tied to a hash of the manifest. If the manifest changes, they show as stale.
8. **No outside action.** Publishing, Shopify, Meta, Apliiq orders, supplier contact, accounts and hosting all stay behind the authorisations file and your explicit approval.
9. **Audit trail.**
   - Tools append every call to `log.jsonl`.
   - The agent writes `process.md`: what it tried, rejected and why.
   - HQ shows both.
   
   Creative freedom is not the same as being unaccountable.

## 5. The creative workflow in practice

You open Claude Code (or another agent) in the repository and say:

> "Read the Wonder repository and generate three extraordinary new edition proposals. … present it in Wonder HQ."

1. The agent reads `AGENTS.md`, which points it to the brand, the owner mandate, owner taste, the reference images and editions, `lessons.md`, past editions and your latest HQ feedback. It loads skills as it needs them.
2. It checks the budget (`wonder spend`) and plans its own process. That might mean:
   - researching an unfamiliar tradition;
   - drawing provocations;
   - sketching ten premises in its head and keeping three;
   - doing none of that and following one strong idea.
   
   Nothing forces it through the same funnel twice.
3. It explores cheaply. It makes draft images across different mediums and models, looks at them itself, finishes and presents them with the tools, and renders the profile among the reference editions to judge them at phone size.
4. It asks for an outside eye. `wonder critique` sends the actual images to a different model family, blind first and then pointed. It may iterate, replace, re-present or abandon a direction, and it may conclude that nothing is good enough.
5. It escalates spend only on promising work: hero images, Chapter Barrier panoramas, apparel artwork, film.
6. It writes each proposal as an `edition.json` with `process.md`. It runs `wonder edition validate` (the deterministic checks) and then `wonder edition pack` (the Review Pack).
7. You open HQ and see:
   - the proposals;
   - real images;
   - profile mosaics beside the reference editions and each other;
   - Barriers, apparel, film and sound;
   - versions;
   - costs;
   - the critic record;
   - the process notes.
   
   You approve, reject or annotate.
8. Next session, the agent reads your feedback from HQ (`reviews/decisions.jsonl` and `refinements.jsonl`; refinement requests finally get consumed) and continues.

Production after a pick works the same way: same tools, same manifest, plus apparel, manufacturing packages and the storefront preview.

**HQ additions needed (small):**
- a live progress view (reads `log.jsonl` and `process.md`);
- a spend meter per stage;
- a feedback inbox the agent reads.

Everything else in your HQ list already exists or comes from the manifest.

## 6. Portability

- **`AGENTS.md`** becomes the single canonical brief: rules, layout, how to run tools, safeguards, what "done" means. It is plain Markdown, the cross-vendor convention now maintained under the Linux Foundation and read by Codex, Cursor, Copilot, Gemini CLI (configurable) and others.
- **`CLAUDE.md`** shrinks to `@AGENTS.md` plus any notes specific to Claude. Claude Code's native support for `AGENTS.md` is reported inconsistently, so the import is the safe route.
- **`skills/`** is the canonical skill folder in the open `SKILL.md` format, symlinked as `.claude/skills` (Claude Code) and `.agents/skills` (Codex). Other agents can read the same files from `AGENTS.md` pointers. *(Support matrices disagree between sources, so confirm with each vendor when adopting.)*
- **Tools are a command-line interface,** not MCP. Every coding agent can run a shell command; MCP adds a server for little gain today. A thin MCP wrapper over the same commands can come later if a non-shell agent (for example a chat app) needs to drive Wonder.
- **Model choice stays in data.** Image and critic models live in `routing.json` and `models.py`. When a better model appears, it is one line of data, or the agent passes `--model`.
- **One rule changes by design:** "a critic must be a different family" becomes "a different family from the *director*". `wonder critique` enforces it from a `WONDER_DIRECTOR_FAMILY` setting.

## 7. Repository hosting, backups and media

**Current state:**
- There is no git remote.
- The repository tracks 244 MB in 1,267 files, including 660 images, videos and PDFs (mostly `editions/`).
- `.git` is 273 MB.

**Proposal:**
- **Host: GitLab.com Free, private project.** Under current GitLab docs:
  - up to 5 users in a private namespace;
  - 10 GiB per project (repository plus LFS);
  - the project becomes read-only if over the limit.
  
  It works with any agent through plain `git` and the `glab` CLI. Creating the account, and accepting GitLab's terms, are yours to do.

  Caveats:
  - This app's built-in pull-request tools are GitHub-specific; with GitLab we would use `glab` and plain git.
  - Codeberg is aimed at open-source projects, so it is not a fit for a private commercial repository.
  - Self-hosted Forgejo is hosting infrastructure, so it stays deferred.
  - Bitbucket and Azure DevOps are also workable free options.
- **Separate media from source:**
  - Git keeps code, knowledge, skills, `brand/`, small reference images and edition manifests.
  - Generated media (`editions/*/assets`, renders, films) is git-ignored and lives in a media store on disk.
  - The manifest records each file's SHA-256, so a manifest always proves which media it means.
  - Git LFS is not recommended: it counts against the 10 GiB and couples media to the host.
- **Shrinking history** to drop the 244 MB already committed is a history rewrite (`git filter-repo` on a fresh clone, never this working copy). It needs your approval and comes after the backup is confirmed.
- **Backups (no new spend):**
  1. the GitLab remote (source);
  2. Time Machine or an external drive (everything, including `.env`, ledger and media);
  3. a periodic `git bundle` into `Wonder-backups/`.
  
  Paid cloud object storage for media is deferred.
- **Credentials:** never committed. `.env`, `.env.*` and `secrets/` are already git-ignored. A pre-commit check that blocks key-like strings is a small, cheap addition.

## 8. Risks I would not hide

- **Self-preference.** A director that judges its own work drifts toward its own taste. The mitigation is the mandatory cross-family critic plus your HQ review. This is the main reason the critic rule becomes a deterministic check, not advice.
- **Variance.** Without gates, a weak session can produce weak work quickly. Mitigations:
  - validation stops incomplete or uncritiqued editions from reaching you;
  - spend caps bound the damage;
  - the pilot (section 9) tests the approach before anything is retired.
- **Audit is less uniform.** Every run differs. `log.jsonl`, `process.md` and store provenance keep it inspectable.
- **This reverses a standing rule.** `CLAUDE.md` says Claude Code "must NOT originate production creative content". Frontier-first makes the agent Wonder's creative director. That needs your explicit decision. I propose two hats:
  - **studio sessions:** the agent is Wonder's creative director;
  - **engineering sessions:** it builds tools and does not quietly rescue creative output.
- **Agent cost sits outside our ledger** (see section 4.1). Long creative sessions use your Claude plan's limits.

## 9. Migration plan (non-destructive, phased)

| Phase | What | Spend | Destructive? |
|---|---|---|---|
| 0 | Backup branch, tag and bundle | none | no (**done**) |
| 1 | Write `AGENTS.md`, slim `CLAUDE.md`, distil roles into the seven skills, move ECD and variety judgment into knowledge | none | no (the old files stay) |
| 2 | Build the `wonder` command-line toolkit over the existing modules; `edition validate`; `log.jsonl`; HQ progress, spend and feedback views; tests for every tool in mock mode | none | no |
| 3 | **Pilot:** an agent produces proposals from a plain-language request, compared side by side in HQ with what the old engine would do on the same budget | needs your authorisation (e.g. ~$5 of the existing $15 cap, after OpenRouter top-up) | no |
| 4 | If the pilot wins: retire orchestration modules (still in the archive branch), update the ROADMAP | none | yes, with your approval |
| 5 | Git hosting: you create the GitLab project; I add the remote, git-ignore media, and rewrite history on a fresh clone | none | history rewrite needs your approval |

Phases 1–2 are a few focused sessions. They mostly reorganise and wrap; they do not rebuild.

## 10. Decisions needed from you

1. Approve the direction and phases 1–2 (no spend, no deletion).
2. Approve the rule change: in studio sessions the frontier agent is Wonder's creative director, with the cross-family critic and your HQ review as the checks.
3. Later: authorise the phase 3 pilot budget, and create the GitLab project.

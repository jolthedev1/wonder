this project is called Wonder. It will be an AI-enabled clothing brand. I will provide more details shortly.

## Operating principles (agreed with the owner, Dec 2026)

- Wonder is an independent editorial publication that also makes desirable clothes ("Business as usual. Conventional products. Unconventional imagination."). Not novelty merch, not an AI content channel. Brand reference: `knowledge/brand.md`.
- Goal right now: ONE extraordinary, complete, original edition, independently produced by Wonder's agents and reviewed in the local viewer. Commercial infrastructure (Shopify, Meta, supplier integration, hosting, analytics) is deferred.
- KISS: Python, plain-code orchestration, specialized model calls, deterministic tools. No agent framework, no services, no state machines, no speculative abstraction.
- Claude Code builds Wonder; Wonder's agents do the creative work (concepts, art direction, designs, media, copy, criticism). Claude Code may write role instructions, knowledge, tools and tests. It must NOT originate production creative content, prompt individual assets, judge aesthetics, or rescue weak outputs. If output is weak, diagnose and improve the reusable capability and record the failure.
- Critics must be a different model family than the producer and must see the actual images/video/audio. Prefer prose and pairwise comparison over numeric scores. A critic may conclude nothing is good enough.
- Novelty (embedding similarity) informs judgment; it never auto-rejects.
- Every model call goes through `wonder/llm.py` (spend cap + ledger). Paid calls need an explicit owner-authorized stage and cap (WONDER_STAGE, WONDER_SPEND_CAP_USD in .env). Nothing else is authorized: no supplier contact, accounts, hosting, publishing, or deployment. Keep everything local.
- Secrets live only in `.env` (gitignored). Never print, log, or send them to models.
- Never invent supplier facts (colors, print areas, prices). Unknown = "needs confirmation". Distinguish experimental output from commercially cleared artwork (see `knowledge/research/model-terms.md`).
- Layout: `wonder/` code, `knowledge/` brand + research + catalog, `editions/<id>/` outputs, `taste/` owner feedback, `viewer/` local review UI, `ledger.jsonl` costs.
- Run: `.venv/bin/python -m wonder.server` (viewer on 127.0.0.1:8777); tests: `.venv/bin/python -m pytest -q tests`.

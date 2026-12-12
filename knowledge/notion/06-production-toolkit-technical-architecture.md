<!-- Notion snapshot (read-only). Edit in Notion, not here. id=434066a544b481188dbdcfdd3afcdd90 last_edited=2026-12-12T16:16:16.865Z sha256=46f60dd49611be46 source=Notion web app (owner signed in), read-only page capture by Claude Code -->
# 06. Production Toolkit & Technical Architecture

## Architecture decision (current direction)
Claude Code builds and maintains the lightweight Wonder platform. Wonder HQ is the owner interface and OpenRouter-powered frontier intelligence operates the business. Notion is institutional guidance, synchronized read-only into versioned Markdown for execution. Existing Python production tools, asset store, manifest, spend guard, approvals and commerce integrations remain. Do not launch interchangeable coding agents from HQ or recreate a 30-role factory. OpenRouter-first reasoning, vision and media; use another approved provider only if a required capability is unavailable or demonstrably better. No large local model weights. The revised architecture is a direction, not evidence of completed implementation.

## Runtime requirements
Use an existing lightweight tool-calling facility if verified suitable; otherwise minimal bounded execution loop, not a bespoke framework. Director model configurable; optional independent critic and media models configurable by capability. Verify actual tool calling, vision inputs, image/edit/video/audio support, costs and rights by model/provider before use. Do not assume a model name proves capability. Agent receives typed allowlisted tools, not provider secrets, arbitrary shell or unrestricted network. All paid calls pass through the spend guard, including media and critics. External writes use separate approvals enforced outside the model.

## Tool interface catalogue (desired, not verified command names)

| Tool family | Inputs and outputs |
| --- | --- |
| Knowledge | Read selected pages, snapshot revision and resolve reference files |
| Generate / edit image | Brief, references, model, dimensions; actual image, ID, cost, provenance |
| Inspect media | Actual image or contact sheet; video frames/timecodes and audio playback or analysis |
| Film / sound | Shot plan, references, durations, sound cues; playable file, stems and rights |
| Graphics / type | Exact text, font, layout, size; SVG/PNG and validation |
| Garment catalogue | Verified supplier query; SKU, variants, decoration locations, constraints, timestamp |
| Artwork / mockup | Exact plate and garment; print export, placement, preview and fidelity checks |
| Mosaic / Barrier | Asset versions, crop and ordering; actual mobile grid, panorama and slices |
| Assemble / validate | Edition data; canonical manifest, review packet, blockers |
| Commerce / schedule | Approved versions, verified IDs and preflight; dry-run diff or authorized reconciled result |
| History / analytics | Actual data and provenance; no invented observations |

Every registered tool needs actual path/schema, verified invocation, input/output constraints, model ID if applicable, cost bound, rights, failure behavior, tests and last verification. Return asset paths or retrievable media handles, not just success JSON. Distinguish mock from real. Historical repo files: `wonder/engine.py` (legacy), `wonder/embeddings.py`, `wonder/tools/finish.py`. Inspect repo for current commands; do not invent them.

## State and recovery
Persist task ID, mode, brief, knowledge snapshot, selected assets, tool calls, reservations, results, progress, approvals and failure states. Immutable versions and dependency hashes enable resume, targeted refinement and exact approvals. Idempotency keys/cached results prevent accidental duplicate spend; unknown remote results halt until reconciled. Cancel safely, preserve completed assets and release reservations only when billing outcome is known. Do not promote incomplete work. Keep HQ local until deployment approved.

## Data and sync
Notion owns guidance, repo owns executable schemas/tools, actual ledger owns spend, manifest owns asset truth, supplier/Shopify own verified product facts. Store assets outside Git when large; never store credentials in Notion or Git. Markdown sync should retain source page ID, revision/time, content hash, links and reference index, with atomic snapshot and last-known-good fallback; warn on stale snapshot, never silently overwrite owner policy. GitLab/private Git and independent backups; actual remote not supplied.

## Verification
Existing toolkit, integrations and HQ are reported fixture-tested, not independently verified live. Require a no-spend end-to-end tool invocation test, then an authorized real pilot. Preserve previous implementation until replacement succeeds and owner approves removal.

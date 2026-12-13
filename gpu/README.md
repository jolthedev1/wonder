# Wonder GPU render worker (RunPod serverless)

Wonder's second render provider (`wonder/renders.py`, `llm.gpu`). OpenRouter image models stay available for one-offs; this worker is for whole ranges
(many SKUs × product photo + on-model), where a GPU billed per second is cheaper. Nothing here runs on the Mac and no weights are downloaded locally:
RunPod builds the image and pulls the weights on its own machines.

## Contract (what Wonder sends and expects)

`POST https://api.runpod.ai/v2/<RUNPOD_ENDPOINT_ID>/runsync` with `{"input": {...}}`:

| field | meaning |
|---|---|
| `task` | `product` (the garment alone, studio photograph) or `tryon` (a person wearing it) |
| `prompt` | the director's description of the photograph, plus the fixed garment facts Wonder appends |
| `mockup_image` | base64 PNG: the product's flat mockup (garment, colour, decoration placement) |
| `plate_image` | base64 PNG: the exact artwork (the decoration must match it) |
| `person_image` | optional base64: a person photo for `tryon`; without one the worker generates the person first |
| `garment`, `colour`, `kind` | metadata |

Returns `{"image": "<base64 PNG>"}`. RunPod adds `executionTime` (ms), which Wonder bills at `settings.json gpu.price_per_s`.

## Models (licences: confirm on each model card before the first commercial use)

| use | model | licence as reported (2026-12) |
|---|---|---|
| product photos and on-model from mockup + plate | Qwen-Image-Edit-2509 (multi-image edit) | Apache-2.0 (confirm on the model card) |
| try-on onto a given person photo | FASHN VTON v1.5 | Apache-2.0 (github.com/fashn-AI/fashn-vton-1.5) |
| NOT for Wonder's commercial work | CatVTON, IDM-VTON, OOTDiffusion; anything that needs FLUX.1 [dev] | non-commercial licences |

Renders stay "experimental (not commercially cleared)" in Wonder's records until the owner clears the model terms (`knowledge/research/model-terms.md`).

## Owner setup (once)

1. Create a RunPod account and add credit (owner only).
2. New Serverless endpoint from this folder (GitHub repo + `gpu/Dockerfile`), a 48 GB GPU (A6000/L40S class), min workers 0, max 1–2,
   execution timeout 240 s.
3. In `.env` (and the Railway variables): `RUNPOD_API_KEY=...`, `RUNPOD_ENDPOINT_ID=...`.
4. In `settings.json` set `gpu.price_per_s` to the endpoint's price per second from the RunPod console. Until then Wonder refuses GPU renders
   instead of guessing the cost.

HQ then shows "Wonder GPU (RunPod)" as connected in Studio > Renders.

## Status

`handler.py` follows the documented diffusers and FASHN entry points but has not run on a GPU yet. Verify it on the first deploy with one
`product` and one `tryon` job before rendering a range.

# Embeddings without local Torch: hosted APIs and on-demand GPU

Date: 2026-12-10. Owner decision: no Torch, no weights on the Mac. No paid calls, no keys, no accounts were used or created. Tags: **V** = read this session on a primary page (OpenRouter public `/api/v1/embeddings/models`, vendor pricing/docs pages, Hugging Face model cards); **S** = search snippet (none used); **M** = memory/inference/estimate. Prices USD. Pricing pages change; re-read before authorising spend.

## 0. Answer in brief
- **Image embeddings exist on OpenRouter** (11 of 42 listed embedding models accept images, V). Cheapest paid, with a normal API: `google/gemini-embedding-2` (about $0.00012/image, 3072-d, MRL-truncatable). Free option: `nvidia/nemotron-3.5-embed-1b:free` (document-page oriented, see caveats).
- **Together AI has no usable embedding route for us**: its pricing page lists no embedding models and its docs show every embedding model removed or scheduled for removal; none multimodal (V).
- **Hosted APIs cost cents**: ~5,000 reference images = about $0.30-$0.60; ~50 images per edition = under $0.01. A serverless-GPU job for the same work also costs cents but needs an account, a container and a day of engineering, and gives the open fashion models we actually wanted (Marqo-FashionSigLIP, DINOv2, SigLIP2). At our scale the pure-API route is cheaper in total cost; serverless GPU is justified only if the API embeddings prove poor for fashion/art similarity.
- Embeddings **inform, never judge**. Everything below is advisory (CLAUDE.md, creative-ai-and-judgment.md section 3).

## 1. OpenRouter and Together

### 1.1 OpenRouter (V: public catalogue `GET /api/v1/embeddings/models`, no key)
Endpoint: `POST /api/v1/embeddings`. Image input = `input: [{content: [{type: "image_url", image_url: {url}}]}]`; text can be added to the same `content` for a joint vector (V, OpenRouter embeddings docs). The docs page documents no image size/count limits, no dimensions parameter, and no image-token accounting; routing example with `provider.data_collection: "deny"` exists (V). Batch API does not support nested input (V).

Image-capable models (price per token; "image" field = per image token unless stated):

| id | ctx | text $/M | image price | notes |
|---|---|---|---|---|
| google/gemini-embedding-2 (and -preview) | 8,192 | 0.20 | $0.45/M image tokens; Google page: **$0.00012 per image** (V) | text+image+file+audio+video; 3072-d default, any 128-3072 via `output_dimensionality`, auto-renormalised (V, Google docs); max 6 images per request, PNG/JPEG (V). OpenRouter docs example returned 3072-d. |
| amazon/titan-embed-image-v1 | 128 | 0.80 | **$0.00006 per image** (V catalogue) | Old (G1), 1024-d default in AWS docs (M), likely weakest quality; cheapest per image. |
| cohere/embed-5-fast (~1B) / embed-5-pro (~2.4B) | 128,000 | 0.08 / 0.12 | $0.40/M image tokens | New family (V catalogue). Tokens per image not stated (M: a few hundred to ~1k, so about $0.0002-0.0005/image). Dimensions not stated. |
| cohere/embed-v4 | 128,000 | 0.12 | no image price listed in catalogue | Catalogue shows text price only for images; verify before use. |
| mongodb/voyage-multimodal-3.5 | 32,000 | 0.12 | no image price in catalogue | Direct Voyage bills images by pixels (see 2). |
| perplexity/pplx-embed-v2-context-0.6b / 9b | 32,000 | 0.02 / 0.12 | $0.40 / $0.42 per M image tokens | "retrieval over text, images, visual documents" (V description). |
| nvidia/nemotron-3.5-embed-1b:free / 8b:free | 32,768 | free | free | Aimed at multilingual document-page retrieval (tables, charts, infographics) (V description). Free tier: rate limits and prompt logging are likely (M); treat inputs as non-private. |

Text-only (for brand text/notes search, if ever needed): qwen/qwen3-embedding-8b $0.01/M, openai/text-embedding-3-small $0.02/M, baai/bge-m3 $0.01/M, etc. (V). Unnecessary for v1: the critic already reads text.

Caveats (V/M): dimensions are not listed for most multimodal entries in the catalogue (null); the first call will reveal them. **Not verified:** per-provider retention for each routed model; use `data_collection: deny` and prefer Gemini paid tier (Google: paid-tier data not used to improve products; free tier may be, V).
CLIP/SigLIP/DINOv2 are **not** offered as OpenRouter embedding models (V: none in the 42). No Marqo or fashion-specific embedder is hosted anywhere in this list.

### 1.2 Together AI
V (together.ai/pricing): Serverless Embeddings tab shows "No matching models"; dedicated GPUs listed are HGX H100 $5.49/h, H200 $5.99/h, B200 $9.29/h and up; no small GPUs, no per-minute prices on the page. V (docs, embeddings overview): all listed embedding models are removed or scheduled for removal; the e5-large-instruct goes 2026-09-14 with no replacement. Dedicated-endpoint catalogue could not be read (empty table; needs their CLI). **Verdict: skip.** An H100 dedicated endpoint for a few cents of work is the wrong tool.

## 2. Other hosted multimodal embedding APIs (each needs an owner-created account; none created)

| API | Image embedding model | Price | Licence / terms | Retention / training |
|---|---|---|---|---|
| **Google Gemini API** (AI Studio key) | gemini-embedding-2 | Paid: $0.20/M text, $0.45/M image tokens = **$0.00012/image** (V). Free tier: free, rate-limited. | Hosted service terms. | **Free tier may be used to improve Google products; paid tier is not (V).** Use paid tier for owner references. |
| **Voyage AI** | voyage-multimodal-3.5 | $0.12/M text; **$0.60 per billion pixels** for images; image min 50k px, max charged 2M px, i.e. $0.00003-$0.0012 each; **first 200M text tokens and 150B pixels free per account (V)**. 150B px = 150k+ images at 1 MP, so our whole use is free. | Hosted terms. | Not read. |
| **Cohere** | embed-v4 / embed-5 | Price not on cohere.com/pricing page (V: absent); OpenRouter shows $0.08-0.12/M text, $0.40/M image tokens. | **Trial keys are "not permitted to be used for production or commercial purposes" (V)**. Production key needs an application. | Not stated on page (V). |
| **Jina AI** | jina-clip-v2 (0.9B; 1024-d MRL to 64; EVA02-L image tower, V), jina-embeddings-v4 (3.8B), v5-omni-small (1024-d) / nano (768-d) (V) | Per-token price not stated on the page read (V); free key with undisclosed free tokens, 100 RPM. v4 "free via API, throttled, not for production" (V). | **jina-clip-v2 weights are CC BY-NC 4.0** (V); commercial use = their hosted API or cloud marketplaces (V). v4: Qwen Research Licence, non-commercial (V). | "We never use your API requests, inputs, or outputs to train" models (V); retention period not stated. |
| **Replicate / fal / HF Inference Endpoints** | no embedding models listed on fal pricing or on Replicate (V: pages empty/absent); community CLIP wrappers may exist on Replicate (unverified) | See section 3 (these are GPU-time products) | Community model licences vary | Not read |
| **Hugging Face hosted** | **Marqo-FashionSigLIP: "not deployed by any Inference Provider" (V)** | n/a | Apache-2.0 (V) | n/a |

Licence note on outputs: embedding vectors are derived data held locally; hosted-API terms for vectors are not a distribution risk, but record the model id and licence in `knowledge/research/resource-registry.md` before adoption (M).

**Privacy design rule (M):** owner reference images may be third-party copyrighted brand imagery. Sending to a paid-tier API under a no-training policy is low risk for a private research cache, but record which provider saw which reference, and never send unreleased customer data (none exists yet).

## 3. On-demand GPU: costs and trade-offs (V where noted)

| Provider | Small GPU price (per second) | Billing / cold start (V) |
|---|---|---|
| **Modal** (modal.com/pricing) | T4 $0.000150; L4 $0.000206; A10 $0.000275; L40S $0.000553; A100-40 $0.000608; A100-80 $0.000747; H100 $0.001192. CPU $0.0000131/core-s, RAM $0.00000222/GiB-s. | Per second. Cold start (load) is billed. Containers idle 60 s by default and idle is billed; scale-to-zero charges nothing. **Free credit: Starter $30/month** (V). No separate minimum other than 0.125 core / 128 MiB. |
| **RunPod serverless** (runpod.io/pricing, docs) | Hourly shown: 16 GB (A4000/A4500/RTX 4000) $0.58/h = $0.000161/s; 24 GB (L4, A5000, 3090) $0.75/h = $0.000208/s; 24 GB 4090 $1.34/h; 48 GB A6000/A40 $1.22/h; A100 $2.99/h; H100 $5.89/h. Page did not distinguish flex vs active; flex normally carries a higher rate than active-worker discount (M), so confirm in the console. | Per second, rounded up; **no minimum charge stated**. Billed from worker start until it picks up a job **including model load into GPU memory**; image pull and cached-model loading typically happen before billing; an in-handler model download is billed. Idle timeout default 5 s. FlashBoot exists, no detail. Default account spend limit $80/h. Storage: container disk ~$0.10/GB-month, network volume $0.07/GB-month. |
| **Replicate** | T4 $0.000225; L40S $0.000975; A100-80 $0.0014; H100 $0.001525 | Private/custom models: billed for all time instances are online, incl. setup and idle. Public models: only request time. |
| **fal** | H100 $0.00125/s list ($0.000692 "as low as"); RTX PRO 6000 $0.001111/s; no T4/L4 | Per second incl. keep_alive idle; scheduling and image pull not billed. Overkill for embeddings. |
| **HF Inference Endpoints** | T4 $0.50/h; L4 $0.70-0.80/h; A10G $1.00/h (AWS); A100 $2.50/h | Computed **per minute**; billed while initialising and running. Scale-to-zero is mentioned, billing not detailed; paused endpoints free of quota. Per-minute rounding is the least suitable for short jobs. |
| **Together dedicated** | H100 $5.49/h upward | Not suitable (section 1.2). |

### 3.1 Job costing (all estimates M unless stated; throughput numbers unmeasured)
Assumptions: ViT-B/16 class model (Marqo-FashionSigLIP 0.2B, SigLIP2-base 0.4B, DINOv2-base 86.6M; sizes V) on an L4/T4 with batch 64 does roughly 30-100 images/s (M); loading weights from a network volume or baked-in image ~10-40 s; each image preprocessed from JPEG on CPU.
- **Initial library ~5,000 images**, one model: 5,000/50 ≈ 100 s compute + ~30 s load + 60 s idle ≈ 190 GPU-s x $0.000206 ≈ **$0.04**. All three models in one job: **~$0.10**. Upload bandwidth and engineering are the real cost.
- **Per edition ~50 images, three models:** cold start dominates: ~60 s load + 60 s idle (Modal default) ≈ 120 s x $0.000206 ≈ **$0.025**; or skip the extra by batching all edition work in one call. Under Modal's free $30/month credit this is **$0**.
- **Same work through APIs:** Gemini-embedding-2: 5,000 x $0.00012 = **$0.60**; 50 = **$0.006**. Titan image: $0.30 / $0.003. Voyage direct: free tier covers it. Cohere embed-5: about $1-2.5 / $0.01-0.02 (M).
- **Comparison:** serverless GPU is cheaper per image by 3-10x on the one-off bulk job but costs more per small edition-sized batch (cold start) and adds an account, a container, secrets handling and a deployment surface that the owner has not authorised. Absolute difference: under a dollar either way. **At our scale, pure API wins on simplicity and total cost; GPU wins only if we need a model no API serves** (Marqo-FashionSigLIP, DINOv2).
- Only free-tier traps: none for compute; do not leave Replicate/HF endpoints "always on" (M: $0.50-1/h = $360-720/month).

## 4. Caching design (plain files, never recompute)
Embedding is deterministic per (bytes, model, version); treat vectors like build artefacts.
- **Key:** `sha256(image_bytes)` + `model_id` + `model_version` + `preprocess_tag` (e.g. `dim=768`, `resize=...`, provider/date for API models since vendors may silently change weights; record the response `model` field and the ISO date).
- **Layout** (`knowledge/embeddings/`, gitignored if bulky):
  - `index.jsonl`: one line per vector `{sha, model, version, dim, row, added, source_path, source_kind, tags}` where `source_kind` in `owner_ref | past_edition | canon | candidate`.
  - `vectors/<model>__<version>.npy`: float16/float32 matrix, append via rewrite-on-batch (a few thousand x 768 x 4 B ≈ 12 MB per model: trivial). Normalise to unit length on write.
  - Optional `meta/<sha>.json` for the verbatim API response id (no secrets).
- **API discipline:** `embed(images) -> vectors` looks up shas first, sends only missing ones, calls through `wonder/llm.py` so the spend cap and ledger record cost (estimated per image, e.g. $0.00012), writes the cache, returns. Never delete entries; a new model version is a new key. Mixed models are never compared: a query uses exactly one `(model, version)`.
- **Images, not names:** hash after canonicalising (decode, strip EXIF, re-encode to PNG/JPEG at a fixed size) so renames or metadata changes do not miss the cache; store the canonicalisation tag.
- **Hygiene:** add a test that the same bytes never call the provider twice and that a changed version does.

## 5. Minimal retrieval (pure numpy, no vector DB)
- Load `vectors/<model>.npy` (N x d, unit norm) into memory. `scores = M @ q` gives cosine. `np.argpartition(-scores, k)[:k]` then sort. N of a few thousand: well under 10 ms.
- Filters first, then cosine: restrict by `source_kind`, polarity, garment category (the positives are cap-heavy, so retrieve within category: creative-ai-and-judgment.md section 3).
- Functions: `nearest(q, k, where)`, `novelty(candidate) = 1 - max cosine to past editions + canon`, `batch_spread(set) = mean pairwise distance` and the closest pair, `nearest_labelled(candidate) -> 2 positive + 2 negative owner images` for the critic prompt.
- If using a joint text-image model, text queries ("a pocket that is a window") also work against the same index; test before trusting.
- Near-duplicate and "same composition" checks need no model: use perceptual hashes (dHash/pHash with Pillow + numpy; deterministic, free, local). This substitutes for DINOv2's main job.

## 6. Recommendation
**What embeddings are for:** retrieval of owner positives/negatives for the critic's prompt; novelty vs past editions as a note ("closest existing image: X"); batch diversity; clustering the reference library. **Not for:** accept/reject, ranking two good designs, standing in for taste, measuring quality, or auto-selecting. Novelty "informs judgment; it never auto-rejects" (CLAUDE.md). A linear probe stays advisory with CV by category.

**Cheapest path (recommended, "Option A"):**
1. Add `embed_images()` to `wonder/llm.py` calling OpenRouter `/embeddings` with `google/gemini-embedding-2` (paid, `data_collection: deny`), 768-d truncation (renormalised) to keep files small; cache as in section 4. Fall back/compare with `nvidia/nemotron-3.5-embed-1b:free` (zero cost) only for a sanity comparison.
2. **Spike first (about 40 images, about $0.005):** embed the owner reference set, then check that nearest neighbours of each labelled image look sensible by eye (owner reviews, not Claude Code), and that near-duplicate pairs rank first. Cohere/Voyage only if Gemini neighbours are poor.
3. Then embed the whole library.

**Expected cost:** initial reference library ~5,000 images: **~$0.60** (Gemini), about $0.30 (Titan, lower quality), $0 within Voyage's free allowance. Per edition ~50-200 images: **$0.006-$0.025**. All negligible beside inference spend (Stage 1 was $3.33).

**What authorisation each option needs:**
| Option | Needs from owner |
|---|---|
| A. OpenRouter embeddings (Gemini/Cohere/Perplexity/Titan) | A WONDER_STAGE for "embedding spike" and a small cap (suggest $0.50 for the spike, $2.00 for the library) in `.env`; the existing OpenRouter key suffices; no new account. Confirm the key has no restriction on `/embeddings` (M). |
| B. Direct Gemini or Voyage key | Owner creates an account and key (I will not), adds it to `.env`; Voyage free allowance means no payment up front but card details are likely required (M). |
| C. Modal/RunPod serverless GPU | Owner creates the account and a spend limit, authorises a stage and cap (suggest $2), approves running code remotely and sending images to that provider. Warm-up and image-baking work for me to write (Dockerfile or Modal stub), but nothing is deployed without approval. |
| D. Together dedicated / HF endpoints | Not recommended (no embedding models / per-minute billing / always-on risk). |
| E. Local CPU Torch | Owner has declined. |

**When to escalate from A to C:** only if the spike shows hosted embeddings group by garment type or background rather than visible style (a known risk of general-purpose models), AND the owner wants Marqo-FashionSigLIP/DINOv2 specifically. Then run one batch job (~$0.10) and cache the vectors; the Mac never holds weights.

## 7. Open items / not verified
- Per-image token counts for Cohere embed-5 and Perplexity (price unknown until the first usage record); image limits on OpenRouter.
- OpenRouter's per-provider retention for each embedding model; Cohere's and Voyage's data-retention terms.
- Voyage image price via OpenRouter (catalogue shows only the text price).
- GPU throughput for ViT-B on L4/T4 and actual cold-start seconds (benchmark once; do not trust the estimates).
- RunPod flex vs active per-second rates (page shows hourly list only).
- Nemotron embed licence/terms for the free tier (not read).

## Sources (V)
openrouter.ai/api/v1/embeddings/models (public catalogue); openrouter.ai/docs/api-reference/embeddings; ai.google.dev (Gemini pricing and embeddings docs via aistudio.google.com/docs/pricing, /docs/embeddings); docs.voyageai.com/docs/pricing; jina.ai/embeddings; huggingface.co/jinaai/jina-clip-v2; huggingface.co/Marqo/marqo-fashionSigLIP; cohere.com/pricing; together.ai/pricing; docs.together.ai (embeddings overview, dedicated models); runpod.io/pricing; docs.runpod.io/serverless/pricing; modal.com/pricing; replicate.com/pricing; fal.ai/pricing; huggingface.co/docs/inference-endpoints/pricing.

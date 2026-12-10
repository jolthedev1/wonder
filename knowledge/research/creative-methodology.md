# Creative methodology for Wonder's pipeline (research, 2026-12-10)

Evidence tags: **V** = read on the primary page this session; **S** = from a search snippet/abstract only; **M** = memory / professional folklore, unverified. "Flag" = speculative for our use. Costs are my own estimates (M).

Problem restated: our agents are reasoning LLMs that (a) converge on one register, and (b) when pushed away from it, produce "contrived" mash-ups. The owner wants a *familiar premise + ONE extraordinary transformation* with depth for 8-16 pieces. The fixes below are mostly pipeline *structure* (what we ask, from whom, in what order), not "better prompting adjectives".

---

## 1. Why LLM ideation homogenises, and what measurably helps

### 1.1 The cause
- Post-training (RLHF/preference tuning) narrows output. Verbalized Sampling paper: mode collapse is driven by **typicality bias in preference data**; annotators prefer familiar text, so aligned models sit on the modal answer. (V arXiv 2510.01171, ICML 2026)
- **Artificial Hivemind** (NeurIPS 2025 D&B oral, arXiv 2510.22954): repetition *within* a model and strong similarity *across* different models on open-ended prompts; the cross-model part is the more serious. LLM judges and reward models are poorly calibrated on outputs where humans disagree. (V abstract; the 26K-query/31,250-annotation figures are S.) **Implication: "use three different model families" is necessary but not sufficient; same prompt in -> similar answer out. Diversity must be injected through inputs.**
- Humans + LLM collectively: ChatGPT-assisted brainstorms were narrower (Nature Human Behaviour 2025, Wharton; ~94% overlap in one toy example) (S); Doshi & Hauser, Science Advances 2024: AI-assisted stories were individually rated more creative but more similar to each other (S/V title+abstract).
- Scaling the *number* of ideas does not fix it alone: Si, Yang & Hashimoto (ICLR 2025, arXiv 2409.04109) found LLM ideas rated more novel than expert ideas by blind experts but with **duplication/diversity collapse when overgenerating**, and LLM self-evaluation unreliable. (S)
- Same pattern in a 2026 product-ideas study (arXiv 2607.27553): per-idea LLM quality is high (7x likelier to be top-10%), but set-level diversity is lower than humans; **pooling across vendors, CoT, heterogeneous personas/constraints, and more samples** raised diversity "almost to human level". (S, abstract fetched)

### 1.2 What measurably helps (ranked by evidence for OUR use)

| Technique | Evidence | Fit for Wonder |
|---|---|---|
| **Verbalized Sampling** (ask for k responses *with probabilities*, sample the tails, e.g. each p<0.10) | Creative-writing diversity 1.6-2.1x vs direct prompting; gains larger for stronger models; training-free; accuracy/safety not hurt. Authors' own results, no independent replication seen (V abstract). Apache-2.0 code `CHATS-lab/verbalized-sampling` (V). | HIGH. Cheap, one-line change. Use for the *premise lists*, not for final prose. |
| **Persona / territory seeding + CoT** | Deng, Brucks & Toubia 2026 (arXiv 2602.20408): ordinary-person personas fix "knowledge partitioning", CoT fixes "fixation"; **combined gave highest diversity, beating humans** (V abstract, no numbers). Sets of varied personas beat one persona; sequential persona-update beat parallel in a design-science study (S). | HIGH. But use *domain-expert / enthusiast* personas (a golf-course greenkeeper, a sleeve designer, a regatta timekeeper), not "creative genius". |
| **Multi-model pooling** | Heterogeneous models rescue diversity in multi-agent idea generation vs homogeneous (arXiv 2604.18005, S); pooling vendors listed among effective fixes (2607.27553, V abstract). | MEDIUM-HIGH. Already doing it; keep it, but it is the weakest lever alone (Hivemind). |
| **Goal-directed retrieval / grounding** | Nova (arXiv 2410.14255): planned retrieval gave ~3.4x unique novel ideas (S). Survey 2511.07448 warns that *better retrieval can reduce diversity* by overfitting to retrieved text, and graph/relational retrieval beat nearest-neighbour (S). | HIGH for detail/world-depth; use *random* retrieval for seeding and *targeted* retrieval for bible detail. Don't let one retrieved page dominate. |
| **Quality-Diversity search** (QDAIF, arXiv 2310.13032, builds on OpenELM): archive of niches along LM-judged axes, keep the best per niche | More coverage of the space with high-quality samples than non-QD controls in most domains; AI/human agreement "reasonable" (S). | MEDIUM. Steal the *idea* (bins + best-per-bin) in 30 lines of plain Python; don't adopt the library. |
| **Associative / random-stimulus prompting** | GPT-4 prompted to link unrelated concepts: originality up (arXiv 2405.06715, V abstract, no numbers). **But** 2026 study (arXiv 2603.19087, V): random sources gave LLMs **no overall boost**; helped only when the source was *distant*, and only for top models, which transferred *structure/function* rather than surface features. Humans benefit broadly. | LOW-MEDIUM and DANGEROUS for us: bisociation is exactly how "contrived surrealism" is made. Use only as a *transformation-element* generator against a fixed familiar anchor (see 3.1), never as "mash two topics". |
| **Temperature** | Peeperkorn et al. ICCC'24 (arXiv 2405.00492): temperature weakly correlated with novelty, moderately with incoherence, **no relation to cohesion or typicality** (V via search page). | Do NOT rely on high temperature. Use structured divergence instead. Moderate temp (0.8-1.0) is fine for VS. |
| **Named creativity methods (SCAMPER, TRIZ, C-K)** | IDEAFix (ICML 2026 slides, S): simple "think outside the box" style prompts beat heavy SCAMPER/TRIZ/C-K at boosting novelty. Prompt choice explains ~36% of originality variance vs ~41% for model (arXiv 2601.21339, S). | LOW. Treat as *prompt variety*, not as a quality lever. A short list of transformation axes (3.1) is the useful residue. |
| **Synectics, lateral thinking, Oblique Strategies** | No head-to-head LLM evidence found (searched). Oblique card text may still be under copyright (120+ contributors; repo licences unverified) (S). | Flag speculative. Write our own 20-30 "provocations" instead of importing cards. |
| **LLM critic as the only filter** | Judges show weak/inconsistent agreement with human creativity rankings, position and self-preference bias (arXiv 2509.09702, 2508.05470, S). | Critics are for *rejection of failures and comprehension tests*, not for "which is most creative". Pairwise, different family, blind to premise. Matches our lessons.md. |

### 1.3 Convergent vs divergent (Guilford) applied
Divergent = generate wide *with structure injected by us* (territories, personas, VS). Convergent = a **different** model/role applies *explicit tests* (legibility, depth, desirability) rather than "rate creativity 1-10". LLMs are better at testing a stated property than at taste. The owner is the taste signal; encode his stated tests as the filters.

---

## 2. Professional practice worth encoding

### 2.1 Conceptual blending (Fauconnier & Turner) — use it as a *checker*, not a generator
Four-space model: two input spaces, a generic space, a blend with **emergent structure** produced through compression of "vital relations" (time, space, cause-effect, identity, change). (S, secondary sources.) Practical reading for us:
- Good blends have **one input as the frame (familiar), the other contributing a few elements** that *change the frame's physics/cast* — the frame's rules still run. Penguins on a golf course: golf is the frame (rules, roles, rituals, equipment all still apply); Antarctica/penguins change cast and setting; **emergent consequences** follow (ice hazards, penguin caddies, huddle galleries). 
- Bad blends ("cloud + rodeo", "lighthouse + yacht race") give two frames with no governing rules and nothing emerges; they need a caption.
- **Test: "emergence test"**: can a model list 6+ consequences/details that appear in *neither* input alone but follow logically from the blend? If it can't, it's a pun, not a world. (Flag: my operationalisation; the theory is established, the test is mine.)

### 2.2 High-concept pitching
- A high concept is premise-driven, hook-first, broadly appealing; commonly *a familiar situation with one contradicting/ironic twist*; loglines run 1-3 sentences. (S: StudioBinder, MasterClass, No Film School, Save the Cat.) "X meets Y" is a pitching shorthand, **not** the definition (S: StudioBinder). Save the Cat's irony principle: the hook should make the listener "see" the whole movie from a single line (M).
- **One-sentence premise test**: "a stranger hears one sentence and can picture the main image and tell you who/where/what-is-happening". We encode this as the Stranger Test (below).

### 2.3 How magazine features are commissioned (our "editor" role)
- Editors reject *topics* without an *angle*; want a provisional headline + 2 paragraphs, planned case studies/interviews and **how it will be photographed**; the pitch must let the editor defend it internally; check what the outlet has already run. (S: MasterClass, The Open Notebook, Press Gazette, Poynter-type guides; weakly sourced, no authoritative editor interviews found.)
- Translate: edition proposal = headline + standfirst (1-2 sentences) + "what we will see" list (photographed set-pieces) + "what's new vs our back catalogue" + the editor's defense line.
- Wes Anderson / production-design practice: production design is the foundation, built by *accumulating specific detail* ("put more in"), started from a reference-film list, with scale tricks (miniatures) (S: Backstage, Dazed). Use: the bible is a *production designer's* document (props, signage conventions, uniforms, materials), not a plot synopsis.

### 2.4 Depth tests (can it carry N distinct pieces?)
M (professional folklore; no paper), but cheap: from the premise alone, a model must list 12 pieces that differ on *at least three of*: scale (wide/medium/macro), subject type (place/person/animal/object/ritual), time (dawn/match/after), mood (funny/beautiful/tender), and *garment-worthy graphic* vs *photographic only*. Then an embedding pass checks pairwise similarity of the 12 descriptions; a high-similarity cluster = one idea repeated. This is our automated "depth" gate and costs cents.

---

## 3. World-building for visual storytelling

### 3.1 The edition generator structure (Familiar anchor + one transformation)
An edition = `ANCHOR` (universally understood activity/place/institution/trade/holiday/hobby) + exactly ONE `TRANSFORM` applied to one variable of the anchor:
- **Who** (cast replaced: penguins, astronauts, a retired lighthouse crew)
- **Where** (setting moved: golf in Antarctica, tennis floating)
- **Scale** (miniature/giant)
- **When** (era or season shifted)
- **Physics/rule** (gravity, weather, material changed)
- **Treatment** (the event is real but presented in an unexpected genre/format) — flag; weaker.
Rules: (1) one transform only; (2) the anchor's rules/roles/equipment keep operating; (3) *legible from a single image without a caption*; (4) the transform must create **new things to look at** (emergence).
Owner-confirmed examples map cleanly: Antarctic Open = anchor golf tournament, transform where+who; astronaut mowing the lawn = anchor suburban lawn care, transform who/where; polar bear in deckchair = anchor seaside holiday, transform who.
This is a *principle, not a formula* (brand.md): to preserve range, the anchor pool must span sport, trade, ceremony, domestic routine, transport, food, school, work, and also include **non-comic registers** (beauty, tenderness, grandeur). Never require an animal or a joke.

### 3.2 The world bible (production-designer's document; ~2-3 pages of structured text)
Sections: premise sentence; stranger-test image description; *the rules* of the anchor (real ones, from research, 4.x) and what the transform changes; **cast** (roles, species/types, 6-8 distinct characters with a visual signature each); **places** (6-8 locations in the world, with a landmark each); **rituals/events** (the calendar of the thing: opening, practice, prize-giving, off-day); **objects/equipment** (20+, with real-world vocabulary; which ones are *garment/graphic-worthy*); **textures & materials**; **signage & ephemera** (scoreboards, tickets, trophies, flags — typeset by code); **palette options** (2-3, not a mandate); **tone register** for the edition (e.g. sunlit-comic / tender / epic); **what is NOT in this world** (to prevent drift, not to ban things brand-wide).
Mood boards: for a text pipeline, a mood board = 6-10 *retrieved real references* (open-licence photos/paintings/graphics of the real anchor) captioned with what to take (light, composition, uniform) and what not to take. Use for the art director, not for image-model conditioning unless licence allows (see `model-terms.md`).

### 3.3 Shot list for 12-16 pieces
Fixed *variety dimensions* assigned by code (not left to the model): scale (wide/medium/macro) x subject type (place/portrait/group/animal-or-object/still life/action/architecture/ritual) x emotional beat (funny/beautiful/surprising/tender) x format (hero/poster/vintage illustration/product/Barrier). The model fills each cell with a specific, named moment; the critic checks no two cells are the same picture. Each cell also carries "garment potential: yes/no + which graphic type (insignia, typographic crest, scene print, pattern, label)". Products designed *from the world's objects/ephemera*, not by shrinking the hero (matches lessons.md).

---

## 4. Research grounding with real sources

Why: authentic specific vocabulary is what turns "penguins + golf" into a believable world (the caddie's yardage book, local rules, the "ready golf" etiquette), and it is the one place LLMs reliably lack *specific* detail. Caution from the survey (S): over-reliance on one retrieved text narrows output; so (a) seed from *random* sources, (b) ground bible details from *targeted* sources, (c) combine 2-3 documents.
- **Wikipedia** (articles, "List of ..." and Category pages; text is CC BY-SA — M, so attribute/don't reproduce wholesale; use as vocabulary and rules, not copy). Best use: `List of sports`, `Outline of ...`, `Glossary of ... terms` pages (glossaries exist for golf, sailing, cricket, baking, railway, etc.), `Category:Traditional festivals`, `List of occupations`.
- **Wikidata/Wikimedia Commons** (structured lists; Commons images have mixed licences, must check per file) (M).
- **The Met Open Access**: CC0, REST/JSON API, ~490K public-domain images listed on its current page (S). Useful as *non-photographic visual reference* (heraldry, trade tools, uniforms, lettering, textile patterns) for illustration/typography direction. Smithsonian Open Access and Library of Congress / Internet Archive similarly open (M, not verified here). Reference use by agents is fine; **copying a specific artwork into production is not** (brand.md: never copy).
- **Trade/hobby/sport vocabularies**: rulebooks (R&A / USGA local rules, FIA flags, yacht racing flags), glossaries, hobbyist forums (M). A "vocabulary pack" = 40-80 real terms, 10 real equipment items, 8 real roles, 6 real rituals, 5 typical failure/comic moments *from the real anchor*; model must use at least N in the bible.
- Process control: code fetches, a cheap model compresses to a vocabulary pack (JSON), and the pack is **cached under `knowledge/research/` or `editions/<id>/research/`**; record URLs. No account creation; read-only public pages.

---

## 5. Open-source and reusable material (licences)

| Resource | What to learn | Licence |
|---|---|---|
| `CHATS-lab/verbalized-sampling` (Python package + prompt templates; template: "Generate 5 responses ... each in a <response> tag ... probability below 0.10") | Prompt wording for tail sampling; `verbalize(query, k, tau, temperature)` | Apache-2.0 (V). Copy the *prompt idea*; we don't need the package (llm.py is our single gateway). |
| OpenELM (CarperAI) used by QDAIF | LM-driven evolutionary/MAP-Elites loop | Not verified here (M: MIT). Read for the algorithm only. |
| Infinity-Chat dataset (Artificial Hivemind) | Taxonomy of open-ended queries; evidence for cross-model similarity | Not verified. Cite only. |
| Oblique Strategies community repos (`tweedge/`, `tomvalorsa/`, `ptigas/`) | Idea of provocation decks | Card text provenance/licence unclear (S): write our own provocations. |
| Met Open Access API | CC0 reference imagery/metadata | CC0 (S). |
| Peeperkorn et al. temperature paper; Deng et al. persona paper; Meincke/Mollick/Terwiesch "Prompting Diverse Ideas" (SSRN 4708466: CoT gave highest diversity, close to human groups) | Prompt/protocol design | Papers; cite, don't copy. |
I did not find a trustworthy open-source "editorial world-building" agent prompt set worth adopting; most public prompts are single-shot "worldbuilding templates" (M). Our own bible schema (3.2) is better matched to the owner's tests.

---

## 6. Recommended process (plain Python, specialised calls)

General rules: every call through `wonder/llm.py`; the code (not a model) draws seeds and assigns variety cells; ideation calls are **VS-style (k items + probabilities)** and **low reasoning effort**; each decision is made by a model **of a different family from the one that produced the candidates**; no numeric creativity scores; Claude Code writes role files and tools but never the creative content.

### Step 0 — Seed deck (code, free, once; extend over time)
- Role: none (deterministic). Inputs: curated lists in `knowledge/seeds/`: ~150 **anchors** across ~12 domains (sport, trade, ceremony, domestic routine, transport, food service, school/work, public infrastructure, performance, craft, nature-adjacent, travel) plus ~30 **transform axes** (3.1) plus ~20 **registers** (comic, tender, grand, quiet-wonder, festive, adventurous) and ~40 **enthusiast personas**. Source anchors partly from Wikipedia lists (4). Outputs: `seed_deck.json`.
- Diversity: code samples **without replacement** across editions (log used anchors/domains/registers in `editions/`), so successive editions differ by construction. Sampling is the cheapest antihomogeneity device available (evidence: inputs, not temperature, drive diversity: 1.2, Peeperkorn).
- NOT: let a model "think of anchors" from nothing (that is where mode collapse lives).

### Step 1 — Territory draw (code)
Draw 9 seed tuples = (anchor, transform axis, register, persona). Rule: 3 distinct domains per family of tuples; at least 2 tuples with **non-comic** registers; at most 2 involving animals. (Constraint is on the draw, not a brand ban: keeps the *batch* balanced.) Optionally let the model reject a tuple only if its anchor is not universally understood.

### Step 2 — Premise generation (3 cheap model families, VS, parallel)
- Role: *Commissioning Editor* persona-voiced by the drawn persona. Input: tuple + 3-5 real facts about the anchor (from a quick vocabulary pack, step 3 lite) + brand.md essence + owner_taste "what attracted" list (words only; images only at later stage) + 3 *negative* patterns ("two unrelated things", "needs a caption", "one hero image").
- Prompt: "Give 8 distinct premises with probability each, from the tails (p<0.10). Each: one sentence a stranger understands; the single image they would see; the ONE transformation; 6 things that emerge that were in neither input." (VS + emergence test + CoT, 1.2.)
- Output: ~9 tuples x 3 families x 8 = ~215 premise lines (text only).
- Cost: ~$0.05-0.10 total with economy models (M estimate; prior Stage 2 seeds were $0.11 for 24).
- Diversity: families receive **different** tuples first (avoids Hivemind on identical input), then optionally one family gets another's tuple for cross-pollination. Reasoning effort low; temp 0.8-1.0.
- NOT: ask "give me 10 creative ideas" with the whole brand context and no tuple; NOT "random unrelated word + premise" (bisociation drift).

### Step 3 — Free gates + clustering (code + embeddings)
- Embed premises; cluster; keep top ~3 per cluster by the *Step 4* verdict; report **register, domain, animal/sport/water share** of the surviving set (informational, "anti-homogeneity dashboard"). Novelty vs `knowledge/` prior editions and vs a small bank of famous high-concepts we want to avoid (embedding distance informs, never auto-rejects, per CLAUDE.md).
- Deterministic filters: no premise containing "meets", "but made of", or two nouns from different domains without a shared frame? (Flag: crude; keep as a *warning* only.)

### Step 4 — Editor triage (different family from producers; text-only; cheap)
- Role: *Features Editor* (critic). Input: premises WITHOUT their rationale (only the one-sentence premise and image description). Tasks, in order, each answered in prose: (a) **Stranger Test**: restate what is happening in the image and what is the familiar anchor; flag if it requires a caption; (b) **Frame test**: what rules of the anchor still operate; (c) **Emergence test**: list 6 consequences (compare to generator's list); (d) **Depth test**: list 12 distinct pieces (per 2.4) and mark repeats; (e) **Desirability**: would a founder and his father wear something from this; (f) verdict: *develop / hold / reject*, may reject all.
- Code then compares the editor's restated premise to the original (embedding similarity of what the editor understood vs what we meant = comprehension score as signal; low similarity means the idea is not legible).
- Output: shortlist of 3-4 premises. Cost ~$0.05-0.08 (M).
- Selection: **pairwise** comparison for the final 3-4 (prose reason), same editor family, position-swapped (positional/self-preference biases, 1.2 table). Different-family second opinion only on the final 3.
- NOT: numeric scores; showing the generator's rationale; letting the producer-family model judge its own output.

### Step 5 — Research pack (code + cheap model; for the 3 survivors)
Fetch (public pages only) Wikipedia article + glossary/list pages for the anchor, 1-2 rulebook or trade pages if available, and 5-10 Met Open Access / Commons references for visual vocabulary (4). A cheap model compresses to the *vocabulary pack* JSON with URLs. Check: at least N terms used later (a coverage check in code).
- NOT: retrieval of "similar edition ideas" or other brands' campaigns (copycatting + narrows diversity).

### Step 6 — World bible and shot list (strong model; 3 worlds in parallel)
- Role: *Production Designer/Editor in Chief*. Input: premise, tuple, vocabulary pack, bible schema (3.2), shot-grid cells assigned by code (3.3), owner reference images (positive+negative). Output: world bible + 12-16 named pieces (each a specific moment, not a category), garment potential and a candidate list of 4-6 distinct products.
- Cost: highest text stage; ~$0.10-0.25 for 3 worlds on a strong model (M).
- Anti-homogeneity: second *pass by another family* as "adversarial continuity editor": lists pieces that are basically duplicates and details that feel generic ("could be any world"); the first model revises. One round only.

### Step 7 — Convergence: choose 1 (or 2) editions
- Role: Features Editor (Gemini-family or whichever differs from the bible writer). Pairwise read of the 3 bibles + shot lists: "Which world could fill an exceptional magazine feature and apparel line? Which would a stranger read quickly? Which is repetitive? You may conclude none." Output: prose verdict. If none: **record in `lessons.md`, change seed draw, rerun Steps 1-6 (new territories), do not rescue** (CLAUDE.md).
- The owner decides on the final shortlist; his reasons feed `taste/`.

### Step 8 — Hand-off to existing visual funnel
Blind-read of hero image by a cheap vision model *before* the premise is shown (already in the lessons-driven funnel). Compare to the stated stranger-test description via embeddings. Generation prompts built from the bible by the art-director role. Wordmark/numbers/lettering by code.

### Calibration and monitoring (cheap, run every edition)
- Log per edition: seed tuple, generating family, VS probability, cluster id, editor verdict, owner outcome. Over time this is the only real evidence about which seeds yield owner-approved worlds (we have none yet beyond three examples).
- Track a *diversity score of the finalists* (mean pairwise embedding distance of premises across editions); alert if the mean falls.
- Use the owner's examples (Antarctic Open etc.) as **golden positives in the editor's tests** (the test must pass them) and the Stage 2 failures (Cloud Herding, Regatta of Lighthouses, Octopus Tailor) as **golden negatives** (the test must flag them). This is a regression test for the editor role; it costs pennies. (Flag: my suggestion, evidence-agnostic but standard practice.)

### What NOT to do (summary)
1. Don't use high temperature, "be more creative", or "surprising" as the lever (1.2: temperature ~ incoherence, not originality).
2. Don't use free bisociation of unrelated concepts; it is the generator of contrived surrealism and LLMs don't gain from random sources unless very distant, where the result is incoherence for our purposes.
3. Don't let any critic see the premise before the image/description test, rate on a 1-10 scale, or be the same family as the producer.
4. Don't load one retrieved page into every call (retrieval can narrow diversity).
5. Don't generate many images before Step 7; judge in text first (Stage 2 economics: critics 41%).
6. Don't import "Oblique Strategies"-style or SCAMPER lists as magic; write our own short provocations only if testing shows value.
7. Don't encode brand-wide bans (animals, humour, colour) to prevent repetition; cap them at the *batch* level via the seed draw.

---

## Open uncertainties
- VS gains on *multi-field structured outputs* (premise + image + emergence list) are unverified; test with a 10-sample A/B on premise distinctness (embedding diversity) before relying on it.
- The emergence and depth tests are my operationalisations (not published methods); validate on the golden positives/negatives above.
- Several 2026 arXiv items (2602.20408, 2603.19087, 2604.18005, 2607.27553, 2609.30492) were read only via abstract or snippet; confirm effect sizes before quoting externally.
- Wikipedia/Commons per-item licences were not verified; the research pack must record URL + licence per reference.

## Sources (primary pages read: V)
- Verbalized Sampling: https://arxiv.org/abs/2510.01171 ; repo https://github.com/CHATS-lab/verbalized-sampling (Apache-2.0)
- Artificial Hivemind: https://arxiv.org/abs/2510.22954
- Persona + CoT: https://arxiv.org/abs/2602.20408 ; Cross-domain mapping: https://arxiv.org/abs/2603.19087 ; Associative thinking: https://arxiv.org/abs/2405.06715 ; LLM product ideas and diversity: https://arxiv.org/pdf/2607.27553
- Others (S): Peeperkorn temperature 2405.00492; Doshi & Hauser (Science Advances 2024); Si et al. 2409.04109; QDAIF 2310.13032; Nova 2410.14255; survey 2511.07448; diversity collapse in multi-agent systems 2604.18005; creativity-judge reliability 2509.09702, 2508.05470; Met Open Access https://www.metmuseum.org/openaccess ; high-concept guides (StudioBinder, No Film School, Save the Cat); magazine-pitch guides (MasterClass, The Open Notebook).

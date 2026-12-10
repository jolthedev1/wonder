# Wonder process: roles, steps, contracts
Each step = one role (`knowledge/roles/<role>.md`, registry `knowledge/crew.json`, called via `wonder/crew.py`) + free code gates. Roles specialise; code assigns variety, checks and finishing. Claude Code builds the machinery, never the creative content.

| # | Step | Who | Gate (free, code) | Output |
|---|------|-----|-------------------|--------|
| 0 | Seed draw | code (`seeds.py`) | distinct domains, >=2 non-comic registers, anchors not reused | tuples |
| 1 | Premises | director x3 families | - | premises (stranger sentence, image, one transformation, emergence) |
| 2 | Triage | editor (other family, text only) | may select none | <=3 premises |
| 3 | Research | researcher + `research.py` | URLs/licences recorded | vocabulary pack |
| 4 | World bible + 12 beats | world_builder | shot-grid cells by code, depth_gate | bible, storyboard, thinness verdict |
| **OWNER READS 3a** | | | spend authorisation for 3b | |
| 5 | Visual briefs, apparel capsule | art_director, apparel_director | `collection.check`, `checks.batch_report` | images, capsule |
| 6 | Blind read | blind_reader (vision) + comprehension_grader | partial/none = cut (code) | cut list |
| 7 | Taste critic | critic (other family, <=3 images, premise-free) | forced cut quota, may reject all | show_owner list |
| **OWNER GATE** | | | approve / reject / refine in HQ | decisions.jsonl |
| 8 | Full production | all roles | deterministic finishing (`tools/`) | edition.json |
| 9 | Review Pack | `reviewpack.py` | file manifest | HTML/PDF/ZIPs |
| 10 | Owner approves, creates in Apliiq, links in HQ | owner | `commerce.link` | links.json |
| 11 | Storefront + schedule | `storefront.py` (dry), `publish.py` (dry) | schedule approval | Shopify payloads, publication state |
Refinement requests from HQ queue in `reviews/refinements.jsonl` for the relevant role.

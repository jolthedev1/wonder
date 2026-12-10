"""Ideation benchmark runner (PROPOSED, NOT AUTHORISED). Needs "ideation" in authorized.json and WONDER_SPEND_CAP_USD >= its cap.
    python bench/ideation/run.py        # runs missing (model, arm) cells from roster.json, then builds the anonymous pool for HQ
    python bench/ideation/run.py --reveal   # after the owner has marked premises in HQ
Text only, no images generated. Nothing is filtered by a critic."""
import os, sys, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))
os.environ.setdefault("WONDER_STAGE", "ideation")
from wonder import llm, bench, crew

if "--reveal" in sys.argv:
    print(json.dumps(bench.reveal(), indent=1)); sys.exit()
if llm.authorized_caps().get(os.environ["WONDER_STAGE"], 0) <= 0:
    sys.exit("Stage 'ideation' is not authorised in authorized.json. Owner authorisation required; nothing was run.")
n = bench.run()
print("ideas generated:", n, "| pool size:", bench.build_pool(), "| spend:", crew.report("ideation"))

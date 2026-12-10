import os, sys
os.environ["WONDER_STAGE"] = "stage1"; os.environ["WONDER_SPEND_CAP_USD"] = "5"
sys.path.insert(0, ".")
from wonder import llm
for m in ["google/gemini-4-neon", "anthropic/claude-fable-5.2"]:
    t = llm.chat(m, "You are terse.", "Describe this image in one short sentence.", images=["stage1/out/probe_flux.jpg"],
                 discipline="probe", est_cost=0.03, max_tokens=700)
    print(m, "->", t[:120])
print("spent", llm.spent("stage1"))
for r in llm.ledger_rows("stage1"): print(r["model"], r["cost"], r.get("tokens"))

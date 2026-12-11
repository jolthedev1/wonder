"""Owner/CLI runner for an edition. Always prints the spend preflight first. Nothing here makes creative decisions: it only starts the engine and records the owner's explicit choices.
  python -m wonder.run proposals <edition> [--cap 4]       origination to the owner's choice of 1-3 proposals (STOPS there)
  python -m wonder.run pick <edition> <proposal id>        record the owner's choice (also available in HQ)
  python -m wonder.run produce <edition> [--cap 13]        production of the picked proposal (resumable; apparel waits for the real Apliiq catalogue)
  python -m wonder.run mosaic <edition> [--cap 3] [--n 6] [--seed 7]   season mosaic: bounded random lottery -> edition seeds -> profile grid -> critic (STOPS for the owner's choice)
  python -m wonder.run develop <new edition> <mosaic edition> M2,M5   adopt the owner's picks as premises and run world + art direction (proposals)
  python -m wonder.run status <edition>
Each run ends by rebuilding the production trace page (editions/<id>/production_trace.html)."""
import json, sys
from pathlib import Path
from . import engine, llm, tracereport


def main(argv):
    llm.load_env(); cmd, eid = argv[0], argv[1]; cap = float(argv[argv.index("--cap") + 1]) if "--cap" in argv else (4.0 if cmd == "proposals" else 13.0)
    pf = llm.preflight(); print(json.dumps({k: pf[k] for k in ("stage", "effective_cap_for_stage", "spent_stage", "spent_total", "warnings")}))
    if cmd == "status":
        e = engine.Engine(eid, cap_usd=cap); print(json.dumps({"done": e.st["done"], "pick": e.st.get("pick"), "awaiting_catalogue": e.st.get("awaiting_catalogue"), "spent_edition": e.budget.spent()}, indent=1)); return
    if cmd == "mosaic":
        from . import mosaic; a = lambda k, dflt: type(dflt)(argv[argv.index(k) + 1]) if k in argv else dflt
        print(json.dumps(mosaic.run(eid, cap=a("--cap", 3.0), n=a("--n", 6), seed=a("--seed", 7)), indent=1)); return
    if cmd == "develop":
        from . import mosaic; ps, g0 = mosaic.premises_for(engine.EDITIONS / argv[2], argv[3].split(",")); e = engine.Engine(eid, cap_usd=cap); e.adopt_premises(ps, g0, note=argv[2]); print(json.dumps(e.run(through="proposals"), indent=1)[:1500])
        try: print(tracereport.build(eid))
        except Exception as ex: print("trace report failed:", ex)
        return
    if cmd == "pick":
        from . import hq; print(json.dumps(hq.proposals_pick(eid, argv[2]))); return
    e = engine.Engine(eid, cap_usd=cap)
    if "--reuse" in argv: e.reuse(argv[argv.index("--reuse") + 1])
    r = e.run(through="proposals") if cmd == "proposals" else e.run(through="complete")
    print(json.dumps(r, indent=1)[:2000])
    try: print(tracereport.build(eid))
    except Exception as ex: print("trace report failed:", type(ex).__name__, ex)


if __name__ == "__main__": main(sys.argv[1:])

"""Technical API probe (not creative): verify /images request shape and reported cost. Tiny and cheap."""
import os, sys
os.environ["WONDER_STAGE"] = "stage1"; os.environ["WONDER_SPEND_CAP_USD"] = "5"
sys.path.insert(0, ".")
from wonder import llm
r = llm.image("black-forest-labs/flux-3-1-image", "a plain mid-grey rectangle on a white table, flat lighting",
              "stage1/out/probe_flux", discipline="probe", est_cost=0.01, aspect_ratio="1:1", resolution="1K", quality="low")
print(r, "spent", llm.spent("stage1"))

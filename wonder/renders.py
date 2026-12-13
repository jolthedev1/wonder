"""PRODUCT RENDERS: product photographs and on-model photographs of a defined SKU. Two providers, the director (or the owner) chooses per call:

  openrouter  an image model on OpenRouter (settings.json image.edit), conditioned on the product's mockup and plate. Always available. Best for one-offs.
  runpod      Wonder's own GPU service (RunPod serverless running open-source try-on / product models: gpu/README.md). Cheaper at volume once connected
              (RUNPOD_API_KEY + RUNPOD_ENDPOINT_ID in .env, settings.json gpu.price_per_s confirmed by the owner).

Rule of thumb shown to the owner: a handful of renders -> openrouter; a whole range (many SKUs x product + model) -> runpod. Every call is guarded and ledgered by llm.py."""
import os
from pathlib import Path
from . import llm, toolkit


def providers():
    st = toolkit.settings(); g = st.get("gpu") or {}
    rp = bool(os.environ.get("RUNPOD_API_KEY") and os.environ.get("RUNPOD_ENDPOINT_ID"))
    return [{"id": "openrouter", "name": "OpenRouter image model", "connected": True, "note": f"{st['image']['edit']}, conditioned on the mockup and plate; best for a few renders"},
            {"id": "runpod", "name": "Wonder GPU (RunPod)", "connected": rp and bool(g.get("price_per_s")),
             "note": ("connected" if rp and g.get("price_per_s") else "not connected yet: add RUNPOD_API_KEY and RUNPOD_ENDPOINT_ID to .env and confirm gpu.price_per_s" if not rp else "connected; GPU price per second needs confirmation in settings.json")
                     + "; open-source try-on for whole ranges"}]


def provider(pid):
    p = next((x for x in providers() if x["id"] == pid), None)
    if not p: raise ValueError(f"unknown render provider '{pid}': openrouter or runpod")
    if not p["connected"]: raise ValueError(f"{p['name']} is {p['note']}")
    return p


def runpod_render(ctx, edition, aid, kind, prod, ref_paths, prompt):
    """One render on Wonder's GPU service. ref_paths[0] is the mockup, [1] the plate (the worker composites the decoration onto the garment)."""
    import base64
    g = toolkit.settings().get("gpu") or {}
    b64 = lambda p: base64.b64encode(Path(p).read_bytes()).decode()
    inputs = {"prompt": prompt, "kind": kind, "garment": prod["garment"], "colour": prod.get("colour"), "mockup_image": b64(ref_paths[0]), "plate_image": b64(ref_paths[1])}
    toolkit._session_guard(ctx, float(g.get("price_per_s") or 0) * float(g.get("max_seconds") or 240))
    r = llm.gpu("tryon" if kind == "model" else "product", inputs, toolkit._tmp(edition, aid), discipline="render", edition=edition, price_per_s=g.get("price_per_s"), max_seconds=int(g.get("max_seconds") or 240))
    res = toolkit._put(edition, aid, "still", {"prompt": prompt[:4000], "product": prod["key"], "render": kind, "provider": "runpod"}, r["path"], model="runpod/" + kind, tool=f"render:{kind}", cost=r["cost"],
                       estimated=llm.mock(), provenance={"prompt": prompt[:4000], "refs": ["mockup", "plate"]}, rights={"model_terms": "open-source weights: check the worker's model licence (gpu/README.md)", "status": "experimental (not commercially cleared)"})
    res["cost"] = r["cost"]; res["_images"] = [(str(toolkit.ROOT / res["path"]), f"{aid} v{res['version']} (GPU)")]; return res

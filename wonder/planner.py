"""Free dry-run cost planner. Describe a stage as a list of call groups; get worst-case (what the guard will reserve) and a typical figure (worst-case with
realistic output length), compared with the stage cap, BEFORE any money is spent. Run it before proposing a stage; kill criteria belong in the plan.
Plan item: {"label","model","calls","chars_in","images","max_tokens","typical_out"}  or  {"label","image_model","calls"}"""
from . import prices


def plan(items, cap):
    rows, worst, typical = [], 0.0, 0.0
    for it in items:
        n = it.get("calls", 1)
        if "image_model" in it:
            w = prices.image_worst_case(it["image_model"]); t = w
            if w is None: rows.append({**it, "error": "no image price"}); continue
        else:
            w = prices.chat_worst_case(it["model"], it["chars_in"], it.get("images", 0), it["max_tokens"])
            if w is None: rows.append({**it, "error": "no price"}); continue
            tp = prices.table()[it["model"]]
            t = ((it["chars_in"] / prices.CHARS_PER_TOKEN) + prices.IMG_TOKENS * it.get("images", 0)) * 0.5 * tp["in"] / 1e6 + it.get("typical_out", it["max_tokens"] / 3) * tp["out"] / 1e6 + \
                (it["chars_in"] / prices.CHARS_PER_TOKEN) * 0.5 * tp["in"] / 1e6 * 0  # typical input is about half the worst-case token estimate
        rows.append({"label": it.get("label"), "calls": n, "worst_each": round(w, 4), "typical_each": round(t, 4), "worst_total": round(w * n, 3), "typical_total": round(t * n, 3)})
        worst += w * n; typical += t * n
    return {"rows": rows, "worst_total": round(worst, 3), "typical_total": round(typical, 3), "cap": cap,
            "fits_worst_case": worst <= cap, "fits_typical": typical <= cap,
            "max_single_worst": round(max((r.get("worst_each", 0) for r in rows), default=0), 4),
            "note": "The guard reserves each call's worst case against the REMAINING budget (not the whole plan), so spend can never exceed the cap, but late calls are refused when remaining < their worst case. Size the cap to typical_total with ~50% headroom, keep max_tokens tight, run expensive models first or in separate stages, and run one cell per model as a smoke test first."}

"""Aesthetic diagnosis and the permanent house look, both written by the house_stylist agent (a vision model that sees the owner's reference images). Code only gathers evidence and saves what the agent writes.
  python -m wonder.styleguide gap <edition> <image> [<image>...]   -> knowledge/research/aesthetic-gap-<edition>.md
  python -m wonder.styleguide house [<edition> <image>...]         -> knowledge/house_look.json (+ .md), injected into every agent's brand context from then on"""
import json, sys
from pathlib import Path
from . import crew, llm

ROOT = Path(__file__).resolve().parent.parent


def gap(edition, images, note=""):
    r = crew.call("house_stylist", "GAP ANALYSIS. The attached references come first (owner positives then negatives); the LAST image(s) are work Wonder produced for edition " + edition + " (a contact sheet of mood frames in three identities A/B/C, or individual pieces). "
                  + note + " Return JSON {\"analysis\": {\"overall\": \"3-5 sentences\", \"gaps\": [{\"observable\": \"what you see in the produced work vs the reference\", \"cause\": \"how it was commissioned/generated\", \"lever\": \"a concrete change to the system\"}], "
                  "\"what_is_working\": [\"\"], \"image_model_failures\": [\"typical model-gloss traits visible\"], \"process_failures\": [\"\"]}}", images=[str(i) for i in images], edition=edition)
    a = r["analysis"] if "analysis" in r else r; d = ROOT / "knowledge" / "research"; d.mkdir(exist_ok=True); f = d / f"aesthetic-gap-{edition}.md"
    L = [f"# Aesthetic gap analysis: {edition} (written by the house_stylist agent, not by Claude Code)\n", a.get("overall", ""), "\n## Gaps"]
    for g in a.get("gaps", []): L += [f"- **Observed:** {g.get('observable')}\n  - Cause: {g.get('cause')}\n  - Lever: {g.get('lever')}"]
    L += ["\n## Working"] + [f"- {x}" for x in a.get("what_is_working", [])] + ["\n## Image-model failure traits"] + [f"- {x}" for x in a.get("image_model_failures", [])] + ["\n## Process failures"] + [f"- {x}" for x in a.get("process_failures", [])]
    f.write_text("\n".join(L) + "\n"); return str(f)


def house(images=(), edition=None, context=""):
    import time, shutil
    for n in ("house_look.json", "house_look.md"):                       # the previous constitution is kept for comparison, never overwritten silently
        p = ROOT / "knowledge" / n
        if p.exists(): (ROOT / "knowledge" / "archive").mkdir(exist_ok=True); shutil.copy(p, ROOT / "knowledge" / "archive" / f"{time.strftime('%Y%m%d-%H%M%S')}_{n}")
    r = crew.call("house_stylist", "HOUSE LOOK. Write Wonder's permanent visual constitution from the owner's references (attached) and the OWNER MANDATE in your context (it outranks the references: the constant layer is quality of judgment, curation, "
                  "the brand mark and the Chapter Barrier, NOT a uniform treatment; presentation is chosen per piece: full bleed, thin border, framed or typographic, with an optional small signature; the card below is only the spec for pieces that ARE framed). " + context + " Return JSON {\"house\": {\"summary\": \"one paragraph: what makes a stranger say 'that's Wonder' before reading the wordmark\", "
                  "\"card\": {\"paper_hex\": \"#...\", \"ink_hex\": \"#...\", \"border_pct\": 0.02, \"bottom_band_pct\": 0.08, \"caption_font\": \"a font slug from the library (italic)\", \"caption_size_pct\": 0.35, \"caption_placement\": \"left|centre\", \"wordmark_placement\": \"bottom-right|bottom-left|top-left\", \"wordmark_height_pct\": 0.35, \"corner_radius_px\": 0, \"inner_hairline\": true}, "
                  "\"photography\": {\"light\": \"\", \"colour\": \"\", \"composition\": \"\", \"finish\": \"\", \"never\": [\"\"]}, \"illustration\": {\"finish\": \"\", \"never\": [\"\"]}, \"product\": {\"presentation\": \"\", \"never\": [\"\"]}, \"barrier\": \"how it relates to the rest\", \"grid\": \"how editions sit together on the profile\", \"constant\": [\"what never changes between editions\"], \"edition_owns\": [\"what each edition decides\"], \"testable_rules\": [\"short rules a critic can check from a single image\"]}}",
                  images=[str(i) for i in images], edition=edition)
    h = r["house"] if "house" in r else r; (ROOT / "knowledge" / "house_look.json").write_text(json.dumps(h, indent=1))
    md = ["# Wonder house look (permanent layer; written by the house_stylist agent from the owner's references)\n", h.get("summary", ""), "\n## Constant across editions"] + [f"- {x}" for x in h.get("constant", [])] + ["\n## Each edition owns"] + [f"- {x}" for x in h.get("edition_owns", [])]
    for k in ("photography", "illustration", "product"):
        v = h.get(k) or {}
        md += [f"\n## {k.capitalize()}"] + [f"- {kk}: {vv}" for kk, vv in v.items() if kk != "never"] + [f"- NEVER: {x}" for x in (v.get("never") or [])]
    md += ["\n## Barrier", str(h.get("barrier", "")), "\n## Profile grid", str(h.get("grid", "")), "\n## Testable rules"] + [f"- {x}" for x in h.get("testable_rules", [])]
    (ROOT / "knowledge" / "house_look.md").write_text("\n".join(md) + "\n"); return h


if __name__ == "__main__":
    llm.load_env(); a = sys.argv[1:]
    if a[0] == "gap": print(gap(a[1], a[2:]))
    elif a[0] == "house": print(json.dumps(house(a[2:], a[1] if len(a) > 1 else None), indent=1)[:1500])

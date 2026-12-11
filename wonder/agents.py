"""Agents are role prompts + one model call. No framework: ask() loads the role file, adds brand + taste context
(text and, optionally, a few reference images) and calls the single spend-capped gateway."""
import json, re
from pathlib import Path
from . import llm, taste

ROLES = Path(__file__).resolve().parent.parent / "knowledge" / "roles"


def ask(role, task, model, *, images=(), discipline=None, est_cost=0.05, edition=None, json_mode=False, max_tokens=8000,
        extra_context="", effort="low", refs=True, ref_tags=None, k_pos=4, k_neg=2):
    system = (ROLES / f"{role}.md").read_text() + "\n\n# Brand and taste context\n" + taste.context(role) + extra_context
    ref_imgs = []
    if refs:
        r = taste.visual_refs(role, ref_tags, k_pos, k_neg)
        ref_imgs = [p for p, _ in r]
        system += "\n\n# Reference images (attached first, in this order; taste evidence, never to copy)\n" + "\n".join(
            f"[{i + 1}] {cap}" for i, (_, cap) in enumerate(r))
    return llm.chat(model, system, task, list(ref_imgs) + list(images), discipline=discipline or role, est_cost=est_cost,
                    edition=edition, json_mode=json_mode, max_tokens=max_tokens, effort=effort)


def parse_json(text):
    """Pull the first JSON object/array out of a model reply (models sometimes wrap it in prose or fences)."""
    m = re.search(r"```(?:json)?\s*(.*?)```", text, re.S)
    s = (m.group(1) if m else text).strip()
    for i, ch in enumerate(s):
        if ch in "[{":
            try:
                return json.JSONDecoder().raw_decode(s[i:])[0]
            except ValueError:
                continue
    raise ValueError("no JSON found in reply")


def salvage_json_list(text, key):
    """From a truncated reply, recover the complete objects of the list under `key` (e.g. 'ideas'). Returns [] if none; never raises."""
    i = text.find(f'"{key}"')
    j = text.find("[", i) if i >= 0 else -1
    if j < 0:
        return []
    out, dec, k = [], json.JSONDecoder(), j + 1
    while k < len(text):
        while k < len(text) and text[k] in " \n\r\t,":
            k += 1
        if k >= len(text) or text[k] != "{":
            break
        try:
            obj, k = dec.raw_decode(text, k); out.append(obj)
        except ValueError:
            break
    return out

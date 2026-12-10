"""Agents are role prompts + one model call. No framework: ask() loads the role file, adds brand + taste context."""
import json, re
from pathlib import Path
from . import llm, taste

ROLES = Path(__file__).resolve().parent.parent / "knowledge" / "roles"


def ask(role, task, model, *, images=(), discipline=None, est_cost=0.05, edition=None, json_mode=False, max_tokens=8000, extra_context="", effort="low"):
    system = (ROLES / f"{role}.md").read_text() + "\n\n# Brand and taste context\n" + taste.context(role) + extra_context
    return llm.chat(model, system, task, images, discipline=discipline or role, est_cost=est_cost,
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

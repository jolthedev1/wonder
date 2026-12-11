"""Glue between the instruments (judgment.py) and model calls. pick_judge() guarantees a judge of a different family from whoever produced the candidates;
make_judge() builds the judge callable for swiss()/vs_anchors()/golden_agreement(). Candidates are dicts {'id','text'?,'image'?}; the judge sees only text/image, never author, premise (unless given as text) or scores."""
from . import agents, llm

FAMILIES = {"anthropic": "anthropic/claude-opus-5.5", "openai": "openai/gpt-6.2-sol", "google": "google/gemini-4-hydrogen", "moonshotai": "moonshotai/kimi-k3.1-pro", "x-ai": "x-ai/grok-4.7"}


def family(model):
    return model.split("/")[0]


def pick_judge(producer_models, vision=False):
    """First judge model whose family differs from every producer family (vision judges must see images)."""
    used = {family(m) for m in producer_models}
    order = ["google", "openai", "moonshotai", "anthropic", "x-ai"] if vision else ["google", "openai", "anthropic", "moonshotai", "x-ai"]
    for f in order:
        if f not in used:
            return FAMILIES[f]
    raise ValueError("no judge family left that differs from the producers")


def make_judge(model, edition=None, render=lambda c: c.get("text", ""), image_of=lambda c: c.get("image")):
    def judge(x, y):
        imgs = [i for i in (image_of(x), image_of(y)) if i]
        task = f"Candidate A:\n{render(x)}\n\nCandidate B:\n{render(y)}\n" + ("\n(Images attached in order: A then B.)" if imgs else "")
        try:
            text = agents.ask("pairwise_judge", task, model, images=imgs, discipline="pairwise_judge", est_cost=0.02, edition=edition, json_mode=True, max_tokens=1500, refs=False)
            v = agents.parse_json(text).get("verdict", "neither")
        except llm.Truncated:
            return "neither"       # unusable judgment is an abstention, never a guess
        return v if v in ("a", "b", "neither") else "neither"
    return judge

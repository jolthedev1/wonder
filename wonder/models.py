"""Model registry: only models we actually use. `rights` is honest status, never 'cleared' until the owner confirms.
Details and sources: knowledge/research/model-terms.md."""

IMAGE = {  # id -> est $/image at the settings we use (verified against provider catalog / real calls)
    "openai/gpt-image-2.6-sunburst": {"est": 0.10, "params": {"quality": "medium"}, "rights": "likely-ok, API terms unread"},
    "google/gemini-nano-banana-3": {"est": 0.05, "params": {"resolution": "1K"}, "rights": "likely-ok (Google paid path), indemnity unconfirmed"},
    "krea/krea-2-large": {"est": 0.06, "params": {}, "rights": "unclear: commercial depends on tier"},
    "black-forest-labs/flux-3-1-image": {"est": 0.016, "params": {"resolution": "1K", "quality": "high"}, "rights": "needs training opt-out email"},
    "meta/muse-image": {"est": 0.012, "params": {}, "rights": "likely-ok, standard/contributor tier unconfirmed"},
}
VECTOR = {
    "recraft/recraft-v4.1-vector": {"est": 0.08, "params": {"output_format": "svg"}, "rights": "owned by you; indemnity on you"},
    "recraft/recraft-v4.1-pro-vector": {"est": 0.30, "params": {"output_format": "svg"}, "rights": "owned by you; indemnity on you"},
}
TEXT = {  # model families differ so producer/critic can be independent
    "anthropic/claude-fable-5.2": {"family": "anthropic"},
    "google/gemini-4-neon": {"family": "google"},
    "openai/gpt-6.2-sol": {"family": "openai"},
    "moonshotai/kimi-k3.1-pro": {"family": "moonshot"},
}

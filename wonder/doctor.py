"""Integration readiness (no secrets printed). python -m wonder.doctor"""
import os
from . import integrations, llm


def status():
    env = lambda *ks: all(os.environ.get(k) for k in ks)
    llm.load_env()
    rows = [("OpenRouter inference", env("OPENROUTER_API_KEY"), "stage cap above zero (authorized.json and .env cap)", max([min(v, float(os.environ["WONDER_SPEND_CAP_USD"])) if os.environ.get("WONDER_SPEND_CAP_USD") else v for v in (llm.authorized_caps() or {0: 0}).values()] or [0]) > 0),
            ("Apliiq read (catalogue)", env("APLIIQ_APP_ID", "APLIIQ_SHARED_SECRET"), "apliiq_read", integrations.authorised("apliiq_read")),
            ("Apliiq write (artwork/design)", env("APLIIQ_APP_ID", "APLIIQ_SHARED_SECRET"), "apliiq_write", integrations.authorised("apliiq_write")),
            ("Shopify read", env("SHOPIFY_SHOP", "SHOPIFY_ADMIN_TOKEN"), "shopify_read", integrations.authorised("shopify_read")),
            ("Shopify write (updates, files, collection)", env("SHOPIFY_SHOP", "SHOPIFY_ADMIN_TOKEN"), "shopify_write", integrations.authorised("shopify_write")),
            ("Instagram container test", env("META_IG_USER_ID", "META_ACCESS_TOKEN"), "meta_container_test", integrations.authorised("meta_container_test")),
            ("Instagram publish", env("META_IG_USER_ID", "META_ACCESS_TOKEN"), "meta_publish", integrations.authorised("meta_publish"))]
    return [{"capability": n, "credentials_in_env": c, "scope": s, "authorised": a, "usable": c and a} for n, c, s, a in rows]


if __name__ == "__main__":
    for r in status(): print(f"{r['capability']:<44} credentials={'yes' if r['credentials_in_env'] else 'NO ':<3} authorised={'yes' if r['authorised'] else 'NO'}  ({r['scope']})")

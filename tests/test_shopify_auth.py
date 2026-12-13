"""Shopify sign-in for Dev Dashboard apps (client credentials -> 24-hour token) and the legacy static token. No network: integrations.TRANSPORT is faked."""
import json, time, urllib.parse
import pytest
from wonder import integrations, shopify


@pytest.fixture
def shop(monkeypatch, tmp_path):
    monkeypatch.delenv("WONDER_MOCK", raising=False)
    for k in ("SHOPIFY_ADMIN_TOKEN", "SHOPIFY_TOKEN"): monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("SHOPIFY_SHOP", "wonder-test.myshopify.com")
    monkeypatch.setenv("SHOPIFY_CLIENT_ID", "client-id-123456")
    monkeypatch.setenv("SHOPIFY_CLIENT_SECRET", "client-secret-abcdef")
    monkeypatch.setattr(integrations, "LOG", tmp_path / "integration_log.jsonl")
    granted = {"shopify_read": True, "shopify_write": False}
    monkeypatch.setattr(integrations, "authorised", lambda scope: granted.get(scope, False))
    shopify._TOKEN.update(value=None, expires=0.0, shop=None)
    calls, state = [], {"n": 0, "graphql": [200]}

    def transport(method, url, headers, body):
        calls.append((method, url, dict(headers), body))
        if url.endswith("/admin/oauth/access_token"):
            state["n"] += 1
            return 200, {}, json.dumps({"access_token": f"shpat_minted_{state['n']}_xyz", "scope": "read_products", "expires_in": 86399}).encode()
        st = state["graphql"].pop(0) if len(state["graphql"]) > 1 else state["graphql"][0]
        return st, {}, json.dumps({"data": {"shop": {"name": "Wonder"}}} if st == 200 else {"errors": "Invalid API key or access token"}).encode()
    monkeypatch.setattr(integrations, "TRANSPORT", transport)
    return {"calls": calls, "state": state, "granted": granted}


def test_client_credentials_are_exchanged_once_and_reused(shop):
    shopify.gql("query{ shop{ name } }"); shopify.gql("query{ shop{ name } }")
    mint = [c for c in shop["calls"] if c[1].endswith("/admin/oauth/access_token")]
    assert len(mint) == 1
    form = urllib.parse.parse_qs(mint[0][3].decode())
    assert form == {"grant_type": ["client_credentials"], "client_id": ["client-id-123456"], "client_secret": ["client-secret-abcdef"]}
    assert mint[0][2]["Content-Type"] == "application/x-www-form-urlencoded"
    gql = [c for c in shop["calls"] if c[1].endswith("/graphql.json")]
    assert len(gql) == 2 and all(c[2]["X-Shopify-Access-Token"] == "shpat_minted_1_xyz" for c in gql)


def test_token_is_renewed_before_it_expires(shop):
    shopify.gql("query{ shop{ name } }")
    shopify._TOKEN["expires"] = time.time() + 60          # inside the five-minute renewal window
    shopify.gql("query{ shop{ name } }")
    assert shop["state"]["n"] == 2
    assert [c for c in shop["calls"] if c[1].endswith("graphql.json")][-1][2]["X-Shopify-Access-Token"] == "shpat_minted_2_xyz"


def test_a_401_mints_a_fresh_token_and_retries_once(shop):
    shop["state"]["graphql"] = [401, 200]
    assert shopify.gql("query{ shop{ name } }") == {"shop": {"name": "Wonder"}}
    assert shop["state"]["n"] == 2


def test_minted_token_never_appears_in_errors(shop):
    shopify.gql("query{ shop{ name } }")
    assert "shpat_minted_1_xyz" not in integrations.scrub("leaked shpat_minted_1_xyz here")
    assert "client-secret-abcdef" not in integrations.scrub("client-secret-abcdef")
    log = (integrations.LOG).read_text()
    assert "shpat_" not in log and "client-secret" not in log


def test_unauthorised_scope_refuses_before_any_request(shop):
    with pytest.raises(integrations.NotAuthorised):
        shopify.gql("mutation{ productUpdate(product:{}){ product{ id } } }", write=True)
    assert shop["calls"] == []


def test_legacy_static_token_still_works_without_minting(shop, monkeypatch):
    monkeypatch.setenv("SHOPIFY_ADMIN_TOKEN", "shpat_legacy_static_1")
    shopify.gql("query{ shop{ name } }")
    assert [c[1] for c in shop["calls"]] == ["https://wonder-test.myshopify.com/admin/api/2025-10/graphql.json"]
    assert shop["calls"][0][2]["X-Shopify-Access-Token"] == "shpat_legacy_static_1"


def test_missing_credentials_say_what_to_set(shop, monkeypatch):
    monkeypatch.delenv("SHOPIFY_CLIENT_SECRET")
    assert not shopify.configured()
    with pytest.raises(integrations.NotAuthorised, match="SHOPIFY_CLIENT_ID"):
        shopify.gql("query{ shop{ name } }")

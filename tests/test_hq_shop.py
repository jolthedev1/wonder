"""Wonder HQ (owner interface) and the Shopify theme preview. No spend, no network beyond localhost."""
import json, re, threading, urllib.request, urllib.error
from http.server import ThreadingHTTPServer
from pathlib import Path
import pytest
from wonder import server, shoptheme, hqapi

THEME = shoptheme.THEME


# ------------------------------------------------------------------ access control for phone use
def _serve(monkeypatch, local, code=""):
    monkeypatch.setattr(server, "LOCAL", local); monkeypatch.setattr(server, "CODE", code)
    monkeypatch.setattr(server, "TOKEN", server.hmac.new(code.encode(), b"wonder-hq-session-v1", server.hashlib.sha256).hexdigest() if code else "")
    monkeypatch.setattr(server.time, "sleep", lambda s: None)
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.H); port = httpd.server_address[1]; monkeypatch.setattr(server, "PORT", port)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, port


def _req(port, path, host=None, data=None, headers=None):
    r = urllib.request.Request(f"http://127.0.0.1:{port}{path}", data=json.dumps(data).encode() if data is not None else None, headers={"Content-Type": "application/json", **(headers or {})})
    if host: r.add_unredirected_header("Host", host)
    try:
        with urllib.request.urlopen(r, timeout=20) as resp: return resp.status, resp.read(), resp.headers
    except urllib.error.HTTPError as e: return e.code, e.read(), e.headers


def test_lan_access_needs_the_owner_code(monkeypatch):
    httpd, port = _serve(monkeypatch, local=False, code="correct-horse-battery")
    try:
        h = f"studio.local:{port}"
        assert _req(port, "/api/home", host=h)[0] == 401                                  # nothing without the code
        c, body, _ = _req(port, "/", host=h); assert c == 200 and b"access code" in body      # the sign-in page instead of HQ
        assert _req(port, "/api/login", host=h, data={"code": "wrong"})[0] == 401
        c, _, hd = _req(port, "/api/login", host=h, data={"code": "correct-horse-battery"}); assert c == 200
        cookie = hd["Set-Cookie"]; assert "HttpOnly" in cookie and "SameSite=Strict" in cookie
        ck = {"Cookie": cookie.split(";")[0]}
        assert _req(port, "/api/home", host=h, headers=ck)[0] == 200
        assert _req(port, "/api/software-note", host=h, data={"text": ""}, headers={**ck, "Origin": "http://evil.example"})[0] == 403   # cross-site write refused
    finally: httpd.shutdown()


def test_local_mode_refuses_foreign_hosts_and_server_refuses_lan_without_code(monkeypatch):
    httpd, port = _serve(monkeypatch, local=True)
    try:
        assert _req(port, "/api/home")[0] == 200
        assert _req(port, "/api/home", host=f"attacker.example:{port}")[0] == 403          # DNS rebinding
        assert _req(port, "/api/login", data={"code": "x"})[0] == 404                        # no sign-in on the private server
    finally: httpd.shutdown()
    monkeypatch.setattr(server, "LOCAL", False); monkeypatch.setattr(server, "CODE", "short")
    with pytest.raises(SystemExit): server.main()


def test_media_supports_byte_ranges_for_iphone_playback(monkeypatch, tmp_path):
    (tmp_path / "e1").mkdir(); (tmp_path / "e1" / "film.mp4").write_bytes(bytes(range(256)) * 4)
    monkeypatch.setattr(server, "EDITIONS", tmp_path)
    httpd, port = _serve(monkeypatch, local=True)
    try:
        c, body, hd = _req(port, "/editions/e1/film.mp4", headers={"Range": "bytes=10-19"})
        assert c == 206 and body == bytes(range(10, 20)) and hd["Content-Range"] == "bytes 10-19/1024"
    finally: httpd.shutdown()


# ------------------------------------------------------------------ the theme is a valid Online Store 2.0 theme
def test_theme_structure_is_shopify_shaped():
    for d in ("layout", "templates", "sections", "snippets", "assets", "config", "locales"): assert (THEME / d).is_dir(), d
    lay = (THEME / "layout" / "theme.liquid").read_text(); assert "{{ content_for_header }}" in lay and "{{ content_for_layout }}" in lay
    for t in THEME.glob("templates/**/*.json"):
        tj = json.loads(t.read_text())
        for sid in tj["order"]: assert (THEME / "sections" / f"{tj['sections'][sid]['type']}.liquid").exists(), f"{t.name}: {sid}"
    for s in THEME.glob("sections/*.liquid"):
        m = re.search(r"\{%-?\s*schema\s*-?%\}(.*?)\{%-?\s*endschema", s.read_text(), re.S); assert m, s.name; json.loads(m.group(1))
    loc = json.loads((THEME / "locales" / "en.default.json").read_text())
    for f in THEME.rglob("*.liquid"):
        for key in re.findall(r"'([a-z_]+\.[a-z_]+)'\s*\|\s*t\b", f.read_text()):
            a, b = key.split("."); assert b in loc.get(a, {}), f"{f.name}: missing translation {key}"
    for s in THEME.glob("snippets/*.liquid"): assert s.read_text().strip()
    json.loads((THEME.parent / "wonder_edition.definition.json").read_text())


# ------------------------------------------------------------------ one data model: edition manifest -> metaobject, collection, products -> rendered theme
@pytest.fixture
def one_edition(tmp_path, monkeypatch):
    e = tmp_path / "test-edition"; (e / "assets").mkdir(parents=True)
    for f in ("hero.jpg", "p2.jpg", "tee.png"): (e / "assets" / f).write_bytes(b"x")
    (e / "draft.json").write_text("{}")
    (e / "edition.json").write_text(json.dumps({"title": "Test Edition", "tagline": "A line", "premise": "Premise", "overview": "Overview", "stage": "proposal", "status": "PROPOSAL",
        "palette": ["#f6efe2", "#1a1f1c", "#c0462f", "#7fa0b8"], "hero": [{"file": "assets/hero.jpg"}],
        "media": [{"id": "s1", "type": "image", "file": "assets/hero.jpg", "caption": "One"}, {"id": "s2", "type": "image", "file": "assets/p2.jpg", "caption": "Two"}],
        "products": [{"key": "tee", "name": "The Tee", "rationale": "Why", "mockups": [{"file": "assets/tee.png"}], "pricing": {"retail": 48},
                      "supplier": {"garment": "Bella Canvas 3001", "fabric": "cotton", "sizes": "S-XL"}, "decoration": {"method": "DTG", "placement": "chest"}}]}))
    monkeypatch.setattr(shoptheme, "EDITIONS", tmp_path)
    return "test-edition"


def test_edition_becomes_storefront_objects_and_renders(one_edition):
    eds = shoptheme.catalog(); e = next(x for x in eds if x["_id"] == one_edition)
    assert e["title"]["value"] == "Test Edition" and e["paper"]["value"] == "#f6efe2" and e["ink"]["value"] == "#1a1f1c" and e["accent"]["value"] == "#c0462f"
    p = e["collection"]["value"]["products"][0]
    assert p["price"] == 4800 and [v["title"] for v in p["variants"]] == ["S", "M", "L", "XL"] and p["metafields"]["wonder"]["edition"]["value"] is e
    assert any(x["sample"]["value"] for x in eds)                                       # labelled owner-reference samples follow
    for path, needle in (("/", "Test Edition"), ("/editions/test-edition", "Overview"), ("/collections/test-edition", "The Tee"), ("/collections/all", "The Tee"),
                         ("/products/test-edition-tee", 'data-variants'), ("/pages/archive", "The archive"), ("/pages/about", "About"), ("/cart", "Your bag is empty"), ("/account", "Account")):
        code, ctype, body = shoptheme.preview(path); html = body.decode()
        assert code == 200 and needle in html, path
        assert "Local theme preview" in html and "not the live store" in html                # never mistaken for the live store
    code, _, body = shoptheme.preview("/products/test-edition-tee")
    assert "$48" in body.decode() and "--paper:#f6efe2" in body.decode()                   # the edition's own identity carries to its products
    assert shoptheme.preview("/products/nope")[0] == 404 and shoptheme.preview("/assets/../../wonder/llm.py")[0] == 404


def test_storefront_journal_search_password_and_more_from_the_edition(one_edition):
    f = shoptheme.EDITIONS / one_edition / "edition.json"; ed = json.loads(f.read_text())
    ed["products"].append({**ed["products"][0], "key": "cap", "name": "The Cap"}); f.write_text(json.dumps(ed))
    html = lambda p, q="": shoptheme.preview(p, q)[2].decode()
    prod = html("/products/test-edition-tee")
    assert "More from" in prod and "The Cap" in prod.split("More from", 1)[1] and "The Tee" not in prod.split("More from", 1)[1].split("</section>")[0]
    assert '"@type": "Product"' in prod and 'property="og:title"' in prod                 # search engines and link previews
    assert "Test Edition" in html("/blogs/journal") and "Overview" in html("/blogs/journal/test-edition")
    assert "The Cap" in html("/search", "q=cap") and "1 results" in html("/search", "q=cap")
    pw = html("/password"); assert 'name="contact[email]"' in pw and 'form_type" value="storefront_password"' in pw and "hdr-nav" not in pw
    home = html("/"); assert 'value="customer"' in home and "Journal" in home                # newsletter sign-up in the footer, Journal in the menu
    assert "PREV IEWC ODE0 000" in html("/gift_card") and "$50.00" in html("/gift_card")
    assert shoptheme.preview("/collections")[0] == 200 and shoptheme.preview("/blogs/journal/nope")[0] == 404


def test_release_plan_is_dry_and_lists_what_is_missing(one_edition, monkeypatch):
    monkeypatch.setattr(hqapi, "settings", lambda: {"integrations": [{"name": "Shopify", "connected": False, "authorised": False}]})
    from wonder import storefront
    monkeypatch.setattr(storefront, "shopify_payloads", lambda eid, write=True: {"product_tee": {"skipped": "not linked yet"}})
    p = shoptheme.release_plan(one_edition, write=False)
    assert p["dry_run"] and not p["ready"]
    items = {c["item"]: c["ok"] for c in p["checks"]}
    assert items["Owner approved the edition"] is False and items["The Tee: created in Apliiq and linked (Apliiq owns variants and fulfilment)"] is False
    assert p["metaobject_upsert"]["fields"]["title"] == "Test Edition" and "productSet" not in json.dumps({k: v for k, v in p.items() if k != "rules"})
    with pytest.raises(ValueError): shoptheme.release_plan("not-an-edition", write=False)


def test_software_notes_are_kept_apart_from_creative_feedback(tmp_path, monkeypatch):
    monkeypatch.setattr(hqapi, "SOFTWARE", tmp_path / "SOFTWARE_FEEDBACK.md")
    hqapi.software_note("The product screen is too busy", "#/e/x/apparel")
    rows = hqapi.software_notes(); assert rows[0]["text"] == "The product screen is too busy" and rows[0]["screen"] == "#/e/x/apparel" and not rows[0]["done"]
    with pytest.raises(ValueError): hqapi.software_note("  ")
    with pytest.raises(ValueError): hqapi.creative_feedback("not-an-operator-edition", "make it better")

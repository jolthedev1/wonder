"""Instagram publisher over Meta's official Graph API (Instagram API with Instagram Login or Facebook Login; the owner decides at connection). Implements the interface wonder/publish.py expects:
publish(post) and find_existing(post). Rules from research/instagram-publishing.md: containers are created shortly before the slot and polled to FINISHED; media must be at a PUBLIC https URL (shopify.host_file provides one);
there is no idempotency key, so every attempt is preceded by a reconcile against recent media (caption marker) and a container status check; a post is never blindly retried.
Scopes: meta_container_test (creates containers, never publishes; they expire in 24 h) and meta_publish. Credentials (.env): META_IG_USER_ID, META_ACCESS_TOKEN (never logged). Graph version in META_GRAPH_VERSION."""
import hashlib, os, time
from . import integrations

GRAPH = "https://graph.facebook.com"


def _base(): return f"{GRAPH}/{os.environ.get('META_GRAPH_VERSION', 'v21.0')}"


def _auth():
    uid, tok = os.environ.get("META_IG_USER_ID"), os.environ.get("META_ACCESS_TOKEN")
    if not uid or not tok: raise integrations.NotAuthorised("META_IG_USER_ID / META_ACCESS_TOKEN not set in .env")
    return uid, tok


def marker(post): return "​" + hashlib.sha256((post["id"] + post.get("caption", "")).encode()).hexdigest()[:8]      # tiny reconcile token appended to the caption


def _call(scope, method, path, params, write):
    uid, tok = _auth()
    url = f"{_base()}{path.replace('{uid}', uid)}"
    q = {**params, "access_token": tok}
    import urllib.parse
    if method == "GET": st, js = integrations.call(scope, "GET", url + "?" + urllib.parse.urlencode(q), write=write)
    else: st, js = integrations.call(scope, "POST", url, headers={"Content-Type": "application/x-www-form-urlencoded"}, body=urllib.parse.urlencode(q).encode(), write=write)
    if st >= 400 or (isinstance(js, dict) and js.get("error")): raise RuntimeError(f"Meta {st}: {integrations.scrub(str(js)[:240])}")
    return js


class MetaPublisher:
    def __init__(self, container_test_only=False, poll_s=3.0, max_polls=40):
        self.test_only = container_test_only; self.poll_s = poll_s; self.max_polls = max_polls

    def _create_carousel(self, post):
        urls = post.get("image_urls") or []
        if not 2 <= len(urls) <= 10: raise ValueError(f"{post['id']}: carousel needs 2-10 hosted image URLs")
        kids = []
        for n, u in enumerate(urls):
            p = {"image_url": u, "is_carousel_item": "true"}
            if len(post.get("alt") or []) > n and post["alt"][n]: p["alt_text"] = post["alt"][n][:1000]
            cid = _call(self._scope(), "POST", "/{uid}/media", p, True)["id"]; self._wait(cid); kids.append(cid)
        p = {"media_type": "CAROUSEL", "children": ",".join(kids), "caption": (post.get("caption", "") + marker(post))[:2200]}
        if post.get("ai_generated", True): p["is_ai_generated"] = "true"
        return _call(self._scope(), "POST", "/{uid}/media", p, True)["id"]

    def _create(self, post):
        if post.get("format") == "carousel": return self._create_carousel(post)
        if not (post.get("image_url") or post.get("video_url")): raise ValueError(f"{post['id']}: no public media URL (host the file first)")
        p = {"caption": (post.get("caption", "") + marker(post))[:2200]}
        if post.get("video_url"): p.update(video_url=post["video_url"], media_type="REELS")
        else: p["image_url"] = post["image_url"]
        if post.get("alt") and not post.get("video_url"): p["alt_text"] = (post["alt"][0] if isinstance(post["alt"], list) else post["alt"])[:1000]
        if post.get("ai_generated", True): p["is_ai_generated"] = "true"
        return _call("meta_container_test" if self.test_only else "meta_publish", "POST", "/{uid}/media", p, True)["id"]

    def _scope(self): return "meta_container_test" if self.test_only else "meta_publish"

    def _wait(self, cid):
        for _ in range(self.max_polls):
            s = _call(self._scope(), "GET", f"/{cid}", {"fields": "status_code"}, False).get("status_code")
            if s == "FINISHED": return
            if s in ("ERROR", "EXPIRED"): raise RuntimeError(f"container {cid} {s}")
            time.sleep(self.poll_s)
        raise RuntimeError(f"container {cid} not ready in time")

    def find_existing(self, post):
        js = _call(self._scope(), "GET", "/{uid}/media", {"fields": "id,caption,timestamp,permalink", "limit": "25"}, False)
        m = marker(post)
        for x in js.get("data", []):
            if m in (x.get("caption") or ""): return x["id"]
        return None

    def publish(self, post):
        existing = self.find_existing(post)
        if existing: return existing                       # reconcile first: never double-post
        cid = self._create(post); self._wait(cid)
        if self.test_only: return f"container-only:{cid}"
        return _call("meta_publish", "POST", "/{uid}/media_publish", {"creation_id": cid}, True)["id"]

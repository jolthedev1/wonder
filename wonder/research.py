"""Free, public research grounding: Wikipedia extracts (CC BY-SA 4.0) for an anchor, cached on disk, URL + licence recorded.
Used to give worlds authentic specifics. Never sends project or owner information: only the public search term."""
import json, re, ssl, urllib.parse, urllib.request
from pathlib import Path
import certifi

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "knowledge" / "research" / "wiki_cache"
_CTX = ssl.create_default_context(cafile=certifi.where())
API = "https://en.wikipedia.org/w/api.php"


def _get(params):
    req = urllib.request.Request(API + "?" + urllib.parse.urlencode({**params, "format": "json"}), headers={"User-Agent": "WonderResearch/0.1 (local research tool)"})
    with urllib.request.urlopen(req, timeout=20, context=_CTX) as r:
        return json.loads(r.read())


def wikipedia_extract(term, pages=2, chars=3500):
    key = re.sub(r"[^a-z0-9]+", "_", term.lower())[:60]
    f = CACHE / f"{key}.json"
    if f.exists():
        return json.loads(f.read_text())
    out = []
    try:
        hits = _get({"action": "query", "list": "search", "srsearch": term, "srlimit": pages})["query"]["search"]
        for h in hits[:pages]:
            d = _get({"action": "query", "prop": "extracts", "explaintext": 1, "titles": h["title"], "redirects": 1})
            page = next(iter(d["query"]["pages"].values()))
            out.append({"title": page["title"], "url": "https://en.wikipedia.org/wiki/" + urllib.parse.quote(page["title"].replace(" ", "_")),
                        "licence": "CC BY-SA 4.0", "text": (page.get("extract") or "")[:chars]})
    except Exception as e:  # research is optional grounding: never block the pipeline
        out = [{"title": term, "url": "", "licence": "n/a", "text": f"(research unavailable: {type(e).__name__})"}]
    CACHE.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(out, indent=1))
    return out


def render(srcs):
    return "\n\n".join(f"[{s['title']}] {s['url']} ({s['licence']})\n{s['text']}" for s in srcs)

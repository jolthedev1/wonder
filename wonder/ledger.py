"""Cross-edition ledger of creative choices (styles, palettes, products, compositions) so Wonder can see its own repetition across the whole publication.
Append-only; informs the art director (suggest/challenge), never forbids."""
import json, time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
F = ROOT / "taste" / "ledger_choices.jsonl"


def record(edition, kind, attrs, piece=None, path=F):
    path = Path(path); path.parent.mkdir(exist_ok=True)
    with open(path, "a") as f: f.write(json.dumps({"ts": time.time(), "edition": edition, "kind": kind, "piece": piece, "attrs": attrs}) + "\n")


def rows(kind=None, path=F):
    path = Path(path)
    if not path.exists(): return []
    out = []
    for l in path.read_text().splitlines():
        try: r = json.loads(l)
        except ValueError: continue
        if kind in (None, r.get("kind")): out.append(r)
    return out


def recent(kind, editions=2, path=F, exclude=None):
    rs = [r for r in rows(kind, path) if r["edition"] != exclude]
    eds = list(dict.fromkeys(r["edition"] for r in rs))[-editions:]
    return [r for r in rs if r["edition"] in eds]


def most_used(kind, attr, editions=3, path=F, top=3):
    c = Counter(str(r["attrs"].get(attr)) for r in recent(kind, editions, path) if r["attrs"].get(attr))
    return [k for k, _ in c.most_common(top)]

"""Embedding cache + retrieval (Mac stays light: no local ML, no vector DB). Vectors come from a hosted API (llm.embed_images) and are cached FOREVER,
keyed by sha256(image bytes) + model + version, in knowledge/embeddings/<model>/ as index.jsonl (hash -> row) and vectors.npy. Only missing images are ever sent.
Embeddings INFORM similarity, diversity, novelty and reference retrieval. They never accept, reject or rank quality."""
import hashlib, json
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT / "knowledge" / "embeddings"
DEFAULT_MODEL = "google/gemini-embedding-2"
VERSION = "v1-768"


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


class Store:
    def __init__(self, model=DEFAULT_MODEL, version=VERSION, base=BASE):
        self.dir = Path(base) / (model.replace("/", "__") + "__" + version)
        self.idx_f, self.vec_f = self.dir / "index.jsonl", self.dir / "vectors.npy"
        self.keys, self.meta, self.vecs = [], {}, np.zeros((0, 0), dtype=np.float32)
        if self.idx_f.exists():
            rows = [json.loads(l) for l in self.idx_f.read_text().splitlines() if l.strip()]
            self.keys = [r["sha"] for r in rows]; self.meta = {r["sha"]: r for r in rows}
            self.vecs = np.load(self.vec_f)

    def add(self, items):
        """items: [(sha, vector, meta_dict)]. Unit-normalised; existing keys are never overwritten."""
        new = [(k, v, m) for k, v, m in items if k not in self.meta]
        if not new: return 0
        mat = np.array([v for _, v, _ in new], dtype=np.float32); mat /= np.linalg.norm(mat, axis=1, keepdims=True) + 1e-9
        self.vecs = mat if not self.keys else np.vstack([self.vecs, mat])
        for k, _, m in new: self.keys.append(k); self.meta[k] = {"sha": k, **m}
        self.dir.mkdir(parents=True, exist_ok=True)
        np.save(self.vec_f, self.vecs)
        self.idx_f.write_text("\n".join(json.dumps(self.meta[k]) for k in self.keys) + "\n")
        return len(new)

    def ensure(self, paths, embed_fn, meta_fn=lambda p: {}):
        """Embed only images not already cached. embed_fn(list_of_paths) -> list of vectors (e.g. llm.embed_images)."""
        todo = [(p, sha(p)) for p in paths]
        todo = [(p, h) for p, h in todo if h not in self.meta]
        if todo:
            vecs = embed_fn([p for p, _ in todo])
            self.add([(h, v, {"path": str(p), **meta_fn(p)}) for (p, h), v in zip(todo, vecs)])
        return len(todo)

    def vector(self, path):
        h = sha(path)
        return self.vecs[self.keys.index(h)] if h in self.meta else None

    def nearest(self, q, k=5, where=lambda meta: True, exclude=()):
        """Cosine top-k (filters applied BEFORE ranking). q: vector. Returns [(score, meta)]."""
        if not self.keys: return []
        q = np.asarray(q, dtype=np.float32); q = q / (np.linalg.norm(q) + 1e-9)
        ok = np.array([where(self.meta[x]) and x not in exclude for x in self.keys])
        if not ok.any(): return []
        sc = np.where(ok, self.vecs @ q, -2.0)
        top = np.argsort(-sc)[:k]
        return [(float(sc[i]), self.meta[self.keys[i]]) for i in top if ok[i]]

    def novelty(self, q, k=3):
        """1 - mean cosine to the k nearest cached items: how far this is from what we already hold. A note for judges, not a verdict."""
        n = self.nearest(q, k)
        return 1.0 - float(np.mean([s for s, _ in n])) if n else 1.0

    def diverse_subset(self, keys_or_vecs, n):
        """Greedy farthest-point selection over vectors (batch diversity). Returns indices."""
        V = np.asarray(keys_or_vecs, dtype=np.float32); V = V / (np.linalg.norm(V, axis=1, keepdims=True) + 1e-9)
        chosen = [0]
        d = 1 - V @ V[0]
        while len(chosen) < min(n, len(V)):
            i = int(np.argmax(d)); chosen.append(i); d = np.minimum(d, 1 - V @ V[i])
        return chosen

"""The versioned build graph: the single source of truth for an edition's creative work (plain files, no database).

  editions/<id>/store/<asset>/asset.json   {id, kind, parents, soft_parents, brief, brief_hash, head, status, rights, department}
  editions/<id>/store/<asset>/vNNN.json    immutable version record (+ the media file vNNN.<ext> beside it)
  editions/<id>/store/decisions.jsonl      append-only: every decision with its reason, targeting asset@vN

A version is stamped with the exact parent versions and brief hash it was built from. An asset is STALE when a stamp no longer matches its parents'
current heads or its own brief, so: resume = rebuild what is stale; targeted refinement = edit a brief and rebuild the stale descendants;
selective regeneration = mark an asset stale. Approvals bind to a CLOSURE HASH (the asset plus everything it was built from), so an unrelated
change never stales an approval and an in-place overwrite can never keep one. Three states per asset: accepted (internal), owner-approved,
commercially cleared (separate axes). Soft parents (e.g. the edition identity card) flag dependents for REVIEW instead of forcing a rebuild."""
import fcntl, hashlib, json, os, shutil, time
from pathlib import Path


def _h(*parts):
    return hashlib.sha256("|".join(str(p) for p in parts).encode()).hexdigest()[:16]


def _atomic(path, text):
    path = Path(path); tmp = path.with_name(path.name + f".{os.getpid()}.tmp")
    tmp.write_text(text); os.replace(tmp, path)


class Store:
    def __init__(self, edition_dir):
        self.root = Path(edition_dir) / "store"; self.root.mkdir(parents=True, exist_ok=True)
        self.dec = self.root / "decisions.jsonl"

    # ---------- low level
    def _lock(self):
        lk = open(self.root / ".lock", "w"); fcntl.flock(lk, fcntl.LOCK_EX); return lk

    def asset(self, aid):
        f = self.root / aid / "asset.json"
        return json.loads(f.read_text()) if f.exists() else None

    def ids(self):
        return sorted(p.parent.name for p in self.root.glob("*/asset.json"))

    def _save(self, a):
        (self.root / a["id"]).mkdir(parents=True, exist_ok=True); _atomic(self.root / a["id"] / "asset.json", json.dumps(a, indent=1))

    # ---------- assets and versions
    def put_asset(self, aid, kind, brief, parents=(), soft_parents=(), rights=None, department=None):
        """Create the asset or update its brief. A changed brief makes the asset (and so its descendants) stale; nothing is deleted."""
        lk = self._lock()
        try:
            a = self.asset(aid) or {"id": aid, "kind": kind, "head": None, "status": "pending", "created": time.time(), "rights": {}}
            changed = a.get("brief_hash") != _h(json.dumps(brief, sort_keys=True))
            a.update(kind=kind, brief=brief, brief_hash=_h(json.dumps(brief, sort_keys=True)), parents=list(parents), soft_parents=list(soft_parents), department=department or a.get("department"))
            if rights: a["rights"] = rights
            if changed and a.get("status") in ("accepted", "incomplete"): a["status"] = "pending"
            self._save(a); return a
        finally:
            lk.close()

    def add_version(self, aid, *, src=None, data=None, ext=".png", model="", tool="", cost=0.0, estimated=False, verdict=None, notes="", provenance=None, make_head=False):
        lk = self._lock()
        try:
            a = self.asset(aid); assert a, f"unknown asset {aid}"
            n = 1 + max([int(p.stem[1:]) for p in (self.root / aid).glob("v[0-9]*.json")] or [0])
            media = None
            if src is not None or data is not None:
                media = f"v{n:03d}{ext}"
                if data is not None: (self.root / aid / media).write_bytes(data)
                else: shutil.copyfile(src, self.root / aid / media)
            sha = hashlib.sha256((self.root / aid / media).read_bytes()).hexdigest() if media else None
            v = {"asset": aid, "n": n, "file": media, "sha": sha, "ts": time.time(), "brief_hash": a["brief_hash"],
                 "parent_stamp": {p: (self.head(p) or {}).get("n") for p in a.get("parents", [])},
                 "soft_stamp": {p: (self.head(p) or {}).get("n") for p in a.get("soft_parents", [])},
                 "model": model, "tool": tool, "cost": round(float(cost), 6), "estimated": bool(estimated), "verdict": verdict, "notes": notes, "provenance": provenance or {}}
            _atomic(self.root / aid / f"v{n:03d}.json", json.dumps(v, indent=1))
            if make_head or a["head"] is None: a["head"] = n
            self._save(a); return v
        finally:
            lk.close()

    def versions(self, aid):
        return [json.loads(p.read_text()) for p in sorted((self.root / aid).glob("v[0-9]*.json"))]

    def version(self, aid, n):
        f = self.root / aid / f"v{n:03d}.json"
        return json.loads(f.read_text()) if f.exists() else None

    def head(self, aid):
        a = self.asset(aid)
        return self.version(aid, a["head"]) if a and a.get("head") else None

    def path(self, aid, n=None):
        v = self.version(aid, n) if n else self.head(aid)
        return (self.root / aid / v["file"]) if v and v["file"] else None

    def set_head(self, aid, n, why, by="system"):
        lk = self._lock()
        try:
            a = self.asset(aid); assert self.version(aid, n), "no such version"
            prev = a["head"]; a["head"] = n; self._save(a)
        finally:
            lk.close()
        self.decide(f"{aid}@v{n}", "set_head", why, by=by, previous=prev); return a

    def set_status(self, aid, status, why=""):
        a = self.asset(aid); a["status"] = status; self._save(a)
        self.decide(aid, f"status:{status}", why)

    # ---------- graph
    def children(self, aid):
        return [i for i in self.ids() if aid in (self.asset(i).get("parents") or [])]

    def descendants(self, aid):
        out, todo = [], [aid]
        while todo:
            for c in self.children(todo.pop()):
                if c not in out: out.append(c); todo.append(c)
        return out

    def is_stale(self, aid):
        a = self.asset(aid); v = self.head(aid)
        if not a or not v: return True
        if v["brief_hash"] != a["brief_hash"]: return True
        return any(v["parent_stamp"].get(p) != (self.head(p) or {}).get("n") for p in a.get("parents", []))

    def needs_review(self, aid):
        """Soft parents (identity card etc.) changed since this version was built: review, do not force a rebuild."""
        a = self.asset(aid); v = self.head(aid)
        return bool(a and v and any(v["soft_stamp"].get(p) != (self.head(p) or {}).get("n") for p in a.get("soft_parents", [])))

    def stale(self):
        """Assets to rebuild, parents before children. An asset whose PARENT is itself stale is included (it will go stale once the parent rebuilds)."""
        ids = self.ids(); bad = {i for i in ids if self.is_stale(i)}
        for i in ids:
            if bad & set(self._ancestors(i)): bad.add(i)
        return [i for i in self.topo() if i in bad]

    def _ancestors(self, aid):
        out, todo = [], list(self.asset(aid).get("parents") or [])
        while todo:
            p = todo.pop()
            if p not in out and self.asset(p): out.append(p); todo += self.asset(p).get("parents") or []
        return out

    def topo(self):
        seen, order = set(), []
        def visit(i):
            if i in seen: return
            seen.add(i)
            for p in self.asset(i).get("parents") or []:
                if self.asset(p): visit(p)
            order.append(i)
        for i in self.ids(): visit(i)
        return order

    def mark_stale(self, aid, why):
        """Selective regeneration: force a rebuild by bumping the brief salt (history kept)."""
        a = self.asset(aid); a["brief_hash"] = _h(a["brief_hash"], time.time()); self._save(a); self.decide(aid, "mark_stale", why)

    def closure_hash(self, aid, _seen=None):
        a = self.asset(aid); v = self.head(aid)
        if not a or not v: return None
        _seen = _seen or set()
        if aid in _seen: return "cycle"
        _seen = _seen | {aid}
        fp = self.path(aid); sha = hashlib.sha256(fp.read_bytes()).hexdigest()[:16] if fp and fp.exists() else v["sha"]
        return _h(aid, sha, v["brief_hash"], a["brief_hash"], *[self.closure_hash(p, _seen) for p in sorted(a.get("parents") or []) if self.asset(p)])

    # ---------- decisions, approvals
    def decide(self, target, action, why="", by="system", **extra):
        row = {"ts": time.time(), "target": target, "action": action, "why": why, "by": by, **extra}
        lk = self._lock()
        try:
            with open(self.dec, "a") as f: f.write(json.dumps(row) + "\n")
        finally:
            lk.close()
        return row

    def decisions(self, target=None):
        if not self.dec.exists(): return []
        rows = []
        for l in self.dec.read_text().splitlines():
            try: r = json.loads(l)
            except ValueError: continue
            if target is None or r.get("target", "").split("@")[0] == target: rows.append(r)
        return rows

    def approve(self, aid, axis="creative", by="owner", note=""):
        """Approve the CURRENT head and everything it was built from. axis: 'creative' | 'commercial'."""
        ch = self.closure_hash(aid); assert ch, "nothing to approve"
        return self.decide(aid, f"approve:{axis}", note, by=by, closure=ch, version=self.asset(aid)["head"])

    def revoke(self, aid, axis="creative", by="owner", note=""):
        return self.decide(aid, f"revoke:{axis}", note, by=by)

    def approval_valid(self, aid, axis="creative"):
        last = None
        for r in self.decisions(aid):
            if r["action"] in (f"approve:{axis}", f"revoke:{axis}"): last = r
        return bool(last and last["action"].startswith("approve") and last["closure"] == self.closure_hash(aid))

    def state_of(self, aid):
        """killed | incomplete | pending | built | accepted | owner-approved | commercially-cleared."""
        a = self.asset(aid)
        if not a: return "unknown"
        if a["status"] in ("killed", "incomplete") or not a.get("head"): return a["status"] if a["status"] != "built" else "pending"
        if self.is_stale(aid): return "stale"
        if a["status"] == "held": return "held"       # an owner approval of held work is recorded in decisions, never presented as accepted
        if self.approval_valid(aid, "commercial"): return "commercially-cleared"
        if self.approval_valid(aid, "creative"): return "owner-approved"
        return "built" if a["status"] == "pending" else a["status"]     # held stays "held" even if owner-approved: see held_approved()

    # ---------- reporting
    def trace(self, aid, depth=0):
        a = self.asset(aid); v = self.head(aid)
        out = [{"asset": aid, "depth": depth, "head": a["head"], "model": v and v["model"], "tool": v and v["tool"], "cost": v and v["cost"], "versions": len(self.versions(aid))}]
        for p in a.get("parents") or []:
            if self.asset(p): out += self.trace(p, depth + 1)
        return out

    def cost_by_asset(self):
        """{asset: {'measured': usd, 'estimated': usd}} summed over ALL versions (rejected attempts included: they were paid for)."""
        out = {}
        for i in self.ids():
            c = out.setdefault(i, {"measured": 0.0, "estimated": 0.0})
            for v in self.versions(i): c["estimated" if v["estimated"] else "measured"] += v["cost"]
        return out

"""The editorial curator and the profile gate (owner mandate, Dec 2026). Agents decide; this module only shows them the real profile and executes what they decide.

ask(...)      one curator call: the profile as a follower sees it + annotated ids + each piece's purpose, 'what is lost without it' and blind notes.
              The curator may keep / replace (with a commission) / omit / re-present each piece, redirect or reject editions, and proposes two arrangements.
judge(...)    the independent profile critic (another model family) compares the curator's arrangements at phone size and full size; it may reject everything.
arrange(...)  validates an arrangement against the known tiles (unknown ids dropped, missing tiles appended, a Chapter Barrier kept as one row-aligned triple)."""
import json
from pathlib import Path
from . import crew, profile
from .build import BudgetExhausted

PIECE_VERDICTS = ("keep", "replace", "omit")
GUIDE = Path(__file__).resolve().parent.parent / "knowledge" / "research" / "editorial-curation.md"


def _guide():
    """Researched curation and sequencing practice (photo editors, magazines, photobooks, Instagram-native publications): craft knowledge to weigh, never a formula."""
    return ("\n\n# Curation craft (research; evidence to weigh, not rules)\n" + GUIDE.read_text()[:14000]) if GUIDE.exists() else ""
EDITION_VERDICTS = ("shortlist", "develop", "redirect", "reject")


def arrange(order, tiles, barrier_ids=()):
    """order: [tile ids] from an agent; tiles: {id: file}. Returns a valid [{"id","file"}] list."""
    seen, out = set(), []
    for i in order or []:
        if i in tiles and i not in seen: seen.add(i); out.append(i)
    out += [i for i in tiles if i not in seen]
    bar = [b for b in barrier_ids if b in tiles]
    if len(bar) == 3:                                        # the Barrier is one row: three panels, consecutive, starting a row
        rest = [i for i in out if i not in bar]; pos = min(out.index(b) for b in bar); pos -= pos % 3
        out = rest[:pos] + list(bar) + rest[pos:]
    return [{"id": i, "file": tiles[i]} for i in out]


def _notes(pieces):
    return {pid: {k: p.get(k) for k in ("edition", "purpose", "if_removed", "presentation", "medium", "tradition", "blind", "level") if p.get(k)} for pid, p in pieces.items()}


def ask(mode, pieces, tiles, outdir, edition, *, editions=None, context="", round_no=1, critic_note=""):
    """mode: 'proposals' (a season of previews) or 'edition' (one produced edition). pieces: {tile id: {edition, purpose, if_removed, presentation, blind, ...}} for tiles the curator controls;
    tiles: {tile id: file} for EVERYTHING on the profile (including neighbours the curator cannot change)."""
    v = profile.views(arrange(list(tiles), tiles), outdir, f"curator_r{round_no}")
    shape = ('{"profile": "prose on the whole grid", "pieces": {"<tile id>": {"verdict": "keep|replace|omit", "why": "...", "presentation": {"mode": "full_bleed|thin_border|framed|typographic", "signature": "none|small", "paper": "#hex", "caption": "framed only"}}}, '
             '"commission": [{"edition": "<edition id>", "replaces": "<tile id or null>", "purpose": "...", "if_removed": "...", "department": "photography|illustration|graphic|typographic", "presentation": {...}, '
             '"brief": {"prompt": "...", "medium": "...", "tradition": "...", "period": "...", "composition": "...", "texture": "...", "aspect": "4:5", "potential": "high|normal", "owner_refs": false}}], '
             + ('"editions": {"<edition id>": {"verdict": "shortlist|develop|redirect|reject", "why": "...", "redirect_note": "only if redirect: what the art direction must become"}}, ' if mode == "proposals" else '"edition": "prose on the edition as a whole", "replan": "empty, or a precise note if the plan itself must be rewritten", "reject": false, ')
             + '"arrangements": [["tile ids in profile order, top-left first"], ["a genuinely different second arrangement"]]}')
    task = (f"MODE: {mode}. Round {round_no}. Images: (1) the profile at phone size, (2) the same profile annotated with tile ids at full size. Tiles whose id starts with 'ref-' are the owner's approved reference editions (neighbours you cannot change). "
            + (f"The independent profile critic said: {critic_note}\n" if critic_note else "") + context
            + f"\nPIECES YOU CONTROL (purpose, what the art director says is lost without it, blind first-look notes): {json.dumps(_notes(pieces))[:9000]}\n"
            + (f"EDITIONS: {json.dumps(editions)[:4000]}\n" if editions else "") + f"Return JSON {shape}")
    r = crew.call("curator", task, images=[v["phone"], v["annotated"]], edition=edition, extra=_guide())
    r.setdefault("pieces", {}); r.setdefault("commission", []); r.setdefault("arrangements", [])
    for pid, d in list(r["pieces"].items()):
        if pid not in pieces or not isinstance(d, dict): r["pieces"].pop(pid); continue
        d["verdict"] = d.get("verdict") if d.get("verdict") in PIECE_VERDICTS else "keep"
    r["commission"] = [c for c in r["commission"] if isinstance(c, dict) and isinstance(c.get("brief"), dict) and (c["brief"].get("prompt") or (c.get("presentation") or {}).get("text"))][:6]
    if mode == "proposals":
        for eid, d in list((r.get("editions") or {}).items()):
            if not isinstance(d, dict): r["editions"].pop(eid); continue
            d["verdict"] = d.get("verdict") if d.get("verdict") in EDITION_VERDICTS else "develop"
    r["views"] = v
    return r


def judge(arrangements, tiles, outdir, edition, *, barrier_ids=(), context=""):
    """Independent profile gate over at least two arrangements. Returns the critic's verdict plus the rendered views."""
    arrs = [a for a in arrangements if a][:2] or [list(tiles)]
    if len(arrs) == 1: arrs.append(list(reversed(arrs[0])))       # a second plausible arrangement is always compared
    vs = [profile.views(arrange(a, tiles, barrier_ids), outdir, f"arrangement_{'ab'[k]}") for k, a in enumerate(arrs)]
    imgs = [vs[0]["phone"], vs[1]["phone"], vs[0]["annotated"], vs[1]["annotated"]]
    r = crew.call("profile_critic", "Images: arrangement A at phone size, arrangement B at phone size, then A and B annotated with tile ids. Tiles starting 'ref-' are the owner's approved reference editions. " + context, images=imgs, edition=edition, extra=_guide())
    r["views"] = vs; r["arrangements"] = arrs; r.setdefault("keep", []); r["reject_all"] = bool(r.get("reject_all")); return r

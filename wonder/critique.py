"""All critic calls in one place. Principles (owner + independent creative critique):
 * Critics RECOGNISE EXCELLENCE, not only defects: every verdict starts with the IDEA (KEEP / REPLACE / KILL) and a level; 'strong' or 'exceptional' requires quoted evidence (enforced here, not just requested).
 * Blind by construction: image critics receive images and discipline guidance only: never the premise, brief, version number, or words like 'revised/incumbent'.
 * Critics must be a different model family from the producer (avoid_family).
 * Everything here is ADVISORY until measured against owner labels; the ECD decides. Critics may conclude nothing is good enough.
 * Pairwise compare is HOLISTIC (which is the better piece overall) with a PROTECT check; an order flip is a TIE, never a pick."""
import re
from pathlib import Path
from . import crew
from .tools import sheet

ROOT = Path(__file__).resolve().parent.parent
GUIDES = ROOT / "knowledge" / "critic_guides"
LEVELS = ("weak", "competent", "strong", "exceptional")
IDEAS = ("KEEP", "REPLACE", "KILL")
BANNED = re.compile(r"\b(revised|revision|incumbent|candidate|previous version|v\d{1,3}|draft \d|attempt \d)\b", re.I)
TMP = ROOT / "state" / "tmp"


def guide(discipline):
    f = GUIDES / f"{discipline}.md"
    return "\n\n# Discipline guidance\n" + f.read_text() if f.exists() else ""


def blind_text(t):
    """Strip provenance words so a critic cannot be biased by 'this is the revised one'."""
    return BANNED.sub("", t or "")


def _img(path, name):
    return str(sheet.thumb(path, TMP / f"{name}_{abs(hash(str(path))) % 10**8}.jpg"))


def blind_read(image, *, edition=None, avoid_family=None):
    r = crew.call("blind_read", "Read this image as a stranger would.", images=[_img(image, "br")], edition=edition, avoid_family=avoid_family)
    r["stop_scroll"] = bool(r.get("stop_scroll")); r.setdefault("cliche", ""); r.setdefault("comprehension", "partial")
    return r


def blind_rank_key(b):
    """Deterministic ordering of blind reads: stop-scroll, no cliche, clearer comprehension."""
    return (b["stop_scroll"], not b["cliche"], {"clear": 2, "partial": 1, "none": 0}.get(b["comprehension"], 0))


def idea_verdict(images, discipline, *, edition=None, avoid_family=None, note=""):
    """Idea-first verdict. `note` may carry ONLY neutral facts (e.g. 'a set of 3 candidates'); never the brief. Evidence rule enforced in code."""
    images = [_img(i, "iv") for i in images]
    task = f"Discipline: {discipline}. Judge what is actually in the image(s). {blind_text(note)}\nBase rate: most work is competent; exceptional is rare."
    v = crew.call("idea_critic", task, images=images, edition=edition, extra=guide(discipline), avoid_family=avoid_family)
    v["idea"] = v.get("idea") if v.get("idea") in IDEAS else "REPLACE"
    v["level"] = v.get("level") if v.get("level") in LEVELS else "competent"
    ev = [e for e in (v.get("evidence") or []) if isinstance(e, str) and len(e.split()) >= 3]
    if v["level"] in ("strong", "exceptional") and len(ev) < 2:      # no quoted evidence of delight = capped at competent
        v["level"] = "competent"; v["capped"] = "fewer than two concrete pieces of evidence"
    v["evidence"], v["protect"], v["defects"] = ev, v.get("protect") or [], v.get("defects") or []
    return v


def compare(a_path, b_path, *, discipline, protect=(), focus="", edition=None, avoid_family=None, orders=2, model=None):
    """Holistic pairwise. Returns 'a' | 'b' | 'tie'. Both orders must agree for a winner (orders=1 for cheap tournaments)."""
    extra = guide(discipline)
    ask = ("Which is the better piece overall (originality, charm, beauty, appeal, execution)? " + (f"A specific change was intended: {blind_text(focus)}. Judge it as part of the whole, not alone. " if focus else "")
           + (f"These qualities are the piece's distinctive strengths and must survive: {'; '.join(protect)}. If the better-executed one lost them, say neither." if protect else ""))
    def one(x, y):
        r = crew.call("pairwise_judge", f"{ask}\nA is the first image, B the second.", images=[_img(x, "cmp"), _img(y, "cmp")], edition=edition, extra=extra, avoid_family=avoid_family, model=model)
        v = r.get("verdict"); return v if v in ("a", "b") else "neither"
    v1 = one(a_path, b_path)
    if orders == 1: return {"a": "a", "b": "b"}.get(v1, "tie")
    v2 = one(b_path, a_path)
    flip = {"a": "b", "b": "a", "neither": "neither"}[v2]
    return v1 if v1 == flip and v1 in ("a", "b") else "tie"


def contact_review(items, out, discipline, *, edition=None, avoid_family=None):
    sheet.contact_sheet(items, out)
    return crew.call("contact_critic", f"Discipline: {discipline}. Review this set. Ids are printed under each image.", images=[str(out)], edition=edition, extra=guide(discipline), avoid_family=avoid_family)


def fashion_review(items, out, *, edition=None, avoid_family=None):
    sheet.contact_sheet(items, out, cols=min(4, max(1, len(items))))
    return crew.call("fashion_critic", "Judge this range of products as a buyer. Ids are printed under each image.", images=[str(out)], edition=edition, extra=guide("apparel"), avoid_family=avoid_family)


def magazine_test(items, out, *, edition=None, avoid_family=None):
    sheet.contact_sheet(items, out, cols=4, cell=240)
    return crew.call("magazine_test", "This is the grid and storyboard of a publication. Ids are printed under each image.", images=[str(out)], edition=edition, extra=guide("edition"), avoid_family=avoid_family)

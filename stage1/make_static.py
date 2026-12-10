"""Build a self-contained static copy of the bake-off (web-sized JPEGs + index.html) in dist/bakeoff-1."""
import json
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
ED = ROOT / "editions" / "bakeoff-1"
D = ROOT / "dist" / "bakeoff-1"
(D / "img").mkdir(parents=True, exist_ok=True)
ed = json.loads((ED / "edition.json").read_text())


def conv(rel, maxedge=1280):
    src = ED / rel
    if src.suffix == ".svg":
        src = Path(str(src) + ".png")  # rasterised copy made during the run
    out = "img/" + Path(rel).stem + ".jpg"
    im = Image.open(src).convert("RGB")
    s = maxedge / max(im.size)
    if s < 1:
        im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    im.save(D / out, quality=84)
    return out


for c in ed["categories"]:
    if c["name"] == "vector_artwork":  # both outputs were saved to one filename (bug, now fixed): comparison invalid
        c["note"] = "INVALID TEST: a filename bug saved both Recraft outputs to the same file, so critics saw one image twice. Only one image survives. This is my bug, not a model result; the test must be rerun."
        c["candidates"] = c["candidates"][:1]
    for x in c["candidates"]:
        if x.get("file"):
            x["file"] = conv(x["file"], 1600 if c["name"] == "chapter_barrier" else 1100)
    if c.get("reference"):
        c["reference"] = conv(c["reference"])
page = (ROOT / "stage1" / "static_template.html").read_text().replace("__DATA__", json.dumps(ed))
(D / "index.html").write_text(page)
print(round(sum(f.stat().st_size for f in D.rglob("*") if f.is_file()) / 1e6, 1), "MB,", len(list((D / "img").iterdir())), "images")

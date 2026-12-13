import json, sys, itertools
from pathlib import Path
from PIL import Image
W = Path("/Users/james/Desktop/ClaudeStuff/Wonder"); Q = Path(sys.argv[1]) / "editions"
E = W / "editions/edition-002/store"
real = {"a": ["mood_P005_1_3", "mood_P005_2_2", "mood_P005_1_1", "mood_P005_2_1", "mood_P005_1_0", "mood_P005_1_2"],
        "b": ["mood_P006_0_2", "mood_P006_2_1", "mood_P006_2_3", "mood_P006_1_0", "mood_P006_0_1", "mood_P006_1_1"],
        "c": ["mood_P003_0_1", "mood_P003_1_0", "mood_P003_0_0", "mood_P003_1_1", "mood_P003_2_0", "mood_P003_2_1"]}
prod = [W / "editions/stage2-pitches/assets/S24_v2_product.jpg", W / "editions/stage2-pitches/assets/S24_product.jpg"]
names = {"a": ("The Club Sleeper", "P005"), "b": ("The Ocean Limited", "P006"), "c": ("The Daily Loaf", "P003")}
src = json.load(open(W / "editions/edition-002/edition.json"))["proposals"]
for d in Q.iterdir():
    k = d.name.split("-")[2]; pics = [E / r / "v001.png" for r in real[k] if (E / r / "v001.png").exists()]
    cyc = itertools.cycle(pics)
    for f in sorted([*d.glob("assets/**/*"), *d.glob("store/**/*"), *d.glob("profile/*"), *d.glob("manufacturing/**/*")]):
        if f.suffix.lower() not in (".png", ".jpg") : continue
        im = Image.open(f); size = im.size
        s = prod[0] if "tee" in str(f) or "mockup" in f.name else next(cyc)
        r = Image.open(s).convert("RGB"); r = r.resize(size) if abs(r.width / r.height - size[0] / size[1]) < .05 else r.crop(_ := (0, 0, r.width, r.height)).resize(size)
        r.save(f)
    title, pid = names[k]; p = next(x for x in src if x["id"] == pid)
    for fn in ("edition.json", "draft.json"):
        j = json.loads((d / fn).read_text())
        txt = json.dumps(j).replace("FIXTURE proposal " + k.upper(), title).replace("[FIXTURE] FIXTURE premise " + "123"["abc".index(k)], p["premise"])
        (d / fn).write_text(txt)
print("ok")

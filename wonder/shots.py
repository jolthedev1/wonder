"""Design evidence: real screenshots of HQ and the storefront preview at iPhone and desktop sizes, with the Mac's Google Chrome in headless mode.
No dependency beyond Chrome. Used by Claude Code (and anyone) to look at the actual screens before claiming a design works (docs/design/README.md).

  python -m wonder.shots                                     the standard set -> docs/design/screenshots/<label>/
  python -m wonder.shots --label after --only hq             just HQ
  python -m wonder.shots --url http://127.0.0.1:8777/shop/ --sizes iphone15,desktop

HQ must be running (python -m wonder.server or wonder.dev). Pages are given time to fetch their data (virtual time budget) before capture."""
import argparse, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
SIZES = {"se": (375, 667), "iphone15": (393, 852), "promax": (430, 932), "desktop": (1440, 900)}
BASE = "http://127.0.0.1:8777"
HQ = {"today": "/", "studio": "/#/studio", "editions": "/#/editions", "shop-tab": "/#/shop", "more": "/#/more", "edition": "/#/e/edition-002", "edition-pieces": "/#/e/edition-002/pieces"}
SHOP = {"store-home": "/shop/", "store-archive": "/shop/pages/archive", "store-collection": "/shop/collections/all", "store-journal": "/shop/blogs/journal",
        "store-password": "/shop/password", "store-search": "/shop/search?q=cap",
        "store-product": "/shop/products/the-club-sleeper-tee", "store-edition": "/shop/editions/the-club-sleeper", "store-article": "/shop/blogs/journal/the-club-sleeper", "store-about": "/shop/pages/about", "store-cart": "/shop/cart"}


def shoot(url, out, size, tall=False, wait_ms=6000):
    """Phones are rendered inside a same-origin frame of the exact width (headless Chrome will not make a window narrower than ~500px)."""
    import urllib.parse
    w, h = SIZES[size]; out.parent.mkdir(parents=True, exist_ok=True); h = h * 4 if tall else h
    if size != "desktop":
        origin = "/".join(url.split("/")[:3]); url = f"{origin}/frame.html?w={w}&h={h}&src=" + urllib.parse.quote(url[len(origin):] or "/", safe="")
    mobile = ["--user-agent=Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1"] if size != "desktop" else []
    cmd = [CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=2", f"--window-size={max(w, 520)},{h}",
           f"--virtual-time-budget={wait_ms}", f"--screenshot={out}", *mobile, url]
    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=90)
    if not out.exists(): return None
    from PIL import Image                                   # phones: crop to the exact frame; everything is kept as compact JPEG for the repo
    im = Image.open(out).convert("RGB"); im = im.crop((0, 0, w * 2, h * 2)) if size != "desktop" else im
    if im.width > 1600: im.thumbnail((1600, 20000))
    jpg = out.with_suffix(".jpg"); im.save(jpg, quality=78, optimize=True); out.unlink(); return jpg


def main(argv=None):
    a = argparse.ArgumentParser(); a.add_argument("--label", default="current"); a.add_argument("--only", choices=["hq", "shop"]); a.add_argument("--url")
    a.add_argument("--sizes", default="iphone15,desktop"); a.add_argument("--tall", action="store_true"); a.add_argument("--base", default=BASE)
    o = a.parse_args(argv); dest = ROOT / "docs" / "design" / "screenshots" / o.label; made = []
    pages = {"page": o.url} if o.url else {**({} if o.only == "shop" else HQ), **({} if o.only == "hq" else SHOP)}
    for name, path in pages.items():
        for size in o.sizes.split(","):
            url = path if path.startswith("http") else o.base + path
            f = shoot(url, dest / f"{name}-{size}{'-tall' if o.tall else ''}.png", size, o.tall)
            if f: made.append(str(f.relative_to(ROOT)))
    print("\n".join(made)); return made


if __name__ == "__main__":
    sys.exit(0 if main() else 1)

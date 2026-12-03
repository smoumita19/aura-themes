"""Prepare Retro Girly-style pixel icons (white bg punched to PNG)."""

from __future__ import annotations

import shutil
from collections import deque
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
DST = ROOT / "aurathemes" / "assets" / "pixel"
SRC = Path(
    r"C:\Users\Moumita\.cursor\projects\c-Users-Moumita-Downloads-aura-themes-aura-themes\assets"
)

# generated filename stem -> character key
MAP = {
    "pixel-docs": "keeper",
    "pixel-download": "lantern",
    "pixel-music": "tanuki",
    "pixel-video": "cat",
    "pixel-pictures": "kitsune",
    "pixel-games": "ninja",
    "pixel-work": "owl",
    "pixel-projects": "carpenter",
}


def near_white(r, g, b, thresh=238):
    return r >= thresh and g >= thresh and b >= thresh and abs(r - g) < 20 and abs(g - b) < 20


def punch(im: Image.Image) -> Image.Image:
    im = im.convert("RGBA")
    w, h = im.size
    px = im.load()
    bg = [[False] * w for _ in range(h)]
    q = deque()

    def push(x, y):
        if 0 <= x < w and 0 <= y < h and not bg[y][x]:
            r, g, b, _ = px[x, y]
            if near_white(r, g, b):
                bg[y][x] = True
                q.append((x, y))

    for x in range(w):
        push(x, 0)
        push(x, h - 1)
    for y in range(h):
        push(0, y)
        push(w - 1, y)
    while q:
        x, y = q.popleft()
        for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
            push(nx, ny)

    out = im.copy()
    op = out.load()
    for y in range(h):
        for x in range(w):
            if bg[y][x]:
                r, g, b, _ = px[x, y]
                op[x, y] = (r, g, b, 0)
    return out


def main():
    DST.mkdir(parents=True, exist_ok=True)
    for stem, key in MAP.items():
        src = None
        for ext in (".jpg", ".png", ".jpeg"):
            p = SRC / f"{stem}{ext}"
            if p.exists():
                src = p
                break
        if not src:
            print("MISSING", stem)
            continue
        out = DST / f"{key}.png"
        punch(Image.open(src)).save(out)
        print("ok", key, "<-", src.name)


if __name__ == "__main__":
    main()

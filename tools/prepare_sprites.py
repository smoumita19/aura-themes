"""Copy generated chibi JPGs and punch out white backgrounds to PNG.

Uses flood-fill from the image edges so pastel skin/hair highlights are kept.
"""

from __future__ import annotations

import shutil
from collections import deque
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
DST = ROOT / "aurathemes" / "assets" / "characters"
SRC_DIRS = [
    Path(r"C:\Users\Moumita\.cursor\projects\c-Users-Moumita-Downloads-aura-themes-aura-themes\assets"),
    ROOT / "assets",
]
NAMES = ["keeper", "lantern", "tanuki", "cat", "kitsune", "ninja", "owl", "carpenter"]


def find_src(name: str) -> Path | None:
    for d in SRC_DIRS:
        for ext in (".jpg", ".jpeg", ".png", ".webp"):
            p = d / f"{name}{ext}"
            if p.exists():
                return p
    return None


def _near_white(r, g, b, thresh: int = 238) -> bool:
    return r >= thresh and g >= thresh and b >= thresh and abs(r - g) < 18 and abs(g - b) < 18


def punch_white(im: Image.Image) -> Image.Image:
    im = im.convert("RGBA")
    w, h = im.size
    px = im.load()
    bg = [[False] * w for _ in range(h)]
    q: deque[tuple[int, int]] = deque()

    def try_push(x, y):
        if 0 <= x < w and 0 <= y < h and not bg[y][x]:
            r, g, b, _ = px[x, y]
            if _near_white(r, g, b):
                bg[y][x] = True
                q.append((x, y))

    for x in range(w):
        try_push(x, 0)
        try_push(x, h - 1)
    for y in range(h):
        try_push(0, y)
        try_push(w - 1, y)

    while q:
        x, y = q.popleft()
        for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
            try_push(nx, ny)

    # Soft fringe: lower alpha for near-white neighbors of background
    out = im.copy()
    op = out.load()
    for y in range(h):
        for x in range(w):
            if bg[y][x]:
                r, g, b, _ = px[x, y]
                op[x, y] = (r, g, b, 0)
            else:
                # Feather edge: if adjacent to bg and fairly light, soften
                r, g, b, a = px[x, y]
                if _near_white(r, g, b, thresh=220):
                    touch = False
                    for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                        if 0 <= nx < w and 0 <= ny < h and bg[ny][nx]:
                            touch = True
                            break
                    if touch:
                        whiteness = (r + g + b) / 3
                        alpha = int(max(0, min(255, (245 - whiteness) * 12)))
                        op[x, y] = (r, g, b, alpha)
    return out


def main():
    DST.mkdir(parents=True, exist_ok=True)
    for name in NAMES:
        src = find_src(name)
        if not src:
            print("MISSING", name)
            continue
        raw = DST / f"{name}{src.suffix.lower()}"
        shutil.copy2(src, raw)
        out = DST / f"{name}.png"
        punch_white(Image.open(src)).save(out)
        print("ok", name, "->", out.name)


if __name__ == "__main__":
    main()

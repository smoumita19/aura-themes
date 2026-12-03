"""Painted chibi sprites on retro-girly / pixel-cute folder chrome."""

from __future__ import annotations

import math
from functools import lru_cache
from pathlib import Path

from PIL import Image

from .draw import WHITE, Canvas, Frame, mix, soft_shade, sparkle, wave

ASSETS = Path(__file__).resolve().parent / "assets" / "characters"

# Soft girly tint so wallpaper colors stay, but lean pastel
PINK = (255, 170, 198)
LAVENDER = (198, 170, 230)
CREAM = (255, 244, 236)


@lru_cache(maxsize=16)
def load_sprite(name: str) -> Image.Image | None:
    path = ASSETS / f"{name}.png"
    if not path.exists():
        return None
    return Image.open(path).convert("RGBA")


def _pastel(t):
    """Lean theme colors toward soft girly pastels."""
    return {
        **t,
        "back": mix(t["back"], LAVENDER, 0.35),
        "front": mix(t["front"], PINK, 0.4),
        "front_hi": mix(t["front_hi"], (255, 220, 235), 0.45),
        "glow": mix(t["glow"], PINK, 0.35),
        "accent": mix(t["accent"], PINK, 0.45),
        "accent_light": mix(t.get("accent_light", PINK), CREAM, 0.35),
    }


def _heart(c: Canvas, x, y, s, color):
    """Tiny chunky heart."""
    c.circle(x - s * 0.35, y - s * 0.15, s * 0.45, color, line=False)
    c.circle(x + s * 0.35, y - s * 0.15, s * 0.45, color, line=False)
    c.poly([
        (x - s * 0.85, y - s * 0.05),
        (x, y + s * 0.95),
        (x + s * 0.85, y - s * 0.05),
    ], color, line=False)


def _bow(c: Canvas, cx, cy, t):
    """Pixel-cute bow like the retro girly folder reference."""
    ribbon = mix(PINK, t["accent"], 0.25)
    dark = mix(ribbon, t["ink"], 0.2)
    lite = mix(ribbon, WHITE, 0.35)
    # Left loop
    c.ellipse(cx - 16, cy, 16, 12, ribbon)
    soft_shade(c, cx - 18, cy - 2, 8, 5, lite)
    # Right loop
    c.ellipse(cx + 16, cy, 16, 12, ribbon)
    soft_shade(c, cx + 14, cy - 2, 8, 5, lite)
    # Center knot
    c.rrect(cx - 8, cy - 8, 16, 16, 4, dark)
    c.rrect(cx - 5, cy - 5, 10, 10, 3, lite, line=False)
    # Tails
    c.poly([(cx - 6, cy + 6), (cx - 22, cy + 22), (cx - 2, cy + 12)], ribbon)
    c.poly([(cx + 6, cy + 6), (cx + 22, cy + 22), (cx + 2, cy + 12)], ribbon)


def folder_back(c: Canvas, t, name: str = "keeper"):
    """Chunky retro-girly folder body (behind the character)."""
    t = _pastel(t)
    back = t["back"]
    deep = mix(back, t["ink"], 0.18)
    lite = mix(back, WHITE, 0.22)
    well = mix(CREAM, back, 0.2)

    # Chunky ground shadow
    c.rrect(36, 228, 184, 16, 8, mix(t["ink"], back, 0.5), line=False)

    # Tab — blocky, readable as a folder
    c.rrect(28, 46, 112, 44, 10, back)
    c.rrect(28, 70, 112, 20, 0, back, line=False)
    soft_shade(c, 80, 56, 36, 10, lite)
    # Little heart on the tab
    _heart(c, 118, 62, 7, mix(PINK, WHITE, 0.1))

    # Main back panel (chunkier corners)
    c.rrect(16, 76, 224, 150, 18, back)
    # Inner cream well
    c.rrect(28, 90, 200, 108, 12, well, line=False)
    soft_shade(c, 128, 100, 90, 14, mix(well, deep, 0.3))
    # Soft dotted “pixel” row
    for x in range(44, 220, 18):
        c.circle(x, 158, 2.2, mix(well, PINK, 0.25), line=False)


def folder_front(c: Canvas, t):
    """Chunky pocket with a big cute bow (retro girly)."""
    t = _pastel(t)
    front = t["front"]
    hi = mix(t["front_hi"], WHITE, 0.35)
    deep = mix(front, t["ink"], 0.12)
    cream = mix(CREAM, front, 0.15)

    # Lower pocket so chibi shows
    c.rrect(14, 168, 228, 80, 16, front)
    # Cream lip
    c.rrect(24, 176, 208, 12, 6, cream, line=False)
    c.line([(28, 180), (228, 180)], color=hi, w=3.2)
    # Soft belly shade
    soft_shade(c, 128, 214, 70, 14, mix(front, WHITE, 0.2))
    soft_shade(c, 128, 234, 78, 10, deep)
    # Big center bow (the signature of the reference folder)
    _bow(c, 128, 204, t)
    # Corner hearts
    _heart(c, 40, 220, 5, mix(PINK, WHITE, 0.15))
    _heart(c, 216, 220, 5, mix(PINK, WHITE, 0.15))


def paste_sprite(base: Image.Image, name: str, f: Frame, size: int = 200) -> Image.Image:
    sprite = load_sprite(name)
    if sprite is None:
        return base
    sp = sprite.copy()
    bbox = sp.getbbox()
    if bbox:
        sp = sp.crop(bbox)

    breathe = 1.0 + 0.03 * math.sin(f.phase * 2 * math.pi)
    dim = max(8, int(round(size * breathe)))
    sp.thumbnail((dim, dim), Image.LANCZOS)
    tilt = 3.5 * math.sin(f.phase * 2 * math.pi + 0.4)
    sp = sp.rotate(-tilt, resample=Image.BICUBIC, expand=True)

    scale = base.size[0] / 256
    x = (base.size[0] - sp.size[0]) // 2 + int(round(f.sway * scale))
    y = int(round(8 * scale + f.bob * scale))
    out = base.copy()
    out.alpha_composite(sp, (max(0, x), max(0, y)))
    return out


def _fx_layer(t, f: Frame) -> Image.Image:
    t = _pastel(t)
    c = Canvas(256, 3, ink=mix(t["ink"], (110, 68, 60), 0.5), line_width=2.2)
    for i, (amp, spd, base_a, r0) in enumerate((
        (76, 1.0, 0.0, 7),
        (68, 1.25, 0.35, 5),
    )):
        ang = (f.phase * spd + base_a) * 2 * math.pi
        sx = 128 + amp * math.cos(ang)
        sy = 86 + 24 * math.sin(ang * 1.3) + wave(f.phase, 3, 1.2, i * 0.2)
        sparkle(c, sx, sy, r0 + 2 * abs(wave(f.phase, 1, 1.4, i * 0.2)),
                mix(PINK, WHITE, 0.35))
        if i == 0:
            _heart(c, sx + 18, sy - 10, 4, mix(PINK, WHITE, 0.2))
    return c.finish(256)


def draw_character(c: Canvas, t, f: Frame, name: str) -> Image.Image:
    """Retro-girly folder + painted chibi. Returns a 256 RGBA image."""
    folder_back(c, t, name=name)
    back = c.finish(256)
    with_char = paste_sprite(back, name, f, size=198)

    front_c = Canvas(256, c.k, ink=c.ink, line_width=c.lw)
    folder_front(front_c, t)
    with_char.alpha_composite(front_c.finish(256))
    with_char.alpha_composite(_fx_layer(t, f))
    return with_char

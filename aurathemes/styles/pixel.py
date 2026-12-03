"""Pixel style — Retro Girly sprites, wallpaper-recolored, NEAREST fit."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw

from ..draw import WHITE, Frame, mix
from .common import draw_generic_folder_fill, draw_motif_fill, fit_nearest, theme_colors

PIXEL_DIR = Path(__file__).resolve().parent.parent / "assets" / "pixel"


@lru_cache(maxsize=16)
def _load_pixel_icon(name: str) -> Image.Image | None:
    path = PIXEL_DIR / f"{name}.png"
    if not path.exists():
        return None
    return Image.open(path).convert("RGBA")


def _tint_pixel(im: Image.Image, theme) -> Image.Image:
    """Remap Retro Girly pinks/purples/creams onto wallpaper theme colors."""
    warm = theme["glow"]
    warm2 = theme["front"]
    cool = theme["accent"]
    cool2 = theme["accent_light"]
    cream_t = mix(WHITE, theme["front_hi"], 0.35)
    ink = theme["ink"]
    mark = theme["mark"]

    out = im.copy()
    px = out.load()
    w, h = out.size
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a < 8:
                continue
            luma = (r + g + b) / 3.0
            if luma < 58:
                t = 0.6
                px[x, y] = (
                    int(r + (ink[0] - r) * t),
                    int(g + (ink[1] - g) * t),
                    int(b + (ink[2] - b) * t),
                    a,
                )
                continue

            mx = max(r, g, b)
            mn = min(r, g, b)
            sat = 0 if mx == 0 else (mx - mn) / mx

            if sat < 0.22 or luma > 210:
                tgt = cream_t if luma > 170 else mix(cream_t, warm2, 0.25)
                t = 0.7
            elif r >= b + 12 and r >= g - 5:
                tgt = mix(warm, warm2, 0.35 if luma > 160 else 0.15)
                if luma > 180:
                    tgt = mix(tgt, WHITE, 0.35)
                elif luma < 120:
                    tgt = mix(tgt, warm2, 0.4)
                t = 0.82
            elif b >= r - 5 and b >= g - 10:
                tgt = mix(cool, cool2, 0.45 if luma > 160 else 0.15)
                if luma > 180:
                    tgt = mix(tgt, WHITE, 0.3)
                t = 0.82
            elif g >= r - 5 and g >= b:
                tgt = mix(mark, cool2, 0.4)
                t = 0.7
            else:
                tgt = mix(warm, cool, 0.5)
                t = 0.65

            px[x, y] = (
                int(r + (tgt[0] - r) * t),
                int(g + (tgt[1] - g) * t),
                int(b + (tgt[2] - b) * t),
                a,
            )
    return out


def render(name: str, theme, frame: Frame, kind: str = "character") -> Image.Image:
    base = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    d = ImageDraw.Draw(base)
    colors = theme_colors(theme)

    if kind == "app":
        from ..apps import draw_app
        draw_app(d, name, 128, 128, colors, outline=False)
        bbox = base.getbbox()
        if bbox:
            sp = fit_nearest(base.crop(bbox), 240)
            base = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
            x = (256 - sp.size[0]) // 2
            y = (256 - sp.size[1]) // 2
            base.alpha_composite(sp, (x, y))
        return base

    if kind == "folder" or name == "folder":
        draw_generic_folder_fill(d, theme, cx=128, cy=120)
        bbox = base.getbbox()
        if bbox:
            sp = fit_nearest(base.crop(bbox), 240)
            base = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
            base.alpha_composite(sp, ((256 - sp.size[0]) // 2, (256 - sp.size[1]) // 2))
        return base

    sprite = _load_pixel_icon(name)
    if sprite is None:
        draw_motif_fill(d, name, 128, 128, colors)
        bbox = base.getbbox()
        if bbox:
            sp = fit_nearest(base.crop(bbox), 240)
            base = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
            base.alpha_composite(sp, ((256 - sp.size[0]) // 2, (256 - sp.size[1]) // 2))
        return base

    sp = sprite.copy()
    bbox = sp.getbbox()
    if bbox:
        sp = sp.crop(bbox)
    sp = _tint_pixel(sp, theme)
    sp = fit_nearest(sp, 248)
    x = (256 - sp.size[0]) // 2 + int(round(frame.sway * 0.35))
    y = (256 - sp.size[1]) // 2 + int(round(frame.bob * 0.3))
    base.alpha_composite(sp, (max(0, x), max(0, y)))
    return base

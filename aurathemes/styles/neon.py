"""Neon style — outline-only tubes with L→R gradient (empty interior)."""

from __future__ import annotations

import math

from PIL import Image, ImageDraw, ImageFilter

from ..draw import WHITE, Frame, mix
from .common import (
    draw_folder_outline,
    draw_generic_folder_outline,
    draw_motif_outline,
    gradient_mask,
)


def _neon_pair(theme):
    """Left (cool tube) / right (warm tube) — push apart so neon ≠ glass."""
    left = mix(theme["accent_light"], (80, 240, 255), 0.55)
    left = mix(left, WHITE, 0.2)
    right = mix(theme["glow"], (255, 60, 200), 0.45)
    right = mix(right, theme["mark"], 0.15)
    return left, right


def render(name: str, theme, frame: Frame, kind: str = "character") -> Image.Image:
    """Strict outline neon — empty interior (unlike glass which is frosted fill)."""
    pulse = 0.5 + 0.5 * math.sin(frame.phase * 2 * math.pi)
    left, right = _neon_pair(theme)

    stroke = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    sd = ImageDraw.Draw(stroke)
    white = (255, 255, 255, 255)
    if kind == "app":
        from ..apps import draw_app
        colors = {"accent": white, "glow": white, "ink": white, "cream": white}
        draw_app(sd, name, 128, 128, colors, outline=True)
    elif kind == "folder" or name == "folder":
        draw_generic_folder_outline(sd, white, width=5)
    else:
        draw_folder_outline(sd, white, width=5)
        draw_motif_outline(sd, name, 128, 132, white, width=5)

    alpha = stroke.getchannel("A").filter(ImageFilter.MaxFilter(3))
    core = gradient_mask(alpha, left, right)

    soft = alpha.filter(ImageFilter.GaussianBlur(5)).point(lambda a: int(a * (0.35 + 0.12 * pulse)))
    mid = alpha.filter(ImageFilter.GaussianBlur(2)).point(lambda a: int(a * 0.55))
    out = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    out.alpha_composite(gradient_mask(soft, left, right))
    out.alpha_composite(gradient_mask(mid, mix(left, WHITE, 0.25), mix(right, WHITE, 0.2)))
    out.alpha_composite(core)

    flares = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    fd = ImageDraw.Draw(flares)
    hot = mix(left, WHITE, 0.7)
    for x, y, r in ((48, 52, 3 + pulse), (58, 68, 2), (210, 70, 2), (40, 200, 2)):
        fd.ellipse([x - r, y - r, x + r, y + r], fill=hot + (255,))
    out.alpha_composite(flares.filter(ImageFilter.GaussianBlur(1.0)))
    out.alpha_composite(flares)
    return out

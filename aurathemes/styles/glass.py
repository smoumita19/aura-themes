"""Glass style — frosted translucent fill + sparkles."""

from __future__ import annotations

import math

from PIL import Image, ImageDraw, ImageFilter

from ..draw import WHITE, Canvas, Frame, mix, sparkle
from .common import draw_motif_fill, heart


def _glass_shell(theme, frame: Frame, rounded_tile: bool = False) -> tuple[Image.Image, dict]:
    """Frosted glass bloom + body — cooler / more translucent than hybrid stickers."""
    pulse = 0.5 + 0.5 * math.sin(frame.phase * 2 * math.pi)
    base = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    cool = mix(mix(theme["accent"], theme["accent_light"], 0.45), (140, 210, 255), 0.35)
    warm = mix(mix(theme["glow"], theme["front"], 0.35), (180, 140, 255), 0.25)
    rim = mix(mix(cool, WHITE, 0.65), (200, 240, 255), 0.35)
    star_c = mix(theme["mark"], (255, 220, 140), 0.4)

    bloom = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    bd = ImageDraw.Draw(bloom)
    bd.rounded_rectangle([14, 24, 242, 234], radius=40,
                         fill=mix(cool, warm, 0.45) + (int(100 + 45 * pulse),))
    bd.ellipse([24, 32, 150, 150], fill=cool + (90,))
    bd.ellipse([130, 110, 246, 236], fill=warm + (75,))
    base.alpha_composite(bloom.filter(ImageFilter.GaussianBlur(20)))

    shell = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    fd = ImageDraw.Draw(shell)
    body = mix(mix(cool, warm, 0.45), WHITE, 0.2)
    if rounded_tile:
        fd.rounded_rectangle([40, 40, 216, 216], radius=48, fill=body + (145,))
        fd.rounded_rectangle([56, 52, 200, 110], radius=28, fill=mix(WHITE, rim, 0.45) + (120,))
        fd.rounded_rectangle([40, 40, 216, 216], radius=48, outline=rim + (240,), width=4)
    else:
        fd.rounded_rectangle([40, 40, 128, 72], radius=14, fill=body + (130,))
        fd.rounded_rectangle([36, 60, 220, 214], radius=28, fill=body + (150,))
        fd.rounded_rectangle([48, 70, 208, 118], radius=20, fill=mix(WHITE, rim, 0.45) + (120,))
        fd.ellipse([60, 140, 200, 220], fill=mix(warm, cool, 0.35) + (50,))
        fd.rounded_rectangle([36, 60, 220, 214], radius=28, outline=rim + (245,), width=4)
        fd.rounded_rectangle([40, 40, 128, 72], radius=14, outline=rim + (210,), width=3)
        fd.arc([44, 66, 212, 120], 200, 340, fill=mix(WHITE, cool, 0.35) + (200,), width=3)
    base.alpha_composite(shell)

    meta = {"cool": cool, "warm": warm, "rim": rim, "star_c": star_c, "pulse": pulse}
    return base, meta


def _glass_sparkles(base, theme, meta):
    c = Canvas(256, 2, ink=theme["ink"], line_width=2)
    pulse = meta["pulse"]
    sparkle(c, 198, 52, 11 + 3 * pulse, mix(meta["star_c"], WHITE, 0.25))
    sparkle(c, 58, 168, 7 + 2 * pulse, mix(meta["rim"], WHITE, 0.4))
    sparkle(c, 200, 188, 5, mix(meta["warm"], WHITE, 0.45))
    sparkle(c, 72, 88, 4, mix(meta["cool"], WHITE, 0.5))
    base.alpha_composite(c.finish(256))
    return base


def render(name: str, theme, frame: Frame, kind: str = "character") -> Image.Image:
    is_app = kind == "app"
    base, meta = _glass_shell(theme, frame, rounded_tile=is_app)
    cool, warm = meta["cool"], meta["warm"]
    colors = {
        "accent": mix(theme["accent"], cool, 0.3),
        "glow": mix(theme["glow"], warm, 0.25),
        "ink": mix(theme["ink"], (30, 40, 80), 0.35),
        "cream": mix(WHITE, theme["front_hi"], 0.2),
    }
    motif = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    md = ImageDraw.Draw(motif)
    cy = 128 + int(round(frame.bob * 0.15))
    if is_app:
        from ..apps import draw_app
        draw_app(md, name, 128, cy, colors, outline=False)
    elif kind == "folder" or name == "folder":
        heart(md, 128, cy + 8, 22, colors["glow"], colors["ink"])
    else:
        draw_motif_fill(md, name, 128, cy, colors)
    base.alpha_composite(motif.filter(ImageFilter.GaussianBlur(0.6)))
    return _glass_sparkles(base, theme, meta)

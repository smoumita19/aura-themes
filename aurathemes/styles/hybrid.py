"""Hybrid style — painted chibi + bow folder; apps = cream sticker (not glass)."""

from __future__ import annotations

from PIL import Image, ImageDraw, ImageFilter

from ..draw import WHITE, Canvas, Frame, mix
from .. import sprites


def _hybrid_app_sticker(name: str, theme, frame: Frame) -> Image.Image:
    """Warm paper sticker for apps — must NOT reuse the glass tile."""
    ink = mix(theme["ink"], (110, 68, 60), 0.5)
    cream = mix((255, 244, 236), theme["front_hi"], 0.35)
    pink = mix((255, 170, 198), theme["front"], 0.4)
    lav = mix((220, 190, 230), theme["accent"], 0.35)

    base = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    shadow = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.rounded_rectangle([28, 36, 228, 230], radius=36, fill=mix(ink, pink, 0.4) + (55,))
    base.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(10)))

    plate = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    pd = ImageDraw.Draw(plate)
    pd.rounded_rectangle([32, 32, 224, 224], radius=32, fill=cream + (255,))
    pd.rounded_rectangle([40, 40, 216, 100], radius=22, fill=mix(cream, WHITE, 0.5) + (255,))
    pd.rounded_rectangle([32, 32, 224, 224], radius=32, outline=mix(ink, pink, 0.25) + (200,), width=5)
    bow = mix(pink, lav, 0.35)
    pd.ellipse([98, 48, 122, 72], fill=bow)
    pd.ellipse([134, 48, 158, 72], fill=bow)
    pd.rounded_rectangle([120, 52, 136, 68], radius=4, fill=mix(bow, ink, 0.15))
    base.alpha_composite(plate)

    motif = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    md = ImageDraw.Draw(motif)
    from ..apps import draw_app
    draw_app(md, name, 128, 140 + int(round(frame.bob * 0.1)), {
        "accent": mix(theme["accent"], lav, 0.3),
        "glow": mix(theme["glow"], pink, 0.35),
        "ink": ink,
        "cream": cream,
    })
    base.alpha_composite(motif)
    return base


def render(name: str, theme, frame: Frame, kind: str = "character") -> Image.Image:
    ink = mix(theme["ink"], (110, 68, 60), 0.5)
    if kind == "app":
        return _hybrid_app_sticker(name, theme, frame)

    c = Canvas(256, 4, ink=ink, line_width=2.7)
    if kind == "folder" or name == "folder":
        sprites.folder_back(c, theme, name="keeper")
        back = c.finish(256)
        front_c = Canvas(256, c.k, ink=c.ink, line_width=c.lw)
        sprites.folder_front(front_c, theme)
        back.alpha_composite(front_c.finish(256))
        return back

    if sprites.load_sprite(name) is not None:
        return sprites.draw_character(c, theme, frame, name)
    from ..characters import CHARACTERS
    CHARACTERS[name](c, theme, frame)
    return c.finish(256)

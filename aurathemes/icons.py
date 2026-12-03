"""Render characters into sticker-style icons, .ico files and animation frames."""

from __future__ import annotations

import math
import re
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from .characters import CHARACTERS, DEFAULT_LABELS
from .draw import SOFT_INK, Frame, mix
from .styles import normalize_style, render_art

ICO_SIZES = [(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]


@lru_cache(maxsize=8)
def _label_font(size: int) -> ImageFont.ImageFont:
    """Windows system UI font for folder names (Segoe UI)."""
    for name in (
        "C:/Windows/Fonts/segoeuib.ttf",    # Segoe UI Bold
        "C:/Windows/Fonts/segoeui.ttf",     # Segoe UI
        "C:/Windows/Fonts/arialbd.ttf",
        "C:/Windows/Fonts/arial.ttf",
    ):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def _fit_label(text: str, max_chars: int = 14) -> str:
    text = (text or "").strip() or "Folder"
    # Title-ish casing looks nicer on the pill
    if text.isupper() and len(text) > 3:
        text = text.title()
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 1] + "…"


def _draw_label(img: Image.Image, label: str, theme) -> Image.Image:
    """Soft paper name tag under the sticker."""
    if not label:
        return img
    out = img.copy()
    d = ImageDraw.Draw(out)
    text = _fit_label(label)
    font = _label_font(max(16, img.size[0] // 9))
    bbox = d.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    pad_x, pad_y = max(14, img.size[0] // 14), max(7, img.size[0] // 28)
    bw, bh = tw + pad_x * 2, th + pad_y * 2
    x0 = (img.size[0] - bw) // 2
    y0 = img.size[1] - bh - max(5, img.size[0] // 30)
    x1, y1 = x0 + bw, y0 + bh
    radius = max(10, bh // 2)

    # Soft shadow
    d.rounded_rectangle([x0 + 1, y0 + 2, x1 + 1, y1 + 2], radius=radius, fill=(90, 60, 50, 40))

    # Warm paper tag
    fill = mix((255, 250, 242), theme.get("accent_light", (245, 230, 220)), 0.25)
    stroke = mix(SOFT_INK, theme.get("accent", SOFT_INK), 0.25)
    d.rounded_rectangle([x0, y0, x1, y1], radius=radius, fill=tuple(fill[:3]) + (250,))
    d.rounded_rectangle(
        [x0 + 1, y0 + 1, x1 - 1, y1 - 1],
        radius=max(1, radius - 1),
        outline=tuple(stroke[:3]) + (160,),
        width=max(1, img.size[0] // 110),
    )
    # Tiny fold dog-ear
    ear = max(6, img.size[0] // 28)
    d.polygon([(x1 - ear, y0), (x1, y0), (x1, y0 + ear)], fill=mix(fill, SOFT_INK, 0.12) + (240,))

    tx = x0 + (bw - tw) // 2 - bbox[0]
    ty = y0 + (bh - th) // 2 - bbox[1]
    ink = mix(SOFT_INK, theme.get("ink", SOFT_INK), 0.15)
    # Soft white halo then warm ink fill
    for ox, oy in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, 1)):
        d.text((tx + ox, ty + oy), text, font=font, fill=(255, 255, 255, 200))
    d.text((tx, ty), text, font=font, fill=tuple(ink[:3]) + (255,))
    return out


def _sticker(art: Image.Image, theme, size: int, glow: bool, border: bool,
             label: str | None = None, style: str = "hybrid") -> Image.Image:
    base = 256
    pixel = style == "pixel"
    # Pixel needs to fill the canvas — labels + sticker shrink made icons tiny in Explorer
    if pixel:
        inner = int(base * (0.92 if label else 0.98))
        resample = Image.NEAREST
    else:
        inner = int(base * (0.78 if label else 0.86))
        resample = Image.LANCZOS
    art = art.resize((inner, inner), resample)
    layer = Image.new("RGBA", (base, base), (0, 0, 0, 0))
    off_x = (base - inner) // 2
    off_y = max(2, (base - inner) // 2 - (6 if label and not pixel else 0))
    layer.alpha_composite(art, (off_x, off_y))

    alpha = layer.getchannel("A").point(lambda a: 255 if a > 40 else 0)
    out = Image.new("RGBA", (base, base), (0, 0, 0, 0))
    shape = alpha

    if border:
        # Quieter outline so painted art stays the star
        b = alpha.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(1.4))
        b = b.point(lambda a: 255 if a > 100 else 0).filter(ImageFilter.GaussianBlur(0.6))
        ring = b.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(0.5))
        shape = ring
    if glow:
        g = shape.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(6))
        g = g.point(lambda a: int(a * 0.55))
        glow_c = mix(theme["glow"], (255, 230, 235), 0.35)
        out.alpha_composite(_solid(glow_c, g))
    if border:
        out.alpha_composite(_solid(mix(theme["ink"], SOFT_INK, 0.55),
                                   ring.point(lambda a: int(a * 0.35))))
        out.alpha_composite(_solid((255, 255, 255), b.point(lambda a: int(a * 0.9))))
    out.alpha_composite(layer)
    if label:
        out = _draw_label(out, label, theme)
    if size == base:
        return out
    return out.resize((size, size), Image.NEAREST if pixel else Image.LANCZOS)


def _solid(rgb, mask):
    img = Image.new("RGBA", mask.size, tuple(rgb[:3]) + (255,))
    img.putalpha(mask)
    return img


def render(character: str, theme, size: int = 256, frame: Frame | None = None,
           scale: int = 4, glow: bool = True, border: bool = True,
           label: str | None = None, style: str = "hybrid",
           kind: str = "character") -> Image.Image:
    from .apps import APPS
    if kind == "app":
        if character not in APPS:
            raise KeyError(f"Unknown app '{character}'. Options: {', '.join(APPS)}")
        if label is None:
            label = APPS[character][0]
    else:
        if character not in CHARACTERS:
            raise KeyError(f"Unknown character '{character}'. Options: {', '.join(CHARACTERS)}")
        if label is None:
            label = DEFAULT_LABELS.get(character, character)
    style = normalize_style(style)
    # These styles paint their own glow/rim — skip sticker chrome
    if style in ("neon", "glass", "pixel"):
        glow = style == "glass"  # soft outer aura only for glass
        border = False
    elif kind in ("app", "folder"):
        border = False

    art = render_art(character, theme, style=style, frame=frame or Frame(), kind=kind)
    return _sticker(art, theme, size, glow, border, label=label, style=style)


def save_ico(img: Image.Image, path: Path, nearest: bool = False):
    """Write a real multi-size .ico (PNG-compressed entries).

    Pillow's ``Image.save(..., format='ICO')`` often keeps a single 16x16
    frame, so Windows upscales a tiny icon and it looks blurry. We bake
    16..256 ourselves and pack them into one ICO.
    """
    import io
    import struct

    path.parent.mkdir(parents=True, exist_ok=True)
    master = img.convert("RGBA")
    w, h = master.size
    side = max(w, h, 256)
    canvas = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    canvas.alpha_composite(master, ((side - w) // 2, (side - h) // 2))

    if nearest:
        resample = Image.NEAREST
    else:
        resample = getattr(Image, "BOX", None) or Image.Resampling.BOX

    payloads: list[bytes] = []
    dir_entries = bytearray()
    # header + directory come first; payload offsets start after them
    offset = 6 + 16 * len(ICO_SIZES)
    for sz in ICO_SIZES:
        mip = canvas.resize(sz, resample)
        buf = io.BytesIO()
        mip.save(buf, format="PNG")
        data = buf.getvalue()
        mw, mh = mip.size
        # ICO stores 256 as 0
        dir_entries += struct.pack(
            "<BBBBHHII",
            0 if mw >= 256 else mw,
            0 if mh >= 256 else mh,
            0, 0, 1, 32,
            len(data),
            offset,
        )
        payloads.append(data)
        offset += len(data)

    header = struct.pack("<HHH", 0, 1, len(ICO_SIZES))
    path.write_bytes(header + bytes(dir_entries) + b"".join(payloads))


def safe_slug(text: str) -> str:
    s = re.sub(r"[^A-Za-z0-9]+", "", (text or "").title())
    return s or "Folder"


def frames(character: str, theme, count: int = 36, size: int = 128, seed: int = 0,
           label: str | None = None, **kw):
    """Idle loop for Rainmeter. Explorer .ico files stay static (Windows limit)."""
    out = []
    for i in range(count):
        t = i / count
        # Stronger, readable motion for painted sprites
        breath = math.sin(2 * math.pi * t) * 0.75 + math.sin(4 * math.pi * t) * 0.25
        sway = math.sin(2 * math.pi * t + seed * 0.8) * 0.65 + math.sin(math.pi * t) * 0.35
        f = Frame(
            bob=-8.5 * breath,
            sway=5.5 * sway,
            blink=False,
            phase=t,
        )
        out.append(render(character, theme, size=size, frame=f, scale=3, label=label, **kw))
    return out

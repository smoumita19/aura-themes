"""Shared drawing helpers for theme modules."""

from __future__ import annotations

import math

from PIL import Image, ImageDraw

from ..draw import WHITE, mix


def gradient_mask(mask: Image.Image, c0, c1) -> Image.Image:
    """Colorize an alpha mask with a horizontal gradient c0→c1."""
    w, h = mask.size
    grad = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grad)
    for x in range(w):
        t = x / max(1, w - 1)
        col = mix(c0, c1, t) + (255,)
        gd.line([(x, 0), (x, h)], fill=col)
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    out.paste(grad, (0, 0))
    out.putalpha(mask)
    return out


def heart(d: ImageDraw.ImageDraw, x, y, s, fill, outline=None):
    d.ellipse([x - s, y - s * 0.7, x, y + s * 0.3], fill=fill, outline=outline)
    d.ellipse([x, y - s * 0.7, x + s, y + s * 0.3], fill=fill, outline=outline)
    d.polygon([(x - s * 1.05, y), (x, y + s * 1.15), (x + s * 1.05, y)], fill=fill)


def draw_folder_outline(d, ink, width=4):
    """Neon-style folder outline (tab + body)."""
    d.arc([40, 44, 70, 74], 180, 270, fill=ink, width=width)
    d.line([(55, 44), (112, 44)], fill=ink, width=width)
    d.line([(112, 44), (128, 64)], fill=ink, width=width)
    d.line([(40, 64), (40, 200)], fill=ink, width=width)
    d.line([(40, 64), (128, 64)], fill=ink, width=width)
    d.line([(128, 64), (216, 64)], fill=ink, width=width)
    d.line([(216, 64), (216, 200)], fill=ink, width=width)
    d.arc([40, 186, 70, 216], 90, 180, fill=ink, width=width)
    d.arc([186, 186, 216, 216], 0, 90, fill=ink, width=width)
    d.line([(55, 216), (201, 216)], fill=ink, width=width)
    d.arc([186, 44, 216, 74], 270, 360, fill=ink, width=width)
    d.line([(216, 59), (216, 64)], fill=ink, width=width)


def draw_motif_fill(d, name: str, cx, cy, colors):
    """Filled glyphs for glass / pixel fallback."""
    a, g, ink, cream = colors["accent"], colors["glow"], colors["ink"], colors["cream"]
    w = 4

    if name == "keeper":
        d.rounded_rectangle([cx - 26, cy - 32, cx + 26, cy + 30], radius=4, fill=cream, outline=ink, width=w)
        d.rounded_rectangle([cx - 20, cy - 38, cx + 20, cy + 24], radius=3, fill=WHITE, outline=ink, width=3)
        for dy in (-12, 0, 12):
            d.line([(cx - 12, cy + dy), (cx + 12, cy + dy)], fill=a, width=3)
        heart(d, cx + 10, cy - 22, 7, g)

    elif name == "lantern":
        d.rectangle([cx - 34, cy + 20, cx + 34, cy + 34], fill=a, outline=ink, width=w)
        d.line([(cx, cy - 34), (cx, cy + 16)], fill=g, width=10)
        d.polygon([(cx - 20, cy), (cx, cy + 26), (cx + 20, cy)], fill=g, outline=ink)

    elif name == "tanuki":
        d.arc([cx - 40, cy - 28, cx + 40, cy + 28], 200, 340, fill=ink, width=8)
        d.ellipse([cx - 46, cy - 6, cx - 18, cy + 28], fill=a, outline=ink, width=w)
        d.ellipse([cx + 18, cy - 6, cx + 46, cy + 28], fill=a, outline=ink, width=w)
        d.ellipse([cx - 10, cy + 4, cx + 8, cy + 22], fill=g)
        d.line([(cx + 6, cy + 14), (cx + 6, cy - 18)], fill=ink, width=4)
        d.ellipse([cx + 6, cy - 26, cx + 22, cy - 10], fill=ink)

    elif name == "cat":
        d.rounded_rectangle([cx - 36, cy - 10, cx + 36, cy + 32], radius=4, fill=cream, outline=ink, width=w)
        d.polygon([(cx - 36, cy - 10), (cx - 20, cy - 34), (cx + 28, cy - 34), (cx + 36, cy - 10)],
                  fill=a, outline=ink)
        for i, x0 in enumerate(range(cx - 28, cx + 28, 14)):
            if i % 2 == 0:
                d.rectangle([x0, cy - 32, x0 + 10, cy - 12], fill=ink)
        d.polygon([(cx - 8, cy + 2), (cx - 8, cy + 24), (cx + 18, cy + 13)], fill=g, outline=ink)

    elif name == "kitsune":
        d.rounded_rectangle([cx - 40, cy - 28, cx + 8, cy + 20], radius=4, fill=cream, outline=ink, width=w)
        d.polygon([(cx - 34, cy + 8), (cx - 18, cy - 10), (cx - 4, cy + 8)], fill=a)
        d.ellipse([cx - 12, cy - 18, cx - 2, cy - 8], fill=g)
        d.rounded_rectangle([cx - 4, cy - 4, cx + 42, cy + 32], radius=6, fill=a, outline=ink, width=w)
        d.ellipse([cx + 8, cy + 4, cx + 30, cy + 26], fill=ink)
        d.ellipse([cx + 14, cy + 10, cx + 24, cy + 20], fill=g)

    elif name == "ninja":
        d.rounded_rectangle([cx - 48, cy - 14, cx + 20, cy + 28], radius=14, fill=cream, outline=ink, width=w)
        d.ellipse([cx - 34, cy - 2, cx - 18, cy + 14], fill=ink)
        d.ellipse([cx - 4, cy - 4, cx + 10, cy + 10], fill=g)
        d.ellipse([cx + 4, cy + 8, cx + 16, cy + 20], fill=a)
        d.ellipse([cx + 28, cy + 10, cx + 48, cy + 30], fill=a, outline=ink, width=w)
        d.rectangle([cx + 35, cy - 18, cx + 41, cy + 14], fill=ink)
        d.ellipse([cx + 30, cy - 30, cx + 46, cy - 14], fill=g, outline=ink, width=3)

    elif name == "owl":
        d.rounded_rectangle([cx - 44, cy - 8, cx + 8, cy + 32], radius=5, fill=a, outline=ink, width=w)
        d.rectangle([cx - 18, cy - 18, cx - 8, cy - 8], fill=cream, outline=ink, width=3)
        d.line([(cx - 44, cy + 8), (cx + 8, cy + 8)], fill=ink, width=3)
        d.rectangle([cx + 16, cy + 18, cx + 26, cy + 32], fill=g)
        d.rectangle([cx + 30, cy + 6, cx + 40, cy + 32], fill=a)
        d.rectangle([cx + 44, cy - 10, cx + 54, cy + 32], fill=mix(g, WHITE, 0.2))
        d.line([(cx + 14, cy + 32), (cx + 56, cy + 32)], fill=ink, width=3)

    else:  # carpenter
        d.ellipse([cx - 36, cy - 36, cx - 4, cy - 4], fill=mix(g, WHITE, 0.25), outline=ink, width=w)
        d.polygon([(cx - 28, cy - 4), (cx - 12, cy - 4), (cx - 14, cy + 10), (cx - 26, cy + 10)],
                  fill=cream, outline=ink)
        d.rectangle([cx - 24, cy + 10, cx - 16, cy + 18], fill=ink)
        d.rounded_rectangle([cx + 4, cy - 8, cx + 36, cy + 24], radius=6, fill=a, outline=ink, width=w)
        d.ellipse([cx + 28, cy + 2, cx + 44, cy + 18], fill=a, outline=ink, width=3)
        d.rounded_rectangle([cx + 14, cy + 16, cx + 42, cy + 40], radius=6, fill=g, outline=ink, width=w)


def draw_motif_outline(d, name: str, cx, cy, ink, width=4):
    """Stroke-only glyphs for neon style."""
    w = width
    if name == "keeper":
        d.rounded_rectangle([cx - 22, cy - 28, cx + 22, cy + 26], radius=3, outline=ink, width=w)
        for dy in (-10, 2, 14):
            d.line([(cx - 12, cy + dy), (cx + 12, cy + dy)], fill=ink, width=max(2, w - 1))
    elif name == "lantern":
        d.line([(cx, cy - 30), (cx, cy + 14)], fill=ink, width=w + 1)
        d.line([(cx - 18, cy + 2), (cx, cy + 24), (cx + 18, cy + 2)], fill=ink, width=w + 1)
    elif name == "tanuki":
        d.ellipse([cx - 26, cy + 2, cx - 8, cy + 20], outline=ink, width=w)
        d.ellipse([cx + 4, cy - 6, cx + 22, cy + 12], outline=ink, width=w)
        d.line([(cx - 10, cy + 12), (cx - 10, cy - 32)], fill=ink, width=w)
        d.line([(cx + 20, cy + 4), (cx + 20, cy - 40)], fill=ink, width=w)
        d.line([(cx - 10, cy - 32), (cx + 20, cy - 40)], fill=ink, width=w)
    elif name == "cat":
        d.polygon([(cx - 14, cy - 22), (cx - 14, cy + 22), (cx + 28, cy)], outline=ink, width=w)
    elif name == "kitsune":
        d.rounded_rectangle([cx - 30, cy - 20, cx + 30, cy + 24], radius=4, outline=ink, width=w)
        d.polygon([(cx - 22, cy + 12), (cx - 4, cy - 10), (cx + 14, cy + 12)], outline=ink, width=w)
        d.ellipse([cx + 10, cy - 12, cx + 22, cy], outline=ink, width=w)
    elif name == "ninja":
        d.rounded_rectangle([cx - 40, cy - 18, cx + 40, cy + 22], radius=16, outline=ink, width=w)
        d.line([(cx - 22, cy - 2), (cx - 22, cy + 10)], fill=ink, width=w)
        d.line([(cx - 28, cy + 4), (cx - 16, cy + 4)], fill=ink, width=w)
        d.ellipse([cx + 14, cy - 6, cx + 28, cy + 8], outline=ink, width=w)
        d.ellipse([cx + 24, cy + 4, cx + 34, cy + 14], outline=ink, width=max(2, w - 1))
    elif name == "owl":
        d.rounded_rectangle([cx - 32, cy - 14, cx + 32, cy + 28], radius=5, outline=ink, width=w)
        d.rectangle([cx - 8, cy - 24, cx + 8, cy - 14], outline=ink, width=w)
        d.line([(cx - 32, cy + 4), (cx + 32, cy + 4)], fill=ink, width=w)
    else:
        r_out, r_in = 28, 12
        for i in range(8):
            ang = i * (math.pi / 4)
            x0 = cx + (r_out - 4) * math.cos(ang)
            y0 = cy + (r_out - 4) * math.sin(ang)
            d.ellipse([x0 - 7, y0 - 7, x0 + 7, y0 + 7], outline=ink, width=max(2, w - 1))
        d.ellipse([cx - r_out + 6, cy - r_out + 6, cx + r_out - 6, cy + r_out - 6], outline=ink, width=w)
        d.ellipse([cx - r_in, cy - r_in, cx + r_in, cy + r_in], outline=ink, width=w)


def theme_colors(theme):
    return {
        "accent": theme["accent"],
        "glow": theme["glow"],
        "ink": theme["ink"],
        "cream": mix(WHITE, theme["front_hi"], 0.25),
    }


def draw_generic_folder_fill(d, theme, cx=128, cy=128):
    a, g, ink, cream = theme["accent"], theme["glow"], theme["ink"], mix(WHITE, theme["front_hi"], 0.2)
    d.rounded_rectangle([cx - 52, cy - 28, cx + 20, cy - 4], radius=8, fill=mix(a, g, 0.3), outline=ink, width=4)
    d.rounded_rectangle([cx - 56, cy - 8, cx + 56, cy + 52], radius=14, fill=a, outline=ink, width=4)
    d.rounded_rectangle([cx - 44, cy, cx + 44, cy + 40], radius=10, fill=cream, outline=ink, width=3)
    heart(d, cx, cy + 18, 14, g, ink)


def draw_generic_folder_outline(d, ink, width=4, cx=128, cy=128):
    d.rounded_rectangle([cx - 52, cy - 28, cx + 20, cy - 4], radius=8, outline=ink, width=width)
    d.rounded_rectangle([cx - 56, cy - 8, cx + 56, cy + 52], radius=14, outline=ink, width=width)
    s = 12
    d.ellipse([cx - s, cy + 6, cx, cy + 6 + s * 0.9], outline=ink, width=width)
    d.ellipse([cx, cy + 6, cx + s, cy + 6 + s * 0.9], outline=ink, width=width)
    d.line([(cx - s * 1.05, cy + 14), (cx, cy + 28), (cx + s * 1.05, cy + 14)], fill=ink, width=width)


def fit_nearest(sp: Image.Image, target: int = 248) -> Image.Image:
    w, h = sp.size
    if w < 1 or h < 1:
        return sp
    scale = target / max(w, h)
    nw = max(1, int(round(w * scale)))
    nh = max(1, int(round(h * scale)))
    return sp.resize((nw, nh), Image.NEAREST)

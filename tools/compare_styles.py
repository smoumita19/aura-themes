"""Build a style compare sheet for theme QA.

  python tools/compare_styles.py --styles hybrid,glass,neon,pixel --out previews/compare.png
"""

from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from aurathemes.draw import Frame, mix
from aurathemes.icons import render
from aurathemes.palette import theme_from_hex
from aurathemes.styles import STYLES, normalize_style


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--styles", default=",".join(STYLES))
    p.add_argument("--colors", default="#e8a0bf,#c9b1e8,#fff5f8")
    p.add_argument("--out", default="previews/compare.png")
    args = p.parse_args()

    styles = [normalize_style(s.strip()) for s in args.styles.split(",") if s.strip()]
    theme = theme_from_hex([c for c in args.colors.split(",") if c.strip()])
    samples = [("keeper", "character", "Docs"), ("folder", "folder", "Custom"), ("chrome", "app", "App")]
    cell = 140
    sheet = Image.new(
        "RGBA",
        (80 + cell * len(samples), 28 + cell * len(styles)),
        mix(theme["ink"], (0, 0, 0), 0.4) + (255,),
    )
    d = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 14)
    except OSError:
        font = ImageFont.load_default()

    for ri, style in enumerate(styles):
        d.text((8, 28 + ri * cell + cell / 2), style, fill=(240, 230, 235), font=font, anchor="lm")
        for ci, (name, kind, label) in enumerate(samples):
            img = render(
                name, theme, size=cell - 8, style=style, kind=kind,
                label=label, glow=True, border=False,
            )
            sheet.alpha_composite(img, (80 + ci * cell, 28 + ri * cell))

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)
    print(f"Wrote {out.resolve()}")


if __name__ == "__main__":
    main()

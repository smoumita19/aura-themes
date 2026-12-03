"""Wallpaper-aware visual styles for folder / app icons.

  hybrid — painted character + cute bow folder
  pixel  — Retro Girly standalone pixel icons (wallpaper-recolored)
  glass  — frosted glass folders with glow contents
  neon   — neon outline folders with L→R gradient
"""

from __future__ import annotations

from PIL import Image

from ..draw import Frame
from . import glass, hybrid, neon, pixel

STYLES = ("hybrid", "pixel", "glass", "neon")

STYLE_INFO = {
    "hybrid": "Painted characters on cute bow folders",
    "pixel": "Retro Girly pixel icons recolored from wallpaper",
    "glass": "Frosted glass glow folders (wallpaper colors)",
    "neon": "Neon outline folders with wallpaper gradient",
}

RENDERERS = {
    "hybrid": hybrid.render,
    "pixel": pixel.render,
    "glass": glass.render,
    "neon": neon.render,
}


def normalize_style(name: str | None) -> str:
    s = (name or "hybrid").strip().lower()
    return s if s in STYLES else "hybrid"


def render_art(name: str, theme, style: str = "hybrid", frame: Frame | None = None,
               kind: str = "character") -> Image.Image:
    style = normalize_style(style)
    frame = frame or Frame()
    return RENDERERS[style](name, theme, frame, kind=kind)

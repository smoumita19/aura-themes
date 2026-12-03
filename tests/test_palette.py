"""Wallpaper palette should pick vivid accents, not only dark sky."""

from __future__ import annotations

from PIL import Image, ImageDraw

from aurathemes.palette import build_theme, extract_colors, rgb_to_hex, theme_from_image


def _night_lantern_image() -> Image.Image:
    """Synthetic wallpaper: dark blue sky + bright orange lanterns."""
    img = Image.new("RGB", (200, 200), (12, 16, 48))
    d = ImageDraw.Draw(img)
    for x, y in ((40, 120), (90, 100), (140, 130), (70, 150)):
        d.ellipse([x - 14, y - 18, x + 14, y + 18], fill=(255, 140, 40))
        d.ellipse([x - 8, y - 10, x + 8, y + 8], fill=(255, 200, 80))
    return img


def test_lanterns_beat_sky_for_glow():
    colors = extract_colors(_night_lantern_image())
    theme = build_theme(colors)
    # Glow should be warm (orange/gold), not navy
    r, g, b = theme["glow"]
    assert r > b, f"glow should be warm, got {rgb_to_hex(theme['glow'])}"
    assert r > 120


def test_theme_from_image_roundtrip(tmp_path):
    p = tmp_path / "wall.png"
    _night_lantern_image().save(p)
    t = theme_from_image(p)
    assert "glow" in t and "accent" in t

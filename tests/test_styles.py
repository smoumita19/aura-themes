"""Style registry + visual distinctness smoke tests."""

from __future__ import annotations

import struct
from io import BytesIO
from pathlib import Path

import pytest
from PIL import Image

from aurathemes.draw import Frame
from aurathemes.icons import save_ico
from aurathemes.palette import theme_from_hex
from aurathemes.styles import RENDERERS, STYLE_INFO, STYLES, normalize_style, render_art

THEME = theme_from_hex(["#e8a0bf", "#c9b1e8", "#fff5f8"])
SAMPLES = (
    ("keeper", "character"),
    ("folder", "folder"),
    ("chrome", "app"),
)


def _pixels(img: Image.Image) -> list:
    return list(img.convert("RGBA").resize((64, 64), Image.NEAREST).getdata())


def _diff(a: Image.Image, b: Image.Image) -> int:
    return sum(1 for x, y in zip(_pixels(a), _pixels(b)) if x != y)


def test_styles_registered():
    assert set(STYLES) == set(RENDERERS)
    assert set(STYLES) == set(STYLE_INFO)
    for s in STYLES:
        assert normalize_style(s) == s


@pytest.mark.parametrize("style", list(STYLES))
@pytest.mark.parametrize("name,kind", SAMPLES)
def test_style_renders(style, name, kind):
    img = render_art(name, THEME, style=style, frame=Frame(), kind=kind)
    assert img.size == (256, 256)
    assert img.getbbox() is not None


def test_hybrid_differs_from_glass():
    h = render_art("keeper", THEME, style="hybrid", kind="character")
    g = render_art("keeper", THEME, style="glass", kind="character")
    assert _diff(h, g) > 500


def test_neon_differs_from_glass():
    n = render_art("keeper", THEME, style="neon", kind="character")
    g = render_art("keeper", THEME, style="glass", kind="character")
    assert _diff(n, g) > 500


def test_cars_differs_from_others():
    c = render_art("keeper", THEME, style="cars", kind="character")
    for other in ("hybrid", "pixel", "glass", "neon"):
        o = render_art("keeper", THEME, style=other, kind="character")
        assert _diff(c, o) > 500, f"cars too similar to {other}"
    ca = render_art("chrome", THEME, style="cars", kind="app")
    ga = render_art("chrome", THEME, style="glass", kind="app")
    assert _diff(ca, ga) > 500


def test_hybrid_app_differs_from_glass_app():
    h = render_art("chrome", THEME, style="hybrid", kind="app")
    g = render_art("chrome", THEME, style="glass", kind="app")
    assert _diff(h, g) > 500


def test_ico_has_seven_mips(tmp_path: Path):
    img = render_art("keeper", THEME, style="neon", kind="character")
    path = tmp_path / "t.ico"
    save_ico(img, path, nearest=False)
    data = path.read_bytes()
    count = struct.unpack_from("<HHH", data, 0)[2]
    assert count == 7

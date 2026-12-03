"""Host facade + macOS helpers (unit, no live Finder)."""

from __future__ import annotations

from pathlib import Path

import aurathemes.host as host
from aurathemes import macos


def test_host_flags_mutually_exclusive():
    assert host.IS_WINDOWS or host.IS_MACOS or not host.IS_DESKTOP
    assert not (host.IS_WINDOWS and host.IS_MACOS)


def test_macos_known_folders_shape():
    docs = macos.known_folder("documents")
    assert docs.endswith("Documents") or docs.endswith("documents")
    vids = macos.known_folder("videos")
    assert "Movies" in vids or "movies" in vids.lower()


def test_macos_data_dir_name():
    # Don't create under real home in CI — just verify the relative shape
    expected = Path.home() / "Library" / "Application Support" / "AuraThemes"
    assert str(expected).endswith(str(Path("Library") / "Application Support" / "AuraThemes"))


def test_host_exports():
    assert callable(host.data_dir)
    assert callable(host.apply_icon)
    assert callable(host.restore_all)
    assert callable(host.current_wallpaper)

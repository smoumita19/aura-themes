"""Platform facade — Windows (Explorer + Rainmeter) or macOS (Finder icons)."""

from __future__ import annotations

import sys

IS_WINDOWS = sys.platform == "win32"
IS_MACOS = sys.platform == "darwin"
IS_DESKTOP = IS_WINDOWS or IS_MACOS

if IS_MACOS:
    from . import macos as _impl
elif IS_WINDOWS:
    from . import windows as _impl
else:
    _impl = None  # type: ignore


def require_desktop():
    if not IS_DESKTOP:
        raise SystemExit(
            "This command needs Windows or macOS. "
            "'preview' works everywhere."
        )


def data_dir():
    require_desktop()
    return _impl.data_dir()


def known_folder(name: str) -> str:
    if _impl is None:
        from pathlib import Path
        return str(Path.home() / name.capitalize())
    return _impl.known_folder(name)


def current_wallpaper():
    if _impl is None:
        return None
    return _impl.current_wallpaper()


def fingerprint(path):
    if _impl is None:
        return None
    return _impl.fingerprint(path)


def notify_changed(folder=None):
    if _impl is None:
        return
    return _impl.notify_changed(folder)


def flush_icon_cache(*, restart_explorer: bool = True):
    """Windows: clear icon cache + restart Explorer. No-op elsewhere."""
    if IS_WINDOWS and hasattr(_impl, "flush_icon_cache"):
        return _impl.flush_icon_cache(restart_explorer=restart_explorer)


def apply_icon(folder, icon, state, backup_dir):
    return _impl.apply_icon(folder, icon, state, backup_dir)


def restore_all(state):
    return _impl.restore_all(state)


def apply_shortcut_icon(lnk, icon, state):
    return _impl.apply_shortcut_icon(lnk, icon, state)


def restore_shortcuts(state):
    return _impl.restore_shortcuts(state)


# Windows-only helpers (no-ops / stubs on macOS)
def hide_common_desktop(enabled: bool = True):
    if IS_WINDOWS:
        return _impl.hide_common_desktop(enabled)
    return None


def public_desktop_conflicts():
    if IS_WINDOWS:
        return _impl.public_desktop_conflicts()
    return []


def remove_public_desktop_duplicates(names=None):
    if IS_WINDOWS:
        return _impl.remove_public_desktop_duplicates(names)
    return 0


def set_startup(enabled: bool, command: str | None = None):
    if IS_WINDOWS:
        return _impl.set_startup(enabled, command)
    raise SystemExit("Login startup watcher is Windows-only for now.")

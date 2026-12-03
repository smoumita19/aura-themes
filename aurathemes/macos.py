"""macOS integration: wallpaper + Finder folder icons (no Rainmeter).

Uses ``NSWorkspace.setIcon(_:forFile:options:)`` via JavaScript for Automation.
Dock / signed .app icons are not rewritten (would break code signing).
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

IS_MACOS = sys.platform == "darwin"

KNOWN_FOLDERS = {
    "documents": "Documents",
    "downloads": "Downloads",
    "music": "Music",
    "videos": "Movies",
    "pictures": "Pictures",
}


def require_macos():
    if not IS_MACOS:
        raise SystemExit("This command only works on macOS.")


def data_dir() -> Path:
    path = Path.home() / "Library" / "Application Support" / "AuraThemes"
    path.mkdir(parents=True, exist_ok=True)
    return path


def known_folder(name: str) -> str:
    sub = KNOWN_FOLDERS.get(name, name.capitalize())
    return str(Path.home() / sub)


def current_wallpaper() -> Path | None:
    """Best-effort desktop picture path (System Events)."""
    if not IS_MACOS:
        return None
    try:
        out = subprocess.check_output(
            [
                "osascript", "-e",
                'tell application "System Events" to get picture of current desktop',
            ],
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
        # System Events may return HFS or POSIX; normalize
        if out.startswith("/"):
            p = Path(out)
            if p.exists():
                return p
        # Alias-style path → ask for POSIX
        out2 = subprocess.check_output(
            [
                "osascript", "-e",
                'POSIX path of (path to resource "" as alias)',
            ],
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
    except (subprocess.CalledProcessError, OSError, FileNotFoundError):
        pass
    try:
        out = subprocess.check_output(
            [
                "osascript", "-e",
                'tell application "System Events" to get POSIX path of (picture of current desktop as alias)',
            ],
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
        if out and Path(out).exists():
            return Path(out)
    except (subprocess.CalledProcessError, OSError, FileNotFoundError):
        pass
    return None


def fingerprint(path: Path | None) -> str | None:
    if not path or not path.exists():
        return None
    st = path.stat()
    return f"{path}|{st.st_mtime_ns}|{st.st_size}"


def notify_changed(folder: Path | None = None):
    if not IS_MACOS:
        return
    try:
        subprocess.run(
            ["osascript", "-e", 'tell application "Finder" to update desktop'],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False,
        )
        if folder is not None:
            target = str(folder).replace("\\", "\\\\").replace('"', '\\"')
            subprocess.run(
                ["osascript", "-e",
                 f'tell application "Finder" to update POSIX file "{target}"'],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False,
            )
    except OSError:
        pass


def _set_icon_jxa(path: Path, icon_png: Path | None) -> None:
    """Set or clear a custom Finder icon using JXA + AppKit."""
    target = str(path)
    if icon_png is None:
        script = (
            "ObjC.import('AppKit');\n"
            f"var ok = $.NSWorkspace.sharedWorkspace.setIconForFileOptions("
            f"null, {target!r}, 0);\n"
        )
    else:
        icon = str(icon_png)
        script = (
            "ObjC.import('AppKit');\n"
            f"var img = $.NSImage.alloc.initWithContentsOfFile({icon!r});\n"
            "if (!img) { throw new Error('Could not load icon'); }\n"
            f"var ok = $.NSWorkspace.sharedWorkspace.setIconForFileOptions("
            f"img, {target!r}, 0);\n"
            "if (!ok) { throw new Error('setIcon failed'); }\n"
        )
    subprocess.check_call(
        ["osascript", "-l", "JavaScript", "-e", script],
        stderr=subprocess.DEVNULL,
    )


def _as_png(icon: Path) -> Path:
    png = icon if icon.suffix.lower() == ".png" else icon.with_suffix(".png")
    if png.exists():
        return png
    from PIL import Image
    Image.open(icon).convert("RGBA").save(png)
    return png


def apply_icon(folder: Path, icon: Path, state: dict, backup_dir: Path):
    """Apply a custom Finder icon to a folder."""
    folder = Path(folder)
    if not folder.is_dir():
        raise FileNotFoundError(f"Folder not found: {folder}")
    key = str(folder)
    backups = state.setdefault("backups", {})
    if key not in backups:
        backups[key] = {"path": str(folder), "platform": "macos", "had_custom": True}
        backup_dir.mkdir(parents=True, exist_ok=True)

    png = _as_png(Path(icon))
    _set_icon_jxa(folder, png)
    notify_changed(folder)


def restore_all(state: dict) -> int:
    restored = 0
    for key, rec in list(state.get("backups", {}).items()):
        folder = Path(rec["path"])
        try:
            if folder.exists():
                _set_icon_jxa(folder, None)
                notify_changed(folder)
            restored += 1
        except (OSError, subprocess.CalledProcessError) as e:
            print(f"Could not restore {folder}: {e}")
            continue
        del state["backups"][key]
    notify_changed()
    return restored


def apply_shortcut_icon(lnk: Path, icon: Path, state: dict):
    """Set icon on a Desktop alias / file (not Dock pins / signed .apps)."""
    lnk = Path(lnk)
    if not lnk.exists():
        raise FileNotFoundError(f"Not found: {lnk}")
    # Skip .app bundles — custom icons break Gatekeeper / code signing UX
    if lnk.suffix.lower() == ".app" or lnk.name.endswith(".app"):
        raise ValueError(f"Skipping .app bundle (use a Desktop alias instead): {lnk}")
    key = str(lnk)
    backups = state.setdefault("shortcut_backups", {})
    if key not in backups:
        backups[key] = {"path": str(lnk), "platform": "macos"}
    png = _as_png(Path(icon))
    _set_icon_jxa(lnk, png)
    notify_changed(lnk.parent)


def restore_shortcuts(state: dict) -> int:
    restored = 0
    for key, rec in list(state.get("shortcut_backups", {}).items()):
        path = Path(rec["path"])
        try:
            if path.exists():
                _set_icon_jxa(path, None)
            restored += 1
        except (OSError, subprocess.CalledProcessError) as e:
            print(f"Could not restore {path}: {e}")
            continue
        del state["shortcut_backups"][key]
    if restored:
        notify_changed()
    return restored


def discover_desktop_aliases() -> list[dict]:
    """Find Desktop aliases/files matching known app names (optional theming)."""
    from .apps import APPS, match_app

    desk = Path.home() / "Desktop"
    if not desk.exists():
        return []
    found = {}
    for p in desk.iterdir():
        if p.name.startswith("."):
            continue
        app_id = match_app(p.stem)
        if not app_id or app_id in found:
            continue
        if p.suffix.lower() == ".app":
            continue
        found[app_id] = {
            "path": str(p),
            "app": app_id,
            "label": APPS[app_id][0],
        }
    return [found[k] for k in sorted(found)]

"""User configuration (JSON) and saved state."""

from __future__ import annotations

import json
from pathlib import Path

from .host import IS_MACOS, data_dir, known_folder

# Unique themed icons (one character each)
DEFAULT_LINKS = [
    ("documents", "keeper"),
    ("downloads", "lantern"),
    ("music", "tanuki"),
    ("videos", "cat"),
    ("pictures", "kitsune"),
]

# Special-role folders that get their own character when present
ROLE_FOLDERS = [
    ("Games", "ninja"),
    ("Work", "owl"),
    ("Projects", "carpenter"),
]


def default_config() -> dict:
    folders = [{"path": known_folder(name), "character": char} for name, char in DEFAULT_LINKS]
    folders += [
        {"path": "", "character": char, "note": f"Set this to your {label} folder"}
        for label, char in ROLE_FOLDERS
    ]
    return {
        "folders": folders,
        "apps": [],  # filled by discover / init
        # Visual pack: hybrid | pixel | glass | neon (all recolor from wallpaper)
        "style": "hybrid",
        "glow": True,
        "sticker_border": True,
        "poll_seconds": 5,
        "fixed_colors": [],
        "rainmeter": {
            # Windows-only floating dock; always off on macOS
            "enabled": not IS_MACOS,
            "side": "right",
            # Keep stable — do not bump this on apply/themes (user config wins)
            "size": 80,
            "margin": 28,
            "top": 48,
            "gap": 18,
            "frames": 12,
            "skins_dir": "",
            "exe": r"C:\Program Files\Rainmeter\Rainmeter.exe",
        },
    }


def default_config_path() -> Path:
    return data_dir() / "config.json"


def load_config(path: Path | None = None) -> dict:
    path = Path(path) if path else default_config_path()
    cfg = default_config()
    if path.exists():
        user = json.loads(path.read_text(encoding="utf-8"))
        rm = {**cfg["rainmeter"], **user.get("rainmeter", {})}
        cfg.update(user)
        cfg["rainmeter"] = rm
        cfg.setdefault("apps", [])
    return cfg


def _legacy_chibi_config() -> Path | None:
    """Previous product name stored data under ChibiFolders."""
    import os
    if os.name == "nt":
        p = Path(os.environ.get("LOCALAPPDATA", "")) / "ChibiFolders" / "config.json"
    else:
        p = Path.home() / "Library" / "Application Support" / "ChibiFolders" / "config.json"
    return p if p.exists() else None


def migrate_legacy_config(dest: Path | None = None) -> bool:
    """Copy folders/apps/style from ChibiFolders into AuraThemes if needed.

    The rename left a fresh short config; without this, apply only themes the
    five default known folders and looks like 'nothing applied'.
    """
    dest = Path(dest) if dest else default_config_path()
    legacy = _legacy_chibi_config()
    if not legacy:
        return False
    try:
        old = json.loads(legacy.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return False
    old_folders = [f for f in (old.get("folders") or []) if f.get("path")]
    if len(old_folders) < 6:
        return False

    dest.parent.mkdir(parents=True, exist_ok=True)
    cfg = default_config()
    if dest.exists():
        try:
            cur = json.loads(dest.read_text(encoding="utf-8"))
            cfg.update(cur)
            # Already rich — do not clobber style the user just picked
            cur_n = len([f for f in (cur.get("folders") or []) if f.get("path")])
            if cur_n >= 6 and cur.get("_migrated_from") == "ChibiFolders":
                return False
            if cur_n >= len(old_folders):
                return False
        except json.JSONDecodeError:
            pass
    # Prefer the richer legacy folder/app lists
    cfg["folders"] = old.get("folders") or cfg["folders"]
    if old.get("apps"):
        cfg["apps"] = old["apps"]
    if old.get("style") and not (dest.exists() and cfg.get("style") not in (None, "hybrid")):
        # Keep AuraThemes style if user already chose one via themes
        pass
    if not dest.exists() and old.get("style"):
        cfg["style"] = old["style"]
    rm = {**cfg.get("rainmeter", {}), **(old.get("rainmeter") or {})}
    cfg["rainmeter"] = rm
    cfg["rainmeter"].setdefault("side", "right")
    cfg["rainmeter"].setdefault("size", 80)
    cfg["_migrated_from"] = "ChibiFolders"
    dest.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
    return True


def write_default_config(path: Path | None = None, overwrite: bool = False) -> Path:
    path = Path(path) if path else default_config_path()
    if path.exists() and not overwrite:
        # Still try a one-shot migrate if this config looks like a bare default
        try:
            cur = json.loads(path.read_text(encoding="utf-8"))
            n = len([f for f in (cur.get("folders") or []) if f.get("path")])
            if n <= 8 and migrate_legacy_config(path):
                return path
        except (OSError, json.JSONDecodeError):
            pass
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    if migrate_legacy_config(path):
        return path
    cfg = default_config()
    try:
        from .apps import discover_shortcuts
        cfg["apps"] = discover_shortcuts()
    except Exception:
        cfg["apps"] = []
    path.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
    return path


def state_path() -> Path:
    return data_dir() / "state.json"


def load_state() -> dict:
    p = state_path()
    if p.exists():
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            pass
    return {}


def save_state(state: dict):
    state_path().write_text(json.dumps(state, indent=2), encoding="utf-8")

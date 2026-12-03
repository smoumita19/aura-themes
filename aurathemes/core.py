"""Regenerate and apply icons when the wallpaper changes."""

from __future__ import annotations

import json
import logging
import os
import shutil
import time
from pathlib import Path

from . import ART_VERSION, host, rainmeter
from .apps import APPS, discover_shortcuts, ensure_desktop_app_shortcuts, sync_taskbar_pins
from .config import default_config_path, load_state, save_state
from .icons import render, safe_slug, save_ico
from .palette import theme_from_hex, theme_from_image, theme_id
from .styles import normalize_style

log = logging.getLogger("aurathemes")


def _common_desktop_hidden() -> bool:
    if not host.IS_WINDOWS:
        return False
    import winreg
    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Policies\Explorer",
        ) as k:
            val, _ = winreg.QueryValueEx(k, "NoCommonDesktop")
            return bool(val)
    except OSError:
        return False


def current_theme(cfg, wallpaper: Path | None = None):
    if cfg.get("fixed_colors"):
        return theme_from_hex(cfg["fixed_colors"])
    wallpaper = wallpaper or host.current_wallpaper()
    if wallpaper is None:
        return theme_from_hex(["#c8102e", "#2a1a22", "#8a7f8e"])
    return theme_from_image(wallpaper)


def _icon_key(tid: str, style: str, gen: int = 0) -> str:
    # Include gen so force-apply always gets a NEW path — Explorer caches .ico by path
    # and ignores overwrites of the same file.
    base = f"{tid}-{style}-v{ART_VERSION}"
    return f"{base}-g{gen}" if gen else base


def _entry_kind(entry: dict) -> str:
    if entry.get("app") or entry.get("kind") == "app":
        return "app"
    char = entry.get("character") or entry.get("app")
    if char == "folder" or entry.get("kind") == "folder":
        return "folder"
    return "character"


def _app_entries(cfg) -> list[dict]:
    entries = [dict(e) for e in (cfg.get("apps") or []) if e.get("path") and e.get("app")]
    want = {e["app"] for e in entries if e.get("app") in APPS}
    seen = {str(Path(e["path"])).lower() for e in entries}
    try:
        if host.IS_MACOS:
            from .macos import discover_desktop_aliases
            discovered = discover_desktop_aliases()
        else:
            discovered = discover_shortcuts()
    except Exception:
        discovered = []
    # If config has no apps yet, take everything we discovered
    accept_all = not want
    for d in discovered:
        if not accept_all and d.get("app") not in want:
            continue
        key = str(Path(d["path"])).lower()
        if key in seen:
            continue
        entries.append(d)
        seen.add(key)
    return entries


def _write_icon_files(img, icon_dir: Path, stem: str, style: str) -> Path:
    """Write platform icon file(s). Returns path passed to apply_*."""
    ico = icon_dir / f"{stem}.ico"
    png = icon_dir / f"{stem}.png"
    save_ico(img, ico, nearest=(style == "pixel"))
    img.convert("RGBA").save(png)
    return png if host.IS_MACOS else ico


def update(cfg, force: bool = False, wallpaper: Path | None = None) -> bool:
    """Render icons for the current theme and apply them. Returns True if anything changed."""
    host.require_desktop()
    state = load_state()
    theme = current_theme(cfg, wallpaper)
    tid = theme_id(theme)
    style = normalize_style(cfg.get("style"))
    if (
        not force
        and state.get("theme_id") == tid
        and state.get("art_version") == ART_VERSION
        and state.get("style") == style
    ):
        return False

    # Bust Explorer/Finder icon path cache on every force apply
    gen = int(state.get("icon_gen") or 0)
    if force:
        gen += 1
    key = _icon_key(tid, style, gen)

    root = host.data_dir()
    icon_dir = root / "icons" / key
    log.info(
        "Theme %s style=%s (art v%s gen=%s) platform=%s → %s",
        tid, style, ART_VERSION, gen,
        "macos" if host.IS_MACOS else "windows",
        icon_dir,
    )

    if host.IS_WINDOWS:
        try:
            prev = host.hide_common_desktop(True)
            if prev is not None or _common_desktop_hidden():
                if state.get("no_common_desktop_prev") is None:
                    state["no_common_desktop_prev"] = prev
                log.info("  Public Desktop icons hidden (NoCommonDesktop)")
            else:
                conflicts = host.public_desktop_conflicts()
                if conflicts:
                    log.info(
                        "  Public Desktop locked — requesting admin to remove duplicates: %s",
                        ", ".join(conflicts),
                    )
                    n = host.remove_public_desktop_duplicates(conflicts)
                    if n:
                        log.info("  Removed %s Public Desktop duplicate(s)", n)
        except Exception as e:
            log.warning("  Could not clear Public Desktop duplicates: %s", e)

        try:
            ensure_desktop_app_shortcuts(log=lambda m: log.info("%s", m))
        except Exception as e:
            log.warning("  Desktop exe→lnk failed: %s", e)

    # Refresh discovered apps
    try:
        if host.IS_MACOS:
            from .macos import discover_desktop_aliases
            cfg["apps"] = discover_desktop_aliases()
        else:
            cfg["apps"] = discover_shortcuts()
        cfg_path = default_config_path()
        if cfg_path.exists():
            user = json.loads(cfg_path.read_text(encoding="utf-8"))
            user["apps"] = [e for e in cfg["apps"] if not e.get("taskbar")]
            if host.IS_MACOS:
                user.setdefault("rainmeter", {})["enabled"] = False
            else:
                user.setdefault("rainmeter", {})["enabled"] = bool(
                    cfg.get("rainmeter", {}).get("enabled")
                )
            cfg_path.write_text(json.dumps(user, indent=2), encoding="utf-8")
    except Exception as e:
        log.warning("  App rediscovery failed: %s", e)

    # Folders
    for entry in cfg.get("folders") or []:
        path = entry.get("path")
        if not path:
            continue
        try:
            folder = Path(path)
            kind = _entry_kind(entry)
            name = entry.get("character") or "folder"
            if kind == "folder":
                name = "folder"
            label = entry.get("label") or folder.name or name
            stem = f"{kind}-{safe_slug(name)}-{safe_slug(label)}"
            primary = icon_dir / (f"{stem}.png" if host.IS_MACOS else f"{stem}.ico")
            if force or not primary.exists():
                img = render(
                    name, theme,
                    glow=cfg["glow"], border=cfg["sticker_border"], label=None,
                    style=style, kind=kind,
                )
                _write_icon_files(img, icon_dir, stem, style)
            host.apply_icon(folder, primary, state, root / "backups")
            log.info("  [%s] %s (%s) -> %s", style, name, label, path)
        except Exception as e:
            log.warning("  Skipped folder %s: %s", path, e)

    # Apps / aliases
    for entry in _app_entries(cfg):
        path = entry.get("path")
        app_id = entry.get("app")
        if not path or not app_id:
            continue
        if app_id not in APPS:
            log.warning("  Unknown app id %s", app_id)
            continue
        try:
            lnk = Path(path)
            label = entry.get("label") or APPS[app_id][0]
            stem = f"app-{safe_slug(app_id)}"
            primary = icon_dir / (f"{stem}.png" if host.IS_MACOS else f"{stem}.ico")
            if force or not primary.exists():
                img = render(
                    app_id, theme,
                    glow=cfg["glow"], border=cfg["sticker_border"], label=None,
                    style=style, kind="app",
                )
                _write_icon_files(img, icon_dir, stem, style)
            host.apply_shortcut_icon(lnk, primary, state)
            where = "taskbar" if entry.get("taskbar") else "app"
            log.info("  [%s] %s (%s) -> %s", where, app_id, label, path)
        except Exception as e:
            log.warning("  Skipped app %s: %s", path, e)

    if host.IS_WINDOWS:
        def _icon_for_app(app_id: str) -> Path:
            return icon_dir / f"app-{safe_slug(app_id)}.ico"

        try:
            sync_taskbar_pins(
                _app_entries(cfg),
                _icon_for_app,
                state,
                log=lambda m: log.info("%s", m),
            )
        except Exception as e:
            log.warning("  Taskbar sync failed: %s", e)

    host.notify_changed()

    # Rainmeter = Windows only. Deactivate before rewriting frames (file locks /
    # stale ImageName cache), then re-activate *after* Explorer restart.
    rm_configs: list[str] = []
    if host.IS_WINDOWS and cfg.get("rainmeter", {}).get("enabled"):
        try:
            rainmeter.deactivate(cfg)
            rm_configs = rainmeter.generate(cfg, theme, log=log.info)
        except Exception as e:
            log.warning("Rainmeter update failed: %s", e)
            rm_configs = []
    elif host.IS_WINDOWS:
        try:
            n = rainmeter.unload_all(cfg, delete_files=True)
            if n:
                log.info("  Unloaded %s leftover Rainmeter skin(s)", n)
        except Exception as e:
            log.warning("Rainmeter unload failed: %s", e)
    else:
        log.info("  Rainmeter skipped (macOS — Finder icons only)")

    if (root / "icons").exists():
        for old in (root / "icons").iterdir():
            if old.is_dir() and old.name != key:
                shutil.rmtree(old, ignore_errors=True)

    state["theme_id"] = tid
    state["art_version"] = ART_VERSION
    state["style"] = style
    state["icon_gen"] = gen
    state["platform"] = "macos" if host.IS_MACOS else "windows"
    save_state(state)

    # F5 is unreliable for custom icons — clear cache + restart Explorer
    if host.IS_WINDOWS:
        try:
            log.info("  Refreshing Explorer icon cache…")
            host.flush_icon_cache(restart_explorer=True)
        except Exception as e:
            log.warning("  Icon cache refresh failed: %s", e)

    # Explorer restart can leave Rainmeter skins stale or undrawn — load last
    if rm_configs:
        try:
            log.info("  Reloading Rainmeter dock (%s skins)…", len(rm_configs))
            rainmeter.activate(cfg, rm_configs)
        except Exception as e:
            log.warning("Rainmeter activate failed: %s", e)
    return True


def watch(cfg):
    """Check the wallpaper every few seconds and update when it changes."""
    host.require_desktop()
    last = None
    log.info("Watching wallpaper (every %ss)", cfg["poll_seconds"])
    while True:
        try:
            fp = host.fingerprint(host.current_wallpaper())
            if fp != last:
                last = fp
                update(cfg, force=True)
        except Exception:
            log.exception("watch error")
        time.sleep(cfg["poll_seconds"])

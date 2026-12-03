"""aurathemes command line.

  python -m aurathemes themes      pick a style with arrow keys then apply
  python -m aurathemes apply       set folder / app icons from wallpaper
  python -m aurathemes restore     put icons back (+ unload Rainmeter on Windows)
  python -m aurathemes preview     render a preview sheet
  python -m aurathemes init        create config.json
  python -m aurathemes watch       keep icons in sync with the wallpaper
  python -m aurathemes startup on  run the watcher automatically at login (Windows)
  python -m aurathemes rainmeter   animated desktop skins — Windows only
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from . import __version__, host, windows
from .characters import CHARACTERS, DESCRIPTIONS
from .config import default_config_path, load_config, load_state, save_state, write_default_config
from .draw import mix
from .icons import frames, render
from .palette import rgb_to_hex, theme_from_hex, theme_from_image
from .styles import STYLE_INFO, STYLES, normalize_style


def _setup_logging(to_file: bool):
    handlers = [logging.StreamHandler(sys.stdout)] if sys.stdout else []
    if to_file or not sys.stdout:
        handlers.append(logging.FileHandler(host.data_dir() / "aurathemes.log", encoding="utf-8"))
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", handlers=handlers)


def _theme_for_preview(args, cfg):
    if args.colors:
        return theme_from_hex([c for c in args.colors.split(",") if c.strip()])
    if args.wallpaper:
        return theme_from_image(args.wallpaper)
    from .core import current_theme
    return current_theme(cfg)


def _font(size):
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def _save_style(cfg_path: Path, style: str):
    path = Path(cfg_path)
    if path.exists():
        user = json.loads(path.read_text(encoding="utf-8"))
    else:
        write_default_config(path)
        user = json.loads(path.read_text(encoding="utf-8"))
    user["style"] = style
    path.write_text(json.dumps(user, indent=2), encoding="utf-8")


def _pick_style_arrows(current: str) -> str | None:
    """Interactive ↑/↓ theme picker. Enter = confirm, Esc = cancel."""
    styles = list(STYLES)
    idx = styles.index(current) if current in styles else 0

    def _draw():
        # ANSI clear + home (works in Windows Terminal / modern conhost)
        sys.stdout.write("\033[2J\033[H")
        sys.stdout.write("Themes  —  Up/Down move   Enter apply   Esc cancel\n\n")
        for i, name in enumerate(styles):
            mark = ">" if i == idx else " "
            cur = "  (current)" if name == current else ""
            sys.stdout.write(f"  {mark} {name:<8} {STYLE_INFO[name]}{cur}\n")
        sys.stdout.write("\n")
        sys.stdout.flush()

    # Windows: msvcrt. Elsewhere: try termios raw, else numbered fallback.
    if os.name == "nt":
        import msvcrt

        while True:
            _draw()
            key = msvcrt.getch()
            if key in (b"\r", b"\n"):
                return styles[idx]
            if key == b"\x1b":  # Esc
                return None
            if key in (b"\xe0", b"\x00"):
                key2 = msvcrt.getch()
                if key2 == b"H":  # up
                    idx = (idx - 1) % len(styles)
                elif key2 == b"P":  # down
                    idx = (idx + 1) % len(styles)
            elif key in (b"w", b"W", b"k"):
                idx = (idx - 1) % len(styles)
            elif key in (b"s", b"S", b"j"):
                idx = (idx + 1) % len(styles)
        return None

    # Non-Windows numbered fallback
    print("Themes — type a number and press Enter (blank = cancel)\n")
    for i, name in enumerate(styles, 1):
        cur = "  (current)" if name == current else ""
        print(f"  {i}) {name:<8} {STYLE_INFO[name]}{cur}")
    raw = input("\nChoice: ").strip()
    if not raw:
        return None
    try:
        n = int(raw)
    except ValueError:
        return None
    if 1 <= n <= len(styles):
        return styles[n - 1]
    return None


def cmd_themes(args, cfg, cfg_path):
    """Pick a visual style interactively, then apply it in one step."""
    host.require_desktop()
    current = normalize_style(cfg.get("style"))
    # Optional non-interactive: `themes pixel`
    if getattr(args, "name", None):
        style = normalize_style(args.name)
        if args.name.strip().lower() not in STYLES:
            print(f"Unknown theme '{args.name}'. Choose: {', '.join(STYLES)}")
            return
    else:
        if not sys.stdin.isatty():
            print("Not a TTY. Use: python -m aurathemes themes <hybrid|pixel|glass|neon>")
            return
        style = _pick_style_arrows(current)
        # leave a clean line after ANSI UI
        sys.stdout.write("\033[2J\033[H")
        sys.stdout.flush()
        if style is None:
            print("Cancelled.")
            return

    _save_style(cfg_path, style)
    cfg["style"] = style

    # Rainmeter: Windows only. On macOS always off.
    want_rm = False
    if host.IS_WINDOWS:
        want_rm = not bool(getattr(args, "no_rainmeter", False))
        if getattr(args, "rainmeter", False):
            want_rm = True
    cfg.setdefault("rainmeter", {})["enabled"] = want_rm
    if Path(cfg_path).exists():
        user = json.loads(Path(cfg_path).read_text(encoding="utf-8"))
        user.setdefault("rainmeter", {})["enabled"] = want_rm
        user["rainmeter"].setdefault("size", 80)
        user["rainmeter"].setdefault("frames", 12)
        user["rainmeter"].setdefault("side", "right")
        user["rainmeter"].setdefault("margin", 28)
        user["rainmeter"].setdefault("top", 48)
        user["rainmeter"].setdefault("gap", 18)
        cfg["rainmeter"].update({
            k: user["rainmeter"].get(k, cfg["rainmeter"].get(k))
            for k in ("size", "frames", "side", "margin", "top", "gap", "exe", "skins_dir")
        })
        Path(cfg_path).write_text(json.dumps(user, indent=2), encoding="utf-8")

    print(f"Applying theme '{style}' — {STYLE_INFO[style]}")
    if host.IS_MACOS:
        print("Platform: macOS (Finder folder icons; no Rainmeter)")
    elif want_rm:
        print("Rainmeter: on — right-side vertical stack (use --no-rainmeter to skip)")
    else:
        print("Rainmeter skins: off")
    _setup_logging(False)
    from .core import update
    update(cfg, force=True)
    print("Done! Theme applied.")
    if host.IS_MACOS:
        print("If a folder still looks old, relaunch Finder (Option-right-click Dock → Relaunch).")
    else:
        print("Explorer was restarted to reload icons (F5 is not enough on Windows).")
        print("Run `python -m aurathemes refresh` anytime icons look stuck.")


def cmd_refresh(args, cfg):
    """Clear Windows icon cache, restart Explorer, and reload Rainmeter dock."""
    host.require_desktop()
    if not host.IS_WINDOWS:
        print("On macOS: Option-right-click Finder in the Dock → Relaunch.")
        return
    from . import rainmeter

    print("Clearing icon cache and restarting Explorer…")
    host.flush_icon_cache(restart_explorer=True)
    if cfg.get("rainmeter", {}).get("enabled"):
        configs = rainmeter.list_configs(cfg)
        if configs:
            print(f"Reloading Rainmeter dock ({len(configs)} skins)…")
            rainmeter.activate(cfg, configs)
    print("Done. Desktop + Rainmeter should show the latest icons.")


def cmd_preview(args, cfg):
    theme = _theme_for_preview(args, cfg)
    style = normalize_style(getattr(args, "style", None) or cfg.get("style"))
    names = list(CHARACTERS)
    bg = mix(theme["ink"], (0, 0, 0), 0.3) + (255,)
    out = Path(args.out)
    kw = dict(glow=cfg["glow"], border=cfg["sticker_border"], style=style)
    if args.gif:
        cell = 160
        nframes = 36
        sets = [frames(n, theme, count=nframes, size=cell, seed=i, **kw) for i, n in enumerate(names)]
        pics = []
        for k in range(nframes):
            sheet = Image.new("RGBA", (cell * 4, cell * 2), bg)
            for i, s in enumerate(sets):
                sheet.alpha_composite(s[k], ((i % 4) * cell, (i // 4) * cell))
            pics.append(sheet.convert("RGB"))
        out = out.with_suffix(".gif")
        pics[0].save(out, save_all=True, append_images=pics[1:], duration=100, loop=0)
    else:
        cell, label_h = 256, 34
        sheet = Image.new("RGBA", (cell * 4, (cell + label_h) * 2), bg)
        d = ImageDraw.Draw(sheet)
        font = _font(20)
        for i, n in enumerate(names):
            x, y = (i % 4) * cell, (i // 4) * (cell + label_h)
            sheet.alpha_composite(render(n, theme, **kw), (x, y))
            d.text((x + cell / 2, y + cell + 4), n, fill=(240, 232, 236), font=font, anchor="mt")
        sheet.save(out)
    print(f"Preview saved to {out.resolve()}  [style={style}]")
    print("Theme: " + ", ".join(f"{k} {rgb_to_hex(v)}" for k, v in theme.items()))


def cmd_style(args, cfg, cfg_path):
    """List / set style. With a name, also apply unless --no-apply."""
    if args.name:
        style = normalize_style(args.name)
        if args.name.strip().lower() not in STYLES:
            print(f"Unknown style '{args.name}'. Choose: {', '.join(STYLES)}")
            return
        _save_style(cfg_path, style)
        cfg["style"] = style
        print(f"Style set to '{style}' — {STYLE_INFO[style]}")
        if not getattr(args, "no_apply", False):
            host.require_desktop()
            _setup_logging(False)
            from .core import update
            update(cfg, force=True)
            print("Done! Icons updated.")
        return
    current = normalize_style(cfg.get("style"))
    print(f"Current style: {current}")
    for name in STYLES:
        mark = "*" if name == current else " "
        print(f"  {mark} {name:<8} {STYLE_INFO[name]}")
    print("\nTip: python -m aurathemes themes   (Up/Down, then Enter to apply)")


def cmd_init(args, cfg_path):
    path = write_default_config(cfg_path, overwrite=args.force)
    print(f"Config: {path}")
    print("Edit it to choose folders and characters, then run: python -m aurathemes themes")
    if host.IS_WINDOWS and not args.no_open:
        os.startfile(path)  # type: ignore[attr-defined]
    elif host.IS_MACOS and not args.no_open:
        subprocess.Popen(["open", str(path)])


def cmd_apply(args, cfg, cfg_path):
    from .core import update
    _setup_logging(False)
    if getattr(args, "style", None):
        style = normalize_style(args.style)
        cfg["style"] = style
        _save_style(cfg_path, style)
    changed = update(cfg, force=True)
    print("Done! Icons updated." if changed else "Icons already up to date.")
    if host.IS_WINDOWS:
        print("Explorer was restarted to reload icons.")
    else:
        print("Relaunch Finder if icons look cached.")


def cmd_watch(args, cfg):
    from .core import watch
    _setup_logging(True)
    watch(cfg)


def cmd_startup(args, cfg_path):
    if not host.IS_WINDOWS:
        print("Login startup is Windows-only. On macOS use: python -m aurathemes watch")
        return
    windows.require_windows()
    if args.state == "on":
        exe = Path(sys.executable)
        pyw = exe.with_name("pythonw.exe")
        runner = Path(__file__).resolve().parent / "__main__.py"
        command = f'"{pyw if pyw.exists() else exe}" "{runner}" watch --config "{cfg_path}"'
        host.set_startup(True, command)
        print("Watcher will start automatically when you log in.")
        print("Starting it now in the background...")
        flags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
        subprocess.Popen(command, creationflags=flags, close_fds=True)
    else:
        host.set_startup(False)
        print("Removed from startup. (A watcher that is already running stops at next logout,")
        print("or end 'pythonw.exe' in Task Manager.)")


def cmd_rainmeter(args, cfg, cfg_path):
    if not host.IS_WINDOWS:
        print("Rainmeter is Windows-only. On macOS, Finder icons come from `themes` / `apply`.")
        return
    windows.require_windows()
    from . import rainmeter
    from .core import current_theme
    cfg["rainmeter"]["enabled"] = True
    p = Path(cfg_path)
    if not p.exists():
        write_default_config(p)
    user = json.loads(p.read_text(encoding="utf-8"))
    rm = user.setdefault("rainmeter", {})
    rm["enabled"] = True
    rm.setdefault("side", "right")
    rm.setdefault("size", 80)
    rm.setdefault("margin", 28)
    rm.setdefault("top", 48)
    rm.setdefault("gap", 18)
    cfg["rainmeter"].update(rm)
    p.write_text(json.dumps(user, indent=2), encoding="utf-8")
    print("Rendering Rainmeter dock (right-edge vertical stack)...")
    rainmeter.deactivate(cfg)
    configs = rainmeter.generate(cfg, current_theme(cfg))
    rainmeter.activate(cfg, configs)
    print(f"Skins written to {rainmeter.skins_root(cfg)}")
    print("Docked on the right. Drag if needed; next apply re-snaps the column.")
    print("Use `restore` or `themes … --no-rainmeter` to clear floaters.")


def cmd_restore(args, cfg):
    host.require_desktop()
    from . import rainmeter

    state = load_state()
    n = host.restore_all(state)
    ns = host.restore_shortcuts(state)

    extra = 0
    unloaded = 0
    if host.IS_WINDOWS:
        from .apps import taskbar_pins_dir
        scan_dirs = [Path.home() / "Desktop", taskbar_pins_dir()]
        for folder in scan_dirs:
            if not folder.exists():
                continue
            for lnk in folder.glob("*.lnk"):
                try:
                    tgt, loc = windows._ps_shortcut_get(lnk)
                except Exception:
                    continue
                loc_l = (loc or "").lower()
                if "aurathemes" not in loc_l and "chibifolders" not in loc_l:
                    continue
                try:
                    t = str(lnk).replace("'", "''")
                    icon = ((tgt + ",0") if tgt else "").replace("'", "''")
                    subprocess.check_call(
                        ["powershell", "-NoProfile", "-Command",
                         f"$s=New-Object -ComObject WScript.Shell; $l=$s.CreateShortcut('{t}'); "
                         f"$l.IconLocation='{icon}'; $l.Save()"],
                        stderr=subprocess.DEVNULL,
                    )
                    extra += 1
                except Exception:
                    pass
        try:
            unloaded = rainmeter.unload_all(cfg, delete_files=True)
        except Exception as e:
            print(f"Rainmeter unload note: {e}")
        if "no_common_desktop_prev" in state:
            try:
                prev = state.pop("no_common_desktop_prev")
                host.hide_common_desktop(bool(prev) if prev is not None else False)
            except Exception as e:
                print(f"Could not restore Public Desktop visibility: {e}")

    cfg_path = default_config_path()
    if cfg_path.exists():
        user = json.loads(cfg_path.read_text(encoding="utf-8"))
        user.setdefault("rainmeter", {})["enabled"] = False
        cfg_path.write_text(json.dumps(user, indent=2), encoding="utf-8")

    state.pop("theme_id", None)
    save_state(state)
    print(f"Restored {n} folder(s) and {ns + extra} shortcut(s).")
    if host.IS_WINDOWS:
        print(f"Unloaded {unloaded} Rainmeter skin(s).")
        try:
            host.flush_icon_cache(restart_explorer=True)
            print("Explorer restarted so restored icons show up.")
        except Exception as e:
            print(f"Could not refresh Explorer: {e}")
            print("Run: python -m aurathemes refresh")
    else:
        print("Finder custom icons cleared. Relaunch Finder if anything looks cached.")


def cmd_characters(args, cfg):
    from .apps import APPS
    print("Known folders / characters:")
    for name in CHARACTERS:
        print(f"  {name:<12} {DESCRIPTIONS.get(name, '')}")
    print("\nKnown apps:")
    for app_id, (label, _) in APPS.items():
        print(f"  {app_id:<12} {label}")


def main(argv=None):
    p = argparse.ArgumentParser(prog="aurathemes", description="Wallpaper-aware desktop icon themes for Windows and macOS.")
    p.add_argument("--config", help="path to config.json (default: %%LOCALAPPDATA%%\\AuraThemes\\config.json)")
    p.add_argument("--version", action="version", version=__version__)
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("init", help="create a config file")
    s.add_argument("--force", action="store_true", help="overwrite an existing config")
    s.add_argument("--no-open", action="store_true", help="don't open the config afterwards")

    s = sub.add_parser("preview", help="render a preview image")
    s.add_argument("--wallpaper", help="use this image instead of the current wallpaper")
    s.add_argument("--colors", help="comma-separated hex colors, e.g. '#c8102e,#2a1a22'")
    s.add_argument("--style", choices=list(STYLES), help="visual style (default: config style)")
    s.add_argument("--gif", action="store_true", help="render the idle animation as a GIF")
    s.add_argument("--out", default="aura-preview.png")

    s = sub.add_parser("themes", help="pick a theme with arrow keys then apply")
    s.add_argument("name", nargs="?", help="optional: hybrid | pixel | glass | neon (skip menu)")
    s.add_argument("--rainmeter", action="store_true", help="force Rainmeter floating skins on")
    s.add_argument("--no-rainmeter", action="store_true", help="skip Rainmeter (no floating desktop skins)")

    s = sub.add_parser("apply", help="apply icons now")
    s.add_argument("--style", choices=list(STYLES), help="set style and apply in one step")

    sub.add_parser("watch", help="keep icons in sync with the wallpaper")
    s = sub.add_parser("startup", help="run the watcher at login")
    s.add_argument("state", choices=["on", "off"])
    sub.add_parser("rainmeter", help="create right-edge Rainmeter dock skins (Windows)")
    sub.add_parser("restore", help="restore original icons (+ unload Rainmeter on Windows)")
    sub.add_parser("refresh", help="clear Windows icon cache and restart Explorer")
    sub.add_parser("characters", help="list available characters")
    s = sub.add_parser("style", help="list or set the visual style (applies by default)")
    s.add_argument("name", nargs="?", help="hybrid | pixel | glass | neon")
    s.add_argument("--no-apply", action="store_true", help="only save style, don't apply yet")

    args = p.parse_args(argv)
    cfg_path = Path(args.config) if args.config else default_config_path()

    if args.cmd == "init":
        return cmd_init(args, cfg_path)
    if args.cmd == "startup":
        return cmd_startup(args, cfg_path)

    if args.cmd in ("apply", "watch", "themes", "style"):
        from .config import migrate_legacy_config
        if not cfg_path.exists():
            write_default_config(cfg_path)
            print(f"Created config at {cfg_path}")
        elif migrate_legacy_config(cfg_path):
            print(f"Imported folders/apps from previous ChibiFolders config → {cfg_path}")
    cfg = load_config(cfg_path)

    return {
        "preview": lambda: cmd_preview(args, cfg),
        "themes": lambda: cmd_themes(args, cfg, cfg_path),
        "apply": lambda: cmd_apply(args, cfg, cfg_path),
        "watch": lambda: cmd_watch(args, cfg),
        "rainmeter": lambda: cmd_rainmeter(args, cfg, cfg_path),
        "restore": lambda: cmd_restore(args, cfg),
        "refresh": lambda: cmd_refresh(args, cfg),
        "characters": lambda: cmd_characters(args, cfg),
        "style": lambda: cmd_style(args, cfg, cfg_path),
    }[args.cmd]()


if __name__ == "__main__":
    main()

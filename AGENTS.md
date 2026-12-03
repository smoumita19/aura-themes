# Aura Themes — Agent Guide

Wallpaper-aware cute folder/app icons for **Windows** and **macOS**.

## Product model (do not confuse these)

| Surface | Platform | What it is | Command |
|--------|----------|------------|---------|
| **Explorer icons** | Windows | Static `.ico` via `desktop.ini` / shortcut `IconLocation` | `themes` / `apply` |
| **Finder icons** | macOS | Custom folder icons via AppKit `setIcon` | `themes` / `apply` |
| **Rainmeter skins** | Windows only | Floating PNGs — **right-edge vertical dock** | on with `themes`; `--no-rainmeter` to skip |
| **Restore** | Both | Reverts icons; on Windows also unloads Rainmeter | `restore` |

- Generic custom folders use character `folder` — **no Rainmeter** floaters.
- Known roles (`keeper`, `lantern`, …) get themed icons; on Windows also Rainmeter dock skins.
- **Windows taskbar:** Explorer + Edge pins update automatically. For Cursor / VS Code / Chrome: unpin → open themed desktop shortcut → Pin to taskbar.
- **macOS Dock:** signed `.app` icons are **not** rewritten (code signing). Theme Desktop aliases instead.
- Public Desktop duplicates (Windows): apply tries to clear overlapping Public `.lnk` files.

## Styles

`hybrid` | `pixel` | `glass` | `neon` | `cars` — recolor from wallpaper (`palette.py`).

Bump `ART_VERSION` in `aurathemes/__init__.py` when rendered art changes.

## Layout

```
aura-themes/
  AGENTS.md
  docs/THEME_DEV.md
  .cursor/rules|skills/…
  aurathemes/
    host.py              # platform facade (win32 | darwin)
    windows.py           # Explorer, shortcuts, Public Desktop
    macos.py             # Finder icons, wallpaper via System Events
    styles/              # hybrid|pixel|glass|neon|cars + common
    apps.py / core.py / cli.py / rainmeter.py / …
    assets/characters|pixel/
  tests/
  tools/
  references/
  previews/
```

Runtime data:
- Windows: `%LOCALAPPDATA%\AuraThemes\`
- macOS: `~/Library/Application Support/AuraThemes/`

## Agents

| Ask for | Agent / skill |
|---------|----------------|
| “fix / change / implement …” | **implementer** |
| “make a new theme …” | **theme-author** → **theme-tester** |
| “test / QA this theme” | **theme-tester** |
| “audit …” | **project-audit** |

Ship pipeline: **test → short audit → report** (`.cursor/rules/ship-pipeline.mdc`).

## CLI

```bash
# Both platforms
python -m aurathemes themes pixel
python -m aurathemes apply
python -m aurathemes restore
python -m aurathemes watch

# Windows only
python -m aurathemes themes pixel --no-rainmeter
python -m aurathemes rainmeter
python -m aurathemes startup on
```

## macOS setup

```bash
python3 -m pip install -e .
python3 -m aurathemes init
python3 -m aurathemes themes hybrid
```

Requires: Python 3.9+, Pillow, osascript (built-in). Rainmeter does not run on Mac.

## Invariants

1. ICO mips — always multi-size via `icons.save_ico` (Windows).
2. Rainmeter — Windows only; right dock via `!Move`; unload on restore.
3. hybrid ≠ glass; neon = outline-only.
4. Never mirror Public→User Desktop when a same-named shortcut exists.
5. Bare `.exe` on Windows Desktop → `.lnk` + quarantine.
6. Never rewrite macOS `.app` bundle icons.

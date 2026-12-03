---
name: theme-author
description: >-
  Create or extend a Aura Themes visual theme (hybrid/pixel/glass/neon or a new
  style). Use when the user asks to make a new theme, add a style, design folder
  icons, or implement wallpaper-aware icon art.
---

# Theme author

## Goal

Ship a **visually distinct** style that recolors from wallpaper and works for:
characters, generic `folder`, and apps — plus Rainmeter frames when enabled.

## Before coding

1. Read `AGENTS.md` and `docs/THEME_DEV.md`.
2. Ask for: name, reference look (or `compare-*.jpg`), must-not-look-like (e.g. not glass).
3. Pick a short style id: lowercase ascii (`aurora`, `ink`, …).

## Implementation checklist

1. Add renderer in `aurathemes/styles/` as `{id}.py` with `render(name, theme, frame, kind)`.
2. Register in `aurathemes/styles/__init__.py` → `STYLES`, `STYLE_INFO`, `RENDERERS`.
3. Do **not** reuse another style’s shell unless the brief says so (`_glass_shell` is glass-only).
4. Kind handling: `character` | `folder` | `app` must all produce readable 32–48px icons.
5. Bump `ART_VERSION` in `aurathemes/__init__.py`.
6. Generate preview: `python -m aurathemes preview --style {id} --out previews/{id}.png`
7. Hand off to **theme-tester** — do not claim done until tests pass.

## Invariants

- Wallpaper colors from `theme` dict (`glow`, `accent`, `front_hi`, `ink`, …).
- Explorer icons: no on-image label; multi-size ICO via `save_ico` (NEAREST only for pixel-like art).
- Neon-like = outline empty center; glass-like = frosted fill — never identical.
- Rainmeter: skip `kind=folder` / character `folder`.

## Output to user

- Style id + one-line description
- Files touched
- Preview path
- Tell them to run theme-tester next (or `pytest tests/test_styles.py -k {id}`)

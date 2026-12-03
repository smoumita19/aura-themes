---
name: theme-tester
description: >-
  Validate a Aura Themes theme after implementation. Use when the user asks to
  test a theme, QA icons, compare styles, verify neon vs glass, or check apply /
  Rainmeter / ICO quality before shipping a style.
---

# Theme tester

## Goal

Prove a style is **distinct**, **crisp at desktop sizes**, and **safe to apply**.

## Steps

1. Read `AGENTS.md` + `docs/THEME_DEV.md`.
2. Run automated tests:
   ```bash
   pytest tests/test_styles.py -q
   pytest tests/test_styles.py -k <style_id> -q
   ```
3. Build compare sheet against other styles:
   ```bash
   python tools/compare_styles.py --styles hybrid,glass,neon,pixel,<id> --out previews/compare-<id>.png
   ```
4. Visually inspect (Read tool on PNGs): character + folder + one app for the new style vs glass/neon/hybrid.
5. Optional live apply (Windows only, ask first):
   ```bash
   python -m aurathemes themes <id> --no-rainmeter
   ```
   Then F5; verify `desktop.ini` IconResource contains `-{id}-v`.
6. If Rainmeter requested: confirm only known-role skins exist (no `Folder*` skins).

## Fail if

- Pixel diff vs another style is near-zero for keeper/app samples
- ICO has fewer than 7 mip sizes or only 16×16
- Hybrid apps look like glass tiles
- Neon has a filled frosted body like glass
- ART_VERSION not bumped after art change

## Report format

- Pass / Fail
- Distinctness notes (vs each existing style)
- ICO / preview paths checked
- P0 fixes if any (file + line guidance)

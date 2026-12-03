"""Known application icons — wallpaper-recolored glyphs (not trademark clones).

Each app gets a simple cute symbol that reads as that tool, drawn from scratch
so the pack stays original. Shortcuts are matched by filename keywords.
"""

from __future__ import annotations

import os
import shutil
from pathlib import Path

from PIL import ImageDraw

from .draw import WHITE, mix

# id -> (label, match keywords for .lnk / .exe names)
APPS = {
    "chrome": ("Chrome", ("google chrome", "chrome")),
    "edge": ("Edge", ("microsoft edge", "edge", "work - edge")),
    "firefox": ("Firefox", ("firefox",)),
    "vscode": ("VS Code", ("visual studio code", "vscode", "code")),
    "cursor": ("Cursor", ("cursor",)),
    "docker": ("Docker", ("docker desktop", "docker")),
    "postman": ("Postman", ("postman",)),
    "idea": ("IntelliJ", ("intellij", "idea")),
    "git": ("Git Bash", ("git bash", "git")),
    "ollama": ("Ollama", ("ollama",)),
    "antigravity": ("Antigravity", ("antigravity",)),
    "explorer": ("Explorer", ("file explorer", "explorer")),
}

APP_IDS = tuple(APPS.keys())

# Well-known install paths when desktop only has a loose .exe
_EXE_CANDIDATES = {
    "firefox": (
        r"C:\Program Files\Mozilla Firefox\firefox.exe",
        r"C:\Program Files (x86)\Mozilla Firefox\firefox.exe",
    ),
    "chrome": (
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    ),
    "edge": (
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    ),
}


def match_app(name: str) -> str | None:
    """Return app id if ``name`` (shortcut/file stem) matches a known app."""
    n = (name or "").lower().replace(".lnk", "").replace(".exe", "").strip()
    # Longer / more specific keywords first
    ranked = []
    for app_id, (_, keys) in APPS.items():
        for k in keys:
            if k in n:
                ranked.append((len(k), app_id))
    if not ranked:
        return None
    ranked.sort(reverse=True)
    return ranked[0][1]


def taskbar_pins_dir() -> Path:
    return (
        Path.home()
        / "AppData"
        / "Roaming"
        / "Microsoft"
        / "Internet Explorer"
        / "Quick Launch"
        / "User Pinned"
        / "TaskBar"
    )


def os_environ_public_desktop() -> str:
    return os.environ.get("PUBLIC", r"C:\Users\Public") + r"\Desktop"


def _rank(p: Path) -> int:
    """Lower = preferred. User Desktop beats Public Desktop beats Start Menu."""
    s = str(p).lower()
    public = os_environ_public_desktop().lower()
    if s.startswith(public.lower()):
        return 3
    if "\\desktop\\" in s or s.endswith("\\desktop"):
        return 0
    if "start menu" in s:
        return 2
    return 1


def discover_shortcuts() -> list[dict]:
    """Find desktop / Start Menu / taskbar-pin shortcuts for known apps.

    Prefers the user Desktop over Public Desktop so we never theme both
    (Public is often ACL-locked and stacking both causes duplicate icons).
    """
    homes = []
    user = Path.home()
    homes.append(user / "Desktop")
    start = Path.home() / "AppData" / "Roaming" / "Microsoft" / "Windows" / "Start Menu" / "Programs"
    if start.exists():
        homes.append(start)
    # Public last — only used if user Desktop has no match for that app
    public = Path(os_environ_public_desktop())
    if public.exists():
        homes.append(public)

    found: dict[str, Path] = {}
    for root in homes:
        if not root.exists():
            continue
        for p in root.rglob("*"):
            if p.suffix.lower() != ".lnk":
                continue
            app_id = match_app(p.stem)
            if not app_id:
                continue
            prev = found.get(app_id)
            if prev is None or _rank(p) < _rank(prev):
                found[app_id] = p

    out = [
        {"path": str(path), "app": app_id, "label": APPS[app_id][0]}
        for app_id, path in sorted(found.items(), key=lambda x: x[0])
    ]

    # Taskbar pins are separate .lnk files — theme them so pins match desktop
    tb = taskbar_pins_dir()
    if tb.exists():
        seen = {e["path"].lower() for e in out}
        for p in tb.glob("*.lnk"):
            app_id = match_app(p.stem)
            if not app_id:
                continue
            key = str(p).lower()
            if key in seen:
                continue
            out.append({
                "path": str(p),
                "app": app_id,
                "label": APPS[app_id][0],
                "taskbar": True,
            })
            seen.add(key)
    return out


def ensure_desktop_app_shortcuts(log=None) -> list[dict]:
    """Turn bare desktop .exe copies into themed-able .lnk shortcuts.

    Windows cannot recolor a raw .exe on the Desktop; we create a .lnk to the
    real install path and quarantine the loose .exe so only one icon remains.
    """
    from . import windows

    desk = Path.home() / "Desktop"
    if not desk.exists():
        return []
    qdir = windows.data_dir() / "quarantine" / "desktop-exes"
    created: list[dict] = []

    for p in list(desk.iterdir()):
        if p.suffix.lower() != ".exe":
            continue
        app_id = match_app(p.stem)
        if not app_id:
            continue
        lnk = desk / f"{APPS[app_id][0]}.lnk"
        # Prefer an already-named shortcut if present
        if not lnk.exists():
            alt = desk / f"{p.stem}.lnk"
            if alt.exists():
                lnk = alt

        target = _resolve_exe_target(app_id, p)
        if target is None:
            if log:
                log(f"  Could not resolve install path for {p.name}")
            continue

        try:
            if not lnk.exists():
                windows.create_shortcut(lnk, target)
                if log:
                    log(f"  Created desktop shortcut {lnk.name} -> {target}")
            # Quarantine the loose exe so the desktop isn't double-stacked
            if p.exists() and p.resolve() != Path(target).resolve():
                qdir.mkdir(parents=True, exist_ok=True)
                dest = qdir / p.name
                if dest.exists():
                    dest.unlink()
                shutil.move(str(p), str(dest))
                if log:
                    log(f"  Moved {p.name} off Desktop (quarantine)")
            created.append({"path": str(lnk), "app": app_id, "label": APPS[app_id][0]})
        except OSError as e:
            if log:
                log(f"  Skipped exe→lnk for {p.name}: {e}")
    return created


def sync_taskbar_pins(app_entries: list[dict], icon_for_app, state: dict, log=None) -> int:
    """Update classic TaskBar .lnk pins; optionally add pins for themed desktop apps.

    Win11 often keeps some pins without a Quick Launch .lnk — those cannot be
    recolored safely. We still refresh every classic pin we can find.
    """
    from . import windows

    tb = taskbar_pins_dir()
    tb.mkdir(parents=True, exist_ok=True)
    updated = 0

    # Index desktop/start entries (non-taskbar) by app
    by_app: dict[str, dict] = {}
    for e in app_entries:
        if e.get("taskbar"):
            continue
        app_id = e.get("app")
        if app_id and app_id not in by_app:
            by_app[app_id] = e

    # Theme existing taskbar pins
    for p in tb.glob("*.lnk"):
        app_id = match_app(p.stem)
        if not app_id or app_id not in by_app:
            continue
        try:
            ico = icon_for_app(app_id)
            windows.apply_shortcut_icon(p, ico, state)
            updated += 1
            if log:
                log(f"  [taskbar] {app_id} -> {p.name}")
        except Exception as e:
            if log:
                log(f"  [taskbar] skip {p.name}: {e}")

    # Ensure Explorer / Edge pins exist when we theme those apps
    for app_id, label in (("explorer", "File Explorer"), ("edge", "Microsoft Edge")):
        if app_id not in by_app:
            continue
        pin = tb / f"{label}.lnk"
        src = Path(by_app[app_id]["path"])
        try:
            tgt, _ = windows._ps_shortcut_get(src)
        except Exception:
            tgt = ""
        if not tgt:
            continue
        try:
            ico = icon_for_app(app_id)
            if not pin.exists():
                windows.create_shortcut(pin, Path(tgt), icon=ico)
            else:
                windows.apply_shortcut_icon(pin, ico, state)
            updated += 1
        except Exception as e:
            if log:
                log(f"  [taskbar] could not sync {label}: {e}")

    return updated


def _resolve_exe_target(app_id: str, desktop_exe: Path) -> Path | None:
    for cand in _EXE_CANDIDATES.get(app_id, ()):
        p = Path(cand)
        if p.exists():
            return p
    # Desktop copy may itself be the real binary
    if desktop_exe.exists() and desktop_exe.stat().st_size > 50_000:
        return desktop_exe
    return None


def draw_app(d: ImageDraw.ImageDraw, app_id: str, cx: int, cy: int, colors: dict, outline=False):
    """Draw an app glyph centered at (cx, cy)."""
    a, g, ink, cream = colors["accent"], colors["glow"], colors["ink"], colors["cream"]
    w = 4 if not outline else 4
    fill = None if outline else cream
    line = ink

    if app_id == "chrome":
        # three-petal circle
        r = 36
        if not outline:
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=a)
            d.pieslice([cx - r, cy - r, cx + r, cy + r], 0, 120, fill=g)
            d.pieslice([cx - r, cy - r, cx + r, cy + r], 120, 240, fill=mix(a, WHITE, 0.25))
            d.ellipse([cx - 14, cy - 14, cx + 14, cy + 14], fill=cream, outline=ink, width=3)
        else:
            d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=line, width=w)
            d.ellipse([cx - 14, cy - 14, cx + 14, cy + 14], outline=line, width=w)

    elif app_id == "edge":
        # wave swoosh
        d.ellipse([cx - 38, cy - 30, cx + 38, cy + 34], outline=line, width=w, fill=None if outline else mix(a, g, 0.4))
        d.arc([cx - 40, cy - 10, cx + 20, cy + 36], 200, 40, fill=line, width=w + 2)
        if not outline:
            d.ellipse([cx + 4, cy - 8, cx + 28, cy + 16], fill=cream)

    elif app_id == "firefox":
        d.ellipse([cx - 36, cy - 36, cx + 36, cy + 36], fill=None if outline else g, outline=line, width=w)
        d.arc([cx - 28, cy - 40, cx + 40, cy + 20], 200, 40, fill=line, width=w + 2)
        if not outline:
            d.ellipse([cx - 10, cy - 8, cx + 18, cy + 20], fill=cream)

    elif app_id in ("vscode", "cursor", "antigravity"):
        # angled ribbon / chevron (editor)
        pts = [(cx - 28, cy - 36), (cx + 32, cy - 8), (cx + 32, cy + 8), (cx - 28, cy + 36),
               (cx - 28, cy + 16), (cx + 8, cy), (cx - 28, cy - 16)]
        if outline:
            d.line(pts + [pts[0]], fill=line, width=w)
        else:
            col = a if app_id == "vscode" else (g if app_id == "cursor" else mix(a, g, 0.5))
            d.polygon(pts, fill=col, outline=ink)
            d.polygon([(cx - 20, cy - 20), (cx + 12, cy), (cx - 20, cy + 20)], fill=cream)

    elif app_id == "docker":
        # whale-ish blocks
        if outline:
            d.rounded_rectangle([cx - 40, cy - 4, cx + 40, cy + 28], radius=10, outline=line, width=w)
            for i in range(3):
                d.rectangle([cx - 28 + i * 18, cy - 22, cx - 14 + i * 18, cy - 4], outline=line, width=w)
        else:
            d.rounded_rectangle([cx - 40, cy - 4, cx + 40, cy + 28], radius=10, fill=a, outline=ink, width=w)
            for i in range(3):
                d.rectangle([cx - 28 + i * 18, cy - 22, cx - 14 + i * 18, cy - 4], fill=g, outline=ink, width=2)
            d.ellipse([cx + 28, cy + 4, cx + 44, cy + 20], fill=cream)

    elif app_id == "postman":
        # rocket
        d.ellipse([cx - 18, cy - 36, cx + 18, cy + 8], fill=None if outline else g, outline=line, width=w)
        d.polygon([(cx - 18, cy - 4), (cx, cy + 36), (cx + 18, cy - 4)],
                  fill=None if outline else a, outline=line)
        if not outline:
            d.ellipse([cx - 8, cy - 24, cx + 8, cy - 8], fill=cream)

    elif app_id == "idea":
        d.rounded_rectangle([cx - 32, cy - 36, cx + 32, cy + 36], radius=8,
                            fill=None if outline else mix(ink, a, 0.4), outline=line, width=w)
        # abstract "A"/brackets
        d.line([(cx - 14, cy + 16), (cx, cy - 18), (cx + 14, cy + 16)], fill=line if outline else g, width=5)
        d.line([(cx - 8, cy + 4), (cx + 8, cy + 4)], fill=line if outline else cream, width=3)

    elif app_id == "git":
        # node diamond
        d.line([(cx, cy - 34), (cx, cy + 34)], fill=line, width=w + 1)
        d.line([(cx, cy), (cx + 28, cy - 20)], fill=line, width=w + 1)
        for x, y in ((cx, cy - 34), (cx, cy), (cx, cy + 34), (cx + 28, cy - 20)):
            d.ellipse([x - 8, y - 8, x + 8, y + 8], fill=None if outline else g, outline=line, width=w)

    elif app_id == "ollama":
        # friendly blob
        d.ellipse([cx - 36, cy - 28, cx + 36, cy + 36], fill=None if outline else cream, outline=line, width=w)
        d.ellipse([cx - 28, cy - 40, cx + 28, cy], fill=None if outline else mix(a, WHITE, 0.2), outline=line, width=w)
        if not outline:
            d.ellipse([cx - 14, cy - 18, cx - 4, cy - 8], fill=ink)
            d.ellipse([cx + 4, cy - 18, cx + 14, cy - 8], fill=ink)
            d.arc([cx - 12, cy - 4, cx + 12, cy + 12], 20, 160, fill=g, width=3)

    elif app_id == "explorer":
        # folder glyph
        d.rounded_rectangle([cx - 40, cy - 12, cx + 40, cy + 32], radius=6,
                            fill=None if outline else a, outline=line, width=w)
        d.rounded_rectangle([cx - 40, cy - 28, cx - 4, cy - 8], radius=4,
                            fill=None if outline else g, outline=line, width=w)

    else:
        d.ellipse([cx - 30, cy - 30, cx + 30, cy + 30], outline=line, width=w, fill=fill)

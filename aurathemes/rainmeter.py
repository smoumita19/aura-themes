"""Animated desktop icons via Rainmeter (free: https://www.rainmeter.net).

Explorer can't animate folder icons, so we generate a Rainmeter skin per
known-role folder: a looping PNG that opens the folder when clicked.

Default layout: vertical column anchored to the **right** edge of the work area
(like a dock), so floaters don't sit on top of the usual top-left desktop icons.
"""

from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

from .icons import frames
from .host import known_folder

SUITE = "AuraThemes"
# Pre-rename suite — leave Active=1 and you get a second dock (pixel) under neon.
LEGACY_SUITES = ("ChibiFolders",)

# Right-edge vertical stack. WindowX/Y use Rainmeter built-in screen vars.
# slot = 0-based row index among activated skins.
SKIN_TEMPLATE = """[Rainmeter]
Update=100
AccurateText=1
DynamicWindowSize=1
; Right edge of the work area, stacked downward
WindowX=(#WORKAREAX# + #WORKAREAWIDTH# - #Size# - #Margin#)
WindowY=(#WORKAREAY# + #Top# + ({slot} * (#Size# + #Gap#)))
AnchorX=0
AnchorY=0
Draggable=1
KeepOnScreen=1

[Metadata]
Name=Aura Themes - {label}
Author=aura-themes
Information=Animated Aura Themes shortcut. Click to open {label}.
License=MIT

[Variables]
Target={target}
FrameCount={count}
Size={size}
Margin={margin}
Top={top}
Gap={gap}

[MeasureFrame]
Measure=Calc
Formula=Counter % #FrameCount#

[MeterIcon]
Meter=Image
ImageName=#@#frames\\{slug}\\frame[MeasureFrame:0].png
W=#Size#
H=#Size#
DynamicVariables=1
SolidColor=0,0,0,1
ToolTipText={label}
LeftMouseUpAction=["#Target#"]
"""


def _skins_base(cfg) -> Path:
    custom = (cfg.get("rainmeter") or {}).get("skins_dir")
    return Path(custom) if custom else Path(known_folder("documents")) / "Rainmeter" / "Skins"


def skins_root(cfg) -> Path:
    return _skins_base(cfg) / SUITE


def unload_legacy(cfg, *, delete_files: bool = True) -> int:
    """Deactivate (and optionally delete) pre-rename ChibiFolders Rainmeter skins.

    Rename left ``Documents\\Rainmeter\\Skins\\ChibiFolders`` loaded. Apply only
    touched ``AuraThemes``, so users saw two docks / blue focus boxes / stale art.
    """
    exe = _exe(cfg)
    base = _skins_base(cfg)
    n = 0
    for suite in LEGACY_SUITES:
        root = base / suite
        names: list[str] = []
        if root.exists():
            names = [c.name for c in root.iterdir() if c.is_dir() and c.name != "@Resources"]
        # Also clear anything still registered in Rainmeter.ini for this suite
        ini = Path.home() / "AppData" / "Roaming" / "Rainmeter" / "Rainmeter.ini"
        if ini.exists():
            try:
                text = ini.read_text(encoding="utf-16", errors="ignore")
            except Exception:
                text = ini.read_text(encoding="utf-8", errors="ignore")
            for m in re.finditer(rf"^\[{re.escape(suite)}\\([^\]]+)\]", text, re.M):
                if m.group(1) not in names:
                    names.append(m.group(1))
        for name in names:
            if exe:
                subprocess.run(
                    [str(exe), "!DeactivateConfig", f"{suite}\\{name}"],
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                )
            n += 1
        if delete_files and root.exists():
            shutil.rmtree(root, ignore_errors=True)
    return n


def slug(text: str) -> str:
    s = re.sub(r"[^A-Za-z0-9]+", "", text.title())
    return s or "Folder"


def list_configs(cfg) -> list[str]:
    """Skin folder names in dock order (trailing index), not filesystem order."""
    root = skins_root(cfg)
    if not root.exists():
        return []
    names = [c.name for c in root.iterdir() if c.is_dir() and c.name != "@Resources"]

    def _key(name: str):
        m = re.search(r"(\d+)$", name)
        return (int(m.group(1)) if m else 10_000, name)

    return sorted(names, key=_key)


def _layout(cfg) -> dict:
    rm = cfg.get("rainmeter") or {}
    return {
        "margin": int(rm.get("margin", 28)),
        "top": int(rm.get("top", 48)),
        "gap": int(rm.get("gap", 18)),
        "side": (rm.get("side") or "right").strip().lower(),
    }


def generate(cfg, theme, log=print) -> list[str]:
    rm = cfg["rainmeter"]
    root = skins_root(cfg)
    nframes = int(rm.get("frames") or 12)
    size = int(rm.get("size") or 80)
    style = cfg.get("style", "hybrid")
    lay = _layout(cfg)
    configs = []
    keep = set()
    slot = 0

    for i, entry in enumerate(cfg["folders"]):
        path = entry.get("path")
        if not path:
            continue
        # Skip generic custom folders — only known roles get floating skins
        kind = "folder" if (entry.get("character") == "folder" or entry.get("kind") == "folder") else "character"
        if kind == "folder":
            continue
        label = entry.get("label") or Path(path).name or path
        char = entry["character"]
        name = slug(f"{char}-{label}-{i}")
        keep.add(name)
        frame_dir = root / "@Resources" / "frames" / name
        if frame_dir.exists():
            shutil.rmtree(frame_dir, ignore_errors=True)
        frame_dir.mkdir(parents=True, exist_ok=True)
        # Cream name pill under the sticker (matches reference dock look)
        imgs = frames(
            char, theme, count=nframes, size=size, seed=i,
            glow=cfg["glow"], border=cfg["sticker_border"], label=label,
            style=style, kind=kind,
        )
        for n, img in enumerate(imgs):
            img.save(frame_dir / f"frame{n}.png")
        skin_dir = root / name
        skin_dir.mkdir(parents=True, exist_ok=True)

        if lay["side"] == "left":
            # Mirror: left work-area edge
            ini = SKIN_TEMPLATE.replace(
                "WindowX=(#WORKAREAX# + #WORKAREAWIDTH# - #Size# - #Margin#)",
                "WindowX=(#WORKAREAX# + #Margin#)",
            ).format(
                label=label, target=path, count=nframes, size=size, slug=name,
                margin=lay["margin"], top=lay["top"], gap=lay["gap"], slot=slot,
            )
        else:
            ini = SKIN_TEMPLATE.format(
                label=label, target=path, count=nframes, size=size, slug=name,
                margin=lay["margin"], top=lay["top"], gap=lay["gap"], slot=slot,
            )
        (skin_dir / f"{name}.ini").write_text(ini, encoding="utf-16")
        configs.append(name)
        log(f"  Rainmeter: {name} row={slot} ({len(imgs)} frames @ {size}px, {lay['side']})")
        slot += 1

    # Drop obsolete skins so old ones don't keep showing
    if root.exists():
        for child in root.iterdir():
            if child.name == "@Resources":
                frames_root = child / "frames"
                if frames_root.exists():
                    for fd in frames_root.iterdir():
                        if fd.is_dir() and fd.name not in keep:
                            shutil.rmtree(fd, ignore_errors=True)
                continue
            if child.is_dir() and child.name not in keep:
                exe = _exe(cfg)
                if exe:
                    subprocess.Popen(
                        [str(exe), "!DeactivateConfig", f"{SUITE}\\{child.name}"],
                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                    )
                shutil.rmtree(child, ignore_errors=True)

    return configs


def _exe(cfg) -> Path | None:
    exe = Path(cfg["rainmeter"].get("exe", ""))
    return exe if exe.exists() else None


def refresh(cfg):
    exe = _exe(cfg)
    if exe:
        subprocess.Popen([str(exe), "!RefreshApp"])


def deactivate(cfg, configs: list[str] | None = None) -> None:
    """Unload AuraThemes skins so frame PNGs can be rewritten safely."""
    import time

    exe = _exe(cfg)
    if not exe:
        return
    names = list(configs) if configs is not None else list_configs(cfg)
    for name in names:
        subprocess.run(
            [str(exe), "!DeactivateConfig", f"{SUITE}\\{name}"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
    if names:
        # Let Rainmeter release file handles before we delete/rewrite frames
        time.sleep(0.25)


def _work_area() -> tuple[int, int, int, int]:
    """Return (left, top, right, bottom) of the Windows work area."""
    import ctypes
    from ctypes import wintypes

    class RECT(ctypes.Structure):
        _fields_ = [
            ("left", wintypes.LONG),
            ("top", wintypes.LONG),
            ("right", wintypes.LONG),
            ("bottom", wintypes.LONG),
        ]

    rect = RECT()
    SPI_GETWORKAREA = 0x0030
    ctypes.windll.user32.SystemParametersInfoW(SPI_GETWORKAREA, 0, ctypes.byref(rect), 0)
    return rect.left, rect.top, rect.right, rect.bottom


def activate(cfg, configs):
    """Load skins and pin them to a right-edge vertical column.

    Always deactivate first so Rainmeter drops cached ImageName bitmaps —
    ``!ActivateConfig`` alone keeps old PNGs when frames were rewritten.
    Rainmeter also remembers drag positions and can ignore WindowX in the ini,
    so we ``!Move`` each skin after activate.
    """
    import time

    exe = _exe(cfg)
    if not exe:
        print("Rainmeter.exe not found. Install Rainmeter, or set rainmeter.exe in config.json.")
        return
    if not configs:
        return

    # Preserve dock row order even if caller listed dirs alphabetically
    configs = sorted(
        configs,
        key=lambda n: (int(m.group(1)) if (m := re.search(r"(\d+)$", n)) else 10_000, n),
    )

    # Kill leftover ChibiFolders dock so we never show two stacks
    unload_legacy(cfg, delete_files=True)

    # Force unload so new frames/inis are picked up
    deactivate(cfg, configs)
    subprocess.run([str(exe), "!RefreshApp"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(0.15)

    for name in configs:
        subprocess.run(
            [str(exe), "!ActivateConfig", f"{SUITE}\\{name}", f"{name}.ini"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        # Hard refresh this config so ImageName frames reload from disk
        subprocess.run(
            [str(exe), "!Refresh", f"{SUITE}\\{name}"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
    # Give Rainmeter a beat to create windows, then force dock layout + z-order
    time.sleep(0.45)
    lay = _layout(cfg)
    size = int(cfg["rainmeter"].get("size") or 80)
    left, top, right, bottom = _work_area()
    for slot, name in enumerate(configs):
        if lay["side"] == "left":
            x = left + lay["margin"]
        else:
            x = right - size - lay["margin"]
        y = top + lay["top"] + slot * (size + lay["gap"])
        # Keep on screen if the column would overflow
        max_y = bottom - size - 8
        if y > max_y:
            y = max(top + 8, max_y)
        cfg_path = f"{SUITE}\\{name}"
        subprocess.run(
            [str(exe), "!Move", str(int(x)), str(int(y)), cfg_path],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        # -2 = On Desktop — above wallpaper, never over Cursor/Teams/etc.
        subprocess.run(
            [str(exe), "!ZPos", "-2", cfg_path],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        subprocess.run(
            [str(exe), "!Redraw", cfg_path],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )


def unload_all(cfg, delete_files: bool = True) -> int:
    """Deactivate every aurathemes (+ legacy ChibiFolders) skin; optional delete."""
    exe = _exe(cfg)
    n = unload_legacy(cfg, delete_files=delete_files)
    root = skins_root(cfg)
    if root.exists():
        for child in list(root.iterdir()):
            if child.name == "@Resources":
                continue
            if child.is_dir():
                if exe:
                    subprocess.run(
                        [str(exe), "!DeactivateConfig", f"{SUITE}\\{child.name}"],
                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                    )
                n += 1
        if delete_files:
            shutil.rmtree(root, ignore_errors=True)
    if exe:
        subprocess.run(
            [str(exe), "!RefreshApp"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
    return n

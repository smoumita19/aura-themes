"""Windows-specific bits: known folders, current wallpaper, folder icons.

How custom folder icons work on Windows: a hidden ``desktop.ini`` inside the
folder points to an .ico file, and the folder itself gets the read-only
attribute so Explorer reads that file. Nothing else is needed.
"""

from __future__ import annotations

import ctypes
import hashlib
import os
import shutil
from pathlib import Path

IS_WINDOWS = os.name == "nt"

FILE_ATTRIBUTE_READONLY = 0x01
FILE_ATTRIBUTE_HIDDEN = 0x02
FILE_ATTRIBUTE_SYSTEM = 0x04
FILE_ATTRIBUTE_NORMAL = 0x80
INVALID_ATTRIBUTES = 0xFFFFFFFF

SHCNE_UPDATEDIR = 0x00001000
SHCNE_UPDATEITEM = 0x00002000
SHCNE_ASSOCCHANGED = 0x08000000
SHCNF_IDLIST = 0x0000
SHCNF_PATHW = 0x0005

KNOWN_FOLDERS = {
    "documents": "Personal",
    "downloads": "{374DE290-123F-4565-9164-39C4925E467B}",
    "music": "My Music",
    "videos": "My Video",
    "pictures": "My Pictures",
}


def require_windows():
    if not IS_WINDOWS:
        raise SystemExit("This command only works on Windows. 'preview' works everywhere.")


def data_dir() -> Path:
    base = os.environ.get("LOCALAPPDATA") or str(Path.home() / ".local" / "share")
    path = Path(base) / "AuraThemes"
    path.mkdir(parents=True, exist_ok=True)
    return path


# -- known folders ---------------------------------------------------------------
def known_folder(name: str) -> str:
    """Real path of Documents, Downloads, etc. (handles OneDrive redirection)."""
    fallback = str(Path.home() / name.capitalize())
    if not IS_WINDOWS or name not in KNOWN_FOLDERS:
        return fallback
    import winreg
    key = r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders"
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key) as k:
            value, _ = winreg.QueryValueEx(k, KNOWN_FOLDERS[name])
            return os.path.expandvars(value)
    except OSError:
        return fallback


# -- wallpaper ---------------------------------------------------------------------
def current_wallpaper() -> Path | None:
    """The image Windows is actually showing right now.

    Prefer the registry WallPaper path (full photo) over TranscodedWallpaper,
    which is a compressed cache and can skew palette sampling.
    """
    if not IS_WINDOWS:
        return None
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Control Panel\Desktop") as k:
            value, _ = winreg.QueryValueEx(k, "WallPaper")
            if value and Path(value).exists():
                return Path(value)
    except OSError:
        pass
    transcoded = Path(os.environ.get("APPDATA", "")) / "Microsoft" / "Windows" / "Themes" / "TranscodedWallpaper"
    if transcoded.exists():
        return transcoded
    return None


def fingerprint(path: Path | None) -> str | None:
    if not path or not path.exists():
        return None
    st = path.stat()
    return f"{path}|{st.st_mtime_ns}|{st.st_size}"


# -- attributes & refresh ----------------------------------------------------------
def _get_attrs(path: Path) -> int:
    return ctypes.windll.kernel32.GetFileAttributesW(str(path))


def _set_attrs(path: Path, attrs: int):
    ctypes.windll.kernel32.SetFileAttributesW(str(path), attrs)


def notify_changed(folder: Path | None = None):
    shell32 = ctypes.windll.shell32
    if folder is not None:
        p = ctypes.c_wchar_p(str(folder))
        shell32.SHChangeNotify(SHCNE_UPDATEITEM, SHCNF_PATHW, p, None)
        shell32.SHChangeNotify(SHCNE_UPDATEDIR, SHCNF_PATHW, p, None)
    else:
        shell32.SHChangeNotify(SHCNE_ASSOCCHANGED, SHCNF_IDLIST, None, None)


def flush_icon_cache(*, restart_explorer: bool = True) -> None:
    """Force Windows to drop cached folder/shortcut icons.

    F5 often does nothing for custom ``desktop.ini`` / ``.lnk`` icons. Clearing
    Explorer's icon cache DB and restarting Explorer is the reliable fix.
    """
    import subprocess
    import time

    notify_changed()
    # Soft nudge (may no-op on newer Windows)
    ie4 = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "ie4uinit.exe"
    if ie4.exists():
        subprocess.run(
            [str(ie4), "-show"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False,
        )

    local = Path(os.environ.get("LOCALAPPDATA", ""))
    victims = [
        local / "IconCache.db",
        *sorted((local / "Microsoft" / "Windows" / "Explorer").glob("iconcache*")),
        *sorted((local / "Microsoft" / "Windows" / "Explorer").glob("thumbcache*")),
    ]
    for p in victims:
        try:
            if p.is_file():
                p.unlink(missing_ok=True)
        except OSError:
            pass

    if not restart_explorer:
        notify_changed()
        return

    # Restart Explorer so it rebuilds the icon cache from disk
    subprocess.run(
        ["taskkill", "/F", "/IM", "explorer.exe"],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False,
    )
    time.sleep(0.6)
    subprocess.Popen(
        [str(Path(os.environ.get("SystemRoot", r"C:\Windows")) / "explorer.exe")],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    time.sleep(0.8)
    notify_changed()
    desk = Path.home() / "Desktop"
    if desk.exists():
        notify_changed(desk)


# -- desktop.ini ----------------------------------------------------------------------
def _read_ini(path: Path):
    raw = path.read_bytes()
    if raw.startswith(b"\xff\xfe") or raw.startswith(b"\xfe\xff"):
        return raw.decode("utf-16"), "utf-16"
    if raw.startswith(b"\xef\xbb\xbf"):
        return raw.decode("utf-8-sig"), "utf-8-sig"
    try:
        return raw.decode("utf-8"), "utf-8"
    except UnicodeDecodeError:
        return raw.decode("mbcs" if IS_WINDOWS else "latin-1"), "mbcs" if IS_WINDOWS else "latin-1"


def set_icon_line(text: str, icon: str) -> str:
    """Put IconResource=<icon>,0 in [.ShellClassInfo], keeping everything else."""
    entry = f"IconResource={icon},0"
    out, in_sec, found, done = [], False, False, False
    for line in text.splitlines():
        s = line.strip().lower()
        if s.startswith("["):
            if in_sec and not done:
                out.append(entry)
                done = True
            in_sec = s == "[.shellclassinfo]"
            found = found or in_sec
            out.append(line)
            continue
        if in_sec and s.startswith(("iconresource=", "iconfile=", "iconindex=")):
            if not done:
                out.append(entry)
                done = True
            continue
        out.append(line)
    if in_sec and not done:
        out.append(entry)
    if not found:
        out = ["[.ShellClassInfo]", entry] + ([""] + out if out else [])
    return "\r\n".join(out) + "\r\n"


def apply_icon(folder: Path, icon: Path, state: dict, backup_dir: Path):
    """Point ``folder`` at ``icon``; remembers the original setup for restore."""
    folder = Path(folder)
    if not folder.is_dir():
        raise FileNotFoundError(f"Folder not found: {folder}")
    ini = folder / "desktop.ini"
    key = str(folder).lower()
    backups = state.setdefault("backups", {})
    if key not in backups:
        record = {"path": str(folder), "had_ini": ini.exists(), "folder_attrs": _get_attrs(folder)}
        if ini.exists():
            backup_dir.mkdir(parents=True, exist_ok=True)
            dest = backup_dir / f"{hashlib.md5(key.encode()).hexdigest()[:12]}.ini"
            shutil.copyfile(ini, dest)
            record["backup"] = str(dest)
        backups[key] = record

    text, enc = _read_ini(ini) if ini.exists() else ("", "utf-16")
    if ini.exists():
        _set_attrs(ini, FILE_ATTRIBUTE_NORMAL)
    ini.write_bytes(set_icon_line(text, str(icon)).encode(enc))
    _set_attrs(ini, FILE_ATTRIBUTE_HIDDEN | FILE_ATTRIBUTE_SYSTEM)
    attrs = _get_attrs(folder)
    if attrs != INVALID_ATTRIBUTES:
        _set_attrs(folder, attrs | FILE_ATTRIBUTE_READONLY)
    notify_changed(folder)


def restore_all(state: dict) -> int:
    """Undo every change made by apply_icon."""
    restored = 0
    for key, rec in list(state.get("backups", {}).items()):
        folder = Path(rec["path"])
        ini = folder / "desktop.ini"
        try:
            if ini.exists():
                _set_attrs(ini, FILE_ATTRIBUTE_NORMAL)
            if rec.get("had_ini") and rec.get("backup") and Path(rec["backup"]).exists():
                shutil.copyfile(rec["backup"], ini)
                _set_attrs(ini, FILE_ATTRIBUTE_HIDDEN | FILE_ATTRIBUTE_SYSTEM)
            elif ini.exists():
                ini.unlink()
            if folder.exists():
                _set_attrs(folder, rec.get("folder_attrs", FILE_ATTRIBUTE_NORMAL))
                notify_changed(folder)
            restored += 1
        except OSError as e:
            print(f"Could not restore {folder}: {e}")
            continue
        del state["backups"][key]
    notify_changed()
    return restored


# -- shortcuts (.lnk) -----------------------------------------------------------------
def _ps_shortcut_get(lnk: Path) -> tuple[str, str]:
    """Return (TargetPath, IconLocation) for a .lnk."""
    import subprocess

    target = str(lnk).replace("'", "''")
    ps = (
        f"$s=New-Object -ComObject WScript.Shell; "
        f"$l=$s.CreateShortcut('{target}'); "
        f"Write-Output $l.TargetPath; Write-Output $l.IconLocation"
    )
    out = subprocess.check_output(
        ["powershell", "-NoProfile", "-Command", ps],
        text=True, stderr=subprocess.DEVNULL,
    ).splitlines()
    tgt = out[0].strip() if out else ""
    loc = out[1].strip() if len(out) > 1 else ""
    return tgt, loc


def _ps_shortcut_set_icon(lnk: Path, icon: Path, target_path: str | None = None):
    import subprocess

    ico = str(icon).replace("'", "''")
    dest = str(lnk).replace("'", "''")
    if target_path:
        tgt = target_path.replace("'", "''")
        ps = (
            f"$s=New-Object -ComObject WScript.Shell; "
            f"$l=$s.CreateShortcut('{dest}'); "
            f"$l.TargetPath='{tgt}'; "
            f"$l.IconLocation='{ico},0'; "
            f"$l.Save()"
        )
    else:
        ps = (
            f"$s=New-Object -ComObject WScript.Shell; "
            f"$l=$s.CreateShortcut('{dest}'); "
            f"$l.IconLocation='{ico},0'; "
            f"$l.Save()"
        )
    subprocess.check_call(
        ["powershell", "-NoProfile", "-Command", ps],
        stderr=subprocess.DEVNULL,
    )


def create_shortcut(lnk: Path, target: Path, icon: Path | None = None, workdir: str | None = None):
    """Create or overwrite a .lnk pointing at ``target``."""
    import subprocess

    dest = str(lnk).replace("'", "''")
    tgt = str(target).replace("'", "''")
    wd = (workdir or str(Path(target).parent)).replace("'", "''")
    ico_line = ""
    if icon is not None:
        ico = str(icon).replace("'", "''")
        ico_line = f"$l.IconLocation='{ico},0'; "
    ps = (
        f"$s=New-Object -ComObject WScript.Shell; "
        f"$l=$s.CreateShortcut('{dest}'); "
        f"$l.TargetPath='{tgt}'; "
        f"$l.WorkingDirectory='{wd}'; "
        f"{ico_line}"
        f"$l.Save()"
    )
    subprocess.check_call(
        ["powershell", "-NoProfile", "-Command", ps],
        stderr=subprocess.DEVNULL,
    )


def apply_shortcut_icon(lnk: Path, icon: Path, state: dict):
    """Point a .lnk at a custom .ico.

    Never mirrors Public Desktop → User Desktop when a same-named shortcut
    already exists (that caused duplicate Chrome/Git/IntelliJ icons).
    """
    lnk = Path(lnk)
    if not lnk.exists():
        raise FileNotFoundError(f"Shortcut not found: {lnk}")
    if lnk.suffix.lower() != ".lnk":
        raise ValueError(f"Only .lnk shortcuts can be recolored (got {lnk})")

    key = str(lnk).lower()
    backups = state.setdefault("shortcut_backups", {})

    try:
        tgt, cur = _ps_shortcut_get(lnk)
    except Exception:
        tgt, cur = "", ""

    if key not in backups:
        backups[key] = {"path": str(lnk), "icon_location": cur, "target": tgt}

    try:
        _ps_shortcut_set_icon(lnk, icon)
        notify_changed(lnk.parent)
        return
    except Exception:
        # Public Desktop is often ACL-locked — only mirror if user Desktop
        # does not already show this shortcut (avoids double icons).
        user_desk = Path.home() / "Desktop"
        mirror = user_desk / lnk.name
        if mirror.exists() and mirror.resolve() != lnk.resolve():
            raise PermissionError(
                f"Cannot write {lnk} and user already has {mirror.name} — skip mirror"
            ) from None
        if not tgt:
            raise
        if str(mirror).lower() not in backups:
            backups[str(mirror).lower()] = {
                "path": str(mirror),
                "icon_location": "",
                "target": tgt,
                "mirrored": True,
            }
        _ps_shortcut_set_icon(mirror, icon, target_path=tgt)
        notify_changed(user_desk)


def hide_common_desktop(enabled: bool = True) -> bool | None:
    """Hide Public Desktop icons so they don't stack on the user Desktop.

    Sets HKCU Policies\\Explorer NoCommonDesktop. Returns previous value
    (True=was hidden, False=was shown, None=unset). Some PCs lock this key.
    """
    if not IS_WINDOWS:
        return None
    import winreg

    key_path = r"Software\Microsoft\Windows\CurrentVersion\Policies\Explorer"
    prev = None
    try:
        # Prefer open/create with minimal rights — KEY_ALL_ACCESS is often denied
        try:
            k = winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_SET_VALUE | winreg.KEY_QUERY_VALUE)
        except FileNotFoundError:
            winreg.CreateKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Policies")
            k = winreg.CreateKeyEx(
                winreg.HKEY_CURRENT_USER, key_path, 0,
                winreg.KEY_SET_VALUE | winreg.KEY_QUERY_VALUE,
            )
        with k:
            try:
                val, _ = winreg.QueryValueEx(k, "NoCommonDesktop")
                prev = bool(val)
            except FileNotFoundError:
                prev = None
            if enabled:
                winreg.SetValueEx(k, "NoCommonDesktop", 0, winreg.REG_DWORD, 1)
            else:
                try:
                    winreg.DeleteValue(k, "NoCommonDesktop")
                except FileNotFoundError:
                    pass
        notify_changed()
        return prev
    except OSError:
        return prev


def public_desktop_conflicts() -> list[str]:
    """Shortcut names that exist on both user Desktop and Public Desktop."""
    import os

    user = Path.home() / "Desktop"
    public = Path(os.environ.get("PUBLIC", r"C:\Users\Public")) / "Desktop"
    if not user.exists() or not public.exists():
        return []
    public_names = {p.name.lower(): p.name for p in public.glob("*.lnk")}
    hits = []
    for p in user.glob("*.lnk"):
        if p.name.lower() in public_names:
            hits.append(public_names[p.name.lower()])
    return hits


def remove_public_desktop_duplicates(names: list[str] | None = None) -> int:
    """Delete overlapping Public Desktop .lnk files (needs one UAC elevation).

    Keeps the themed user-Desktop copies and drops the unthemed Public twins.
    Returns how many names we attempted to remove (0 if cancelled / none).
    """
    import subprocess

    names = names if names is not None else public_desktop_conflicts()
    if not names:
        return 0
    import os

    public = Path(os.environ.get("PUBLIC", r"C:\Users\Public")) / "Desktop"
    # Build a short elevated PowerShell that removes only the named shortcuts
    removes = []
    for name in names:
        p = public / name
        if p.exists():
            removes.append(str(p).replace("'", "''"))
    if not removes:
        return 0
    joined = ",".join(f"'{r}'" for r in removes)
    ps = (
        f"$paths = @({joined}); "
        f"foreach ($p in $paths) {{ if (Test-Path -LiteralPath $p) {{ Remove-Item -LiteralPath $p -Force }} }}; "
        f"Stop-Process -Name explorer -Force -ErrorAction SilentlyContinue; "
        f"Start-Process explorer"
    )
    # ShellExecute runas → UAC prompt once
    rc = ctypes.windll.shell32.ShellExecuteW(
        None, "runas", "powershell.exe",
        f'-NoProfile -ExecutionPolicy Bypass -Command "{ps}"',
        None, 1,
    )
    # ShellExecute returns >32 on success (started); user may still cancel UAC
    if rc <= 32:
        return 0
    notify_changed(Path.home() / "Desktop")
    return len(removes)


def restore_shortcuts(state: dict) -> int:
    """Restore original IconLocation on shortcuts we changed."""
    import subprocess

    restored = 0
    for key, rec in list(state.get("shortcut_backups", {}).items()):
        lnk = Path(rec["path"])
        # Drop mirrors we created — don't leave duplicate user copies behind
        if rec.get("mirrored"):
            try:
                if lnk.exists():
                    lnk.unlink()
                restored += 1
            except OSError as e:
                print(f"Could not remove mirrored shortcut {lnk}: {e}")
            del state["shortcut_backups"][key]
            continue
        if not lnk.exists():
            del state["shortcut_backups"][key]
            continue
        loc = (rec.get("icon_location") or "").replace("'", "''")
        target = str(lnk).replace("'", "''")
        try:
            if loc:
                ps = (
                    f"$s=New-Object -ComObject WScript.Shell; "
                    f"$l=$s.CreateShortcut('{target}'); "
                    f"$l.IconLocation='{loc}'; "
                    f"$l.Save()"
                )
            else:
                # Clear custom icon — Windows will fall back to target exe
                ps = (
                    f"$s=New-Object -ComObject WScript.Shell; "
                    f"$l=$s.CreateShortcut('{target}'); "
                    f"$l.IconLocation=''; "
                    f"$l.Save()"
                )
            subprocess.check_call(
                ["powershell", "-NoProfile", "-Command", ps],
                stderr=subprocess.DEVNULL,
            )
            restored += 1
        except (subprocess.CalledProcessError, OSError) as e:
            print(f"Could not restore shortcut {lnk}: {e}")
            continue
        del state["shortcut_backups"][key]
    if restored:
        notify_changed()
    return restored


# -- startup -------------------------------------------------------------------------
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
RUN_NAME = "aurathemes"


def set_startup(enabled: bool, command: str | None = None):
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
        if enabled:
            winreg.SetValueEx(k, RUN_NAME, 0, winreg.REG_SZ, command)
        else:
            try:
                winreg.DeleteValue(k, RUN_NAME)
            except FileNotFoundError:
                pass

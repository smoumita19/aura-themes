# Aura Themes

Wallpaper-aware desktop icon themes for **Windows** and **macOS**.

Folder icons, app shortcuts, and (on Windows) an optional right-edge [Rainmeter](https://www.rainmeter.net) dock all pick up colors from your wallpaper. Change the wallpaper, run `themes` again (or leave `watch` running), and the look follows.

Free, open source, MIT. No accounts.

![Aura Themes character cast](docs/preview-cast.png)

## Styles

| Style | Look |
|-------|------|
| `hybrid` | Painted characters on bow folders; cream sticker apps |
| `pixel` | Retro pixel icons recolored from the wallpaper |
| `glass` | Frosted translucent fill + sparkles |
| `neon` | Outline-only neon tubes (empty interior) |
| `cars` | Glossy wallpaper-painted cars with role badges |

![Styles side by side](docs/preview-styles.png)

```bash
python -m aurathemes themes          # arrow keys, then Enter
python -m aurathemes themes pixel
python -m aurathemes themes glass --no-rainmeter   # Windows: Explorer only
```

## Platforms

| | Windows | macOS |
|--|---------|-------|
| Folders | Explorer `.ico` | Finder custom icons |
| Apps | Desktop `.lnk` (+ classic taskbar pins) | Desktop aliases (not signed `.app`s) |
| Floating dock | Rainmeter right column | — |
| Config / icons | `%LOCALAPPDATA%\AuraThemes\` | `~/Library/Application Support/AuraThemes/` |

## Setup

### 1. Python 3.9+

Install from [python.org](https://www.python.org/downloads/) (on Windows, tick **Add to PATH**).

### 2. Install

```bash
git clone https://github.com/<your-username>/aura-themes.git
cd aura-themes
pip install -e .
```

### 3. Config + apply

```bash
python -m aurathemes init
python -m aurathemes themes hybrid
```

Edit the config if you want extra folders. See `config.example.json`.

### 4. Keep in sync (optional)

```bash
python -m aurathemes watch           # both platforms
python -m aurathemes startup on      # Windows login watcher
```

## Commands

| Command | What it does |
|---------|----------------|
| `init` | Create config |
| `themes [name]` | Pick a style and apply (Rainmeter on by default on Windows) |
| `apply` | Apply current style now |
| `preview` | Render a preview PNG/GIF |
| `watch` | Re-apply when the wallpaper changes |
| `restore` | Undo icons (+ unload Rainmeter on Windows) |
| `rainmeter` | Windows: rebuild right-edge dock |
| `startup on/off` | Windows: login watcher |
| `characters` | List characters / apps |
| `style [name]` | Set style (applies by default) |

## Characters

Original anime-style designs (not from any existing show or game):

| Id | Default folder |
|----|----------------|
| `keeper` | Documents |
| `lantern` | Downloads |
| `tanuki` | Music |
| `cat` | Videos |
| `kitsune` | Pictures |
| `ninja` | Games |
| `owl` | Work |
| `carpenter` | Projects |
| `folder` | Shared look for custom folders (no Rainmeter) |

## Windows notes

- **Taskbar:** File Explorer and Edge pins update automatically. For Cursor / VS Code / Chrome on Win11: unpin → open the themed desktop shortcut → **Pin to taskbar**.
- **Rainmeter** skins dock on the **right**. Size defaults to 80px and is not overwritten on apply. Skip with `--no-rainmeter`.
- F5 often does **nothing** for custom icons. Apply/themes now clear the icon cache and **restart Explorer**. Or run `python -m aurathemes refresh`.

## macOS notes

```bash
python3 -m pip install -e .
python3 -m aurathemes themes hybrid
```

If a folder icon looks stale, Option-right-click the Finder Dock icon → **Relaunch**. Signed `.app` bundles are not recolored (use a Desktop alias instead).

## Undo

```bash
python -m aurathemes restore
```

Then delete the AuraThemes data folder and, on Windows, `Documents\Rainmeter\Skins\AuraThemes` if you used Rainmeter.

## License

MIT. See [LICENSE](LICENSE).

# Screenly

**A lightweight, offline-first ephemeral screenshot widget for Windows & macOS.**

[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![PyQt6](https://img.shields.io/badge/GUI-PyQt6-41CD52?logo=qt&logoColor=white)](https://pypi.org/project/PyQt6/)
[![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20macOS-4A90D9)](#download--installation)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

Most screenshots are only needed for five minutes — to paste into a chat, copy an error message, or share a quick snippet — yet they end up cluttering your drive forever.

**Screenly** sits quietly in your system tray, detects new screenshots as soon as they are saved, and slides in a quiet, non-focus-stealing corner card on your active monitor so you can pick a lifetime (**15 min**, **24 hours**, **Forever + Quick Rename**, or **Delete**), **pin it on top of all windows**, or extract text offline with built-in OS OCR.

<p align="center">
  <img src="assets/screenshots/popup-dark.png" alt="Screenly popup card in Dark theme" width="360" />
  <img src="assets/screenshots/popup-light.png" alt="Screenly popup card in Light theme" width="360" />
</p>

---

## Features

- **Non-intrusive floating popup** — Frameless, rounded card that appears on the monitor where your cursor is located without stealing focus from your active window.
- **Pin to screen** — One-click **Pin** button (`Alt+P` / `P`) detaches any screenshot into an always-on-top floating reference window with mouse-wheel zoom (`25%–300%`), `Ctrl+Wheel` opacity, drag-to-move, and copy-to-clipboard.
- **Batch queue actions (`+N`)** — Taking several screenshots in a row shows a clickable `+N` toggle (`All (N)`) so you can assign the same timer, keep forever, or delete the entire batch in one click.
- **Automatic cleanup to OS Trash** — Tracks scheduled expirations in a local SQLite database (WAL mode) and checks every 30 seconds, safely moving expired files to the Recycle Bin / Trash via `send2trash`.
- **Hover-to-pause countdown** — Auto-dismisses after 10 seconds (configurable `3–60 s`) and assigns your default TTL; hovering your mouse pauses the countdown so the card never disappears mid-click.
- **Quick Rename when keeping forever** — Clicking **Forever** opens an inline rename field right inside the card without re-triggering the watcher.
- **100% Offline OCR** — One-click **Text** button extracts text from the screenshot and copies it straight to your clipboard using native **Windows 10/11 WinRT OCR** (zero extra models or packages; supports Apple Vision / Tesseract on macOS/Linux).
- **Queue Manager with search & preview** — Filter queued screenshots by filename, extend any timer inline (`+1h`, `+24h`), inspect a large preview with dimensions and file size, pin directly from the queue, cancel deletion, or move to Trash immediately.
- **Smart Do-Not-Disturb (DND)** — Manual tray toggle plus automatic fullscreen detection (games, movies, presentations, video calls) that silently schedules screenshots with your default TTL.
- **Customizable Settings, Themes & Languages** — **System / Dark / Light** themes (with live preview), **System / Russian / English** interface language switcher, interactive **4-corner display picker**, custom TTL presets in minutes/hours/days, and one-click **OS Autostart**.
- **Zero telemetry, tiny footprint** — ~0% idle CPU (event-driven `watchdog`), ~50–75 MB RAM, 100% local.

<p align="center">
  <img src="assets/screenshots/queue-dark.png" alt="Screenly Deletion Queue with search, +1h/+24h extend, and preview panel" width="760" />
</p>

<p align="center">
  <img src="assets/screenshots/settings-dark.png" alt="Screenly Settings window in Dark theme" width="720" />
</p>

---

## Download & Installation

### Option 1: Windows Installer (Recommended)

1. Download **[Screenly-Setup-1.3.0.exe](https://github.com/Zfex/Screenly/raw/main/Screenly-Setup-1.3.0.exe)** directly from this repository (or from **[GitHub Releases](https://github.com/Zfex/Screenly/releases/latest)**).
2. Run the installer — no administrator rights required (installs per-user by default, with an option to install for all users, Start Menu shortcut, and automatic Windows startup).

### Option 2: Portable Windows `.exe` (No install required)

1. Download **[Screenly.exe](https://github.com/Zfex/Screenly/raw/main/Screenly.exe)** directly from this repository (or from [Releases](https://github.com/Zfex/Screenly/releases/latest)).
2. Move `Screenly.exe` to any permanent folder (for example, `C:\Apps\Screenly.exe`) and double-click to launch.
3. *(Optional)* Right-click the tray icon → **Settings** → enable **Launch at system startup**.

> **Note:** Because `Screenly.exe` and `Screenly-Setup.exe` are unsigned open-source builds, Windows SmartScreen may show a warning on first launch (*More info → Run anyway*). SHA-256 checksums (`SHA256SUMS.txt`) are published alongside every release, and you can build both binaries yourself below.

---

### Option 3: Run from Source (Windows / macOS / Linux)

**Prerequisites:** Python **3.10+**

1. **Clone the repository:**
   ```bash
   git clone https://github.com/Zfex/Screenly.git
   cd Screenly
   ```

2. **Create a virtual environment & install dependencies:**

   **Windows (PowerShell):**
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

   **macOS / Linux:**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

3. **Run Screenly:**
   ```bash
   python main.py
   ```

Screenly automatically detects your OS screenshots folder (using Windows `SHGetKnownFolderPath` — supporting localized folders and OneDrive — or `defaults read com.apple.screencapture location` on macOS). You can change the watched folder anytime via **Tray Icon → Settings**.

---

## Keyboard Shortcuts

| Context | Shortcut | Action |
| :--- | :--- | :--- |
| **Global** (Windows) | `Ctrl + Alt + S` *(configurable)* | Open Deletion Queue |
| **While popup is visible** | `Alt + 1` / `1` | Assign Timer Preset 1 |
| **While popup is visible** | `Alt + 2` / `2` | Assign Timer Preset 2 |
| **While popup is visible** | `Alt + 3` / `3` | Keep Forever + Quick Rename |
| **While popup is visible** | `Alt + Del` / `Del` | Move to Trash immediately |
| **While popup is visible** | `Alt + C` / `C` | Run Offline OCR & Copy Text |
| **While popup is visible** | `Alt + P` / `P` | Pin screenshot on top of windows |
| **When popup is focused** | `Esc` | Dismiss & assign default auto-TTL |
| **Pinned window** | `Wheel` / `Ctrl + Wheel` / `Esc` | Zoom / Opacity / Close |

---

## Building Yourself

Install development dependencies (includes `pytest`, `pillow`, and `pyinstaller`):
```bash
pip install -r requirements-dev.txt
```

### Windows Portable `.exe` (`Screenly.exe`)
```powershell
powershell -ExecutionPolicy Bypass -File .\build_exe.ps1
```

### Windows Inno Setup Installer (`Screenly-Setup-1.3.0.exe`)
Requires [Inno Setup 6](https://jrsoftware.org/isinfo.php):
```powershell
powershell -ExecutionPolicy Bypass -File .\build_installer.ps1
```
Pass `-SkipExeBuild` to recompile only the installer using an already built `Screenly.exe`.

> **Automated GitHub Releases:** Pushing a version tag (e.g. `git tag v1.3.0 && git push origin v1.3.0`) triggers [`.github/workflows/release.yml`](.github/workflows/release.yml), which runs the test suite, builds `Screenly.exe` and `Screenly-Setup-1.3.0.exe`, computes `SHA256SUMS.txt`, and publishes a GitHub Release automatically.

### macOS (`Screenly.app`)
```bash
pyinstaller --noconfirm --windowed --name "Screenly" main.py
```
Move `dist/Screenly.app` into `/Applications` and enable **Launch at system startup** inside Screenly's Settings dialog.

---

## Project Structure

```text
.
├── Screenly.exe                # Pre-built standalone Windows executable (x64)
├── main.py                     # App entry point, single-instance lock (QLockFile), rotating logs
├── requirements.txt            # Runtime dependencies (PyQt6, watchdog, send2trash)
├── requirements-dev.txt        # Dev/test/build dependencies (pytest, pillow, pyinstaller)
├── Screenly.spec               # Lean PyInstaller spec for Windows single-file .exe
├── build_exe.ps1               # One-step Windows icon generation & .exe build script
├── build_installer.ps1         # One-step PyInstaller + Inno Setup 6 installer build script
├── installer/
│   └── Screenly.iss            # Inno Setup 6 installer script (RU/EN, autostart, clean upgrades)
├── assets/
│   ├── app_icon.ico            # Multi-resolution Windows app icon (16..256 px)
│   ├── version_info.txt        # Windows executable version & product metadata
│   └── screenshots/            # UI screenshots for documentation
├── scripts/
│   └── generate_icon.py        # Renders assets/app_icon.ico from the vector Qt icon
├── app/
│   ├── config.py               # Cross-platform Screenshots folder detection & JSON config
│   ├── i18n.py                 # Russian & English localization with OS locale detection
│   ├── database.py             # Thread-safe SQLite (WAL) persistence for deletion queue
│   ├── watcher.py              # Watchdog observer + file-stability wait + rename suppression
│   ├── scheduler.py            # 30-second cleanup engine using send2trash
│   ├── ocr.py                  # Offline OCR (Windows WinRT / macOS Vision / Tesseract)
│   ├── dnd.py                  # Fullscreen Do-Not-Disturb detection (Win32 / macOS)
│   ├── autostart.py            # OS login autostart (Registry / LaunchAgent / XDG)
│   ├── hotkeys.py              # Zero-dependency Win32 global hotkey manager
│   └── ui/
│       ├── icons.py            # Flat viewfinder app icon & unified 1.5px vector icon set
│       ├── styles.py           # Graphite + Steel Blue Dark/Light/System QSS themes
│       ├── popup_widget.py     # Floating popup (cursor monitor, OCR, Pin, batch +N, rename)
│       ├── pin_window.py       # Always-on-top pinned screenshot window (zoom, opacity, copy)
│       ├── queue_dialog.py     # Deletion queue manager (search, +1h/+24h, preview panel)
│       ├── settings_dialog.py  # Two-pane Settings UI (themes, language, corner, TTL pickers)
│       └── tray_app.py         # System tray controller coordinating all subsystems
├── .github/workflows/
│   ├── ci.yml                  # Windows test matrix (Python 3.11 / 3.12)
│   └── release.yml             # Automated tag-based build & GitHub Release publisher
└── tests/
    └── test_core.py            # Unit tests for config, i18n, SQLite, cleanup, OCR, DND, hotkeys
```

---

## Local Data Storage

All configuration, database state, and logs stay strictly on your machine:
- **Windows:** `%LOCALAPPDATA%\Screenly\` (`config.json`, `screenly.db`, `app.log`)
- **macOS:** `~/Library/Application Support/Screenly/`
- **Linux:** `~/.local/share/Screenly/`

---

## Running Tests

```bash
pip install -r requirements-dev.txt
python -m pytest -v
```

---

## License

This project is licensed under the **MIT License** — see [LICENSE](LICENSE) for details.

# Screenly

**A lightweight, offline-first ephemeral screenshot widget for Windows & macOS.**

[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![PyQt6](https://img.shields.io/badge/GUI-PyQt6-41CD52?logo=qt&logoColor=white)](https://pypi.org/project/PyQt6/)
[![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20macOS-6366F1)](#download--installation)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

Most screenshots are only needed for five minutes — to paste into a chat, copy an error message, or share a quick snippet — yet they end up cluttering your drive forever.

**Screenly** sits quietly in your system tray, detects new screenshots as soon as they are saved, and slides in a sleek, non-focus-stealing corner card letting you choose a lifetime (**15 min**, **24 hours**, **Forever + Quick Rename**, or **Delete now**) — or extract text offline with built-in OS OCR.

---

## Features

- **Non-intrusive floating popup** — Frameless, translucent, rounded-corner card that never steals focus from your active window (works cleanly over editors, browsers, and apps).
- **Automatic cleanup to OS Trash** — Tracks scheduled expirations in a local SQLite database (WAL mode) and checks every 30 seconds, safely moving expired files to the Recycle Bin / Trash via `send2trash`.
- **Hover-to-pause countdown** — Auto-dismisses after 10 seconds (configurable `3–60 s`) and assigns your default TTL; hovering your mouse pauses the countdown so the card never disappears mid-click.
- **Quick Rename when keeping forever** — Clicking **Forever** opens an inline rename field right inside the card so you can immediately give important captures meaningful names without re-triggering the watcher.
- **100% Offline OCR** — One-click **Text** button extracts text from the screenshot and copies it straight to your clipboard using native **Windows 10/11 WinRT OCR** (zero extra models or packages; supports Apple Vision / Tesseract on macOS/Linux).
- **Smart Do-Not-Disturb (DND)** — Manual tray toggle plus automatic fullscreen detection (games, movies, presentations, video calls) that silently schedules screenshots with your default TTL without interrupting you.
- **Customizable TTL presets** — Configure both timer buttons in minutes, hours, or days (e.g. `5 min`, `15 min`, `1 hour`, `24 hours`, `7 days`) using a clean stepper + unit pill control, and pick the default auto-TTL.
- **Modern Settings UI** — Sidebar-navigated Settings dialog with **System / Dark / Light** themes (with live preview), an interactive **4-corner screen picker**, custom toggle switches, and one-click **OS Autostart**.
- **Queue Manager** — View all screenshots scheduled for deletion with live remaining countdowns, preview thumbnails, cancel deletion (keep forever), or move to Trash immediately.
- **Keyboard Shortcuts** — Global shortcut (`Ctrl+Alt+S` by default on Windows) to open the deletion queue, plus popup shortcuts while a card is visible.
- **Zero telemetry, tiny footprint** — ~0% idle CPU (event-driven `watchdog`), ~50–75 MB RAM, 100% local.

---

## Download & Installation

### Option 1: Ready-to-run Windows `.exe` (No Python required)

1. Download **[Screenly.exe](https://github.com/Zfex/Screenly/raw/main/Screenly.exe)** directly from this repository.
2. Move `Screenly.exe` to any permanent folder (for example, `C:\Apps\Screenly.exe`) and double-click to launch.
3. *(Optional)* Right-click the tray icon → **Settings** → enable **Launch at system startup** to start Screenly automatically with Windows.

> **Note:** Because `Screenly.exe` is an unsigned open-source build, Windows SmartScreen may show a warning on first launch (*More info → Run anyway*). You can always inspect the full source code or build the executable yourself below.

---

### Option 2: Run from Source (Windows / macOS / Linux)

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
| **When popup is focused** | `Esc` | Dismiss & assign default auto-TTL |

---

## Building the Executable Yourself

Install development dependencies (includes `pyinstaller` and `pillow`):
```bash
pip install -r requirements-dev.txt
```

### Windows (`Screenly.exe`)
```powershell
powershell -ExecutionPolicy Bypass -File .\build_exe.ps1
```
This generates the multi-resolution icon and builds a lean, windowless single-file `Screenly.exe` directly into the project root.

### macOS (`Screenly.app`)
```bash
pyinstaller --noconfirm --windowed --name "Screenly" main.py
```
Move `dist/Screenly.app` into `/Applications` and enable **Launch at Login** inside Screenly's Settings dialog.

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
├── assets/
│   ├── app_icon.ico            # Multi-resolution Windows app icon (16..256 px)
│   └── version_info.txt        # Windows executable version & product metadata
├── scripts/
│   └── generate_icon.py        # Renders assets/app_icon.ico from the vector Qt icon
├── app/
│   ├── config.py               # Cross-platform Screenshots folder detection & JSON config
│   ├── database.py             # Thread-safe SQLite (WAL) persistence for deletion queue
│   ├── watcher.py              # Watchdog observer + file-stability wait + rename suppression
│   ├── scheduler.py            # 30-second cleanup engine using send2trash
│   ├── ocr.py                  # Offline OCR (Windows WinRT / macOS Vision / Tesseract)
│   ├── dnd.py                  # Fullscreen Do-Not-Disturb detection (Win32 / macOS)
│   ├── autostart.py            # OS login autostart (Registry / LaunchAgent / XDG)
│   ├── hotkeys.py              # Zero-dependency Win32 global hotkey manager
│   └── ui/
│       ├── icons.py            # Programmatic HiDPI tray & app icon renderer
│       ├── styles.py           # Dark, Light, and System-aware QSS theme engine
│       ├── popup_widget.py     # Frameless animated floating popup (preview, OCR, rename)
│       ├── queue_dialog.py     # Deletion queue manager with live countdowns
│       ├── settings_dialog.py  # Two-pane Settings UI (custom switches, corner & duration pickers)
│       └── tray_app.py         # System tray controller coordinating all subsystems
└── tests/
    └── test_core.py            # Unit tests for config, SQLite, scheduler, OCR, DND, hotkeys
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
pytest -v
```

---

## License

This project is licensed under the **MIT License** — see [LICENSE](LICENSE) for details.

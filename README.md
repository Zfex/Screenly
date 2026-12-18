# Screenly

A small tray utility for Windows (Python 3.10+ / PyQt6) that watches your Screenshots folder and automatically sends temporary captures to the Recycle Bin after a timer.

When a new screenshot appears, a small corner popup slides in on the monitor under your cursor without stealing focus. From there you can set a short timer (`15 min`, `24 hours`, or custom presets), keep the file forever with a quick rename, pin it on top of other windows, copy text with offline OCR, or delete it right away.

<p align="center">
  <img src="assets/screenshots/popup-dark.png" alt="Screenly popup (dark)" width="360" />
  <img src="assets/screenshots/popup-light.png" alt="Screenly popup (light)" width="360" />
</p>

## What it does

- Watches the OS screenshots folder via `watchdog` and moves expired files to the Recycle Bin (`send2trash`), never permanently deleting them.
- Stores scheduled deletions in a local SQLite database (`%LOCALAPPDATA%\Screenly\screenly.db`). No cloud services or network calls.
- Auto-dismisses the popup after 10s (configurable `3–60s`) with your default timer; hovering pauses the countdown.
- Supports batch actions (`+N`) when you take several screenshots in a row.
- Lets you pin any screenshot as an always-on-top floating window (`Wheel` to zoom, `Ctrl+Wheel` for opacity, `Esc` or double-click to close).
- Extracts text offline using built-in Windows 10/11 WinRT OCR (falls back to Apple Vision / Tesseract on macOS and Linux).
- Auto-pauses popups during fullscreen games, video, or calls (Do Not Disturb) and applies the default timer silently.
- Includes a Queue window with filename search, inline `+1h` / `+24h` extend buttons, and a preview pane.
- Switches between Dark / Light / System themes and Russian / English / System UI languages from Settings or the tray menu.

<p align="center">
  <img src="assets/screenshots/queue-dark.png" alt="Deletion queue window" width="760" />
</p>

<p align="center">
  <img src="assets/screenshots/settings-dark.png" alt="Settings window" width="720" />
</p>

## Install

### Windows installer

Download [Screenly-Setup-1.3.0.exe](https://github.com/Zfex/Screenly/raw/main/Screenly-Setup-1.3.0.exe) (or grab it from [Releases](https://github.com/Zfex/Screenly/releases/latest)). Installs per-user by default without admin privileges, with optional Windows startup.

### Portable `.exe`

Download [Screenly.exe](https://github.com/Zfex/Screenly/raw/main/Screenly.exe), put it in any folder, and run it. Autostart can be enabled from **Tray -> Settings -> General**.

> Note: binaries are unsigned, so Windows SmartScreen may ask for confirmation on first run. SHA-256 checksums are attached to GitHub Releases.

### From source

```powershell
git clone https://github.com/Zfex/Screenly.git
cd Screenly
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python main.py
```

## Shortcuts

| Context | Key | Action |
| :--- | :--- | :--- |
| Global (Windows) | `Ctrl+Alt+S` | Open deletion queue (configurable) |
| Popup visible | `Alt+1` / `1` | Timer preset 1 |
| Popup visible | `Alt+2` / `2` | Timer preset 2 |
| Popup visible | `Alt+3` / `3` | Keep forever + rename |
| Popup visible | `Alt+Del` / `Del` | Move to Recycle Bin |
| Popup visible | `Alt+C` / `C` | Run offline OCR & copy text |
| Popup visible | `Alt+P` / `P` | Pin screenshot on top |
| Popup focused | `Esc` | Dismiss with default timer |
| Pinned window | `Wheel` / `Ctrl+Wheel` / `Esc` | Zoom / opacity / close |

## Build & test

```powershell
pip install -r requirements-dev.txt
python -m pytest -v
```

Build the portable executable or the Inno Setup 6 installer:

```powershell
# Portable Screenly.exe
powershell -ExecutionPolicy Bypass -File .\build_exe.ps1

# Portable exe + Screenly-Setup-<version>.exe (requires Inno Setup 6)
powershell -ExecutionPolicy Bypass -File .\build_installer.ps1
```

Pushing a tag like `v1.3.0` runs `.github/workflows/release.yml` on `windows-latest` to test, build both binaries, and publish a GitHub Release with `SHA256SUMS.txt`.

## License

MIT — see [LICENSE](LICENSE).

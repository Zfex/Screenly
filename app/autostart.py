"""Cross-platform OS autostart management (Windows Registry / macOS LaunchAgent / Linux XDG)."""

from __future__ import annotations

import logging
import plistlib
import sys
from pathlib import Path

from app.config import APP_NAME

logger = logging.getLogger(__name__)

_WINDOWS_RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
_LEGACY_WINDOWS_VALUE = "EphemeralScreenshots"
_MACOS_LABEL = "com.screenly.app"


def _get_launch_command_parts() -> list[str]:
    """Build the command used to launch this application at OS login."""
    if getattr(sys, "frozen", False):
        return [str(Path(sys.executable).resolve())]

    main_script = (Path(__file__).resolve().parent.parent / "main.py").resolve()
    python_exe = Path(sys.executable).resolve()
    if sys.platform == "win32":
        # Prefer pythonw.exe so no console window flashes on Windows login
        pythonw = python_exe.with_name("pythonw.exe")
        if pythonw.exists():
            python_exe = pythonw
    return [str(python_exe), str(main_script)]


def _windows_command_string() -> str:
    return " ".join(f'"{part}"' for part in _get_launch_command_parts())


def _macos_plist_path() -> Path:
    return Path.home() / "Library" / "LaunchAgents" / f"{_MACOS_LABEL}.plist"


def _linux_desktop_path() -> Path:
    return Path.home() / ".config" / "autostart" / "screenly.desktop"


def is_autostart_enabled() -> bool:
    """Return True if OS login autostart is currently enabled."""
    if sys.platform == "win32":
        try:
            import winreg

            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _WINDOWS_RUN_KEY, 0, winreg.KEY_READ) as key:
                val, _ = winreg.QueryValueEx(key, APP_NAME)
                return bool(val)
        except FileNotFoundError:
            return False
        except OSError as exc:
            logger.debug("Could not read Windows autostart registry key: %s", exc)
            return False

    if sys.platform == "darwin":
        return _macos_plist_path().exists()

    return _linux_desktop_path().exists()


def set_autostart(enabled: bool) -> tuple[bool, str | None]:
    """Enable or disable automatic startup at OS login."""
    try:
        if sys.platform == "win32":
            import winreg

            with winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                _WINDOWS_RUN_KEY,
                0,
                winreg.KEY_SET_VALUE,
            ) as key:
                if enabled:
                    winreg.SetValueEx(key, APP_NAME, 0, winreg.REG_SZ, _windows_command_string())
                else:
                    try:
                        winreg.DeleteValue(key, APP_NAME)
                    except FileNotFoundError:
                        pass
                # Clean up legacy pre-rename autostart value if present
                try:
                    winreg.DeleteValue(key, _LEGACY_WINDOWS_VALUE)
                except FileNotFoundError:
                    pass
            return True, None

        if sys.platform == "darwin":
            plist_path = _macos_plist_path()
            if enabled:
                plist_path.parent.mkdir(parents=True, exist_ok=True)
                payload = {
                    "Label": _MACOS_LABEL,
                    "ProgramArguments": _get_launch_command_parts(),
                    "RunAtLoad": True,
                }
                with plist_path.open("wb") as fh:
                    plistlib.dump(payload, fh)
            elif plist_path.exists():
                plist_path.unlink()
            return True, None

        desktop_path = _linux_desktop_path()
        if enabled:
            desktop_path.parent.mkdir(parents=True, exist_ok=True)
            exec_cmd = " ".join(f'"{part}"' for part in _get_launch_command_parts())
            desktop_path.write_text(
                "[Desktop Entry]\n"
                "Type=Application\n"
                "Name=Screenly\n"
                f"Exec={exec_cmd}\n"
                "X-GNOME-Autostart-enabled=true\n",
                encoding="utf-8",
            )
        elif desktop_path.exists():
            desktop_path.unlink()
        return True, None
    except Exception as exc:
        logger.warning("Failed to update autostart (%s): %s", enabled, exc)
        return False, str(exc)

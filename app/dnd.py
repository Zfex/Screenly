"""Do-Not-Disturb (DND) and fullscreen application detection."""

from __future__ import annotations

import logging
import subprocess
import sys

logger = logging.getLogger(__name__)

# Windows desktop shell classes that cover the full monitor but are NOT fullscreen apps
_WINDOWS_DESKTOP_CLASSES = frozenset({
    "Progman",
    "WorkerW",
    "Shell_TrayWnd",
    "Shell_SecondaryTrayWnd",
    "Windows.UI.Core.CoreWindow",
})


def _is_windows_fullscreen() -> bool:
    """Detect fullscreen games, videos, presentations, or video calls on Windows."""
    try:
        import ctypes
        from ctypes import wintypes

        # 1. Official Windows notification state API (games, Direct3D fullscreen, presentation mode)
        state = ctypes.c_int(0)
        hr = ctypes.windll.shell32.SHQueryUserNotificationState(ctypes.byref(state))
        if hr == 0:
            # QUNS_BUSY=2, QUNS_RUNNING_D3D_FULL_SCREEN=3, QUNS_PRESENTATION_MODE=4
            if state.value in (2, 3, 4):
                return True

        # 2. Foreground window geometry vs its monitor (catches browser fullscreen video, Zoom, Meet)
        user32 = ctypes.windll.user32
        hwnd = user32.GetForegroundWindow()
        if not hwnd:
            return False

        class_buf = ctypes.create_unicode_buffer(256)
        user32.GetClassNameW(hwnd, class_buf, 256)
        if class_buf.value in _WINDOWS_DESKTOP_CLASSES:
            return False

        class RECT(ctypes.Structure):
            _fields_ = [
                ("left", wintypes.LONG),
                ("top", wintypes.LONG),
                ("right", wintypes.LONG),
                ("bottom", wintypes.LONG),
            ]

        class MONITORINFO(ctypes.Structure):
            _fields_ = [
                ("cbSize", wintypes.DWORD),
                ("rcMonitor", RECT),
                ("rcWork", RECT),
                ("dwFlags", wintypes.DWORD),
            ]

        win_rect = RECT()
        if not user32.GetWindowRect(hwnd, ctypes.byref(win_rect)):
            return False

        monitor = user32.MonitorFromWindow(hwnd, 2)  # MONITOR_DEFAULTTONEAREST
        if not monitor:
            return False

        mon_info = MONITORINFO()
        mon_info.cbSize = ctypes.sizeof(MONITORINFO)
        if not user32.GetMonitorInfoW(monitor, ctypes.byref(mon_info)):
            return False

        mr = mon_info.rcMonitor
        # Allow 2px tolerance for borderless fullscreen apps
        covers_monitor = (
            win_rect.left <= mr.left + 2
            and win_rect.top <= mr.top + 2
            and win_rect.right >= mr.right - 2
            and win_rect.bottom >= mr.bottom - 2
        )
        return covers_monitor
    except Exception as exc:
        logger.debug("Windows fullscreen detection failed: %s", exc)
        return False


def _is_macos_fullscreen() -> bool:
    """Detect whether the active macOS window is currently in fullscreen mode."""
    try:
        script = (
            'tell application "System Events" to get value of attribute "AXFullScreen" '
            "of window 1 of (first application process whose frontmost is true)"
        )
        proc = subprocess.run(
            ["osascript", "-e", script],
            capture_output=True,
            text=True,
            timeout=1.5,
            check=False,
        )
        return proc.returncode == 0 and proc.stdout.strip().lower() == "true"
    except Exception as exc:
        logger.debug("macOS fullscreen detection failed: %s", exc)
        return False


def is_fullscreen_app_active() -> bool:
    """Return True if a fullscreen application (game, movie, call, presentation) is in foreground."""
    if sys.platform == "win32":
        return _is_windows_fullscreen()
    if sys.platform == "darwin":
        return _is_macos_fullscreen()
    return False

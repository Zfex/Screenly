"""Zero-dependency native global hotkey manager (Windows Win32 RegisterHotKey)."""

from __future__ import annotations

import logging
import sys
from typing import Callable

from PyQt6.QtCore import QAbstractNativeEventFilter
from PyQt6.QtWidgets import QApplication

logger = logging.getLogger(__name__)

_WM_HOTKEY = 0x0312

# Win32 RegisterHotKey modifier bitmasks
_MOD_ALT = 0x0001
_MOD_CONTROL = 0x0002
_MOD_SHIFT = 0x0004
_MOD_WIN = 0x0008
_MOD_NOREPEAT = 0x4000

_VK_MAP: dict[str, int] = {
    "DELETE": 0x2E,
    "DEL": 0x2E,
    "ESC": 0x1B,
    "ESCAPE": 0x1B,
    "SPACE": 0x20,
    "ENTER": 0x0D,
    "RETURN": 0x0D,
    "TAB": 0x09,
    **{str(d): ord(str(d)) for d in range(10)},
    **{chr(c): c for c in range(ord("A"), ord("Z") + 1)},
    **{f"F{n}": 0x6F + n for n in range(1, 13)},
}


def parse_hotkey_string(shortcut: str) -> tuple[int, int] | None:
    """Parse a human shortcut like 'Ctrl+Alt+S' or 'Alt+Delete' into (modifiers, vk_code)."""
    parts = [p.strip().upper() for p in shortcut.split("+") if p.strip()]
    if not parts:
        return None

    modifiers = _MOD_NOREPEAT
    vk_code: int | None = None

    for token in parts:
        if token in ("CTRL", "CONTROL"):
            modifiers |= _MOD_CONTROL
        elif token == "ALT":
            modifiers |= _MOD_ALT
        elif token == "SHIFT":
            modifiers |= _MOD_SHIFT
        elif token in ("WIN", "META", "SUPER", "CMD"):
            modifiers |= _MOD_WIN
        elif token in _VK_MAP:
            vk_code = _VK_MAP[token]
        else:
            return None

    if vk_code is None:
        return None
    return modifiers, vk_code


class GlobalHotkeyManager(QAbstractNativeEventFilter):
    """
    Registers system-wide hotkeys on Windows using Win32 RegisterHotKey.

    Supports both persistent shortcuts (e.g. Ctrl+Alt+S to open queue) and
    temporary popup shortcuts (registered only while the popup is visible).
    Degrades cleanly to a no-op on non-Windows platforms.
    """

    def __init__(self, qt_app: QApplication) -> None:
        super().__init__()
        self._app = qt_app
        self._callbacks: dict[int, Callable[[], None]] = {}
        self._next_id = 100
        self._installed = False

        if sys.platform == "win32":
            self._app.installNativeEventFilter(self)
            self._installed = True

    def register(self, shortcut: str, callback: Callable[[], None]) -> int | None:
        """Register a global shortcut and return its handle ID, or None if unavailable."""
        if sys.platform != "win32":
            return None

        parsed = parse_hotkey_string(shortcut)
        if parsed is None:
            logger.warning("Invalid hotkey syntax: %s", shortcut)
            return None

        modifiers, vk_code = parsed
        hotkey_id = self._next_id
        self._next_id += 1

        try:
            import ctypes

            ok = ctypes.windll.user32.RegisterHotKey(None, hotkey_id, modifiers, vk_code)
            if not ok:
                logger.debug("RegisterHotKey failed for '%s' (already in use?).", shortcut)
                return None
            self._callbacks[hotkey_id] = callback
            return hotkey_id
        except Exception as exc:
            logger.debug("RegisterHotKey exception for '%s': %s", shortcut, exc)
            return None

    def unregister(self, hotkey_id: int | None) -> None:
        if hotkey_id is None or sys.platform != "win32":
            return
        self._callbacks.pop(hotkey_id, None)
        try:
            import ctypes

            ctypes.windll.user32.UnregisterHotKey(None, hotkey_id)
        except Exception:
            pass

    def unregister_all(self) -> None:
        for hk_id in list(self._callbacks.keys()):
            self.unregister(hk_id)
        if self._installed:
            self._app.removeNativeEventFilter(self)
            self._installed = False

    def nativeEventFilter(self, event_type, message):  # noqa: N802
        if sys.platform == "win32" and event_type in (b"windows_generic_MSG", b"windows_dispatcher_MSG"):
            try:
                import ctypes
                from ctypes import wintypes

                msg = wintypes.MSG.from_address(int(message))
                if msg.message == _WM_HOTKEY:
                    hk_id = int(msg.wParam)
                    cb = self._callbacks.get(hk_id)
                    if cb is not None:
                        cb()
                        return True, 0
            except Exception as exc:
                logger.debug("nativeEventFilter error: %s", exc)
        return False, 0

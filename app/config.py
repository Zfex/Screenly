"""Configuration management and cross-platform Screenshots folder detection."""

from __future__ import annotations

import json
import logging
import os
import shutil
import subprocess
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path

logger = logging.getLogger(__name__)

APP_NAME = "Screenly"
_LEGACY_APP_NAME = "EphemeralScreenshots"
SUPPORTED_EXTENSIONS = frozenset({".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif", ".tiff"})


def get_app_data_dir() -> Path:
    """Return the OS-appropriate application data directory and migrate legacy data if present."""
    if sys.platform == "win32":
        base = Path(os.environ.get("LOCALAPPDATA") or (Path.home() / "AppData" / "Local"))
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_DATA_HOME") or (Path.home() / ".local" / "share"))

    data_dir = base / APP_NAME
    data_dir.mkdir(parents=True, exist_ok=True)

    # One-time seamless migration from legacy EphemeralScreenshots directory
    legacy_dir = base / _LEGACY_APP_NAME
    if legacy_dir.exists() and legacy_dir != data_dir:
        for old_name, new_name in (
            ("config.json", "config.json"),
            ("ephemeral_screenshots.db", "screenly.db"),
        ):
            src = legacy_dir / old_name
            dst = data_dir / new_name
            if src.exists() and not dst.exists():
                try:
                    shutil.copy2(src, dst)
                except OSError as exc:
                    logger.debug("Could not migrate %s: %s", src, exc)

    return data_dir


def _detect_windows_screenshots_dir() -> Path | None:
    """Query Windows Known Folder API for the real Screenshots folder (supports localization & OneDrive)."""
    try:
        import ctypes
        from ctypes import wintypes

        # FOLDERID_Screenshots = {B7BEDE81-DF94-4682-A7D8-57A52620B86F}
        class GUID(ctypes.Structure):
            _fields_ = [
                ("Data1", wintypes.DWORD),
                ("Data2", wintypes.WORD),
                ("Data3", wintypes.WORD),
                ("Data4", ctypes.c_ubyte * 8),
            ]

        folder_id = GUID(
            0xB7BEDE81,
            0xDF94,
            0x4682,
            (ctypes.c_ubyte * 8)(0xA7, 0xD8, 0x57, 0xA5, 0x26, 0x20, 0xB8, 0x6F),
        )

        sh_get_known_folder_path = ctypes.windll.shell32.SHGetKnownFolderPath
        sh_get_known_folder_path.argtypes = [
            ctypes.POINTER(GUID),
            wintypes.DWORD,
            wintypes.HANDLE,
            ctypes.POINTER(ctypes.c_wchar_p),
        ]
        sh_get_known_folder_path.restype = ctypes.HRESULT

        co_task_mem_free = ctypes.windll.ole32.CoTaskMemFree
        co_task_mem_free.argtypes = [ctypes.c_void_p]

        path_ptr = ctypes.c_wchar_p()
        hr = sh_get_known_folder_path(ctypes.byref(folder_id), 0, None, ctypes.byref(path_ptr))
        if hr == 0 and path_ptr.value:
            resolved = Path(path_ptr.value)
            co_task_mem_free(path_ptr)
            return resolved
    except Exception as exc:
        logger.debug("SHGetKnownFolderPath lookup failed: %s", exc)
    return None


def _detect_macos_screenshots_dir() -> Path | None:
    """Read macOS screencapture default location via `defaults`."""
    try:
        result = subprocess.run(
            ["defaults", "read", "com.apple.screencapture", "location"],
            capture_output=True,
            text=True,
            timeout=2,
            check=False,
        )
        if result.returncode == 0 and result.stdout.strip():
            candidate = Path(os.path.expanduser(result.stdout.strip()))
            if candidate.exists():
                return candidate
    except Exception as exc:
        logger.debug("macOS screencapture location lookup failed: %s", exc)
    return None


def _is_accessible_dir(path: Path) -> bool:
    """Return True if path exists and is a readable directory, ignoring permission errors."""
    try:
        return path.exists() and path.is_dir()
    except OSError:
        return False


def detect_default_screenshots_dir() -> Path:
    """Detect the default OS Screenshots folder with graceful fallbacks."""
    home = Path.home()

    if sys.platform == "win32":
        known = _detect_windows_screenshots_dir()
        if known is not None:
            try:
                known.mkdir(parents=True, exist_ok=True)
                if _is_accessible_dir(known):
                    return known
            except OSError as exc:
                logger.debug("Known Screenshots folder '%s' is not accessible: %s", known, exc)

        candidates = [
            home / "Pictures" / "Screenshots",
            home / "OneDrive" / "Pictures" / "Screenshots",
            home / "Pictures",
            home / "Desktop",
        ]
    elif sys.platform == "darwin":
        configured = _detect_macos_screenshots_dir()
        if configured is not None and _is_accessible_dir(configured):
            return configured

        candidates = [
            home / "Desktop",
            home / "Pictures" / "Screenshots",
        ]
    else:
        candidates = [
            home / "Pictures" / "Screenshots",
            home / "Pictures",
            home / "Desktop",
        ]

    for candidate in candidates:
        if _is_accessible_dir(candidate):
            return candidate

    # Fallback: try creating the primary candidate, otherwise fall back to current directory
    for candidate in candidates:
        try:
            candidate.mkdir(parents=True, exist_ok=True)
            return candidate
        except OSError:
            continue

    fallback = Path.cwd() / "Screenshots"
    fallback.mkdir(parents=True, exist_ok=True)
    return fallback


VALID_CORNERS = ("bottom_right", "bottom_left", "top_right", "top_left")
VALID_THEMES = ("system", "dark", "light")


def format_ttl_label(seconds: int) -> str:
    """Format a TTL duration in seconds into a concise Russian label."""
    sec = max(60, int(seconds))
    if sec % 86400 == 0:
        days = sec // 86400
        if days == 1:
            return "24 часа"
        if 2 <= days % 10 <= 4 and not (12 <= days % 100 <= 14):
            return f"{days} дня"
        if days % 10 == 1 and days % 100 != 11:
            return f"{days} день"
        return f"{days} дней"
    if sec % 3600 == 0:
        hours = sec // 3600
        if hours % 10 == 1 and hours % 100 != 11:
            return f"{hours} час"
        if 2 <= hours % 10 <= 4 and not (12 <= hours % 100 <= 14):
            return f"{hours} часа"
        return f"{hours} часов"
    mins = max(1, round(sec / 60))
    return f"{mins} мин"


@dataclass
class TtlPreset:
    """Configurable lifetime preset displayed on a popup button."""

    label: str
    seconds: int


def default_ttl_presets() -> list[TtlPreset]:
    return [
        TtlPreset(label="15 мин", seconds=15 * 60),
        TtlPreset(label="24 часа", seconds=24 * 3600),
    ]


@dataclass
class AppConfig:
    """Persistent user configuration."""

    watch_dir: str
    auto_dismiss_seconds: int = 10
    scheduler_interval_seconds: int = 30
    ttl_presets: list[TtlPreset] = field(default_factory=default_ttl_presets)
    default_preset_index: int = 1
    popup_corner: str = "bottom_right"
    theme: str = "system"
    pause_on_hover: bool = True
    dnd_manual: bool = False
    dnd_fullscreen_auto: bool = True
    hotkeys_enabled: bool = True
    global_queue_hotkey: str = "Ctrl+Alt+S"

    @property
    def default_preset(self) -> TtlPreset:
        idx = self.default_preset_index
        if 0 <= idx < len(self.ttl_presets):
            return self.ttl_presets[idx]
        return self.ttl_presets[-1]

    @property
    def default_ttl_seconds(self) -> int:
        return self.default_preset.seconds

    @classmethod
    def config_path(cls, data_dir: Path | None = None) -> Path:
        base = data_dir if data_dir is not None else get_app_data_dir()
        return base / "config.json"

    @classmethod
    def load(cls, data_dir: Path | None = None) -> "AppConfig":
        path = cls.config_path(data_dir)
        if path.exists():
            try:
                raw = json.loads(path.read_text(encoding="utf-8"))
                watch_dir = str(raw.get("watch_dir") or detect_default_screenshots_dir())
                if not _is_accessible_dir(Path(watch_dir)):
                    logger.warning("Configured watch_dir '%s' not accessible; falling back to default.", watch_dir)
                    watch_dir = str(detect_default_screenshots_dir())

                presets = cls._parse_presets(raw.get("ttl_presets"))
                default_idx = int(raw.get("default_preset_index", 1))
                if not (0 <= default_idx < len(presets)):
                    default_idx = len(presets) - 1

                corner = str(raw.get("popup_corner", "bottom_right"))
                if corner not in VALID_CORNERS:
                    corner = "bottom_right"

                theme = str(raw.get("theme", "system"))
                if theme not in VALID_THEMES:
                    theme = "system"

                return cls(
                    watch_dir=watch_dir,
                    auto_dismiss_seconds=min(60, max(3, int(raw.get("auto_dismiss_seconds", 10)))),
                    scheduler_interval_seconds=max(5, int(raw.get("scheduler_interval_seconds", 30))),
                    ttl_presets=presets,
                    default_preset_index=default_idx,
                    popup_corner=corner,
                    theme=theme,
                    pause_on_hover=bool(raw.get("pause_on_hover", True)),
                    dnd_manual=bool(raw.get("dnd_manual", False)),
                    dnd_fullscreen_auto=bool(raw.get("dnd_fullscreen_auto", True)),
                    hotkeys_enabled=bool(raw.get("hotkeys_enabled", True)),
                    global_queue_hotkey=str(raw.get("global_queue_hotkey") or "Ctrl+Alt+S"),
                )
            except Exception as exc:
                logger.warning("Failed to parse config.json (%s); using defaults.", exc)

        cfg = cls(watch_dir=str(detect_default_screenshots_dir()))
        cfg.save(data_dir)
        return cfg

    @staticmethod
    def _parse_presets(raw_presets) -> list[TtlPreset]:
        if not isinstance(raw_presets, list) or len(raw_presets) < 2:
            return default_ttl_presets()
        parsed: list[TtlPreset] = []
        for entry in raw_presets[:2]:
            if isinstance(entry, dict) and "seconds" in entry:
                secs = max(60, int(entry["seconds"]))
                label = str(entry.get("label") or format_ttl_label(secs)).strip()
                parsed.append(TtlPreset(label=label, seconds=secs))
        return parsed if len(parsed) == 2 else default_ttl_presets()

    def save(self, data_dir: Path | None = None) -> None:
        path = self.config_path(data_dir)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(asdict(self), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

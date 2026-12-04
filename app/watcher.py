"""Filesystem watcher for newly created screenshots with stability checks."""

from __future__ import annotations

import logging
import threading
import time
from pathlib import Path
from typing import Callable

from watchdog.events import FileSystemEvent, FileSystemEventHandler
from watchdog.observers import Observer

from app.config import SUPPORTED_EXTENSIONS

logger = logging.getLogger(__name__)

# Ignore temporary/partial files created by OS screenshot utilities
_IGNORED_PREFIXES = (".", "~", "tmp")
_IGNORED_SUFFIXES = (".tmp", ".part", ".crdownload", ".download")


def is_candidate_screenshot(path: Path) -> bool:
    """Return True if the path looks like a finalized image file."""
    name = path.name
    lower_name = name.lower()

    if not name or name.startswith(_IGNORED_PREFIXES):
        return False
    if lower_name.endswith(_IGNORED_SUFFIXES):
        return False
    return path.suffix.lower() in SUPPORTED_EXTENSIONS


def wait_until_file_ready(
    path: Path,
    timeout: float = 4.0,
    poll_interval: float = 0.15,
    stable_checks: int = 2,
) -> bool:
    """
    Wait until a newly created image file has finished writing and is readable.

    OS screenshot tools (Windows Snipping Tool, macOS screencapture) often create
    a 0-byte file first and flush PNG data a fraction of a second later.
    """
    deadline = time.monotonic() + timeout
    last_size = -1
    consecutive_stable = 0

    while time.monotonic() < deadline:
        if not path.exists() or not path.is_file():
            return False

        try:
            size = path.stat().st_size
            if size > 0:
                # Verify the OS write lock has been released enough to read bytes
                with path.open("rb") as fh:
                    fh.read(16)
                if size == last_size:
                    consecutive_stable += 1
                    if consecutive_stable >= stable_checks:
                        return True
                else:
                    last_size = size
                    consecutive_stable = 0
        except OSError:
            consecutive_stable = 0

        time.sleep(poll_interval)

    return path.exists() and path.is_file() and path.stat().st_size > 0


class _ScreenshotEventHandler(FileSystemEventHandler):
    """Watchdog event handler that deduplicates and validates new screenshots."""

    def __init__(self, on_screenshot_ready: Callable[[Path], None]) -> None:
        super().__init__()
        self._callback = on_screenshot_ready
        self._seen_lock = threading.Lock()
        self._recently_seen: dict[str, float] = {}
        self._ignored_until: dict[str, float] = {}
        self._dedupe_window_sec = 5.0

    def ignore_path(self, path: Path, ttl_seconds: float = 6.0) -> None:
        """Temporarily suppress events for a path (e.g. after in-app rename)."""
        key = str(path.resolve())
        with self._seen_lock:
            self._ignored_until[key] = time.monotonic() + ttl_seconds

    def on_created(self, event: FileSystemEvent) -> None:
        if not event.is_directory:
            self._handle_candidate(Path(str(event.src_path)))

    def on_moved(self, event: FileSystemEvent) -> None:
        # macOS screencapture & Windows Snipping Tool often write to a temp file and rename
        if not event.is_directory and getattr(event, "dest_path", None):
            self._handle_candidate(Path(str(event.dest_path)))

    def _handle_candidate(self, path: Path) -> None:
        if not is_candidate_screenshot(path):
            return

        key = str(path.resolve())
        now = time.monotonic()

        with self._seen_lock:
            # Prune expired ignore entries and check suppression
            expired_ignores = [k for k, until in self._ignored_until.items() if now >= until]
            for k in expired_ignores:
                del self._ignored_until[k]
            if key in self._ignored_until:
                logger.debug("Suppressed self-triggered event for: %s", path)
                return

            # Prune old deduplication entries
            stale = [k for k, ts in self._recently_seen.items() if now - ts > self._dedupe_window_sec]
            for k in stale:
                del self._recently_seen[k]

            if key in self._recently_seen:
                return
            self._recently_seen[key] = now

        # Check file stability on a short-lived daemon thread so watchdog stays non-blocking
        worker = threading.Thread(
            target=self._finalize_and_emit,
            args=(path,),
            name=f"ScreenshotReady-{path.name}",
            daemon=True,
        )
        worker.start()

    def _finalize_and_emit(self, path: Path) -> None:
        if wait_until_file_ready(path):
            logger.info("Detected new screenshot: %s", path)
            try:
                self._callback(path.resolve())
            except Exception as exc:
                logger.exception("Error in screenshot callback for '%s': %s", path, exc)
        else:
            logger.debug("Ignored transient or unreadable file: %s", path)


class ScreenshotWatcher:
    """Manages the watchdog Observer lifecycle and supports hot-swapping watched folders."""

    def __init__(self, watch_dir: str | Path, on_screenshot_ready: Callable[[Path], None]) -> None:
        self._watch_dir = Path(watch_dir)
        self._callback = on_screenshot_ready
        self._observer: Observer | None = None
        self._handler: _ScreenshotEventHandler | None = None
        self._lock = threading.Lock()

    @property
    def watch_dir(self) -> Path:
        return self._watch_dir

    def ignore_path(self, path: str | Path, ttl_seconds: float = 6.0) -> None:
        """Prevent the watcher from re-triggering on an app-initiated rename."""
        with self._lock:
            if self._handler is not None:
                self._handler.ignore_path(Path(path), ttl_seconds=ttl_seconds)

    def start(self) -> None:
        with self._lock:
            if self._observer is not None:
                return
            self._watch_dir.mkdir(parents=True, exist_ok=True)
            handler = _ScreenshotEventHandler(self._callback)
            observer = Observer()
            observer.schedule(handler, str(self._watch_dir), recursive=False)
            observer.daemon = True
            observer.start()
            self._handler = handler
            self._observer = observer
            logger.info("Started watching folder: %s", self._watch_dir)

    def stop(self) -> None:
        with self._lock:
            if self._observer is None:
                return
            try:
                self._observer.stop()
                self._observer.join(timeout=3.0)
            except Exception as exc:
                logger.warning("Error stopping watcher: %s", exc)
            finally:
                self._observer = None
                self._handler = None

    def set_watch_dir(self, new_dir: str | Path) -> None:
        """Stop monitoring the previous folder and switch to a new one."""
        self.stop()
        self._watch_dir = Path(new_dir)
        self.start()

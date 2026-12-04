"""Background cleanup engine that moves expired screenshots to the OS trash."""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from send2trash import send2trash

from app.database import ScheduledItem, ScreenshotDatabase

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class CleanupReport:
    """Summary of a single cleanup sweep."""

    trashed: list[ScheduledItem]
    missing: list[ScheduledItem]
    failed: list[tuple[ScheduledItem, str]]

    @property
    def changed(self) -> bool:
        return bool(self.trashed or self.missing)


class CleanupEngine:
    """Checks the database for expired items and safely moves them to Trash."""

    def __init__(
        self,
        db: ScreenshotDatabase,
        trash_fn: Callable[[str], None] = send2trash,
    ) -> None:
        self._db = db
        self._trash_fn = trash_fn

    def trash_now(self, file_path: str | Path) -> tuple[bool, str | None]:
        """Immediately move a file to Trash and remove it from the database."""
        path = Path(file_path)
        try:
            if path.exists():
                self._trash_fn(str(path))
            self._db.remove_by_path(path)
            logger.info("Moved screenshot to Trash immediately: %s", path)
            return True, None
        except Exception as exc:
            logger.warning("Could not move '%s' to Trash: %s", path, exc)
            return False, str(exc)

    def run_sweep(self, now: float | None = None) -> CleanupReport:
        """Process all expired entries in the database."""
        current = time.time() if now is None else now
        expired = self._db.list_expired(now=current)

        trashed: list[ScheduledItem] = []
        missing: list[ScheduledItem] = []
        failed: list[tuple[ScheduledItem, str]] = []

        for item in expired:
            path = Path(item.file_path)
            if not path.exists():
                self._db.remove_by_id(item.id)
                missing.append(item)
                logger.info("Removed missing file record from DB: %s", path)
                continue

            try:
                self._trash_fn(str(path))
                self._db.remove_by_id(item.id)
                trashed.append(item)
                logger.info("Expired screenshot moved to Trash: %s", path)
            except Exception as exc:
                # Keep the record so the next 30-second sweep can retry if file was locked
                failed.append((item, str(exc)))
                logger.warning("Failed to trash expired file '%s' (will retry): %s", path, exc)

        return CleanupReport(trashed=trashed, missing=missing, failed=failed)

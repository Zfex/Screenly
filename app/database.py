"""SQLite storage for scheduled screenshot deletions."""

from __future__ import annotations

import sqlite3
import threading
import time
from contextlib import closing, contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator


@dataclass(frozen=True)
class ScheduledItem:
    """Represents a screenshot scheduled for future deletion."""

    id: int
    file_path: str
    created_at: float
    delete_at: float
    ttl_label: str

    @property
    def file_name(self) -> str:
        return Path(self.file_path).name

    def remaining_seconds(self, now: float | None = None) -> float:
        current = time.time() if now is None else now
        return max(0.0, self.delete_at - current)


class ScreenshotDatabase:
    """Thread-safe SQLite database for tracking ephemeral screenshots."""

    def __init__(self, db_path: Path) -> None:
        self._db_path = Path(db_path)
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._init_schema()

    @property
    def db_path(self) -> Path:
        return self._db_path

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        with closing(sqlite3.connect(self._db_path, timeout=10.0)) as conn:
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA journal_mode=WAL;")
            with conn:
                yield conn

    def _init_schema(self) -> None:
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS scheduled_deletions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    file_path TEXT NOT NULL UNIQUE,
                    created_at REAL NOT NULL,
                    delete_at REAL NOT NULL,
                    ttl_label TEXT NOT NULL
                );
                """
            )
            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_scheduled_delete_at
                ON scheduled_deletions(delete_at);
                """
            )

    def schedule_file(
        self,
        file_path: str | Path,
        ttl_seconds: float,
        ttl_label: str,
        now: float | None = None,
    ) -> ScheduledItem:
        """Insert or update a file's deletion schedule."""
        normalized = str(Path(file_path).resolve())
        created_ts = time.time() if now is None else now
        delete_ts = created_ts + ttl_seconds

        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO scheduled_deletions (file_path, created_at, delete_at, ttl_label)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(file_path) DO UPDATE SET
                    created_at = excluded.created_at,
                    delete_at = excluded.delete_at,
                    ttl_label = excluded.ttl_label;
                """,
                (normalized, created_ts, delete_ts, ttl_label),
            )
            row = conn.execute(
                "SELECT * FROM scheduled_deletions WHERE file_path = ?;",
                (normalized,),
            ).fetchone()

        return self._row_to_item(row)

    def extend_item(
        self,
        item_id: int,
        delta_seconds: float,
        ttl_label: str | None = None,
        now: float | None = None,
    ) -> ScheduledItem | None:
        """Extend an existing scheduled item's deletion time by delta_seconds."""
        current = time.time() if now is None else now
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM scheduled_deletions WHERE id = ?;",
                (item_id,),
            ).fetchone()
            if row is None:
                return None

            base_delete_at = max(float(row["delete_at"]), current)
            new_delete_at = base_delete_at + max(60.0, float(delta_seconds))
            new_label = ttl_label if ttl_label is not None else str(row["ttl_label"])
            conn.execute(
                "UPDATE scheduled_deletions SET delete_at = ?, ttl_label = ? WHERE id = ?;",
                (new_delete_at, new_label, item_id),
            )
            updated = conn.execute(
                "SELECT * FROM scheduled_deletions WHERE id = ?;",
                (item_id,),
            ).fetchone()
        return self._row_to_item(updated) if updated is not None else None

    def remove_by_id(self, item_id: int) -> bool:
        with self._lock, self._connect() as conn:
            cursor = conn.execute("DELETE FROM scheduled_deletions WHERE id = ?;", (item_id,))
            return cursor.rowcount > 0

    def remove_by_path(self, file_path: str | Path) -> bool:
        normalized = str(Path(file_path).resolve())
        with self._lock, self._connect() as conn:
            cursor = conn.execute(
                "DELETE FROM scheduled_deletions WHERE file_path = ?;",
                (normalized,),
            )
            return cursor.rowcount > 0

    def clear_all(self) -> int:
        with self._lock, self._connect() as conn:
            cursor = conn.execute("DELETE FROM scheduled_deletions;")
            return cursor.rowcount

    def list_all(self) -> list[ScheduledItem]:
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM scheduled_deletions ORDER BY delete_at ASC;"
            ).fetchall()
        return [self._row_to_item(r) for r in rows]

    def list_expired(self, now: float | None = None) -> list[ScheduledItem]:
        current = time.time() if now is None else now
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM scheduled_deletions WHERE delete_at <= ? ORDER BY delete_at ASC;",
                (current,),
            ).fetchall()
        return [self._row_to_item(r) for r in rows]

    def count(self) -> int:
        with self._lock, self._connect() as conn:
            row = conn.execute("SELECT COUNT(*) AS cnt FROM scheduled_deletions;").fetchone()
            return int(row["cnt"]) if row else 0

    @staticmethod
    def _row_to_item(row: sqlite3.Row) -> ScheduledItem:
        return ScheduledItem(
            id=int(row["id"]),
            file_path=str(row["file_path"]),
            created_at=float(row["created_at"]),
            delete_at=float(row["delete_at"]),
            ttl_label=str(row["ttl_label"]),
        )

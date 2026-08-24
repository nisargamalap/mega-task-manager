"""
storage.py — JSON-based persistence layer with automatic backups.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Optional

from config import DATA_DIR, STORAGE_FILE, BACKUP_COUNT, DATETIME_FORMAT
from logger import get_logger
from models import Task

log = get_logger("storage")


class StorageError(Exception):
    """Raised when a storage operation fails."""


class Storage:
    """
    Handles reading and writing tasks to a JSON file.

    Layout of tasks.json:
    {
        "version": "1.0",
        "saved_at": "<ISO datetime>",
        "tasks": [ {...}, ... ]
    }
    """

    _VERSION = "1.0"

    def __init__(self, path: Path = STORAGE_FILE) -> None:
        self.path = Path(path)
        self._ensure_dirs()

    # ─── Public API ───────────────────────────────────────────────────────────

    def load(self) -> list[Task]:
        """Load and return all tasks from disk.  Returns [] if no file."""
        if not self.path.exists():
            log.debug("No storage file found at %s; starting fresh.", self.path)
            return []

        try:
            raw = self.path.read_text(encoding="utf-8")
            payload: dict = json.loads(raw)
            tasks = [Task.from_dict(t) for t in payload.get("tasks", [])]
            log.info("Loaded %d task(s) from %s.", len(tasks), self.path)
            return tasks
        except (json.JSONDecodeError, KeyError, ValueError) as exc:
            log.error("Failed to load tasks: %s", exc)
            raise StorageError(f"Corrupt storage file: {exc}") from exc

    def save(self, tasks: list[Task]) -> None:
        """Persist *tasks* to disk, creating a rolling backup first."""
        self._ensure_dirs()
        self._rotate_backup()

        from datetime import datetime

        payload = {
            "version": self._VERSION,
            "saved_at": datetime.now().strftime(DATETIME_FORMAT),
            "tasks": [t.to_dict() for t in tasks],
        }

        tmp = self.path.with_suffix(".tmp")
        try:
            tmp.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
            tmp.replace(self.path)  # atomic on most OSes
            log.info("Saved %d task(s) to %s.", len(tasks), self.path)
        except OSError as exc:
            log.error("Failed to save tasks: %s", exc)
            raise StorageError(f"Could not write to {self.path}: {exc}") from exc
        finally:
            if tmp.exists():
                tmp.unlink(missing_ok=True)

    def delete(self) -> None:
        """Delete the storage file entirely (use with caution)."""
        if self.path.exists():
            self.path.unlink()
            log.warning("Deleted storage file %s.", self.path)

    def backup(self, label: Optional[str] = None) -> Path:
        """
        Create a named backup of the current storage file.
        Returns the path to the backup.
        """
        from datetime import datetime

        if not self.path.exists():
            raise StorageError("No storage file to back up.")

        suffix = label or datetime.now().strftime("%Y%m%d_%H%M%S")
        dest = self.path.with_name(f"{self.path.stem}_{suffix}.json")
        shutil.copy2(self.path, dest)
        log.info("Backup created at %s.", dest)
        return dest

    def export_json(self, dest: Path) -> None:
        """Export current storage file to *dest* (plain copy)."""
        if not self.path.exists():
            raise StorageError("Nothing to export.")
        shutil.copy2(self.path, dest)
        log.info("Exported tasks to %s.", dest)

    def import_json(self, src: Path, merge: bool = False) -> list[Task]:
        """
        Import tasks from *src*.
        If *merge* is True, the imported tasks are merged with existing ones
        (deduplication by ID).  Otherwise the existing file is replaced.
        """
        try:
            raw = Path(src).read_text(encoding="utf-8")
            payload = json.loads(raw)
            new_tasks = [Task.from_dict(t) for t in payload.get("tasks", [])]
        except (json.JSONDecodeError, KeyError, ValueError) as exc:
            raise StorageError(f"Cannot import {src}: {exc}") from exc

        if merge:
            existing = {t.id: t for t in self.load()}
            for t in new_tasks:
                existing[t.id] = t          # overwrite on conflict
            result = list(existing.values())
        else:
            result = new_tasks

        self.save(result)
        log.info(
            "Imported %d task(s) from %s (%s).",
            len(new_tasks), src, "merge" if merge else "replace",
        )
        return result

    # ─── Internal Helpers ─────────────────────────────────────────────────────

    def _ensure_dirs(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def _rotate_backup(self) -> None:
        """Keep up to BACKUP_COUNT rolling numbered backups."""
        if not self.path.exists():
            return

        backup_dir = self.path.parent / "backups"
        backup_dir.mkdir(exist_ok=True)

        existing = sorted(backup_dir.glob(f"{self.path.stem}_*.json"))
        # Rotate: remove oldest if at capacity
        while len(existing) >= BACKUP_COUNT:
            existing.pop(0).unlink()

        from datetime import datetime
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        dest = backup_dir / f"{self.path.stem}_{ts}.json"
        shutil.copy2(self.path, dest)
        log.debug("Auto-backup written to %s.", dest)

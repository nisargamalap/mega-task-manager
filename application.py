"""
application.py — High-level application facade that wires all subsystems together.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from config import APP_NAME, APP_VERSION, STORAGE_FILE
from logger import get_logger
from manager import TaskManager, TaskNotFoundError
from models import Task
from statistics import TaskStats
from storage import Storage

log = get_logger("application")


class Application:
    """
    Central façade that composes TaskManager, Storage, and TaskStats.

    This is the single entry point that CLI, demo, or any other front-end
    should use.  It hides all the wiring so callers only depend on this
    one class.
    """

    def __init__(self, storage_path: Optional[Path] = None) -> None:
        storage = Storage(path=storage_path or STORAGE_FILE)
        self.manager = TaskManager(storage=storage)
        self.stats = TaskStats(self.manager.tasks)
        log.info("%s v%s started.", APP_NAME, APP_VERSION)

    # ─── Delegation shortcuts (pass-through to manager) ───────────────────────

    def add(self, **kwargs) -> Task:
        task = self.manager.add(**kwargs)
        self._refresh_stats()
        return task

    def get(self, task_id: str) -> Task:
        return self.manager.get(task_id)

    def update(self, task_id: str, **fields) -> Task:
        task = self.manager.update(task_id, **fields)
        self._refresh_stats()
        return task

    def delete(self, task_id: str) -> Task:
        task = self.manager.delete(task_id)
        self._refresh_stats()
        return task

    def mark_done(self, task_id: str) -> Task:
        task = self.manager.mark_done(task_id)
        self._refresh_stats()
        return task

    def mark_status(self, task_id: str, status: str) -> Task:
        task = self.manager.mark_status(task_id, status)
        self._refresh_stats()
        return task

    def search(self, query: str) -> list[Task]:
        return self.manager.search(query)

    def all_tasks(self) -> list[Task]:
        return self.manager.tasks

    def active_tasks(self) -> list[Task]:
        return self.manager.active()

    def overdue_tasks(self) -> list[Task]:
        return self.manager.overdue()

    def due_today(self) -> list[Task]:
        return self.manager.due_today()

    def completed_tasks(self) -> list[Task]:
        return self.manager.completed()

    def sort(self, tasks: Optional[list[Task]] = None, by: str = "priority", reverse: bool = False) -> list[Task]:
        return self.manager.sort(tasks, by=by, reverse=reverse)

    # ─── Statistics ───────────────────────────────────────────────────────────

    def get_stats(self) -> TaskStats:
        self._refresh_stats()
        return self.stats

    def _refresh_stats(self) -> None:
        self.stats.refresh(self.manager.tasks)

    # ─── Persistence helpers ──────────────────────────────────────────────────

    def save(self) -> None:
        self.manager.save()

    def reload(self) -> None:
        self.manager.reload()
        self._refresh_stats()

    def backup(self, label: Optional[str] = None) -> Path:
        return self.manager._storage.backup(label=label)

    def export_json(self, dest: Path) -> None:
        self.manager._storage.export_json(dest)

    def import_json(self, src: Path, merge: bool = False) -> list[Task]:
        tasks = self.manager._storage.import_json(src, merge=merge)
        self.manager.reload()
        self._refresh_stats()
        return tasks

    # ─── Cleanup ──────────────────────────────────────────────────────────────

    def purge_completed(self) -> int:
        removed = self.manager.delete_completed()
        self._refresh_stats()
        return removed

    # ─── Context manager support ──────────────────────────────────────────────

    def __enter__(self) -> "Application":
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.save()
        log.info("Application shut down; tasks saved.")

    # ─── Repr ────────────────────────────────────────────────────────────────

    def __repr__(self) -> str:
        return f"<Application tasks={self.manager.count}>"

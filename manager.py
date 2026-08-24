"""
manager.py — Core task-management business logic (CRUD + search + filters).
"""

from __future__ import annotations

import uuid
from datetime import date
from typing import Callable, Optional

from config import (
    AUTO_SAVE,
    ACTIVE_STATUSES,
    TERMINAL_STATUSES,
    PRIORITY_WEIGHTS,
)
from logger import get_logger
from models import Task, SubTask, Comment
from storage import Storage
from utils import normalize_tag, first

log = get_logger("manager")


class TaskNotFoundError(Exception):
    """Raised when a task cannot be located by ID or title."""


class TaskManager:
    """
    High-level interface for managing tasks.

    All mutations go through this class so that:
    • business rules are enforced in one place, and
    • the storage layer is kept in sync automatically (when AUTO_SAVE is True).
    """

    def __init__(self, storage: Optional[Storage] = None) -> None:
        self._storage = storage or Storage()
        self._tasks: list[Task] = self._storage.load()
        log.debug("TaskManager initialised with %d task(s).", len(self._tasks))

    # ─── Properties ───────────────────────────────────────────────────────────

    @property
    def tasks(self) -> list[Task]:
        return list(self._tasks)

    @property
    def count(self) -> int:
        return len(self._tasks)

    # ─── Persistence ──────────────────────────────────────────────────────────

    def save(self) -> None:
        self._storage.save(self._tasks)

    def reload(self) -> None:
        self._tasks = self._storage.load()

    def _auto_save(self) -> None:
        if AUTO_SAVE:
            self.save()

    # ─── CRUD ─────────────────────────────────────────────────────────────────

    def add(
        self,
        title: str,
        description: str = "",
        priority: str = "medium",
        category: str = "General",
        tags: Optional[list[str]] = None,
        due_date: Optional[date] = None,
        estimated_minutes: Optional[int] = None,
        recurrence: Optional[str] = None,
    ) -> Task:
        """Create and persist a new task."""
        task = Task(
            title=title,
            description=description,
            priority=priority,
            category=category,
            tags=[normalize_tag(t) for t in (tags or [])],
            due_date=due_date,
            estimated_minutes=estimated_minutes,
            recurrence=recurrence,
        )
        self._tasks.append(task)
        self._auto_save()
        log.info("Added task '%s' (id=%s).", title, task.id[:8])
        return task

    def get(self, task_id: str) -> Task:
        """Return a task by exact ID (full or prefix match)."""
        task = first(self._tasks, lambda t: t.id == task_id or t.id.startswith(task_id))
        if task is None:
            raise TaskNotFoundError(f"No task with id starting with '{task_id}'.")
        return task

    def update(self, task_id: str, **fields) -> Task:
        """Update arbitrary fields on an existing task."""
        task = self.get(task_id)
        task.update(**fields)
        self._auto_save()
        log.info("Updated task %s.", task_id[:8])
        return task

    def delete(self, task_id: str) -> Task:
        """Remove a task permanently."""
        task = self.get(task_id)
        self._tasks.remove(task)
        self._auto_save()
        log.info("Deleted task '%s' (id=%s).", task.title, task_id[:8])
        return task

    def mark_done(self, task_id: str) -> Task:
        task = self.get(task_id)
        task.mark_done()
        self._auto_save()
        log.info("Marked task %s as done.", task_id[:8])
        return task

    def mark_status(self, task_id: str, status: str) -> Task:
        task = self.get(task_id)
        task.update(status=status)
        if status == "done":
            from datetime import datetime
            task.completed_at = datetime.now()
        self._auto_save()
        return task

    # ─── SubTasks ─────────────────────────────────────────────────────────────

    def add_subtask(self, task_id: str, title: str) -> SubTask:
        task = self.get(task_id)
        sub = task.add_subtask(title)
        self._auto_save()
        log.info("Added subtask '%s' to task %s.", title, task_id[:8])
        return sub

    def toggle_subtask(self, task_id: str, subtask_id: str) -> SubTask:
        task = self.get(task_id)
        sub = first(task.subtasks, lambda s: s.id == subtask_id or s.id.startswith(subtask_id))
        if sub is None:
            raise TaskNotFoundError(f"Subtask '{subtask_id}' not found in task '{task_id}'.")
        sub.toggle()
        self._auto_save()
        return sub

    # ─── Comments ─────────────────────────────────────────────────────────────

    def add_comment(self, task_id: str, text: str, author: str = "user") -> Comment:
        task = self.get(task_id)
        comment = task.add_comment(text, author=author)
        self._auto_save()
        log.info("Added comment to task %s.", task_id[:8])
        return comment

    # ─── Tags ─────────────────────────────────────────────────────────────────

    def add_tag(self, task_id: str, tag: str) -> Task:
        task = self.get(task_id)
        task.add_tag(tag)
        self._auto_save()
        return task

    def remove_tag(self, task_id: str, tag: str) -> Task:
        task = self.get(task_id)
        task.remove_tag(tag)
        self._auto_save()
        return task

    # ─── Search & Filter ──────────────────────────────────────────────────────

    def search(self, query: str) -> list[Task]:
        """Full-text search across title, description, and tags."""
        q = query.strip().lower()
        return [
            t for t in self._tasks
            if q in t.title.lower()
            or q in t.description.lower()
            or any(q in tag for tag in t.tags)
        ]

    def filter(self, predicate: Callable[[Task], bool]) -> list[Task]:
        """Return tasks matching an arbitrary predicate."""
        return [t for t in self._tasks if predicate(t)]

    def by_status(self, status: str) -> list[Task]:
        return self.filter(lambda t: t.status == status)

    def by_priority(self, priority: str) -> list[Task]:
        return self.filter(lambda t: t.priority == priority)

    def by_category(self, category: str) -> list[Task]:
        return self.filter(lambda t: t.category.lower() == category.lower())

    def by_tag(self, tag: str) -> list[Task]:
        tag = normalize_tag(tag)
        return self.filter(lambda t: tag in t.tags)

    def overdue(self) -> list[Task]:
        return self.filter(lambda t: t.is_overdue)

    def due_today(self) -> list[Task]:
        today = date.today()
        return self.filter(
            lambda t: t.due_date == today and t.status not in TERMINAL_STATUSES
        )

    def active(self) -> list[Task]:
        return self.filter(lambda t: t.status in ACTIVE_STATUSES)

    def completed(self) -> list[Task]:
        return self.filter(lambda t: t.status == "done")

    # ─── Sorting ──────────────────────────────────────────────────────────────

    def sort(
        self,
        tasks: Optional[list[Task]] = None,
        by: str = "priority",
        reverse: bool = False,
    ) -> list[Task]:
        """
        Sort tasks by: 'priority', 'due_date', 'created_at',
        'updated_at', 'title', 'status'.
        """
        source = tasks if tasks is not None else self._tasks

        _far_future = date(9999, 12, 31)

        key_fns: dict[str, Callable[[Task], object]] = {
            "priority": lambda t: PRIORITY_WEIGHTS.get(t.priority, 0),
            "due_date": lambda t: t.due_date or _far_future,
            "created_at": lambda t: t.created_at,
            "updated_at": lambda t: t.updated_at,
            "title": lambda t: t.title.lower(),
            "status": lambda t: t.status,
        }

        key_fn = key_fns.get(by, key_fns["priority"])
        return sorted(source, key=key_fn, reverse=not reverse if by == "priority" else reverse)

    # ─── Bulk Operations ──────────────────────────────────────────────────────

    def delete_completed(self) -> int:
        """Remove all done/cancelled tasks.  Returns count removed."""
        before = len(self._tasks)
        self._tasks = [t for t in self._tasks if t.status not in TERMINAL_STATUSES]
        removed = before - len(self._tasks)
        if removed:
            self._auto_save()
            log.info("Purged %d completed/cancelled task(s).", removed)
        return removed

    def bulk_update(self, task_ids: list[str], **fields) -> list[Task]:
        """Apply the same field updates to multiple tasks at once."""
        updated = []
        for tid in task_ids:
            try:
                updated.append(self.update(tid, **fields))
            except TaskNotFoundError:
                log.warning("Bulk update: task %s not found, skipping.", tid[:8])
        return updated

    # ─── All Tasks ────────────────────────────────────────────────────────────

    def all_tags(self) -> list[str]:
        """Return a sorted unique list of every tag in use."""
        tags: set[str] = set()
        for task in self._tasks:
            tags.update(task.tags)
        return sorted(tags)

    def all_categories(self) -> list[str]:
        cats: set[str] = {t.category for t in self._tasks}
        return sorted(cats)

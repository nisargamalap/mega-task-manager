"""
models.py — Dataclass models for tasks, subtasks, and comments.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, date
from typing import Optional

from config import (
    DEFAULT_PRIORITY,
    DATETIME_FORMAT,
    DATE_FORMAT,
    MAX_TITLE_LENGTH,
    MAX_DESCRIPTION_LENGTH,
    MAX_TAGS,
    PRIORITIES,
    STATUSES,
)


# ─── Comment ──────────────────────────────────────────────────────────────────

@dataclass
class Comment:
    """A timestamped comment attached to a task."""

    text: str
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    created_at: datetime = field(default_factory=datetime.now)
    author: str = "user"

    # ── Serialisation ──────────────────────────────────────────────────────

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "text": self.text,
            "author": self.author,
            "created_at": self.created_at.strftime(DATETIME_FORMAT),
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Comment":
        return cls(
            id=data["id"],
            text=data["text"],
            author=data.get("author", "user"),
            created_at=datetime.strptime(data["created_at"], DATETIME_FORMAT),
        )

    def __str__(self) -> str:
        ts = self.created_at.strftime(DATETIME_FORMAT)
        return f"[{ts}] {self.author}: {self.text}"


# ─── SubTask ──────────────────────────────────────────────────────────────────

@dataclass
class SubTask:
    """A lightweight checklist item nested inside a Task."""

    title: str
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    done: bool = False
    created_at: datetime = field(default_factory=datetime.now)

    def toggle(self) -> None:
        self.done = not self.done

    # ── Serialisation ──────────────────────────────────────────────────────

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "done": self.done,
            "created_at": self.created_at.strftime(DATETIME_FORMAT),
        }

    @classmethod
    def from_dict(cls, data: dict) -> "SubTask":
        return cls(
            id=data["id"],
            title=data["title"],
            done=data.get("done", False),
            created_at=datetime.strptime(data["created_at"], DATETIME_FORMAT),
        )

    def __str__(self) -> str:
        check = "✓" if self.done else "○"
        return f"  {check} {self.title}"


# ─── Task ─────────────────────────────────────────────────────────────────────

@dataclass
class Task:
    """The primary entity — a single task with full metadata."""

    title: str
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    description: str = ""
    status: str = "todo"
    priority: str = DEFAULT_PRIORITY
    category: str = "General"
    tags: list[str] = field(default_factory=list)
    due_date: Optional[date] = None
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None
    subtasks: list[SubTask] = field(default_factory=list)
    comments: list[Comment] = field(default_factory=list)
    recurrence: Optional[str] = None      # "daily" | "weekly" | "monthly"
    estimated_minutes: Optional[int] = None
    actual_minutes: Optional[int] = None

    # ── Validation ─────────────────────────────────────────────────────────

    def __post_init__(self) -> None:
        self._validate()

    def _validate(self) -> None:
        if not self.title or not self.title.strip():
            raise ValueError("Task title cannot be empty.")
        if len(self.title) > MAX_TITLE_LENGTH:
            raise ValueError(f"Title exceeds {MAX_TITLE_LENGTH} characters.")
        if len(self.description) > MAX_DESCRIPTION_LENGTH:
            raise ValueError(f"Description exceeds {MAX_DESCRIPTION_LENGTH} characters.")
        if self.priority not in PRIORITIES:
            raise ValueError(f"Invalid priority '{self.priority}'. Choose from {PRIORITIES}.")
        if self.status not in STATUSES:
            raise ValueError(f"Invalid status '{self.status}'. Choose from {STATUSES}.")
        if len(self.tags) > MAX_TAGS:
            raise ValueError(f"Too many tags (max {MAX_TAGS}).")

    # ── Computed Properties ────────────────────────────────────────────────

    @property
    def is_overdue(self) -> bool:
        if self.due_date and self.status not in ("done", "cancelled"):
            return date.today() > self.due_date
        return False

    @property
    def is_done(self) -> bool:
        return self.status == "done"

    @property
    def subtask_progress(self) -> tuple[int, int]:
        """Returns (completed, total) subtask counts."""
        total = len(self.subtasks)
        done = sum(1 for s in self.subtasks if s.done)
        return done, total

    @property
    def completion_percentage(self) -> float:
        done, total = self.subtask_progress
        return (done / total * 100) if total else 0.0

    @property
    def days_until_due(self) -> Optional[int]:
        if self.due_date:
            return (self.due_date - date.today()).days
        return None

    # ── Mutations ──────────────────────────────────────────────────────────

    def update(self, **kwargs) -> None:
        """Update fields and refresh updated_at timestamp."""
        for key, value in kwargs.items():
            if hasattr(self, key):
                setattr(self, key, value)
            else:
                raise AttributeError(f"Task has no attribute '{key}'.")
        self.updated_at = datetime.now()
        self._validate()

    def mark_done(self) -> None:
        self.status = "done"
        self.completed_at = datetime.now()
        self.updated_at = datetime.now()

    def add_subtask(self, title: str) -> SubTask:
        st = SubTask(title=title)
        self.subtasks.append(st)
        self.updated_at = datetime.now()
        return st

    def add_comment(self, text: str, author: str = "user") -> Comment:
        c = Comment(text=text, author=author)
        self.comments.append(c)
        self.updated_at = datetime.now()
        return c

    def add_tag(self, tag: str) -> None:
        tag = tag.strip().lower()
        if tag and tag not in self.tags:
            if len(self.tags) >= MAX_TAGS:
                raise ValueError(f"Cannot add more than {MAX_TAGS} tags.")
            self.tags.append(tag)
            self.updated_at = datetime.now()

    def remove_tag(self, tag: str) -> None:
        tag = tag.strip().lower()
        if tag in self.tags:
            self.tags.remove(tag)
            self.updated_at = datetime.now()

    # ── Serialisation ──────────────────────────────────────────────────────

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "status": self.status,
            "priority": self.priority,
            "category": self.category,
            "tags": self.tags,
            "due_date": self.due_date.strftime(DATE_FORMAT) if self.due_date else None,
            "created_at": self.created_at.strftime(DATETIME_FORMAT),
            "updated_at": self.updated_at.strftime(DATETIME_FORMAT),
            "completed_at": self.completed_at.strftime(DATETIME_FORMAT) if self.completed_at else None,
            "subtasks": [s.to_dict() for s in self.subtasks],
            "comments": [c.to_dict() for c in self.comments],
            "recurrence": self.recurrence,
            "estimated_minutes": self.estimated_minutes,
            "actual_minutes": self.actual_minutes,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Task":
        task = cls.__new__(cls)
        task.id = data["id"]
        task.title = data["title"]
        task.description = data.get("description", "")
        task.status = data.get("status", "todo")
        task.priority = data.get("priority", DEFAULT_PRIORITY)
        task.category = data.get("category", "General")
        task.tags = data.get("tags", [])
        task.due_date = (
            datetime.strptime(data["due_date"], DATE_FORMAT).date()
            if data.get("due_date")
            else None
        )
        task.created_at = datetime.strptime(data["created_at"], DATETIME_FORMAT)
        task.updated_at = datetime.strptime(data["updated_at"], DATETIME_FORMAT)
        task.completed_at = (
            datetime.strptime(data["completed_at"], DATETIME_FORMAT)
            if data.get("completed_at")
            else None
        )
        task.subtasks = [SubTask.from_dict(s) for s in data.get("subtasks", [])]
        task.comments = [Comment.from_dict(c) for c in data.get("comments", [])]
        task.recurrence = data.get("recurrence")
        task.estimated_minutes = data.get("estimated_minutes")
        task.actual_minutes = data.get("actual_minutes")
        return task

    def __str__(self) -> str:
        due = f"  due {self.due_date}" if self.due_date else ""
        overdue = " [OVERDUE]" if self.is_overdue else ""
        return (
            f"[{self.priority.upper():<8}] [{self.status:<11}] "
            f"{self.title}{due}{overdue}"
        )

    def __repr__(self) -> str:
        return f"Task(id={self.id!r}, title={self.title!r}, status={self.status!r})"

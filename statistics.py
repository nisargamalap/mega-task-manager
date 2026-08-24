"""
statistics.py — Aggregate analytics and reporting over the task collection.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from typing import Optional

from config import PRIORITIES, STATUSES, PRIORITY_WEIGHTS
from models import Task


# ─── Core Stats Dataclass ─────────────────────────────────────────────────────

class TaskStats:
    """
    Computes and caches a snapshot of task statistics.
    Re-create (or call refresh()) after mutating the task list.
    """

    def __init__(self, tasks: list[Task]) -> None:
        self._tasks = tasks
        self._compute()

    # ── Refresh ───────────────────────────────────────────────────────────────

    def refresh(self, tasks: list[Task]) -> None:
        self._tasks = tasks
        self._compute()

    # ── Core computation ──────────────────────────────────────────────────────

    def _compute(self) -> None:
        tasks = self._tasks
        today = date.today()

        self.total: int = len(tasks)
        self.by_status: Counter[str] = Counter(t.status for t in tasks)
        self.by_priority: Counter[str] = Counter(t.priority for t in tasks)
        self.by_category: Counter[str] = Counter(t.category for t in tasks)
        self.by_tag: Counter[str] = Counter(tag for t in tasks for tag in t.tags)

        # Completion metrics
        self.done_count: int = self.by_status.get("done", 0)
        self.active_count: int = sum(
            self.by_status.get(s, 0) for s in ("todo", "in_progress", "on_hold")
        )
        self.completion_rate: float = (
            self.done_count / self.total * 100 if self.total else 0.0
        )

        # Time-based
        self.overdue: list[Task] = [t for t in tasks if t.is_overdue]
        self.due_today: list[Task] = [
            t for t in tasks if t.due_date == today and t.status not in ("done", "cancelled")
        ]
        self.due_this_week: list[Task] = [
            t for t in tasks
            if t.due_date and today <= t.due_date <= today + timedelta(days=7)
            and t.status not in ("done", "cancelled")
        ]

        # Time tracking
        estimated = [t.estimated_minutes for t in tasks if t.estimated_minutes]
        actual = [t.actual_minutes for t in tasks if t.actual_minutes]
        self.total_estimated_minutes: int = sum(estimated)
        self.total_actual_minutes: int = sum(actual)

        # Productivity: tasks completed per calendar day (last 30 days)
        self.completed_per_day: dict[date, int] = defaultdict(int)
        cutoff = today - timedelta(days=30)
        for t in tasks:
            if t.completed_at and t.completed_at.date() >= cutoff:
                self.completed_per_day[t.completed_at.date()] += 1

        # Average completion time (created → completed)
        durations: list[timedelta] = [
            t.completed_at - t.created_at
            for t in tasks
            if t.completed_at
        ]
        self.avg_completion_time: Optional[timedelta] = (
            sum(durations, timedelta()) / len(durations) if durations else None
        )

        # Streaks
        self.current_streak_days: int = self._calc_streak(today)

    # ── Derived helpers ───────────────────────────────────────────────────────

    def _calc_streak(self, today: date) -> int:
        """Count consecutive days (ending today) with at least one completed task."""
        streak = 0
        day = today
        while True:
            if self.completed_per_day.get(day, 0) > 0:
                streak += 1
                day -= timedelta(days=1)
            else:
                break
        return streak

    def top_tags(self, n: int = 5) -> list[tuple[str, int]]:
        return self.by_tag.most_common(n)

    def top_categories(self, n: int = 5) -> list[tuple[str, int]]:
        return self.by_category.most_common(n)

    # ─── Text Report ──────────────────────────────────────────────────────────

    def summary_text(self) -> str:
        """Return a multi-line plain-text report."""
        avg_td = self.avg_completion_time
        avg_str = (
            f"{int(avg_td.total_seconds() // 3600)}h "
            f"{int((avg_td.total_seconds() % 3600) // 60)}m"
            if avg_td else "N/A"
        )

        lines = [
            "═" * 50,
            "  TASK STATISTICS",
            "═" * 50,
            f"  Total tasks          : {self.total}",
            f"  Completion rate      : {self.completion_rate:.1f}%",
            f"  Active               : {self.active_count}",
            f"  Done                 : {self.done_count}",
            "",
            "  By Status:",
        ]
        for s in STATUSES:
            lines.append(f"    {s:<14}: {self.by_status.get(s, 0)}")

        lines += [
            "",
            "  By Priority:",
        ]
        for p in reversed(PRIORITIES):
            lines.append(f"    {p:<14}: {self.by_priority.get(p, 0)}")

        lines += [
            "",
            f"  Overdue              : {len(self.overdue)}",
            f"  Due today            : {len(self.due_today)}",
            f"  Due this week        : {len(self.due_this_week)}",
            "",
            f"  Avg completion time  : {avg_str}",
            f"  Est. time remaining  : {self.total_estimated_minutes} min",
            f"  Time logged          : {self.total_actual_minutes} min",
            "",
            f"  Current streak       : {self.current_streak_days} day(s)",
            "",
            "  Top Tags:",
        ]
        for tag, count in self.top_tags():
            lines.append(f"    #{tag:<13}: {count}")

        lines += [
            "",
            "  Top Categories:",
        ]
        for cat, count in self.top_categories():
            lines.append(f"    {cat:<15}: {count}")

        lines.append("═" * 50)
        return "\n".join(lines)

    # ─── ASCII Bar Chart ───────────────────────────────────────────────────────

    def ascii_status_chart(self, width: int = 30) -> str:
        """Horizontal bar chart of tasks by status."""
        if self.total == 0:
            return "(no data)"
        lines = ["  Status distribution:"]
        for s in STATUSES:
            count = self.by_status.get(s, 0)
            bar_len = int(width * count / self.total)
            bar = "█" * bar_len
            lines.append(f"  {s:<12} │ {bar:<{width}} {count}")
        return "\n".join(lines)

    def ascii_priority_chart(self, width: int = 30) -> str:
        """Horizontal bar chart of tasks by priority."""
        if self.total == 0:
            return "(no data)"
        lines = ["  Priority distribution:"]
        for p in reversed(PRIORITIES):
            count = self.by_priority.get(p, 0)
            bar_len = int(width * count / self.total) if self.total else 0
            bar = "█" * bar_len
            lines.append(f"  {p:<12} │ {bar:<{width}} {count}")
        return "\n".join(lines)

    def daily_completions_sparkline(self, days: int = 14) -> str:
        """Mini sparkline of completions over the last N days."""
        blocks = " ▁▂▃▄▅▆▇█"
        today = date.today()
        counts = [
            self.completed_per_day.get(today - timedelta(days=i), 0)
            for i in range(days - 1, -1, -1)
        ]
        max_c = max(counts) if counts else 1
        sparkline = "".join(
            blocks[min(int(c / max_c * 8), 8)] for c in counts
        )
        return f"  Last {days} days: {sparkline}"

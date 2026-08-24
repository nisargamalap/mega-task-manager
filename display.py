"""
display.py — Rich terminal rendering helpers for tasks and lists.
"""

from __future__ import annotations

from datetime import date
from typing import Optional

from config import PAGE_SIZE, TABLE_MAX_WIDTH
from models import Task
from utils import truncate, terminal_width, hr, days_label, format_datetime

# ─── ANSI colour palette ──────────────────────────────────────────────────────

class _C:
    RESET  = "\x1b[0m"
    BOLD   = "\x1b[1m"
    DIM    = "\x1b[2m"
    # foregrounds
    RED    = "\x1b[31m"
    GREEN  = "\x1b[32m"
    YELLOW = "\x1b[33m"
    BLUE   = "\x1b[34m"
    MAGENTA= "\x1b[35m"
    CYAN   = "\x1b[36m"
    WHITE  = "\x1b[37m"
    GREY   = "\x1b[90m"
    # background
    BG_RED = "\x1b[41m"


def _priority_color(priority: str) -> str:
    return {
        "critical": _C.BOLD + _C.RED,
        "high":     _C.RED,
        "medium":   _C.YELLOW,
        "low":      _C.GREEN,
    }.get(priority, _C.RESET)


def _status_color(status: str) -> str:
    return {
        "done":        _C.GREEN,
        "in_progress": _C.CYAN,
        "on_hold":     _C.YELLOW,
        "cancelled":   _C.GREY,
        "todo":        _C.WHITE,
    }.get(status, _C.RESET)


# ─── Single-task detail view ──────────────────────────────────────────────────

def render_task_detail(task: Task) -> None:
    """Pretty-print all fields for a single task."""
    w = min(terminal_width(), TABLE_MAX_WIDTH)
    sep = "─" * w

    pc = _priority_color(task.priority)
    sc = _status_color(task.status)
    r = _C.RESET

    print(sep)
    print(f"{_C.BOLD}{task.title}{r}")
    print(f"  ID       : {_C.DIM}{task.id}{r}")
    print(f"  Status   : {sc}{task.status}{r}")
    print(f"  Priority : {pc}{task.priority}{r}")
    print(f"  Category : {task.category}")

    if task.tags:
        tag_str = "  ".join(f"#{t}" for t in task.tags)
        print(f"  Tags     : {_C.CYAN}{tag_str}{r}")

    if task.due_date:
        delta = task.days_until_due
        label = days_label(delta) if delta is not None else ""
        overdue = f"  {_C.RED}[OVERDUE]{r}" if task.is_overdue else ""
        print(f"  Due      : {task.due_date}  ({label}){overdue}")

    if task.estimated_minutes:
        actual = f"  / actual {task.actual_minutes} min" if task.actual_minutes else ""
        print(f"  Time Est : {task.estimated_minutes} min{actual}")

    if task.description:
        print(f"\n  {_C.DIM}Description:{r}")
        for line in task.description.splitlines():
            print(f"    {line}")

    # Subtasks
    if task.subtasks:
        done, total = task.subtask_progress
        pct = int(task.completion_percentage)
        bar = _progress_bar(pct)
        print(f"\n  Subtasks [{done}/{total}]  {bar}")
        for sub in task.subtasks:
            check = f"{_C.GREEN}✓{r}" if sub.done else f"{_C.GREY}○{r}"
            title = f"{_C.DIM}{sub.title}{r}" if sub.done else sub.title
            print(f"    {check}  {title}")

    # Comments
    if task.comments:
        print(f"\n  {_C.DIM}Comments:{r}")
        for c in task.comments:
            ts = format_datetime(c.created_at)
            print(f"    {_C.GREY}[{ts}]{r} {c.author}: {c.text}")

    print(f"\n  Created  : {format_datetime(task.created_at)}")
    print(f"  Updated  : {format_datetime(task.updated_at)}")
    if task.completed_at:
        print(f"  Done at  : {_C.GREEN}{format_datetime(task.completed_at)}{r}")
    print(sep)


# ─── Task list table ──────────────────────────────────────────────────────────

_COL_WIDTHS = {
    "id":       8,
    "priority": 8,
    "status":   11,
    "title":    38,
    "category": 10,
    "due":      10,
}

def render_task_table(tasks: list[Task], title: str = "Tasks") -> None:
    """Tabular list view — one row per task."""
    if not tasks:
        print(f"{_C.GREY}  (no tasks){_C.RESET}")
        return

    w = min(terminal_width(), TABLE_MAX_WIDTH)
    r = _C.RESET

    # Header
    print(hr())
    print(f"{_C.BOLD}  {title}  ({len(tasks)} task(s)){r}")
    print(hr())
    _print_row(
        "ID", "PRIORITY", "STATUS", "TITLE", "CATEGORY", "DUE",
        color=_C.BOLD,
    )
    print("─" * w)

    for task in tasks:
        pc = _priority_color(task.priority)
        sc = _status_color(task.status)
        due_str = ""
        if task.due_date:
            due_str = str(task.due_date)
            if task.is_overdue:
                due_str = f"{_C.RED}{due_str}{r}"

        _print_row(
            task.id[:8],
            f"{pc}{task.priority}{r}",
            f"{sc}{task.status}{r}",
            truncate(task.title, _COL_WIDTHS["title"]),
            truncate(task.category, _COL_WIDTHS["category"]),
            due_str,
        )

    print(hr())


def _print_row(*cells: str, color: str = "") -> None:
    widths = list(_COL_WIDTHS.values())
    parts = []
    for i, cell in enumerate(cells):
        w = widths[i] if i < len(widths) else 20
        # strip ANSI when calculating display width
        visible = _strip_ansi(cell)
        pad = max(0, w - len(visible))
        parts.append(f"{color}{cell}{_C.RESET if color else ''}" + " " * pad)
    print("  " + "  ".join(parts))


def _strip_ansi(text: str) -> str:
    import re
    return re.sub(r"\x1b\[[0-9;]*m", "", text)


# ─── Progress bar ─────────────────────────────────────────────────────────────

def _progress_bar(percent: int, width: int = 20) -> str:
    filled = int(width * percent / 100)
    bar = "█" * filled + "░" * (width - filled)
    return f"[{_C.CYAN}{bar}{_C.RESET}] {percent}%"


# ─── Pager ────────────────────────────────────────────────────────────────────

def paginate(tasks: list[Task], page: int = 1, page_size: int = PAGE_SIZE) -> tuple[list[Task], int, int]:
    """
    Return (page_tasks, current_page, total_pages).
    page is 1-indexed.
    """
    total_pages = max(1, (len(tasks) + page_size - 1) // page_size)
    page = max(1, min(page, total_pages))
    start = (page - 1) * page_size
    return tasks[start: start + page_size], page, total_pages


def render_page_info(page: int, total_pages: int) -> None:
    print(f"{_C.GREY}  Page {page} / {total_pages}  (n=next, p=prev, q=quit){_C.RESET}")


# ─── Summary banner ───────────────────────────────────────────────────────────

def render_summary_banner(
    total: int,
    active: int,
    done: int,
    overdue: int,
    due_today: int,
) -> None:
    r = _C.RESET
    print(hr())
    parts = [
        f"Total {_C.BOLD}{total}{r}",
        f"Active {_C.CYAN}{active}{r}",
        f"Done {_C.GREEN}{done}{r}",
        f"Overdue {_C.RED}{overdue}{r}",
        f"Due today {_C.YELLOW}{due_today}{r}",
    ]
    print("  " + "   │   ".join(parts))
    print(hr())


# ─── Generic message helpers ──────────────────────────────────────────────────

def success(msg: str) -> None:
    print(f"{_C.GREEN}✓  {msg}{_C.RESET}")


def error(msg: str) -> None:
    print(f"{_C.RED}✗  {msg}{_C.RESET}")


def warn(msg: str) -> None:
    print(f"{_C.YELLOW}⚠  {msg}{_C.RESET}")


def info(msg: str) -> None:
    print(f"{_C.CYAN}ℹ  {msg}{_C.RESET}")

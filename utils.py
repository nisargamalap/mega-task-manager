"""
utils.py — General-purpose utility helpers used across the project.
"""

from __future__ import annotations

import re
import shutil
from datetime import date, datetime
from typing import Any, Callable, Iterable, Optional, TypeVar

from config import DATE_FORMAT, DATETIME_FORMAT

T = TypeVar("T")


# ─── String Helpers ───────────────────────────────────────────────────────────

def truncate(text: str, max_len: int = 60, ellipsis: str = "…") -> str:
    """Shorten *text* to *max_len* chars, appending *ellipsis* if cut."""
    if len(text) <= max_len:
        return text
    return text[: max_len - len(ellipsis)] + ellipsis


def slugify(text: str) -> str:
    """Convert a string to a URL-safe slug (lower-case, hyphens)."""
    text = text.lower().strip()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[\s_]+", "-", text)
    return text


def normalize_tag(tag: str) -> str:
    """Strip and lowercase a tag string."""
    return tag.strip().lower()


def plural(count: int, singular: str, plural_form: Optional[str] = None) -> str:
    """Return the correct singular/plural form, e.g. plural(1, 'task')."""
    if count == 1:
        return f"{count} {singular}"
    return f"{count} {plural_form or singular + 's'}"


# ─── Date / Time Helpers ──────────────────────────────────────────────────────

def parse_date(value: str) -> Optional[date]:
    """
    Parse a date string.  Accepts:
      • YYYY-MM-DD
      • today / tomorrow / yesterday
      • +N  (days from today)
    Returns None if parsing fails.
    """
    value = value.strip().lower()
    today = date.today()

    if value in ("today", "now"):
        return today
    if value == "tomorrow":
        from datetime import timedelta
        return today + timedelta(days=1)
    if value == "yesterday":
        from datetime import timedelta
        return today - timedelta(days=-1)
    if re.match(r"^\+\d+$", value):
        from datetime import timedelta
        return today + timedelta(days=int(value[1:]))

    for fmt in (DATE_FORMAT, "%d/%m/%Y", "%d-%m-%Y", "%m/%d/%Y"):
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            continue
    return None


def format_date(d: Optional[date]) -> str:
    """Human-readable date string, or empty string if None."""
    return d.strftime(DATE_FORMAT) if d else ""


def format_datetime(dt: Optional[datetime]) -> str:
    """Human-readable datetime string, or empty string if None."""
    return dt.strftime(DATETIME_FORMAT) if dt else ""


def days_label(delta: int) -> str:
    """Turn a day-delta into a friendly label."""
    if delta == 0:
        return "today"
    if delta == 1:
        return "tomorrow"
    if delta == -1:
        return "yesterday"
    if delta > 0:
        return f"in {delta} days"
    return f"{abs(delta)} days ago"


# ─── Collection Helpers ───────────────────────────────────────────────────────

def first(iterable: Iterable[T], predicate: Callable[[T], bool]) -> Optional[T]:
    """Return the first element satisfying *predicate*, or None."""
    return next((item for item in iterable if predicate(item)), None)


def chunk(lst: list[T], size: int) -> list[list[T]]:
    """Split *lst* into sub-lists of at most *size* elements."""
    return [lst[i: i + size] for i in range(0, len(lst), size)]


def flatten(nested: list[list[T]]) -> list[T]:
    """Flatten one level of nesting."""
    return [item for sub in nested for item in sub]


def unique(lst: list[T]) -> list[T]:
    """Return a list with duplicates removed, preserving order."""
    seen: set = set()
    out: list[T] = []
    for item in lst:
        key = item if not isinstance(item, dict) else id(item)
        if key not in seen:
            seen.add(key)
            out.append(item)
    return out


# ─── Terminal Helpers ─────────────────────────────────────────────────────────

def terminal_width() -> int:
    """Return the current terminal column width (default 80)."""
    return shutil.get_terminal_size(fallback=(80, 24)).columns


def hr(char: str = "─") -> str:
    """Return a horizontal rule the width of the terminal."""
    return char * terminal_width()


def confirm(prompt: str, default: bool = False) -> bool:
    """
    Prompt the user for a yes/no answer.
    Returns True for 'y'/'yes', False otherwise.
    """
    hint = "[Y/n]" if default else "[y/N]"
    answer = input(f"{prompt} {hint} ").strip().lower()
    if not answer:
        return default
    return answer in ("y", "yes")


# ─── Validation Helpers ───────────────────────────────────────────────────────

def is_valid_priority(value: str) -> bool:
    from config import PRIORITIES
    return value in PRIORITIES


def is_valid_status(value: str) -> bool:
    from config import STATUSES
    return value in STATUSES


def coerce_int(value: Any, default: int = 0) -> int:
    """Safely cast *value* to int, returning *default* on failure."""
    try:
        return int(value)
    except (TypeError, ValueError):
        return default

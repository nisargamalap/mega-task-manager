"""
config.py — Application-wide configuration and constants.
"""

import os
from pathlib import Path

# ─── Paths ────────────────────────────────────────────────────────────────────
BASE_DIR: Path = Path(__file__).parent
DATA_DIR: Path = BASE_DIR / "data"
LOG_DIR: Path = BASE_DIR / "logs"
STORAGE_FILE: Path = DATA_DIR / "tasks.json"
LOG_FILE: Path = LOG_DIR / "task_manager.log"

# ─── App Info ─────────────────────────────────────────────────────────────────
APP_NAME: str = "Mega Task Manager"
APP_VERSION: str = "1.0.0"
APP_AUTHOR: str = "Your Name"

# ─── Task Settings ────────────────────────────────────────────────────────────
MAX_TITLE_LENGTH: int = 120
MAX_DESCRIPTION_LENGTH: int = 1000
MAX_TAGS: int = 10
DEFAULT_PRIORITY: str = "medium"

# ─── Priority Levels ──────────────────────────────────────────────────────────
PRIORITIES: list[str] = ["low", "medium", "high", "critical"]
PRIORITY_WEIGHTS: dict[str, int] = {
    "low": 1,
    "medium": 2,
    "high": 3,
    "critical": 4,
}

# ─── Task Statuses ────────────────────────────────────────────────────────────
STATUSES: list[str] = ["todo", "in_progress", "on_hold", "done", "cancelled"]
ACTIVE_STATUSES: list[str] = ["todo", "in_progress", "on_hold"]
TERMINAL_STATUSES: list[str] = ["done", "cancelled"]

# ─── Categories ───────────────────────────────────────────────────────────────
DEFAULT_CATEGORIES: list[str] = [
    "General",
    "Work",
    "Personal",
    "Health",
    "Finance",
    "Learning",
    "Project",
]

# ─── Display ──────────────────────────────────────────────────────────────────
DATE_FORMAT: str = "%Y-%m-%d"
DATETIME_FORMAT: str = "%Y-%m-%d %H:%M:%S"
TABLE_MAX_WIDTH: int = 120

# ─── Storage ──────────────────────────────────────────────────────────────────
BACKUP_COUNT: int = 5          # how many rolling backups to keep
AUTO_SAVE: bool = True

# ─── Logging ──────────────────────────────────────────────────────────────────
LOG_LEVEL: str = os.getenv("MTM_LOG_LEVEL", "INFO")
LOG_MAX_BYTES: int = 5 * 1024 * 1024   # 5 MB
LOG_BACKUP_COUNT: int = 3

# ─── CLI ──────────────────────────────────────────────────────────────────────
CLI_PROMPT: str = "mtm> "
PAGE_SIZE: int = 20            # tasks per page in list views

"""
logger.py — Centralised logging setup for the application.
"""

import logging
import logging.handlers
from pathlib import Path

from config import LOG_DIR, LOG_FILE, LOG_LEVEL, LOG_MAX_BYTES, LOG_BACKUP_COUNT, APP_NAME

# ─── Ensure log directory exists ──────────────────────────────────────────────
LOG_DIR.mkdir(parents=True, exist_ok=True)

# ─── Custom Formatter ─────────────────────────────────────────────────────────

class _ColorFormatter(logging.Formatter):
    """ANSI-coloured output for the console handler."""

    _GREY = "\x1b[38;5;245m"
    _CYAN = "\x1b[36m"
    _YELLOW = "\x1b[33m"
    _RED = "\x1b[31m"
    _BOLD_RED = "\x1b[1;31m"
    _RESET = "\x1b[0m"

    LEVEL_COLORS = {
        logging.DEBUG: _GREY,
        logging.INFO: _CYAN,
        logging.WARNING: _YELLOW,
        logging.ERROR: _RED,
        logging.CRITICAL: _BOLD_RED,
    }

    _FMT = "%(asctime)s │ %(levelname)-8s │ %(name)s │ %(message)s"
    _DATE_FMT = "%H:%M:%S"

    def format(self, record: logging.LogRecord) -> str:
        color = self.LEVEL_COLORS.get(record.levelno, self._RESET)
        formatter = logging.Formatter(
            f"{color}{self._FMT}{self._RESET}", datefmt=self._DATE_FMT
        )
        return formatter.format(record)


# ─── Factory ──────────────────────────────────────────────────────────────────

def get_logger(name: str = APP_NAME) -> logging.Logger:
    """
    Return a logger with:
      • rotating file handler  → logs/task_manager.log
      • coloured stream handler → stdout
    """
    logger = logging.getLogger(name)

    # Guard against duplicate handlers when called multiple times
    if logger.handlers:
        return logger

    logger.setLevel(getattr(logging, LOG_LEVEL.upper(), logging.INFO))

    # ── File handler (rotating) ────────────────────────────────────────────
    file_handler = logging.handlers.RotatingFileHandler(
        LOG_FILE,
        maxBytes=LOG_MAX_BYTES,
        backupCount=LOG_BACKUP_COUNT,
        encoding="utf-8",
    )
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(
        logging.Formatter(
            "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
    )

    # ── Console handler (coloured) ─────────────────────────────────────────
    console_handler = logging.StreamHandler()
    console_handler.setLevel(getattr(logging, LOG_LEVEL.upper(), logging.INFO))
    console_handler.setFormatter(_ColorFormatter())

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    logger.propagate = False

    return logger


# ─── Module-level default logger ──────────────────────────────────────────────
log = get_logger()

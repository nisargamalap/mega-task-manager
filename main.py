"""
main.py — Application entry point.

Usage:
    python main.py            # launch the interactive CLI
    python main.py --demo     # run the self-contained demo
    python main.py --help     # print usage
"""

from __future__ import annotations

import sys
import io
from pathlib import Path

# Ensure stdout/stderr use UTF-8 on Windows (avoids cp1252 UnicodeEncodeError
# when printing box-drawing characters and ANSI escape sequences).
if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
if sys.stderr.encoding and sys.stderr.encoding.lower() != "utf-8":
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

from config import APP_NAME, APP_VERSION, STORAGE_FILE


def _print_usage() -> None:
    print(f"""
{APP_NAME} v{APP_VERSION}

Usage:
  python main.py              Start the interactive CLI
  python main.py --demo       Run the feature demonstration
  python main.py --stats      Print statistics and exit
  python main.py --help       Show this help message

Storage:
  Tasks are saved to: {STORAGE_FILE}
""")


def main() -> int:
    args = sys.argv[1:]

    if "--help" in args or "-h" in args:
        _print_usage()
        return 0

    if "--demo" in args:
        from demo import run_demo
        run_demo()
        return 0

    if "--stats" in args:
        from application import Application
        from statistics import TaskStats
        with Application() as app:
            s = app.get_stats()
            print(s.summary_text())
            print(s.ascii_status_chart())
            print()
            print(s.ascii_priority_chart())
            print()
            print(s.daily_completions_sparkline())
        return 0

    # Default: interactive CLI
    from cli import start_cli
    start_cli()
    return 0


if __name__ == "__main__":
    sys.exit(main())

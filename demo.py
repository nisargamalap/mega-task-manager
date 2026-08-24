"""
demo.py — Self-contained demonstration script.

Run:
    python demo.py

This creates a temporary in-memory task store (no files written to disk),
populates it with sample tasks, exercises every major feature, and prints
human-readable output — so you can quickly verify the whole system works.
"""

from __future__ import annotations

import sys
from datetime import date, timedelta
from pathlib import Path

# ── Use an in-memory/temp storage so demo never pollutes real data ─────────────
import tempfile, os
_TEMP_DIR = Path(tempfile.mkdtemp(prefix="mtm_demo_"))
os.environ.setdefault("MTM_LOG_LEVEL", "WARNING")   # quiet logs during demo

# Patch config paths before importing project modules
import config
config.DATA_DIR = _TEMP_DIR
config.LOG_DIR  = _TEMP_DIR
config.STORAGE_FILE = _TEMP_DIR / "tasks.json"
config.LOG_FILE     = _TEMP_DIR / "demo.log"

# Now import the rest
from application import Application
from display import (
    render_task_table,
    render_task_detail,
    render_summary_banner,
    success, info, hr,
)
from statistics import TaskStats


# ─── Helpers ──────────────────────────────────────────────────────────────────

def section(title: str) -> None:
    print(f"\n{'═' * 60}")
    print(f"  {title}")
    print(f"{'═' * 60}")


# ─── Demo ─────────────────────────────────────────────────────────────────────

def run_demo() -> None:
    today   = date.today()
    app     = Application(storage_path=config.STORAGE_FILE)

    # ── 1. Add tasks ──────────────────────────────────────────────────────────
    section("1 · Creating Tasks")

    t1 = app.add(
        title="Design the new landing page",
        description="Create wireframes and high-fidelity mockups for the 2025 rebrand.",
        priority="high",
        category="Work",
        tags=["design", "marketing"],
        due_date=today + timedelta(days=3),
        estimated_minutes=120,
    )
    print(f"  ✚  {t1.title}")

    t2 = app.add(
        title="Write unit tests for auth module",
        priority="medium",
        category="Work",
        tags=["testing", "backend"],
        due_date=today + timedelta(days=7),
        estimated_minutes=90,
    )
    print(f"  ✚  {t2.title}")

    t3 = app.add(
        title="Weekly grocery shopping",
        priority="low",
        category="Personal",
        tags=["errands"],
        due_date=today,
    )
    print(f"  ✚  {t3.title}")

    t4 = app.add(
        title="Fix critical production bug #4421",
        priority="critical",
        category="Work",
        tags=["bug", "backend"],
        due_date=today - timedelta(days=1),   # already overdue
    )
    print(f"  ✚  {t4.title}  ← overdue")

    t5 = app.add(
        title="Read 'Designing Data-Intensive Applications'",
        priority="medium",
        category="Learning",
        tags=["reading", "distributed-systems"],
        estimated_minutes=600,
    )
    print(f"  ✚  {t5.title}")

    t6 = app.add(
        title="Set up CI/CD pipeline for mobile app",
        priority="high",
        category="Work",
        tags=["devops", "automation"],
        due_date=today + timedelta(days=5),
        estimated_minutes=240,
    )
    print(f"  ✚  {t6.title}")

    t7 = app.add(
        title="Refactor database connection pooling",
        priority="medium",
        category="Work",
        tags=["backend", "performance"],
        due_date=today + timedelta(days=10),
        estimated_minutes=150,
    )
    print(f"  ✚  {t7.title}")

    t8 = app.add(
        title="Prepare Q3 performance review slides",
        priority="high",
        category="Work",
        tags=["presentation", "management"],
        due_date=today + timedelta(days=2),
        estimated_minutes=90,
    )
    print(f"  ✚  {t8.title}")

    t9 = app.add(
        title="Book dentist appointment",
        priority="low",
        category="Personal",
        tags=["health", "errands"],
        due_date=today + timedelta(days=14),
    )
    print(f"  ✚  {t9.title}")

    t10 = app.add(
        title="Complete Kubernetes certification course",
        priority="medium",
        category="Learning",
        tags=["cloud", "devops", "certification"],
        estimated_minutes=1200,
    )
    print(f"  ✚  {t10.title}")

    # ── 2. Subtasks ───────────────────────────────────────────────────────────
    section("2 · Subtasks")

    app.manager.add_subtask(t1.id, "Research competitor designs")
    app.manager.add_subtask(t1.id, "Create wireframes in Figma")
    app.manager.add_subtask(t1.id, "Get stakeholder sign-off")
    # toggle first subtask done
    app.manager.toggle_subtask(t1.id, t1.subtasks[0].id)
    done, total = t1.subtask_progress
    print(f"  Subtasks for '{t1.title}': {done}/{total} done")

    # ── 3. Comments ───────────────────────────────────────────────────────────
    section("3 · Comments")

    app.manager.add_comment(t4.id, "Root cause identified: race condition in token refresh.")
    app.manager.add_comment(t4.id, "Fix deployed to staging — awaiting QA sign-off.")
    print(f"  Added {len(t4.comments)} comment(s) to '{t4.title}'")

    # ── 4. Marking tasks ──────────────────────────────────────────────────────
    section("4 · Status Changes")

    app.mark_status(t3.id, "in_progress")
    print(f"  '{t3.title}' → in_progress")
    app.mark_done(t3.id)
    print(f"  '{t3.title}' → done")

    app.mark_status(t4.id, "in_progress")
    print(f"  '{t4.title}' → in_progress")

    # ── 5. Editing a task ─────────────────────────────────────────────────────
    section("5 · Editing")

    app.update(
        t2.id,
        title="Write unit & integration tests for auth module",
        estimated_minutes=180,
    )
    print(f"  Updated title: {t2.title}")
    print(f"  Updated estimate: {t2.estimated_minutes} min")

    # ── 6. Search ─────────────────────────────────────────────────────────────
    section("6 · Search")

    results = app.search("backend")
    print(f"  Search 'backend' → {len(results)} result(s):")
    for r in results:
        print(f"    • {r.title}")

    # ── 7. Filters & Sorts ────────────────────────────────────────────────────
    section("7 · Filters")

    overdue = app.overdue_tasks()
    print(f"  Overdue tasks : {len(overdue)}")

    today_tasks = app.due_today()
    print(f"  Due today     : {len(today_tasks)}")

    active = app.active_tasks()
    sorted_active = app.sort(active, by="priority")
    print(f"  Active (sorted by priority):")
    for t in sorted_active:
        print(f"    [{t.priority:<8}] {t.title}")

    # ── 8. Task list table ────────────────────────────────────────────────────
    section("8 · Task Table")

    render_task_table(app.sort(app.all_tasks(), by="priority"), title="All Tasks")

    # ── 9. Task detail view ───────────────────────────────────────────────────
    section("9 · Task Detail")

    render_task_detail(app.get(t1.id))

    # ── 10. Statistics ────────────────────────────────────────────────────────
    section("10 · Statistics")

    stats = app.get_stats()
    print(stats.summary_text())
    print(stats.ascii_status_chart())
    print()
    print(stats.ascii_priority_chart())
    print()
    print(stats.daily_completions_sparkline())

    # ── 11. Backup / Export ───────────────────────────────────────────────────
    section("11 · Backup & Export")

    backup_path = app.backup(label="demo")
    print(f"  Backup written to: {backup_path}")

    export_path = _TEMP_DIR / "tasks_export.json"
    app.export_json(export_path)
    print(f"  Exported JSON  to: {export_path}")

    # ── 12. Summary banner ────────────────────────────────────────────────────
    section("12 · Summary Banner")

    s = app.get_stats()
    render_summary_banner(
        total=s.total,
        active=s.active_count,
        done=s.done_count,
        overdue=len(s.overdue),
        due_today=len(s.due_today),
    )

    # ── Cleanup ───────────────────────────────────────────────────────────────
    app.save()
    print("\n\x1b[1;32m  ✓  Demo complete — all systems nominal!\x1b[0m")
    print(f"  Temp files written to: {_TEMP_DIR}\n")


# ─── Entry point ──────────────────────────────────────────────────────────────

if __name__ == "__main__":
    run_demo()

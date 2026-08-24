"""
cli.py — Interactive command-line interface for Mega Task Manager.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Optional

from application import Application
from config import APP_NAME, APP_VERSION, CLI_PROMPT, PRIORITIES, STATUSES, PAGE_SIZE
from display import (
    render_task_table,
    render_task_detail,
    render_summary_banner,
    render_page_info,
    paginate,
    success,
    error,
    warn,
    info,
    hr,
)
from manager import TaskNotFoundError
from utils import parse_date, confirm, coerce_int


# ─── Helpers ──────────────────────────────────────────────────────────────────

def _input(prompt: str) -> str:
    try:
        return input(prompt).strip()
    except (EOFError, KeyboardInterrupt):
        return ""


def _require(value: str, field: str) -> str:
    if not value:
        raise ValueError(f"{field} cannot be empty.")
    return value


# ─── Command handlers ─────────────────────────────────────────────────────────

class CLI:
    """REPL-style CLI backed by the Application façade."""

    COMMANDS: dict[str, str] = {
        "add":      "Add a new task",
        "list":     "List tasks  [filter: all|active|done|overdue|today]",
        "view":     "View full task details  <id>",
        "edit":     "Edit a task  <id>",
        "done":     "Mark task as done  <id>",
        "status":   "Change task status  <id> <status>",
        "delete":   "Delete a task  <id>",
        "search":   "Search tasks  <query>",
        "subtask":  "Add a subtask  <task-id> <title>",
        "comment":  "Add a comment  <task-id> <text>",
        "stats":    "Show statistics",
        "export":   "Export tasks to a JSON file  <path>",
        "import":   "Import tasks from a JSON file  <path>",
        "backup":   "Create a manual backup",
        "purge":    "Delete all completed/cancelled tasks",
        "help":     "Show this help",
        "quit":     "Exit the application",
    }

    def __init__(self, app: Application) -> None:
        self.app = app
        self._running = True

    # ─── REPL ─────────────────────────────────────────────────────────────────

    def run(self) -> None:
        _print_banner()
        self._show_summary()

        while self._running:
            try:
                raw = _input(f"\n{CLI_PROMPT}")
            except KeyboardInterrupt:
                print()
                continue

            if not raw:
                continue

            parts = raw.split(maxsplit=1)
            cmd = parts[0].lower()
            args = parts[1] if len(parts) > 1 else ""

            handler = getattr(self, f"_cmd_{cmd}", None)
            if handler:
                try:
                    handler(args)
                except TaskNotFoundError as e:
                    error(str(e))
                except ValueError as e:
                    error(str(e))
                except Exception as e:
                    error(f"Unexpected error: {e}")
            else:
                warn(f"Unknown command '{cmd}'. Type 'help' for a list.")

    # ─── Summary ──────────────────────────────────────────────────────────────

    def _show_summary(self) -> None:
        s = self.app.get_stats()
        render_summary_banner(
            total=s.total,
            active=s.active_count,
            done=s.done_count,
            overdue=len(s.overdue),
            due_today=len(s.due_today),
        )

    # ─── Commands ─────────────────────────────────────────────────────────────

    def _cmd_help(self, _args: str) -> None:
        print(hr())
        print(f"  {APP_NAME} {APP_VERSION}  —  Available Commands")
        print(hr())
        for cmd, desc in self.COMMANDS.items():
            print(f"  {cmd:<10}  {desc}")
        print(hr())

    def _cmd_quit(self, _args: str) -> None:
        self.app.save()
        success("Tasks saved. Goodbye!")
        self._running = False

    # ── list ──────────────────────────────────────────────────────────────────

    def _cmd_list(self, args: str) -> None:
        filter_key = args.strip().lower() or "all"
        sort_by = "priority"

        tasks = {
            "all":     self.app.all_tasks,
            "active":  self.app.active_tasks,
            "done":    self.app.completed_tasks,
            "overdue": self.app.overdue_tasks,
            "today":   self.app.due_today,
        }.get(filter_key, self.app.all_tasks)()

        tasks = self.app.sort(tasks, by=sort_by)
        title = f"{filter_key.capitalize()} Tasks"

        # Paged output
        page = 1
        while True:
            page_tasks, page, total_pages = paginate(tasks, page)
            render_task_table(page_tasks, title=title)
            if total_pages > 1:
                render_page_info(page, total_pages)
                nav = _input("  Navigation (n/p/q): ").lower()
                if nav == "n" and page < total_pages:
                    page += 1
                elif nav == "p" and page > 1:
                    page -= 1
                else:
                    break
            else:
                break

    # ── add ───────────────────────────────────────────────────────────────────

    def _cmd_add(self, _args: str) -> None:
        print(hr())
        print("  New Task")
        print(hr())

        title = _require(_input("  Title       : "), "Title")
        desc  = _input("  Description : ")

        print(f"  Priority    : {' | '.join(PRIORITIES)}")
        priority = _input("  Priority    : ").lower() or "medium"
        if priority not in PRIORITIES:
            warn(f"Invalid priority; defaulting to 'medium'.")
            priority = "medium"

        category = _input("  Category    : ") or "General"
        tags_raw = _input("  Tags (csv)  : ")
        tags = [t.strip() for t in tags_raw.split(",") if t.strip()] if tags_raw else []

        due_raw = _input("  Due date    : ")
        due_date = parse_date(due_raw) if due_raw else None
        if due_raw and due_date is None:
            warn("Could not parse due date; it will not be set.")

        est_raw = _input("  Est. mins   : ")
        estimated = coerce_int(est_raw) or None

        task = self.app.add(
            title=title,
            description=desc,
            priority=priority,
            category=category,
            tags=tags,
            due_date=due_date,
            estimated_minutes=estimated,
        )
        success(f"Task created (id: {task.id[:8]})")

    # ── view ──────────────────────────────────────────────────────────────────

    def _cmd_view(self, args: str) -> None:
        task_id = _require(args.strip(), "Task ID")
        task = self.app.get(task_id)
        render_task_detail(task)

    # ── edit ──────────────────────────────────────────────────────────────────

    def _cmd_edit(self, args: str) -> None:
        task_id = _require(args.strip(), "Task ID")
        task = self.app.get(task_id)

        print(hr())
        print(f"  Editing task: {task.title}  (leave blank to keep current)")
        print(hr())

        updates: dict = {}

        new_title = _input(f"  Title [{task.title}]: ")
        if new_title:
            updates["title"] = new_title

        new_desc = _input(f"  Description [{task.description[:40]}...]: ")
        if new_desc:
            updates["description"] = new_desc

        new_priority = _input(f"  Priority [{task.priority}]: ").lower()
        if new_priority and new_priority in PRIORITIES:
            updates["priority"] = new_priority

        new_status = _input(f"  Status [{task.status}]: ").lower()
        if new_status and new_status in STATUSES:
            updates["status"] = new_status

        new_category = _input(f"  Category [{task.category}]: ")
        if new_category:
            updates["category"] = new_category

        new_due = _input(f"  Due date [{task.due_date}]: ")
        if new_due:
            parsed = parse_date(new_due)
            if parsed:
                updates["due_date"] = parsed
            else:
                warn("Could not parse due date; keeping original.")

        if updates:
            self.app.update(task_id, **updates)
            success("Task updated.")
        else:
            info("No changes made.")

    # ── done ──────────────────────────────────────────────────────────────────

    def _cmd_done(self, args: str) -> None:
        task_id = _require(args.strip(), "Task ID")
        task = self.app.mark_done(task_id)
        success(f"Marked '{task.title}' as done.")

    # ── status ────────────────────────────────────────────────────────────────

    def _cmd_status(self, args: str) -> None:
        parts = args.strip().split(maxsplit=1)
        if len(parts) < 2:
            error("Usage: status <task-id> <status>")
            return
        task_id, new_status = parts
        if new_status not in STATUSES:
            error(f"Invalid status. Choose from: {', '.join(STATUSES)}")
            return
        task = self.app.mark_status(task_id, new_status)
        success(f"Status of '{task.title}' set to '{new_status}'.")

    # ── delete ────────────────────────────────────────────────────────────────

    def _cmd_delete(self, args: str) -> None:
        task_id = _require(args.strip(), "Task ID")
        task = self.app.get(task_id)
        if confirm(f"Delete '{task.title}'?", default=False):
            self.app.delete(task_id)
            success("Task deleted.")
        else:
            info("Aborted.")

    # ── search ────────────────────────────────────────────────────────────────

    def _cmd_search(self, args: str) -> None:
        query = _require(args.strip(), "Search query")
        results = self.app.search(query)
        render_task_table(results, title=f"Search: '{query}'")

    # ── subtask ───────────────────────────────────────────────────────────────

    def _cmd_subtask(self, args: str) -> None:
        parts = args.strip().split(maxsplit=1)
        if len(parts) < 2:
            error("Usage: subtask <task-id> <subtask title>")
            return
        task_id, subtask_title = parts
        sub = self.app.manager.add_subtask(task_id, subtask_title)
        success(f"Subtask added (id: {sub.id[:8]})")

    # ── comment ───────────────────────────────────────────────────────────────

    def _cmd_comment(self, args: str) -> None:
        parts = args.strip().split(maxsplit=1)
        if len(parts) < 2:
            error("Usage: comment <task-id> <comment text>")
            return
        task_id, text = parts
        self.app.manager.add_comment(task_id, text)
        success("Comment added.")

    # ── stats ─────────────────────────────────────────────────────────────────

    def _cmd_stats(self, _args: str) -> None:
        s = self.app.get_stats()
        print(s.summary_text())
        print(s.ascii_status_chart())
        print()
        print(s.ascii_priority_chart())
        print()
        print(s.daily_completions_sparkline())

    # ── export ────────────────────────────────────────────────────────────────

    def _cmd_export(self, args: str) -> None:
        dest = _require(args.strip(), "Destination path")
        self.app.export_json(Path(dest))
        success(f"Exported to {dest}")

    # ── import ────────────────────────────────────────────────────────────────

    def _cmd_import(self, args: str) -> None:
        src = _require(args.strip(), "Source path")
        merge = confirm("Merge with existing tasks?", default=True)
        tasks = self.app.import_json(Path(src), merge=merge)
        success(f"Imported {len(tasks)} task(s).")

    # ── backup ────────────────────────────────────────────────────────────────

    def _cmd_backup(self, _args: str) -> None:
        path = self.app.backup()
        success(f"Backup saved to {path}")

    # ── purge ─────────────────────────────────────────────────────────────────

    def _cmd_purge(self, _args: str) -> None:
        if confirm("Delete ALL completed/cancelled tasks?", default=False):
            removed = self.app.purge_completed()
            success(f"Purged {removed} task(s).")
        else:
            info("Aborted.")


# ─── Banner ───────────────────────────────────────────────────────────────────

def _print_banner() -> None:
    print(f"""
\x1b[1;36m
  ███╗   ███╗████████╗███╗   ███╗
  ████╗ ████║╚══██╔══╝████╗ ████║
  ██╔████╔██║   ██║   ██╔████╔██║
  ██║╚██╔╝██║   ██║   ██║╚██╔╝██║
  ██║ ╚═╝ ██║   ██║   ██║ ╚═╝ ██║
  ╚═╝     ╚═╝   ╚═╝   ╚═╝     ╚═╝
\x1b[0m  {APP_NAME}  v{APP_VERSION}
  Type 'help' for available commands.
""")


# ─── Entry point ──────────────────────────────────────────────────────────────

def start_cli(storage_path: Optional[Path] = None) -> None:
    with Application(storage_path=storage_path) as app:
        cli = CLI(app)
        cli.run()


if __name__ == "__main__":
    start_cli()

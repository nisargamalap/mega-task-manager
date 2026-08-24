# 🗂️ Mega Task Manager

A feature-rich, terminal-based task manager written in Python — with a full interactive CLI, subtasks, comments, tags, categories, recurring tasks, statistics, and persistent JSON storage.

---

## ✨ Features

- **Interactive CLI** — menu-driven shell with a `mtm>` prompt
- **Task Management** — create, update, delete, and search tasks
- **Priorities** — `low` · `medium` · `high` · `critical`
- **Statuses** — `todo` · `in_progress` · `on_hold` · `done` · `cancelled`
- **Categories** — General, Work, Personal, Health, Finance, Learning, Project
- **Tags** — up to 10 custom tags per task
- **Subtasks** — nested checklist items with toggle support
- **Comments** — timestamped notes attached to any task
- **Due Dates** — overdue detection and days-until-due tracking
- **Recurring Tasks** — daily / weekly / monthly recurrence
- **Time Tracking** — estimated vs. actual minutes per task
- **Statistics** — ASCII bar charts, sparklines, and summary reports
- **Persistent Storage** — tasks auto-saved to JSON with rolling backups
- **Logging** — rotating file logger (configurable via `MTM_LOG_LEVEL`)

---

## 📁 Project Structure

```
mega_task_manager/
├── main.py          # Entry point & CLI dispatcher
├── application.py   # Application context manager
├── cli.py           # Interactive CLI shell
├── manager.py       # Core task CRUD & business logic
├── models.py        # Task, SubTask, Comment dataclasses
├── storage.py       # JSON persistence & backup
├── display.py       # Table & card rendering
├── statistics.py    # Stats aggregation & ASCII charts
├── logger.py        # Rotating file logger setup
├── config.py        # App-wide constants & configuration
├── utils.py         # Shared helpers
└── demo.py          # Self-contained feature demonstration
```

---

## 🚀 Getting Started

### Requirements

- Python **3.10+**
- No external dependencies — standard library only

### Run

```bash
# Interactive CLI
python main.py

# Feature demonstration (no input required)
python main.py --demo

# Print statistics and exit
python main.py --stats

# Help
python main.py --help
```

---

## 🖥️ CLI Commands

Once inside the `mtm>` shell:

| Command | Description |
|---------|-------------|
| `add` | Create a new task |
| `list` | List all tasks (paginated) |
| `view <id>` | View full task details |
| `edit <id>` | Edit an existing task |
| `done <id>` | Mark a task as done |
| `delete <id>` | Delete a task |
| `search <query>` | Search tasks by keyword |
| `filter` | Filter by status / priority / category / tag |
| `stats` | Show statistics dashboard |
| `help` | Show available commands |
| `quit` / `exit` | Exit the application |

---

## ⚙️ Configuration

All settings live in [`config.py`](config.py):

| Setting | Default | Description |
|---------|---------|-------------|
| `STORAGE_FILE` | `data/tasks.json` | JSON persistence file |
| `BACKUP_COUNT` | `5` | Number of rolling backups |
| `PAGE_SIZE` | `20` | Tasks per page in list view |
| `MAX_TAGS` | `10` | Max tags per task |
| `LOG_LEVEL` | `INFO` | Override with `MTM_LOG_LEVEL` env var |

---

## 📊 Statistics

Run `python main.py --stats` or use the `stats` command in the CLI to see:

- Total / active / completed / overdue task counts
- ASCII status bar chart
- ASCII priority distribution chart
- Daily completions sparkline

---

## 🗃️ Data & Backups

Tasks are stored in `data/tasks.json`. Up to **5 rolling backups** are kept automatically. Logs are written to `logs/task_manager.log` (max 5 MB, 3 rotations).

---

## 📄 License

MIT — feel free to use, modify, and distribute.

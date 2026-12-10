"""SQLite database layer for TaskWise.

Handles schema initialization, input validation, CRUD operations,
and optional loading of sample demonstration tasks.
"""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Callable, Iterator

from ml_model import parse_deadline_str

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "taskwise.db"

CATEGORIES = ["Academic", "Work", "Personal", "Project", "Other"]
DIFFICULTIES = ["Easy", "Medium", "Hard"]
STATUSES = ["Pending", "In Progress", "Completed"]
PRIORITIES = ["High", "Medium", "Low"]


@contextmanager
def get_connection(db_path: Path = DB_PATH) -> Iterator[sqlite3.Connection]:
    """Yield a SQLite connection with row dictionary access and guaranteed close."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), timeout=10.0)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


def init_db(db_path: Path = DB_PATH) -> None:
    """Initialize the tasks table if it does not already exist."""
    with get_connection(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT '',
                category TEXT NOT NULL,
                deadline TEXT NOT NULL,
                difficulty TEXT NOT NULL,
                estimated_hours REAL NOT NULL,
                predicted_priority TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'Pending',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        conn.commit()


def validate_task_inputs(
    title: str,
    category: str,
    deadline: datetime | str,
    difficulty: str,
    estimated_hours: float,
    status: str = "Pending",
) -> tuple[str, str, datetime, str, float, str]:
    """Validate and normalize task fields, raising ValueError on invalid data."""
    clean_title = (title or "").strip()
    if not clean_title:
        raise ValueError("Task title cannot be empty.")
    if len(clean_title) > 150:
        raise ValueError("Task title must be 150 characters or fewer.")

    if category not in CATEGORIES:
        raise ValueError(f"Invalid category '{category}'. Choose from {CATEGORIES}.")

    if difficulty not in DIFFICULTIES:
        raise ValueError(f"Invalid difficulty '{difficulty}'. Choose from {DIFFICULTIES}.")

    if status not in STATUSES:
        raise ValueError(f"Invalid status '{status}'. Choose from {STATUSES}.")

    try:
        hours = float(estimated_hours)
    except (TypeError, ValueError) as exc:
        raise ValueError("Estimated completion time must be a valid number.") from exc

    if hours <= 0 or hours > 200:
        raise ValueError("Estimated completion time must be between 0.25 and 200 hours.")

    if isinstance(deadline, datetime):
        parsed_deadline = deadline
    elif isinstance(deadline, str):
        parsed_deadline = parse_deadline_str(deadline)
    else:
        raise ValueError("Deadline must be a valid date and time.")

    return clean_title, category, parsed_deadline, difficulty, round(hours, 2), status


def create_task(
    title: str,
    description: str,
    category: str,
    deadline: datetime | str,
    difficulty: str,
    estimated_hours: float,
    predicted_priority: str,
    status: str = "Pending",
    db_path: Path = DB_PATH,
) -> int:
    """Insert a new task into SQLite and return its generated row ID."""
    init_db(db_path)
    clean_title, valid_cat, parsed_deadline, valid_diff, hours, valid_status = (
        validate_task_inputs(
            title=title,
            category=category,
            deadline=deadline,
            difficulty=difficulty,
            estimated_hours=estimated_hours,
            status=status,
        )
    )
    if predicted_priority not in PRIORITIES:
        predicted_priority = "Medium"

    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    deadline_str = parsed_deadline.strftime("%Y-%m-%d %H:%M:%S")
    clean_desc = (description or "").strip()

    with get_connection(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO tasks (
                title, description, category, deadline, difficulty,
                estimated_hours, predicted_priority, status, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                clean_title,
                clean_desc,
                valid_cat,
                deadline_str,
                valid_diff,
                hours,
                predicted_priority,
                valid_status,
                now_str,
                now_str,
            ),
        )
        conn.commit()
        return int(cursor.lastrowid)


def get_all_tasks(db_path: Path = DB_PATH) -> list[dict[str, Any]]:
    """Fetch all tasks ordered by deadline ascending."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM tasks ORDER BY deadline ASC, id DESC"
        ).fetchall()
    return [dict(row) for row in rows]


def get_task_by_id(task_id: int, db_path: Path = DB_PATH) -> dict[str, Any] | None:
    """Fetch a single task by primary key ID."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        row = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
    return dict(row) if row else None


def update_task(
    task_id: int,
    title: str,
    description: str,
    category: str,
    deadline: datetime | str,
    difficulty: str,
    estimated_hours: float,
    predicted_priority: str,
    status: str,
    db_path: Path = DB_PATH,
) -> bool:
    """Update an existing task record. Returns True if a row was updated."""
    init_db(db_path)
    clean_title, valid_cat, parsed_deadline, valid_diff, hours, valid_status = (
        validate_task_inputs(
            title=title,
            category=category,
            deadline=deadline,
            difficulty=difficulty,
            estimated_hours=estimated_hours,
            status=status,
        )
    )
    if predicted_priority not in PRIORITIES:
        predicted_priority = "Medium"

    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    deadline_str = parsed_deadline.strftime("%Y-%m-%d %H:%M:%S")
    clean_desc = (description or "").strip()

    with get_connection(db_path) as conn:
        cursor = conn.execute(
            """
            UPDATE tasks
            SET title = ?, description = ?, category = ?, deadline = ?,
                difficulty = ?, estimated_hours = ?, predicted_priority = ?,
                status = ?, updated_at = ?
            WHERE id = ?
            """,
            (
                clean_title,
                clean_desc,
                valid_cat,
                deadline_str,
                valid_diff,
                hours,
                predicted_priority,
                valid_status,
                now_str,
                task_id,
            ),
        )
        conn.commit()
        return cursor.rowcount > 0


def update_task_status(task_id: int, status: str, db_path: Path = DB_PATH) -> bool:
    """Update only the completion status of a task."""
    if status not in STATUSES:
        raise ValueError(f"Invalid status '{status}'.")
    init_db(db_path)
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            "UPDATE tasks SET status = ?, updated_at = ? WHERE id = ?",
            (status, now_str, task_id),
        )
        conn.commit()
        return cursor.rowcount > 0


def delete_task(task_id: int, db_path: Path = DB_PATH) -> bool:
    """Delete a task permanently by ID."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        cursor = conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        conn.commit()
        return cursor.rowcount > 0


def refresh_all_task_predictions(
    predict_fn: Callable[..., tuple[str, dict[str, float]]],
    db_path: Path = DB_PATH,
) -> int:
    """Re-run ML priority prediction for all non-completed tasks."""
    tasks = get_all_tasks(db_path)
    updated = 0
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with get_connection(db_path) as conn:
        for task in tasks:
            new_priority, _ = predict_fn(
                deadline=task["deadline"],
                difficulty=task["difficulty"],
                estimated_hours=task["estimated_hours"],
                category=task["category"],
                description=task.get("description", ""),
            )
            if new_priority != task["predicted_priority"]:
                conn.execute(
                    "UPDATE tasks SET predicted_priority = ?, updated_at = ? WHERE id = ?",
                    (new_priority, now_str, task["id"]),
                )
                updated += 1
        conn.commit()
    return updated


def get_sample_task_definitions(reference_time: datetime | None = None) -> list[dict[str, Any]]:
    """Return the 4 standard demonstration tasks with dynamic future deadlines."""
    now = (reference_time or datetime.now()).replace(second=0, microsecond=0)

    tomorrow_evening = (now + timedelta(days=1)).replace(hour=18, minute=0)
    in_two_days = (now + timedelta(days=2)).replace(hour=15, minute=0)
    in_three_days = (now + timedelta(days=3)).replace(hour=17, minute=0)
    next_week = (now + timedelta(days=7)).replace(hour=19, minute=0)

    return [
        {
            "title": "Complete AIML Assignment",
            "description": (
                "Implement model training, evaluation metrics, confusion matrix, "
                "and write observations for the Random Forest classifier assignment."
            ),
            "category": "Academic",
            "deadline": tomorrow_evening,
            "difficulty": "Hard",
            "estimated_hours": 4.0,
            "status": "In Progress",
        },
        {
            "title": "Prepare Project Documentation",
            "description": (
                "Draft architecture diagrams, database schema notes, and user guide "
                "for the semester capstone presentation."
            ),
            "category": "Project",
            "deadline": in_three_days,
            "difficulty": "Medium",
            "estimated_hours": 2.0,
            "status": "Pending",
        },
        {
            "title": "Organize Study Materials",
            "description": (
                "Sort lecture PDFs, revision flashcards, and weekly reading notes "
                "into clean subject folders."
            ),
            "category": "Personal",
            "deadline": next_week,
            "difficulty": "Easy",
            "estimated_hours": 1.0,
            "status": "Pending",
        },
        {
            "title": "Prepare for Technical Interview",
            "description": (
                "Practice SQL queries, Python data structures, and system design "
                "case studies ahead of the upcoming technical screening."
            ),
            "category": "Work",
            "deadline": in_two_days,
            "difficulty": "Hard",
            "estimated_hours": 3.0,
            "status": "Pending",
        },
    ]


def load_sample_tasks(
    predict_fn: Callable[..., tuple[str, dict[str, float]]],
    db_path: Path = DB_PATH,
    reference_time: datetime | None = None,
) -> int:
    """Insert sample demonstration tasks that are not already present by title."""
    init_db(db_path)
    existing_titles = {t["title"].strip().lower() for t in get_all_tasks(db_path)}
    samples = get_sample_task_definitions(reference_time=reference_time)
    inserted = 0

    for item in samples:
        if item["title"].strip().lower() in existing_titles:
            continue
        predicted_priority, _ = predict_fn(
            deadline=item["deadline"],
            difficulty=item["difficulty"],
            estimated_hours=item["estimated_hours"],
            category=item["category"],
            description=item["description"],
            reference_time=reference_time,
        )
        create_task(
            title=item["title"],
            description=item["description"],
            category=item["category"],
            deadline=item["deadline"],
            difficulty=item["difficulty"],
            estimated_hours=item["estimated_hours"],
            predicted_priority=predicted_priority,
            status=item["status"],
            db_path=db_path,
        )
        inserted += 1

    return inserted

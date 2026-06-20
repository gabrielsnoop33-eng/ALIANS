"""
=============================================================================
LAYER 3: INTERFACE ADAPTERS — SQLite Repository (Adapter)
=============================================================================

This adapter fulfils the SAME contract (TaskRepository port) but persists
data to a SQLite database file on disk.

Key observations:
    1. The use cases have ZERO knowledge that SQLite exists.
       They call the same save/find_by_id/delete methods either way.

    2. ALL the SQL lives here — isolated to this file.
       If you later switch to PostgreSQL, you rewrite THIS file only.

    3. The adapter is responsible for mapping between the Task entity
       (Python object) and the database row (raw SQL columns).
       This mapping is called "ORM-free data mapping" — no ORM needed
       for a clean architecture.

    4. We use sqlite3 from the standard library — no extra dependencies.
=============================================================================
"""
import sqlite3
from datetime import datetime, timezone
from typing import List, Optional

from src.entities.task import Task, TaskStatus
from src.use_cases.interfaces.task_repository import TaskRepository

# ISO 8601 format for storing datetimes as text in SQLite
_DT_FORMAT = "%Y-%m-%dT%H:%M:%S.%f"


class SQLiteTaskRepository(TaskRepository):
    """
    Adapter: persists tasks to a SQLite database file.

    Usage:
        repo = SQLiteTaskRepository("tasks.db")
        # Pass to any use case just like the in-memory version
        use_case = CreateTaskUseCase(repo)
    """

    def __init__(self, db_path: str = "tasks.db") -> None:
        self.db_path = db_path
        self._init_schema()

    # -------------------------------------------------------------------------
    # Schema initialisation — runs once on construction
    # -------------------------------------------------------------------------

    def _init_schema(self) -> None:
        """Create the tasks table if it doesn't exist yet."""
        with self._connect() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS tasks (
                    id          TEXT PRIMARY KEY,
                    title       TEXT NOT NULL,
                    description TEXT NOT NULL DEFAULT '',
                    status      TEXT NOT NULL DEFAULT 'pending',
                    created_at  TEXT NOT NULL,
                    updated_at  TEXT NOT NULL
                )
            """)

    # -------------------------------------------------------------------------
    # Port implementation
    # -------------------------------------------------------------------------

    def save(self, task: Task) -> Task:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO tasks (id, title, description, status, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                self._to_row(task),
            )
        return task

    def find_by_id(self, task_id: str) -> Optional[Task]:
        with self._connect() as conn:
            cursor = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,))
            row = cursor.fetchone()
        return self._from_row(row) if row else None

    def find_all(self) -> List[Task]:
        with self._connect() as conn:
            cursor = conn.execute("SELECT * FROM tasks")
            rows = cursor.fetchall()
        return [self._from_row(r) for r in rows]

    def find_by_status(self, status: TaskStatus) -> List[Task]:
        with self._connect() as conn:
            cursor = conn.execute(
                "SELECT * FROM tasks WHERE status = ?", (status.value,)
            )
            rows = cursor.fetchall()
        return [self._from_row(r) for r in rows]

    def update(self, task: Task) -> Task:
        with self._connect() as conn:
            conn.execute(
                """
                UPDATE tasks
                SET title = ?, description = ?, status = ?, updated_at = ?
                WHERE id = ?
                """,
                (
                    task.title,
                    task.description,
                    task.status.value,
                    task.updated_at.strftime(_DT_FORMAT),
                    task.id,
                ),
            )
        return task

    def delete(self, task_id: str) -> bool:
        with self._connect() as conn:
            cursor = conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        return cursor.rowcount > 0

    # -------------------------------------------------------------------------
    # Private helpers — mapping between Task entity and raw SQL rows
    # -------------------------------------------------------------------------

    def _connect(self) -> sqlite3.Connection:
        """Return a connection with row_factory set for column-name access."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _to_row(self, task: Task) -> tuple:
        """Convert a Task entity to a tuple for SQL INSERT."""
        return (
            task.id,
            task.title,
            task.description,
            task.status.value,
            task.created_at.strftime(_DT_FORMAT),
            task.updated_at.strftime(_DT_FORMAT),
        )

    def _from_row(self, row: sqlite3.Row) -> Task:
        """Reconstruct a Task entity from a database row."""
        return Task(
            id=row["id"],
            title=row["title"],
            description=row["description"],
            status=TaskStatus(row["status"]),
            created_at=datetime.strptime(row["created_at"], _DT_FORMAT).replace(tzinfo=timezone.utc),
            updated_at=datetime.strptime(row["updated_at"], _DT_FORMAT).replace(tzinfo=timezone.utc),
        )

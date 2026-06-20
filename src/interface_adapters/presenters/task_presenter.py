"""
=============================================================================
LAYER 3: INTERFACE ADAPTERS — Presenter
=============================================================================

What does a Presenter do?
    A Presenter converts the use case Output DTO (which contains Entities)
    into a format that a specific delivery mechanism can render.

    Use Case Output  -->  Presenter  -->  Dict (for JSON)
                                     -->  String (for CLI)
                                     -->  HTML (for a template engine)

Why not just serialize the Task entity directly?
    Because entities belong to the business layer, not the web layer.
    If you serialize Task directly, your API response shape is COUPLED to
    your internal model. When you rename a field on Task, your API breaks.

    With a presenter, the API shape is an explicit, independent decision.
    You choose what to expose and what to rename.
=============================================================================
"""
from datetime import datetime
from typing import Any, Dict, List

from src.entities.task import Task


class TaskPresenter:
    """
    Converts Task entities into plain dicts suitable for JSON serialisation
    or for display in a CLI.
    """

    @staticmethod
    def to_dict(task: Task) -> Dict[str, Any]:
        """
        Produce the canonical JSON-friendly representation of a Task.

        Note: We deliberately choose which fields to expose and their names.
        Internal field names (like 'status.value') are flattened to simple strings.
        """
        return {
            "id": task.id,
            "title": task.title,
            "description": task.description,
            "status": task.status.value,       # Enum ➜ plain string
            "is_completed": task.is_completed(),
            "created_at": task.created_at.isoformat(),
            "updated_at": task.updated_at.isoformat(),
        }

    @staticmethod
    def to_list(tasks: List[Task]) -> List[Dict[str, Any]]:
        """Serialise a list of tasks."""
        return [TaskPresenter.to_dict(t) for t in tasks]

    @staticmethod
    def to_cli_row(task: Task) -> str:
        """
        Format a task as a single line for CLI display.
        A completely different representation — same entity, different format.
        """
        status_icon = {
            "pending": "[ ]",
            "in_progress": "[~]",
            "completed": "[x]",
        }.get(task.status.value, "?")

        return f"  {status_icon}  {task.id[:8]}  {task.title:<40}  {task.status.value}"

    @staticmethod
    def to_cli_detail(task: Task) -> str:
        """Format a task as a multi-line detail view for the CLI."""
        lines = [
            f"  ID          : {task.id}",
            f"  Title       : {task.title}",
            f"  Description : {task.description or '(none)'}",
            f"  Status      : {task.status.value}",
            f"  Created     : {task.created_at.strftime('%Y-%m-%d %H:%M')}",
            f"  Updated     : {task.updated_at.strftime('%Y-%m-%d %H:%M')}",
        ]
        return "\n".join(lines)

"""
Use Case: List all Tasks, with optional filtering by status.

This shows how a use case can accept optional parameters
to implement basic querying — without any SQL or HTTP knowledge.
"""
from dataclasses import dataclass, field
from typing import List, Optional

from src.entities.task import Task, TaskStatus
from src.use_cases.interfaces.task_repository import TaskRepository


@dataclass
class ListTasksInput:
    # Optional filter — if None, return all tasks regardless of status
    status_filter: Optional[TaskStatus] = None


@dataclass
class ListTasksOutput:
    tasks: List[Task] = field(default_factory=list)
    total: int = 0

    def __post_init__(self):
        # Keep total in sync automatically
        self.total = len(self.tasks)


class ListTasksUseCase:
    def __init__(self, repository: TaskRepository) -> None:
        self.repository = repository

    def execute(self, input_data: ListTasksInput) -> ListTasksOutput:
        if input_data.status_filter is not None:
            tasks = self.repository.find_by_status(input_data.status_filter)
        else:
            tasks = self.repository.find_all()

        # Sort by creation date (newest first) — this is a business decision,
        # not a database concern, so it lives here in the use case.
        tasks_sorted = sorted(tasks, key=lambda t: t.created_at, reverse=True)

        return ListTasksOutput(tasks=tasks_sorted)

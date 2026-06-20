"""
Use Case: Delete a Task by ID.

Simple use case with a clear success/failure contract.
The boolean `deleted` field in the output makes it explicit to callers
whether anything actually changed (idempotency information).
"""
from dataclasses import dataclass

from src.use_cases.interfaces.task_repository import TaskRepository


@dataclass
class DeleteTaskInput:
    task_id: str


@dataclass
class DeleteTaskOutput:
    deleted: bool
    message: str


class DeleteTaskUseCase:
    def __init__(self, repository: TaskRepository) -> None:
        self.repository = repository

    def execute(self, input_data: DeleteTaskInput) -> DeleteTaskOutput:
        deleted = self.repository.delete(input_data.task_id)

        if deleted:
            return DeleteTaskOutput(deleted=True, message="Task deleted successfully")

        return DeleteTaskOutput(
            deleted=False,
            message=f"Task '{input_data.task_id}' not found — nothing was deleted",
        )

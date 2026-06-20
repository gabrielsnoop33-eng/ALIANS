"""
Use Case: Update a Task's title or description.

Demonstrates how use cases handle optional partial updates —
only the fields provided in the input are changed.
"""
from dataclasses import dataclass
from typing import Optional

from src.entities.task import Task
from src.use_cases.interfaces.task_repository import TaskRepository


@dataclass
class UpdateTaskInput:
    task_id: str
    title: Optional[str] = None       # None means "don't change"
    description: Optional[str] = None  # None means "don't change"


@dataclass
class UpdateTaskOutput:
    task: Task | None
    success: bool
    message: str


class UpdateTaskUseCase:
    def __init__(self, repository: TaskRepository) -> None:
        self.repository = repository

    def execute(self, input_data: UpdateTaskInput) -> UpdateTaskOutput:
        task = self.repository.find_by_id(input_data.task_id)
        if task is None:
            return UpdateTaskOutput(
                task=None,
                success=False,
                message=f"Task '{input_data.task_id}' not found",
            )

        # Delegate update logic to the entity (which enforces its own rules)
        try:
            task.update_details(
                title=input_data.title,
                description=input_data.description,
            )
        except ValueError as exc:
            return UpdateTaskOutput(task=task, success=False, message=str(exc))

        updated_task = self.repository.update(task)
        return UpdateTaskOutput(task=updated_task, success=True, message="Task updated")

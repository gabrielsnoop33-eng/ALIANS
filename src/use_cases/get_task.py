"""
Use Case: Retrieve a single Task by its ID.

Notice the pattern is identical to create_task.py:
    Input DTO ➜ execute() ➜ Output DTO

This consistency makes the codebase very predictable.
A new developer who understands one use case understands all of them.
"""
from dataclasses import dataclass
from typing import Optional

from src.entities.task import Task
from src.use_cases.interfaces.task_repository import TaskRepository


@dataclass
class GetTaskInput:
    task_id: str


@dataclass
class GetTaskOutput:
    task: Optional[Task]
    found: bool
    message: str = ""


class GetTaskUseCase:
    def __init__(self, repository: TaskRepository) -> None:
        self.repository = repository

    def execute(self, input_data: GetTaskInput) -> GetTaskOutput:
        task = self.repository.find_by_id(input_data.task_id)

        if task is None:
            return GetTaskOutput(
                task=None,
                found=False,
                message=f"Task with id '{input_data.task_id}' not found",
            )

        return GetTaskOutput(task=task, found=True)

"""
Use Case: Mark a Task as COMPLETED.

This use case demonstrates a key architectural benefit:
    The business rule "once completed, a task cannot be un-completed"
    lives inside Task.complete() — the Entity.

    The use case simply:
        1. Finds the task
        2. Delegates the state transition to the entity (which enforces the rule)
        3. Persists the changed task
        4. Returns the result

    If the rule changes (e.g., allow re-opening tasks), we change Task.complete()
    and ALL delivery mechanisms (REST, CLI, etc.) get the update automatically.
"""
from dataclasses import dataclass

from src.entities.task import Task
from src.use_cases.interfaces.task_repository import TaskRepository


@dataclass
class CompleteTaskInput:
    task_id: str


@dataclass
class CompleteTaskOutput:
    task: Task | None
    success: bool
    message: str


class CompleteTaskUseCase:
    def __init__(self, repository: TaskRepository) -> None:
        self.repository = repository

    def execute(self, input_data: CompleteTaskInput) -> CompleteTaskOutput:
        # Step 1: Retrieve the entity
        task = self.repository.find_by_id(input_data.task_id)
        if task is None:
            return CompleteTaskOutput(
                task=None,
                success=False,
                message=f"Task '{input_data.task_id}' not found",
            )

        # Step 2: Ask the ENTITY to apply the business rule
        # (Task.complete() will raise ValueError if already completed)
        try:
            task.complete()
        except ValueError as exc:
            return CompleteTaskOutput(task=task, success=False, message=str(exc))

        # Step 3: Persist the updated entity
        updated_task = self.repository.update(task)

        return CompleteTaskOutput(
            task=updated_task,
            success=True,
            message="Task marked as completed",
        )

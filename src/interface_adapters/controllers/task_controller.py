"""
=============================================================================
LAYER 3: INTERFACE ADAPTERS — Controller
=============================================================================

What does a Controller do?
    A Controller sits between a delivery mechanism (HTTP, CLI) and
    the use cases. It:
        1. Receives raw input (dict from JSON, strings from CLI args)
        2. Validates and converts it into the appropriate Input DTO
        3. Calls the correct use case
        4. Passes the Output DTO to the Presenter for formatting
        5. Returns the formatted result

Think of the Controller as a "traffic director" — it knows the route
but doesn't drive the business logic or the display.

Design note:
    This controller is framework-agnostic. It works with plain Python
    dicts as input, so it can be called from Flask routes, CLI commands,
    or even a test without any HTTP involved.
=============================================================================
"""
from typing import Any, Dict, List, Optional

from src.interface_adapters.presenters.task_presenter import TaskPresenter
from src.use_cases.complete_task import CompleteTaskInput, CompleteTaskUseCase
from src.use_cases.create_task import CreateTaskInput, CreateTaskUseCase
from src.use_cases.delete_task import DeleteTaskInput, DeleteTaskUseCase
from src.use_cases.get_task import GetTaskInput, GetTaskUseCase
from src.use_cases.list_tasks import ListTasksInput, ListTasksUseCase
from src.use_cases.update_task import UpdateTaskInput, UpdateTaskUseCase
from src.entities.task import TaskStatus
from src.use_cases.interfaces.task_repository import TaskRepository


class TaskController:
    """
    Orchestrates use cases for task-related actions.

    The controller owns instances of every use case it needs.
    All use cases share the same repository instance (injected via __init__).
    """

    def __init__(self, repository: TaskRepository) -> None:
        # Each use case receives the same repository — they all talk to the same store
        self.create_use_case = CreateTaskUseCase(repository)
        self.get_use_case = GetTaskUseCase(repository)
        self.list_use_case = ListTasksUseCase(repository)
        self.complete_use_case = CompleteTaskUseCase(repository)
        self.delete_use_case = DeleteTaskUseCase(repository)
        self.update_use_case = UpdateTaskUseCase(repository)

    # -------------------------------------------------------------------------
    # Each method below follows the same pattern:
    #   raw_input ➜ Input DTO ➜ use_case.execute() ➜ Output DTO ➜ presenter
    # -------------------------------------------------------------------------

    def create_task(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Handle a 'create task' request from any delivery mechanism."""
        title = data.get("title", "").strip()
        if not title:
            return {"success": False, "error": "title is required"}

        output = self.create_use_case.execute(
            CreateTaskInput(title=title, description=data.get("description", ""))
        )
        return {"success": True, "task": TaskPresenter.to_dict(output.task)}

    def get_task(self, task_id: str) -> Dict[str, Any]:
        output = self.get_use_case.execute(GetTaskInput(task_id=task_id))
        if not output.found:
            return {"success": False, "error": output.message}
        return {"success": True, "task": TaskPresenter.to_dict(output.task)}

    def list_tasks(self, status: Optional[str] = None) -> Dict[str, Any]:
        status_filter = None
        if status:
            try:
                status_filter = TaskStatus(status)
            except ValueError:
                valid = [s.value for s in TaskStatus]
                return {"success": False, "error": f"Invalid status. Choose from: {valid}"}

        output = self.list_use_case.execute(ListTasksInput(status_filter=status_filter))
        return {
            "success": True,
            "tasks": TaskPresenter.to_list(output.tasks),
            "total": output.total,
        }

    def complete_task(self, task_id: str) -> Dict[str, Any]:
        output = self.complete_use_case.execute(CompleteTaskInput(task_id=task_id))
        if not output.success:
            return {"success": False, "error": output.message}
        return {"success": True, "task": TaskPresenter.to_dict(output.task)}

    def delete_task(self, task_id: str) -> Dict[str, Any]:
        output = self.delete_use_case.execute(DeleteTaskInput(task_id=task_id))
        return {"success": output.deleted, "message": output.message}

    def update_task(self, task_id: str, data: Dict[str, Any]) -> Dict[str, Any]:
        output = self.update_use_case.execute(
            UpdateTaskInput(
                task_id=task_id,
                title=data.get("title"),
                description=data.get("description"),
            )
        )
        if not output.success:
            return {"success": False, "error": output.message}
        return {"success": True, "task": TaskPresenter.to_dict(output.task)}

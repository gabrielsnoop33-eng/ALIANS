"""
=============================================================================
LAYER 3: INTERFACE ADAPTERS — In-Memory Repository (Adapter)
=============================================================================

What is an Adapter?
    An Adapter is a concrete implementation of a Port (interface).
    It translates between the use case world and a specific technology.

    Port (abstract)      <==  defined in use_cases/interfaces/
    Adapter (concrete)   ==>  defined here in interface_adapters/

This particular adapter stores tasks in a Python dictionary.
It's perfect for:
    - Unit tests (fast, no I/O, no setup)
    - Development/prototyping
    - Running the app without a database

Swapping adapters:
    Because the use cases only depend on TaskRepository (the port),
    you can replace InMemoryTaskRepository with SQLiteTaskRepository
    by changing ONE line in your dependency-injection setup (main.py).
    The use cases never know the difference.
=============================================================================
"""
import copy
from typing import Dict, List, Optional

from src.entities.task import Task, TaskStatus
from src.use_cases.interfaces.task_repository import TaskRepository


class InMemoryTaskRepository(TaskRepository):
    """
    Adapter: stores tasks in a dict[id, Task] in process memory.

    We store deep copies to simulate the isolation a real database provides.
    Without copies, callers holding a reference to a Task could mutate it
    without going through the repository — breaking the expected semantics.
    """

    def __init__(self) -> None:
        # The internal store — a plain dict, keyed by task ID
        self._store: Dict[str, Task] = {}

    def save(self, task: Task) -> Task:
        """Persist a new task. Raises if the ID already exists."""
        if task.id in self._store:
            raise ValueError(f"Task with id '{task.id}' already exists")
        self._store[task.id] = copy.deepcopy(task)
        return copy.deepcopy(self._store[task.id])

    def find_by_id(self, task_id: str) -> Optional[Task]:
        task = self._store.get(task_id)
        # Return a copy so the caller can't accidentally mutate stored state
        return copy.deepcopy(task) if task else None

    def find_all(self) -> List[Task]:
        return [copy.deepcopy(t) for t in self._store.values()]

    def find_by_status(self, status: TaskStatus) -> List[Task]:
        return [
            copy.deepcopy(t)
            for t in self._store.values()
            if t.status == status
        ]

    def update(self, task: Task) -> Task:
        """Overwrite the stored task. Raises if the task doesn't exist."""
        if task.id not in self._store:
            raise ValueError(f"Task with id '{task.id}' not found — cannot update")
        self._store[task.id] = copy.deepcopy(task)
        return copy.deepcopy(self._store[task.id])

    def delete(self, task_id: str) -> bool:
        if task_id not in self._store:
            return False
        del self._store[task_id]
        return True

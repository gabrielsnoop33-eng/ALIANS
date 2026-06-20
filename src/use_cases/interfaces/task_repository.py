"""
=============================================================================
PORTS  (Interfaces / Abstract Repository)
=============================================================================

What is a Port?
    A port is a CONTRACT that defines HOW the use case layer talks to the
    outside world — WITHOUT knowing what's on the other side.

    Think of it like a power socket (port): it defines the shape of the plug,
    but doesn't care whether the electricity comes from coal or solar.

The Dependency Inversion Principle (D in SOLID):
    High-level modules (use cases) should NOT depend on low-level modules
    (databases). Both should depend on ABSTRACTIONS (this interface).

    Use Case  -->  TaskRepository (abstract)  <--  InMemoryTaskRepository
                                               <--  SQLiteTaskRepository
                                               <--  PostgresTaskRepository

    You can swap any concrete repository and the use cases never change.

Why define this in the use_cases package?
    Because the USE CASE owns the contract. It defines what it needs.
    The outer layers (interface_adapters) are responsible for fulfilling it.
    This is the key insight of Clean Architecture.
=============================================================================
"""
from abc import ABC, abstractmethod
from typing import List, Optional

from src.entities.task import Task, TaskStatus


class TaskRepository(ABC):
    """
    Abstract Port for Task persistence.

    Any concrete class that inherits this must implement ALL methods.
    Python's ABC (Abstract Base Class) enforces this at runtime.
    """

    @abstractmethod
    def save(self, task: Task) -> Task:
        """Persist a new task. Returns the saved task (may include DB-assigned fields)."""
        ...

    @abstractmethod
    def find_by_id(self, task_id: str) -> Optional[Task]:
        """Retrieve a task by ID. Returns None if not found — callers must handle this."""
        ...

    @abstractmethod
    def find_all(self) -> List[Task]:
        """Retrieve every task. Returns an empty list if none exist."""
        ...

    @abstractmethod
    def find_by_status(self, status: TaskStatus) -> List[Task]:
        """Retrieve tasks filtered by status."""
        ...

    @abstractmethod
    def update(self, task: Task) -> Task:
        """Persist changes to an existing task. Returns the updated task."""
        ...

    @abstractmethod
    def delete(self, task_id: str) -> bool:
        """
        Remove a task by ID.
        Returns True if a task was deleted, False if it didn't exist.
        """
        ...

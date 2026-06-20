"""
=============================================================================
LAYER 2: USE CASES  (Application Business Rules)
=============================================================================

What lives here?
    Use Cases (also called Interactors) contain application-specific logic.
    They orchestrate the flow between entities and the outside world.

The Input/Output (Request/Response) Pattern:
    Each use case receives a typed Input object and returns a typed Output object.
    This makes the use case's contract crystal-clear and very easy to test:
        - Call execute() with an Input ➜ get an Output back
        - No HTTP, no JSON, no side effects you can't see

What a Use Case does NOT know about:
    - Databases (only talks to the abstract TaskRepository port)
    - HTTP, REST, JSON, Flask, CLI
    - How the result will be displayed
    - Where the data physically lives

Dependency Injection:
    The repository is passed IN via __init__, not created here.
    This means in tests, you inject a fake/in-memory repository.
    In production, you inject the real SQLite or Postgres repository.
=============================================================================
"""
from dataclasses import dataclass

from src.entities.task import Task
from src.use_cases.interfaces.task_repository import TaskRepository


@dataclass
class CreateTaskInput:
    """
    Input DTO (Data Transfer Object).

    A DTO is just a data carrier — no logic, no methods.
    It defines the exact data this use case requires.
    The controller/CLI creates this from user input and passes it here.
    """
    title: str
    description: str = ""


@dataclass
class CreateTaskOutput:
    """
    Output DTO.

    Whatever the use case produces is wrapped here.
    The presenter/controller reads this to format the response
    (as JSON, as CLI text, as HTML — whatever the delivery mechanism needs).
    """
    task: Task
    message: str = "Task created successfully"


class CreateTaskUseCase:
    """
    Use Case: Create a new Task.

    Single Responsibility: this class does ONE thing — creates a task.
    One use case per file keeps things focused and easy to test.
    """

    def __init__(self, repository: TaskRepository) -> None:
        # Inject the abstract repository — never import a concrete class here
        self.repository = repository

    def execute(self, input_data: CreateTaskInput) -> CreateTaskOutput:
        """
        Run the use case.

        Step 1: Build the entity — business validation happens inside Task()
        Step 2: Persist it — the HOW is the repository's problem, not ours
        Step 3: Wrap the result in an Output DTO and return it
        """
        # Step 1 — entity creation applies business rules (e.g., empty title check)
        task = Task(title=input_data.title, description=input_data.description)

        # Step 2 — persist via the abstract port (could be memory, SQLite, Postgres…)
        saved_task = self.repository.save(task)

        # Step 3 — return structured output
        return CreateTaskOutput(task=saved_task)

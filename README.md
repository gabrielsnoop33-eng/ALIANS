# Clean Architecture in Python — A Practical Tutorial

A complete, runnable Python project that teaches **Clean Architecture** (by Robert C. Martin) through a Task Manager application. Every concept is demonstrated with real working code, not just diagrams.

---

## What Is Clean Architecture?

Clean Architecture organises your codebase into **concentric circles** (layers), where the **most important business logic lives at the centre** and all technical details (databases, web frameworks, CLIs) live at the edges.

```
  +------------------------------------------+
  |  FRAMEWORKS & DRIVERS                    |  Layer 4 (outermost)
  |   +--------------------------------+     |
  |   |  INTERFACE ADAPTERS           |     |
  |   |   +----------------------+   |     |
  |   |   |  USE CASES           |   |     |
  |   |   |   +--------------+   |   |     |
  |   |   |   |  ENTITIES    |   |   |     |
  |   |   |   |  (The Core)  |   |   |     |
  |   |   |   +--------------+   |   |     |
  |   |   +----------------------+   |     |
  |   +--------------------------------+     |
  +------------------------------------------+
```

### The One Rule: The Dependency Rule

> **Dependencies can only point INWARD.**

- Inner layers know **nothing** about outer layers
- Outer layers **depend on** inner layers (by importing from them)
- Inner layers define **abstract interfaces** (ports) that outer layers must implement

This means:
- Your business logic (`Task.complete()`) has no idea Flask exists
- Your use cases have no idea whether data is stored in SQLite or Redis
- You can swap your web framework, database, or CLI with **zero changes to business logic**

---

## Project Structure

```
clean_architecture_python/
│
├── src/
│   ├── entities/               # Layer 1 — Pure Python business objects
│   │   └── task.py
│   │
│   ├── use_cases/              # Layer 2 — Application business rules
│   │   ├── interfaces/
│   │   │   └── task_repository.py   # Abstract PORT (contract)
│   │   ├── create_task.py
│   │   ├── get_task.py
│   │   ├── list_tasks.py
│   │   ├── complete_task.py
│   │   ├── update_task.py
│   │   └── delete_task.py
│   │
│   ├── interface_adapters/     # Layer 3 — Glue between use cases and tech
│   │   ├── repositories/
│   │   │   ├── in_memory_task_repository.py  # Adapter: dict in RAM
│   │   │   └── sqlite_task_repository.py     # Adapter: SQLite on disk
│   │   ├── controllers/
│   │   │   └── task_controller.py  # Orchestrates use cases
│   │   └── presenters/
│   │       └── task_presenter.py   # Formats output (dict, CLI text)
│   │
│   └── frameworks/             # Layer 4 — Delivery mechanisms
│       ├── cli/
│       │   └── cli_app.py      # Interactive CLI
│       └── web/
│           └── flask_app.py    # REST API
│
├── tests/
│   ├── test_entities.py        # Unit tests — no I/O, no frameworks
│   ├── test_use_cases.py       # Use case tests with in-memory repo
│   └── test_web_api.py         # Integration tests via Flask test client
│
├── main_cli.py                 # Run the CLI
├── main_web.py                 # Run the web server
└── requirements.txt
```

---

## The Four Layers — Explained

### Layer 1: Entities

**File:** [src/entities/task.py](src/entities/task.py)

Entities are **pure Python classes** with no imports from databases, HTTP frameworks, or other layers. They contain:
- The data that represents a business concept (`title`, `status`, `created_at`)
- The business rules that govern that data (`complete()`, `start()`)

```python
class Task:
    title: str
    status: TaskStatus = TaskStatus.PENDING

    def complete(self) -> None:
        if self.status == TaskStatus.COMPLETED:
            raise ValueError("Task is already completed.")  # ← business rule
        self.status = TaskStatus.COMPLETED
```

**Key insight:** Business rules live in Entities, NOT in controllers or database triggers. When the rule changes, you change ONE place.

---

### Layer 2: Use Cases

**Files:** [src/use_cases/](src/use_cases/)

Use Cases (also called **Interactors**) contain **application-specific logic**. They orchestrate entities to accomplish a specific goal (e.g., "create a task", "complete a task").

Each use case follows the same pattern:

```python
class CreateTaskUseCase:
    def __init__(self, repository: TaskRepository):  # ← injected abstract interface
        self.repository = repository

    def execute(self, input_data: CreateTaskInput) -> CreateTaskOutput:
        task = Task(title=input_data.title)          # 1. build entity
        saved = self.repository.save(task)           # 2. persist (how? don't care)
        return CreateTaskOutput(task=saved)          # 3. return output DTO
```

Use cases do NOT know about:
- HTTP, Flask, or any web framework
- SQLite, PostgreSQL, or any database
- How results will be displayed

**Ports (Interfaces):** Use cases define abstract interfaces ([`src/use_cases/interfaces/task_repository.py`](src/use_cases/interfaces/task_repository.py)) that describe what they need. Outer layers must implement these.

```python
class TaskRepository(ABC):      # abstract "socket"
    @abstractmethod
    def save(self, task: Task) -> Task: ...
    @abstractmethod
    def find_by_id(self, id: str) -> Optional[Task]: ...
```

---

### Layer 3: Interface Adapters

**Files:** [src/interface_adapters/](src/interface_adapters/)

Adapters **translate** between use cases and the outside world.

#### Repositories (Adapters implementing Ports)

```
Port (abstract, in use_cases/interfaces/)
    ↑ implemented by
InMemoryTaskRepository   — stores in a Python dict (tests, prototyping)
SQLiteTaskRepository     — stores in a .db file (production)
PostgresTaskRepository   — you could add this later, zero use case changes
```

Both repositories implement the **exact same interface**. The use cases never know which one they're talking to.

#### Controller

The [TaskController](src/interface_adapters/controllers/task_controller.py) is **framework-agnostic**. It:
1. Receives a plain dict (from Flask's `request.json` or CLI `input()`)
2. Builds the Input DTO
3. Calls the use case
4. Returns a plain dict

Because it takes and returns plain dicts, the same controller works for HTTP AND CLI.

#### Presenter

The [TaskPresenter](src/interface_adapters/presenters/task_presenter.py) converts entities into display-specific formats:

```python
TaskPresenter.to_dict(task)        # → {"id": "...", "title": "...", ...}  (for JSON)
TaskPresenter.to_cli_row(task)     # → "[x]  a3f8b1  Buy milk         completed"  (for CLI)
```

---

### Layer 4: Frameworks & Drivers

**Files:** [src/frameworks/](src/frameworks/)

This is the **most changeable** layer — frameworks get updated, deprecated, replaced. By isolating them here, changes never ripple inward.

#### Flask REST API ([src/frameworks/web/flask_app.py](src/frameworks/web/flask_app.py))

The Flask routes are thin wrappers:
```python
@app.post("/tasks")
def create_task():
    data = request.get_json()          # HTTP → dict
    result = controller.create_task(data)  # controller does the work
    return jsonify(result), 201        # dict → HTTP response
```

#### CLI ([src/frameworks/cli/cli_app.py](src/frameworks/cli/cli_app.py))

```python
cmd = input("> ")
if cmd == "add":
    title = input("Title: ")
    result = controller.create_task({"title": title})  # same controller!
    print(result["task"]["id"])
```

**Same controller. Same use cases. Same entities. Different delivery.**

---

## Dependency Injection — The Glue

The wiring happens in **one place** — the entry point (main file or app factory):

```python
# main_web.py / flask_app.py
repository = SQLiteTaskRepository("tasks.db")   # ← swap this one line
controller = TaskController(repository)         # ← everything else stays the same
```

```python
# In tests
repository = InMemoryTaskRepository()           # ← fast, no disk I/O
controller = TaskController(repository)
```

No global variables. No service locators. Dependencies flow **inward, explicitly**.

---

## Ports & Adapters (Hexagonal Architecture)

Clean Architecture is closely related to **Hexagonal Architecture** (Ports & Adapters):

```
              CLI (Adapter)
                   |
           TaskController
                   |
      CreateTaskUseCase
                   |
           TaskRepository ←→ InMemoryTaskRepository (Adapter)
           (Port/Interface) ←→ SQLiteTaskRepository (Adapter)
                   |
              Task Entity
```

- **Port** = the abstract interface (`TaskRepository`)
- **Adapter** = the concrete implementation (`SQLiteTaskRepository`)

You plug any adapter into the port. The core doesn't care.

---

## Getting Started

### Install dependencies

```bash
pip install -r requirements.txt
```

### Run the tests

```bash
pytest tests/ -v
```

Expected output:
```
tests/test_entities.py::TestTaskCreation::test_creates_with_valid_title PASSED
tests/test_entities.py::TestTaskStateTransitions::test_pending_task_can_be_started PASSED
...
tests/test_use_cases.py::TestCreateTaskUseCase::test_creates_task_and_returns_it PASSED
...
tests/test_web_api.py::TestCreateTask::test_creates_task_returns_201 PASSED
...
28 passed in 0.12s
```

### Run the CLI

```bash
python main_cli.py
```

```
  ================================================
    Clean Architecture Task Manager CLI
  ================================================

  Commands: add | list | get | complete | update | delete | quit

> add
  Title       : Buy groceries
  Description : Whole Foods

  ✓  Created: a3f8b1c2 — Buy groceries

> list
  STATUS        ID          TITLE
  --------------------------------------------------
  pending       a3f8b1c2    Buy groceries

  Total: 1

> complete
  Task ID: a3f8b1c2...

  ✓  Completed: Buy groceries
```

### Run the REST API

```bash
python main_web.py
```

Then use `curl` or any HTTP client:

```bash
# Create a task
curl -s -X POST http://localhost:5000/tasks \
  -H "Content-Type: application/json" \
  -d '{"title": "Learn Clean Architecture", "description": "Read Uncle Bob"}'

# List all tasks
curl -s http://localhost:5000/tasks | python -m json.tool

# Filter by status
curl -s "http://localhost:5000/tasks?status=pending"

# Get a single task
curl -s http://localhost:5000/tasks/<id>

# Complete a task
curl -s -X POST http://localhost:5000/tasks/<id>/complete

# Update a task
curl -s -X PATCH http://localhost:5000/tasks/<id> \
  -H "Content-Type: application/json" \
  -d '{"title": "New title"}'

# Delete a task
curl -s -X DELETE http://localhost:5000/tasks/<id>
```

---

## What Changes When Requirements Change?

This is the real payoff of Clean Architecture:

| Change | What you modify | What you DON'T touch |
|--------|-----------------|----------------------|
| Switch from SQLite to PostgreSQL | `SQLiteTaskRepository` → new `PostgresTaskRepository` | Entities, use cases, controllers, tests |
| Add a GraphQL API | New file in `frameworks/` | Everything else |
| New business rule: "tasks expire after 7 days" | `Task` entity | All infrastructure |
| New use case: "assign task to user" | New use case file, new entity field | Existing routes, CLI, repositories |
| Change JSON response shape | `TaskPresenter` | Business logic |

---

## Key Takeaways

1. **Entities** hold business rules. They are plain Python with no framework imports.

2. **Use Cases** orchestrate entities. They depend only on abstract interfaces (ports).

3. **Ports** are abstract contracts defined by the use case layer. They say *what* is needed, not *how*.

4. **Adapters** implement ports. They know about databases, HTTP, filesystems — the use cases don't.

5. **Dependency flows inward** — outer layers import from inner layers, never the reverse.

6. **Dependency Injection** is the mechanism that wires everything together without coupling.

7. **Testability is a side effect** of good architecture — not an add-on. Because use cases only depend on abstractions, you can test them with fast in-memory fakes instead of real databases.

---

## Further Reading

- *Clean Architecture* by Robert C. Martin (Uncle Bob)
- *Implementing Domain-Driven Design* by Vaughn Vernon
- *Growing Object-Oriented Software, Guided by Tests* by Freeman & Pryce
- Hexagonal Architecture by Alistair Cockburn

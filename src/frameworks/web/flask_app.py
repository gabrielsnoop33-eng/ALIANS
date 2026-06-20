"""
=============================================================================
LAYER 4: FRAMEWORKS & DRIVERS — Flask Web Application
=============================================================================

This is the OUTERMOST layer. It:
    - Wires everything together (Dependency Injection)
    - Translates HTTP requests into controller calls
    - Translates controller results into HTTP responses

What belongs here:
    - Flask route definitions
    - HTTP status codes
    - Request/response parsing (request.json, jsonify)
    - The wiring of concrete dependencies (which repository to use)

What does NOT belong here:
    - Any business logic (no if/else for domain rules)
    - Any database queries
    - Any entity manipulation

The Dependency Injection point:
    THIS is where we decide "use SQLite" or "use InMemory".
    Change this one line and the entire app switches storage.
    No use case, no entity, no test needs to change.

REST API Contract:
    POST   /tasks           — create a task
    GET    /tasks           — list all tasks  (?status=pending|in_progress|completed)
    GET    /tasks/<id>      — get a single task
    PATCH  /tasks/<id>      — update title/description
    POST   /tasks/<id>/complete  — mark task completed
    DELETE /tasks/<id>      — delete a task
=============================================================================
"""
from flask import Flask, jsonify, request

from src.interface_adapters.controllers.task_controller import TaskController
from src.interface_adapters.repositories.sqlite_task_repository import SQLiteTaskRepository


def create_app(repository=None) -> Flask:
    """
    Application factory — creates and configures the Flask app.

    Accepts an optional repository so tests can inject an in-memory one:
        app = create_app(repository=InMemoryTaskRepository())

    Production code calls:
        app = create_app()   # uses SQLite by default
    """
    app = Flask(__name__)

    # ------------------------------------------------------------------
    # Dependency Injection — THE critical wiring point
    # ------------------------------------------------------------------
    # In tests: pass InMemoryTaskRepository() for speed and isolation
    # In production: SQLiteTaskRepository() persists to disk
    if repository is None:
        repository = SQLiteTaskRepository("tasks.db")

    controller = TaskController(repository)
    # ------------------------------------------------------------------

    @app.get("/health")
    def health():
        return jsonify({"status": "ok"})

    @app.post("/tasks")
    def create_task():
        """
        Create a new task.

        Body (JSON): { "title": "...", "description": "..." }
        """
        data = request.get_json(silent=True) or {}
        result = controller.create_task(data)
        status_code = 201 if result["success"] else 400
        return jsonify(result), status_code

    @app.get("/tasks")
    def list_tasks():
        """
        List tasks. Optional query param: ?status=pending|in_progress|completed
        """
        status = request.args.get("status")
        result = controller.list_tasks(status=status)
        return jsonify(result), (200 if result["success"] else 400)

    @app.get("/tasks/<task_id>")
    def get_task(task_id: str):
        result = controller.get_task(task_id)
        return jsonify(result), (200 if result["success"] else 404)

    @app.patch("/tasks/<task_id>")
    def update_task(task_id: str):
        """
        Update title and/or description.

        Body (JSON): { "title": "new title" }  — only include fields to change
        """
        data = request.get_json(silent=True) or {}
        result = controller.update_task(task_id, data)
        return jsonify(result), (200 if result["success"] else 400)

    @app.post("/tasks/<task_id>/complete")
    def complete_task(task_id: str):
        """Mark a task as completed."""
        result = controller.complete_task(task_id)
        return jsonify(result), (200 if result["success"] else 400)

    @app.delete("/tasks/<task_id>")
    def delete_task(task_id: str):
        result = controller.delete_task(task_id)
        return jsonify(result), (200 if result["success"] else 404)

    return app

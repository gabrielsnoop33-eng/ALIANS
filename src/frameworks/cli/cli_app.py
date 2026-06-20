"""
=============================================================================
LAYER 4: FRAMEWORKS & DRIVERS — Command-Line Interface
=============================================================================

A second delivery mechanism that uses THE EXACT SAME use cases and entities.

This proves a core Clean Architecture claim:
    Business logic does not belong in the delivery mechanism.
    The same TaskController works whether it's called from Flask or a CLI.

The CLI only adds:
    - Argument parsing (sys.argv / manual input handling)
    - Colourised text output
    - Interactive menus

It replaces:
    - HTTP → stdin/stdout
    - JSON → formatted text lines

Dependency Injection here:
    We choose InMemoryTaskRepository for the CLI demo (data lives for one session).
    Swap to SQLiteTaskRepository("tasks.db") to persist between sessions.
=============================================================================
"""
import sys

from src.interface_adapters.controllers.task_controller import TaskController
from src.interface_adapters.presenters.task_presenter import TaskPresenter
from src.interface_adapters.repositories.in_memory_task_repository import (
    InMemoryTaskRepository,
)


# ANSI colour helpers — only cosmetic, no business logic
class _C:
    RESET  = "\033[0m"
    BOLD   = "\033[1m"
    GREEN  = "\033[32m"
    YELLOW = "\033[33m"
    CYAN   = "\033[36m"
    RED    = "\033[31m"


def _banner(text: str) -> None:
    print(f"\n{_C.BOLD}{_C.CYAN}{'=' * 50}{_C.RESET}")
    print(f"{_C.BOLD}{_C.CYAN}  {text}{_C.RESET}")
    print(f"{_C.BOLD}{_C.CYAN}{'=' * 50}{_C.RESET}\n")


def _ok(msg: str) -> None:
    print(f"{_C.GREEN}  ✓  {msg}{_C.RESET}")


def _err(msg: str) -> None:
    print(f"{_C.RED}  ✗  {msg}{_C.RESET}")


def run_cli() -> None:
    """
    Entry point for the interactive CLI.

    The entire application is wired here in one place:
        repository ➜ controller ➜ commands
    """
    # ------------------------------------------------------------------
    # Wiring — swap InMemoryTaskRepository for SQLiteTaskRepository
    # and the app persists data between sessions
    # ------------------------------------------------------------------
    repository = InMemoryTaskRepository()
    controller = TaskController(repository)
    # ------------------------------------------------------------------

    _banner("Clean Architecture Task Manager CLI")
    print("  Commands: add | list | get | complete | update | delete | quit\n")

    while True:
        try:
            cmd = input(f"{_C.BOLD}> {_C.RESET}").strip().lower()
        except (KeyboardInterrupt, EOFError):
            print("\nBye!")
            break

        if cmd in ("quit", "exit", "q"):
            print("Bye!")
            break

        elif cmd == "add":
            title = input("  Title       : ").strip()
            description = input("  Description : ").strip()
            result = controller.create_task({"title": title, "description": description})
            if result["success"]:
                _ok(f"Created: {result['task']['id'][:8]} — {result['task']['title']}")
            else:
                _err(result["error"])

        elif cmd == "list":
            status = input("  Filter by status (leave blank for all): ").strip() or None
            result = controller.list_tasks(status=status)
            if not result["success"]:
                _err(result["error"])
                continue
            if result["total"] == 0:
                print("  (no tasks)")
            else:
                print(f"  {'STATUS':<12}  {'ID':<10}  TITLE")
                print(f"  {'-'*50}")
                for task_dict in result["tasks"]:
                    from src.entities.task import Task, TaskStatus
                    # Re-hydrate just for the presenter — real apps cache the object
                    print(
                        f"  {task_dict['status']:<12}  "
                        f"{task_dict['id'][:8]:<10}  "
                        f"{task_dict['title']}"
                    )
                print(f"\n  Total: {result['total']}")

        elif cmd == "get":
            task_id = input("  Task ID (or prefix): ").strip()
            result = controller.get_task(task_id)
            if not result["success"]:
                _err(result["error"])
            else:
                t = result["task"]
                print(f"\n  ID          : {t['id']}")
                print(f"  Title       : {t['title']}")
                print(f"  Description : {t['description'] or '(none)'}")
                print(f"  Status      : {t['status']}")
                print(f"  Created     : {t['created_at'][:19]}")

        elif cmd == "complete":
            task_id = input("  Task ID: ").strip()
            result = controller.complete_task(task_id)
            if result["success"]:
                _ok(f"Completed: {result['task']['title']}")
            else:
                _err(result["error"])

        elif cmd == "update":
            task_id = input("  Task ID: ").strip()
            title = input("  New title (leave blank to keep): ").strip() or None
            desc = input("  New description (leave blank to keep): ").strip() or None
            result = controller.update_task(task_id, {"title": title, "description": desc})
            if result["success"]:
                _ok(f"Updated: {result['task']['title']}")
            else:
                _err(result["error"])

        elif cmd == "delete":
            task_id = input("  Task ID: ").strip()
            result = controller.delete_task(task_id)
            if result["success"]:
                _ok(result["message"])
            else:
                _err(result["message"])

        else:
            print(f"  Unknown command: '{cmd}'")
            print("  Commands: add | list | get | complete | update | delete | quit")

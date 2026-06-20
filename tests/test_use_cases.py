"""
Tests for the Use Cases layer.

Key technique: Dependency Injection with InMemoryTaskRepository.

We inject a fast, zero-I/O repository into each use case.
This means:
    - Tests run in microseconds
    - No database file created/destroyed between tests
    - Tests are 100% deterministic
    - You never mock the repository — you USE a real (in-memory) one

This is a key benefit of Clean Architecture:
    "Test the use case through its port, not around it."
"""
import pytest

from src.interface_adapters.repositories.in_memory_task_repository import (
    InMemoryTaskRepository,
)
from src.use_cases.complete_task import CompleteTaskInput, CompleteTaskUseCase
from src.use_cases.create_task import CreateTaskInput, CreateTaskUseCase
from src.use_cases.delete_task import DeleteTaskInput, DeleteTaskUseCase
from src.use_cases.get_task import GetTaskInput, GetTaskUseCase
from src.use_cases.list_tasks import ListTasksInput, ListTasksUseCase
from src.use_cases.update_task import UpdateTaskInput, UpdateTaskUseCase
from src.entities.task import TaskStatus


@pytest.fixture
def repo():
    """Fresh in-memory repository for each test — no shared state."""
    return InMemoryTaskRepository()


@pytest.fixture
def create_uc(repo):
    return CreateTaskUseCase(repo)


class TestCreateTaskUseCase:
    def test_creates_task_and_returns_it(self, create_uc):
        output = create_uc.execute(CreateTaskInput(title="Buy milk"))
        assert output.task.title == "Buy milk"
        assert output.task.id is not None
        assert output.task.status == TaskStatus.PENDING

    def test_empty_title_raises_from_entity(self, create_uc):
        with pytest.raises(ValueError):
            create_uc.execute(CreateTaskInput(title=""))

    def test_description_defaults_to_empty(self, create_uc):
        output = create_uc.execute(CreateTaskInput(title="No desc"))
        assert output.task.description == ""


class TestGetTaskUseCase:
    def test_returns_task_when_found(self, repo, create_uc):
        created = create_uc.execute(CreateTaskInput(title="Find me"))
        get_uc = GetTaskUseCase(repo)
        output = get_uc.execute(GetTaskInput(task_id=created.task.id))
        assert output.found is True
        assert output.task.title == "Find me"

    def test_returns_not_found_for_missing_id(self, repo):
        get_uc = GetTaskUseCase(repo)
        output = get_uc.execute(GetTaskInput(task_id="non-existent-id"))
        assert output.found is False
        assert output.task is None


class TestListTasksUseCase:
    def test_returns_all_tasks(self, repo, create_uc):
        create_uc.execute(CreateTaskInput(title="Task 1"))
        create_uc.execute(CreateTaskInput(title="Task 2"))
        create_uc.execute(CreateTaskInput(title="Task 3"))
        list_uc = ListTasksUseCase(repo)
        output = list_uc.execute(ListTasksInput())
        assert output.total == 3

    def test_filters_by_status(self, repo, create_uc):
        t1 = create_uc.execute(CreateTaskInput(title="Pending")).task
        t2 = create_uc.execute(CreateTaskInput(title="Will complete")).task

        # Complete the second one
        CompleteTaskUseCase(repo).execute(CompleteTaskInput(task_id=t2.id))

        list_uc = ListTasksUseCase(repo)
        pending = list_uc.execute(ListTasksInput(status_filter=TaskStatus.PENDING))
        completed = list_uc.execute(ListTasksInput(status_filter=TaskStatus.COMPLETED))

        assert pending.total == 1
        assert pending.tasks[0].id == t1.id
        assert completed.total == 1
        assert completed.tasks[0].id == t2.id

    def test_returns_newest_first(self, repo, create_uc):
        import time
        create_uc.execute(CreateTaskInput(title="First"))
        time.sleep(0.01)
        create_uc.execute(CreateTaskInput(title="Second"))
        list_uc = ListTasksUseCase(repo)
        output = list_uc.execute(ListTasksInput())
        assert output.tasks[0].title == "Second"


class TestCompleteTaskUseCase:
    def test_marks_task_completed(self, repo, create_uc):
        created = create_uc.execute(CreateTaskInput(title="Do it"))
        complete_uc = CompleteTaskUseCase(repo)
        output = complete_uc.execute(CompleteTaskInput(task_id=created.task.id))
        assert output.success is True
        assert output.task.is_completed()

    def test_fails_gracefully_for_missing_task(self, repo):
        complete_uc = CompleteTaskUseCase(repo)
        output = complete_uc.execute(CompleteTaskInput(task_id="bad-id"))
        assert output.success is False
        assert "not found" in output.message

    def test_fails_gracefully_for_already_completed_task(self, repo, create_uc):
        created = create_uc.execute(CreateTaskInput(title="Quick"))
        complete_uc = CompleteTaskUseCase(repo)
        complete_uc.execute(CompleteTaskInput(task_id=created.task.id))
        output = complete_uc.execute(CompleteTaskInput(task_id=created.task.id))
        assert output.success is False
        assert "already completed" in output.message


class TestDeleteTaskUseCase:
    def test_deletes_existing_task(self, repo, create_uc):
        created = create_uc.execute(CreateTaskInput(title="Delete me"))
        delete_uc = DeleteTaskUseCase(repo)
        output = delete_uc.execute(DeleteTaskInput(task_id=created.task.id))
        assert output.deleted is True
        # Verify it's really gone
        get_uc = GetTaskUseCase(repo)
        assert not get_uc.execute(GetTaskInput(task_id=created.task.id)).found

    def test_returns_false_for_missing_task(self, repo):
        delete_uc = DeleteTaskUseCase(repo)
        output = delete_uc.execute(DeleteTaskInput(task_id="ghost"))
        assert output.deleted is False


class TestUpdateTaskUseCase:
    def test_updates_title(self, repo, create_uc):
        created = create_uc.execute(CreateTaskInput(title="Old"))
        update_uc = UpdateTaskUseCase(repo)
        output = update_uc.execute(
            UpdateTaskInput(task_id=created.task.id, title="New title")
        )
        assert output.success is True
        assert output.task.title == "New title"

    def test_cannot_update_completed_task(self, repo, create_uc):
        created = create_uc.execute(CreateTaskInput(title="Done"))
        CompleteTaskUseCase(repo).execute(CompleteTaskInput(task_id=created.task.id))
        update_uc = UpdateTaskUseCase(repo)
        output = update_uc.execute(
            UpdateTaskInput(task_id=created.task.id, title="Too late")
        )
        assert output.success is False

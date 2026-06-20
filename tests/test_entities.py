"""
Tests for the Entities layer.

These tests have ZERO dependencies on databases, HTTP, or frameworks.
They run in microseconds and prove the business rules are correct.

Notice how straightforward these tests are:
    - Create a Task
    - Call a method
    - Assert the state changed correctly

There are no mocks, no fixtures, no setup — just plain Python.
"""
import pytest
from src.entities.task import Task, TaskStatus


class TestTaskCreation:
    def test_creates_with_valid_title(self):
        task = Task(title="Buy groceries")
        assert task.title == "Buy groceries"
        assert task.status == TaskStatus.PENDING
        assert task.id is not None

    def test_strips_whitespace_from_title(self):
        task = Task(title="  Buy groceries  ")
        assert task.title == "Buy groceries"

    def test_raises_on_empty_title(self):
        with pytest.raises(ValueError, match="title cannot be empty"):
            Task(title="")

    def test_raises_on_blank_title(self):
        with pytest.raises(ValueError, match="title cannot be empty"):
            Task(title="   ")

    def test_default_description_is_empty_string(self):
        task = Task(title="Something")
        assert task.description == ""

    def test_each_task_gets_unique_id(self):
        t1 = Task(title="Task 1")
        t2 = Task(title="Task 2")
        assert t1.id != t2.id


class TestTaskStateTransitions:
    def test_pending_task_can_be_started(self):
        task = Task(title="Do something")
        task.start()
        assert task.status == TaskStatus.IN_PROGRESS

    def test_cannot_start_in_progress_task(self):
        task = Task(title="Do something")
        task.start()
        with pytest.raises(ValueError, match="Only PENDING tasks can be started"):
            task.start()

    def test_cannot_start_completed_task(self):
        task = Task(title="Done")
        task.complete()
        with pytest.raises(ValueError):
            task.start()

    def test_pending_task_can_be_completed_directly(self):
        task = Task(title="Quick task")
        task.complete()
        assert task.status == TaskStatus.COMPLETED
        assert task.is_completed()

    def test_in_progress_task_can_be_completed(self):
        task = Task(title="Working on it")
        task.start()
        task.complete()
        assert task.status == TaskStatus.COMPLETED

    def test_cannot_complete_an_already_completed_task(self):
        task = Task(title="Already done")
        task.complete()
        with pytest.raises(ValueError, match="already completed"):
            task.complete()


class TestTaskUpdate:
    def test_can_update_title(self):
        task = Task(title="Old title")
        task.update_details(title="New title")
        assert task.title == "New title"

    def test_can_update_description(self):
        task = Task(title="Task")
        task.update_details(description="New description")
        assert task.description == "New description"

    def test_cannot_update_completed_task(self):
        task = Task(title="Done")
        task.complete()
        with pytest.raises(ValueError, match="Cannot edit a completed task"):
            task.update_details(title="Nope")

    def test_update_with_empty_title_raises(self):
        task = Task(title="Task")
        with pytest.raises(ValueError, match="title cannot be empty"):
            task.update_details(title="  ")

"""
Integration tests for the Flask REST API layer.

These tests exercise the FULL stack:
    HTTP Request ➜ Flask Route ➜ Controller ➜ Use Case ➜ Entity ➜ Repository ➜ Response

We inject InMemoryTaskRepository so:
    - Tests are fast (no disk I/O)
    - Tests are isolated (each test gets a clean repository)

Notice: we never import a use case or entity here.
We test the system as a black box via HTTP — exactly how a client would use it.
"""
import json
import pytest

from src.frameworks.web.flask_app import create_app
from src.interface_adapters.repositories.in_memory_task_repository import (
    InMemoryTaskRepository,
)


@pytest.fixture
def client():
    """A Flask test client with a fresh in-memory repository per test."""
    app = create_app(repository=InMemoryTaskRepository())
    app.config["TESTING"] = True
    with app.test_client() as c:
        yield c


def _post_task(client, title="Test task", description=""):
    return client.post(
        "/tasks",
        json={"title": title, "description": description},
    )


class TestCreateTask:
    def test_creates_task_returns_201(self, client):
        res = _post_task(client, "Buy milk")
        assert res.status_code == 201
        data = res.get_json()
        assert data["success"] is True
        assert data["task"]["title"] == "Buy milk"
        assert data["task"]["status"] == "pending"

    def test_missing_title_returns_400(self, client):
        res = client.post("/tasks", json={"description": "no title here"})
        assert res.status_code == 400
        assert res.get_json()["success"] is False


class TestListTasks:
    def test_empty_list_on_fresh_repo(self, client):
        res = client.get("/tasks")
        assert res.status_code == 200
        data = res.get_json()
        assert data["tasks"] == []
        assert data["total"] == 0

    def test_returns_all_tasks(self, client):
        _post_task(client, "Task 1")
        _post_task(client, "Task 2")
        res = client.get("/tasks")
        assert res.get_json()["total"] == 2

    def test_filters_by_status(self, client):
        res1 = _post_task(client, "Will complete")
        task_id = res1.get_json()["task"]["id"]
        _post_task(client, "Still pending")

        client.post(f"/tasks/{task_id}/complete")

        pending = client.get("/tasks?status=pending").get_json()
        completed = client.get("/tasks?status=completed").get_json()
        assert pending["total"] == 1
        assert completed["total"] == 1


class TestGetTask:
    def test_gets_existing_task(self, client):
        created = _post_task(client, "Find me").get_json()["task"]
        res = client.get(f"/tasks/{created['id']}")
        assert res.status_code == 200
        assert res.get_json()["task"]["title"] == "Find me"

    def test_returns_404_for_missing_task(self, client):
        res = client.get("/tasks/nonexistent-id")
        assert res.status_code == 404


class TestCompleteTask:
    def test_completes_task(self, client):
        task_id = _post_task(client, "Finish me").get_json()["task"]["id"]
        res = client.post(f"/tasks/{task_id}/complete")
        assert res.status_code == 200
        assert res.get_json()["task"]["status"] == "completed"

    def test_double_complete_returns_error(self, client):
        task_id = _post_task(client, "Done").get_json()["task"]["id"]
        client.post(f"/tasks/{task_id}/complete")
        res = client.post(f"/tasks/{task_id}/complete")
        assert res.status_code == 400


class TestDeleteTask:
    def test_deletes_task(self, client):
        task_id = _post_task(client, "Remove me").get_json()["task"]["id"]
        res = client.delete(f"/tasks/{task_id}")
        assert res.status_code == 200
        assert res.get_json()["success"] is True
        # Confirm gone
        assert client.get(f"/tasks/{task_id}").status_code == 404

    def test_deleting_nonexistent_returns_error(self, client):
        res = client.delete("/tasks/ghost-id")
        assert res.get_json()["success"] is False


class TestUpdateTask:
    def test_updates_title(self, client):
        task_id = _post_task(client, "Old title").get_json()["task"]["id"]
        res = client.patch(f"/tasks/{task_id}", json={"title": "New title"})
        assert res.status_code == 200
        assert res.get_json()["task"]["title"] == "New title"

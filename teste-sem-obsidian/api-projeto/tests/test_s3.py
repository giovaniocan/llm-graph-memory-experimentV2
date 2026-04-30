from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def test_delete_task():
    created = client.post("/tasks", json={"title": "Excluir"})
    task_id = created.json()["id"]

    response = client.delete(f"/tasks/{task_id}")
    assert response.status_code == 204
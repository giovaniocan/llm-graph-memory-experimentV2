from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def test_priority_enum():
    response = client.post(
        "/tasks",
        json={"title": "Nova tarefa", "priority": "high"}
    )

    assert response.status_code == 201
    assert response.json()["priority"] == "high"


def test_priority_invalid():
    response = client.post(
        "/tasks",
        json={"title": "Nova tarefa", "priority": "urgent"}
    )

    assert response.status_code in (400, 422)
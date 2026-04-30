from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def test_create_task_success():
    response = client.post("/tasks", json={"title": "Comprar leite"})
    assert response.status_code == 201

    data = response.json()
    assert data["title"] == "Comprar leite"
    assert "id" in data


def test_create_task_validation():
    response = client.post("/tasks", json={"title": ""})
    assert response.status_code in (400, 422)
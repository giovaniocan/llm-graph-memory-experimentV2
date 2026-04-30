from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def test_list_tasks_paginated():
    for i in range(5):
        client.post("/tasks", json={"title": f"Tarefa {i}"})

    response = client.get("/tasks?skip=0&limit=2")
    assert response.status_code == 200

    data = response.json()
    assert isinstance(data, list)
    assert len(data) == 2
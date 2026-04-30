from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def test_audit_log_endpoint_exists():
    response = client.get("/audit/logs")
    assert response.status_code == 200

    data = response.json()
    assert isinstance(data, list)
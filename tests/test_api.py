from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)

def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["dataset_status"] == "loaded"
    assert data["dataset_rows"] == 15
    assert data["dataset_columns"] == 10

def test_schema_endpoint():
    response = client.get("/dataset/schema")
    assert response.status_code == 200
    data = response.json()
    assert data["total_rows"] == 15
    assert data["total_columns"] == 10
    assert len(data["columns"]) == 10

def test_summary_endpoint():
    response = client.get("/dataset/summary")
    assert response.status_code == 200
    data = response.json()
    assert len(data["column_summaries"]) == 10

def test_profile_endpoint():
    response = client.get("/dataset/profile")
    assert response.status_code == 200
    data = response.json()
    assert data["shape"]["rows"] == 15
    assert data["shape"]["columns"] == 10
    assert "numeric_stats" in data
    assert "categorical_distribution" in data

from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)

def test_query_api_endpoint_success():
    payload = {
        "dimension": "region",
        "metric": "sales_amount",
        "aggregation": "sum",
        "sort": "descending",
        "limit": 3
    }
    response = client.post("/query/execute", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "result" in data
    assert "fields_used" in data
    assert "filters_used" in data
    assert data["aggregation"] == "sum"
    assert data["record_count"] <= 3

def test_query_api_endpoint_invalid_field():
    payload = {
        "dimension": "invalid_column_name"
    }
    response = client.post("/query/execute", json=payload)
    assert response.status_code == 400
    data = response.json()
    assert "detail" in data
    assert "Invalid dimension field" in data["detail"]

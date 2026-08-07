import pytest
from backend.agents.prediction_agent import PredictionAgent
from backend.ml.trainer import train_and_save_ml_subsystem

def test_prediction_agent_risk_and_anomalies():
    # Ensure models are trained
    train_and_save_ml_subsystem()

    agent = PredictionAgent()
    records = [
        {"transaction_id": "TXN-9001", "sales_amount": 15000.0, "quantity": 10, "discount_pct": 0.05, "customer_satisfaction": 4.8, "region": "North America", "product_category": "Enterprise Software"},
        {"transaction_id": "TXN-9002", "sales_amount": 95000.0, "quantity": 100, "discount_pct": 0.30, "customer_satisfaction": 1.5, "region": "Middle East", "product_category": "Hardware Solutions"}
    ]

    # Test Risk Classification
    risk_res = agent.predict_risk(records)
    assert risk_res["status"] == "SUCCESS"
    assert len(risk_res["predictions"]) == 2
    assert "return_risk_probability" in risk_res["predictions"][0]

    # Test Anomaly Detection
    anomaly_res = agent.detect_anomalies()
    assert anomaly_res["status"] == "SUCCESS"
    assert "anomalies_found" in anomaly_res

    # Test Metadata
    meta = agent.get_model_metadata()
    assert "returns_classifier" in meta
    assert "anomaly_detector" in meta

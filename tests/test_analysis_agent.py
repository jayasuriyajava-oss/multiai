import pytest
import pandas as pd
from backend.analytics.statistical_calculator import StatisticalCalculator
from backend.agents.analysis_agent import AnalysisAgent
from backend.schemas.analysis import AnalysisRequest
from backend.agents.orchestrator import OrchestratorAgent

@pytest.fixture
def sample_df():
    data = [
        {"product_category": "Enterprise Software", "region": "North America", "sales_amount": 15000.0, "quantity": 10, "discount_pct": 0.05, "returns_flag": False, "customer_satisfaction": 4.8, "transaction_date": "2024-01-15"},
        {"product_category": "Cloud Infrastructure", "region": "Europe", "sales_amount": 42000.5, "quantity": 25, "discount_pct": 0.10, "returns_flag": False, "customer_satisfaction": 4.5, "transaction_date": "2024-01-16"},
        {"product_category": "Cybersecurity", "region": "Asia-Pacific", "sales_amount": 28500.0, "quantity": 15, "discount_pct": 0.00, "returns_flag": True, "customer_satisfaction": 3.2, "transaction_date": "2024-01-18"},
        {"product_category": "Hardware Solutions", "region": "North America", "sales_amount": 8500.75, "quantity": 5, "discount_pct": 0.02, "returns_flag": False, "customer_satisfaction": 4.1, "transaction_date": "2024-01-20"},
        {"product_category": "Enterprise Software", "region": "Latin America", "sales_amount": 19200.0, "quantity": 12, "discount_pct": 0.08, "returns_flag": False, "customer_satisfaction": 4.9, "transaction_date": "2024-01-22"},
    ]
    return pd.DataFrame(data)

def test_descriptive_statistics(sample_df):
    res = StatisticalCalculator.descriptive_statistics(sample_df, "sales_amount")
    assert res.method == "descriptive_statistics"
    assert res.result["count"] == 5
    assert res.result["mean"] > 0

def test_rankings(sample_df):
    res = StatisticalCalculator.rankings(sample_df, "product_category", "sales_amount")
    assert res.method == "rankings"
    assert len(res.result["rankings"]) > 0
    assert res.result["rankings"][0]["rank"] == 1

def test_percentage_change(sample_df):
    res = StatisticalCalculator.percentage_change(sample_df, "transaction_date", "sales_amount")
    assert res.method == "percentage_change"
    assert "percentage_change_pct" in res.result

def test_kpi_deviation(sample_df):
    res = StatisticalCalculator.kpi_deviation(sample_df, "sales_amount", 20000.0)
    assert res.method == "kpi_deviation"
    assert "percentage_deviation" in res.result

def test_correlation_analysis_causation_limitation(sample_df):
    res = StatisticalCalculator.correlation_analysis(sample_df, "sales_amount", "customer_satisfaction")
    assert res.method == "correlation_analysis"
    assert "DOES NOT imply or prove physical causation" in res.limitations

def test_risk_distribution(sample_df):
    res = StatisticalCalculator.risk_distribution(sample_df)
    assert res.method == "risk_distribution"
    assert "high_risk" in res.result

def test_anomaly_summary(sample_df):
    res = StatisticalCalculator.anomaly_summary(sample_df, "sales_amount")
    assert res.method == "anomaly_summary"
    assert "anomalies_detected" in res.result

def test_root_cause_candidates(sample_df):
    res = StatisticalCalculator.root_cause_candidates(sample_df, "sales_amount", "product_category")
    assert res.method == "root_cause_candidates"
    assert "top_root_cause_candidates" in res.result

def test_analysis_agent():
    agent = AnalysisAgent()
    req = AnalysisRequest(metric="sales_amount", dimension="product_category")
    res = agent.analyze(req)
    assert len(res.findings) > 0
    assert res.record_count > 0

def test_orchestrator_analysis_integration():
    orchestrator = OrchestratorAgent()
    res = orchestrator.execute("Which product category has the highest sales amount?")
    assert "analysis" in res
    assert len(res["analysis"]["findings"]) > 0

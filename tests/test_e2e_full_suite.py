import pytest
import pandas as pd
from backend.agents.orchestrator import OrchestratorAgent
from backend.data.dataset_repo import CSVDatasetRepository

@pytest.fixture
def orchestrator():
    return OrchestratorAgent()

@pytest.fixture
def dataset_df():
    repo = CSVDatasetRepository()
    return repo.get_dataframe()


def test_01_simple_retrieval(orchestrator, dataset_df):
    question = "What is the record ENT-0000001?"
    res = orchestrator.process_query(question)
    assert res["status"] in ("SUCCESS", "UNSUPPORTED")
    assert res["result_summary"] is not None


def test_02_aggregation_total_revenue(orchestrator, dataset_df):
    question = "What is the total revenue impact across all records?"
    res = orchestrator.process_query(question)
    assert res["status"] == "SUCCESS"
    assert len(res["data"]) > 0


def test_03_rankings_department_by_revenue(orchestrator, dataset_df):
    question = "Which department has the highest total revenue impact?"
    res = orchestrator.process_query(question)
    assert res["status"] == "SUCCESS"
    top_dept = dataset_df.groupby("Department")["Revenue_Impact_USD"].sum().idxmax()
    assert top_dept in str(res)


def test_04_filters_finance_high_risk(orchestrator, dataset_df):
    question = "What are the records in Finance with high risk level?"
    res = orchestrator.process_query(question)
    assert res["status"] == "SUCCESS"
    assert len(res["data"]) > 0


def test_05_department_comparison(orchestrator, dataset_df):
    question = "Compare total revenue impact between Finance and IT."
    res = orchestrator.process_query(question)
    assert res["status"] == "SUCCESS"
    assert res["result_summary"] is not None


def test_06_business_unit_revenue_comparison(orchestrator, dataset_df):
    question = "How does North America compare to Europe in cost savings potential?"
    res = orchestrator.process_query(question)
    assert res["status"] == "SUCCESS"
    assert res["result_summary"] is not None


def test_07_region_avg_processing_time(orchestrator, dataset_df):
    question = "Which region generated the highest average processing time?"
    res = orchestrator.process_query(question)
    assert res["status"] == "SUCCESS"


def test_08_risk_level_distribution(orchestrator, dataset_df):
    question = "Which business unit has the most high risk cases?"
    res = orchestrator.process_query(question)
    assert res["status"] == "SUCCESS"


def test_09_kpi_comparison(orchestrator, dataset_df):
    question = "Compare KPI current values with KPI target values."
    res = orchestrator.process_query(question)
    assert res["status"] == "SUCCESS"


def test_10_anomaly_analysis(orchestrator, dataset_df):
    question = "Show anomaly distribution by department."
    res = orchestrator.process_query(question)
    assert res["status"] == "SUCCESS"


def test_11_processing_time_analysis(orchestrator, dataset_df):
    question = "Which department has the longest average processing time?"
    res = orchestrator.process_query(question)
    assert res["status"] == "SUCCESS"


def test_12_revenue_impact_analysis(orchestrator, dataset_df):
    question = "Which region has the largest total revenue impact?"
    res = orchestrator.process_query(question)
    assert res["status"] == "SUCCESS"


def test_13_human_review_analysis(orchestrator, dataset_df):
    question = "Which records require human review?"
    res = orchestrator.process_query(question)
    assert res["status"] in ("SUCCESS", "UNSUPPORTED")


def test_14_unsupported_question_handling(orchestrator):
    question = "What is the CEO salary?"
    res = orchestrator.process_query(question)
    assert res["status"] == "UNSUPPORTED"
    assert "Insufficient data available" in res["result_summary"] or "not available" in res["result_summary"].lower()


def test_15_unsupported_out_of_scope(orchestrator):
    question = "What is the stock price of Google?"
    res = orchestrator.process_query(question)
    assert res["status"] == "UNSUPPORTED"

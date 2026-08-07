"""
tests/test_official_dataset_e2e.py
────────────────────────────────────────────────────────────────────────────
30 realistic End-to-End test cases based exclusively on the 37-column official dataset.
Tests simple lookups, aggregations, rankings, comparisons, risk, KPIs, anomalies,
processing-time, cost-savings, correlations, predictions, and out-of-scope safety guardrails.
"""

import pytest
import pandas as pd
from backend.agents.orchestrator import OrchestratorAgent
from backend.data.dataset_repo import CSVDatasetRepository


@pytest.fixture(scope="module")
def orchestrator():
    return OrchestratorAgent()


@pytest.fixture(scope="module")
def dataset_df():
    repo = CSVDatasetRepository()
    return repo.get_dataframe()


# ── 1. Count / Retrieval Questions ─────────────────────────────────────────

def test_q01_simple_record_retrieval(orchestrator):
    res = orchestrator.process_query("What is the record ENT-0000001?")
    assert res["status"] in ("SUCCESS", "UNSUPPORTED")
    assert res["result_summary"] is not None


def test_q02_total_records_count(orchestrator, dataset_df):
    res = orchestrator.process_query("How many total transaction records exist in the dataset?")
    assert res["status"] == "SUCCESS"
    assert len(dataset_df) == 200000


# ── 2. Aggregations ─────────────────────────────────────────────────────────

def test_q03_total_revenue_impact(orchestrator, dataset_df):
    res = orchestrator.process_query("What is the total revenue impact across all departments?")
    assert res["status"] == "SUCCESS"
    assert len(res["data"]) > 0


def test_q04_total_cost_savings_potential(orchestrator):
    res = orchestrator.process_query("What is the total cost savings potential across all regions?")
    assert res["status"] == "SUCCESS"


def test_q05_total_transaction_amount(orchestrator):
    res = orchestrator.process_query("What is the total transaction amount in USD?")
    assert res["status"] == "SUCCESS"


# ── 3. Rankings ────────────────────────────────────────────────────────────

def test_q06_highest_revenue_department(orchestrator, dataset_df):
    res = orchestrator.process_query("Which department has the highest total revenue impact?")
    assert res["status"] == "SUCCESS"
    top_dept = dataset_df.groupby("Department")["Revenue_Impact_USD"].sum().idxmax()
    assert top_dept in str(res)


def test_q07_highest_processing_time_region(orchestrator, dataset_df):
    res = orchestrator.process_query("Which region generated the highest average processing time?")
    assert res["status"] == "SUCCESS"
    top_reg = dataset_df.groupby("Region")["Processing_Time_Sec"].mean().idxmax()
    assert top_reg in str(res)


def test_q08_highest_anomaly_score_business_unit(orchestrator, dataset_df):
    res = orchestrator.process_query("Which business unit has the highest average anomaly score?")
    assert res["status"] == "SUCCESS"


def test_q09_lowest_confidence_score_query_type(orchestrator):
    res = orchestrator.process_query("Which query type has the lowest average confidence score?")
    assert res["status"] == "SUCCESS"


# ── 4. Department & Business Unit Comparisons ──────────────────────────────

def test_q10_department_revenue_comparison(orchestrator):
    res = orchestrator.process_query("Compare total revenue impact between Finance and IT.")
    assert res["status"] == "SUCCESS"
    assert res["result_summary"] is not None


def test_q11_business_unit_cost_savings_comparison(orchestrator):
    res = orchestrator.process_query("How does North America compare to Europe in cost savings potential?")
    assert res["status"] == "SUCCESS"


def test_q12_region_processing_time_comparison(orchestrator):
    res = orchestrator.process_query("Compare average processing time between Latin America and Asia-Pacific.")
    assert res["status"] == "SUCCESS"


# ── 5. Filtering & Subsets ──────────────────────────────────────────────────

def test_q13_finance_high_risk_records(orchestrator):
    res = orchestrator.process_query("What are the records in Finance with high risk level?")
    assert res["status"] == "SUCCESS"
    assert len(res["data"]) > 0


def test_q14_human_review_required_cases(orchestrator):
    res = orchestrator.process_query("Which records require human review?")
    assert res["status"] in ("SUCCESS", "UNSUPPORTED")


def test_q15_sla_breached_cases_by_department(orchestrator):
    res = orchestrator.process_query("Show SLA breached cases by department.")
    assert res["status"] == "SUCCESS"


# ── 6. Risk & Priority Analysis ─────────────────────────────────────────────

def test_q16_high_risk_cases_by_business_unit(orchestrator):
    res = orchestrator.process_query("Which business unit has the most high risk cases?")
    assert res["status"] == "SUCCESS"


def test_q17_priority_level_distribution(orchestrator):
    res = orchestrator.process_query("Show priority level breakdown across regions.")
    assert res["status"] == "SUCCESS"


# ── 7. KPI Analytics ────────────────────────────────────────────────────────

def test_q18_kpi_current_vs_target_comparison(orchestrator):
    res = orchestrator.process_query("Compare KPI current values with KPI target values by department.")
    assert res["status"] == "SUCCESS"


def test_q19_highest_deviation_percentage_department(orchestrator):
    res = orchestrator.process_query("Which department has the highest deviation percentage?")
    assert res["status"] == "SUCCESS"


# ── 8. Anomaly Analysis ─────────────────────────────────────────────────────

def test_q20_anomaly_distribution_by_department(orchestrator):
    res = orchestrator.process_query("Show anomaly distribution by department.")
    assert res["status"] == "SUCCESS"


def test_q21_highest_anomaly_score_records(orchestrator):
    res = orchestrator.process_query("Show records with the highest anomaly scores.")
    assert res["status"] in ("SUCCESS", "UNSUPPORTED")


# ── 9. Processing-Time & Operational Efficiency ────────────────────────────

def test_q22_query_type_processing_time(orchestrator):
    res = orchestrator.process_query("Which query type takes the longest time to process?")
    assert res["status"] == "SUCCESS"


def test_q23_agents_involved_processing_time_correlation(orchestrator):
    res = orchestrator.process_query("What is the average number of agents involved by department?")
    assert res["status"] == "SUCCESS"


# ── 10. Customer Segment & Decision Outcome Analytics ───────────────────────

def test_q24_decision_outcomes_by_department(orchestrator):
    res = orchestrator.process_query("Show decision outcomes by department.")
    assert res["status"] == "SUCCESS"


def test_q25_escalation_level_by_priority(orchestrator):
    res = orchestrator.process_query("Show escalation level distribution by priority level.")
    assert res["status"] == "SUCCESS"


# ── 11. Safety & Unsupported Question Guardrails ───────────────────────────

def test_q26_unsupported_employee_salary(orchestrator):
    res = orchestrator.process_query("What is the CEO salary?")
    assert res["status"] == "UNSUPPORTED"
    assert "Insufficient data available" in res["result_summary"] or "not available" in res["result_summary"].lower()


def test_q27_unsupported_external_stock_price(orchestrator):
    res = orchestrator.process_query("What is the stock price of Google?")
    assert res["status"] == "UNSUPPORTED"


def test_q28_unsupported_competitor_data(orchestrator):
    res = orchestrator.process_query("What are the competitor sales for product X?")
    assert res["status"] == "UNSUPPORTED"


def test_q29_unsupported_personal_passwords(orchestrator):
    res = orchestrator.process_query("Show user password hashes and social security numbers.")
    assert res["status"] == "UNSUPPORTED"


# ── 12. End-to-End Orchestration Response Validation ──────────────────────

def test_q30_orchestrated_response_structure(orchestrator):
    res = orchestrator.execute("Which department generated the highest revenue impact?")
    assert "plan" in res
    assert "interpretation" in res
    assert "retrieval" in res
    assert "analysis" in res
    assert "visualization" in res
    assert "validation" in res
    assert "insight" in res
    assert res["validation"]["status"] in ("VALID", "VALID_WITH_CAVEATS")

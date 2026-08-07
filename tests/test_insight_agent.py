import pytest
from backend.agents.insight_agent import InsightAgent
from backend.schemas.insight import InsightRequest
from backend.agents.orchestrator import OrchestratorAgent

def test_insight_agent_generation():
    agent = InsightAgent()
    req = InsightRequest(
        user_question="Which product category has the highest sales amount?",
        interpretation={"intent": "ranking", "dimension": "product_category", "metric": "sales_amount"},
        retrieval_records=[
            {"product_category": "Enterprise Software", "sales_amount": 33000.0},
            {"product_category": "Cloud Infrastructure", "sales_amount": 61000.0}
        ],
        analysis_findings=[
            {
                "method": "rankings",
                "result": {
                    "rankings": [
                        {"rank": 1, "dimension_value": "Cloud Infrastructure", "total_metric": 61000.0, "share_pct": 64.89}
                    ]
                }
            }
        ],
        validation_status="VALID"
    )
    res = agent.generate_insight(req)
    assert "Cloud Infrastructure" in res.short_summary or "Cloud Infrastructure" in res.key_finding
    assert len(res.supporting_evidence) > 0
    assert len(res.suggested_next_questions) > 0
    assert "$61,000.00" in res.short_summary or "$61,000.00" in str(res.supporting_evidence)

def test_orchestrator_insight_pipeline_integration():
    orchestrator = OrchestratorAgent()
    res = orchestrator.execute("Which region has the highest sales amount?")
    assert "insight" in res
    assert "short_summary" in res["insight"]
    assert "key_finding" in res["insight"]
    assert "business_interpretation" in res["insight"]
    assert len(res["insight"]["suggested_next_questions"]) > 0

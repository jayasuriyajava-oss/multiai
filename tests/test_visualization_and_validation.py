import pytest
from backend.agents.visualization_agent import VisualizationAgent
from backend.schemas.visualization import VisualizationRequest
from backend.agents.validator_agent import ValidatorAgent
from backend.schemas.validation import ValidationRequest
from backend.agents.orchestrator import OrchestratorAgent

def test_visualization_agent_bar_chart():
    agent = VisualizationAgent()
    req = VisualizationRequest(dimension="product_category", metric="sales_amount", intent="ranking")
    res = agent.generate_chart(req)
    assert res.chart_type == "bar"
    assert len(res.chart_spec.data) > 0

def test_visualization_agent_line_chart():
    agent = VisualizationAgent()
    req = VisualizationRequest(dimension="transaction_date", metric="sales_amount", intent="trend")
    res = agent.generate_chart(req)
    assert res.chart_type == "line"

def test_visualization_agent_scatter_plot():
    agent = VisualizationAgent()
    req = VisualizationRequest(metric="sales_amount", secondary_metric="customer_satisfaction", intent="relationship")
    res = agent.generate_chart(req)
    assert res.chart_type == "scatter"

def test_validator_agent_valid():
    agent = ValidatorAgent()
    req = ValidationRequest(
        proposed_answer="Enterprise Software generated highest sales_amount.",
        referenced_columns=["product_category", "sales_amount"]
    )
    res = agent.validate(req)
    assert res.status == "VALID"
    assert res.evidence.confidence_score > 0.9

def test_validator_agent_reject_hallucinated_column():
    agent = ValidatorAgent()
    req = ValidationRequest(
        proposed_answer="Gallactic revenues increased",
        referenced_columns=["galactic_revenue_col"]
    )
    res = agent.validate(req)
    assert res.status == "REJECTED"
    assert "REJECTED" in res.final_answer

def test_validator_agent_causation_caveat():
    agent = ValidatorAgent()
    req = ValidationRequest(
        proposed_answer="High discount causes low customer satisfaction directly",
        referenced_columns=["discount_pct", "customer_satisfaction"]
    )
    res = agent.validate(req)
    assert res.status == "VALID_WITH_CAVEATS"
    assert len(res.checks_failed) > 0

def test_orchestrator_full_pipeline():
    orchestrator = OrchestratorAgent()
    res = orchestrator.execute("Which region has the highest sales amount?")
    assert "plan" in res
    assert "retrieval" in res
    assert "analysis" in res
    assert "visualization" in res
    assert "validation" in res
    assert res["validation"]["status"] in ["VALID", "VALID_WITH_CAVEATS"]

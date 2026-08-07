import pytest
from backend.agents.validator_agent import ValidatorAgent
from backend.schemas.validation import ValidationRequest

def test_validator_valid_answer():
    agent = ValidatorAgent()
    req = ValidationRequest(
        proposed_answer="North America generated 15000.0 sales_amount.",
        referenced_columns=["region", "sales_amount"],
        analysis_findings=[
            {
                "method": "descriptive_statistics",
                "result": {"sum": 15000.0, "count": 1}
            }
        ]
    )
    res = agent.validate(req)
    assert res.status in ["VALID", "VALID_WITH_CAVEATS"]
    assert res.evidence.confidence_score > 0.9
    assert res.evidence.data_source == "enterprise_dataset.csv"

def test_validator_reject_hallucinated_column():
    agent = ValidatorAgent()
    req = ValidationRequest(
        proposed_answer="Dark matter sales increased",
        referenced_columns=["dark_matter_col"]
    )
    res = agent.validate(req)
    assert res.status == "REJECTED"
    assert "REJECTED" in res.final_answer
    assert len(res.checks_failed) > 0

def test_validator_causation_guardrail():
    agent = ValidatorAgent()
    req = ValidationRequest(
        proposed_answer="High discount directly caused customer satisfaction to drop",
        referenced_columns=["discount_pct", "customer_satisfaction"]
    )
    res = agent.validate(req)
    assert res.status == "VALID_WITH_CAVEATS"
    assert any("causation" in f.lower() for f in res.checks_failed)
    assert "Guardrail Note" in res.final_answer

def test_validator_prediction_labeling():
    agent = ValidatorAgent()
    req = ValidationRequest(
        proposed_answer="Forecasted sales_amount for next quarter is 50000",
        referenced_columns=["sales_amount"],
        is_prediction=True
    )
    res = agent.validate(req)
    assert res.status in ["VALID", "VALID_WITH_CAVEATS"]
    assert "Prediction explicitly labeled as future estimation" in res.checks_passed

def test_validator_evidence_metadata_generation():
    agent = ValidatorAgent()
    req = ValidationRequest(
        proposed_answer="Enterprise Software top category",
        referenced_columns=["product_category"]
    )
    res = agent.validate(req)
    assert res.evidence.data_source == "enterprise_dataset.csv"
    assert "product_category" in res.evidence.fields_used
    assert res.evidence.calculation_method == "deterministic_python"

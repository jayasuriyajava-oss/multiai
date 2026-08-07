import pytest
from backend.agents.data_retrieval import DataRetrievalAgent
from backend.agents.orchestrator import OrchestratorAgent
from backend.schemas.query import StructuredQuery, FilterCondition

def test_data_retrieval_agent_direct_structured_query():
    agent = DataRetrievalAgent()
    query = StructuredQuery(
        dimension="region",
        metric="sales_amount",
        aggregation="sum",
        sort=[{"field": "sales_amount", "direction": "desc"}]
    )
    result = agent.retrieve(query)
    assert result.row_count > 0
    assert "region" in result.fields_used
    assert "sales_amount" in result.fields_used
    assert result.source == "enterprise_dataset.csv"
    assert len(result.records) > 0

def test_data_retrieval_agent_natural_language_question():
    agent = DataRetrievalAgent()
    result = agent.retrieve("Which region has the highest sales amount?")
    assert result.row_count > 0
    assert "region" in result.fields_used
    assert "sales_amount" in result.fields_used

def test_data_retrieval_agent_insufficient_data():
    agent = DataRetrievalAgent()
    with pytest.raises(ValueError, match="INSUFFICIENT_DATA"):
        agent.retrieve("What is the average profit margin of unlisted galactic companies?")

def test_orchestrator_pipeline_integration():
    orchestrator = OrchestratorAgent()
    res = orchestrator.execute("Which region has the highest sales amount?")
    assert "plan" in res
    assert "interpretation" in res
    assert "retrieval" in res
    assert res["retrieval"]["row_count"] > 0

import pytest
from backend.analytics.query_engine import QueryEngine
from backend.schemas.query import StructuredQuery, FilterCondition, SortCondition

def test_query_engine_filtering_and_sorting():
    engine = QueryEngine()
    query = StructuredQuery(
        filters=[FilterCondition(field="region", operator="eq", value="North America")],
        sort=[SortCondition(field="sales_amount", direction="desc")],
        metric="sales_amount"
    )
    response = engine.execute_query(query)
    
    assert response.record_count > 0
    assert "region" in response.fields_used
    assert "sales_amount" in response.fields_used
    
    # Verify all returned rows belong to North America
    for row in response.result:
        assert row["region"] == "North America"

def test_query_engine_grouping_and_aggregation():
    engine = QueryEngine()
    query = StructuredQuery(
        dimension="product_category",
        metric="sales_amount",
        aggregation="sum",
        sort=[SortCondition(field="sales_amount", direction="desc")],
        limit=5
    )
    response = engine.execute_query(query)
    
    assert response.aggregation == "sum"
    assert len(response.result) <= 5
    assert "product_category" in response.fields_used
    assert "sales_amount" in response.fields_used
    
    # Check descending sort order of sales_amount
    amounts = [r["sales_amount"] for r in response.result]
    assert amounts == sorted(amounts, reverse=True)

def test_query_engine_top_n_department_comparison():
    engine = QueryEngine()
    query = StructuredQuery(
        dimension="region",
        metric="sales_amount",
        aggregation="average",
        limit=3
    )
    response = engine.execute_query(query)
    
    assert response.record_count <= 3
    assert response.aggregation == "mean"

def test_query_engine_invalid_field_rejection():
    engine = QueryEngine()
    query = StructuredQuery(
        dimension="non_existent_column",
        metric="sales_amount"
    )
    with pytest.raises(ValueError, match="Invalid dimension field"):
        engine.execute_query(query)

def test_query_engine_date_filtering():
    engine = QueryEngine()
    query = StructuredQuery(
        filters=[
            FilterCondition(field="transaction_date", operator="gte", value="2024-02-01"),
            FilterCondition(field="transaction_date", operator="lte", value="2024-02-28")
        ],
        dimension="product_category",
        metric="quantity",
        aggregation="sum"
    )
    response = engine.execute_query(query)
    assert response.record_count > 0
    assert "transaction_date" in response.fields_used

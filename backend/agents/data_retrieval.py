from typing import List, Dict, Any, Optional, Union
from pydantic import BaseModel, Field

from backend.analytics.query_engine import QueryEngine
from backend.schemas.query import StructuredQuery, FilterCondition, SortCondition, AggregationCondition
from backend.schemas.query_interpretation import QueryInterpretation
from backend.agents.query_understanding import QueryUnderstandingAgent

class RetrievalResultResponse(BaseModel):
    """Output format required by Phase 6 for Data Retrieval Agent."""
    records: List[Dict[str, Any]] = Field(..., description="Records or grouped aggregated results")
    fields_used: List[str] = Field(..., description="Columns used in retrieval")
    filters_used: List[Dict[str, Any]] = Field(default_factory=list, description="Filters applied")
    row_count: int = Field(..., description="Number of rows returned")
    source: str = Field(..., description="Data source name")
    dataset_version: str = Field(..., description="Version of dataset")
    aggregation: Optional[Union[str, Dict[str, Any]]] = Field(None, description="Details of aggregation executed")

class DataRetrievalAgent:
    """Data Retrieval Agent executing safe dataset queries derived from Query Understanding."""

    def __init__(self, query_engine: Optional[QueryEngine] = None, understanding_agent: Optional[QueryUnderstandingAgent] = None):
        self.query_engine = query_engine or QueryEngine()
        self.understanding_agent = understanding_agent or QueryUnderstandingAgent()

    def map_interpretation_to_structured_query(self, interpretation: Dict[str, Any]) -> StructuredQuery:
        """Translates QueryInterpretation format into safe StructuredQuery object."""
        dimension = interpretation.get("dimension")
        metric = interpretation.get("metric")
        agg = interpretation.get("aggregation")
        
        aggregations = []
        if metric and agg:
            aggregations.append(AggregationCondition(metric=metric, aggregation=agg))

        filters = []
        for f in interpretation.get("filters", []):
            if isinstance(f, dict) and f.get("field") and f.get("operator") and "value" in f:
                # Ignore wildcard placeholder filters
                if f.get("value") != "*":
                    filters.append(FilterCondition(
                        field=f["field"],
                        operator=f["operator"],
                        value=f["value"]
                    ))

        sort = []
        sorting_order = interpretation.get("sorting")
        if sorting_order and (metric or dimension):
            sort_field = metric or dimension
            sort.append(SortCondition(field=sort_field, direction=sorting_order))

        group_by = [dimension] if dimension else []

        limit = 10 if interpretation.get("intent") == "ranking" else None

        return StructuredQuery(
            dimension=dimension,
            metric=metric,
            aggregation=agg,
            filters=filters,
            sort=sort,
            group_by=group_by,
            limit=limit
        )

    def retrieve(self, query_input: Any) -> RetrievalResultResponse:
        """Executes retrieval based on user natural language question, interpretation dict, or StructuredQuery."""
        if isinstance(query_input, str):
            interpretation = self.understanding_agent.parse(query_input)
            if isinstance(interpretation, dict) and interpretation.get("status") == "INSUFFICIENT_DATA":
                raise ValueError("INSUFFICIENT_DATA: Could not map natural language question to dataset schema.")
            query_obj = self.map_interpretation_to_structured_query(interpretation)
        elif isinstance(query_input, dict):
            if query_input.get("status") == "INSUFFICIENT_DATA":
                raise ValueError("INSUFFICIENT_DATA: Cannot execute retrieval on incomplete query interpretation.")
            query_obj = self.map_interpretation_to_structured_query(query_input)
        elif isinstance(query_input, StructuredQuery):
            query_obj = query_input
        else:
            raise ValueError("Unsupported input format for DataRetrievalAgent")

        # Execute safely using QueryEngine (never arbitrary python)
        engine_result = self.query_engine.execute_query(query_obj)

        return RetrievalResultResponse(
            records=engine_result.result,
            fields_used=engine_result.fields_used,
            filters_used=engine_result.filters_used,
            row_count=engine_result.record_count,
            source=engine_result.data_source,
            dataset_version=engine_result.dataset_version,
            aggregation=engine_result.aggregation
        )

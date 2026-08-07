from typing import List, Optional, Literal, Dict, Any
from pydantic import BaseModel, Field

class FilterSpec(BaseModel):
    """A single filter condition extracted from the question."""
    field: str = Field(..., description="Column name to filter on")
    operator: Literal["eq", "ne", "gt", "gte", "lt", "lte", "in", "nin", "contains"] = Field(..., description="Comparison operator")
    value: Any = Field(..., description="Value to compare against")

class QueryInterpretation(BaseModel):
    """Structured representation of a natural‑language data query."""
    intent: Literal["ranking", "filter", "trend", "comparison", "aggregation", "visualization", "prediction"] = Field(..., description="High‑level purpose of the query")
    dimension: Optional[str] = Field(None, description="Column used for grouping / categorization")
    metric: Optional[str] = Field(None, description="Numeric column to aggregate")
    aggregation: Optional[Literal["sum", "avg", "min", "max", "count", "median", "std"]] = Field(None, description="Aggregation function to apply")
    filters: List[FilterSpec] = Field(default_factory=list, description="Filter conditions extracted from the question")
    time_period: Optional[Dict[str, str]] = Field(None, description="Temporal window, e.g., {\"start\": \"2024-01-01\", \"end\": \"2024-12-31\"}")
    comparison: Optional[Dict[str, Any]] = Field(None, description="Details for comparison queries (e.g., two dimensions)")
    sorting: Optional[Literal["asc", "desc"]] = Field(None, description="Sorting order for ranking queries")
    visualization: Optional[bool] = Field(False, description="True if the user asked for a chart or visual output")
    prediction: Optional[bool] = Field(False, description="True if forecasting was requested")
    raw_question: str = Field(..., description="Original user question string")

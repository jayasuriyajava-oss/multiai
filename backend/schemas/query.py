from typing import List, Dict, Any, Optional, Union
from pydantic import BaseModel, Field, field_validator

class FilterCondition(BaseModel):
    """A single filter condition applied to a column."""
    field: str = Field(..., description="Column name to filter on")
    operator: str = Field("eq", description="Comparison operator: eq, ne, gt, gte, lt, lte, in, nin, contains")
    value: Any = Field(..., description="Value to compare against")

    @field_validator("operator")
    @classmethod
    def check_operator(cls, v: str) -> str:
        allowed = {"eq", "ne", "gt", "gte", "lt", "lte", "in", "nin", "contains", "between"}
        if v.lower() not in allowed:
            raise ValueError(f"Unsupported operator: {v}")
        return v.lower()

class SortCondition(BaseModel):
    field: str = Field(..., description="Column name to sort by")
    direction: str = Field("asc", description="Sort direction: asc or desc")

class AggregationCondition(BaseModel):
    metric: str = Field(..., description="Column to aggregate")
    aggregation: str = Field("sum", description="Aggregation function: sum, avg, count, min, max, median, std")

class StructuredQuery(BaseModel):
    dimension: Optional[str] = Field(None, description="Primary grouping dimension")
    metric: Optional[str] = Field(None, description="Primary numeric metric")
    aggregation: Optional[str] = Field(None, description="Primary aggregation type")
    filters: Optional[List[FilterCondition]] = Field(default_factory=list, description="List of filter conditions")
    sort: Optional[Union[str, List[SortCondition]]] = Field(default_factory=list, description="Sorting specifications")
    group_by: Optional[List[str]] = Field(default_factory=list, description="Columns to group by")
    limit: Optional[int] = Field(None, ge=1, description="Maximum number of rows to return")
    offset: Optional[int] = Field(0, ge=0, description="Pagination offset")

    @field_validator("sort", mode="before")
    @classmethod
    def convert_sort(cls, v: Any) -> Any:
        if isinstance(v, str):
            # Convert string like "descending" or "desc" or "asc" to empty list or let QueryEngine handle sorting
            return []
        return v

class QueryResultResponse(BaseModel):
    result: List[Dict[str, Any]] = Field(..., description="Rows returned by the query")
    fields_used: List[str] = Field(..., description="Columns that appear in the result")
    filters_used: List[Dict[str, Any]] = Field(default_factory=list, description="Filters applied")
    aggregation: Optional[Union[str, Dict[str, Any]]] = Field(None, description="Aggregation details if applied")
    record_count: int = Field(..., description="Total rows after filters")
    data_source: str = Field(..., description="Identifier of the dataset source")
    dataset_version: str = Field(..., description="Version or hash of the dataset used")

# Alias for backwards compatibility
QueryResult = QueryResultResponse
SortOption = SortCondition
Aggregation = AggregationCondition

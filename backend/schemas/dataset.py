from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field

class ColumnSchema(BaseModel):
    name: str
    dtype: str
    inferred_type: str  # numeric, categorical, datetime, boolean, text
    nullable: bool
    null_count: int
    null_percentage: float
    unique_values_count: int

class SchemaResponse(BaseModel):
    dataset_name: str
    total_rows: int
    total_columns: int
    columns: List[ColumnSchema]
    column_categories: Dict[str, List[str]]  # numeric, categorical, datetime, boolean, text

class ColumnSummary(BaseModel):
    name: str
    inferred_type: str
    count: int
    missing: int
    unique: int
    sample_values: List[Any]
    stats: Optional[Dict[str, Any]] = None

class SummaryResponse(BaseModel):
    dataset_name: str
    total_rows: int
    total_columns: int
    column_summaries: List[ColumnSummary]

class DatasetProfileResponse(BaseModel):
    dataset_name: str
    shape: Dict[str, int]
    memory_usage_bytes: int
    column_types_breakdown: Dict[str, int]
    missing_cells_total: int
    missing_cells_percentage: float
    duplicate_rows: int
    field_classifications: Dict[str, List[str]]
    numeric_stats: Dict[str, Dict[str, Any]]
    categorical_distribution: Dict[str, Dict[str, int]]
    data_quality_score: float

class HealthResponse(BaseModel):
    status: str
    version: str
    dataset_status: str
    dataset_rows: int
    dataset_columns: int

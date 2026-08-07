from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field

class AnalysisItemResult(BaseModel):
    """Standardized analytical finding block required by Phase 7."""
    method: str = Field(..., description="Method used, e.g., 'descriptive_statistics', 'correlation', 'percentage_change'")
    input_fields: List[str] = Field(..., description="Dataset fields evaluated")
    values_used: Dict[str, Any] = Field(..., description="Key input values or summary counts used")
    result: Dict[str, Any] = Field(..., description="Calculated numeric or categorical output")
    limitations: str = Field(..., description="Methodological guardrails or caveats (e.g. correlation != causation)")

class AnalysisRequest(BaseModel):
    records: Optional[List[Dict[str, Any]]] = None
    metric: Optional[str] = None
    dimension: Optional[str] = None
    secondary_dimension: Optional[str] = None
    target_benchmark: Optional[float] = None
    analysis_types: Optional[List[str]] = Field(
        default_factory=lambda: ["descriptive", "ranking", "comparison"]
    )

class AnalysisResponse(BaseModel):
    findings: List[AnalysisItemResult] = Field(..., description="List of calculated analytical findings")
    record_count: int = Field(..., description="Number of records analyzed")
    analyzed_fields: List[str] = Field(..., description="Fields analyzed")

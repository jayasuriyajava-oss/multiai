from typing import List, Dict, Any, Optional, Literal
from pydantic import BaseModel, Field

class EvidenceMetadata(BaseModel):
    data_source: str = Field("enterprise_dataset.csv", description="Source dataset file")
    fields_used: List[str] = Field(default_factory=list, description="Fields referenced in analysis")
    filters_used: List[Dict[str, Any]] = Field(default_factory=list, description="Filters applied")
    supporting_values: Dict[str, Any] = Field(default_factory=dict, description="Key numerical metrics evaluated")
    calculation_method: str = Field("deterministic_python", description="Method of calculation")
    confidence_score: float = Field(0.95, ge=0.0, le=1.0, description="Overall confidence score")
    caveats: List[str] = Field(default_factory=list, description="List of limitations or caveats")

class ValidationRequest(BaseModel):
    proposed_answer: str = Field(..., description="Draft insight or answer text to validate")
    referenced_columns: List[str] = Field(default_factory=list, description="Columns referenced in response")
    analysis_findings: Optional[List[Dict[str, Any]]] = None
    retrieval_records: Optional[List[Dict[str, Any]]] = None
    is_prediction: bool = False

class ValidationResult(BaseModel):
    status: Literal["VALID", "VALID_WITH_CAVEATS", "REJECTED"] = Field(..., description="Validation decision status")
    checks_passed: List[str] = Field(default_factory=list, description="List of passed validation checks")
    checks_failed: List[str] = Field(default_factory=list, description="List of failed validation checks")
    evidence: EvidenceMetadata = Field(..., description="Generated explainability evidence metadata")
    final_answer: str = Field(..., description="Validated answer string (or rejection warning)")

from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field

class InsightRequest(BaseModel):
    user_question: str = Field(..., description="Original user question")
    interpretation: Dict[str, Any] = Field(..., description="Query interpretation payload")
    retrieval_records: List[Dict[str, Any]] = Field(default_factory=list, description="Retrieved dataset records")
    analysis_findings: List[Dict[str, Any]] = Field(default_factory=list, description="Validated analytical findings")
    validation_status: str = Field("VALID", description="Validation status")

class BusinessInsightResponse(BaseModel):
    short_summary: str = Field(..., description="1-2 sentence executive summary")
    key_finding: str = Field(..., description="Primary strategic insight in business language")
    supporting_evidence: List[str] = Field(..., description="Data trace, record counts, and verified metrics")
    business_interpretation: str = Field(..., description="Practical business impact and operational context")
    confidence_caveat: str = Field(..., description="Disclosed confidence level and analytical caveats")
    suggested_next_questions: List[str] = Field(..., description="Recommended follow-up questions for deeper analysis")

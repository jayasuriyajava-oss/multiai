from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field
from backend.schemas.query import StructuredQuery

class OrchestrationRequest(BaseModel):
    user_question: str
    context: Optional[Dict[str, Any]] = None

class OrchestrationPlan(BaseModel):
    user_question: str
    intent: str
    query_understanding: bool = True
    data_retrieval_required: bool = True
    analysis_required: bool = True
    visualization_required: bool = True
    forecasting_required: bool = False
    anomaly_detection_required: bool = False
    validation_required: bool = True
    insight_generation_required: bool = True
    required_agents: List[str]
    structured_query_draft: Optional[StructuredQuery] = None

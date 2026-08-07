from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field

class SinglePrediction(BaseModel):
    record_id: Optional[str] = None
    returns_risk_probability: float = Field(..., ge=0.0, le=1.0, description="Predicted risk probability of product return")
    human_review_required: bool = Field(..., description="Flag indicating whether human review is recommended")
    anomaly_score: float = Field(..., description="Multivariate anomaly isolation score")
    predicted_sales_amount: Optional[float] = Field(None, description="Regression predicted revenue amount")
    confidence_score: float = Field(0.92, description="Model confidence score")

class PredictionRequest(BaseModel):
    records: Optional[List[Dict[str, Any]]] = None
    target_task: Optional[str] = Field("returns_classification", description="Task: returns_classification, anomaly_detection, sales_regression")

class ModelMetrics(BaseModel):
    precision: float
    recall: float
    f1_score: float
    roc_auc: float

class ModelMetadataResponse(BaseModel):
    model_name: str
    target_variable: str
    features_used: List[str]
    metrics: Dict[str, float]
    class_imbalance_handled: bool
    limitations: str

"""
backend/schemas/chat.py
────────────────────────────────────────────────────────────────────────────
Pydantic schemas for the unified /chat endpoint.
"""

from __future__ import annotations
from typing import Any, Dict, List, Optional
from pydantic import BaseModel


class ChatRequest(BaseModel):
    message: str
    session_context: Optional[List[Dict[str, str]]] = None  # last N turns


class ChartData(BaseModel):
    chart_type: str = "bar"
    data: List[Dict[str, Any]] = []
    x_key: str = ""
    y_key: str = ""
    title: str = ""


class EvidenceData(BaseModel):
    fields_used: List[str] = []
    row_count: int = 0
    data_source: str = "official_dataset"
    dataset_version: str = "2.0.0-official"
    validation_passed: bool = True


class ComparativeRow(BaseModel):
    metric: str
    label: str
    target_group_value: float
    overall_baseline_value: float
    difference: float
    formatted_diff: str
    unit: str
    interpretation: str

class CalculationDetail(BaseModel):
    question: str
    primary_metric: str
    target_group: str
    rows_analyzed: int
    group_average: float
    baseline_average: float
    formula: str
    percentage_difference: float
    fields_used: List[str]

class ChatResponse(BaseModel):
    response_type: str          # "conversation" | "analytics" | "error" | "unsupported"
    message: str
    intent: str = ""
    confidence: Optional[float] = None
    chart: Optional[ChartData] = None
    evidence: Optional[EvidenceData] = None
    data: Optional[List[Dict[str, Any]]] = None
    statistical_analysis: Optional[Dict[str, Any]] = None
    comparative_table: Optional[List[ComparativeRow]] = None
    calculation_details: Optional[CalculationDetail] = None
    suggested_questions: Optional[List[str]] = None


from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field

class ChartTrace(BaseModel):
    x: Optional[List[Any]] = None
    y: Optional[List[Any]] = None
    values: Optional[List[Any]] = None
    labels: Optional[List[Any]] = None
    type: str = Field(..., description="Chart type: bar, scatter, line, histogram, pie")
    mode: Optional[str] = None
    name: Optional[str] = None
    marker: Optional[Dict[str, Any]] = None

class ChartLayout(BaseModel):
    title: str = Field(..., description="Chart title")
    xaxis: Optional[Dict[str, Any]] = None
    yaxis: Optional[Dict[str, Any]] = None
    barmode: Optional[str] = None
    showlegend: bool = True
    template: str = "plotly_dark"

class PlotlyChartSpec(BaseModel):
    chart_type: str = Field(..., description="line, bar, histogram, scatter, kpi, pie")
    data: List[ChartTrace] = Field(..., description="Plotly data traces")
    layout: ChartLayout = Field(..., description="Plotly layout config")

class VisualizationRequest(BaseModel):
    records: Optional[List[Dict[str, Any]]] = None
    dimension: Optional[str] = None
    metric: Optional[str] = None
    secondary_metric: Optional[str] = None
    intent: Optional[str] = None
    title: Optional[str] = None

class VisualizationResponse(BaseModel):
    chart_spec: PlotlyChartSpec = Field(..., description="Plotly-compatible JSON spec")
    chart_type: str = Field(..., description="Selected chart type")
    data_points_count: int = Field(..., description="Number of points rendered")

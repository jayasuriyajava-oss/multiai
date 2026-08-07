from typing import List, Dict, Any, Optional
import pandas as pd

from backend.services.dataset_service import DatasetService
from backend.analytics.chart_generator import ChartGenerator
from backend.schemas.visualization import VisualizationRequest, VisualizationResponse, PlotlyChartSpec

class VisualizationAgent:
    """Visualization Agent that automatically selects chart type and builds Plotly specs from real data outputs."""

    def __init__(self, dataset_service: Optional[DatasetService] = None):
        self.dataset_service = dataset_service or DatasetService()

    def generate_chart(self, request: VisualizationRequest) -> VisualizationResponse:
        if request.records and len(request.records) > 0:
            df = pd.DataFrame(request.records)
        else:
            df = self.dataset_service.get_dataframe()

        dimension = request.dimension or "product_category"
        metric = request.metric or "sales_amount"
        sec_metric = request.secondary_metric
        intent = (request.intent or "").lower()

        # Automatic Chart Type Selection Rules
        chart_type = "bar"
        
        if "trend" in intent or "time" in intent or "line" in intent or dimension == "transaction_date":
            chart_type = "line"
        elif "relationship" in intent or "scatter" in intent or sec_metric:
            chart_type = "scatter"
        elif "distribution" in intent or "histogram" in intent:
            chart_type = "histogram"
        elif "composition" in intent or "pie" in intent:
            chart_type = "pie"
        else:
            chart_type = "bar"

        title = request.title or f"{metric.replace('_', ' ').title()} by {dimension.replace('_', ' ').title()}"

        if chart_type == "line" and "transaction_date" in df.columns:
            spec = ChartGenerator.generate_line_chart(df, "transaction_date", metric, title)
        elif chart_type == "scatter" and sec_metric and sec_metric in df.columns:
            spec = ChartGenerator.generate_scatter_plot(df, metric, sec_metric, f"{metric} vs {sec_metric}")
        elif chart_type == "histogram" and metric in df.columns:
            spec = ChartGenerator.generate_histogram(df, metric, f"Distribution of {metric}")
        elif chart_type == "pie" and dimension in df.columns and metric in df.columns:
            spec = ChartGenerator.generate_pie_chart(df, dimension, metric, title)
        else:
            # Default to bar chart comparison
            chart_type = "bar"
            dim_col = dimension if dimension in df.columns else "product_category"
            met_col = metric if metric in df.columns else "sales_amount"
            spec = ChartGenerator.generate_bar_chart(df, dim_col, met_col, title)

        return VisualizationResponse(
            chart_spec=spec,
            chart_type=chart_type,
            data_points_count=len(df)
        )

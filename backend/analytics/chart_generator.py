from typing import List, Dict, Any, Optional
import pandas as pd

from backend.schemas.visualization import PlotlyChartSpec, ChartTrace, ChartLayout

class ChartGenerator:
    """Helper class generating Plotly-compatible JSON specifications from dataset records."""

    @staticmethod
    def generate_bar_chart(df: pd.DataFrame, x_col: str, y_col: str, title: str) -> PlotlyChartSpec:
        grouped = df.groupby(x_col, as_index=False)[y_col].sum()
        trace = ChartTrace(
            x=[str(v) for v in grouped[x_col].tolist()],
            y=[float(v) for v in grouped[y_col].tolist()],
            type="bar",
            name=y_col,
            marker={"color": "#6366F1"}
        )
        layout = ChartLayout(
            title=title,
            xaxis={"title": x_col},
            yaxis={"title": y_col}
        )
        return PlotlyChartSpec(chart_type="bar", data=[trace], layout=layout)

    @staticmethod
    def generate_line_chart(df: pd.DataFrame, x_col: str, y_col: str, title: str) -> PlotlyChartSpec:
        temp_df = df[[x_col, y_col]].copy()
        temp_df[x_col] = pd.to_datetime(temp_df[x_col], errors="coerce")
        temp_df = temp_df.dropna(subset=[x_col]).sort_values(by=x_col)
        grouped = temp_df.groupby(x_col, as_index=False)[y_col].sum()
        
        trace = ChartTrace(
            x=[str(v.date()) for v in grouped[x_col].tolist()],
            y=[float(v) for v in grouped[y_col].tolist()],
            type="scatter",
            mode="lines+markers",
            name=y_col,
            marker={"color": "#10B981"}
        )
        layout = ChartLayout(
            title=title,
            xaxis={"title": x_col},
            yaxis={"title": y_col}
        )
        return PlotlyChartSpec(chart_type="line", data=[trace], layout=layout)

    @staticmethod
    def generate_scatter_plot(df: pd.DataFrame, x_col: str, y_col: str, title: str) -> PlotlyChartSpec:
        clean_df = df[[x_col, y_col]].dropna()
        trace = ChartTrace(
            x=[float(v) if isinstance(v, (int, float)) else str(v) for v in clean_df[x_col].tolist()],
            y=[float(v) if isinstance(v, (int, float)) else str(v) for v in clean_df[y_col].tolist()],
            type="scatter",
            mode="markers",
            name=f"{x_col} vs {y_col}",
            marker={"color": "#F59E0B", "size": 8}
        )
        layout = ChartLayout(
            title=title,
            xaxis={"title": x_col},
            yaxis={"title": y_col}
        )
        return PlotlyChartSpec(chart_type="scatter", data=[trace], layout=layout)

    @staticmethod
    def generate_histogram(df: pd.DataFrame, col: str, title: str) -> PlotlyChartSpec:
        clean_vals = [float(v) for v in df[col].dropna().tolist()]
        trace = ChartTrace(
            x=clean_vals,
            type="histogram",
            name=col,
            marker={"color": "#8B5CF6"}
        )
        layout = ChartLayout(
            title=title,
            xaxis={"title": col},
            yaxis={"title": "Frequency"}
        )
        return PlotlyChartSpec(chart_type="histogram", data=[trace], layout=layout)

    @staticmethod
    def generate_pie_chart(df: pd.DataFrame, label_col: str, val_col: str, title: str) -> PlotlyChartSpec:
        grouped = df.groupby(label_col, as_index=False)[val_col].sum()
        trace = ChartTrace(
            labels=[str(v) for v in grouped[label_col].tolist()],
            values=[float(v) for v in grouped[val_col].tolist()],
            type="pie",
            name=label_col
        )
        layout = ChartLayout(title=title)
        return PlotlyChartSpec(chart_type="pie", data=[trace], layout=layout)

from typing import List, Dict, Any, Optional
import pandas as pd

from backend.services.dataset_service import DatasetService
from backend.analytics.statistical_calculator import StatisticalCalculator
from backend.schemas.analysis import AnalysisRequest, AnalysisResponse, AnalysisItemResult

class AnalysisAgent:
    """Analysis Agent performing deterministic Python calculations over retrieved dataset records.
    
    CRITICAL RULE: Never allow LLMs to execute or estimate math calculations.
    All calculations are executed deterministically by StatisticalCalculator.
    """

    def __init__(self, dataset_service: Optional[DatasetService] = None):
        self.dataset_service = dataset_service or DatasetService()

    def analyze(self, request: AnalysisRequest) -> AnalysisResponse:
        if request.records and len(request.records) > 0:
            df = pd.DataFrame(request.records)
        else:
            df = self.dataset_service.get_dataframe()

        findings: List[AnalysisItemResult] = []
        metric = request.metric or "Revenue_Impact_USD"
        dimension = request.dimension or "Department"
        sec_dimension = request.secondary_dimension or "Region"

        analysis_types = request.analysis_types or [
            "descriptive", "ranking", "percentage_change", "kpi_deviation",
            "comparison", "correlation", "risk", "anomaly", "root_cause"
        ]

        if "descriptive" in analysis_types and metric in df.columns:
            findings.append(StatisticalCalculator.descriptive_statistics(df, metric))

        if "ranking" in analysis_types and dimension in df.columns and metric in df.columns:
            findings.append(StatisticalCalculator.rankings(df, dimension, metric))

        # Use Transaction_Date if available (official dataset datetime column)
        date_col = "Transaction_Date" if "Transaction_Date" in df.columns else ("transaction_date" if "transaction_date" in df.columns else None)
        if "percentage_change" in analysis_types and date_col and metric in df.columns:
            findings.append(StatisticalCalculator.percentage_change(df, date_col, metric))

        if "kpi_deviation" in analysis_types and metric in df.columns:
            # Use KPI_Target_Value column if available; otherwise use the mean as benchmark
            if "KPI_Target_Value" in df.columns:
                target = float(df["KPI_Target_Value"].mean())
            else:
                target = request.target_benchmark or float(df[metric].mean()) if metric in df.columns else 0.0
            findings.append(StatisticalCalculator.kpi_deviation(df, metric, target))

        if "comparison" in analysis_types and dimension in df.columns and metric in df.columns:
            findings.append(StatisticalCalculator.categorical_comparison(df, dimension, metric))

        # Correlate with Confidence_Score or Anomaly_Score if available
        corr_col = None
        for cand in ("Confidence_Score", "Anomaly_Score", "Data_Quality_Score"):
            if cand in df.columns and cand != metric:
                corr_col = cand
                break
        if "correlation" in analysis_types and metric in df.columns and corr_col:
            findings.append(StatisticalCalculator.correlation_analysis(df, metric, corr_col))

        if "risk" in analysis_types:
            findings.append(StatisticalCalculator.risk_distribution(df))

        if "anomaly" in analysis_types and metric in df.columns:
            findings.append(StatisticalCalculator.anomaly_summary(df, metric))

        if "root_cause" in analysis_types and metric in df.columns and dimension in df.columns:
            findings.append(StatisticalCalculator.root_cause_candidates(df, metric, dimension))

        # Always include comparative baseline analysis over the full dataset if a target group is identified
        df_full = self.dataset_service.get_dataframe()
        target_group = None
        if len(df) > 0 and dimension in df.columns and len(df[dimension].unique()) == 1:
            target_group = str(df[dimension].iloc[0])
        elif len(df) > 0 and dimension in df.columns:
            # If multiple groups, use top aggregated group
            top_g = df.groupby(dimension)[metric].mean().idxmax() if metric in df.columns else df[dimension].iloc[0]
            target_group = str(top_g)

        if target_group and dimension in df_full.columns and metric in df_full.columns:
            findings.append(StatisticalCalculator.comparative_baseline_analysis(df_full, target_group, dimension, metric))

        if "KPI_Current_Value" in df.columns and "KPI_Target_Value" in df.columns:
            findings.append(StatisticalCalculator.kpi_target_comparison(df))

        analyzed_cols = list(set([col for f in findings for col in f.input_fields if col in df.columns or col in df_full.columns]))

        return AnalysisResponse(
            findings=findings,
            record_count=len(df),
            analyzed_fields=sorted(analyzed_cols)
        )


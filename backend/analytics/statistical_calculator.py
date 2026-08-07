from typing import List, Dict, Any, Optional
import pandas as pd
import numpy as np

from backend.schemas.analysis import AnalysisItemResult

class StatisticalCalculator:
    """Pure Python calculation engine using Pandas and NumPy.
    
    CRITICAL RULE: Never perform arithmetic calculations via LLM; use deterministic logic.
    """

    @staticmethod
    def descriptive_statistics(df: pd.DataFrame, metric: str) -> AnalysisItemResult:
        s = df[metric].dropna()
        if len(s) == 0:
            return AnalysisItemResult(
                method="descriptive_statistics",
                input_fields=[metric],
                values_used={"count": 0},
                result={"error": "No non-null data available"},
                limitations="Insufficient numeric records to calculate descriptive statistics."
            )
        
        res = {
            "count": int(s.count()),
            "mean": round(float(s.mean()), 4),
            "median": round(float(s.median()), 4),
            "std": round(float(s.std()), 4) if len(s) > 1 else 0.0,
            "min": float(s.min()),
            "max": float(s.max()),
            "sum": round(float(s.sum()), 4),
            "q25": round(float(s.quantile(0.25)), 4),
            "q75": round(float(s.quantile(0.75)), 4)
        }

        return AnalysisItemResult(
            method="descriptive_statistics",
            input_fields=[metric],
            values_used={"sample_size": len(s), "total_rows": len(df)},
            result=res,
            limitations="Descriptive statistics reflect only the supplied dataset sample without out-of-sample inferential extrapolation."
        )

    @staticmethod
    def rankings(df: pd.DataFrame, dimension: str, metric: str) -> AnalysisItemResult:
        if dimension not in df.columns or metric not in df.columns:
            return AnalysisItemResult(
                method="rankings",
                input_fields=[dimension, metric],
                values_used={},
                result={"error": "Required fields missing"},
                limitations="Missing target fields in dataset."
            )
            
        grouped = df.groupby(dimension, as_index=False)[metric].sum()
        total_val = grouped[metric].sum()
        grouped["share_pct"] = (grouped[metric] / total_val * 100).round(2) if total_val > 0 else 0
        grouped = grouped.sort_values(by=metric, ascending=False)
        
        ranked_list = []
        for rank, row in enumerate(grouped.to_dict(orient="records"), start=1):
            ranked_list.append({
                "rank": rank,
                "dimension_value": str(row[dimension]),
                "total_metric": round(float(row[metric]), 2),
                "share_pct": float(row["share_pct"])
            })

        return AnalysisItemResult(
            method="rankings",
            input_fields=[dimension, metric],
            values_used={"total_metric_sum": float(total_val), "distinct_groups": len(grouped)},
            result={"rankings": ranked_list},
            limitations="Rankings reflect aggregated totals over the given period and do not account for external market weights."
        )

    @staticmethod
    def percentage_change(df: pd.DataFrame, time_col: str, metric: str) -> AnalysisItemResult:
        if time_col not in df.columns or metric not in df.columns:
            return AnalysisItemResult(
                method="percentage_change",
                input_fields=[time_col, metric],
                values_used={},
                result={"error": "Required fields missing"},
                limitations="Missing date or metric fields."
            )

        temp_df = df[[time_col, metric]].copy()
        temp_df[time_col] = pd.to_datetime(temp_df[time_col], errors="coerce")
        temp_df = temp_df.dropna(subset=[time_col]).sort_values(by=time_col)
        
        if len(temp_df) < 2:
            return AnalysisItemResult(
                method="percentage_change",
                input_fields=[time_col, metric],
                values_used={"records": len(temp_df)},
                result={"pct_change": 0.0},
                limitations="Requires at least 2 valid date points to calculate percentage change."
            )

        first_val = float(temp_df[metric].iloc[0])
        last_val = float(temp_df[metric].iloc[-1])
        
        pct_change = round(((last_val - first_val) / abs(first_val)) * 100, 2) if first_val != 0 else 0.0

        return AnalysisItemResult(
            method="percentage_change",
            input_fields=[time_col, metric],
            values_used={"first_value": first_val, "last_value": last_val},
            result={
                "percentage_change_pct": pct_change,
                "start_date": str(temp_df[time_col].iloc[0].date()),
                "end_date": str(temp_df[time_col].iloc[-1].date())
            },
            limitations="Percentage change is sensitive to start/end boundary selection."
        )

    @staticmethod
    def kpi_deviation(df: pd.DataFrame, metric: str, benchmark: float) -> AnalysisItemResult:
        s = df[metric].dropna()
        actual_avg = float(s.mean()) if len(s) > 0 else 0.0
        diff = actual_avg - benchmark
        pct_dev = round((diff / benchmark) * 100, 2) if benchmark != 0 else 0.0

        return AnalysisItemResult(
            method="kpi_deviation",
            input_fields=[metric],
            values_used={"actual_average": actual_avg, "benchmark": benchmark},
            result={
                "actual_average": round(actual_avg, 2),
                "benchmark": benchmark,
                "absolute_deviation": round(diff, 2),
                "percentage_deviation": pct_dev,
                "status": "above_target" if diff >= 0 else "below_target"
            },
            limitations="KPI deviation evaluates arithmetic difference against fixed baseline target."
        )

    @staticmethod
    def categorical_comparison(df: pd.DataFrame, dimension: str, metric: str) -> AnalysisItemResult:
        grouped = df.groupby(dimension, as_index=False)[metric].agg(["sum", "mean", "count", "min", "max"])
        grouped.columns = [dimension, "total", "average", "count", "min", "max"]
        grouped = grouped.sort_values(by="total", ascending=False)
        
        comparison = {}
        for row in grouped.to_dict(orient="records"):
            comparison[str(row[dimension])] = {
                "total": round(float(row["total"]), 2),
                "average": round(float(row["average"]), 2),
                "count": int(row["count"]),
                "min": round(float(row["min"]), 2),
                "max": round(float(row["max"]), 2)
            }

        return AnalysisItemResult(
            method="categorical_comparison",
            input_fields=[dimension, metric],
            values_used={"groups_count": len(grouped)},
            result={"comparison": comparison},
            limitations="Categorical comparison evaluates internal group metrics without controlling for group size variances."
        )

    @staticmethod
    def correlation_analysis(df: pd.DataFrame, num_col1: str, num_col2: str) -> AnalysisItemResult:
        if num_col1 not in df.columns or num_col2 not in df.columns:
            return AnalysisItemResult(
                method="correlation_analysis",
                input_fields=[num_col1, num_col2],
                values_used={},
                result={"error": "Numeric columns not present"},
                limitations="CRITICAL: Correlation DOES NOT prove causation under any circumstances."
            )

        clean_df = df[[num_col1, num_col2]].dropna()
        if len(clean_df) < 3:
            return AnalysisItemResult(
                method="correlation_analysis",
                input_fields=[num_col1, num_col2],
                values_used={"valid_pairs": len(clean_df)},
                result={"correlation": 0.0},
                limitations="CRITICAL: Correlation DOES NOT prove causation under any circumstances. Insufficient valid data points."
            )

        corr_val = float(clean_df[num_col1].corr(clean_df[num_col2]))
        
        strength = "weak"
        if abs(corr_val) >= 0.7:
            strength = "strong"
        elif abs(corr_val) >= 0.4:
            strength = "moderate"

        return AnalysisItemResult(
            method="correlation_analysis",
            input_fields=[num_col1, num_col2],
            values_used={"sample_size": len(clean_df), "pearson_r": round(corr_val, 4)},
            result={
                "pearson_correlation": round(corr_val, 4),
                "strength": strength,
                "direction": "positive" if corr_val > 0 else "negative" if corr_val < 0 else "none"
            },
            limitations="CRITICAL GUARANTEE: Correlation measures linear co-variance ONLY and DOES NOT imply or prove physical causation."
        )

    @staticmethod
    def risk_distribution(df: pd.DataFrame) -> AnalysisItemResult:
        # Determine risk indicators based on returns_flag, customer_satisfaction, discount_pct
        high_risk_count = 0
        medium_risk_count = 0
        low_risk_count = 0

        for row in df.to_dict(orient="records"):
            satisfaction = float(row.get("customer_satisfaction", 5.0) or 5.0)
            returned = bool(row.get("returns_flag", False))
            discount = float(row.get("discount_pct", 0.0) or 0.0)

            if returned or satisfaction < 3.5 or discount > 0.10:
                high_risk_count += 1
            elif satisfaction < 4.2 or discount > 0.05:
                medium_risk_count += 1
            else:
                low_risk_count += 1

        total = len(df)
        return AnalysisItemResult(
            method="risk_distribution",
            input_fields=["returns_flag", "customer_satisfaction", "discount_pct"],
            values_used={"total_records": total},
            result={
                "high_risk": {"count": high_risk_count, "pct": round((high_risk_count / total * 100), 2) if total > 0 else 0},
                "medium_risk": {"count": medium_risk_count, "pct": round((medium_risk_count / total * 100), 2) if total > 0 else 0},
                "low_risk": {"count": low_risk_count, "pct": round((low_risk_count / total * 100), 2) if total > 0 else 0}
            },
            limitations="Risk distribution is categorized using standard heuristic thresholds over transaction satisfaction and return flags."
        )

    @staticmethod
    def anomaly_summary(df: pd.DataFrame, metric: str) -> AnalysisItemResult:
        s = df[metric].dropna()
        if len(s) < 3:
            return AnalysisItemResult(
                method="anomaly_summary",
                input_fields=[metric],
                values_used={"count": len(s)},
                result={"anomalies_detected": 0, "anomaly_records": []},
                limitations="Insufficient data for IQR outlier detection."
            )

        q25 = s.quantile(0.25)
        q75 = s.quantile(0.75)
        iqr = q75 - q25
        lower_bound = q25 - 1.5 * iqr
        upper_bound = q75 + 1.5 * iqr

        anomalies = df[(df[metric] < lower_bound) | (df[metric] > upper_bound)]
        
        return AnalysisItemResult(
            method="anomaly_summary",
            input_fields=[metric],
            values_used={"q25": float(q25), "q75": float(q75), "iqr": float(iqr), "lower_bound": float(lower_bound), "upper_bound": float(upper_bound)},
            result={
                "anomalies_detected": len(anomalies),
                "anomaly_percentage": round((len(anomalies) / len(df) * 100), 2) if len(df) > 0 else 0,
                "outlier_bounds": {"lower": round(float(lower_bound), 2), "upper": round(float(upper_bound), 2)}
            },
            limitations="Anomaly detection utilizes standard 1.5x IQR statistical threshold rules."
        )

    @staticmethod
    def root_cause_candidates(df: pd.DataFrame, target_metric: str, dimension: str) -> AnalysisItemResult:
        # Schema-aware root cause analysis using actual dataset columns
        agg_kwargs: Dict[str, Any] = {}
        if target_metric in df.columns:
            agg_kwargs["target_sum"] = (target_metric, "sum")
            agg_kwargs["target_mean"] = (target_metric, "mean")

        if "Processing_Time_Sec" in df.columns:
            agg_kwargs["avg_processing_time"] = ("Processing_Time_Sec", "mean")
        if "Anomaly_Score" in df.columns:
            agg_kwargs["avg_anomaly_score"] = ("Anomaly_Score", "mean")
        if "Requires_Human_Review" in df.columns:
            agg_kwargs["human_review_rate"] = ("Requires_Human_Review", lambda x: float(x.mean() * 100))
        if "SLA_Breached" in df.columns:
            agg_kwargs["sla_breach_rate"] = ("SLA_Breached", lambda x: float(x.mean() * 100))

        if not agg_kwargs:
            return AnalysisItemResult(
                method="root_cause_candidates",
                input_fields=[dimension, target_metric],
                values_used={},
                result={"top_root_cause_candidates": []},
                limitations="Insufficient numerical driver fields available for root-cause candidate analysis."
            )

        grouped = df.groupby(dimension, as_index=False).agg(**agg_kwargs)
        candidates = []
        
        # Calculate dataset overall averages for relative score calculation
        overall_proc = float(df["Processing_Time_Sec"].mean()) if "Processing_Time_Sec" in df.columns else 1.0
        overall_anom = float(df["Anomaly_Score"].mean()) if "Anomaly_Score" in df.columns else 1.0

        for row in grouped.to_dict(orient="records"):
            proc_val = row.get("avg_processing_time", 0.0)
            anom_val = row.get("avg_anomaly_score", 0.0)
            review_rate = row.get("human_review_rate", 0.0)
            sla_rate = row.get("sla_breach_rate", 0.0)

            # Impact score based on normalized deviations from average
            proc_dev = (proc_val - overall_proc) / overall_proc if overall_proc > 0 else 0
            anom_dev = (anom_val - overall_anom) / overall_anom if overall_anom > 0 else 0
            
            score = (proc_dev * 30) + (anom_dev * 30) + (review_rate * 0.2) + (sla_rate * 0.2)
            
            item = {
                "candidate": str(row[dimension]),
                "impact_score": round(float(score), 2),
                "avg_processing_time_sec": round(float(proc_val), 2),
                "avg_anomaly_score": round(float(anom_val), 4),
                "human_review_rate_pct": round(float(review_rate), 2),
                "sla_breach_rate_pct": round(float(sla_rate), 2),
            }
            if "target_sum" in row:
                item["total_target_metric"] = round(float(row["target_sum"]), 2)
            candidates.append(item)

        candidates.sort(key=lambda x: x["impact_score"], reverse=True)

        return AnalysisItemResult(
            method="root_cause_candidates",
            input_fields=[dimension, target_metric],
            values_used={"evaluated_groups": len(candidates)},
            result={"top_root_cause_candidates": candidates[:5]},
            limitations="Root-cause candidates are identified deterministically based on normalized deviation across processing time, anomaly scores, SLA breach rates, and human-review flags."
        )

    @staticmethod
    def comparative_baseline_analysis(
        df_full: pd.DataFrame,
        target_group_val: str,
        dimension: str,
        metric: str
    ) -> AnalysisItemResult:
        """
        Calculates:
          1. Selected group value
          2. Overall dataset value (enterprise baseline)
          3. Best-performing group & worst-performing group
          4. Absolute & Percentage differences (% change vs percentage points)
          5. Multi-metric driver comparison table
        """
        if dimension not in df_full.columns or metric not in df_full.columns:
            return AnalysisItemResult(
                method="comparative_baseline_analysis",
                input_fields=[dimension, metric],
                values_used={},
                result={"error": "Required fields missing"},
                limitations="Missing dimension or metric column."
            )

        df_target = df_full[df_full[dimension].astype(str).str.strip().str.lower() == str(target_group_val).strip().lower()]
        if len(df_target) == 0:
            df_target = df_full  # Fallback if group not found

        # Group level summary vs overall summary
        grouped = df_full.groupby(dimension, as_index=False)[metric].mean()
        grouped = grouped.sort_values(by=metric, ascending=False)
        
        best_row = grouped.iloc[0]
        worst_row = grouped.iloc[-1]

        target_mean = float(df_target[metric].mean()) if len(df_target) > 0 else 0.0
        overall_mean = float(df_full[metric].mean())
        best_mean = float(best_row[metric])
        worst_mean = float(worst_row[metric])

        abs_diff = target_mean - overall_mean
        pct_diff = ((target_mean - overall_mean) / abs(overall_mean) * 100) if overall_mean != 0 else 0.0

        # Multi-metric comparative breakdown across available schema drivers
        driver_metrics = [
            "KPI_Current_Value", "KPI_Target_Value", "Deviation_Percentage",
            "Processing_Time_Sec", "Anomaly_Score", "Confidence_Score",
            "Data_Quality_Score", "Revenue_Impact_USD", "Cost_Savings_Potential_USD",
            "Transaction_Amount_USD", "Requires_Human_Review", "SLA_Breached", "Anomaly_Detected"
        ]

        comparison_table = []
        for d_col in driver_metrics:
            if d_col in df_full.columns:
                is_bool = df_full[d_col].dtype == bool or d_col in ("Requires_Human_Review", "SLA_Breached", "Anomaly_Detected")
                
                if is_bool:
                    tgt_val = float(df_target[d_col].mean() * 100) if len(df_target) > 0 else 0.0
                    ovr_val = float(df_full[d_col].mean() * 100)
                    diff_val = tgt_val - ovr_val
                    unit = "%"
                    diff_text = f"{diff_val:+.1f} percentage points"
                else:
                    tgt_val = float(df_target[d_col].mean()) if len(df_target) > 0 else 0.0
                    ovr_val = float(df_full[d_col].mean())
                    diff_val = tgt_val - ovr_val
                    pct_val = ((tgt_val - ovr_val) / abs(ovr_val) * 100) if ovr_val != 0 else 0.0
                    unit = "s" if "Time" in d_col else ("$" if "USD" in d_col or "Revenue" in d_col else "")
                    diff_text = f"{pct_val:+.1f}%" if abs(ovr_val) > 0.01 else f"{diff_val:+.2f}"

                interpretation = "Higher than baseline" if diff_val > 0 else "Lower than baseline" if diff_val < 0 else "Equal to baseline"
                if "Time" in d_col or "Anomaly" in d_col or "Breached" in d_col:
                  interpretation = "Worse (Elevated)" if diff_val > 0 else "Better (Lower)"
                elif "Revenue" in d_col or "Quality" in d_col or "Confidence" in d_col:
                  interpretation = "Better (Elevated)" if diff_val > 0 else "Worse (Lower)"

                comparison_table.append({
                    "metric": d_col,
                    "label": d_col.replace("_", " "),
                    "target_group_value": round(tgt_val, 2),
                    "overall_baseline_value": round(ovr_val, 2),
                    "difference": round(diff_val, 2),
                    "formatted_diff": diff_text,
                    "unit": unit,
                    "interpretation": interpretation
                })

        return AnalysisItemResult(
            method="comparative_baseline_analysis",
            input_fields=[dimension, metric],
            values_used={
                "target_records": len(df_target),
                "total_records": len(df_full),
                "target_group": str(target_group_val)
            },
            result={
                "target_group": str(target_group_val),
                "metric": metric,
                "target_mean": round(target_mean, 2),
                "overall_mean": round(overall_mean, 2),
                "best_group": {"name": str(best_row[dimension]), "mean": round(best_mean, 2)},
                "worst_group": {"name": str(worst_row[dimension]), "mean": round(worst_mean, 2)},
                "absolute_difference": round(abs_diff, 2),
                "percentage_difference": round(pct_diff, 2),
                "comparison_table": comparison_table
            },
            limitations="Baselines are computed as unweighted global dataset means across all enterprise records."
        )

    @staticmethod
    def kpi_target_comparison(df: pd.DataFrame) -> AnalysisItemResult:
        """Calculates current KPI vs target KPI achievement gap."""
        if "KPI_Current_Value" not in df.columns or "KPI_Target_Value" not in df.columns:
            return AnalysisItemResult(
                method="kpi_target_comparison",
                input_fields=["KPI_Current_Value", "KPI_Target_Value"],
                values_used={},
                result={"error": "KPI current/target columns not present"},
                limitations="Dataset lacks KPI_Current_Value or KPI_Target_Value columns."
            )

        curr_mean = float(df["KPI_Current_Value"].mean())
        target_mean = float(df["KPI_Target_Value"].mean())
        gap = curr_mean - target_mean
        achievement_pct = (curr_mean / target_mean * 100) if target_mean > 0 else 0.0
        deviation_pct = float(df["Deviation_Percentage"].mean()) if "Deviation_Percentage" in df.columns else (gap / target_mean * 100)

        return AnalysisItemResult(
            method="kpi_target_comparison",
            input_fields=["KPI_Current_Value", "KPI_Target_Value"],
            values_used={"records": len(df)},
            result={
                "current_kpi_avg": round(curr_mean, 2),
                "target_kpi_avg": round(target_mean, 2),
                "gap": round(gap, 2),
                "achievement_percentage": round(achievement_pct, 1),
                "deviation_percentage": round(deviation_pct, 2)
            },
            limitations="KPI Target comparison reflects average achievement across recorded target benchmarks."
        )


import math
from typing import Dict, Any, List, Optional
import pandas as pd
import numpy as np

from backend.data.dataset_repo import BaseDatasetRepository, get_dataset_repository
from backend.validation.dataset_validator import DatasetValidator
from backend.schemas.dataset import (
    ColumnSchema, SchemaResponse, SummaryResponse, ColumnSummary, DatasetProfileResponse
)

class DatasetService:
    """Core service for loading, parsing, detecting types, generating schema and building profiles."""

    def __init__(self, repo: Optional[BaseDatasetRepository] = None):
        self.repo = repo or get_dataset_repository()

    def get_dataframe(self) -> pd.DataFrame:
        df = self.repo.get_dataframe()
        valid, errors = DatasetValidator.validate_dataframe(df)
        if not valid:
            raise ValueError(f"Dataset validation failed: {', '.join(errors)}")
        return df

    def get_schema(self) -> SchemaResponse:
        df = self.get_dataframe()
        columns_schema: List[ColumnSchema] = []
        categories: Dict[str, List[str]] = {
            "numeric": [],
            "categorical": [],
            "datetime": [],
            "boolean": [],
            "text": []
        }

        total_rows = len(df)
        for col_name in df.columns:
            series = df[col_name]
            inferred_type = DatasetValidator.classify_column_type(series)
            categories[inferred_type].append(col_name)

            null_cnt = int(series.isnull().sum())
            null_pct = round((null_cnt / total_rows) * 100, 2) if total_rows > 0 else 0.0
            unique_cnt = int(series.nunique(dropna=True))

            columns_schema.append(ColumnSchema(
                name=col_name,
                dtype=str(series.dtype),
                inferred_type=inferred_type,
                nullable=null_cnt > 0,
                null_count=null_cnt,
                null_percentage=null_pct,
                unique_values_count=unique_cnt
            ))

        return SchemaResponse(
            dataset_name="enterprise_multiagent_decision_support (official)",
            total_rows=total_rows,
            total_columns=len(df.columns),
            columns=columns_schema,
            column_categories=categories
        )

    def get_summary(self) -> SummaryResponse:
        df = self.get_dataframe()
        summaries: List[ColumnSummary] = []
        total_rows = len(df)

        for col in df.columns:
            series = df[col]
            inf_type = DatasetValidator.classify_column_type(series)
            missing = int(series.isnull().sum())
            unique = int(series.nunique(dropna=True))
            sample_vals = [x if not pd.isna(x) else None for x in series.dropna().head(5).tolist()]

            stats: Dict[str, Any] = {}
            if inf_type == "numeric":
                cleaned = series.dropna()
                if len(cleaned) > 0:
                    stats = {
                        "min": float(cleaned.min()),
                        "max": float(cleaned.max()),
                        "mean": round(float(cleaned.mean()), 4),
                        "std": round(float(cleaned.std()), 4) if len(cleaned) > 1 else 0.0,
                        "median": float(cleaned.median()),
                        "q25": float(cleaned.quantile(0.25)),
                        "q75": float(cleaned.quantile(0.75))
                    }
            elif inf_type in ("categorical", "boolean", "text"):
                val_counts = series.value_counts(dropna=True).head(5).to_dict()
                stats = {"top_frequencies": {str(k): int(v) for k, v in val_counts.items()}}
            elif inf_type == "datetime":
                dt_series = pd.to_datetime(series, errors='coerce').dropna()
                if len(dt_series) > 0:
                    stats = {
                        "min_date": str(dt_series.min()),
                        "max_date": str(dt_series.max())
                    }

            summaries.append(ColumnSummary(
                name=col,
                inferred_type=inf_type,
                count=total_rows - missing,
                missing=missing,
                unique=unique,
                sample_values=sample_vals,
                stats=stats
            ))

        return SummaryResponse(
            dataset_name="enterprise_multiagent_decision_support (official)",
            total_rows=total_rows,
            total_columns=len(df.columns),
            column_summaries=summaries
        )

    def get_profile(self) -> DatasetProfileResponse:
        df = self.get_dataframe()
        schema = self.get_schema()
        
        total_cells = df.shape[0] * df.shape[1]
        missing_cells = int(df.isnull().sum().sum())
        missing_pct = round((missing_cells / total_cells) * 100, 2) if total_cells > 0 else 0.0
        dup_rows = int(df.duplicated().sum())

        field_classifications = schema.column_categories
        column_types_breakdown = {k: len(v) for k, v in field_classifications.items()}

        numeric_stats: Dict[str, Dict[str, Any]] = {}
        for col in field_classifications["numeric"]:
            s = df[col].dropna()
            if len(s) > 0:
                numeric_stats[col] = {
                    "count": int(s.count()),
                    "mean": round(float(s.mean()), 4),
                    "std": round(float(s.std()), 4) if len(s) > 1 else 0.0,
                    "min": float(s.min()),
                    "max": float(s.max()),
                    "skewness": round(float(s.skew()), 4) if len(s) > 2 else 0.0
                }

        cat_dist: Dict[str, Dict[str, int]] = {}
        for col in field_classifications["categorical"] + field_classifications["boolean"]:
            counts = df[col].value_counts(dropna=True).head(10).to_dict()
            cat_dist[col] = {str(k): int(v) for k, v in counts.items()}

        # Simple data quality score: 100 - missing_percentage - duplicate_percentage penalty
        dup_pct = (dup_rows / len(df)) * 100 if len(df) > 0 else 0.0
        quality_score = max(0.0, round(100.0 - missing_pct - dup_pct, 2))

        return DatasetProfileResponse(
            dataset_name="enterprise_multiagent_decision_support (official)",
            shape={"rows": df.shape[0], "columns": df.shape[1]},
            memory_usage_bytes=int(df.memory_usage(deep=True).sum()),
            column_types_breakdown=column_types_breakdown,
            missing_cells_total=missing_cells,
            missing_cells_percentage=missing_pct,
            duplicate_rows=dup_rows,
            field_classifications=field_classifications,
            numeric_stats=numeric_stats,
            categorical_distribution=cat_dist,
            data_quality_score=quality_score
        )

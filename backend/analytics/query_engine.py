from typing import Dict, Any, List, Optional, Union
import pandas as pd
import numpy as np

from backend.services.dataset_service import DatasetService
from backend.schemas.query import StructuredQuery, QueryResultResponse, FilterCondition, SortCondition

class QueryEngine:
    """Safe generic query engine enforcing schema validation and zero arbitrary execution."""

    AGGREGATION_MAP = {
        "sum": "sum",
        "avg": "mean",
        "average": "mean",
        "mean": "mean",
        "count": "count",
        "min": "min",
        "minimum": "min",
        "max": "max",
        "maximum": "max",
        "std": "std",
        "median": "median"
    }

    def __init__(self, dataset_service: Optional[DatasetService] = None):
        self.dataset_service = dataset_service or DatasetService()

    def execute_query(self, query: StructuredQuery) -> QueryResultResponse:
        schema = self.dataset_service.get_schema()
        valid_columns = {col.name: col for col in schema.columns}
        
        df = self.dataset_service.get_dataframe()
        
        fields_used = set()
        filters_used_meta = []

        # 1. Apply Filters
        if query.filters:
            for f in query.filters:
                if f.field not in valid_columns:
                    raise ValueError(f"Invalid filter field: '{f.field}'. Valid fields are: {list(valid_columns.keys())}")
                fields_used.add(f.field)
                df = self._apply_filter(df, f)
                filters_used_meta.append({"field": f.field, "operator": f.operator, "value": f.value})

        # Parse dimensions and metrics
        dimensions = []
        if query.dimension:
            dimensions = [query.dimension] if isinstance(query.dimension, str) else query.dimension
            for d in dimensions:
                if d not in valid_columns:
                    raise ValueError(f"Invalid dimension field: '{d}'.")
                fields_used.add(d)

        metrics = []
        if query.metric:
            metrics = [query.metric] if isinstance(query.metric, str) else query.metric
            for m in metrics:
                if m not in valid_columns:
                    raise ValueError(f"Invalid metric field: '{m}'.")
                fields_used.add(m)

        # 2. Aggregation / Grouping Logic
        result_df = df
        agg_func_name = None

        if query.aggregation:
            agg_lower = query.aggregation.lower()
            if agg_lower not in self.AGGREGATION_MAP:
                raise ValueError(f"Unsupported aggregation '{query.aggregation}'. Supported: {list(self.AGGREGATION_MAP.keys())}")
            agg_func_name = self.AGGREGATION_MAP[agg_lower]

            if dimensions and metrics:
                # Group by dimensions and aggregate metrics
                result_df = df.groupby(dimensions, as_index=False)[metrics].agg(agg_func_name)
            elif dimensions and not metrics:
                # Group by dimensions with count
                result_df = df.groupby(dimensions, as_index=False).size().rename(columns={"size": "count"})
            elif metrics and not dimensions:
                # Global aggregation over metrics
                agg_res = df[metrics].agg(agg_func_name)
                if isinstance(agg_res, pd.Series):
                    result_df = pd.DataFrame([agg_res.to_dict()])
                else:
                    result_df = pd.DataFrame([agg_res])
            else:
                # No dimensions or metrics provided, default count
                result_df = pd.DataFrame([{"count": len(df)}])
        elif dimensions or metrics:
            # Simple select / projection with dimensions & metrics if no agg specified
            cols_to_select = dimensions + metrics
            result_df = df[cols_to_select]
        else:
            # No aggregation, dimensions, or metrics specified -> Return full row records
            result_df = df


        # 3. Sorting
        if query.sort:
            if isinstance(query.sort, str):
                sort_lower = query.sort.lower()
                ascending = sort_lower in ("asc", "ascending")
                if metrics:
                    result_df = result_df.sort_values(by=metrics[0], ascending=ascending)
                elif dimensions:
                    result_df = result_df.sort_values(by=dimensions[0], ascending=ascending)
            elif isinstance(query.sort, list):
                sort_fields = []
                ascending_list = []
                for s in query.sort:
                    if s.field in result_df.columns:
                        sort_fields.append(s.field)
                        ascending_list.append(s.direction.lower() in ("asc", "ascending"))
                if sort_fields:
                    result_df = result_df.sort_values(by=sort_fields, ascending=ascending_list)

        # 4. Limit & Offset (Top-N)
        offset = query.offset or 0
        if offset > 0:
            result_df = result_df.iloc[offset:]
        if query.limit is not None and query.limit > 0:
            result_df = result_df.head(query.limit)

        # Sanitize NaN/Inf for JSON response
        result_records = result_df.replace({np.nan: None}).to_dict(orient="records")

        return QueryResultResponse(
            result=result_records,
            fields_used=sorted(list(fields_used)),
            filters_used=filters_used_meta,
            aggregation=agg_func_name,
            record_count=len(result_records),
            data_source="enterprise_multiagent_decision_support (official)",
            dataset_version="2.0.0-official"
        )

    def _apply_filter(self, df: pd.DataFrame, f: FilterCondition) -> pd.DataFrame:
        col = f.field
        op = f.operator.lower()
        val = f.value

        col_series = df[col]
        col_dtype = str(col_series.dtype)

        # ── Boolean coercion ──────────────────────────────────────────────
        # Handles True/False stored as object/string in the DataFrame
        if isinstance(val, bool) or (isinstance(val, str) and val.lower() in ("true", "false", "1", "0", "yes", "no")):
            if isinstance(val, str):
                val_bool = val.lower() in ("true", "1", "yes")
            else:
                val_bool = bool(val)
            # Try to coerce column to bool for comparison
            try:
                if col_dtype == "object":
                    coerced = col_series.map(
                        lambda v: str(v).strip().lower() in ("true", "1", "yes")
                        if pd.notna(v) else False
                    )
                    if op in ("eq", "=="):
                        return df[coerced == val_bool]
                    elif op in ("ne", "!="):
                        return df[coerced != val_bool]
                elif "bool" in col_dtype:
                    if op in ("eq", "=="):
                        return df[col_series == val_bool]
                    elif op in ("ne", "!="):
                        return df[col_series != val_bool]
            except Exception:
                pass  # fall through to generic comparison

        # ── String case-insensitive eq/ne ─────────────────────────────────
        if op in ("eq", "==") and isinstance(val, str) and col_dtype == "object":
            return df[col_series.str.strip().str.lower() == val.strip().lower()]
        elif op in ("ne", "!=") and isinstance(val, str) and col_dtype == "object":
            return df[col_series.str.strip().str.lower() != val.strip().lower()]

        if op in ("eq", "=="):
            return df[col_series == val]
        elif op in ("ne", "!="):
            return df[col_series != val]
        elif op in ("gt", ">"):
            return df[col_series > val]
        elif op in ("gte", ">="):
            return df[col_series >= val]
        elif op in ("lt", "<"):
            return df[col_series < val]
        elif op in ("lte", "<="):
            return df[col_series <= val]
        elif op in ("in", "includes"):
            val_list = val if isinstance(val, list) else [val]
            # Case-insensitive for string columns
            if col_dtype == "object":
                val_lower = [str(v).lower() for v in val_list]
                return df[col_series.str.lower().isin(val_lower)]
            return df[col_series.isin(val_list)]
        elif op in ("contains", "like"):
            return df[col_series.astype(str).str.contains(str(val), case=False, na=False)]
        elif op == "between":
            if isinstance(val, list) and len(val) == 2:
                return df[(col_series >= val[0]) & (col_series <= val[1])]
            raise ValueError("Operator 'between' requires a list of 2 values [start, end].")
        else:
            raise ValueError(f"Unsupported filter operator '{f.operator}'.")

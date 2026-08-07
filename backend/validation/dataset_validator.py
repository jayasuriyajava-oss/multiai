import warnings
from typing import Tuple, List
import pandas as pd


class DatasetValidator:
    """Validates dataset integrity and loading safety without mutating the original source."""

    @staticmethod
    def validate_dataframe(df: pd.DataFrame) -> Tuple[bool, List[str]]:
        errors = []
        if df.empty:
            errors.append("Dataset is completely empty.")
        if len(df.columns) == 0:
            errors.append("Dataset has no columns.")

        # Check for unreadable/unnamed columns
        unnamed_cols = [c for c in df.columns if "Unnamed:" in str(c)]
        if unnamed_cols:
            errors.append(f"Found unnamed/corrupted columns: {unnamed_cols}")

        return len(errors) == 0, errors

    @staticmethod
    def classify_column_type(series: pd.Series) -> str:
        """Categorizes column into numeric, datetime, boolean, categorical, or text."""
        # 1. Native bool dtype (Excel/pandas bool)
        if pd.api.types.is_bool_dtype(series):
            return "boolean"

        # 2. Native datetime dtype (Excel reads dates as datetime64 automatically)
        if pd.api.types.is_datetime64_any_dtype(series):
            return "datetime"

        # 3. Numeric — distinguish pure boolean integers (0/1 only)
        if pd.api.types.is_numeric_dtype(series):
            unique_vals = series.dropna().unique()
            if len(unique_vals) <= 2 and set(unique_vals).issubset({0, 1, 0.0, 1.0}):
                return "boolean"
            return "numeric"

        # 4. Object / string columns
        if series.dtype == "object" or str(series.dtype).startswith("string"):
            non_null = series.dropna()
            if len(non_null) == 0:
                return "categorical"

            # Try datetime parse only on small sample — suppress all warnings
            sample = non_null.head(50)
            try:
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    parsed = pd.to_datetime(sample, errors="raise", format="mixed")
                    if parsed.notna().all():
                        return "datetime"
            except Exception:
                pass

            # Categorical vs text by unique-value ratio
            unique_count = series.nunique()
            total_count = len(series)
            if total_count > 0 and (unique_count / total_count < 0.5 or unique_count <= 50):
                return "categorical"
            return "text"

        return "categorical"

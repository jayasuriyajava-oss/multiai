import pytest
import pandas as pd
from backend.services.dataset_service import DatasetService
from backend.data.dataset_repo import DatasetRepository

def test_dataset_repository_load():
    repo = DatasetRepository()
    df = repo.get_dataframe()
    assert isinstance(df, pd.DataFrame)
    assert not df.empty
    assert len(df) == 15
    assert len(df.columns) == 10

def test_dataset_repository_immutability():
    repo = DatasetRepository()
    df1 = repo.get_dataframe()
    df1.drop(columns=[df1.columns[0]], inplace=True)
    
    # Fetching again must return intact dataset
    df2 = repo.get_dataframe()
    assert len(df2.columns) == 10

def test_dataset_service_schema():
    service = DatasetService()
    schema = service.get_schema()
    
    assert schema.total_rows == 15
    assert schema.total_columns == 10
    assert "sales_amount" in schema.column_categories["numeric"]
    assert "transaction_date" in schema.column_categories["datetime"]
    assert "returns_flag" in schema.column_categories["boolean"]
    assert "region" in schema.column_categories["categorical"]

def test_dataset_service_summary():
    service = DatasetService()
    summary = service.get_summary()
    
    assert len(summary.column_summaries) == 10
    sales_sum = next(s for s in summary.column_summaries if s.name == "sales_amount")
    assert sales_sum.inferred_type == "numeric"
    assert "min" in sales_sum.stats
    assert "max" in sales_sum.stats
    assert sales_sum.stats["min"] == 8500.75

def test_dataset_service_profile():
    service = DatasetService()
    profile = service.get_profile()
    
    assert profile.shape["rows"] == 15
    assert profile.shape["columns"] == 10
    assert profile.duplicate_rows == 0
    assert profile.data_quality_score == 100.0

import pytest
import pandas as pd
from backend.database.config import DatabaseConfig
from backend.database.connection import ConnectionManager
from backend.database.migrator import DatabaseMigrator
from backend.data.dataset_repo import CSVDatasetRepository, PostgresDatasetRepository, get_dataset_repository

def test_database_migration_and_equivalence(tmp_path):
    db_file = tmp_path / "test_enterprise.db"
    db_url = f"sqlite:///{db_file}"
    
    # 1. Run migration into SQLite DB
    migrated_rows = DatabaseMigrator.migrate(db_url=db_url)
    assert migrated_rows > 0

    # 2. Instantiate CSV and Relational Repositories
    csv_repo = CSVDatasetRepository()
    db_repo = PostgresDatasetRepository(db_url=db_url, auto_migrate=False)

    df_csv = csv_repo.get_dataframe()
    df_db = db_repo.get_dataframe()

    # 3. Equivalence check
    assert len(df_csv) == len(df_db)
    assert set(df_csv.columns) == set(df_db.columns)
    assert df_csv["sales_amount"].sum() == pytest.approx(df_db["sales_amount"].sum())
    assert df_csv["quantity"].sum() == df_db["quantity"].sum()

def test_read_only_query_security(tmp_path):
    db_file = tmp_path / "test_sec.db"
    db_url = f"sqlite:///{db_file}"
    DatabaseMigrator.migrate(db_url=db_url)

    # Valid SELECT query
    df = ConnectionManager.execute_read_only("SELECT * FROM enterprise_transactions WHERE region = 'Europe'", db_url=db_url)
    assert len(df) > 0

    # Unauthorized mutation attempt
    with pytest.raises(PermissionError):
        ConnectionManager.execute_read_only("DROP TABLE enterprise_transactions", db_url=db_url)

    with pytest.raises(PermissionError):
        ConnectionManager.execute_read_only("DELETE FROM enterprise_transactions", db_url=db_url)

def test_parameterized_queries(tmp_path):
    db_file = tmp_path / "test_param.db"
    db_url = f"sqlite:///{db_file}"
    DatabaseMigrator.migrate(db_url=db_url)

    sql = "SELECT * FROM enterprise_transactions WHERE region = :region"
    df = ConnectionManager.execute_read_only(sql, params={"region": "North America"}, db_url=db_url)
    assert len(df) > 0
    assert (df["region"] == "North America").all()

"""
backend/data/dataset_repo.py
────────────────────────────────────────────────────────────────────────────
Dataset repository layer.

ALL components obtain the dataset through this module.
The ONLY authoritative source is:
    backend/config/dataset_config.py → data/official/<single_file>

No component should hard-code a dataset filename.
"""

import os
import warnings
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Optional
import pandas as pd

from backend.config.dataset_config import OfficialDatasetConfig
from backend.database.config import DatabaseConfig
from backend.database.connection import ConnectionManager
from backend.database.migrator import DatabaseMigrator


# ────────────────────────────────────────────────────────────────────────────
# Abstract base
# ────────────────────────────────────────────────────────────────────────────

class BaseDatasetRepository(ABC):
    """Abstract dataset repository — zero-agent-rewrite abstraction layer."""

    @abstractmethod
    def get_dataframe(self) -> pd.DataFrame:
        """Return DataFrame representation of the enterprise dataset."""

    @abstractmethod
    def reload(self) -> pd.DataFrame:
        """Reload / refresh the cached dataset."""

    @abstractmethod
    def get_dataset_version(self) -> str:
        """Return the active dataset version string."""

    @abstractmethod
    def get_source_path(self) -> str:
        """Return the absolute path of the loaded source file."""


# ────────────────────────────────────────────────────────────────────────────
# Official Dataset Loader  (primary — reads from data/official/)
# ────────────────────────────────────────────────────────────────────────────

class CSVDatasetRepository(BaseDatasetRepository):
    """
    Official dataset repository.

    Loads the single file found in data/official/ via OfficialDatasetConfig.
    Supports .csv, .xlsx, .xls.
    Never loads mock or legacy files.
    """

    def __init__(self, dataset_path: Optional[str] = None):
        import threading
        if dataset_path is None:
            # Use centralized config — never guess a path
            resolved = OfficialDatasetConfig.resolve_dataset_path()
            self._dataset_path = Path(resolved)
        else:
            self._dataset_path = Path(dataset_path)

        self._df_cache: Optional[pd.DataFrame] = None
        self._version = "2.0.0-official"
        self._lock = threading.Lock()

    # ── public interface ────────────────────────────────────────────────────

    def get_source_path(self) -> str:
        return str(self._dataset_path)

    def get_dataset_version(self) -> str:
        return self._version

    def set_dataset_version(self, version: str) -> None:
        self._version = version

    def get_dataframe(self) -> pd.DataFrame:
        with self._lock:
            if self._df_cache is None:
                self._df_cache = self._load()
        return self._df_cache.copy(deep=True)

    def reload(self) -> pd.DataFrame:
        with self._lock:
            self._df_cache = None
        return self.get_dataframe()


    # ── private helpers ─────────────────────────────────────────────────────

    def _load(self) -> pd.DataFrame:
        path = self._dataset_path
        if not path.exists():
            raise FileNotFoundError(
                f"Official dataset not found at {path}. "
                "Place the cleaned hackathon file inside data/official/."
            )

        suffix = path.suffix.lower()
        if suffix in (".xlsx", ".xls"):
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                df = pd.read_excel(str(path), engine="openpyxl")
        elif suffix == ".csv":
            df = pd.read_csv(str(path))
        else:
            raise ValueError(f"Unsupported file format: {suffix}")

        # Normalize boolean columns that CSV round-trips may store as strings
        for col in ("Anomaly_Detected", "SLA_Breached", "Requires_Human_Review"):
            if col in df.columns and df[col].dtype == object:
                df[col] = df[col].map(
                    lambda v: True if str(v).strip().lower() in ("true", "1", "yes") else False
                )

        return df


# ────────────────────────────────────────────────────────────────────────────
# PostgreSQL / relational repository  (optional — Phase 13 feature)
# ────────────────────────────────────────────────────────────────────────────

class PostgresDatasetRepository(BaseDatasetRepository):
    """PostgreSQL repository adapter with connection pooling & query timeouts."""

    def __init__(self, db_url: Optional[str] = None, auto_migrate: bool = True):
        self.db_url = db_url or DatabaseConfig.get_database_url()
        self._df_cache: Optional[pd.DataFrame] = None
        self._version = "2.0.0-official"
        if auto_migrate:
            self._ensure_migrated()

    def get_source_path(self) -> str:
        return f"postgresql://{self.db_url}"

    def get_dataset_version(self) -> str:
        return self._version

    def set_dataset_version(self, version: str) -> None:
        self._version = version

    def _ensure_migrated(self) -> None:
        try:
            df = ConnectionManager.execute_read_only(
                "SELECT * FROM enterprise_transactions LIMIT 1", db_url=self.db_url
            )
            if df is None or len(df) == 0:
                DatabaseMigrator.migrate(db_url=self.db_url)
        except Exception:
            DatabaseMigrator.migrate(db_url=self.db_url)

    def get_dataframe(self) -> pd.DataFrame:
        sql = "SELECT * FROM enterprise_transactions ORDER BY transaction_id ASC"
        return ConnectionManager.execute_read_only(sql, db_url=self.db_url)

    def reload(self) -> pd.DataFrame:
        self._df_cache = None
        return self.get_dataframe()


# ────────────────────────────────────────────────────────────────────────────
# Backward-compat alias + factory
# ────────────────────────────────────────────────────────────────────────────

DatasetRepository = CSVDatasetRepository


_global_repo = None

def get_dataset_repository(repo_type: Optional[str] = None) -> BaseDatasetRepository:
    """Factory — returns the configured repository adapter."""
    global _global_repo
    if _global_repo is not None:
        return _global_repo
        
    selected = (repo_type or DatabaseConfig.get_repository_type()).lower().strip()
    if selected in ("postgres", "postgresql", "sqlite", "sql"):
        _global_repo = PostgresDatasetRepository()
    else:
        _global_repo = CSVDatasetRepository()
    return _global_repo

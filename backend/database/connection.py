import re
from typing import Dict, Any, List, Optional
from sqlalchemy import create_engine, text, Engine
from sqlalchemy.pool import QueuePool, NullPool
import pandas as pd

from backend.database.config import DatabaseConfig

class ConnectionManager:
    """Manages database connection pool, statement timeouts, and safe read-only query execution."""

    _engine: Optional[Engine] = None

    @classmethod
    def get_engine(cls, db_url: Optional[str] = None) -> Engine:
        target_url = db_url or DatabaseConfig.get_database_url()
        
        if cls._engine is None or str(cls._engine.url) != target_url:
            connect_args = {}
            if target_url.startswith("sqlite"):
                timeout = int(DatabaseConfig.get_query_timeout_seconds())
                connect_args["timeout"] = timeout
                cls._engine = create_engine(
                    target_url,
                    connect_args=connect_args,
                    poolclass=NullPool,
                    echo=False
                )
            else:
                # PostgreSQL / Supabase
                timeout_ms = int(DatabaseConfig.get_query_timeout_seconds() * 1000)
                connect_args["options"] = f"-c statement_timeout={timeout_ms}ms"
                cls._engine = create_engine(
                    target_url,
                    connect_args=connect_args,
                    poolclass=QueuePool,
                    pool_size=DatabaseConfig.get_pool_size(),
                    max_overflow=DatabaseConfig.get_max_overflow(),
                    pool_timeout=DatabaseConfig.get_pool_timeout(),
                    pool_recycle=3600,
                    echo=False
                )
        return cls._engine

    @classmethod
    def reset_engine(cls):
        if cls._engine:
            cls._engine.dispose()
            cls._engine = None

    @classmethod
    def validate_read_only_query(cls, sql_query: str):
        """Ensures sql_query contains only read-only SELECT operations."""
        cleaned = re.sub(r'--.*', '', sql_query)  # Strip inline comments
        cleaned = re.sub(r'/\*.*?\*/', '', cleaned, flags=re.DOTALL).strip()  # Strip block comments
        
        # Disallow non-select statements
        forbidden_keywords = [
            r'\bINSERT\b', r'\bUPDATE\b', r'\bDELETE\b', r'\bDROP\b',
            r'\bALTER\b', r'\bCREATE\b', r'\bTRUNCATE\b', r'\bGRANT\b',
            r'\bREVOKE\b', r'\bEXEC\b', r'\bEXECUTE\b'
        ]
        
        for pattern in forbidden_keywords:
            if re.search(pattern, cleaned, re.IGNORECASE):
                raise PermissionError(f"Security error: Query contains unauthorized keyword matching '{pattern}'. Only read-only SELECT statements are allowed.")

        # Ensure starts with SELECT or WITH
        if not re.match(r'^\s*(SELECT|WITH)\b', cleaned, re.IGNORECASE):
            raise PermissionError("Security error: Query must begin with SELECT or WITH.")

    @classmethod
    def execute_read_only(cls, sql_query: str, params: Optional[Dict[str, Any]] = None, db_url: Optional[str] = None) -> pd.DataFrame:
        """Executes parameterized read-only SQL query and returns result as a pandas DataFrame."""
        cls.validate_read_only_query(sql_query)
        engine = cls.get_engine(db_url)

        with engine.connect() as conn:
            # Set transaction read-only if supported (PostgreSQL)
            if engine.dialect.name == "postgresql":
                conn.execute(text("SET TRANSACTION READ ONLY"))
            
            df = pd.read_sql_query(sql=text(sql_query), con=conn, params=params or {})
            return df

import os
from typing import Optional

class DatabaseConfig:
    """Database configuration options for dataset repository migration."""
    
    @staticmethod
    def get_repository_type() -> str:
        """Returns 'csv', 'postgres', or 'sqlite'. Defaults to 'csv' unless configured."""
        return os.getenv("DATA_REPOSITORY_TYPE", "csv").lower().strip()
    
    @staticmethod
    def get_database_url() -> str:
        """Returns database URL for PostgreSQL/Supabase or SQLite."""
        url = os.getenv("DATABASE_URL")
        if url:
            return url
        
        # Check standard Postgres env vars
        user = os.getenv("POSTGRES_USER")
        password = os.getenv("POSTGRES_PASSWORD")
        host = os.getenv("POSTGRES_HOST", "localhost")
        port = os.getenv("POSTGRES_PORT", "5432")
        db = os.getenv("POSTGRES_DB", "aigoat")
        
        if user and password:
            return f"postgresql://{user}:{password}@{host}:{port}/{db}"
        
        # Default fallback to SQLite database in datasets folder for local execution/testing
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        db_path = os.path.join(base_dir, "datasets", "enterprise_dataset.db")
        return f"sqlite:///{db_path}"

    @staticmethod
    def get_pool_size() -> int:
        return int(os.getenv("DB_POOL_SIZE", "10"))

    @staticmethod
    def get_max_overflow() -> int:
        return int(os.getenv("DB_MAX_OVERFLOW", "20"))

    @staticmethod
    def get_pool_timeout() -> int:
        return int(os.getenv("DB_POOL_TIMEOUT", "30"))

    @staticmethod
    def get_query_timeout_seconds() -> float:
        return float(os.getenv("DB_QUERY_TIMEOUT", "5.0"))

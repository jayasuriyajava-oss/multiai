import os
import pandas as pd
from sqlalchemy import text
from typing import Optional

from backend.database.connection import ConnectionManager
from backend.database.schema import metadata

class DatabaseMigrator:
    """Imports official dataset into relational database storage and builds indexes."""

    @classmethod
    def migrate(cls, csv_path: Optional[str] = None, db_url: Optional[str] = None) -> int:
        engine = ConnectionManager.get_engine(db_url)
        metadata.create_all(engine)

        if csv_path is None:
            base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            csv_path = os.path.join(base_dir, "datasets", "enterprise_dataset.csv")

        if not os.path.exists(csv_path):
            raise FileNotFoundError(f"Dataset CSV for migration not found at {csv_path}")

        df = pd.read_csv(csv_path)
        if "transaction_date" in df.columns:
            df["transaction_date"] = pd.to_datetime(df["transaction_date"]).dt.strftime("%Y-%m-%d")

        with engine.begin() as conn:
            # Overwrite or populate table
            df.to_sql("enterprise_transactions", con=conn, if_exists="replace", index=False)
            
            # Ensure indexes are recreated if using Postgres/SQLite
            dialect = engine.dialect.name
            if dialect == "sqlite":
                conn.execute(text("CREATE INDEX IF NOT EXISTS idx_enterprise_txn_date ON enterprise_transactions (transaction_date)"))
                conn.execute(text("CREATE INDEX IF NOT EXISTS idx_enterprise_region ON enterprise_transactions (region)"))
                conn.execute(text("CREATE INDEX IF NOT EXISTS idx_enterprise_product_cat ON enterprise_transactions (product_category)"))
                conn.execute(text("CREATE INDEX IF NOT EXISTS idx_enterprise_customer_id ON enterprise_transactions (customer_id)"))
                conn.execute(text("CREATE INDEX IF NOT EXISTS idx_enterprise_returns_flag ON enterprise_transactions (returns_flag)"))
            elif dialect == "postgresql":
                conn.execute(text("CREATE INDEX IF NOT EXISTS idx_enterprise_txn_date ON enterprise_transactions (transaction_date)"))
                conn.execute(text("CREATE INDEX IF NOT EXISTS idx_enterprise_region ON enterprise_transactions (region)"))
                conn.execute(text("CREATE INDEX IF NOT EXISTS idx_enterprise_product_cat ON enterprise_transactions (product_category)"))
                conn.execute(text("CREATE INDEX IF NOT EXISTS idx_enterprise_customer_id ON enterprise_transactions (customer_id)"))
                conn.execute(text("CREATE INDEX IF NOT EXISTS idx_enterprise_returns_flag ON enterprise_transactions (returns_flag)"))

        return len(df)

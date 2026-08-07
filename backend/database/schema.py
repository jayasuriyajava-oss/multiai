from sqlalchemy import (
    MetaData, Table, Column, String, Float, Integer, Boolean, Date, Index
)

metadata = MetaData()

# Relational table schema for enterprise dataset
enterprise_transactions = Table(
    "enterprise_transactions",
    metadata,
    Column("transaction_id", String(50), primary_key=True),
    Column("transaction_date", Date, nullable=False),
    Column("customer_id", String(50), nullable=False),
    Column("region", String(100), nullable=False),
    Column("product_category", String(100), nullable=False),
    Column("sales_amount", Float, nullable=False),
    Column("quantity", Integer, nullable=False),
    Column("discount_pct", Float, nullable=False),
    Column("returns_flag", Boolean, nullable=False, default=False),
    Column("customer_satisfaction", Float, nullable=True),
    
    # Indexes on frequently filtered and grouped fields
    Index("idx_enterprise_txn_date", "transaction_date"),
    Index("idx_enterprise_region", "region"),
    Index("idx_enterprise_product_cat", "product_category"),
    Index("idx_enterprise_customer_id", "customer_id"),
    Index("idx_enterprise_returns_flag", "returns_flag")
)

# Table schema for sync audit logs (Phase 14 requirements)
sync_audit_logs = Table(
    "sync_audit_logs",
    metadata,
    Column("sync_id", String(100), primary_key=True),
    Column("timestamp", String(50), nullable=False),
    Column("source_type", String(50), nullable=False), # e.g., 'CSV/XLSX', 'REST_API', 'CRM', 'ERP'
    Column("source_name", String(255), nullable=False),
    Column("status", String(50), nullable=False), # 'SUCCESS', 'FAILED', 'PARTIAL'
    Column("records_processed", Integer, nullable=False, default=0),
    Column("records_inserted", Integer, nullable=False, default=0),
    Column("records_updated", Integer, nullable=False, default=0),
    Column("duplicates_skipped", Integer, nullable=False, default=0),
    Column("schema_version", String(50), nullable=False, default="1.0.0"),
    Column("dataset_version", String(50), nullable=False, default="1.0.0"),
    Column("details", String(1000), nullable=True)
)

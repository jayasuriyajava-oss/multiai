import uuid
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional, Tuple
import pandas as pd
from sqlalchemy import text

from backend.data.dataset_repo import BaseDatasetRepository, get_dataset_repository, CSVDatasetRepository, PostgresDatasetRepository
from backend.validation.dataset_validator import DatasetValidator
from backend.services.sync_connectors import BaseIngestionConnector
from backend.database.connection import ConnectionManager
from backend.database.config import DatabaseConfig

class SyncAuditLogger:
    """Manages persistent and in-memory audit logs for synchronization operations."""
    
    _in_memory_logs: List[Dict[str, Any]] = []

    @classmethod
    def log_sync(cls, log_entry: Dict[str, Any], db_url: Optional[str] = None):
        cls._in_memory_logs.append(log_entry)
        try:
            engine = ConnectionManager.get_engine(db_url)
            with engine.begin() as conn:
                conn.execute(
                    text("""
                        INSERT INTO sync_audit_logs 
                        (sync_id, timestamp, source_type, source_name, status, records_processed, 
                         records_inserted, records_updated, duplicates_skipped, schema_version, dataset_version, details)
                        VALUES 
                        (:sync_id, :timestamp, :source_type, :source_name, :status, :records_processed, 
                         :records_inserted, :records_updated, :duplicates_skipped, :schema_version, :dataset_version, :details)
                    """),
                    log_entry
                )
        except Exception:
            # Fallback to in-memory log if DB not initialized
            pass

    @classmethod
    def get_logs(cls) -> List[Dict[str, Any]]:
        try:
            df = ConnectionManager.execute_read_only("SELECT * FROM sync_audit_logs ORDER BY timestamp DESC")
            if df is not None and len(df) > 0:
                return df.to_dict(orient="records")
        except Exception:
            pass
        return list(reversed(cls._in_memory_logs))


class EnterpriseSyncService:
    """Enterprise data synchronization engine with validation, duplicate detection, upsert, versioning, and audit logging."""

    def __init__(self, repo: Optional[BaseDatasetRepository] = None):
        self.repo = repo or get_dataset_repository()
        self._current_version = "1.0.0"

    def get_dataset_version(self) -> str:
        return self._current_version

    def synchronize(self, connector: BaseIngestionConnector) -> Dict[str, Any]:
        sync_id = f"SYNC-{uuid.uuid4().hex[:8]}"
        timestamp = datetime.now(timezone.utc).isoformat()
        source_type = connector.get_source_type()
        source_name = connector.get_source_name()

        try:
            # 1. Fetch data from connector
            raw_df = connector.fetch_data()
            records_processed = len(raw_df)

            # 2. Validation check
            valid, errors = DatasetValidator.validate_dataframe(raw_df)
            if not valid:
                log_entry = {
                    "sync_id": sync_id,
                    "timestamp": timestamp,
                    "source_type": source_type,
                    "source_name": source_name,
                    "status": "FAILED",
                    "records_processed": records_processed,
                    "records_inserted": 0,
                    "records_updated": 0,
                    "duplicates_skipped": 0,
                    "schema_version": "1.0.0",
                    "dataset_version": self._current_version,
                    "details": f"Validation failed: {'; '.join(errors)}"
                }
                SyncAuditLogger.log_sync(log_entry)
                return log_entry

            # 3. Schema compatibility check
            current_df = self.repo.get_dataframe()
            missing_cols = [c for c in current_df.columns if c not in raw_df.columns]
            if missing_cols:
                # If some non-essential columns missing, fill with NA or report incompatibility
                for mc in missing_cols:
                    raw_df[mc] = None

            # 4. Duplicate detection & Upsert calculation
            primary_key = "transaction_id" if "transaction_id" in raw_df.columns else raw_df.columns[0]
            existing_keys = set(current_df[primary_key].astype(str))
            
            new_records = []
            updated_records = []
            duplicates_skipped = 0

            for _, row in raw_df.iterrows():
                key_val = str(row[primary_key])
                if key_val in existing_keys:
                    updated_records.append(row.to_dict())
                else:
                    new_records.append(row.to_dict())

            records_inserted = len(new_records)
            records_updated = len(updated_records)

            # 5. Perform Insert/Update on active dataset storage
            if records_inserted > 0 or records_updated > 0:
                combined_df = current_df.copy()
                if records_updated > 0:
                    upd_df = pd.DataFrame(updated_records)
                    combined_df = combined_df[~combined_df[primary_key].astype(str).isin(upd_df[primary_key].astype(str))]
                    combined_df = pd.concat([combined_df, upd_df], ignore_index=True)
                if records_inserted > 0:
                    ins_df = pd.DataFrame(new_records)
                    combined_df = pd.concat([combined_df, ins_df], ignore_index=True)

                # Persist to CSV if CSV repo
                csv_path = getattr(self.repo, "dataset_path", None)
                if csv_path and os.path.exists(csv_path):
                    combined_df.to_csv(csv_path, index=False)

                # Update database if Postgres/SQLite
                try:
                    engine = ConnectionManager.get_engine()
                    with engine.begin() as conn:
                        combined_df.to_sql("enterprise_transactions", con=conn, if_exists="replace", index=False)
                except Exception:
                    pass

                # 6. Bump dataset version
                v_parts = self._current_version.split(".")
                v_parts[-1] = str(int(v_parts[-1]) + 1)
                self._current_version = ".".join(v_parts)

                # 7. Reload repository cache so AI immediately queries latest data
                self.repo.reload()

            log_entry = {
                "sync_id": sync_id,
                "timestamp": timestamp,
                "source_type": source_type,
                "source_name": source_name,
                "status": "SUCCESS",
                "records_processed": records_processed,
                "records_inserted": records_inserted,
                "records_updated": records_updated,
                "duplicates_skipped": duplicates_skipped,
                "schema_version": "1.0.0",
                "dataset_version": self._current_version,
                "details": f"Successfully synchronized {records_processed} records. Incremented version to {self._current_version}."
            }
            SyncAuditLogger.log_sync(log_entry)
            return log_entry

        except Exception as e:
            log_entry = {
                "sync_id": sync_id,
                "timestamp": timestamp,
                "source_type": source_type,
                "source_name": source_name,
                "status": "FAILED",
                "records_processed": 0,
                "records_inserted": 0,
                "records_updated": 0,
                "duplicates_skipped": 0,
                "schema_version": "1.0.0",
                "dataset_version": self._current_version,
                "details": f"Synchronization error: {str(e)}"
            }
            SyncAuditLogger.log_sync(log_entry)
            return log_entry

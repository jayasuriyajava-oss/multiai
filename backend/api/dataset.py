from datetime import datetime, timezone
from fastapi import APIRouter
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
import pandas as pd

from backend.services.dataset_service import DatasetService
from backend.config.dataset_config import OfficialDatasetConfig
from backend.schemas.dataset import SchemaResponse, SummaryResponse, DatasetProfileResponse

router = APIRouter(prefix="/dataset", tags=["Dataset"])


# ── Response model for /dataset/status ─────────────────────────────────────

class DatasetStatusResponse(BaseModel):
    status: str                         # READY | MISSING | AMBIGUOUS | ERROR
    filename: Optional[str] = None
    format: Optional[str] = None
    size_bytes: Optional[int] = None
    rows: Optional[int] = None
    columns: Optional[int] = None
    missing_values: Optional[int] = None
    duplicate_rows: Optional[int] = None
    column_names: Optional[List[str]] = None
    loaded_at: Optional[str] = None
    error: Optional[str] = None
    dataset_version: Optional[str] = None


# ── Endpoints ───────────────────────────────────────────────────────────────

@router.get("/status", response_model=DatasetStatusResponse)
def get_dataset_status():
    """Returns live status of the official dataset — used by the UI status badge."""
    info = OfficialDatasetConfig.get_dataset_info()

    if info["status"] != "READY":
        return DatasetStatusResponse(
            status=info["status"],
            error=info.get("error"),
            loaded_at=datetime.now(timezone.utc).isoformat(),
        )

    try:
        service = DatasetService()
        df = service.get_dataframe()
        missing = int(df.isnull().sum().sum())
        dups = int(df.duplicated().sum())

        return DatasetStatusResponse(
            status="READY",
            filename=info["filename"],
            format=info["format"],
            size_bytes=info["size_bytes"],
            rows=len(df),
            columns=len(df.columns),
            missing_values=missing,
            duplicate_rows=dups,
            column_names=list(df.columns),
            loaded_at=datetime.now(timezone.utc).isoformat(),
            dataset_version="2.0.0-official",
        )
    except Exception as exc:
        return DatasetStatusResponse(
            status="ERROR",
            filename=info.get("filename"),
            error=str(exc),
            loaded_at=datetime.now(timezone.utc).isoformat(),
        )


@router.get("/schema", response_model=SchemaResponse)
def get_dataset_schema():
    service = DatasetService()
    return service.get_schema()


@router.get("/summary", response_model=SummaryResponse)
def get_dataset_summary():
    service = DatasetService()
    return service.get_summary()


@router.get("/profile", response_model=DatasetProfileResponse)
def get_dataset_profile():
    service = DatasetService()
    return service.get_profile()

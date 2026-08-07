from fastapi import APIRouter, UploadFile, File, HTTPException, Body
from typing import List, Dict, Any, Optional

from backend.services.sync_service import EnterpriseSyncService, SyncAuditLogger
from backend.services.sync_connectors import FileIngestionConnector, RestAPIIngestionConnector, CRMIngestionConnector, ERPIngestionConnector

router = APIRouter(prefix="/sync", tags=["Data Sync"])

@router.post("/upload")
async def upload_sync_file(file: UploadFile = File(...)):
    content = await file.read()
    connector = FileIngestionConnector(file_content=content, filename=file.filename)
    service = EnterpriseSyncService()
    result = service.synchronize(connector)
    if result["status"] == "FAILED":
        raise HTTPException(status_code=400, detail=result["details"])
    return result

@router.post("/trigger")
def trigger_connector_sync(payload: Dict[str, Any] = Body(...)):
    source_type = payload.get("source_type", "REST_API").upper()
    source_name = payload.get("source_name", "generic_connector")
    records = payload.get("records", [])

    if source_type in ("CSV", "XLSX", "FILE"):
        raise HTTPException(status_code=400, detail="Use /sync/upload for file uploads.")

    if source_type == "REST_API":
        connector = RestAPIIngestionConnector(endpoint_url=source_name, payload_data=records)
    elif source_type == "CRM":
        connector = CRMIngestionConnector(crm_system=source_name, records=records)
    elif source_type == "ERP":
        connector = ERPIngestionConnector(erp_system=source_name, records=records)
    else:
        raise HTTPException(status_code=400, detail=f"Unsupported source_type '{source_type}'")

    service = EnterpriseSyncService()
    result = service.synchronize(connector)
    return result

@router.get("/audit-logs")
def get_sync_audit_logs():
    return {"audit_logs": SyncAuditLogger.get_logs()}

@router.get("/status")
def get_sync_status():
    service = EnterpriseSyncService()
    return {
        "dataset_version": service.get_dataset_version(),
        "repository_type": service.repo.__class__.__name__
    }

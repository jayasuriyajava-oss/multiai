from fastapi import APIRouter
from backend.services.dataset_service import DatasetService
from backend.schemas.dataset import HealthResponse

router = APIRouter()

@router.get("/health", response_model=HealthResponse)
def health_check():
    service = DatasetService()
    df = service.get_dataframe()
    return HealthResponse(
        status="healthy",
        version="1.0.0",
        dataset_status="loaded",
        dataset_rows=len(df),
        dataset_columns=len(df.columns)
    )

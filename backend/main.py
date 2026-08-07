from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.api.health import router as health_router
from backend.api.dataset import router as dataset_router
from backend.api.query import router as query_router
from backend.api.retrieval import router as retrieval_router
from backend.api.analysis import router as analysis_router
from backend.api.visualization import router as visualization_router
from backend.api.validation import router as validation_router
from backend.api.insight import router as insight_router
from backend.api.sync import router as sync_router
from backend.api.chat import router as chat_router
from backend.api.customer_intelligence import router as customer_intel_router

app = FastAPI(
    title="Multi-Agent Data Analyst API",
    description="Enterprise Decision Support Data Analysis Service",
    version="1.0.0"
)

# Configure CORS for Next.js frontend communication
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router)
app.include_router(dataset_router)
app.include_router(query_router)
app.include_router(retrieval_router)
app.include_router(analysis_router)
app.include_router(visualization_router)
app.include_router(validation_router)
app.include_router(insight_router)
app.include_router(sync_router)
app.include_router(chat_router)
app.include_router(customer_intel_router)

from backend.api.customer_intelligence import ingest_event, TrackingEventRequest
from typing import Optional
from fastapi import Header

@app.post("/api/v1/customer-events", status_code=201, tags=["Customer Intelligence"])
def api_v1_customer_events(
    req: TrackingEventRequest,
    authorization: Optional[str] = Header(default=None, alias="Authorization"),
    x_tracking_key: Optional[str] = Header(default=None, alias="X-Tracking-Key"),
    x_api_key: Optional[str] = Header(default=None, alias="X-API-Key"),
):
    return ingest_event(req=req, authorization=authorization, x_tracking_key=x_tracking_key, x_api_key=x_api_key)



@app.get("/")
def root():
    return {
        "message": "Multi-Agent Data Analyst API is online.",
        "documentation": "/docs",
        "health": "/health"
    }

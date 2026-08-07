"""
backend/api/customer_intelligence.py
─────────────────────────────────────
FastAPI router for the Customer Intelligence feature.
All routes are prefixed with /ci.

Public tracking endpoint (called by external websites):
  POST /ci/events

Connection management:
  POST   /ci/connections/test
  POST   /ci/connections
  GET    /ci/connections
  GET    /ci/connections/{id}
  POST   /ci/connections/{id}/retest
  POST   /ci/connections/{id}/disable
  POST   /ci/connections/{id}/sync

Analytics:
  GET    /ci/overview
  GET    /ci/funnel
  GET    /ci/products
  GET    /ci/products/analytics
  GET    /ci/customers
  GET    /ci/customers/{id}/journey
  GET    /ci/events/live
"""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, BackgroundTasks, HTTPException, Header, Query
from pydantic import BaseModel, Field

from backend.services.customer_intelligence_service import CIService
from backend.database.customer_intel_models import get_ci_db, WebsiteConnection, ALLOWED_EVENT_TYPES
from backend.security.crypto import decrypt_api_key

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/ci", tags=["Customer Intelligence"])


# ─── Request / response schemas (inline, fast to maintain) ────────────────────

class TestConnectionRequest(BaseModel):
    base_url: str
    api_key: str


class CreateConnectionRequest(BaseModel):
    website_name: str
    base_url: str
    api_key: str
    business_name: Optional[str] = None
    industry: Optional[str] = None


class TrackingEventRequest(BaseModel):
    event_type: str
    session_id: Optional[str] = None
    customer_id: Optional[str] = None
    product_id: Optional[str] = None
    page_url: Optional[str] = None
    timestamp: Optional[datetime] = None
    metadata: Optional[Dict[str, Any]] = Field(default_factory=dict)


class UpsertCustomerRequest(BaseModel):
    connection_id: str
    customer_id: Optional[str] = None
    name: Optional[str] = None
    age_range: Optional[str] = None
    profession: Optional[str] = None
    purpose: Optional[str] = None


# ─── Helper: look up connection by X-API-Key header ──────────────────────────

def _get_connection_by_token(auth_header: Optional[str], tracking_key: Optional[str], api_key_header: Optional[str]) -> Optional[str]:
    """Return connection_id matching tracking token (or fallback to partner key)."""
    token = None
    if auth_header and auth_header.startswith("Bearer "):
        token = auth_header.replace("Bearer ", "").strip()
    elif tracking_key:
        token = tracking_key.strip()

    if token:
        cid = CIService.get_connection_by_tracking_token(token)
        if cid:
            return cid

    # Fallback to partner API key header if passed
    if api_key_header:
        db = get_ci_db()
        try:
            conns = db.query(WebsiteConnection).filter(
                WebsiteConnection.status == "CONNECTED"
            ).all()
            for conn in conns:
                try:
                    if conn.encrypted_api_key and decrypt_api_key(conn.encrypted_api_key) == api_key_header:
                        return conn.id
                except Exception:
                    continue
        finally:
            db.close()
    return None


# ─── Connection endpoints ─────────────────────────────────────────────────────

@router.post("/connections/test")
def test_connection(req: TestConnectionRequest):
    """Test connectivity with the external website. Does NOT save anything."""
    result = CIService.test_connection(req.base_url, req.api_key)
    return result


@router.post("/connections")
def create_connection(req: CreateConnectionRequest):
    """Save a website connection (API key stored encrypted, tracking token generated)."""
    # Test first
    test_result = CIService.test_connection(req.base_url, req.api_key)
    if test_result["status"] not in ("connected",):
        raise HTTPException(
            status_code=400,
            detail=f"Connection test failed: {test_result['message']}",
        )
    conn = CIService.create_connection(
        website_name=req.website_name,
        base_url=req.base_url,
        plain_api_key=req.api_key,
        business_name=req.business_name,
        industry=req.industry,
    )
    return {"status": "success", "connection": conn}


@router.post("/connections/{connection_id}/regenerate-token")
def regenerate_token(connection_id: str):
    try:
        conn = CIService.regenerate_tracking_token(connection_id)
        return {"status": "success", "connection": conn}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/connections/{connection_id}/test-event")
def send_test_event(connection_id: str):
    """Simulate a test event sent to the connection."""
    conn = CIService.get_connection(connection_id)
    if not conn:
        raise HTTPException(status_code=404, detail="Connection not found")
    result = CIService.ingest_event(
        connection_id=connection_id,
        event_type="product_view",
        session_id="SES_TEST_999",
        customer_id="CUS_TEST_888",
        product_id="LAPTOP_001",
        page_url="/products/test-gaming-laptop",
        timestamp=datetime.utcnow(),
        metadata={"is_test": True, "laptop_name": "Asus ROG Test Laptop"}
    )
    return result


@router.delete("/connections/{connection_id}/test-events")
def clear_test_events(connection_id: str):
    count = CIService.clear_test_events(connection_id)
    return {"status": "cleared", "count": count}


@router.get("/connections")
def list_connections():
    return {"connections": CIService.get_all_connections()}


@router.get("/connections/{connection_id}")
def get_connection(connection_id: str):
    conn = CIService.get_connection(connection_id)
    if not conn:
        raise HTTPException(status_code=404, detail="Connection not found")
    return conn


@router.post("/connections/{connection_id}/retest")
def retest_connection(connection_id: str):
    return CIService.retest_connection(connection_id)


@router.post("/connections/{connection_id}/disable")
def disable_connection(connection_id: str):
    ok = CIService.disable_connection(connection_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Connection not found")
    return {"status": "disabled"}


@router.post("/connections/{connection_id}/sync")
def sync_connection(connection_id: str, background_tasks: BackgroundTasks):
    """Trigger product + review sync in the background."""
    background_tasks.add_task(_run_sync, connection_id)
    return {"status": "sync_started", "connection_id": connection_id}


def _run_sync(connection_id: str):
    try:
        p = CIService.sync_products(connection_id)
        r = CIService.sync_reviews(connection_id)
        logger.info("Sync complete for %s: products=%d reviews=%d", connection_id, p, r)
    except Exception as exc:
        logger.error("Sync failed for %s: %s", connection_id, exc)


# ─── Event ingestion ──────────────────────────────────────────────────────────

@router.post("/events", status_code=201)
def ingest_event(
    req: TrackingEventRequest,
    authorization: Optional[str] = Header(default=None, alias="Authorization"),
    x_tracking_key: Optional[str] = Header(default=None, alias="X-Tracking-Key"),
    x_api_key: Optional[str] = Header(default=None, alias="X-API-Key"),
):
    """
    Tracking endpoint called by external websites.
    Supports Authorization: Bearer <tracking_token>, X-Tracking-Key header, or X-API-Key.
    Returns 201 immediately (fast ingestion, zero LLM overhead).
    """
    connection_id = _get_connection_by_token(authorization, x_tracking_key, x_api_key)
    if not connection_id:
        raise HTTPException(status_code=401, detail="Invalid tracking token or API key")

    if req.event_type not in ALLOWED_EVENT_TYPES:
        raise HTTPException(
            status_code=422,
            detail=f"Unsupported event_type '{req.event_type}'. "
                   f"Allowed: {sorted(ALLOWED_EVENT_TYPES)}",
        )

    result = CIService.ingest_event(
        connection_id=connection_id,
        event_type=req.event_type,
        session_id=req.session_id,
        customer_id=req.customer_id,
        product_id=req.product_id,
        page_url=req.page_url,
        timestamp=req.timestamp,
        metadata=req.metadata,
    )
    return result


# ─── Customer profile ─────────────────────────────────────────────────────────

@router.post("/customers/upsert")
def upsert_customer(req: UpsertCustomerRequest):
    cid = CIService.upsert_customer(
        connection_id=req.connection_id,
        customer_id=req.customer_id,
        name=req.name,
        age_range=req.age_range,
        profession=req.profession,
        purpose=req.purpose,
    )
    return {"customer_id": cid}


@router.get("/customers")
def get_customers(connection_id: Optional[str] = Query(default=None)):
    return {"customers": CIService.get_customers(connection_id)}


@router.get("/customers/{customer_id}/journey")
def get_customer_journey(customer_id: str):
    return CIService.get_customer_journey(customer_id)


# ─── Products ─────────────────────────────────────────────────────────────────

@router.get("/products")
def get_products(connection_id: Optional[str] = Query(default=None)):
    return {"products": CIService.get_products(connection_id)}


@router.get("/products/analytics")
def get_product_analytics(connection_id: Optional[str] = Query(default=None)):
    return {"products": CIService.get_product_analytics(connection_id)}


# ─── Analytics ────────────────────────────────────────────────────────────────

@router.get("/overview")
def get_overview(connection_id: Optional[str] = Query(default=None)):
    return CIService.get_overview(connection_id)


@router.get("/funnel")
def get_funnel(connection_id: Optional[str] = Query(default=None)):
    return CIService.get_funnel(connection_id)


@router.get("/events/live")
def get_live_events(
    connection_id: Optional[str] = Query(default=None),
    limit: int = Query(default=50, le=200),
    since: Optional[str] = Query(default=None),
):
    return {"events": CIService.get_live_events(connection_id, limit, since)}

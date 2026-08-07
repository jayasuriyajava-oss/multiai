"""
backend/services/customer_intelligence_service.py
──────────────────────────────────────────────────
Business logic for the Customer Intelligence feature:
  • Website connection management (create, test, save, disable)
  • API-key encryption & masking
  • Product & review synchronisation from the partner website
  • Customer event ingestion
  • Analytics: journeys, funnel metrics, product stats, segment stats
"""

from __future__ import annotations

import uuid
import logging
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from backend.database.customer_intel_models import (
    get_ci_db,
    Business, WebsiteConnection, Customer, Product,
    CustomerSession, CustomerEvent, Purchase, Review,
    ALLOWED_EVENT_TYPES,
)
from backend.security.crypto import encrypt_api_key, decrypt_api_key, mask_api_key
from backend.integrations.partner_client import PartnerClient, PartnerAPIError

logger = logging.getLogger(__name__)


# ─── ID helpers ──────────────────────────────────────────────────────────────

import hashlib

def _new_bus_id() -> str:
    return f"BUS_{uuid.uuid4().hex[:6].upper()}"

def _new_web_id() -> str:
    return f"WEB_{uuid.uuid4().hex[:6].upper()}"

def _new_cus_id() -> str:
    return f"CUS_{uuid.uuid4().hex[:8].upper()}"

def _new_anon_id() -> str:
    return f"ANON_{uuid.uuid4().hex[:8].upper()}"

def _new_ses_id() -> str:
    return f"SES_{uuid.uuid4().hex[:8].upper()}"

def _new_tracking_token() -> str:
    return f"CIT_{uuid.uuid4().hex.upper()}"

def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode('utf-8')).hexdigest()


# ─── Connection management ────────────────────────────────────────────────────

class CIService:

    # ── Connection CRUD ───────────────────────────────────────────────────────

    @staticmethod
    def test_connection(base_url: str, api_key: str) -> Dict[str, Any]:
        """
        Call the partner website with the supplied key.
        Returns: {status, message, product_count}
        """
        client = PartnerClient(base_url, api_key)
        return client.test_connection()

    @staticmethod
    def create_connection(
        website_name: str,
        base_url: str,
        plain_api_key: str,
        business_name: Optional[str] = None,
        industry: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Persist a new website connection with the API key encrypted and generate
        a platform tracking token.
        """
        db = get_ci_db()
        try:
            # 1. Ensure a Business record exists
            bus_id = _new_bus_id()
            business = Business(
                id=bus_id,
                name=business_name or website_name,
                industry=industry,
            )
            db.merge(business)

            # 2. Encrypt & mask the partner API key
            encrypted = encrypt_api_key(plain_api_key)
            masked = mask_api_key(plain_api_key)

            # 3. Generate tracking token for our platform
            token = _new_tracking_token()
            token_hash = _hash_token(token)

            # 4. Create the connection record
            web_id = _new_web_id()
            conn = WebsiteConnection(
                id=web_id,
                business_id=bus_id,
                website_name=website_name,
                base_url=base_url.rstrip("/"),
                masked_api_key=masked,
                encrypted_api_key=encrypted,
                tracking_token=token,
                tracking_token_hash=token_hash,
                status="CONNECTED",
                last_tested_at=datetime.utcnow(),
            )
            db.add(conn)
            db.commit()

            res = _connection_to_dict(conn)
            res["raw_tracking_token"] = token # Visible ONLY upon creation
            return res
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    @staticmethod
    def regenerate_tracking_token(connection_id: str) -> Dict[str, Any]:
        db = get_ci_db()
        try:
            conn = db.query(WebsiteConnection).filter(WebsiteConnection.id == connection_id).first()
            if not conn:
                raise ValueError("Connection not found")
            new_token = _new_tracking_token()
            conn.tracking_token = new_token
            conn.tracking_token_hash = _hash_token(new_token)
            db.commit()
            res = _connection_to_dict(conn)
            res["raw_tracking_token"] = new_token
            return res
        finally:
            db.close()

    @staticmethod
    def get_connection_by_tracking_token(token: str) -> Optional[str]:
        """Lookup active connection_id given a raw tracking token."""
        if not token:
            return None
        db = get_ci_db()
        try:
            token_hash = _hash_token(token)
            conn = db.query(WebsiteConnection).filter(
                WebsiteConnection.status == "CONNECTED",
                (WebsiteConnection.tracking_token == token) | (WebsiteConnection.tracking_token_hash == token_hash)
            ).first()
            return conn.id if conn else None
        finally:
            db.close()

    @staticmethod
    def get_all_connections() -> List[Dict]:
        db = get_ci_db()
        try:
            conns = db.query(WebsiteConnection).all()
            return [_connection_to_dict(c) for c in conns]
        finally:
            db.close()

    @staticmethod
    def get_connection(connection_id: str) -> Optional[Dict]:
        db = get_ci_db()
        try:
            conn = db.query(WebsiteConnection).filter(
                WebsiteConnection.id == connection_id
            ).first()
            return _connection_to_dict(conn) if conn else None
        finally:
            db.close()

    @staticmethod
    def disable_connection(connection_id: str) -> bool:
        db = get_ci_db()
        try:
            conn = db.query(WebsiteConnection).filter(
                WebsiteConnection.id == connection_id
            ).first()
            if not conn:
                return False
            conn.status = "DISCONNECTED"
            db.commit()
            return True
        finally:
            db.close()

    @staticmethod
    def retest_connection(connection_id: str) -> Dict[str, Any]:
        db = get_ci_db()
        try:
            conn = db.query(WebsiteConnection).filter(
                WebsiteConnection.id == connection_id
            ).first()
            if not conn:
                return {"status": "error", "message": "Connection not found"}
            plain_key = decrypt_api_key(conn.encrypted_api_key)
            client = PartnerClient(conn.base_url, plain_key)
            result = client.test_connection()
            conn.status = "CONNECTED" if result["status"] == "connected" else "ERROR"
            conn.last_tested_at = datetime.utcnow()
            db.commit()
            return result
        finally:
            db.close()

    # ── Product / review sync ─────────────────────────────────────────────────

    @staticmethod
    def sync_products(connection_id: str) -> int:
        """Fetch products from the partner API and upsert into our DB."""
        db = get_ci_db()
        try:
            conn = db.query(WebsiteConnection).filter(
                WebsiteConnection.id == connection_id
            ).first()
            if not conn:
                raise ValueError("Connection not found")

            plain_key = decrypt_api_key(conn.encrypted_api_key)
            client = PartnerClient(conn.base_url, plain_key)
            raw_products = client.fetch_products()

            count = 0
            for p in raw_products:
                product_id = str(p.get("id") or p.get("_id") or p.get("productId") or uuid.uuid4().hex[:8])
                existing = db.query(Product).filter(Product.id == product_id).first()
                if existing:
                    existing.name = p.get("name") or p.get("title") or existing.name
                    existing.brand = p.get("brand") or existing.brand
                    existing.category = p.get("category") or existing.category
                    existing.price = _to_float(p.get("price"))
                    existing.rating = _to_float(p.get("rating") or p.get("averageRating"))
                    existing.review_count = int(p.get("reviewCount") or p.get("numReviews") or 0)
                    existing.stock_status = p.get("stockStatus") or p.get("availability")
                    existing.specs = p
                    existing.synced_at = datetime.utcnow()
                else:
                    product = Product(
                        id=product_id,
                        connection_id=connection_id,
                        name=p.get("name") or p.get("title"),
                        brand=p.get("brand"),
                        category=p.get("category"),
                        price=_to_float(p.get("price")),
                        rating=_to_float(p.get("rating") or p.get("averageRating")),
                        review_count=int(p.get("reviewCount") or p.get("numReviews") or 0),
                        stock_status=p.get("stockStatus") or p.get("availability"),
                        specs=p,
                    )
                    db.add(product)
                count += 1

            conn.products_synced = count
            db.commit()
            return count
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    @staticmethod
    def sync_reviews(connection_id: str) -> int:
        """Fetch reviews from the partner API and store them."""
        db = get_ci_db()
        try:
            conn = db.query(WebsiteConnection).filter(
                WebsiteConnection.id == connection_id
            ).first()
            if not conn:
                raise ValueError("Connection not found")

            plain_key = decrypt_api_key(conn.encrypted_api_key)
            client = PartnerClient(conn.base_url, plain_key)
            raw_reviews = client.fetch_reviews()

            count = 0
            for r in raw_reviews:
                review = Review(
                    connection_id=connection_id,
                    product_id=str(r.get("laptopId") or r.get("productId") or r.get("product_id") or ""),
                    rating=_to_float(r.get("rating")),
                    comment=r.get("comment") or r.get("review") or r.get("body"),
                    review_date=_parse_dt(r.get("createdAt") or r.get("date")),
                )
                db.add(review)
                count += 1

            conn.reviews_synced = count
            db.commit()
            return count
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    # ── Event ingestion ───────────────────────────────────────────────────────

    @staticmethod
    def ingest_event(
        connection_id: str,
        event_type: str,
        session_id: Optional[str],
        customer_id: Optional[str],
        product_id: Optional[str],
        page_url: Optional[str],
        timestamp: Optional[datetime],
        metadata: Optional[Dict],
    ) -> Dict[str, Any]:
        """Store a single tracking event. Returns immediately (no AI work)."""
        if event_type not in ALLOWED_EVENT_TYPES:
            raise ValueError(f"Unsupported event_type: {event_type}")

        db = get_ci_db()
        try:
            ts = timestamp or datetime.utcnow()

            # Auto-create anonymous customer if needed
            if not customer_id:
                customer_id = _new_anon_id()
                anon = Customer(id=customer_id, connection_id=connection_id, is_anonymous=True)
                db.merge(anon)

            # Auto-create session if needed
            if not session_id:
                session_id = _new_ses_id()
                sess = CustomerSession(id=session_id, connection_id=connection_id,
                                       customer_id=customer_id, started_at=ts)
                db.merge(sess)

            event = CustomerEvent(
                connection_id=connection_id,
                customer_id=customer_id,
                session_id=session_id,
                product_id=product_id,
                event_type=event_type,
                page_url=page_url,
                timestamp=ts,
                event_metadata=metadata,
            )
            db.add(event)

            # Handle purchase_completed → create Purchase record
            if event_type == "purchase_completed" and product_id:
                amount = float((metadata or {}).get("amount") or (metadata or {}).get("price") or 0)
                purchase = Purchase(
                    connection_id=connection_id,
                    customer_id=customer_id,
                    session_id=session_id,
                    product_id=product_id,
                    amount=amount,
                    timestamp=ts,
                )
                db.add(purchase)

            # Bump events_received counter
            conn = db.query(WebsiteConnection).filter(
                WebsiteConnection.id == connection_id
            ).first()
            if conn:
                conn.events_received = (conn.events_received or 0) + 1

            db.commit()
            return {"status": "ok", "event_id": event.id, "session_id": session_id, "customer_id": customer_id}
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    # ── Customer profile ──────────────────────────────────────────────────────

    @staticmethod
    def upsert_customer(
        connection_id: str,
        customer_id: Optional[str],
        name: Optional[str] = None,
        age_range: Optional[str] = None,
        profession: Optional[str] = None,
        purpose: Optional[str] = None,
    ) -> str:
        db = get_ci_db()
        try:
            cid = customer_id or _new_cus_id()
            existing = db.query(Customer).filter(Customer.id == cid).first()
            if existing:
                if name: existing.name = name
                if age_range: existing.age_range = age_range
                if profession: existing.profession = profession
                if purpose: existing.purpose = purpose
            else:
                c = Customer(id=cid, connection_id=connection_id,
                             name=name, age_range=age_range,
                             profession=profession, purpose=purpose)
                db.add(c)
            db.commit()
            return cid
        finally:
            db.close()

    # ── Analytics ─────────────────────────────────────────────────────────────

    @staticmethod
    def get_overview(connection_id: Optional[str] = None) -> Dict[str, Any]:
        db = get_ci_db()
        try:
            q_filter = (CustomerEvent.connection_id == connection_id) if connection_id else True
            total_events = db.query(CustomerEvent).filter(q_filter).count()
            total_customers = db.query(Customer).count()
            total_sessions = db.query(CustomerSession).count()
            total_products = db.query(Product).count()
            total_purchases = db.query(Purchase).count()
            total_reviews = db.query(Review).count()

            views = db.query(CustomerEvent).filter(
                CustomerEvent.event_type == "product_view",
                q_filter
            ).count()
            add_to_cart = db.query(CustomerEvent).filter(
                CustomerEvent.event_type == "add_to_cart",
                q_filter
            ).count()
            checkouts = db.query(CustomerEvent).filter(
                CustomerEvent.event_type == "checkout_started",
                q_filter
            ).count()
            purchases = db.query(Purchase).count()
            revenue = db.query(Purchase).with_entities(Purchase.amount).all()
            total_revenue = sum(r[0] or 0 for r in revenue)

            conversion_rate = round((purchases / views * 100), 2) if views > 0 else 0.0

            return {
                "customers": total_customers,
                "sessions": total_sessions,
                "product_views": views,
                "add_to_cart": add_to_cart,
                "checkouts": checkouts,
                "purchases": purchases,
                "conversion_rate": conversion_rate,
                "revenue": round(total_revenue, 2),
                "reviews": total_reviews,
                "total_events": total_events,
                "products": total_products,
            }
        finally:
            db.close()

    @staticmethod
    def get_funnel(connection_id: Optional[str] = None) -> Dict[str, Any]:
        db = get_ci_db()
        try:
            def count_event(etype):
                q = db.query(CustomerEvent).filter(CustomerEvent.event_type == etype)
                if connection_id:
                    q = q.filter(CustomerEvent.connection_id == connection_id)
                return q.count()

            views = count_event("product_view")
            cart = count_event("add_to_cart")
            checkout = count_event("checkout_started")
            purchase = count_event("purchase_completed")

            def rate(a, b):
                return round(a / b * 100, 2) if b > 0 else 0.0

            return {
                "product_views": views,
                "add_to_cart": cart,
                "checkout_started": checkout,
                "purchase_completed": purchase,
                "view_to_cart_rate": rate(cart, views),
                "cart_to_checkout_rate": rate(checkout, cart),
                "checkout_to_purchase_rate": rate(purchase, checkout),
                "overall_conversion_rate": rate(purchase, views),
            }
        finally:
            db.close()

    @staticmethod
    def get_customer_journey(customer_id: str) -> Dict[str, Any]:
        db = get_ci_db()
        try:
            customer = db.query(Customer).filter(Customer.id == customer_id).first()
            events = (
                db.query(CustomerEvent)
                .filter(CustomerEvent.customer_id == customer_id)
                .order_by(CustomerEvent.timestamp)
                .all()
            )
            journey_steps = []
            for ev in events:
                product_name = None
                if ev.product_id:
                    prod = db.query(Product).filter(Product.id == ev.product_id).first()
                    product_name = prod.name if prod else ev.product_id
                journey_steps.append({
                    "event_type": ev.event_type,
                    "product": product_name,
                    "page_url": ev.page_url,
                    "timestamp": ev.timestamp.isoformat() if ev.timestamp else None,
                    "session_id": ev.session_id,
                })
            return {
                "customer": {
                    "id": customer.id if customer else customer_id,
                    "name": customer.name if customer else None,
                    "profession": customer.profession if customer else None,
                    "purpose": customer.purpose if customer else None,
                    "age_range": customer.age_range if customer else None,
                },
                "journey": journey_steps,
                "total_events": len(journey_steps),
            }
        finally:
            db.close()

    @staticmethod
    def get_product_analytics(connection_id: Optional[str] = None) -> List[Dict]:
        db = get_ci_db()
        try:
            products = db.query(Product)
            if connection_id:
                products = products.filter(Product.connection_id == connection_id)
            products = products.all()

            results = []
            for p in products:
                def evt_count(etype):
                    q = db.query(CustomerEvent).filter(
                        CustomerEvent.product_id == p.id,
                        CustomerEvent.event_type == etype,
                    )
                    return q.count()

                views = evt_count("product_view")
                cart = evt_count("add_to_cart")
                purchase_count = db.query(Purchase).filter(Purchase.product_id == p.id).count()
                revenue_rows = db.query(Purchase.amount).filter(Purchase.product_id == p.id).all()
                revenue = sum(r[0] or 0 for r in revenue_rows)
                review_rows = db.query(Review.rating).filter(Review.product_id == p.id).all()
                avg_rating = (sum(r[0] or 0 for r in review_rows) / len(review_rows)) if review_rows else None

                results.append({
                    "product_id": p.id,
                    "name": p.name,
                    "brand": p.brand,
                    "price": p.price,
                    "views": views,
                    "add_to_cart": cart,
                    "purchases": purchase_count,
                    "revenue": round(revenue, 2),
                    "conversion_rate": round(purchase_count / views * 100, 2) if views > 0 else 0.0,
                    "avg_rating": round(avg_rating, 2) if avg_rating is not None else p.rating,
                    "review_count": len(review_rows) or p.review_count,
                })
            return results
        finally:
            db.close()

    @staticmethod
    def get_live_events(connection_id: Optional[str] = None, limit: int = 50, since: Optional[str] = None) -> List[Dict]:
        db = get_ci_db()
        try:
            q = db.query(CustomerEvent).order_by(CustomerEvent.timestamp.desc())
            if connection_id:
                q = q.filter(CustomerEvent.connection_id == connection_id)
            if since:
                try:
                    since_dt = datetime.fromisoformat(since)
                    q = q.filter(CustomerEvent.timestamp > since_dt)
                except ValueError:
                    pass
            events = q.limit(limit).all()
            result = []
            for ev in events:
                product_name = None
                if ev.product_id:
                    prod = db.query(Product).filter(Product.id == ev.product_id).first()
                    product_name = prod.name if prod else ev.product_id
                customer_name = None
                if ev.customer_id:
                    cust = db.query(Customer).filter(Customer.id == ev.customer_id).first()
                    customer_name = cust.name if cust else None
                result.append({
                    "id": ev.id,
                    "event_type": ev.event_type,
                    "customer_id": ev.customer_id,
                    "customer_name": customer_name,
                    "session_id": ev.session_id,
                    "product_id": ev.product_id,
                    "product_name": product_name,
                    "page_url": ev.page_url,
                    "timestamp": ev.timestamp.isoformat() if ev.timestamp else None,
                })
            return result
        finally:
            db.close()

    @staticmethod
    def get_customers(connection_id: Optional[str] = None) -> List[Dict]:
        db = get_ci_db()
        try:
            q = db.query(Customer)
            if connection_id:
                q = q.filter(Customer.connection_id == connection_id)
            customers = q.all()
            return [
                {
                    "id": c.id,
                    "name": c.name,
                    "age_range": c.age_range,
                    "profession": c.profession,
                    "purpose": c.purpose,
                    "is_anonymous": c.is_anonymous,
                    "created_at": c.created_at.isoformat() if c.created_at else None,
                }
                for c in customers
            ]
        finally:
            db.close()

    @staticmethod
    def get_products(connection_id: Optional[str] = None) -> List[Dict]:
        db = get_ci_db()
        try:
            q = db.query(Product)
            if connection_id:
                q = q.filter(Product.connection_id == connection_id)
            products = q.all()
            return [
                {
                    "id": p.id,
                    "name": p.name,
                    "brand": p.brand,
                    "category": p.category,
                    "price": p.price,
                    "rating": p.rating,
                    "review_count": p.review_count,
                    "stock_status": p.stock_status,
                    "synced_at": p.synced_at.isoformat() if p.synced_at else None,
                }
                for p in products
            ]
        finally:
            db.close()


    @staticmethod
    def clear_test_events(connection_id: str) -> int:
        db = get_ci_db()
        try:
            events = db.query(CustomerEvent).filter(CustomerEvent.connection_id == connection_id).all()
            count = len(events)
            for ev in events:
                db.delete(ev)
            conn = db.query(WebsiteConnection).filter(WebsiteConnection.id == connection_id).first()
            if conn:
                conn.events_received = 0
            db.commit()
            return count
        finally:
            db.close()


# ─── Internal helpers ─────────────────────────────────────────────────────────

def _connection_to_dict(conn: WebsiteConnection) -> Dict:
    raw_token = getattr(conn, "tracking_token", "") or ""
    masked_token = (raw_token[:6] + "••••••••" + raw_token[-4:]) if len(raw_token) > 10 else "••••••••"
    return {
        "id": conn.id,
        "business_id": conn.business_id,
        "website_name": conn.website_name,
        "base_url": conn.base_url,
        "masked_api_key": conn.masked_api_key,
        "masked_tracking_token": masked_token,
        "status": conn.status,
        "last_tested_at": conn.last_tested_at.isoformat() if conn.last_tested_at else None,
        "created_at": conn.created_at.isoformat() if conn.created_at else None,
        "products_synced": conn.products_synced or 0,
        "reviews_synced": conn.reviews_synced or 0,
        "events_received": conn.events_received or 0,
    }


def _to_float(val) -> Optional[float]:
    try:
        return float(val) if val is not None else None
    except (ValueError, TypeError):
        return None


def _parse_dt(val) -> Optional[datetime]:
    if not val:
        return None
    if isinstance(val, datetime):
        return val
    try:
        return datetime.fromisoformat(str(val).replace("Z", "+00:00"))
    except Exception:
        return None

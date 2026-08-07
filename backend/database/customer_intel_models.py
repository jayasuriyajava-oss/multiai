"""
backend/database/customer_intel_models.py
─────────────────────────────────────────
SQLAlchemy ORM models for the Customer Intelligence feature.
Uses a dedicated SQLite database so it does NOT interfere with
the existing enterprise-dataset connection.
"""

from __future__ import annotations

import os
from datetime import datetime
from sqlalchemy import (
    Column, String, Integer, Float, Boolean, DateTime, Text, JSON,
    ForeignKey, Index, create_engine,
)
from sqlalchemy.orm import declarative_base, relationship, sessionmaker

Base = declarative_base()

# ─── Engine / Session ────────────────────────────────────────────────────────

def _get_ci_db_path() -> str:
    base_dir = os.path.dirname(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    )
    os.makedirs(os.path.join(base_dir, "data", "customer_intel"), exist_ok=True)
    return os.path.join(base_dir, "data", "customer_intel", "customer_intel.db")


_CI_ENGINE = None
_CI_SessionLocal = None


def get_ci_engine():
    global _CI_ENGINE
    if _CI_ENGINE is None:
        db_path = _get_ci_db_path()
        _CI_ENGINE = create_engine(
            f"sqlite:///{db_path}",
            connect_args={"check_same_thread": False},
            echo=False,
        )
        Base.metadata.create_all(_CI_ENGINE)
    return _CI_ENGINE


def get_ci_session():
    global _CI_SessionLocal
    if _CI_SessionLocal is None:
        engine = get_ci_engine()
        _CI_SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)
    db = _CI_SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_ci_db():
    """Convenience: returns a plain (non-generator) session for use outside FastAPI DI."""
    engine = get_ci_engine()
    Session = sessionmaker(bind=engine, autocommit=False, autoflush=False)
    return Session()


# ─── Models ──────────────────────────────────────────────────────────────────

class Business(Base):
    __tablename__ = "businesses"

    id = Column(String(50), primary_key=True)        # e.g. BUS_001
    name = Column(String(200), nullable=False)
    industry = Column(String(100))
    created_at = Column(DateTime, default=datetime.utcnow)

    connections = relationship("WebsiteConnection", back_populates="business")


class WebsiteConnection(Base):
    __tablename__ = "website_connections"

    id = Column(String(50), primary_key=True)        # e.g. WEB_001
    business_id = Column(String(50), ForeignKey("businesses.id"), nullable=False)
    website_name = Column(String(200), nullable=False)
    base_url = Column(String(500), nullable=False)
    masked_api_key = Column(String(100))             # e.g. lk_••••••1234
    encrypted_api_key = Column(Text)                 # Fernet-encrypted, base64
    tracking_token = Column(String(100))             # Our platform's tracking token e.g. CIT_...
    tracking_token_hash = Column(String(100))        # SHA256 hash of tracking token
    status = Column(String(20), default="DISCONNECTED")
    last_tested_at = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)
    products_synced = Column(Integer, default=0)
    reviews_synced = Column(Integer, default=0)
    events_received = Column(Integer, default=0)

    business = relationship("Business", back_populates="connections")
    events = relationship("CustomerEvent", back_populates="connection")
    products = relationship("Product", back_populates="connection")
    reviews = relationship("Review", back_populates="connection")
    sessions = relationship("CustomerSession", back_populates="connection")


class Customer(Base):
    __tablename__ = "customers"

    id = Column(String(50), primary_key=True)        # CUS_1001 or ANON_xxx
    connection_id = Column(String(50), ForeignKey("website_connections.id"))
    name = Column(String(200))
    age_range = Column(String(20))                   # "18-24", "25-34", …
    profession = Column(String(100))
    purpose = Column(String(100))                    # Gaming / College / …
    is_anonymous = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    events = relationship("CustomerEvent", back_populates="customer")
    sessions = relationship("CustomerSession", back_populates="customer")
    purchases = relationship("Purchase", back_populates="customer")
    reviews = relationship("Review", back_populates="customer")


class Product(Base):
    __tablename__ = "products"

    id = Column(String(100), primary_key=True)
    connection_id = Column(String(50), ForeignKey("website_connections.id"))
    name = Column(String(300))
    brand = Column(String(100))
    category = Column(String(100))
    price = Column(Float)
    rating = Column(Float)
    review_count = Column(Integer, default=0)
    stock_status = Column(String(50))
    specs = Column(JSON)
    synced_at = Column(DateTime, default=datetime.utcnow)

    connection = relationship("WebsiteConnection", back_populates="products")
    events = relationship("CustomerEvent", back_populates="product")
    purchases = relationship("Purchase", back_populates="product")
    reviews = relationship("Review", back_populates="product")

    __table_args__ = (Index("idx_product_connection", "connection_id"),)


class CustomerSession(Base):
    __tablename__ = "customer_sessions"

    id = Column(String(50), primary_key=True)        # SES_5001
    connection_id = Column(String(50), ForeignKey("website_connections.id"))
    customer_id = Column(String(50), ForeignKey("customers.id"))
    started_at = Column(DateTime)
    ended_at = Column(DateTime)
    page_count = Column(Integer, default=0)

    connection = relationship("WebsiteConnection", back_populates="sessions")
    customer = relationship("Customer", back_populates="sessions")
    events = relationship("CustomerEvent", back_populates="session")

    __table_args__ = (
        Index("idx_session_connection", "connection_id"),
        Index("idx_session_customer", "customer_id"),
    )


ALLOWED_EVENT_TYPES = {
    "session_started", "customer_registered", "page_view", "category_view",
    "product_view", "product_search", "add_to_cart", "remove_from_cart",
    "checkout_started", "purchase_completed", "review_submitted",
    "wishlist_added", "session_ended",
}


class CustomerEvent(Base):
    __tablename__ = "customer_events"

    id = Column(Integer, primary_key=True, autoincrement=True)
    connection_id = Column(String(50), ForeignKey("website_connections.id"), nullable=False)
    customer_id = Column(String(50), ForeignKey("customers.id"))
    session_id = Column(String(50), ForeignKey("customer_sessions.id"))
    product_id = Column(String(100), ForeignKey("products.id"))
    event_type = Column(String(50), nullable=False)
    page_url = Column(String(500))
    timestamp = Column(DateTime, nullable=False)
    event_metadata = Column(JSON)

    connection = relationship("WebsiteConnection", back_populates="events")
    customer = relationship("Customer", back_populates="events")
    session = relationship("CustomerSession", back_populates="events")
    product = relationship("Product", back_populates="events")

    __table_args__ = (
        Index("idx_event_connection", "connection_id"),
        Index("idx_event_customer", "customer_id"),
        Index("idx_event_session", "session_id"),
        Index("idx_event_type", "event_type"),
        Index("idx_event_product", "product_id"),
        Index("idx_event_timestamp", "timestamp"),
    )


class Purchase(Base):
    __tablename__ = "purchases"

    id = Column(Integer, primary_key=True, autoincrement=True)
    connection_id = Column(String(50), ForeignKey("website_connections.id"))
    customer_id = Column(String(50), ForeignKey("customers.id"))
    session_id = Column(String(50), ForeignKey("customer_sessions.id"))
    product_id = Column(String(100), ForeignKey("products.id"))
    amount = Column(Float)
    currency = Column(String(10), default="INR")
    timestamp = Column(DateTime, nullable=False)
    purchase_metadata = Column(JSON)

    connection = relationship("WebsiteConnection")
    customer = relationship("Customer", back_populates="purchases")
    product = relationship("Product", back_populates="purchases")

    __table_args__ = (
        Index("idx_purchase_connection", "connection_id"),
        Index("idx_purchase_product", "product_id"),
    )


class Review(Base):
    __tablename__ = "reviews"

    id = Column(Integer, primary_key=True, autoincrement=True)
    connection_id = Column(String(50), ForeignKey("website_connections.id"))
    customer_id = Column(String(50), ForeignKey("customers.id"))
    product_id = Column(String(100), ForeignKey("products.id"))
    rating = Column(Float)
    comment = Column(Text)
    synced_at = Column(DateTime, default=datetime.utcnow)
    review_date = Column(DateTime)

    connection = relationship("WebsiteConnection", back_populates="reviews")
    customer = relationship("Customer", back_populates="reviews")
    product = relationship("Product", back_populates="reviews")

    __table_args__ = (
        Index("idx_review_product", "product_id"),
        Index("idx_review_connection", "connection_id"),
    )

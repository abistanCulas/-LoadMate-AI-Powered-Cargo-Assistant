import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Boolean, DateTime, ForeignKey, Numeric, JSON
from sqlalchemy.orm import relationship
from app.db.base import Base

def generate_uuid() -> str:
    return str(uuid.uuid4())

class Booking(Base):
    __tablename__ = "bookings"
    __table_args__ = {"mysql_charset": "utf8mb4", "mysql_collate": "utf8mb4_unicode_ci"}

    id = Column(String(36), primary_key=True, default=generate_uuid)
    order_id = Column(String(36), ForeignKey("cargo_orders.id", ondelete="CASCADE"), nullable=False, index=True)
    match_id = Column(String(36), ForeignKey("matches.id", ondelete="SET NULL"), nullable=True, index=True)
    driver_id = Column(String(36), ForeignKey("driver_profiles.user_id", ondelete="CASCADE"), nullable=False, index=True)
    vehicle_id = Column(String(36), ForeignKey("vehicles.id", ondelete="CASCADE"), nullable=False, index=True)
    quoted_price_lkr = Column(Numeric(10, 2), nullable=False)
    pricing_breakdown_json = Column(JSON, nullable=True)
    confirmation_code = Column(String(50), nullable=True, unique=True, index=True)
    farmer_approved = Column(Boolean, default=False, nullable=False)
    driver_approved = Column(Boolean, default=False, nullable=False)
    status = Column(String(50), default="DRAFT", nullable=False, index=True)
    accepted_at = Column(DateTime(timezone=True), nullable=True)
    confirmed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)

    order = relationship("CargoOrder", back_populates="bookings", lazy="joined")
    match = relationship("Match", back_populates="bookings", lazy="joined")
    driver = relationship("DriverProfile", back_populates="bookings", lazy="joined")
    vehicle = relationship("Vehicle", lazy="joined")
    trip_events = relationship("TripEvent", back_populates="booking", cascade="all, delete-orphan", lazy="selectin")

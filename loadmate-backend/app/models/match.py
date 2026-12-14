import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Float, Integer, Boolean, DateTime, ForeignKey, JSON, Numeric
from sqlalchemy.orm import relationship
from app.db.base import Base

def generate_uuid() -> str:
    return str(uuid.uuid4())

class Match(Base):
    __tablename__ = "matches"
    __table_args__ = {"mysql_charset": "utf8mb4", "mysql_collate": "utf8mb4_unicode_ci"}

    id = Column(String(36), primary_key=True, default=generate_uuid)
    order_id = Column(String(36), ForeignKey("cargo_orders.id", ondelete="CASCADE"), nullable=False, index=True)
    driver_trip_id = Column(String(36), ForeignKey("driver_trips.id", ondelete="CASCADE"), nullable=False, index=True)
    score = Column(Float, nullable=False)
    detour_km = Column(Float, nullable=False)
    detour_minutes = Column(Float, nullable=False)
    estimated_price_lkr = Column(Numeric(10, 2), nullable=False)
    rank = Column(Integer, nullable=False, index=True)
    eligible = Column(Boolean, default=True, nullable=False, index=True)
    reasons_json = Column(JSON, nullable=False, default=list)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

    order = relationship("CargoOrder", back_populates="matches", lazy="joined")
    driver_trip = relationship("DriverTrip", back_populates="matches", lazy="joined")
    bookings = relationship("Booking", back_populates="match", lazy="selectin")
    offers = relationship("Offer", back_populates="match", lazy="selectin")

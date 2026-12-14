import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Float, DateTime, ForeignKey, JSON
from sqlalchemy.orm import relationship
from app.db.base import Base

def generate_uuid() -> str:
    return str(uuid.uuid4())

class CargoOrder(Base):
    __tablename__ = "cargo_orders"
    __table_args__ = {"mysql_charset": "utf8mb4", "mysql_collate": "utf8mb4_unicode_ci"}

    id = Column(String(36), primary_key=True, default=generate_uuid)
    farmer_id = Column(String(36), ForeignKey("farmer_profiles.user_id", ondelete="CASCADE"), nullable=False, index=True)
    cargo_type = Column(String(100), nullable=False)
    quantity = Column(Float, nullable=False)
    unit = Column(String(50), nullable=False)  # 'bags', 'kg', 'crates'
    weight_kg = Column(Float, nullable=False)
    volume_m3 = Column(Float, nullable=True)
    pickup_label = Column(String(255), nullable=False)
    pickup_lat = Column(Float, nullable=False)
    pickup_lon = Column(Float, nullable=False)
    dropoff_label = Column(String(255), nullable=False)
    dropoff_lat = Column(Float, nullable=False)
    dropoff_lon = Column(Float, nullable=False)
    deadline = Column(DateTime(timezone=True), nullable=False, index=True)
    handling_flags = Column(JSON, nullable=False, default=list)  # e.g. ["perishable", "covered"]
    language = Column(String(10), default="en", nullable=False)  # 'si', 'ta', 'en'
    status = Column(String(50), default="DRAFT", nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)

    farmer = relationship("FarmerProfile", back_populates="cargo_orders", lazy="joined")
    matches = relationship("Match", back_populates="order", cascade="all, delete-orphan", lazy="selectin")
    bookings = relationship("Booking", back_populates="order", lazy="selectin")
    offers = relationship("Offer", back_populates="order", lazy="selectin")

import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, DateTime, ForeignKey, Numeric, JSON
from sqlalchemy.orm import relationship
from app.db.base import Base

def generate_uuid() -> str:
    return str(uuid.uuid4())

class Offer(Base):
    __tablename__ = "offers"
    __table_args__ = {"mysql_charset": "utf8mb4", "mysql_collate": "utf8mb4_unicode_ci"}

    id = Column(String(36), primary_key=True, default=generate_uuid)
    order_id = Column(String(36), ForeignKey("cargo_orders.id", ondelete="CASCADE"), nullable=False, index=True)
    match_id = Column(String(36), ForeignKey("matches.id", ondelete="SET NULL"), nullable=True, index=True)
    driver_id = Column(String(36), ForeignKey("driver_profiles.user_id", ondelete="CASCADE"), nullable=False, index=True)
    vehicle_id = Column(String(36), ForeignKey("vehicles.id", ondelete="CASCADE"), nullable=False, index=True)
    offered_price_lkr = Column(Numeric(10, 2), nullable=False)
    pricing_breakdown_json = Column(JSON, nullable=True)
    status = Column(String(50), default="PENDING", nullable=False, index=True)  # 'PENDING', 'ACCEPTED', 'REJECTED', 'EXPIRED'
    rejection_reason = Column(String(255), nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=True, index=True)
    responded_at = Column(DateTime(timezone=True), nullable=True)

    order = relationship("CargoOrder", back_populates="offers", lazy="joined")
    match = relationship("Match", back_populates="offers", lazy="joined")
    driver = relationship("DriverProfile", back_populates="offers", lazy="joined")
    vehicle = relationship("Vehicle", lazy="joined")

import uuid
from sqlalchemy import Column, String, Float, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from app.db.base import Base

def generate_uuid() -> str:
    return str(uuid.uuid4())

class DriverTrip(Base):
    __tablename__ = "driver_trips"
    __table_args__ = {"mysql_charset": "utf8mb4", "mysql_collate": "utf8mb4_unicode_ci"}

    id = Column(String(36), primary_key=True, default=generate_uuid)
    driver_id = Column(String(36), ForeignKey("driver_profiles.user_id", ondelete="CASCADE"), nullable=False, index=True)
    vehicle_id = Column(String(36), ForeignKey("vehicles.id", ondelete="CASCADE"), nullable=False, index=True)
    origin = Column(String(255), nullable=False)
    destination = Column(String(255), nullable=False)
    origin_lat = Column(Float, nullable=False)
    origin_lon = Column(Float, nullable=False)
    destination_lat = Column(Float, nullable=False)
    destination_lon = Column(Float, nullable=False)
    depart_at = Column(DateTime(timezone=True), nullable=False, index=True)
    arrive_by = Column(DateTime(timezone=True), nullable=False)
    status = Column(String(50), default="scheduled", nullable=False, index=True)  # 'scheduled', 'active', 'completed', 'cancelled'

    driver = relationship("DriverProfile", back_populates="trips", lazy="joined")
    vehicle = relationship("Vehicle", back_populates="trips", lazy="joined")
    matches = relationship("Match", back_populates="driver_trip", cascade="all, delete-orphan", lazy="selectin")

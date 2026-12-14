import uuid
from sqlalchemy import Column, String, Float, ForeignKey, JSON
from sqlalchemy.orm import relationship
from app.db.base import Base

def generate_uuid() -> str:
    return str(uuid.uuid4())

class Vehicle(Base):
    __tablename__ = "vehicles"
    __table_args__ = {"mysql_charset": "utf8mb4", "mysql_collate": "utf8mb4_unicode_ci"}

    id = Column(String(36), primary_key=True, default=generate_uuid)
    driver_id = Column(String(36), ForeignKey("driver_profiles.user_id", ondelete="CASCADE"), nullable=False, index=True)
    vehicle_type = Column(String(100), nullable=False)
    max_capacity_kg = Column(Float, nullable=False)
    available_capacity_kg = Column(Float, nullable=False)
    cargo_capabilities = Column(JSON, nullable=False, default=list)  # e.g. ["dry", "perishable", "covered"]
    km_per_litre = Column(Float, default=10.0, nullable=False)
    status = Column(String(50), default="active", nullable=False, index=True)

    driver = relationship("DriverProfile", back_populates="vehicles", lazy="joined")
    trips = relationship("DriverTrip", back_populates="vehicle", lazy="selectin")

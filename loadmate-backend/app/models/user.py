import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from app.db.base import Base

def generate_uuid() -> str:
    return str(uuid.uuid4())

class User(Base):
    __tablename__ = "users"
    __table_args__ = {"mysql_charset": "utf8mb4", "mysql_collate": "utf8mb4_unicode_ci"}

    id = Column(String(36), primary_key=True, default=generate_uuid)
    display_name = Column(String(255), nullable=False)
    phone = Column(String(50), nullable=False, unique=True, index=True)
    telegram_chat_id = Column(String(100), nullable=True, unique=True, index=True)
    hashed_password = Column(String(255), nullable=False)
    role = Column(String(50), nullable=False, index=True)  # 'farmer', 'driver', 'admin'
    preferred_language = Column(String(10), default="en", nullable=False)  # 'si', 'ta', 'en'
    is_active = Column(Boolean, default=True, nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

    farmer_profile = relationship("FarmerProfile", back_populates="user", uselist=False, cascade="all, delete-orphan", lazy="selectin")
    driver_profile = relationship("DriverProfile", back_populates="user", uselist=False, cascade="all, delete-orphan", lazy="selectin")


class FarmerProfile(Base):
    __tablename__ = "farmer_profiles"
    __table_args__ = {"mysql_charset": "utf8mb4", "mysql_collate": "utf8mb4_unicode_ci"}

    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    district = Column(String(100), nullable=False, index=True)
    organisation = Column(String(255), nullable=True)

    user = relationship("User", back_populates="farmer_profile", lazy="joined")
    cargo_orders = relationship("CargoOrder", back_populates="farmer", lazy="selectin")

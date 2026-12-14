from sqlalchemy import Column, String, Float, ForeignKey
from sqlalchemy.orm import relationship
from app.db.base import Base

class DriverProfile(Base):
    __tablename__ = "driver_profiles"
    __table_args__ = {"mysql_charset": "utf8mb4", "mysql_collate": "utf8mb4_unicode_ci"}

    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    licence_ref = Column(String(100), nullable=False, unique=True, index=True)
    status = Column(String(50), default="active", nullable=False, index=True)  # 'active', 'inactive', 'on_trip'
    rating = Column(Float, default=5.0, nullable=False)

    user = relationship("User", back_populates="driver_profile", lazy="joined")
    vehicles = relationship("Vehicle", back_populates="driver", cascade="all, delete-orphan", lazy="selectin")
    trips = relationship("DriverTrip", back_populates="driver", cascade="all, delete-orphan", lazy="selectin")
    bookings = relationship("Booking", back_populates="driver", lazy="selectin")
    offers = relationship("Offer", back_populates="driver", lazy="selectin")

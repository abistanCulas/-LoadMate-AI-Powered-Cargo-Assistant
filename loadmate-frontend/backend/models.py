"""
LoadMate Database Models
SQLAlchemy ORM definitions for Users, Drivers, Routes, Orders, Proposals, and Tracking.
"""

import uuid
from datetime import datetime
from sqlalchemy import (
    Column,
    String,
    Float,
    Integer,
    Boolean,
    DateTime,
    ForeignKey,
    Text,
)
from sqlalchemy.orm import relationship
from backend.database import Base

def generate_uuid():
    return str(uuid.uuid4())

class User(Base):
    __tablename__ = "users"

    id = Column(String, primary_key=True, default=generate_uuid)
    name = Column(String(100), nullable=False)
    email = Column(String(120), unique=True, index=True, nullable=False)
    phone = Column(String(20), nullable=False)
    location = Column(String(100), default="Sri Lanka")
    role = Column(String(20), nullable=False)  # farmer, driver, admin
    language = Column(String(20), default="English")  # English, Tamil, Sinhala
    password_hash = Column(String(255), nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    driver_profile = relationship("DriverProfile", back_populates="user", uselist=False)
    orders = relationship("Order", back_populates="farmer", foreign_keys="Order.farmer_id")
    notifications = relationship("Notification", back_populates="user")

class DriverProfile(Base):
    __tablename__ = "driver_profiles"

    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, ForeignKey("users.id"), unique=True, nullable=False)
    vehicle_number = Column(String(30), nullable=False, unique=True)
    vehicle_type = Column(String(50), default="Mini Truck")  # Mini Truck, Pickup Truck, Lorry, Van
    max_capacity_kg = Column(Float, default=1500.0)
    current_capacity_kg = Column(Float, default=1500.0)  # Remaining available weight
    current_lat = Column(Float, nullable=True)
    current_lng = Column(Float, nullable=True)
    is_online = Column(Boolean, default=True)
    rating = Column(Float, default=4.8)
    total_trips = Column(Integer, default=0)
    total_earnings_lkr = Column(Float, default=0.0)
    telegram_chat_id = Column(String(50), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="driver_profile")
    routes = relationship("DriverRoute", back_populates="driver")
    proposals = relationship("MatchProposal", back_populates="driver")

class DriverRoute(Base):
    __tablename__ = "driver_routes"

    id = Column(String, primary_key=True, default=generate_uuid)
    driver_id = Column(String, ForeignKey("driver_profiles.id"), nullable=False)
    origin_name = Column(String(100), nullable=False)
    origin_lat = Column(Float, nullable=False)
    origin_lng = Column(Float, nullable=False)
    destination_name = Column(String(100), nullable=False)
    destination_lat = Column(Float, nullable=False)
    destination_lng = Column(Float, nullable=False)
    departure_time = Column(DateTime, nullable=True)
    max_detour_km = Column(Float, default=30.0)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    driver = relationship("DriverProfile", back_populates="routes")

class Order(Base):
    __tablename__ = "orders"

    id = Column(String, primary_key=True, default=generate_uuid)
    order_code = Column(String(20), unique=True, index=True, nullable=False)
    farmer_id = Column(String, ForeignKey("users.id"), nullable=False)
    assigned_driver_id = Column(String, ForeignKey("driver_profiles.id"), nullable=True)

    cargo_type = Column(String(50), nullable=False)
    quantity = Column(Float, nullable=False)
    unit = Column(String(20), default="Bags")
    weight_kg = Column(Float, nullable=False)

    pickup_location = Column(String(100), nullable=False)
    pickup_lat = Column(Float, nullable=True)
    pickup_lng = Column(Float, nullable=True)

    destination_location = Column(String(100), nullable=False)
    destination_lat = Column(Float, nullable=True)
    destination_lng = Column(Float, nullable=True)

    deadline = Column(String(50), nullable=True)
    status = Column(String(30), default="Pending")  # Pending, Matched, Accepted, In Transit, Completed, Cancelled

    distance_km = Column(Float, default=0.0)
    detour_km = Column(Float, default=0.0)
    price_lkr = Column(Float, default=0.0)

    ai_transcription = Column(Text, nullable=True)
    ai_raw_input = Column(Text, nullable=True)
    notes = Column(Text, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    farmer = relationship("User", back_populates="orders", foreign_keys=[farmer_id])
    assigned_driver = relationship("DriverProfile")
    proposals = relationship("MatchProposal", back_populates="order", cascade="all, delete-orphan")
    tracking_events = relationship("TrackingEvent", back_populates="order", cascade="all, delete-orphan")

class MatchProposal(Base):
    __tablename__ = "match_proposals"

    id = Column(String, primary_key=True, default=generate_uuid)
    order_id = Column(String, ForeignKey("orders.id"), nullable=False)
    driver_id = Column(String, ForeignKey("driver_profiles.id"), nullable=False)
    score = Column(Float, default=0.0)  # 0 to 100 matching score
    proposed_price_lkr = Column(Float, default=0.0)
    detour_km = Column(Float, default=0.0)
    status = Column(String(20), default="Proposed")  # Proposed, Accepted, Rejected, Expired
    rejection_reason = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    order = relationship("Order", back_populates="proposals")
    driver = relationship("DriverProfile", back_populates="proposals")

class TrackingEvent(Base):
    __tablename__ = "tracking_events"

    id = Column(String, primary_key=True, default=generate_uuid)
    order_id = Column(String, ForeignKey("orders.id"), nullable=False)
    status = Column(String(50), nullable=False)  # Order Created, Driver Matched, In Transit, Delivered
    description = Column(String(255), nullable=False)
    lat = Column(Float, nullable=True)
    lng = Column(Float, nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow)

    order = relationship("Order", back_populates="tracking_events")

class Notification(Base):
    __tablename__ = "notifications"

    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    title = Column(String(100), nullable=False)
    message = Column(Text, nullable=False)
    channel = Column(String(20), default="app")  # app, telegram, sms
    is_read = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="notifications")

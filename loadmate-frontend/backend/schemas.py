"""
LoadMate Pydantic Schemas for Requests and Responses
"""

from typing import List, Optional
from datetime import datetime
from pydantic import BaseModel, EmailStr, Field

# User Schemas
class UserBase(BaseModel):
    name: str
    email: EmailStr
    phone: str
    location: Optional[str] = "Sri Lanka"
    role: str  # farmer, driver, admin
    language: Optional[str] = "English"

class UserCreate(UserBase):
    password: Optional[str] = None
    vehicle_number: Optional[str] = None
    vehicle_type: Optional[str] = "Mini Truck"

class UserLogin(BaseModel):
    email: EmailStr
    password: str
    role: Optional[str] = "farmer"

class UserResponse(UserBase):
    id: str
    is_active: bool
    created_at: datetime
    class Config:
        from_attributes = True

# Driver Schemas
class DriverProfileBase(BaseModel):
    vehicle_number: str
    vehicle_type: str = "Mini Truck"
    max_capacity_kg: float = 1500.0
    current_capacity_kg: float = 1500.0
    is_online: bool = True
    telegram_chat_id: Optional[str] = None

class DriverProfileResponse(DriverProfileBase):
    id: str
    user_id: str
    current_lat: Optional[float] = None
    current_lng: Optional[float] = None
    rating: float
    total_trips: int
    total_earnings_lkr: float
    created_at: datetime
    user: Optional[UserResponse] = None
    class Config:
        from_attributes = True

class DriverRouteCreate(BaseModel):
    origin_name: str
    origin_lat: float
    origin_lng: float
    destination_name: str
    destination_lat: float
    destination_lng: float
    max_detour_km: Optional[float] = 30.0

class DriverRouteResponse(DriverRouteCreate):
    id: str
    driver_id: str
    is_active: bool
    created_at: datetime
    class Config:
        from_attributes = True

# Order Schemas
class OrderCreate(BaseModel):
    cargo_type: str
    quantity: float
    unit: str = "Bags"
    weight_kg: float
    pickup_location: str
    pickup_lat: Optional[float] = None
    pickup_lng: Optional[float] = None
    destination_location: str
    destination_lat: Optional[float] = None
    destination_lng: Optional[float] = None
    deadline: Optional[str] = None
    notes: Optional[str] = None
    farmer_id: Optional[str] = None

class OrderResponse(BaseModel):
    id: str
    order_code: str
    farmer_id: str
    assigned_driver_id: Optional[str] = None
    cargo_type: str
    quantity: float
    unit: str
    weight_kg: float
    pickup_location: str
    pickup_lat: Optional[float] = None
    pickup_lng: Optional[float] = None
    destination_location: str
    destination_lat: Optional[float] = None
    destination_lng: Optional[float] = None
    deadline: Optional[str] = None
    status: str
    distance_km: float
    detour_km: float
    price_lkr: float
    notes: Optional[str] = None
    created_at: datetime
    class Config:
        from_attributes = True

# AI Order Extraction Schemas
class AIExtractRequest(BaseModel):
    text: str
    language: Optional[str] = "English"

class AIExtractResponse(BaseModel):
    cargo_type: str
    quantity: float
    unit: str
    weight_kg: float
    pickup_location: str
    destination_location: str
    deadline_text: Optional[str] = None
    confidence: float = 0.95
    raw_text: str

# Matching & Pricing Schemas
class PricingEstimateRequest(BaseModel):
    pickup_location: str
    destination_location: str
    weight_kg: float
    detour_km: Optional[float] = 0.0

class PricingEstimateResponse(BaseModel):
    base_fare_lkr: float
    distance_km: float
    distance_cost_lkr: float
    weight_cost_lkr: float
    detour_cost_lkr: float
    total_price_lkr: float
    estimated_duration_mins: int

class MatchResult(BaseModel):
    driver_id: str
    driver_name: str
    driver_phone: str
    vehicle_number: str
    vehicle_type: str
    rating: float
    score: float
    detour_km: float
    available_capacity_kg: float
    price_lkr: float
    reasons: List[str]

class DriverActionRequest(BaseModel):
    order_id: str
    driver_id: str
    action: str  # accept or reject
    reason: Optional[str] = None

# Tracking Schemas
class TrackingEventResponse(BaseModel):
    id: str
    order_id: str
    status: str
    description: str
    lat: Optional[float] = None
    lng: Optional[float] = None
    timestamp: datetime
    class Config:
        from_attributes = True

class LiveTrackingResponse(BaseModel):
    order: OrderResponse
    driver: Optional[DriverProfileResponse] = None
    pickup_coords: List[float]
    destination_coords: List[float]
    current_driver_coords: Optional[List[float]] = None
    route_polyline: List[List[float]]
    events: List[TrackingEventResponse]

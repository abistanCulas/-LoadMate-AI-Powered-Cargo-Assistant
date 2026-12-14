from datetime import datetime
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, ConfigDict

class TripEventResponse(BaseModel):
    id: str
    booking_id: str
    event_type: str
    message: str
    location: Optional[str] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class BookingCreate(BaseModel):
    order_id: str
    driver_id: str
    vehicle_id: str
    match_id: Optional[str] = None
    quoted_price_lkr: float = Field(..., gt=0)
    pricing_breakdown_json: Optional[Dict[str, Any]] = None
    farmer_approved: bool = Field(True, description="True if farmer approved booking")
    driver_approved: bool = Field(False, description="True if driver approved booking")


class BookingStatusUpdate(BaseModel):
    status: str = Field(..., description="Target status in booking lifecycle")
    location: Optional[str] = None
    note: Optional[str] = None


class BookingDelayReport(BaseModel):
    delay_minutes: float = Field(..., gt=0)
    reason: str = Field(..., min_length=2)
    revised_eta: Optional[datetime] = None
    location: Optional[str] = None


class BookingResponse(BaseModel):
    id: str
    order_id: str
    match_id: Optional[str] = None
    driver_id: str
    vehicle_id: str
    quoted_price_lkr: float
    pricing_breakdown_json: Optional[Dict[str, Any]] = None
    confirmation_code: Optional[str] = None
    farmer_approved: bool
    driver_approved: bool
    status: str
    accepted_at: Optional[datetime] = None
    confirmed_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    trip_events: Optional[List[TripEventResponse]] = []

    model_config = ConfigDict(from_attributes=True)

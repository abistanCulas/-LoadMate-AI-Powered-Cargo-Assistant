from datetime import datetime
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field, ConfigDict

class OfferCreate(BaseModel):
    order_id: str
    driver_id: str
    vehicle_id: str
    match_id: Optional[str] = None
    offered_price_lkr: float = Field(..., gt=0)
    pricing_breakdown_json: Optional[Dict[str, Any]] = None
    expires_at: Optional[datetime] = None


class OfferRespond(BaseModel):
    driver_id: str
    accept: bool
    rejection_reason: Optional[str] = None


class OfferResponse(BaseModel):
    id: str
    order_id: str
    driver_id: str
    vehicle_id: str
    match_id: Optional[str] = None
    offered_price_lkr: float
    pricing_breakdown_json: Optional[Dict[str, Any]] = None
    status: str
    rejection_reason: Optional[str] = None
    created_at: datetime
    expires_at: Optional[datetime] = None
    responded_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)

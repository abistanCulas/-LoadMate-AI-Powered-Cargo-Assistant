from typing import List, Optional
from pydantic import BaseModel, ConfigDict

class MatchCandidate(BaseModel):
    driver_id: str
    driver_name: str
    driver_phone: Optional[str] = None
    trip_id: str
    vehicle_id: str
    vehicle_type: str
    eligible: bool
    score: float
    detour_km: float
    detour_minutes: float
    available_capacity_kg: float
    estimated_price_lkr: float
    reasons: List[str]
    disqualification_reasons: Optional[List[str]] = None

    model_config = ConfigDict(from_attributes=True)


class MatchResponse(BaseModel):
    order_id: str
    status: str
    candidates: List[MatchCandidate]


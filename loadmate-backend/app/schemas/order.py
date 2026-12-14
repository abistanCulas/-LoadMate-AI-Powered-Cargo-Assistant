from datetime import datetime, timezone
from typing import List, Optional, Set
from pydantic import BaseModel, Field, field_validator, ConfigDict
from app.schemas.common import Location

ALLOWED_HANDLING_FLAGS: Set[str] = {
    "perishable",
    "covered",
    "dry",
    "fragile",
    "refrigerated",
}


def validate_location_bounds(loc: Location, field_name: str) -> Location:
    if not (-90.0 <= loc.latitude <= 90.0):
        raise ValueError(f"{field_name} latitude must be between -90.0 and 90.0, got {loc.latitude}")
    if not (-180.0 <= loc.longitude <= 180.0):
        raise ValueError(f"{field_name} longitude must be between -180.0 and 180.0, got {loc.longitude}")
    return loc


def validate_handling_flags(flags: List[str]) -> List[str]:
    lowered = [f.strip().lower() for f in flags if f.strip()]
    invalid = [f for f in lowered if f not in ALLOWED_HANDLING_FLAGS]
    if invalid:
        raise ValueError(
            f"Invalid handling flags: {invalid}. Allowed flags are: {sorted(list(ALLOWED_HANDLING_FLAGS))}"
        )
    return lowered


def validate_future_deadline(v: datetime) -> datetime:
    now = datetime.now(timezone.utc)
    # Normalize naive datetime to UTC
    dt = v if v.tzinfo is not None else v.replace(tzinfo=timezone.utc)
    if dt <= now:
        raise ValueError(f"Order deadline must be in the future (after {now.isoformat()}), got {dt.isoformat()}")
    return dt


class OrderCreate(BaseModel):
    farmer_id: str = Field(..., description="UUID or ID of the farmer user")
    cargo_type: str = Field(..., min_length=1, max_length=100)
    quantity: float = Field(..., gt=0, description="Quantity count/amount, strictly positive")
    unit: str = Field(..., min_length=1, max_length=50, description="Unit e.g. bags, kg, crates")
    weight_kg: float = Field(..., gt=0, description="Gross cargo weight in kg, strictly positive")
    volume_m3: Optional[float] = Field(None, ge=0)
    pickup: Location
    dropoff: Location
    deadline: datetime = Field(..., description="Delivery deadline ISO-8601 (must be in the future)")
    handling: List[str] = Field(default_factory=list, description="e.g. ['perishable', 'covered']")
    language: str = Field("en", description="ta, si, en")

    @field_validator("weight_kg")
    @classmethod
    def validate_positive_weight(cls, v: float) -> float:
        if v <= 0:
            raise ValueError("Cargo weight must be strictly positive (> 0)")
        return v

    @field_validator("quantity")
    @classmethod
    def validate_positive_quantity(cls, v: float) -> float:
        if v <= 0:
            raise ValueError("Cargo quantity must be strictly positive (> 0)")
        return v

    @field_validator("pickup")
    @classmethod
    def validate_pickup(cls, v: Location) -> Location:
        return validate_location_bounds(v, "Pickup")

    @field_validator("dropoff")
    @classmethod
    def validate_dropoff(cls, v: Location) -> Location:
        return validate_location_bounds(v, "Dropoff")

    @field_validator("handling")
    @classmethod
    def validate_handling(cls, v: List[str]) -> List[str]:
        return validate_handling_flags(v)

    @field_validator("deadline")
    @classmethod
    def validate_deadline(cls, v: datetime) -> datetime:
        return validate_future_deadline(v)


class OrderUpdate(BaseModel):
    cargo_type: Optional[str] = None
    quantity: Optional[float] = Field(None, gt=0)
    unit: Optional[str] = None
    weight_kg: Optional[float] = Field(None, gt=0)
    volume_m3: Optional[float] = Field(None, ge=0)
    pickup: Optional[Location] = None
    dropoff: Optional[Location] = None
    deadline: Optional[datetime] = None
    handling: Optional[List[str]] = None

    @field_validator("weight_kg")
    @classmethod
    def validate_positive_weight(cls, v: Optional[float]) -> Optional[float]:
        if v is not None and v <= 0:
            raise ValueError("Cargo weight must be strictly positive (> 0)")
        return v

    @field_validator("quantity")
    @classmethod
    def validate_positive_quantity(cls, v: Optional[float]) -> Optional[float]:
        if v is not None and v <= 0:
            raise ValueError("Cargo quantity must be strictly positive (> 0)")
        return v

    @field_validator("pickup")
    @classmethod
    def validate_pickup(cls, v: Optional[Location]) -> Optional[Location]:
        if v is not None:
            return validate_location_bounds(v, "Pickup")
        return v

    @field_validator("dropoff")
    @classmethod
    def validate_dropoff(cls, v: Optional[Location]) -> Optional[Location]:
        if v is not None:
            return validate_location_bounds(v, "Dropoff")
        return v

    @field_validator("handling")
    @classmethod
    def validate_handling(cls, v: Optional[List[str]]) -> Optional[List[str]]:
        if v is not None:
            return validate_handling_flags(v)
        return v

    @field_validator("deadline")
    @classmethod
    def validate_deadline(cls, v: Optional[datetime]) -> Optional[datetime]:
        if v is not None:
            return validate_future_deadline(v)
        return v


class OrderResponse(BaseModel):
    id: str
    farmer_id: str
    cargo_type: str
    quantity: float
    unit: str
    weight_kg: float
    volume_m3: Optional[float] = None
    pickup: Location
    dropoff: Location
    deadline: datetime
    handling: List[str]
    language: str
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

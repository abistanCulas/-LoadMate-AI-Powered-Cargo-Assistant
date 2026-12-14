"""Backend-ready order fields collected across AI and dashboard workflows."""

from datetime import datetime
from typing import List, Literal, Optional

from pydantic import BaseModel, Field


OrderLanguage = Literal["en", "si", "ta"]


class OrderDraft(BaseModel):
    """Partial order data; farmer identity is supplied by Backend authentication."""

    cargo_type: Optional[str] = None
    quantity: Optional[float] = Field(default=None, gt=0)
    unit: Optional[str] = None
    weight_kg: Optional[float] = Field(default=None, gt=0)
    deadline: Optional[datetime] = None
    handling: List[str] = Field(default_factory=list)
    pickup_label: Optional[str] = None
    pickup_latitude: Optional[float] = Field(default=None, ge=-90, le=90)
    pickup_longitude: Optional[float] = Field(default=None, ge=-180, le=180)
    dropoff_label: Optional[str] = None
    dropoff_latitude: Optional[float] = Field(default=None, ge=-90, le=90)
    dropoff_longitude: Optional[float] = Field(default=None, ge=-180, le=180)
    language: OrderLanguage = "en"

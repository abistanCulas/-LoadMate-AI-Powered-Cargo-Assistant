from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, ConfigDict

class DriverCreate(BaseModel):
    display_name: str = Field(..., min_length=2, max_length=255)
    phone: str = Field(..., min_length=5, max_length=50)
    telegram_chat_id: Optional[str] = Field(None, max_length=100)
    preferred_language: str = Field("en", description="si, ta, en")
    licence_ref: str = Field(..., min_length=3, max_length=100)
    status: str = Field("active", description="active, inactive, on_trip")
    rating: float = Field(5.0, ge=1.0, le=5.0)


class DriverResponse(BaseModel):
    user_id: str
    display_name: str
    phone: str
    telegram_chat_id: Optional[str] = None
    preferred_language: str
    licence_ref: str
    status: str
    rating: float
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


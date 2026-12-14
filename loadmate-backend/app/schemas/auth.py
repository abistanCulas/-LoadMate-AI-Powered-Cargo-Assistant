from typing import Optional
from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict

class UserRegister(BaseModel):
    phone: str = Field(..., min_length=5, max_length=50, description="Unique phone number e.g. +94771234567")
    password: str = Field(..., min_length=6, max_length=100, description="Plaintext password (min 6 characters)")
    display_name: str = Field(..., min_length=2, max_length=255)
    role: str = Field(..., description="'farmer', 'driver', or 'admin'")
    preferred_language: str = Field("en", description="'si', 'ta', or 'en'")
    telegram_chat_id: Optional[str] = Field(None, max_length=100)
    # Profile specific fields
    district: Optional[str] = Field(None, description="Required for farmer role")
    organisation: Optional[str] = Field(None, description="Optional organization for farmer")
    licence_ref: Optional[str] = Field(None, description="Required for driver role")


class UserLogin(BaseModel):
    phone: str = Field(..., description="Registered phone number")
    password: str = Field(..., description="Password")


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "Bearer"
    expires_in: int
    user_id: str
    display_name: str
    role: str
    preferred_language: str
    phone: str

    model_config = ConfigDict(from_attributes=True)


class CurrentUserResponse(BaseModel):
    id: str
    display_name: str
    phone: str
    telegram_chat_id: Optional[str] = None
    role: str
    preferred_language: str
    is_active: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


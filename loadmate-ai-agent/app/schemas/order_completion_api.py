"""HTTP request and response models for conversational order completion."""

from typing import List, Optional

from pydantic import BaseModel, Field, field_validator

from app.schemas.order_draft import OrderDraft, OrderLanguage


class OrderCompletionRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=20_000)
    existing_order_draft: Optional[OrderDraft] = None
    language: Optional[OrderLanguage] = None

    @field_validator("message")
    @classmethod
    def message_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("message must not be blank")
        return value


class OrderCompletionResponse(BaseModel):
    updated_order_draft: Optional[OrderDraft] = None
    missing_fields: List[str] = Field(default_factory=list)
    validation_errors: List[str] = Field(default_factory=list)
    is_ready: bool = False
    next_question: Optional[str] = None
    detected_language: Optional[OrderLanguage] = None
    error: Optional[str] = None

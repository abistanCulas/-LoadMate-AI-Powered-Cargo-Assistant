from typing import Any, List, Optional
from pydantic import BaseModel, Field

class Location(BaseModel):
    label: str = Field(..., description="Human readable place name e.g. Welimada")
    latitude: float = Field(..., ge=-90.0, le=90.0)
    longitude: float = Field(..., ge=-180.0, le=180.0)


class ErrorDetail(BaseModel):
    code: str
    message: str
    fields: Optional[List[str]] = None
    request_id: Optional[str] = None


class StandardErrorResponse(BaseModel):
    error: ErrorDetail


class PaginationParams(BaseModel):
    skip: int = Field(0, ge=0)
    limit: int = Field(50, ge=1, le=100)


from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict

class TripCreate(BaseModel):
    driver_id: str
    vehicle_id: str
    origin: str = Field(..., min_length=2, max_length=255)
    destination: str = Field(..., min_length=2, max_length=255)
    origin_lat: float = Field(..., ge=-90.0, le=90.0)
    origin_lon: float = Field(..., ge=-180.0, le=180.0)
    destination_lat: float = Field(..., ge=-90.0, le=90.0)
    destination_lon: float = Field(..., ge=-180.0, le=180.0)
    depart_at: datetime
    arrive_by: datetime
    status: str = Field("scheduled", max_length=50)


class TripResponse(BaseModel):
    id: str
    driver_id: str
    vehicle_id: str
    origin: str
    destination: str
    origin_lat: float
    origin_lon: float
    destination_lat: float
    destination_lon: float
    depart_at: datetime
    arrive_by: datetime
    status: str

    model_config = ConfigDict(from_attributes=True)


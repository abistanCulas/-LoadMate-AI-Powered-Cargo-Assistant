from typing import List
from pydantic import BaseModel, Field, model_validator, ConfigDict

class VehicleCreate(BaseModel):
    driver_id: str = Field(..., description="Driver user UUID")
    vehicle_type: str = Field(..., min_length=2, max_length=100)
    max_capacity_kg: float = Field(..., gt=0, description="Gross maximum payload capacity in kg")
    available_capacity_kg: float = Field(..., ge=0, description="Current spare capacity in kg")
    cargo_capabilities: List[str] = Field(default_factory=list, description="['dry', 'perishable', 'covered']")
    km_per_litre: float = Field(10.0, gt=0, description="Fuel efficiency in km per litre")
    status: str = Field("active", max_length=50)

    @model_validator(mode="after")
    def check_capacity_bounds(self) -> "VehicleCreate":
        if self.available_capacity_kg > self.max_capacity_kg:
            raise ValueError(f"available_capacity_kg ({self.available_capacity_kg}) cannot exceed max_capacity_kg ({self.max_capacity_kg})")
        return self


class VehicleResponse(BaseModel):
    id: str
    driver_id: str
    vehicle_type: str
    max_capacity_kg: float
    available_capacity_kg: float
    cargo_capabilities: List[str]
    km_per_litre: float
    status: str

    model_config = ConfigDict(from_attributes=True)


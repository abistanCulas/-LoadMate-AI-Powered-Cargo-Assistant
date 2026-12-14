from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_current_user, require_role
from app.models.user import User
from app.models.vehicle import Vehicle
from app.models.driver import DriverProfile
from app.schemas.vehicle import VehicleCreate, VehicleResponse

router = APIRouter(prefix="/vehicles", tags=["vehicles"])

@router.post("", response_model=VehicleResponse, status_code=status.HTTP_201_CREATED)
def create_vehicle(
    payload: VehicleCreate,
    current_user: User = Depends(require_role(["driver"])),
    db: Session = Depends(get_db)
):
    """
    Register a vehicle.
    Drivers can only register vehicles under their own authenticated driver ID.
    """
    driver_id = current_user.id if current_user.role == "driver" else (payload.driver_id or current_user.id)

    driver = db.query(DriverProfile).filter(DriverProfile.user_id == driver_id).first()
    if not driver:
        # Create profile if missing
        driver = DriverProfile(user_id=driver_id, licence_ref="LIC-DEFAULT", status="active", rating=5.0)
        db.add(driver)
        db.flush()

    vehicle = Vehicle(
        driver_id=driver_id,
        vehicle_type=payload.vehicle_type,
        max_capacity_kg=payload.max_capacity_kg,
        available_capacity_kg=payload.available_capacity_kg,
        cargo_capabilities=payload.cargo_capabilities,
        km_per_litre=payload.km_per_litre,
        status=payload.status,
    )
    db.add(vehicle)
    db.commit()
    db.refresh(vehicle)
    return vehicle


@router.get("", response_model=List[VehicleResponse])
def list_vehicles(
    driver_id: Optional[str] = None,
    status_filter: Optional[str] = Query(None, alias="status"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    query = db.query(Vehicle)

    # Drivers only see their own vehicles
    if current_user.role == "driver":
        query = query.filter(Vehicle.driver_id == current_user.id)
    elif driver_id:
        query = query.filter(Vehicle.driver_id == driver_id)

    if status_filter:
        query = query.filter(Vehicle.status == status_filter)

    vehicles = query.offset(skip).limit(limit).all()
    return vehicles


@router.get("/{vehicle_id}", response_model=VehicleResponse)
def get_vehicle(
    vehicle_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    vehicle = db.query(Vehicle).filter(Vehicle.id == vehicle_id).first()
    if not vehicle:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "VEHICLE_NOT_FOUND", "message": f"Vehicle {vehicle_id} not found", "details": {"vehicle_id": vehicle_id}}
        )

    if current_user.role == "driver" and vehicle.driver_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "FORBIDDEN", "message": "You do not have access to view this vehicle", "details": {"vehicle_id": vehicle_id}}
        )

    return vehicle

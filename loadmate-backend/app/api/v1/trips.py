from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_current_user, require_role
from app.models.user import User
from app.models.trip import DriverTrip
from app.models.driver import DriverProfile
from app.models.vehicle import Vehicle
from app.schemas.trip import TripCreate, TripResponse

router = APIRouter(prefix="/trips", tags=["trips"])

@router.post("", response_model=TripResponse, status_code=status.HTTP_201_CREATED)
def create_trip(
    payload: TripCreate,
    current_user: User = Depends(require_role(["driver"])),
    db: Session = Depends(get_db)
):
    """
    Schedule a driver route/trip.
    Drivers can only create trips for themselves and their own vehicles.
    """
    driver_id = current_user.id if current_user.role == "driver" else (payload.driver_id or current_user.id)

    driver = db.query(DriverProfile).filter(DriverProfile.user_id == driver_id).first()
    if not driver:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "DRIVER_NOT_FOUND", "message": f"Driver {driver_id} not found", "details": {"driver_id": driver_id}}
        )

    vehicle = db.query(Vehicle).filter(Vehicle.id == payload.vehicle_id).first()
    if not vehicle:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "VEHICLE_NOT_FOUND", "message": f"Vehicle {payload.vehicle_id} not found", "details": {"vehicle_id": payload.vehicle_id}}
        )

    # Ownership check: vehicle must belong to this driver
    if current_user.role == "driver" and vehicle.driver_id != driver_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "FORBIDDEN", "message": "Vehicle does not belong to you", "details": {"vehicle_id": vehicle.id}}
        )

    trip = DriverTrip(
        driver_id=driver_id,
        vehicle_id=payload.vehicle_id,
        origin=payload.origin,
        destination=payload.destination,
        origin_lat=payload.origin_lat,
        origin_lon=payload.origin_lon,
        destination_lat=payload.destination_lat,
        destination_lon=payload.destination_lon,
        depart_at=payload.depart_at,
        arrive_by=payload.arrive_by,
        status=payload.status,
    )
    db.add(trip)
    db.commit()
    db.refresh(trip)
    return trip


@router.get("", response_model=List[TripResponse])
def list_trips(
    driver_id: Optional[str] = None,
    status_filter: Optional[str] = Query(None, alias="status"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    query = db.query(DriverTrip)

    # If driver views trips without filter, show their own trips by default
    if current_user.role == "driver" and not driver_id:
        query = query.filter(DriverTrip.driver_id == current_user.id)
    elif driver_id:
        query = query.filter(DriverTrip.driver_id == driver_id)

    if status_filter:
        query = query.filter(DriverTrip.status == status_filter)

    trips = query.order_by(DriverTrip.depart_at.desc()).offset(skip).limit(limit).all()
    return trips


@router.get("/{trip_id}", response_model=TripResponse)
def get_trip(
    trip_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    trip = db.query(DriverTrip).filter(DriverTrip.id == trip_id).first()
    if not trip:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "TRIP_NOT_FOUND", "message": f"Trip {trip_id} not found", "details": {"trip_id": trip_id}}
        )

    if current_user.role == "driver" and trip.driver_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "FORBIDDEN", "message": "You do not have access to view this trip", "details": {"trip_id": trip_id}}
        )

    return trip

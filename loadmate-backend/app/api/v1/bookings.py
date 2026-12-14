from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_current_user
from app.models.user import User
from app.models.order import CargoOrder
from app.models.booking import Booking
from app.models.trip_event import TripEvent
from app.schemas.booking import (
    BookingCreate,
    BookingResponse,
    BookingStatusUpdate,
    BookingDelayReport,
    TripEventResponse,
)
from app.services.booking_service import booking_service, BookingStateError

router = APIRouter(prefix="/bookings", tags=["bookings"])


def to_booking_response(booking: Booking, db: Session) -> BookingResponse:
    events = (
        db.query(TripEvent)
        .filter(TripEvent.booking_id == booking.id)
        .order_by(TripEvent.created_at.asc())
        .all()
    )
    event_responses = [
        TripEventResponse(
            id=e.id,
            booking_id=e.booking_id,
            event_type=e.event_type,
            message=e.message,
            location=e.location,
            created_at=e.created_at,
        )
        for e in events
    ]
    return BookingResponse(
        id=booking.id,
        order_id=booking.order_id,
        match_id=booking.match_id,
        driver_id=booking.driver_id,
        vehicle_id=booking.vehicle_id,
        quoted_price_lkr=float(booking.quoted_price_lkr),
        pricing_breakdown_json=booking.pricing_breakdown_json,
        confirmation_code=booking.confirmation_code,
        farmer_approved=booking.farmer_approved,
        driver_approved=booking.driver_approved,
        status=booking.status,
        accepted_at=booking.accepted_at,
        confirmed_at=booking.confirmed_at,
        created_at=booking.created_at,
        updated_at=booking.updated_at,
        trip_events=event_responses,
    )


@router.post("", response_model=BookingResponse, status_code=status.HTTP_201_CREATED)
def confirm_booking(
    payload: BookingCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Confirm booking after policy-required approvals (farmer and driver).
    Enforces row-locking on vehicle to prevent double allocation.
    Enforces that farmers can only confirm bookings for their own orders.
    Rejects race conditions or duplicate bookings with HTTP 409.
    """
    if current_user.role == "farmer":
        order = db.query(CargoOrder).filter(CargoOrder.id == payload.order_id).first()
        if not order or order.farmer_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"code": "FORBIDDEN", "message": "You can only confirm bookings for your own orders", "details": {"order_id": payload.order_id}}
            )

    try:
        booking = booking_service.confirm_booking(
            db=db,
            order_id=payload.order_id,
            driver_id=payload.driver_id,
            vehicle_id=payload.vehicle_id,
            quoted_price_lkr=payload.quoted_price_lkr,
            match_id=payload.match_id,
            pricing_breakdown=payload.pricing_breakdown_json,
            farmer_approved=payload.farmer_approved,
            driver_approved=payload.driver_approved,
        )
        return to_booking_response(booking, db)
    except BookingStateError as e:
        raise HTTPException(
            status_code=e.status_code,
            detail={"code": e.code, "message": e.message, "details": {"order_id": payload.order_id}}
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "BOOKING_CONFIRMATION_FAILED", "message": str(e), "details": {}}
        )


@router.get("", response_model=List[BookingResponse])
def list_bookings(
    driver_id: Optional[str] = None,
    order_id: Optional[str] = None,
    status_filter: Optional[str] = Query(None, alias="status"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    List bookings with strict role-based data isolation:
    - Farmers only see bookings linked to their cargo orders.
    - Drivers only see bookings assigned to their driver profile.
    - Admins see all bookings across filters.
    """
    query = db.query(Booking)

    if current_user.role == "farmer":
        query = query.join(CargoOrder, Booking.order_id == CargoOrder.id).filter(CargoOrder.farmer_id == current_user.id)
    elif current_user.role == "driver":
        query = query.filter(Booking.driver_id == current_user.id)
    else:
        # Admin / other
        if driver_id:
            query = query.filter(Booking.driver_id == driver_id)
        if order_id:
            query = query.filter(Booking.order_id == order_id)

    if status_filter:
        query = query.filter(Booking.status == status_filter)

    bookings = query.order_by(Booking.created_at.desc()).offset(skip).limit(limit).all()
    return [to_booking_response(b, db) for b in bookings]


@router.get("/{booking_id}", response_model=BookingResponse)
def get_booking(
    booking_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    booking = db.query(Booking).filter(Booking.id == booking_id).first()
    if not booking:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "BOOKING_NOT_FOUND", "message": f"Booking {booking_id} not found", "details": {"booking_id": booking_id}}
        )

    # Ownership enforcement
    if current_user.role == "farmer":
        order = db.query(CargoOrder).filter(CargoOrder.id == booking.order_id).first()
        if not order or order.farmer_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"code": "FORBIDDEN", "message": "You do not have access to view this booking", "details": {"booking_id": booking_id}}
            )
    elif current_user.role == "driver" and booking.driver_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "FORBIDDEN", "message": "You do not have access to view this booking", "details": {"booking_id": booking_id}}
        )

    return to_booking_response(booking, db)


@router.patch("/{booking_id}/status", response_model=BookingResponse)
def update_booking_status(
    booking_id: str,
    payload: BookingStatusUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Validated status transition for booking lifecycle.
    Drivers can only update status for their own assigned bookings.
    Rejects invalid state transitions with HTTP 409 INVALID_STATE_TRANSITION.
    """
    booking = db.query(Booking).filter(Booking.id == booking_id).first()
    if not booking:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "BOOKING_NOT_FOUND", "message": f"Booking {booking_id} not found", "details": {"booking_id": booking_id}}
        )

    if current_user.role == "driver" and booking.driver_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "FORBIDDEN", "message": "You can only update status on your own assigned bookings", "details": {"booking_id": booking_id}}
        )

    try:
        updated_booking = booking_service.update_booking_status(
            db=db,
            booking_id=booking_id,
            new_status=payload.status,
            location=payload.location,
            note=payload.note,
            actor_id=current_user.id
        )
        return to_booking_response(updated_booking, db)
    except BookingStateError as e:
        raise HTTPException(
            status_code=e.status_code,
            detail={"code": e.code, "message": e.message, "details": {"status": payload.status}}
        )


@router.post("/{booking_id}/delay")
def report_delay(
    booking_id: str,
    payload: BookingDelayReport,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Driver or system logs a delay event.
    Evaluates delay against the order's deadline. If breached, moves to REASSIGNMENT_PENDING.
    """
    booking = db.query(Booking).filter(Booking.id == booking_id).first()
    if not booking:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "BOOKING_NOT_FOUND", "message": f"Booking {booking_id} not found", "details": {"booking_id": booking_id}}
        )

    if current_user.role == "driver" and booking.driver_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "FORBIDDEN", "message": "You can only report delays on your own assigned bookings", "details": {"booking_id": booking_id}}
        )

    try:
        result = booking_service.report_delay(
            db=db,
            booking_id=booking_id,
            delay_minutes=payload.delay_minutes,
            reason=payload.reason,
            revised_eta=payload.revised_eta,
            location=payload.location,
            actor_id=current_user.id
        )
        return result
    except BookingStateError as e:
        raise HTTPException(
            status_code=e.status_code,
            detail={"code": e.code, "message": e.message, "details": {"booking_id": booking_id}}
        )


@router.post("/{booking_id}/reassign")
def request_reassignment(
    booking_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Cancel existing booking allocation, restore vehicle capacity,
    and find next best candidate from ranked matches.
    """
    booking = db.query(Booking).filter(Booking.id == booking_id).first()
    if not booking:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "BOOKING_NOT_FOUND", "message": f"Booking {booking_id} not found", "details": {"booking_id": booking_id}}
        )

    if current_user.role == "driver" and booking.driver_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "FORBIDDEN", "message": "Unauthorized to request reassignment for this booking", "details": {"booking_id": booking_id}}
        )

    try:
        result = booking_service.request_reassignment(db=db, booking_id=booking_id, actor_id=current_user.id)
        return result
    except BookingStateError as e:
        raise HTTPException(
            status_code=e.status_code,
            detail={"code": e.code, "message": e.message, "details": {"booking_id": booking_id}}
        )

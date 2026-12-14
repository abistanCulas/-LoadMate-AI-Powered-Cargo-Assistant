from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_current_user
from app.models.user import User
from app.models.order import CargoOrder
from app.models.match import Match
from app.models.trip import DriverTrip
from app.models.driver import DriverProfile
from app.models.vehicle import Vehicle
from app.schemas.match import MatchResponse, MatchCandidate
from app.services.matching_service import matching_service

router = APIRouter(prefix="/matching", tags=["matching"])

@router.post("/orders/{order_id}", response_model=MatchResponse)
async def find_matches_for_order(
    order_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Run deterministic candidate search applying hard filters first,
    scoring eligible candidates second, and saving candidates to database.
    Farmers can only search candidates for their own orders.
    """
    order = db.query(CargoOrder).filter(CargoOrder.id == order_id).first()
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "ORDER_NOT_FOUND", "message": f"Order {order_id} not found", "details": {"order_id": order_id}}
        )

    if current_user.role == "farmer" and order.farmer_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "FORBIDDEN", "message": "You do not have access to run matching for this order", "details": {"order_id": order_id}}
        )

    candidates = await matching_service.find_and_rank_candidates(db=db, order=order)

    return MatchResponse(
        order_id=order.id,
        status=order.status,
        candidates=[MatchCandidate(**c) for c in candidates]
    )


@router.get("/orders/{order_id}", response_model=MatchResponse)
def get_matches_for_order(
    order_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Retrieve persisted candidate results from last search."""
    order = db.query(CargoOrder).filter(CargoOrder.id == order_id).first()
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "ORDER_NOT_FOUND", "message": f"Order {order_id} not found", "details": {"order_id": order_id}}
        )

    if current_user.role == "farmer" and order.farmer_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "FORBIDDEN", "message": "You do not have access to view candidate matches for this order", "details": {"order_id": order_id}}
        )

    matches = (
        db.query(Match, DriverTrip, DriverProfile, Vehicle)
        .join(DriverTrip, Match.driver_trip_id == DriverTrip.id)
        .join(DriverProfile, DriverTrip.driver_id == DriverProfile.user_id)
        .join(Vehicle, DriverTrip.vehicle_id == Vehicle.id)
        .filter(Match.order_id == order_id)
        .order_by(Match.rank.asc())
        .all()
    )

    candidates: List[MatchCandidate] = []
    for match, trip, driver, vehicle in matches:
        driver_user = driver.user
        candidates.append(
            MatchCandidate(
                driver_id=driver.user_id,
                driver_name=driver_user.display_name if driver_user else "Driver",
                driver_phone=driver_user.phone if driver_user else None,
                trip_id=trip.id,
                vehicle_id=vehicle.id,
                vehicle_type=vehicle.vehicle_type,
                eligible=match.eligible,
                score=match.score,
                detour_km=match.detour_km,
                detour_minutes=match.detour_minutes,
                available_capacity_kg=vehicle.available_capacity_kg,
                estimated_price_lkr=match.estimated_price_lkr,
                reasons=match.reasons_json or [],
                disqualification_reasons=[] if match.eligible else (match.reasons_json or []),
            )
        )

    return MatchResponse(
        order_id=order.id,
        status=order.status,
        candidates=candidates
    )

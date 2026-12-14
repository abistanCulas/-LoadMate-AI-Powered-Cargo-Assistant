from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_current_user, require_role
from app.models.user import User
from app.models.offer import Offer
from app.models.order import CargoOrder
from app.schemas.offer import OfferCreate, OfferRespond, OfferResponse
from app.services.booking_service import booking_service, BookingStateError

router = APIRouter(prefix="/offers", tags=["offers"])


@router.post("", response_model=OfferResponse, status_code=status.HTTP_201_CREATED)
def create_driver_offer(
    payload: OfferCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Create a new driver offer for an order candidate. Sets order status to OFFER_SENT.
    Farmers can only send offers for their own cargo orders.
    """
    if current_user.role == "farmer":
        order = db.query(CargoOrder).filter(CargoOrder.id == payload.order_id).first()
        if not order or order.farmer_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"code": "FORBIDDEN", "message": "You can only create offers for your own cargo orders", "details": {"order_id": payload.order_id}}
            )

    try:
        offer = booking_service.create_offer(
            db=db,
            order_id=payload.order_id,
            driver_id=payload.driver_id,
            vehicle_id=payload.vehicle_id,
            offered_price_lkr=payload.offered_price_lkr,
            match_id=payload.match_id,
            pricing_breakdown=payload.pricing_breakdown_json,
            actor_id=current_user.id,
        )
        return offer
    except BookingStateError as e:
        raise HTTPException(
            status_code=e.status_code,
            detail={"code": e.code, "message": e.message, "details": {"order_id": payload.order_id}}
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "OFFER_CREATION_FAILED", "message": str(e), "details": {"order_id": payload.order_id}}
        )


@router.post("/{offer_id}/respond")
def respond_to_offer(
    offer_id: str,
    payload: OfferRespond,
    current_user: User = Depends(require_role(["driver"])),
    db: Session = Depends(get_db)
):
    """
    Driver responds (accept or reject) to an offer.
    Enforces that driver can only respond to offers assigned to their own user ID.
    Idempotent: repeating the same response returns the recorded status safely.
    Rejects expired offers with HTTP 409 OFFER_EXPIRED.
    """
    offer = db.query(Offer).filter(Offer.id == offer_id).first()
    if not offer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "OFFER_NOT_FOUND", "message": f"Offer {offer_id} not found", "details": {"offer_id": offer_id}}
        )

    # Strict driver ownership
    driver_id = current_user.id if current_user.role == "driver" else payload.driver_id
    if current_user.role == "driver" and offer.driver_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "FORBIDDEN", "message": "You can only respond to offers assigned to your account", "details": {"offer_id": offer_id}}
        )

    try:
        result = booking_service.record_driver_response(
            db=db,
            offer_id=offer_id,
            driver_id=driver_id,
            accept=payload.accept,
            rejection_reason=payload.rejection_reason
        )
        return result
    except BookingStateError as e:
        raise HTTPException(
            status_code=e.status_code,
            detail={"code": e.code, "message": e.message, "details": {"offer_id": offer_id}}
        )
    except PermissionError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "UNAUTHORIZED_DRIVER", "message": str(e), "details": {"driver_id": driver_id}}
        )

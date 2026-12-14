from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_current_user, require_role
from app.models.order import CargoOrder
from app.models.user import User
from app.schemas.order import OrderCreate, OrderUpdate, OrderResponse
from app.schemas.common import Location
from app.services.order_service import order_service, OrderLifecycleError

router = APIRouter(prefix="/orders", tags=["orders"])


def to_order_response(order: CargoOrder) -> OrderResponse:
    return OrderResponse(
        id=order.id,
        farmer_id=order.farmer_id,
        cargo_type=order.cargo_type,
        quantity=order.quantity,
        unit=order.unit,
        weight_kg=order.weight_kg,
        volume_m3=order.volume_m3,
        pickup=Location(
            label=order.pickup_label,
            latitude=order.pickup_lat,
            longitude=order.pickup_lon
        ),
        dropoff=Location(
            label=order.dropoff_label,
            latitude=order.dropoff_lat,
            longitude=order.dropoff_lon
        ),
        deadline=order.deadline,
        handling=order.handling_flags or [],
        language=order.language,
        status=order.status,
        created_at=order.created_at,
        updated_at=order.updated_at,
    )


@router.post("", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
def create_order(
    payload: OrderCreate,
    current_user: User = Depends(require_role(["farmer"])),
    db: Session = Depends(get_db)
):
    """
    Create a cargo shipment order.
    Enforces that farmer_id is set to authenticated user's ID (unless admin).
    """
    farmer_id = current_user.id if current_user.role == "farmer" else (payload.farmer_id or current_user.id)

    try:
        order = order_service.create_order(db=db, farmer_id=farmer_id, payload=payload)
        return to_order_response(order)
    except OrderLifecycleError as e:
        raise HTTPException(
            status_code=e.status_code,
            detail={"code": e.code, "message": e.message, "details": {}}
        )


@router.get("", response_model=List[OrderResponse])
def list_orders(
    status_filter: Optional[str] = Query(None, alias="status"),
    farmer_id: Optional[str] = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    List cargo orders.
    Farmers can ONLY view their own orders. Drivers and admins can view orders across filters.
    """
    query = db.query(CargoOrder)

    if current_user.role == "farmer":
        query = query.filter(CargoOrder.farmer_id == current_user.id)
    elif farmer_id:
        query = query.filter(CargoOrder.farmer_id == farmer_id)

    if status_filter:
        query = query.filter(CargoOrder.status == status_filter)

    orders = query.order_by(CargoOrder.created_at.desc()).offset(skip).limit(limit).all()
    return [to_order_response(o) for o in orders]


@router.get("/{order_id}", response_model=OrderResponse)
def get_order(
    order_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    order = db.query(CargoOrder).filter(CargoOrder.id == order_id).first()
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "ORDER_NOT_FOUND", "message": f"Order {order_id} not found", "details": {"order_id": order_id}}
        )

    # Strict farmer ownership check
    if current_user.role == "farmer" and order.farmer_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "FORBIDDEN", "message": "You do not have access to view this order", "details": {"order_id": order_id}}
        )

    return to_order_response(order)


@router.patch("/{order_id}", response_model=OrderResponse)
def update_order(
    order_id: str,
    payload: OrderUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Update cargo order attributes.
    Rejects modification with HTTP 409 if order is in CONFIRMED, IN_TRANSIT, DELIVERED, or CANCELLED state.
    Unrestricted status editing is not allowed via this endpoint.
    """
    order = db.query(CargoOrder).filter(CargoOrder.id == order_id).first()
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "ORDER_NOT_FOUND", "message": f"Order {order_id} not found", "details": {"order_id": order_id}}
        )

    # Strict farmer ownership check
    if current_user.role == "farmer" and order.farmer_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "FORBIDDEN", "message": "You can only edit your own orders", "details": {"order_id": order_id}}
        )

    try:
        updated = order_service.update_order(
            db=db,
            order=order,
            payload=payload,
            actor_id=current_user.id
        )
        return to_order_response(updated)
    except OrderLifecycleError as e:
        raise HTTPException(
            status_code=e.status_code,
            detail={"code": e.code, "message": e.message, "details": {"order_id": order_id, "status": order.status}}
        )

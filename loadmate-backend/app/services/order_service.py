from datetime import datetime, timezone
from typing import Optional, Dict, Any, List, Set
from sqlalchemy.orm import Session
from sqlalchemy import select

from app.models.order import CargoOrder
from app.models.user import FarmerProfile, User
from app.models.trip_event import AuditEvent
from app.schemas.order import OrderCreate, OrderUpdate, ALLOWED_HANDLING_FLAGS

# Terminal or active transit states where order attributes cannot be modified
LOCKED_ORDER_STATUSES: Set[str] = {
    "CONFIRMED",
    "PICKUP_IN_PROGRESS",
    "PICKED_UP",
    "IN_TRANSIT",
    "DELIVERED",
    "CANCELLED",
}


class OrderLifecycleError(Exception):
    """Raised when an operation violates order lifecycle or business rules."""
    def __init__(self, message: str, code: str = "ORDER_LIFECYCLE_ERROR", status_code: int = 409):
        super().__init__(message)
        self.message = message
        self.code = code
        self.status_code = status_code


class OrderService:

    @staticmethod
    def validate_order_fields(
        weight_kg: Optional[float] = None,
        quantity: Optional[float] = None,
        pickup_lat: Optional[float] = None,
        pickup_lon: Optional[float] = None,
        dropoff_lat: Optional[float] = None,
        dropoff_lon: Optional[float] = None,
        deadline: Optional[datetime] = None,
        handling_flags: Optional[List[str]] = None,
    ) -> None:
        """Validate domain constraints on order attributes."""
        if weight_kg is not None and weight_kg <= 0:
            raise OrderLifecycleError("Cargo weight must be strictly positive (> 0)", code="INVALID_WEIGHT", status_code=422)

        if quantity is not None and quantity <= 0:
            raise OrderLifecycleError("Cargo quantity must be strictly positive (> 0)", code="INVALID_QUANTITY", status_code=422)

        for lat, name in [(pickup_lat, "Pickup"), (dropoff_lat, "Dropoff")]:
            if lat is not None and not (-90.0 <= lat <= 90.0):
                raise OrderLifecycleError(f"{name} latitude must be between -90.0 and 90.0", code="INVALID_COORDINATES", status_code=422)

        for lon, name in [(pickup_lon, "Pickup"), (dropoff_lon, "Dropoff")]:
            if lon is not None and not (-180.0 <= lon <= 180.0):
                raise OrderLifecycleError(f"{name} longitude must be between -180.0 and 180.0", code="INVALID_COORDINATES", status_code=422)

        if deadline is not None:
            now = datetime.now(timezone.utc)
            dl = deadline if deadline.tzinfo is not None else deadline.replace(tzinfo=timezone.utc)
            if dl <= now:
                raise OrderLifecycleError("Order delivery deadline must be in the future", code="INVALID_DEADLINE", status_code=422)

        if handling_flags is not None:
            lowered = [f.strip().lower() for f in handling_flags if f.strip()]
            invalid = [f for f in lowered if f not in ALLOWED_HANDLING_FLAGS]
            if invalid:
                raise OrderLifecycleError(
                    f"Invalid handling flags: {invalid}. Allowed flags are: {sorted(list(ALLOWED_HANDLING_FLAGS))}",
                    code="INVALID_HANDLING_FLAGS",
                    status_code=422,
                )

    def create_order(
        self,
        db: Session,
        farmer_id: str,
        payload: OrderCreate,
    ) -> CargoOrder:
        """Create a new cargo order and log an audit event."""
        self.validate_order_fields(
            weight_kg=payload.weight_kg,
            quantity=payload.quantity,
            pickup_lat=payload.pickup.latitude,
            pickup_lon=payload.pickup.longitude,
            dropoff_lat=payload.dropoff.latitude,
            dropoff_lon=payload.dropoff.longitude,
            deadline=payload.deadline,
            handling_flags=payload.handling,
        )

        # Ensure farmer profile exists
        farmer = db.query(FarmerProfile).filter(FarmerProfile.user_id == farmer_id).first()
        if not farmer:
            farmer = FarmerProfile(user_id=farmer_id, district=payload.pickup.label)
            db.add(farmer)
            db.flush()

        # Normalize handling flags
        normalized_handling = [f.strip().lower() for f in (payload.handling or []) if f.strip()]

        # Ensure deadline is timezone-aware
        dl = payload.deadline if payload.deadline.tzinfo is not None else payload.deadline.replace(tzinfo=timezone.utc)

        order = CargoOrder(
            farmer_id=farmer_id,
            cargo_type=payload.cargo_type,
            quantity=payload.quantity,
            unit=payload.unit,
            weight_kg=payload.weight_kg,
            volume_m3=payload.volume_m3,
            pickup_label=payload.pickup.label,
            pickup_lat=payload.pickup.latitude,
            pickup_lon=payload.pickup.longitude,
            dropoff_label=payload.dropoff.label,
            dropoff_lat=payload.dropoff.latitude,
            dropoff_lon=payload.dropoff.longitude,
            deadline=dl,
            handling_flags=normalized_handling,
            language=payload.language or "en",
            status="PENDING_MATCHING",
        )
        db.add(order)
        db.flush()

        audit = AuditEvent(
            actor_id=farmer_id,
            entity_type="ORDER",
            entity_id=order.id,
            action="CREATE_ORDER",
            payload_json={
                "cargo_type": order.cargo_type,
                "weight_kg": order.weight_kg,
                "pickup": order.pickup_label,
                "dropoff": order.dropoff_label,
            }
        )
        db.add(audit)
        db.commit()
        db.refresh(order)
        return order

    def update_order(
        self,
        db: Session,
        order: CargoOrder,
        payload: OrderUpdate,
        actor_id: str,
    ) -> CargoOrder:
        """
        Safely update an order.
        Strictly rejects edits if the order is CONFIRMED, IN_TRANSIT, DELIVERED, or CANCELLED with HTTP 409.
        Does not allow unrestricted status edits via this method.
        """
        if order.status in LOCKED_ORDER_STATUSES:
            raise OrderLifecycleError(
                f"Cannot modify order {order.id}: order is in locked state '{order.status}'.",
                code="ORDER_LOCKED",
                status_code=409,
            )

        update_dict = payload.model_dump(exclude_unset=True)

        # Disallow any arbitrary status modification via PATCH /orders
        update_dict.pop("status", None)

        if not update_dict:
            return order

        # Validate updating fields
        self.validate_order_fields(
            weight_kg=update_dict.get("weight_kg"),
            quantity=update_dict.get("quantity"),
            pickup_lat=payload.pickup.latitude if payload.pickup else None,
            pickup_lon=payload.pickup.longitude if payload.pickup else None,
            dropoff_lat=payload.dropoff.latitude if payload.dropoff else None,
            dropoff_lon=payload.dropoff.longitude if payload.dropoff else None,
            deadline=payload.deadline if payload.deadline else None,
            handling_flags=payload.handling if payload.handling else None,
        )

        for key, value in update_dict.items():
            if key == "pickup" and payload.pickup:
                order.pickup_label = payload.pickup.label
                order.pickup_lat = payload.pickup.latitude
                order.pickup_lon = payload.pickup.longitude
            elif key == "dropoff" and payload.dropoff:
                order.dropoff_label = payload.dropoff.label
                order.dropoff_lat = payload.dropoff.latitude
                order.dropoff_lon = payload.dropoff.longitude
            elif key == "handling" and payload.handling is not None:
                order.handling_flags = [f.strip().lower() for f in payload.handling if f.strip()]
            elif key == "deadline" and payload.deadline is not None:
                order.deadline = payload.deadline if payload.deadline.tzinfo is not None else payload.deadline.replace(tzinfo=timezone.utc)
            elif hasattr(order, key):
                setattr(order, key, value)

        audit = AuditEvent(
            actor_id=actor_id,
            entity_type="ORDER",
            entity_id=order.id,
            action="UPDATE_ORDER",
            payload_json={k: str(v) for k, v in update_dict.items() if k not in ["pickup", "dropoff"]}
        )
        db.add(audit)
        db.commit()
        db.refresh(order)
        return order


order_service = OrderService()


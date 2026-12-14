import uuid
import secrets
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, Optional, List, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import select

from app.core.logging import logger
from app.models.booking import Booking
from app.models.offer import Offer
from app.models.order import CargoOrder
from app.models.vehicle import Vehicle
from app.models.trip import DriverTrip
from app.models.trip_event import TripEvent, AuditEvent
from app.models.match import Match
from app.services.pricing_service import pricing_service


class BookingStateError(Exception):
    """Raised on invalid state transitions, race conditions, or missing approvals."""
    def __init__(self, message: str, code: str = "INVALID_STATE_TRANSITION", status_code: int = 409):
        super().__init__(message)
        self.message = message
        self.code = code
        self.status_code = status_code


# Allowed state transitions for Order / Booking lifecycle
VALID_BOOKING_TRANSITIONS: Dict[str, List[str]] = {
    "DRAFT": ["PENDING_CONFIRMATION", "PENDING_MATCHING", "OFFER_SENT", "CANCELLED"],
    "PENDING_CONFIRMATION": ["PENDING_MATCHING", "OFFER_SENT", "CANCELLED"],
    "PENDING_MATCHING": ["MATCHES_AVAILABLE", "NO_MATCH_FOUND", "CANCELLED"],
    "MATCHES_AVAILABLE": ["OFFER_SENT", "CANCELLED", "PENDING_MATCHING"],
    "OFFER_SENT": ["DRIVER_ACCEPTED", "DRIVER_REJECTED", "EXPIRED", "CANCELLED"],
    "DRIVER_ACCEPTED": ["CONFIRMED", "CANCELLED", "REASSIGNMENT_PENDING"],
    "DRIVER_REJECTED": ["REASSIGNMENT_PENDING", "OFFER_SENT", "CANCELLED"],
    "CONFIRMED": ["PICKUP_IN_PROGRESS", "DELAY_REPORTED", "CANCELLED", "REASSIGNMENT_PENDING"],
    "PICKUP_IN_PROGRESS": ["PICKED_UP", "DELAY_REPORTED", "CANCELLED", "REASSIGNMENT_PENDING"],
    "PICKED_UP": ["IN_TRANSIT", "DELAY_REPORTED", "CANCELLED", "REASSIGNMENT_PENDING"],
    "IN_TRANSIT": ["DELIVERED", "DELAY_REPORTED", "CANCELLED", "REASSIGNMENT_PENDING"],
    "DELAY_REPORTED": ["PICKUP_IN_PROGRESS", "PICKED_UP", "IN_TRANSIT", "REASSIGNMENT_PENDING", "REASSIGNED", "CANCELLED"],
    "REASSIGNMENT_PENDING": ["REASSIGNED", "OFFER_SENT", "CANCELLED"],
    "REASSIGNED": ["OFFER_SENT", "CONFIRMED", "CANCELLED"],
    "EXPIRED": ["OFFER_SENT", "CANCELLED"],
    "DELIVERED": [],
    "CANCELLED": [],
}


class BookingService:

    def create_offer(
        self,
        db: Session,
        order_id: str,
        driver_id: str,
        vehicle_id: str,
        offered_price_lkr: float,
        match_id: Optional[str] = None,
        pricing_breakdown: Optional[Dict[str, Any]] = None,
        expires_in_minutes: int = 30,
        actor_id: Optional[str] = None,
    ) -> Offer:
        """Create a pending driver offer, snapshot pricing breakdown, set expiry, and advance order state to OFFER_SENT."""
        order = db.query(CargoOrder).filter(CargoOrder.id == order_id).with_for_update().first()
        if not order:
            raise BookingStateError(f"Cargo order {order_id} not found", code="ORDER_NOT_FOUND", status_code=404)

        if order.status in ["CONFIRMED", "PICKUP_IN_PROGRESS", "PICKED_UP", "IN_TRANSIT", "DELIVERED", "CANCELLED"]:
            raise BookingStateError(
                f"Cannot create offer for order {order_id} in state '{order.status}'",
                code="ORDER_LOCKED",
                status_code=409,
            )

        now = datetime.now(timezone.utc)
        expires_at = now + timedelta(minutes=expires_in_minutes)

        # Snapshot pricing breakdown if not provided
        if not pricing_breakdown:
            vehicle = db.query(Vehicle).filter(Vehicle.id == vehicle_id).first()
            km_l = vehicle.km_per_litre if vehicle else 10.0
            pricing_breakdown = pricing_service.calculate_price_breakdown(
                extra_distance_km=15.0,
                extra_minutes=20.0,
                km_per_litre=km_l,
                weight_kg=order.weight_kg,
            )

        offer = Offer(
            order_id=order_id,
            match_id=match_id,
            driver_id=driver_id,
            vehicle_id=vehicle_id,
            offered_price_lkr=offered_price_lkr,
            pricing_breakdown_json=pricing_breakdown,
            status="PENDING",
            created_at=now,
            expires_at=expires_at,
        )
        db.add(offer)

        order.status = "OFFER_SENT"
        db.flush()

        audit = AuditEvent(
            actor_id=actor_id or order.farmer_id,
            entity_type="OFFER",
            entity_id=offer.id,
            action="CREATE_OFFER",
            payload_json={
                "order_id": order_id,
                "driver_id": driver_id,
                "price_lkr": offered_price_lkr,
                "expires_at": expires_at.isoformat(),
            }
        )
        db.add(audit)

        db.commit()
        db.refresh(offer)
        return offer

    def record_driver_response(
        self,
        db: Session,
        offer_id: str,
        driver_id: str,
        accept: bool,
        rejection_reason: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Record driver's response to an offer idempotently.
        Rejects expired offers (now > expires_at).
        If accepted, marks offer ACCEPTED and moves order to DRIVER_ACCEPTED.
        If rejected, marks offer REJECTED and order to DRIVER_REJECTED.
        """
        offer = db.query(Offer).filter(Offer.id == offer_id).with_for_update().first()
        if not offer:
            raise BookingStateError(f"Offer {offer_id} not found", code="OFFER_NOT_FOUND", status_code=404)

        if offer.driver_id != driver_id:
            raise BookingStateError("Offer was not assigned to this driver", code="UNAUTHORIZED_DRIVER", status_code=403)

        # Idempotency check: if already processed, return existing state safely
        if offer.status in ["ACCEPTED", "REJECTED"]:
            return {
                "offer_id": offer.id,
                "status": offer.status,
                "already_processed": True,
                "message": f"Offer was already {offer.status.lower()}"
            }

        now = datetime.now(timezone.utc)

        # Expiry validation
        if offer.expires_at is not None:
            exp = offer.expires_at if offer.expires_at.tzinfo is not None else offer.expires_at.replace(tzinfo=timezone.utc)
            if now > exp:
                offer.status = "EXPIRED"
                db.commit()
                raise BookingStateError(
                    f"Offer {offer_id} expired on {exp.isoformat()} and can no longer be accepted",
                    code="OFFER_EXPIRED",
                    status_code=409,
                )

        order = db.query(CargoOrder).filter(CargoOrder.id == offer.order_id).with_for_update().first()
        offer.responded_at = now

        if accept:
            offer.status = "ACCEPTED"
            if order:
                order.status = "DRIVER_ACCEPTED"
        else:
            offer.status = "REJECTED"
            offer.rejection_reason = rejection_reason or "Driver declined offer"
            if order:
                order.status = "DRIVER_REJECTED"

        audit = AuditEvent(
            actor_id=driver_id,
            entity_type="OFFER",
            entity_id=offer.id,
            action="OFFER_RESPONSE",
            payload_json={
                "accept": accept,
                "status": offer.status,
                "rejection_reason": offer.rejection_reason,
            }
        )
        db.add(audit)

        db.commit()
        db.refresh(offer)
        return {
            "offer_id": offer.id,
            "status": offer.status,
            "already_processed": False,
            "message": "Response recorded successfully"
        }

    def confirm_booking(
        self,
        db: Session,
        order_id: str,
        driver_id: str,
        vehicle_id: str,
        quoted_price_lkr: float,
        match_id: Optional[str] = None,
        pricing_breakdown: Optional[Dict[str, Any]] = None,
        farmer_approved: bool = True,
        driver_approved: bool = True,
    ) -> Booking:
        """
        Confirm booking under strict transactional safety:
        1. Both farmer and driver approvals are strictly required.
        2. Prevent duplicate active bookings for the same order (concurrency safety).
        3. Row lock on Vehicle (with_for_update()) to prevent double booking.
        4. Verify spare capacity is still available before deduction.
        5. Snapshot pricing breakdown.
        6. Generate unique confirmation code LM-XXXXXX and record TripEvent + AuditEvent.
        """
        if not (farmer_approved and driver_approved):
            raise BookingStateError(
                "Booking cannot be confirmed without both farmer and driver approvals",
                code="APPROVALS_REQUIRED",
                status_code=409,
            )

        order = db.query(CargoOrder).filter(CargoOrder.id == order_id).with_for_update().first()
        if not order:
            raise BookingStateError(f"Cargo order {order_id} not found", code="ORDER_NOT_FOUND", status_code=404)

        # Check for active existing bookings on this order
        active_booking = (
            db.query(Booking)
            .filter(
                Booking.order_id == order_id,
                Booking.status.in_(["CONFIRMED", "PICKUP_IN_PROGRESS", "PICKED_UP", "IN_TRANSIT"])
            )
            .first()
        )
        if active_booking:
            raise BookingStateError(
                f"Order {order_id} already has an active booking ({active_booking.id}) in status '{active_booking.status}'",
                code="ORDER_ALREADY_BOOKED",
                status_code=409,
            )

        # Row lock on Vehicle to eliminate race condition
        vehicle = (
            db.query(Vehicle)
            .filter(Vehicle.id == vehicle_id)
            .with_for_update()
            .first()
        )
        if not vehicle:
            raise BookingStateError(f"Vehicle {vehicle_id} not found", code="VEHICLE_NOT_FOUND", status_code=404)

        if vehicle.available_capacity_kg < order.weight_kg:
            raise BookingStateError(
                f"Double-booking race prevented: Vehicle {vehicle_id} only has "
                f"{vehicle.available_capacity_kg} kg available, order requires {order.weight_kg} kg",
                code="INSUFFICIENT_CAPACITY",
                status_code=409,
            )

        # Deduct capacity safely
        vehicle.available_capacity_kg -= order.weight_kg

        # Snapshot pricing breakdown
        if not pricing_breakdown:
            pricing_breakdown = pricing_service.calculate_price_breakdown(
                extra_distance_km=15.0,
                extra_minutes=20.0,
                km_per_litre=vehicle.km_per_litre,
                weight_kg=order.weight_kg,
            )

        now = datetime.now(timezone.utc)
        code = f"LM-{secrets.token_hex(3).upper()}"

        booking = Booking(
            order_id=order_id,
            match_id=match_id,
            driver_id=driver_id,
            vehicle_id=vehicle_id,
            quoted_price_lkr=quoted_price_lkr,
            pricing_breakdown_json=pricing_breakdown,
            confirmation_code=code,
            farmer_approved=farmer_approved,
            driver_approved=driver_approved,
            status="CONFIRMED",
            accepted_at=now,
            confirmed_at=now,
        )
        db.add(booking)
        order.status = "CONFIRMED"

        db.flush()

        # Log immutable TripEvent
        event = TripEvent(
            booking_id=booking.id,
            event_type="CONFIRMED",
            message=f"Booking confirmed. Code {code}. Reserved {order.weight_kg} kg capacity.",
            location=order.pickup_label,
        )
        db.add(event)

        # Log AuditEvent
        audit = AuditEvent(
            actor_id=driver_id,
            entity_type="BOOKING",
            entity_id=booking.id,
            action="CONFIRM_BOOKING",
            payload_json={
                "order_id": order_id,
                "vehicle_id": vehicle_id,
                "price_lkr": float(quoted_price_lkr),
                "confirmation_code": code
            }
        )
        db.add(audit)

        db.commit()
        db.refresh(booking)
        return booking

    def update_booking_status(
        self,
        db: Session,
        booking_id: str,
        new_status: str,
        location: Optional[str] = None,
        note: Optional[str] = None,
        actor_id: Optional[str] = None,
    ) -> Booking:
        """Enforce strict status transitions according to state machine."""
        booking = db.query(Booking).filter(Booking.id == booking_id).with_for_update().first()
        if not booking:
            raise BookingStateError(f"Booking {booking_id} not found", code="BOOKING_NOT_FOUND", status_code=404)

        allowed = VALID_BOOKING_TRANSITIONS.get(booking.status, [])
        if new_status not in allowed:
            raise BookingStateError(
                f"Invalid state transition: cannot move booking from '{booking.status}' to '{new_status}'. "
                f"Allowed transitions: {allowed}",
                code="INVALID_STATE_TRANSITION",
                status_code=409,
            )

        order = db.query(CargoOrder).filter(CargoOrder.id == booking.order_id).with_for_update().first()

        # If delivered or cancelled, release reserved vehicle capacity
        if new_status in ["DELIVERED", "CANCELLED"]:
            vehicle = db.query(Vehicle).filter(Vehicle.id == booking.vehicle_id).with_for_update().first()
            if vehicle and order:
                vehicle.available_capacity_kg = min(
                    vehicle.max_capacity_kg,
                    vehicle.available_capacity_kg + order.weight_kg
                )

        booking.status = new_status
        if order:
            order.status = new_status

        msg = f"Status updated to {new_status}"
        if note:
            msg += f" - {note}"

        event = TripEvent(
            booking_id=booking.id,
            event_type="STATUS_CHANGE",
            message=msg,
            location=location or (order.pickup_label if order else None),
        )
        db.add(event)

        audit = AuditEvent(
            actor_id=actor_id or booking.driver_id,
            entity_type="BOOKING",
            entity_id=booking.id,
            action="UPDATE_STATUS",
            payload_json={
                "previous_status": booking.status,
                "new_status": new_status,
                "location": location,
            }
        )
        db.add(audit)

        db.commit()
        db.refresh(booking)
        return booking

    def report_delay(
        self,
        db: Session,
        booking_id: str,
        delay_minutes: float,
        reason: str,
        revised_eta: Optional[datetime] = None,
        location: Optional[str] = None,
        actor_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Record delay event in TripEvent & AuditEvent.
        Re-evaluate feasibility against the order's deadline.
        If revised ETA breaches order deadline:
          - Automatically transition booking to REASSIGNMENT_PENDING
          - Release vehicle capacity
          - Propose next eligible candidate
        """
        booking = db.query(Booking).filter(Booking.id == booking_id).with_for_update().first()
        if not booking:
            raise BookingStateError(f"Booking {booking_id} not found", code="BOOKING_NOT_FOUND", status_code=404)

        order = db.query(CargoOrder).filter(CargoOrder.id == booking.order_id).with_for_update().first()
        if not order:
            raise BookingStateError("Associated order not found", code="ORDER_NOT_FOUND", status_code=404)

        now = datetime.now(timezone.utc)

        # Calculate revised ETA if not provided
        if revised_eta is None:
            revised_eta = now + timedelta(minutes=delay_minutes + 60.0)

        rev_eta = revised_eta if revised_eta.tzinfo is not None else revised_eta.replace(tzinfo=timezone.utc)
        order_deadline = order.deadline if order.deadline.tzinfo is not None else order.deadline.replace(tzinfo=timezone.utc)

        deadline_breached = rev_eta > order_deadline
        reassignment_recommended = deadline_breached or (delay_minutes > 30.0)

        # Log delay TripEvent
        msg = f"Delay reported: {delay_minutes:.1f} minutes. Reason: {reason}. Revised ETA: {rev_eta.isoformat()}"
        event = TripEvent(
            booking_id=booking.id,
            event_type="DELAY_REPORTED",
            message=msg,
            location=location,
        )
        db.add(event)

        next_candidate = None

        if deadline_breached:
            # Automatic transition to REASSIGNMENT_PENDING due to SLA / deadline breach
            booking.status = "REASSIGNMENT_PENDING"
            order.status = "REASSIGNMENT_PENDING"

            # Safely release previous vehicle capacity
            vehicle = db.query(Vehicle).filter(Vehicle.id == booking.vehicle_id).with_for_update().first()
            if vehicle:
                vehicle.available_capacity_kg = min(
                    vehicle.max_capacity_kg,
                    vehicle.available_capacity_kg + order.weight_kg
                )

            reassign_event = TripEvent(
                booking_id=booking.id,
                event_type="DEADLINE_BREACH_REASSIGNMENT",
                message=(
                    f"Revised ETA ({rev_eta.strftime('%Y-%m-%d %H:%M')}) breaches delivery deadline "
                    f"({order_deadline.strftime('%Y-%m-%d %H:%M')}). Reassignment pending."
                ),
                location=location,
            )
            db.add(reassign_event)

            # Query next eligible match candidate (excluding this trip/driver)
            next_match = (
                db.query(Match)
                .filter(
                    Match.order_id == order.id,
                    Match.eligible == True,
                    Match.id != booking.match_id,
                )
                .order_by(Match.rank.asc())
                .first()
            )
            if next_match:
                next_candidate = {
                    "match_id": next_match.id,
                    "driver_trip_id": next_match.driver_trip_id,
                    "score": next_match.score,
                    "detour_km": next_match.detour_km,
                    "estimated_price_lkr": float(next_match.estimated_price_lkr),
                }
        else:
            booking.status = "DELAY_REPORTED"
            order.status = "DELAY_REPORTED"

        audit = AuditEvent(
            actor_id=actor_id or booking.driver_id,
            entity_type="BOOKING",
            entity_id=booking.id,
            action="REPORT_DELAY",
            payload_json={
                "delay_minutes": delay_minutes,
                "reason": reason,
                "revised_eta": rev_eta.isoformat(),
                "deadline_breached": deadline_breached,
                "new_status": booking.status,
            }
        )
        db.add(audit)

        db.commit()
        db.refresh(booking)

        return {
            "booking_id": booking.id,
            "status": booking.status,
            "delay_minutes": delay_minutes,
            "reason": reason,
            "revised_eta": rev_eta.isoformat(),
            "deadline_breached": deadline_breached,
            "reassignment_recommended": reassignment_recommended,
            "next_candidate": next_candidate,
            "message": "Delay logged to trip timeline." if not deadline_breached else "Deadline breached: booking set to REASSIGNMENT_PENDING."
        }

    def request_reassignment(
        self,
        db: Session,
        booking_id: str,
        actor_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Cancel existing booking allocation, restore vehicle capacity,
        and propose the next best candidate from ranked matches.
        """
        booking = db.query(Booking).filter(Booking.id == booking_id).with_for_update().first()
        if not booking:
            raise BookingStateError(f"Booking {booking_id} not found", code="BOOKING_NOT_FOUND", status_code=404)

        order = db.query(CargoOrder).filter(CargoOrder.id == booking.order_id).with_for_update().first()
        if not order:
            raise BookingStateError("Associated order not found", code="ORDER_NOT_FOUND", status_code=404)

        # Release capacity back to driver's vehicle
        vehicle = db.query(Vehicle).filter(Vehicle.id == booking.vehicle_id).with_for_update().first()
        if vehicle:
            vehicle.available_capacity_kg = min(
                vehicle.max_capacity_kg,
                vehicle.available_capacity_kg + order.weight_kg
            )

        booking.status = "REASSIGNMENT_PENDING"
        order.status = "REASSIGNMENT_PENDING"

        event = TripEvent(
            booking_id=booking.id,
            event_type="REASSIGNMENT_REQUESTED",
            message="Reassignment requested. Released previous vehicle capacity.",
        )
        db.add(event)

        audit = AuditEvent(
            actor_id=actor_id or booking.driver_id,
            entity_type="BOOKING",
            entity_id=booking.id,
            action="REQUEST_REASSIGNMENT",
            payload_json={"order_id": order.id, "previous_vehicle_id": booking.vehicle_id}
        )
        db.add(audit)

        # Find next eligible candidate (excluding previous match)
        next_match = (
            db.query(Match)
            .filter(
                Match.order_id == order.id,
                Match.eligible == True,
                Match.id != booking.match_id
            )
            .order_by(Match.rank.asc())
            .first()
        )

        db.commit()

        return {
            "booking_id": booking.id,
            "order_id": order.id,
            "status": "REASSIGNMENT_PENDING",
            "next_candidate_available": next_match is not None,
            "next_candidate_match_id": next_match.id if next_match else None,
            "next_candidate_trip_id": next_match.driver_trip_id if next_match else None,
            "next_candidate_score": next_match.score if next_match else None,
            "next_candidate_price_lkr": float(next_match.estimated_price_lkr) if next_match else None,
        }


booking_service = BookingService()

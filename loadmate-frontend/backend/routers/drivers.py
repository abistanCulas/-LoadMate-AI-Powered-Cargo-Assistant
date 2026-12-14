"""
Driver Profile & Route Management Router
"""

from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from backend.database import get_db
from backend.models import DriverProfile, DriverRoute, Order, TrackingEvent, MatchProposal
from backend.schemas import DriverProfileResponse, DriverRouteCreate, DriverRouteResponse, DriverActionRequest
from backend.telegram_bot import send_booking_confirmation
from backend.ai_agent import LangGraphAgentWorkflow

router = APIRouter(prefix="/drivers", tags=["Drivers"])

@router.get("/", response_model=List[DriverProfileResponse])
def list_drivers(db: Session = Depends(get_db)):
    return db.query(DriverProfile).all()

@router.get("/{driver_id}", response_model=DriverProfileResponse)
def get_driver_profile(driver_id: str, db: Session = Depends(get_db)):
    driver = db.query(DriverProfile).filter(
        (DriverProfile.id == driver_id) | (DriverProfile.user_id == driver_id)
    ).first()
    if not driver:
        raise HTTPException(status_code=404, detail="Driver profile not found")
    return driver

@router.post("/{driver_id}/routes", response_model=DriverRouteResponse)
def add_driver_route(driver_id: str, payload: DriverRouteCreate, db: Session = Depends(get_db)):
    driver = db.query(DriverProfile).filter(
        (DriverProfile.id == driver_id) | (DriverProfile.user_id == driver_id)
    ).first()
    if not driver:
        raise HTTPException(status_code=404, detail="Driver not found")

    route = DriverRoute(
        driver_id=driver.id,
        origin_name=payload.origin_name,
        origin_lat=payload.origin_lat,
        origin_lng=payload.origin_lng,
        destination_name=payload.destination_name,
        destination_lat=payload.destination_lat,
        destination_lng=payload.destination_lng,
        max_detour_km=payload.max_detour_km or 30.0,
        is_active=True
    )
    db.add(route)
    db.commit()
    db.refresh(route)
    return route

@router.post("/action")
def driver_respond_to_order(payload: DriverActionRequest, db: Session = Depends(get_db)):
    """
    Handles driver accepting or rejecting a cargo order.
    On Accept: deducts capacity, assigns driver, sets order to Accepted, creates tracking event.
    On Reject: triggers LangGraph loop to find and dispatch to next available driver.
    """
    order = db.query(Order).filter((Order.id == payload.order_id) | (Order.order_code == payload.order_id)).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    driver = db.query(DriverProfile).filter(
        (DriverProfile.id == payload.driver_id) | (DriverProfile.user_id == payload.driver_id)
    ).first()
    if not driver:
        raise HTTPException(status_code=404, detail="Driver not found")

    if payload.action.lower() == "accept":
        # Deduct available capacity
        if driver.current_capacity_kg >= order.weight_kg:
            driver.current_capacity_kg -= order.weight_kg
        else:
            driver.current_capacity_kg = 0.0

        order.assigned_driver_id = driver.id
        order.status = "Accepted"

        # Record milestone
        event = TrackingEvent(
            order_id=order.id,
            status="Driver Matched",
            description=f"Driver {driver.user.name if driver.user else 'Assigned'} ({driver.vehicle_number}) accepted the order.",
            lat=driver.current_lat,
            lng=driver.current_lng,
            timestamp=datetime.utcnow()
        )
        db.add(event)
        db.commit()

        # Send Telegram booking confirmation
        if driver.telegram_chat_id:
            send_booking_confirmation(
                chat_id=driver.telegram_chat_id,
                order_code=order.order_code,
                driver_name=driver.user.name if driver.user else "Assigned Driver",
                vehicle_number=driver.vehicle_number
            )

        return {
            "status": "success",
            "action": "accepted",
            "order_status": order.status,
            "driver_remaining_capacity_kg": driver.current_capacity_kg,
            "message": "Order accepted successfully."
        }
    else:
        # Rejection handling via LangGraph agent loop
        # Mark proposal rejected
        prop = db.query(MatchProposal).filter(
            MatchProposal.order_id == order.id,
            MatchProposal.driver_id == driver.id
        ).first()
        if prop:
            prop.status = "Rejected"
            prop.rejection_reason = payload.reason or "Driver unavailable"

        # Search for alternative drivers
        all_other_drivers = db.query(DriverProfile).filter(
            DriverProfile.id != driver.id,
            DriverProfile.is_online == True
        ).all()

        rematch_response = LangGraphAgentWorkflow.loop_handle_response(
            action="reject",
            evaluated_matches=[{"driver_name": d.vehicle_number, "driver_id": d.id} for d in all_other_drivers],
            current_index=0
        )

        db.commit()
        return {
            "status": "rejected",
            "action": "rejected",
            "workflow_result": rematch_response
        }

@router.patch("/{driver_id}/online")
def toggle_driver_online(driver_id: str, is_online: bool, db: Session = Depends(get_db)):
    driver = db.query(DriverProfile).filter(
        (DriverProfile.id == driver_id) | (DriverProfile.user_id == driver_id)
    ).first()
    if not driver:
        raise HTTPException(status_code=404, detail="Driver not found")

    driver.is_online = is_online
    db.commit()
    return {"driver_id": driver.id, "is_online": driver.is_online}

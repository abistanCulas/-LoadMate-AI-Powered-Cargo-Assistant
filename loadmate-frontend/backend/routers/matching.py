"""
Vehicle Matching & Pricing Engine Router
"""

from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from backend.database import get_db
from backend.models import Order, DriverProfile, MatchProposal
from backend.schemas import MatchResult, PricingEstimateRequest, PricingEstimateResponse
from backend.matching import find_best_matches
from backend.pricing import calculate_smart_price
from backend.telegram_bot import send_driver_load_alert

router = APIRouter(prefix="/matching", tags=["Matching & Pricing"])

@router.get("/find/{order_id}", response_model=List[MatchResult])
def match_drivers_for_order(order_id: str, db: Session = Depends(get_db)):
    order = db.query(Order).filter((Order.id == order_id) | (Order.order_code == order_id)).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    drivers = db.query(DriverProfile).filter(DriverProfile.is_online == True).all()
    results = find_best_matches(order, drivers)
    return results

@router.post("/pricing-estimate", response_model=PricingEstimateResponse)
def estimate_pricing(payload: PricingEstimateRequest):
    price_data = calculate_smart_price(
        pickup_name=payload.pickup_location,
        destination_name=payload.destination_location,
        weight_kg=payload.weight_kg,
        detour_km=payload.detour_km or 0.0
    )
    return {
        "base_fare_lkr": price_data["base_fare_lkr"],
        "distance_km": price_data["distance_km"],
        "distance_cost_lkr": price_data["distance_cost_lkr"],
        "weight_cost_lkr": price_data["weight_cost_lkr"],
        "detour_cost_lkr": price_data["detour_cost_lkr"],
        "total_price_lkr": price_data["total_price_lkr"],
        "estimated_duration_mins": price_data["duration_mins"]
    }

@router.post("/dispatch-proposal/{order_id}/{driver_id}")
def dispatch_match_proposal(order_id: str, driver_id: str, db: Session = Depends(get_db)):
    order = db.query(Order).filter((Order.id == order_id) | (Order.order_code == order_id)).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    driver = db.query(DriverProfile).filter(DriverProfile.id == driver_id).first()
    if not driver:
        raise HTTPException(status_code=404, detail="Driver not found")

    order.status = "Matched"

    proposal = MatchProposal(
        order_id=order.id,
        driver_id=driver.id,
        score=88.5,
        proposed_price_lkr=order.price_lkr,
        detour_km=order.detour_km,
        status="Proposed"
    )
    db.add(proposal)
    db.commit()

    # Dispatch to Telegram Bot
    telegram_res = {}
    if driver.telegram_chat_id:
        telegram_res = send_driver_load_alert(
            chat_id=driver.telegram_chat_id,
            order={
                "id": order.id,
                "order_code": order.order_code,
                "cargo_type": order.cargo_type,
                "weight_kg": order.weight_kg,
                "pickup_location": order.pickup_location,
                "destination_location": order.destination_location,
                "deadline": order.deadline
            },
            driver_earnings_lkr=order.price_lkr * 0.95,
            detour_km=order.detour_km
        )

    return {
        "status": "dispatched",
        "order_id": order.id,
        "driver_id": driver.id,
        "telegram_dispatch": telegram_res
    }

"""
Farmer Cargo Orders Router
"""

import random
from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from backend.database import get_db
from backend.models import Order, User, TrackingEvent
from backend.schemas import OrderCreate, OrderResponse
from backend.osrm_service import resolve_location, get_route_osrm
from backend.pricing import calculate_smart_price

router = APIRouter(prefix="/orders", tags=["Orders"])

@router.post("/", response_model=OrderResponse)
def create_cargo_order(payload: OrderCreate, db: Session = Depends(get_db)):
    # Find or use fallback demo farmer
    farmer = None
    if payload.farmer_id:
        farmer = db.query(User).filter(User.id == payload.farmer_id).first()
    if not farmer:
        farmer = db.query(User).filter(User.role == "farmer").first()
    if not farmer:
        farmer = User(
            name="Demo Farmer",
            email="farmer@loadmate.lk",
            phone="0771234567",
            role="farmer",
            language="Tamil"
        )
        db.add(farmer)
        db.commit()
        db.refresh(farmer)

    # Resolve coordinates
    p_lat, p_lng = payload.pickup_lat, payload.pickup_lng
    if not p_lat or not p_lng:
        coords = resolve_location(payload.pickup_location)
        p_lat, p_lng = coords[0], coords[1]

    d_lat, d_lng = payload.destination_lat, payload.destination_lng
    if not d_lat or not d_lng:
        coords = resolve_location(payload.destination_location)
        d_lat, d_lng = coords[0], coords[1]

    # Calculate real road distance and smart price
    route_calc = get_route_osrm((p_lat, p_lng), (d_lat, d_lng))
    distance_km = route_calc["distance_km"]

    price_info = calculate_smart_price(
        pickup_name=payload.pickup_location,
        destination_name=payload.destination_location,
        weight_kg=payload.weight_kg
    )

    code = f"LM{random.randint(1030, 9999)}"

    order = Order(
        order_code=code,
        farmer_id=farmer.id,
        cargo_type=payload.cargo_type,
        quantity=payload.quantity,
        unit=payload.unit,
        weight_kg=payload.weight_kg,
        pickup_location=payload.pickup_location,
        pickup_lat=p_lat,
        pickup_lng=p_lng,
        destination_location=payload.destination_location,
        destination_lat=d_lat,
        destination_lng=d_lng,
        deadline=payload.deadline,
        status="Pending",
        distance_km=distance_km,
        detour_km=0.0,
        price_lkr=price_info["total_price_lkr"],
        notes=payload.notes
    )
    db.add(order)
    db.commit()
    db.refresh(order)

    # Create initial tracking milestone
    initial_event = TrackingEvent(
        order_id=order.id,
        status="Order Created",
        description=f"Cargo order #{order.order_code} validated and published to driver matching network.",
        lat=p_lat,
        lng=p_lng,
        timestamp=datetime.utcnow()
    )
    db.add(initial_event)
    db.commit()

    return order

@router.get("/", response_model=List[OrderResponse])
def list_orders(
    farmer_id: Optional[str] = None,
    status: Optional[str] = None,
    db: Session = Depends(get_db)
):
    query = db.query(Order)
    if farmer_id:
        query = query.filter(Order.farmer_id == farmer_id)
    if status:
        query = query.filter(Order.status == status)
    return query.order_by(Order.created_at.desc()).all()

@router.get("/{order_id}", response_model=OrderResponse)
def get_order_detail(order_id: str, db: Session = Depends(get_db)):
    order = db.query(Order).filter((Order.id == order_id) | (Order.order_code == order_id)).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return order

@router.patch("/{order_id}/status", response_model=OrderResponse)
def update_order_status(
    order_id: str,
    new_status: str = Query(..., regex="^(Pending|Matched|Accepted|In Transit|Completed|Cancelled)$"),
    db: Session = Depends(get_db)
):
    order = db.query(Order).filter((Order.id == order_id) | (Order.order_code == order_id)).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    order.status = new_status
    
    # Add tracking milestone
    event = TrackingEvent(
        order_id=order.id,
        status=new_status,
        description=f"Order status changed to {new_status}.",
        timestamp=datetime.utcnow()
    )
    db.add(event)
    db.commit()
    db.refresh(order)
    return order

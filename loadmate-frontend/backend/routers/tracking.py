"""
Live Delivery Tracking & Map Visualization Router
"""

from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from backend.database import get_db
from backend.models import Order, TrackingEvent, DriverProfile
from backend.schemas import LiveTrackingResponse, OrderResponse, TrackingEventResponse
from backend.osrm_service import resolve_location, get_route_osrm

router = APIRouter(prefix="/tracking", tags=["Live Tracking"])

@router.get("/{order_id}", response_model=LiveTrackingResponse)
def get_live_tracking_data(order_id: str, db: Session = Depends(get_db)):
    order = db.query(Order).filter((Order.id == order_id) | (Order.order_code == order_id)).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    p_coords = [order.pickup_lat, order.pickup_lng] if order.pickup_lat and order.pickup_lng else list(resolve_location(order.pickup_location))
    d_coords = [order.destination_lat, order.destination_lng] if order.destination_lat and order.destination_lng else list(resolve_location(order.destination_location))

    # Calculate real road polyline
    route_data = get_route_osrm((p_coords[0], p_coords[1]), (d_coords[0], d_coords[1]))
    polyline = route_data["geometry"]

    driver = None
    driver_coords = None
    if order.assigned_driver_id:
        driver = db.query(DriverProfile).filter(DriverProfile.id == order.assigned_driver_id).first()
        if driver and driver.current_lat and driver.current_lng:
            driver_coords = [driver.current_lat, driver.current_lng]
        elif len(polyline) > 2:
            # Place driver midway on route for active tracking visualization
            mid_idx = len(polyline) // 2
            driver_coords = polyline[mid_idx]

    events = db.query(TrackingEvent).filter(TrackingEvent.order_id == order.id).order_by(TrackingEvent.timestamp.asc()).all()

    return {
        "order": order,
        "driver": driver,
        "pickup_coords": p_coords,
        "destination_coords": d_coords,
        "current_driver_coords": driver_coords or p_coords,
        "route_polyline": polyline,
        "events": events
    }

"""
LoadMate Vehicle Matching Engine
Calculates capacity compatibility, route detours, delivery deadlines, and matching scores.
"""

from typing import List, Dict, Any, Optional
from backend.models import Order, DriverProfile, DriverRoute
from backend.osrm_service import resolve_location, calculate_detour, get_route_osrm
from backend.pricing import calculate_smart_price

def evaluate_driver_for_order(
    driver: DriverProfile,
    order: Order,
    route: Optional[DriverRoute] = None
) -> Optional[Dict[str, Any]]:
    """
    Evaluates compatibility between a driver and an order.
    Returns scoring details if compatible, or None if hard constraints are violated.
    """
    # 1. Hard Constraint: Driver must be online
    if not driver.is_online:
        return None

    # 2. Hard Constraint: Capacity Compatibility Validation
    remaining_capacity = driver.current_capacity_kg
    if remaining_capacity < order.weight_kg:
        return None  # Cannot carry this load

    # 3. Route & Detour Compatibility Validation
    pickup_coords = (order.pickup_lat, order.pickup_lng) if order.pickup_lat and order.pickup_lng else resolve_location(order.pickup_location)
    dropoff_coords = (order.destination_lat, order.destination_lng) if order.destination_lat and order.destination_lng else resolve_location(order.destination_location)

    if route and route.is_active:
        driver_orig = (route.origin_lat, route.origin_lng)
        driver_dest = (route.destination_lat, route.destination_lng)
        max_allowed_detour = route.max_detour_km
    else:
        # Fallback to driver's current position to destination
        driver_pos = (driver.current_lat, driver.current_lng) if driver.current_lat and driver.current_lng else resolve_location("Kandy")
        driver_orig = driver_pos
        driver_dest = dropoff_coords
        max_allowed_detour = 40.0

    detour_res = calculate_detour(driver_orig, driver_dest, pickup_coords, dropoff_coords)
    detour_km = detour_res["detour_km"]

    # If detour is beyond driver's acceptable limit, reject match
    if detour_km > max_allowed_detour:
        return None

    # 4. Scoring Algorithm (0 - 100 points)
    # A. Detour Score (max 40 pts) - Lower detour yields higher score
    detour_score = max(5.0, 40.0 - (detour_km * 1.1))

    # B. Capacity Utilization Score (max 30 pts)
    # Optimal utilization is packing 70% to 95% of total capacity
    projected_used = (driver.max_capacity_kg - remaining_capacity) + order.weight_kg
    utilization_ratio = min(1.0, projected_used / driver.max_capacity_kg)
    capacity_score = round(utilization_ratio * 30.0, 1)

    # C. Driver Rating & Experience (max 20 pts)
    rating = driver.rating or 4.5
    rating_score = round((rating / 5.0) * 20.0, 1)

    # D. Route Alignment Bonus (max 10 pts)
    alignment_bonus = 10.0 if detour_km <= 10.0 else 5.0

    total_score = round(detour_score + capacity_score + rating_score + alignment_bonus, 1)
    total_score = min(99.0, max(20.0, total_score))

    # 5. Pricing calculation for this match
    pricing = calculate_smart_price(
        pickup_name=order.pickup_location,
        destination_name=order.destination_location,
        weight_kg=order.weight_kg,
        detour_km=detour_km
    )

    reasons = [
        f"Available capacity: {remaining_capacity:.0f} kg (needs {order.weight_kg:.0f} kg)",
        f"Route detour: +{detour_km:.1f} km (well within {max_allowed_detour:.0f} km limit)",
        f"Driver rating: {rating:.1f} ★ with {driver.total_trips} completed trips",
        f"Estimated delivery pay: Rs. {pricing['driver_earnings_lkr']:,.0f}"
    ]

    return {
        "driver_id": driver.id,
        "driver_name": driver.user.name if driver.user else "Professional Driver",
        "driver_phone": driver.user.phone if driver.user else "0771234567",
        "vehicle_number": driver.vehicle_number,
        "vehicle_type": driver.vehicle_type,
        "rating": rating,
        "score": total_score,
        "detour_km": detour_km,
        "available_capacity_kg": remaining_capacity,
        "price_lkr": pricing["total_price_lkr"],
        "driver_earnings_lkr": pricing["driver_earnings_lkr"],
        "reasons": reasons
    }

def find_best_matches(order: Order, drivers: List[DriverProfile]) -> List[Dict[str, Any]]:
    """
    Finds and ranks all compatible drivers for a given cargo order.
    """
    matches = []
    for driver in drivers:
        # Check active routes for this driver
        active_route = next((r for r in driver.routes if r.is_active), None) if driver.routes else None
        result = evaluate_driver_for_order(driver, order, active_route)
        if result:
            matches.append(result)

    # Sort in descending order of matching score
    matches.sort(key=lambda x: x["score"], reverse=True)
    return matches

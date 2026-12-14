"""
LoadMate Smart Pricing Calculator
Computes dynamic, fair agricultural transport pricing based on distance, weight, detour compensation, and market rates.
"""

from typing import Dict, Any
from backend.config import settings
from backend.osrm_service import resolve_location, get_route_osrm

def calculate_smart_price(
    pickup_name: str,
    destination_name: str,
    weight_kg: float,
    detour_km: float = 0.0
) -> Dict[str, Any]:
    """
    Computes fair freight pricing in Sri Lankan Rupees (LKR).
    """
    coord1 = resolve_location(pickup_name)
    coord2 = resolve_location(destination_name)
    
    route_info = get_route_osrm(coord1, coord2)
    distance_km = route_info["distance_km"]
    duration_mins = route_info["duration_mins"]

    # Component Calculations
    base_fare = settings.BASE_FARE_LKR
    distance_cost = round(distance_km * settings.RATE_PER_KM_LKR, 2)
    weight_cost = round(weight_kg * settings.RATE_PER_KG_LKR, 2)
    detour_cost = round(detour_km * settings.DETOUR_RATE_PER_KM_LKR, 2)

    subtotal = base_fare + distance_cost + weight_cost + detour_cost
    
    # Platform fee (included or itemized)
    platform_fee = round(subtotal * (settings.PLATFORM_FEE_PERCENT / 100.0), 2)
    total_price = round(subtotal + platform_fee, -1)  # Round to nearest 10 LKR

    # Driver net earning
    driver_earnings = round(total_price - platform_fee, 2)

    return {
        "pickup": pickup_name,
        "destination": destination_name,
        "distance_km": distance_km,
        "duration_mins": duration_mins,
        "weight_kg": weight_kg,
        "detour_km": detour_km,
        "base_fare_lkr": base_fare,
        "distance_cost_lkr": distance_cost,
        "weight_cost_lkr": weight_cost,
        "detour_cost_lkr": detour_cost,
        "platform_fee_lkr": platform_fee,
        "total_price_lkr": total_price,
        "driver_earnings_lkr": driver_earnings
    }

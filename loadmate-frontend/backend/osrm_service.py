"""
LoadMate OSRM & OpenStreetMap Routing Service
Computes driving distance, durations, road geometries, and detour penalties across Sri Lanka.
"""

import math
import requests
from typing import Tuple, List, Dict, Any, Optional
from backend.config import settings

# Key agricultural and commercial coordinates in Sri Lanka [Latitude, Longitude]
SRI_LANKA_LOCATIONS = {
    "welimada": [6.9061, 80.9135],
    "nuwara eliya": [6.9497, 80.7891],
    "badulla": [6.9895, 81.0557],
    "bandarawela": [6.8333, 80.9833],
    "dambulla": [7.8731, 80.6517],
    "kandy": [7.2906, 80.6337],
    "peliyagoda": [6.9602, 79.8978],
    "colombo": [6.9271, 79.8612],
    "kurunegala": [7.4863, 80.3623],
    "kegalle": [7.2513, 80.3464],
    "jaffna": [9.6615, 80.0255],
    "anuradhapura": [8.3114, 80.4037],
    "matara": [5.9549, 80.5550],
    "galle": [6.0535, 80.2210],
    "ratnapura": [6.6828, 80.4034],
    "hambantota": [6.1248, 81.1185],
    "meegoda": [6.8524, 80.0617],
    "keppetipola": [6.8920, 80.8710],
}

def resolve_location(name: str) -> Optional[Tuple[float, float]]:
    """Resolves a Sri Lankan location string to [lat, lng]."""
    cleaned = name.lower().strip()
    for key, coords in SRI_LANKA_LOCATIONS.items():
        if key in cleaned or cleaned in key:
            return coords[0], coords[1]
    # Default fallback to center of Sri Lanka (Kandy)
    return 7.2906, 80.6337

def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculates great-circle distance between two coordinates in kilometers."""
    r = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)

    a = math.sin(delta_phi / 2.0) ** 2 + \
        math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2.0) ** 2
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    return r * c

def get_route_osrm(
    coord1: Tuple[float, float], 
    coord2: Tuple[float, float]
) -> Dict[str, Any]:
    """
    Fetches real road distance, duration, and polyline from OSRM public API.
    Falls back gracefully to road-adjusted Haversine if network or service is unavailable.
    """
    lat1, lon1 = coord1
    lat2, lon2 = coord2
    
    # OSRM expects coordinates in lng,lat order
    url = f"{settings.OSRM_BASE_URL}/route/v1/driving/{lon1},{lat1};{lon2},{lat2}?overview=full&geometries=geojson"
    
    try:
        response = requests.get(url, timeout=3.5)
        if response.status_code == 200:
            data = response.json()
            if data.get("routes") and len(data["routes"]) > 0:
                route = data["routes"][0]
                distance_km = round(route["distance"] / 1000.0, 1)
                duration_mins = round(route["duration"] / 60.0)
                # Convert geojson [lng, lat] to Leaflet [lat, lng]
                geometry = [[pt[1], pt[0]] for pt in route["geometry"]["coordinates"]]
                return {
                    "distance_km": distance_km,
                    "duration_mins": duration_mins,
                    "geometry": geometry,
                    "source": "osrm"
                }
    except Exception:
        pass

    # High-accuracy Sri Lanka terrain fallback (mountain road curvature factor 1.34x)
    straight_km = haversine_km(lat1, lon1, lat2, lon2)
    road_km = round(straight_km * 1.34, 1)
    est_duration_mins = round(road_km / 42.0 * 60)  # average truck speed in hill country: 42 km/h

    # Approximate 10-step interpolated polyline
    geometry = []
    steps = 10
    for i in range(steps + 1):
        ratio = i / steps
        geometry.append([
            round(lat1 + (lat2 - lat1) * ratio, 5),
            round(lon1 + (lon2 - lon1) * ratio, 5)
        ])

    return {
        "distance_km": road_km,
        "duration_mins": est_duration_mins,
        "geometry": geometry,
        "source": "haversine_terrain_modeled"
    }

def calculate_detour(
    driver_origin: Tuple[float, float],
    driver_dest: Tuple[float, float],
    farmer_pickup: Tuple[float, float],
    farmer_dropoff: Tuple[float, float]
) -> Dict[str, Any]:
    """
    Calculates extra detour distance if driver accepts farmer's load on their route.
    Route 1: Driver Origin -> Driver Destination
    Route 2: Driver Origin -> Farmer Pickup -> Farmer Dropoff -> Driver Destination
    Detour = max(0, Route2_distance - Route1_distance)
    """
    r1 = get_route_osrm(driver_origin, driver_dest)
    base_km = r1["distance_km"]

    leg1 = get_route_osrm(driver_origin, farmer_pickup)["distance_km"]
    leg2 = get_route_osrm(farmer_pickup, farmer_dropoff)["distance_km"]
    leg3 = get_route_osrm(farmer_dropoff, driver_dest)["distance_km"]

    total_with_pickup_km = leg1 + leg2 + leg3
    detour_km = max(0.0, round(total_with_pickup_km - base_km, 1))

    return {
        "original_km": base_km,
        "detoured_km": round(total_with_pickup_km, 1),
        "detour_km": detour_km,
        "farmer_leg_km": leg2,
        "is_acceptable": detour_km <= 35.0  # reasonable threshold for highway detours
    }

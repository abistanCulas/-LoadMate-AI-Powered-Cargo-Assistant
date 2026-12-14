import math
import httpx
from typing import Tuple, Dict, Any, Optional
from app.core.config import settings
from app.core.logging import logger

# In-memory cache for coordinates route results: key -> (distance_meters, duration_seconds)
_route_cache: Dict[str, Tuple[float, float]] = {}

def haversine_distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate the great-circle distance between two points in km."""
    R = 6371.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)

    a = math.sin(delta_phi / 2.0) ** 2 + \
        math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2.0) ** 2
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    return R * c


class RoutingService:
    def __init__(self, base_url: Optional[str] = None):
        self.base_url = (base_url or settings.OSRM_BASE_URL).rstrip("/")
        self.timeout = 5.0

    async def _query_osrm_legs(self, coords: list[Tuple[float, float]]) -> Optional[Tuple[float, float]]:
        """
        Query OSRM driving route for a sequence of (lat, lon) waypoints.
        Returns (distance_km, duration_minutes) or None if request fails.
        """
        # Format for OSRM: {lon},{lat};{lon},{lat}
        coords_str = ";".join([f"{lon:.5f},{lat:.5f}" for lat, lon in coords])
        cache_key = coords_str
        if cache_key in _route_cache:
            return _route_cache[cache_key]

        url = f"{self.base_url}/route/v1/driving/{coords_str}?overview=false"

        # Try up to 2 attempts (initial + 1 retry) with 5.0s timeout
        for attempt in range(2):
            try:
                async with httpx.AsyncClient(timeout=self.timeout) as client:
                    resp = await client.get(url)
                    if resp.status_code == 200:
                        data = resp.json()
                        if data.get("code") == "Ok" and data.get("routes"):
                            best_route = data["routes"][0]
                            dist_km = best_route["distance"] / 1000.0
                            dur_min = best_route["duration"] / 60.0
                            _route_cache[cache_key] = (dist_km, dur_min)
                            return (dist_km, dur_min)
                        else:
                            logger.warning(f"OSRM returned no valid route for {coords_str}: {data.get('code')}")
                            return None
            except Exception as e:
                logger.warning(f"OSRM request attempt {attempt + 1} failed: {e}")

        return None

    def _calculate_synthetic_fallback(
        self,
        origin: Tuple[float, float],
        destination: Tuple[float, float],
        pickup: Tuple[float, float],
        dropoff: Tuple[float, float],
    ) -> Dict[str, Any]:
        """
        Clearly labeled synthetic estimate when live road routing is unavailable.
        Uses Sri Lankan mountain/corridor winding factor ~1.35x and average speed ~35 km/h.
        """
        # Base straight line A -> B
        direct_air = haversine_distance_km(origin[0], origin[1], destination[0], destination[1])
        base_km = direct_air * 1.35

        # Detour straight lines A -> P -> D -> B
        leg1 = haversine_distance_km(origin[0], origin[1], pickup[0], pickup[1])
        leg2 = haversine_distance_km(pickup[0], pickup[1], dropoff[0], dropoff[1])
        leg3 = haversine_distance_km(dropoff[0], dropoff[1], destination[0], destination[1])
        detour_km_est = (leg1 + leg2 + leg3) * 1.35

        incremental_km = max(0.0, detour_km_est - base_km)
        # Average road speed ~35 km/h -> ~1.71 min/km
        incremental_minutes = incremental_km * (60.0 / 35.0)

        logger.info(f"Using synthetic fallback for routing: detour_km={incremental_km:.2f}, detour_minutes={incremental_minutes:.1f}")
        return {
            "detour_km": round(incremental_km, 2),
            "detour_minutes": round(incremental_minutes, 1),
            "is_fallback": True,
            "status": "fallback_synthetic"
        }

    async def calculate_incremental_detour(
        self,
        origin: Tuple[float, float],
        destination: Tuple[float, float],
        pickup: Tuple[float, float],
        dropoff: Tuple[float, float],
    ) -> Dict[str, Any]:
        """
        Calculate incremental detour distance and duration when adding pickup P and dropoff D
        to driver route A -> B.
        """
        # 1. Base route: A -> B
        base_route = await self._query_osrm_legs([origin, destination])

        # 2. Detour route: A -> P -> D -> B
        detour_route = await self._query_osrm_legs([origin, pickup, dropoff, destination])

        if base_route is not None and detour_route is not None:
            base_km, base_min = base_route
            detour_km, detour_min = detour_route

            inc_km = max(0.0, detour_km - base_km)
            inc_min = max(0.0, detour_min - base_min)

            return {
                "detour_km": round(inc_km, 2),
                "detour_minutes": round(inc_min, 1),
                "is_fallback": False,
                "status": "osrm_live"
            }

        # Fallback if OSRM is unreachable
        return self._calculate_synthetic_fallback(origin, destination, pickup, dropoff)


routing_service = RoutingService()


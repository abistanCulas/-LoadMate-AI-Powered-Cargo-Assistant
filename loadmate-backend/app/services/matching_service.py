from datetime import datetime, timezone, timedelta
from typing import List, Dict, Any, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import select

from app.core.config import settings
from app.core.logging import logger
from app.models.order import CargoOrder
from app.models.trip import DriverTrip
from app.models.driver import DriverProfile
from app.models.vehicle import Vehicle
from app.models.match import Match
from app.models.booking import Booking
from app.services.routing_service import routing_service, haversine_distance_km
from app.services.pricing_service import pricing_service


class MatchingService:
    def __init__(self, max_detour_minutes: float = settings.MAX_DETOUR_MINUTES):
        self.max_detour_minutes = max_detour_minutes

    async def find_and_rank_candidates(self, db: Session, order: CargoOrder) -> List[Dict[str, Any]]:
        """
        Deterministic two-stage matching engine:
        Stage 1: Apply strict hard constraints.
        Stage 2: Score and rank eligible candidates.
        Saves candidates to 'matches' table for explainability & audit.
        """
        # Fetch active driver trips scheduled around the order's timeframe
        query = (
            select(DriverTrip, DriverProfile, Vehicle)
            .join(DriverProfile, DriverTrip.driver_id == DriverProfile.user_id)
            .join(Vehicle, DriverTrip.vehicle_id == Vehicle.id)
            .where(DriverTrip.status.in_(["scheduled", "active"]))
        )
        trip_records = db.execute(query).all()

        candidates: List[Dict[str, Any]] = []

        for trip, driver, vehicle in trip_records:
            eligible = True
            reasons: List[str] = []
            disqualifications: List[str] = []

            # 1. Driver & Vehicle active check
            if driver.status != "active":
                eligible = False
                disqualifications.append(f"Driver status is '{driver.status}', requires 'active'")
            if vehicle.status != "active":
                eligible = False
                disqualifications.append(f"Vehicle status is '{vehicle.status}', requires 'active'")

            # 2. Capacity Check
            if vehicle.available_capacity_kg < order.weight_kg:
                eligible = False
                disqualifications.append(
                    f"Insufficient spare capacity: order requires {order.weight_kg} kg, vehicle has {vehicle.available_capacity_kg} kg"
                )
            else:
                reasons.append(f"Sufficient spare capacity ({vehicle.available_capacity_kg} kg available)")

            # 3. Cargo Handling Compatibility
            req_handling = set(h.lower() for h in (order.handling_flags or []))
            veh_caps = set(c.lower() for c in (vehicle.cargo_capabilities or []))

            # Disallow hazardous material mixing with food/produce
            is_food = any(f in order.cargo_type.lower() or f in req_handling for f in ["cabbage", "tea", "vegetable", "fruit", "food", "perishable"])
            is_hazardous_veh = "hazardous" in veh_caps or "chemical" in veh_caps
            if is_food and is_hazardous_veh:
                eligible = False
                disqualifications.append("Food/agricultural cargo cannot be combined with hazardous cargo vehicle")

            missing_caps = [h for h in req_handling if h not in veh_caps]
            if missing_caps:
                eligible = False
                disqualifications.append(f"Vehicle lacks required cargo capability: {', '.join(missing_caps)}")
            elif req_handling:
                reasons.append(f"Compatible cargo capabilities: {', '.join(req_handling)}")

            # 4. Conflicting Active Booking Check
            active_conflicts = (
                db.query(Booking)
                .filter(
                    Booking.driver_id == driver.user_id,
                    Booking.status.in_(["CONFIRMED", "PICKUP_IN_PROGRESS", "PICKED_UP", "IN_TRANSIT"])
                )
                .first()
            )
            if active_conflicts:
                eligible = False
                disqualifications.append(f"Driver already engaged in active booking ({active_conflicts.id})")

            # 5. Routing Detour Calculation
            origin = (trip.origin_lat, trip.origin_lon)
            dest = (trip.destination_lat, trip.destination_lon)
            pickup = (order.pickup_lat, order.pickup_lon)
            dropoff = (order.dropoff_lat, order.dropoff_lon)

            routing_result = await routing_service.calculate_incremental_detour(
                origin=origin,
                destination=dest,
                pickup=pickup,
                dropoff=dropoff,
            )

            detour_km = routing_result["detour_km"]
            detour_minutes = routing_result["detour_minutes"]

            if detour_minutes > self.max_detour_minutes:
                eligible = False
                disqualifications.append(
                    f"Detour of {detour_minutes:.1f} min exceeds max limit of {self.max_detour_minutes:.1f} min"
                )
            else:
                reasons.append(f"Detour of {detour_minutes:.1f} min is within configured limit ({self.max_detour_minutes:.1f} min)")

            # 6. Deadline Feasibility
            # Estimated trip arrival = depart_at + detour_minutes + base travel time
            base_trip_minutes = max(30.0, (trip.arrive_by - trip.depart_at).total_seconds() / 60.0) if trip.arrive_by and trip.depart_at else 120.0
            estimated_arrival = (trip.depart_at if trip.depart_at else datetime.now(timezone.utc)) + timedelta(minutes=(base_trip_minutes + detour_minutes))

            # Make order.deadline timezone-aware if naive
            order_deadline = order.deadline
            if order_deadline.tzinfo is None:
                order_deadline = order_deadline.replace(tzinfo=timezone.utc)
            if estimated_arrival.tzinfo is None:
                estimated_arrival = estimated_arrival.replace(tzinfo=timezone.utc)

            if estimated_arrival > order_deadline:
                eligible = False
                disqualifications.append(
                    f"Estimated arrival ({estimated_arrival.strftime('%H:%M')}) misses deadline ({order_deadline.strftime('%H:%M')})"
                )
            else:
                reasons.append("Estimated arrival meets delivery deadline")

            # Route corridor overlap check
            direct_dist = max(1.0, haversine_distance_km(origin[0], origin[1], dest[0], dest[1]))
            route_efficiency = max(0.0, min(100.0, (1.0 - (detour_km / direct_dist)) * 100.0))
            if route_efficiency > 50:
                reasons.append("Route corridor strongly overlaps order trajectory")

            # 7. Pricing Estimate
            price_data = pricing_service.calculate_price_breakdown(
                extra_distance_km=detour_km,
                extra_minutes=detour_minutes,
                km_per_litre=vehicle.km_per_litre,
                weight_kg=order.weight_kg,
            )
            estimated_price = price_data["total_estimated_price_lkr"]

            # 8. Scoring (Stage 2)
            score = 0.0
            if eligible:
                # Capacity Fit (0-100)
                capacity_ratio = vehicle.available_capacity_kg / max(1.0, order.weight_kg)
                capacity_fit = min(capacity_ratio, 1.5) / 1.5 * 100.0

                # Detour Fit (0-100)
                detour_fit = max(0.0, 100.0 * (1.0 - (detour_minutes / self.max_detour_minutes)))

                # Time/Deadline Fit (0-100)
                slack_minutes = (order_deadline - estimated_arrival).total_seconds() / 60.0
                time_fit = min(100.0, max(20.0, (slack_minutes / 120.0) * 100.0))

                # Route Fit (0-100)
                route_fit = route_efficiency

                # MVP Formula: 20% capacity + 35% route + 25% detour + 20% time
                score = round(
                    0.20 * capacity_fit +
                    0.35 * route_fit +
                    0.25 * detour_fit +
                    0.20 * time_fit,
                    1
                )
            else:
                # Ineligible candidates receive 0.0 or heavily penalised score
                score = 0.0

            driver_user = driver.user
            candidates.append({
                "driver_id": driver.user_id,
                "driver_name": driver_user.display_name if driver_user else "Driver",
                "driver_phone": driver_user.phone if driver_user else None,
                "trip_id": trip.id,
                "vehicle_id": vehicle.id,
                "vehicle_type": vehicle.vehicle_type,
                "eligible": eligible,
                "score": score,
                "detour_km": detour_km,
                "detour_minutes": detour_minutes,
                "available_capacity_kg": vehicle.available_capacity_kg,
                "estimated_price_lkr": estimated_price,
                "reasons": reasons,
                "disqualification_reasons": disqualifications if not eligible else None,
            })

        # Sort: eligible candidates first by score descending; then ineligible candidates
        candidates.sort(key=lambda c: (c["eligible"], c["score"]), reverse=True)

        # Clear previous matches for this order and persist fresh ranked matches
        db.query(Match).filter(Match.order_id == order.id).delete()

        rank = 1
        for cand in candidates:
            cand["rank"] = rank
            rank += 1

            all_reasons = cand["reasons"][:]
            if cand.get("disqualification_reasons"):
                all_reasons.extend(cand["disqualification_reasons"])

            match_row = Match(
                order_id=order.id,
                driver_trip_id=cand["trip_id"],
                score=cand["score"],
                detour_km=cand["detour_km"],
                detour_minutes=cand["detour_minutes"],
                estimated_price_lkr=cand["estimated_price_lkr"],
                rank=cand["rank"],
                eligible=cand["eligible"],
                reasons_json=all_reasons,
            )
            db.add(match_row)

        has_eligible = any(c["eligible"] for c in candidates)
        order.status = "MATCHES_AVAILABLE" if has_eligible else "NO_MATCH_FOUND"
        db.commit()

        return candidates


matching_service = MatchingService()


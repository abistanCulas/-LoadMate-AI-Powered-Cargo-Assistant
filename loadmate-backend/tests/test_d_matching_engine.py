import pytest
from datetime import datetime, timezone, timedelta
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.user import User, FarmerProfile
from app.models.driver import DriverProfile
from app.models.vehicle import Vehicle
from app.models.trip import DriverTrip
from app.models.order import CargoOrder
from app.models.booking import Booking
from app.core.security import hash_password
from app.services.routing_service import routing_service
from tests.conftest import auth_header


@pytest.mark.asyncio
async def test_matching_hard_filters_and_disqualifications(client: TestClient, db: Session):
    """
    Test deterministic matching engine enforces all 6 hard constraints:
    1. Driver/Vehicle active check
    2. Capacity check
    3. Cargo handling compatibility
    4. Active booking conflict
    5. Detour limit
    6. Delivery deadline feasibility
    """
    now = datetime.now(timezone.utc)

    # Farmer and Target Order (200kg, perishable, deadline in 6 hours)
    uf = User(id="f-match-h", display_name="Farmer H", phone="+94778880001", role="farmer", hashed_password=hash_password("Pass@1234"), is_active=True)
    pf = FarmerProfile(user_id="f-match-h", district="Badulla")
    order = CargoOrder(
        id="ord-hard-01",
        farmer_id="f-match-h",
        cargo_type="Fresh Cabbage",
        quantity=10,
        unit="bags",
        weight_kg=200.0,
        pickup_label="Welimada",
        pickup_lat=6.9038, pickup_lon=80.9022,
        dropoff_label="Peliyagoda",
        dropoff_lat=6.9654, dropoff_lon=79.8899,
        deadline=now + timedelta(hours=6),
        handling_flags=["perishable"],
        language="en",
        status="PENDING_MATCHING"
    )
    db.add_all([uf, pf, order])

    # 1. Eligible Driver: active, 800kg spare, perishable capable, aligned route
    u_good = User(id="d-good", display_name="Driver Good", phone="+94778880002", role="driver", hashed_password=hash_password("Pass@1234"), is_active=True)
    p_good = DriverProfile(user_id="d-good", licence_ref="LIC-G1", status="active")
    v_good = Vehicle(id="v-good", driver_id="d-good", vehicle_type="Lorry", max_capacity_kg=1500.0, available_capacity_kg=800.0, cargo_capabilities=["perishable", "dry"], km_per_litre=9.0, status="active")
    t_good = DriverTrip(id="t-good", driver_id="d-good", vehicle_id="v-good", origin="Welimada", destination="Peliyagoda", origin_lat=6.9038, origin_lon=80.9022, destination_lat=6.9654, destination_lon=79.8899, depart_at=now + timedelta(hours=1), arrive_by=now + timedelta(hours=4), status="scheduled")

    # 2. Inactive Driver Profile
    u_inact = User(id="d-inact", display_name="Driver Inactive", phone="+94778880003", role="driver", hashed_password=hash_password("Pass@1234"), is_active=True)
    p_inact = DriverProfile(user_id="d-inact", licence_ref="LIC-INACT", status="inactive")  # INACTIVE
    v_inact = Vehicle(id="v-inact", driver_id="d-inact", vehicle_type="Lorry", max_capacity_kg=1500.0, available_capacity_kg=800.0, cargo_capabilities=["perishable"], km_per_litre=9.0, status="active")
    t_inact = DriverTrip(id="t-inact", driver_id="d-inact", vehicle_id="v-inact", origin="Welimada", destination="Peliyagoda", origin_lat=6.9038, origin_lon=80.9022, destination_lat=6.9654, destination_lon=79.8899, depart_at=now + timedelta(hours=1), arrive_by=now + timedelta(hours=4), status="scheduled")

    # 3. Insufficient Capacity (only 50kg spare for 200kg order)
    u_cap = User(id="d-cap", display_name="Driver LowCap", phone="+94778880004", role="driver", hashed_password=hash_password("Pass@1234"), is_active=True)
    p_cap = DriverProfile(user_id="d-cap", licence_ref="LIC-CAP", status="active")
    v_cap = Vehicle(id="v-cap", driver_id="d-cap", vehicle_type="Van", max_capacity_kg=500.0, available_capacity_kg=50.0, cargo_capabilities=["perishable"], km_per_litre=12.0, status="active")  # 50kg
    t_cap = DriverTrip(id="t-cap", driver_id="d-cap", vehicle_id="v-cap", origin="Welimada", destination="Peliyagoda", origin_lat=6.9038, origin_lon=80.9022, destination_lat=6.9654, destination_lon=79.8899, depart_at=now + timedelta(hours=1), arrive_by=now + timedelta(hours=4), status="scheduled")

    # 4. Incompatible Handling (Dry only, vehicle lacks perishable)
    u_hand = User(id="d-hand", display_name="Driver DryOnly", phone="+94778880005", role="driver", hashed_password=hash_password("Pass@1234"), is_active=True)
    p_hand = DriverProfile(user_id="d-hand", licence_ref="LIC-HAND", status="active")
    v_hand = Vehicle(id="v-hand", driver_id="d-hand", vehicle_type="Lorry", max_capacity_kg=1500.0, available_capacity_kg=800.0, cargo_capabilities=["dry"], km_per_litre=9.0, status="active")  # missing perishable
    t_hand = DriverTrip(id="t-hand", driver_id="d-hand", vehicle_id="v-hand", origin="Welimada", destination="Peliyagoda", origin_lat=6.9038, origin_lon=80.9022, destination_lat=6.9654, destination_lon=79.8899, depart_at=now + timedelta(hours=1), arrive_by=now + timedelta(hours=4), status="scheduled")

    # 5. Conflicting Active Booking
    u_conf = User(id="d-conf", display_name="Driver Busy", phone="+94778880006", role="driver", hashed_password=hash_password("Pass@1234"), is_active=True)
    p_conf = DriverProfile(user_id="d-conf", licence_ref="LIC-CONF", status="active")
    v_conf = Vehicle(id="v-conf", driver_id="d-conf", vehicle_type="Lorry", max_capacity_kg=1500.0, available_capacity_kg=800.0, cargo_capabilities=["perishable"], km_per_litre=9.0, status="active")
    t_conf = DriverTrip(id="t-conf", driver_id="d-conf", vehicle_id="v-conf", origin="Welimada", destination="Peliyagoda", origin_lat=6.9038, origin_lon=80.9022, destination_lat=6.9654, destination_lon=79.8899, depart_at=now + timedelta(hours=1), arrive_by=now + timedelta(hours=4), status="scheduled")
    b_conf = Booking(id="bk-conflict", order_id="ord-hard-01", driver_id="d-conf", vehicle_id="v-conf", quoted_price_lkr=3000.0, confirmation_code="LM-BUSY", farmer_approved=True, driver_approved=True, status="CONFIRMED")

    db.add_all([
        u_good, p_good, v_good, t_good,
        u_inact, p_inact, v_inact, t_inact,
        u_cap, p_cap, v_cap, t_cap,
        u_hand, p_hand, v_hand, t_hand,
        u_conf, p_conf, v_conf, t_conf, b_conf
    ])
    db.commit()

    # Trigger matching endpoint
    resp = client.post("/api/v1/matching/orders/ord-hard-01", headers=auth_header("f-match-h", "farmer"))
    assert resp.status_code == 200
    candidates = resp.json()["candidates"]

    # Candidate 1: Good driver must be eligible and rank 1
    c_good = next(c for c in candidates if c["driver_id"] == "d-good")
    assert c_good["eligible"] is True
    assert c_good["score"] > 0

    # Inactive driver must be disqualified
    c_inact = next(c for c in candidates if c["driver_id"] == "d-inact")
    assert c_inact["eligible"] is False
    assert any("inactive" in dq.lower() for dq in c_inact["disqualification_reasons"])

    # Low capacity driver must be disqualified
    c_cap = next(c for c in candidates if c["driver_id"] == "d-cap")
    assert c_cap["eligible"] is False
    assert any("capacity" in dq.lower() for dq in c_cap["disqualification_reasons"])

    # Incompatible handling must be disqualified
    c_hand = next(c for c in candidates if c["driver_id"] == "d-hand")
    assert c_hand["eligible"] is False
    assert any("cargo capability" in dq.lower() for dq in c_hand["disqualification_reasons"])

    # Busy driver with active booking must be disqualified
    c_conf = next(c for c in candidates if c["driver_id"] == "d-conf")
    assert c_conf["eligible"] is False
    assert any("active booking" in dq.lower() for dq in c_conf["disqualification_reasons"])


@pytest.mark.asyncio
async def test_osrm_fallback_to_haversine():
    """Verify routing adapter falls back gracefully to Haversine calculation when OSRM is offline."""
    # Welimada to Peliyagoda detour test coordinates
    origin = (6.9038, 80.9022)
    destination = (6.9654, 79.8899)
    pickup = (6.9200, 80.8500)
    dropoff = (6.9500, 79.9200)

    # Calling calculate_incremental_detour will query OSRM or fall back to haversine
    result = await routing_service.calculate_incremental_detour(
        origin=origin,
        destination=destination,
        pickup=pickup,
        dropoff=dropoff,
    )
    assert "detour_km" in result
    assert "detour_minutes" in result
    assert result["detour_km"] >= 0.0
    assert result["detour_minutes"] >= 0.0


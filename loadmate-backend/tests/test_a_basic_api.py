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
from app.models.offer import Offer
from app.core.security import hash_password
from tests.conftest import auth_header


def test_health_and_readiness_endpoints(client: TestClient):
    """Verify standard /health and live MySQL /health/ready probe endpoints."""
    # Root health
    r1 = client.get("/health")
    assert r1.status_code == 200
    assert r1.json()["status"] == "ok"

    # Root readiness (live MySQL ping)
    r2 = client.get("/health/ready")
    assert r2.status_code == 200
    assert r2.json()["status"] == "ready"
    assert r2.json()["database"] == "connected"

    # API v1 health
    r3 = client.get("/api/v1/health")
    assert r3.status_code == 200
    assert r3.json()["status"] == "ok"

    # API v1 readiness
    r4 = client.get("/api/v1/health/ready")
    assert r4.status_code == 200
    assert r4.json()["status"] == "ready"
    assert r4.json()["database"] == "connected"


def test_auth_register_login_and_profile_flow(client: TestClient):
    """Test full user registration, password hashing, JWT issue, and /auth/me lookup."""
    reg_payload = {
        "phone": "+94771112233",
        "password": "SecurePassword#2026",
        "display_name": "Sunil Shantha",
        "role": "farmer",
        "preferred_language": "si",
        "district": "Badulla",
        "organisation": "Welimada Farmers Co-op"
    }
    # Register
    reg_res = client.post("/api/v1/auth/register", json=reg_payload)
    assert reg_res.status_code == 201
    reg_data = reg_res.json()
    assert "access_token" in reg_data
    assert reg_data["role"] == "farmer"
    user_id = reg_data["user_id"]

    # Login
    login_res = client.post("/api/v1/auth/login", json={"phone": "+94771112233", "password": "SecurePassword#2026"})
    assert login_res.status_code == 200
    token = login_res.json()["access_token"]

    # Profile inspection
    me_res = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me_res.status_code == 200
    me_data = me_res.json()
    assert me_data["id"] == user_id
    assert me_data["display_name"] == "Sunil Shantha"
    assert me_data["role"] == "farmer"
    assert me_data["preferred_language"] == "si"


def test_order_crud_flow(client: TestClient, db: Session):
    """Test Order creation, fetching, listing, and allowed partial update."""
    farmer = User(
        id="f-crud-01",
        display_name="Kamal Silva",
        phone="+94772223344",
        role="farmer",
        preferred_language="en",
        hashed_password=hash_password("Pass@1234"),
        is_active=True
    )
    profile = FarmerProfile(user_id="f-crud-01", district="Nuwara Eliya")
    db.add_all([farmer, profile])
    db.commit()

    now = datetime.now(timezone.utc)
    order_payload = {
        "farmer_id": "f-crud-01",
        "cargo_type": "Leeks",
        "quantity": 20,
        "unit": "crates",
        "weight_kg": 250.0,
        "volume_m3": 2.5,
        "pickup": {"label": "Nuwara Eliya", "latitude": 6.95, "longitude": 80.78},
        "dropoff": {"label": "Peliyagoda", "latitude": 6.96, "longitude": 79.89},
        "deadline": (now + timedelta(hours=14)).isoformat(),
        "handling": ["perishable", "covered"],
        "language": "en"
    }

    # Create Order
    create_res = client.post("/api/v1/orders", json=order_payload, headers=auth_header("f-crud-01", "farmer"))
    assert create_res.status_code == 201
    order_data = create_res.json()
    order_id = order_data["id"]
    assert order_data["cargo_type"] == "Leeks"
    assert order_data["status"] == "PENDING_MATCHING"

    # Get Order
    get_res = client.get(f"/api/v1/orders/{order_id}", headers=auth_header("f-crud-01", "farmer"))
    assert get_res.status_code == 200
    assert get_res.json()["id"] == order_id

    # List Orders
    list_res = client.get("/api/v1/orders", headers=auth_header("f-crud-01", "farmer"))
    assert list_res.status_code == 200
    assert len(list_res.json()) >= 1

    # Update Order
    update_res = client.patch(
        f"/api/v1/orders/{order_id}",
        json={"cargo_type": "Fresh Leeks", "quantity": 25},
        headers=auth_header("f-crud-01", "farmer")
    )
    assert update_res.status_code == 200
    assert update_res.json()["cargo_type"] == "Fresh Leeks"
    assert update_res.json()["quantity"] == 25.0


def test_driver_vehicle_trip_crud_flow(client: TestClient, db: Session):
    """Test Driver profile, Vehicle, and Trip registration and querying."""
    driver = User(
        id="d-crud-01",
        display_name="Nimal Bandara",
        phone="+94773334455",
        role="driver",
        hashed_password=hash_password("Pass@1234"),
        is_active=True
    )
    prof = DriverProfile(user_id="d-crud-01", licence_ref="LIC-CRU-01", status="active", rating=4.9)
    veh = Vehicle(
        id="v-crud-01",
        driver_id="d-crud-01",
        vehicle_type="Lorry",
        max_capacity_kg=1500.0,
        available_capacity_kg=1500.0,
        cargo_capabilities=["perishable", "dry"],
        km_per_litre=8.5,
        status="active"
    )
    db.add_all([driver, prof, veh])
    db.commit()

    now = datetime.now(timezone.utc)
    trip_payload = {
        "driver_id": "d-crud-01",
        "vehicle_id": "v-crud-01",
        "origin": "Welimada",
        "destination": "Peliyagoda",
        "origin_lat": 6.9038,
        "origin_lon": 80.9022,
        "destination_lat": 6.9654,
        "destination_lon": 79.8899,
        "depart_at": (now + timedelta(hours=2)).isoformat(),
        "arrive_by": (now + timedelta(hours=6)).isoformat(),
    }

    # Create Trip
    t_res = client.post("/api/v1/trips", json=trip_payload, headers=auth_header("d-crud-01", "driver"))
    assert t_res.status_code == 201
    trip_data = t_res.json()
    trip_id = trip_data["id"]
    assert trip_data["driver_id"] == "d-crud-01"

    # Get Trip
    get_trip = client.get(f"/api/v1/trips/{trip_id}", headers=auth_header("d-crud-01", "driver"))
    assert get_trip.status_code == 200
    assert get_trip.json()["origin"] == "Welimada"


def test_matching_offers_and_booking_confirmation_flow(client: TestClient, db: Session):
    """Test full dispatch pipeline: Order -> Matching -> Offer -> Acceptance -> Booking."""
    now = datetime.now(timezone.utc)

    # 1. Farmer & Order
    uf = User(id="f-pipe-01", display_name="Farmer Pipe", phone="+94774445566", role="farmer", hashed_password=hash_password("Pass@1234"), is_active=True)
    pf = FarmerProfile(user_id="f-pipe-01", district="Badulla")
    ord_obj = CargoOrder(
        id="ord-pipe-01",
        farmer_id="f-pipe-01",
        cargo_type="Cabbage",
        quantity=15,
        unit="bags",
        weight_kg=300.0,
        pickup_label="Welimada",
        pickup_lat=6.9038, pickup_lon=80.9022,
        dropoff_label="Peliyagoda",
        dropoff_lat=6.9654, dropoff_lon=79.8899,
        deadline=now + timedelta(hours=12),
        handling_flags=["perishable"],
        status="PENDING_MATCHING"
    )

    # 2. Driver, Vehicle, and Corridor Trip
    ud = User(id="d-pipe-01", display_name="Driver Pipe", phone="+94775556677", role="driver", hashed_password=hash_password("Pass@1234"), is_active=True)
    pd = DriverProfile(user_id="d-pipe-01", licence_ref="LIC-PIPE-01", status="active")
    v = Vehicle(id="v-pipe-01", driver_id="d-pipe-01", vehicle_type="Lorry", max_capacity_kg=2000.0, available_capacity_kg=1200.0, cargo_capabilities=["perishable"], km_per_litre=9.0, status="active")
    t = DriverTrip(id="t-pipe-01", driver_id="d-pipe-01", vehicle_id="v-pipe-01", origin="Welimada", destination="Peliyagoda", origin_lat=6.9038, origin_lon=80.9022, destination_lat=6.9654, destination_lon=79.8899, depart_at=now + timedelta(hours=1), arrive_by=now + timedelta(hours=5), status="scheduled")

    db.add_all([uf, pf, ord_obj, ud, pd, v, t])
    db.commit()

    # 3. Match Engine
    match_res = client.post("/api/v1/matching/orders/ord-pipe-01", headers=auth_header("f-pipe-01", "farmer"))
    assert match_res.status_code == 200
    m_data = match_res.json()
    assert m_data["status"] == "MATCHES_AVAILABLE"
    assert len(m_data["candidates"]) >= 1
    cand = m_data["candidates"][0]
    assert cand["eligible"] is True

    # 4. Create Offer
    offer_payload = {
        "order_id": "ord-pipe-01",
        "driver_id": "d-pipe-01",
        "vehicle_id": "v-pipe-01",
        "offered_price_lkr": 3850.0,
    }
    off_res = client.post("/api/v1/offers", json=offer_payload, headers=auth_header("f-pipe-01", "farmer"))
    assert off_res.status_code == 201
    offer_id = off_res.json()["id"]

    # 5. Driver Accepts Offer
    resp_payload = {"driver_id": "d-pipe-01", "accept": True}
    resp_res = client.post(f"/api/v1/offers/{offer_id}/respond", json=resp_payload, headers=auth_header("d-pipe-01", "driver"))
    assert resp_res.status_code == 200
    assert resp_res.json()["status"] == "ACCEPTED"

    # 6. Booking Confirmation
    book_payload = {
        "order_id": "ord-pipe-01",
        "driver_id": "d-pipe-01",
        "vehicle_id": "v-pipe-01",
        "quoted_price_lkr": 3850.0,
        "farmer_approved": True,
        "driver_approved": True,
    }
    book_res = client.post("/api/v1/bookings", json=book_payload, headers=auth_header("f-pipe-01", "farmer"))
    assert book_res.status_code == 201
    book_data = book_res.json()
    assert book_data["status"] == "CONFIRMED"
    assert book_data["confirmation_code"].startswith("LM-")


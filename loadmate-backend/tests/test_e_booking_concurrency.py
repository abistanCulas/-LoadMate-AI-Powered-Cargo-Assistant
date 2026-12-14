import pytest
from datetime import datetime, timezone, timedelta
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.user import User, FarmerProfile
from app.models.driver import DriverProfile
from app.models.vehicle import Vehicle
from app.models.order import CargoOrder
from app.models.booking import Booking
from app.models.offer import Offer
from app.core.security import hash_password
from tests.conftest import auth_header


def test_missing_approval_blocks_booking_confirmation(client: TestClient, db: Session):
    """Enforce that booking confirmation requires both farmer and driver approvals (HTTP 409 APPROVALS_REQUIRED)."""
    now = datetime.now(timezone.utc)
    uf = User(id="f-app-01", display_name="Farmer App", phone="+94779991101", role="farmer", hashed_password=hash_password("Pass@1234"), is_active=True)
    pf = FarmerProfile(user_id="f-app-01", district="Badulla")
    ud = User(id="d-app-01", display_name="Driver App", phone="+94779991102", role="driver", hashed_password=hash_password("Pass@1234"), is_active=True)
    pd = DriverProfile(user_id="d-app-01", licence_ref="LIC-APP", status="active")
    v = Vehicle(id="v-app-01", driver_id="d-app-01", vehicle_type="Lorry", max_capacity_kg=1000.0, available_capacity_kg=500.0, km_per_litre=10.0, status="active")
    order = CargoOrder(
        id="ord-app-01",
        farmer_id="f-app-01",
        cargo_type="Potatoes",
        quantity=10,
        unit="bags",
        weight_kg=150.0,
        pickup_label="Welimada",
        pickup_lat=6.90, pickup_lon=80.90,
        dropoff_label="Colombo",
        dropoff_lat=6.93, dropoff_lon=79.85,
        deadline=now + timedelta(hours=10),
        status="DRIVER_ACCEPTED"
    )
    db.add_all([uf, pf, ud, pd, v, order])
    db.commit()

    # 1. Missing driver approval
    p_no_driver = {
        "order_id": "ord-app-01",
        "driver_id": "d-app-01",
        "vehicle_id": "v-app-01",
        "quoted_price_lkr": 3000.0,
        "farmer_approved": True,
        "driver_approved": False
    }
    r1 = client.post("/api/v1/bookings", json=p_no_driver, headers=auth_header("f-app-01", "farmer"))
    assert r1.status_code == 409
    assert r1.json()["code"] == "APPROVALS_REQUIRED"

    # 2. Missing farmer approval
    p_no_farmer = {
        "order_id": "ord-app-01",
        "driver_id": "d-app-01",
        "vehicle_id": "v-app-01",
        "quoted_price_lkr": 3000.0,
        "farmer_approved": False,
        "driver_approved": True
    }
    r2 = client.post("/api/v1/bookings", json=p_no_farmer, headers=auth_header("f-app-01", "farmer"))
    assert r2.status_code == 409
    assert r2.json()["code"] == "APPROVALS_REQUIRED"


def test_duplicate_active_booking_prevention_on_same_order(client: TestClient, db: Session):
    """An order cannot have two simultaneous active bookings (HTTP 409 ORDER_ALREADY_BOOKED)."""
    now = datetime.now(timezone.utc)
    uf = User(id="f-dup-safe", display_name="Farmer DupS", phone="+94779991103", role="farmer", hashed_password=hash_password("Pass@1234"), is_active=True)
    pf = FarmerProfile(user_id="f-dup-safe", district="Nuwara Eliya")
    d1 = User(id="d-dup-1", display_name="Driver 1", phone="+94779991104", role="driver", hashed_password=hash_password("Pass@1234"), is_active=True)
    d2 = User(id="d-dup-2", display_name="Driver 2", phone="+94779991105", role="driver", hashed_password=hash_password("Pass@1234"), is_active=True)
    p1 = DriverProfile(user_id="d-dup-1", licence_ref="LIC-D11", status="active")
    p2 = DriverProfile(user_id="d-dup-2", licence_ref="LIC-D22", status="active")
    v1 = Vehicle(id="v-dup-1", driver_id="d-dup-1", vehicle_type="Lorry", max_capacity_kg=1000.0, available_capacity_kg=500.0, km_per_litre=10.0, status="active")
    v2 = Vehicle(id="v-dup-2", driver_id="d-dup-2", vehicle_type="Lorry", max_capacity_kg=1000.0, available_capacity_kg=500.0, km_per_litre=10.0, status="active")

    order = CargoOrder(
        id="ord-dup-safe-01",
        farmer_id="f-dup-safe",
        cargo_type="Carrots",
        quantity=5,
        unit="bags",
        weight_kg=100.0,
        pickup_label="Nuwara Eliya",
        pickup_lat=6.95, pickup_lon=80.78,
        dropoff_label="Colombo",
        dropoff_lat=6.93, dropoff_lon=79.85,
        deadline=now + timedelta(hours=10),
        status="DRIVER_ACCEPTED"
    )
    db.add_all([uf, pf, d1, d2, p1, p2, v1, v2, order])
    db.commit()

    # First booking confirms successfully
    b1_payload = {
        "order_id": "ord-dup-safe-01",
        "driver_id": "d-dup-1",
        "vehicle_id": "v-dup-1",
        "quoted_price_lkr": 2500.0,
        "farmer_approved": True,
        "driver_approved": True
    }
    r1 = client.post("/api/v1/bookings", json=b1_payload, headers=auth_header("f-dup-safe", "farmer"))
    assert r1.status_code == 201

    # Second booking attempt on the same order must fail with 409
    b2_payload = {
        "order_id": "ord-dup-safe-01",
        "driver_id": "d-dup-2",
        "vehicle_id": "v-dup-2",
        "quoted_price_lkr": 2400.0,
        "farmer_approved": True,
        "driver_approved": True
    }
    r2 = client.post("/api/v1/bookings", json=b2_payload, headers=auth_header("f-dup-safe", "farmer"))
    assert r2.status_code == 409
    assert r2.json()["code"] == "ORDER_ALREADY_BOOKED"


def test_idempotent_offer_responses(client: TestClient, db: Session):
    """Driver responses are idempotent: submitting identical accept/reject returns already_processed: True."""
    now = datetime.now(timezone.utc)
    uf = User(id="f-idem-01", display_name="Farmer Idem", phone="+94779991106", role="farmer", hashed_password=hash_password("Pass@1234"), is_active=True)
    pf = FarmerProfile(user_id="f-idem-01", district="Badulla")
    ud = User(id="d-idem-01", display_name="Driver Idem", phone="+94779991107", role="driver", hashed_password=hash_password("Pass@1234"), is_active=True)
    pd = DriverProfile(user_id="d-idem-01", licence_ref="LIC-IDEM", status="active")
    v = Vehicle(id="v-idem-01", driver_id="d-idem-01", vehicle_type="Lorry", max_capacity_kg=1000.0, available_capacity_kg=600.0, km_per_litre=10.0, status="active")
    order = CargoOrder(
        id="ord-idem-01",
        farmer_id="f-idem-01",
        cargo_type="Cabbage",
        quantity=5,
        unit="bags",
        weight_kg=100.0,
        pickup_label="Welimada",
        pickup_lat=6.90, pickup_lon=80.90,
        dropoff_label="Colombo",
        dropoff_lat=6.93, dropoff_lon=79.85,
        deadline=now + timedelta(hours=8),
        status="OFFER_SENT"
    )
    offer = Offer(
        id="off-idem-01",
        order_id="ord-idem-01",
        driver_id="d-idem-01",
        vehicle_id="v-idem-01",
        offered_price_lkr=2800.0,
        status="PENDING",
        created_at=now,
        expires_at=now + timedelta(hours=1)
    )
    db.add_all([uf, pf, ud, pd, v, order, offer])
    db.commit()

    # First response: Accept
    r1 = client.post(
        "/api/v1/offers/off-idem-01/respond",
        json={"driver_id": "d-idem-01", "accept": True},
        headers=auth_header("d-idem-01", "driver")
    )
    assert r1.status_code == 200
    assert r1.json()["already_processed"] is False
    assert r1.json()["status"] == "ACCEPTED"

    # Repeat response: Idempotent acknowledgment
    r2 = client.post(
        "/api/v1/offers/off-idem-01/respond",
        json={"driver_id": "d-idem-01", "accept": True},
        headers=auth_header("d-idem-01", "driver")
    )
    assert r2.status_code == 200
    assert r2.json()["already_processed"] is True
    assert r2.json()["status"] == "ACCEPTED"


def test_capacity_deduction_and_safe_restoration(client: TestClient, db: Session):
    """Capacity is deducted exactly once on booking confirmation, and restored on cancellation."""
    now = datetime.now(timezone.utc)
    uf = User(id="f-cap-res", display_name="Farmer CR", phone="+94779991108", role="farmer", hashed_password=hash_password("Pass@1234"), is_active=True)
    pf = FarmerProfile(user_id="f-cap-res", district="Badulla")
    ud = User(id="d-cap-res", display_name="Driver CR", phone="+94779991109", role="driver", hashed_password=hash_password("Pass@1234"), is_active=True)
    pd = DriverProfile(user_id="d-cap-res", licence_ref="LIC-CR", status="active")
    v = Vehicle(id="v-cap-res", driver_id="d-cap-res", vehicle_type="Lorry", max_capacity_kg=1000.0, available_capacity_kg=500.0, km_per_litre=10.0, status="active")
    order = CargoOrder(
        id="ord-cap-res-01",
        farmer_id="f-cap-res",
        cargo_type="Tea",
        quantity=10,
        unit="sacks",
        weight_kg=200.0,
        pickup_label="Badulla",
        pickup_lat=6.99, pickup_lon=81.05,
        dropoff_label="Colombo",
        dropoff_lat=6.93, dropoff_lon=79.85,
        deadline=now + timedelta(hours=10),
        status="DRIVER_ACCEPTED"
    )
    db.add_all([uf, pf, ud, pd, v, order])
    db.commit()

    # 1. Confirm booking: available capacity decreases from 500 to 300
    conf_payload = {
        "order_id": "ord-cap-res-01",
        "driver_id": "d-cap-res",
        "vehicle_id": "v-cap-res",
        "quoted_price_lkr": 4000.0,
        "farmer_approved": True,
        "driver_approved": True
    }
    r_conf = client.post("/api/v1/bookings", json=conf_payload, headers=auth_header("f-cap-res", "farmer"))
    assert r_conf.status_code == 201
    booking_id = r_conf.json()["id"]

    db.commit()
    v_mid = db.query(Vehicle).filter(Vehicle.id == "v-cap-res").first()
    assert float(v_mid.available_capacity_kg) == 300.0

    # 2. Cancel booking: available capacity restored back to 500
    r_cancel = client.patch(
        f"/api/v1/bookings/{booking_id}/status",
        json={"status": "CANCELLED", "note": "Customer cancelled order"},
        headers=auth_header("d-cap-res", "driver")
    )
    assert r_cancel.status_code == 200

    db.commit()
    v_end = db.query(Vehicle).filter(Vehicle.id == "v-cap-res").first()
    assert float(v_end.available_capacity_kg) == 500.0

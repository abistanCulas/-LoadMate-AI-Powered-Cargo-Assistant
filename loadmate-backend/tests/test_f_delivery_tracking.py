import pytest
from datetime import datetime, timezone, timedelta
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.user import User, FarmerProfile
from app.models.driver import DriverProfile
from app.models.vehicle import Vehicle
from app.models.order import CargoOrder
from app.models.booking import Booking
from app.models.trip_event import TripEvent
from app.core.security import hash_password
from tests.conftest import auth_header


def test_delivery_status_lifecycle_and_trip_event_logging(client: TestClient, db: Session):
    """
    Test stepwise transition:
    CONFIRMED -> PICKUP_IN_PROGRESS -> PICKED_UP -> IN_TRANSIT -> DELIVERED.
    Verifies that TripEvents are immutably logged at each step.
    """
    now = datetime.now(timezone.utc)
    uf = User(id="f-trk-01", display_name="Farmer Trk", phone="+94771230001", role="farmer", hashed_password=hash_password("Pass@1234"), is_active=True)
    pf = FarmerProfile(user_id="f-trk-01", district="Badulla")
    ud = User(id="d-trk-01", display_name="Driver Trk", phone="+94771230002", role="driver", hashed_password=hash_password("Pass@1234"), is_active=True)
    pd = DriverProfile(user_id="d-trk-01", licence_ref="LIC-TRK1", status="active")
    v = Vehicle(id="v-trk-01", driver_id="d-trk-01", vehicle_type="Lorry", max_capacity_kg=1000.0, available_capacity_kg=400.0, km_per_litre=10.0, status="active")
    order = CargoOrder(
        id="ord-trk-01",
        farmer_id="f-trk-01",
        cargo_type="Cabbage",
        quantity=5,
        unit="bags",
        weight_kg=100.0,
        pickup_label="Welimada",
        pickup_lat=6.90, pickup_lon=80.90,
        dropoff_label="Peliyagoda",
        dropoff_lat=6.96, dropoff_lon=79.89,
        deadline=now + timedelta(hours=10),
        status="CONFIRMED"
    )
    booking = Booking(
        id="bk-trk-01",
        order_id="ord-trk-01",
        driver_id="d-trk-01",
        vehicle_id="v-trk-01",
        quoted_price_lkr=2800.0,
        confirmation_code="LM-TRK001",
        farmer_approved=True,
        driver_approved=True,
        status="CONFIRMED"
    )
    db.add_all([uf, pf, ud, pd, v, order, booking])
    db.commit()

    steps = [
        ("PICKUP_IN_PROGRESS", "En route to farm gate"),
        ("PICKED_UP", "Cargo loaded and verified"),
        ("IN_TRANSIT", "On A7 highway towards Colombo"),
        ("DELIVERED", "Handed over to buyer at Peliyagoda wholesale"),
    ]

    for next_status, note in steps:
        res = client.patch(
            "/api/v1/bookings/bk-trk-01/status",
            json={"status": next_status, "note": note, "location": "En route"},
            headers=auth_header("d-trk-01", "driver")
        )
        assert res.status_code == 200
        assert res.json()["status"] == next_status

    # Verify that TripEvents timeline was recorded in MySQL
    db.commit()
    events = db.query(TripEvent).filter(TripEvent.booking_id == "bk-trk-01").order_by(TripEvent.created_at.asc()).all()
    assert len(events) >= 4
    assert any("PICKED_UP" in e.message for e in events)
    assert any("DELIVERED" in e.message for e in events)


def test_reject_illegal_status_jump(client: TestClient, db: Session):
    """Attempting an illegal transition (e.g. CONFIRMED -> DELIVERED) returns HTTP 409 INVALID_STATE_TRANSITION."""
    now = datetime.now(timezone.utc)
    uf = User(id="f-jump-01", display_name="Farmer Jump", phone="+94771230003", role="farmer", hashed_password=hash_password("Pass@1234"), is_active=True)
    pf = FarmerProfile(user_id="f-jump-01", district="Nuwara Eliya")
    ud = User(id="d-jump-01", display_name="Driver Jump", phone="+94771230004", role="driver", hashed_password=hash_password("Pass@1234"), is_active=True)
    pd = DriverProfile(user_id="d-jump-01", licence_ref="LIC-JMP", status="active")
    v = Vehicle(id="v-jump-01", driver_id="d-jump-01", vehicle_type="Lorry", max_capacity_kg=1000.0, available_capacity_kg=500.0, km_per_litre=10.0, status="active")
    order = CargoOrder(
        id="ord-jump-01",
        farmer_id="f-jump-01",
        cargo_type="Carrots",
        quantity=5,
        unit="bags",
        weight_kg=100.0,
        pickup_label="Nuwara Eliya",
        pickup_lat=6.95, pickup_lon=80.78,
        dropoff_label="Colombo",
        dropoff_lat=6.93, dropoff_lon=79.85,
        deadline=now + timedelta(hours=8),
        status="CONFIRMED"
    )
    booking = Booking(
        id="bk-jump-01",
        order_id="ord-jump-01",
        driver_id="d-jump-01",
        vehicle_id="v-jump-01",
        quoted_price_lkr=3000.0,
        confirmation_code="LM-JUMP01",
        farmer_approved=True,
        driver_approved=True,
        status="CONFIRMED"
    )
    db.add_all([uf, pf, ud, pd, v, order, booking])
    db.commit()

    # Illegal jump from CONFIRMED directly to DELIVERED
    resp = client.patch(
        "/api/v1/bookings/bk-jump-01/status",
        json={"status": "DELIVERED"},
        headers=auth_header("d-jump-01", "driver")
    )
    assert resp.status_code == 409
    assert resp.json()["code"] == "INVALID_STATE_TRANSITION"


def test_delay_reporting_and_event_persistence(client: TestClient, db: Session):
    """Driver logs delay event; timeline updates without interrupting transit if deadline is not breached."""
    now = datetime.now(timezone.utc)
    uf = User(id="f-del-ev", display_name="Farmer DE", phone="+94771230005", role="farmer", hashed_password=hash_password("Pass@1234"), is_active=True)
    pf = FarmerProfile(user_id="f-del-ev", district="Badulla")
    ud = User(id="d-del-ev", display_name="Driver DE", phone="+94771230006", role="driver", hashed_password=hash_password("Pass@1234"), is_active=True)
    pd = DriverProfile(user_id="d-del-ev", licence_ref="LIC-DEV", status="active")
    v = Vehicle(id="v-del-ev", driver_id="d-del-ev", vehicle_type="Lorry", max_capacity_kg=1000.0, available_capacity_kg=500.0, km_per_litre=10.0, status="active")
    order = CargoOrder(
        id="ord-del-ev",
        farmer_id="f-del-ev",
        cargo_type="Tomatoes",
        quantity=10,
        unit="boxes",
        weight_kg=100.0,
        pickup_label="Badulla",
        pickup_lat=6.99, pickup_lon=81.05,
        dropoff_label="Colombo",
        dropoff_lat=6.93, dropoff_lon=79.85,
        deadline=now + timedelta(hours=12),  # generous deadline
        status="CONFIRMED"
    )
    booking = Booking(
        id="bk-del-ev",
        order_id="ord-del-ev",
        driver_id="d-del-ev",
        vehicle_id="v-del-ev",
        quoted_price_lkr=3500.0,
        confirmation_code="LM-DELEV01",
        farmer_approved=True,
        driver_approved=True,
        status="CONFIRMED"
    )
    db.add_all([uf, pf, ud, pd, v, order, booking])
    db.commit()

    # Log 20-minute tire puncture delay (deadline NOT breached)
    delay_res = client.post(
        "/api/v1/bookings/bk-del-ev/delay",
        json={"delay_minutes": 20.0, "reason": "Flat tyre replacement at Hatton service station", "location": "Hatton"},
        headers=auth_header("d-del-ev", "driver")
    )
    assert delay_res.status_code == 200
    d_data = delay_res.json()
    assert d_data["status"] == "DELAY_REPORTED"
    assert d_data["deadline_breached"] is False
    assert d_data["reassignment_recommended"] is False

    # Check trip timeline
    get_res = client.get("/api/v1/bookings/bk-del-ev", headers=auth_header("d-del-ev", "driver"))
    assert get_res.status_code == 200
    events = get_res.json()["trip_events"]
    assert any("Flat tyre replacement" in e["message"] for e in events)

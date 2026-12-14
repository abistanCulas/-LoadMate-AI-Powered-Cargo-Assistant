import pytest
from datetime import datetime, timezone, timedelta
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.user import User, FarmerProfile
from app.models.driver import DriverProfile
from app.models.vehicle import Vehicle
from app.models.order import CargoOrder
from app.core.security import hash_password
from tests.conftest import auth_header


def test_reject_negative_and_zero_weight(client: TestClient, db: Session):
    """Reject cargo orders with zero or negative weight (HTTP 422)."""
    user = User(id="f-val-w", display_name="Farmer W", phone="+94776660001", role="farmer", hashed_password=hash_password("Pass@1234"), is_active=True)
    db.add(user)
    db.commit()

    now = datetime.now(timezone.utc)
    base_payload = {
        "farmer_id": "f-val-w",
        "cargo_type": "Potatoes",
        "quantity": 10,
        "unit": "bags",
        "pickup": {"label": "Welimada", "latitude": 6.90, "longitude": 80.90},
        "dropoff": {"label": "Colombo", "latitude": 6.93, "longitude": 79.85},
        "deadline": (now + timedelta(hours=10)).isoformat(),
        "handling": ["perishable"],
        "language": "en"
    }

    # Zero weight
    p_zero = {**base_payload, "weight_kg": 0.0}
    r_zero = client.post("/api/v1/orders", json=p_zero, headers=auth_header("f-val-w", "farmer"))
    assert r_zero.status_code == 422
    assert r_zero.json()["code"] == "VALIDATION_ERROR"

    # Negative weight
    p_neg = {**base_payload, "weight_kg": -150.0}
    r_neg = client.post("/api/v1/orders", json=p_neg, headers=auth_header("f-val-w", "farmer"))
    assert r_neg.status_code == 422
    assert r_neg.json()["code"] == "VALIDATION_ERROR"


def test_reject_negative_quantity(client: TestClient, db: Session):
    """Reject orders with zero or negative quantity (HTTP 422)."""
    user = User(id="f-val-q", display_name="Farmer Q", phone="+94776660002", role="farmer", hashed_password=hash_password("Pass@1234"), is_active=True)
    db.add(user)
    db.commit()

    now = datetime.now(timezone.utc)
    p_bad = {
        "farmer_id": "f-val-q",
        "cargo_type": "Onions",
        "quantity": -5.0,
        "unit": "bags",
        "weight_kg": 100.0,
        "pickup": {"label": "Jaffna", "latitude": 9.66, "longitude": 80.01},
        "dropoff": {"label": "Colombo", "latitude": 6.93, "longitude": 79.85},
        "deadline": (now + timedelta(hours=10)).isoformat(),
        "handling": ["dry"],
        "language": "en"
    }
    r = client.post("/api/v1/orders", json=p_bad, headers=auth_header("f-val-q", "farmer"))
    assert r.status_code == 422
    assert r.json()["code"] == "VALIDATION_ERROR"


def test_reject_invalid_coordinates(client: TestClient, db: Session):
    """Reject latitude outside [-90, 90] and longitude outside [-180, 180] (HTTP 422)."""
    user = User(id="f-val-coord", display_name="Farmer Coord", phone="+94776660003", role="farmer", hashed_password=hash_password("Pass@1234"), is_active=True)
    db.add(user)
    db.commit()

    now = datetime.now(timezone.utc)
    # Latitude 105.0 is out of bounds
    p_bad_lat = {
        "farmer_id": "f-val-coord",
        "cargo_type": "Cabbage",
        "quantity": 10,
        "unit": "bags",
        "weight_kg": 100.0,
        "pickup": {"label": "Invalid Lat", "latitude": 105.0, "longitude": 80.0},
        "dropoff": {"label": "Colombo", "latitude": 6.93, "longitude": 79.85},
        "deadline": (now + timedelta(hours=10)).isoformat(),
        "handling": ["perishable"],
    }
    r_lat = client.post("/api/v1/orders", json=p_bad_lat, headers=auth_header("f-val-coord", "farmer"))
    assert r_lat.status_code == 422

    # Longitude 200.0 is out of bounds
    p_bad_lon = {
        "farmer_id": "f-val-coord",
        "cargo_type": "Cabbage",
        "quantity": 10,
        "unit": "bags",
        "weight_kg": 100.0,
        "pickup": {"label": "Colombo", "latitude": 6.93, "longitude": 79.85},
        "dropoff": {"label": "Invalid Lon", "latitude": 7.0, "longitude": 200.0},
        "deadline": (now + timedelta(hours=10)).isoformat(),
        "handling": ["perishable"],
    }
    r_lon = client.post("/api/v1/orders", json=p_bad_lon, headers=auth_header("f-val-coord", "farmer"))
    assert r_lon.status_code == 422


def test_reject_missing_required_fields(client: TestClient, db: Session):
    """Reject request missing required schema attributes (HTTP 422)."""
    user = User(id="f-val-miss", display_name="Farmer Miss", phone="+94776660004", role="farmer", hashed_password=hash_password("Pass@1234"), is_active=True)
    db.add(user)
    db.commit()

    # Missing pickup and dropoff
    incomplete_payload = {
        "farmer_id": "f-val-miss",
        "cargo_type": "Tea",
        "quantity": 10,
        "unit": "sacks",
        "weight_kg": 100.0
    }
    r = client.post("/api/v1/orders", json=incomplete_payload, headers=auth_header("f-val-miss", "farmer"))
    assert r.status_code == 422
    assert r.json()["code"] == "VALIDATION_ERROR"


def test_reject_past_deadlines(client: TestClient, db: Session):
    """Reject order deadlines set in the past (HTTP 422)."""
    user = User(id="f-val-dl", display_name="Farmer DL", phone="+94776660005", role="farmer", hashed_password=hash_password("Pass@1234"), is_active=True)
    db.add(user)
    db.commit()

    now = datetime.now(timezone.utc)
    past_payload = {
        "farmer_id": "f-val-dl",
        "cargo_type": "Cabbage",
        "quantity": 5,
        "unit": "bags",
        "weight_kg": 50.0,
        "pickup": {"label": "Kandy", "latitude": 7.29, "longitude": 80.63},
        "dropoff": {"label": "Colombo", "latitude": 6.93, "longitude": 79.85},
        "deadline": (now - timedelta(minutes=30)).isoformat(),  # PAST
        "handling": ["perishable"],
    }
    r = client.post("/api/v1/orders", json=past_payload, headers=auth_header("f-val-dl", "farmer"))
    assert r.status_code == 422


def test_reject_invalid_status_edits_on_locked_orders(client: TestClient, db: Session):
    """Return HTTP 409 ORDER_LOCKED when editing orders in CONFIRMED, IN_TRANSIT, DELIVERED, or CANCELLED."""
    now = datetime.now(timezone.utc)
    farmer = User(id="f-val-lock", display_name="Farmer Lk", phone="+94776660006", role="farmer", hashed_password=hash_password("Pass@1234"), is_active=True)
    farmer_prof = FarmerProfile(user_id="f-val-lock", district="Badulla")
    db.add_all([farmer, farmer_prof])
    db.commit()

    locked_statuses = ["CONFIRMED", "IN_TRANSIT", "DELIVERED", "CANCELLED"]
    for idx, st in enumerate(locked_statuses):
        order_id = f"ord-lock-{idx}"
        order = CargoOrder(
            id=order_id,
            farmer_id="f-val-lock",
            cargo_type="Carrots",
            quantity=10,
            unit="bags",
            weight_kg=100.0,
            pickup_label="Welimada",
            pickup_lat=6.90, pickup_lon=80.90,
            dropoff_label="Colombo",
            dropoff_lat=6.93, dropoff_lon=79.85,
            deadline=now + timedelta(hours=10),
            status=st
        )
        db.add(order)
        db.commit()

        # Attempt to edit should fail with 409
        resp = client.patch(
            f"/api/v1/orders/{order_id}",
            json={"cargo_type": "Sweet Carrots"},
            headers=auth_header("f-val-lock", "farmer")
        )
        assert resp.status_code == 409
        assert resp.json()["code"] == "ORDER_LOCKED"

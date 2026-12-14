import pytest
from datetime import datetime, timezone, timedelta
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
import jwt

from app.models.user import User, FarmerProfile
from app.models.driver import DriverProfile
from app.models.vehicle import Vehicle
from app.models.order import CargoOrder
from app.models.offer import Offer
from app.core.security import hash_password, create_access_token
from app.core.config import settings
from tests.conftest import auth_header


def test_unauthenticated_request_rejected_with_401(client: TestClient):
    """Ensure missing Bearer token returns 401 AUTHENTICATION_REQUIRED with standardized format."""
    r = client.get("/api/v1/orders")
    assert r.status_code == 401
    data = r.json()
    assert data["code"] == "AUTHENTICATION_REQUIRED"
    assert "error" in data


def test_invalid_and_expired_jwt_tokens(client: TestClient):
    """Ensure tampered or expired JWT tokens return 401."""
    # 1. Tampered / malformed token
    bad_header = {"Authorization": "Bearer not.a.valid.jwt.token"}
    r1 = client.get("/api/v1/orders", headers=bad_header)
    assert r1.status_code == 401
    assert r1.json()["code"] == "INVALID_TOKEN"

    # 2. Expired token
    expired_payload = {
        "sub": "user-expired",
        "role": "farmer",
        "exp": datetime.now(timezone.utc) - timedelta(hours=1)  # expired in past
    }
    expired_token = jwt.encode(expired_payload, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    r2 = client.get("/api/v1/orders", headers={"Authorization": f"Bearer {expired_token}"})
    assert r2.status_code == 401
    assert r2.json()["code"] == "TOKEN_EXPIRED"


def test_farmer_order_isolation_prevents_cross_access(client: TestClient, db: Session):
    """Farmer A cannot view, list, or modify Farmer B's order (HTTP 403 FORBIDDEN)."""
    now = datetime.now(timezone.utc)
    fa = User(id="f-iso-a", display_name="Farmer A", phone="+94777770001", role="farmer", hashed_password=hash_password("Pass@1234"), is_active=True)
    fb = User(id="f-iso-b", display_name="Farmer B", phone="+94777770002", role="farmer", hashed_password=hash_password("Pass@1234"), is_active=True)
    pa = FarmerProfile(user_id="f-iso-a", district="Badulla")
    pb = FarmerProfile(user_id="f-iso-b", district="Matale")

    order_b = CargoOrder(
        id="ord-private-b",
        farmer_id="f-iso-b",
        cargo_type="Potatoes",
        quantity=10,
        unit="bags",
        weight_kg=100.0,
        pickup_label="Matale",
        pickup_lat=7.46, pickup_lon=80.62,
        dropoff_label="Colombo",
        dropoff_lat=6.93, dropoff_lon=79.85,
        deadline=now + timedelta(hours=8),
        status="PENDING_MATCHING"
    )
    db.add_all([fa, fb, pa, pb, order_b])
    db.commit()

    # Farmer A tries to GET Farmer B's order -> 403
    r_get = client.get("/api/v1/orders/ord-private-b", headers=auth_header("f-iso-a", "farmer"))
    assert r_get.status_code == 403
    assert r_get.json()["code"] == "FORBIDDEN"

    # Farmer A tries to PATCH Farmer B's order -> 403
    r_patch = client.patch(
        "/api/v1/orders/ord-private-b",
        json={"cargo_type": "Hacked Potatoes"},
        headers=auth_header("f-iso-a", "farmer")
    )
    assert r_patch.status_code == 403
    assert r_patch.json()["code"] == "FORBIDDEN"

    # Farmer A listing orders sees 0 orders
    r_list = client.get("/api/v1/orders", headers=auth_header("f-iso-a", "farmer"))
    assert r_list.status_code == 200
    assert len(r_list.json()) == 0


def test_driver_cannot_respond_to_another_drivers_offer(client: TestClient, db: Session):
    """Driver B cannot accept or reject an offer assigned to Driver A (HTTP 403 FORBIDDEN)."""
    now = datetime.now(timezone.utc)
    uf = User(id="f-sec-01", display_name="Farmer Sec", phone="+94777770003", role="farmer", hashed_password=hash_password("Pass@1234"), is_active=True)
    pf = FarmerProfile(user_id="f-sec-01", district="Badulla")
    da = User(id="d-sec-a", display_name="Driver A", phone="+94777770004", role="driver", hashed_password=hash_password("Pass@1234"), is_active=True)
    db_u = User(id="d-sec-b", display_name="Driver B", phone="+94777770005", role="driver", hashed_password=hash_password("Pass@1234"), is_active=True)
    pa = DriverProfile(user_id="d-sec-a", licence_ref="LIC-SECA", status="active")
    pb = DriverProfile(user_id="d-sec-b", licence_ref="LIC-SECB", status="active")
    v = Vehicle(id="v-sec-a", driver_id="d-sec-a", vehicle_type="Lorry", max_capacity_kg=1000.0, available_capacity_kg=800.0, km_per_litre=10.0, status="active")

    order = CargoOrder(
        id="ord-sec-01",
        farmer_id="f-sec-01",
        cargo_type="Cabbage",
        quantity=5,
        unit="bags",
        weight_kg=100.0,
        pickup_label="Welimada",
        pickup_lat=6.90, pickup_lon=80.90,
        dropoff_label="Colombo",
        dropoff_lat=6.93, dropoff_lon=79.85,
        deadline=now + timedelta(hours=12),
        status="OFFER_SENT"
    )
    offer = Offer(
        id="off-sec-01",
        order_id="ord-sec-01",
        driver_id="d-sec-a",  # Assigned to Driver A
        vehicle_id="v-sec-a",
        offered_price_lkr=3000.0,
        status="PENDING",
        created_at=now,
        expires_at=now + timedelta(hours=1),
    )
    db.add_all([uf, pf, da, db_u, pa, pb, v, order, offer])
    db.commit()

    # Driver B attempts to accept Driver A's offer
    resp = client.post(
        "/api/v1/offers/off-sec-01/respond",
        json={"driver_id": "d-sec-b", "accept": True},
        headers=auth_header("d-sec-b", "driver")
    )
    assert resp.status_code == 403
    assert resp.json()["code"] == "FORBIDDEN"


def test_telegram_webhook_secret_enforcement(client: TestClient):
    """Enforce X-Telegram-Bot-Api-Secret-Token validation against TELEGRAM_WEBHOOK_SECRET (HTTP 403)."""
    old_secret = settings.TELEGRAM_WEBHOOK_SECRET
    try:
        settings.TELEGRAM_WEBHOOK_SECRET = "production-loadmate-webhook-secret-999"

        # 1. Missing header
        r1 = client.post("/api/v1/telegram/webhook", json={"update_id": 12345})
        assert r1.status_code == 403
        assert r1.json()["code"] == "INVALID_WEBHOOK_SECRET"

        # 2. Invalid header
        r2 = client.post(
            "/api/v1/telegram/webhook",
            json={"update_id": 12345},
            headers={"X-Telegram-Bot-Api-Secret-Token": "wrong-secret-token"}
        )
        assert r2.status_code == 403
        assert r2.json()["code"] == "INVALID_WEBHOOK_SECRET"

        # 3. Correct secret token succeeds
        r3 = client.post(
            "/api/v1/telegram/webhook",
            json={"update_id": 12345},
            headers={"X-Telegram-Bot-Api-Secret-Token": "production-loadmate-webhook-secret-999"}
        )
        assert r3.status_code == 200
        assert r3.json()["ok"] is True

    finally:
        settings.TELEGRAM_WEBHOOK_SECRET = old_secret

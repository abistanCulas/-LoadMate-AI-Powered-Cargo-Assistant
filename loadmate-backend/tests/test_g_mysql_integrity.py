import pytest
from datetime import datetime, timezone, timedelta
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.models.user import User, FarmerProfile
from app.models.driver import DriverProfile
from app.models.vehicle import Vehicle
from app.models.order import CargoOrder
from app.models.booking import Booking
from app.core.security import hash_password


def test_foreign_key_constraint_enforcement(db: Session):
    """Verify MySQL 8 InnoDB enforces foreign key constraints when inserting child rows with non-existent parent IDs."""
    # Attempt to insert a vehicle with a non-existent driver_id
    orphan_vehicle = Vehicle(
        id="v-orphan-01",
        driver_id="non-existent-driver-id-9999",
        vehicle_type="Lorry",
        max_capacity_kg=1000.0,
        available_capacity_kg=1000.0,
        km_per_litre=10.0,
        status="active"
    )
    db.add(orphan_vehicle)
    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback()


def test_unique_phone_constraint_enforcement(db: Session):
    """Verify MySQL unique constraint on users.phone prevents duplicate phone registrations."""
    u1 = User(
        id="u-phone-1",
        display_name="User Phone 1",
        phone="+94770009999",
        role="farmer",
        hashed_password=hash_password("Pass@1234"),
        is_active=True
    )
    db.add(u1)
    db.commit()

    # Second user with identical phone number
    u2 = User(
        id="u-phone-2",
        display_name="User Phone 2",
        phone="+94770009999",  # DUPLICATE
        role="driver",
        hashed_password=hash_password("Pass@1234"),
        is_active=True
    )
    db.add(u2)
    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback()


def test_unique_telegram_chat_id_constraint(db: Session):
    """Verify MySQL unique index on users.telegram_chat_id prevents conflicting bot chat mappings."""
    u1 = User(
        id="u-tg-1",
        display_name="User TG 1",
        phone="+94770008888",
        telegram_chat_id="987654321",
        role="driver",
        hashed_password=hash_password("Pass@1234"),
        is_active=True
    )
    db.add(u1)
    db.commit()

    u2 = User(
        id="u-tg-2",
        display_name="User TG 2",
        phone="+94770007777",
        telegram_chat_id="987654321",  # DUPLICATE CHAT ID
        role="farmer",
        hashed_password=hash_password("Pass@1234"),
        is_active=True
    )
    db.add(u2)
    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback()


def test_transaction_rollback_preserves_database_consistency(db: Session):
    """Verify that a session rollback leaves the MySQL database in its exact pre-transaction state."""
    # Count initial users
    initial_count = db.query(User).count()

    # Begin partial transaction
    u_valid = User(
        id="u-trans-valid",
        display_name="Valid Temp User",
        phone="+94770005555",
        role="farmer",
        hashed_password=hash_password("Pass@1234"),
        is_active=True
    )
    db.add(u_valid)
    db.flush()  # pushed to transaction buffer

    # Simulate an error / exception leading to rollback
    db.rollback()

    # Verify count is completely restored
    after_count = db.query(User).count()
    assert after_count == initial_count
    assert db.query(User).filter(User.id == "u-trans-valid").first() is None


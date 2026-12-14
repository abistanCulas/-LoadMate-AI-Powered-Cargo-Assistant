import os
import sys
from datetime import datetime, timezone, timedelta
from typing import Generator
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, Session

# Add backend directory to sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.db.base import Base
# Import all models to register with Base.metadata
from app.models import (
    user,
    driver,
    vehicle,
    trip,
    order,
    match,
    offer,
    booking,
    trip_event,
)
from app.main import app as fastapi_app
from app.api.deps import get_db
from app.core.security import create_access_token

TEST_DATABASE_URL = os.getenv(
    "TEST_DATABASE_URL",
    "mysql+pymysql://root:1234@127.0.0.1:3306/loadmate_test?charset=utf8mb4"
)

# Real MySQL engine for testing
test_engine = create_engine(
    TEST_DATABASE_URL,
    pool_pre_ping=True,
    pool_recycle=3600,
)

TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


def override_get_db() -> Generator[Session, None, None]:
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


fastapi_app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(scope="session", autouse=True)
def initialize_test_database():
    """Ensure all MySQL tables exist on loadmate_test before running test suite."""
    Base.metadata.create_all(bind=test_engine)
    yield


@pytest.fixture(autouse=True)
def clean_database():
    """Clean all tables before each test to guarantee complete test isolation in MySQL."""
    with test_engine.connect() as conn:
        conn.execute(text("SET FOREIGN_KEY_CHECKS = 0;"))
        for table in reversed(Base.metadata.sorted_tables):
            conn.execute(text(f"TRUNCATE TABLE `{table.name}`;"))
        conn.execute(text("SET FOREIGN_KEY_CHECKS = 1;"))
        conn.commit()
    yield


@pytest.fixture
def client() -> Generator[TestClient, None, None]:
    """TestClient instance configured for app."""
    with TestClient(fastapi_app) as test_client:
        yield test_client


@pytest.fixture
def db() -> Generator[Session, None, None]:
    """Direct database session fixture for test data setup."""
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()


def auth_header(user_id: str, role: str = "farmer") -> dict:
    """Generate a valid JWT bearer authorization header for tests."""
    token = create_access_token(data={"sub": user_id, "role": role})
    return {"Authorization": f"Bearer {token}"}

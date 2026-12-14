"""
Authentication & Profile Management Router
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from backend.database import get_db
from backend.models import User, DriverProfile
from backend.schemas import UserCreate, UserLogin, UserResponse

router = APIRouter(prefix="/auth", tags=["Authentication"])

@router.post("/register", response_model=UserResponse)
def register_user(payload: UserCreate, db: Session = Depends(get_db)):
    # Check if user already exists
    existing = db.query(User).filter(User.email == payload.email).first()
    if existing:
        return existing  # Return existing user for smooth demo experience

    user = User(
        name=payload.name,
        email=payload.email,
        phone=payload.phone,
        location=payload.location or "Sri Lanka",
        role=payload.role,
        language=payload.language or "English",
        password_hash="mock_hashed_secret",
        is_active=True
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    # If registered as driver, create driver profile automatically
    if payload.role == "driver" and payload.vehicle_number:
        profile = DriverProfile(
            user_id=user.id,
            vehicle_number=payload.vehicle_number.upper(),
            vehicle_type=payload.vehicle_type or "Mini Truck",
            max_capacity_kg=1500.0,
            current_capacity_kg=1500.0,
            is_online=True,
            rating=4.9
        )
        db.add(profile)
        db.commit()

    return user

@router.post("/login")
def login_user(payload: UserLogin, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email).first()
    if not user:
        # Create user dynamically for demo if does not exist
        user = User(
            name=payload.email.split("@")[0].capitalize(),
            email=payload.email,
            phone="0771234567",
            role=payload.role or "farmer",
            language="English"
        )
        db.add(user)
        db.commit()
        db.refresh(user)

    return {
        "status": "success",
        "user": {
            "id": user.id,
            "name": user.name,
            "email": user.email,
            "role": user.role,
            "language": user.language,
        },
        "token": f"lm_jwt_token_{user.id}"
    }

@router.get("/users/{user_id}", response_model=UserResponse)
def get_user_profile(user_id: str, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user

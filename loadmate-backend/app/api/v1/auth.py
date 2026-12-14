from datetime import timedelta
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_current_user
from app.core.config import settings
from app.core.security import hash_password, verify_password, create_access_token
from app.models.user import User, FarmerProfile
from app.models.driver import DriverProfile
from app.schemas.auth import UserRegister, UserLogin, TokenResponse, CurrentUserResponse

router = APIRouter(prefix="/auth", tags=["auth"])

@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: UserRegister, db: Session = Depends(get_db)):
    """
    Register a new farmer, driver, or admin account.
    Returns JWT access token with role and profile metadata.
    """
    valid_roles = ["farmer", "driver", "admin"]
    if payload.role not in valid_roles:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "code": "INVALID_ROLE",
                "message": f"Role must be one of {valid_roles}",
                "details": {"role": payload.role}
            }
        )

    # Check phone uniqueness
    existing_phone = db.query(User).filter(User.phone == payload.phone).first()
    if existing_phone:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "code": "PHONE_ALREADY_EXISTS",
                "message": f"A user with phone number '{payload.phone}' already exists",
                "details": {"phone": payload.phone}
            }
        )

    # Check telegram uniqueness if provided
    if payload.telegram_chat_id:
        existing_tg = db.query(User).filter(User.telegram_chat_id == payload.telegram_chat_id).first()
        if existing_tg:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={
                    "code": "TELEGRAM_ALREADY_EXISTS",
                    "message": "This Telegram account is already linked to another user",
                    "details": {"telegram_chat_id": payload.telegram_chat_id}
                }
            )

    # Role validation checks
    if payload.role == "driver" and not payload.licence_ref:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "code": "MISSING_DRIVER_LICENCE",
                "message": "licence_ref is required for driver registration",
                "details": {"role": "driver"}
            }
        )

    hashed_pw = hash_password(payload.password)
    user = User(
        display_name=payload.display_name,
        phone=payload.phone,
        telegram_chat_id=payload.telegram_chat_id,
        role=payload.role,
        preferred_language=payload.preferred_language,
        hashed_password=hashed_pw,
        is_active=True,
    )
    db.add(user)
    db.flush()

    if payload.role == "farmer":
        farmer = FarmerProfile(
            user_id=user.id,
            district=payload.district or "Colombo",
            organisation=payload.organisation,
        )
        db.add(farmer)
    elif payload.role == "driver":
        driver = DriverProfile(
            user_id=user.id,
            licence_ref=payload.licence_ref,
            status="active",
            rating=5.0,
        )
        db.add(driver)

    db.commit()
    db.refresh(user)

    expires_delta = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    token = create_access_token(
        data={"sub": user.id, "role": user.role, "phone": user.phone},
        expires_delta=expires_delta
    )

    return TokenResponse(
        access_token=token,
        token_type="Bearer",
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user_id=user.id,
        display_name=user.display_name,
        role=user.role,
        preferred_language=user.preferred_language,
        phone=user.phone,
    )


@router.post("/login", response_model=TokenResponse)
def login(payload: UserLogin, db: Session = Depends(get_db)):
    """
    Authenticate by phone and password. Returns Bearer JWT token.
    """
    user = db.query(User).filter(User.phone == payload.phone).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "code": "INVALID_CREDENTIALS",
                "message": "Invalid phone number or password",
                "details": {}
            },
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "code": "USER_INACTIVE",
                "message": "User account has been deactivated",
                "details": {"user_id": user.id}
            }
        )

    expires_delta = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    token = create_access_token(
        data={"sub": user.id, "role": user.role, "phone": user.phone},
        expires_delta=expires_delta
    )

    return TokenResponse(
        access_token=token,
        token_type="Bearer",
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user_id=user.id,
        display_name=user.display_name,
        role=user.role,
        preferred_language=user.preferred_language,
        phone=user.phone,
    )


@router.get("/me", response_model=CurrentUserResponse)
def get_current_user_profile(current_user: User = Depends(get_current_user)):
    """
    Retrieve profile details for the currently authenticated user.
    """
    return current_user


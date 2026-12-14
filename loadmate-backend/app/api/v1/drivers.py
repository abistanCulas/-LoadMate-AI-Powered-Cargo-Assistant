from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_current_user, require_role
from app.core.security import hash_password
from app.models.user import User
from app.models.driver import DriverProfile
from app.schemas.driver import DriverCreate, DriverResponse

router = APIRouter(prefix="/drivers", tags=["drivers"])

def to_driver_response(driver: DriverProfile) -> DriverResponse:
    user = driver.user
    return DriverResponse(
        user_id=driver.user_id,
        display_name=user.display_name if user else "Driver",
        phone=user.phone if user else "",
        telegram_chat_id=user.telegram_chat_id if user else None,
        preferred_language=user.preferred_language if user else "en",
        licence_ref=driver.licence_ref,
        status=driver.status,
        rating=driver.rating,
        created_at=user.created_at if user else driver.created_at,
    )


@router.post("", response_model=DriverResponse, status_code=status.HTTP_201_CREATED)
def create_driver(
    payload: DriverCreate,
    current_user: User = Depends(require_role(["admin"])),
    db: Session = Depends(get_db)
):
    """Admin-only manual driver creation endpoint."""
    existing_phone = db.query(User).filter(User.phone == payload.phone).first()
    if existing_phone:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "PHONE_ALREADY_EXISTS", "message": f"Phone {payload.phone} already registered", "details": {}}
        )

    user = User(
        display_name=payload.display_name,
        phone=payload.phone,
        telegram_chat_id=payload.telegram_chat_id,
        role="driver",
        preferred_language=payload.preferred_language,
        hashed_password=hash_password("Pass@1234"),
        is_active=True,
    )
    db.add(user)
    db.flush()

    driver_profile = DriverProfile(
        user_id=user.id,
        licence_ref=payload.licence_ref,
        status=payload.status,
        rating=payload.rating,
    )
    db.add(driver_profile)
    db.commit()
    db.refresh(driver_profile)
    return to_driver_response(driver_profile)


@router.get("", response_model=List[DriverResponse])
def list_drivers(
    status_filter: Optional[str] = Query(None, alias="status"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    query = db.query(DriverProfile)
    if status_filter:
        query = query.filter(DriverProfile.status == status_filter)

    drivers = query.offset(skip).limit(limit).all()
    return [to_driver_response(d) for d in drivers]


@router.get("/{driver_id}", response_model=DriverResponse)
def get_driver(
    driver_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    driver = db.query(DriverProfile).filter(DriverProfile.user_id == driver_id).first()
    if not driver:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "DRIVER_NOT_FOUND", "message": f"Driver {driver_id} not found", "details": {"driver_id": driver_id}}
        )
    return to_driver_response(driver)

from collections import OrderedDict
from typing import Dict, Any, Optional
from fastapi import APIRouter, Header, HTTPException, Depends, status, Request
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.logging import logger
from app.api.deps import get_db
from app.models.user import User
from app.models.order import CargoOrder
from app.models.booking import Booking
from app.models.offer import Offer
from app.services.booking_service import booking_service, BookingStateError
from app.services.order_service import order_service, OrderLifecycleError

router = APIRouter(prefix="/telegram", tags=["telegram"])

# In-memory LRU cache for update_id deduplication (up to 10,000 updates)
MAX_DEDUP_CACHE_SIZE = 10000
_processed_update_ids: OrderedDict[int, bool] = OrderedDict()


def is_duplicate_update(update_id: int) -> bool:
    """Check if update_id has already been processed, record it if not."""
    if update_id in _processed_update_ids:
        return True
    _processed_update_ids[update_id] = True
    if len(_processed_update_ids) > MAX_DEDUP_CACHE_SIZE:
        _processed_update_ids.popitem(last=False)
    return False


@router.post("/webhook")
async def telegram_webhook(
    request: Request,
    x_telegram_bot_api_secret_token: Optional[str] = Header(None, alias="X-Telegram-Bot-Api-Secret-Token"),
    db: Session = Depends(get_db)
):
    """
    Authoritative Telegram webhook endpoint:
    1. Validates X-Telegram-Bot-Api-Secret-Token against TELEGRAM_WEBHOOK_SECRET.
    2. Deduplicates update_ids to prevent replay attacks and duplicate processing.
    3. Maps telegram_chat_id to registered and active users.
    4. Routes driver actions (accept/reject offer) and farmer queries through booking_service and order_service.
    """
    # 1. Validate Secret Token if configured
    configured_secret = settings.TELEGRAM_WEBHOOK_SECRET
    if configured_secret:
        if not x_telegram_bot_api_secret_token or x_telegram_bot_api_secret_token != configured_secret:
            logger.warning("Telegram webhook received with invalid or missing secret token.")
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"code": "INVALID_WEBHOOK_SECRET", "message": "Invalid Telegram webhook secret token", "details": {}}
            )

    try:
        payload = await request.json()
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "INVALID_JSON_PAYLOAD", "message": "Could not parse JSON payload", "details": {"error": str(e)}}
        )

    # 2. Deduplicate update_id
    update_id = payload.get("update_id")
    if update_id is not None:
        if is_duplicate_update(update_id):
            logger.info(f"Duplicate Telegram update {update_id} ignored.")
            return {"ok": True, "duplicate": True, "message": f"Update {update_id} already processed."}

    # 3. Extract chat info and action payload
    message = payload.get("message")
    callback_query = payload.get("callback_query")

    chat_id = None
    user_text = ""
    callback_data = ""

    if callback_query:
        chat_id = str(callback_query.get("from", {}).get("id"))
        callback_data = callback_query.get("data", "")
    elif message:
        chat_id = str(message.get("chat", {}).get("id"))
        user_text = message.get("text", "").strip()

    if not chat_id:
        return {"ok": True, "message": "No chat or callback query detected in update."}

    # 4. Map chat_id to authenticated User
    user = db.query(User).filter(User.telegram_chat_id == chat_id, User.is_active == True).first()
    if not user:
        logger.info(f"Telegram chat_id {chat_id} is not mapped to any registered LoadMate user.")
        return {
            "ok": True,
            "mapped": False,
            "chat_id": chat_id,
            "message": "User not linked to any active LoadMate account. Please register with your Telegram ID."
        }

    # 5. Route Callback Query Actions (Driver Accept/Reject Offer)
    if callback_query and callback_data:
        parts = callback_data.split(":")
        action_name = parts[0].lower()
        target_id = parts[1] if len(parts) > 1 else ""

        if action_name in ["accept", "reject"] and target_id:
            accept = (action_name == "accept")
            try:
                result = booking_service.record_driver_response(
                    db=db,
                    offer_id=target_id,
                    driver_id=user.id,
                    accept=accept,
                    rejection_reason="Declined via Telegram inline button" if not accept else None,
                )
                return {
                    "ok": True,
                    "action": f"offer_{action_name}",
                    "user_id": user.id,
                    "result": result
                }
            except BookingStateError as e:
                return {
                    "ok": False,
                    "error_code": e.code,
                    "message": e.message
                }

    # 6. Route Text Commands
    if user_text.startswith("/status"):
        if user.role == "driver":
            bookings = (
                db.query(Booking)
                .filter(Booking.driver_id == user.id)
                .order_by(Booking.created_at.desc())
                .limit(5)
                .all()
            )
            return {
                "ok": True,
                "role": "driver",
                "active_bookings": len(bookings),
                "bookings": [{"id": b.id, "status": b.status, "code": b.confirmation_code} for b in bookings]
            }
        else:
            orders = (
                db.query(CargoOrder)
                .filter(CargoOrder.farmer_id == user.id)
                .order_by(CargoOrder.created_at.desc())
                .limit(5)
                .all()
            )
            return {
                "ok": True,
                "role": "farmer",
                "orders_count": len(orders),
                "orders": [{"id": o.id, "status": o.status, "cargo_type": o.cargo_type} for o in orders]
            }

    return {
        "ok": True,
        "mapped": True,
        "user_id": user.id,
        "role": user.role,
        "language": user.preferred_language,
        "message": f"Welcome back, {user.display_name}. LoadMate dispatch agent is active."
    }


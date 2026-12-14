"""
Telegram Webhook Handler Router
Processes button callbacks ([Accept], [Reject]) from drivers on Telegram.
"""

from fastapi import APIRouter, Request, Depends
from sqlalchemy.orm import Session
from backend.database import get_db
from backend.models import Order, DriverProfile, TrackingEvent
from backend.telegram_bot import send_booking_confirmation

router = APIRouter(prefix="/telegram", tags=["Telegram Webhook"])

@router.post("/webhook")
async def telegram_webhook(request: Request, db: Session = Depends(get_db)):
    data = await request.json()
    
    # Check for callback query (inline button press)
    callback = data.get("callback_query")
    if callback:
        cb_data = callback.get("data", "")
        chat_id = str(callback.get("message", {}).get("chat", {}).get("id", ""))
        driver_user = callback.get("from", {})
        
        if cb_data.startswith("accept:"):
            order_id = cb_data.split(":")[1]
            order = db.query(Order).filter((Order.id == order_id) | (Order.order_code == order_id)).first()
            if order:
                order.status = "Accepted"
                # Add event
                event = TrackingEvent(
                    order_id=order.id,
                    status="Driver Matched",
                    description="Driver accepted via Telegram Bot."
                )
                db.add(event)
                db.commit()

                send_booking_confirmation(
                    chat_id=chat_id,
                    order_code=order.order_code,
                    driver_name=driver_user.get("first_name", "Driver"),
                    vehicle_number="Verified Truck"
                )
                return {"status": "ok", "action": "accepted"}

        elif cb_data.startswith("reject:"):
            order_id = cb_data.split(":")[1]
            # Handle rejection / trigger re-matching
            return {"status": "ok", "action": "rejected"}

    return {"status": "ignored"}

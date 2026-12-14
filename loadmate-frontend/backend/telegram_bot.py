"""
LoadMate Telegram Bot Service
Dispatches real-time cargo alerts to drivers with interactive Accept/Reject buttons.
"""

import requests
from typing import Dict, Any, Optional
from backend.config import settings

def send_driver_load_alert(
    chat_id: str,
    order: Dict[str, Any],
    driver_earnings_lkr: float,
    detour_km: float
) -> Dict[str, Any]:
    """
    Sends interactive message with [Accept] and [Reject] buttons to driver's Telegram.
    """
    if not settings.TELEGRAM_BOT_TOKEN or not chat_id:
        # Simulated Telegram Dispatch
        return {
            "status": "simulated",
            "message": f"Telegram alert logged for chat {chat_id}: New load {order.get('cargo_type')}"
        }

    url = f"https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}/sendMessage"

    text = (
        f"🚜 *New LoadMate Cargo Request!*\n\n"
        f"📦 *Cargo:* {order.get('cargo_type')} ({order.get('weight_kg')} kg)\n"
        f"📍 *Pickup:* {order.get('pickup_location')}\n"
        f"🏁 *Destination:* {order.get('destination_location')}\n"
        f"💰 *Net Earnings:* Rs. {driver_earnings_lkr:,.0f}\n"
        f"🔄 *Detour:* +{detour_km:.1f} km\n"
        f"⏰ *Deadline:* {order.get('deadline', 'Today')}\n\n"
        f"Would you like to accept this return-trip load?"
    )

    order_id = str(order.get("id"))
    keyboard = {
        "inline_keyboard": [
            [
                {"text": "✅ Accept Load", "callback_data": f"accept:{order_id}"},
                {"text": "❌ Reject", "callback_data": f"reject:{order_id}"}
            ]
        ]
    }

    payload = {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "Markdown",
        "reply_markup": keyboard
    }

    try:
        resp = requests.post(url, json=payload, timeout=4.0)
        return resp.json()
    except Exception as e:
        return {"status": "error", "message": str(e)}

def send_booking_confirmation(chat_id: str, order_code: str, driver_name: str, vehicle_number: str) -> Dict[str, Any]:
    """Sends confirmation to farmer when driver accepts."""
    if not settings.TELEGRAM_BOT_TOKEN or not chat_id:
        return {"status": "simulated", "message": "Confirmation logged."}

    url = f"https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}/sendMessage"
    text = (
        f"🎉 *LoadMate Delivery Confirmed!*\n\n"
        f"Your cargo order *#{order_code}* has been accepted.\n"
        f"🚚 *Driver:* {driver_name}\n"
        f"🔢 *Vehicle:* {vehicle_number}\n\n"
        f"You can now track the driver's live approach in your Farmer Dashboard."
    )
    try:
        resp = requests.post(url, json={"chat_id": chat_id, "text": text, "parse_mode": "Markdown"}, timeout=4.0)
        return resp.json()
    except Exception as e:
        return {"status": "error", "message": str(e)}

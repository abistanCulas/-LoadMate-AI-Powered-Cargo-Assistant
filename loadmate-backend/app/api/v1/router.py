from fastapi import APIRouter
from app.api.v1 import (
    health,
    auth,
    orders,
    drivers,
    vehicles,
    trips,
    matching,
    offers,
    bookings,
    telegram,
)

api_router = APIRouter()

api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(orders.router)
api_router.include_router(drivers.router)
api_router.include_router(vehicles.router)
api_router.include_router(trips.router)
api_router.include_router(matching.router)
api_router.include_router(offers.router)
api_router.include_router(bookings.router)
api_router.include_router(telegram.router)

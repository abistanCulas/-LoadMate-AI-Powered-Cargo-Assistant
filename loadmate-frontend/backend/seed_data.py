"""
Seed Data Generator for LoadMate Demo & Testing
Populates farmers, drivers, vehicles, routes, orders, and tracking events.
"""

from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from backend.models import User, DriverProfile, DriverRoute, Order, TrackingEvent
from backend.osrm_service import resolve_location, get_route_osrm

def seed_initial_data(db: Session):
    # Check if already seeded
    if db.query(User).count() > 0:
        return

    # 1. Seed Farmers
    farmer1 = User(
        name="Kumar Sangakkara",
        email="kumar@loadmate.lk",
        phone="0771234567",
        location="Welimada",
        role="farmer",
        language="Tamil"
    )
    farmer2 = User(
        name="Ravi Chandran",
        email="ravi@loadmate.lk",
        phone="0712345678",
        location="Badulla",
        role="farmer",
        language="Tamil"
    )
    farmer3 = User(
        name="Amal Perera",
        email="amal@loadmate.lk",
        phone="0764567890",
        location="Nuwara Eliya",
        role="farmer",
        language="Sinhala"
    )
    admin = User(
        name="LoadMate Admin",
        email="admin@loadmate.lk",
        phone="0112345678",
        location="Colombo",
        role="admin",
        language="English"
    )
    db.add_all([farmer1, farmer2, farmer3, admin])
    db.commit()

    # 2. Seed Drivers with Profiles
    driver_user1 = User(
        name="Nimal Silva",
        email="nimal@loadmate.lk",
        phone="0778899001",
        location="Welimada",
        role="driver",
        language="Sinhala"
    )
    driver_user2 = User(
        name="Suneth Jayasinghe",
        email="suneth@loadmate.lk",
        phone="0779900112",
        location="Nuwara Eliya",
        role="driver",
        language="Sinhala"
    )
    driver_user3 = User(
        name="Priyantha Bandara",
        email="priyantha@loadmate.lk",
        phone="0771122334",
        location="Badulla",
        role="driver",
        language="Sinhala"
    )
    db.add_all([driver_user1, driver_user2, driver_user3])
    db.commit()

    d_profile1 = DriverProfile(
        user_id=driver_user1.id,
        vehicle_number="WP-1234",
        vehicle_type="Mini Truck",
        max_capacity_kg=1500.0,
        current_capacity_kg=1400.0,
        current_lat=6.9271,
        current_lng=80.7447,
        is_online=True,
        rating=4.9,
        total_trips=48,
        total_earnings_lkr=285000.0,
        telegram_chat_id="demo_chat_1"
    )
    d_profile2 = DriverProfile(
        user_id=driver_user2.id,
        vehicle_number="CP-5678",
        vehicle_type="Lorry",
        max_capacity_kg=3500.0,
        current_capacity_kg=3300.0,
        current_lat=6.9497,
        current_lng=80.7891,
        is_online=True,
        rating=4.8,
        total_trips=35,
        total_earnings_lkr=340000.0,
        telegram_chat_id="demo_chat_2"
    )
    d_profile3 = DriverProfile(
        user_id=driver_user3.id,
        vehicle_number="SP-9012",
        vehicle_type="Pickup Truck",
        max_capacity_kg=2000.0,
        current_capacity_kg=1700.0,
        current_lat=6.9895,
        current_lng=81.0557,
        is_online=True,
        rating=4.7,
        total_trips=29,
        total_earnings_lkr=198000.0,
        telegram_chat_id="demo_chat_3"
    )
    db.add_all([d_profile1, d_profile2, d_profile3])
    db.commit()

    # 3. Seed Driver Routes
    route1 = DriverRoute(
        driver_id=d_profile1.id,
        origin_name="Welimada",
        origin_lat=6.9061,
        origin_lng=80.9135,
        destination_name="Peliyagoda",
        destination_lat=6.9602,
        destination_lng=79.8978,
        max_detour_km=30.0,
        is_active=True
    )
    db.add(route1)
    db.commit()

    # 4. Seed Orders
    order1 = Order(
        order_code="LM1024",
        farmer_id=farmer1.id,
        assigned_driver_id=d_profile1.id,
        cargo_type="Cabbage",
        quantity=4,
        unit="Bags",
        weight_kg=100.0,
        pickup_location="Welimada",
        pickup_lat=6.9061,
        pickup_lng=80.9135,
        destination_location="Peliyagoda",
        destination_lat=6.9602,
        destination_lng=79.8978,
        deadline="Today 6:00 PM",
        status="In Transit",
        distance_km=142.0,
        detour_km=8.2,
        price_lkr=8500.0
    )
    order2 = Order(
        order_code="LM1023",
        farmer_id=farmer2.id,
        assigned_driver_id=d_profile2.id,
        cargo_type="Carrot",
        quantity=10,
        unit="Bags",
        weight_kg=200.0,
        pickup_location="Nuwara Eliya",
        pickup_lat=6.9497,
        pickup_lng=80.7891,
        destination_location="Colombo",
        destination_lat=6.9271,
        destination_lng=79.8612,
        deadline="Tomorrow 10:00 AM",
        status="Matched",
        distance_km=165.0,
        detour_km=12.0,
        price_lkr=11500.0
    )
    order3 = Order(
        order_code="LM1022",
        farmer_id=farmer3.id,
        assigned_driver_id=d_profile3.id,
        cargo_type="Potato",
        quantity=12,
        unit="Bags",
        weight_kg=300.0,
        pickup_location="Badulla",
        pickup_lat=6.9895,
        pickup_lng=81.0557,
        destination_location="Kandy",
        destination_lat=7.2906,
        destination_lng=80.6337,
        deadline="Yesterday",
        status="Completed",
        distance_km=112.0,
        detour_km=4.5,
        price_lkr=9200.0
    )
    order4 = Order(
        order_code="LM1021",
        farmer_id=farmer1.id,
        cargo_type="Tomato",
        quantity=8,
        unit="Crates",
        weight_kg=160.0,
        pickup_location="Bandarawela",
        pickup_lat=6.8333,
        pickup_lng=80.9833,
        destination_location="Peliyagoda",
        destination_lat=6.9602,
        destination_lng=79.8978,
        deadline="Today 9:00 PM",
        status="Pending",
        distance_km=152.0,
        detour_km=0.0,
        price_lkr=9800.0
    )
    db.add_all([order1, order2, order3, order4])
    db.commit()

    # 5. Seed Tracking Events for LM1024
    ev1 = TrackingEvent(
        order_id=order1.id,
        status="Order Created",
        description="Cargo request created by Farmer Kumar in Welimada.",
        lat=6.9061,
        lng=80.9135,
        timestamp=datetime.utcnow() - timedelta(hours=3)
    )
    ev2 = TrackingEvent(
        order_id=order1.id,
        status="Driver Matched",
        description="Driver Nimal Silva (WP-1234) matched and confirmed the delivery.",
        lat=6.9061,
        lng=80.9135,
        timestamp=datetime.utcnow() - timedelta(hours=2)
    )
    ev3 = TrackingEvent(
        order_id=order1.id,
        status="In Transit",
        description="Produce loaded. Vehicle in transit near Hatton / Ginigathena road.",
        lat=6.9271,
        lng=80.7447,
        timestamp=datetime.utcnow() - timedelta(minutes=45)
    )
    db.add_all([ev1, ev2, ev3])
    db.commit()

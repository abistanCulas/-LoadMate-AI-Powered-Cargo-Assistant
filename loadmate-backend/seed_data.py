import sys
import os
from datetime import datetime, timezone, timedelta

# Ensure backend root is on sys.path
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from app.db.session import SessionLocal, engine
from app.db.base import Base
from app.core.security import hash_password
from app.models.user import User, FarmerProfile
from app.models.driver import DriverProfile
from app.models.vehicle import Vehicle
from app.models.trip import DriverTrip
from app.models.order import CargoOrder
from app.models.match import Match
from app.models.offer import Offer
from app.models.booking import Booking
from app.models.trip_event import TripEvent, AuditEvent

CORRIDORS = [
    {
        "name": "Welimada - Peliyagoda",
        "origin": "Welimada Economic Centre", "origin_lat": 6.9038, "origin_lon": 80.9022,
        "dest": "Peliyagoda Manning Market", "dest_lat": 6.9654, "dest_lon": 79.8899,
    },
    {
        "name": "Dambulla - Colombo",
        "origin": "Dambulla Dedicated Economic Centre", "origin_lat": 7.8731, "origin_lon": 80.6517,
        "dest": "Pettah Central Market, Colombo", "dest_lat": 6.9388, "dest_lon": 79.8547,
    },
    {
        "name": "Kandy - Colombo",
        "origin": "Kandy Goods Shed", "origin_lat": 7.2906, "origin_lon": 80.6337,
        "dest": "Peliyagoda Central Market", "dest_lat": 6.9654, "dest_lon": 79.8899,
    },
    {
        "name": "Nuwara Eliya - Meegoda",
        "origin": "Nuwara Eliya Town", "origin_lat": 6.9497, "origin_lon": 80.7891,
        "dest": "Meegoda Economic Centre", "dest_lat": 6.8488, "dest_lon": 80.0571,
    },
    {
        "name": "Badulla - Colombo",
        "origin": "Badulla Station Road", "origin_lat": 6.9934, "origin_lon": 81.0550,
        "dest": "Colombo Fort Station Hub", "dest_lat": 6.9344, "dest_lon": 79.8500,
    },
]

DRIVER_NAMES = [
    ("Sunil Shantha", "+94771234501", "si", "LIC-WP-10101"),
    ("Nimal Bandara", "+94771234502", "si", "LIC-CP-10102"),
    ("Priyantha Kumara", "+94771234503", "si", "LIC-UP-10103"),
    ("Mohamed Rizwan", "+94771234504", "en", "LIC-WP-10104"),
    ("Shanmugam Ravi", "+94771234505", "ta", "LIC-CP-10105"),
    ("Chandran Sivakumar", "+94771234506", "ta", "LIC-UP-10106"),
    ("Kamal Weerasinghe", "+94771234507", "si", "LIC-NCP-10107"),
    ("Dinesh Jayalath", "+94771234508", "si", "LIC-CP-10108"),
    ("Suresh Tharmalingam", "+94771234509", "ta", "LIC-CP-10109"),
    ("Nihal Fernando", "+94771234510", "en", "LIC-WP-10110"),
    ("Jagath Pushpakumara", "+94771234511", "si", "LIC-UP-10111"),
    ("Lalith Senanayake", "+94771234512", "si", "LIC-CP-10112"),
    ("K. Gunasekaran", "+94771234513", "ta", "LIC-UP-10113"),
    ("Upul Dharmadasa", "+94771234514", "si", "LIC-WP-10114"),
    ("Arumugam Karthik", "+94771234515", "ta", "LIC-CP-10115"),
    ("Asoka Gunawardena", "+94771234516", "si", "LIC-WP-10116"),
    ("Ruwan Dissanayake", "+94771234517", "si", "LIC-NCP-10117"),
    ("Abdul Hameed", "+94771234518", "en", "LIC-CP-10118"),
    ("Ranjan Wijesinghe", "+94771234519", "si", "LIC-UP-10119"),
    ("Murugan Selvam", "+94771234520", "ta", "LIC-UP-10120"),
    ("Mahesh Karunaratne", "+94771234521", "si", "LIC-WP-10121"),
    ("P. Yogarajah", "+94771234522", "ta", "LIC-CP-10122"),
    ("Sarath Mendis", "+94771234523", "si", "LIC-WP-10123"),
    ("Sampath Alwis", "+94771234524", "si", "LIC-CP-10124"),
    ("Gayan Wickramatunga", "+94771234525", "si", "LIC-NCP-10125"),
    ("Velusamy Vijay", "+94771234526", "ta", "LIC-UP-10126"),
    ("Pradeep Rodrigo", "+94771234527", "en", "LIC-WP-10127"),
    ("Hemantha Abeysekara", "+94771234528", "si", "LIC-CP-10128"),
    ("Anura Rathnayake", "+94771234529", "si", "LIC-UP-10129"),
    ("Kavinda Jayasuriya", "+94771234530", "si", "LIC-WP-10130"),
]

VEHICLE_CONFIGS = [
    ("Dimo Batta (Small Lorry)", 1000.0, 750.0, ["dry", "perishable", "covered"], 12.0),
    ("Mahindra Bolero Maxi", 1500.0, 1100.0, ["dry", "perishable", "covered"], 10.5),
    ("Isuzu Elf 10ft", 2500.0, 1800.0, ["dry", "perishable", "covered", "refrigerated"], 8.0),
    ("Toyota Hilux Canopy", 800.0, 600.0, ["dry", "covered"], 11.0),
    ("Tata Ace Zip", 600.0, 450.0, ["dry", "perishable"], 14.0),
    ("Mitsubishi Canter 14ft", 3500.0, 2600.0, ["dry", "perishable", "covered"], 7.0),
]

def seed_database():
    db = SessionLocal()
    print("Beginning idempotent database seeding...")

    try:
        # 1. Clean existing records in reverse dependency order for idempotency
        db.query(AuditEvent).delete()
        db.query(TripEvent).delete()
        db.query(Booking).delete()
        db.query(Offer).delete()
        db.query(Match).delete()
        db.query(CargoOrder).delete()
        db.query(DriverTrip).delete()
        db.query(Vehicle).delete()
        db.query(DriverProfile).delete()
        db.query(FarmerProfile).delete()
        db.query(User).delete()
        db.commit()

        # 2. Seed 30 Drivers, Vehicles, and DriverTrips
        now = datetime.now(timezone.utc)
        demo_password_hash = hash_password("Pass@1234")

        # Seed System Admin
        admin_user = User(
            id="admin-01",
            display_name="System Admin",
            phone="+94770000000",
            telegram_chat_id="tg_admin",
            role="admin",
            preferred_language="en",
            hashed_password=demo_password_hash,
            is_active=True,
        )
        db.add(admin_user)
        db.flush()

        print("Seeding 30 Drivers, Vehicles, and Corridor Trips...")

        for idx, (name, phone, lang, lic) in enumerate(DRIVER_NAMES):
            user_id = f"driver-{idx + 1:02d}"
            user = User(
                id=user_id,
                display_name=name,
                phone=phone,
                telegram_chat_id=f"tg_{100000 + idx}",
                role="driver",
                preferred_language=lang,
                hashed_password=demo_password_hash,
                is_active=True,
            )
            db.add(user)
            db.flush()

            driver_profile = DriverProfile(
                user_id=user_id,
                licence_ref=lic,
                status="active",
                rating=round(4.4 + (idx % 7) * 0.1, 1),
            )
            db.add(driver_profile)
            db.flush()

            # Vehicle config
            vtype, max_cap, avail_cap, caps, kml = VEHICLE_CONFIGS[idx % len(VEHICLE_CONFIGS)]
            vehicle_id = f"veh-{idx + 1:02d}"
            vehicle = Vehicle(
                id=vehicle_id,
                driver_id=user_id,
                vehicle_type=vtype,
                max_capacity_kg=max_cap,
                available_capacity_kg=avail_cap,
                cargo_capabilities=caps,
                km_per_litre=kml,
                status="active",
            )
            db.add(vehicle)
            db.flush()

            # Corridor Trip
            corr = CORRIDORS[idx % len(CORRIDORS)]
            trip_id = f"trip-{idx + 1:02d}"
            depart_offset_hours = 2 + (idx % 6)
            depart_time = now + timedelta(hours=depart_offset_hours)
            arrive_time = depart_time + timedelta(hours=4, minutes=30)

            trip = DriverTrip(
                id=trip_id,
                driver_id=user_id,
                vehicle_id=vehicle_id,
                origin=corr["origin"],
                destination=corr["dest"],
                origin_lat=corr["origin_lat"],
                origin_lon=corr["origin_lon"],
                destination_lat=corr["dest_lat"],
                destination_lon=corr["dest_lon"],
                depart_at=depart_time,
                arrive_by=arrive_time,
                status="scheduled",
            )
            db.add(trip)

        # 3. Seed 5 Farmers and 10 Sample Multilingual Orders
        print("Seeding Farmers and Multilingual Sample Orders (si, ta, en)...")
        farmers_data = [
            ("farmer-01", "K. Ramanathan", "+94711112201", "ta", "Badulla", "Welimada Farmers Society"),
            ("farmer-02", "P. Jayasundara", "+94711112202", "si", "Matale", "Dambulla Vegetable Growers"),
            ("farmer-03", "S. Selvaratnam", "+94711112203", "ta", "Nuwara Eliya", "Highland Organic Coop"),
            ("farmer-04", "Bandula Somaratne", "+94711112204", "si", "Kandy", "Central Highlands Agro"),
            ("farmer-05", "David Perera", "+94711112205", "en", "Badulla", "Uva Export Consortium"),
        ]

        for fid, fname, fphone, flang, fdist, forg in farmers_data:
            user = User(
                id=fid,
                display_name=fname,
                phone=fphone,
                role="farmer",
                preferred_language=flang,
                hashed_password=demo_password_hash,
                is_active=True,
            )
            db.add(user)
            db.flush()

            farmer = FarmerProfile(
                user_id=fid,
                district=fdist,
                organisation=forg,
            )
            db.add(farmer)

        sample_orders = [
            {
                "id": "order-01",
                "farmer_id": "farmer-01",
                "cargo_type": "Fresh Cabbage (ගෝවා / முட்டைக்கோஸ்)",
                "quantity": 10,
                "unit": "sacks",
                "weight_kg": 250.0,
                "pickup_label": "Welimada Agricultural Stalls",
                "pickup_lat": 6.9038, "pickup_lon": 80.9022,
                "dropoff_label": "Peliyagoda Manning Market",
                "dropoff_lat": 6.9654, "dropoff_lon": 79.8899,
                "deadline": now + timedelta(hours=14),
                "handling_flags": ["perishable", "covered"],
                "language": "ta",
                "status": "PENDING_MATCHING",
            },
            {
                "id": "order-02",
                "farmer_id": "farmer-02",
                "cargo_type": "Tomatoes (තක්කාලි)",
                "quantity": 25,
                "unit": "crates",
                "weight_kg": 400.0,
                "pickup_label": "Dambulla Economic Centre Shed 4",
                "pickup_lat": 7.8731, "pickup_lon": 80.6517,
                "dropoff_label": "Pettah Wholesale Yard",
                "dropoff_lat": 6.9388, "dropoff_lon": 79.8547,
                "deadline": now + timedelta(hours=12),
                "handling_flags": ["perishable", "covered"],
                "language": "si",
                "status": "PENDING_MATCHING",
            },
            {
                "id": "order-03",
                "farmer_id": "farmer-03",
                "cargo_type": "Highland Carrots (கரட்)",
                "quantity": 15,
                "unit": "bags",
                "weight_kg": 350.0,
                "pickup_label": "Kandapola Field Depot, Nuwara Eliya",
                "pickup_lat": 6.9800, "pickup_lon": 80.8200,
                "dropoff_label": "Meegoda Economic Centre",
                "dropoff_lat": 6.8488, "dropoff_lon": 80.0571,
                "deadline": now + timedelta(hours=16),
                "handling_flags": ["perishable", "covered"],
                "language": "ta",
                "status": "PENDING_MATCHING",
            },
            {
                "id": "order-04",
                "farmer_id": "farmer-04",
                "cargo_type": "Green Beans (බෝංචි)",
                "quantity": 12,
                "unit": "sacks",
                "weight_kg": 180.0,
                "pickup_label": "Peradeniya Agro Collection, Kandy",
                "pickup_lat": 7.2600, "pickup_lon": 80.5900,
                "dropoff_label": "Peliyagoda Market Gate 2",
                "dropoff_lat": 6.9654, "dropoff_lon": 79.8899,
                "deadline": now + timedelta(hours=10),
                "handling_flags": ["perishable"],
                "language": "si",
                "status": "PENDING_MATCHING",
            },
            {
                "id": "order-05",
                "farmer_id": "farmer-05",
                "cargo_type": "Uva Ceylon Tea Sacks",
                "quantity": 20,
                "unit": "sacks",
                "weight_kg": 500.0,
                "pickup_label": "Badulla Tea Factory Gate",
                "pickup_lat": 6.9934, "pickup_lon": 81.0550,
                "dropoff_label": "Colombo Port Logistics Yard",
                "dropoff_lat": 6.9420, "dropoff_lon": 79.8520,
                "deadline": now + timedelta(hours=20),
                "handling_flags": ["dry", "covered"],
                "language": "en",
                "status": "PENDING_MATCHING",
            },
            {
                "id": "order-06",
                "farmer_id": "farmer-01",
                "cargo_type": "Keppetipola Leeks (ලීක්ස්)",
                "quantity": 8,
                "unit": "bundles",
                "weight_kg": 200.0,
                "pickup_label": "Keppetipola Economic Centre",
                "pickup_lat": 6.8920, "pickup_lon": 80.8520,
                "dropoff_label": "Peliyagoda Manning Market",
                "dropoff_lat": 6.9654, "dropoff_lon": 79.8899,
                "deadline": now + timedelta(hours=14),
                "handling_flags": ["perishable", "covered"],
                "language": "ta",
                "status": "PENDING_MATCHING",
            },
            {
                "id": "order-07",
                "farmer_id": "farmer-02",
                "cargo_type": "Red Onions (රතු ළූණු)",
                "quantity": 30,
                "unit": "bags",
                "weight_kg": 600.0,
                "pickup_label": "Dambulla Storage Hub",
                "pickup_lat": 7.8731, "pickup_lon": 80.6517,
                "dropoff_label": "Pettah 4th Cross Street",
                "dropoff_lat": 6.9388, "dropoff_lon": 79.8547,
                "deadline": now + timedelta(hours=18),
                "handling_flags": ["dry", "covered"],
                "language": "si",
                "status": "PENDING_MATCHING",
            },
            {
                "id": "order-08",
                "farmer_id": "farmer-03",
                "cargo_type": "Fresh Beetroot (பீட்ரூட்)",
                "quantity": 10,
                "unit": "crates",
                "weight_kg": 220.0,
                "pickup_label": "Hakgala Farm Road, Nuwara Eliya",
                "pickup_lat": 6.9300, "pickup_lon": 80.8100,
                "dropoff_label": "Meegoda Economic Centre",
                "dropoff_lat": 6.8488, "dropoff_lon": 80.0571,
                "deadline": now + timedelta(hours=15),
                "handling_flags": ["perishable"],
                "language": "ta",
                "status": "PENDING_MATCHING",
            },
            {
                "id": "order-09",
                "farmer_id": "farmer-04",
                "cargo_type": "Capsicum / Bell Peppers (මාළු මිරිස්)",
                "quantity": 14,
                "unit": "boxes",
                "weight_kg": 140.0,
                "pickup_label": "Katugastota Depot, Kandy",
                "pickup_lat": 7.3200, "pickup_lon": 80.6200,
                "dropoff_label": "Peliyagoda Market Bay 5",
                "dropoff_lat": 6.9654, "dropoff_lon": 79.8899,
                "deadline": now + timedelta(hours=11),
                "handling_flags": ["perishable", "covered"],
                "language": "si",
                "status": "PENDING_MATCHING",
            },
            {
                "id": "order-10",
                "farmer_id": "farmer-05",
                "cargo_type": "Organic Potatoes (உருளைக்கிழங்கு)",
                "quantity": 40,
                "unit": "bags",
                "weight_kg": 800.0,
                "pickup_label": "Welimada Farmgate",
                "pickup_lat": 6.9038, "pickup_lon": 80.9022,
                "dropoff_label": "Colombo Pettah Wholesale",
                "dropoff_lat": 6.9388, "dropoff_lon": 79.8547,
                "deadline": now + timedelta(hours=16),
                "handling_flags": ["dry", "covered"],
                "language": "en",
                "status": "PENDING_MATCHING",
            },
        ]

        for o in sample_orders:
            order = CargoOrder(**o)
            db.add(order)

        db.commit()
        print("Successfully seeded 30 drivers, 30 vehicles, 30 trips, 5 farmers, and 10 cargo orders!")

    except Exception as e:
        db.rollback()
        print(f"Error seeding database: {e}")
        raise
    finally:
        db.close()

if __name__ == "__main__":
    seed_database()


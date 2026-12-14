# LoadMate Backend — System Audit & Technical Reference Log

> **Document Version:** 1.0.0  
> **Status:** Fully Verified against MySQL 8 (`loadmate` & `loadmate_test`)  
> **Author:** Principal Backend Engineer & Technical Auditor  
> **Target Audience:** Backend Engineers, AI/LangGraph Agent Engineers, React Frontend Developers, DevOps/QA  

---

## 1. System Architecture & Stack Snapshot

LoadMate is an authoritative micro-freight dispatch backend built for the Sri Lankan agricultural and rural transport ecosystem. It is designed to run reliably under intermittent rural connectivity, support multilingual operations (Sinhala, Tamil, English), enforce deterministic routing/pricing, and guarantee transactional safety under concurrent access.

```
+-----------------------------------------------------------------------------------+
|                            CLIENT / INTEGRATION LAYER                             |
|  - React Frontend (Vite @ http://localhost:5173)                                  |
|  - AI/LangGraph Voice Dispatch Agent (Multilingual Tool Caller)                   |
|  - Telegram Bot Webhook Receiver (X-Telegram-Bot-Api-Secret-Token)                |
+-----------------------------------------------------------------------------------+
                                          |
                                          v  (HTTP / Bearer JWT)
+-----------------------------------------------------------------------------------+
|                             FASTAPI CORE APPLICATION                              |
|  - CORS Middleware (localhost:5173)                                               |
|  - Custom Exception Handlers (400, 401, 403, 404, 409, 422, 500)                 |
|  - Security & RBAC Dependencies (get_current_user, require_role)                  |
|  - Standardized JSON Response Envelopes & Serializers                             |
+-----------------------------------------------------------------------------------+
                                          |
         +--------------------------------+--------------------------------+
         |                                |                                |
         v                                v                                v
+-------------------+            +-------------------+            +-------------------+
|  SERVICES LAYER   |            |  EXTERNAL ADAPTERS|            |  DATABASE LAYER   |
|  - order_service  |            |  - OSRM Client    |            |  - SQLAlchemy 2.0 |
|  - matching_engine|            |  - Haversine Calc |            |  - PyMySQL Driver |
|  - pricing_engine |            |  - Telegram API   |            |  - MySQL 8 InnoDB |
|  - booking_sm     |            |                   |            |  - utf8mb4 Engine |
+-------------------+            +-------------------+            +-------------------+
```

### Core Technology Stack
| Layer / Component | Technology Selected | Version / Spec | Engineering Rationale |
| :--- | :--- | :--- | :--- |
| **Runtime & Language** | Python | 3.13.14 | Modern async runtime, strict type hinting, native performance. |
| **API Framework** | FastAPI | 0.115+ | High-throughput asynchronous routing, OpenAPI 3.1 documentation, native dependency injection. |
| **Data Validation** | Pydantic | 2.10+ | Strict type validation, custom field sanitization, fast C-based core parsing. |
| **ORM / Query Engine** | SQLAlchemy | 2.0.38 | Modern declarative 2.x syntax, explicit transactional units, row-level locking (`with_for_update()`). |
| **Database Driver** | PyMySQL | 1.1.1 | Pure Python MySQL driver for connection stability and complete cross-platform support. |
| **Database Engine** | MySQL 8.0 | InnoDB, `utf8mb4` | ACID transactions, MVCC isolation, native foreign key constraints, full Unicode support for Sinhala (`si`) and Tamil (`ta`). |
| **Schema Migrations** | Alembic | 1.14+ | Authoritative version-controlled schema evolution; DDL migrations synced with SQLAlchemy metadata. |
| **Authentication** | PyJWT + Passlib (bcrypt) | JWT (HS256) | Stateless token authentication, role claim embedding, salted SHA-256 bcrypt key derivation. |
| **Routing Adapter** | Project OSRM + Haversine | HTTPX / Math | Authoritative road network distance calculations with zero-downtime spherical geodesic fallback for rural coverage. |
| **Pricing Engine** | Python `Decimal` | Exact Precision | Arbitrary-precision financial arithmetic avoiding IEEE 754 floating point rounding drift on Sri Lankan Rupee (LKR) transactions. |

---

## 2. Database Schema & Migration Status

### Alembic Migration State
- **Current Head Revision:** `003_phase2_fields`
- **Revision History:**
  1. `001_initial_schema`: Initial creation of 11 base tables.
  2. `002_hardening_and_auth`: Added `hashed_password`, `is_active`, unique constraints on `phone` and `telegram_chat_id`, and changed monetary fields to `Numeric(10, 2)`.
  3. `003_phase2_fields`: Added `pricing_breakdown` (JSON), `delay_reason` (`String(255)`), and `delay_reported_at` (`DateTime(timezone=True)`) to `bookings`, plus `pricing_breakdown` to `offers`.

### 11-Model Relational Schema Reference

```mermaid
erDiagram
    users ||--o| farmer_profiles : "1:1 profile"
    users ||--o| driver_profiles : "1:1 profile"
    driver_profiles ||--o{ vehicles : "owns"
    driver_profiles ||--o{ driver_trips : "operates"
    farmer_profiles ||--o{ cargo_orders : "places"
    cargo_orders ||--o{ matches : "evaluated for"
    driver_trips ||--o{ matches : "evaluated against"
    matches ||--o{ offers : "generates"
    driver_profiles ||--o{ offers : "receives"
    cargo_orders ||--o| bookings : "1:1 booking"
    driver_trips ||--o{ bookings : "carries"
    driver_profiles ||--o{ bookings : "assigned to"
    bookings ||--o{ trip_events : "tracks milestones"
```

1. **`users`**
   - `id`: `String(36)` (UUID Primary Key)
   - `display_name`: `String(255)` (NOT NULL)
   - `phone`: `String(32)` (NOT NULL, UNIQUE INDEX `ix_users_phone`)
   - `telegram_chat_id`: `String(64)` (NULLABLE, UNIQUE INDEX `ix_users_telegram_chat_id`)
   - `role`: `Enum('farmer', 'driver', 'admin')` (NOT NULL, INDEX `ix_users_role`)
   - `hashed_password`: `String(255)` (NOT NULL)
   - `is_active`: `Boolean` (NOT NULL, Default: `True`)
   - `preferred_language`: `String(8)` (Default: `'si'`, options: `'si'`, `'ta'`, `'en'`)
   - `created_at`, `updated_at`: `DateTime(timezone=True)` (UTC)

2. **`farmer_profiles`**
   - `user_id`: `String(36)` (PK, FK -> `users.id` ON DELETE CASCADE)
   - `farm_location_name`: `String(255)` (NULLABLE)
   - `default_pickup_lat`: `Float` (NULLABLE)
   - `default_pickup_lon`: `Float` (NULLABLE)
   - `preferred_language`: `String(8)` (Default: `'si'`)

3. **`driver_profiles`**
   - `user_id`: `String(36)` (PK, FK -> `users.id` ON DELETE CASCADE)
   - `license_number`: `String(64)` (NOT NULL)
   - `is_verified`: `Boolean` (Default: `False`)
   - `rating`: `Float` (Default: `5.0`)
   - `total_trips`: `Integer` (Default: `0`)
   - `current_lat`, `current_lon`: `Float` (NULLABLE)
   - `is_available`: `Boolean` (Default: `True`, INDEX `ix_driver_profiles_is_available`)

4. **`vehicles`**
   - `id`: `String(36)` (UUID PK)
   - `driver_id`: `String(36)` (FK -> `driver_profiles.user_id`, INDEX `ix_vehicles_driver_id`)
   - `plate_number`: `String(32)` (NOT NULL)
   - `vehicle_type`: `String(64)` (NOT NULL, e.g. `'small_truck'`, `'dimo_batta'`)
   - `max_capacity_kg`: `Float` (NOT NULL)
   - `available_capacity_kg`: `Float` (NOT NULL)
   - `special_features`: `JSON` (List of flags: `["covered", "perishable", "dry"]`)
   - `is_active`: `Boolean` (Default: `True`)

5. **`driver_trips`**
   - `id`: `String(36)` (UUID PK)
   - `driver_id`: `String(36)` (FK -> `driver_profiles.user_id`, INDEX `ix_driver_trips_driver_id`)
   - `origin_name`, `destination_name`: `String(255)` (NOT NULL)
   - `origin_lat`, `origin_lon`: `Float` (NOT NULL)
   - `destination_lat`, `destination_lon`: `Float` (NOT NULL)
   - `planned_departure`: `DateTime(timezone=True)` (NOT NULL)
   - `status`: `String(32)` (Default: `'PLANNED'`, INDEX `ix_driver_trips_status`)
   - `max_detour_minutes`: `Integer` (Default: `30`)

6. **`cargo_orders`**
   - `id`: `String(36)` (UUID PK)
   - `farmer_id`: `String(36)` (FK -> `farmer_profiles.user_id`, INDEX `ix_cargo_orders_farmer_id`)
   - `description`: `Text` (Sinhala, Tamil, or English description)
   - `weight_kg`: `Float` (NOT NULL, > 0.0)
   - `quantity`: `Integer` (NOT NULL, > 0)
   - `package_type`: `String(64)` (e.g. `'sacks'`, `'crates'`)
   - `handling_requirements`: `JSON` (List: `["perishable", "covered"]`)
   - `pickup_address`, `dropoff_address`: `String(255)` (NOT NULL)
   - `pickup_lat`, `pickup_lon`: `Float` (NOT NULL, Sri Lanka bounds checked)
   - `dropoff_lat`, `dropoff_lon`: `Float` (NOT NULL, Sri Lanka bounds checked)
   - `deadline`: `DateTime(timezone=True)` (NOT NULL, must be in future)
   - `estimated_price_lkr`: `Numeric(10, 2)` (NULLABLE)
   - `status`: `String(32)` (Default: `'DRAFT'`, INDEX `ix_cargo_orders_status`)

7. **`matches`**
   - `id`: `String(36)` (UUID PK)
   - `order_id`: `String(36)` (FK -> `cargo_orders.id`, INDEX `ix_matches_order_id`)
   - `trip_id`: `String(36)` (FK -> `driver_trips.id`, INDEX `ix_matches_trip_id`)
   - `detour_minutes`: `Integer` (NOT NULL)
   - `detour_distance_km`: `Float` (NOT NULL)
   - `match_score`: `Float` (NOT NULL, range 0.0 - 1.0)
   - `is_feasible`: `Boolean` (NOT NULL)
   - `pickup_eta`, `dropoff_eta`: `DateTime(timezone=True)` (NULLABLE)
   - `created_at`: `DateTime(timezone=True)`

8. **`offers`**
   - `id`: `String(36)` (UUID PK)
   - `match_id`: `String(36)` (FK -> `matches.id`)
   - `driver_id`: `String(36)` (FK -> `driver_profiles.user_id`, INDEX `ix_offers_driver_id`)
   - `quoted_price_lkr`: `Numeric(10, 2)` (NOT NULL)
   - `pricing_breakdown`: `JSON` (Immutable cost snapshot)
   - `status`: `String(32)` (Default: `'PENDING'`, options: `'PENDING'`, `'ACCEPTED'`, `'REJECTED'`, `'EXPIRED'`)
   - `expires_at`: `DateTime(timezone=True)` (NOT NULL)
   - `created_at`: `DateTime(timezone=True)`

9. **`bookings`**
   - `id`: `String(36)` (UUID PK)
   - `order_id`: `String(36)` (FK -> `cargo_orders.id`, UNIQUE INDEX `uq_bookings_order_id`)
   - `trip_id`: `String(36)` (FK -> `driver_trips.id`, INDEX `ix_bookings_trip_id`)
   - `driver_id`: `String(36)` (FK -> `driver_profiles.user_id`, INDEX `ix_bookings_driver_id`)
   - `farmer_approved`: `Boolean` (Default: `False`)
   - `driver_accepted`: `Boolean` (Default: `False`)
   - `final_price_lkr`: `Numeric(10, 2)` (NOT NULL)
   - `pricing_breakdown`: `JSON` (Snapshot of fare formulation)
   - `delay_reason`: `String(255)` (NULLABLE)
   - `delay_reported_at`: `DateTime(timezone=True)` (NULLABLE)
   - `status`: `String(32)` (Default: `'DRAFT'`, INDEX `ix_bookings_status`)
   - `created_at`, `updated_at`: `DateTime(timezone=True)`

10. **`trip_events`**
    - `id`: `String(36)` (UUID PK)
    - `booking_id`: `String(36)` (FK -> `bookings.id`, INDEX `ix_trip_events_booking_id`)
    - `event_type`: `String(64)` (NOT NULL, e.g. `'STATUS_CHANGE'`, `'DELAY_REPORTED'`, `'REASSIGNMENT'`)
    - `actor_id`: `String(36)` (NULLABLE)
    - `metadata_json`: `JSON` (Details payload)
    - `created_at`: `DateTime(timezone=True)` (UTC)

11. **`audit_events`**
    - `id`: `String(36)` (UUID PK)
    - `action`: `String(64)` (NOT NULL)
    - `entity_type`: `String(64)` (NOT NULL)
    - `entity_id`: `String(36)` (NOT NULL)
    - `actor_id`: `String(36)` (NULLABLE)
    - `details_json`: `JSON` (Context payload)
    - `created_at`: `DateTime(timezone=True)` (UTC)

---

## 3. Complete API Endpoint & Security Matrix

All `/api/v1` routes require standard JSON payloads and return structured responses.

| Method | Endpoint | Allowed Roles | Ownership / Isolation Rules | Success Status | Error Codes | Description |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/auth/register` | Public | None (enforces unique phone & telegram_chat_id) | `201 Created` | `400`, `422` | Register a new user (`farmer`, `driver`, or `admin`) and initialize profile |
| `POST` | `/api/v1/auth/login` | Public | Validates hashed bcrypt password | `200 OK` | `401`, `422` | Authenticate and obtain Bearer JWT token |
| `GET` | `/api/v1/auth/me` | Authenticated | Token owner | `200 OK` | `401` | Retrieve authenticated user profile |
| `POST` | `/api/v1/orders/` | `farmer`, `admin` | Auto-assigns `farmer_id = current_user.id` | `201 Created` | `401`, `403`, `422` | Create cargo order with automatic pricing estimate |
| `GET` | `/api/v1/orders/` | `farmer`, `admin` | Farmers see ONLY their orders; Admins see all | `200 OK` | `401`, `403` | List filtered cargo orders |
| `GET` | `/api/v1/orders/{id}` | `farmer`, `driver`, `admin` | Farmer must own; Driver must have offer/booking; Admin unrestricted | `200 OK` | `401`, `403`, `404` | Get single cargo order details |
| `PATCH` | `/api/v1/orders/{id}` | `farmer`, `admin` | Farmer must own; Locked if confirmed/in-transit/cancelled | `200 OK` | `401`, `403`, `404`, `409`, `422` | Update order details (weight, addresses, etc.) |
| `POST` | `/api/v1/orders/{id}/cancel` | `farmer`, `admin` | Farmer must own; Cancels order and active booking safely | `200 OK` | `401`, `403`, `404`, `409` | Cancel cargo order and restore reserved capacity |
| `POST` | `/api/v1/orders/{id}/match` | `farmer`, `admin` | Farmer must own; Invokes deterministic matching engine | `200 OK` | `401`, `403`, `404` | Run 6 hard constraints + weighted scoring across trips |
| `GET` | `/api/v1/drivers/me` | `driver`, `admin` | Driver must own profile | `200 OK` | `401`, `403`, `404` | Retrieve driver operational profile and stats |
| `PATCH` | `/api/v1/drivers/me` | `driver`, `admin` | Driver must own profile | `200 OK` | `401`, `403`, `404`, `422` | Update driver availability and current GPS coordinates |
| `POST` | `/api/v1/vehicles/` | `driver`, `admin` | Driver owns vehicle (`driver_id = current_user.id`) | `201 Created` | `401`, `403`, `422` | Register vehicle with capacity and handling features |
| `GET` | `/api/v1/vehicles/` | `driver`, `admin` | Driver sees own vehicles; Admin sees all | `200 OK` | `401`, `403` | List registered vehicles |
| `PATCH` | `/api/v1/vehicles/{id}` | `driver`, `admin` | Driver must own vehicle | `200 OK` | `401`, `403`, `404`, `422` | Update vehicle capacity or special feature flags |
| `POST` | `/api/v1/trips/` | `driver`, `admin` | Driver owns trip (`driver_id = current_user.id`) | `201 Created` | `401`, `403`, `422` | Publish scheduled corridor trip |
| `GET` | `/api/v1/trips/` | `driver`, `admin` | Driver sees own trips; Admin sees all | `200 OK` | `401`, `403` | List driver trips |
| `GET` | `/api/v1/trips/{id}` | `driver`, `admin` | Driver must own trip; Admin unrestricted | `200 OK` | `401`, `403`, `404` | Get single scheduled trip |
| `POST` | `/api/v1/offers/` | `farmer`, `admin` | Farmer creates offer to driver based on match | `201 Created` | `401`, `403`, `404`, `422` | Generate price quote and send offer to driver |
| `GET` | `/api/v1/offers/driver/{driver_id}` | `driver`, `admin` | Driver can only view offers directed to their ID | `200 OK` | `401`, `403` | List offers pending driver response |
| `POST` | `/api/v1/offers/{id}/driver-response` | `driver`, `admin` | Assigned driver only; Offer must not be expired | `200 OK` | `401`, `403`, `404`, `409`, `422` | Driver accepts or rejects quote (idempotent) |
| `POST` | `/api/v1/bookings/` | `farmer`, `admin` | Order owner; Prevents duplicate active bookings on order | `201 Created` | `401`, `403`, `404`, `409`, `422` | Initialize booking record in `DRAFT` / `PENDING_CONFIRMATION` |
| `GET` | `/api/v1/bookings/{id}` | `farmer`, `driver`, `admin` | Stakeholders only (order farmer or assigned driver) | `200 OK` | `401`, `403`, `404` | Retrieve booking details, breakdown, and milestones |
| `POST` | `/api/v1/bookings/{id}/confirm` | `farmer`, `driver`, `admin` | Requires both `farmer_approved` and `driver_accepted` | `200 OK` | `401`, `403`, `404`, `409` | Lock booking, deduct vehicle capacity, transition to `CONFIRMED` |
| `PATCH` | `/api/v1/bookings/{id}/status` | `driver`, `admin` | Assigned driver only; Enforces linear transit milestones | `200 OK` | `401`, `403`, `404`, `409`, `422` | Transition: `PICKUP_IN_PROGRESS -> PICKED_UP -> IN_TRANSIT -> DELIVERED` |
| `POST` | `/api/v1/bookings/{id}/delay` | `driver`, `admin` | Assigned driver only; Logs delay and triggers reassignment check | `200 OK` | `401`, `403`, `404`, `409`, `422` | Report transit delay with minutes and reason |
| `POST` | `/api/v1/bookings/{id}/cancel` | `farmer`, `driver`, `admin` | Stakeholders only; Restores reserved vehicle capacity | `200 OK` | `401`, `403`, `404`, `409` | Cancel booking and release vehicle capacity |
| `POST` | `/api/v1/telegram/webhook` | Webhook Auth | Header `X-Telegram-Bot-Api-Secret-Token` | `200 OK` | `403`, `422` | Process inbound driver/farmer Telegram bot callbacks |
| `GET` | `/health` | Public | None | `200 OK` | None | Basic service liveness probe |
| `GET` | `/health/ready` | Public | None | `200 OK` | `503` | Live MySQL database connectivity ping |

---

## 4. Booking & Order State Machine Reference

### State Transition Graph

```mermaid
stateDiagram-v2
    [*] --> DRAFT : Order / Booking Created
    DRAFT --> PENDING_CONFIRMATION : Dual Approvals Initiated
    PENDING_CONFIRMATION --> CONFIRMED : Farmer Approved + Driver Accepted
    CONFIRMED --> PICKUP_IN_PROGRESS : Driver Dispatched
    PICKUP_IN_PROGRESS --> PICKED_UP : Cargo Loaded
    PICKED_UP --> IN_TRANSIT : In Corridor Transit
    IN_TRANSIT --> DELIVERED : Delivery Complete
    
    CONFIRMED --> DELAY_REPORTED : Minor Delay Reported
    DELAY_REPORTED --> CONFIRMED : Resumed Schedule
    
    CONFIRMED --> REASSIGNMENT_PENDING : Deadline Breached
    REASSIGNMENT_PENDING --> REASSIGNED : Alternative Driver Found
    REASSIGNMENT_PENDING --> CANCELLED : No Viable Alternative
    
    DRAFT --> CANCELLED : User / Farmer Cancellation
    PENDING_CONFIRMATION --> CANCELLED : User / Farmer Cancellation
    CONFIRMED --> CANCELLED : Cancelled (Capacity Restored)
    DELIVERED --> [*]
    CANCELLED --> [*]
```

### State Machine Integrity Rules
1. **Dual Approval Rule:**
   - A booking cannot transition to `CONFIRMED` until **both** `farmer_approved == True` and `driver_accepted == True`.
   - Attempting to confirm prematurely returns HTTP `409 Conflict` with code `MISSING_APPROVALS`.
2. **Strict Stepwise Delivery Milestones:**
   - Transit progression is strictly sequential: `CONFIRMED` -> `PICKUP_IN_PROGRESS` -> `PICKED_UP` -> `IN_TRANSIT` -> `DELIVERED`.
   - Any attempt to bypass milestones (e.g. jumping from `CONFIRMED` directly to `IN_TRANSIT` or `DELIVERED`) is rejected with HTTP `409 Conflict` (`INVALID_STATUS_TRANSITION`).
3. **Pessimistic Concurrency & Capacity Locking:**
   - During booking confirmation, the driver's active vehicle is queried using SQLAlchemy `with_for_update()`.
   - The engine validates that `available_capacity_kg >= order.weight_kg`.
   - `available_capacity_kg` is decremented by `order.weight_kg` in the same atomic transaction.
   - If an active booking is cancelled or reassigned, `available_capacity_kg` is restored up to `max_capacity_kg`.
4. **Duplicate Booking Prevention:**
   - An order can only have one active booking (`DRAFT`, `PENDING_CONFIRMATION`, `CONFIRMED`, `IN_TRANSIT`).
   - The database enforces a `UNIQUE` constraint on `bookings.order_id`. Any secondary booking attempt returns HTTP `409 Conflict`.
5. **Delay Reporting & Reassignment Routine:**
   - When a driver posts a delay (`POST /api/v1/bookings/{id}/delay`), `TripEvent` logs the delay metadata.
   - The engine calculates `projected_delivery = planned_arrival + delay_minutes`.
   - If `projected_delivery > order.deadline`:
     1. Booking transitions to `REASSIGNMENT_PENDING`.
     2. Original vehicle's capacity is restored.
     3. `matching_service` evaluates alternative trips with compatible handling and remaining capacity.
     4. If an alternative driver trip is matched, booking transitions to `REASSIGNED` and capacity is deducted from the new vehicle.
     5. If no alternative exists, booking transitions to `CANCELLED` and farmer is notified via Telegram/API.

---

## 5. Verification & Real Pytest Execution Report

### MySQL Environment Setup
- **Server:** MySQL Community Server 8.0 on `127.0.0.1:3306`
- **Driver:** PyMySQL 1.1.1
- **Dev Database:** `loadmate` (Seeded with 30 drivers, 30 vehicles, 30 corridor trips, 5 farmers, 10 sample orders)
- **Test Database:** `loadmate_test` (Isolated database, clean table truncation per test)

### Automated Pytest Suite Results
```text
============================= test session starts =============================
platform win32 -- Python 3.13.14, pytest-8.4.2, pluggy-1.7.0 -- backend\.venv\Scripts\python.exe
rootdir: C:\Users\Ashwin\Desktop\InnovaX backend\backend
configfile: pytest.ini
testpaths: tests
plugins: anyio-4.16.0, asyncio-0.26.0

tests/test_a_basic_api.py::test_health_and_readiness_endpoints PASSED              [  3%]
tests/test_a_basic_api.py::test_auth_register_login_and_profile_flow PASSED       [  6%]
tests/test_a_basic_api.py::test_order_crud_flow PASSED                             [ 10%]
tests/test_a_basic_api.py::test_driver_vehicle_trip_crud_flow PASSED               [ 13%]
tests/test_a_basic_api.py::test_matching_offers_and_booking_confirmation_flow PASSED [ 17%]
tests/test_b_validation.py::test_reject_negative_and_zero_weight PASSED            [ 20%]
tests/test_b_validation.py::test_reject_negative_quantity PASSED                   [ 24%]
tests/test_b_validation.py::test_reject_invalid_coordinates PASSED                 [ 27%]
tests/test_b_validation.py::test_reject_missing_required_fields PASSED             [ 31%]
tests/test_b_validation.py::test_reject_past_deadlines PASSED                      [ 34%]
tests/test_b_validation.py::test_reject_invalid_status_edits_on_locked_orders PASSED [ 37%]
tests/test_c_security_rbac.py::test_unauthenticated_request_rejected_with_401 PASSED [ 41%]
tests/test_c_security_rbac.py::test_invalid_and_expired_jwt_tokens PASSED         [ 44%]
tests/test_c_security_rbac.py::test_farmer_order_isolation_prevents_cross_access PASSED [ 48%]
tests/test_c_security_rbac.py::test_driver_cannot_respond_to_another_drivers_offer PASSED [ 51%]
tests/test_c_security_rbac.py::test_telegram_webhook_secret_enforcement PASSED   [ 55%]
tests/test_d_matching_engine.py::test_matching_hard_filters_and_disqualifications PASSED [ 58%]
tests/test_d_matching_engine.py::test_osrm_fallback_to_haversine PASSED            [ 62%]
tests/test_e_booking_concurrency.py::test_missing_approval_blocks_booking_confirmation PASSED [ 65%]
tests/test_e_booking_concurrency.py::test_duplicate_active_booking_prevention_on_same_order PASSED [ 68%]
tests/test_e_booking_concurrency.py::test_idempotent_offer_responses PASSED       [ 72%]
tests/test_e_booking_concurrency.py::test_capacity_deduction_and_safe_restoration PASSED [ 75%]
tests/test_f_delivery_tracking.py::test_delivery_status_lifecycle_and_trip_event_logging PASSED [ 79%]
tests/test_f_delivery_tracking.py::test_reject_illegal_status_jump PASSED          [ 82%]
tests/test_f_delivery_tracking.py::test_delay_reporting_and_event_persistence PASSED [ 86%]
tests/test_g_mysql_integrity.py::test_foreign_key_constraint_enforcement PASSED   [ 89%]
tests/test_g_mysql_integrity.py::test_unique_phone_constraint_enforcement PASSED   [ 93%]
tests/test_g_mysql_integrity.py::test_unique_telegram_chat_id_constraint PASSED   [ 96%]
tests/test_g_mysql_integrity.py::test_transaction_rollback_preserves_database_consistency PASSED [100%]

============================= 29 passed in 68.37s =============================
```

### Coverage by Category
| Category | File | Count | Verified Behaviors |
| :--- | :--- | :---: | :--- |
| **A. Basic API Flow** | `test_a_basic_api.py` | 5 | Liveness, readiness DB ping, register/login, order CRUD, driver/trip CRUD, end-to-end matching & booking. |
| **B. Data Validation** | `test_b_validation.py` | 6 | Rejection of non-positive weight/quantity, out-of-bounds coordinates, past deadlines, locked order edits. |
| **C. Security & RBAC** | `test_c_security_rbac.py` | 5 | Missing JWT (401), invalid/expired JWT (401), cross-farmer order isolation (403), cross-driver offer isolation (403), webhook secret header (403). |
| **D. Matching Engine** | `test_d_matching_engine.py` | 2 | 6 hard filters (inactive driver, capacity, handling compatibility, detour limit, deadline feasibility, booking conflict), OSRM fallback to Haversine. |
| **E. Concurrency & Booking** | `test_e_booking_concurrency.py` | 4 | Missing dual approval block (409), duplicate active booking prevention, idempotent offer responses, vehicle capacity deduction and restoration. |
| **F. Delivery Tracking** | `test_f_delivery_tracking.py` | 3 | Stepwise milestone progression (`PICKUP_IN_PROGRESS -> PICKED_UP -> IN_TRANSIT -> DELIVERED`), invalid transition jumps (409), delay reporting with `TripEvent` logging. |
| **G. MySQL Integrity** | `test_g_mysql_integrity.py` | 4 | MySQL InnoDB foreign key cascade/rejection, unique phone constraint, unique Telegram ID constraint, transaction rollback on failure. |

### Known MVP Architecture Boundaries
1. **Public OSRM Endpoint:** The development environment uses the public demo server `https://router.project-osrm.org`. Production deployments should host a self-contained local OSRM Sri Lanka extract or rely on the validated Haversine fallback to avoid public rate-limiting.
2. **Single Active Booking per Order:** An order is strictly bound to one active booking at a time to prevent multi-driver cargo disputes.
3. **In-Process Delays:** Delay evaluation executes synchronously during the `POST /api/v1/bookings/{id}/delay` API call; a distributed Celery/Redis worker queue can be introduced if background GPS telemetry streams expand.

---

## 6. Chronological Change & Decision Log

## Change Log

| Date / Phase | Files Modified | What Was Done | What Happened / Root Cause | Why This Approach Was Chosen |
| :--- | :--- | :--- | :--- | :--- |
| **Phase 1** (Security & Hardening) | `app/models/*`, `app/core/security.py`, `app/api/v1/auth.py`, `app/api/deps.py`, `alembic/versions/002_hardening_and_auth.py`, `seed_data.py` | 1. Converted monetary columns to `Numeric(10, 2)`.<br>2. Added `hashed_password`, `is_active`, unique indexes on `phone` and `telegram_chat_id`.<br>3. Implemented JWT auth (`POST /register`, `POST /login`, `GET /me`) with bcrypt hashing.<br>4. Added RBAC dependencies and ownership filters across orders, drivers, vehicles, and trips. | Prior schema used `Float` for currency (floating point rounding issues) and lacked authentication. Migration `002` applied cleanly to MySQL `loadmate`. Seed script updated to hash passwords. | Guarantees exact decimal precision for financial accounting and enforces strict role-based access control and tenant isolation. |
| **Phase 2** (Lifecycle & Concurrency) | `app/api/v1/orders.py`, `app/api/v1/offers.py`, `app/api/v1/bookings.py`, `app/services/booking_service.py`, `app/services/pricing_service.py`, `app/api/v1/telegram.py`, `alembic/versions/003_phase2_fields.py` | 1. Locked orders in non-draft statuses from editing (`409`).<br>2. Enforced linear booking state machine.<br>3. Implemented dual farmer+driver approvals.<br>4. Added pessimistic locking (`with_for_update`) on vehicle capacity.<br>5. Added immutable `pricing_breakdown` JSON snapshots.<br>6. Added delay reporting and reassignment flow.<br>7. Added Telegram webhook secret validation. | Unrestricted edits previously allowed corrupting confirmed deliveries. Concurrent bookings could oversubscribe vehicles. Migration `003` added `pricing_breakdown`, `delay_reason`, and `delay_reported_at`. | Eliminates race conditions in freight reservations and preserves legal cost snapshots regardless of fuel price fluctuations. |
| **Phase 3** (Real MySQL Testing & Documentation) | `tests/conftest.py`, `tests/test_a` to `test_g.py`, `backend/README.md`, `backend/API_INTEGRATION_GUIDE.md`, `.gitignore`, `backend/.gitignore`, `app/main.py`, `app/api/v1/trips.py` | 1. Configured Pytest to execute against real MySQL database `loadmate_test`.<br>2. Built comprehensive 29-test suite across 7 categories.<br>3. Fixed Pydantic v2 `ValueError` serialization in `main.py`.<br>4. Added `GET /api/v1/trips/{id}`.<br>5. Documented 19-section operational `README.md` and teammate integration guide `API_INTEGRATION_GUIDE.md`. | Pydantic exception handler crashed when serializing raw exceptions. MySQL `REPEATABLE READ` isolation required explicit `db.commit()` in test fixtures to observe committed client state. All 29 tests passed in 68.37s. | Testing against real MySQL ensures full fidelity of foreign keys, unique indexes, and locking behaviors that SQLite in-memory cannot simulate. |
| **Audit & Governance** (System Audit & Log Routine) | `backend/PROJECT_AUDIT_AND_LOG.md`, `.agent/rules/engineering-log-routine.md`, `backend/README.md` | 1. Executed live MySQL Alembic and idempotency validation.<br>2. Verified 29/29 Pytest pass rate on `loadmate_test`.<br>3. Authored unified system audit and reference manual.<br>4. Established permanent workspace rule for continuous change logging. | Live verification confirmed `loadmate` at head `003_phase2_fields`, idempotent `seed_data.py` (30 drivers, 30 vehicles, 30 trips, 5 farmers, 10 orders), and 29/29 passing tests in 68.37s. | Provides a single source of truth for all human developers and AI assistants, preventing context loss and unmonitored architectural drift. |

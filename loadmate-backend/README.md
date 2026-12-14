# LoadMate Authoritative Backend & Dispatch Engine

LoadMate is a **Multilingual Voice-Based Micro-Freight Dispatch Agent** designed to eliminate middleman exploitation and minimize deadhead mileage for smallholder farmers and micro-freight truck drivers in Sri Lanka.

This repository hosts the authoritative **FastAPI backend, MySQL 8 relational database (PyMySQL), deterministic two-stage matching engine, OSRM road routing adapter, Decimal pricing service, and concurrency-hardened booking state machine**.

---

## Table of Contents
1. [Overview & Architecture](#1-overview--architecture)
2. [Repository Layout & Component Map](#2-repository-layout--component-map)
3. [Prerequisites](#3-prerequisites)
4. [Virtual Environment & Dependencies Setup](#4-virtual-environment--dependencies-setup)
5. [MySQL 8 Database Creation (Development & Test)](#5-mysql-8-database-creation-development--test)
6. [Environment Configuration (.env & .env.example)](#6-environment-configuration-env--envexample)
7. [Alembic Database Migrations](#7-alembic-database-migrations)
8. [Synthetic Corridors & Seeding (seed_data.py)](#8-synthetic-corridors--seeding-seed_datapy)
9. [Running the Development Server](#9-running-the-development-server)
10. [Health Probes & Readiness Checks](#10-health-probes--readiness-checks)
11. [Authentication & Security Guide (JWT, bcrypt, RBAC)](#11-authentication--security-guide-jwt-bcrypt-rbac)
12. [Order Management & Lifecycle Rules](#12-order-management--lifecycle-rules)
13. [Deterministic Matching Engine (Two-Stage)](#13-deterministic-matching-engine-two-stage)
14. [Pricing Service & Fuel Breakdown Formula](#14-pricing-service--fuel-breakdown-formula)
15. [Booking State Machine & Concurrency Control](#15-booking-state-machine--concurrency-control)
16. [Telegram Webhook Integration Guide](#16-telegram-webhook-integration-guide)
17. [Running Automated Pytest Suite (Categories A–G)](#17-running-automated-pytest-suite-categories-a-g)
18. [Troubleshooting & Common Pitfalls](#18-troubleshooting--common-pitfalls)
19. [Production Deployment Guide](#19-production-deployment-guide)
20. [Engineering Audit & Change Log Routine](#20-engineering-audit--change-log-routine)

---

## 1. Overview & Architecture

### Service Boundaries & Team Responsibilities
- **Backend (This Service):** Authoritative REST API (`/api/v1`) providing database persistence, concurrency control, mathematical pricing, route detours, matching algorithms, and booking states.
- **AI Agent Teammate (LangGraph):** Voice audio ingestion (Sinhala, Tamil, English), speech-to-text (Whisper/Gemini), LLM parameter extraction, and calling backend endpoints as authoritative tools.
- **Frontend Teammate (React UI):** Farmer booking portal, driver dispatch cockpit, Leaflet route maps, and admin operational controls.

```mermaid
graph TD
    UI[React Frontend UI] -->|REST API + Bearer JWT| API[FastAPI Gateway /api/v1]
    Agent[LangGraph Agent] -->|Tool REST Invocations| API
    TG[Telegram Bot Webhook] -->|Signed Webhook HMAC| API
    
    API --> Auth[Security & RBAC]
    API --> OrdSvc[Order Service]
    API --> MatchSvc[Matching Service]
    API --> BookSvc[Booking State Machine]
    API --> PriceSvc[Pricing Service Decimal]
    
    MatchSvc --> RouteSvc[OSRM / Haversine Routing]
    BookSvc --> RowLock[Pessimistic Row Locking with_for_update]
    
    RowLock --> MySQL[(MySQL 8 InnoDB utf8mb4)]
    Auth --> MySQL
    OrdSvc --> MySQL
```

---

## 2. Repository Layout & Component Map

```
backend/
├── alembic/
│   ├── versions/
│   │   ├── 001_initial_schema.py      # Base 11 MySQL tables with explicit VARCHAR lengths
│   │   ├── 002_hardening_and_auth.py  # Numeric(10,2) prices, bcrypt hash, unique indexes
│   │   └── 003_phase2_fields.py       # Expiry timestamps & snapshot pricing breakdowns
│   └── env.py                         # Dynamic DATABASE_URL and Base metadata loader
├── app/
│   ├── api/
│   │   ├── deps.py                    # get_db, get_current_user, require_role(["farmer","driver","admin"])
│   │   └── v1/
│   │       ├── auth.py                # POST /register, POST /login, GET /me
│   │       ├── bookings.py            # POST /bookings, PATCH /bookings/{id}/status, POST /delay, POST /reassign
│   │       ├── drivers.py             # GET /drivers, GET /drivers/{id}, POST /drivers
│   │       ├── health.py              # GET /health, GET /health/ready (live DB ping)
│   │       ├── matching.py            # POST /matching/orders/{id}, GET /matching/orders/{id}
│   │       ├── offers.py              # POST /offers, POST /offers/{id}/respond
│   │       ├── orders.py              # POST /orders, GET /orders, GET /orders/{id}, PATCH /orders/{id}
│   │       ├── router.py              # Aggregated v1 API router
│   │       ├── telegram.py            # POST /telegram/webhook (secret validation, dedup, dispatch)
│   │       ├── trips.py               # POST /trips, GET /trips, GET /trips/{id}
│   │       └── vehicles.py            # POST /vehicles, GET /vehicles, GET /vehicles/{id}
│   ├── core/
│   │   ├── config.py                  # Pydantic Settings (.env loader)
│   │   ├── logging.py                 # Structured application logging
│   │   └── security.py                # Passlib/bcrypt password hashing, PyJWT token generator
│   ├── db/
│   │   ├── base.py                    # SQLAlchemy 2.0 DeclarativeBase
│   │   └── session.py                 # MySQL Engine (pool_pre_ping=True, pool_recycle=3600)
│   ├── models/                        # 11 Relational Models (String(36) UUIDs, utf8mb4)
│   │   ├── user.py                    # User, FarmerProfile
│   │   ├── driver.py                  # DriverProfile
│   │   ├── vehicle.py                 # Vehicle (with available_capacity_kg)
│   │   ├── trip.py                    # DriverTrip
│   │   ├── order.py                   # CargoOrder
│   │   ├── match.py                   # Match (rank, score, reasons)
│   │   ├── offer.py                   # Offer (expires_at, snapshot pricing)
│   │   ├── booking.py                 # Booking (quoted_price_lkr, confirmation_code)
│   │   └── trip_event.py              # TripEvent, AuditEvent
│   ├── schemas/                       # Pydantic v2 schemas with strict field validators
│   └── services/                      # Authoritative domain engines
│       ├── booking_service.py         # State machine transitions, row locking, delay reassignment
│       ├── matching_service.py        # Two-stage hard filters and weighted ranking
│       ├── order_service.py           # Domain validation, lifecycle locks, audit trails
│       ├── pricing_service.py         # Decimal fuel + time + handling pricing formula
│       └── routing_service.py         # OSRM driving route client with Haversine fallback
├── tests/                             # Pytest suite running on MySQL 8 (loadmate_test)
│   ├── conftest.py                    # Real MySQL engine, clean_database table truncation
│   ├── test_a_basic_api.py            # Category A: Core CRUD and health probes
│   ├── test_b_validation.py           # Category B: Coordinates, negative weights, past deadlines
│   ├── test_c_security_rbac.py        # Category C: Authentication, tokens, data isolation
│   ├── test_d_matching_engine.py      # Category D: 6 hard constraints, scoring, OSRM fallback
│   ├── test_e_booking_concurrency.py  # Category E: Double-allocation, idempotency, offer expiry
│   ├── test_f_delivery_tracking.py    # Category F: Stepwise delivery, status jumps, delay logs
│   └── test_g_mysql_integrity.py      # Category G: Foreign keys, unique indexes, rollbacks
├── seed_data.py                       # Corridors, 30 drivers, 30 vehicles, 30 trips, 10 orders
├── requirements.txt                   # Locked production & test dependencies
├── alembic.ini                        # Alembic database configuration
├── pytest.ini                         # Pytest configuration
├── API_INTEGRATION_GUIDE.md           # Teammate JSON guide for Frontend & Agent
└── README.md
```

---

## 3. Prerequisites

- **Python:** 3.11, 3.12, or 3.13.
- **MySQL Server:** 8.0 or 8.4 LTS running locally or in Docker.
- **Git:** Version 2.30+.
- **Network Access:** (Optional) Open Source Routing Machine access to `https://router.project-osrm.org` (backend automatically falls back to offline Haversine formulas if unreachable).

---

## 4. Virtual Environment & Dependencies Setup

```bash
# Clone repository and enter backend directory
cd backend

# Create virtual environment (.venv)
python -m venv .venv

# Activate virtual environment
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# Windows Command Prompt:
.\.venv\Scripts\activate.bat
# Linux / macOS:
source .venv/bin/activate

# Upgrade pip and install all dependencies
pip install --upgrade pip
pip install -r requirements.txt
```

---

## 5. MySQL 8 Database Creation (Development & Test)

Connect to your MySQL 8 instance using your root credentials and create both the development database (`loadmate`) and the dedicated test database (`loadmate_test`) with `utf8mb4` character set:

```sql
-- Development Database
CREATE DATABASE IF NOT EXISTS loadmate
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

-- Dedicated Automated Test Database (Isolated from dev data)
CREATE DATABASE IF NOT EXISTS loadmate_test
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;
```

---

## 6. Environment Configuration (.env & .env.example)

Create `.env` in the `backend/` directory based on `.env.example`:

```env
APP_ENV=development
API_V1_PREFIX=/api/v1

# MySQL 8 Connection String (replace with your local root password)
DATABASE_URL=mysql+pymysql://root:1234@127.0.0.1:3306/loadmate?charset=utf8mb4

# CORS: Allow frontend dev servers
CORS_ORIGINS=["http://localhost:5173","http://127.0.0.1:5173"]

# External Routing
OSRM_BASE_URL=https://router.project-osrm.org

# Economics & Currency
DIESEL_PRICE_LKR=315.00
MAX_DETOUR_MINUTES=30.0
DEFAULT_CURRENCY=LKR

# Security & JWT Configuration
SECRET_KEY=loadmate-dev-secret-key-32-chars-long-min-2026!
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=1440

# Integrations
TELEGRAM_BOT_TOKEN=
TELEGRAM_WEBHOOK_SECRET=loadmate-telegram-secret-token-2026
GEMINI_API_KEY=
```

---

## 7. Alembic Database Migrations

LoadMate uses strict, forward-only Alembic migrations targeting MySQL 8:
- **001_initial_schema.py:** 11 relational tables with explicit string lengths (`String(36)` UUIDs, `String(255)` labels).
- **002_hardening_and_auth.py:** Converts monetary floats to `Numeric(10,2)` for exact decimal arithmetic; adds `hashed_password`, `is_active`, and unique indexes.
- **003_phase2_fields.py:** Adds `expires_at` and `pricing_breakdown_json` to `offers`, and `pricing_breakdown_json` to `bookings`.

```bash
# Verify current migration status
alembic current

# Upgrade database to head
alembic upgrade head
```

---

## 8. Synthetic Corridors & Seeding (seed_data.py)

Populate the database with realistic agricultural micro-freight corridors across Sri Lanka:
- **Corridors:**
  1. Welimada -> Nuwara Eliya -> Peliyagoda (Highland Vegetables)
  2. Dambulla -> Kurunegala -> Colombo (Central Dry Zone Produce)
  3. Kandy -> Kegalle -> Colombo (Spices & Fruits)
  4. Jaffna -> Anuradhapura -> Colombo (Northern Red Onions & Chillies)
  5. Badulla -> Ratnapura -> Peliyagoda (Uva Tea & Vegetables)
- **Seeded Entities:** 30 Driver profiles, 30 Vehicles, 30 Scheduled Trips, 5 Farmer profiles, and 10 Multilingual Orders (Sinhala, Tamil, English).

```bash
python seed_data.py
```
> Demo Login Password for all seeded users: `Pass@1234`

---

## 9. Running the Development Server

Start the authoritative FastAPI server via Uvicorn:

```bash
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

- **Interactive OpenAPI Documentation (Swagger UI):** [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- **ReDoc Alternative UI:** [http://127.0.0.1:8000/redoc](http://127.0.0.1:8000/redoc)
- **OpenAPI JSON Spec:** [http://127.0.0.1:8000/openapi.json](http://127.0.0.1:8000/openapi.json)

---

## 10. Health Probes & Readiness Checks

The server exposes two distinct health endpoints designed for container orchestration (Kubernetes / Docker) and uptime monitoring:

1. **Liveness Probe (`GET /health`):**
   - Returns HTTP `200` immediately if the ASGI process is running.
   ```json
   { "status": "ok", "service": "loadmate-api", "version": "1.0.0" }
   ```
2. **Readiness Probe (`GET /health/ready` and `GET /api/v1/health/ready`):**
   - Executes `SELECT 1` against the live MySQL connection pool.
   - Returns HTTP `200` if MySQL is connected; returns HTTP `503` if the database is unreachable.
   ```json
   { "status": "ready", "service": "loadmate-api", "database": "connected" }
   ```

---

## 11. Authentication & Security Guide (JWT, bcrypt, RBAC)

### Password Hashing
- Utilizes `bcrypt` algorithm with salt rounds managed by `passlib`. Plaintext passwords are never logged or stored.

### JSON Web Tokens (JWT)
- Issued via `POST /api/v1/auth/login`. Token payload includes `sub` (user_id), `role`, and expiration (`exp`).
- Pass in all protected endpoints via standard Bearer format:
  ```http
  Authorization: Bearer <access_token>
  ```

### Role-Based Authorization & Data Isolation
- `require_role(["farmer"])`: Only farmers can create orders.
- `require_role(["driver"])`: Only drivers can create trips, register vehicles, and accept/reject offers.
- **Ownership Invariants:**
  - Farmers can only view and update their own orders (`order.farmer_id == current_user.id`).
  - Drivers can only view and update their own trips, vehicles, and assigned offers.
  - Cross-user access returns HTTP `403 FORBIDDEN`.

---

## 12. Order Management & Lifecycle Rules

Orders follow a strict lifecycle managed by [order_service.py](file:///c:/Users/Ashwin/Desktop/InnovaX%20backend/backend/app/services/order_service.py):
- **Initial Status:** `PENDING_MATCHING`
- **Validation Constraints:**
  - `weight_kg > 0` and `quantity > 0`
  - Valid geographic latitude `[-90.0, 90.0]` and longitude `[-180.0, 180.0]`
  - `deadline` must be in the future (relative to UTC `now`)
  - `handling` flags restricted to: `perishable`, `covered`, `dry`, `fragile`, `refrigerated`
- **Modification Guard (HTTP 409):** Once an order enters `CONFIRMED`, `IN_TRANSIT`, `DELIVERED`, or `CANCELLED`, `PATCH /api/v1/orders/{order_id}` rejects modifications with error code `ORDER_LOCKED`.
- **Status Edit Protection:** Direct status modification via `PATCH` is disabled; status advances exclusively through the booking state machine.

---

## 13. Deterministic Matching Engine (Two-Stage)

Matching is deterministic, explainable, and fully auditable:

### Stage 1: Hard Constraint Filters
1. **Driver & Vehicle Status:** Both must be `active`.
2. **Spare Capacity:** `vehicle.available_capacity_kg >= order.weight_kg`.
3. **Cargo Handling Compatibility:** Lacks required capability $\rightarrow$ disqualified. Hazardous materials mixed with food $\rightarrow$ strictly disqualified.
4. **Detour Limit:** Route detour $\le 30.0$ minutes.
5. **Deadline Feasibility:** Expected arrival $\le$ order deadline.
6. **No Conflict:** Driver is not already committed to an active transit booking.

### Stage 2: Weighted Multi-Factor Scoring (0–100)
$$\text{Score} = 0.20 \times \text{CapacityFit} + 0.35 \times \text{RouteFit} + 0.25 \times \text{DetourFit} + 0.20 \times \text{TimeFit}$$
Every candidate (eligible or disqualified) is saved to the `matches` table with an array of plain-language reasons.

---

## 14. Pricing Service & Fuel Breakdown Formula

Prices are computed using exact Python `Decimal` arithmetic with round-half-up quantization:

$$\text{FuelCost} = \left(\frac{\Delta \text{km}}{\text{km\_per\_litre}}\right) \times \text{DieselPrice}_{\text{LKR}}$$
$$\text{TimeCost} = \left(\frac{\Delta \text{minutes}}{60}\right) \times 300.00_{\text{LKR/hr}}$$
$$\text{HandlingIncentive} = 250.00_{\text{LKR}} + (\text{weight\_kg} \times 0.50)$$
$$\text{DriverCompensation} = \text{FuelCost} + \text{TimeCost} + \text{HandlingIncentive}$$
$$\text{PlatformFee} = \text{DriverCompensation} \times 0.05$$
$$\text{TotalEstimated} = \max(500.00_{\text{LKR}}, \text{DriverCompensation} + \text{PlatformFee})$$

The complete breakdown snapshot is saved directly into `offer.pricing_breakdown_json` and `booking.pricing_breakdown_json`, ensuring historical bookings are protected against future diesel price fluctuations.

---

## 15. Booking State Machine & Concurrency Control

```mermaid
stateDiagram-v2
    [*] --> DRAFT
    DRAFT --> PENDING_CONFIRMATION
    PENDING_CONFIRMATION --> PENDING_MATCHING
    PENDING_MATCHING --> MATCHES_AVAILABLE
    MATCHES_AVAILABLE --> OFFER_SENT
    
    OFFER_SENT --> DRIVER_ACCEPTED: Driver accepts
    OFFER_SENT --> DRIVER_REJECTED: Driver declines
    OFFER_SENT --> EXPIRED: now > expires_at
    
    DRIVER_ACCEPTED --> CONFIRMED: Farmer & Driver approved
    CONFIRMED --> PICKUP_IN_PROGRESS: Driver starts
    PICKUP_IN_PROGRESS --> PICKED_UP: Loaded
    PICKED_UP --> IN_TRANSIT: Highway transit
    IN_TRANSIT --> DELIVERED: Proof of delivery
    
    CONFIRMED --> DELAY_REPORTED: Minor delay
    DELAY_REPORTED --> IN_TRANSIT: Resumed
    DELAY_REPORTED --> REASSIGNMENT_PENDING: Deadline breached
    
    DRIVER_REJECTED --> REASSIGNMENT_PENDING
    REASSIGNMENT_PENDING --> REASSIGNED: Next candidate
    
    CONFIRMED --> CANCELLED: Capacity restored
    DELIVERED --> [*]
    CANCELLED --> [*]
```

- **Pessimistic Locking (`with_for_update()`):** The vehicle record is row-locked during confirmation. `available_capacity_kg` is deducted atomically.
- **Duplicate Prevention:** An order cannot have two simultaneous active bookings; concurrent confirmation requests receive HTTP `409 ORDER_ALREADY_BOOKED`.
- **Restoration Guarantee:** On cancellation, delivery, or reassignment, the vehicle's spare capacity is safely restored.

---

## 16. Telegram Webhook Integration Guide

The endpoint `POST /api/v1/telegram/webhook` handles real-time updates from Telegram bot webhooks:

1. **Secret Token Verification:** Checks `X-Telegram-Bot-Api-Secret-Token` against `settings.TELEGRAM_WEBHOOK_SECRET`. Rejects unauthorized payloads with HTTP `403`.
2. **Deduplication:** An in-memory LRU cache tracks `update_id`s. Duplicate Telegram retries receive HTTP `200 {"ok": true, "duplicate": true}` without re-executing logic.
3. **Chat ID Mapping:** Maps Telegram `chat.id` to `User.telegram_chat_id`.
4. **Driver Action Routing:**
   - Callback `accept:<offer_id>` routes to `booking_service.record_driver_response(accept=True)`.
   - Callback `reject:<offer_id>` routes to `booking_service.record_driver_response(accept=False)`.

---

## 17. Running Automated Pytest Suite (Categories A–G)

The test suite runs against the dedicated MySQL database `loadmate_test`. An autouse fixture truncates all tables cleanly between tests with `SET FOREIGN_KEY_CHECKS = 0;`, guaranteeing total test isolation and reproducibility.

```bash
# Run entire test suite with verbose output
pytest -v

# Run a specific category
pytest -v tests/test_a_basic_api.py
pytest -v tests/test_b_validation.py
pytest -v tests/test_c_security_rbac.py
pytest -v tests/test_d_matching_engine.py
pytest -v tests/test_e_booking_concurrency.py
pytest -v tests/test_f_delivery_tracking.py
pytest -v tests/test_g_mysql_integrity.py
```

### Coverage Matrix (29 Real MySQL Tests)
- **Category A (Basic API):** Health, readiness, auth flow, order CRUD, trip CRUD, end-to-end dispatch.
- **Category B (Validation):** Negative weight, negative quantity, invalid coordinates, missing fields, past deadline, locked order modification.
- **Category C (Security & RBAC):** 401 unauthenticated, 401 expired/invalid token, 403 farmer isolation, 403 driver isolation, 403 webhook secret.
- **Category D (Matching Engine):** Inactive drivers, capacity limits, handling flags, active conflicts, OSRM fallback.
- **Category E (Booking & Concurrency):** Dual approvals, duplicate booking prevention, offer idempotency, capacity deduction and restoration.
- **Category F (Delivery Tracking):** Stepwise delivery lifecycle, illegal transition rejection (409), delay timeline persistence.
- **Category G (MySQL Integrity):** Foreign key constraint enforcement, unique phone index, unique telegram index, transaction rollback consistency.

---

## 18. Troubleshooting & Common Pitfalls

### 1. MySQL Root Authentication Fails (`ERROR 1045`)
- Ensure the password in `.env` matches your local MySQL server.
- Test connection directly:
  ```bash
  python -c "import pymysql; conn = pymysql.connect(host='127.0.0.1', user='root', password='YOUR_PASSWORD', port=3306); print('Connected!'); conn.close()"
  ```

### 2. Foreign Key Constraint Errors on Direct Model Creation
- When creating a `CargoOrder` in scripts or test mocks, a corresponding `FarmerProfile` row must exist first in `farmer_profiles`. The REST endpoint `POST /orders` handles this automatically.

### 3. MySQL Repeatable Read MVCC Snapshot in Tests
- Because MySQL InnoDB defaults to `REPEATABLE READ`, querying through an open session after an external commit will read the old snapshot. Call `db.commit()` before querying refreshed data.

### 4. Pydantic v2 Exception Serialization
- Never pass raw `exc.errors()` into JSON responses if custom validators raise `ValueError`, as the `ctx['error']` object contains a non-serializable exception. The app's `validation_exception_handler` automatically sanitizes error structures.

---

## 19. Production Deployment Guide

### Uvicorn with Gunicorn Process Manager (Linux)
```bash
pip install gunicorn
gunicorn app.main:app \
  --workers 4 \
  --worker-class uvicorn.workers.UvicornWorker \
  --bind 0.0.0.0:8000 \
  --access-logfile /var/log/loadmate/access.log \
  --error-logfile /var/log/loadmate/error.log
```

### Reverse Proxy Configuration (Nginx)
```nginx
server {
    listen 80;
    server_name api.loadmate.lk;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

### Systemd Service Unit (`/etc/systemd/system/loadmate.service`)
```ini
[Unit]
Description=LoadMate Authoritative FastAPI Service
After=network.target mysql.service

[Service]
User=loadmate
WorkingDirectory=/opt/loadmate/backend
Environment="PATH=/opt/loadmate/backend/.venv/bin"
ExecStart=/opt/loadmate/backend/.venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
Restart=always

[Install]
WantedBy=multi-user.target
```

---

## 20. Engineering Audit & Change Log Routine

For detailed architectural snapshots, schema constraints, security matrices, and chronological decision histories, consult:
- **Comprehensive System Audit:** [`PROJECT_AUDIT_AND_LOG.md`](file:///c:/Users/Ashwin/Desktop/InnovaX%20backend/backend/PROJECT_AUDIT_AND_LOG.md)
- **Mandatory Engineering Log Rule:** [`../.agent/rules/engineering-log-routine.md`](file:///c:/Users/Ashwin/Desktop/InnovaX%20backend/.agent/rules/engineering-log-routine.md)

All future modifications to the `backend/` codebase must append a structured entry to the `## Change Log` section of `PROJECT_AUDIT_AND_LOG.md` recording timestamp, files changed, action taken, test verification, and rationale.


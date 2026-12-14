# LoadMate API Integration Guide

This guide is the authoritative integration manual for:
1. **React Frontend Engineers:** Building farmer order management screens, driver dispatch cockpits, Leaflet route maps, and tracking timelines.
2. **AI & LangGraph Engineers:** Calling LoadMate backend endpoints as authoritative tools from voice-based agent nodes.

---

## 1. Gateway & Base URLs

- **Base URL:** `http://localhost:8000/api/v1`
- **Swagger Documentation:** `http://localhost:8000/docs`
- **ReDoc Documentation:** `http://localhost:8000/redoc`
- **Default Currency:** `LKR` (Sri Lankan Rupee)
- **Timezone:** ISO-8601 UTC strings (e.g., `2026-11-13T12:00:00Z` or `+00:00`)

---

## 2. Standardized Error Format

Every error response across `/api/v1` conforms strictly to the following envelope:

```json
{
  "code": "ERROR_CODE_STRING",
  "message": "Human readable summary of the error.",
  "details": {
    "field": "specific_context"
  },
  "error": {
    "code": "ERROR_CODE_STRING",
    "message": "Human readable summary of the error.",
    "fields": ["pickup -> latitude"],
    "details": {},
    "request_id": "req-a1b2c3d4"
  }
}
```

### Standard HTTP Status Codes

| HTTP Status | Error Code | Common Cause |
|---|---|---|
| `400 Bad Request` | `BAD_REQUEST`, `OFFER_CREATION_FAILED` | Malformed payload or missing prerequisite parameters |
| `401 Unauthorized` | `AUTHENTICATION_REQUIRED`, `INVALID_TOKEN`, `TOKEN_EXPIRED` | Missing or invalid Bearer JWT token |
| `403 Forbidden` | `FORBIDDEN`, `UNAUTHORIZED_DRIVER`, `INVALID_WEBHOOK_SECRET` | Role mismatch or cross-user data access attempt |
| `404 Not Found` | `ORDER_NOT_FOUND`, `DRIVER_NOT_FOUND`, `BOOKING_NOT_FOUND` | Target entity does not exist |
| `409 Conflict` | `ORDER_LOCKED`, `APPROVALS_REQUIRED`, `ORDER_ALREADY_BOOKED`, `OFFER_EXPIRED`, `INVALID_STATE_TRANSITION` | Business rule or concurrency state violation |
| `422 Unprocessable` | `VALIDATION_ERROR`, `INVALID_COORDINATES`, `INVALID_DEADLINE` | Schema validation error (e.g. negative weight, past deadline) |

---

## 3. Authentication & Role-Based Access Control

### 3.1 Register User
- **Endpoint:** `POST /api/v1/auth/register`
- **Auth Required:** None

#### Request Payload
```json
{
  "phone": "+94771234567",
  "password": "FarmerPassword#2026",
  "display_name": "Bandara Herath",
  "role": "farmer",
  "preferred_language": "si",
  "telegram_chat_id": "789101112",
  "district": "Badulla",
  "organisation": "Welimada Farmers Co-op"
}
```

#### Response (`201 Created`)
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsIn...",
  "token_type": "bearer",
  "user_id": "6d9e0349-8c63-42e3-b605-df3a0937a06a",
  "display_name": "Bandara Herath",
  "role": "farmer",
  "preferred_language": "si"
}
```

### 3.2 Login
- **Endpoint:** `POST /api/v1/auth/login`
- **Auth Required:** None

#### Request Payload
```json
{
  "phone": "+94771234567",
  "password": "FarmerPassword#2026"
}
```

#### Response (`200 OK`)
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsIn...",
  "token_type": "bearer",
  "user_id": "6d9e0349-8c63-42e3-b605-df3a0937a06a",
  "display_name": "Bandara Herath",
  "role": "farmer",
  "preferred_language": "si"
}
```

---

## 4. Order Management (Farmer & Agent Workstream)

### 4.1 Create Cargo Order
- **Endpoint:** `POST /api/v1/orders`
- **Role Required:** `farmer` (or `admin`)

#### Request Payload
```json
{
  "farmer_id": "6d9e0349-8c63-42e3-b605-df3a0937a06a",
  "cargo_type": "Cabbage",
  "quantity": 25.0,
  "unit": "bags",
  "weight_kg": 500.0,
  "volume_m3": 3.0,
  "pickup": {
    "label": "Welimada Economic Centre",
    "latitude": 6.9038,
    "longitude": 80.9022
  },
  "dropoff": {
    "label": "Peliyagoda Manning Market",
    "latitude": 6.9654,
    "longitude": 79.8899
  },
  "deadline": "2026-11-14T18:00:00Z",
  "handling": ["perishable", "covered"],
  "language": "si"
}
```

#### Response (`201 Created`)
```json
{
  "id": "e93bf9d4-c9b1-4770-bc50-13f50a80e14c",
  "farmer_id": "6d9e0349-8c63-42e3-b605-df3a0937a06a",
  "cargo_type": "Cabbage",
  "quantity": 25.0,
  "unit": "bags",
  "weight_kg": 500.0,
  "volume_m3": 3.0,
  "pickup": {
    "label": "Welimada Economic Centre",
    "latitude": 6.9038,
    "longitude": 80.9022
  },
  "dropoff": {
    "label": "Peliyagoda Manning Market",
    "latitude": 6.9654,
    "longitude": 79.8899
  },
  "deadline": "2026-11-14T18:00:00Z",
  "handling": ["perishable", "covered"],
  "language": "si",
  "status": "PENDING_MATCHING",
  "created_at": "2026-11-13T12:00:00Z",
  "updated_at": "2026-11-13T12:00:00Z"
}
```

### 4.2 Update Cargo Order
- **Endpoint:** `PATCH /api/v1/orders/{order_id}`
- **Note:** Returns HTTP `409 ORDER_LOCKED` if order is `CONFIRMED`, `IN_TRANSIT`, `DELIVERED`, or `CANCELLED`. Unrestricted `status` edits are ignored.

#### Request Payload
```json
{
  "cargo_type": "Fresh Green Cabbage",
  "quantity": 30.0,
  "weight_kg": 600.0
}
```

---

## 5. Deterministic Matching Engine (AI Agent Tool)

LangGraph agent nodes call this endpoint as an authoritative tool to calculate and rank candidate truck trips along Sri Lankan transport corridors.

### 5.1 Execute Matching
- **Endpoint:** `POST /api/v1/matching/orders/{order_id}`
- **Role Required:** `farmer`, `driver`, or `admin`

#### Response (`200 OK`)
```json
{
  "order_id": "e93bf9d4-c9b1-4770-bc50-13f50a80e14c",
  "status": "MATCHES_AVAILABLE",
  "candidates": [
    {
      "rank": 1,
      "driver_id": "d041eef1-d227-4a02-b2d9-1bc0489cf301",
      "driver_name": "Saman Kumara",
      "driver_phone": "+94772345678",
      "trip_id": "993a4b92-76b4-4ef2-9f37-184511d5118c",
      "vehicle_id": "v1028392-12aa-4f28-97dc-33ff228800bb",
      "vehicle_type": "Lorry",
      "eligible": true,
      "score": 88.5,
      "detour_km": 14.2,
      "detour_minutes": 18.5,
      "available_capacity_kg": 1500.0,
      "estimated_price_lkr": 4250.0,
      "reasons": [
        "Sufficient spare capacity (1500.0 kg available)",
        "Compatible cargo capabilities: perishable, covered",
        "Detour of 18.5 min is within configured limit (30.0 min)",
        "Estimated arrival meets delivery deadline",
        "Route corridor strongly overlaps order trajectory"
      ],
      "disqualification_reasons": null
    },
    {
      "rank": 2,
      "driver_id": "d0999999-d227-4a02-b2d9-1bc0489cf399",
      "driver_name": "Anura Senanayake",
      "trip_id": "99999999-76b4-4ef2-9f37-184511d51199",
      "eligible": false,
      "score": 0.0,
      "disqualification_reasons": [
        "Insufficient spare capacity: order requires 500.0 kg, vehicle has 100.0 kg"
      ]
    }
  ]
}
```

---

## 6. Driver Offers & Response Workflow

### 6.1 Create Driver Offer
- **Endpoint:** `POST /api/v1/offers`
- **Role Required:** `farmer` (or `admin`)

#### Request Payload
```json
{
  "order_id": "e93bf9d4-c9b1-4770-bc50-13f50a80e14c",
  "driver_id": "d041eef1-d227-4a02-b2d9-1bc0489cf301",
  "vehicle_id": "v1028392-12aa-4f28-97dc-33ff228800bb",
  "offered_price_lkr": 4250.0
}
```

#### Response (`201 Created`)
```json
{
  "id": "off-77112233-aabb-ccdd-eeff-001122334455",
  "order_id": "e93bf9d4-c9b1-4770-bc50-13f50a80e14c",
  "driver_id": "d041eef1-d227-4a02-b2d9-1bc0489cf301",
  "vehicle_id": "v1028392-12aa-4f28-97dc-33ff228800bb",
  "offered_price_lkr": 4250.0,
  "pricing_breakdown_json": {
    "extra_distance_km": 14.2,
    "estimated_fuel_cost_lkr": 497.0,
    "driver_time_or_incentive_lkr": 592.5,
    "platform_fee_lkr": 54.48,
    "total_estimated_price_lkr": 4250.0,
    "currency": "LKR",
    "diesel_price_snapshot_lkr": 315.0,
    "is_estimate": true
  },
  "status": "PENDING",
  "created_at": "2026-11-13T12:05:00Z",
  "expires_at": "2026-11-13T12:35:00Z",
  "responded_at": null
}
```

### 6.2 Driver Responds to Offer (Accept / Reject)
- **Endpoint:** `POST /api/v1/offers/{offer_id}/respond`
- **Role Required:** `driver` (must match `offer.driver_id`)
- **Note:** Rejects expired offers with HTTP `409 OFFER_EXPIRED`. Repeating identical responses returns `already_processed: true` safely.

#### Request Payload
```json
{
  "driver_id": "d041eef1-d227-4a02-b2d9-1bc0489cf301",
  "accept": true,
  "rejection_reason": null
}
```

#### Response (`200 OK`)
```json
{
  "offer_id": "off-77112233-aabb-ccdd-eeff-001122334455",
  "status": "ACCEPTED",
  "already_processed": false,
  "message": "Response recorded successfully"
}
```

---

## 7. Booking Confirmation & State Machine

### 7.1 Confirm Booking
- **Endpoint:** `POST /api/v1/bookings`
- **Rules Enforced:**
  - `farmer_approved == true` AND `driver_approved == true` are strictly required.
  - Prevents duplicate active bookings on the same order (`409 ORDER_ALREADY_BOOKED`).
  - Row-locks vehicle (`with_for_update()`) and atomically deducts cargo weight.

#### Request Payload
```json
{
  "order_id": "e93bf9d4-c9b1-4770-bc50-13f50a80e14c",
  "driver_id": "d041eef1-d227-4a02-b2d9-1bc0489cf301",
  "vehicle_id": "v1028392-12aa-4f28-97dc-33ff228800bb",
  "quoted_price_lkr": 4250.0,
  "farmer_approved": true,
  "driver_approved": true
}
```

#### Response (`201 Created`)
```json
{
  "id": "bk-88223344-bbcc-ddee-ff00-112233445566",
  "order_id": "e93bf9d4-c9b1-4770-bc50-13f50a80e14c",
  "driver_id": "d041eef1-d227-4a02-b2d9-1bc0489cf301",
  "vehicle_id": "v1028392-12aa-4f28-97dc-33ff228800bb",
  "quoted_price_lkr": 4250.0,
  "confirmation_code": "LM-8F3A2C",
  "farmer_approved": true,
  "driver_approved": true,
  "status": "CONFIRMED",
  "accepted_at": "2026-11-13T12:06:00Z",
  "confirmed_at": "2026-11-13T12:06:00Z",
  "trip_events": [
    {
      "id": "evt-01",
      "booking_id": "bk-88223344-bbcc-ddee-ff00-112233445566",
      "event_type": "CONFIRMED",
      "message": "Booking confirmed. Code LM-8F3A2C. Reserved 500.0 kg capacity.",
      "location": "Welimada Economic Centre",
      "created_at": "2026-11-13T12:06:00Z"
    }
  ]
}
```

---

## 8. Real-Time Tracking & Delivery Progression

Drivers update transit milestones sequentially. Any invalid jump (e.g., `CONFIRMED -> DELIVERED`) is rejected with HTTP `409 INVALID_STATE_TRANSITION`.

### Allowed Transition Sequence
$$\text{CONFIRMED} \longrightarrow \text{PICKUP\_IN\_PROGRESS} \longrightarrow \text{PICKED\_UP} \longrightarrow \text{IN\_TRANSIT} \longrightarrow \text{DELIVERED}$$

### 8.1 Update Status
- **Endpoint:** `PATCH /api/v1/bookings/{booking_id}/status`
- **Role Required:** `driver` (assigned to this booking)

#### Request Payload
```json
{
  "status": "PICKUP_IN_PROGRESS",
  "location": "A7 Highway, Nuwara Eliya",
  "note": "Driver arrived at farm gate for loading"
}
```

### 8.2 Report Delay & Evaluate Deadline Breach
- **Endpoint:** `POST /api/v1/bookings/{booking_id}/delay`
- **Logic:** If revised ETA exceeds `order.deadline`, status automatically moves to `REASSIGNMENT_PENDING`, vehicle capacity is released, and the next eligible candidate is proposed.

#### Request Payload
```json
{
  "delay_minutes": 45.0,
  "reason": "Heavy fog and road obstruction on Ramboda Pass",
  "revised_eta": "2026-11-14T19:30:00Z",
  "location": "Ramboda Pass"
}
```

#### Response (`200 OK`)
```json
{
  "booking_id": "bk-88223344-bbcc-ddee-ff00-112233445566",
  "status": "REASSIGNMENT_PENDING",
  "delay_minutes": 45.0,
  "reason": "Heavy fog and road obstruction on Ramboda Pass",
  "revised_eta": "2026-11-14T19:30:00Z",
  "deadline_breached": true,
  "reassignment_recommended": true,
  "next_candidate": {
    "match_id": "match-8899",
    "driver_trip_id": "trip-002",
    "score": 82.4,
    "detour_km": 18.0,
    "estimated_price_lkr": 4400.0
  },
  "message": "Deadline breached: booking set to REASSIGNMENT_PENDING."
}
```

---

## 9. Telegram Webhook Specification

- **Endpoint:** `POST /api/v1/telegram/webhook`
- **Headers:** `X-Telegram-Bot-Api-Secret-Token: <TELEGRAM_WEBHOOK_SECRET>`
- **Deduplication:** Automatic on `update_id` (returns HTTP 200 `{"ok": true, "duplicate": true}`).

### Inline Callback Actions (Driver Accept / Reject)
When a driver clicks an inline keyboard button on Telegram, the bot forwards the callback:

```json
{
  "update_id": 990123,
  "callback_query": {
    "id": "cb-9001",
    "from": {
      "id": 789101112,
      "first_name": "Saman"
    },
    "data": "accept:off-77112233-aabb-ccdd-eeff-001122334455"
  }
}
```

#### Webhook Response (`200 OK`)
```json
{
  "ok": true,
  "action": "offer_accept",
  "user_id": "d041eef1-d227-4a02-b2d9-1bc0489cf301",
  "result": {
    "offer_id": "off-77112233-aabb-ccdd-eeff-001122334455",
    "status": "ACCEPTED",
    "already_processed": false,
    "message": "Response recorded successfully"
  }
}
```


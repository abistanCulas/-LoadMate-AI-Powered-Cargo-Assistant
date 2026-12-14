# LoadMate Frontend Integration Audit — Phase 1

Scope: read-only audit of `loadmate-frontend/`, `loadmate-ai-agent/`, and `loadmate-backend/`. No application source, models, migrations, or dependencies were changed. No environment files or secret values were inspected.

## 1. Current architecture

- **Frontend:** React 19 with Vite, JavaScript/JSX, React Router 7, Tailwind CSS 4, Leaflet/React-Leaflet, Lucide icons, and Recharts. Source is under `loadmate-frontend/src/{components,pages,services,assets}`. `src/services/api.js` is the central fetch client; the Vite dev server is configured in `vite.config.js`.
- **AI Agent:** separate FastAPI service (`loadmate-ai-agent/app/main.py`) with LangGraph cargo extraction, Gemini extraction, and Whisper voice transcription. It exposes `/health`, `/api/v1/ai/text-request`, `/api/v1/ai/voice-request`, and `/api/v1/ai/order-completion`.
- **Authoritative Backend:** separate FastAPI service (`loadmate-backend/app/main.py`) with SQLAlchemy persistence, JWT auth, orders, drivers, vehicles, trips, matching, offers, bookings, and Telegram. Routes are mounted under `/api/v1`.
- **Integration status:** the frontend client points at `http://localhost:8000/api` and carries endpoint contracts from the separate demo backend found inside the frontend ZIP. It is not currently wired to either the existing backend's `/api/v1` contract or the AI Agent's independent origin.

## 2. Frontend-to-AI endpoint mapping

| Frontend behavior | Current frontend call | Existing AI Agent contract | Audit result |
|---|---|---|---|
| Text cargo extraction | `api.extractCargoWithAI(text, language)` in `CreateOrder.jsx` | `POST /api/v1/ai/text-request`, JSON `{text, existing_request?}`; returns `cargo_request`, language, missing fields, clarification, completeness, next action/error | `extractCargoWithAI` is **not exported**. Existing `extractOrderAI(text, language)` calls the wrong URL (`/api/ai/extract-order`) with `{text, language}`; Agent takes no `language` field (language is detected or carried in `existing_request`). Response shapes also differ (`cargo_request` versus assumed flat legacy extraction fields). |
| Voice order extraction | `CreateOrder.jsx` records via `MediaRecorder`, but does not retain/upload audio | `POST /api/v1/ai/voice-request` as multipart `audio` file, optional `language_hint` (`en|si|ta`), optional `existing_request` JSON; same `AgentResponse` body | There is no frontend voice API function or audio upload. Current code fabricates a transcript after a delay then calls the missing text method. Current `voiceLang` values are `Tamil`/`Sinhala`/`English`, while agent hint values are `ta`/`si`/`en`. |
| Conversational completion | No frontend call | `POST /api/v1/ai/order-completion`, JSON `{message, existing_order_draft?, language?}` with draft/readiness/missing fields/next question | Missing frontend feature; useful for collecting Backend-ready fields conversationally. This endpoint accepts descriptive pickup/dropoff labels and coordinates in `OrderDraft`, but Agent does not geocode locations. |

## 3. Frontend-to-Backend endpoint mapping

Backend routes below are prefixed by `/api/v1` (`app/core/config.py`, `app/main.py`). The frontend currently uses `/api`.

| Frontend API function / usage | Current URL | Existing Backend endpoint | Result |
|---|---|---|---|
| `getHealth()` | `GET /api/health` | `GET /api/v1/health` (also root `/health`) | Prefix mismatch. |
| `login(email,password,role)` | `POST /api/auth/login`, `{email,password,role}` | `POST /api/v1/auth/login`, `{phone,password}` | URL and payload mismatch; backend derives role from account and returns JWT. |
| `register(userData)` | `POST /api/auth/register` | `POST /api/v1/auth/register` | Route exists, but UI payload is incompatible: backend requires `phone,password,display_name,role` and driver `licence_ref`; frontend gathers email/vehicle plate and sends no API call at all. |
| `getOrders(farmerId,status)` | `GET /api/orders?...` | `GET /api/v1/orders` | Prefix mismatch; requires bearer token. Scope is derived from user role; status and farmer_id filters supported. |
| `createOrder(orderData)` | `POST /api/orders` | `POST /api/v1/orders` | Route exists, but backend requires `farmer_id`, `pickup:{label,latitude,longitude}`, `dropoff:{...}`, deadline, cargo, handling/language. Auth supplies farmer identity, but schema currently still marks `farmer_id` required. UI sends flat labels, `destination_location`, `delivery_deadline`, notes, and no coordinates/handling/language. |
| `updateOrderStatus(orderId,status)` | `PATCH /api/orders/{id}/status` with JSON | `PATCH /api/v1/orders/{id}` (attributes only); status lifecycle transitions are via `PATCH /api/v1/bookings/{id}/status` | Wrong URL and contract. Existing Backend deliberately does not allow unrestricted status changes on orders. |
| `getDrivers()` | `GET /api/drivers` | `GET /api/v1/drivers` | Path exists, requires authentication; role visibility differs and response schema differs. |
| `driverAction(orderId,driverId,action)` | `POST /api/drivers/action` | No matching endpoint. Existing workflow uses matches, offers and bookings: `POST /api/v1/matching/orders/{order_id}`, offers, then booking response. | Missing endpoint; UI also calls it with only `(orderId, action)` in two places although helper signature requires `(orderId, driverId, action)`. It hardcodes `d-1`. |
| `findMatches(orderId)` | `GET /api/matching/find/{id}` | `POST /api/v1/matching/orders/{order_id}` to run; `GET` same path to retrieve | Method mismatch; current response expectation likely differs too (Backend wraps candidates in `MatchResponse`). |
| `estimatePricing(...)` | `POST /api/matching/pricing-estimate` | No pricing estimate route in current Backend | The pricing endpoint exists only in the duplicated frontend backend. Existing Backend matching returns `estimated_price_lkr` per candidate; a standalone estimate is absent. |
| `getLiveTracking(orderId)` | `GET /api/tracking/{id}` | No tracking router in existing Backend. It has trips and trip events, accessible through trip endpoints; there is no equivalent aggregate tracking payload with coordinates/polyline/driver. | Missing equivalent. UI expects a demo-specific order/driver/coordinates/polyline/milestones shape. |
| `extractOrderAI(text,language)` | `POST /api/ai/extract-order` | Not a Backend endpoint; agent text endpoint is separate | Wrong service, URL, payload and response schema; caller requests another, undefined function name. |
| `getAdminMetrics/Farmers/Drivers()` | `/api/admin/...` | No admin router in existing Backend. Driver listing exists at `/api/v1/drivers`; no metrics or farmer list endpoints. | Missing endpoints (admin role exists, admin data APIs do not). |

The shared request helper discards all HTTP/network errors and returns `null`, does not attach a bearer token, and sets JSON content type for all requests. It therefore masks 401/403/422 responses and is unsuitable for multipart uploads without adjustment.

## 4. Authentication and order/matching requirements

- Registration accepts phone-based identities, password (minimum 6 at schema level), display name, role `farmer|driver|admin`, preferred language `en|si|ta`, optional farmer district/organisation, and driver `licence_ref`. Registration returns an access token. Frontend register currently stores a fabricated user locally and redirects without calling `api.register`.
- Login accepts only phone and password (no role); returns `access_token`, token type, expiry, user ID, display name, role, language and phone. Frontend login accepts email-or-phone and role but never calls API; it fabricates user identity/localStorage. All protected Backend calls need `Authorization: Bearer <access_token>`.
- Order creation requires cargo type, positive quantity/unit/weight, pickup and dropoff each as a label plus valid numeric latitude/longitude, future ISO-8601 deadline, optional allowed handling flags (`perishable`, `covered`, `dry`, `fragile`, `refrigerated`), language. User identity is authenticated; backend route enforces farmer role. `OrderCreate.farmer_id` is required by the current schema despite the route deriving it from auth, so this is a contract inconsistency to resolve with Backend owners; do not send arbitrary user IDs from client.
- Matching is authenticated and ownership checked. Run is `POST /api/v1/matching/orders/{order_id}`; persisted candidates can be read by `GET`. Candidate records include eligibility, score, detour, capacity, vehicle, price and reasons. Matching needs existing driver trips and vehicles; the frontend's current jobs/action workflows do not map to this lifecycle.
- Vehicle CRUD exists under `/api/v1/vehicles`; driver vehicle registration is authenticated, and vehicle data/capacities are inputs to matching. Frontend vehicle profile currently presents plate/return route fields, which are not the current Vehicle schema/contract.

## 5. Map selection and coordinate handling

- `CreateOrder.jsx` uses plain pickup and destination text inputs; no map picker, geocoding, or coordinate state exists. Its order payload uses old flat location names.
- Existing Backend `Location` requires explicit `latitude` and `longitude` bounded to geographic ranges. AI Agent drafts support optional pickup/dropoff coordinates and labels but do not resolve place names.
- `LiveTracking.jsx` renders a Leaflet map, but map data is fabricated fallback data: fixed route, route polyline, driver marker and endpoints. It has no map click selection or live location source. Existing Backend trip events may support status history, but the current API does not expose the UI's aggregate tracking response or driver GPS coordinates/polyline. A genuine map selection/geocoding and tracking contract needs implementation/design before frontend connection.

## 6. Voice recording and audio upload

`CreateOrder.jsx` requests microphone access and starts a `MediaRecorder`, but does not register `dataavailable`, collect a Blob, stop microphone tracks, or upload a file. Stop is time-triggered after 3.5 seconds; it then waits 1.2 seconds and inserts a canned language-specific transcript before making a text extraction call. Permission failure is silently ignored and still yields simulated content. The AI Agent accepts multipart audio up to 25 MiB with file suffix validation and optional language hint; supported suffixes come from `voice_transcriber.py`. The frontend's recorder MIME/extension will need to be mapped to a supported suffix, and errors/permissions must be surfaced. Agent CORS middleware is not configured in the inspected `main.py`; direct browser calls from Vite will be cross-origin unless CORS is provided or the frontend proxies requests.

## 7. CORS

- Existing Backend has `CORSMiddleware`, allows configured origins plus `http://localhost:5173`, credentials, all methods and headers. For deployed frontend origins, configure the actual origin explicitly.
- AI Agent has no `CORSMiddleware` in `loadmate-ai-agent/app/main.py`; direct browser calls from a different origin are blocked unless a proxy/reverse-proxy supplies same-origin routing or CORS is added.
- Frontend hardcodes backend URL `http://localhost:8000/api`; it has no environment-based service base URL and no AI service base URL. Production origins/TLS are therefore not configured.

## 8. Mock data, fake success paths, and duplicated implementation

- `src/services/api.js`: every failure returns `null`; its comment explicitly enables fallback.
- `src/pages/LoginPage.jsx`, `RegisterPage.jsx`: fabricated local user/session success and redirect, no authentication request.
- `src/pages/farmer/CreateOrder.jsx`: preset sample order values; hardcoded pricing fallback; fake `ORD1284` success after failed/null response; canned transcript and extraction defaults.
- `src/pages/farmer/FarmerDashboard.jsx`, `MyOrders.jsx`, `LiveTracking.jsx`, `src/pages/admin/ManageOrders.jsx`, `src/pages/admin/AdminDashboard.jsx`, `src/pages/driver/AvailableJobs.jsx`, `DriverDashboard.jsx`, `MyTrips.jsx`, and profile/vehicle pages contain static demo records or local-only edits. LiveTracking uses fabricated driver coordinates and route geometry.
- Admin endpoints do not exist in the existing Backend; static admin metrics/lists currently conceal this.
- `loadmate-frontend/backend/` is a duplicate/demo application: separate models/database/config/seed data, FastAPI main, auth/order/driver/matching/tracking/AI/admin/Telegram routers, pricing, OSRM routing, and Gemini extraction. It exposes the `/api` legacy contract the frontend client appears designed around. Its AI voice route returns fixed sample transcripts rather than transcribing uploaded audio; its order route contains demo farmer fallback behavior. Do not treat this as the authoritative Backend/Agent or merge it over either existing service. The frontend package lock and node_modules are present in the checkout; no dependency installation was performed.

## 9. Exact frontend files likely needing modification

Required core integration files:

- `loadmate-frontend/src/services/api.js` — separate configurable Backend/Agent origins, `/api/v1` routes, auth token, correct payloads, error propagation, multipart support, and remove null-on-error behavior.
- `loadmate-frontend/src/pages/LoginPage.jsx`, `RegisterPage.jsx` — call auth APIs, use phone-based contracts, persist returned token/user, reflect server errors; registration fields must map to role-required fields.
- `loadmate-frontend/src/pages/farmer/CreateOrder.jsx` — AI draft schema mapping, actual audio upload, coordinate-capable pickup/dropoff, backend order schema mapping, price estimate behavior, and no fake success.
- `loadmate-frontend/src/pages/driver/AvailableJobs.jsx`, `DriverDashboard.jsx`, `MyTrips.jsx` — authenticated order/matching/offer/booking workflow and status vocabulary; remove `d-1`/nonexistent driver action contract.
- `loadmate-frontend/src/pages/farmer/FarmerDashboard.jsx`, `MyOrders.jsx`, `LiveTracking.jsx` — consume real order/match/trip data, align response fields, remove samples; tracking additionally needs a Backend API/data contract.
- `loadmate-frontend/src/pages/admin/AdminDashboard.jsx`, `ManageDrivers.jsx`, `ManageFarmers.jsx`, `ManageOrders.jsx` — replace demo calls/data only after Backend admin endpoint availability is agreed.
- `loadmate-frontend/src/pages/driver/VehicleProfile.jsx`, `DriverProfile.jsx`, `src/pages/farmer/FarmerProfile.jsx` — currently local-only profile persistence; map to existing driver/vehicle/user APIs where supported and remove unsupported fields or agree schema extension separately.
- `loadmate-frontend/vite.config.js` — dev proxy if selecting same-origin proxy routing; not needed if configured API origins are directly CORS-enabled.

Backend/Agent integration files requiring coordinated changes (not part of this phase): `loadmate-backend/app/schemas/order.py` (required `farmer_id` versus auth-derived ID), `loadmate-backend/app/main.py` or deployment proxy config (frontend origin), and `loadmate-ai-agent/app/main.py` or deployment proxy config (CORS). Backend may need new pricing estimate and tracking/admin APIs depending on accepted product scope. No model/migration change is recommended by this audit.

## 10. Missing features and integration blockers

1. No real auth/session/token flow in frontend; current API helper cannot send token.
2. All major frontend endpoint paths and several methods/payloads/response shapes target the duplicate demo backend rather than existing services.
3. Order form has no coordinates and cannot satisfy current order schema; order schema's required `farmer_id` conflicts with route auth-derived identity.
4. AI extraction function called by UI does not exist; text and audio service contracts are mismatched; audio is never uploaded.
5. Existing Backend has no matching pricing, tracking aggregate, or admin APIs used by UI.
6. Driver accept/reject workflow does not correspond to existing matching/offers/bookings lifecycle.
7. Null-on-failure and fabricated success/data hide integration failures and make valid empty responses indistinguishable from API errors.
8. AI service lacks CORS for browser access absent a proxy.
9. Demo status, location and response naming differ from backend enums/contracts. IDs in frontend placeholders such as `ORD1284` and `d-1` are not existing Backend identifiers.

## 11. Recommended implementation order

1. Agree deployment topology, service base URLs, same-origin proxy versus CORS, supported user journeys, and backend API gaps (pricing/tracking/admin). Resolve `farmer_id` contract with Backend owners.
2. Replace API client foundation: configurable origins, typed/normalized contracts (or documented JS adapters), bearer token, multipart support, and errors that remain visible.
3. Wire registration/login and authenticated route/session state; validate farmer and driver registration against required fields.
4. Implement AI text conversation/draft mapping; add true audio Blob recording/upload and supported language/MIME handling.
5. Add pickup/dropoff selection/geocoding that yields labels and coordinates; adapt AI text drafts to the same form state without inventing coordinates.
6. Map order creation/listing to authoritative schema; confirm future deadline/timezone and handling/language mappings.
7. Integrate matching, offers, bookings and driver trips in Backend lifecycle order; replace action/status shortcuts.
8. Integrate tracking after its endpoint contract and real GPS/event availability are established. Integrate admin views after role-appropriate API endpoints exist.
9. Remove demo fallbacks and local-only persistence for all flows included in release; then run the tests below.

## 12. Tests required for each integration

- **API client/auth:** unit tests for URL/method/body/headers, token persistence and attachment, JSON vs multipart, 401/403/422/network errors; integration tests for farmer/driver registration, phone login, `/auth/me`, logout/session expiry, and role authorization.
- **Orders:** contract tests for required/invalid/missing coordinates, quantity/weight, handling flags, future deadline, and language; authenticated create/list/detail/update tests and farmer ownership; frontend tests for response field mapping and that failures never show success.
- **AI text/completion:** request/response contract tests for partial and complete drafts, follow-up with existing draft, language handling, missing fields, validation errors and provider-unavailable responses; UI tests for draft-to-form mapping without fabricated defaults.
- **AI voice:** browser/component tests for permission denial, recording start/stop, Blob creation, actual multipart field names/file name/content type, language hint, size/unsupported audio failures, cleanup of tracks, and handling partial extraction.
- **Map/coordinates:** tests that selected/geocoded points preserve correct latitude/longitude order, bounds, labels and update behavior; order payload contract test. Test map/provider errors and prevent submission without required coordinates.
- **Matching/driver workflow:** Backend contract tests for POST then GET matches and ownership; UI tests for candidate ranking/empty results, offer response and booking transitions, available trip/job list, and valid state transitions (no invented status endpoints).
- **Tracking:** endpoint contract/integration tests for order/trip ownership, event chronology, real GPS point freshness, coordinate/polyline validity, and no demo fallback; map rendering test for empty and valid tracking.
- **CORS/deployment:** browser preflight and credentialed requests from configured dev/staging/production origins to both services (or proxy); verify HTTPS/base URL configuration.
- **Admin:** role-gated endpoint/API tests for whichever metrics/farmer/driver/order datasets the screens require; UI loading/error/empty-state tests.

## Conclusion

The frontend **can be integrated without rewriting the application**: its React page/component structure and Leaflet UI can remain. It requires substantial integration work in the API service, auth and order flows, voice recording, and data-driven screens, plus a few agreed Backend/Agent API and deployment changes. The current state is not plug-compatible, and `loadmate-frontend/backend/` should remain excluded from the authoritative application architecture.

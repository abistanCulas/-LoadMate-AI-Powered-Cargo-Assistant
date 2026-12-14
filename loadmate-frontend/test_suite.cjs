/**
 * LoadMate Comprehensive Integration & Verification Test Suite
 * Tests all backend APIs, algorithms, pricing, matching, and AI extraction.
 */

const { spawn } = require("child_process");

async function sleep(ms) {
  return new Promise((r) => setTimeout(r, ms));
}

async function runTests() {
  console.log("=================================================");
  console.log("🚀 STARTING LOADMATE FULL TEST SUITE");
  console.log("=================================================");

  const server = spawn("node", ["./server/index.cjs"]);
  let serverStarted = false;

  server.stdout.on("data", (d) => {
    if (d.toString().includes("LoadMate Live Backend running")) {
      serverStarted = true;
    }
  });

  server.stderr.on("data", (d) => {
    console.error("Server STDERR:", d.toString());
  });

  // Wait for server to boot
  for (let i = 0; i < 20; i++) {
    if (serverStarted) break;
    await sleep(200);
  }

  const BASE = "http://127.0.0.1:8000/api";
  let passed = 0;
  let failed = 0;

  async function test(name, fn) {
    try {
      await fn();
      console.log(`✅ PASS: ${name}`);
      passed++;
    } catch (err) {
      console.error(`❌ FAIL: ${name} ->`, err.message);
      failed++;
    }
  }

  try {
    // 1. Health
    await test("Backend Health Check", async () => {
      const res = await fetch("http://127.0.0.1:8000/api/health");
      const data = await res.json();
      if (data.status !== "online") throw new Error("Status not online");
    });

    // 2. Auth Login & Register
    await test("Auth Login & Token Generation", async () => {
      const res = await fetch(`${BASE}/auth/login`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email: "kumar@loadmate.lk", role: "farmer" }),
      });
      const data = await res.json();
      if (data.status !== "success" || !data.token) throw new Error("Login failed");
    });

    // 3. Smart Pricing Calculator
    await test("Smart Pricing Engine Calculation", async () => {
      const res = await fetch(`${BASE}/matching/pricing-estimate`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          pickup_location: "Welimada",
          destination_location: "Peliyagoda",
          weight_kg: 250,
          detour_km: 10,
        }),
      });
      const data = await res.json();
      if (!data.total_price_lkr || data.total_price_lkr < 5000)
        throw new Error("Invalid pricing result");
      console.log(`   [Pricing] Welimada -> Peliyagoda (250 kg): Rs. ${data.total_price_lkr.toLocaleString()}`);
    });

    // 4. Create Order
    let createdOrderId = null;
    await test("Farmer Cargo Order Creation", async () => {
      const res = await fetch(`${BASE}/orders`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          cargo_type: "Cabbage",
          quantity: 6,
          unit: "Bags",
          weight_kg: 180,
          pickup_location: "Welimada",
          destination_location: "Peliyagoda",
          deadline: "2026-11-20T18:00",
        }),
      });
      const data = await res.json();
      if (!data.order_code || data.status !== "Pending")
        throw new Error("Failed to create order");
      createdOrderId = data.id;
      console.log(`   [Order Created] Code: ${data.order_code}, Distance: ${data.distance_km} km`);
    });

    // 5. Vehicle Matching Algorithm & Scoring
    await test("Vehicle Matching & Detour Compatibility Algorithm", async () => {
      const res = await fetch(`${BASE}/matching/find/${createdOrderId}`);
      const matches = await res.json();
      if (!Array.isArray(matches) || matches.length === 0)
        throw new Error("No matches found");
      const best = matches[0];
      if (best.score < 50) throw new Error("Match score too low");
      console.log(`   [Top Driver Match] ${best.driver_name} (${best.vehicle_number}) - Score: ${best.score} pts, Detour: +${best.detour_km} km`);
    });

    // 6. Driver Action: Accept Load & Capacity Deduction
    await test("Driver Accept Load & Capacity Update", async () => {
      const res = await fetch(`${BASE}/drivers/action`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          order_id: createdOrderId,
          driver_id: "d-1",
          action: "accept",
        }),
      });
      const data = await res.json();
      if (data.status !== "success" || data.order.status !== "Accepted")
        throw new Error("Driver accept failed");
      console.log(`   [Driver Action] Order accepted. Remaining vehicle capacity: ${data.driver_remaining_capacity_kg} kg`);
    });

    // 7. Live Delivery Tracking Map & Milestones
    await test("Live GPS Tracking & Route Polyline Geometry", async () => {
      const res = await fetch(`${BASE}/tracking/${createdOrderId}`);
      const data = await res.json();
      if (!data.pickup_coords || !data.destination_coords || !data.route_polyline)
        throw new Error("Missing coordinates or polyline in tracking");
      if (data.route_polyline.length < 5)
        throw new Error("Polyline lacks resolution");
      console.log(`   [Tracking Map] Polyline points: ${data.route_polyline.length}, Milestones logged: ${data.events.length}`);
    });

    // 8. AI Multilingual Extraction (Tamil, Sinhala, English)
    await test("AI Multilingual Extraction (Tamil Order)", async () => {
      const res = await fetch(`${BASE}/ai/extract-order`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          text: "வெலிமடையிலிருந்து பேலியகொடவுக்கு 4 மூட்டை முட்டைக்கோஸ் (100 கிலோ) அனுப்ப வேண்டும்.",
          language: "Tamil",
        }),
      });
      const data = await res.json();
      if (data.cargo_type !== "Cabbage" || data.weight_kg !== 100)
        throw new Error("Tamil extraction incorrect");
      console.log(`   [AI Extracted] Cargo: ${data.cargo_type}, Weight: ${data.weight_kg} kg, Pickup: ${data.pickup_location}`);
    });

    await test("AI Multilingual Extraction (Sinhala Order)", async () => {
      const res = await fetch(`${BASE}/ai/extract-order`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          text: "වැලිමඩ සිට පෑලියගොඩට ගෝවා මිටි 4ක් (කිලෝ 100ක්) ප්‍රවාහනය කිරීමට අවශ්‍යයි.",
          language: "Sinhala",
        }),
      });
      const data = await res.json();
      if (data.cargo_type !== "Cabbage" || data.weight_kg !== 100)
        throw new Error("Sinhala extraction incorrect");
      console.log(`   [AI Extracted] Cargo: ${data.cargo_type}, Weight: ${data.weight_kg} kg`);
    });

    // 9. Admin Oversight Metrics
    await test("Admin System Metrics & Analytics", async () => {
      const res = await fetch(`${BASE}/admin/metrics`);
      const data = await res.json();
      if (!data.total_farmers || !data.total_drivers || !data.total_orders)
        throw new Error("Admin metrics missing data");
      console.log(`   [Admin Metrics] Farmers: ${data.total_farmers}, Drivers: ${data.total_drivers}, Deliveries: ${data.total_orders}`);
    });

    console.log("=================================================");
    console.log(`🏁 TEST RESULTS: ${passed} PASSED, ${failed} FAILED`);
    console.log("=================================================");
  } finally {
    server.kill();
  }

  process.exit(failed > 0 ? 1 : 0);
}

runTests();

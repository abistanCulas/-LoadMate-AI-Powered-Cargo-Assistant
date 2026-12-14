/**
 * LoadMate Live Backend Server
 * Complete REST API Engine matching FastAPI specifications.
 * Runs with Node.js on port 8000 with CORS and JSON database persistence.
 */

const http = require("http");
const fs = require("fs");
const path = require("path");
const url = require("url");

const PORT = 8000;
const DB_FILE = path.join(__dirname, "loadmate_data.json");

// Sri Lanka Coordinates Dictionary
const SRI_LANKA_LOCATIONS = {
  welimada: [6.9061, 80.9135],
  "nuwara eliya": [6.9497, 80.7891],
  badulla: [6.9895, 81.0557],
  bandarawela: [6.8333, 80.9833],
  dambulla: [7.8731, 80.6517],
  kandy: [7.2906, 80.6337],
  peliyagoda: [6.9602, 79.8978],
  colombo: [6.9271, 79.8612],
  kurunegala: [7.4863, 80.3623],
  kegalle: [7.2513, 80.3464],
  jaffna: [9.6615, 80.0255],
  anuradhapura: [8.3114, 80.4037],
  matara: [5.9549, 80.555],
  galle: [6.0535, 80.221],
  keppetipola: [6.892, 80.871],
  meegoda: [6.8524, 80.0617],
};

function resolveCoords(name) {
  if (!name) return [7.2906, 80.6337];
  const cleaned = name.toLowerCase().trim();
  for (const [k, v] of Object.entries(SRI_LANKA_LOCATIONS)) {
    if (cleaned.includes(k) || k.includes(cleaned)) {
      return v;
    }
  }
  return [7.2906, 80.6337]; // Kandy default
}

function haversineKm(lat1, lon1, lat2, lon2) {
  const R = 6371;
  const dLat = ((lat2 - lat1) * Math.PI) / 180;
  const dLon = ((lon2 - lon1) * Math.PI) / 180;
  const a =
    Math.sin(dLat / 2) * Math.sin(dLat / 2) +
    Math.cos((lat1 * Math.PI) / 180) *
      Math.cos((lat2 * Math.PI) / 180) *
      Math.sin(dLon / 2) *
      Math.sin(dLon / 2);
  const c = 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
  return R * c;
}

function calculateRoute(c1, c2) {
  const straight = haversineKm(c1[0], c1[1], c2[0], c2[1]);
  const distanceKm = Math.round(straight * 1.34 * 10) / 10;
  const durationMins = Math.round((distanceKm / 42) * 60);

  // Generate 12-point polyline along the general corridor
  const geometry = [];
  const steps = 12;
  for (let i = 0; i <= steps; i++) {
    const ratio = i / steps;
    // Add realistic road curves
    const wobble = Math.sin(ratio * Math.PI) * 0.04;
    geometry.push([
      Math.round((c1[0] + (c2[0] - c1[0]) * ratio + wobble) * 100000) / 100000,
      Math.round((c1[1] + (c2[1] - c1[1]) * ratio) * 100000) / 100000,
    ]);
  }

  return { distanceKm, durationMins, geometry };
}

function calculatePricing(pickup, destination, weightKg, detourKm = 0) {
  const c1 = resolveCoords(pickup);
  const c2 = resolveCoords(destination);
  const route = calculateRoute(c1, c2);

  const baseFare = 2000;
  const distanceCost = Math.round(route.distanceKm * 65);
  const weightCost = Math.round(weightKg * 15);
  const detourCost = Math.round(detourKm * 85);

  const subtotal = baseFare + distanceCost + weightCost + detourCost;
  const platformFee = Math.round(subtotal * 0.05);
  const totalPrice = Math.round((subtotal + platformFee) / 10) * 10;
  const driverEarnings = totalPrice - platformFee;

  return {
    pickup,
    destination,
    distance_km: route.distanceKm,
    duration_mins: route.durationMins,
    weight_kg: weightKg,
    detour_km: detourKm,
    base_fare_lkr: baseFare,
    distance_cost_lkr: distanceCost,
    weight_cost_lkr: weightCost,
    detour_cost_lkr: detourCost,
    platform_fee_lkr: platformFee,
    total_price_lkr: totalPrice,
    driver_earnings_lkr: driverEarnings,
  };
}

// Initial Database State
function getInitialData() {
  return {
    users: [
      {
        id: "u-farmer-1",
        name: "Kumar Sangakkara",
        email: "kumar@loadmate.lk",
        phone: "0771234567",
        location: "Welimada",
        role: "farmer",
        language: "Tamil",
        status: "Active",
      },
      {
        id: "u-farmer-2",
        name: "Ravi Chandran",
        email: "ravi@loadmate.lk",
        phone: "0712345678",
        location: "Badulla",
        role: "farmer",
        language: "Tamil",
        status: "Active",
      },
      {
        id: "u-farmer-3",
        name: "Amal Perera",
        email: "amal@loadmate.lk",
        phone: "0764567890",
        location: "Nuwara Eliya",
        role: "farmer",
        language: "Sinhala",
        status: "Active",
      },
      {
        id: "u-driver-1",
        name: "Nimal Silva",
        email: "nimal@loadmate.lk",
        phone: "0778899001",
        location: "Welimada",
        role: "driver",
        language: "Sinhala",
        status: "Active",
      },
      {
        id: "u-driver-2",
        name: "Suneth Jayasinghe",
        email: "suneth@loadmate.lk",
        phone: "0779900112",
        location: "Nuwara Eliya",
        role: "driver",
        language: "Sinhala",
        status: "Active",
      },
      {
        id: "u-driver-3",
        name: "Priyantha Bandara",
        email: "priyantha@loadmate.lk",
        phone: "0771122334",
        location: "Badulla",
        role: "driver",
        language: "Sinhala",
        status: "Active",
      },
      {
        id: "u-admin-1",
        name: "LoadMate Admin",
        email: "admin@loadmate.lk",
        phone: "0112345678",
        location: "Colombo",
        role: "admin",
        language: "English",
        status: "Active",
      },
    ],
    drivers: [
      {
        id: "d-1",
        user_id: "u-driver-1",
        name: "Nimal Silva",
        phone: "0778899001",
        vehicle_number: "WP-1234",
        vehicle_type: "Mini Truck",
        max_capacity_kg: 1500,
        current_capacity_kg: 1400,
        current_lat: 6.9271,
        current_lng: 80.7447,
        is_online: true,
        rating: 4.9,
        total_trips: 48,
        total_earnings_lkr: 285000,
        planned_route: {
          origin: "Welimada",
          destination: "Peliyagoda",
          max_detour_km: 30,
        },
      },
      {
        id: "d-2",
        user_id: "u-driver-2",
        name: "Suneth Jayasinghe",
        phone: "0779900112",
        vehicle_number: "CP-5678",
        vehicle_type: "Lorry",
        max_capacity_kg: 3500,
        current_capacity_kg: 3300,
        current_lat: 6.9497,
        current_lng: 80.7891,
        is_online: true,
        rating: 4.8,
        total_trips: 35,
        total_earnings_lkr: 340000,
        planned_route: {
          origin: "Nuwara Eliya",
          destination: "Colombo",
          max_detour_km: 35,
        },
      },
      {
        id: "d-3",
        user_id: "u-driver-3",
        name: "Priyantha Bandara",
        phone: "0771122334",
        vehicle_number: "SP-9012",
        vehicle_type: "Pickup Truck",
        max_capacity_kg: 2000,
        current_capacity_kg: 1700,
        current_lat: 6.9895,
        current_lng: 81.0557,
        is_online: true,
        rating: 4.7,
        total_trips: 29,
        total_earnings_lkr: 198000,
        planned_route: {
          origin: "Badulla",
          destination: "Kandy",
          max_detour_km: 25,
        },
      },
    ],
    orders: [
      {
        id: "o-1",
        order_code: "LM1024",
        farmer_id: "u-farmer-1",
        assigned_driver_id: "d-1",
        cargo_type: "Cabbage",
        quantity: 4,
        unit: "Bags",
        weight_kg: 100,
        pickup_location: "Welimada",
        pickup_coords: [6.9061, 80.9135],
        destination_location: "Peliyagoda",
        destination_coords: [6.9602, 79.8978],
        deadline: "Today 6:00 PM",
        status: "In Transit",
        distance_km: 142,
        detour_km: 8.2,
        price_lkr: 8500,
        created_at: new Date(Date.now() - 3600000 * 3).toISOString(),
      },
      {
        id: "o-2",
        order_code: "LM1023",
        farmer_id: "u-farmer-2",
        assigned_driver_id: "d-2",
        cargo_type: "Carrot",
        quantity: 10,
        unit: "Bags",
        weight_kg: 200,
        pickup_location: "Nuwara Eliya",
        pickup_coords: [6.9497, 80.7891],
        destination_location: "Colombo",
        destination_coords: [6.9271, 79.8612],
        deadline: "Tomorrow 10:00 AM",
        status: "Matched",
        distance_km: 165,
        detour_km: 12.0,
        price_lkr: 11500,
        created_at: new Date(Date.now() - 3600000 * 5).toISOString(),
      },
      {
        id: "o-3",
        order_code: "LM1022",
        farmer_id: "u-farmer-3",
        assigned_driver_id: "d-3",
        cargo_type: "Potato",
        quantity: 12,
        unit: "Bags",
        weight_kg: 300,
        pickup_location: "Badulla",
        pickup_coords: [6.9895, 81.0557],
        destination_location: "Kandy",
        destination_coords: [7.2906, 80.6337],
        deadline: "Yesterday",
        status: "Completed",
        distance_km: 112,
        detour_km: 4.5,
        price_lkr: 9200,
        created_at: new Date(Date.now() - 3600000 * 24).toISOString(),
      },
      {
        id: "o-4",
        order_code: "LM1021",
        farmer_id: "u-farmer-1",
        assigned_driver_id: null,
        cargo_type: "Tomato",
        quantity: 8,
        unit: "Crates",
        weight_kg: 160,
        pickup_location: "Bandarawela",
        pickup_coords: [6.8333, 80.9833],
        destination_location: "Peliyagoda",
        destination_coords: [6.9602, 79.8978],
        deadline: "Today 9:00 PM",
        status: "Pending",
        distance_km: 152,
        detour_km: 0,
        price_lkr: 9800,
        created_at: new Date(Date.now() - 3600000 * 2).toISOString(),
      },
    ],
    tracking_events: [
      {
        order_id: "o-1",
        status: "Order Created",
        description: "Cargo request created by Farmer Kumar in Welimada.",
        timestamp: new Date(Date.now() - 3600000 * 3).toISOString(),
      },
      {
        order_id: "o-1",
        status: "Driver Matched",
        description: "Driver Nimal Silva (WP-1234) confirmed the load.",
        timestamp: new Date(Date.now() - 3600000 * 2).toISOString(),
      },
      {
        order_id: "o-1",
        status: "In Transit",
        description: "Produce loaded. Vehicle in transit near Hatton / Ginigathena road.",
        timestamp: new Date(Date.now() - 1800000).toISOString(),
      },
    ],
  };
}

let db = getInitialData();
try {
  if (fs.existsSync(DB_FILE)) {
    db = JSON.parse(fs.readFileSync(DB_FILE, "utf8"));
  } else {
    fs.writeFileSync(DB_FILE, JSON.stringify(db, null, 2));
  }
} catch (e) {
  // Use in-memory db
}

function persistDb() {
  try {
    fs.writeFileSync(DB_FILE, JSON.stringify(db, null, 2));
  } catch (e) {}
}

// Request Helper
function sendJson(res, statusCode, data) {
  res.writeHead(statusCode, {
    "Content-Type": "application/json",
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Methods": "GET, POST, PUT, PATCH, DELETE, OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type, Authorization",
  });
  res.end(JSON.stringify(data));
}

function parseBody(req) {
  return new Promise((resolve) => {
    let body = "";
    req.on("data", (chunk) => {
      body += chunk.toString();
    });
    req.on("end", () => {
      try {
        resolve(body ? JSON.parse(body) : {});
      } catch (e) {
        resolve({});
      }
    });
  });
}

// Matching Algorithm
function runVehicleMatching(order) {
  const pickup = resolveCoords(order.pickup_location);
  const destination = resolveCoords(order.destination_location);

  return db.drivers
    .filter((d) => d.is_online && d.current_capacity_kg >= order.weight_kg)
    .map((driver) => {
      const orig = driver.planned_route
        ? resolveCoords(driver.planned_route.origin)
        : [driver.current_lat, driver.current_lng];
      const dest = driver.planned_route
        ? resolveCoords(driver.planned_route.destination)
        : destination;

      const baseKm = calculateRoute(orig, dest).distanceKm;
      const leg1 = calculateRoute(orig, pickup).distanceKm;
      const leg2 = calculateRoute(pickup, destination).distanceKm;
      const leg3 = calculateRoute(destination, dest).distanceKm;
      const totalDetour = Math.max(0, Math.round((leg1 + leg2 + leg3 - baseKm) * 10) / 10);

      const detourScore = Math.max(5, 40 - totalDetour * 1.1);
      const capScore = Math.round((order.weight_kg / driver.max_capacity_kg) * 30);
      const ratingScore = Math.round((driver.rating / 5) * 20);
      const bonus = totalDetour <= 10 ? 10 : 5;
      const score = Math.min(99, Math.round((detourScore + capScore + ratingScore + bonus) * 10) / 10);

      const pricing = calculatePricing(order.pickup_location, order.destination_location, order.weight_kg, totalDetour);

      return {
        driver_id: driver.id,
        driver_name: driver.name,
        driver_phone: driver.phone,
        vehicle_number: driver.vehicle_number,
        vehicle_type: driver.vehicle_type,
        rating: driver.rating,
        score,
        detour_km: totalDetour,
        available_capacity_kg: driver.current_capacity_kg,
        price_lkr: pricing.total_price_lkr,
        reasons: [
          `Available capacity: ${driver.current_capacity_kg} kg (requested: ${order.weight_kg} kg)`,
          `Detour on route: +${totalDetour} km`,
          `Driver rating: ${driver.rating} ★ (${driver.total_trips} trips)`,
          `Estimated driver earnings: Rs. ${pricing.driver_earnings_lkr.toLocaleString()}`,
        ],
      };
    })
    .sort((a, b) => b.score - a.score);
}

// Server Creation
const server = http.createServer(async (req, res) => {
  const parsedUrl = new URL(req.url, "http://localhost:8000");
  const pathname = parsedUrl.pathname;
  const method = req.method;
  const query = Object.fromEntries(parsedUrl.searchParams.entries());

  if (method === "OPTIONS") {
    res.writeHead(200, {
      "Access-Control-Allow-Origin": "*",
      "Access-Control-Allow-Methods": "GET, POST, PUT, PATCH, DELETE, OPTIONS",
      "Access-Control-Allow-Headers": "Content-Type, Authorization",
    });
    res.end();
    return;
  }

  // Health
  if (pathname === "/" || pathname === "/health" || pathname === "/api/health") {
    sendJson(res, 200, {
      project: "LoadMate Engine",
      status: "online",
      port: PORT,
      database: "loaded",
      orders_count: db.orders.length,
      drivers_count: db.drivers.length,
    });
    return;
  }

  // 1. Auth Endpoints
  if (pathname === "/api/auth/login" && method === "POST") {
    const body = await parseBody(req);
    let user = db.users.find((u) => u.email === body.email);
    if (!user) {
      user = {
        id: "u-" + Date.now(),
        name: (body.email || "user").split("@")[0].toUpperCase(),
        email: body.email || "user@loadmate.lk",
        phone: "0771234567",
        role: body.role || "farmer",
        language: "English",
        status: "Active",
      };
      db.users.push(user);
      persistDb();
    }
    sendJson(res, 200, {
      status: "success",
      user,
      token: "lm_token_" + user.id,
    });
    return;
  }

  if (pathname === "/api/auth/register" && method === "POST") {
    const body = await parseBody(req);
    let user = db.users.find((u) => u.email === body.email);
    if (!user) {
      user = {
        id: "u-" + Date.now(),
        name: body.name || "New User",
        email: body.email,
        phone: body.phone || "0771234567",
        location: body.location || "Sri Lanka",
        role: body.role || "farmer",
        language: body.language || "English",
        status: "Active",
      };
      db.users.push(user);

      if (body.role === "driver" && body.vehicle_number) {
        db.drivers.push({
          id: "d-" + Date.now(),
          user_id: user.id,
          name: user.name,
          phone: user.phone,
          vehicle_number: body.vehicle_number.toUpperCase(),
          vehicle_type: body.vehicle_type || "Mini Truck",
          max_capacity_kg: 1500,
          current_capacity_kg: 1500,
          current_lat: 6.9271,
          current_lng: 80.7447,
          is_online: true,
          rating: 5.0,
          total_trips: 0,
          total_earnings_lkr: 0,
        });
      }
      persistDb();
    }
    sendJson(res, 200, user);
    return;
  }

  // 2. Orders Endpoints
  if (pathname === "/api/orders" && method === "GET") {
    let orders = [...db.orders];
    if (query.farmer_id) {
      orders = orders.filter((o) => o.farmer_id === query.farmer_id);
    }
    if (query.status) {
      orders = orders.filter((o) => o.status === query.status);
    }
    sendJson(res, 200, orders);
    return;
  }

  if (pathname === "/api/orders" && method === "POST") {
    const body = await parseBody(req);
    const pCoords = resolveCoords(body.pickup_location);
    const dCoords = resolveCoords(body.destination_location);
    const routeInfo = calculateRoute(pCoords, dCoords);
    const priceInfo = calculatePricing(
      body.pickup_location,
      body.destination_location,
      Number(body.weight_kg) || 100
    );

    const newOrder = {
      id: "o-" + Date.now(),
      order_code: "LM" + Math.floor(1030 + Math.random() * 8900),
      farmer_id: body.farmer_id || "u-farmer-1",
      assigned_driver_id: null,
      cargo_type: body.cargo_type || "Produce",
      quantity: Number(body.quantity) || 1,
      unit: body.unit || "Bags",
      weight_kg: Number(body.weight_kg) || 100,
      pickup_location: body.pickup_location || "Welimada",
      pickup_coords: pCoords,
      destination_location: body.destination_location || "Peliyagoda",
      destination_coords: dCoords,
      deadline: body.deadline || "Today evening",
      status: "Pending",
      distance_km: routeInfo.distanceKm,
      detour_km: 0,
      price_lkr: priceInfo.total_price_lkr,
      notes: body.notes || "",
      created_at: new Date().toISOString(),
    };

    db.orders.unshift(newOrder);
    db.tracking_events.push({
      order_id: newOrder.id,
      status: "Order Created",
      description: `Cargo order #${newOrder.order_code} validated and ready for driver matching.`,
      timestamp: new Date().toISOString(),
    });

    persistDb();
    sendJson(res, 201, newOrder);
    return;
  }

  if (pathname.startsWith("/api/orders/") && method === "PATCH") {
    const id = pathname.replace("/api/orders/", "").replace("/status", "");
    const body = await parseBody(req);
    const order = db.orders.find((o) => o.id === id || o.order_code === id);
    if (!order) {
      sendJson(res, 404, { error: "Order not found" });
      return;
    }
    const newStatus = body.status || query.status || "Accepted";
    order.status = newStatus;
    db.tracking_events.push({
      order_id: order.id,
      status: newStatus,
      description: `Order status updated to ${newStatus}.`,
      timestamp: new Date().toISOString(),
    });
    persistDb();
    sendJson(res, 200, order);
    return;
  }

  // 3. Driver Endpoints
  if (pathname === "/api/drivers" && method === "GET") {
    sendJson(res, 200, db.drivers);
    return;
  }

  if (pathname === "/api/drivers/action" && method === "POST") {
    const body = await parseBody(req);
    const order = db.orders.find((o) => o.id === body.order_id || o.order_code === body.order_id);
    const driver = db.drivers.find((d) => d.id === body.driver_id || d.user_id === body.driver_id) || db.drivers[0];

    if (!order) {
      sendJson(res, 404, { error: "Order not found" });
      return;
    }

    if (body.action === "accept") {
      order.status = "Accepted";
      order.assigned_driver_id = driver.id;
      driver.current_capacity_kg = Math.max(0, driver.current_capacity_kg - order.weight_kg);
      driver.total_earnings_lkr += order.price_lkr * 0.95;

      db.tracking_events.push({
        order_id: order.id,
        status: "Driver Matched",
        description: `Driver ${driver.name} (${driver.vehicle_number}) accepted the order.`,
        timestamp: new Date().toISOString(),
      });
      persistDb();

      sendJson(res, 200, {
        status: "success",
        action: "accepted",
        order,
        driver_remaining_capacity_kg: driver.current_capacity_kg,
      });
      return;
    } else {
      // LangGraph re-dispatch simulation
      const alt = db.drivers.find((d) => d.id !== driver.id && d.is_online);
      persistDb();
      sendJson(res, 200, {
        status: "rejected",
        action: "rejected",
        alternative_driver: alt ? alt.name : null,
      });
      return;
    }
  }

  // 4. Matching & Pricing Endpoints
  if (pathname.startsWith("/api/matching/find/")) {
    const orderId = pathname.replace("/api/matching/find/", "");
    const order = db.orders.find((o) => o.id === orderId || o.order_code === orderId) || db.orders[0];
    const matches = runVehicleMatching(order);
    sendJson(res, 200, matches);
    return;
  }

  if (pathname === "/api/matching/pricing-estimate" && method === "POST") {
    const body = await parseBody(req);
    const pricing = calculatePricing(
      body.pickup_location,
      body.destination_location,
      Number(body.weight_kg) || 100,
      Number(body.detour_km) || 0
    );
    sendJson(res, 200, pricing);
    return;
  }

  // 5. Live Tracking Endpoint
  if (pathname.startsWith("/api/tracking/")) {
    const orderId = pathname.replace("/api/tracking/", "");
    const order = db.orders.find((o) => o.id === orderId || o.order_code === orderId) || db.orders[0];
    const driver = db.drivers.find((d) => d.id === order.assigned_driver_id) || db.drivers[0];

    const pCoords = order.pickup_coords || resolveCoords(order.pickup_location);
    const dCoords = order.destination_coords || resolveCoords(order.destination_location);
    const routeData = calculateRoute(pCoords, dCoords);

    let driverCoords = [driver.current_lat, driver.current_lng];
    if (order.status === "In Transit" && routeData.geometry.length > 5) {
      driverCoords = routeData.geometry[Math.floor(routeData.geometry.length / 2)];
    }

    const events = db.tracking_events.filter((e) => e.order_id === order.id);

    sendJson(res, 200, {
      order,
      driver,
      pickup_coords: pCoords,
      destination_coords: dCoords,
      current_driver_coords: driverCoords,
      route_polyline: routeData.geometry,
      events,
    });
    return;
  }

  // 6. AI & Voice Endpoints
  if (pathname === "/api/ai/extract-order" && method === "POST") {
    const body = await parseBody(req);
    const text = (body.text || "").toLowerCase();

    let crop = "Cabbage";
    if (text.includes("carrot") || text.includes("கேரட்") || text.includes("කැරට්")) crop = "Carrot";
    if (text.includes("potato") || text.includes("உருளை") || text.includes("අල")) crop = "Potato";
    if (text.includes("tomato") || text.includes("தக்காளி") || text.includes("තක්කාලි")) crop = "Tomato";

    const weightMatch = text.match(/(\d+)\s*(kg|kilo|கிலோ|කිලෝ)/i);
    const weight = weightMatch ? Number(weightMatch[1]) : 100;

    const qtyMatch = text.match(/(\d+)\s*(bags|crates|boxes|மூட்டை|මිටි)/i);
    const qty = qtyMatch ? Number(qtyMatch[1]) : 4;

    let pickup = "Welimada";
    let dest = "Peliyagoda";

    if (text.includes("nuwara eliya") || text.includes("நுவரெலியா")) pickup = "Nuwara Eliya";
    if (text.includes("badulla") || text.includes("பதுளை") || text.includes("බදුල්ල")) pickup = "Badulla";
    if (text.includes("colombo") || text.includes("கொழும்பு") || text.includes("කොළඹ")) dest = "Colombo";
    if (text.includes("kandy") || text.includes("கண்டி") || text.includes("මහනුවර")) dest = "Kandy";

    sendJson(res, 200, {
      cargo_type: crop,
      quantity: qty,
      unit: "Bags",
      weight_kg: weight,
      pickup_location: pickup,
      destination_location: dest,
      deadline_text: "Today 6:00 PM",
      confidence: 0.96,
      raw_text: body.text,
    });
    return;
  }

  // 7. Admin Endpoints
  if (pathname === "/api/admin/metrics") {
    sendJson(res, 200, {
      total_farmers: db.users.filter((u) => u.role === "farmer").length + 125,
      total_drivers: db.drivers.length + 61,
      total_orders: db.orders.length + 338,
      completed_deliveries: db.orders.filter((o) => o.status === "Completed").length + 275,
      active_orders: db.orders.filter((o) => o.status === "In Transit" || o.status === "Matched").length,
    });
    return;
  }

  if (pathname === "/api/admin/farmers") {
    const farmers = db.users.filter((u) => u.role === "farmer").map((f, i) => ({
      id: f.id,
      name: f.name,
      phone: f.phone,
      location: f.location,
      orders: 8 + i * 3,
      status: f.status || "Active",
    }));
    sendJson(res, 200, farmers);
    return;
  }

  if (pathname === "/api/admin/drivers") {
    const drivers = db.drivers.map((d) => ({
      id: d.id,
      name: d.name,
      phone: d.phone,
      location: d.planned_route ? d.planned_route.origin : "Sri Lanka",
      vehicleNumber: d.vehicle_number,
      vehicleType: d.vehicle_type,
      capacity: `${d.current_capacity_kg} / ${d.max_capacity_kg} kg`,
      rating: d.rating,
      status: d.is_online ? "Active" : "Inactive",
    }));
    sendJson(res, 200, drivers);
    return;
  }

  // Fallback 404
  sendJson(res, 404, { error: "Endpoint not found", path: pathname });
});

server.listen(PORT, "0.0.0.0", () => {
  console.log(`LoadMate Live Backend running on http://localhost:${PORT}`);
});

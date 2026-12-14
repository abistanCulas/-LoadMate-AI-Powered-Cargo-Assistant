/**
 * LoadMate Frontend API Client Service
 * Frontend API clients. Backend and AI Agent are separate services.
 */

const API_BASE = "http://localhost:8000/api";
export const AI_AGENT_BASE_URL = (
  import.meta.env?.VITE_AI_AGENT_BASE_URL || "http://127.0.0.1:8001"
).replace(/\/$/, "");

export function buildOrderCompletionPayload(message, language, existingOrderDraft) {
  const payload = { message, language };
  if (existingOrderDraft) payload.existing_order_draft = existingOrderDraft;
  return payload;
}

export function mergeOrderDraft(existingOrderDraft, updatedOrderDraft) {
  if (!updatedOrderDraft) return existingOrderDraft;
  const nonNullUpdates = Object.fromEntries(
    Object.entries(updatedOrderDraft).filter(([, value]) => value !== null && value !== undefined),
  );
  return { ...(existingOrderDraft || {}), ...nonNullUpdates };
}

export function orderDraftToCargoRequest(draft) {
  if (!draft) return null;
  const quantity = draft.quantity == null
    ? null
    : `${draft.quantity}${draft.unit ? ` ${draft.unit}` : ""}`;
  return {
    pickup_location: draft.pickup_label ?? null,
    dropoff_location: draft.dropoff_label ?? null,
    cargo_description: draft.cargo_type ?? null,
    estimated_weight_kg: draft.weight_kg ?? null,
    quantity,
    pickup_time: draft.deadline ?? null,
    special_instructions: draft.handling?.length ? draft.handling.join(", ") : null,
    detected_language: draft.language || "en",
  };
}

export function mergeVoiceCargoRequest(existingOrderDraft, cargoRequest) {
  if (!cargoRequest) return existingOrderDraft;
  const changes = {};
  if (cargoRequest.cargo_description) changes.cargo_type = cargoRequest.cargo_description;
  if (cargoRequest.pickup_location) changes.pickup_label = cargoRequest.pickup_location;
  if (cargoRequest.dropoff_location) changes.dropoff_label = cargoRequest.dropoff_location;
  if (cargoRequest.estimated_weight_kg != null) changes.weight_kg = cargoRequest.estimated_weight_kg;
  if (cargoRequest.quantity) {
    const quantityParts = String(cargoRequest.quantity).match(/^\s*(\d+(?:\.\d+)?)\s*(.*?)\s*$/);
    if (quantityParts) {
      changes.quantity = Number(quantityParts[1]);
      if (quantityParts[2]) changes.unit = quantityParts[2];
    }
  }
  if (["en", "si", "ta"].includes(cargoRequest.detected_language)) {
    changes.language = cargoRequest.detected_language;
  }
  return mergeOrderDraft(existingOrderDraft, changes);
}

export function buildVoiceRequestFormData(audioBlob, filename, languageHint, existingOrderDraft, FormDataClass = FormData) {
  const formData = new FormDataClass();
  formData.append("audio", audioBlob, filename);
  if (languageHint) formData.append("language_hint", languageHint);
  const cargoRequest = orderDraftToCargoRequest(existingOrderDraft);
  if (cargoRequest) formData.append("existing_request", JSON.stringify(cargoRequest));
  return formData;
}

export async function requestOrderCompletion(
  message,
  language = "en",
  existingOrderDraft = null,
  fetchImpl = fetch,
) {
  const response = await fetchImpl(`${AI_AGENT_BASE_URL}/api/v1/ai/order-completion`, {
    method: "POST",
    headers: { "Content-Type": "application/json", Accept: "application/json" },
    body: JSON.stringify(buildOrderCompletionPayload(message, language, existingOrderDraft)),
  });

  let data;
  try {
    data = await response.json();
  } catch {
    throw new Error(`AI Agent returned an invalid response (HTTP ${response.status}).`);
  }
  if (!response.ok) {
    const detail = data?.detail || data?.error || data?.message;
    throw new Error(typeof detail === "string" ? detail : `AI Agent request failed (HTTP ${response.status}).`);
  }
  if (data?.error) throw new Error(data.error);
  return data;
}

export function uploadVoiceRequest(
  audioBlob,
  filename,
  languageHint = "en",
  existingOrderDraft = null,
  onUploadComplete = () => {},
  XMLHttpRequestClass = XMLHttpRequest,
) {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequestClass();
    xhr.open("POST", `${AI_AGENT_BASE_URL}/api/v1/ai/voice-request`);
    xhr.setRequestHeader("Accept", "application/json");
    xhr.upload.addEventListener("load", onUploadComplete, { once: true });
    xhr.onload = () => {
      let response;
      try {
        response = JSON.parse(xhr.responseText || "{}");
      } catch {
        reject(new Error(`AI Agent returned an invalid response (HTTP ${xhr.status}).`));
        return;
      }
      if (xhr.status < 200 || xhr.status >= 300 || response.error) {
        reject(new Error(response.error || response.detail || `AI Agent voice request failed (HTTP ${xhr.status}).`));
        return;
      }
      if (typeof response.transcription !== "string" || !response.transcription.trim()) {
        reject(new Error("AI Agent response did not include a transcription. Confirm the Agent API is up to date."));
        return;
      }
      resolve(response);
    };
    xhr.onerror = () => reject(new Error("Network error while uploading audio to the AI Agent."));
    xhr.onabort = () => reject(new Error("Audio upload was cancelled."));
    xhr.send(buildVoiceRequestFormData(audioBlob, filename, languageHint, existingOrderDraft));
  });
}

async function request(endpoint, options = {}) {
  const url = `${API_BASE}${endpoint}`;
  try {
    const res = await fetch(url, {
      headers: {
        "Content-Type": "application/json",
        ...options.headers,
      },
      ...options,
    });
    if (!res.ok) {
      throw new Error(`HTTP ${res.status}`);
    }
    return await res.json();
  } catch {
    // Return null on network error to allow seamless local fallback
    return null;
  }
}

export const api = {
  // Health
  async getHealth() {
    return await request("/health");
  },

  // Auth
  async login(email, password, role = "farmer") {
    const res = await request("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password, role }),
    });
    return res;
  },

  async register(userData) {
    const res = await request("/auth/register", {
      method: "POST",
      body: JSON.stringify(userData),
    });
    return res;
  },

  // Orders
  async getOrders(farmerId = null, status = null) {
    let query = "";
    const params = new URLSearchParams();
    if (farmerId) params.append("farmer_id", farmerId);
    if (status) params.append("status", status);
    if (params.toString()) query = `?${params.toString()}`;

    const res = await request(`/orders${query}`);
    return res;
  },

  async createOrder(orderData) {
    const res = await request("/orders", {
      method: "POST",
      body: JSON.stringify(orderData),
    });
    return res;
  },

  async updateOrderStatus(orderId, status) {
    const res = await request(`/orders/${orderId}/status`, {
      method: "PATCH",
      body: JSON.stringify({ status }),
    });
    return res;
  },

  // Drivers
  async getDrivers() {
    return await request("/drivers");
  },

  async driverAction(orderId, driverId, action, reason = "") {
    return await request("/drivers/action", {
      method: "POST",
      body: JSON.stringify({
        order_id: orderId,
        driver_id: driverId,
        action,
        reason,
      }),
    });
  },

  // Matching & Pricing
  async findMatches(orderId) {
    return await request(`/matching/find/${orderId}`);
  },

  async estimatePricing(pickup, destination, weightKg, detourKm = 0) {
    return await request("/matching/pricing-estimate", {
      method: "POST",
      body: JSON.stringify({
        pickup_location: pickup,
        destination_location: destination,
        weight_kg: weightKg,
        detour_km: detourKm,
      }),
    });
  },

  // Live Tracking
  async getLiveTracking(orderId) {
    return await request(`/tracking/${orderId}`);
  },

  // Conversational AI Agent endpoint (language codes: en, si, ta).
  async completeOrderConversation(message, language = "en", existingOrderDraft = null) {
    return requestOrderCompletion(message, language, existingOrderDraft);
  },

  async uploadVoiceRequest(audioBlob, filename, language = "en", existingOrderDraft = null, onUploadComplete) {
    return uploadVoiceRequest(audioBlob, filename, language, existingOrderDraft, onUploadComplete);
  },

  // Admin Oversight
  async getAdminMetrics() {
    return await request("/admin/metrics");
  },

  async getAdminFarmers() {
    return await request("/admin/farmers");
  },

  async getAdminDrivers() {
    return await request("/admin/drivers");
  },
};

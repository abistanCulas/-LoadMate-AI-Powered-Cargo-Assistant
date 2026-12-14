import test from "node:test";
import assert from "node:assert/strict";
import {
  buildOrderCompletionPayload,
  buildVoiceRequestFormData,
  mergeOrderDraft,
  mergeVoiceCargoRequest,
  requestOrderCompletion,
  uploadVoiceRequest,
} from "./api.js";

test("first turn sends message and selected language without an existing draft", () => {
  assert.deepEqual(buildOrderCompletionPayload("Need a truck", "en", null), {
    message: "Need a truck",
    language: "en",
  });
});

test("follow-up payload preserves every existing draft field including coordinates", () => {
  const draft = {
    cargo_type: "vegetables",
    pickup_label: "Dambulla",
    pickup_latitude: 7.86,
    pickup_longitude: 80.65,
    dropoff_label: "Colombo",
    dropoff_latitude: 6.93,
    dropoff_longitude: 79.85,
    handling: ["perishable"],
    language: "en",
  };
  const payload = buildOrderCompletionPayload("Deliver tomorrow", "en", draft);
  assert.equal(payload.existing_order_draft, draft);
  assert.deepEqual(payload.existing_order_draft, draft);
});

test("draft updates retain previously confirmed coordinate fields omitted by a later response", () => {
  const original = { pickup_latitude: 7.86, pickup_longitude: 80.65, pickup_label: "Dambulla", cargo_type: "produce" };
  const updated = mergeOrderDraft(original, { pickup_latitude: null, dropoff_label: "Colombo" });
  assert.deepEqual(updated, { ...original, dropoff_label: "Colombo" });
});

test("client posts the Agent contract and returns incomplete response", async () => {
  let captured;
  const responseBody = {
    updated_order_draft: { cargo_type: "vegetables", pickup_latitude: 7.86 },
    missing_fields: ["dropoff_label"],
    validation_errors: [],
    is_ready: false,
    next_question: "Where should it be delivered?",
  };
  const response = await requestOrderCompletion("20 boxes of vegetables", "ta", null, async (url, options) => {
    captured = { url, options };
    return { ok: true, status: 200, json: async () => responseBody };
  });

  assert.equal(captured.url, "http://127.0.0.1:8001/api/v1/ai/order-completion");
  assert.equal(captured.options.method, "POST");
  assert.equal(captured.options.headers["Content-Type"], "application/json");
  assert.deepEqual(JSON.parse(captured.options.body), { message: "20 boxes of vegetables", language: "ta" });
  assert.equal(response.is_ready, false);
  assert.deepEqual(response.missing_fields, ["dropoff_label"]);
});

test("client handles complete response and sends prior draft on next turn", async () => {
  const firstDraft = { cargo_type: "vegetables", pickup_label: "Dambulla", pickup_latitude: 7.86, pickup_longitude: 80.65 };
  const completeDraft = { ...firstDraft, dropoff_label: "Colombo", dropoff_latitude: 6.93, dropoff_longitude: 79.85 };
  const sent = [];
  const fetchMock = async (_url, options) => {
    sent.push(JSON.parse(options.body));
    return {
      ok: true,
      status: 200,
      json: async () => ({ updated_order_draft: completeDraft, missing_fields: [], validation_errors: [], is_ready: true, next_question: null }),
    };
  };

  const response = await requestOrderCompletion("Colombo", "en", firstDraft, fetchMock);
  assert.deepEqual(sent[0].existing_order_draft, firstDraft);
  assert.equal(response.is_ready, true);
  assert.deepEqual(response.updated_order_draft, completeDraft);
});

test("network errors are surfaced to the caller", async () => {
  await assert.rejects(
    requestOrderCompletion("hello", "en", null, async () => { throw new TypeError("fetch failed"); }),
    /fetch failed/,
  );
});

test("HTTP and Agent errors are surfaced instead of converted into success data", async () => {
  await assert.rejects(
    requestOrderCompletion("hello", "en", null, async () => ({ ok: false, status: 422, json: async () => ({ detail: "Invalid language" }) })),
    /Invalid language/,
  );
  await assert.rejects(
    requestOrderCompletion("hello", "en", null, async () => ({ ok: true, status: 503, json: async () => ({ error: "Service unavailable" }) })),
    /Service unavailable/,
  );
});

test("voice upload uses multipart audio, language hint, and mapped existing request", () => {
  const draft = { cargo_type: "vegetables", quantity: 20, unit: "boxes", pickup_label: "Dambulla", pickup_latitude: 7.87, language: "en" };
  const audio = new Blob(["recorded-audio"], { type: "audio/webm" });
  const formData = buildVoiceRequestFormData(audio, "voice.webm", "ta", draft);
  const audioFile = formData.get("audio");
  assert.equal(audioFile.name, "voice.webm");
  assert.equal(audioFile.type, "audio/webm");
  assert.equal(formData.get("language_hint"), "ta");
  assert.deepEqual(JSON.parse(formData.get("existing_request")), {
    pickup_location: "Dambulla",
    dropoff_location: null,
    cargo_description: "vegetables",
    estimated_weight_kg: null,
    quantity: "20 boxes",
    pickup_time: null,
    special_instructions: null,
    detected_language: "en",
  });
});

test("voice upload sends supported multipart endpoint and transitions after upload", async () => {
  let instance;
  class FakeXHR {
    constructor() {
      instance = this;
      this.uploadHandlers = {};
      this.upload = { addEventListener: (name, handler) => { this.uploadHandlers[name] = handler; } };
      this.headers = {};
    }
    open(method, url) { this.method = method; this.url = url; }
    setRequestHeader(name, value) { this.headers[name] = value; }
    send(body) { this.body = body; }
  }
  const stages = [];
  const response = {
    transcription: "Move vegetables from Dambulla",
    cargo_request: { cargo_description: "vegetables" },
    missing_fields: ["dropoff_location"],
    clarification_message: "Where should they be delivered?",
    is_complete: false,
  };
  const pending = uploadVoiceRequest(new Blob(["audio"], { type: "audio/webm" }), "capture.webm", "si", null, () => stages.push("processing"), FakeXHR);
  assert.equal(instance.method, "POST");
  assert.equal(instance.url, "http://127.0.0.1:8001/api/v1/ai/voice-request");
  assert.equal(instance.headers.Accept, "application/json");
  assert.equal(instance.headers["Content-Type"], undefined);
  assert.equal(instance.body.get("language_hint"), "si");
  instance.uploadHandlers.load();
  instance.status = 200;
  instance.responseText = JSON.stringify(response);
  instance.onload();
  assert.deepEqual(await pending, response);
  assert.deepEqual(stages, ["processing"]);
});

test("voice Agent HTTP/application errors and network errors reject", async () => {
  const setup = () => {
    let instance;
    class FakeXHR {
      constructor() {
        instance = this;
        this.upload = { addEventListener: () => {} };
      }
      open() {}
      setRequestHeader() {}
      send() {}
    }
    return { FakeXHR, getInstance: () => instance };
  };

  const failed = setup();
  const httpFailure = uploadVoiceRequest(new Blob(["audio"]), "voice.webm", "en", null, undefined, failed.FakeXHR);
  failed.getInstance().status = 422;
  failed.getInstance().responseText = JSON.stringify({ error: "Unsupported audio format." });
  failed.getInstance().onload();
  await assert.rejects(httpFailure, /Unsupported audio format/);

  const network = setup();
  const networkFailure = uploadVoiceRequest(new Blob(["audio"]), "voice.webm", "en", null, undefined, network.FakeXHR);
  network.getInstance().onerror();
  await assert.rejects(networkFailure, /Network error while uploading audio/);

  const missingTranscript = setup();
  const incompatibleResponse = uploadVoiceRequest(new Blob(["audio"]), "voice.webm", "en", null, undefined, missingTranscript.FakeXHR);
  missingTranscript.getInstance().status = 200;
  missingTranscript.getInstance().responseText = JSON.stringify({ cargo_request: {} });
  missingTranscript.getInstance().onload();
  await assert.rejects(incompatibleResponse, /did not include a transcription/i);
});

test("voice result updates cargo draft while retaining confirmed map coordinates", () => {
  const original = { pickup_label: "Dambulla", pickup_latitude: 7.87, pickup_longitude: 80.65, language: "en" };
  const updated = mergeVoiceCargoRequest(original, {
    pickup_location: "Dambulla",
    dropoff_location: "Colombo",
    cargo_description: "vegetables",
    quantity: "20 boxes",
    detected_language: "ta",
  });
  assert.deepEqual(updated, {
    ...original,
    dropoff_label: "Colombo",
    cargo_type: "vegetables",
    quantity: 20,
    unit: "boxes",
    language: "ta",
  });
});

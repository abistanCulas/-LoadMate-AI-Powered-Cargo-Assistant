import test from "node:test";
import assert from "node:assert/strict";
import { mergeOrderDraft, mergeVoiceCargoRequest } from "./api.js";
import {
  applyMapLocationSelection,
  INITIAL_MAP_VIEWPORT,
  locationConfirmationStillMatches,
  removeMapLocation,
  unconfirmedLocations,
  validateCoordinates,
} from "./orderLocations.js";
import { MAP_ATTRIBUTION, MAP_TILE_URL } from "./mapConfig.js";

test("map uses OpenStreetMap Germany tiles with visible OpenStreetMap attribution", () => {
  assert.equal(MAP_TILE_URL, "https://tile.openstreetmap.de/{z}/{x}/{y}.png");
  assert.match(MAP_ATTRIBUTION, /© <a href="https:\/\/www\.openstreetmap\.org\/copyright">OpenStreetMap<\/a> contributors/);
});

test("initial map viewport is centered on Sri Lanka without selecting a location", () => {
  assert.deepEqual(INITIAL_MAP_VIEWPORT, { center: [7.8731, 80.7718], zoom: 7 });
  assert.deepEqual(unconfirmedLocations(null, { pickup: false, dropoff: false }), ["pickup", "dropoff"]);
});

test("pickup map selection stores its label and validated coordinates", () => {
  const draft = applyMapLocationSelection(null, "pickup", {
    label: "Dambulla packing shed",
    latitude: 7.8731,
    longitude: 80.6517,
  });
  assert.deepEqual(draft, {
    pickup_label: "Dambulla packing shed",
    pickup_latitude: 7.8731,
    pickup_longitude: 80.6517,
  });
});

test("drop-off selection preserves previously extracted cargo fields", () => {
  const cargoDraft = { cargo_type: "vegetables", quantity: 20, unit: "boxes" };
  const draft = applyMapLocationSelection(cargoDraft, "dropoff", {
    label: "Colombo market",
    latitude: 6.9271,
    longitude: 79.8612,
  });
  assert.equal(draft.cargo_type, "vegetables");
  assert.equal(draft.quantity, 20);
  assert.equal(draft.dropoff_label, "Colombo market");
});

test("coordinate validation accepts range boundaries and rejects missing or out-of-range values", () => {
  assert.deepEqual(validateCoordinates(-90, 180), { latitude: -90, longitude: 180 });
  assert.throws(() => validateCoordinates("", 80), /Select a point on the map/);
  assert.throws(() => validateCoordinates(90.01, 80), /Latitude must be between/);
  assert.throws(() => validateCoordinates(7, -180.01), /Longitude must be between/);
  assert.throws(() => validateCoordinates("north", 80), /Latitude must be between/);
});

test("map coordinates are stored latitude first and longitude second", () => {
  const draft = applyMapLocationSelection(null, "pickup", {
    label: "Sri Lanka point",
    latitude: 7.8731,
    longitude: 80.7718,
  });
  assert.equal(draft.pickup_latitude, 7.8731);
  assert.equal(draft.pickup_longitude, 80.7718);
});

test("changing a selected location replaces only that location and removal clears its fields", () => {
  const first = applyMapLocationSelection(null, "pickup", { label: "First farm", latitude: 7, longitude: 80 });
  const changed = applyMapLocationSelection(first, "pickup", { label: "Second farm", latitude: 8, longitude: 81 });
  assert.equal(changed.pickup_label, "Second farm");
  assert.equal(changed.pickup_latitude, 8);
  const removed = removeMapLocation(changed, "pickup");
  assert.equal("pickup_label" in removed, false);
  assert.equal("pickup_latitude" in removed, false);
});

test("AI text and voice draft updates preserve selected locations and map coordinates", () => {
  const confirmedDraft = {
    cargo_type: "vegetables",
    pickup_label: "Dambulla shed",
    pickup_latitude: 7.8731,
    pickup_longitude: 80.6517,
    dropoff_label: "Colombo market",
    dropoff_latitude: 6.9271,
    dropoff_longitude: 79.8612,
  };
  const afterText = mergeOrderDraft(confirmedDraft, { cargo_type: "fresh vegetables", dropoff_latitude: null });
  assert.equal(afterText.pickup_latitude, 7.8731);
  assert.equal(afterText.dropoff_longitude, 79.8612);
  assert.equal(afterText.cargo_type, "fresh vegetables");

  const afterVoice = mergeVoiceCargoRequest(afterText, {
    cargo_description: "produce",
    pickup_location: "Dambulla shed",
    dropoff_location: "Colombo market",
  });
  assert.equal(afterVoice.pickup_latitude, 7.8731);
  assert.equal(afterVoice.pickup_longitude, 80.6517);
  assert.equal(afterVoice.dropoff_latitude, 6.9271);
  assert.equal(afterVoice.dropoff_longitude, 79.8612);
});

test("confirmation is invalidated if an AI turn changes a location label", () => {
  const before = { pickup_label: "Dambulla", pickup_latitude: 7.87, pickup_longitude: 80.65 };
  const after = { ...before, pickup_label: "Kandy" };
  assert.equal(locationConfirmationStillMatches(before, before, "pickup"), true);
  assert.equal(locationConfirmationStillMatches(before, after, "pickup"), false);
});

test("unconfirmed or absent pickup and drop-off locations are reported", () => {
  const draft = { pickup_label: "Dambulla", pickup_latitude: 7.87, pickup_longitude: 80.65 };
  assert.deepEqual(unconfirmedLocations(draft, { pickup: false, dropoff: false }), ["pickup", "dropoff"]);
  assert.deepEqual(unconfirmedLocations(draft, { pickup: true, dropoff: false }), ["dropoff"]);
  const complete = { ...draft, dropoff_label: "Colombo", dropoff_latitude: 6.93, dropoff_longitude: 79.85 };
  assert.deepEqual(unconfirmedLocations(complete, { pickup: true, dropoff: true }), []);
});

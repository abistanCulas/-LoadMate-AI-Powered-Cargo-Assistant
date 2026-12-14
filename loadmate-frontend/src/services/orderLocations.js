const LOCATION_FIELDS = {
  pickup: { label: "pickup_label", latitude: "pickup_latitude", longitude: "pickup_longitude" },
  dropoff: { label: "dropoff_label", latitude: "dropoff_latitude", longitude: "dropoff_longitude" },
};

// Viewport only: these coordinates must never be treated as a selected location.
export const INITIAL_MAP_VIEWPORT = { center: [7.8731, 80.7718], zoom: 7 };

export function validateCoordinates(latitude, longitude) {
  if (latitude === "" || latitude === null || latitude === undefined || longitude === "" || longitude === null || longitude === undefined) {
    throw new Error("Select a point on the map before confirming this location.");
  }
  const lat = Number(latitude);
  const lng = Number(longitude);
  if (!Number.isFinite(lat) || lat < -90 || lat > 90) {
    throw new Error("Latitude must be between -90 and 90 degrees.");
  }
  if (!Number.isFinite(lng) || lng < -180 || lng > 180) {
    throw new Error("Longitude must be between -180 and 180 degrees.");
  }
  return { latitude: lat, longitude: lng };
}

export function applyMapLocationSelection(draft, type, selection) {
  const fields = LOCATION_FIELDS[type];
  if (!fields) throw new Error("Choose pickup or drop-off before selecting a point.");
  const label = String(selection?.label || "").trim();
  if (!label) throw new Error("Enter a location label before confirming this point.");
  const coordinates = validateCoordinates(selection?.latitude, selection?.longitude);
  return {
    ...(draft || {}),
    [fields.label]: label,
    [fields.latitude]: coordinates.latitude,
    [fields.longitude]: coordinates.longitude,
  };
}

export function removeMapLocation(draft, type) {
  const fields = LOCATION_FIELDS[type];
  if (!fields) return draft;
  const next = { ...(draft || {}) };
  delete next[fields.label];
  delete next[fields.latitude];
  delete next[fields.longitude];
  return next;
}

export function locationConfirmationStillMatches(previousDraft, nextDraft, type) {
  const fields = LOCATION_FIELDS[type];
  if (!fields || !previousDraft || !nextDraft) return false;
  return [fields.label, fields.latitude, fields.longitude].every(
    (field) => previousDraft[field] === nextDraft[field],
  );
}

export function unconfirmedLocations(draft, confirmations) {
  return ["pickup", "dropoff"].filter((type) => {
    const fields = LOCATION_FIELDS[type];
    if (!confirmations?.[type] || !draft?.[fields.label]?.trim()) return true;
    try {
      validateCoordinates(draft[fields.latitude], draft[fields.longitude]);
      return false;
    } catch {
      return true;
    }
  });
}

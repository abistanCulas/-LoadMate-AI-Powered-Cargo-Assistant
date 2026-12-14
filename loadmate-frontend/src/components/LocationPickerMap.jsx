import { useEffect } from "react";
import { CircleMarker, MapContainer, Popup, TileLayer, useMap, useMapEvents } from "react-leaflet";
import "leaflet/dist/leaflet.css";
import { INITIAL_MAP_VIEWPORT } from "../services/orderLocations";
import { MAP_ATTRIBUTION, MAP_TILE_URL } from "../services/mapConfig";

function MapSizeInvalidator() {
  const map = useMap();

  useEffect(() => {
    let frame = requestAnimationFrame(() => map.invalidateSize());
    const observer = new ResizeObserver(() => {
      cancelAnimationFrame(frame);
      frame = requestAnimationFrame(() => map.invalidateSize());
    });
    observer.observe(map.getContainer());
    return () => {
      cancelAnimationFrame(frame);
      observer.disconnect();
    };
  }, [map]);

  return null;
}

function MapClickHandler({ onSelect }) {
  useMapEvents({
    click(event) {
      onSelect({ latitude: event.latlng.lat, longitude: event.latlng.lng });
    },
  });
  return null;
}

export default function LocationPickerMap({ pickup, dropoff, onSelect }) {
  const points = [pickup, dropoff].filter(Boolean);
  const center = points.length
    ? [points[0].latitude, points[0].longitude]
    : INITIAL_MAP_VIEWPORT.center; // Viewport only; no location is selected until the farmer clicks.

  return (
    <MapContainer center={center} zoom={points.length ? 8 : INITIAL_MAP_VIEWPORT.zoom} scrollWheelZoom className="location-picker-map">
      <TileLayer
        attribution={MAP_ATTRIBUTION}
        url={MAP_TILE_URL}
      />
      <MapSizeInvalidator />
      <MapClickHandler onSelect={onSelect} />
      {pickup && <CircleMarker center={[pickup.latitude, pickup.longitude]} radius={10} pathOptions={{ color: "#15803d", fillColor: "#22c55e", fillOpacity: 0.9 }} bubblingMouseEvents={false}>
        <Popup>Pickup location: {pickup.label || "Confirm this map point"}</Popup>
      </CircleMarker>}
      {dropoff && <CircleMarker center={[dropoff.latitude, dropoff.longitude]} radius={10} pathOptions={{ color: "#b91c1c", fillColor: "#ef4444", fillOpacity: 0.9 }} bubblingMouseEvents={false}>
        <Popup>Drop-off location: {dropoff.label || "Confirm this map point"}</Popup>
      </CircleMarker>}
    </MapContainer>
  );
}

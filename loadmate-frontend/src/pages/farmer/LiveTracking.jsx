import { useState, useEffect } from "react";
import { useSearchParams, Link } from "react-router-dom";
import {
  MapContainer,
  TileLayer,
  Marker,
  Popup,
  Polyline,
} from "react-leaflet";
import {
  MapPin,
  Truck,
  Package,
  Phone,
  Navigation,
  CheckCircle,
  Clock,
  ShieldCheck,
  MessageSquare,
  ArrowRight,
  ChevronDown,
} from "lucide-react";
import "leaflet/dist/leaflet.css";
import L from "leaflet";
import DashboardHeader from "../../components/DashboardHeader";
import { translations, getSavedLanguage } from "../../services/translations";
import { api } from "../../services/api";

// Fix Leaflet marker icons in Vite
import markerIcon2x from "leaflet/dist/images/marker-icon-2x.png";
import markerIcon from "leaflet/dist/images/marker-icon.png";
import markerShadow from "leaflet/dist/images/marker-shadow.png";

delete L.Icon.Default.prototype._getIconUrl;
L.Icon.Default.mergeOptions({
  iconRetinaUrl: markerIcon2x,
  iconUrl: markerIcon,
  shadowUrl: markerShadow,
});

const truckCustomIcon = new L.Icon({
  iconUrl: markerIcon,
  iconSize: [28, 45],
  iconAnchor: [14, 45],
  popupAnchor: [1, -34],
});

export default function LiveTracking() {
  const [searchParams] = useSearchParams();
  const paramOrder = searchParams.get("order") || "ORD1284";

  const [language, setLanguage] = useState(getSavedLanguage);
  const [orders, setOrders] = useState([]);
  const [selectedId, setSelectedId] = useState(paramOrder);
  const [trackingData, setTrackingData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const handleLang = (e) => {
      if (e?.detail?.language) setLanguage(e.detail.language);
      else setLanguage(getSavedLanguage());
    };
    window.addEventListener("loadmate-language-change", handleLang);
    return () => window.removeEventListener("loadmate-language-change", handleLang);
  }, []);

  const t = translations[language] || translations.English;

  useEffect(() => {
    api.getOrders().then((data) => {
      if (data && data.length > 0) {
        setOrders(data);
        if (!selectedId) {
          setSelectedId(data[0].order_code || data[0].id);
        }
      }
    });
  }, []);

  useEffect(() => {
    if (!selectedId) return;
    setLoading(true);

    api.getLiveTracking(selectedId).then((res) => {
      if (res && res.order) {
        setTrackingData(res);
      } else {
        // High fidelity Sri Lankan corridor geometry (Welimada -> Nuwara Eliya -> Gampola -> Kegalle -> Peliyagoda)
        setTrackingData({
          order: {
            id: selectedId,
            order_code: selectedId,
            cargo_type: "Cabbage",
            weight_kg: 100,
            quantity: 4,
            unit: "Bags",
            pickup_location: "Welimada",
            destination_location: "Peliyagoda",
            status: "In Transit",
            price_lkr: 8500,
            eta: "5 h 15 min",
            distance_km: 128,
          },
          driver: {
            name: "Suresh Kumaran",
            phone: "077 123 4567",
            vehicle_number: "WP NC-4587",
            vehicle_type: "Lorry (3 Ton)",
            rating: 4.8,
            trips: 126,
            avatar: "/assets/images/avatar-driver.jpg",
          },
          pickup_coords: [6.9061, 80.9135], // Welimada
          destination_coords: [6.9602, 79.8978], // Peliyagoda
          current_driver_coords: [6.9707, 80.7828], // En route near Nuwara Eliya
          route_polyline: [
            [6.9061, 80.9135],
            [6.9388, 80.8523],
            [6.9707, 80.7828],
            [7.0504, 80.6214],
            [7.1524, 80.4501],
            [7.2514, 80.3467],
            [7.0844, 80.1121],
            [6.9602, 79.8978],
          ],
          milestones: [
            { title: "Order Confirmed", time: "10:05 AM", done: true },
            { title: "Driver Assigned", time: "10:12 AM", done: true },
            { title: "Picked Up", time: "11:00 AM", done: true },
            { title: "In Transit", time: "Active", current: true, done: true },
            { title: "Delivered", time: "Est. 5:45 PM", done: false },
          ],
        });
      }
      setLoading(false);
    });
  }, [selectedId]);

  const order = trackingData?.order;
  const driver = trackingData?.driver;

  return (
    <div className="p-5 md:p-8 bg-gray-50 min-h-screen">
      <DashboardHeader
        title={t.liveTrackingTitle || "Live Tracking"}
        subtitle={t.liveTrackingSubtitle || "Track your cargo in real-time with GPS road polyline."}
        role="farmer"
        defaultName="Kumar"
      />

      {/* Select Active Order Bar */}
      <div className="bg-white rounded-2xl border border-gray-100 p-4 mb-6 shadow-sm flex flex-col sm:flex-row items-center justify-between gap-4">
        <div className="flex items-center gap-3 w-full sm:w-auto">
          <label className="text-xs font-bold text-gray-500 uppercase tracking-wider shrink-0">
            Cargo Order:
          </label>
          <select
            value={selectedId}
            onChange={(e) => setSelectedId(e.target.value)}
            className="w-full sm:w-72 bg-gray-50 border border-gray-200 rounded-xl px-3 py-2 text-xs font-bold text-gray-900 outline-none focus:ring-2 focus:ring-green-600"
          >
            <option value="ORD1284">#ORD1284 – Cabbage (Welimada → Peliyagoda)</option>
            <option value="ORD1283">#ORD1283 – Carrot (Nuwara Eliya → Colombo)</option>
            <option value="ORD1279">#ORD1279 – Leeks (Hali Ela → Kandy)</option>
          </select>
        </div>

        {order && (
          <div className="flex items-center gap-2 self-end sm:self-auto">
            <span className="text-xs text-gray-500 font-semibold">Status:</span>
            <span className="bg-purple-100 text-purple-800 text-xs font-bold px-3 py-1 rounded-full flex items-center gap-1.5">
              <span className="w-2 h-2 rounded-full bg-purple-600 animate-pulse"></span>
              <span>{order.status || "In Transit"}</span>
            </span>
          </div>
        )}
      </div>

      {/* Split 2-Column Layout (Matching Reference Sheet 1 Design 8 & 11) */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-6">
        {/* Left Column (5 cols): Delivery Details, Milestones & Driver Card */}
        <div className="xl:col-span-5 space-y-6">
          {/* Delivery Details Card */}
          <div className="bg-white rounded-3xl border border-gray-100 p-6 shadow-sm space-y-4">
            <div className="flex items-center justify-between border-b pb-3">
              <div>
                <span className="text-xs font-bold text-gray-400">ORDER CODE</span>
                <h3 className="text-xl font-black text-gray-900">
                  #{order?.order_code || selectedId}
                </h3>
              </div>
              <span className="bg-green-100 text-green-800 text-xs font-bold px-3 py-1 rounded-full">
                {order?.cargo_type || "Cabbage"} ({order?.weight_kg || 100} kg)
              </span>
            </div>

            <div className="space-y-2 text-xs">
              <div className="flex justify-between py-1">
                <span className="text-gray-500">Pickup Location:</span>
                <span className="font-bold text-gray-900 flex items-center gap-1">
                  <MapPin size={13} className="text-green-700" />
                  <span>{order?.pickup_location || "Welimada"}</span>
                </span>
              </div>
              <div className="flex justify-between py-1">
                <span className="text-gray-500">Destination:</span>
                <span className="font-bold text-gray-900 flex items-center gap-1">
                  <MapPin size={13} className="text-red-600" />
                  <span>{order?.destination_location || "Peliyagoda"}</span>
                </span>
              </div>
              <div className="flex justify-between py-1">
                <span className="text-gray-500">Agreed Fare:</span>
                <span className="font-black text-green-800 text-sm">
                  LKR {Number(order?.price_lkr || 8500).toLocaleString()}
                </span>
              </div>
            </div>
          </div>

          {/* Delivery Progress Milestones Timeline (Matching UI Reference) */}
          <div className="bg-white rounded-3xl border border-gray-100 p-6 shadow-sm">
            <h3 className="font-bold text-gray-900 text-base mb-5">
              {t.deliveryMilestones || "Delivery Milestones"}
            </h3>

            <div className="space-y-5 relative before:absolute before:inset-0 before:left-3.5 before:w-0.5 before:bg-gray-200">
              {(trackingData?.milestones || [
                { title: "Order Confirmed", time: "10:05 AM", done: true },
                { title: "Driver Assigned", time: "10:12 AM", done: true },
                { title: "Picked Up", time: "11:00 AM", done: true },
                { title: "In Transit", time: "Active", current: true, done: true },
                { title: "Delivered", time: "Est. 5:45 PM", done: false },
              ]).map((m, idx) => (
                <div key={idx} className="relative flex items-center gap-3.5 pl-1">
                  <div
                    className={`w-6 h-6 rounded-full flex items-center justify-center shrink-0 z-10 ${
                      m.current
                        ? "bg-purple-600 text-white ring-4 ring-purple-100"
                        : m.done
                        ? "bg-green-600 text-white"
                        : "bg-gray-200 text-gray-400"
                    }`}
                  >
                    <CheckCircle size={14} />
                  </div>
                  <div className="flex-1 flex items-center justify-between">
                    <p
                      className={`text-xs font-bold ${
                        m.current
                          ? "text-purple-900 text-sm font-extrabold"
                          : m.done
                          ? "text-gray-900"
                          : "text-gray-400"
                      }`}
                    >
                      {m.title}
                    </p>
                    <span
                      className={`text-[11px] font-semibold ${
                        m.current ? "text-purple-700 bg-purple-50 px-2 py-0.5 rounded-full" : "text-gray-400"
                      }`}
                    >
                      {m.time}
                    </span>
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Assigned Driver Card (Matching Reference Sheet 1 & Sheet 5) */}
          <div className="bg-white rounded-3xl border border-gray-100 p-6 shadow-sm">
            <div className="flex items-center gap-4">
              <img
                src={driver?.avatar || "/assets/images/avatar-driver.jpg"}
                alt={driver?.name}
                className="w-14 h-14 rounded-2xl object-cover border-2 border-green-600 shrink-0"
              />
              <div className="flex-1">
                <div className="flex items-center justify-between">
                  <h4 className="font-extrabold text-base text-gray-900">
                    {driver?.name || "Suresh Kumaran"}
                  </h4>
                  <span className="text-xs font-bold text-amber-600">
                    ★ {driver?.rating || "4.8"}
                  </span>
                </div>
                <p className="text-xs text-gray-500 mt-0.5">
                  {driver?.vehicle_type || "Tata Lorry"} • <span className="font-mono font-bold text-gray-800">{driver?.vehicle_number || "WP NC-4587"}</span>
                </p>
                <p className="text-[11px] text-gray-400 mt-0.5">
                  {driver?.trips || 126} trips completed
                </p>
              </div>
            </div>

            <div className="grid grid-cols-2 gap-3 mt-5 pt-4 border-t border-gray-100">
              <a
                href={`tel:${driver?.phone || "0771234567"}`}
                className="bg-green-700 hover:bg-green-800 text-white font-bold py-2.5 rounded-xl text-xs flex items-center justify-center gap-2 shadow-xs transition"
              >
                <Phone size={15} />
                <span>{t.callDriver || "Call Driver"}</span>
              </a>

              <button
                type="button"
                onClick={() => alert(`Direct SMS dispatch to driver ${driver?.phone}`)}
                className="border border-gray-200 hover:bg-gray-50 text-gray-700 font-bold py-2.5 rounded-xl text-xs flex items-center justify-center gap-2 transition cursor-pointer"
              >
                <MessageSquare size={15} />
                <span>{t.messageDriver || "Message"}</span>
              </button>
            </div>
          </div>
        </div>

        {/* Right Column (7 cols): Leaflet Road Map with Polyline Geometry */}
        <div className="xl:col-span-7 bg-white rounded-3xl border border-gray-100 shadow-sm overflow-hidden flex flex-col">
          <div className="p-4 border-b border-gray-100 flex items-center justify-between bg-gray-50/50">
            <div className="flex items-center gap-2 text-xs font-bold text-gray-800">
              <Navigation size={16} className="text-green-700" />
              <span>Sri Lanka Central Agricultural Corridor (A4 & High-Level Road)</span>
            </div>
            <span className="text-[11px] bg-green-100 text-green-800 font-extrabold px-2.5 py-0.5 rounded-full">
              GPS Satellite Live
            </span>
          </div>

          <div className="h-[520px] w-full relative">
            {trackingData && (
              <MapContainer
                center={trackingData.current_driver_coords || [6.97, 80.78]}
                zoom={9}
                scrollWheelZoom={true}
                style={{ height: "100%", width: "100%" }}
              >
                <TileLayer
                  attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
                  url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
                />

                {/* Pickup Point Marker */}
                {trackingData.pickup_coords && (
                  <Marker position={trackingData.pickup_coords}>
                    <Popup>
                      <b>Pickup Point:</b> Welimada Farm Depot
                    </Popup>
                  </Marker>
                )}

                {/* Live Driver Truck Marker */}
                {trackingData.current_driver_coords && (
                  <Marker position={trackingData.current_driver_coords} icon={truckCustomIcon}>
                    <Popup>
                      <b>{driver?.name || "Driver Suresh"}</b>
                      <br />
                      Vehicle: {driver?.vehicle_number || "WP NC-4587"}
                      <br />
                      Status: En Route (In Transit)
                    </Popup>
                  </Marker>
                )}

                {/* Destination Marker */}
                {trackingData.destination_coords && (
                  <Marker position={trackingData.destination_coords}>
                    <Popup>
                      <b>Destination:</b> Peliyagoda Wholesale Market
                    </Popup>
                  </Marker>
                )}

                {/* Road Polyline */}
                {trackingData.route_polyline && (
                  <Polyline
                    positions={trackingData.route_polyline}
                    pathOptions={{ color: "#15803d", weight: 6, opacity: 0.9 }}
                  />
                )}
              </MapContainer>
            )}

            {/* Floating ETA Overlay Banner (Matching Reference Sheet 1 & Sheet 5) */}
            <div className="absolute top-4 right-4 bg-white/95 backdrop-blur-md rounded-2xl p-3.5 shadow-xl border border-gray-100 z-[1000] text-xs">
              <p className="text-[10px] uppercase font-bold text-gray-400">
                {t.etaLabel || "Estimated Arrival"}
              </p>
              <p className="text-base font-black text-gray-900 mt-0.5">
                5 h 15 min <span className="text-xs font-semibold text-gray-500">(118 km)</span>
              </p>
              <p className="text-[11px] text-green-700 font-bold mt-1">
                Welimada → Peliyagoda
              </p>
            </div>
          </div>

          <div className="p-4 bg-gray-50 border-t border-gray-100 flex items-center justify-between text-xs text-gray-500">
            <span>Route: Welimada via Nuwara Eliya & Kegalle to Peliyagoda Market</span>
            <span className="font-semibold text-gray-700">Live GPS tracking active</span>
          </div>
        </div>
      </div>
    </div>
  );
}

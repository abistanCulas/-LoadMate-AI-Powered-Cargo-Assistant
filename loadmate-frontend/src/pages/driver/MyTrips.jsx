import { useState, useEffect } from "react";
import { Link } from "react-router-dom";
import {
  Truck,
  Package,
  MapPin,
  Search,
  CheckCircle,
  Clock,
  Wallet,
  ArrowRight,
  Filter,
} from "lucide-react";
import DashboardHeader from "../../components/DashboardHeader";
import { translations, getSavedLanguage } from "../../services/translations";
import { api } from "../../services/api";

const produceThumbs = {
  Cabbage: "/assets/images/cabbage.jpg",
  Carrot: "/assets/images/carrot.jpg",
  Potato: "/assets/images/potato.jpg",
  Tomato: "/assets/images/tomato.jpg",
  Default: "/assets/images/vegetables-crate.jpg",
};

export default function MyTrips() {
  const [language, setLanguage] = useState(getSavedLanguage);
  const [trips, setTrips] = useState([]);
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("All");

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
        setTrips(
          data.map((o) => ({
            id: o.order_code || o.id,
            cargo: o.cargo_type || "Cabbage",
            weight: `${o.weight_kg || 100} kg`,
            pickup: o.pickup_location || "Welimada",
            destination: o.destination_location || "Peliyagoda",
            payment: o.price_lkr ? Math.round(o.price_lkr * 0.95) : 8500,
            status: o.status,
            date: o.date || "Jan 28, 2026",
          }))
        );
      } else {
        setTrips([
          {
            id: "LM1024",
            cargo: "Cabbage",
            weight: "100 kg",
            pickup: "Welimada",
            destination: "Peliyagoda",
            payment: 8500,
            status: "In Transit",
            date: "Jan 28, 2026",
          },
          {
            id: "LM1023",
            cargo: "Carrot",
            weight: "200 kg",
            pickup: "Nuwara Eliya",
            destination: "Colombo",
            payment: 12000,
            status: "Accepted",
            date: "Jan 27, 2026",
          },
          {
            id: "LM1022",
            cargo: "Potato",
            weight: "300 kg",
            pickup: "Badulla",
            destination: "Kandy",
            payment: 9500,
            status: "Completed",
            date: "Jan 26, 2026",
          },
          {
            id: "LM1020",
            cargo: "Tomato",
            weight: "150 kg",
            pickup: "Bandarawela",
            destination: "Colombo",
            payment: 7200,
            status: "Completed",
            date: "Jan 24, 2026",
          },
        ]);
      }
    });
  }, []);

  const updateTripStatus = async (id, newStatus) => {
    await api.updateOrderStatus(id, newStatus);
    setTrips((prev) =>
      prev.map((t) => (t.id === id ? { ...t, status: newStatus } : t))
    );
  };

  const filteredTrips = trips.filter((trip) => {
    const q = search.toLowerCase();
    const matchesSearch =
      trip.id.toLowerCase().includes(q) ||
      trip.cargo.toLowerCase().includes(q) ||
      trip.pickup.toLowerCase().includes(q);
    const matchesStatus =
      statusFilter === "All" ||
      (statusFilter === "Active"
        ? trip.status === "In Transit" || trip.status === "Accepted"
        : trip.status === statusFilter);
    return matchesSearch && matchesStatus;
  });

  return (
    <div className="p-5 md:p-8 bg-gray-50 min-h-screen">
      <DashboardHeader
        title={t.myOrders || "My Trips"}
        subtitle="Review your accepted, ongoing, and completed delivery history."
        role="driver"
        defaultName="Suresh"
      />

      {/* Filter and Search Bar */}
      <div className="bg-white rounded-2xl border border-gray-100 p-4 mb-6 shadow-sm flex flex-col sm:flex-row items-center justify-between gap-4">
        <div className="flex items-center gap-2">
          {["All", "Active", "Completed"].map((tab) => (
            <button
              key={tab}
              type="button"
              onClick={() => setStatusFilter(tab)}
              className={`px-4 py-2 rounded-xl text-xs font-bold transition cursor-pointer ${
                statusFilter === tab
                  ? "bg-green-700 text-white shadow-xs"
                  : "bg-gray-100 text-gray-600 hover:bg-gray-200"
              }`}
            >
              {tab}
            </button>
          ))}
        </div>

        <div className="relative w-full sm:w-72">
          <Search size={16} className="absolute left-3.5 top-2.5 text-gray-400" />
          <input
            type="text"
            placeholder="Search trips..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="w-full pl-9 pr-4 py-2 bg-gray-50 border border-gray-200 rounded-xl text-xs font-medium focus:outline-none focus:ring-2 focus:ring-green-600 focus:bg-white"
          />
        </div>
      </div>

      {/* Trips Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
        {filteredTrips.map((trip) => {
          const imgSrc = produceThumbs[trip.cargo] || produceThumbs.Default;
          return (
            <div
              key={trip.id}
              className="bg-white rounded-2xl border border-gray-100 p-6 shadow-sm flex flex-col justify-between space-y-4"
            >
              <div>
                <div className="flex items-center justify-between border-b pb-3 mb-4">
                  <span className="text-xs font-mono font-bold text-gray-400">
                    TRIP #{trip.id}
                  </span>
                  <span
                    className={`text-xs font-bold px-2.5 py-0.5 rounded-full ${
                      trip.status === "In Transit"
                        ? "bg-purple-100 text-purple-700"
                        : trip.status === "Accepted"
                        ? "bg-blue-100 text-blue-700"
                        : "bg-emerald-100 text-emerald-700"
                    }`}
                  >
                    {trip.status}
                  </span>
                </div>

                <div className="flex items-center gap-3 mb-3">
                  <img
                    src={imgSrc}
                    alt={trip.cargo}
                    className="w-12 h-12 rounded-xl object-cover border"
                  />
                  <div>
                    <h3 className="font-extrabold text-base text-gray-900">
                      {trip.cargo}
                    </h3>
                    <p className="text-xs text-gray-500 font-medium">
                      Payload: {trip.weight}
                    </p>
                  </div>
                </div>

                <div className="space-y-1.5 text-xs text-gray-600">
                  <div className="flex items-center gap-2">
                    <MapPin size={14} className="text-green-700" />
                    <span>{trip.pickup} → {trip.destination}</span>
                  </div>
                  <div className="flex items-center gap-2 text-green-800 font-bold">
                    <Wallet size={14} />
                    <span>Net Fare: LKR {Number(trip.payment).toLocaleString()}</span>
                  </div>
                </div>
              </div>

              <div className="pt-3 border-t flex items-center justify-between gap-3">
                {trip.status === "Accepted" && (
                  <button
                    onClick={() => updateTripStatus(trip.id, "In Transit")}
                    className="w-full bg-blue-600 hover:bg-blue-700 text-white font-bold py-2.5 rounded-xl text-xs transition cursor-pointer"
                  >
                    {t.startJourneyBtn || "Start Delivery Journey"}
                  </button>
                )}

                {trip.status === "In Transit" && (
                  <button
                    onClick={() => updateTripStatus(trip.id, "Completed")}
                    className="w-full bg-green-700 hover:bg-green-800 text-white font-bold py-2.5 rounded-xl text-xs transition cursor-pointer"
                  >
                    {t.markDeliveredBtn || "Mark Delivered & Collect Fare"}
                  </button>
                )}

                {trip.status === "Completed" && (
                  <div className="flex items-center justify-center gap-1.5 text-emerald-700 text-xs font-bold py-2 w-full">
                    <CheckCircle size={16} />
                    <span>Delivered & Paid</span>
                  </div>
                )}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

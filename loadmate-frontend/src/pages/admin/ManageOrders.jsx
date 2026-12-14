import { useState, useEffect } from "react";
import {
  Package,
  Search,
  Filter,
  CheckCircle,
  Clock,
  MapPin,
  ArrowRight,
} from "lucide-react";
import DashboardHeader from "../../components/DashboardHeader";
import { translations, getSavedLanguage } from "../../services/translations";
import { api } from "../../services/api";

export default function ManageOrders() {
  const [language, setLanguage] = useState(getSavedLanguage);
  const [orders, setOrders] = useState([]);
  const [search, setSearch] = useState("");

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
      } else {
        setOrders([
          {
            id: "ORD1284",
            order_code: "ORD1284",
            cargo_type: "Cabbage",
            weight_kg: 100,
            pickup_location: "Welimada",
            destination_location: "Peliyagoda",
            status: "In Transit",
            price_lkr: 8500,
            farmer_name: "Kumar Selvam",
            driver_name: "Suresh Kumaran",
          },
          {
            id: "ORD1283",
            order_code: "ORD1283",
            cargo_type: "Carrot",
            weight_kg: 200,
            pickup_location: "Nuwara Eliya",
            destination_location: "Colombo",
            status: "Matched",
            price_lkr: 12000,
            farmer_name: "Ravi Chandran",
            driver_name: "Nimal Silva",
          },
          {
            id: "ORD1279",
            order_code: "ORD1279",
            cargo_type: "Leeks",
            weight_kg: 50,
            pickup_location: "Hali Ela",
            destination_location: "Kandy",
            status: "Completed",
            price_lkr: 5200,
            farmer_name: "Siva Raman",
            driver_name: "Priyantha Bandara",
          },
        ]);
      }
    });
  }, []);

  const filtered = orders.filter(
    (o) =>
      (o.order_code || o.id || "").toLowerCase().includes(search.toLowerCase()) ||
      (o.cargo_type || "").toLowerCase().includes(search.toLowerCase())
  );

  return (
    <div className="p-5 md:p-8 bg-gray-50 min-h-screen">
      <DashboardHeader
        title={t.manageOrdersTitle || "Manage Orders"}
        subtitle="Live oversight of all cargo requests, corridor routes, and carrier settlements."
        role="admin"
        defaultName="Admin"
      />

      <div className="bg-white rounded-3xl border border-gray-100 p-6 shadow-sm">
        <div className="flex flex-col sm:flex-row items-center justify-between gap-4 mb-6">
          <div className="relative w-full sm:w-80">
            <Search size={16} className="absolute left-3.5 top-3 text-gray-400" />
            <input
              type="text"
              placeholder="Search by order ID or produce..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="w-full pl-9 pr-4 py-2 bg-gray-50 border border-gray-200 rounded-xl text-xs font-semibold focus:outline-none focus:ring-2 focus:ring-green-600 focus:bg-white"
            />
          </div>

          <span className="text-xs font-bold text-gray-500">
            Total Orders: <span className="text-gray-900 font-extrabold">{orders.length}</span>
          </span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full min-w-[700px] text-left">
            <thead className="bg-gray-50 text-gray-500 text-xs uppercase font-bold tracking-wider">
              <tr>
                <th className="p-4">Order ID</th>
                <th className="p-4">Cargo & Weight</th>
                <th className="p-4">Corridor Route</th>
                <th className="p-4">Farmer / Carrier</th>
                <th className="p-4">Fare (LKR)</th>
                <th className="p-4">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100 text-sm">
              {filtered.map((o) => (
                <tr key={o.id || o.order_code} className="hover:bg-gray-50/70 transition">
                  <td className="p-4 font-mono font-bold text-gray-900">
                    #{o.order_code || o.id}
                  </td>
                  <td className="p-4">
                    <span className="font-bold text-gray-900 block">{o.cargo_type}</span>
                    <span className="text-xs text-gray-400">{o.weight_kg} kg</span>
                  </td>
                  <td className="p-4 text-xs font-medium text-gray-600">
                    <div className="flex items-center gap-1">
                      <span>{o.pickup_location}</span>
                      <span>→</span>
                      <span className="font-bold text-gray-800">{o.destination_location}</span>
                    </div>
                  </td>
                  <td className="p-4 text-xs">
                    <p className="font-bold text-gray-900">{o.farmer_name || "Kumar Selvam"}</p>
                    <p className="text-gray-500">{o.driver_name || "Suresh Kumaran"}</p>
                  </td>
                  <td className="p-4 font-bold text-green-800">
                    LKR {Number(o.price_lkr || 8500).toLocaleString()}
                  </td>
                  <td className="p-4">
                    <span
                      className={`text-xs font-bold px-3 py-1 rounded-full ${
                        o.status === "In Transit"
                          ? "bg-purple-100 text-purple-700"
                          : o.status === "Completed"
                          ? "bg-emerald-100 text-emerald-700"
                          : "bg-blue-100 text-blue-700"
                      }`}
                    >
                      {o.status}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}

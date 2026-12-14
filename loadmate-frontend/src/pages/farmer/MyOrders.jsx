import { useState, useEffect } from "react";
import {
  Package,
  Search,
  PlusCircle,
  MapPin,
  Truck,
  CheckCircle,
  Clock,
  ArrowRight,
  Eye,
  X,
  Phone,
  Calendar,
  AlertCircle,
} from "lucide-react";
import { Link } from "react-router-dom";
import DashboardHeader from "../../components/DashboardHeader";
import { translations, getSavedLanguage } from "../../services/translations";
import { api } from "../../services/api";

const produceBadges = {
  Cabbage: "/assets/images/cabbage.jpg",
  Carrot: "/assets/images/carrot.jpg",
  Potato: "/assets/images/potato.jpg",
  Tomato: "/assets/images/tomato.jpg",
  Leeks: "/assets/images/vegetables-crate.jpg",
  Beans: "/assets/images/vegetables-crate.jpg",
  Default: "/assets/images/vegetables-crate.jpg",
};

export default function MyOrders() {
  const [language, setLanguage] = useState(getSavedLanguage);
  const [orders, setOrders] = useState([]);
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("All");
  const [selectedOrder, setSelectedOrder] = useState(null);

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
            quantity: 4,
            unit: "Bags",
            pickup_location: "Welimada",
            destination_location: "Peliyagoda",
            date: "Jan 28, 2026",
            status: "In Transit",
            price_lkr: 8500,
            driver_name: "Suresh Kumaran",
            driver_phone: "077 123 4567",
            vehicle_plate: "WP NC-4587",
            vehicle_type: "Lorry (3 Ton)",
          },
          {
            id: "ORD1283",
            order_code: "ORD1283",
            cargo_type: "Carrot",
            weight_kg: 200,
            quantity: 6,
            unit: "Bags",
            pickup_location: "Nuwara Eliya",
            destination_location: "Colombo",
            date: "Jan 27, 2026",
            status: "Matched",
            price_lkr: 12000,
            driver_name: "Nimal Silva",
            driver_phone: "077 889 9001",
            vehicle_plate: "WP-1234",
            vehicle_type: "Mini Truck",
          },
          {
            id: "ORD1279",
            order_code: "ORD1279",
            cargo_type: "Leeks",
            weight_kg: 50,
            quantity: 3,
            unit: "Bundles",
            pickup_location: "Hali Ela",
            destination_location: "Kandy",
            date: "Jan 26, 2026",
            status: "Completed",
            price_lkr: 5200,
            driver_name: "Priyantha Bandara",
            driver_phone: "071 556 7890",
            vehicle_plate: "CP GA-3321",
            vehicle_type: "Pickup Truck",
          },
          {
            id: "ORD1271",
            order_code: "ORD1271",
            cargo_type: "Potato",
            weight_kg: 300,
            quantity: 8,
            unit: "Bags",
            pickup_location: "Bandarawela",
            destination_location: "Colombo",
            date: "Jan 24, 2026",
            status: "Completed",
            price_lkr: 15000,
            driver_name: "Suneth Perera",
            driver_phone: "076 443 2198",
            vehicle_plate: "WP LD-7712",
            vehicle_type: "Lorry",
          },
          {
            id: "ORD1265",
            order_code: "ORD1265",
            cargo_type: "Tomato",
            weight_kg: 160,
            quantity: 5,
            unit: "Crates",
            pickup_location: "Badulla",
            destination_location: "Peliyagoda",
            date: "Jan 23, 2026",
            status: "Pending",
            price_lkr: 9200,
          },
        ]);
      }
    });
  }, []);

  const counts = {
    All: orders.length,
    Pending: orders.filter((o) => o.status === "Pending").length,
    Matched: orders.filter((o) => o.status === "Matched" || o.status === "Accepted").length,
    "In Transit": orders.filter((o) => o.status === "In Transit").length,
    Completed: orders.filter((o) => o.status === "Completed").length,
  };

  const filteredOrders = orders.filter((order) => {
    const code = (order.order_code || order.id || "").toLowerCase();
    const cargo = (order.cargo_type || "").toLowerCase();
    const matchesSearch =
      code.includes(search.toLowerCase()) || cargo.includes(search.toLowerCase());
    const matchesStatus =
      statusFilter === "All" ||
      (statusFilter === "Matched"
        ? order.status === "Matched" || order.status === "Accepted"
        : order.status === statusFilter);
    return matchesSearch && matchesStatus;
  });

  return (
    <div className="p-5 md:p-8 bg-gray-50 min-h-screen">
      <DashboardHeader
        title={t.myOrders || "My Orders"}
        subtitle="View and manage all your agricultural cargo requests across Sri Lanka."
        role="farmer"
        defaultName="Kumar"
      />

      {/* Filter Tabs & Search Bar (Matching Reference Sheet 1 Design 6) */}
      <div className="bg-white rounded-2xl border border-gray-100 p-4 mb-6 shadow-sm flex flex-col lg:flex-row items-center justify-between gap-4">
        {/* Tabs */}
        <div className="flex flex-wrap items-center gap-1.5 w-full lg:w-auto">
          {[
            { key: "All", label: `${t.allOrdersTab || "All Orders"} (${counts.All})` },
            { key: "Pending", label: `${t.pendingTab || "Pending"} (${counts.Pending})` },
            { key: "Matched", label: `${t.matchedTab || "Matched"} (${counts.Matched})` },
            { key: "In Transit", label: `${t.inTransitTab || "In Transit"} (${counts["In Transit"]})` },
            { key: "Completed", label: `${t.completedTab || "Completed"} (${counts.Completed})` },
          ].map((tab) => (
            <button
              key={tab.key}
              type="button"
              onClick={() => setStatusFilter(tab.key)}
              className={`px-3.5 py-2 rounded-xl text-xs font-bold transition cursor-pointer ${
                statusFilter === tab.key
                  ? "bg-green-700 text-white shadow-xs"
                  : "bg-gray-100 text-gray-600 hover:bg-gray-200"
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>

        {/* Search & New Order CTA */}
        <div className="flex items-center gap-3 w-full lg:w-auto justify-end">
          <div className="relative w-full sm:w-64">
            <Search size={16} className="absolute left-3.5 top-2.5 text-gray-400" />
            <input
              type="text"
              placeholder={t.searchOrdersPlaceholder || "Search by Order ID or Produce..."}
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="w-full pl-9 pr-4 py-2 bg-gray-50 border border-gray-200 rounded-xl text-xs font-medium focus:outline-none focus:ring-2 focus:ring-green-600 focus:bg-white"
            />
          </div>

          <Link
            to="/farmer/create"
            className="bg-green-700 hover:bg-green-800 text-white px-4 py-2 rounded-xl text-xs font-bold flex items-center gap-1.5 shadow-xs transition shrink-0"
          >
            <PlusCircle size={16} />
            <span>New Order</span>
          </Link>
        </div>
      </div>

      {/* Orders Table */}
      <div className="bg-white rounded-2xl border border-gray-100 shadow-sm overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full min-w-[650px] text-left">
            <thead className="bg-gray-50 text-gray-500 text-xs uppercase font-bold tracking-wider">
              <tr>
                <th className="p-4">Order ID</th>
                <th className="p-4">{t.cargo || "Cargo"}</th>
                <th className="p-4">{t.route || "Route"}</th>
                <th className="p-4">{t.date || "Date"}</th>
                <th className="p-4">{t.status || "Status"}</th>
                <th className="p-4 text-right">{t.actions || "Action"}</th>
              </tr>
            </thead>

            <tbody className="divide-y divide-gray-100 text-sm">
              {filteredOrders.length === 0 ? (
                <tr>
                  <td colSpan="6" className="p-10 text-center text-gray-400">
                    No cargo orders found for the selected filter.
                  </td>
                </tr>
              ) : (
                filteredOrders.map((order) => {
                  const imgSrc = produceBadges[order.cargo_type] || produceBadges.Default;
                  return (
                    <tr
                      key={order.id || order.order_code}
                      className="hover:bg-gray-50/70 transition"
                    >
                      <td className="p-4 font-bold text-gray-900">
                        #{order.order_code || order.id}
                      </td>

                      <td className="p-4">
                        <div className="flex items-center gap-2.5">
                          <img
                            src={imgSrc}
                            alt={order.cargo_type}
                            className="w-9 h-9 rounded-lg object-cover border border-gray-100 shrink-0"
                            onError={(e) => {
                              e.target.src = "/assets/images/vegetables-crate.jpg";
                            }}
                          />
                          <div>
                            <span className="font-semibold text-gray-900 block">
                              {order.cargo_type}
                            </span>
                            <span className="text-xs text-gray-400">
                              {order.weight_kg} kg
                            </span>
                          </div>
                        </div>
                      </td>

                      <td className="p-4 text-xs font-medium text-gray-600">
                        <div className="flex items-center gap-1.5">
                          <span>{order.pickup_location}</span>
                          <span className="text-gray-400">→</span>
                          <span className="font-semibold text-gray-800">
                            {order.destination_location}
                          </span>
                        </div>
                      </td>

                      <td className="p-4 text-xs text-gray-500">
                        {order.date || "Jan 28, 2026"}
                      </td>

                      <td className="p-4">
                        <span
                          className={`text-xs font-bold px-3 py-1 rounded-full ${
                            order.status === "In Transit"
                              ? "bg-purple-100 text-purple-700"
                              : order.status === "Matched" || order.status === "Accepted"
                              ? "bg-blue-100 text-blue-700"
                              : order.status === "Completed"
                              ? "bg-emerald-100 text-emerald-700"
                              : "bg-amber-100 text-amber-700"
                          }`}
                        >
                          {order.status}
                        </span>
                      </td>

                      <td className="p-4 text-right">
                        <div className="flex items-center justify-end gap-2">
                          {order.status === "In Transit" && (
                            <Link
                              to={`/farmer/tracking?order=${order.order_code || order.id}`}
                              className="bg-green-700 hover:bg-green-800 text-white text-xs font-bold px-3 py-1.5 rounded-lg transition shadow-xs"
                            >
                              {t.track || "Track"}
                            </Link>
                          )}
                          <button
                            type="button"
                            onClick={() => setSelectedOrder(order)}
                            className="border border-gray-200 hover:bg-gray-50 text-gray-700 text-xs font-bold px-3 py-1.5 rounded-lg transition cursor-pointer"
                          >
                            {t.view || "View"}
                          </button>
                        </div>
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Order Details / Status Modal (Matching Reference Sheet 3 Design 9 & Sheet 5 Design 9) */}
      {selectedOrder && (
        <div className="fixed inset-0 bg-black/50 backdrop-blur-xs flex items-center justify-center p-4 z-50">
          <div className="bg-white rounded-3xl max-w-xl w-full p-6 sm:p-8 shadow-2xl border border-gray-100">
            <div className="flex items-center justify-between pb-4 border-b">
              <div className="flex items-center gap-2">
                <h3 className="text-xl font-bold text-gray-900">
                  Order Details #{selectedOrder.order_code || selectedOrder.id}
                </h3>
                <span
                  className={`text-xs font-bold px-2.5 py-0.5 rounded-full ${
                    selectedOrder.status === "In Transit"
                      ? "bg-purple-100 text-purple-700"
                      : selectedOrder.status === "Completed"
                      ? "bg-emerald-100 text-emerald-700"
                      : "bg-blue-100 text-blue-700"
                  }`}
                >
                  {selectedOrder.status}
                </span>
              </div>
              <button
                type="button"
                onClick={() => setSelectedOrder(null)}
                className="text-gray-400 hover:text-gray-600 cursor-pointer"
              >
                <X size={20} />
              </button>
            </div>

            <div className="space-y-4 my-5 text-sm">
              <div className="flex items-center gap-3 p-3 bg-gray-50 rounded-xl">
                <img
                  src={produceBadges[selectedOrder.cargo_type] || produceBadges.Default}
                  alt={selectedOrder.cargo_type}
                  className="w-14 h-14 rounded-xl object-cover border"
                />
                <div>
                  <h4 className="font-bold text-base text-gray-900">
                    {selectedOrder.cargo_type} ({selectedOrder.weight_kg} kg)
                  </h4>
                  <p className="text-xs text-gray-500">
                    {selectedOrder.quantity || 4} {selectedOrder.unit || "Bags"} • Fresh Produce
                  </p>
                </div>
              </div>

              <div className="space-y-2 text-xs">
                <div className="flex justify-between py-1.5 border-b">
                  <span className="text-gray-500">Pickup Location:</span>
                  <span className="font-bold text-gray-900">{selectedOrder.pickup_location}</span>
                </div>
                <div className="flex justify-between py-1.5 border-b">
                  <span className="text-gray-500">Destination Location:</span>
                  <span className="font-bold text-gray-900">{selectedOrder.destination_location}</span>
                </div>
                <div className="flex justify-between py-1.5 border-b">
                  <span className="text-gray-500">Agreed Freight Price:</span>
                  <span className="font-black text-green-800 text-sm">
                    LKR {Number(selectedOrder.price_lkr || 8500).toLocaleString()}
                  </span>
                </div>
              </div>

              {/* Driver Details Card inside Modal */}
              <div className="p-4 bg-green-50/70 border border-green-200 rounded-2xl flex items-center justify-between">
                <div>
                  <p className="text-[10px] font-bold uppercase text-green-800">
                    Assigned Driver
                  </p>
                  <p className="font-bold text-gray-900 text-sm mt-0.5">
                    {selectedOrder.driver_name || "Suresh Kumaran"}
                  </p>
                  <p className="text-xs text-gray-600">
                    {selectedOrder.vehicle_plate || "WP NC-4587"} • {selectedOrder.vehicle_type || "Lorry"}
                  </p>
                </div>

                <a
                  href={`tel:${selectedOrder.driver_phone || "0771234567"}`}
                  className="bg-green-700 hover:bg-green-800 text-white p-2.5 rounded-xl shadow-xs flex items-center gap-1.5 text-xs font-bold"
                >
                  <Phone size={15} />
                  <span>Call Driver</span>
                </a>
              </div>
            </div>

            <div className="flex justify-end gap-3 pt-3 border-t">
              <button
                type="button"
                onClick={() => setSelectedOrder(null)}
                className="px-5 py-2.5 border border-gray-300 rounded-xl text-xs font-bold text-gray-700 hover:bg-gray-50"
              >
                Close
              </button>
              {selectedOrder.status === "In Transit" && (
                <Link
                  to={`/farmer/tracking?order=${selectedOrder.order_code || selectedOrder.id}`}
                  className="bg-green-700 hover:bg-green-800 text-white px-5 py-2.5 rounded-xl text-xs font-bold flex items-center gap-1.5 shadow-xs"
                >
                  <Truck size={15} />
                  <span>Track on Map</span>
                </Link>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

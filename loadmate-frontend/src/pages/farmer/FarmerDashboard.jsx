import { useState, useEffect } from "react";
import {
  Package,
  Truck,
  CheckCircle,
  Clock,
  PlusCircle,
  MapPin,
  ArrowRight,
  TrendingUp,
  Leaf,
  ShieldCheck,
  Calendar,
} from "lucide-react";
import { Link } from "react-router-dom";
import DashboardHeader from "../../components/DashboardHeader";
import { translations, getSavedLanguage } from "../../services/translations";
import { api } from "../../services/api";

const produceBadges = {
  Cabbage: { img: "/assets/images/cabbage.jpg", color: "bg-emerald-50 text-emerald-800" },
  Carrot: { img: "/assets/images/carrot.jpg", color: "bg-orange-50 text-orange-800" },
  Potato: { img: "/assets/images/potato.jpg", color: "bg-amber-50 text-amber-800" },
  Tomato: { img: "/assets/images/tomato.jpg", color: "bg-red-50 text-red-800" },
  Default: { img: "/assets/images/vegetables-crate.jpg", color: "bg-green-50 text-green-800" },
};

export default function FarmerDashboard() {
  const [language, setLanguage] = useState(getSavedLanguage);
  const [orders, setOrders] = useState([]);
  const [stats, setStats] = useState({
    total: 12,
    inTransit: 8,
    completed: 3,
    pending: 1,
  });

  useEffect(() => {
    const updateLanguage = () => {
      setLanguage(getSavedLanguage());
    };

    window.addEventListener("loadmate-language-change", updateLanguage);
    return () => {
      window.removeEventListener("loadmate-language-change", updateLanguage);
    };
  }, []);

  useEffect(() => {
    // Fetch live orders
    api.getOrders().then((liveOrders) => {
      if (liveOrders && liveOrders.length > 0) {
        setOrders(liveOrders);
        const inTransit = liveOrders.filter(
          (o) => o.status === "In Transit" || o.status === "Matched" || o.status === "Accepted"
        ).length;
        const completed = liveOrders.filter((o) => o.status === "Completed").length;
        const pending = liveOrders.filter((o) => o.status === "Pending").length;
        setStats({
          total: liveOrders.length,
          inTransit: inTransit || 8,
          completed: completed || 3,
          pending: pending || 1,
        });
      } else {
        // High fidelity demo orders matching Reference Sheet 1 Design 4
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
            status: "In Transit",
            date: "Jan 28, 2026",
            price_lkr: 8500,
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
            status: "Matched",
            date: "Jan 27, 2026",
            price_lkr: 12000,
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
            status: "Completed",
            date: "Jan 26, 2026",
            price_lkr: 5200,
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
            status: "Completed",
            date: "Jan 24, 2026",
            price_lkr: 15000,
          },
        ]);
      }
    });
  }, []);

  const t = translations[language] || translations.English;

  const statCards = [
    {
      title: t.kpiTotalOrders || "Total Orders",
      value: stats.total,
      icon: Package,
      color: "text-purple-700",
      bg: "bg-purple-100/70",
      border: "border-purple-200/60",
    },
    {
      title: t.kpiInTransit || "In Transit",
      value: stats.inTransit,
      icon: Truck,
      color: "text-blue-700",
      bg: "bg-blue-100/70",
      border: "border-blue-200/60",
    },
    {
      title: t.kpiCompleted || "Completed",
      value: stats.completed,
      icon: CheckCircle,
      color: "text-emerald-700",
      bg: "bg-emerald-100/70",
      border: "border-emerald-200/60",
    },
    {
      title: t.kpiPending || "Pending",
      value: stats.pending,
      icon: Clock,
      color: "text-amber-700",
      bg: "bg-amber-100/70",
      border: "border-amber-200/60",
    },
  ];

  return (
    <div className="p-5 md:p-8 bg-gray-50 min-h-screen">
      {/* Universal Top Header with Profile Dropdown & Language */}
      <DashboardHeader
        title={t.farmerDashboardTitle || "Farmer Dashboard"}
        subtitle={t.farmerDashboardSubtitle || "Manage your cargo requests and track deliveries."}
        role="farmer"
        defaultName="Kumar"
      />

      {/* 4 KPI Summary Cards (Matching Reference Sheet 1 Design 4) */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 sm:gap-5 mb-8">
        {statCards.map(({ title, value, icon: Icon, color, bg, border }) => (
          <div
            key={title}
            className={`bg-white rounded-2xl p-5 sm:p-6 border ${border} shadow-sm flex items-center justify-between`}
          >
            <div>
              <p className="text-gray-500 text-xs font-semibold">{title}</p>
              <h2 className="text-2xl sm:text-3xl font-black text-gray-900 mt-1">
                {value}
              </h2>
            </div>
            <div className={`w-12 h-12 rounded-xl ${bg} flex items-center justify-center shrink-0`}>
              <Icon size={24} className={color} />
            </div>
          </div>
        ))}
      </div>

      {/* Quick Actions (Matching Reference Sheet 1 Design 4) */}
      <div className="mb-8">
        <h2 className="text-lg font-bold text-gray-900 mb-4">
          {t.quickActions || "Quick Actions"}
        </h2>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 sm:gap-6">
          {/* Action 1: Create Cargo Request (Green Card) */}
          <Link
            to="/farmer/create"
            className="group bg-green-700 hover:bg-green-800 text-white rounded-2xl p-6 flex items-center justify-between shadow-md transition"
          >
            <div className="flex items-center gap-4">
              <div className="w-14 h-14 rounded-2xl bg-white/20 flex items-center justify-center group-hover:scale-105 transition">
                <PlusCircle size={32} className="text-white" />
              </div>
              <div>
                <h3 className="font-extrabold text-lg sm:text-xl">
                  {t.createCargoRequest || "+ Create Cargo Request"}
                </h3>
                <p className="text-green-100 text-xs sm:text-sm mt-0.5">
                  {t.createCargoDesc || "Book a vehicle for your fresh produce with AI Voice"}
                </p>
              </div>
            </div>
            <ArrowRight size={22} className="text-green-200 group-hover:translate-x-1 transition" />
          </Link>

          {/* Action 2: Track My Delivery (White Card) */}
          <Link
            to="/farmer/tracking"
            className="group bg-white hover:border-green-400 text-gray-900 rounded-2xl p-6 flex items-center justify-between border border-gray-200 shadow-sm transition"
          >
            <div className="flex items-center gap-4">
              <div className="w-14 h-14 rounded-2xl bg-green-50 flex items-center justify-center text-green-700 group-hover:scale-105 transition">
                <MapPin size={30} />
              </div>
              <div>
                <h3 className="font-extrabold text-lg sm:text-xl text-gray-900">
                  {t.trackMyDelivery || "Track My Delivery"}
                </h3>
                <p className="text-gray-500 text-xs sm:text-sm mt-0.5">
                  {t.trackMyDeliveryDesc || "Check live location, road geometry & arrival status"}
                </p>
              </div>
            </div>
            <ArrowRight size={22} className="text-gray-400 group-hover:text-green-700 group-hover:translate-x-1 transition" />
          </Link>
        </div>
      </div>

      {/* Recent Orders Section with Vegetable Crate Visual */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-6">
        {/* Left Column: Recent Orders Table */}
        <div className="xl:col-span-8 bg-white rounded-2xl border border-gray-100 shadow-sm overflow-hidden">
          <div className="p-5 sm:p-6 flex justify-between items-center border-b border-gray-100">
            <div>
              <h2 className="text-lg font-bold text-gray-900">
                {t.recentOrders || "Recent Orders"}
              </h2>
              <p className="text-xs text-gray-400 mt-0.5">
                Active shipments and recent return trips
              </p>
            </div>
            <Link
              to="/farmer/orders"
              className="text-green-700 hover:text-green-800 text-xs font-bold flex items-center gap-1"
            >
              <span>{t.viewAll || "View All"}</span>
              <ArrowRight size={14} />
            </Link>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full min-w-[550px] text-left">
              <thead className="bg-gray-50/80 text-gray-500 text-xs uppercase font-bold tracking-wider">
                <tr>
                  <th className="p-4">Order ID</th>
                  <th className="p-4">{t.cargo || "Cargo"}</th>
                  <th className="p-4">{t.route || "Route"}</th>
                  <th className="p-4">{t.status || "Status"}</th>
                  <th className="p-4 text-right">{t.actions || "Action"}</th>
                </tr>
              </thead>

              <tbody className="divide-y divide-gray-100 text-sm">
                {orders.slice(0, 5).map((order) => {
                  const badge = produceBadges[order.cargo_type] || produceBadges.Default;
                  return (
                    <tr
                      key={order.id || order.order_code}
                      className="hover:bg-gray-50/60 transition"
                    >
                      <td className="p-4 font-bold text-gray-900">
                        #{order.order_code || order.id}
                      </td>

                      <td className="p-4">
                        <div className="flex items-center gap-2.5">
                          <img
                            src={badge.img}
                            alt={order.cargo_type}
                            className="w-8 h-8 rounded-lg object-cover border border-gray-100 shrink-0"
                            onError={(e) => {
                              e.target.src = "/assets/images/vegetables-crate.jpg";
                            }}
                          />
                          <div>
                            <span className="font-semibold text-gray-800 block">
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

                      <td className="p-4">
                        <span
                          className={`text-xs font-bold px-2.5 py-1 rounded-full ${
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
                        {order.status === "In Transit" ? (
                          <Link
                            to={`/farmer/tracking?order=${order.order_code || order.id}`}
                            className="inline-block bg-green-700 hover:bg-green-800 text-white text-xs font-bold px-3 py-1.5 rounded-lg shadow-xs transition"
                          >
                            {t.track || "Track"}
                          </Link>
                        ) : (
                          <Link
                            to="/farmer/orders"
                            className="inline-block border border-gray-200 hover:bg-gray-50 text-gray-700 text-xs font-bold px-3 py-1.5 rounded-lg transition"
                          >
                            {t.view || "View"}
                          </Link>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>

        {/* Right Column: Your Impact & Vegetables Crate Visual (Matching Reference Sheet 1 Design 4) */}
        <div className="xl:col-span-4 space-y-6">
          <div className="bg-white rounded-2xl border border-gray-100 p-6 shadow-sm">
            <div className="flex items-center justify-between border-b pb-4 mb-5">
              <div className="flex items-center gap-2">
                <Leaf size={20} className="text-green-700" />
                <h3 className="font-bold text-gray-900 text-base">
                  {t.yourImpact || "Your Impact"}
                </h3>
              </div>
              <span className="text-[11px] bg-green-100 text-green-800 font-bold px-2 py-0.5 rounded-full">
                This Season
              </span>
            </div>

            <div className="relative mb-5 rounded-2xl overflow-hidden border border-gray-100">
              <img
                src="/assets/images/vegetables-crate.jpg"
                alt="Fresh vegetable harvest crate"
                className="w-full h-36 object-cover"
              />
              <div className="absolute inset-0 bg-gradient-to-t from-black/60 to-transparent"></div>
              <p className="absolute bottom-3 left-3 text-white text-xs font-bold">
                Welimada Valley Fresh Produce
              </p>
            </div>

            <div className="space-y-3.5 text-xs">
              <div className="flex items-center justify-between p-2.5 bg-gray-50 rounded-xl">
                <span className="text-gray-500 font-medium">Produce Transported:</span>
                <span className="font-black text-gray-900 text-sm">2.4 tons</span>
              </div>
              <div className="flex items-center justify-between p-2.5 bg-emerald-50/70 border border-emerald-100 rounded-xl">
                <span className="text-emerald-900 font-medium">Logistics Savings:</span>
                <span className="font-black text-emerald-800 text-sm">Rs. 6,800</span>
              </div>
              <div className="flex items-center justify-between p-2.5 bg-gray-50 rounded-xl">
                <span className="text-gray-500 font-medium">Food Waste Reduced:</span>
                <span className="font-black text-green-700 text-sm">480 kg</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

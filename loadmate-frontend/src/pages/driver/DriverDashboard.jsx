import { useState, useEffect } from "react";
import { Link } from "react-router-dom";
import {
  Truck,
  Package,
  MapPin,
  CheckCircle,
  Clock,
  Wallet,
  Navigation,
  Phone,
  ArrowRight,
  ShieldCheck,
  Briefcase,
  Sliders,
  Sparkles,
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

export default function DriverDashboard() {
  const [language, setLanguage] = useState(getSavedLanguage);
  const [online, setOnline] = useState(true);
  const [requests, setRequests] = useState([]);
  const [driverCapacity, setDriverCapacity] = useState({
    current: 1200,
    max: 3000,
    vehicleNumber: "WP NC-4587",
    vehicleType: "Lorry (3 Ton)",
    returnRoute: "Colombo → Kandy",
  });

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
        setRequests(
          data.map((o) => ({
            id: o.order_code || o.id,
            cargo: o.cargo_type || "Cabbage",
            weight: `${o.weight_kg || 100} kg`,
            weightNumber: o.weight_kg || 100,
            pickup: o.pickup_location || "Welimada",
            destination: o.destination_location || "Peliyagoda",
            payment: o.price_lkr ? Math.round(o.price_lkr * 0.95) : 8500,
            status: o.status === "Pending" ? "Available" : o.status,
            deadline: o.delivery_deadline || "Today, 6:00 PM",
            distance: o.distance_km || 128,
          }))
        );
      } else {
        setRequests([
          {
            id: "LM1024",
            cargo: "Cabbage",
            weight: "100 kg",
            weightNumber: 100,
            pickup: "Welimada",
            destination: "Peliyagoda",
            payment: 8500,
            status: "In Transit",
            deadline: "Today, 6:00 PM",
            distance: 128,
          },
          {
            id: "LM1023",
            cargo: "Carrot",
            weight: "200 kg",
            weightNumber: 200,
            pickup: "Nuwara Eliya",
            destination: "Colombo",
            payment: 12000,
            status: "Available",
            deadline: "Tomorrow, 10:00 AM",
            distance: 162,
          },
          {
            id: "LM1022",
            cargo: "Potato",
            weight: "300 kg",
            weightNumber: 300,
            pickup: "Bandarawela",
            destination: "Colombo",
            payment: 15000,
            status: "Available",
            deadline: "Tomorrow, 4:00 PM",
            distance: 176,
          },
        ]);
      }
    });
  }, []);

  const handleAccept = async (id) => {
    const target = requests.find((r) => r.id === id);
    if (target) {
      await api.driverAction(id, "d-1", "accept");
      setRequests((prev) =>
        prev.map((r) => (r.id === id ? { ...r, status: "Accepted" } : r))
      );
      setDriverCapacity((prev) => ({
        ...prev,
        current: Math.max(0, prev.current - target.weightNumber),
      }));
    }
  };

  const handleReject = async (id) => {
    await api.driverAction(id, "d-1", "reject");
    setRequests((prev) => prev.filter((r) => r.id !== id));
  };

  const completedCount = requests.filter((r) => r.status === "Completed").length + 18;
  const ongoingCount = requests.filter(
    (r) => r.status === "Accepted" || r.status === "In Transit"
  ).length || 3;
  const availableCount = requests.filter(
    (r) => r.status === "Available" || r.status === "Pending"
  ).length || 6;
  const totalEarnings = 32500;

  return (
    <div className="p-5 md:p-8 bg-gray-50 min-h-screen">
      {/* Top Header with Suresh Kumaran and Online Status */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 mb-8">
        <div>
          <h1 className="text-3xl font-black text-gray-900 tracking-tight">
            {t.driverDashboardTitle || "Driver Dashboard"}
          </h1>
          <p className="text-gray-500 text-sm mt-1">
            Welcome back, <span className="font-bold text-gray-800">Suresh Kumaran</span>! Manage your return trips and cargo deliveries.
          </p>
        </div>

        <div className="flex items-center gap-3 self-end sm:self-auto">
          {/* Online / Offline Toggle Pill (Matching Reference Sheet 1 Design 7 & Sheet 2 Design 9) */}
          <button
            type="button"
            onClick={() => setOnline(!online)}
            className={`flex items-center gap-2 px-4 py-2 rounded-xl text-xs font-bold transition shadow-xs cursor-pointer ${
              online
                ? "bg-green-100 text-green-900 border border-green-300"
                : "bg-gray-200 text-gray-700 border border-gray-300"
            }`}
          >
            <span
              className={`w-2.5 h-2.5 rounded-full ${
                online ? "bg-green-600 animate-pulse" : "bg-gray-400"
              }`}
            ></span>
            <span>{online ? t.online || "Online" : t.offline || "Offline"}</span>
          </button>
        </div>
      </div>

      {/* 4 KPI Summary Cards (Matching Reference Sheet 1 Design 7 & Sheet 2 Design 9) */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 sm:gap-5 mb-8">
        <div className="bg-white rounded-2xl p-5 border border-purple-100 shadow-sm flex items-center justify-between">
          <div>
            <p className="text-xs font-semibold text-gray-500">{t.kpiAvailableJobs || "Available Jobs"}</p>
            <h2 className="text-2xl sm:text-3xl font-black text-gray-900 mt-1">
              {availableCount}
            </h2>
          </div>
          <div className="w-12 h-12 rounded-xl bg-purple-50 text-purple-700 flex items-center justify-center">
            <Package size={24} />
          </div>
        </div>

        <div className="bg-white rounded-2xl p-5 border border-blue-100 shadow-sm flex items-center justify-between">
          <div>
            <p className="text-xs font-semibold text-gray-500">{t.kpiOngoing || "Ongoing"}</p>
            <h2 className="text-2xl sm:text-3xl font-black text-gray-900 mt-1">
              {ongoingCount}
            </h2>
          </div>
          <div className="w-12 h-12 rounded-xl bg-blue-50 text-blue-700 flex items-center justify-center">
            <Truck size={24} />
          </div>
        </div>

        <div className="bg-white rounded-2xl p-5 border border-emerald-100 shadow-sm flex items-center justify-between">
          <div>
            <p className="text-xs font-semibold text-gray-500">{t.kpiCompleted || "Completed"}</p>
            <h2 className="text-2xl sm:text-3xl font-black text-gray-900 mt-1">
              {completedCount}
            </h2>
          </div>
          <div className="w-12 h-12 rounded-xl bg-emerald-50 text-emerald-700 flex items-center justify-center">
            <CheckCircle size={24} />
          </div>
        </div>

        <div className="bg-white rounded-2xl p-5 border border-amber-100 shadow-sm flex items-center justify-between">
          <div>
            <p className="text-xs font-semibold text-gray-500">{t.kpiTotalEarnings || "Total Earnings"}</p>
            <h2 className="text-2xl sm:text-3xl font-black text-gray-900 mt-1">
              LKR {totalEarnings.toLocaleString()}
            </h2>
          </div>
          <div className="w-12 h-12 rounded-xl bg-amber-50 text-amber-700 flex items-center justify-center">
            <Wallet size={24} />
          </div>
        </div>
      </div>

      {/* Quick Actions (Matching Reference Sheet 1 Design 7) */}
      <div className="mb-8">
        <h2 className="text-lg font-bold text-gray-900 mb-4">{t.quickActions || "Quick Actions"}</h2>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 sm:gap-6">
          <Link
            to="/driver/jobs"
            className="group bg-green-50 hover:bg-green-100/70 border border-green-200 text-green-900 rounded-2xl p-6 flex items-center justify-between shadow-xs transition"
          >
            <div className="flex items-center gap-4">
              <div className="w-14 h-14 rounded-2xl bg-green-700 text-white flex items-center justify-center group-hover:scale-105 transition">
                <Briefcase size={28} />
              </div>
              <div>
                <h3 className="font-extrabold text-lg text-green-950">
                  {t.viewAvailableJobs || "View Available Jobs"}
                </h3>
                <p className="text-green-800 text-xs sm:text-sm mt-0.5">
                  {t.viewAvailableJobsDesc || "Find new cargo requests along your route"}
                </p>
              </div>
            </div>
            <ArrowRight size={20} className="text-green-700 group-hover:translate-x-1 transition" />
          </Link>

          <Link
            to="/driver/vehicle"
            className="group bg-white hover:border-green-400 border border-gray-200 text-gray-900 rounded-2xl p-6 flex items-center justify-between shadow-xs transition"
          >
            <div className="flex items-center gap-4">
              <div className="w-14 h-14 rounded-2xl bg-blue-50 text-blue-700 flex items-center justify-center group-hover:scale-105 transition">
                <Sliders size={28} />
              </div>
              <div>
                <h3 className="font-extrabold text-lg text-gray-900">
                  {t.updateVehicle || "Update Vehicle"}
                </h3>
                <p className="text-gray-500 text-xs sm:text-sm mt-0.5">
                  {t.updateVehicleDesc || "Manage vehicle specs & available capacity"}
                </p>
              </div>
            </div>
            <ArrowRight size={20} className="text-gray-400 group-hover:text-green-700 group-hover:translate-x-1 transition" />
          </Link>
        </div>
      </div>

      {/* Ongoing Delivery Card & Truck Details (Matching Reference Sheet 1 Design 7 & Sheet 2 Design 9) */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-6 mb-8">
        {/* Ongoing Delivery Card */}
        <div className="xl:col-span-8 bg-white rounded-3xl border border-gray-100 p-6 sm:p-7 shadow-sm space-y-5">
          <div className="flex items-center justify-between border-b pb-4">
            <div className="flex items-center gap-2.5">
              <Truck size={22} className="text-green-700" />
              <h3 className="font-bold text-gray-900 text-lg">
                {t.ongoingDelivery || "Ongoing Delivery"}
              </h3>
            </div>
            <span className="text-xs font-bold bg-purple-100 text-purple-700 px-3 py-1 rounded-full">
              In Transit
            </span>
          </div>

          <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 p-4 bg-gray-50 rounded-2xl border border-gray-100">
            <div className="flex items-center gap-4">
              <img
                src="/assets/images/cabbage.jpg"
                alt="Cabbage"
                className="w-16 h-16 rounded-xl object-cover border"
              />
              <div>
                <h4 className="font-black text-gray-900 text-base">
                  Cabbage (100 kg)
                </h4>
                <div className="flex items-center gap-1.5 text-xs text-gray-500 mt-1">
                  <span>Welimada</span>
                  <span>→</span>
                  <span className="font-bold text-gray-700">Peliyagoda</span>
                </div>
              </div>
            </div>

            <Link
              to="/farmer/tracking?order=LM1024"
              className="bg-green-700 hover:bg-green-800 text-white font-bold text-xs px-5 py-2.5 rounded-xl shadow-xs transition"
            >
              {t.track || "Track"}
            </Link>
          </div>

          {/* Vehicle Capacity Snapshot */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 pt-2">
            <div className="p-4 bg-green-50/70 border border-green-200 rounded-2xl">
              <p className="text-[10px] font-bold uppercase text-green-800">
                Vehicle In Service
              </p>
              <p className="font-black text-gray-900 text-sm mt-0.5">
                {driverCapacity.vehicleType} • {driverCapacity.vehicleNumber}
              </p>
              <p className="text-xs text-green-700 font-semibold mt-1">
                Available Spare Capacity: {driverCapacity.current} kg
              </p>
            </div>

            <div className="p-4 bg-emerald-50/70 border border-emerald-200 rounded-2xl">
              <p className="text-[10px] font-bold uppercase text-emerald-800">
                {t.returnRoute || "Registered Return Route"}
              </p>
              <p className="font-black text-gray-900 text-sm mt-0.5">
                Peliyagoda → Kandy
              </p>
              <p className="text-xs text-emerald-700 font-semibold mt-1">
                Today, 8:00 PM • Empty / Available
              </p>
            </div>
          </div>
        </div>

        {/* Right Truck Photo Banner */}
        <div className="xl:col-span-4 bg-white rounded-3xl border border-gray-100 p-6 shadow-sm flex flex-col justify-between">
          <div>
            <div className="relative rounded-2xl overflow-hidden mb-4 border border-gray-100">
              <img
                src="/assets/images/white-truck.jpg"
                alt="Cargo Truck"
                className="w-full h-40 object-cover"
              />
              <span className="absolute top-3 right-3 bg-green-600 text-white text-[10px] font-bold px-2.5 py-0.5 rounded-full">
                Ready for Return Cargo
              </span>
            </div>

            <h4 className="font-extrabold text-base text-gray-900">
              Corridor Freight Matching
            </h4>
            <p className="text-xs text-gray-500 mt-1 leading-relaxed">
              Accept verified produce orders along your return route from Colombo back to the Central Highlands.
            </p>
          </div>

          <Link
            to="/driver/jobs"
            className="w-full mt-4 bg-green-700 hover:bg-green-800 text-white font-bold py-3 rounded-xl text-xs flex items-center justify-center gap-1.5 transition shadow-xs"
          >
            <span>Browse 4 New Requests</span>
            <ArrowRight size={14} />
          </Link>
        </div>
      </div>
    </div>
  );
}

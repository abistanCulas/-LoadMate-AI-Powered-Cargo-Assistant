import { useState, useEffect } from "react";
import {
  Users,
  Truck,
  Package,
  CheckCircle,
  Clock,
  MapPin,
  TrendingUp,
  ShieldCheck,
  DollarSign,
  AlertTriangle,
  ArrowRight,
  Filter,
} from "lucide-react";
import {
  ResponsiveContainer,
  LineChart,
  Line,
  XAxis,
  YAxis,
  Tooltip,
  PieChart,
  Pie,
  Cell,
  Legend,
} from "recharts";
import DashboardHeader from "../../components/DashboardHeader";
import { translations, getSavedLanguage } from "../../services/translations";
import { api } from "../../services/api";

const weeklyTrendData = [
  { day: "Mon", orders: 18, matches: 15 },
  { day: "Tue", orders: 25, matches: 22 },
  { day: "Wed", orders: 22, matches: 20 },
  { day: "Thu", orders: 34, matches: 30 },
  { day: "Fri", orders: 42, matches: 38 },
  { day: "Sat", orders: 39, matches: 35 },
  { day: "Sun", orders: 28, matches: 26 },
];

const statusBreakdownData = [
  { name: "Completed", value: 65, color: "#16a34a" },
  { name: "In Transit", value: 17, color: "#9333ea" },
  { name: "Pending", value: 12, color: "#f59e0b" },
  { name: "Cancelled", value: 6, color: "#ef4444" },
];

export default function AdminDashboard() {
  const [language, setLanguage] = useState(getSavedLanguage);
  const [metrics, setMetrics] = useState({
    total_users: 245,
    total_farmers: 128,
    total_drivers: 64,
    total_orders: 342,
    completed_deliveries: 276,
    revenue_lkr: 456200,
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
    api.getAdminMetrics().then((data) => {
      if (data) setMetrics((prev) => ({ ...prev, ...data }));
    });
  }, []);

  return (
    <div className="p-5 md:p-8 bg-gray-50 min-h-screen">
      <DashboardHeader
        title={t.adminDashboardTitle || "Admin Dashboard"}
        subtitle={t.adminDashboardSubtitle || "Platform Overview & Nationwide Logistics Operations."}
        role="admin"
        defaultName="Admin"
      />

      {/* Timeframe Selector Bar */}
      <div className="flex items-center justify-between mb-6">
        <h2 className="text-xl font-bold text-gray-900">
          System Overview & Operations
        </h2>
        <select className="bg-white border border-gray-200 rounded-xl px-3.5 py-1.5 text-xs font-bold text-gray-700 shadow-xs outline-none">
          <option>Last 7 Days</option>
          <option>Last 30 Days</option>
          <option>This Season</option>
        </select>
      </div>

      {/* 4 KPI Summary Cards (Matching Reference Sheet 2 Design 10 & Sheet 3 Design 7) */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 sm:gap-5 mb-8">
        <div className="bg-white rounded-2xl p-5 border border-purple-100 shadow-sm flex items-center justify-between">
          <div>
            <p className="text-xs font-semibold text-gray-500">
              {t.totalUsers || "Total Users"}
            </p>
            <h2 className="text-2xl sm:text-3xl font-black text-gray-900 mt-1">
              {metrics.total_users || 245}
            </h2>
            <span className="text-[11px] font-bold text-green-700 bg-green-50 px-2 py-0.5 rounded-md mt-1 inline-block">
              +12% this week
            </span>
          </div>
          <div className="w-12 h-12 rounded-xl bg-purple-50 text-purple-700 flex items-center justify-center">
            <Users size={24} />
          </div>
        </div>

        <div className="bg-white rounded-2xl p-5 border border-blue-100 shadow-sm flex items-center justify-between">
          <div>
            <p className="text-xs font-semibold text-gray-500">
              Total Cargo Orders
            </p>
            <h2 className="text-2xl sm:text-3xl font-black text-gray-900 mt-1">
              {metrics.total_orders || 128}
            </h2>
            <span className="text-[11px] font-bold text-green-700 bg-green-50 px-2 py-0.5 rounded-md mt-1 inline-block">
              +18% volume
            </span>
          </div>
          <div className="w-12 h-12 rounded-xl bg-blue-50 text-blue-700 flex items-center justify-center">
            <Package size={24} />
          </div>
        </div>

        <div className="bg-white rounded-2xl p-5 border border-emerald-100 shadow-sm flex items-center justify-between">
          <div>
            <p className="text-xs font-semibold text-gray-500">
              {t.successfulMatches || "Successful Matches"}
            </p>
            <h2 className="text-2xl sm:text-3xl font-black text-gray-900 mt-1">
              {metrics.completed_deliveries || 112}
            </h2>
            <span className="text-[11px] font-bold text-green-700 bg-green-50 px-2 py-0.5 rounded-md mt-1 inline-block">
              92% match rate
            </span>
          </div>
          <div className="w-12 h-12 rounded-xl bg-emerald-50 text-emerald-700 flex items-center justify-center">
            <CheckCircle size={24} />
          </div>
        </div>

        <div className="bg-white rounded-2xl p-5 border border-amber-100 shadow-sm flex items-center justify-between">
          <div>
            <p className="text-xs font-semibold text-gray-500">
              {t.totalRevenue || "Total Revenue"}
            </p>
            <h2 className="text-2xl sm:text-3xl font-black text-gray-900 mt-1">
              LKR {Number(metrics.revenue_lkr || 456200).toLocaleString()}
            </h2>
            <span className="text-[11px] font-bold text-green-700 bg-green-50 px-2 py-0.5 rounded-md mt-1 inline-block">
              +20% vs target
            </span>
          </div>
          <div className="w-12 h-12 rounded-xl bg-amber-50 text-amber-700 flex items-center justify-center">
            <TrendingUp size={24} />
          </div>
        </div>
      </div>

      {/* Analytics Charts Grid (Recharts Line Chart & Donut Chart matching UI Reference Sheet 2 Design 10 & Sheet 3 Design 7) */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 mb-8">
        {/* Left Column (8 cols): Orders Trend Line Chart */}
        <div className="lg:col-span-8 bg-white rounded-3xl border border-gray-100 p-6 shadow-sm">
          <div className="flex items-center justify-between border-b pb-4 mb-4">
            <div>
              <h3 className="font-bold text-gray-900 text-lg">
                {t.ordersTrend || "Orders Trend (Last 7 Days)"}
              </h3>
              <p className="text-xs text-gray-400">
                Daily cargo volume vs successful return-trip vehicle matches
              </p>
            </div>
            <div className="flex items-center gap-4 text-xs font-bold">
              <span className="flex items-center gap-1.5 text-green-700">
                <span className="w-3 h-3 rounded-full bg-green-600"></span>
                <span>Orders</span>
              </span>
              <span className="flex items-center gap-1.5 text-blue-700">
                <span className="w-3 h-3 rounded-full bg-blue-600"></span>
                <span>Matches</span>
              </span>
            </div>
          </div>

          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={weeklyTrendData}>
                <XAxis dataKey="day" stroke="#9ca3af" fontSize={12} />
                <YAxis stroke="#9ca3af" fontSize={12} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#ffffff",
                    borderRadius: "12px",
                    border: "1px solid #f3f4f6",
                    boxShadow: "0 10px 15px -3px rgba(0, 0, 0, 0.1)",
                  }}
                />
                <Line
                  type="monotone"
                  dataKey="orders"
                  stroke="#16a34a"
                  strokeWidth={3}
                  dot={{ r: 4, fill: "#16a34a" }}
                />
                <Line
                  type="monotone"
                  dataKey="matches"
                  stroke="#2563eb"
                  strokeWidth={3}
                  dot={{ r: 4, fill: "#2563eb" }}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Right Column (4 cols): Order Status Donut Chart */}
        <div className="lg:col-span-4 bg-white rounded-3xl border border-gray-100 p-6 shadow-sm flex flex-col justify-between">
          <div className="border-b pb-4 mb-2">
            <h3 className="font-bold text-gray-900 text-lg">
              {t.orderStatusDonut || "Order Status Breakdown"}
            </h3>
            <p className="text-xs text-gray-400">Distribution across active corridor jobs</p>
          </div>

          <div className="h-52 w-full relative">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={statusBreakdownData}
                  cx="50%"
                  cy="50%"
                  innerRadius={50}
                  outerRadius={75}
                  paddingAngle={5}
                  dataKey="value"
                >
                  {statusBreakdownData.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={entry.color} />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
            <div className="absolute inset-0 flex flex-col items-center justify-center pointer-events-none">
              <span className="text-2xl font-black text-gray-900">128</span>
              <span className="text-[10px] font-bold uppercase text-gray-400">Total</span>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-2 text-xs pt-2">
            {statusBreakdownData.map((item) => (
              <div key={item.name} className="flex items-center gap-2">
                <span className="w-2.5 h-2.5 rounded-full" style={{ backgroundColor: item.color }}></span>
                <span className="text-gray-600 font-medium">{item.name}</span>
                <span className="font-bold text-gray-900 ml-auto">{item.value}%</span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Recent System Activities (Matching Reference Sheet 2 Design 10 & Sheet 3 Design 7) */}
      <div className="bg-white rounded-3xl border border-gray-100 p-6 sm:p-7 shadow-sm">
        <div className="flex items-center justify-between border-b pb-4 mb-4">
          <h3 className="font-bold text-gray-900 text-lg">
            {t.recentActivities || "Recent System Activities"}
          </h3>
          <span className="text-xs font-bold text-green-700 bg-green-50 px-3 py-1 rounded-full">
            Real-Time Feed
          </span>
        </div>

        <div className="space-y-4 text-xs">
          <div className="flex items-center justify-between p-3.5 bg-gray-50 rounded-2xl hover:bg-gray-100/70 transition">
            <div className="flex items-center gap-3">
              <div className="w-8 h-8 rounded-xl bg-blue-100 text-blue-800 flex items-center justify-center font-bold">
                <Truck size={16} />
              </div>
              <div>
                <p className="font-bold text-gray-900 text-sm">
                  Order #LM1024 matched with Driver Suresh Kumaran
                </p>
                <p className="text-gray-500 text-xs">
                  Cabbage 100 kg • Welimada → Peliyagoda corridor
                </p>
              </div>
            </div>
            <span className="text-gray-400 font-medium">5 min ago</span>
          </div>

          <div className="flex items-center justify-between p-3.5 bg-gray-50 rounded-2xl hover:bg-gray-100/70 transition">
            <div className="flex items-center gap-3">
              <div className="w-8 h-8 rounded-xl bg-green-100 text-green-800 flex items-center justify-center font-bold">
                <Users size={16} />
              </div>
              <div>
                <p className="font-bold text-gray-900 text-sm">
                  New farmer registered: Selvam Kumar (Welimada Farm)
                </p>
                <p className="text-gray-500 text-xs">
                  4.5 Acres farm certified for upcountry vegetable supply
                </p>
              </div>
            </div>
            <span className="text-gray-400 font-medium">12 min ago</span>
          </div>

          <div className="flex items-center justify-between p-3.5 bg-gray-50 rounded-2xl hover:bg-gray-100/70 transition">
            <div className="flex items-center gap-3">
              <div className="w-8 h-8 rounded-xl bg-emerald-100 text-emerald-800 flex items-center justify-center font-bold">
                <CheckCircle size={16} />
              </div>
              <div>
                <p className="font-bold text-gray-900 text-sm">
                  Order #LM1022 marked Completed & Fare Dispatched
                </p>
                <p className="text-gray-500 text-xs">
                  Potato 300 kg delivered to Kandy • LKR 9,200 collected
                </p>
              </div>
            </div>
            <span className="text-gray-400 font-medium">45 min ago</span>
          </div>
        </div>
      </div>
    </div>
  );
}

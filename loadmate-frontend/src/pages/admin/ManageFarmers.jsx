import { useState, useEffect } from "react";
import {
  Users,
  Search,
  UserCheck,
  UserX,
  MapPin,
  Phone,
  Package,
} from "lucide-react";
import DashboardHeader from "../../components/DashboardHeader";
import { translations, getSavedLanguage } from "../../services/translations";
import { api } from "../../services/api";

export default function ManageFarmers() {
  const [language, setLanguage] = useState(getSavedLanguage);
  const [farmers, setFarmers] = useState([]);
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
    api.getAdminFarmers().then((data) => {
      if (data && data.length > 0) {
        setFarmers(data);
      } else {
        setFarmers([
          {
            id: "F001",
            name: "Kumar Selvam",
            phone: "077 123 4567",
            location: "Welimada",
            orders: 12,
            status: "Active",
          },
          {
            id: "F002",
            name: "Ravi Chandran",
            phone: "071 234 5678",
            location: "Badulla",
            orders: 8,
            status: "Active",
          },
          {
            id: "F003",
            name: "Siva Raman",
            phone: "075 345 6789",
            location: "Nuwara Eliya",
            orders: 5,
            status: "Inactive",
          },
          {
            id: "F004",
            name: "Amal Perera",
            phone: "076 456 7890",
            location: "Bandarawela",
            orders: 15,
            status: "Active",
          },
        ]);
      }
    });
  }, []);

  const toggleStatus = (id) => {
    setFarmers((prev) =>
      prev.map((f) =>
        f.id === id
          ? { ...f, status: f.status === "Active" ? "Inactive" : "Active" }
          : f
      )
    );
  };

  const filtered = farmers.filter(
    (f) =>
      f.name.toLowerCase().includes(search.toLowerCase()) ||
      f.location.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <div className="p-5 md:p-8 bg-gray-50 min-h-screen">
      <DashboardHeader
        title={t.manageFarmersTitle || "Manage Farmers"}
        subtitle="View and verify registered vegetable and crop farmers across Sri Lanka."
        role="admin"
        defaultName="Admin"
      />

      <div className="bg-white rounded-3xl border border-gray-100 p-6 shadow-sm">
        <div className="flex flex-col sm:flex-row items-center justify-between gap-4 mb-6">
          <div className="relative w-full sm:w-80">
            <Search size={16} className="absolute left-3.5 top-3 text-gray-400" />
            <input
              type="text"
              placeholder="Search by name or district..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="w-full pl-9 pr-4 py-2 bg-gray-50 border border-gray-200 rounded-xl text-xs font-semibold focus:outline-none focus:ring-2 focus:ring-green-600 focus:bg-white"
            />
          </div>

          <span className="text-xs font-bold text-gray-500">
            Total Registered: <span className="text-gray-900 font-extrabold">{farmers.length}</span>
          </span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full min-w-[650px] text-left">
            <thead className="bg-gray-50 text-gray-500 text-xs uppercase font-bold tracking-wider">
              <tr>
                <th className="p-4">Farmer ID</th>
                <th className="p-4">Name & Contact</th>
                <th className="p-4">Location</th>
                <th className="p-4">Total Orders</th>
                <th className="p-4">Status</th>
                <th className="p-4 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100 text-sm">
              {filtered.map((f) => (
                <tr key={f.id} className="hover:bg-gray-50/70 transition">
                  <td className="p-4 font-mono font-bold text-gray-900">#{f.id}</td>
                  <td className="p-4">
                    <p className="font-bold text-gray-900">{f.name}</p>
                    <p className="text-xs text-gray-500 flex items-center gap-1 mt-0.5">
                      <Phone size={12} className="text-green-700" />
                      <span>{f.phone}</span>
                    </p>
                  </td>
                  <td className="p-4 text-xs font-semibold text-gray-700">
                    <span className="flex items-center gap-1">
                      <MapPin size={14} className="text-green-700" />
                      <span>{f.location}</span>
                    </span>
                  </td>
                  <td className="p-4 font-bold text-gray-900">{f.orders} requests</td>
                  <td className="p-4">
                    <span
                      className={`text-xs font-bold px-3 py-1 rounded-full ${
                        f.status === "Active"
                          ? "bg-green-100 text-green-700"
                          : "bg-red-100 text-red-700"
                      }`}
                    >
                      {f.status}
                    </span>
                  </td>
                  <td className="p-4 text-right">
                    <button
                      onClick={() => toggleStatus(f.id)}
                      className={`text-xs font-bold px-3 py-1.5 rounded-lg border transition cursor-pointer ${
                        f.status === "Active"
                          ? "border-red-200 text-red-600 hover:bg-red-50"
                          : "border-green-200 text-green-700 hover:bg-green-50"
                      }`}
                    >
                      {f.status === "Active" ? "Suspend" : "Activate"}
                    </button>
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

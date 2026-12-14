import { useState, useEffect } from "react";
import {
  Truck,
  Search,
  UserCheck,
  UserX,
  MapPin,
  Phone,
  Scale,
} from "lucide-react";
import DashboardHeader from "../../components/DashboardHeader";
import { translations, getSavedLanguage } from "../../services/translations";
import { api } from "../../services/api";

export default function ManageDrivers() {
  const [language, setLanguage] = useState(getSavedLanguage);
  const [drivers, setDrivers] = useState([]);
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
    api.getAdminDrivers().then((data) => {
      if (data && data.length > 0) {
        setDrivers(data);
      } else {
        setDrivers([
          {
            id: "D001",
            name: "Suresh Kumaran",
            phone: "077 123 4567",
            vehicle: "WP NC-4587",
            type: "Lorry (3 Ton)",
            rating: 4.8,
            trips: 126,
            status: "Approved",
          },
          {
            id: "D002",
            name: "Nimal Silva",
            phone: "077 889 9001",
            vehicle: "WP-1234",
            type: "Mini Truck",
            rating: 4.9,
            trips: 98,
            status: "Approved",
          },
          {
            id: "D003",
            name: "Priyantha Bandara",
            phone: "071 556 7890",
            vehicle: "CP GA-3321",
            type: "Pickup Truck",
            rating: 4.7,
            trips: 54,
            status: "Approved",
          },
        ]);
      }
    });
  }, []);

  const toggleStatus = (id) => {
    setDrivers((prev) =>
      prev.map((d) =>
        d.id === id
          ? { ...d, status: d.status === "Approved" ? "Suspended" : "Approved" }
          : d
      )
    );
  };

  const filtered = drivers.filter(
    (d) =>
      d.name.toLowerCase().includes(search.toLowerCase()) ||
      d.vehicle.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <div className="p-5 md:p-8 bg-gray-50 min-h-screen">
      <DashboardHeader
        title={t.manageDriversTitle || "Manage Drivers"}
        subtitle="Manage and verify commercial lorry and truck drivers registered on the platform."
        role="admin"
        defaultName="Admin"
      />

      <div className="bg-white rounded-3xl border border-gray-100 p-6 shadow-sm">
        <div className="flex flex-col sm:flex-row items-center justify-between gap-4 mb-6">
          <div className="relative w-full sm:w-80">
            <Search size={16} className="absolute left-3.5 top-3 text-gray-400" />
            <input
              type="text"
              placeholder="Search by name or plate number..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="w-full pl-9 pr-4 py-2 bg-gray-50 border border-gray-200 rounded-xl text-xs font-semibold focus:outline-none focus:ring-2 focus:ring-green-600 focus:bg-white"
            />
          </div>

          <span className="text-xs font-bold text-gray-500">
            Registered Drivers: <span className="text-gray-900 font-extrabold">{drivers.length}</span>
          </span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full min-w-[650px] text-left">
            <thead className="bg-gray-50 text-gray-500 text-xs uppercase font-bold tracking-wider">
              <tr>
                <th className="p-4">Driver ID</th>
                <th className="p-4">Name & Contact</th>
                <th className="p-4">Vehicle Details</th>
                <th className="p-4">Rating & Trips</th>
                <th className="p-4">Status</th>
                <th className="p-4 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100 text-sm">
              {filtered.map((d) => (
                <tr key={d.id} className="hover:bg-gray-50/70 transition">
                  <td className="p-4 font-mono font-bold text-gray-900">#{d.id}</td>
                  <td className="p-4">
                    <p className="font-bold text-gray-900">{d.name}</p>
                    <p className="text-xs text-gray-500 flex items-center gap-1 mt-0.5">
                      <Phone size={12} className="text-green-700" />
                      <span>{d.phone}</span>
                    </p>
                  </td>
                  <td className="p-4 text-xs font-semibold text-gray-700">
                    <p className="font-bold font-mono text-gray-900">{d.vehicle}</p>
                    <p className="text-gray-500">{d.type}</p>
                  </td>
                  <td className="p-4 text-xs">
                    <span className="text-amber-600 font-bold block">★ {d.rating}</span>
                    <span className="text-gray-500">{d.trips} trips</span>
                  </td>
                  <td className="p-4">
                    <span
                      className={`text-xs font-bold px-3 py-1 rounded-full ${
                        d.status === "Approved"
                          ? "bg-green-100 text-green-700"
                          : "bg-red-100 text-red-700"
                      }`}
                    >
                      {d.status}
                    </span>
                  </td>
                  <td className="p-4 text-right">
                    <button
                      onClick={() => toggleStatus(d.id)}
                      className={`text-xs font-bold px-3 py-1.5 rounded-lg border transition cursor-pointer ${
                        d.status === "Approved"
                          ? "border-red-200 text-red-600 hover:bg-red-50"
                          : "border-green-200 text-green-700 hover:bg-green-50"
                      }`}
                    >
                      {d.status === "Approved" ? "Suspend" : "Approve"}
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

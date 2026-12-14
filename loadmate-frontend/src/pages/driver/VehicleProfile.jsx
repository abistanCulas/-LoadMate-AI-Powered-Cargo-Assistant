import { useState, useEffect } from "react";
import {
  Truck,
  ShieldCheck,
  MapPin,
  Scale,
  Edit3,
  CheckCircle,
  AlertCircle,
  FileText,
  User,
  Phone,
  ArrowRight,
  Save,
  X,
} from "lucide-react";
import DashboardHeader from "../../components/DashboardHeader";
import { translations, getSavedLanguage } from "../../services/translations";

export default function VehicleProfile() {
  const [language, setLanguage] = useState(getSavedLanguage);
  const [isEditing, setIsEditing] = useState(false);
  const [savedSuccess, setSavedSuccess] = useState(false);

  const [vehicle, setVehicle] = useState({
    model: "Lorry - 3 Ton",
    type: "Lorry",
    plateNumber: "NC-4587",
    status: "Active",
    totalCapacity: 3000,
    availableCapacity: 1200,
    preferredRoutes: "Welimada – Colombo",
    returnRoute: "Colombo – Kandy",
    driverName: "Suresh Kumaran",
    driverPhone: "077 123 4567",
    licenseNumber: "B8923412",
    vehicleCondition: "Inspected & Verified",
  });

  const [editForm, setEditForm] = useState({ ...vehicle });

  useEffect(() => {
    const handleLang = (e) => {
      if (e?.detail?.language) setLanguage(e.detail.language);
      else setLanguage(getSavedLanguage());
    };
    window.addEventListener("loadmate-language-change", handleLang);
    return () => window.removeEventListener("loadmate-language-change", handleLang);
  }, []);

  const t = translations[language] || translations.English;

  const handleSave = (e) => {
    e.preventDefault();
    setVehicle({ ...editForm });
    setIsEditing(false);
    setSavedSuccess(true);
    setTimeout(() => setSavedSuccess(false), 3000);
  };

  const capacityPct = Math.round(
    ((vehicle.totalCapacity - vehicle.availableCapacity) / vehicle.totalCapacity) * 100
  );

  return (
    <div className="p-5 md:p-8 bg-gray-50 min-h-screen">
      <DashboardHeader
        title={t.vehicleProfileTitle || "Vehicle Profile"}
        subtitle="Manage your registered vehicle specs, return corridor, and live capacity."
        role="driver"
        defaultName="Suresh"
      />

      {savedSuccess && (
        <div className="mb-6 p-4 bg-green-100 border border-green-200 text-green-900 rounded-xl flex items-center gap-2 text-sm font-semibold">
          <CheckCircle size={18} className="text-green-700" />
          <span>Vehicle specifications and return routes updated successfully!</span>
        </div>
      )}

      {/* Main 2-Column Layout */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Left Card: Vehicle Photo & Key Specs */}
        <div className="lg:col-span-5 bg-white rounded-2xl border border-gray-100 p-6 shadow-sm flex flex-col justify-between">
          <div>
            <div className="relative mb-5 overflow-hidden rounded-2xl border border-gray-100">
              <img
                src="/assets/images/white-truck.jpg"
                alt="Driver Truck"
                className="w-full h-56 object-cover hover:scale-105 transition duration-300"
                onError={(e) => {
                  e.target.style.display = "none";
                }}
              />
              <span className="absolute top-3 right-3 bg-green-600 text-white text-xs font-bold px-3 py-1 rounded-full shadow-md flex items-center gap-1.5">
                <span className="w-2 h-2 rounded-full bg-white animate-pulse"></span>
                {t.activeStatus || "Active"}
              </span>
            </div>

            <div className="text-center">
              <h2 className="text-2xl font-extrabold text-gray-900">
                {vehicle.model}
              </h2>
              <p className="text-gray-500 font-mono font-bold text-sm mt-1 tracking-wider">
                {vehicle.plateNumber}
              </p>
              <div className="inline-flex items-center gap-1.5 mt-2 bg-green-50 border border-green-200 text-green-800 px-3 py-1 rounded-full text-xs font-semibold">
                <ShieldCheck size={14} className="text-green-700" />
                <span>Verified Agricultural Freight Vehicle</span>
              </div>
            </div>

            <div className="mt-6 pt-5 border-t space-y-3 text-xs text-gray-600">
              <div className="flex justify-between items-center">
                <span>Driver In-Charge:</span>
                <span className="font-bold text-gray-900">{vehicle.driverName}</span>
              </div>
              <div className="flex justify-between items-center">
                <span>Contact Phone:</span>
                <span className="font-bold text-gray-900">{vehicle.driverPhone}</span>
              </div>
              <div className="flex justify-between items-center">
                <span>Driving License:</span>
                <span className="font-mono font-semibold text-gray-800">{vehicle.licenseNumber}</span>
              </div>
            </div>
          </div>

          <button
            type="button"
            onClick={() => {
              setEditForm({ ...vehicle });
              setIsEditing(true);
            }}
            className="w-full mt-6 bg-white border border-gray-300 hover:border-green-600 text-gray-800 hover:text-green-800 font-semibold py-3 rounded-xl flex items-center justify-center gap-2 transition shadow-sm cursor-pointer"
          >
            <Edit3 size={16} />
            <span>{t.editVehicleBtn || "Edit Vehicle"}</span>
          </button>
        </div>

        {/* Right Card: Vehicle Details & Capacity Breakdown */}
        <div className="lg:col-span-7 bg-white rounded-2xl border border-gray-100 p-6 shadow-sm space-y-6">
          <div className="flex items-center justify-between border-b pb-4">
            <div className="flex items-center gap-2.5">
              <Truck size={22} className="text-green-700" />
              <h2 className="text-xl font-bold text-gray-900">
                {t.vehicleDetails || "Vehicle Details"}
              </h2>
            </div>
            <span className="text-xs bg-gray-100 text-gray-600 font-semibold px-2.5 py-1 rounded-lg">
              Corridor Standard
            </span>
          </div>

          {/* Capacity Utilization Meter */}
          <div className="bg-green-50/60 border border-green-100 rounded-2xl p-5">
            <div className="flex justify-between items-center mb-2">
              <span className="text-xs font-bold text-gray-700 uppercase tracking-wider">
                {t.availableCapacityGauge || "Available Payload Capacity"}
              </span>
              <span className="text-sm font-extrabold text-green-800">
                {vehicle.availableCapacity.toLocaleString()} kg / {vehicle.totalCapacity.toLocaleString()} kg
              </span>
            </div>

            {/* Progress Bar */}
            <div className="w-full bg-gray-200 h-3 rounded-full overflow-hidden">
              <div
                className="bg-green-600 h-3 rounded-full transition-all duration-500"
                style={{ width: `${100 - capacityPct}%` }}
              ></div>
            </div>

            <div className="flex justify-between items-center mt-2 text-[11px] text-gray-500">
              <span>Used: {vehicle.totalCapacity - vehicle.availableCapacity} kg ({capacityPct}%)</span>
              <span className="text-green-800 font-bold">
                Free Spare Space: {vehicle.availableCapacity} kg ({100 - capacityPct}%)
              </span>
            </div>
          </div>

          {/* Details Table */}
          <div className="space-y-4">
            <div className="flex items-center justify-between p-3.5 bg-gray-50 rounded-xl text-sm">
              <div className="flex items-center gap-3 text-gray-600">
                <Truck size={17} className="text-green-700" />
                <span className="font-medium">{t.vehicleType || "Vehicle Type"}</span>
              </div>
              <span className="font-bold text-gray-900">{vehicle.type}</span>
            </div>

            <div className="flex items-center justify-between p-3.5 bg-gray-50 rounded-xl text-sm">
              <div className="flex items-center gap-3 text-gray-600">
                <Scale size={17} className="text-green-700" />
                <span className="font-medium">{t.totalCapacity || "Total Capacity"}</span>
              </div>
              <span className="font-bold text-gray-900">{vehicle.totalCapacity.toLocaleString()} kg</span>
            </div>

            <div className="flex items-center justify-between p-3.5 bg-gray-50 rounded-xl text-sm">
              <div className="flex items-center gap-3 text-gray-600">
                <MapPin size={17} className="text-green-700" />
                <span className="font-medium">{t.preferredRoutes || "Preferred Routes"}</span>
              </div>
              <span className="font-bold text-gray-900">{vehicle.preferredRoutes}</span>
            </div>

            <div className="flex items-center justify-between p-3.5 bg-emerald-50/70 border border-emerald-100 rounded-xl text-sm">
              <div className="flex items-center gap-3 text-emerald-900">
                <ArrowRight size={17} className="text-emerald-700" />
                <span className="font-semibold">{t.returnRoute || "Registered Return Route"}</span>
              </div>
              <div className="text-right">
                <span className="font-bold text-emerald-950 block">{vehicle.returnRoute}</span>
                <span className="text-[11px] text-emerald-700 font-semibold">(Empty Return Available)</span>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Edit Vehicle Modal */}
      {isEditing && (
        <div className="fixed inset-0 bg-black/50 backdrop-blur-xs flex items-center justify-center p-4 z-50">
          <div className="bg-white rounded-2xl max-w-lg w-full p-6 shadow-2xl border border-gray-100">
            <div className="flex items-center justify-between pb-4 border-b">
              <h3 className="text-xl font-bold text-gray-900">Edit Vehicle Specifications</h3>
              <button
                type="button"
                onClick={() => setIsEditing(false)}
                className="text-gray-400 hover:text-gray-600 cursor-pointer"
              >
                <X size={20} />
              </button>
            </div>

            <form onSubmit={handleSave} className="space-y-4 mt-5">
              <div>
                <label className="block text-xs font-bold text-gray-700 mb-1 uppercase tracking-wider">
                  Vehicle Model
                </label>
                <input
                  type="text"
                  value={editForm.model}
                  onChange={(e) => setEditForm({ ...editForm, model: e.target.value })}
                  className="w-full border border-gray-200 rounded-xl px-3.5 py-2.5 text-sm font-medium outline-none focus:ring-2 focus:ring-green-600"
                  required
                />
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-bold text-gray-700 mb-1 uppercase tracking-wider">
                    License Plate
                  </label>
                  <input
                    type="text"
                    value={editForm.plateNumber}
                    onChange={(e) => setEditForm({ ...editForm, plateNumber: e.target.value })}
                    className="w-full border border-gray-200 rounded-xl px-3.5 py-2.5 text-sm font-medium outline-none focus:ring-2 focus:ring-green-600"
                    required
                  />
                </div>
                <div>
                  <label className="block text-xs font-bold text-gray-700 mb-1 uppercase tracking-wider">
                    Total Capacity (kg)
                  </label>
                  <input
                    type="number"
                    value={editForm.totalCapacity}
                    onChange={(e) =>
                      setEditForm({ ...editForm, totalCapacity: Number(e.target.value) })
                    }
                    className="w-full border border-gray-200 rounded-xl px-3.5 py-2.5 text-sm font-medium outline-none focus:ring-2 focus:ring-green-600"
                    required
                  />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-bold text-gray-700 mb-1 uppercase tracking-wider">
                    Available Capacity (kg)
                  </label>
                  <input
                    type="number"
                    value={editForm.availableCapacity}
                    onChange={(e) =>
                      setEditForm({ ...editForm, availableCapacity: Number(e.target.value) })
                    }
                    className="w-full border border-gray-200 rounded-xl px-3.5 py-2.5 text-sm font-medium outline-none focus:ring-2 focus:ring-green-600"
                    required
                  />
                </div>
                <div>
                  <label className="block text-xs font-bold text-gray-700 mb-1 uppercase tracking-wider">
                    Preferred Route
                  </label>
                  <input
                    type="text"
                    value={editForm.preferredRoutes}
                    onChange={(e) => setEditForm({ ...editForm, preferredRoutes: e.target.value })}
                    className="w-full border border-gray-200 rounded-xl px-3.5 py-2.5 text-sm font-medium outline-none focus:ring-2 focus:ring-green-600"
                    required
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-bold text-gray-700 mb-1 uppercase tracking-wider">
                  Registered Return Route
                </label>
                <input
                  type="text"
                  value={editForm.returnRoute}
                  onChange={(e) => setEditForm({ ...editForm, returnRoute: e.target.value })}
                  className="w-full border border-gray-200 rounded-xl px-3.5 py-2.5 text-sm font-medium outline-none focus:ring-2 focus:ring-green-600"
                  required
                />
              </div>

              <div className="flex items-center justify-end gap-3 pt-4 border-t">
                <button
                  type="button"
                  onClick={() => setIsEditing(false)}
                  className="px-5 py-2.5 border border-gray-300 rounded-xl text-sm font-semibold text-gray-700 hover:bg-gray-50 cursor-pointer"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-5 py-2.5 bg-green-700 hover:bg-green-800 text-white rounded-xl text-sm font-semibold shadow-sm transition flex items-center gap-1.5 cursor-pointer"
                >
                  <Save size={16} />
                  <span>Save Changes</span>
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}

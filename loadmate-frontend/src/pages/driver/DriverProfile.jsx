import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import {
  User,
  Phone,
  Truck,
  MapPin,
  Languages,
  Save,
  CheckCircle,
  Mail,
  ShieldCheck,
  LogOut,
  Award,
} from "lucide-react";
import DashboardHeader from "../../components/DashboardHeader";
import { translations, getSavedLanguage, saveLanguage } from "../../services/translations";

export default function DriverProfile() {
  const navigate = useNavigate();
  const [language, setLanguage] = useState(getSavedLanguage);
  const [savedSuccess, setSavedSuccess] = useState(false);

  const [profile, setProfile] = useState(() => {
    try {
      const saved = localStorage.getItem("loadmate_driver_profile");
      if (saved) return JSON.parse(saved);
    } catch {}
    return {
      name: "Suresh Kumaran",
      phone: "077 123 4567",
      email: "suresh.driver@loadmate.lk",
      vehicleNumber: "WP NC-4587",
      vehicleType: "Lorry (3 Ton)",
      location: "Colombo / Welimada Corridor",
      licenseNumber: "B8923412",
      rating: 4.8,
      completedTrips: 126,
      language: getSavedLanguage(),
    };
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

  const handleChange = (field, val) => {
    setProfile((prev) => ({ ...prev, [field]: val }));
  };

  const handleLanguageChange = (newLang) => {
    setLanguage(newLang);
    saveLanguage(newLang);
    handleChange("language", newLang);
  };

  const handleSave = (e) => {
    e.preventDefault();
    try {
      localStorage.setItem("loadmate_driver_profile", JSON.stringify(profile));
      saveLanguage(profile.language);
      setSavedSuccess(true);
      setTimeout(() => setSavedSuccess(false), 3000);
    } catch (err) {}
  };

  const handleLogout = () => {
    try {
      localStorage.removeItem("loadmate_current_user");
      localStorage.removeItem("loadmate_role");
    } catch {}
    navigate("/login");
  };

  return (
    <div className="p-5 md:p-8 bg-gray-50 min-h-screen">
      <DashboardHeader
        title={t.profile || "Driver Profile"}
        subtitle="Manage your personal driver identity, vehicle details, and language preference."
        role="driver"
        defaultName="Suresh"
      />

      {savedSuccess && (
        <div className="mb-6 p-4 bg-green-100 border border-green-200 text-green-900 rounded-xl flex items-center gap-2 text-sm font-semibold">
          <CheckCircle size={18} className="text-green-700" />
          <span>Profile and language preferences updated successfully!</span>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8">
        {/* Left Column: Avatar & Summary Card */}
        <div className="lg:col-span-4 bg-white rounded-3xl border border-gray-100 p-6 sm:p-8 shadow-sm flex flex-col justify-between text-center">
          <div>
            <div className="relative w-28 h-28 mx-auto mb-4">
              <img
                src="/assets/images/avatar-driver.jpg"
                alt="Suresh Kumaran"
                className="w-full h-full rounded-3xl object-cover border-4 border-green-600 shadow-md"
              />
              <div className="absolute -bottom-1 -right-1 bg-blue-700 text-white p-2 rounded-xl shadow-xs">
                <Truck size={16} />
              </div>
            </div>

            <h2 className="text-2xl font-black text-gray-900">{profile.name}</h2>
            <p className="text-xs font-bold text-green-800 uppercase tracking-wider mt-1">
              {t.driverRole || "Driver"} • Top Rated Carrier
            </p>

            <div className="flex items-center justify-center gap-4 mt-4 py-2 bg-gray-50 rounded-2xl">
              <div>
                <p className="text-xs text-gray-400 font-semibold">Rating</p>
                <p className="text-sm font-black text-amber-600">★ {profile.rating}</p>
              </div>
              <div className="w-px h-8 bg-gray-200"></div>
              <div>
                <p className="text-xs text-gray-400 font-semibold">Trips</p>
                <p className="text-sm font-black text-gray-900">{profile.completedTrips}</p>
              </div>
            </div>

            <div className="mt-6 pt-5 border-t border-gray-100 space-y-3 text-xs text-left">
              <div className="flex items-center gap-2.5 text-gray-700">
                <Truck size={16} className="text-green-700 shrink-0" />
                <span>{profile.vehicleType} ({profile.vehicleNumber})</span>
              </div>
              <div className="flex items-center gap-2.5 text-gray-700">
                <Phone size={16} className="text-green-700 shrink-0" />
                <span>{profile.phone}</span>
              </div>
              <div className="flex items-center gap-2.5 text-gray-700">
                <ShieldCheck size={16} className="text-green-700 shrink-0" />
                <span>License: {profile.licenseNumber}</span>
              </div>
            </div>
          </div>

          <div className="pt-6 border-t border-gray-100 mt-6">
            <button
              type="button"
              onClick={handleLogout}
              className="w-full border border-red-200 text-red-600 hover:bg-red-50 py-3 rounded-xl text-xs font-bold transition flex items-center justify-center gap-2 cursor-pointer"
            >
              <LogOut size={16} />
              <span>{t.logout || "Logout"}</span>
            </button>
          </div>
        </div>

        {/* Right Column: Edit Profile Form */}
        <div className="lg:col-span-8 bg-white rounded-3xl border border-gray-100 p-6 sm:p-8 shadow-sm space-y-6">
          <div className="flex items-center justify-between border-b pb-4">
            <div className="flex items-center gap-2.5">
              <User size={22} className="text-green-700" />
              <h3 className="font-bold text-xl text-gray-900">
                Driver Credentials & Vehicle Setup
              </h3>
            </div>
            <span className="text-xs bg-green-50 text-green-800 font-bold px-2.5 py-1 rounded-full border border-green-200">
              Verified Driver
            </span>
          </div>

          <form onSubmit={handleSave} className="space-y-5">
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-bold uppercase tracking-wider text-gray-700 mb-1.5">
                  Full Name
                </label>
                <input
                  type="text"
                  value={profile.name}
                  onChange={(e) => handleChange("name", e.target.value)}
                  className="w-full border border-gray-200 rounded-xl px-4 py-2.5 text-sm font-semibold outline-none focus:ring-2 focus:ring-green-600"
                  required
                />
              </div>

              <div>
                <label className="block text-xs font-bold uppercase tracking-wider text-gray-700 mb-1.5">
                  Phone Number
                </label>
                <input
                  type="text"
                  value={profile.phone}
                  onChange={(e) => handleChange("phone", e.target.value)}
                  className="w-full border border-gray-200 rounded-xl px-4 py-2.5 text-sm font-semibold outline-none focus:ring-2 focus:ring-green-600"
                  required
                />
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-bold uppercase tracking-wider text-gray-700 mb-1.5">
                  Vehicle Plate Number
                </label>
                <input
                  type="text"
                  value={profile.vehicleNumber}
                  onChange={(e) => handleChange("vehicleNumber", e.target.value)}
                  className="w-full border border-gray-200 rounded-xl px-4 py-2.5 text-sm font-semibold outline-none focus:ring-2 focus:ring-green-600"
                  required
                />
              </div>

              <div>
                <label className="block text-xs font-bold uppercase tracking-wider text-gray-700 mb-1.5">
                  Vehicle Type
                </label>
                <input
                  type="text"
                  value={profile.vehicleType}
                  onChange={(e) => handleChange("vehicleType", e.target.value)}
                  className="w-full border border-gray-200 rounded-xl px-4 py-2.5 text-sm font-semibold outline-none focus:ring-2 focus:ring-green-600"
                  required
                />
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-bold uppercase tracking-wider text-gray-700 mb-1.5">
                  Driving License Number
                </label>
                <input
                  type="text"
                  value={profile.licenseNumber}
                  onChange={(e) => handleChange("licenseNumber", e.target.value)}
                  className="w-full border border-gray-200 rounded-xl px-4 py-2.5 text-sm font-semibold outline-none focus:ring-2 focus:ring-green-600"
                />
              </div>

              <div>
                <label className="block text-xs font-bold uppercase tracking-wider text-gray-700 mb-1.5">
                  Operating Corridor
                </label>
                <input
                  type="text"
                  value={profile.location}
                  onChange={(e) => handleChange("location", e.target.value)}
                  className="w-full border border-gray-200 rounded-xl px-4 py-2.5 text-sm font-semibold outline-none focus:ring-2 focus:ring-green-600"
                />
              </div>
            </div>

            {/* Language Preference */}
            <div className="p-4 bg-gray-50 rounded-2xl border border-gray-200">
              <label className="block text-xs font-bold uppercase tracking-wider text-gray-800 mb-2">
                {t.preferredLanguage || "Preferred Language"}
              </label>
              <div className="grid grid-cols-3 gap-2">
                {["English", "Tamil", "Sinhala"].map((lang) => (
                  <button
                    key={lang}
                    type="button"
                    onClick={() => handleLanguageChange(lang)}
                    className={`py-2 text-xs font-bold rounded-xl transition cursor-pointer ${
                      language === lang
                        ? "bg-green-700 text-white shadow-xs"
                        : "bg-white text-gray-700 border border-gray-200 hover:bg-gray-100"
                    }`}
                  >
                    {lang === "Tamil" ? "தமிழ்" : lang === "Sinhala" ? "සිංහල" : "English"}
                  </button>
                ))}
              </div>
            </div>

            <div className="flex justify-end pt-3">
              <button
                type="submit"
                className="bg-green-700 hover:bg-green-800 text-white font-bold px-7 py-3 rounded-xl text-sm shadow-md transition flex items-center gap-2 cursor-pointer"
              >
                <Save size={16} />
                <span>Save Changes</span>
              </button>
            </div>
          </form>
        </div>
      </div>
    </div>
  );
}

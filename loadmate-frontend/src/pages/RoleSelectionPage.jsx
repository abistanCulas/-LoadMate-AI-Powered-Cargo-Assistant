import { useState, useEffect } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Truck, Leaf, ArrowRight, ArrowLeft, Languages } from "lucide-react";
import { translations, getSavedLanguage, saveLanguage } from "../services/translations";

export default function RoleSelectionPage() {
  const navigate = useNavigate();
  const [language, setLanguage] = useState(getSavedLanguage);

  useEffect(() => {
    const handleLang = (e) => {
      if (e?.detail?.language) setLanguage(e.detail.language);
      else setLanguage(getSavedLanguage());
    };
    window.addEventListener("loadmate-language-change", handleLang);
    return () => window.removeEventListener("loadmate-language-change", handleLang);
  }, []);

  const t = translations[language] || translations.English;

  const handleLanguageChange = (val) => {
    setLanguage(val);
    saveLanguage(val);
  };

  return (
    <div className="min-h-screen bg-gray-50 flex flex-col justify-between p-6 md:p-12">
      {/* Top Navbar */}
      <div className="max-w-5xl w-full mx-auto flex items-center justify-between pb-6 border-b border-gray-200">
        <Link to="/" className="flex items-center gap-2.5">
          <Truck size={32} className="text-green-700" />
          <span className="text-2xl font-extrabold text-gray-900 tracking-tight">
            LoadMate
          </span>
        </Link>

        <div className="flex items-center gap-4">
          <div className="flex items-center gap-1.5 bg-white border border-gray-200 rounded-xl px-3 py-1.5 shadow-sm text-xs font-semibold text-gray-700">
            <Languages size={15} className="text-green-700" />
            <select
              value={language}
              onChange={(e) => handleLanguageChange(e.target.value)}
              className="bg-transparent outline-none cursor-pointer"
            >
              <option value="English">English</option>
              <option value="Tamil">தமிழ்</option>
              <option value="Sinhala">සිංහල</option>
            </select>
          </div>

          <Link
            to="/login"
            className="text-xs font-bold text-green-800 hover:text-green-950 px-3 py-1.5 rounded-lg border border-green-200 hover:bg-green-50 transition"
          >
            {t.login}
          </Link>
        </div>
      </div>

      {/* Main Choice Section */}
      <div className="max-w-4xl w-full mx-auto my-auto py-10">
        <div className="text-center mb-10">
          <h1 className="text-3xl md:text-4xl font-extrabold text-gray-900 tracking-tight">
            Choose Your Role
          </h1>
          <p className="text-gray-500 mt-2 max-w-xl mx-auto text-sm md:text-base">
            Select how you would like to use LoadMate to optimize agricultural transport across Sri Lanka.
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
          {/* Farmer Card */}
          <div
            onClick={() => navigate("/register?role=farmer")}
            className="group bg-white rounded-3xl border border-gray-200 hover:border-green-600 p-6 shadow-sm hover:shadow-xl transition-all duration-300 cursor-pointer flex flex-col justify-between"
          >
            <div>
              <div className="relative h-48 w-full rounded-2xl overflow-hidden mb-6 bg-gray-100">
                <img
                  src="/assets/images/farmer-hero.jpg"
                  alt="Farmer"
                  className="w-full h-full object-cover group-hover:scale-105 transition duration-500"
                />
                <div className="absolute top-3 left-3 bg-green-700 text-white p-2 rounded-xl shadow-md">
                  <Leaf size={20} />
                </div>
              </div>

              <h2 className="text-2xl font-bold text-gray-900 group-hover:text-green-800 transition">
                {t.farmerRole || "Farmer"}
              </h2>
              <p className="text-gray-500 text-sm mt-2 leading-relaxed">
                Book transport for your fresh vegetable and crop harvest, get fair pricing, and track your delivery in real-time.
              </p>
            </div>

            <div className="mt-6 pt-4 border-t border-gray-100 flex items-center justify-between text-green-700 font-bold text-sm">
              <span>{t.registerAs} {t.farmerRole}</span>
              <div className="w-10 h-10 rounded-full bg-green-50 group-hover:bg-green-700 group-hover:text-white flex items-center justify-center transition">
                <ArrowRight size={18} />
              </div>
            </div>
          </div>

          {/* Driver Card */}
          <div
            onClick={() => navigate("/register?role=driver")}
            className="group bg-white rounded-3xl border border-gray-200 hover:border-green-600 p-6 shadow-sm hover:shadow-xl transition-all duration-300 cursor-pointer flex flex-col justify-between"
          >
            <div>
              <div className="relative h-48 w-full rounded-2xl overflow-hidden mb-6 bg-gray-100">
                <img
                  src="/assets/images/white-truck.jpg"
                  alt="Driver"
                  className="w-full h-full object-cover group-hover:scale-105 transition duration-500"
                />
                <div className="absolute top-3 left-3 bg-blue-700 text-white p-2 rounded-xl shadow-md">
                  <Truck size={20} />
                </div>
              </div>

              <h2 className="text-2xl font-bold text-gray-900 group-hover:text-green-800 transition">
                {t.driverRole || "Driver"}
              </h2>
              <p className="text-gray-500 text-sm mt-2 leading-relaxed">
                Find cargo return-trip requests, utilize empty spare vehicle capacity along your corridor, and earn extra income.
              </p>
            </div>

            <div className="mt-6 pt-4 border-t border-gray-100 flex items-center justify-between text-green-700 font-bold text-sm">
              <span>{t.registerAs} {t.driverRole}</span>
              <div className="w-10 h-10 rounded-full bg-green-50 group-hover:bg-green-700 group-hover:text-white flex items-center justify-center transition">
                <ArrowRight size={18} />
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Footer */}
      <div className="text-center text-xs text-gray-400 py-4">
        {t.copyright || "© 2026 LoadMate. All rights reserved."}
      </div>
    </div>
  );
}

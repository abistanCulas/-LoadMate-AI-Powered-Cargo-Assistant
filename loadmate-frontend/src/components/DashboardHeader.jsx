import { useState, useEffect, useRef } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  Bell,
  User,
  Settings,
  LogOut,
  Languages,
  ChevronDown,
  ShieldCheck,
} from "lucide-react";
import {
  translations,
  getSavedLanguage,
  saveLanguage,
} from "../services/translations";

export default function DashboardHeader({
  title,
  subtitle,
  role = "farmer",
  defaultName = "Kumar",
}) {
  const navigate = useNavigate();
  const [language, setLanguage] = useState(getSavedLanguage);
  const [dropdownOpen, setDropdownOpen] = useState(false);
  const [notificationsOpen, setNotificationsOpen] = useState(false);
  const dropdownRef = useRef(null);

  useEffect(() => {
    const handleLangChange = (e) => {
      if (e?.detail?.language) {
        setLanguage(e.detail.language);
      } else {
        setLanguage(getSavedLanguage());
      }
    };
    window.addEventListener("loadmate-language-change", handleLangChange);
    return () => {
      window.removeEventListener("loadmate-language-change", handleLangChange);
    };
  }, []);

  // Close dropdown on click outside
  useEffect(() => {
    function handleClickOutside(event) {
      if (dropdownRef.current && !dropdownRef.current.contains(event.target)) {
        setDropdownOpen(false);
        setNotificationsOpen(false);
      }
    }
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  const t = translations[language] || translations.English;

  const handleLanguageChange = (newLang) => {
    setLanguage(newLang);
    saveLanguage(newLang);
  };

  const handleLogout = () => {
    try {
      localStorage.removeItem("loadmate_current_user");
      localStorage.removeItem("loadmate_role");
    } catch (e) {}
    navigate("/login");
  };

  // Determine avatar and role path
  let avatarImg = "/assets/images/avatar-farmer.jpg";
  let profilePath = "/farmer/profile";
  let roleDisplayName = t.farmerRole;

  if (role === "driver") {
    avatarImg = "/assets/images/avatar-driver.jpg";
    profilePath = "/driver/profile";
    roleDisplayName = t.driverRole;
  } else if (role === "admin") {
    avatarImg = "/assets/images/avatar-admin.jpg";
    profilePath = "/admin";
    roleDisplayName = t.adminRole;
  }

  // Get user name from localStorage if logged in
  let userName = defaultName;
  try {
    const saved = localStorage.getItem("loadmate_current_user");
    if (saved) {
      const parsed = JSON.parse(saved);
      if (parsed.name) userName = parsed.name.split(" ")[0];
    }
  } catch (e) {}

  return (
    <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 mb-8 pb-4 border-b border-gray-100">
      <div>
        <h1 className="text-2xl sm:text-3xl font-bold text-gray-900 tracking-tight">
          {title}
        </h1>
        {subtitle && (
          <p className="text-gray-500 text-sm mt-1">{subtitle}</p>
        )}
      </div>

      <div className="flex items-center gap-3 sm:gap-4 self-end sm:self-auto relative" ref={dropdownRef}>
        {/* Language Pill Selector */}
        <div className="flex items-center gap-1.5 bg-white border border-gray-200 rounded-xl px-2.5 py-1.5 shadow-sm text-xs font-semibold text-gray-700">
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

        {/* Notifications Icon */}
        <div className="relative">
          <button
            type="button"
            onClick={() => setNotificationsOpen(!notificationsOpen)}
            className="w-10 h-10 rounded-xl bg-white border border-gray-200 flex items-center justify-center text-gray-600 hover:text-green-800 hover:border-green-300 transition shadow-sm cursor-pointer"
            aria-label={t.notifications || "Notifications"}
          >
            <Bell size={18} />
            <span className="absolute top-2 right-2 w-2 h-2 bg-green-600 rounded-full ring-2 ring-white"></span>
          </button>

          {/* Notifications Dropdown */}
          {notificationsOpen && (
            <div className="absolute right-0 mt-2 w-72 bg-white rounded-2xl shadow-xl border border-gray-100 p-4 z-50">
              <div className="flex items-center justify-between pb-2 border-b border-gray-100 mb-2">
                <span className="font-bold text-sm text-gray-800">{t.notifications || "Notifications"}</span>
                <span className="text-[10px] bg-green-100 text-green-800 px-2 py-0.5 rounded-full font-bold">
                  2 {t.notificationsNew || "New"}
                </span>
              </div>
              <div className="space-y-2 text-xs">
                <div className="p-2 bg-green-50/60 rounded-lg text-green-950">
                  <p className="font-semibold">{t.notifCargoMatchedTitle || "Cargo Matched!"}</p>
                  <p className="text-gray-500 text-[11px] mt-0.5">{t.notifCargoMatchedDesc || "Driver Nimal Silva accepted #LM1024."}</p>
                </div>
                <div className="p-2 hover:bg-gray-50 rounded-lg text-gray-700">
                  <p className="font-semibold">{t.notifDetourTitle || "New Detour Opportunity"}</p>
                  <p className="text-gray-500 text-[11px] mt-0.5">{t.notifDetourDesc || "Cabbage load available in Welimada."}</p>
                </div>
              </div>
            </div>
          )}
        </div>

        {/* User Profile Pill & Dropdown */}
        <div className="relative">
          <button
            type="button"
            onClick={() => setDropdownOpen(!dropdownOpen)}
            className="flex items-center gap-2.5 bg-white border border-gray-200 hover:border-green-400 rounded-xl p-1.5 pr-3 shadow-sm transition cursor-pointer"
          >
            <img
              src={avatarImg}
              alt={userName}
              className="w-8 h-8 rounded-lg object-cover border border-green-200"
              onError={(e) => {
                e.target.style.display = "none";
              }}
            />
            <div className="text-left hidden md:block">
              <p className="text-xs font-bold text-gray-900 leading-tight">
                {userName}
              </p>
              <p className="text-[10px] font-medium text-green-700 leading-none mt-0.5">
                {roleDisplayName}
              </p>
            </div>
            <ChevronDown size={14} className="text-gray-400" />
          </button>

          {/* Interactive User Menu */}
          {dropdownOpen && (
            <div className="absolute right-0 mt-2 w-56 bg-white rounded-2xl shadow-xl border border-gray-100 p-2 z-50">
              <div className="px-3 py-2 border-b border-gray-100 mb-1">
                <p className="text-xs font-bold text-gray-900">{userName}</p>
                <p className="text-[11px] text-gray-500">{roleDisplayName} {t.portal || "Portal"}</p>
              </div>

              <Link
                to={profilePath}
                onClick={() => setDropdownOpen(false)}
                className="flex items-center gap-2.5 px-3 py-2 rounded-xl text-xs font-medium text-gray-700 hover:bg-green-50 hover:text-green-800 transition"
              >
                <User size={15} />
                <span>{t.profile}</span>
              </Link>

              <Link
                to={profilePath}
                onClick={() => setDropdownOpen(false)}
                className="flex items-center gap-2.5 px-3 py-2 rounded-xl text-xs font-medium text-gray-700 hover:bg-green-50 hover:text-green-800 transition"
              >
                <Settings size={15} />
                <span>{t.settings}</span>
              </Link>

              <div className="my-1 border-t border-gray-100"></div>

              <button
                type="button"
                onClick={handleLogout}
                className="w-full flex items-center gap-2.5 px-3 py-2 rounded-xl text-xs font-semibold text-red-600 hover:bg-red-50 transition cursor-pointer"
              >
                <LogOut size={15} />
                <span>{t.logout}</span>
              </button>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

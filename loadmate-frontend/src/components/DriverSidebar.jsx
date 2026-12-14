import { useState, useEffect } from "react";
import { NavLink, useNavigate } from "react-router-dom";
import {
  Truck,
  LayoutDashboard,
  Package,
  User,
  LogOut,
  Briefcase,
  HelpCircle,
} from "lucide-react";
import { translations, getSavedLanguage } from "../services/translations";

export default function DriverSidebar() {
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

  const menu = [
    { name: t.dashboard, path: "/driver", icon: LayoutDashboard, end: true },
    { name: t.kpiAvailableJobs, path: "/driver/jobs", icon: Briefcase },
    { name: t.myOrders, path: "/driver/trips", icon: Package },
    { name: t.vehicleProfileTitle, path: "/driver/vehicle", icon: Truck },
    { name: t.profile, path: "/driver/profile", icon: User },
  ];

  const handleLogout = () => {
    try {
      localStorage.removeItem("loadmate_current_user");
      localStorage.removeItem("loadmate_role");
    } catch (e) {}
    navigate("/login");
  };

  return (
    <aside className="w-64 min-h-screen bg-green-950 text-white p-5 shrink-0 flex flex-col justify-between">
      <div>
        <NavLink to="/" className="flex items-center gap-3 mb-8">
          <Truck size={30} className="text-green-400" />
          <h1 className="text-2xl font-bold tracking-tight">LoadMate</h1>
        </NavLink>

        <div className="flex items-center gap-2 mb-6 px-1">
          <div className="w-2 h-2 rounded-full bg-green-400 animate-pulse"></div>
          <p className="text-[11px] font-bold text-green-300 tracking-wider uppercase">
            {t.driverRole} {t.portal || "Portal"}
          </p>
        </div>

        <nav className="space-y-1.5">
          {menu.map(({ name, path, icon: Icon, end }) => (
            <NavLink
              key={path}
              to={path}
              end={end}
              className={({ isActive }) =>
                `flex items-center gap-3 px-4 py-3 rounded-xl transition text-sm font-medium ${
                  isActive
                    ? "bg-green-700 text-white font-semibold shadow-sm"
                    : "text-green-100 hover:bg-green-900/60 hover:text-white"
                }`
              }
            >
              <Icon size={19} />
              <span>{name}</span>
            </NavLink>
          ))}
        </nav>
      </div>

      <div className="border-t border-green-900/80 pt-4 space-y-2">
        <NavLink
          to="/driver/profile"
          className="flex items-center gap-3 text-green-200/80 hover:text-white hover:bg-green-900/40 px-4 py-2.5 rounded-xl transition text-xs font-medium"
        >
          <HelpCircle size={17} />
          <span>{t.help}</span>
        </NavLink>

        <button
          onClick={handleLogout}
          className="flex items-center gap-3 text-red-300 hover:text-white hover:bg-red-950/60 px-4 py-2.5 rounded-xl transition cursor-pointer text-xs font-semibold w-full"
        >
          <LogOut size={17} />
          <span>{t.logout}</span>
        </button>
      </div>
    </aside>
  );
}

import { useState, useEffect } from "react";
import { NavLink, useNavigate } from "react-router-dom";
import {
  LayoutDashboard,
  Users,
  Truck,
  Package,
  ShieldCheck,
  LogOut,
} from "lucide-react";
import { translations, getSavedLanguage } from "../services/translations";

export default function AdminSidebar() {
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

  const menuItems = [
    {
      name: t.dashboard || "Dashboard",
      path: "/admin",
      icon: LayoutDashboard,
      end: true,
    },
    {
      name: t.manageFarmersTitle || "Manage Farmers",
      path: "/admin/farmers",
      icon: Users,
    },
    {
      name: t.manageDriversTitle || "Manage Drivers",
      path: "/admin/drivers",
      icon: Truck,
    },
    {
      name: t.manageOrdersTitle || "Manage Orders",
      path: "/admin/orders",
      icon: Package,
    },
  ];

  const handleLogout = () => {
    try {
      localStorage.removeItem("loadmate_current_user");
      localStorage.removeItem("loadmate_role");
    } catch (e) {}
    navigate("/login");
  };

  return (
    <aside className="w-64 min-h-screen bg-green-950 text-white flex flex-col justify-between shrink-0">
      <div>
        <div className="p-7 border-b border-green-800">
          <NavLink to="/" className="flex items-center gap-2">
            <Truck size={26} className="text-green-400" />
            <h1 className="text-2xl font-bold">LoadMate</h1>
          </NavLink>
          <p className="text-green-300 text-xs mt-1 font-semibold tracking-wider">
            {t.adminRole || "Admin"} {t.portal || "Portal"}
          </p>
        </div>

        <nav className="p-4 space-y-2">
          {menuItems.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.path}
                to={item.path}
                end={item.end}
                className={({ isActive }) =>
                  `flex items-center gap-3 px-4 py-3 rounded-xl transition ${
                    isActive
                      ? "bg-green-700 text-white font-semibold shadow-xs"
                      : "text-green-100 hover:bg-green-900/60"
                  }`
                }
              >
                <Icon size={20} />
                <span>{item.name}</span>
              </NavLink>
            );
          })}
        </nav>
      </div>

      <div className="p-4 border-t border-green-800/80 space-y-3">
        <div className="flex items-center gap-3 px-2">
          <img
            src="/assets/images/avatar-admin.jpg"
            alt="Admin"
            className="w-9 h-9 rounded-full object-cover border border-green-400"
          />
          <div>
            <p className="font-semibold text-sm">{t.adminRole || "Administrator"}</p>
            <p className="text-xs text-green-300">{t.operationsLead || "Operations Lead"}</p>
          </div>
        </div>

        <button
          onClick={handleLogout}
          className="flex items-center gap-3 text-red-300 hover:text-white hover:bg-red-950/60 px-4 py-2.5 rounded-xl transition cursor-pointer text-xs font-semibold w-full"
        >
          <LogOut size={17} />
          <span>{t.logout || "Logout"}</span>
        </button>
      </div>
    </aside>
  );
}

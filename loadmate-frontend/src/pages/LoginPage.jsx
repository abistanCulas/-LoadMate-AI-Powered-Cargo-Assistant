import { useState, useEffect } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  Truck,
  Mail,
  Lock,
  Eye,
  EyeOff,
  ArrowRight,
  Leaf,
  ShieldCheck,
  Languages,
  CheckCircle,
  AlertCircle,
  Send,
} from "lucide-react";
import {
  translations,
  getSavedLanguage,
  saveLanguage,
} from "../services/translations";

export default function LoginPage() {
  const navigate = useNavigate();

  const [language, setLanguage] = useState(getSavedLanguage);
  const [form, setForm] = useState({
    emailOrPhone: "",
    password: "",
    role: "farmer",
  });
  const [showPassword, setShowPassword] = useState(false);
  const [errorKey, setErrorKey] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [successKey, setSuccessKey] = useState("");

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

  const t = translations[language] || translations.English;

  const handleLanguageChange = (newLang) => {
    setLanguage(newLang);
    saveLanguage(newLang);
  };

  const handleChange = (e) => {
    setForm({
      ...form,
      [e.target.name]: e.target.value,
    });
    setErrorKey("");
  };

  const handleLogin = (e) => {
    e.preventDefault();
    setErrorKey("");
    setSuccessKey("");

    if (!form.emailOrPhone.trim() || !form.password.trim()) {
      setErrorKey(t.errRequiredFields || "Please fill in all required fields.");
      return;
    }

    if (form.password.length < 6) {
      setErrorKey(t.errPasswordLength || "Password must be at least 8 characters.");
      return;
    }

    setIsLoading(true);
    setSuccessKey(t.loginSuccess || "Signing in to your dashboard...");

    // Persist login session
    try {
      const currentUser = {
        name: form.role === "farmer" ? "Kumar Selvam" : form.role === "driver" ? "Suresh Kumaran" : "Admin Manager",
        email: form.emailOrPhone.trim(),
        role: form.role,
        language: language,
        isLoggedIn: true,
        loginTime: new Date().toISOString(),
      };
      localStorage.setItem("loadmate_current_user", JSON.stringify(currentUser));
      localStorage.setItem("loadmate_role", form.role);
    } catch {
      // Proceed
    }

    const routes = {
      farmer: "/farmer",
      driver: "/driver",
      admin: "/admin",
    };

    setTimeout(() => {
      setIsLoading(false);
      navigate(routes[form.role] || "/farmer");
    }, 400);
  };

  return (
    <div className="min-h-screen flex bg-white font-sans">
      {/* Left 50% Panel: Tea Landscape Background (Desktop) */}
      <div className="hidden lg:relative lg:flex lg:w-1/2 overflow-hidden bg-green-950 text-white flex-col justify-between p-12 xl:p-16">
        {/* Background Image with Gradient Overlay */}
        <img
          src="/assets/images/tea-landscape.jpg"
          alt="Sri Lankan Tea Landscape"
          className="absolute inset-0 w-full h-full object-cover object-center scale-105"
        />
        <div className="absolute inset-0 bg-gradient-to-t from-green-950/90 via-green-950/65 to-green-950/80"></div>

        {/* Brand Header */}
        <div className="relative z-10 flex items-center gap-3">
          <div className="w-11 h-11 rounded-xl bg-green-600 flex items-center justify-center text-white shadow-lg">
            <Truck size={24} />
          </div>
          <span className="text-3xl font-black tracking-tight text-white">
            {t.brandName || "LoadMate"}
          </span>
        </div>

        {/* Center Hero Tagline */}
        <div className="relative z-10 my-auto py-12 max-w-lg">
          <div className="inline-flex items-center gap-2 bg-white/10 backdrop-blur-md px-3.5 py-1.5 rounded-full text-xs font-semibold text-green-300 border border-white/15 mb-6">
            <Leaf size={14} className="text-green-400" />
            <span>Sri Lanka Crop Logistics</span>
          </div>

          <h1 className="text-4xl xl:text-5xl font-black leading-tight text-white">
            Connecting Farms to Markets with Smart Logistics
          </h1>

          <p className="text-green-100 text-base mt-6 leading-relaxed opacity-90">
            Empowering agricultural communities across Welimada, Nuwara Eliya, Badulla, and Colombo with real-time freight matching.
          </p>
        </div>

        {/* Footer info */}
        <div className="relative z-10 flex items-center justify-between text-xs text-green-300/80 pt-6 border-t border-white/10">
          <span>{t.copyright || "© 2026 LoadMate. All rights reserved."}</span>
          <span className="flex items-center gap-1.5 font-medium">
            <ShieldCheck size={14} className="text-green-400" />
            <span>Verified Platform</span>
          </span>
        </div>
      </div>

      {/* Right 50% Panel: Form Container */}
      <div className="flex-1 flex flex-col justify-between p-6 sm:p-10 lg:p-14 overflow-y-auto">
        {/* Top Header Bar on Right */}
        <div className="flex items-center justify-between mb-8">
          <Link to="/" className="lg:hidden flex items-center gap-2">
            <div className="w-8 h-8 rounded-lg bg-green-700 flex items-center justify-center text-white">
              <Truck size={18} />
            </div>
            <span className="text-xl font-extrabold text-green-950">LoadMate</span>
          </Link>

          {/* Language Selector */}
          <div className="flex items-center gap-1.5 ml-auto bg-gray-50 border border-gray-200 rounded-xl px-2.5 py-1.5 text-xs font-semibold text-gray-700 shadow-xs">
            <Languages size={15} className="text-green-700" />
            <select
              aria-label="Language"
              value={language}
              onChange={(e) => handleLanguageChange(e.target.value)}
              className="bg-transparent outline-none cursor-pointer"
            >
              <option value="English">English</option>
              <option value="Tamil">தமிழ்</option>
              <option value="Sinhala">සිංහල</option>
            </select>
          </div>
        </div>

        {/* Center Login Card */}
        <div className="w-full max-w-md mx-auto my-auto py-4">
          <div className="mb-8">
            <h2 className="text-3xl font-black text-gray-900 tracking-tight">
              {t.welcomeBack || "Welcome Back 👋"}
            </h2>
            <p className="text-gray-500 text-sm mt-1.5">
              {t.loginSubtitle || "Login to your LoadMate account to continue."}
            </p>
          </div>

          {/* Error & Success Alerts */}
          {errorKey && (
            <div className="mb-5 p-3.5 bg-red-50 border border-red-200 text-red-700 text-xs font-semibold rounded-xl flex items-center gap-2">
              <AlertCircle size={16} className="shrink-0" />
              <span>{errorKey}</span>
            </div>
          )}

          {successKey && (
            <div className="mb-5 p-3.5 bg-green-50 border border-green-200 text-green-700 text-xs font-semibold rounded-xl flex items-center gap-2">
              <CheckCircle size={16} className="shrink-0" />
              <span>{successKey}</span>
            </div>
          )}

          <form onSubmit={handleLogin} className="space-y-5">
            {/* Role Switcher Pills */}
            <div>
              <label className="block text-xs font-bold uppercase tracking-wider text-gray-500 mb-2">
                {t.loginAs || "Select Portal Role"}
              </label>
              <div className="grid grid-cols-3 gap-2 bg-gray-100 p-1.5 rounded-2xl">
                <button
                  type="button"
                  onClick={() => setForm({ ...form, role: "farmer" })}
                  className={`py-2 text-xs font-bold rounded-xl transition cursor-pointer ${
                    form.role === "farmer"
                      ? "bg-white text-green-800 shadow-sm"
                      : "text-gray-600 hover:text-gray-900"
                  }`}
                >
                  {t.farmerRole || "Farmer"}
                </button>
                <button
                  type="button"
                  onClick={() => setForm({ ...form, role: "driver" })}
                  className={`py-2 text-xs font-bold rounded-xl transition cursor-pointer ${
                    form.role === "driver"
                      ? "bg-white text-green-800 shadow-sm"
                      : "text-gray-600 hover:text-gray-900"
                  }`}
                >
                  {t.driverRole || "Driver"}
                </button>
                <button
                  type="button"
                  onClick={() => setForm({ ...form, role: "admin" })}
                  className={`py-2 text-xs font-bold rounded-xl transition cursor-pointer ${
                    form.role === "admin"
                      ? "bg-white text-green-800 shadow-sm"
                      : "text-gray-600 hover:text-gray-900"
                  }`}
                >
                  {t.adminRole || "Admin"}
                </button>
              </div>
            </div>

            {/* Email or Phone Input */}
            <div>
              <label className="block text-xs font-bold uppercase tracking-wider text-gray-700 mb-1.5">
                {t.emailOrPhone || "Email or Phone"}
              </label>
              <div className="relative">
                <div className="absolute inset-y-0 left-0 pl-3.5 flex items-center pointer-events-none text-gray-400">
                  <Mail size={18} />
                </div>
                <input
                  type="text"
                  name="emailOrPhone"
                  value={form.emailOrPhone}
                  onChange={handleChange}
                  placeholder="farmer@loadmate.lk or 0771234567"
                  className="w-full pl-10 pr-4 py-3 bg-white border border-gray-200 rounded-xl text-sm font-medium text-gray-900 placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-green-600 focus:border-transparent transition"
                  required
                />
              </div>
            </div>

            {/* Password Input */}
            <div>
              <div className="flex items-center justify-between mb-1.5">
                <label className="block text-xs font-bold uppercase tracking-wider text-gray-700">
                  {t.password || "Password"}
                </label>
                <a
                  href="#forgot"
                  onClick={(e) => {
                    e.preventDefault();
                    alert("Password reset instructions sent to your registered phone number.");
                  }}
                  className="text-xs font-semibold text-green-700 hover:text-green-900"
                >
                  {t.forgotPassword || "Forgot password?"}
                </a>
              </div>
              <div className="relative">
                <div className="absolute inset-y-0 left-0 pl-3.5 flex items-center pointer-events-none text-gray-400">
                  <Lock size={18} />
                </div>
                <input
                  type={showPassword ? "text" : "password"}
                  name="password"
                  value={form.password}
                  onChange={handleChange}
                  placeholder="••••••••"
                  className="w-full pl-10 pr-11 py-3 bg-white border border-gray-200 rounded-xl text-sm font-medium text-gray-900 placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-green-600 focus:border-transparent transition"
                  required
                />
                <button
                  type="button"
                  onClick={() => setShowPassword(!showPassword)}
                  className="absolute inset-y-0 right-0 pr-3.5 flex items-center text-gray-400 hover:text-gray-600 cursor-pointer"
                  aria-label={showPassword ? "Hide password" : "Show password"}
                >
                  {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
                </button>
              </div>
            </div>

            {/* Login Button */}
            <button
              type="submit"
              disabled={isLoading}
              className="w-full bg-green-700 hover:bg-green-800 disabled:bg-green-600 text-white font-bold py-3.5 rounded-xl shadow-md transition cursor-pointer text-sm flex items-center justify-center gap-2"
            >
              {isLoading ? (
                <span>{t.signingIn || "Signing in..."}</span>
              ) : (
                <>
                  <span>{t.loginBtn || "Login"}</span>
                  <ArrowRight size={17} />
                </>
              )}
            </button>
          </form>

          {/* Social Divider */}
          <div className="relative my-7 text-center">
            <div className="absolute inset-0 flex items-center">
              <div className="w-full border-t border-gray-200"></div>
            </div>
            <span className="relative bg-white px-3 text-xs font-semibold text-gray-400 uppercase">
              {t.orContinueWith || "Or continue with"}
            </span>
          </div>

          {/* Social / Fast Login Buttons */}
          <div className="space-y-3">
            <button
              type="button"
              onClick={() => {
                setForm({
                  emailOrPhone: "farmer@loadmate.lk",
                  password: "password123",
                  role: "farmer",
                });
                setTimeout(() => {
                  navigate("/farmer");
                }, 200);
              }}
              className="w-full border border-gray-200 hover:border-gray-300 hover:bg-gray-50 py-2.5 rounded-xl text-xs font-bold text-gray-700 flex items-center justify-center gap-2.5 transition cursor-pointer"
            >
              <svg className="w-4 h-4" viewBox="0 0 24 24">
                <path
                  fill="#4285F4"
                  d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z"
                />
                <path
                  fill="#34A853"
                  d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z"
                />
                <path
                  fill="#FBBC05"
                  d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.06H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.94l2.85-2.22.81-.63z"
                />
                <path
                  fill="#EA4335"
                  d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.06l3.66 2.84c.87-2.6 3.3-4.52 6.16-4.52z"
                />
              </svg>
              <span>{t.loginWithGoogle || "Continue with Google"}</span>
            </button>

            <button
              type="button"
              onClick={() => {
                setForm({
                  emailOrPhone: "driver@loadmate.lk",
                  password: "password123",
                  role: "driver",
                });
                setTimeout(() => {
                  navigate("/driver");
                }, 200);
              }}
              className="w-full bg-[#229ED9]/10 hover:bg-[#229ED9]/20 text-[#0088cc] border border-[#229ED9]/30 py-2.5 rounded-xl text-xs font-bold flex items-center justify-center gap-2 transition cursor-pointer"
            >
              <Send size={15} />
              <span>{t.continueWithTelegram || "Continue with Telegram"}</span>
            </button>
          </div>

          {/* Register Link */}
          <p className="text-center text-xs text-gray-500 mt-8">
            {t.noAccount || "Don't have an account?"}{" "}
            <Link
              to="/choose-role"
              className="text-green-700 font-bold hover:underline"
            >
              {t.register || "Register"}
            </Link>
          </p>
        </div>

        {/* Bottom copyright for mobile */}
        <div className="lg:hidden text-center text-[11px] text-gray-400 pt-6">
          {t.copyright || "© 2026 LoadMate. All rights reserved."}
        </div>
      </div>
    </div>
  );
}

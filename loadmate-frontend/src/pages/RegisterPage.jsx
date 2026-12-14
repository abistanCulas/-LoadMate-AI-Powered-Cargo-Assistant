import { useState, useEffect } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import {
  Truck,
  Leaf,
  User,
  Mail,
  Phone,
  Lock,
  MapPin,
  Languages,
  ArrowRight,
  Eye,
  EyeOff,
  CheckCircle,
  AlertCircle,
  ShieldCheck,
} from "lucide-react";
import {
  translations,
  getSavedLanguage,
  saveLanguage,
} from "../services/translations";

export default function RegisterPage() {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();

  const [language, setLanguage] = useState(getSavedLanguage);
  const t = translations[language] || translations.English;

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

  const handleLanguageChange = (value) => {
    setLanguage(value);
    saveLanguage(value);
    setForm((prev) => ({
      ...prev,
      language: value,
    }));
  };

  const initialRole =
    searchParams.get("role") === "driver" ? "driver" : "farmer";

  const [form, setForm] = useState({
    role: initialRole,
    name: "",
    email: "",
    phone: "",
    location: "",
    language: getSavedLanguage(),
    vehicleNumber: "",
    vehicleType: "Lorry",
    password: "",
    confirmPassword: "",
  });

  const [showPassword, setShowPassword] = useState(false);
  const [errorKey, setErrorKey] = useState("");
  const [successKey, setSuccessKey] = useState("");
  const [isLoading, setIsLoading] = useState(false);

  const handleChange = (e) => {
    setForm((previous) => ({
      ...previous,
      [e.target.name]: e.target.value,
    }));
    setErrorKey("");
  };

  const handleRegister = (e) => {
    e.preventDefault();
    setErrorKey("");
    setSuccessKey("");

    if (
      !form.name.trim() ||
      !form.phone.trim() ||
      !form.password.trim() ||
      !form.confirmPassword.trim()
    ) {
      setErrorKey(t.errRequiredFields || "Please fill in all required fields.");
      return;
    }

    if (form.email.trim() && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.email.trim())) {
      setErrorKey(t.errInvalidEmail || "Please enter a valid email address.");
      return;
    }

    // Sri Lanka phone number validation (10 digits)
    const phoneClean = form.phone.replace(/[\s-]/g, "");
    if (!/^(0|\+94)?7[0-9]{8}$/.test(phoneClean)) {
      setErrorKey(t.errInvalidPhone || "Enter a valid 10-digit Sri Lankan phone number (e.g. 0771234567).");
      return;
    }

    if (form.role === "driver" && !form.vehicleNumber.trim()) {
      setErrorKey(t.errVehicleNumber || "Please enter your vehicle plate number.");
      return;
    }

    if (form.password.length < 8) {
      setErrorKey(t.errPasswordLength || "Password must be at least 8 characters.");
      return;
    }

    if (form.password !== form.confirmPassword) {
      setErrorKey(t.errPasswordMismatch || "Passwords do not match.");
      return;
    }

    setIsLoading(true);
    setSuccessKey(t.registrationSuccess || "Account created successfully! Redirecting...");

    try {
      const newUser = {
        name: form.name.trim(),
        email: form.email.trim() || `${form.phone.trim()}@loadmate.lk`,
        phone: form.phone.trim(),
        role: form.role,
        language: language,
        location: form.location.trim() || (form.role === "farmer" ? "Welimada" : "Colombo"),
        vehicleNumber: form.vehicleNumber.trim(),
        vehicleType: form.vehicleType,
        isLoggedIn: true,
        loginTime: new Date().toISOString(),
      };
      localStorage.setItem("loadmate_current_user", JSON.stringify(newUser));
      localStorage.setItem("loadmate_role", form.role);
    } catch {
      // Proceed
    }

    setTimeout(() => {
      setIsLoading(false);
      navigate(form.role === "driver" ? "/driver" : "/farmer");
    }, 500);
  };

  return (
    <div className="min-h-screen flex bg-white font-sans">
      {/* Left 50% Panel: Tea Landscape Background (Desktop) */}
      <div className="hidden lg:relative lg:flex lg:w-1/2 overflow-hidden bg-green-950 text-white flex-col justify-between p-12 xl:p-16">
        <img
          src="/assets/images/tea-landscape.jpg"
          alt="Sri Lankan Tea Plantation"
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

        {/* Center Tagline */}
        <div className="relative z-10 my-auto py-8 max-w-lg">
          <div className="inline-flex items-center gap-2 bg-white/10 backdrop-blur-md px-3.5 py-1.5 rounded-full text-xs font-semibold text-green-300 border border-white/15 mb-6">
            <Leaf size={14} className="text-green-400" />
            <span>Join the Community</span>
          </div>

          <h1 className="text-4xl xl:text-5xl font-black leading-tight text-white">
            Join the LoadMate Community as a Farmer or Driver
          </h1>

          <div className="mt-8 space-y-4 text-green-100 text-sm">
            <div className="flex items-center gap-3">
              <CheckCircle size={18} className="text-green-400 shrink-0" />
              <span>Post or find cargo return-trips effortlessly</span>
            </div>
            <div className="flex items-center gap-3">
              <CheckCircle size={18} className="text-green-400 shrink-0" />
              <span>Get fair pricing calculated via road distance & payload</span>
            </div>
            <div className="flex items-center gap-3">
              <CheckCircle size={18} className="text-green-400 shrink-0" />
              <span>Track cargo live on interactive Sri Lankan road maps</span>
            </div>
            <div className="flex items-center gap-3">
              <CheckCircle size={18} className="text-green-400 shrink-0" />
              <span>Empower local vegetable growers and logistics operators</span>
            </div>
          </div>
        </div>

        {/* Footer */}
        <div className="relative z-10 flex items-center justify-between text-xs text-green-300/80 pt-6 border-t border-white/10">
          <span>{t.copyright || "© 2026 LoadMate. All rights reserved."}</span>
          <span className="flex items-center gap-1.5 font-medium">
            <ShieldCheck size={14} className="text-green-400" />
            <span>Nationwide Network</span>
          </span>
        </div>
      </div>

      {/* Right 50% Panel: Registration Form */}
      <div className="flex-1 flex flex-col justify-between p-6 sm:p-10 lg:p-12 overflow-y-auto">
        {/* Top Header */}
        <div className="flex items-center justify-between mb-6">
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

        {/* Form Container */}
        <div className="w-full max-w-lg mx-auto my-auto py-2">
          <div className="mb-6">
            <h2 className="text-3xl font-black text-gray-900 tracking-tight">
              {t.createYourAccount || "Create Your Account"}
            </h2>
            <p className="text-gray-500 text-sm mt-1">
              {t.registerSubtitle || "Get started in just a few steps as a Farmer or Driver."}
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

          <form onSubmit={handleRegister} className="space-y-4">
            {/* Register As Cards: Farmer vs Driver (Matching Reference Sheet 1 Design 3) */}
            <div>
              <label className="block text-xs font-bold uppercase tracking-wider text-gray-700 mb-2">
                {t.registerAs || "Register As"}
              </label>
              <div className="grid grid-cols-2 gap-3">
                <button
                  type="button"
                  onClick={() => setForm({ ...form, role: "farmer" })}
                  className={`p-3.5 rounded-2xl border text-left flex items-center gap-3 transition cursor-pointer ${
                    form.role === "farmer"
                      ? "border-green-600 bg-green-50/70 text-green-900 ring-2 ring-green-600/20"
                      : "border-gray-200 hover:border-gray-300 text-gray-700"
                  }`}
                >
                  <div
                    className={`w-9 h-9 rounded-xl flex items-center justify-center shrink-0 ${
                      form.role === "farmer"
                        ? "bg-green-700 text-white"
                        : "bg-gray-100 text-gray-500"
                    }`}
                  >
                    <Leaf size={18} />
                  </div>
                  <div>
                    <p className="text-xs font-extrabold">{t.farmerRole || "Farmer"}</p>
                    <p className="text-[10px] text-gray-500 mt-0.5">{t.farmerRoleDesc || "Send produce"}</p>
                  </div>
                </button>

                <button
                  type="button"
                  onClick={() => setForm({ ...form, role: "driver" })}
                  className={`p-3.5 rounded-2xl border text-left flex items-center gap-3 transition cursor-pointer ${
                    form.role === "driver"
                      ? "border-green-600 bg-green-50/70 text-green-900 ring-2 ring-green-600/20"
                      : "border-gray-200 hover:border-gray-300 text-gray-700"
                  }`}
                >
                  <div
                    className={`w-9 h-9 rounded-xl flex items-center justify-center shrink-0 ${
                      form.role === "driver"
                        ? "bg-green-700 text-white"
                        : "bg-gray-100 text-gray-500"
                    }`}
                  >
                    <Truck size={18} />
                  </div>
                  <div>
                    <p className="text-xs font-extrabold">{t.driverRole || "Driver"}</p>
                    <p className="text-[10px] text-gray-500 mt-0.5">{t.driverRoleDesc || "Transport cargo"}</p>
                  </div>
                </button>
              </div>
            </div>

            {/* Full Name Input */}
            <div>
              <label className="block text-xs font-bold uppercase tracking-wider text-gray-700 mb-1">
                {t.fullName || "Full Name"} *
              </label>
              <div className="relative">
                <div className="absolute inset-y-0 left-0 pl-3.5 flex items-center pointer-events-none text-gray-400">
                  <User size={17} />
                </div>
                <input
                  type="text"
                  name="name"
                  value={form.name}
                  onChange={handleChange}
                  placeholder="e.g. Kumar Selvam"
                  className="w-full pl-10 pr-4 py-2.5 bg-white border border-gray-200 rounded-xl text-sm font-medium focus:outline-none focus:ring-2 focus:ring-green-600"
                  required
                />
              </div>
            </div>

            {/* Phone & Email Inputs in 2 Columns */}
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-bold uppercase tracking-wider text-gray-700 mb-1">
                  {t.phoneNumber || "Phone Number"} *
                </label>
                <div className="relative">
                  <div className="absolute inset-y-0 left-0 pl-3.5 flex items-center pointer-events-none text-gray-400">
                    <Phone size={17} />
                  </div>
                  <input
                    type="tel"
                    name="phone"
                    value={form.phone}
                    onChange={handleChange}
                    placeholder="0771234567"
                    className="w-full pl-10 pr-4 py-2.5 bg-white border border-gray-200 rounded-xl text-sm font-medium focus:outline-none focus:ring-2 focus:ring-green-600"
                    required
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-bold uppercase tracking-wider text-gray-700 mb-1">
                  {t.emailAddress || "Email Address"} (Optional)
                </label>
                <div className="relative">
                  <div className="absolute inset-y-0 left-0 pl-3.5 flex items-center pointer-events-none text-gray-400">
                    <Mail size={17} />
                  </div>
                  <input
                    type="email"
                    name="email"
                    value={form.email}
                    onChange={handleChange}
                    placeholder="name@loadmate.lk"
                    className="w-full pl-10 pr-4 py-2.5 bg-white border border-gray-200 rounded-xl text-sm font-medium focus:outline-none focus:ring-2 focus:ring-green-600"
                  />
                </div>
              </div>
            </div>

            {/* Driver-specific vehicle fields */}
            {form.role === "driver" && (
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 p-4 bg-green-50/60 border border-green-200 rounded-2xl">
                <div>
                  <label className="block text-xs font-bold uppercase tracking-wider text-green-950 mb-1">
                    {t.vehicleNumber || "Vehicle Plate Number"} *
                  </label>
                  <input
                    type="text"
                    name="vehicleNumber"
                    value={form.vehicleNumber}
                    onChange={handleChange}
                    placeholder="WP NC-4587"
                    className="w-full px-3.5 py-2.5 bg-white border border-gray-200 rounded-xl text-sm font-medium uppercase focus:outline-none focus:ring-2 focus:ring-green-600"
                    required
                  />
                </div>

                <div>
                  <label className="block text-xs font-bold uppercase tracking-wider text-green-950 mb-1">
                    {t.vehicleType || "Vehicle Type"}
                  </label>
                  <select
                    name="vehicleType"
                    value={form.vehicleType}
                    onChange={handleChange}
                    className="w-full px-3.5 py-2.5 bg-white border border-gray-200 rounded-xl text-sm font-medium focus:outline-none focus:ring-2 focus:ring-green-600"
                  >
                    <option value="Lorry">Lorry (3 Ton)</option>
                    <option value="Mini Truck">Mini Truck (1.5 Ton)</option>
                    <option value="Pickup Truck">Pickup Truck (1 Ton)</option>
                    <option value="Heavy Truck">Heavy Truck (10 Ton)</option>
                  </select>
                </div>
              </div>
            )}

            {/* Password & Confirm Password */}
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-bold uppercase tracking-wider text-gray-700 mb-1">
                  {t.password || "Password"} *
                </label>
                <div className="relative">
                  <div className="absolute inset-y-0 left-0 pl-3.5 flex items-center pointer-events-none text-gray-400">
                    <Lock size={17} />
                  </div>
                  <input
                    type={showPassword ? "text" : "password"}
                    name="password"
                    value={form.password}
                    onChange={handleChange}
                    placeholder="••••••••"
                    className="w-full pl-10 pr-10 py-2.5 bg-white border border-gray-200 rounded-xl text-sm font-medium focus:outline-none focus:ring-2 focus:ring-green-600"
                    required
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword(!showPassword)}
                    className="absolute inset-y-0 right-0 pr-3 flex items-center text-gray-400 hover:text-gray-600 cursor-pointer"
                  >
                    {showPassword ? <EyeOff size={16} /> : <Eye size={16} />}
                  </button>
                </div>
              </div>

              <div>
                <label className="block text-xs font-bold uppercase tracking-wider text-gray-700 mb-1">
                  {t.confirmPassword || "Confirm Password"} *
                </label>
                <div className="relative">
                  <div className="absolute inset-y-0 left-0 pl-3.5 flex items-center pointer-events-none text-gray-400">
                    <Lock size={17} />
                  </div>
                  <input
                    type={showPassword ? "text" : "password"}
                    name="confirmPassword"
                    value={form.confirmPassword}
                    onChange={handleChange}
                    placeholder="••••••••"
                    className="w-full pl-10 pr-4 py-2.5 bg-white border border-gray-200 rounded-xl text-sm font-medium focus:outline-none focus:ring-2 focus:ring-green-600"
                    required
                  />
                </div>
              </div>
            </div>

            {/* Register Button */}
            <button
              type="submit"
              disabled={isLoading}
              className="w-full mt-2 bg-green-700 hover:bg-green-800 disabled:bg-green-600 text-white font-bold py-3.5 rounded-xl shadow-md transition cursor-pointer text-sm flex items-center justify-center gap-2"
            >
              {isLoading ? (
                <span>Creating Account...</span>
              ) : (
                <>
                  <span>{t.registerBtn || "Register"}</span>
                  <ArrowRight size={17} />
                </>
              )}
            </button>
          </form>

          {/* Already have an account */}
          <p className="text-center text-xs text-gray-500 mt-6">
            {t.alreadyAccount || "Already have an account?"}{" "}
            <Link to="/login" className="text-green-700 font-bold hover:underline">
              {t.login || "Login"}
            </Link>
          </p>
        </div>

        {/* Footer */}
        <div className="lg:hidden text-center text-[11px] text-gray-400 pt-6">
          {t.copyright || "© 2026 LoadMate. All rights reserved."}
        </div>
      </div>
    </div>
  );
}

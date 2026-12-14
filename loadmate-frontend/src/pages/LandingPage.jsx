import { useState, useEffect } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  Truck,
  Leaf,
  MapPin,
  ShieldCheck,
  ArrowRight,
  Menu,
  X,
  Languages,
  Package,
  CheckCircle,
  Sparkles,
  TrendingDown,
  Smartphone,
  ChevronRight,
  Clock,
  Compass,
} from "lucide-react";
import {
  translations,
  getSavedLanguage,
  saveLanguage,
} from "../services/translations";

export default function LandingPage() {
  const navigate = useNavigate();
  const [language, setLanguage] = useState(getSavedLanguage);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  useEffect(() => {
    const handleLang = (e) => {
      if (e?.detail?.language) setLanguage(e.detail.language);
      else setLanguage(getSavedLanguage());
    };
    window.addEventListener("loadmate-language-change", handleLang);
    return () => window.removeEventListener("loadmate-language-change", handleLang);
  }, []);

  const t = translations[language] || translations.English;

  const handleLanguageChange = (newLang) => {
    setLanguage(newLang);
    saveLanguage(newLang);
  };

  return (
    <div className="min-h-screen bg-white text-gray-900 flex flex-col font-sans">
      {/* Top Navigation Bar */}
      <header className="sticky top-0 z-40 bg-white/95 backdrop-blur-md border-b border-gray-100">
        <div className="max-w-7xl mx-auto px-5 sm:px-8 h-20 flex items-center justify-between">
          {/* Logo */}
          <Link to="/" className="flex items-center gap-2.5">
            <div className="w-10 h-10 rounded-xl bg-green-700 flex items-center justify-center text-white shadow-md">
              <Truck size={22} />
            </div>
            <span className="text-2xl font-extrabold text-green-950 tracking-tight">
              LoadMate
            </span>
          </Link>

          {/* Desktop Nav Links */}
          <nav className="hidden md:flex items-center gap-8 text-sm font-semibold text-gray-600">
            <a href="#hero" className="hover:text-green-800 transition">
              {t.home || "Home"}
            </a>
            <a href="#features" className="hover:text-green-800 transition">
              {t.features || "Features"}
            </a>
            <a href="#how-it-works" className="hover:text-green-800 transition">
              {t.howItWorks || "How It Works"}
            </a>
            <a href="#about" className="hover:text-green-800 transition">
              {t.about || "About"}
            </a>
          </nav>

          {/* Right Header CTAs & Language Switcher */}
          <div className="hidden md:flex items-center gap-4">
            {/* Language Selector */}
            <div className="flex items-center gap-1.5 bg-gray-50 border border-gray-200 rounded-xl px-2.5 py-1.5 text-xs font-semibold text-gray-700">
              <Languages size={15} className="text-green-700" />
              <select
                aria-label="Language selector"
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
              className="text-sm font-bold text-gray-700 hover:text-green-800 px-4 py-2 transition"
            >
              {t.login || "Login"}
            </Link>

            <Link
              to="/choose-role"
              className="bg-green-700 hover:bg-green-800 text-white text-sm font-bold px-5 py-2.5 rounded-xl shadow-sm transition flex items-center gap-1.5"
            >
              <span>{t.register || "Register"}</span>
              <ArrowRight size={15} />
            </Link>
          </div>

          {/* Mobile Menu Button */}
          <button
            onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
            className="md:hidden p-2 text-gray-600 hover:text-green-800"
            aria-label="Toggle Menu"
          >
            {mobileMenuOpen ? <X size={24} /> : <Menu size={24} />}
          </button>
        </div>

        {/* Mobile Dropdown Menu */}
        {mobileMenuOpen && (
          <div className="md:hidden bg-white border-b border-gray-200 px-6 py-5 space-y-4 shadow-lg">
            <div className="flex items-center justify-between pb-3 border-b">
              <span className="text-xs font-bold text-gray-500 uppercase">
                {t.preferredLanguage || "Language"}
              </span>
              <select
                value={language}
                onChange={(e) => handleLanguageChange(e.target.value)}
                className="border border-gray-200 rounded-lg px-2.5 py-1 text-xs font-medium"
              >
                <option value="English">English</option>
                <option value="Tamil">தமிழ்</option>
                <option value="Sinhala">සිංහල</option>
              </select>
            </div>

            <nav className="flex flex-col space-y-3 font-semibold text-gray-700 text-sm">
              <a
                href="#hero"
                onClick={() => setMobileMenuOpen(false)}
                className="hover:text-green-800"
              >
                {t.home || "Home"}
              </a>
              <a
                href="#features"
                onClick={() => setMobileMenuOpen(false)}
                className="hover:text-green-800"
              >
                {t.features || "Features"}
              </a>
              <a
                href="#how-it-works"
                onClick={() => setMobileMenuOpen(false)}
                className="hover:text-green-800"
              >
                {t.howItWorks || "How It Works"}
              </a>
            </nav>

            <div className="pt-3 border-t flex flex-col gap-2">
              <Link
                to="/login"
                className="w-full text-center border border-gray-200 py-2.5 rounded-xl text-sm font-bold text-gray-800"
              >
                {t.login}
              </Link>
              <Link
                to="/choose-role"
                className="w-full text-center bg-green-700 text-white py-2.5 rounded-xl text-sm font-bold shadow-sm"
              >
                {t.getStarted || "Get Started"}
              </Link>
            </div>
          </div>
        )}
      </header>

      {/* Hero Section */}
      <section id="hero" className="relative pt-8 pb-16 md:pt-14 md:pb-24 overflow-hidden">
        <div className="max-w-7xl mx-auto px-5 sm:px-8">
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-10 lg:gap-12 items-center">
            {/* Left Content */}
            <div className="lg:col-span-7 space-y-6">
              <div className="inline-flex items-center gap-2 bg-green-50 border border-green-200 text-green-900 px-4 py-1.5 rounded-full text-xs font-bold shadow-xs">
                <Sparkles size={14} className="text-green-700" />
                <span>{t.landingBadge || "Sri Lanka's 1st Agricultural Cargo Detour Platform"}</span>
              </div>

              <h1 className="text-4xl sm:text-5xl xl:text-6xl font-black text-gray-900 tracking-tight leading-[1.12]">
                {t.landingHeroTitle || "Smart Cargo Matching for Farmers & Drivers"}
              </h1>

              <p className="text-gray-600 text-base sm:text-lg max-w-xl leading-relaxed">
                {t.landingHeroSubtitle ||
                  "AI-powered platform to move agricultural produce faster, cheaper and with less waste."}
              </p>

              {/* Action Buttons */}
              <div className="flex flex-wrap items-center gap-4 pt-2">
                <Link
                  to="/choose-role"
                  className="bg-green-700 hover:bg-green-800 text-white font-bold px-7 py-3.5 rounded-2xl shadow-lg shadow-green-700/20 transition flex items-center gap-2 text-base"
                >
                  <span>{t.getStarted || "Get Started"}</span>
                  <ArrowRight size={18} />
                </Link>

                <a
                  href="#features"
                  className="bg-gray-50 hover:bg-gray-100 text-gray-800 font-bold px-7 py-3.5 rounded-2xl border border-gray-200 transition text-base"
                >
                  {t.learnMore || "Learn More"}
                </a>
              </div>

              {/* Quick Feature Checkmarks */}
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 pt-4 border-t border-gray-100 text-xs sm:text-sm font-semibold text-gray-700">
                <div className="flex items-center gap-2">
                  <CheckCircle size={16} className="text-green-700 shrink-0" />
                  <span>{t.landingCheck1 || "Find nearby return-trip transport"}</span>
                </div>
                <div className="flex items-center gap-2">
                  <CheckCircle size={16} className="text-green-700 shrink-0" />
                  <span>{t.landingCheck2 || "Save up to 40% on freight costs"}</span>
                </div>
                <div className="flex items-center gap-2">
                  <CheckCircle size={16} className="text-green-700 shrink-0" />
                  <span>{t.landingCheck3 || "AI & Voice booking (Tamil | Sinhala | English)"}</span>
                </div>
                <div className="flex items-center gap-2">
                  <CheckCircle size={16} className="text-green-700 shrink-0" />
                  <span>{t.landingCheck4 || "Real-time GPS road tracking & pricing"}</span>
                </div>
              </div>
            </div>

            {/* Right Hero Image */}
            <div className="lg:col-span-5 relative">
              <div className="relative mx-auto max-w-md lg:max-w-none rounded-3xl overflow-hidden shadow-2xl border-4 border-white">
                <img
                  src="/assets/images/farmer-hero.jpg"
                  alt="Sri Lankan Farmer with fresh harvest crate"
                  className="w-full h-[400px] sm:h-[480px] object-cover hover:scale-105 transition duration-700"
                />
                <div className="absolute inset-0 bg-gradient-to-t from-black/60 via-transparent to-transparent"></div>
                <div className="absolute bottom-5 left-5 right-5 text-white">
                  <p className="text-xs uppercase font-extrabold tracking-widest text-green-300">
                    {t.corridorBadge || "Welimada to Colombo Corridor"}
                  </p>
                  <p className="text-lg font-bold mt-1">
                    {t.corridorDesc || "Connecting Upcountry Farmers directly with Wholesale Markets"}
                  </p>
                </div>
              </div>

              {/* Floating Pill Accent */}
              <div className="hidden sm:flex absolute -bottom-5 -left-5 bg-white rounded-2xl p-4 shadow-xl border border-gray-100 items-center gap-3">
                <div className="w-12 h-12 rounded-xl bg-green-100 flex items-center justify-center text-green-800">
                  <Truck size={24} />
                </div>
                <div>
                  <p className="text-xs text-gray-400 font-bold uppercase">{t.returnEfficiencyTitle || "Return-Trip Efficiency"}</p>
                  <p className="text-sm font-extrabold text-gray-900">{t.returnEfficiencyDesc || "100% Zero-Empty Runs"}</p>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* 4 Core Value Cards (Grid exactly matching UI Reference Sheet 1) */}
      <section id="features" className="py-16 bg-gray-50 border-y border-gray-100">
        <div className="max-w-7xl mx-auto px-5 sm:px-8">
          <div className="text-center max-w-2xl mx-auto mb-12">
            <h2 className="text-3xl font-extrabold text-gray-900 tracking-tight">
              {t.why || "Why Choose LoadMate?"}
            </h2>
            <p className="text-gray-500 mt-2 text-sm sm:text-base">
              {t.whySubtitle || "A comprehensive logistical ecosystem purpose-built for Sri Lankan farmers, lorry drivers, and agricultural traders."}
            </p>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
            {/* Card 1: AI Matching */}
            <div className="bg-white rounded-2xl p-6 border border-gray-200/80 hover:border-green-500 hover:shadow-lg transition flex flex-col justify-between">
              <div>
                <div className="w-12 h-12 rounded-xl bg-green-100 text-green-800 flex items-center justify-center mb-5">
                  <Sparkles size={24} />
                </div>
                <h3 className="text-lg font-bold text-gray-900">
                  {t.feat1Title || "AI Matching"}
                </h3>
                <p className="text-xs font-semibold text-green-700 mt-1">
                  Right vehicle, right time
                </p>
                <p className="text-gray-500 text-xs sm:text-sm mt-3 leading-relaxed">
                  {t.feat1Desc || "AI matches return-trip lorries with your harvest instantly based on capacity and corridor."}
                </p>
              </div>
            </div>

            {/* Card 2: Lower Cost */}
            <div className="bg-white rounded-2xl p-6 border border-gray-200/80 hover:border-green-500 hover:shadow-lg transition flex flex-col justify-between">
              <div>
                <div className="w-12 h-12 rounded-xl bg-blue-100 text-blue-800 flex items-center justify-center mb-5">
                  <TrendingDown size={24} />
                </div>
                <h3 className="text-lg font-bold text-gray-900">
                  {t.feat2Title || "Lower Cost"}
                </h3>
                <p className="text-xs font-semibold text-blue-700 mt-1">
                  Save on transport
                </p>
                <p className="text-gray-500 text-xs sm:text-sm mt-3 leading-relaxed">
                  {t.feat2Desc || "Save up to 40% using spare return-trip vehicle space with transparent formula pricing."}
                </p>
              </div>
            </div>

            {/* Card 3: Reduce Waste */}
            <div className="bg-white rounded-2xl p-6 border border-gray-200/80 hover:border-green-500 hover:shadow-lg transition flex flex-col justify-between">
              <div>
                <div className="w-12 h-12 rounded-xl bg-emerald-100 text-emerald-800 flex items-center justify-center mb-5">
                  <Leaf size={24} />
                </div>
                <h3 className="text-lg font-bold text-gray-900">
                  {t.feat3Title || "Reduce Waste"}
                </h3>
                <p className="text-xs font-semibold text-emerald-700 mt-1">
                  Get produce to markets faster
                </p>
                <p className="text-gray-500 text-xs sm:text-sm mt-3 leading-relaxed">
                  {t.feat3Desc || "Direct dispatch prevents post-harvest spoilage and delivers vegetables fresh to markets."}
                </p>
              </div>
            </div>

            {/* Card 4: Multi-Platform */}
            <div className="bg-white rounded-2xl p-6 border border-gray-200/80 hover:border-green-500 hover:shadow-lg transition flex flex-col justify-between">
              <div>
                <div className="w-12 h-12 rounded-xl bg-purple-100 text-purple-800 flex items-center justify-center mb-5">
                  <Smartphone size={24} />
                </div>
                <h3 className="text-lg font-bold text-gray-900">
                  {t.feat4Title || "Multi-Platform"}
                </h3>
                <p className="text-xs font-semibold text-purple-700 mt-1">
                  Web, Mobile & Telegram
                </p>
                <p className="text-gray-500 text-xs sm:text-sm mt-3 leading-relaxed">
                  {t.feat4Desc || "Accessible via Web, Mobile browsers, and interactive automated Telegram Bot."}
                </p>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* How It Works Section */}
      <section id="how-it-works" className="py-20 bg-white">
        <div className="max-w-7xl mx-auto px-5 sm:px-8">
          <div className="text-center max-w-2xl mx-auto mb-16">
            <h2 className="text-3xl font-extrabold text-gray-900 tracking-tight">
              {t.stepsTitle || "How LoadMate Works"}
            </h2>
            <p className="text-gray-500 mt-2 text-sm sm:text-base">
              Simple 3-step return-trip logistics for Sri Lanka's agricultural supply chain.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
            <div className="p-8 rounded-3xl bg-gray-50 border border-gray-100 relative">
              <span className="w-10 h-10 rounded-xl bg-green-700 text-white font-extrabold flex items-center justify-center mb-6">
                1
              </span>
              <h3 className="text-xl font-bold text-gray-900">
                {t.step1 || "Create Cargo Request"}
              </h3>
              <p className="text-gray-500 text-sm mt-3 leading-relaxed">
                {t.step1Text || "Farmers enter or speak cargo details via AI voice in Tamil, Sinhala, or English."}
              </p>
            </div>

            <div className="p-8 rounded-3xl bg-gray-50 border border-gray-100 relative">
              <span className="w-10 h-10 rounded-xl bg-green-700 text-white font-extrabold flex items-center justify-center mb-6">
                2
              </span>
              <h3 className="text-xl font-bold text-gray-900">
                {t.step2 || "Smart Match with Driver"}
              </h3>
              <p className="text-gray-500 text-sm mt-3 leading-relaxed">
                {t.step2Text || "Nearby return-trip drivers receive cargo notifications on Web & Telegram to accept."}
              </p>
            </div>

            <div className="p-8 rounded-3xl bg-gray-50 border border-gray-100 relative">
              <span className="w-10 h-10 rounded-xl bg-green-700 text-white font-extrabold flex items-center justify-center mb-6">
                3
              </span>
              <h3 className="text-xl font-bold text-gray-900">
                {t.step3 || "Track & Complete"}
              </h3>
              <p className="text-gray-500 text-sm mt-3 leading-relaxed">
                {t.step3Text || "Follow delivery with live GPS road polyline until safe delivery at wholesale market."}
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer id="about" className="bg-green-950 text-white py-12 mt-auto border-t border-green-900">
        <div className="max-w-7xl mx-auto px-5 sm:px-8">
          <div className="flex flex-col md:flex-row items-center justify-between gap-6 pb-8 border-b border-green-900/80">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-xl bg-green-600 flex items-center justify-center text-white">
                <Truck size={22} />
              </div>
              <div>
                <span className="text-2xl font-extrabold tracking-tight">LoadMate</span>
                <p className="text-xs text-green-300">
                  {t.tagline || "Connecting Farms to Markets with Smart Logistics"}
                </p>
              </div>
            </div>

            <div className="flex items-center gap-6 text-xs text-green-200">
              <Link to="/login" className="hover:text-white transition">
                {t.login}
              </Link>
              <Link to="/choose-role" className="hover:text-white transition">
                {t.register}
              </Link>
              <Link to="/farmer" className="hover:text-white transition">
                {t.farmerRole} Portal
              </Link>
              <Link to="/driver" className="hover:text-white transition">
                {t.driverRole} Portal
              </Link>
              <Link to="/admin" className="hover:text-white transition">
                {t.adminRole} Portal
              </Link>
            </div>
          </div>

          <div className="pt-6 flex flex-col sm:flex-row items-center justify-between text-xs text-green-400/80">
            <p>{t.copyright || "© 2026 LoadMate. All rights reserved."}</p>
            <p className="mt-2 sm:mt-0">Sri Lanka Agricultural Logistics Innovation</p>
          </div>
        </div>
      </footer>
    </div>
  );
}

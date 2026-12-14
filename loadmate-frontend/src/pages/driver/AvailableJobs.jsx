import { useState, useEffect } from "react";
import {
  MapPin,
  Clock,
  ArrowRight,
  CheckCircle,
  XCircle,
  Truck,
  Filter,
  Search,
  Sparkles,
} from "lucide-react";
import DashboardHeader from "../../components/DashboardHeader";
import { translations, getSavedLanguage } from "../../services/translations";
import { api } from "../../services/api";

const produceImages = {
  Cabbage: "/assets/images/cabbage.jpg",
  Carrot: "/assets/images/carrot.jpg",
  Potato: "/assets/images/potato.jpg",
  Tomato: "/assets/images/tomato.jpg",
  Leeks: "/assets/images/vegetables-crate.jpg",
  Beans: "/assets/images/vegetables-crate.jpg",
  Default: "/assets/images/vegetables-crate.jpg",
};

export default function AvailableJobs() {
  const [language, setLanguage] = useState(getSavedLanguage);
  const [jobs, setJobs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [feedback, setFeedback] = useState(null);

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
    loadJobs();
  }, []);

  const loadJobs = async () => {
    setLoading(true);
    try {
      const liveOrders = await api.getOrders();
      if (liveOrders && liveOrders.length > 0) {
        const available = liveOrders
          .filter((o) => o.status === "Pending" || o.status === "Available" || o.status === "Matched")
          .map((o) => ({
            id: o.order_code || o.id,
            cargo: o.cargo_type || "Vegetables",
            weight: o.weight_kg || 100,
            quantity: o.quantity || 4,
            unit: o.unit || "Bags",
            pickup: o.pickup_location || "Welimada",
            destination: o.destination_location || "Peliyagoda",
            distance: o.distance_km || 128,
            deadline: o.delivery_deadline || "Today, 6:00 PM",
            price: o.price_lkr ? Math.round(o.price_lkr * 0.95) : 8500,
            status: "Available",
          }));
        if (available.length > 0) {
          setJobs(available);
          setLoading(false);
          return;
        }
      }
    } catch (e) {
      // fallback
    }

    // Default high-fidelity return trip jobs matching Reference Sheet 1 & Sheet 4
    setJobs([
      {
        id: "LM1024",
        cargo: "Cabbage",
        weight: 100,
        quantity: 4,
        unit: "Bags",
        pickup: "Welimada",
        destination: "Peliyagoda",
        distance: 128,
        deadline: "Today, 6:00 PM",
        price: 8500,
        status: "Available",
      },
      {
        id: "LM1023",
        cargo: "Carrot",
        weight: 200,
        quantity: 6,
        unit: "Bags",
        pickup: "Nuwara Eliya",
        destination: "Colombo",
        distance: 162,
        deadline: "Tomorrow, 10:00 AM",
        price: 12000,
        status: "Available",
      },
      {
        id: "LM1022",
        cargo: "Potato",
        weight: 300,
        quantity: 8,
        unit: "Bags",
        pickup: "Bandarawela",
        destination: "Colombo",
        distance: 176,
        deadline: "Tomorrow, 4:00 PM",
        price: 15000,
        status: "Available",
      },
      {
        id: "LM1021",
        cargo: "Tomato",
        weight: 150,
        quantity: 5,
        unit: "Crates",
        pickup: "Badulla",
        destination: "Kandy",
        distance: 115,
        deadline: "Today, 8:00 PM",
        price: 9200,
        status: "Available",
      },
    ]);
    setLoading(false);
  };

  const handleAccept = async (job) => {
    try {
      await api.driverAction(job.id, "d-1", "accept");
      setJobs((prev) => prev.filter((j) => j.id !== job.id));
      setFeedback({
        type: "success",
        message: `Accepted cargo load #${job.id} (${job.cargo} - ${job.weight} kg). Added to your active delivery trips!`,
      });
      setTimeout(() => setFeedback(null), 4000);
    } catch (err) {
      setFeedback({
        type: "error",
        message: "Failed to accept load. Please check network connection.",
      });
    }
  };

  const handleReject = async (job) => {
    try {
      await api.driverAction(job.id, "d-1", "reject");
      setJobs((prev) => prev.filter((j) => j.id !== job.id));
      setFeedback({
        type: "info",
        message: `Rejected proposal #${job.id}. Re-routing to next available driver.`,
      });
      setTimeout(() => setFeedback(null), 3000);
    } catch (err) {
      setJobs((prev) => prev.filter((j) => j.id !== job.id));
    }
  };

  const filteredJobs = jobs.filter((j) => {
    const q = search.toLowerCase();
    return (
      j.cargo.toLowerCase().includes(q) ||
      j.pickup.toLowerCase().includes(q) ||
      j.destination.toLowerCase().includes(q) ||
      j.id.toLowerCase().includes(q)
    );
  });

  return (
    <div className="p-5 md:p-8 bg-gray-50 min-h-screen">
      <DashboardHeader
        title={t.kpiAvailableJobs || "Available Jobs"}
        subtitle="Cargo requests that match your vehicle capacity and registered return route."
        role="driver"
        defaultName="Suresh"
      />

      {/* Notification Toast */}
      {feedback && (
        <div
          className={`mb-6 p-4 rounded-xl flex items-center justify-between text-sm font-semibold transition ${
            feedback.type === "success"
              ? "bg-green-100 text-green-900 border border-green-200"
              : feedback.type === "info"
              ? "bg-blue-100 text-blue-900 border border-blue-200"
              : "bg-red-100 text-red-900 border border-red-200"
          }`}
        >
          <div className="flex items-center gap-2">
            {feedback.type === "success" && <CheckCircle size={18} className="text-green-700" />}
            {feedback.type === "info" && <Sparkles size={18} className="text-blue-700" />}
            {feedback.type === "error" && <XCircle size={18} className="text-red-700" />}
            <span>{feedback.message}</span>
          </div>
          <button
            onClick={() => setFeedback(null)}
            className="text-xs uppercase underline cursor-pointer"
          >
            Dismiss
          </button>
        </div>
      )}

      {/* Filter and Search Bar */}
      <div className="bg-white rounded-2xl border border-gray-100 p-4 mb-6 shadow-sm flex flex-col sm:flex-row items-center justify-between gap-4">
        <div className="relative w-full sm:w-80">
          <Search size={18} className="absolute left-3.5 top-3 text-gray-400" />
          <input
            type="text"
            placeholder="Search by produce, route, or order ID..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="w-full pl-10 pr-4 py-2 bg-gray-50 border border-gray-200 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-green-600 focus:bg-white"
          />
        </div>

        <div className="flex items-center gap-2 text-xs font-semibold text-gray-600">
          <Filter size={15} className="text-green-700" />
          <span>Vehicle Filter:</span>
          <span className="bg-green-50 text-green-800 border border-green-200 px-3 py-1 rounded-lg">
            Lorry (3 Ton) • WP NC-4587
          </span>
        </div>
      </div>

      {/* Available Jobs List */}
      {filteredJobs.length === 0 ? (
        <div className="bg-white rounded-2xl border border-gray-100 p-12 text-center shadow-sm">
          <Truck size={48} className="text-gray-300 mx-auto mb-3" />
          <h3 className="text-lg font-bold text-gray-700">No Matching Cargo Requests</h3>
          <p className="text-gray-400 text-sm mt-1">
            All current cargo orders have been accepted. Check back soon for new return-trip requests!
          </p>
        </div>
      ) : (
        <div className="space-y-4">
          {filteredJobs.map((job) => {
            const imgSrc = produceImages[job.cargo] || produceImages.Default;
            return (
              <div
                key={job.id}
                className="bg-white rounded-2xl border border-gray-100 p-5 shadow-sm hover:border-green-200 hover:shadow-md transition flex flex-col lg:flex-row items-start lg:items-center justify-between gap-5"
              >
                {/* Left: Thumbnail and Details */}
                <div className="flex items-start sm:items-center gap-4">
                  <img
                    src={imgSrc}
                    alt={job.cargo}
                    className="w-20 h-20 rounded-xl object-cover border border-gray-100 shrink-0"
                    onError={(e) => {
                      e.target.src = "/assets/images/vegetables-crate.jpg";
                    }}
                  />

                  <div>
                    <div className="flex items-center gap-2">
                      <h3 className="text-lg font-bold text-gray-900">
                        {job.cargo} – {job.weight} kg
                      </h3>
                      <span className="text-[11px] font-semibold text-gray-400">
                        #{job.id}
                      </span>
                    </div>

                    <div className="flex flex-wrap items-center gap-y-1 gap-x-4 text-xs text-gray-600 mt-1.5">
                      <div className="flex items-center gap-1.5 font-medium text-gray-700">
                        <MapPin size={14} className="text-green-700" />
                        <span>{job.pickup}</span>
                        <ArrowRight size={12} className="text-gray-400" />
                        <span>{job.destination}</span>
                      </div>

                      <div className="flex items-center gap-1 text-gray-500">
                        <Truck size={14} className="text-gray-400" />
                        <span>~{job.distance} km</span>
                      </div>

                      <div className="flex items-center gap-1 text-amber-700 font-medium">
                        <Clock size={14} />
                        <span>Deadline: {job.deadline}</span>
                      </div>
                    </div>
                  </div>
                </div>

                {/* Right: Fare Badge and Action Buttons */}
                <div className="flex items-center justify-between w-full lg:w-auto lg:justify-end gap-4 border-t lg:border-t-0 pt-3 lg:pt-0">
                  <div className="text-left lg:text-right">
                    <p className="text-[10px] uppercase font-bold text-gray-400 tracking-wider">
                      Net Fare
                    </p>
                    <p className="text-xl font-extrabold text-green-800">
                      LKR {Number(job.price).toLocaleString()}
                    </p>
                  </div>

                  <div className="flex items-center gap-2">
                    <button
                      type="button"
                      onClick={() => handleAccept(job)}
                      className="bg-green-700 hover:bg-green-800 text-white font-semibold text-sm px-5 py-2.5 rounded-xl shadow-sm transition cursor-pointer"
                    >
                      {t.accept || "Accept"}
                    </button>

                    <button
                      type="button"
                      onClick={() => handleReject(job)}
                      className="border border-red-200 text-red-600 hover:bg-red-50 font-semibold text-sm px-4 py-2.5 rounded-xl transition cursor-pointer"
                    >
                      {t.reject || "Reject"}
                    </button>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
